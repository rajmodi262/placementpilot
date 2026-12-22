"""
PlacementPilot — Benchmark Runner
==================================
Reads JDs from a folder, calls the Gemini API directly with each prompt version,
and writes results to results.csv.

Usage:
    python run_benchmark.py                    # runs all JDs × all prompt versions
    python run_benchmark.py --jd-dir ./data    # use JDs from a different folder
    python run_benchmark.py --versions 1 3 5   # run only specific prompt versions
    python run_benchmark.py --help             # show all options

Environment:
    GEMINI_API_KEY — your Google Gemini API key (required)
"""

import argparse
import csv
import json
import os
import re
import sys
import time
from pathlib import Path

try:
    import google.generativeai as genai
except ImportError:
    print("ERROR: google-generativeai not installed. Run:")
    print("  pip install -r requirements.txt")
    sys.exit(1)

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DEFAULT_JD_DIR = Path(__file__).parent / "sample-jds"
PROMPTS_DIR = Path(__file__).parent.parent / "prompts"
RESULTS_FILE = Path(__file__).parent / "results.csv"

# Rate-limit backoff settings (Gemini free tier: 15 RPM)
MAX_RETRIES = 5
BASE_BACKOFF_SEC = 4.0  # doubles each retry


def load_api_keys():
    """
    Load every Gemini API key: GEMINI_API_KEY, GEMINI_API_KEY_2, _3, ...

    The free tier caps at 20 requests per day PER PROJECT, and each key belongs
    to a different project — so N keys give N x 20 requests on the same model.
    Using one model across all of them keeps the benchmark internally valid;
    rotating the key changes only who is billed, not what is measured.
    """
    load_dotenv()
    infra_env = Path(__file__).parent.parent / "infra" / ".env"
    if infra_env.exists():
        load_dotenv(infra_env)

    keys = []
    primary = os.getenv("GEMINI_API_KEY")
    if primary:
        keys.append(primary)
    i = 2
    while True:
        k = os.getenv(f"GEMINI_API_KEY_{i}")
        if not k:
            break
        keys.append(k)
        i += 1

    if not keys:
        print("ERROR: no GEMINI_API_KEY found in the environment or infra/.env")
        sys.exit(1)
    return keys


class KeyPool:
    """
    Rotates across API keys, retiring a key the moment it returns 429.

    A quota error is not transient — waiting will not help until midnight
    Pacific — so on 429 we switch keys immediately instead of backing off.
    Backoff is reserved for the case where every key is spent.
    """

    def __init__(self, keys, model_name):
        self.keys = keys
        self.model_name = model_name
        self.index = 0
        self.spent = set()

    def model(self):
        genai.configure(api_key=self.keys[self.index])
        return genai.GenerativeModel(self.model_name)

    def rotate(self):
        """Retire the current key, move to the next live one. False if none left."""
        self.spent.add(self.index)
        for _ in range(len(self.keys)):
            self.index = (self.index + 1) % len(self.keys)
            if self.index not in self.spent:
                print(f"  key {self.index + 1}/{len(self.keys)} now in use "
                      f"({len(self.spent)} exhausted)")
                return True
        return False

    def live(self):
        return len(self.keys) - len(self.spent)


def load_prompt(version: int) -> str:
    """Load a prompt template from prompts/vN.txt."""
    path = PROMPTS_DIR / f"v{version}.txt"
    if not path.exists():
        print(f"ERROR: Prompt file not found: {path}")
        sys.exit(1)
    return path.read_text(encoding="utf-8")


def load_jds(jd_dir: Path) -> list[dict]:
    """Load all .txt files from the JD directory."""
    jds = []
    for f in sorted(jd_dir.glob("*.txt")):
        jd_id = f.stem  # e.g., "jd-synthetic-01"
        text = f.read_text(encoding="utf-8").strip()
        jds.append({"jd_id": jd_id, "text": text})

    if not jds:
        print(f"ERROR: No .txt files found in {jd_dir}")
        sys.exit(1)

    print(f"Loaded {len(jds)} JDs from {jd_dir}")
    return jds


