# SPDX-License-Identifier: MIT
"""Item-level correlation, tipping-point correlation and correlation-constrained bounds.

Implements Proposition 2(2)-(3) (``phi(m)`` and ``phi*``) and Proposition 3
(correlation-constrained partial identification).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional

from .core import _check_alpha, _p_fn, _validate_counts, check_counts, m_crit, min_k

_TOL = 1e-12


def phi_of_m(N: int, a: int, b: int, m: int) -> Optional[float]:
    """Item-level Pearson correlation at ``m`` reverse wins (eq. 12).

    ``phi(m) = (b (N - a) - N m) / sqrt(a (N - a) b (N - b))``, decreasing and affine
    in ``m``. Returns ``None`` when a margin is degenerate (zero variance).
    """
    N, a, b = _validate_counts(N, a, b)
    denom = a * (N - a) * b * (N - b)
    if denom <= 0:
        return None
    return (b * (N - a) - N * m) / math.sqrt(denom)


def phi_star(N: int, a: int, b: int, alpha: float = 0.05, test: str = "exact") -> Optional[float]:
    """Tipping-point correlation ``phi* = phi(m_crit)`` (Proposition 2(3)).

    Defined for Undetermined claims; returns ``None`` otherwise.
    """
    r = check_counts(N, a, b, alpha=alpha, test=test)
    return r.phi_star


def _m_at_phi(N: int, a: int, b: int, phi: float) -> float:
    """Real-valued ``m`` with ``phi(m) = phi`` (inverse of eq. 12)."""
    return (b * (N - a) - phi * math.sqrt(a * (N - a) * b * (N - b))) / N


@dataclass(frozen=True)
class ConstrainedRange:
    """Correlation-constrained reverse-win range and p-value bounds (Proposition 3)."""

    N: int
    a: int
    b: int
    k: int
    phi_lo: float
    phi_hi: float
    m_lo: int
    m_hi: int
    m_crit: int
    compatible: bool
    p_lower: Optional[float]
    p_upper: Optional[float]
    status: str  # "Impossible under cap" | "Undetermined" | "Guaranteed under bounds" | "Incompatible" | "Impossible"

    @property
    def possible(self) -> bool:
        """Whether significance is attainable under the correlation bounds."""
        return self.status in ("Undetermined", "Guaranteed under bounds")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def constrained_range(
    N: int,
    a: int,
    b: int,
    phi_lo: float = -1.0,
    phi_hi: float = 1.0,
    alpha: float = 0.05,
    test: str = "exact",
) -> ConstrainedRange:
    """Sharp p-value range when ``phi`` is known to lie in ``[phi_lo, phi_hi]`` (Proposition 3).

    ``m_lo = max(0, ceil(b - N(p_A p_B + phi_hi sigma)))`` and
    ``m_hi = min(m_max, floor(b - N(p_A p_B + phi_lo sigma)))``.
    """
    N, a, b = _validate_counts(N, a, b)
    alpha = _check_alpha(alpha)
    if phi_lo > phi_hi:
        raise ValueError("phi_lo must not exceed phi_hi")
    k = a - b
    p = _p_fn(test)
    if k <= 0:
        return ConstrainedRange(N, a, b, k, phi_lo, phi_hi, 0, 0, -1, True, 1.0, 1.0, "Impossible")
    mmax = min(b, N - a)
    mc = m_crit(k, alpha, test)
    if mmax == 0 or a * (N - a) * b * (N - b) == 0:
        # Degenerate margins: phi undefined, table point-identified (Remark 1).
        pv = p(k, 0)
        st = "Guaranteed under bounds" if pv <= alpha else "Impossible under cap"
        return ConstrainedRange(N, a, b, k, phi_lo, phi_hi, 0, 0, mc, True, pv, pv, st)
    m_lo = max(0, math.ceil(_m_at_phi(N, a, b, phi_hi) - _TOL))
    m_hi = min(mmax, math.floor(_m_at_phi(N, a, b, phi_lo) + _TOL))
    if m_lo > m_hi:
        return ConstrainedRange(N, a, b, k, phi_lo, phi_hi, m_lo, m_hi, mc, False, None, None, "Incompatible")
    p_lo, p_hi = p(k, m_lo), p(k, m_hi)
    if p_lo > alpha:
        status = "Impossible under cap"
    elif p_hi <= alpha:
        status = "Guaranteed under bounds"
    else:
        status = "Undetermined"
    return ConstrainedRange(N, a, b, k, phi_lo, phi_hi, m_lo, m_hi, mc, True, p_lo, p_hi, status)


@dataclass(frozen=True)
class MinKUnderCap:
    """Smallest net gain that can be significant under an upper correlation cap."""

    N: int
    b: int
    p_B: float
    phi_cap: float
    k_min: Optional[int]
    delta_min_pp: Optional[float]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def min_k_under_cap(
    N: int, p_B: float, phi_cap: float, alpha: float = 0.05, test: str = "exact"
) -> MinKUnderCap:
    """Smallest net gain ``k`` significant under ``phi <= phi_cap`` (Proposition 3).

    The baseline count is ``b = round(N * p_B)`` using Python's ``round`` (the
    convention of the paper's supplementary code). For ``p_B = 0.70`` this gives
    ``k = 16`` at cap 0.75 on ``N = 500``.
    """
    alpha = _check_alpha(alpha)
    b = int(round(N * p_B))
    for k in range(min_k(alpha, test), N - b + 1):
        cr = constrained_range(N, b + k, b, phi_lo=-1.0, phi_hi=phi_cap, alpha=alpha, test=test)
        if cr.possible:
            return MinKUnderCap(N, b, p_B, phi_cap, k, 100.0 * k / N)
    return MinKUnderCap(N, b, p_B, phi_cap, None, None)
