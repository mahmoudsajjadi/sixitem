# SPDX-License-Identifier: MIT
"""Empirical correlation priors (predictive, not a test)."""

from __future__ import annotations

import io

import pytest

from sixitem import priors as P
from sixitem.cli import main


def test_priors_reproduce_paper_audit_a():
    # paper macros: \auditASwePhiPninety 0.47, \auditALitePhiPninety 0.48, \auditANoncodePhiPninety 0.66,
    # \auditASweCrossN 152, \auditALiteCrossN 108, pairs 591 / 588 / 253, models 35 / 35 / 23
    v, lite, arc = (P.prior_summary(k) for k in ("swe-bench-verified", "swe-bench-lite", "arc-challenge"))
    assert f"{v['cross_family']['q90']:.2f}" == "0.47"
    assert f"{lite['cross_family']['q90']:.2f}" == "0.48"
    assert f"{arc['cross_family']['q90']:.2f}" == "0.66"
    assert (v["cross_family"]["n_pairs"], lite["cross_family"]["n_pairs"]) == (152, 108)
    assert (v["n_pairs"], lite["n_pairs"], arc["n_pairs"]) == (591, 588, 253)
    assert (v["n_models"], lite["n_models"], arc["n_models"]) == (35, 35, 23)
    assert "values" not in v["cross_family"]
    assert P.available_priors() == ["arc-challenge", "swe-bench-lite", "swe-bench-verified"]


def test_prob_significant():
    assert P.prob_significant(30, 17, 15).probability == 0.0  # Impossible
    assert P.prob_significant(30, 24, 7).probability == 1.0  # Guaranteed
    hi = P.prob_significant(500, 360, 350)  # phi* = 0.904: almost no cross-family pair reaches it
    assert hi.verdict == "Undetermined" and hi.probability < 0.05 and "not a hypothesis test" in hi.note
    lo = P.prob_significant(500, 380, 350)  # larger gain, lower phi*
    assert lo.phi_star < hi.phi_star and lo.probability >= hi.probability
    vals = P._get("swe-bench-verified")["cross_family"]["values"]
    exp = sum(x >= lo.phi_star for x in vals) / len(vals)
    assert abs(lo.probability - exp) < 1e-12
    with pytest.raises(KeyError):
        P.prob_significant(500, 360, 350, prior="nope")
    assert P.prob_significant(500, 360, 350).to_dict()["prior"] == "swe-bench-verified"


def test_cli_prior():
    out = io.StringIO()
    assert main(["500", "72.0", "70.0", "--prior", "swe-bench-lite"], out) == 0
    assert "under the swe-bench-lite prior" in out.getvalue() and "not a test" in out.getvalue()
    out = io.StringIO()
    assert main(["1000", "60", "58", "--percent", "--prior", "swe-bench-lite"], out) == 0
    assert "not applied" in out.getvalue()
    assert main(["500", "72.0", "70.0", "--prior", "x"], io.StringIO()) == 2
