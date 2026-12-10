# SPDX-License-Identifier: MIT
"""Suissa-Shuster exact unconditional Z-pooled McNemar p-value (Proposition 1).

Requires SciPy (``pip install sixitem[full]``). The nuisance supremum over
``pi in [0, 1]`` is evaluated on a 2,000-point grid with bounded Brent refinement
around the grid maximum, as described in Appendix B of the paper.
"""

from __future__ import annotations

import math
from typing import Any


def _require_scipy() -> Any:
    try:
        import numpy as np
        from scipy import optimize, stats  # type: ignore[import-untyped]
    except ImportError as exc:  # pragma: no cover - exercised only without SciPy
        raise ImportError("p_suissa_shuster needs SciPy: pip install sixitem[full]") from exc
    return np, optimize, stats


def p_suissa_shuster(k: int, m: int, N: int, grid_size: int = 2000) -> float:
    """Two-sided Suissa-Shuster p-value ``p_SS(k, m; N)``.

    Parameters
    ----------
    k, m : int
        Net gain and reverse wins of the observed table (``d = k + 2m <= N``).
    N : int
        Number of items.
    grid_size : int
        Grid points for the nuisance parameter ``pi``.
    """
    np, optimize, stats = _require_scipy()
    if k < 0 or m < 0 or N < 1 or k + 2 * m > N:
        raise ValueError("need k >= 0, m >= 0 and k + 2m <= N")
    if k == 0:
        return 1.0
    z_obs = k / math.sqrt(k + 2 * m)
    d_vals = np.arange(1, N + 1)
    tails = np.zeros(N, dtype=float)
    for idx, d in enumerate(d_vals):
        thresh = (d - z_obs * math.sqrt(d)) / 2.0
        if thresh >= 0:
            s_max = int(math.floor(thresh + 1e-12))
            tails[idx] = min(1.0, 2.0 * float(stats.binom.cdf(s_max, d, 0.5)))

    def value(pi: float) -> float:
        return float(np.dot(stats.binom.pmf(d_vals, N, pi), tails))

    grid = np.linspace(1.0 / grid_size, 1.0, grid_size)
    vals = np.array([value(float(x)) for x in grid])
    i = int(np.argmax(vals))
    best = float(vals[i])
    step = 1.0 / grid_size
    lo, hi = max(1e-12, float(grid[i]) - step), min(1.0, float(grid[i]) + step)
    res = optimize.minimize_scalar(lambda x: -value(float(x)), bounds=(lo, hi), method="bounded")
    if res.success:
        best = max(best, -float(res.fun))
    return min(1.0, best)
