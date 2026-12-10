# SPDX-License-Identifier: MIT
"""SWE-bench ``results/results.json`` adapter.

Follows the paper's Audit A convention (Appendix B): the submission's
``resolved`` list is mapped onto the official instance ids, and an instance absent
from ``resolved`` is scored as unresolved (the leaderboard convention). The official
instance ids must be supplied by the user as a text file (one id per line) or a JSON
list, because they are not part of a submission's ``results.json``.
"""

from __future__ import annotations

import json
from typing import List

from . import ItemScores


def read_instance_ids(path: str) -> List[str]:
    """Read official instance ids from a JSON list or a text file with one id per line."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    stripped = text.lstrip()
    if stripped.startswith("["):
        ids = [str(x) for x in json.loads(text)]
    else:
        ids = [line.strip() for line in text.splitlines() if line.strip()]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path}: duplicate instance ids")
    return ids


def load(path: str, instance_ids: str = "") -> ItemScores:
    """Binary vector over the official instance ids from a ``results.json``.

    Parameters
    ----------
    path : str
        A submission's ``results/results.json`` (must contain a ``resolved`` list).
    instance_ids : str
        File with the official instance ids (500 for Verified, 300 for Lite).
    """
    if not instance_ids:
        raise ValueError("the swebench adapter needs --ids FILE with the official instance ids")
    ids = read_instance_ids(instance_ids)
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    if not isinstance(payload, dict) or not isinstance(payload.get("resolved"), list):
        raise ValueError(f"{path}: expected a JSON object with a 'resolved' list")
    resolved = {str(x) for x in payload["resolved"]}
    unknown = resolved - set(ids)
    if unknown:
        raise ValueError(
            f"{path}: {len(unknown)} resolved ids are not in the instance list "
            f"(first: {sorted(unknown)[:3]}); check the split"
        )
    return ItemScores({iid: 1.0 if iid in resolved else 0.0 for iid in ids}, path, "swebench")
