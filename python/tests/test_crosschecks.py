# SPDX-License-Identifier: MIT
"""Cross-checks against SciPy and statsmodels when they are installed."""

from __future__ import annotations

import importlib.util
import math
import random

import pytest

import sixitem as s
from conftest import needs_scipy
from sixitem import _special as sp


@needs_scipy
def test_exact_vs_binomtest():
    from scipy import stats

    rng = random.Random(1)
    for _ in range(300):
        k, m = rng.randint(1, 80), rng.randint(0, 300)
        ref = stats.binomtest(k + m, k + 2 * m, 0.5).pvalue
        assert math.isclose(s.p_exact(k, m), ref, rel_tol=1e-9, abs_tol=1e-15)


@needs_scipy
def test_log_space_branch_agrees():
    from scipy import stats

    for d, m in [(20_001, 9_900), (30_000, 14_800), (50_001, 24_850), (100_000, 49_700)]:
        ref = float(stats.binom.cdf(m, d, 0.5))
        assert math.isclose(sp.binom_half_cdf(d, m), ref, rel_tol=1e-12)
    # continuity across the exact/log switch
    exact = sp._binom_cumsum_int(20_000, 9_900) / (1 << 20_000)
    logv = math.exp(sp.log_binom_half_cdf(20_000, 9_900))
    assert math.isclose(exact, logv, rel_tol=1e-12)


def test_log_space_upper_half():
    assert math.isclose(
        math.exp(sp.log_binom_half_cdf(30_000, 15_100)),
        1 - math.exp(sp.log_binom_half_cdf(30_000, 14_899)),
        rel_tol=1e-12,
    )


@needs_scipy
def test_midp_and_asymptotic_vs_scipy():
    from scipy import stats

    for k, m in [(3, 4), (10, 140), (6, 0), (15, 18)]:
        d = k + 2 * m
        assert math.isclose(s.p_midp(k, m), s.p_exact(k, m) - stats.binom.pmf(m, d, 0.5), rel_tol=1e-12)
        assert math.isclose(s.p_asymptotic(k, m), stats.chi2.sf(k * k / d, 1), rel_tol=1e-10)
        assert math.isclose(s.p_asymptotic(k, m, cc=True), stats.chi2.sf((k - 1) ** 2 / d, 1), rel_tol=1e-10)


@needs_scipy
@pytest.mark.parametrize("alpha", [0.05, 0.01, 0.001])
def test_t_quantile_vs_scipy(alpha):
    from scipy import stats

    for df in [1, 2, 3, 4, 5, 9, 29, 59, 163, 197, 499, 1318, 4999]:
        ours = sp.t_quantile(1 - alpha / 2, df)
        assert math.isclose(ours, stats.t.ppf(1 - alpha / 2, df), rel_tol=1e-10)


@needs_scipy
def test_chi2_even_sf_vs_scipy():
    from scipy import stats

    for df in (2, 4, 10, 40):
        for x in (0.5, 3.0, 20.79, 80.0):
            assert math.isclose(sp.chi2_even_sf(x, df), stats.chi2.sf(x, df), rel_tol=1e-10)


def test_floors_closed_form():
    for alpha in (0.05, 0.01, 0.1, 0.001):
        c = sp.chi2_1_quantile(1 - alpha)
        f = s.floors(alpha)
        assert f.exact == math.ceil(math.log2(2 / alpha) - 1e-12)
        assert f.mid == math.ceil(math.log2(1 / alpha) - 1e-12)
        assert math.ceil(c - 1e-9) == f.U
        assert math.ceil(((2 + c) + math.sqrt(c * c + 4 * c)) / 2 - 1e-9) == f.CC


@pytest.mark.skipif(importlib.util.find_spec("statsmodels") is None, reason="statsmodels not installed")
def test_vs_statsmodels():
    from statsmodels.stats.contingency_tables import mcnemar

    for n10, n01 in [(15, 5), (20, 10), (8, 0), (30, 29)]:
        ref = mcnemar([[100, n10], [n01, 100]], exact=True).pvalue
        assert math.isclose(s.p_exact(n10 - n01, n01), ref, rel_tol=1e-9)
