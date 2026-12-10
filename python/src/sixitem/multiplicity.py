# SPDX-License-Identifier: MIT
"""Multiplicity floors (Theorem 1, eqs. 9-10) and minimum benchmark size (Corollary 3)."""

from __future__ import annotations

import math
from fractions import Fraction

from .core import _check_alpha, _check_int, min_k


def bonferroni_floor(J: int, alpha: float = 0.05) -> int:
    """Exact McNemar floor under Bonferroni across ``J`` comparisons, eq. (9).

    ``ceil(log2(2J / alpha))``: 9 for ``J = 10``, 12 for ``J = 100``, 15 for ``J = 595``.
    """
    J = _check_int("J", J, 1)
    alpha = _check_alpha(alpha)
    return min_k(alpha / J, "exact")


def holm_floor(J: int, r: int, alpha: float = 0.05) -> int:
    """Exact floor at Holm step ``r`` of ``J``, eq. (10): ``ceil(log2(2(J - r + 1) / alpha))``.

    Rank ``r`` refers to the true (unobserved) ordered p-values; rejecting it also
    requires all earlier step-down rejections.
    """
    J = _check_int("J", J, 1)
    r = _check_int("r", r, 1)
    if r > J:
        raise ValueError("r must be between 1 and J")
    alpha = _check_alpha(alpha)
    return min_k(alpha / (J - r + 1), "exact")


def n_min(delta: float, alpha: float = 0.05) -> int:
    """Minimum item count to possibly detect a single-run gain ``delta`` (Corollary 3).

    ``N_min = ceil(K*_ex(alpha) / delta)`` with ``delta`` a proportion (0.05 = 5 pp):
    120 for 0.05 and 60 for 0.10 at ``alpha = 0.05``.
    """
    if not 0 < float(delta) <= 1:
        raise ValueError("delta must be a proportion in (0, 1]")
    k = min_k(_check_alpha(alpha), "exact")
    exact = Fraction(str(delta)) if isinstance(delta, (float, str)) else Fraction(delta)
    return math.ceil(Fraction(k) / exact)
