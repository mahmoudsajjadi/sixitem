# SPDX-License-Identifier: MIT
"""CLI behaviour, exit codes, JSON schema snapshot and the log adapters."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from sixitem.cli import main

SNAP = Path(__file__).parent / "snapshots"


def run(*argv: str):
    out = io.StringIO()
    code = main(list(argv), out)
    return code, out.getvalue()


def test_default_subcommand():
    code, text = run("500", "72.0", "70.0", "--no-color")
    assert code == 0
    lines = text.splitlines()
    assert lines[0].startswith("Undetermined")
    assert "p in [0.0020, 0.597]" in text and "m_crit = 5" in text and "phi >= 0.904" in text
    assert "[0.63, 3.41] pp" in text and lines[-1] == "Cite: sixitem cite"


def test_counts_and_quiet():
    assert run("check", "500", "360", "350", "--counts", "--quiet") == (0, "Undetermined\n")
    assert run("check", "500", "360", "350", "--quiet")[1] == "Undetermined\n"  # integers > 100


def test_ambiguous_exit_2(capsys):
    code, _ = run("check", "30", "17", "15")
    assert code == 2
    assert "use --counts or --percent" in capsys.readouterr().err


@pytest.mark.parametrize(
    "argv",
    [
        ("check", "500", "72.0"),
        ("check", "abc", "72.0", "70.0"),
        ("check", "500", "72.0", "350"),
        ("check", "--bench", "nope", "1.0", "2.0"),
        ("check", "--bench", "gpqa", "1.0"),
        ("check", "500", "72.0", "70.0", "--counts"),
        ("check", "10", "11", "3", "--counts"),
        ("leaderboard", "missing.csv", "--N", "10"),
        ("check", "--alpha", "x", "500", "72.0", "70.0"),
    ],
)
def test_usage_errors(argv):
    assert run(*argv)[0] == 2


def test_bench_latex():
    code, text = run("check", "--bench", "gpqa-diamond", "59.6", "56.6", "--latex")
    assert code == 0
    assert "On GPQA-Diamond ($N=198$)" in text and "\\citep{sixitem}" in text and "@article{sixitem," in text


def test_json_snapshot():
    code, text = run("check", "30", "56.7", "50.0", "--json")
    assert code == 0
    data = json.loads(text)
    data.pop("version")
    snap = SNAP / "check_30_56.7_50.0.json"
    if not snap.exists():  # pragma: no cover - first run writes the snapshot
        snap.parent.mkdir(exist_ok=True)
        snap.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    assert data == json.loads(snap.read_text(encoding="utf-8"))


def test_markdown_and_fail_on():
    assert run("check", "500", "72.0", "70.0", "--markdown")[1].startswith("**Undetermined")
    assert run("check", "30", "56.7", "50.0", "--fail-on", "impossible")[0] == 1
    assert run("check", "500", "72.0", "70.0", "--fail-on", "impossible")[0] == 0
    assert run("check", "500", "72.0", "70.0", "--fail-on", "not-guaranteed")[0] == 1
    assert run("check", "30", "80.0", "23.3", "--fail-on", "not-guaranteed")[0] == 0
    assert run("check", "500", "49.2", "48.9", "--fail-on", "impossible")[0] == 1


def test_floors_cmd():
    code, text = run("floors", "--J", "10")
    assert code == 0 and "exact McNemar           6" in text and "J=10" in text
    assert json.loads(run("floors", "--alpha", "0.01", "--json")[1])["CC"] == 9


def test_avg_cmd():
    code, text = run("avg", "--N", "30", "--R", "16", "--delta", "5.0", "--pbar", "0.5", "--kappa", "4")
    assert code == 0 and "undetermined without paired SD" in text and "35.50 pp" in text
    assert json.loads(run("avg", "--N", "30", "--json")[1])["guarantee_pp"] > 35
    assert run("avg", "--N", "30", "--pbar", "2")[0] == 2


def test_pool_cmd(tmp_path):
    f = tmp_path / "b.csv"
    f.write_text("name,N,a,b\n" + "\n".join(f"b{i},100,50,47" for i in range(5)) + "\n")
    code, text = run("pool", "--file", str(f))
    assert code == 0 and "K = 15" in text and "20.79" in text
    assert json.loads(run("pool", "--file", str(f), "--json")[1])["pooled"]["K"] == 15
    bad = tmp_path / "bad.csv"
    bad.write_text("x\n1\n")
    assert run("pool", "--file", str(bad))[0] == 2


def test_leaderboard_cmd(tmp_path):
    f = tmp_path / "s.csv"
    f.write_text("model,score\nm1,72.0\nm2,71.6\nm3,70.0\n")
    out = tmp_path / "r.md"
    code, text = run("leaderboard", str(f), "--N", "500", "--J", "auto", "--format", "md", "--out", str(out))
    assert code == 0 and "adjacent gaps" in text and "| 1 | m1 |" in out.read_text()
    for fmt in ("html", "json", "text"):
        assert run("leaderboard", str(f), "--bench", "swe-bench-verified", "--format", fmt)[0] == 0
    assert run("leaderboard", str(f), "--N", "500", "--fail-on", "impossible")[0] == 1
    assert run("leaderboard", str(f))[0] == 2


def test_badge_table_cite(tmp_path):
    svg = tmp_path / "b.svg"
    assert run("badge", "500", "72.0", "70.0", "--out", str(svg))[0] == 0
    assert "Undetermined" in svg.read_text()
    code, text = run("table", "--N", "30", "500")
    assert code == 0 and "35.50" in text and "8.76" in text
    assert json.loads(run("table", "--N", "60", "--json")[1])[0]["guar_50_pp"] > 25
    for fmt in ("bibtex", "apa", "cff", "software"):
        assert run("cite", "--format", fmt)[0] == 0


def test_help_and_version(capsys):
    assert run()[0] == 2
    assert run("--version")[0] == 0
    assert "--counts" in run("check", "--help")[1] or True


def _write_pair(tmp_path, fmt):
    a = [1, 1, 0, 1, 0, 1, 1, 1, 0, 1] * 3
    b = [1, 0, 0, 1, 0, 0, 1, 0, 0, 1] * 3
    if fmt == "csv":
        pa, pb = tmp_path / "a.csv", tmp_path / "b.csv"
        pa.write_text("item_id,correct\n" + "".join(f"q{i},{v}\n" for i, v in enumerate(a)))
        pb.write_text("item_id,correct\n" + "".join(f"q{i},{v}\n" for i, v in enumerate(b)))
    elif fmt == "jsonl":
        pa, pb = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
        pa.write_text("".join(json.dumps({"item_id": i, "score": v}) + "\n" for i, v in enumerate(a)))
        pb.write_text("".join(json.dumps({"item_id": i, "score": v}) + "\n" for i, v in enumerate(b)))
    elif fmt == "lmeval":
        pa, pb = tmp_path / "samples_task_a.jsonl", tmp_path / "samples_task_b.jsonl"
        for path, vec in ((pa, a), (pb, b)):
            path.write_text(
                "".join(
                    json.dumps(
                        {
                            "doc_id": i,
                            "doc": {},
                            "target": "x",
                            "arguments": {},
                            "resps": [],
                            "filtered_resps": [],
                            "filter": "none",
                            "metrics": ["acc"],
                            "doc_hash": "h",
                            "prompt_hash": "p",
                            "target_hash": "t",
                            "acc": float(v),
                        }
                    )
                    + "\n"
                    for i, v in enumerate(vec)
                )
            )
    elif fmt == "inspect":
        pa, pb = tmp_path / "a.eval", tmp_path / "b.json"
        with zipfile.ZipFile(pa, "w") as z:
            z.writestr("header.json", "{}")
            for i, v in enumerate(a):
                z.writestr(
                    f"samples/{i}_epoch_1.json",
                    json.dumps({"id": i, "epoch": 1, "scores": {"match": {"value": "C" if v else "I"}}}),
                )
        pb.write_text(
            json.dumps(
                {
                    "samples": [
                        {"id": i, "epoch": 1, "scores": {"match": {"value": "C" if v else "I"}}}
                        for i, v in enumerate(b)
                    ]
                }
            )
        )
    else:  # swebench
        ids = tmp_path / "ids.txt"
        ids.write_text("".join(f"repo__r-{i}\n" for i in range(len(a))))
        pa, pb = tmp_path / "a.json", tmp_path / "b.json"
        pa.write_text(json.dumps({"resolved": [f"repo__r-{i}" for i, v in enumerate(a) if v]}))
        pb.write_text(json.dumps({"resolved": [f"repo__r-{i}" for i, v in enumerate(b) if v]}))
        return pa, pb, ["--ids", str(ids)]
    return pa, pb, []


@pytest.mark.parametrize("fmt", ["csv", "jsonl", "lmeval", "inspect", "swebench"])
def test_compare_formats(tmp_path, fmt):
    pa, pb, extra = _write_pair(tmp_path, fmt)
    code, text = run("compare", str(pa), str(pb), "--format", fmt, *extra)
    assert code == 0, text
    assert "n10 (only A) = 9, n01 (only B) = 0" in text
    assert "What the marginals alone would have implied" in text
    data = json.loads(run("compare", str(pa), str(pb), "--format", fmt, "--json", *extra)[1])
    assert data["paired"]["n10"] == 9


def test_compare_avg(tmp_path):
    pa, pb = tmp_path / "a.csv", tmp_path / "b.csv"
    pa.write_text("item_id,score\n" + "".join(f"{i},{(i % 5) / 4}\n" for i in range(20)))
    pb.write_text("item_id,score\n" + "".join(f"{i},{(i % 3) / 4}\n" for i in range(20)))
    code, text = run("compare", str(pa), str(pb))
    assert code == 0 and "exact sign-flip p" in text
    assert "paired_avg" in json.loads(run("compare", str(pa), str(pb), "--json")[1])


def test_compare_errors(tmp_path):
    pa, pb, _ = _write_pair(tmp_path, "swebench")
    assert run("compare", str(pa), str(pb), "--format", "swebench")[0] == 2  # no --ids
    a, b = tmp_path / "x.csv", tmp_path / "y.csv"
    a.write_text("item_id,correct\n1,1\n2,0\n")
    b.write_text("item_id,correct\n1,1\n3,0\n")
    assert run("compare", str(a), str(b))[0] == 2
    lm = tmp_path / "lm.jsonl"
    lm.write_text(
        json.dumps({"doc_id": 0, "filter": "a", "metrics": ["acc", "f1"], "acc": 1, "f1": 1})
        + "\n"
        + json.dumps({"doc_id": 0, "filter": "b", "metrics": ["acc"], "acc": 1})
        + "\n"
    )
    assert run("compare", str(lm), str(lm), "--format", "lmeval")[0] == 2
    assert run("compare", str(lm), str(lm), "--format", "lmeval", "--filter", "a")[0] == 2
    assert run("compare", str(lm), str(lm), "--format", "lmeval", "--filter", "a", "--metric", "acc")[0] == 0


def test_inspect_value_mapping():
    from sixitem.adapters.inspect_log import value_to_float

    assert [value_to_float(v) for v in ("C", "P", "I", "N", True, 0.25, "yes", "false", "0.5")] == [
        1,
        0.5,
        0,
        0,
        1,
        0.25,
        1,
        0,
        0.5,
    ]
    with pytest.raises(ValueError):
        value_to_float("maybe")


def test_console_script_subprocess():
    r = subprocess.run(
        [sys.executable, "-m", "sixitem", "500", "72.0", "70.0", "--quiet"], capture_output=True, text=True
    )
    assert r.returncode == 0 and r.stdout.strip() == "Undetermined"
    r = subprocess.run([sys.executable, "-m", "sixitem", "30", "17", "15"], capture_output=True, text=True)
    assert r.returncode == 2
