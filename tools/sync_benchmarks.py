# SPDX-License-Identifier: MIT
"""Generate python/src/sixitem/data/benchmarks.json from the YAML.

Usage: python tools/sync_benchmarks.py [--check]
--check exits 1 if the JSON files are out of date. Requires PyYAML.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
YAML = ROOT / "python/src/sixitem/data/benchmarks.yaml"
OUTS = [ROOT / "python/src/sixitem/data/benchmarks.json"]  # the web page uses web/data.js (make_web_fixtures.py)


def render() -> str:
    import yaml  # type: ignore[import-untyped]

    data = yaml.safe_load(YAML.read_text(encoding="utf-8"))
    for e in data["benchmarks"]:
        missing = {"id", "name", "N", "source_url_or_note"} - set(e)
        if missing:
            raise SystemExit(f"{e.get('id')}: missing {sorted(missing)}")
        e.setdefault("aliases", [])
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text = render()
    stale = [p for p in OUTS if not p.exists() or p.read_text(encoding="utf-8") != text]
    if args.check:
        for p in stale:
            print(f"out of date: {p.relative_to(ROOT)}")
        return 1 if stale else 0
    for p in OUTS:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
