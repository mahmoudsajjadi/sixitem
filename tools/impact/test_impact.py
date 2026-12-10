# SPDX-License-Identifier: MIT
"""Offline tests of the impact tracker parsers (run: python -m pytest tools/impact)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import impact  # noqa: E402


def test_parsers():
    assert impact.pypi_last_month({"data": {"last_day": 1, "last_week": 7, "last_month": 30}}) == 30
    assert impact.pypi_last_month(None) is None
    assert impact.github_counts({"stargazers_count": 864, "forks_count": 301, "subscribers_count": 24}) == (864, 301, 24)
    assert impact.github_counts(None) == (None, None, None)
    assert impact.s2_citations({"citationCount": 5}) == 5 and impact.s2_citations(None) is None
    # shape confirmed live on 2026-11-24 (OpenAlex works/doi:10.48550/arXiv.2311.12022)
    assert impact.openalex_citations({"id": "https://openalex.org/W4388926373", "cited_by_count": 2265}) == 2265


def test_dashboard_handles_missing():
    rows = [{"date": "2026-12-01", "pypi_last_month": None, "github_stars": 3, "notes": "pypistats HTTP 429"}]
    text = impact.dashboard(rows)
    assert "| 2026-12-01 |  | 3 |" in text
