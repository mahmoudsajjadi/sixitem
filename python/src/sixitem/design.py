# SPDX-License-Identifier: MIT
"""Benchmark design: how many items does a target gain need?

Builds on Theorem 1 / Corollary 4 (floors), Theorem 2(b) (R-invariant guarantee) and the cell
probabilities implied by eq. (12): for accuracies ``p_a, p_b`` and item correlation ``phi``,

    p11 = p_a p_b + phi * sqrt(p_a (1 - p_a) p_b (1 - p_b)),
    p10 = p_a - p11,  p01 = p_b - p11,  p00 = 1 - p_a - p_b + p11.

Exact power of the exact McNemar test for the directional claim A > B sums over the number of
discordant items ``D ~ Bin(N, p10 + p01)``; given ``D = d`` the reverse wins are
``Bin(d, p01 / (p10 + p01))`` and the test rejects iff ``n01 <= r_d`` (the p-value increases
with ``n01`` at fixed ``d``).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence

from . import _special as sp
from .avgr import guarantee_threshold
from .core import _check_alpha, _check_int, _p_fn, min_k


@dataclass(frozen=True)
class Cells:
    """Cell probabilities of the paired 2x2 table."""

    p11: float
    p10: float
    p01: float
    p00: float

    def to_dict(self) -> Dict[str, float]:
        return asdict(self)


def cell_probabilities(p_a: float, p_b: float, phi: float) -> Cells:
    """Cell probabilities from marginal accuracies and item correlation (inverse of eq. 12).

    Raises ``ValueError`` when ``phi`` violates the Frechet-Hoeffding bounds
    ``max(0, p_a + p_b - 1) <= p11 <= min(p_a, p_b)``.
    """
    for name, v in (("p_a", p_a), ("p_b", p_b)):
        if not 0.0 < v < 1.0:
            raise ValueError(f"{name} must lie strictly between 0 and 1, got {v}")
    if not -1.0 <= phi <= 1.0:
        raise ValueError("phi must lie in [-1, 1]")
    sigma = math.sqrt(p_a * (1 - p_a) * p_b * (1 - p_b))
    p11 = p_a * p_b + phi * sigma
    lo, hi = max(0.0, p_a + p_b - 1.0), min(p_a, p_b)
    if p11 < lo - 1e-12 or p11 > hi + 1e-12:
        phi_lo = (lo - p_a * p_b) / sigma
        phi_hi = (hi - p_a * p_b) / sigma
        raise ValueError(
            f"phi = {phi} is infeasible for p_a = {p_a}, p_b = {p_b}: "
            f"the Frechet bounds allow phi in [{phi_lo:.4f}, {phi_hi:.4f}]"
        )
    p11 = min(max(p11, lo), hi)
    return Cells(p11, p_a - p11, p_b - p11, 1.0 - p_a - p_b + p11)


def n_required_floor(delta_pp: float, alpha: float = 0.05, R: int = 1) -> int:
    """Smallest N for which a gain of ``delta_pp`` is not Impossible (Theorem 1, Corollary 4).

    The gain must reach ``K*_ex / (N R)``, so ``N = ceil(100 K* / (delta_pp R))``; for R = 1
    this is ``N_min`` of Corollary 3.
    """
    if delta_pp <= 0:
        raise ValueError("delta_pp must be positive")
    R = _check_int("R", R, 1)
    K = min_k(_check_alpha(alpha), "exact")
    n = math.ceil(100.0 * K / (delta_pp * R) - 1e-9)
    return max(n, K)


def n_required_guaranteed(delta_pp: float, pbar: float, alpha: float = 0.05) -> int:
    """Smallest N with ``Delta^t_guar(N, pbar) <= delta_pp`` (Theorem 2(b); decreasing in N)."""
    if delta_pp <= 0:
        raise ValueError("delta_pp must be positive")
    if not 0.0 < pbar < 1.0:
        raise ValueError("pbar must lie strictly between 0 and 1")
    alpha = _check_alpha(alpha)
    lo, hi = 2, 4
    while guarantee_threshold(hi, pbar, alpha) > delta_pp:
        lo, hi = hi, hi * 2
        if hi > 10**9:
            raise ValueError("delta too small")
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if guarantee_threshold(mid, pbar, alpha) <= delta_pp:
            hi = mid
        else:
            lo = mid
    return hi if guarantee_threshold(lo, pbar, alpha) > delta_pp else lo


def _binom_cdf(r: int, d: int, theta: float) -> float:
    """P(Bin(d, theta) <= r) via the regularized incomplete beta."""
    if r < 0:
        return 0.0
    if r >= d:
        return 1.0
    if theta <= 0.0:
        return 1.0
    if theta >= 1.0:
        return 0.0
    return sp.betainc_reg(d - r, r + 1, 1.0 - theta)


def _log_binom_pmf(n: int, k: int, q: float) -> float:
    if q <= 0.0:
        return 0.0 if k == 0 else -math.inf
    if q >= 1.0:
        return 0.0 if k == n else -math.inf
    return (
        math.lgamma(n + 1)
        - math.lgamma(k + 1)
        - math.lgamma(n - k + 1)
        + k * math.log(q)
        + (n - k) * math.log1p(-q)
    )


_R_CACHE: Dict[Any, List[int]] = {}


def _p_design(test: str) -> Any:
    """p-value function for the rejection boundary: exact integers for d <= 1000, else log space.

    The log-space path has relative error ~1e-14, far below any gap that matters for p <= alpha.
    """
    p = _p_fn(test)
    if test != "exact":
        return p

    def fast(k: int, m: int) -> float:
        d = k + 2 * m
        if d <= 1000:
            return p(k, m)
        return min(1.0, 2.0 * math.exp(sp.log_binom_half_cdf(d, m)))

    return fast


def rejection_bounds(N: int, alpha: float = 0.05, test: str = "exact") -> List[int]:
    """``r_d`` for d = 0..N: the largest n01 with p(d - 2 n01, n01) <= alpha and d - 2 n01 >= 1 (or -1).

    At fixed d the p-value increases with n01 (k falls and m rises), so the rejection region is
    ``n01 <= r_d``; ``r_d`` is nondecreasing in d. Results are cached and extended on demand.
    """
    key = (_check_alpha(alpha), test)
    out = _R_CACHE.setdefault(key, [])
    if len(out) > N:
        return out[: N + 1]
    p = _p_design(test)
    r = out[-1] if out else -1
    for d in range(len(out), N + 1):
        cand = r
        while cand + 1 <= (d - 1) // 2 and p(d - 2 * (cand + 1), cand + 1) <= alpha:
            cand += 1
        out.append(cand)
        r = cand
    return out[: N + 1]


@dataclass(frozen=True)
class Power:
    """Exact power of the exact McNemar test for the directional claim A > B."""

    N: int
    p_a: float
    p_b: float
    phi: float
    alpha: float
    power: float
    cells: Cells

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


def mcnemar_power(
    N: int, p_a: float, p_b: float, phi: float, alpha: float = 0.05, test: str = "exact"
) -> float:
    """Exact power of the McNemar test for "A > B" at true accuracies ``p_a, p_b`` and correlation ``phi``.

    Sum over ``d`` of ``P(D = d) P(n01 <= r_d | d)``; terms with ``P(D = d) < 1e-17`` relative
    to the mode are skipped.
    """
    N = _check_int("N", N, 1)
    alpha = _check_alpha(alpha)
    c = cell_probabilities(p_a, p_b, phi)
    q = c.p10 + c.p01
    if q <= 0.0:
        return 0.0
    theta = c.p01 / q
    r = rejection_bounds(N, alpha, test)
    mode = min(N, max(0, int(math.floor((N + 1) * q))))
    log_mode = _log_binom_pmf(N, mode, q)
    total = 0.0
    for d in range(N + 1):
        if r[d] < 0:
            continue
        lp = _log_binom_pmf(N, d, q)
        if lp - log_mode < -40.0:
            continue
        total += math.exp(lp) * _binom_cdf(r[d], d, theta)
    return min(1.0, total)


def n_for_power(
    delta_pp: float, p_b: float, phi: float, power: float = 0.8, alpha: float = 0.05, n_max: int = 200_000
) -> Optional[int]:
    """Smallest N (found by bracketing and bisection, then checked downward) with power >= target.

    Power is not exactly monotone in N because the test is discrete, so the bisection result is
    refined by scanning down while the power criterion still holds (at most 200 steps).
    Returns ``None`` if ``n_max`` is not enough.
    """
    if not 0.0 < power < 1.0:
        raise ValueError("power must lie in (0, 1)")
    p_a = p_b + delta_pp / 100.0
    cell_probabilities(p_a, p_b, phi)  # validate early

    def ok(n: int) -> bool:
        return mcnemar_power(n, p_a, p_b, phi, alpha) >= power

    lo, hi = min_k(alpha, "exact") - 1, max(16, min_k(alpha, "exact"))
    while not ok(hi):
        lo, hi = hi, hi * 2
        if hi > n_max:
            return None
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ok(mid):
            hi = mid
        else:
            lo = mid
    n = hi
    for _ in range(200):
        if n - 1 >= 1 and ok(n - 1):
            n -= 1
        else:
            break
    return n


def power_curve(
    Ns: Sequence[int], p_a: float, p_b: float, phis: Sequence[float], alpha: float = 0.05
) -> List[Dict[str, float]]:
    """Table of exact power over ``Ns`` x ``phis`` (rows: N, phi, power)."""
    return [{"N": n, "phi": f, "power": mcnemar_power(n, p_a, p_b, f, alpha)} for f in phis for n in Ns]


@dataclass(frozen=True)
class DesignReport:
    """Summary printed by ``sixitem design``."""

    delta_pp: float
    p_b: float
    phi: float
    power: float
    alpha: float
    n_floor: int
    n_guaranteed: int
    n_power: Optional[int]
    n_power_phi0: Optional[int]
    n_power_phi075: Optional[int]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def design(delta_pp: float, p_b: float, phi: float, power: float = 0.8, alpha: float = 0.05) -> DesignReport:
    """Required N under ``phi`` and under phi = 0 and 0.75, plus floor and guarantee N."""
    pbar = p_b + delta_pp / 200.0

    def safe(f: float) -> Optional[int]:
        try:
            return n_for_power(delta_pp, p_b, f, power, alpha)
        except ValueError:
            return None

    return DesignReport(
        delta_pp,
        p_b,
        phi,
        power,
        alpha,
        n_required_floor(delta_pp, alpha),
        n_required_guaranteed(delta_pp, pbar, alpha),
        n_for_power(delta_pp, p_b, phi, power, alpha),
        safe(0.0),
        safe(0.75),
    )
