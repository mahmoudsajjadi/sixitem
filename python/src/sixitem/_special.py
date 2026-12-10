# SPDX-License-Identifier: MIT
"""Special functions implemented with the standard library only.

These are internal helpers. Every function here is cross-checked against SciPy in
``tests/test_special.py`` when SciPy is installed.
"""

from __future__ import annotations

import math
from fractions import Fraction
from statistics import NormalDist

#: Discordant-pair count up to which binomial tails are summed in exact integer arithmetic.
EXACT_D_MAX = 20_000

_LN2 = math.log(2.0)


def binom_half_cdf_fraction(d: int, m: int) -> Fraction:
    """Return ``P(Bin(d, 1/2) <= m)`` as an exact fraction."""
    if d < 0:
        raise ValueError("d must be nonnegative")
    if m < 0:
        return Fraction(0)
    if m >= d:
        return Fraction(1)
    return Fraction(_binom_cumsum_int(d, m), 1 << d)


def _binom_cumsum_int(d: int, m: int) -> int:
    """Return ``sum_{j=0}^{m} C(d, j)`` as an exact integer (``0 <= m < d``)."""
    c = math.comb(d, m)
    total = c
    for j in range(m, 0, -1):
        c = c * j // (d - j + 1)
        total += c
    return total


def binom_half_cdf(d: int, m: int) -> float:
    """Return ``P(Bin(d, 1/2) <= m)`` as a float.

    Exact integer arithmetic is used for ``d <= EXACT_D_MAX``; above that the sum is
    evaluated in log space with ``math.lgamma`` (relative error well below 1e-12).
    """
    if m < 0:
        return 0.0
    if m >= d:
        return 1.0
    if d <= EXACT_D_MAX:
        return _binom_cumsum_int(d, m) / (1 << d)
    return math.exp(log_binom_half_cdf(d, m))


def log_binom_half_cdf(d: int, m: int) -> float:
    """Return ``log P(Bin(d, 1/2) <= m)`` by a log-space sum from ``j = m`` downwards."""
    if m < 0:
        return -math.inf
    if m >= d:
        return 0.0
    if 2 * m >= d:
        # Upper half: P(S <= m) = 1 - P(S <= d - m - 1), and d - m - 1 lies below d / 2.
        return math.log1p(-math.exp(log_binom_half_cdf(d, d - m - 1)))
    log_top = log_binom_half_pmf(d, m)
    # Terms decrease below the mode; accumulate ratios t_j / t_m.
    total = 1.0
    ratio = 1.0
    for j in range(m, 0, -1):
        ratio *= j / (d - j + 1)
        total += ratio
        if ratio < 1e-18 * total:
            break
    return log_top + math.log(total)


_LN_SQRT_2PI = 0.5 * math.log(2.0 * math.pi)


def _stirlerr(n: float) -> float:
    """``log(n!) - log(sqrt(2 pi n) (n/e)^n)`` (Loader 2000, saddle-point binomial)."""
    if n <= 15.0:
        return math.lgamma(n + 1.0) - (n + 0.5) * math.log(n) + n - _LN_SQRT_2PI
    nn = n * n
    s0, s1, s2, s3, s4 = 1 / 12, 1 / 360, 1 / 1260, 1 / 1680, 1 / 1188
    if n > 500:
        return (s0 - s1 / nn) / n
    if n > 80:
        return (s0 - (s1 - s2 / nn) / nn) / n
    if n > 35:
        return (s0 - (s1 - (s2 - s3 / nn) / nn) / nn) / n
    return (s0 - (s1 - (s2 - (s3 - s4 / nn) / nn) / nn) / nn) / n


def _bd0(x: float, mu: float) -> float:
    """Deviance term ``x log(x / mu) + mu - x``, computed stably when ``x`` is near ``mu``."""
    if abs(x - mu) < 0.1 * (x + mu):
        v = (x - mu) / (x + mu)
        s = (x - mu) * v
        ej = 2.0 * x * v
        v2 = v * v
        for j in range(1, 1000):
            ej *= v2
            s1 = s + ej / (2 * j + 1)
            if s1 == s:
                return s1
            s = s1
        return s
    return x * math.log(x / mu) + mu - x


