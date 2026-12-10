# SPDX-License-Identifier: MIT
"""Offline tests for the audit pipeline (run: python -m pytest audits/pipeline)."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "python" / "src"))

import discover_candidates as d  # noqa: E402
import quarterly_report as q  # noqa: E402

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
 <entry><id>http://arxiv.org/abs/2611.00001v1</id><published>2026-11-02T00:00:00Z</published>
  <title>A reasoning model</title><summary>We improve AIME and GPQA-Diamond accuracy.</summary></entry>
 <entry><id>http://arxiv.org/abs/2611.00002v1</id><published>2026-11-03T00:00:00Z</published>
  <title>A vision paper</title><summary>No language benchmarks here.</summary></entry>
</feed>"""


def test_parse_filters_benchmarks():
    rows = d.parse(FEED)
    assert [r["arxiv_id"] for r in rows] == ["2611.00001v1"]
    assert rows[0]["benchmarks_mentioned"] == "AIME;GPQA" and rows[0]["status"].startswith("candidate")


def test_query_url_and_cache(tmp_path, monkeypatch):
    url = d.query_url(0, "2026-11-01", "2026-11-30", 10)
    assert "submittedDate" in url and "max_results=10" in url
    calls = []

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            calls.append(1)
            return FEED.encode()

    monkeypatch.setattr(d.urllib.request, "urlopen", lambda *a, **k: Resp())
    monkeypatch.setattr(d.time, "sleep", lambda s: None)
    assert d.fetch(url, tmp_path) == FEED and d.fetch(url, tmp_path) == FEED
    assert len(calls) == 1  # second call served from the cache


def test_quarterly_report_counts():
    text = q.build([str(HERE.parent / "2026Q4-sample" / "claims.csv")])
    assert "| 2026Q4-sample | 35 | 3 | 6 | 0 | 1 | 9 | 16 | 17.1% |" in text
