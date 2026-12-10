# SPDX-License-Identifier: MIT
"""Every number the paper prints for an example, at the paper's displayed precision."""

from __future__ import annotations

from fractions import Fraction

import pytest

import sixitem as s
from conftest import half_up, needs_scipy


@pytest.mark.parametrize("alpha,expected", [(0.05, (6, 5, 4, 6)), (0.01, (8, 7, 7, 9))])
def test_floors(alpha, expected):
    f = s.floors(alpha)
    assert (f.exact, f.mid, f.U, f.CC) == expected


@pytest.mark.parametrize("J,k", [(10, 9), (100, 12), (595, 15)])
def test_bonferroni(J, k):
    assert s.bonferroni_floor(J) == k
    assert s.holm_floor(J, 1) == k


def test_holm_last_step_equals_unadjusted():
    assert s.holm_floor(10, 10) == 6


def test_nmin():
    assert s.n_min(0.05) == 120 and s.n_min(0.10) == 60


def test_worked_example():
    r = s.check_counts(500, 360, 350)
    assert (r.k, r.m_max, r.m_crit, r.verdict) == (10, 140, 5, "Undetermined")
    assert s.p_exact_fraction(10, 0) == Fraction(1, 512)
    assert f"{r.p_lower:.4f}" == "0.0020"
    assert f"{r.p_upper:.3f}" == "0.597"
    assert f"{r.phi_star:.3f}" == "0.904"
    assert f"{r.phi_max:.3f}" == "0.953"
    assert [f"{x:.2f}" for x in r.se_range_pp] == ["0.63", "3.41"]


def test_mcrit_15_boundary():
    assert f"{s.p_exact(15, 18):.4f}" == "0.0489" and s.p_exact(15, 18) <= 0.05
    assert f"{s.p_exact(15, 19):.4f}" == "0.0534" and s.p_exact(15, 19) > 0.05
    assert s.m_crit(15) == 18


@pytest.mark.parametrize(
    "N,a,b,k,mmax,mcrit,dcrit,phis,phim",
    [
        (30, 24, 18, 6, 6, 0, 6, "0.612", "0.612"),
        (198, 150, 142, 8, 48, 2, 12, "0.848", "0.901"),
        (198, 150, 140, 10, 48, 5, 20, "0.749", "0.879"),
        (500, 360, 350, 10, 140, 5, 20, "0.904", "0.953"),
        (500, 365, 350, 15, 135, 18, 51, "0.752", "0.929"),
    ],
)
def test_table2(N, a, b, k, mmax, mcrit, dcrit, phis, phim):
    r = s.check_counts(N, a, b)
    assert (r.k, r.m_max, r.m_crit, r.k + 2 * r.m_crit) == (k, mmax, mcrit, dcrit)
    assert f"{r.phi_star:.3f}" == phis and f"{r.phi_max:.3f}" == phim


TABLE3 = {
    30: ("20.00", "16.67", "30.00", "1.25", "35.50", "22.46", "15.88"),
    60: ("10.00", "8.33", "15.00", "0.63", "25.21", "15.94", "11.27"),
    164: ("3.66", "3.05", "5.49", "0.23", "15.28", "9.67", "6.84"),
    198: ("3.03", "2.53", "4.55", "0.19", "13.91", "8.80", "6.22"),
    500: ("1.20", "1.00", "1.80", "0.08", "8.76", "5.54", "3.92"),
    1319: ("0.45", "0.38", "0.68", "0.03", "5.40", "3.41", "2.41"),
}


@pytest.mark.parametrize("N", sorted(TABLE3))
def test_table3(N):
    ex, mid, j10, avg16, g50, g80, g90 = TABLE3[N]
    assert half_up(Fraction(600, N)) == ex
    assert half_up(Fraction(500, N)) == mid
    assert half_up(Fraction(100 * s.bonferroni_floor(10), N)) == j10
    assert half_up(Fraction(100 * s.signflip_floor(N, 16).K, 16 * N)) == avg16
    got = [f"{s.guarantee_threshold(N, p):.2f}" for p in (0.5, 0.8, 0.9)]
    assert got == [g50, g80, g90]


def test_kt_is_four():
    assert all(s.t_grid_floor(n).K == 4 for n in range(5, 2001))
    for n in (2, 3, 4):
        assert s.t_grid_floor(n).K is None


@pytest.mark.parametrize(
    "N,cap,k",
    [(500, 0.75, 16), (500, 0.65, 18), (500, 0.47, 22), (198, 0.75, 11), (198, 0.65, 12), (1319, 0.75, 24)],
)
def test_correlation_caps(N, cap, k):
    m = s.min_k_under_cap(N, 0.70, cap)
    assert m.k_min == k
    assert m.b == round(N * 0.70)


def test_correlation_cap_pp():
    assert [f"{s.min_k_under_cap(500, 0.7, c).delta_min_pp:.2f}" for c in (0.75, 0.65, 0.47)] == [
        "3.20",
        "3.60",
        "4.40",
    ]


@pytest.mark.parametrize("N,x", [(500, "48.9"), (30, "44.6"), (500, "62.3"), (489, "63.7"), (198, "68.0")])
def test_audit_b_infeasible(N, x):
    assert not s.from_percentages(N, x, "0.0").feasible


def test_audit_b_feasible():
    assert s.from_percentages(489, "70.3", "0.0").feasible


@pytest.mark.parametrize(
    "N,a,b,k,pl",
    [(30, "56.7", "50.0", 2, "0.500"), (500, "93.0", "92.6", 2, "0.500"), (164, "89.0", "88.4", 1, "1.000")],
)
def test_audit_b_impossible(N, a, b, k, pl):
    rr = s.from_percentages(N, a, b)
    assert rr.verdict == "Impossible" and rr.result.k == k and f"{rr.p_lower:.3f}" == pl


def test_audit_b_undetermined_and_guaranteed():
    u = s.from_percentages(198, "59.6", "56.6")
    assert u.verdict == "Undetermined" and f"{u.result.phi_star:.3f}" == "0.940"
    g = s.from_percentages(30, "80.0", "23.3")
    assert g.verdict == "Guaranteed" and f"{g.p_upper:.4f}" == "0.0023"
    assert f"{s.guarantee_threshold(30, 0.517):.1f}" == "34.9"


def test_pooling_example():
    tabs = [(100, 50, 47)] * 5
    f = s.fisher_range(tabs)
    assert f"{f.T_max:.2f}" == "20.79" and f.T_max <= 20.795
    assert f"{f.p_lower:.4f}" == "0.0226"
    pb = s.pooled_bounds(tabs)
    assert pb.K == 15 and s.p_exact_fraction(15, 0) == Fraction(1, 2**14)
    assert pb.p_lower == 2.0**-14


@needs_scipy
@pytest.mark.slow
@pytest.mark.parametrize("N", [20, 60, 100, 200, 500])
def test_suissa_shuster(N):
    from sixitem.unconditional import p_suissa_shuster

    assert p_suissa_shuster(3, 0, N) >= 0.097
    assert p_suissa_shuster(5, 0, N) <= 0.05
    if N in (20, 60, 100):
        assert p_suissa_shuster(4, 0, N) > 0.05


def test_cli_table_matches_paper_table3():
    import io

    from sixitem.cli import main

    out = io.StringIO()
    assert main(["table"], out) == 0
    rows = {int(line.split()[0]): line.split()[1:] for line in out.getvalue().splitlines()[2:]}
    for N, expected in TABLE3.items():
        assert rows[N] == list(expected), N
