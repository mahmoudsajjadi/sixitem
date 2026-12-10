# SPDX-License-Identifier: MIT
"""Adjacent-rank audit of a leaderboard reported as marginal scores."""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from ._parse import as_count, score_mode
from .core import _check_alpha, check_counts
from .report import fmt_p
from .rounding import from_percentages, parse_percent

Row = Tuple[str, Union[str, int, float]]


@dataclass(frozen=True)
class AdjacentPair:
    """One adjacent comparison: the higher-ranked model versus the next one."""

    rank: int
    model_a: str
    score_a: str
    model_b: str
    score_b: str
    k: str
    verdict: str
    p_lower: Optional[float]
    p_upper: Optional[float]


@dataclass(frozen=True)
class LeaderboardAudit:
    """Result of :func:`audit_leaderboard`."""

    N: int
    alpha: float
    J: Optional[int]
    alpha_eff: float
    pairs: Tuple[AdjacentPair, ...]
    counts: Dict[str, int] = field(default_factory=dict)

    @property
    def summary(self) -> str:
        n = len(self.pairs)
        imp = self.counts.get("Impossible", 0)
        parts = ", ".join(f"{v} {k}" for k, v in self.counts.items() if v)
        mult = f" (Bonferroni over J = {self.J}, alpha = {self.alpha_eff:.3g})" if self.J else ""
        return f"{imp} of {n} adjacent gaps are Impossible at alpha = {self.alpha:g}{mult}. [{parts}]"

    def to_markdown(self) -> str:
        head = (
            f"## Adjacent-rank audit (N = {self.N})\n\n{self.summary}\n\n"
            "| Rank | Model | Score | Next | Score | k | Verdict | p range |\n"
            "|---:|---|---:|---|---:|---:|---|---|\n"
        )
        rows = []
        for p in self.pairs:
            pr = "" if p.p_lower is None else f"[{fmt_p(p.p_lower)}, {fmt_p(p.p_upper or 1.0)}]"
            rows.append(
                f"| {p.rank} | {p.model_a} | {p.score_a} | {p.model_b} | {p.score_b} | {p.k} | {p.verdict} | {pr} |"
            )
        foot = "\n\nVerdicts from the six-item rule (`sixitem leaderboard`). Cite: `sixitem cite`.\n"
        return head + "\n".join(rows) + foot

    def to_html(self) -> str:
        esc = html.escape
        rows = "".join(
            f"<tr><td>{p.rank}</td><td>{esc(p.model_a)}</td><td>{esc(p.score_a)}</td>"
            f"<td>{esc(p.model_b)}</td><td>{esc(p.score_b)}</td><td>{esc(p.k)}</td>"
            f"<td>{esc(p.verdict)}</td></tr>"
            for p in self.pairs
        )
        return (
            f"<h2>Adjacent-rank audit (N = {self.N})</h2><p>{esc(self.summary)}</p>"
            "<table><thead><tr><th>Rank</th><th>Model</th><th>Score</th><th>Next</th>"
            f"<th>Score</th><th>k</th><th>Verdict</th></tr></thead><tbody>{rows}</tbody></table>"
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "N": self.N,
            "alpha": self.alpha,
            "J": self.J,
            "alpha_eff": self.alpha_eff,
            "summary": self.summary,
            "counts": dict(self.counts),
            "pairs": [p.__dict__ for p in self.pairs],
        }


def audit_leaderboard(
    rows: Sequence[Row],
    N: int,
    alpha: float = 0.05,
    J: Optional[Union[int, str]] = None,
    counts: bool = False,
    percent: bool = False,
    test: str = "exact",
) -> LeaderboardAudit:
    """Classify every adjacent pair of a leaderboard (sorted by score, descending).

    Parameters
    ----------
    rows : sequence of (model, score)
        Scores as counts or printed percentages (strings keep their decimals).
    N : int
        Items per model (all models must share the same items).
    J : int or "auto", optional
        Apply a Bonferroni correction over ``J`` comparisons; ``"auto"`` uses the
        number of adjacent pairs.
    """
    alpha = _check_alpha(alpha)
    if len(rows) < 2:
        raise ValueError("need at least two models")
    mode = score_mode([s for _, s in rows], counts=counts, percent=percent)
    if mode == "counts":
        keyed = [(name, s, Fraction(as_count(s), N)) for name, s in rows]
    else:
        keyed = [(name, s, parse_percent(s)[0]) for name, s in rows]
    keyed.sort(key=lambda t: t[2], reverse=True)
    n_pairs = len(keyed) - 1
    j_val: Optional[int] = n_pairs if J == "auto" else (int(J) if J is not None else None)
    alpha_eff = alpha / j_val if j_val else alpha
    pairs: List[AdjacentPair] = []
    tally: Dict[str, int] = {}
    for i in range(n_pairs):
        (na, sa, _), (nb, sb, _) = keyed[i], keyed[i + 1]
        lo: Optional[float]
        hi: Optional[float]
        if mode == "counts":
            r = check_counts(N, as_count(sa), as_count(sb), alpha=alpha_eff, test=test)
            k, v, lo, hi = str(r.k), r.verdict, r.p_lower, r.p_upper
        else:
            rr = from_percentages(N, str(sa), str(sb), alpha=alpha_eff, test=test)
            v, lo, hi = rr.verdict, rr.p_lower, rr.p_upper
            if rr.result is not None:
                k = str(rr.result.k)
            elif rr.box is not None:
                (al, ah), (bl, bh) = rr.box
                k = f"{al - bh}..{ah - bl}"
            else:
                k = "n/a"
        tally[v] = tally.get(v, 0) + 1
        pairs.append(AdjacentPair(i + 1, na, str(sa), nb, str(sb), k, v, lo, hi))
    order = ["Impossible", "Infeasible", "Rounding-sensitive", "Undetermined", "Guaranteed"]
    counts_sorted = {key: tally[key] for key in order if key in tally}
    return LeaderboardAudit(N, alpha, j_val, alpha_eff, tuple(pairs), counts_sorted)
