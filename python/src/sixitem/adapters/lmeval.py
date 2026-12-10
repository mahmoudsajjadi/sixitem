# SPDX-License-Identifier: MIT
"""lm-evaluation-harness per-sample log adapter.

Verified against the source of ``lm_eval`` 0.4.13 (``evaluator.py`` and
``loggers/evaluation_tracker.py``): running with ``--log_samples`` writes
``samples_<task>_<date>.jsonl``; each line is one document with keys ``doc_id``,
``filter``, ``metrics`` (list of metric names) and one top-level key per metric
holding that document's value (for example ``"acc": 1.0``). A task with several
filters writes one line per document and filter.
"""

from __future__ import annotations

import json
from typing import Dict, Optional, Set

from . import ItemScores
from .generic import to_score

VERIFIED_VERSION = "0.4.13"


def load(path: str, metric: Optional[str] = None, filter_name: Optional[str] = None) -> ItemScores:
    """Read per-document metric values from an lm-eval ``samples_*.jsonl`` file.

    Parameters
    ----------
    path : str
        The samples file.
    metric : str, optional
        Metric key (``acc``, ``exact_match``, ...). Required when a line lists several.
    filter_name : str, optional
        Filter to keep (for example ``strict-match``). Required when several are present.
    """
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    if not rows:
        raise ValueError(f"{path}: empty samples file")
    for r in rows:
        if "doc_id" not in r or "metrics" not in r:
            raise ValueError(
                f"{path}: not an lm-eval samples file (needs 'doc_id' and 'metrics'; "
                f"verified schema: lm-eval {VERIFIED_VERSION})"
            )
    filters: Set[str] = {str(r.get("filter", "none")) for r in rows}
    if filter_name is None:
        if len(filters) > 1:
            raise ValueError(f"{path}: several filters {sorted(filters)}; pass --filter")
        filter_name = next(iter(filters))
    rows = [r for r in rows if str(r.get("filter", "none")) == filter_name]
    names: Set[str] = set()
    for r in rows:
        names.update(r["metrics"])
    if metric is None:
        if len(names) != 1:
            raise ValueError(f"{path}: several metrics {sorted(names)}; pass --metric")
        metric = next(iter(names))
    scores: Dict[str, float] = {}
    for r in rows:
        if metric not in r:
            raise ValueError(f"{path}: doc {r['doc_id']} lacks metric {metric!r}")
        key = str(r["doc_id"])
        if key in scores:
            raise ValueError(f"{path}: duplicate doc_id {key} for filter {filter_name!r}")
        scores[key] = to_score(r[metric])
    return ItemScores(scores, path, "lmeval")
