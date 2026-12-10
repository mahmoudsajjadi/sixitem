# SPDX-License-Identifier: MIT
"""List candidate papers for the quarterly claim audit from the arXiv API (metadata only).

Output: a CANDIDATE queue (candidates.csv). Nothing here is a verified claim: a person must open
each paper, extract the headline comparison by hand following the Appendix B protocol, and add
it to claims.csv with its exact locator. PDF tables are never parsed automatically.

arXiv API terms (https://info.arxiv.org/help/api/tou.html, fetched 2026-11-24): at most one
request every three seconds over a single connection; metadata is CC0; do not imply endorsement
by arXiv. This script sleeps 3.1 s between requests and caches every response on disk.

Usage: python discover_candidates.py --from 2026-10-01 --to 2026-12-31 --out candidates.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional

API = "https://export.arxiv.org/api/query"
ATOM = "{http://www.w3.org/2005/Atom}"
BENCHMARKS = {
    "aime": "AIME", "gpqa": "GPQA", "humaneval": "HumanEval", "math-500": "MATH-500",
    "math500": "MATH-500", "swe-bench": "SWE-bench", "gsm8k": "GSM8K", "mmlu": "MMLU",
}
CACHE = Path(__file__).with_name(".arxiv_cache")
_last_request = [0.0]


def fetch(url: str, cache_dir: Path = CACHE) -> str:
    """GET with a disk cache and at least 3.1 s between network requests."""
    cache_dir.mkdir(exist_ok=True)
    key = cache_dir / (hashlib.sha256(url.encode()).hexdigest() + ".xml")
    if key.exists():
        return key.read_text(encoding="utf-8")
    wait = 3.1 - (time.monotonic() - _last_request[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": "sixitem-audit-candidates (metadata only)"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        text = resp.read().decode("utf-8")
    _last_request[0] = time.monotonic()
    key.write_text(text, encoding="utf-8")
    return text


def parse(feed: str) -> List[Dict[str, str]]:
    root = ET.fromstring(feed)
    out = []
    for e in root.findall(f"{ATOM}entry"):
        text = " ".join(((e.findtext(f"{ATOM}title") or "") + " " + (e.findtext(f"{ATOM}summary") or "")).split())
        low = text.lower()
        hits = sorted({name for key, name in BENCHMARKS.items() if key in low})
        if not hits:
            continue
        out.append({
            "arxiv_id": (e.findtext(f"{ATOM}id") or "").rsplit("/abs/", 1)[-1],
            "title": " ".join((e.findtext(f"{ATOM}title") or "").split()),
            "published": (e.findtext(f"{ATOM}published") or "")[:10],
            "benchmarks_mentioned": ";".join(hits),
            "status": "candidate - not verified",
        })
    return out


def query_url(start: int, date_from: str, date_to: str, page: int) -> str:
    q = (f"(cat:cs.CL OR cat:cs.LG) AND submittedDate:[{date_from.replace('-', '')}0000 TO "
         f"{date_to.replace('-', '')}2359]")
    return API + "?" + urllib.parse.urlencode({"search_query": q, "start": start, "max_results": page,
                                               "sortBy": "submittedDate", "sortOrder": "descending"})


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="date_from", required=True)
    ap.add_argument("--to", dest="date_to", required=True)
    ap.add_argument("--max", type=int, default=500, help="maximum entries to scan")
    ap.add_argument("--page", type=int, default=100)
    ap.add_argument("--out", default="candidates.csv")
    a = ap.parse_args(argv)
    rows: List[Dict[str, str]] = []
    for start in range(0, a.max, a.page):
        entries = parse(fetch(query_url(start, a.date_from, a.date_to, min(a.page, a.max - start))))
        rows.extend(entries)
        if not entries and start > 0:
            break
    fields = ["arxiv_id", "title", "published", "benchmarks_mentioned", "status"]
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} candidates written to {a.out} (unverified; extract claims by hand)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
