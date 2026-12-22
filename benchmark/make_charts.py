"""
PlacementPilot — Chart Generator
=================================
Reads results.csv and produces three PNG charts:
  1. Waffle/dot matrix of outcomes per prompt version
  2. Token-cost waterfall chart
  3. Cost-vs-accuracy scatter plot

Usage:
    python make_charts.py                    # reads ./results.csv
    python make_charts.py --input data.csv   # custom input file
    python make_charts.py --help             # show all options

Style: dark background, direct labels, no pie charts, no legends where labels work.
"""

import argparse
import sys
from pathlib import Path

try:
    import matplotlib
    matplotlib.use("Agg")  # non-interactive backend
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    import numpy as np
except ImportError:
    print("ERROR: matplotlib not installed. Run:")
    print("  pip install -r requirements.txt")
    sys.exit(1)

try:
    import pandas as pd
except ImportError:
    print("ERROR: pandas not installed. Run:")
    print("  pip install -r requirements.txt")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Style Configuration
# ---------------------------------------------------------------------------
DARK_BG = "#1a1a2e"
DARK_SURFACE = "#16213e"
TEXT_COLOR = "#e0e0e0"
ACCENT_COLORS = {
    "success": "#00d2ff",
    "warning": "#ffc107",
    "error": "#ff4757",
    "neutral": "#636e72",
    "v1": "#ff6b6b",
    "v2": "#ffa502",
    "v3": "#2ed573",
    "v4": "#1e90ff",
    "v5": "#a29bfe",
}

DEFAULT_INPUT = Path(__file__).parent / "results.csv"
OUTPUT_DIR = Path(__file__).parent


def setup_style():
    """Apply dark theme globally."""
    plt.rcParams.update({
        "figure.facecolor": DARK_BG,
        "axes.facecolor": DARK_SURFACE,
        "axes.edgecolor": "#333",
        "axes.labelcolor": TEXT_COLOR,
        "text.color": TEXT_COLOR,
        "xtick.color": TEXT_COLOR,
        "ytick.color": TEXT_COLOR,
        "grid.color": "#333",
        "grid.alpha": 0.3,
        "font.family": "sans-serif",
        "font.size": 11,
    })


def load_data(path: Path) -> pd.DataFrame:
    """Load and validate results CSV."""
    if not path.exists():
        print(f"ERROR: Results file not found: {path}")
        print("Run run_benchmark.py first to generate results.")
        sys.exit(1)

    df = pd.read_csv(path)
    required = ["jd_id", "version", "parsed_ok", "hallucinated_skills",
                 "needed_edit", "tokens_in", "tokens_out", "latency_ms"]

    missing = [c for c in required if c not in df.columns]
    if missing:
        print(f"ERROR: Missing columns in CSV: {missing}")
        sys.exit(1)

    print(f"Loaded {len(df)} rows from {path}")
    return df


# ---------------------------------------------------------------------------
# Chart 1: Waffle / Dot Matrix — Outcomes per Version
# ---------------------------------------------------------------------------
def chart_waffle(df: pd.DataFrame, output_dir: Path):
    """
    Dot matrix showing parse success, hallucinations, and edit needs
    for each prompt version. Each JD is a dot, colored by outcome.
    """
    versions = sorted(df["version"].unique())
    jd_ids = sorted(df["jd_id"].unique())
    n_jds = len(jd_ids)

    fig, axes = plt.subplots(1, len(versions), figsize=(3 * len(versions), max(3, n_jds * 0.4 + 1)),
                              squeeze=False)
    fig.suptitle("Outcome Matrix — Each Dot Is One JD", fontsize=16, fontweight="bold", y=0.98)

    for idx, version in enumerate(versions):
        ax = axes[0, idx]
        v_data = df[df["version"] == version].sort_values("jd_id")

        for row_idx, (_, row) in enumerate(v_data.iterrows()):
            if not row["parsed_ok"]:
                color = ACCENT_COLORS["error"]
                marker = "X"
            elif row["hallucinated_skills"] > 0:
                color = ACCENT_COLORS["warning"]
                marker = "D"
            elif row["needed_edit"]:
                color = ACCENT_COLORS["neutral"]
                marker = "s"
            else:
                color = ACCENT_COLORS["success"]
                marker = "o"

            ax.scatter(0.5, row_idx, c=color, marker=marker, s=200,
                      edgecolors="white", linewidth=0.5, zorder=3)

        ax.set_title(version.upper(), fontsize=13, fontweight="bold",
                    color=ACCENT_COLORS.get(version, TEXT_COLOR))
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.5, n_jds - 0.5)
        ax.set_yticks(range(n_jds))
        ax.set_yticklabels([jd.replace("jd-synthetic-", "JD ") for jd in jd_ids], fontsize=9)
        ax.set_xticks([])
        ax.invert_yaxis()

    # Manual legend at the bottom
    legend_elements = [
        mpatches.Patch(color=ACCENT_COLORS["success"], label="✓ Clean output"),
        mpatches.Patch(color=ACCENT_COLORS["warning"], label="⚠ Hallucinated skills"),
        mpatches.Patch(color=ACCENT_COLORS["error"], label="✗ Parse failed"),
        mpatches.Patch(color=ACCENT_COLORS["neutral"], label="~ Needed edit"),
    ]
    fig.legend(handles=legend_elements, loc="lower center", ncol=4,
              fontsize=10, frameon=False, bbox_to_anchor=(0.5, -0.02))

    plt.tight_layout(rect=[0, 0.06, 1, 0.94])
    out = output_dir / "chart_waffle_outcomes.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=DARK_BG)
    plt.close(fig)
    print(f"  Saved: {out}")


