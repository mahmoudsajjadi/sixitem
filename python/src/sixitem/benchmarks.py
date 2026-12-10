# SPDX-License-Identifier: MIT
"""Registry of benchmark item counts (``data/benchmarks.json``, generated from the YAML)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class Benchmark:
    """One registry entry."""

    id: str
    name: str
    N: int
    source_url_or_note: str
    aliases: Tuple[str, ...]


@lru_cache(maxsize=1)
def _load() -> Tuple[Benchmark, ...]:
    text = resources.files("sixitem").joinpath("data/benchmarks.json").read_text(encoding="utf-8")
    raw = json.loads(text)
    return tuple(
        Benchmark(e["id"], e["name"], int(e["N"]), e["source_url_or_note"], tuple(e.get("aliases", [])))
        for e in raw["benchmarks"]
    )


def all_benchmarks() -> List[Benchmark]:
    """Return every registered benchmark."""
    return list(_load())


def _index() -> Dict[str, Benchmark]:
    idx: Dict[str, Benchmark] = {}
    for bm in _load():
        for key in (bm.id, *bm.aliases):
            idx[key.lower()] = bm
    return idx


def get_benchmark(name: str) -> Benchmark:
    """Look up a benchmark by id or alias (case-insensitive)."""
    bm = _index().get(name.strip().lower())
    if bm is None:
        known = ", ".join(b.id for b in _load())
        raise KeyError(f"unknown benchmark {name!r}; known: {known}")
    return bm
