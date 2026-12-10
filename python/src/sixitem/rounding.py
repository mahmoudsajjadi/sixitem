# SPDX-License-Identifier: MIT
"""Rounding-robust classification of printed percentages (Proposition 5, eq. 18).

All arithmetic on printed values is exact (``fractions.Fraction`` built from the
decimal string), so "72.0" and 72.0 are both read as exactly 72.0 % with one decimal.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Optional, Tuple, Union

from .core import Result, _check_alpha, _check_int, _check_test, check_counts

Number = Union[str, float, int]


def parse_percent(value: Number, decimals: Optional[int] = None) -> Tuple[Fraction, int]:
    """Return ``(proportion, decimals)`` for a printed percentage.

    Strings keep their printed decimals ("72.0" -> 1 decimal). Floats are read through
    ``repr`` (72.0 -> 1 decimal); integers have 0 decimals unless ``decimals`` is given.
    """
    if isinstance(value, bool):
        raise ValueError("percentage must be a number or string")
    s = value.strip().rstrip("%").strip() if isinstance(value, str) else repr(value)
    if "e" in s.lower():
        raise ValueError(f"cannot read printed percentage {value!r}; write it as a decimal")
    try:
        frac = Fraction(s)
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"cannot parse percentage {value!r}") from None
    if not 0 <= frac <= 100:
        raise ValueError(f"percentage must lie in [0, 100], got {value!r}")
    inferred = len(s.split(".", 1)[1]) if "." in s else 0
    if decimals is None:
        decimals = inferred
    elif decimals < 0:
        raise ValueError("decimals must be >= 0")
    return frac / 100, decimals


def half_width(decimals: int) -> Fraction:
    """Rounding half-width ``h = 0.5 * 10^-l / 100`` in proportion units."""
    return Fraction(1, 2 * 10**decimals * 100)


def count_box(N: int, r: Fraction, decimals: int) -> Tuple[int, int]:
    """Counts compatible with rounding: ``[ceil(N max(0, r-h)), floor(N min(1, r+h))]`` (eq. 18)."""
    h = half_width(decimals)
    lo = math.ceil(N * max(Fraction(0), r - h))
    hi = math.floor(N * min(Fraction(1), r + h))
    return lo, hi


def truncation_box(N: int, r: Fraction, decimals: int) -> Tuple[int, int]:
    """Counts ``c`` with ``r <= c/N < r + 2h`` (printed value obtained by truncation)."""
    h = half_width(decimals)
    lo = math.ceil(N * r)
    hi = math.ceil(N * min(Fraction(1), r + 2 * h)) - 1
    if r + 2 * h > 1:
        hi = N
    return lo, min(hi, N)


def _fmt_items(x: Fraction) -> str:
    v = float(x)
    return f"{v:.0f}" if x.denominator == 1 else f"{v:.3f}".rstrip("0").rstrip(".")


def _pct_str(r: Fraction, decimals: int) -> str:
    return f"{float(r * 100):.{decimals}f}%"


@dataclass(frozen=True)
class PairVerdict:
    """Verdict for one integer pair ``(a, b)`` inside the box."""

    a: int
    b: int
    verdict: str
    p_lower: float
    p_upper: float


@dataclass(frozen=True)
class RoundedResult:
    """Classification of printed percentages over the rounding box (Proposition 5)."""

    N: int
    rA: str
    rB: str
    decimals: Tuple[int, int]
    alpha: float
    test: str
    feasible: bool
    convention: Optional[str]  # "round" | "truncate" | None when infeasible
    box: Optional[Tuple[Tuple[int, int], Tuple[int, int]]]
    pairs: Tuple[PairVerdict, ...]
    verdict_set: Tuple[str, ...]
    verdict: str  # a single verdict, "Rounding-sensitive" or "Infeasible"
    robust: bool
    p_lower: Optional[float]
    p_upper: Optional[float]
    explanation: str
    result: Optional[Result] = None  # full Result when the box holds a single pair
    notes: Tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["result"] = self.result.to_dict() if self.result is not None else None
        d["notes"] = list(self.notes)
        return d


def from_percentages(
    N: int,
    rA: Number,
    rB: Number,
    decimals: Optional[int] = None,
    alpha: float = 0.05,
    test: str = "exact",
) -> RoundedResult:
    """Classify the claim "A outperforms B" from printed percentages.

    Builds the rounding box ``B_N`` (eq. 18), applies the feasibility check of
    Proposition 5(0) including the truncation rule, and classifies every integer
    pair in the box (Proposition 5(1)-(2)).

    Examples
    --------
    >>> from_percentages(500, "72.0", "70.0").verdict
    'Undetermined'
    >>> from_percentages(500, "49.2", "48.9").verdict
    'Infeasible'
    """
    N = _check_int("N", N, 1)
    alpha = _check_alpha(alpha)
    test = _check_test(test)
    pa, da = parse_percent(rA, decimals)
    pb, db = parse_percent(rB, decimals)
    sa, sb = _pct_str(pa, da), _pct_str(pb, db)

    boxes = []
    infeasible_msgs: List[str] = []
    convention = "round"
    notes: List[str] = []
    for _label, r, dec in (("A", pa, da), ("B", pb, db)):
        lo, hi = count_box(N, r, dec)
        if lo > hi:
            tlo, thi = truncation_box(N, r, dec)
            if tlo <= thi:
                lo, hi = tlo, thi
                convention = "truncate"
                notes.append(
                    f"{_pct_str(r, dec)} on N = {N} is attainable only if the value was truncated, "
                    "not rounded."
                )
            else:
                infeasible_msgs.append(
                    f"{_pct_str(r, dec)} of {N} = {_fmt_items(r * N)} items; "
                    "not attainable under single-run binary scoring"
                )
        boxes.append((lo, hi))

    if infeasible_msgs:
        expl = "; ".join(infeasible_msgs) + (
            ". The report may use a different denominator, an item subset, repeated runs, "
            "or a copied score (Proposition 5(0))."
        )
        return RoundedResult(
            N,
            sa,
            sb,
            (da, db),
            alpha,
            test,
            False,
            None,
            None,
            (),
            (),
            "Infeasible",
            False,
            None,
            None,
            expl,
            None,
            tuple(notes),
        )

    (a_lo, a_hi), (b_lo, b_hi) = boxes
    pairs: List[PairVerdict] = []
    single: Optional[Result] = None
    for a in range(a_lo, a_hi + 1):
        for b in range(b_lo, b_hi + 1):
            res = check_counts(N, a, b, alpha=alpha, test=test)
            pairs.append(PairVerdict(a, b, res.verdict, res.p_lower, res.p_upper))
            single = res
    if len(pairs) != 1:
        single = None
    vset = tuple(
        v for v in ("Impossible", "Undetermined", "Guaranteed") if any(p.verdict == v for p in pairs)
    )
    robust = len(vset) == 1
    verdict = vset[0] if robust else "Rounding-sensitive"
    p_lo = min(p.p_lower for p in pairs)
    p_hi = max(p.p_upper for p in pairs)
    if len(pairs) == 1:
        expl = f"{sa} and {sb} of {N} correspond to exactly a = {a_lo}, b = {b_lo}."
    else:
        expl = (
            f"Printed values are compatible with a in [{a_lo}, {a_hi}] and b in [{b_lo}, {b_hi}] "
            f"({len(pairs)} integer pairs)."
        )
    if not robust:
        expl += " The verdict depends on the unrounded counts (rounding-sensitive)."
    return RoundedResult(
        N,
        sa,
        sb,
        (da, db),
        alpha,
        test,
        True,
        convention,
        ((a_lo, a_hi), (b_lo, b_hi)),
        tuple(pairs),
        vset,
        verdict,
        robust,
        p_lo,
        p_hi,
        expl,
        single,
        tuple(notes),
    )
