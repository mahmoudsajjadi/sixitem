# SPDX-License-Identifier: MIT
"""Exact, mid-p and asymptotic McNemar bounds from marginal accuracies.

Notation follows the paper: two systems A and B on the same ``N`` items, ``a`` and
``b`` items correct, net gain ``k = a - b``, unobserved reverse wins ``m = n01`` in
``{0, ..., m_max}`` with ``m_max = min(b, N - a)``, and discordant count ``d = k + 2m``.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from functools import lru_cache
from typing import Any, Callable, Dict, Optional, Tuple

from . import _special as sp

TESTS = ("exact", "midp", "asymptotic", "asymptotic-cc")
VERDICTS = ("Impossible", "Undetermined", "Guaranteed")


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def _check_int(name: str, value: Any, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        else:
            raise ValueError(f"{name} must be an integer count, got {value!r}")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")
    return int(value)


def _check_alpha(alpha: float) -> float:
    try:
        alpha = float(alpha)
    except (TypeError, ValueError):
        raise ValueError(f"alpha must be a number in (0, 1), got {alpha!r}") from None
    if not 0.0 < alpha < 1.0:
        raise ValueError(f"alpha must lie strictly between 0 and 1, got {alpha}")
    return alpha


def _check_test(test: str) -> str:
    aliases = {"mid-p": "midp", "mid_p": "midp", "asymp": "asymptotic", "cc": "asymptotic-cc"}
    test = aliases.get(test, test)
    if test not in TESTS:
        raise ValueError(f"test must be one of {TESTS}, got {test!r}")
    return test


def _check_km(k: int, m: int) -> Tuple[int, int]:
    k = _check_int("k", k, 0)
    m = _check_int("m", m, 0)
    return k, m


# ---------------------------------------------------------------------------
# p-value functions of (k, m)  -- equations (2) and (3) of the paper
# ---------------------------------------------------------------------------


def p_exact(k: int, m: int) -> float:
    """Two-sided exact conditional McNemar p-value ``p_E(k, m)``.

    ``p_E(k, m) = 2 P(Bin(k + 2m, 1/2) <= m)``, capped at 1 (paper eq. 2).

    Parameters
    ----------
    k : int
        Net gain ``n10 - n01 >= 0``.
    m : int
        Reverse wins ``n01 >= 0``.

    Returns
    -------
    float
        The p-value. Exact integer arithmetic for ``k + 2m <= 20000``.
    """
    k, m = _check_km(k, m)
    d = k + 2 * m
    if d == 0:
        return 1.0
    return min(1.0, 2.0 * sp.binom_half_cdf(d, m))


def p_exact_fraction(k: int, m: int) -> Fraction:
    """Exact rational value of ``p_E(k, m)`` (for proofs and tests)."""
    k, m = _check_km(k, m)
    d = k + 2 * m
    if d == 0:
        return Fraction(1)
    return min(Fraction(1), 2 * sp.binom_half_cdf_fraction(d, m))


def p_midp(k: int, m: int) -> float:
    """Two-sided mid-p McNemar value ``p_M(k, m) = p_E(k, m) - P(Bin(k+2m,1/2) = m)`` (eq. 2)."""
    k, m = _check_km(k, m)
    d = k + 2 * m
    if d == 0 or k == 0:
        return 1.0
    return max(0.0, p_exact(k, m) - sp.binom_half_pmf(d, m))


def p_asymptotic(k: int, m: int, cc: bool = False) -> float:
    """Asymptotic McNemar p-value from the chi-square(1) tail (eq. 3).

    ``X^2_U = k^2 / (k + 2m)``; with ``cc=True``, ``X^2_CC = (k - 1)^2 / (k + 2m)``.
    """
    k, m = _check_km(k, m)
    d = k + 2 * m
    if d == 0:
        return 1.0
    num = (k - 1) ** 2 if cc else k * k
    if cc and k <= 1:
        return 1.0
    return sp.chi2_1_sf(num / d)


def p_value(k: int, m: int, test: str = "exact") -> float:
    """Dispatch to the p-value function named by ``test``."""
    test = _check_test(test)
    if test == "exact":
        return p_exact(k, m)
    if test == "midp":
        return p_midp(k, m)
    if test == "asymptotic":
        return p_asymptotic(k, m, cc=False)
    return p_asymptotic(k, m, cc=True)


@lru_cache(maxsize=1 << 16)
def _p_cached(k: int, m: int, test: str) -> float:
    return p_value(k, m, test)


def _p_fn(test: str) -> Callable[[int, int], float]:
    test = _check_test(test)
    return lambda k, m: _p_cached(k, m, test)


@lru_cache(maxsize=1 << 14)
def _m_crit_cached(k: int, alpha: float, test: str) -> int:
    p = _p_fn(test)
    if k == 0 or p(k, 0) > alpha:
        return -1
    lo, hi = 0, 1
    while p(k, hi) <= alpha:
        lo, hi = hi, hi * 2
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if p(k, mid) <= alpha:
            lo = mid
        else:
            hi = mid
    return lo


# ---------------------------------------------------------------------------
# Feasible region and thresholds
# ---------------------------------------------------------------------------


def m_max(N: int, a: int, b: int) -> int:
    """Largest feasible reverse-win count, eq. (1): ``min(b, N - a)`` after orienting ``a >= b``."""
    N, a, b = _validate_counts(N, a, b)
    hi, lo = (a, b) if a >= b else (b, a)
    return min(lo, N - hi)


def m_crit(k: int, alpha: float = 0.05, test: str = "exact") -> int:
    """Maximum allowable reverse wins ``m_crit(k, alpha)`` (Proposition 2).

    The largest ``m >= 0`` with ``p(k, m) <= alpha``, or ``-1`` if even ``m = 0`` fails.
    Uses exponential bracketing and binary search, valid by monotonicity in ``m``
    (Lemma 1 and Corollary 1).
    """
    return _m_crit_cached(_check_int("k", k, 0), _check_alpha(alpha), _check_test(test))


@dataclass(frozen=True)
class Floors:
    """Minimum net wins for a possible rejection (Theorem 1)."""

    alpha: float
    exact: int
    mid: int
    U: int
    CC: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def min_k(alpha: float = 0.05, test: str = "exact") -> int:
    """Smallest ``k`` with ``p(k, 0) <= alpha`` (the floor ``K*`` for ``test``)."""
    alpha = _check_alpha(alpha)
    p = _p_fn(test)
    k = 1
    while p(k, 0) > alpha:
        k += 1
    return k


def floors(alpha: float = 0.05) -> Floors:
    """Return the four impossibility floors of Theorem 1 at level ``alpha``.

    At ``alpha = 0.05`` these are exact 6, mid-p 5, uncorrected 4, continuity-corrected 6.
    """
    alpha = _check_alpha(alpha)
    return Floors(
        alpha=alpha,
        exact=min_k(alpha, "exact"),
        mid=min_k(alpha, "midp"),
        U=min_k(alpha, "asymptotic"),
        CC=min_k(alpha, "asymptotic-cc"),
    )


# ---------------------------------------------------------------------------
# Correlation helpers needed by check_counts
# ---------------------------------------------------------------------------


def _phi(N: int, a: int, b: int, m: int) -> Optional[float]:
    """Item-level Pearson correlation at reverse wins ``m`` (eq. 12); None if undefined."""
    denom = a * (N - a) * b * (N - b)
    if denom <= 0:
        return None
    return (b * (N - a) - N * m) / math.sqrt(denom)


def se_range(N: int, k: int, mmax: int) -> Tuple[float, float]:
    """Sharp range of the plug-in paired standard error (Corollary 6), in proportion units."""
    if N < 2:
        raise ValueError("N must be >= 2 for a standard error")
    k = abs(k)
    lo = math.sqrt(max(0.0, k - k * k / N) / (N * (N - 1)))
    hi = math.sqrt(max(0.0, k + 2 * mmax - k * k / N) / (N * (N - 1)))
    return lo, hi


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Result:
    """Verdict and bounds for a directional claim ``A > B`` from counts (Definition 1)."""

    N: int
    a: int
    b: int
    k: int
    direction: str
    m_max: int
    p_lower: float
    p_upper: float
    verdict: str
    m_crit: int
    phi_star: Optional[float]
    phi_max: Optional[float]
    phi_min: Optional[float]
    se_range_pp: Optional[Tuple[float, float]]
    wald_width_range_pp: Optional[Tuple[float, float]]
    test: str
    alpha: float
    notes: Tuple[str, ...] = field(default_factory=tuple)

    @property
    def delta_pp(self) -> float:
        """Point difference ``100 (a - b) / N`` in percentage points."""
        return 100.0 * self.k / self.N

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["notes"] = list(self.notes)
        for key in ("se_range_pp", "wald_width_range_pp"):
            if d[key] is not None:
                d[key] = list(d[key])
        d["delta_pp"] = self.delta_pp
        return d


def _validate_counts(N: Any, a: Any, b: Any) -> Tuple[int, int, int]:
    N = _check_int("N", N, 1)
    a = _check_int("a", a, 0)
    b = _check_int("b", b, 0)
    if a > N:
        raise ValueError(f"a = {a} exceeds N = {N}; pass counts, or use --percent for percentages")
    if b > N:
        raise ValueError(f"b = {b} exceeds N = {N}; pass counts, or use --percent for percentages")
    return N, a, b


def verdict_from_bounds(k: int, p_lower: float, p_upper: float, alpha: float) -> str:
    """Three-verdict partition of Definition 1."""
    if k <= 0 or p_lower > alpha:
        return "Impossible"
    if p_upper <= alpha:
        return "Guaranteed"
    return "Undetermined"


def _core(N: int, a: int, b: int, alpha: float, test: str) -> Result:
    """Directional result for ``A > B`` when ``a >= b`` (no reverse-direction note)."""
    k = a - b
    mmax = min(b, N - a)
    p = _p_fn(test)
    notes = []
    if k <= 0:
        p_lo = p_hi = 1.0
        mc = -1
    else:
        p_lo = p(k, 0)
        p_hi = p(k, mmax)
        mc = m_crit(k, alpha, test)
    verdict = verdict_from_bounds(k, p_lo, p_hi, alpha)
    phi_max = _phi(N, a, b, 0)
    phi_min = _phi(N, a, b, mmax)
    phi_star = _phi(N, a, b, mc) if verdict == "Undetermined" else None
    if mmax == 0 and k >= 1:
        notes.append(
            "Point-identified table (a = N or b = 0): p = 2^(1-k) exactly; "
            "item correlation is undefined (Remark 1)."
        )
    if k == 1 and test in ("exact", "asymptotic-cc"):
        notes.append("k = 1: the exact and continuity-corrected p-values equal 1 for every table.")
    se: Optional[Tuple[float, float]] = None
    wald: Optional[Tuple[float, float]] = None
    if N >= 2:
        lo, hi = se_range(N, k, mmax)
        se = (100.0 * lo, 100.0 * hi)
        z = sp.normal_quantile(1.0 - alpha / 2.0)
        wald = (2 * z * se[0], 2 * z * se[1])
    return Result(
        N=N,
        a=a,
        b=b,
        k=k,
        direction="A>B",
        m_max=mmax,
        p_lower=p_lo,
        p_upper=p_hi,
        verdict=verdict,
        m_crit=mc,
        phi_star=phi_star,
        phi_max=phi_max,
        phi_min=phi_min,
        se_range_pp=se,
        wald_width_range_pp=wald,
        test=test,
        alpha=alpha,
        notes=tuple(notes),
    )


def check_counts(N: int, a: int, b: int, alpha: float = 0.05, test: str = "exact") -> Result:
    """Classify the directional claim "A outperforms B" from integer counts.

    Implements Corollary 2 (sharp bounds), Definition 1 (verdicts), Proposition 2
    (``m_crit`` and ``phi*``) and Corollary 6 (standard-error range).

    Parameters
    ----------
    N : int
        Number of common items.
    a, b : int
        Items solved by A and by B.
    alpha : float
        Two-sided significance level.
    test : {"exact", "midp", "asymptotic", "asymptotic-cc"}
        McNemar variant.

    Returns
    -------
    Result
        Frozen dataclass with verdict, ``[p_lower, p_upper]``, ``m_crit``, ``phi*`` and more.

    Examples
    --------
    >>> r = check_counts(500, 360, 350)
    >>> r.verdict, r.m_crit, round(r.phi_star, 3)
    ('Undetermined', 5, 0.904)
    """
    N, a, b = _validate_counts(N, a, b)
    alpha = _check_alpha(alpha)
    test = _check_test(test)
    if a >= b:
        return _core(N, a, b, alpha, test)
    # Scores favour B: the claim A > B is Impossible; describe the reverse claim in a note.
    rev = _core(N, b, a, alpha, test)
    res = _core(N, a, b, alpha, test)
    note = (
        f"Scores favour B (k = {a - b}). The claim A > B is Impossible; "
        f"the reverse claim B > A is {rev.verdict} with exact p in "
        f"[{rev.p_lower:.4g}, {rev.p_upper:.4g}]."
    )
    # The feasible table set, correlation range and SE range are symmetric in A and B.
    shared = {
        key: getattr(rev, key)
        for key in ("m_max", "phi_max", "phi_min", "se_range_pp", "wald_width_range_pp")
    }
    return Result(**{**res.__dict__, **shared, "notes": res.notes + (note,)})
