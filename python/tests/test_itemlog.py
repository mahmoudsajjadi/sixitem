# SPDX-License-Identifier: MIT
"""Item-level log validation, conversion and comparison."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from sixitem import itemlog
from sixitem.adapters import ItemScores
from sixitem.cli import main

BASE = {"benchmark_id": "b", "benchmark_version": "1", "run_id": "r", "system_id": "A"}


def rec(**kw):
    return json.dumps({**BASE, "item_id": "i", "score": 1, "run_index": 0, **kw})


@pytest.mark.parametrize(
    "line,ok",
    [
        (rec(), True),
        (
            rec(
                score=0.25,
                seed=3,
                temperature=0.6,
                timestamp="2026-11-01T12:00:00Z",
                cluster_id="c",
                x_any=[1],
            ),
            True,
        ),
        (rec(score=1.5), False),
        (rec(score=True), False),
        (rec(run_index=-1), False),
        (rec(extra=1), False),
        (rec(timestamp="yesterday"), False),
        (rec(system_id=" "), False),
        (rec(seed="7"), False),
        (json.dumps({"item_id": "i"}), False),
        ("[1, 2]", False),
        ("{not json", False),
    ],
)
def test_validate_lines(line, ok):
    assert itemlog.validate_lines([line]).ok is ok


def test_duplicates_and_empty():
    rep = itemlog.validate_lines([rec(), rec()])
    assert not rep.ok and "duplicate" in rep.errors[0]
    assert not itemlog.validate_lines(["", " "]).ok


def test_agrees_with_json_schema():
    jsonschema = pytest.importorskip("jsonschema")
    root = Path(__file__).resolve().parents[2] / "standard"
    if not root.exists():
        pytest.skip("standard/ not available (sdist)")
    schema = json.loads((root / "item_log.schema.json").read_text(encoding="utf-8"))
    validator = getattr(jsonschema, "Draft202012Validator", None)
    if validator is None:
        pytest.skip("jsonschema without draft 2020-12 support")
    for name, expected in (("valid.jsonl", True), ("invalid.jsonl", False)):
        for line in (root / "examples" / name).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            schema_ok = validator(schema).is_valid(r)
            assert schema_ok is expected and (not itemlog.validate_record(r)) is expected, line


def test_convert_and_compare(tmp_path):
    a = ItemScores({"1": 1.0, "2": 0.0, "3": 1.0}, "a", "csv")
    recs = itemlog.from_scores(a, "b", "1", "A", "r")
    recs += itemlog.from_scores(ItemScores({"1": 0.0, "2": 0.0, "3": 1.0}, "b", "csv"), "b", "1", "B", "r")
    f = tmp_path / "log.jsonl"
    f.write_text("".join(json.dumps(r) + "\n" for r in recs))
    assert main(["validate-log", str(f)], io.StringIO()) == 0
    out = io.StringIO()
    assert (
        main(["compare", str(f), str(f), "--format", "itemlog", "--system-a", "A", "--system-b", "B"], out)
        == 0
    )
    assert "n10 (only A) = 1, n01 (only B) = 0" in out.getvalue()
    with pytest.raises(ValueError, match="several systems"):
        itemlog.load(str(f))
    with pytest.raises(ValueError, match="no records"):
        itemlog.load(str(f), system_id="C")
    agg = itemlog.from_scores(ItemScores({"1": 0.5}, "x", "inspect"), "b", "1", "A", "r")
    assert agg[0]["x_aggregated"] is True
    bad = tmp_path / "bad.jsonl"
    bad.write_text(rec(score=2) + "\n")
    out = io.StringIO()
    assert main(["validate-log", str(bad)], out) == 1 and "outside [0, 1]" in out.getvalue()
    with pytest.raises(ValueError, match="not a valid item log"):
        itemlog.load(str(bad))
    assert main(["validate-log", str(tmp_path / "missing.jsonl")], io.StringIO()) == 2


def test_cli_to_itemlog(tmp_path):
    src = tmp_path / "a.csv"
    src.write_text("item_id,correct\nq1,1\nq2,0\n")
    out = tmp_path / "a.jsonl"
    args = [
        "to-itemlog",
        str(src),
        "--format",
        "csv",
        "--benchmark-id",
        "b",
        "--benchmark-version",
        "1",
        "--system-id",
        "A",
        "--run-id",
        "r",
        "--out",
        str(out),
    ]
    assert main(args, io.StringIO()) == 0
    assert itemlog.validate_lines(out.read_text().splitlines()).n_records == 2
    args[1] = str(tmp_path / "missing.csv")
    assert main(args, io.StringIO()) == 2
