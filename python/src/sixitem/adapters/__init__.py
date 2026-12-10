# SPDX-License-Identifier: MIT
"""Readers that turn per-item evaluation logs into ``{item_id: score}`` maps.

Every adapter returns an :class:`ItemScores`. Scores are 0/1 for binary
correctness or floats in [0, 1] (for example avg@R over epochs).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Tuple


@dataclass(frozen=True)
class ItemScores:
    """Per-item scores from one run or system."""

    scores: Dict[str, float]
    source: str
    fmt: str

    @property
    def binary(self) -> bool:
        return all(v in (0.0, 1.0) for v in self.scores.values())

    def __len__(self) -> int:
        return len(self.scores)


def join(a: ItemScores, b: ItemScores) -> Tuple[List[str], List[float], List[float]]:
    """Join two runs on item id; raise ``ValueError`` if the item sets differ."""
    ka, kb = set(a.scores), set(b.scores)
    if ka != kb:
        only_a, only_b = sorted(ka - kb), sorted(kb - ka)
        raise ValueError(
            f"item sets differ: {len(ka & kb)} shared, {len(only_a)} only in {a.source}, "
            f"{len(only_b)} only in {b.source} (first: {(only_a or only_b)[:3]}). "
            "Compare runs on the same items."
        )
    ids = sorted(ka, key=_natural_key)
    return ids, [a.scores[i] for i in ids], [b.scores[i] for i in ids]


def _natural_key(s: str) -> Tuple[int, Any]:
    return (0, int(s)) if s.isdigit() else (1, s)


def load(path: str, fmt: str, **options: Any) -> ItemScores:
    """Load ``path`` with the adapter named ``fmt``."""
    from .. import itemlog
    from . import generic, inspect_log, lmeval, swebench

    loaders: Dict[str, Callable[..., ItemScores]] = {
        "itemlog": itemlog.load,
        "csv": generic.load_csv,
        "jsonl": generic.load_jsonl,
        "swebench": swebench.load,
        "lmeval": lmeval.load,
        "inspect": inspect_log.load,
    }
    if fmt not in loaders:
        raise ValueError(f"unknown format {fmt!r}; choose from {sorted(loaders)}")
    return loaders[fmt](path, **options)


__all__ = ["ItemScores", "join", "load"]
