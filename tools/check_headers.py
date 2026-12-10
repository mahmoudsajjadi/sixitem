# SPDX-License-Identifier: MIT
"""Check that source and document files carry an SPDX license identifier in their first lines.

Run from sixitem-release/: python tools/check_headers.py
Data files (.json, .csv, .svg, images, notebooks) and generated folders are exempt.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = {".py", ".js", ".mjs", ".css", ".html", ".md", ".yml", ".yaml", ".cff", ".tex", ".sty", ".R", ".Rmd", ".lua"}
SKIP_DIRS = {".git", "dist", "build", "site", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".hypothesis", "calculator", "snapshots"}
EXEMPT = {"BUILD_LOG.md", "FINAL_REPORT.md", "RELEASE_CHECKLIST.md", "CHANGELOG.md", "README.md", "python/README.md",
          "audits/2026Q4-sample/report.md", "audits/template/report_example.md", "tools/parity_report.md"}


def main() -> int:
    missing = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if not p.is_file() or p.suffix not in CHECK or any(part in SKIP_DIRS for part in rel.parts):
            continue
        if rel.as_posix() in EXEMPT:
            continue
        head = "\n".join(p.read_text(encoding="utf-8", errors="replace").splitlines()[:20])
        if "SPDX-License-Identifier" not in head:
            missing.append(rel.as_posix())
    for m in missing:
        print("missing SPDX header:", m)
    print(f"{len(missing)} files without SPDX header" if missing else "OK: all checked files carry SPDX headers")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
