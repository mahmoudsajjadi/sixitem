# SPDX-License-Identifier: MIT
"""Generate assets/: cheat sheet (PDF + PNG), social card (1200x630 PNG) and a figure pack.

All numbers come from the sixitem library or, for the avg@R simulation, are read from the
paper's macro file manuscript/sim_numbers.tex when available (attributed to the paper).
Output license: CC BY 4.0. Run from sixitem-release/: python tools/make_cheatsheet.py
"""

from __future__ import annotations

import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))
import sixitem as s  # noqa: E402
from sixitem import _citation  # noqa: E402

OUT = ROOT / "assets"
INK, MUTED, LINE, SURF = "#0b0b0b", "#52514e", "#d9d8d3", "#fcfcfb"
C1, C2, CRIT, GOOD, WARN = "#2a78d6", "#eb6834", "#d03b3b", "#0ca30c", "#8a5a00"
plt.rcParams.update({"font.family": "DejaVu Sans", "figure.facecolor": SURF, "axes.facecolor": SURF})

CITE = "Cite: The six-item rule \\citep{sixitem}. BibTeX: `sixitem cite`. CC BY 4.0."


def pct(x: Fraction) -> str:
    """Exact fraction rounded half up to 2 decimals (the paper's display convention, Table 3)."""
    d = Decimal(x.numerator) / Decimal(x.denominator)
    return str(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def cheatsheet() -> None:
    fig = plt.figure(figsize=(8.27, 11.69))  # A4 portrait
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    y = 0.955

    def text(t, size=10, weight="normal", color=INK, dy=0.022, x=0.06, **kw):
        nonlocal y
        ax.text(x, y, t, fontsize=size, fontweight=weight, color=color, va="top", **kw)
        y -= dy

    text("The six-item rule", 22, "bold", dy=0.04)
    text("What reported benchmark accuracies can and cannot say about significance", 11, color=MUTED, dy=0.04)
    f = s.floors(0.05)
    text(f"At two-sided alpha = 0.05, a single-run gain of fewer than {f.exact} net items (k = a - b)", 12, "bold")
    text("cannot be significant under an exact McNemar test, on any benchmark", 12, "bold")
    text("and for any item correlation.", 12, "bold", dy=0.035)
    text(f"Floors at alpha = 0.05: exact {f.exact}, mid-p {f.mid}, asymptotic {f.U}, continuity-corrected {f.CC} net items.", 10)
    f1 = s.floors(0.01)
    text(f"At alpha = 0.01: {f1.exact}, {f1.mid}, {f1.U}, {f1.CC}.   Bonferroni over J = 10: {s.bonferroni_floor(10)};  J = 100: {s.bonferroni_floor(100)}.", 10, dy=0.04)

    text("Three verdicts (from N, a, b alone)", 13, "bold", dy=0.03)
    for name, col, desc in (
        ("Impossible", CRIT, "no compatible paired table is significant (k < floor, or k <= 0)"),
        ("Undetermined", WARN, "significant iff A loses at most m_crit items to B, i.e. item correlation >= phi*"),
        ("Guaranteed", GOOD, "every compatible paired table is significant"),
    ):
        ax.text(0.06, y, name, fontsize=10.5, fontweight="bold", color=col, va="top")
        ax.text(0.25, y, desc, fontsize=10, color=INK, va="top")
        y -= 0.024
    y -= 0.012
    w = s.check_counts(500, 360, 350)
    text("Worked example: SWE-bench Verified (N = 500), 72.0% vs 70.0% (k = 10)", 11, "bold")
    text(f"exact p in [{w.p_lower:.4f}, {w.p_upper:.3f}]  ->  {w.verdict};  m_crit = {w.m_crit}, phi* = {w.phi_star:.3f} "
         f"(max {w.phi_max:.3f});  SE {w.se_range_pp[0]:.2f}-{w.se_range_pp[1]:.2f} pp", 10, dy=0.045)

    text("Reference thresholds in percentage points (alpha = 0.05)", 13, "bold", dy=0.03)
    cols = ["Benchmark", "N", "exact 6/N", "mid-p 5/N", "Bonf. J=10", "avg@16", "guar .50", "guar .80", "guar .90"]
    xs = [0.06, 0.30, 0.37, 0.46, 0.55, 0.63, 0.72, 0.81, 0.90]
    for x, c in zip(xs, cols):
        ax.text(x, y, c, fontsize=8.5, fontweight="bold", color=MUTED, va="top")
    y -= 0.022
    for bm in s.all_benchmarks():
        N = bm.N
        row = [bm.name, str(N), pct(Fraction(100 * f.exact, N)), pct(Fraction(100 * f.mid, N)),
               pct(Fraction(100 * s.bonferroni_floor(10), N)), pct(Fraction(100 * f.exact, 16 * N)),
               *(f"{s.guarantee_threshold(N, p):.2f}" for p in (0.5, 0.8, 0.9))]
        for x, c in zip(xs, row):
            ax.text(x, y, c, fontsize=8.5, color=INK, va="top")
        y -= 0.02
    y -= 0.008
    text("avg@16: exact sign-flip floor with 16 runs per item. guar: R-invariant paired-t guarantee at mean accuracy .50/.80/.90", 7.5, color=MUTED, dy=0.04)

    text("Reporting checklist (paper, Section 8)", 13, "bold", dy=0.03)
    for line in (
        "1. R = 1: report (N, a, b) and one overlap count (n01 or n11). With marginals only, report the verdict,",
        "    the exact p-value range, the SE range and phi*.",
        "2. Never claim a single-run gain below 6/N.",
        "3. R > 1: report N, R and the paired item SD s_d; test over N items, not N*R runs.",
        "4. Gain power by adding items, not runs.",
    ):
        text(line, 10)
    y -= 0.02
    text("Check any claim:  pip install sixitem   then   sixitem 500 72.0 70.0", 10.5, "bold", dy=0.03)
    text(CITE, 9, color=MUTED, dy=0.02)
    text(_citation.TITLE, 8, color=MUTED)
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / "six_item_cheatsheet.pdf")
    fig.savefig(OUT / "six_item_cheatsheet.png", dpi=150)
    plt.close(fig)


