# SPDX-License-Identifier: MIT
"""Scan sixitem-release/ for identifying strings before anything is shared.

Usage: python tools/anonymity_scan.py --terms PATH_OUTSIDE_REPO
The terms file (one string per line: names, user names, institution, e-mail domains) must
live outside the repository so that the scan itself never leaks them. Generic patterns
(personal e-mail domains, .edu addresses, home-directory paths) are always checked.
Exit code 1 if anything is found.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "dist", "build", "site", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "calculator", ".hypothesis"}
GENERIC = [r"@gmail\.", r"@[\w.-]+\.edu\b", r"[A-Za-z]:[\\/]Users[\\/]", r"/Users/[A-Za-z]", r"/home/[A-Za-z]", r"OneDrive"]
BINARY = {".png", ".pdf", ".whl", ".gz", ".zip", ".parquet"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--terms", help="file with one identifying string per line (keep it outside the repo)")
    args = ap.parse_args()
    pats = [re.compile(p) for p in GENERIC]
    if args.terms:
        for line in Path(args.terms).read_text(encoding="utf-8").splitlines():
            if line.strip():
                pats.append(re.compile(re.escape(line.strip()), re.IGNORECASE))
    hits = 0
    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT)
        if not p.is_file() or any(part in SKIP_DIRS for part in rel.parts) or rel.as_posix() == "tools/anonymity_scan.py":
            continue
        data = p.read_bytes()
        if p.suffix in BINARY:
            text = data.decode("latin-1")  # metadata strings inside PDFs/PNGs
        else:
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                text = data.decode("latin-1")
        for pat in pats:
            for m in pat.finditer(text):
                hits += 1
                line = text.count("\n", 0, m.start()) + 1
                print(f"{rel.as_posix()}:{line}: matches {pat.pattern!r}")
    print(f"{hits} findings" if hits else "OK: no identifying strings found")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
