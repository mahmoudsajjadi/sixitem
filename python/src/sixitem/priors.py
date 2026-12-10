# SPDX-License-Identifier: MIT
"""Empirical item-correlation priors: from "Undetermined" to an estimated probability.

PREDICTIVE, NOT A TEST. ``prob_significant`` reports the share of model pairs in a
reference panel whose item correlation is at least the tipping point ``phi*`` of the claim
(Proposition 2). It assumes the two systems behave like the panel's cross-family pairs. The
priors come from the paper's Audit A (SWE-bench Verified and Lite, ARC-Challenge); see
``priors/DATASET_CARD.md`` and ``priors/VALIDATION.md`` for construction and calibration,
which is poor in the middle of the probability range.
"""

from __future__ import annotations

import json
from bisect import bisect_left
from dataclasses import asdict, dataclass
from functools import lru_cache
from importlib import resources
from typing import Any, Dict, List, Optional

from .core import check_counts

PRIOR_IDS = ("swe-bench-verified", "swe-bench-lite", "arc-challenge")


@lru_cache(maxsize=1)
def _load() -> Dict[str, Any]:
    text = resources.files("sixitem").joinpath("data/phi_priors.json").read_text(encoding="utf-8")
    data: Dict[str, Any] = json.loads(text)
    return data


def available_priors() -> List[str]:
    """Identifiers of the shipped priors."""
    return sorted(_load()["priors"])


def prior_summary(prior: str) -> Dict[str, Any]:
    """Quantiles, counts and provenance of a prior (without the raw value list)."""
    p = _get(prior)
    out = {k: v for k, v in p.items() if k != "cross_family"}
    out["cross_family"] = {k: v for k, v in p["cross_family"].items() if k != "values"}
    return out


def _get(prior: str) -> Dict[str, Any]:
    pri: Dict[str, Any] = _load()["priors"]
    if prior not in pri:
        raise KeyError(f"unknown prior {prior!r}; available: {', '.join(sorted(pri))}")
    out: Dict[str, Any] = pri[prior]
    return out


@dataclass(frozen=True)
class ProbSignificant:
    """Estimated probability that the unobserved paired table is significant."""

    prior: str
    verdict: str
    phi_star: Optional[float]
    probability: float
    n_reference_pairs: int
    note: str = "Predictive estimate from an empirical prior, not a hypothesis test."

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def prob_significant(
    N: int, a: int, b: int, prior: str = "swe-bench-verified", alpha: float = 0.05
) -> ProbSignificant:
    """P(phi_hat >= phi*) under the prior's cross-family item correlations.

    Impossible claims return 0 and Guaranteed claims return 1 (no prior needed).
    """
    values: List[float] = _get(prior)["cross_family"]["values"]
    r = check_counts(N, a, b, alpha=alpha)
    if r.verdict == "Impossible":
        prob = 0.0
    elif r.verdict == "Guaranteed":
        prob = 1.0
    else:
        assert r.phi_star is not None
        prob = (len(values) - bisect_left(values, r.phi_star - 1e-12)) / len(values)
    return ProbSignificant(prior, r.verdict, r.phi_star, prob, len(values))
