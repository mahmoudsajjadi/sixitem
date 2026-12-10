# SPDX-License-Identifier: MIT
"""sixitem: what reported accuracies can and cannot say about paired significance.

Quick start::

    >>> import sixitem
    >>> r = sixitem.check(500, "72.0", "70.0")   # printed percentages
    >>> r.verdict
    'Undetermined'
    >>> sixitem.check_counts(500, 360, 350).m_crit
    5
"""

from __future__ import annotations

from typing import Optional, Union

from ._citation import apa, bibtex
from ._version import __version__
from .avgr import (
    check_avg,
    guarantee_threshold,
    passk_lattice_floor,
    signflip_floor,
    t_crit,
    t_grid_floor,
)
from .benchmarks import all_benchmarks, get_benchmark
from .clinical import check_diagnostic
from .core import (
    Floors,
    Result,
    check_counts,
    floors,
    m_crit,
    m_max,
    min_k,
    p_asymptotic,
    p_exact,
    p_exact_fraction,
    p_midp,
    p_value,
)
from .correlation import constrained_range, min_k_under_cap, phi_of_m, phi_star
from .design import (
    cell_probabilities,
    mcnemar_power,
    n_for_power,
    n_required_floor,
    n_required_guaranteed,
    power_curve,
)
from .leaderboard import audit_leaderboard
from .multiplicity import bonferroni_floor, holm_floor, n_min
from .paired import bounds_vs_truth, exact_mcnemar, paired_avg
from .pooling import fisher_range, pooled_bounds
from .report import to_badge_svg, to_json, to_latex_sentence, to_markdown, to_text
from .rounding import RoundedResult, from_percentages

Score = Union[str, float, int]


def check(
    N: int,
    score_a: Score,
    score_b: Score,
    alpha: float = 0.05,
    test: str = "exact",
    counts: Optional[bool] = None,
) -> Union[Result, RoundedResult]:
    """Check "A outperforms B" from two scores on ``N`` items.

    Integers are read as counts and strings or floats as printed percentages,
    unless ``counts`` is given explicitly.
    """
    if counts is None:
        counts = isinstance(score_a, int) and isinstance(score_b, int)
    if counts:
        return check_counts(N, int(score_a), int(score_b), alpha=alpha, test=test)
    return from_percentages(N, score_a, score_b, alpha=alpha, test=test)


__all__ = [
    "Floors",
    "Result",
    "RoundedResult",
    "__version__",
    "all_benchmarks",
    "apa",
    "audit_leaderboard",
    "bibtex",
    "bonferroni_floor",
    "bounds_vs_truth",
    "cell_probabilities",
    "check",
    "check_avg",
    "check_counts",
    "check_diagnostic",
    "constrained_range",
    "exact_mcnemar",
    "fisher_range",
    "floors",
    "from_percentages",
    "get_benchmark",
    "guarantee_threshold",
    "holm_floor",
    "m_crit",
    "m_max",
    "mcnemar_power",
    "min_k",
    "min_k_under_cap",
    "n_for_power",
    "n_min",
    "n_required_floor",
    "n_required_guaranteed",
    "p_asymptotic",
    "p_exact",
    "p_exact_fraction",
    "p_midp",
    "p_value",
    "paired_avg",
    "passk_lattice_floor",
    "phi_of_m",
    "phi_star",
    "pooled_bounds",
    "power_curve",
    "signflip_floor",
    "t_crit",
    "t_grid_floor",
    "to_badge_svg",
    "to_json",
    "to_latex_sentence",
    "to_markdown",
    "to_text",
]