def log_binom_half_pmf(d: int, j: int) -> float:
    """``log P(Bin(d, 1/2) = j)`` with relative accuracy near machine precision for large ``d``."""
    if j < 0 or j > d:
        return -math.inf
    if j == 0 or j == d:
        return -d * _LN2
    half = d / 2.0
    return (
        _stirlerr(d)
        - _stirlerr(j)
        - _stirlerr(d - j)
        - _bd0(j, half)
        - _bd0(d - j, half)
        + 0.5 * math.log(d / (2.0 * math.pi * j * (d - j)))
    )


def binom_half_pmf(d: int, j: int) -> float:
    """Return ``P(Bin(d, 1/2) = j)``."""
    if j < 0 or j > d:
        return 0.0
    if d <= EXACT_D_MAX:
        return math.comb(d, j) / (1 << d)
    return math.exp(log_binom_half_pmf(d, j))


def chi2_1_sf(x: float) -> float:
    """Survival function of the chi-square distribution with one degree of freedom."""
    if x <= 0:
        return 1.0
    return math.erfc(math.sqrt(x / 2.0))


def chi2_1_quantile(q: float) -> float:
    """Return the ``q`` quantile of chi-square(1) via the normal quantile."""
    z = NormalDist().inv_cdf(0.5 + q / 2.0)
    return z * z


def chi2_even_sf(x: float, df: int) -> float:
    """Closed-form survival function of chi-square with even degrees of freedom ``df = 2J``.

    ``P(X > x) = exp(-x/2) * sum_{i<J} (x/2)^i / i!``.
    """
    if df <= 0 or df % 2:
        raise ValueError("df must be a positive even integer")
    if x <= 0:
        return 1.0
    half = x / 2.0
    term = 1.0
    total = 1.0
    for i in range(1, df // 2):
        term *= half / i
        total += term
    return min(1.0, math.exp(-half) * total)


def normal_quantile(q: float) -> float:
    """Standard normal quantile."""
    return NormalDist().inv_cdf(q)


# ---------------------------------------------------------------------------
# Student t distribution (regularized incomplete beta by Lentz continued fraction)
# ---------------------------------------------------------------------------


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the regularized incomplete beta (modified Lentz)."""
    tiny = 1e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 10_000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-16:
            break
    return h


def betainc_reg(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta function ``I_x(a, b)``."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    ln_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    front = math.exp(ln_front)
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_sf(t: float, df: float) -> float:
    """Upper tail ``P(T > t)`` of Student's t with ``df`` degrees of freedom."""
    if t == 0:
        return 0.5
    x = df / (df + t * t)
    tail = 0.5 * betainc_reg(df / 2.0, 0.5, x)
    return tail if t > 0 else 1.0 - tail


def t_quantile(q: float, df: float) -> float:
    """Return the ``q`` quantile of Student's t (``0.5 < q < 1`` handled directly).

    Bisection on the survival function to relative precision ~1e-14. Verified
    against ``scipy.stats.t.ppf`` in the test suite.
    """
    if not 0.0 < q < 1.0:
        raise ValueError("q must lie in (0, 1)")
    if df <= 0:
        raise ValueError("df must be positive")
    if q == 0.5:
        return 0.0
    if q < 0.5:
        return -t_quantile(1.0 - q, df)
    target = 1.0 - q
    lo, hi = 0.0, 1.0
    while t_sf(hi, df) > target:
        lo = hi
        hi *= 2.0
        if hi > 1e12:
            break
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_sf(mid, df) > target:
            lo = mid
        else:
            hi = mid
        if hi - lo <= 1e-15 * max(1.0, hi):
            break
    return 0.5 * (lo + hi)
