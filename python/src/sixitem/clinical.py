# SPDX-License-Identifier: MIT
"""Paired diagnostic-accuracy comparisons from published sensitivity and specificity (EXPERIMENTAL).

Not yet validated for clinical use: patient-level clustering, repeated measurements, verification
bias and non-inferiority margins are not handled (see docs/clinical.md).

Two tests applied to the same subjects give paired results. Sensitivity is a paired
comparison among the n_pos diseased subjects, specificity among the n_neg healthy subjects; each
is a 2x2 table that marginal reports leave unidentified, so the six-item bounds apply to each
stratum separately. This module reports, for "test A is better than test B":

- the unadjusted verdict per stratum (exact McNemar, two-sided alpha);
- Holm-adjusted verdicts for the two strata (J = 2), when either improvement is claimed;
- the joint verdict for "better on both", an intersection-union test that needs no adjustment
  (both strata must be significant at alpha).

The marginal problem in paired clinical comparisons is also studied, with different tools, by
Alve et al. (medRxiv, 2026); this module is complementary.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional, Tuple, Union

from .core import Result, _check_alpha
from .rounding import RoundedResult

Score = Union[int, str, float]


def _stratum(n: int, a: Score, b: Score, alpha: float) -> Union[Result, RoundedResult]:
    from . import check

    return check(n, a, b, alpha=alpha)


@dataclass(frozen=True)
class DiagnosticComparison:
    """Verdicts for comparing two diagnostic tests on the same subjects."""

    alpha: float
    sensitivity: Union[Result, RoundedResult]
    specificity: Union[Result, RoundedResult]
    sensitivity_holm: str
    specificity_holm: str
    both_better: str

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["sensitivity"] = self.sensitivity.to_dict()
        d["specificity"] = self.specificity.to_dict()
        return d


def _bounds(r: Union[Result, RoundedResult]) -> Tuple[Optional[float], Optional[float]]:
    if r.verdict == "Infeasible":
        return None, None
    return r.p_lower, r.p_upper


def _holm_two(r: Union[Result, RoundedResult], other: Union[Result, RoundedResult], alpha: float) -> str:
    """Holm verdict for one of two hypotheses, valid over every compatible pair of tables."""
    lo, hi = _bounds(r)
    olo, ohi = _bounds(other)
    if lo is None or hi is None:
        return "Infeasible"
    if r.verdict == "Impossible":
        return "Impossible"
    other_first_never = olo is None or olo > alpha / 2 or other.verdict == "Impossible"
    if lo > alpha or (lo > alpha / 2 and other_first_never):
        return "Impossible"
    other_always_first = ohi is not None and other.verdict != "Impossible" and ohi <= alpha / 2
    if hi <= alpha / 2 or (hi <= alpha and other_always_first):
        return "Guaranteed"
    return "Undetermined"


def _both(r1: Union[Result, RoundedResult], r2: Union[Result, RoundedResult]) -> str:
    vs = {r1.verdict, r2.verdict}
    if "Infeasible" in vs:
        return "Infeasible"
    if "Impossible" in vs:
        return "Impossible"
    if vs == {"Guaranteed"}:
        return "Guaranteed"
    return "Undetermined"


def check_diagnostic(
    n_pos: int, sens_a: Score, sens_b: Score, n_neg: int, spec_a: Score, spec_b: Score, alpha: float = 0.05
) -> DiagnosticComparison:
    """Compare tests A and B from sensitivity (n_pos diseased) and specificity (n_neg healthy).

    Scores are counts (integers) or printed percentages (strings such as "91.2").

    Examples
    --------
    >>> c = check_diagnostic(120, 110, 104, 380, 342, 338)   # synthetic counts
    >>> c.sensitivity.verdict, c.specificity.verdict, c.both_better
    ('Undetermined', 'Impossible', 'Impossible')
    """
    alpha = _check_alpha(alpha)
    se = _stratum(n_pos, sens_a, sens_b, alpha)
    sp = _stratum(n_neg, spec_a, spec_b, alpha)
    return DiagnosticComparison(
        alpha, se, sp, _holm_two(se, sp, alpha), _holm_two(sp, se, alpha), _both(se, sp)
    )
