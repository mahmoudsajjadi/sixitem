# SPDX-License-Identifier: MIT
"""Error branches and small helpers."""

from __future__ import annotations

import json
import math
from fractions import Fraction

import pytest

import sixitem as s
from sixitem import _special as sp
from sixitem.adapters import generic, inspect_log, lmeval, swebench


def test_multiplicity_errors():
    with pytest.raises(ValueError):
        s.holm_floor(5, 6)
    with pytest.raises(ValueError):
        s.holm_floor(0, 1)
    for bad in (0, -0.1, 1.5):
        with pytest.raises(ValueError):
            s.n_min(bad)
    assert s.n_min(Fraction(1, 20)) == 120 and s.n_min("0.05") == 120


def test_special_edges():
    assert sp.binom_half_cdf(10, -1) == 0.0 and sp.binom_half_cdf(10, 10) == 1.0
    assert sp.binom_half_cdf_fraction(4, -1) == 0 and sp.binom_half_cdf_fraction(4, 9) == 1
    with pytest.raises(ValueError):
        sp.binom_half_cdf_fraction(-1, 0)
    assert sp.log_binom_half_cdf(5, -1) == -math.inf and sp.log_binom_half_cdf(5, 5) == 0.0
    assert sp.binom_half_pmf(5, 6) == 0.0 and math.isclose(
        sp.binom_half_pmf(30_000, 15_000), math.exp(sp.log_binom_half_pmf(30_000, 15_000))
    )
    assert sp.log_binom_half_pmf(5, 9) == -math.inf and sp.log_binom_half_pmf(
        30_001, 0
    ) == -30_001 * math.log(2)
    assert sp.chi2_1_sf(0) == 1.0 and sp.chi2_even_sf(0, 4) == 1.0
    with pytest.raises(ValueError):
        sp.chi2_even_sf(1.0, 3)
    assert sp.betainc_reg(1, 1, 0) == 0.0 and sp.betainc_reg(1, 1, 1) == 1.0
    assert math.isclose(sp.betainc_reg(2, 3, 0.4), 0.5248, rel_tol=1e-12)
    assert sp.t_sf(0, 5) == 0.5 and math.isclose(sp.t_sf(-1, 5), 1 - sp.t_sf(1, 5))
    assert sp.t_quantile(0.5, 3) == 0.0 and math.isclose(sp.t_quantile(0.025, 10), -sp.t_quantile(0.975, 10))
    for q, df in ((0.0, 3), (1.0, 3), (0.9, 0)):
        with pytest.raises(ValueError):
            sp.t_quantile(q, df)
    assert math.isclose(sp.t_quantile(0.975, 1), 12.706204736174698, rel_tol=1e-10)
    assert s.p_exact(0, 0) == 1.0 and s.p_midp(0, 3) == 1.0 and s.p_asymptotic(0, 0) == 1.0
    assert s.p_exact_fraction(0, 0) == 1 and s.p_asymptotic(1, 4, cc=True) == 1.0


def test_generic_adapter_errors(tmp_path):
    assert (
        generic.to_score("PASS") == 1.0 and generic.to_score(True) == 1.0 and generic.to_score("0.25") == 0.25
    )
    for bad in ("maybe", 2, "-0.5"):
        with pytest.raises(ValueError):
            generic.to_score(bad)
    f = tmp_path / "a.csv"
    for body in ("id,correct\n1,1\n", "item_id,x\n1,1\n", "item_id,correct\n1,1\n1,0\n", "item_id,correct\n"):
        f.write_text(body)
        with pytest.raises(ValueError):
            generic.load_csv(str(f))


def test_swebench_adapter_errors(tmp_path):
    ids = tmp_path / "ids.json"
    ids.write_text(json.dumps(["a", "b"]))
    assert swebench.read_instance_ids(str(ids)) == ["a", "b"]
    dup = tmp_path / "dup.txt"
    dup.write_text("a\na\n")
    with pytest.raises(ValueError):
        swebench.read_instance_ids(str(dup))
    res = tmp_path / "r.json"
    res.write_text(json.dumps({"resolved": ["zzz"]}))
    with pytest.raises(ValueError, match="not in the instance list"):
        swebench.load(str(res), str(ids))
    res.write_text(json.dumps([1]))
    with pytest.raises(ValueError):
        swebench.load(str(res), str(ids))


def test_lmeval_and_inspect_errors(tmp_path):
    f = tmp_path / "s.jsonl"
    f.write_text("")
    with pytest.raises(ValueError):
        lmeval.load(str(f))
    f.write_text(json.dumps({"x": 1}) + "\n")
    with pytest.raises(ValueError, match="not an lm-eval"):
        lmeval.load(str(f))
    f.write_text(json.dumps({"doc_id": 0, "metrics": ["acc"]}) + "\n")
    with pytest.raises(ValueError, match="lacks metric"):
        lmeval.load(str(f))
    f.write_text((json.dumps({"doc_id": 0, "metrics": ["acc"], "acc": 1}) + "\n") * 2)
    with pytest.raises(ValueError, match="duplicate"):
        lmeval.load(str(f))
    j = tmp_path / "log.json"
    j.write_text(json.dumps({"status": "success"}))
    with pytest.raises(ValueError, match="no 'samples'"):
        inspect_log.load(str(j))
    j.write_text(json.dumps({"samples": []}))
    with pytest.raises(ValueError, match="no samples"):
        inspect_log.load(str(j))
    two = [{"id": 1, "epoch": e, "scores": {"a": {"value": "C"}, "b": {"value": 0}}} for e in (1, 2)]
    j.write_text(json.dumps({"samples": two}))
    with pytest.raises(ValueError, match="pass --scorer"):
        inspect_log.load(str(j))
    assert inspect_log.load(str(j), scorer="a").scores == {"1": 1.0}
    with pytest.raises(ValueError, match="has no score"):
        inspect_log.load(str(j), scorer="c")
    j.write_text(json.dumps({"samples": [{"id": 1, "epoch": 1, "scores": {"a": {"value": 5}}}]}))
    with pytest.raises(ValueError, match="outside"):
        inspect_log.load(str(j))


def test_parse_edges():
    from sixitem._parse import as_count, parse_N, score_mode

    with pytest.raises(ValueError):
        score_mode(["1", "2"], counts=True, percent=True)
    assert score_mode([60, 58], percent=True) == "percent"
    with pytest.raises(ValueError):
        as_count("1.5")
    with pytest.raises(ValueError):
        parse_N(None)
    assert parse_N("30") == 30
