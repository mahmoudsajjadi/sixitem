# SPDX-License-Identifier: MIT
"""Inspect AI eval-log adapter (``.eval`` zip or ``.json``).

Verified against the source of ``inspect_ai`` 0.3.292 (``log/_log.py``,
``log/_recorders/eval.py``, ``scorer/_metric.py``):

- a ``.eval`` file is a zip archive holding one ``samples/<id>_epoch_<epoch>.json``
  member per sample; a ``.json`` log holds a top-level ``samples`` list;
- each sample has ``id``, ``epoch`` and ``scores`` mapping scorer name to an object
  whose ``value`` is converted as ``value_to_float`` does by default:
  "C" -> 1, "P" -> 0.5, "I" and "N" -> 0, booleans and numbers cast, "yes"/"true"
  -> 1, "no"/"false" -> 0.

Several epochs per sample are averaged into one item score (avg@R).
"""

from __future__ import annotations

import json
import re
import zipfile
from typing import Any, Dict, List, Optional, Set

from . import ItemScores

VERIFIED_VERSION = "0.3.292"
_SAMPLE_RE = re.compile(r"samples/(.*)_epoch_(\d+)\.json", re.DOTALL)


def value_to_float(value: Any) -> float:
    """Default Inspect value conversion (see module docstring)."""
    if value == "C":
        return 1.0
    if value == "P":
        return 0.5
    if value in ("I", "N"):
        return 0.0
    if isinstance(value, (bool, int, float)):
        return float(value)
    if isinstance(value, str):
        s = value.lower()
        if s in ("yes", "true"):
            return 1.0
        if s in ("no", "false"):
            return 0.0
        try:
            return float(s)
        except ValueError:
            pass
    raise ValueError(f"cannot convert Inspect score value {value!r} to a number")


def _samples(path: str) -> List[Dict[str, Any]]:
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if _SAMPLE_RE.fullmatch(n)]
            return [json.loads(z.read(n)) for n in names]
    with open(path, encoding="utf-8") as f:
        log = json.load(f)
    samples = log.get("samples") if isinstance(log, dict) else None
    if not isinstance(samples, list):
        raise ValueError(f"{path}: JSON log has no 'samples' list (was it written with samples?)")
    return samples


def load(path: str, scorer: Optional[str] = None) -> ItemScores:
    """Per-sample scores from an Inspect log, averaged over epochs."""
    samples = _samples(path)
    if not samples:
        raise ValueError(f"{path}: no samples found (verified schema: inspect-ai {VERIFIED_VERSION})")
    names: Set[str] = set()
    for s in samples:
        names.update((s.get("scores") or {}).keys())
    if scorer is None:
        if len(names) != 1:
            raise ValueError(f"{path}: scorers {sorted(names)}; pass --scorer")
        scorer = next(iter(names))
    sums: Dict[str, float] = {}
    counts: Dict[str, int] = {}
    for s in samples:
        sc = (s.get("scores") or {}).get(scorer)
        if sc is None:
            raise ValueError(f"{path}: sample {s.get('id')} has no score {scorer!r}")
        key = str(s["id"])
        v = value_to_float(sc["value"] if isinstance(sc, dict) else sc)
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"{path}: score {v} for sample {key} is outside [0, 1]")
        sums[key] = sums.get(key, 0.0) + v
        counts[key] = counts.get(key, 0) + 1
    return ItemScores({k: sums[k] / counts[k] for k in sums}, path, "inspect")
