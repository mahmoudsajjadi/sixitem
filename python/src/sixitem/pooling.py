# SPDX-License-Identifier: MIT
"""Pooling across benchmarks (Proposition 4): stratified McNemar and Fisher combination."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from . import _special as sp
from .core import _check_alpha, _p_fn, _validate_counts, verdict_from_bounds


@dataclass(frozen=True)
class PooledBounds:
    """Sharp bounds for the stratified pooled McNemar test (Proposition 4(1))."""

    J: int
    K: int
    L: int
    U: int
    p_lower: float
    p_upper: float
    verdict: str
    alpha: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _tables(benchmarks: Iterable[Sequence[int]]) -> List[Tuple[int, int, int]]:
    out = []
    for row in benchmarks:
        if len(row) != 3:
            raise ValueError("each benchmark must be (N, a, b)")
        out.append(_validate_counts(*row))
    if not out:
        raise ValueError("at least one benchmark is required")
    return out


def pooled_bounds(
    benchmarks: Iterable[Sequence[int]], alpha: float = 0.05, test: str = "exact"
) -> PooledBounds:
    """Pooled exact McNemar bounds ``[p_E(K, L), p_E(K, U)]`` across ``J`` benchmarks.

    ``K = sum k_j``, ``L = sum max(0, -k_j)``, ``U = sum min(b_j, N_j - a_j)``.
    Assumes (A3) jointly across the pooled discordant items.
    """
    alpha = _check_alpha(alpha)
    tabs = _tables(benchmarks)
    K = sum(a - b for _, a, b in tabs)
    L = sum(max(0, b - a) for _, a, b in tabs)
    U = sum(min(b, N - a) for N, a, b in tabs)
    if K <= 0:
        return PooledBounds(len(tabs), K, L, U, 1.0, 1.0, "Impossible", alpha)
    p = _p_fn(test)
    p_lo, p_hi = p(K, L), p(K, U)
    return PooledBounds(len(tabs), K, L, U, p_lo, p_hi, verdict_from_bounds(K, p_lo, p_hi, alpha), alpha)


def _one_sided(k: int, m: int) -> float:
    """One-sided exact p ``P(S_d >= n10)`` with ``n10 = k + m``, ``n01 = m``, ``d = k + 2m``."""
    d = k + 2 * m
    if d == 0:
        return 1.0
    # P(S_d >= k + m) = P(S_d <= m) by symmetry.
    return sp.binom_half_cdf(d, m)


@dataclass(frozen=True)
class FisherRange:
    """Sharp range of Fisher's combined statistic (Proposition 4(2))."""

    J: int
    T_min: float
    T_max: float
    p_lower: float  # chi-square(2J) tail at T_max (conservative reference)
    p_upper: float  # chi-square(2J) tail at T_min
    per_benchmark: Tuple[Tuple[float, float], ...]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def fisher_range(benchmarks: Iterable[Sequence[int]]) -> FisherRange:
    """Range of ``T_F = -2 sum ln p+_j`` over compatible tables, with chi-square(2J) tails.

    ``p+_j`` is the one-sided exact McNemar p-value for ``A > B``. It is monotone in
    the reverse-win count, so its range is attained at the feasible endpoints. The
    chi-square reference is conservative for discrete p-values. Uses the closed-form
    survival function for even degrees of freedom (no SciPy).
    """
    tabs = _tables(benchmarks)
    per = []
    t_min = t_max = 0.0
    for N, a, b in tabs:
        k = a - b
        m_lo, m_hi = max(0, -k), min(b, N - a)
        ends = (_one_sided(k, m_lo), _one_sided(k, m_hi))
        p_lo, p_hi = min(ends), max(ends)
        per.append((p_lo, p_hi))
        t_min += -2.0 * math.log(p_hi)
        t_max += -2.0 * math.log(max(p_lo, 1e-300))
    df = 2 * len(tabs)
    return FisherRange(
        len(tabs), t_min, t_max, sp.chi2_even_sf(t_max, df), sp.chi2_even_sf(t_min, df), tuple(per)
    )
