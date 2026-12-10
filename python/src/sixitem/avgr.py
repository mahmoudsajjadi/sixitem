# SPDX-License-Identifier: MIT
"""Repeated runs (avg@R) and bounded scores (pass@kappa).

Implements Corollary 4 (sign-flip floor), Theorem 2(a) (paired-t grid floor),
Theorem 2(b) (R-invariant guarantee) and Corollary 5 (pass@kappa lattice floor).
The Student-t quantile is computed with the standard library (``_special.t_quantile``)
and verified against SciPy in the tests.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional

from . import _special as sp
from .core import _check_alpha, _check_int, min_k


def t_crit(N: int, alpha: float = 0.05) -> float:
    """Two-sided critical value ``c_{N,alpha} = t_{N-1, 1-alpha/2}``."""
    N = _check_int("N", N, 2)
    return sp.t_quantile(1.0 - _check_alpha(alpha) / 2.0, N - 1)


@dataclass(frozen=True)
class GridFloor:
    """Minimum integer net count ``K`` and the matching avg@R gain floor."""

    N: int
    R: int
    alpha: float
    K: Optional[int]
    delta_pp: Optional[float]
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def signflip_floor(N: int, R: int = 1, alpha: float = 0.05) -> GridFloor:
    """Exact item-level sign-flip floor (Corollary 4).

    Rejection needs ``N >= K*`` and ``|Delta| >= K* / (N R)`` with ``K* = ceil(log2(2/alpha))``.
    """
    N = _check_int("N", N, 1)
    R = _check_int("R", R, 1)
    alpha = _check_alpha(alpha)
    K = min_k(alpha, "exact")
    if N < K:
        return GridFloor(N, R, alpha, None, None, f"N < {K}: no sign-flip rejection is possible")
    return GridFloor(N, R, alpha, K, 100.0 * K / (N * R))


def t_grid_floor(N: int, R: int = 1, alpha: float = 0.05) -> GridFloor:
    """Paired-t grid floor ``K_t(N, alpha) = ceil(c^2 N / (N - 1 + c^2))`` (Theorem 2(a)).

    ``K_t(N, 0.05) = 4`` for every ``N >= 5``. For ``N`` in {2, 3, 4} a finite-``s_d``
    rejection requires ``K >= N``.
    """
    N = _check_int("N", N, 2)
    R = _check_int("R", R, 1)
    alpha = _check_alpha(alpha)
    c = t_crit(N, alpha)
    Kt = math.ceil(c * c * N / (N - 1 + c * c) - 1e-12)
    if Kt >= N:
        return GridFloor(N, R, alpha, None, None, "a finite-s_d rejection requires K >= N")
    return GridFloor(N, R, alpha, Kt, 100.0 * Kt / (N * R))


def guarantee_threshold(N: int, pbar: float, alpha: float = 0.05) -> float:
    """R-invariant worst-case paired-t guarantee ``Delta^t_guar(N, pbar)`` in pp (Theorem 2(b)).

    ``c sqrt(2 min(pbar, 1 - pbar) / (N - 1 + c^2))`` with ``c = t_{N-1, 1-alpha/2}``.
    """
    if not 0.0 <= pbar <= 1.0:
        raise ValueError("pbar must lie in [0, 1]")
    c = t_crit(N, alpha)
    return 100.0 * c * math.sqrt(2.0 * min(pbar, 1.0 - pbar) / (N - 1 + c * c))


@dataclass(frozen=True)
class AvgCheck:
    """Summary verdict for an avg@R comparison reported without a paired SD."""

    N: int
    R: int
    delta_pp: float
    pbar: float
    alpha: float
    signflip_floor_pp: Optional[float]
    t_floor_pp: Optional[float]
    guarantee_pp: float
    verdict: str  # "below grid floor" | "guaranteed by Theorem 2b" | "undetermined without paired SD"
    on_grid: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def check_avg(N: int, R: int, delta: float, pbar: float, alpha: float = 0.05) -> AvgCheck:
    """Classify an avg@R gain ``delta`` (in percentage points) with pooled mean ``pbar``.

    - "below grid floor": ``|delta| < K*_ex / (N R)``; no exact sign-flip rejection exists.
    - "guaranteed by Theorem 2b": ``|delta| >= Delta^t_guar``; every configuration rejects
      under the item-level paired t-test (when ``s_d > 0``).
    - otherwise "undetermined without paired SD".
    """
    N = _check_int("N", N, 2)
    R = _check_int("R", R, 1)
    sf = signflip_floor(N, R, alpha)
    tf = t_grid_floor(N, R, alpha)
    g = guarantee_threshold(N, pbar, alpha)
    mag = abs(float(delta))
    # Is some integer K = N R |Delta| within one-decimal print rounding (0.05 pp) of delta?
    nearest = round(N * R * mag / 100.0)
    on_grid = abs(100.0 * nearest / (N * R) - mag) <= 0.05 + 1e-9
    if sf.delta_pp is None or mag < sf.delta_pp - 1e-12:
        verdict = "below grid floor"
    elif mag >= g:
        verdict = "guaranteed by Theorem 2b"
    else:
        verdict = "undetermined without paired SD"
    return AvgCheck(
        N, R, float(delta), pbar, _check_alpha(alpha), sf.delta_pp, tf.delta_pp, g, verdict, on_grid
    )


def passk_lattice_floor(N: int, R: int, kappa: int, alpha: float = 0.05) -> float:
    """Sign-flip floor for unbiased pass@kappa scores, in pp (Corollary 5(i)).

    Scores lie on the lattice ``C(R, kappa)^{-1} Z``, so rejection needs
    ``|Delta| >= K*_ex / (N C(R, kappa))``.
    """
    N = _check_int("N", N, 1)
    R = _check_int("R", R, 1)
    kappa = _check_int("kappa", kappa, 1)
    if kappa > R:
        raise ValueError("kappa must be <= R")
    K = min_k(_check_alpha(alpha), "exact")
    return 100.0 * K / (N * math.comb(R, kappa))