def call_gemini(pool: "KeyPool", prompt_text: str, jd_text: str) -> dict:
    """
    Call Gemini, rotating keys on quota errors.
    Returns: {response_text, tokens_in, tokens_out, latency_ms, key_index, error}
    """
    # Replace the n8n expression placeholder with the actual JD text
    full_prompt = prompt_text.replace("{{ $json.jd_text }}", jd_text)

    start = time.perf_counter()
    last_error = None

    for attempt in range(MAX_RETRIES):
        try:
            response = pool.model().generate_content(
                full_prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.2,
                ),
            )

            elapsed_ms = int((time.perf_counter() - start) * 1000)

            # Extract token counts
            usage = response.usage_metadata
            tokens_in = getattr(usage, "prompt_token_count", 0)
            tokens_out = getattr(usage, "candidates_token_count", 0)

            return {
                "response_text": response.text,
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
                "latency_ms": elapsed_ms,
                "key_index": pool.index + 1,
                "error": None,
            }

        except Exception as e:
            last_error = str(e)
            quota = "429" in last_error or "quota" in last_error.lower()

            if quota:
                # A daily-quota error is permanent until midnight Pacific, so
                # switching keys beats waiting. Only back off once all are spent.
                if pool.rotate():
                    continue
                wait = BASE_BACKOFF_SEC * (2 ** attempt)
                print(f"  ALL {len(pool.keys)} KEYS EXHAUSTED. "
                      f"Waiting {wait:.0f}s (attempt {attempt + 1}/{MAX_RETRIES})...")
                time.sleep(wait)
            elif "rate" in last_error.lower():
                wait = BASE_BACKOFF_SEC * (2 ** attempt)
                print(f"  Rate limited. Waiting {wait:.0f}s "
                      f"(attempt {attempt + 1}/{MAX_RETRIES})...")
                time.sleep(wait)
            else:
                elapsed_ms = int((time.perf_counter() - start) * 1000)
                return {
                    "response_text": "",
                    "tokens_in": 0,
                    "tokens_out": 0,
                    "latency_ms": elapsed_ms,
                    "key_index": pool.index + 1,
                    "error": last_error,
                }

    elapsed_ms = int((time.perf_counter() - start) * 1000)
    return {
        "response_text": "",
        "tokens_in": 0,
        "tokens_out": 0,
        "latency_ms": elapsed_ms,
        "key_index": pool.index + 1,
        "error": f"Quota exhausted on all keys after {MAX_RETRIES} retries: {last_error}",
    }


def check_output_quality(response_text: str) -> dict:
    """
    Analyse the response to determine:
    - parsed_ok: did it return valid JSON?
    - hallucinated_skills: count of skills that look fabricated
    - needed_edit: would a human need to fix this?
    """
    result = {
        "parsed_ok": False,
        "hallucinated_skills": 0,
        "needed_edit": True,
    }

    if not response_text.strip():
        return result

    # Try to parse as JSON
    text = response_text.strip()

    # Remove markdown fences if present
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*\n?", "", text)
        text = re.sub(r"\n?```\s*$", "", text)

    try:
        data = json.loads(text)
        result["parsed_ok"] = True

        # Check for required fields
        required = ["company", "role", "fit_score"]
        has_all = all(k in data for k in required)

        # A very basic hallucination heuristic:
        # If tailored_bullets exist and contain superlatives without evidence,
        # flag them. This is approximate — human review fills in the real count.
        bullets = data.get("tailored_bullets", [])
        hallucination_markers = [
            "extensive experience", "expert in", "proficient in",
            "led a team of", "managed a team", "years of experience",
            "certified in", "deep expertise"
        ]
        hallucinated = 0
        for bullet in bullets:
            bullet_lower = bullet.lower() if isinstance(bullet, str) else ""
            if any(marker in bullet_lower for marker in hallucination_markers):
                hallucinated += 1

        result["hallucinated_skills"] = hallucinated
        result["needed_edit"] = not has_all or hallucinated > 0

    except (json.JSONDecodeError, ValueError):
        # Not valid JSON — definitely needs editing
        result["parsed_ok"] = False
        result["needed_edit"] = True

    return result


