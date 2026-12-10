# SPDX-License-Identifier: MIT
"""Shared parsing of score arguments (counts versus percentages)."""

from __future__ import annotations

from typing import List, Optional, Sequence, Union

Score = Union[str, int, float]


class AmbiguousScores(ValueError):
    """Raised when integer scores could be either counts or percentages."""


def score_mode(values: Sequence[Score], counts: bool = False, percent: bool = False) -> str:
    """Return "counts" or "percent" for a set of score strings or numbers.

    Rules: a value containing "." or "%" (or a float) is a percentage; an integer
    above 100 is a count. If all values are integers <= 100 and no flag is given,
    the input is ambiguous.
    """
    if counts and percent:
        raise ValueError("use only one of --counts and --percent")
    strs: List[str] = [v if isinstance(v, str) else repr(v) for v in values]
    looks_pct = [("." in s) or ("%" in s) for s in strs]
    if counts:
        if any(looks_pct):
            raise ValueError("--counts given but a value looks like a percentage")
        return "counts"
    if percent:
        return "percent"
    if all(looks_pct):
        return "percent"
    if any(looks_pct):
        raise ValueError("mixed counts and percentages; write both scores the same way")
    ints = [int(s) for s in strs]
    if any(v > 100 for v in ints):
        return "counts"
    raise AmbiguousScores("integer scores <= 100 are ambiguous: use --counts or --percent")


def as_count(value: Score) -> int:
    s = value if isinstance(value, str) else repr(value)
    try:
        return int(s)
    except ValueError:
        raise ValueError(f"count must be an integer, got {value!r}") from None


def parse_N(value: Optional[Score]) -> int:
    if value is None:
        raise ValueError("N is required (or use --bench)")
    return as_count(value)
