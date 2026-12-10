# SPDX-License-Identifier: MIT
"""Property tests (hypothesis) for monotonicity, sharpness and the verdict partition."""

from __future__ import annotations

import itertools
import math
from fractions import Fraction

from hypothesis import assume, given, settings
from hypothesis import strategies as st

import sixitem as s
from sixitem.paired import exact_mcnemar, paired_avg, table_from_counts

ks = st.integers(min_value=1, max_value=60)
ms = st.integers(min_value=0, max_value=200)


@given(ks, ms)
def test_exact_nondecreasing(k, m):
    a, b = s.p_exact(k, m), s.p_exact(k, m + 1)
    if k >= 2:
        assert b > a
    else:
        assert b == a == 1.0


@given(ks, ms)
def test_exact_step_identity(k, m):
    # Lemma 1, eq. (5), in exact arithmetic
    d = k + 2 * m
    pi = lambda j: Fraction(math.comb(d, j), 2**d) if 0 <= j <= d else Fraction(0)  # noqa: E731
    assert s.p_exact_fraction(k, m + 1) - s.p_exact_fraction(k, m) == (pi(k + m - 1) - pi(k + m)) / 2


@given(ks, ms)
def test_midp_strictly_increasing(k, m):
    assert s.p_midp(k, m + 1) > s.p_midp(k, m)


@given(ks, ms)
def test_asymptotic_monotone(k, m):
    assert s.p_asymptotic(k, m + 1) > s.p_asymptotic(k, m)
    if k >= 2:
        assert s.p_asymptotic(k, m + 1, cc=True) > s.p_asymptotic(k, m, cc=True)


tables = st.tuples(*(st.integers(0, 60) for _ in range(4))).filter(lambda t: sum(t) > 0)


@given(tables)
def test_true_p_inside_bounds(t):
    n11, n10, n01, n00 = t
    u, v = table_from_counts(n11, n10, n01, n00)
    s.bounds_vs_truth(u, v)  # raises if outside


@given(st.integers(2, 300), st.data())
def test_phi_affine_decreasing(N, data):
    a = data.draw(st.integers(1, N - 1))
    b = data.draw(st.integers(1, N - 1))
    mm = min(b, N - a) if a >= b else min(a, N - b)
    assume(mm >= 2)
    p0, p1, p2 = (s.phi_of_m(N, a, b, m) for m in (0, 1, 2))
    assert p1 < p0 and math.isclose(p0 - p1, p1 - p2, rel_tol=1e-9, abs_tol=1e-12)


@given(st.integers(1, 400), st.data(), st.sampled_from([0.05, 0.01, 0.1]))
@settings(max_examples=200)
def test_verdict_definition(N, data, alpha):
    a = data.draw(st.integers(0, N))
    b = data.draw(st.integers(0, N))
    r = s.check_counts(N, a, b, alpha=alpha)
    if a - b <= 0 or r.p_lower > alpha:
        assert r.verdict == "Impossible"
    elif r.p_upper <= alpha:
        assert r.verdict == "Guaranteed" and r.m_max <= r.m_crit
    else:
        assert r.verdict == "Undetermined" and 0 <= r.m_crit < r.m_max
        assert s.p_exact(r.k, r.m_crit) <= alpha < s.p_exact(r.k, r.m_crit + 1)


@given(st.integers(1, 2000), st.data(), st.integers(0, 2))
@settings(max_examples=200)
def test_rounding_box_contains_truth(N, data, dec):
    a = data.draw(st.integers(0, N))
    b = data.draw(st.integers(0, N))
    ra = f"{100 * a / N:.{dec}f}"
    rb = f"{100 * b / N:.{dec}f}"
    rr = s.from_percentages(N, ra, rb)
    assert rr.feasible and rr.box is not None
    (al, ah), (bl, bh) = rr.box
    assert al <= a <= ah and bl <= b <= bh


@given(st.lists(st.integers(-3, 3), min_size=2, max_size=10))
def test_signflip_floor_bound(q):
    K = abs(sum(q))
    assume(K >= 1)
    N = len(q)
    R = 3
    x = [(max(v, 0)) / R for v in q]
    y = [(max(-v, 0)) / R for v in q]
    p = paired_avg(x, y).p_signflip
    # brute force for confirmation
    hits = sum(abs(sum(e * v for e, v in zip(eps, q))) >= K for eps in itertools.product((1, -1), repeat=N))
    assert math.isclose(p, hits / 2**N, rel_tol=1e-12)
    assert p >= 2.0 ** (1 - min(K, N)) - 1e-15


def test_exact_mcnemar_matches_counts():
    u, v = table_from_counts(300, 20, 10, 170)
    t = exact_mcnemar(u, v)
    assert (t.n10, t.n01, t.k) == (20, 10, 10) and t.p_exact == s.p_exact(10, 10)
