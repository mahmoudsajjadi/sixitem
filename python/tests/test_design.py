# SPDX-License-Identifier: MIT
"""Benchmark design module: power, required N, and agreement with Monte Carlo."""

from __future__ import annotations

import io
import json
import math
import random

import pytest

import sixitem as s
from sixitem import design as D
from sixitem.cli import main


def test_cells_and_frechet():
    c = D.cell_probabilities(0.72, 0.70, 0.47)
    assert math.isclose(c.p11 + c.p10, 0.72) and math.isclose(c.p11 + c.p01, 0.70)
    assert math.isclose(c.p11 + c.p10 + c.p01 + c.p00, 1.0)
    # eq. (12) round trip at the expected counts
    N = 10_000
    a, b, m = 0.72 * N, 0.70 * N, c.p01 * N
    phi = (b * (N - a) - N * m) / math.sqrt(a * (N - a) * b * (N - b))
    assert math.isclose(phi, 0.47, rel_tol=1e-9)
    with pytest.raises(ValueError, match="Frechet"):
        D.cell_probabilities(0.9, 0.2, 0.9)
    for bad in ((0.0, 0.5, 0.1), (0.5, 1.0, 0.1), (0.5, 0.5, 1.5)):
        with pytest.raises(ValueError):
            D.cell_probabilities(*bad)


def test_rejection_region_brute_force():
    r = D.rejection_bounds(300)
    for d in range(301):
        for n01 in range(d // 2 + 1):
            k = d - 2 * n01
            assert (n01 <= r[d]) == (k >= 1 and s.p_exact(k, n01) <= 0.05), (d, n01)
    assert D.rejection_bounds(10) == r[:11]  # cache slice


def test_floor_and_guarantee_n():
    assert D.n_required_floor(2.0) == 300 and D.n_required_floor(5.0) == 120 == s.n_min(0.05)
    assert D.n_required_floor(2.0, R=16) == 19
    n = D.n_required_guaranteed(2.0, 0.71)
    assert s.guarantee_threshold(n, 0.71) <= 2.0 < s.guarantee_threshold(n - 1, 0.71)
    for bad in (0, -1):
        with pytest.raises(ValueError):
            D.n_required_floor(bad)
        with pytest.raises(ValueError):
            D.n_required_guaranteed(bad, 0.5)
    with pytest.raises(ValueError):
        D.n_required_guaranteed(2.0, 1.0)


def test_power_limits():
    assert D.mcnemar_power(5, 0.9, 0.1, 0.0) == 0.0  # N below the six-item floor
    assert D.mcnemar_power(2000, 0.9, 0.5, 0.0) > 0.999
    # equal accuracies: power is the one-sided size, at most alpha / 2
    assert D.mcnemar_power(500, 0.7, 0.7, 0.3) <= 0.025 + 1e-12


def test_n_for_power_is_first_crossing_locally():
    n = D.n_for_power(5.0, 0.70, 0.3, power=0.8)
    assert D.mcnemar_power(n, 0.75, 0.70, 0.3) >= 0.8 > D.mcnemar_power(n - 1, 0.75, 0.70, 0.3)
    with pytest.raises(ValueError):
        D.n_for_power(5.0, 0.70, 0.3, power=1.2)
    assert D.n_for_power(0.01, 0.5, 0.0, n_max=100) is None


def test_power_curve_and_design_report():
    rows = D.power_curve([50, 100], 0.8, 0.7, [0.0, 0.5])
    assert len(rows) == 4 and rows[1]["power"] >= rows[0]["power"]
    rep = D.design(2.0, 0.70, 0.47)
    assert (rep.n_floor, rep.n_guaranteed) == (300, 5570)
    assert rep.n_power_phi075 < rep.n_power < rep.n_power_phi0
    assert D.design(5.0, 0.93, 0.0).n_power_phi075 is None  # phi = 0.75 infeasible at these accuracies


def test_cli_design():
    out = io.StringIO()
    assert main(["design", "--delta", "2.0", "--pb", "0.70", "--phi", "0.47", "--power", "0.8"], out) == 0
    text = out.getvalue()
    assert "N = 4379" in text and "N >= 300" in text and "N >= 5570" in text
    out = io.StringIO()
    assert main(["design", "--delta", "5", "--pb", "0.7", "--json"], out) == 0
    assert json.loads(out.getvalue())["n_floor"] == 120
    assert main(["design", "--delta", "5", "--pb", "0.9", "--phi", "0.99"], io.StringIO()) == 2


def test_power_vs_monte_carlo_20_configs():
    np = pytest.importorskip("numpy")
    rng = random.Random(20261124)
    gen = np.random.default_rng(20261124)
    worst = 0.0
    for _ in range(20):
        N = rng.choice([30, 60, 120, 198, 300, 500])
        p_b = rng.uniform(0.3, 0.8)
        p_a = min(0.97, p_b + rng.uniform(0.0, 0.15))
        while True:
            phi = rng.uniform(-0.2, 0.8)
            try:
                c = D.cell_probabilities(p_a, p_b, phi)
                break
            except ValueError:
                continue
        exact = D.mcnemar_power(N, p_a, p_b, phi)
        draws = gen.multinomial(N, [c.p11, c.p10, c.p01, c.p00], size=100_000)
        d = draws[:, 1] + draws[:, 2]
        k = draws[:, 1] - draws[:, 2]
        n01 = draws[:, 2]
        # reject with the exact test on each simulated table (memoised per (k, n01))
        memo: dict = {}

        def rej(kk: int, mm: int, memo: dict = memo) -> bool:
            if kk < 1:
                return False
            if (kk, mm) not in memo:
                memo[(kk, mm)] = s.p_exact(kk, mm) <= 0.05
            return memo[(kk, mm)]

        mc = float(np.mean([rej(int(a), int(b)) for a, b in zip(k, n01)]))
        se = max(math.sqrt(mc * (1 - mc) / 100_000), 1e-6)
        z = abs(exact - mc) / se
        worst = max(worst, z)
        assert z <= 3.0, (N, p_a, p_b, phi, exact, mc, z)
        assert d.max() <= N
    print(f"largest |exact - MC| / SE over 20 configurations: {worst:.2f}")