# ---------------------------------------------------------------------------
# Chart 2: Token-Cost Waterfall
# ---------------------------------------------------------------------------
def chart_waterfall(df: pd.DataFrame, output_dir: Path):
    """
    Stacked bar chart showing average input and output tokens per version.
    Visualizes how prompt complexity trades off against cost.
    """
    versions = sorted(df["version"].unique())

    avg_in = [df[df["version"] == v]["tokens_in"].mean() for v in versions]
    avg_out = [df[df["version"] == v]["tokens_out"].mean() for v in versions]

    fig, ax = plt.subplots(figsize=(10, 6))

    x = np.arange(len(versions))
    width = 0.5

    bars_in = ax.bar(x, avg_in, width, color=ACCENT_COLORS["v4"], alpha=0.9, label="Input tokens")
    bars_out = ax.bar(x, avg_out, width, bottom=avg_in, color=ACCENT_COLORS["v5"], alpha=0.9, label="Output tokens")

    # Direct labels on bars
    for bar_in, bar_out, ti, to in zip(bars_in, bars_out, avg_in, avg_out):
        total = ti + to
        ax.text(bar_in.get_x() + bar_in.get_width() / 2, ti / 2,
                f"{ti:.0f}", ha="center", va="center", fontsize=9,
                fontweight="bold", color="white")
        ax.text(bar_out.get_x() + bar_out.get_width() / 2, ti + to / 2,
                f"{to:.0f}", ha="center", va="center", fontsize=9,
                fontweight="bold", color="white")
        ax.text(bar_out.get_x() + bar_out.get_width() / 2, total + 20,
                f"Σ {total:.0f}", ha="center", va="bottom", fontsize=10,
                fontweight="bold", color=ACCENT_COLORS["success"])

    ax.set_xlabel("Prompt Version", fontsize=12)
    ax.set_ylabel("Average Tokens per JD", fontsize=12)
    ax.set_title("Token Cost Waterfall — Prompt Complexity vs. Token Usage",
                fontsize=14, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([v.upper() for v in versions], fontsize=11)
    ax.grid(axis="y", alpha=0.2)
    ax.legend(loc="upper left", fontsize=10, framealpha=0.3)

    plt.tight_layout()
    out = output_dir / "chart_token_waterfall.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=DARK_BG)
    plt.close(fig)
    print(f"  Saved: {out}")


# ---------------------------------------------------------------------------
# Chart 3: Cost vs. Accuracy Scatter
# ---------------------------------------------------------------------------
def chart_scatter(df: pd.DataFrame, output_dir: Path):
    """
    Scatter plot: x = average total tokens (cost proxy), y = parse success rate (accuracy proxy).
    Each dot is a prompt version, sized by average latency.
    """
    versions = sorted(df["version"].unique())

    fig, ax = plt.subplots(figsize=(9, 7))

    for version in versions:
        v_data = df[df["version"] == version]

        total_tokens = (v_data["tokens_in"] + v_data["tokens_out"]).mean()
        parse_rate = v_data["parsed_ok"].mean() * 100
        avg_latency = v_data["latency_ms"].mean()
        halluc_rate = v_data["hallucinated_skills"].mean()

        # Size proportional to latency, min 100
        size = max(100, avg_latency / 5)

        color = ACCENT_COLORS.get(version, "#999")
        ax.scatter(total_tokens, parse_rate, s=size, c=color,
                  edgecolors="white", linewidth=1.5, zorder=3, alpha=0.9)

        # Direct label
        ax.annotate(
            f"{version.upper()}\n{avg_latency:.0f}ms",
            (total_tokens, parse_rate),
            textcoords="offset points", xytext=(15, -5),
            fontsize=10, fontweight="bold", color=color,
            arrowprops=dict(arrowstyle="-", color=color, alpha=0.5),
        )

    ax.set_xlabel("Average Total Tokens (cost proxy)", fontsize=12)
    ax.set_ylabel("Parse Success Rate (%)", fontsize=12)
    ax.set_title("Cost vs. Accuracy — Prompt Version Trade-offs",
                fontsize=14, fontweight="bold")
    ax.set_ylim(-5, 110)
    ax.grid(alpha=0.2)

    # Annotation
    ax.text(0.02, 0.02, "Bubble size ∝ avg latency (ms)",
            transform=ax.transAxes, fontsize=9, alpha=0.6, style="italic")

    plt.tight_layout()
    out = output_dir / "chart_cost_vs_accuracy.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=DARK_BG)
    plt.close(fig)
    print(f"  Saved: {out}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="PlacementPilot Chart Generator — visualize benchmark results"
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"Input CSV file (default: {DEFAULT_INPUT})",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help=f"Directory for output PNGs (default: {OUTPUT_DIR})",
    )

    args = parser.parse_args()

    setup_style()
    df = load_data(args.input)

    print("\nGenerating charts...")
    chart_waffle(df, args.output_dir)
    chart_waterfall(df, args.output_dir)
    chart_scatter(df, args.output_dir)

    print(f"\nDone! Charts saved to {args.output_dir}")


if __name__ == "__main__":
    main()