def social_card() -> None:
    fig = plt.figure(figsize=(12, 6.3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    ax.text(0.06, 0.80, "The six-item rule", fontsize=54, fontweight="bold", color=INK, va="top")
    ax.text(0.06, 0.56, f"A single-run gain of fewer than {s.floors().exact} net items cannot be", fontsize=26, color=INK, va="top")
    ax.text(0.06, 0.47, "significant under an exact McNemar test, on any benchmark.", fontsize=26, color=INK, va="top")
    ax.text(0.06, 0.26, "Check a claim: https://mahmoudsajjadi.github.io/sixitem/calculator/", fontsize=22, color=C1, va="top")
    ax.text(0.06, 0.15, "pip install sixitem", fontsize=20, color=MUTED, va="top", family="DejaVu Sans Mono")
    fig.savefig(OUT / "social_card.png", dpi=100)
    plt.close(fig)


def sim_numbers() -> dict:
    path = ROOT.parent / "manuscript" / "sim_numbers.tex"
    if not path.exists():
        return {}
    return {k: float(v) for k, v in re.findall(r"\\newcommand\{\\(\w+)\}\{([\d.]+)\}", path.read_text(encoding="utf-8"))}


def figure_pack() -> None:
    pack = OUT / "figures"
    pack.mkdir(parents=True, exist_ok=True)
    r = s.check_counts(500, 360, 350)
    ms = list(range(r.m_max + 1))
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    ax.plot(ms, [s.p_exact(r.k, m) for m in ms], color=C1, lw=2.5, label="exact McNemar")
    ax.plot(ms, [s.p_midp(r.k, m) for m in ms], color=C2, lw=2, ls="--", label="mid-p")
    ax.axhline(0.05, color=CRIT, lw=1, ls=":")
    ax.text(r.m_max, 0.07, "alpha = 0.05", ha="right", color=MUTED)
    ax.set_xlabel("unobserved items B wins and A loses (m)")
    ax.set_ylabel("p-value")
    ax.set_title("72.0% vs 70.0% on 500 items: p depends on the hidden overlap", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(pack / "fig1c_simplified.png")
    plt.close(fig)

    sim = sim_numbers()
    if sim:
        Rs = [1, 4, 16, 64]
        fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
        for N, key, col in ((30, "Thirty", C1), (198, "OneNineEight", C2)):
            vals = [sim[f"simTwoPower{w}{key}"] for w in ("One", "Four", "Sixteen", "SixtyFour")]
            ax.plot(Rs, vals, marker="o", color=col, lw=2, label=f"N = {N}")
            ax.axhline(sim[f"simTwoPowerInf{key}"], color=col, ls=":", lw=1)
            ax.text(64, sim[f"simTwoPowerInf{key}"] + 1.5, f"R -> inf: {sim[f'simTwoPowerInf{key}']:.1f}%", ha="right", color=MUTED, fontsize=8)
        ax.set_xscale("log", base=2)
        ax.set_ylim(0, 105)
        ax.set_xlabel("runs per item R")
        ax.set_ylabel("item-level paired-t power (%)")
        ax.set_title("Add items, not runs (+5.0 pp, Design 2; values from the paper's simulation)", loc="left", fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(pack / "add_items_not_runs.png")
        plt.close(fig)
    else:
        print("manuscript/sim_numbers.tex not found; skipped add_items_not_runs.png")


if __name__ == "__main__":
    cheatsheet()
    social_card()
    figure_pack()
    print("wrote assets/six_item_cheatsheet.{pdf,png}, assets/social_card.png, assets/figures/*")
