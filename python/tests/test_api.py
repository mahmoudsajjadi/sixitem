# SPDX-License-Identifier: MIT
"""Edge cases, validation and the smaller modules."""

from __future__ import annotations

import json

import pytest

import sixitem as s
from conftest import needs_scipy
from sixitem import report
from sixitem.adapters import ItemScores, join, load


@pytest.mark.parametrize(
    "args",
    [(10, 11, 3), (10, 3, 11), (-1, 0, 0), (0, 0, 0), (10.5, 3, 2), ("x", 1, 1), (10, True, 1)],
)
def test_invalid_counts(args):
    with pytest.raises(ValueError):
        s.check_counts(*args)


@pytest.mark.parametrize("alpha", [0, 1, -0.1, 1.5, "a"])
def test_invalid_alpha(alpha):
    with pytest.raises(ValueError):
        s.check_counts(100, 60, 50, alpha=alpha)


def test_invalid_test():
    with pytest.raises(ValueError):
        s.p_value(3, 1, "bayes")


def test_reverse_direction_note():
    r = s.check_counts(500, 350, 360)
    assert r.verdict == "Impossible" and r.k == -10 and r.m_max == 140
    assert any("reverse claim B > A is Undetermined" in n for n in r.notes)
    assert r.phi_max == s.check_counts(500, 360, 350).phi_max


def test_tie_is_impossible():
    r = s.check_counts(100, 50, 50)
    assert r.verdict == "Impossible" and r.m_crit == -1 and r.phi_star is None


@pytest.mark.parametrize("N,a,b", [(30, 30, 20), (30, 8, 0)])
def test_point_identified(N, a, b):
    r = s.check_counts(N, a, b)
    assert r.m_max == 0 and r.phi_max is None and r.phi_min is None and r.phi_star is None
    assert r.p_lower == r.p_upper == s.p_exact(a - b, 0)
    assert r.verdict == ("Guaranteed" if a - b >= 6 else "Impossible")
    assert any("Point-identified" in n for n in r.notes)


def test_k1_is_never_significant():
    r = s.check_counts(100, 51, 50)
    assert r.p_lower == r.p_upper == 1.0 and r.m_crit == -1
    assert any("k = 1" in n for n in r.notes)


@pytest.mark.parametrize("test", ["exact", "midp", "asymptotic", "asymptotic-cc", "mid-p", "cc"])
def test_all_tests_run(test):
    r = s.check_counts(500, 360, 350, test=test)
    assert r.verdict == "Undetermined"


def test_large_N_mcrit_fast():
    # exponential bracketing with the log-space path (d > 20000)
    mc = s.m_crit(400)
    assert s.p_exact(400, mc) <= 0.05 < s.p_exact(400, mc + 1)
    assert 400 + 2 * mc > 20_000


def test_mmax_function():
    assert s.m_max(500, 360, 350) == 140 and s.m_max(500, 350, 360) == 140


def test_check_dispatch():
    assert isinstance(s.check(500, 360, 350), s.Result)
    assert isinstance(s.check(500, "72.0", "70.0"), s.RoundedResult)
    assert isinstance(s.check(500, 72.0, 70.0), s.RoundedResult)


def test_rounding_sensitive_and_truncation():
    rr = s.from_percentages(1000, "60", "58")  # 0 decimals: wide boxes
    assert rr.feasible and rr.box == ((595, 605), (575, 585))
    assert set(rr.verdict_set) >= {"Undetermined"}
    sens = s.from_percentages(200, "54", "51", decimals=0)
    assert sens.verdict in ("Rounding-sensitive", "Impossible", "Undetermined")
    # 72.8% of 198 is infeasible under rounding but 72.8 <= c/198 < 72.9 has no count either
    assert not s.from_percentages(198, "72.8", "50.0").feasible
    # a value reachable only by truncation: 1/3 of 3 items printed as 33.3 rounds fine; use 66.6
    tr = s.from_percentages(3, "66.6", "33.3")
    assert tr.feasible and tr.convention == "truncate"
    assert any("truncated" in n for n in tr.notes)


