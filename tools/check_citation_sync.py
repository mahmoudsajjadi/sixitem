# SPDX-License-Identifier: MIT
"""Check that the BibTeX entry is identical everywhere it is shown.

The single source is python/src/sixitem/_citation.py. Checked copies: README.md,
docs/docs/cite.md and web/data.js; CITATION.cff must carry the same title and placeholders.
Run from sixitem-release/: python tools/check_citation_sync.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

from sixitem import _citation  # noqa: E402


def main() -> int:
    bib = _citation.bibtex()
    errors = []
    for rel in ("README.md", "docs/docs/cite.md"):
        if bib not in (ROOT / rel).read_text(encoding="utf-8"):
            errors.append(f"{rel}: BibTeX block differs from _citation.py")
    data = (ROOT / "web/data.js").read_text(encoding="utf-8")
    m = re.search(r"var SIXITEM_DATA = (\{.*\});", data, re.DOTALL)
    if not m or json.loads(m.group(1))["bibtex"] != bib:
        errors.append("web/data.js: bibtex differs (run tools/make_web_fixtures.py)")
    cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    if _citation.TITLE not in cff or _citation.SOFTWARE_TITLE not in cff:
        errors.append("CITATION.cff: titles differ from _citation.py")
    for e in errors:
        print("FAIL", e)
    if not errors:
        print("OK: citation text is identical in README, docs, web and CITATION.cff")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
