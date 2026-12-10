# SPDX-License-Identifier: MIT
"""pandas accessor and the comparison linter (with a false-positive corpus)."""

from __future__ import annotations

import io

import pytest

from sixitem.cli import main
from sixitem.lint import lint_text, load_config

BENCH = {"SWE-bench Verified": 500, "GPQA-Diamond": 198, "AIME 2024": 30}

SHOULD_FLAG = [
    "Our model reaches 72.0% vs 70.0% on SWE-bench Verified.",
    "On GPQA-Diamond we obtain 59.6\\% vs.\\ 56.6\\% for the baseline.",
    "AIME 2024: 56.7% versus 50.0%.",
    "Compared to prior work on SWE-bench Verified (49.2% vs. 48.9%), ...",
]
SHOULD_NOT_FLAG = [
    "Our model reaches 72.0% vs 70.0% on an internal set.",  # no configured benchmark
    "Learning rate warm-up of 5% vs 10% of steps had no effect.",  # no benchmark
    "On SWE-bench Verified we resolve 72.0% of issues.",  # no comparison
    "On SWE-bench Verified, 80.0% vs 60.0% is a large gap.",  # Guaranteed: nothing to suggest
    "% On SWE-bench Verified 72.0% vs 70.0% (LaTeX comment)",
    "```",
    "SWE-bench Verified 72.0% vs 70.0% inside a code block",
    "```",
    "GPQA-Diamond accuracy rose from 56.6% to 59.6%.",  # 'from ... to' is not matched (conservative)
    "Version 1.5% vs 200% on SWE-bench Verified",  # value above 100 is ignored
]


def test_lint_flags_claims():
    for line in SHOULD_FLAG:
        f = lint_text(line, BENCH)
        assert len(f) == 1, line
        assert f[0].verdict in ("Impossible", "Undetermined", "Infeasible", "Rounding-sensitive")
    assert lint_text(SHOULD_FLAG[0], BENCH)[0].verdict == "Undetermined"
    assert lint_text(SHOULD_FLAG[3], BENCH)[0].verdict == "Infeasible"
    assert "sixitem check 500" in str(lint_text(SHOULD_FLAG[0], BENCH)[0])


def test_lint_false_positive_control():
    assert lint_text("\n".join(SHOULD_NOT_FLAG), BENCH) == []


def test_lint_cli_and_config(tmp_path):
    cfg = tmp_path / "sixitem.yaml"
    cfg.write_text("benchmarks:\n  SWE-bench Verified: 500\n  GPQA-Diamond: 198\n")
    assert load_config(str(cfg)) == {"SWE-bench Verified": 500, "GPQA-Diamond": 198}
    doc = tmp_path / "paper.md"
    doc.write_text("\n".join(SHOULD_FLAG[:2] + SHOULD_NOT_FLAG))
    out = io.StringIO()
    assert main(["lint", str(doc), "--config", str(cfg)], out) == 0  # warning only
    assert out.getvalue().count("warning:") == 2
    assert main(["lint", str(doc), "--config", str(cfg), "--strict"], io.StringIO()) == 1
    assert main(["lint", str(doc), "--config", str(tmp_path / "none.yaml")], io.StringIO()) == 0
    assert main(["lint", str(tmp_path / "missing.md"), "--config", str(cfg)], io.StringIO()) == 0


def test_lint_config_without_yaml(tmp_path, monkeypatch):
    import builtins

    real = builtins.__import__

    def no_yaml(name, *a, **k):
        if name == "yaml":
            raise ImportError
        return real(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", no_yaml)
    cfg = tmp_path / "sixitem.yaml"
    cfg.write_text("benchmarks:\n  SWE-bench Verified: 500\n  # comment\n  'GPQA-Diamond': 198\n")
    assert load_config(str(cfg)) == {"SWE-bench Verified": 500, "GPQA-Diamond": 198}


def test_pandas_accessor():
    pd = pytest.importorskip("pandas")
    import sixitem.pandas_ext  # noqa: F401

    df = pd.DataFrame({"a": ["72.0", "56.7"], "b": ["70.0", "50.0"], "n": [500, 30]})
    out = df.sixitem.check(N="n", a_col="a", b_col="b")
    assert list(out["verdict"]) == ["Undetermined", "Impossible"]
    assert list(out["m_crit"]) == [5, -1]
    counts = pd.DataFrame({"a": [360], "b": [350]})
    res = counts.sixitem.check(N=500, a_col="a", b_col="b")
    assert res.loc[0, "verdict"] == "Undetermined" and abs(res.loc[0, "phi_star"] - 0.9036) < 1e-3