def test_parse_percent_variants():
    from sixitem.rounding import parse_percent

    assert parse_percent("72.0%")[1] == 1 and parse_percent(72.0)[1] == 1 and parse_percent(72)[1] == 0
    for bad in ("abc", "1e2", "101", True):
        with pytest.raises(ValueError):
            parse_percent(bad)


def test_correlation_module():
    cr = s.constrained_range(500, 360, 350, phi_lo=-1, phi_hi=0.75)
    assert cr.status == "Impossible under cap" and not cr.possible
    cr2 = s.constrained_range(500, 360, 350, phi_lo=0.9, phi_hi=1.0)
    assert cr2.possible and cr2.m_lo == 0
    bad = s.constrained_range(500, 360, 350, phi_lo=0.99, phi_hi=1.0)
    assert bad.status == "Incompatible"
    assert s.constrained_range(500, 350, 360).status == "Impossible"
    assert s.constrained_range(30, 30, 20).status == "Guaranteed under bounds"
    assert s.phi_star(500, 360, 350) == s.check_counts(500, 360, 350).phi_star
    assert s.phi_of_m(30, 30, 20, 0) is None
    with pytest.raises(ValueError):
        s.constrained_range(500, 360, 350, phi_lo=0.5, phi_hi=0.1)
    assert s.min_k_under_cap(30, 0.95, 0.0).k_min is None


def test_avgr_module():
    c = s.check_avg(30, 16, 5.0, 0.5)
    assert c.verdict == "undetermined without paired SD" and c.on_grid
    assert s.check_avg(30, 1, 10.0, 0.5).verdict == "below grid floor"
    assert s.check_avg(30, 1, 40.0, 0.5).verdict == "guaranteed by Theorem 2b"
    assert s.signflip_floor(5).K is None
    assert abs(s.passk_lattice_floor(30, 16, 4) - 600 / (30 * 1820)) < 1e-12
    with pytest.raises(ValueError):
        s.passk_lattice_floor(30, 4, 5)
    with pytest.raises(ValueError):
        s.guarantee_threshold(30, 1.5)


def test_pooling_edge_cases():
    assert s.pooled_bounds([(100, 40, 50)]).verdict == "Impossible"
    with pytest.raises(ValueError):
        s.pooled_bounds([])
    with pytest.raises(ValueError):
        s.pooled_bounds([(100, 40)])
    fr = s.fisher_range([(100, 40, 50), (100, 50, 50)])
    assert fr.p_lower <= fr.p_upper


def test_paired_avg_methods():
    x = [0.5, 0.25, 1.0, 0.0, 0.75] * 4
    y = [0.25, 0.25, 0.5, 0.25, 0.5] * 4
    pa = s.paired_avg(x, y)
    assert pa.signflip_method == "exact-lattice" and pa.n_nonzero == 16
    irr = [0.1 * (2**0.5) * (i % 3) / 3 for i in range(15)]
    pe = s.paired_avg(irr, [0.0] * 15)
    assert pe.signflip_method == "exact-enumeration"
    big = [((i * 7919) % 101) / 101 * 0.999 + 1e-7 * (2**0.5) for i in range(30)]
    pm = s.paired_avg(big, [0.3] * 30, mc_draws=2000)
    assert pm.signflip_method == "monte-carlo" and pm.mc_draws == 2000
    with pytest.raises(ValueError):
        s.paired_avg([0.5], [0.5, 0.5])
    with pytest.raises(ValueError):
        s.paired_avg([1.5, 0], [0, 0])


def test_exact_mcnemar_errors():
    with pytest.raises(ValueError):
        s.exact_mcnemar([1, 0], [1])
    with pytest.raises(ValueError):
        s.exact_mcnemar([2], [1])
    with pytest.raises(ValueError):
        s.exact_mcnemar([], [])


def test_benchmarks_registry():
    assert s.get_benchmark("SWE-bench-Verified").N == 500
    assert s.get_benchmark("gpqa").N == 198
    assert len(s.all_benchmarks()) == 9
    with pytest.raises(KeyError):
        s.get_benchmark("nope")


