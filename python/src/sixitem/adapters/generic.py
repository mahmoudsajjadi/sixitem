# SPDX-License-Identifier: MIT
"""Generic CSV / JSONL adapter: columns ``item_id`` and ``correct`` (0/1) or ``score`` ([0, 1])."""

from __future__ import annotations

import csv
import json
from typing import Any, Dict, Iterable, Mapping, Optional

from . import ItemScores

_TRUE = {"1", "true", "yes", "c", "correct", "pass", "resolved"}
_FALSE = {"0", "false", "no", "i", "incorrect", "fail", "unresolved", ""}


def to_score(value: Any) -> float:
    """Convert a cell to a score in [0, 1]."""
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        v = float(value)
    else:
        s = str(value).strip().lower()
        if s in _TRUE:
            return 1.0
        if s in _FALSE:
            return 0.0
        try:
            v = float(s)
        except ValueError:
            raise ValueError(f"cannot read score {value!r}") from None
    if not 0.0 <= v <= 1.0:
        raise ValueError(f"score {value!r} is outside [0, 1]")
    return v


def _collect(
    rows: Iterable[Mapping[str, Any]], source: str, fmt: str, id_col: str, value_col: Optional[str]
) -> ItemScores:
    scores: Dict[str, float] = {}
    for n, row in enumerate(rows, 1):
        if id_col not in row:
            raise ValueError(f"{source}: row {n} lacks column {id_col!r}")
        col = value_col or ("correct" if "correct" in row else "score" if "score" in row else None)
        if col is None or col not in row:
            raise ValueError(f"{source}: row {n} needs a 'correct' or 'score' column")
        key = str(row[id_col])
        if key in scores:
            raise ValueError(f"{source}: duplicate item_id {key!r}")
        scores[key] = to_score(row[col])
    if not scores:
        raise ValueError(f"{source}: no rows")
    return ItemScores(scores, source, fmt)


def load_csv(path: str, id_col: str = "item_id", value_col: Optional[str] = None) -> ItemScores:
    """Read a CSV with a header row."""
    with open(path, newline="", encoding="utf-8") as f:
        return _collect(csv.DictReader(f), path, "csv", id_col, value_col)


def load_jsonl(path: str, id_col: str = "item_id", value_col: Optional[str] = None) -> ItemScores:
    """Read JSON Lines, one object per item."""
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    return _collect(rows, path, "jsonl", id_col, value_col)
