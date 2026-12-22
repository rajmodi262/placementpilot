# PlacementPilot — Prompt Engineering Versions

Five progressive prompt versions, each adding one technique to the last. The
question the benchmark answers: **which techniques actually moved the numbers,
and what did they cost?**

---

## Run conditions — read before quoting any figure

| | |
|---|---|
| **JDs** | 3 synthetic JDs — `jd-copperleaf` (strong fit), `jd-argent` (blocked on CGPA 8.75), `jd-sahyadri` (Civil branch only) |
| **Model** | `gemini-flash-latest`, temperature 0.2, identical across all five versions |
| **Calls** | 15 (3 JDs × 5 versions), spread over 2 API keys by automatic rotation |
| **Raw data** | `benchmark/results.csv` — includes a `key_index` column showing which key served each call |
| **Date** | 10 August 2026 |

⚠️ **Sample size is n=3 per version.** The Gemini free tier permits 20 requests
per day per model per project. Four keys were used with rotation, which raises
the ceiling but not enough for the 20-JD grid originally planned. See `LOG.md`.

⚠️ **The JDs are synthetic**, invented for testing.

### This is a replication

An earlier run of the same five prompts on a **different, disjoint** set of three
JDs (`jd-synthetic-01`, `-10`, `-11`) produced the same result:

| Version | Parse rate — run 1 | Parse rate — run 2 | Tokens — run 1 | Tokens — run 2 |
|---|---|---|---|---|
| v1 | 0/3 | 0/3 | 761 | 762 |
| v2 | 0/3 | 0/3 | 1,274 | 1,217 |
| v3 | 3/3 | 3/3 | 796 | 829 |
| v4 | 3/3 | 3/3 | 1,301 | 1,374 |
| v5 | 3/3 | 3/3 | 1,946 | 2,004 |

Two independent sets of job descriptions, the same parse-rate cliff at v3, and
token counts within ~7%. **That agreement is worth more than either run alone** —
it means the effect is a property of the prompts, not of the particular JDs.

*Evidence note: run 1's raw CSV was overwritten when run 2 executed (the script
rewrites `results.csv` rather than appending). Run 1's summary figures above are
preserved, but only run 2's per-row data survives. A fix is to pass `--output` a
distinct filename per run.*

## Measured results

| Version | Technique added | Parse rate | Avg tokens | Avg latency |
|---|---|---|---|---|
| **v1** | Zero-shot, one line | **0/3** | 762 | 7,766 ms |
| **v2** | + role prompting (campus recruiter) | **0/3** | 1,217 | 16,475 ms |
| **v3** | + strict JSON schema, prose banned | **3/3** | 829 | 11,288 ms |
| **v4** | + 3 worked examples, temp 0.2 | **3/3** | 1,374 | 11,262 ms |
| **v5** | + chain-of-thought, verbatim-evidence rule, confidence gate | **3/3** | 2,004 | 17,591 ms |

> **On latency:** these figures are noisier than the token counts — run 1 saw
> 6.2s for v1 where run 2 saw 7.8s, and v2 moved from 12.0s to 16.5s. Network and
> server load dominate. **Quote token counts, not latency**, unless you are
> making a point about variance.

## What the data actually shows

**1. Structure is what mattered — and only structure.**
Parse rate went 0% → 100% at v3 and stayed there. That single change (an explicit
JSON schema with prose banned) is responsible for the entire machine-readability
gain. Everything after v3 held the gain but did not extend it.

**2. Role prompting cost a lot and bought nothing measurable.**
v2 added a recruiter persona. Against v1 it increased tokens by **60%**
(762 → 1,217) and roughly doubled latency, while parse rate stayed at **0/3**.
Both runs agree on this. On these metrics v2 is the worst
value-for-cost version in the set. That is a genuinely useful negative result:
persona prompting shapes *tone*, and tone was not what this task was failing on.

**3. v3 is the efficiency sweet spot.**
v3 achieves the same 100% parse rate as v5 at **41% of the token cost**
(829 vs 2,004). Run 1 gave the same ratio. On the metrics captured here,
the extra machinery in v4 and v5 does not pay for itself.

**4. The hallucination metric produced no signal at all.**
Zero hallucinations were detected in every version, including v1 and v2. This
does **not** mean the prompts eliminated hallucination. Two reasons it is
uninformative:

- The metric is a keyword heuristic looking for unevidenced superlatives
  ("extensive experience", "expert in"). It only fires on outputs that parse as
  JSON — so v1 and v2 score zero **by construction**, not by merit.
- Even where outputs did parse (v3–v5), the heuristic never triggered, so it
  cannot distinguish between them.

**Do not claim that v5 reduced hallucinations. The data does not support it.**

---

## Why v5 is still the version the system runs

The benchmark measures parse rate, tokens and latency. It does **not** measure
the two things v5 was actually built for:

- the `reasoning` field, which makes a score auditable by a human reviewer
- the `confidence` gate, which sets `needs_human_review` and routes uncertain
  cases to the Telegram approval step instead of acting on them

Those are safety properties, not accuracy properties, and this benchmark has no
column for them. v5 costs 2.4× v3 in tokens and buys traceability rather than
throughput. State that trade-off explicitly in the report rather than implying
v5 won on quality — on everything measured here, it did not.

---

## The strongest available improvement to this section

Hand-label a sample of outputs for hallucination instead of relying on the
keyword heuristic, and report agreement between the two. That converts the
weakest claim in the analysis into the best-evidenced one, and it costs no API
quota.

---

## Charts

Generated by `benchmark/make_charts.py` into `benchmark/`:

1. `chart_waffle_outcomes.png` — per-JD outcome across v1 → v5
2. `chart_token_waterfall.png` — input vs output token cost per version
3. `chart_cost_vs_accuracy.png` — cost against parse accuracy

When presenting these: with n=3 per version the waffle chart has three cells per
column. Do not let it imply more evidence than exists.