def test_registry_yaml_json_agree():
    yaml = pytest.importorskip("yaml")
    from importlib import resources

    root = resources.files("sixitem").joinpath("data")
    y = yaml.safe_load(root.joinpath("benchmarks.yaml").read_text(encoding="utf-8"))
    j = json.loads(root.joinpath("benchmarks.json").read_text(encoding="utf-8"))
    assert y == j


def test_reports():
    rr = s.from_percentages(500, "72.0", "70.0")
    assert "\\citep{sixitem}" in s.to_latex_sentence(rr)
    assert s.to_markdown(rr).startswith("**Undetermined")
    assert json.loads(s.to_json(rr))["schema"] == "sixitem.check/1"
    for claim in (
        s.check_counts(500, 360, 350),
        s.check_counts(500, 350, 360),
        s.check_counts(30, 24, 7),
        s.check_counts(30, 17, 15),
        s.from_percentages(500, "49.2", "48.9"),
        s.from_percentages(1000, "60", "58"),
        s.check_counts(200000, 120400, 120000),
    ):
        tex = s.to_latex_sentence(claim, "Bench")
        assert tex.endswith("\\citep{sixitem}.") and "Bench" in tex
        assert s.to_text(claim).endswith("Cite: sixitem cite")
    svg = s.to_badge_svg("Impossible")
    assert svg.startswith("<svg") and "Impossible" in svg
    assert report.fmt_p(6.1e-5) == "6.1e-05" and report.fmt_p(0.597) == "0.597"


def test_latex_exact_example():
    expected = (
        r"On SWE-bench Verified ($N=500$), $72.0\%$ vs.\ $70.0\%$ ($k=10$ net items) is \textsc{Undetermined} "
        r"at $\alpha=0.05$: the exact McNemar $p$ lies in $[0.0020, 0.597]$ and significance requires "
        r"item-level correlation $\widehat\varphi\ge 0.904$ \citep{sixitem}."
    )
    assert s.to_latex_sentence(s.from_percentages(500, "72.0", "70.0"), "SWE-bench Verified") == expected


def test_citation():
    bib = s.bibtex()
    assert bib.startswith("@article{sixitem,") and "Six-Item Rule" in bib
    assert s.bibtex(software=True).startswith("@software{sixitem_software,")
    assert "Six-Item Rule" in s.apa()


def test_leaderboard():
    rows = [("m1", "72.0"), ("m2", "71.6"), ("m3", "70.0"), ("m4", "60.0")]
    a = s.audit_leaderboard(rows, 500)
    assert [p.verdict for p in a.pairs] == ["Impossible", "Undetermined", "Guaranteed"]
    assert a.summary.startswith("1 of 3 adjacent gaps are Impossible")
    assert "| 1 | m1 |" in a.to_markdown() and "<table>" in a.to_html()
    assert a.to_dict()["counts"]["Impossible"] == 1
    b = s.audit_leaderboard([("x", 360), ("y", 350), ("z", 349)], 500, J="auto")
    assert b.J == 2 and b.alpha_eff == 0.025
    c = s.audit_leaderboard([("x", "60"), ("y", "58")], 1000, percent=True)
    assert c.pairs[0].k.count("..") == 1
    with pytest.raises(ValueError):
        s.audit_leaderboard([("x", "60")], 1000)


def test_adapter_join_mismatch():
    a = ItemScores({"1": 1.0, "2": 0.0}, "a", "csv")
    b = ItemScores({"1": 1.0, "3": 0.0}, "b", "csv")
    with pytest.raises(ValueError, match="item sets differ"):
        join(a, b)
    with pytest.raises(ValueError):
        load("x", "unknown")


@needs_scipy
def test_paired_t_with_scipy():
    pa = s.paired_avg([0.5, 0.25, 1.0, 0.0, 0.75] * 4, [0.25, 0.25, 0.5, 0.25, 0.5] * 4)
    assert pa.p_ttest is not None and 0 < pa.p_ttest < 1
