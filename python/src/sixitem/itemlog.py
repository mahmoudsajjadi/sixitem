# SPDX-License-Identifier: MIT
"""Item-level evaluation log format (standard/ITEM_LOG_SPEC.md, schema version 1).

One JSON object per line with required fields ``benchmark_id``, ``benchmark_version``,
``item_id``, ``run_id``, ``system_id``, ``score`` (number in [0, 1]) and ``run_index``
(0-based repetition index within the run), and optional ``seed``, ``temperature``,
``timestamp`` (ISO 8601) and ``cluster_id``. Validation is implemented with the standard
library and mirrors ``standard/item_log.schema.json``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .adapters import ItemScores

REQUIRED: Dict[str, Tuple[type, ...]] = {
    "benchmark_id": (str,),
    "benchmark_version": (str,),
    "item_id": (str, int),
    "run_id": (str,),
    "system_id": (str,),
    "score": (int, float),
    "run_index": (int,),
}
OPTIONAL: Dict[str, Tuple[type, ...]] = {
    "seed": (int,),
    "temperature": (int, float),
    "timestamp": (str,),
    "cluster_id": (str, int),
}
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$")


@dataclass
class ValidationReport:
    """Result of :func:`validate_lines`."""

    n_records: int = 0
    errors: List[str] = field(default_factory=list)
    systems: Dict[str, int] = field(default_factory=dict)
    benchmarks: Dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_record(rec: Any) -> List[str]:
    """Return a list of problems with one record (empty if conforming)."""
    if not isinstance(rec, dict):
        return ["record is not a JSON object"]
    errs = []
    for k, types in REQUIRED.items():
        if k not in rec:
            errs.append(f"missing required field {k!r}")
        elif isinstance(rec[k], bool) or not isinstance(rec[k], types):
            errs.append(f"field {k!r} has type {type(rec[k]).__name__}")
    for k, types in OPTIONAL.items():
        if k in rec and rec[k] is not None and (isinstance(rec[k], bool) or not isinstance(rec[k], types)):
            errs.append(f"optional field {k!r} has type {type(rec[k]).__name__}")
    unknown = sorted(k for k in set(rec) - set(REQUIRED) - set(OPTIONAL) if not k.startswith("x_"))
    if unknown:
        errs.append(f"unknown fields {unknown} (extensions must start with 'x_')")
    sc = rec.get("score")
    if isinstance(sc, (int, float)) and not isinstance(sc, bool) and not 0.0 <= float(sc) <= 1.0:
        errs.append(f"score {sc} is outside [0, 1]")
    ri = rec.get("run_index")
    if isinstance(ri, int) and not isinstance(ri, bool) and ri < 0:
        errs.append("run_index must be >= 0")
    ts = rec.get("timestamp")
    if isinstance(ts, str) and not _ISO.match(ts):
        errs.append(f"timestamp {ts!r} is not ISO 8601")
    for k in ("benchmark_id", "system_id", "run_id", "benchmark_version"):
        if isinstance(rec.get(k), str) and not rec[k].strip():
            errs.append(f"field {k!r} is empty")
    return errs


def validate_lines(lines: Iterable[str]) -> ValidationReport:
    """Validate JSON Lines; also flags duplicate (system, run, item, run_index) keys."""
    rep = ValidationReport()
    seen = set()
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        rep.n_records += 1
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as exc:
            rep.errors.append(f"line {n}: invalid JSON ({exc.msg})")
            continue
        for e in validate_record(rec):
            rep.errors.append(f"line {n}: {e}")
        if isinstance(rec, dict):
            key = (rec.get("system_id"), rec.get("run_id"), str(rec.get("item_id")), rec.get("run_index"))
            if key in seen:
                rep.errors.append(f"line {n}: duplicate record for system/run/item/run_index {key}")
            seen.add(key)
            rep.systems[str(rec.get("system_id"))] = rep.systems.get(str(rec.get("system_id")), 0) + 1
            rep.benchmarks[str(rec.get("benchmark_id"))] = (
                rep.benchmarks.get(str(rec.get("benchmark_id")), 0) + 1
            )
    if rep.n_records == 0:
        rep.errors.append("no records")
    return rep


def from_scores(
    scores: ItemScores, benchmark_id: str, benchmark_version: str, system_id: str, run_id: str
) -> List[Dict[str, Any]]:
    """Convert adapter output to item-log records (one record per item, ``run_index`` 0).

    Adapters that average repeated runs (Inspect epochs) produce the per-item mean; the
    record then carries ``x_aggregated: true``.
    """
    agg = not scores.binary
    out = []
    for item, sc in scores.scores.items():
        rec: Dict[str, Any] = {
            "benchmark_id": benchmark_id,
            "benchmark_version": benchmark_version,
            "item_id": item,
            "run_id": run_id,
            "system_id": system_id,
            "score": sc,
            "run_index": 0,
        }
        if agg and scores.fmt == "inspect":
            rec["x_aggregated"] = True
        out.append(rec)
    return out


def load(path: str, system_id: Optional[str] = None) -> ItemScores:
    """Adapter: per-item mean score of one system from an item log (averaged over runs)."""
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    rep = validate_lines(lines)
    if not rep.ok:
        raise ValueError(f"{path}: not a valid item log: {rep.errors[0]}")
    recs = [json.loads(x) for x in lines if x.strip()]
    systems = sorted({r["system_id"] for r in recs})
    if system_id is None:
        if len(systems) != 1:
            raise ValueError(f"{path}: several systems {systems}; pass --system")
        system_id = systems[0]
    sums: Dict[str, float] = {}
    counts: Dict[str, int] = {}
    for r in recs:
        if r["system_id"] != system_id:
            continue
        k = str(r["item_id"])
        sums[k] = sums.get(k, 0.0) + float(r["score"])
        counts[k] = counts.get(k, 0) + 1
    if not sums:
        raise ValueError(f"{path}: no records for system {system_id!r}")
    return ItemScores({k: sums[k] / counts[k] for k in sums}, path, "itemlog")