def run_benchmark(jds: list[dict], versions: list[int], pool, output_path: Path):
    """Run all JDs through all prompt versions and collect results."""
    results = []
    total = len(jds) * len(versions)
    count = 0

    # Write header if file doesn't exist
    file_exists = output_path.exists()
    fieldnames = [
        "jd_id", "version", "parsed_ok", "hallucinated_skills",
        "needed_edit", "tokens_in", "tokens_out", "latency_ms", "key_index",
    ]
    if not file_exists:
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

    for version in versions:
        prompt_text = load_prompt(version)
        print(f"\n{'='*60}")
        for jd in jds:
            count += 1
            response = call_gemini(pool, prompt_text, jd["text"])

            if response["error"]:
                print(f"  [{count}/{total}] {jd['jd_id']} x v{version} -> ERROR: {response['error'][:50]}")
                quality = {"parsed_ok": False, "hallucinated_skills": 0, "needed_edit": True}
            else:
                quality = check_output_quality(response["response_text"])
                status = "[OK] parsed" if quality["parsed_ok"] else "[FAIL] parse failed"
                print(f"  [{count}/{total}] {jd['jd_id']} x v{version} -> {status} | {response['latency_ms']}ms | {response['tokens_in']}+{response['tokens_out']} tokens")

            res_row = {
                "jd_id": jd["jd_id"],
                "version": f"v{version}",
                "parsed_ok": quality["parsed_ok"],
                "hallucinated_skills": quality["hallucinated_skills"],
                "needed_edit": quality["needed_edit"],
                "tokens_in": response["tokens_in"],
                "tokens_out": response["tokens_out"],
                "latency_ms": response["latency_ms"],
                "key_index": response.get("key_index", 1),
            }
            results.append(res_row)

            # Write immediately to CSV
            with open(output_path, "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writerow(res_row)

            # 4 sec delay to stay strictly within 15 RPM
            time.sleep(4)

    return results


def write_results(results: list[dict], output_path: Path):
    """Write results to CSV."""
    fieldnames = [
        "jd_id", "version", "parsed_ok", "hallucinated_skills",
        "needed_edit", "tokens_in", "tokens_out", "latency_ms", "key_index",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults written to {output_path}")
    print(f"Total rows: {len(results)}")


def main():
    parser = argparse.ArgumentParser(
        description="PlacementPilot Benchmark — test prompt versions against JDs using Gemini API"
    )
    parser.add_argument(
        "--jd-dir",
        type=Path,
        default=DEFAULT_JD_DIR,
        help=f"Directory containing JD .txt files (default: {DEFAULT_JD_DIR})",
    )
    parser.add_argument(
        "--versions",
        type=int,
        nargs="+",
        default=[1, 2, 3, 4, 5],
        help="Prompt versions to test (default: 1 2 3 4 5)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=RESULTS_FILE,
        help=f"Output CSV file (default: {RESULTS_FILE})",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gemini-2.5-flash",
        help="Gemini model to use (default: gemini-2.5-flash)",
    )

    args = parser.parse_args()

    # Setup
    keys = load_api_keys()
    pool = KeyPool(keys, args.model)

    print(f"Model: {args.model}")
    print(f"API keys loaded: {len(keys)}  ->  up to {len(keys) * 20} requests/day on this model")
    print(f"JD directory: {args.jd_dir}")
    print(f"Prompt versions: {args.versions}")
    print(f"Output: {args.output}")

    # Load data
    jds = load_jds(args.jd_dir)

    # Run benchmark
    results = run_benchmark(jds, args.versions, pool, args.output)

    # Write output
    write_results(results, args.output)

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for v in args.versions:
        v_results = [r for r in results if r["version"] == f"v{v}"]
        parsed = sum(1 for r in v_results if r["parsed_ok"])
        hallucinated = sum(r["hallucinated_skills"] for r in v_results)
        avg_latency = sum(r["latency_ms"] for r in v_results) / len(v_results) if v_results else 0
        avg_tokens = sum(r["tokens_in"] + r["tokens_out"] for r in v_results) / len(v_results) if v_results else 0
        print(f"  v{v}: {parsed}/{len(v_results)} parsed | {hallucinated} hallucinations | {avg_latency:.0f}ms avg | {avg_tokens:.0f} tokens avg")


if __name__ == "__main__":
    main()
