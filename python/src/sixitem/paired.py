# SPDX-License-Identifier: MIT
"""Exact paired tests when item-level vectors are available.

Use these instead of the marginal bounds whenever per-item results exist; the
``compare`` CLI prints both so users can see what the marginals alone implied.
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .core import Result, _check_alpha, check_counts, p_exact


def _binary(name: str, x: Sequence[Any]) -> List[int]:
    out = []
    for v in x:
        if v in (0, 1, True, False):
            out.append(int(v))
        else:
            raise ValueError(f"{name} must be binary (0/1), got {v!r}")
    return out


@dataclass(frozen=True)
class PairedTable:
    """Observed paired 2x2 table and its exact McNemar p-value."""

    N: int
    n11: int
    n10: int
    n01: int
    n00: int
    a: int
    b: int
    p_exact: float
    phi: Optional[float]

    @property
    def k(self) -> int:
        return self.n10 - self.n01

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["k"] = self.k
        return d


def exact_mcnemar(u: Sequence[Any], v: Sequence[Any]) -> PairedTable:
    """Exact two-sided McNemar test on binary vectors ``u`` (system A) and ``v`` (system B)."""
    U, V = _binary("u", u), _binary("v", v)
    if len(U) != len(V):
        raise ValueError("u and v must have the same length")
    if not U:
        raise ValueError("vectors are empty")
    n11 = sum(1 for x, y in zip(U, V) if x and y)
    n10 = sum(1 for x, y in zip(U, V) if x and not y)
    n01 = sum(1 for x, y in zip(U, V) if y and not x)
    n00 = len(U) - n11 - n10 - n01
    hi, lo = max(n10, n01), min(n10, n01)
    p = p_exact(hi - lo, lo)
    N = len(U)
    a, b = n11 + n10, n11 + n01
    denom = a * (N - a) * b * (N - b)
    phi = (N * n11 - a * b) / math.sqrt(denom) if denom > 0 else None
    return PairedTable(N, n11, n10, n01, n00, a, b, p, phi)


@dataclass(frozen=True)
class PairedAvg:
    """Item-level paired comparison of per-item scores in [0, 1] (avg@R, pass@kappa, ...)."""

    N: int
    delta: float
    s_d: float
    n_nonzero: int
    p_signflip: float
    signflip_method: str  # "exact-lattice" | "exact-enumeration" | "monte-carlo"
    mc_draws: Optional[int]
    p_ttest: Optional[float]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _lattice(diffs: Sequence[float]) -> Optional[List[int]]:
    """Return integer multiples ``q_i`` with ``d_i = q_i / L`` if the d_i lie on a small lattice."""
    fr = [Fraction(x).limit_denominator(10_000) for x in diffs]
    if any(abs(float(f) - x) > 1e-12 for f, x in zip(fr, diffs)):
        return None
    L = 1
    for f in fr:
        L = L * f.denominator // math.gcd(L, f.denominator)
        if L > 10_000:
            return None
    return [int(f * L) for f in fr]


def _signflip_lattice(q: Sequence[int]) -> float:
    """Exact two-sided sign-flip p-value for integer differences by dynamic programming."""
    total = sum(q)
    counts: Dict[int, int] = {0: 1}
    for x in q:
        if x == 0:
            counts = {s: 2 * c for s, c in counts.items()}
            continue
        nxt: Dict[int, int] = {}
        for s, c in counts.items():
            nxt[s + x] = nxt.get(s + x, 0) + c
            nxt[s - x] = nxt.get(s - x, 0) + c
        counts = nxt
        if len(counts) > 2_000_000:
            raise MemoryError("lattice too large")
    hits = sum(c for s, c in counts.items() if abs(s) >= abs(total))
    return hits / (1 << len(q))


def paired_avg(
    X: Sequence[float], Y: Sequence[float], mc_draws: int = 200_000, seed: int = 20261124
) -> PairedAvg:
    """Paired comparison of per-item averages ``X_i, Y_i`` in [0, 1].

    The two-sided exact sign-flip p-value is computed exactly by dynamic programming
    when the differences lie on a lattice (avg@R, pass@kappa), by enumeration when at
    most 22 differences are nonzero, and otherwise by Monte Carlo with a fixed seed
    (the number of draws is reported). The paired t-test needs SciPy and is ``None``
    without it.
    """
    if len(X) != len(Y):
        raise ValueError("X and Y must have the same length")
    N = len(X)
    if N < 2:
        raise ValueError("need at least two items")
    for v in list(X) + list(Y):
        if not 0.0 <= float(v) <= 1.0:
            raise ValueError("scores must lie in [0, 1]")
    d = [float(x) - float(y) for x, y in zip(X, Y)]
    delta = sum(d) / N
    s_d = math.sqrt(sum((x - delta) ** 2 for x in d) / (N - 1))
    nz = [x for x in d if x != 0.0]
    obs = abs(sum(d))
    method, draws = "exact-lattice", None
    q = _lattice(nz)
    p_sf: float
    try:
        if q is None:
            raise MemoryError
        p_sf = _signflip_lattice(q)
    except MemoryError:
        if len(nz) <= 22:
            method = "exact-enumeration"
            hits = 0
            n = len(nz)
            for mask in range(1 << n):
                s = sum(-x if (mask >> i) & 1 else x for i, x in enumerate(nz))
                hits += abs(s) >= obs - 1e-12
            p_sf = hits / (1 << n)
        else:
            method, draws = "monte-carlo", mc_draws
            rng = random.Random(seed)
            hits = 0
            for _ in range(mc_draws):
                s = sum(x if rng.random() < 0.5 else -x for x in nz)
                hits += abs(s) >= obs - 1e-12
            p_sf = (hits + 1) / (mc_draws + 1)
    p_t: Optional[float] = None
    try:
        from scipy import stats  # type: ignore[import-untyped]

        if s_d > 0:
            t = math.sqrt(N) * delta / s_d
            p_t = float(2 * stats.t.sf(abs(t), N - 1))
    except ImportError:
        p_t = None
    return PairedAvg(N, 100.0 * delta, 100.0 * s_d, len(nz), p_sf, method, draws, p_t)


@dataclass(frozen=True)
class BoundsVsTruth:
    """Marginal-only bounds next to the true paired p-value (Audit A construction)."""

    table: PairedTable
    marginal: Result
    inside: bool

    def to_dict(self) -> Dict[str, Any]:
        return {"table": self.table.to_dict(), "marginal": self.marginal.to_dict(), "inside": self.inside}


def bounds_vs_truth(u: Sequence[Any], v: Sequence[Any], alpha: float = 0.05) -> BoundsVsTruth:
    """Compute the marginal-only bounds for the better-scoring direction and check the truth.

    Raises ``AssertionError`` if the true exact p-value falls outside the marginal
    bounds, which would indicate a bug (Corollary 2 guarantees it lies inside).
    """
    alpha = _check_alpha(alpha)
    t = exact_mcnemar(u, v)
    hi, lo = (t.a, t.b) if t.a >= t.b else (t.b, t.a)
    marg = check_counts(t.N, hi, lo, alpha=alpha)
    if hi == lo:
        inside = True
    else:
        inside = marg.p_lower - 1e-15 <= t.p_exact <= marg.p_upper + 1e-15
    if not inside:
        raise AssertionError(f"true p {t.p_exact} outside [{marg.p_lower}, {marg.p_upper}]")
    return BoundsVsTruth(t, marg, inside)


def table_from_counts(n11: int, n10: int, n01: int, n00: int) -> Tuple[List[int], List[int]]:
    """Build binary vectors realising a given 2x2 table (testing helper)."""
    u = [1] * n11 + [1] * n10 + [0] * n01 + [0] * n00
    v = [1] * n11 + [0] * n10 + [1] * n01 + [0] * n00
    return u, v
