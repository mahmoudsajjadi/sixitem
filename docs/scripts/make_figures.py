# SPDX-License-Identifier: MIT
"""Regenerate the figures of the concept pages (docs/docs/img/*.svg) from the sixitem library.

Run from sixitem-release/: python docs/scripts/make_figures.py   (needs matplotlib)
Every plotted value is computed by the library; nothing is typed by hand.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python" / "src"))
import sixitem as s  # noqa: E402

OUT = ROOT / "docs" / "docs" / "img"
OUT.mkdir(parents=True, exist_ok=True)
C1, C2, C3 = "#2a78d6", "#eb6834", "#1baf7a"  # validated categorical slots 1-3 (dataviz reference palette)
INK, MUTED, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
CRIT = "#d03b3b"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "figure.facecolor": SURF, "axes.facecolor": SURF,
    "lines.linewidth": 2, "legend.frameon": False, "svg.fonttype": "none",
})


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUT / name, format="svg")
    plt.close(fig)
    print("wrote", name)


def fig_paired_table() -> None:
    r = s.check_counts(500, 360, 350)
    ms = list(range(r.m_max + 1))
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    ax.plot(ms, [s.p_exact(r.k, m) for m in ms], color=C1, label="exact McNemar p")
    ax.axhline(0.05, color=CRIT, ls="--", lw=1)
    ax.text(r.m_max, 0.065, "alpha = 0.05", ha="right", color=MUTED)
    ax.axvline(r.m_crit, color=MUTED, ls=":", lw=1)
    ax.text(r.m_crit + 2, 0.85, f"m_crit = {r.m_crit}", color=MUTED)
    ax.set_xlabel("unobserved reverse wins m (items B solves and A misses)")
    ax.set_ylabel("p-value")
    ax.set_title("Same marginals (360 vs 350 of 500), every compatible table", loc="left", color=INK, fontsize=10)
    save(fig, "paired_table.svg")


def guarantee_k(N: int, pbar: float) -> int:
    s2 = round(2 * N * pbar)
    for k in range(s.min_k(0.05), N + 1):
        a = (s2 + k) // 2
        b = a - k
        if b < 0 or a > N:
            continue
        if s.m_crit(k) >= min(b, N - a):
            return k
    return N


def fig_verdicts() -> None:
    Ns = [20, 30, 45, 60, 100, 164, 198, 300, 500, 800, 1319, 2000]
    floor = [600 / n for n in Ns]
    g50 = [100 * guarantee_k(n, 0.5) / n for n in Ns]
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    ax.fill_between(Ns, 0.1, floor, color=CRIT, alpha=0.10)
    ax.fill_between(Ns, g50, 100, color=C3, alpha=0.10)
    ax.plot(Ns, floor, color=CRIT, label="floor 6/N (below: Impossible)")
    ax.plot(Ns, g50, color=C3, label="guarantee, mean accuracy 0.5 (above: Guaranteed)")
    ax.set_xscale("log"), ax.set_yscale("log")
    ax.set_ylim(0.2, 80)
    ax.text(600, 3.0, "Undetermined", color=MUTED)
    ax.set_xlabel("items N (log scale)"), ax.set_ylabel("single-run gain (pp, log scale)")
    ax.legend(loc="lower left", fontsize=8)
    save(fig, "verdicts.svg")


def fig_phistar() -> None:
    fig, ax = plt.subplots(figsize=(6.2, 3.1))
    for N, col in ((500, C1), (198, C2), (60, C3)):
        b = round(0.7 * N)
        xs, ys = [], []
        for k in range(6, N - b + 1):
            r = s.check_counts(N, b + k, b)
            if r.verdict != "Undetermined":
                continue
            xs.append(100 * k / N)
            ys.append(r.phi_star)
        ax.plot(xs, ys, color=col, label=f"N = {N}")
        ax.text(xs[-1], ys[-1], f" N = {N}", color=MUTED, va="center", fontsize=8)
    ax.axhline(0.47, color=MUTED, ls=":", lw=1)
    ax.text(0.2, 0.49, "0.47 (SWE-bench Verified cross-family 90th pct.)", color=MUTED, fontsize=8)
    ax.set_xlim(0, 22)
    ax.set_xlabel("gain over a baseline at 70% (pp)"), ax.set_ylabel("tipping-point correlation phi*")
    save(fig, "phistar.svg")


def fig_rounding() -> None:
    rr = s.from_percentages(500, "61", "60")
    (al, ah), (bl, bh) = rr.box
    colors = {"Impossible": CRIT, "Undetermined": "#eda100", "Guaranteed": C3}
    fig, ax = plt.subplots(figsize=(5.0, 3.6))
    for v, col in colors.items():
        pts = [(p.a, p.b) for p in rr.pairs if p.verdict == v]
        if pts:
            ax.scatter([x for x, _ in pts], [y for _, y in pts], s=34, color=col, label=v, edgecolor=SURF, linewidth=1.5)
    ax.set_xlabel("a (count behind '61%')"), ax.set_ylabel("b (count behind '60%')")
    ax.set_title(f"N = 500, whole-percent print: {len(rr.pairs)} compatible pairs", loc="left", color=INK, fontsize=10)
    ax.legend(loc="upper left", fontsize=8, bbox_to_anchor=(1, 1))
    save(fig, "rounding.svg")


def fig_avgr() -> None:
    Rs = [1, 2, 4, 8, 16, 32, 64]
    fig, ax = plt.subplots(figsize=(6.2, 3.1))
    for N, col in ((30, C1), (198, C2)):
        ax.plot(Rs, [s.signflip_floor(N, R).delta_pp for R in Rs], color=col, ls="--", label=f"sign-flip floor, N = {N}")
        g = s.guarantee_threshold(N, 0.5)
        ax.plot(Rs, [g] * len(Rs), color=col, label=f"guarantee, N = {N}")
    ax.set_xscale("log", base=2), ax.set_yscale("log")
    ax.set_xlabel("runs per item R"), ax.set_ylabel("gain (pp, log scale)")
    ax.legend(fontsize=8, loc="lower left")
    save(fig, "avg_r.svg")


def fig_passk() -> None:
    Rs = list(range(1, 17))
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    for kappa, col in ((1, C1), (4, C2)):
        xs = [R for R in Rs if R >= kappa]
        ax.plot(xs, [s.passk_lattice_floor(30, R, kappa) for R in xs], color=col, marker="o", ms=4, label=f"pass@{kappa}, N = 30")
    ax.set_yscale("log")
    ax.set_xlabel("samples per item R"), ax.set_ylabel("sign-flip floor (pp, log scale)")
    ax.legend(fontsize=8)
    save(fig, "passk.svg")


def fig_multiplicity() -> None:
    Js = [1, 2, 5, 10, 20, 50, 100, 200, 595, 1000]
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    ax.step(Js, [s.bonferroni_floor(J) for J in Js], where="post", color=C1)
    for J in (10, 100, 595):
        ax.annotate(f"J = {J}: k >= {s.bonferroni_floor(J)}", (J, s.bonferroni_floor(J)), textcoords="offset points",
                    xytext=(4, -12), color=MUTED, fontsize=8)
    ax.set_xscale("log")
    ax.set_xlabel("comparisons J (Bonferroni)"), ax.set_ylabel("minimum net items k")
    save(fig, "multiplicity.svg")


def fig_pooling() -> None:
    Js = list(range(1, 9))
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    ax.plot(Js, [s.pooled_bounds([(100, 50, 47)] * J).p_lower for J in Js], color=C1, marker="o", ms=4, label="stratified pooled McNemar (two-sided), best case")
    ax.plot(Js, [s.fisher_range([(100, 50, 47)] * J).p_lower for J in Js], color=C2, marker="o", ms=4, label="Fisher combination of one-sided p, best case")
    ax.axhline(0.05, color=CRIT, ls="--", lw=1)
    ax.set_yscale("log")
    ax.set_xlabel("benchmarks J, each with k = 3 net items"), ax.set_ylabel("smallest attainable p")
    ax.legend(fontsize=8)
    save(fig, "pooling.svg")


def fig_design() -> None:
    from sixitem.design import n_for_power

    deltas = [2.0, 3.0, 4.0, 5.0, 7.5, 10.0]
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    cols = {0.0: C1, 0.3: C2, 0.47: C3, 0.66: "#eda100", 0.75: "#6250d6"}
    for phi, col in cols.items():
        ns = [n_for_power(d, 0.70, phi, 0.8) for d in deltas]
        ax.plot(deltas, ns, color=col, marker="o", ms=3.5, label=f"phi = {phi:g}")
    ax.plot(deltas, [s.n_min(d / 100) for d in deltas], color=MUTED, ls="--", lw=1.2, label="floor (not Impossible)")
    ax.set_xscale("log"), ax.set_yscale("log")
    ax.set_xticks(deltas, [f"{d:g}" for d in deltas])
    ax.set_xlabel("target gain over a 70% baseline (pp)"), ax.set_ylabel("items N for 80% power (log)")
    ax.legend(fontsize=7.5, loc="upper right")
    save(fig, "design.svg")


if __name__ == "__main__":
    for f in (fig_design, fig_paired_table, fig_verdicts, fig_phistar, fig_rounding, fig_avgr, fig_passk, fig_multiplicity, fig_pooling):
        f()
