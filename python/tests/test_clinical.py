# SPDX-License-Identifier: MIT
"""Diagnostic-accuracy edition: Holm verdicts checked by brute force over compatible tables."""

from __future__ import annotations

import random

import sixitem as s
from sixitem.clinical import check_diagnostic


def holm_rejections(p1: float, p2: float, alpha: float):
    """Holm step-down for two hypotheses; returns (reject1, reject2)."""
    first, second = (0, 1) if p1 <= p2 else (1, 0)
    ps = (p1, p2)
    rej = [False, False]
    if ps[first] <= alpha / 2:
        rej[first] = True
        if ps[second] <= alpha:
            rej[second] = True
    return tuple(rej)


def tables(N: int, a: int, b: int):
    """Exact p-values for the claim a > b over every compatible table (k <= 0 never rejects)."""
    k = a - b
    if k <= 0:
        return [1.0]
    return [s.p_exact(k, m) for m in range(min(b, N - a) + 1)]


def test_holm_verdicts_brute_force():
    rng = random.Random(7)
    seen = set()
    for _ in range(400):
        n1, n2 = rng.randint(10, 60), rng.randint(10, 60)
        a1, b1 = rng.randint(0, n1), rng.randint(0, n1)
        a2, b2 = rng.randint(0, n2), rng.randint(0, n2)
        c = check_diagnostic(n1, a1, b1, n2, a2, b2)
        outcomes1, outcomes2 = set(), set()
        for p1 in tables(n1, a1, b1):
            for p2 in tables(n2, a2, b2):
                r1, r2 = holm_rejections(p1, p2, 0.05)
                outcomes1.add(r1)
                outcomes2.add(r2)
        for verdict, outs in ((c.sensitivity_holm, outcomes1), (c.specificity_holm, outcomes2)):
            expected = "Guaranteed" if outs == {True} else "Impossible" if outs == {False} else "Undetermined"
            assert verdict == expected, (n1, a1, b1, n2, a2, b2, verdict, outs)
            seen.add(verdict)
        both = {c.sensitivity.verdict, c.specificity.verdict}
        if "Impossible" in both:
            assert c.both_better == "Impossible"
        elif both == {"Guaranteed"}:
            assert c.both_better == "Guaranteed"
        else:
            assert c.both_better == "Undetermined"
    assert seen == {"Guaranteed", "Impossible", "Undetermined"}


def test_percentages_and_infeasible():
    c = check_diagnostic(150, "91.3", "86.0", 400, "90.5", "88.0")
    assert c.sensitivity.verdict == "Undetermined" and c.both_better == "Undetermined"
    d = check_diagnostic(500, "49.2", "48.9", 400, "90.5", "88.0")
    assert d.sensitivity_holm == "Infeasible" and d.both_better == "Infeasible"
    assert d.to_dict()["specificity"]["N"] == 400
