# SPDX-License-Identifier: MIT
"""Assemble and build the documentation site.

Copies web/ to docs/docs/calculator/ and assets/badges/ to docs/docs/img/badges/ (both
generated, git-ignored), then runs ``mkdocs build --strict``. Run from sixitem-release/:
python tools/build_docs.py [--site DIR]
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "docs"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--site", default=str(ROOT / "site"))
    args = ap.parse_args()
    # Overwrite in place: cloud-synced folders can refuse directory deletion.
    shutil.copytree(ROOT / "web", DOCS / "calculator", ignore=shutil.ignore_patterns("tests"), dirs_exist_ok=True)
    shutil.copytree(ROOT / "assets" / "badges", DOCS / "img" / "badges", dirs_exist_ok=True)
    shutil.copyfile(ROOT / "priors" / "VALIDATION.md", DOCS / "priors-validation.md")
    cmd = [sys.executable, "-m", "mkdocs", "build", "--strict", "-f", str(ROOT / "docs" / "mkdocs.yml"), "-d", args.site]
    print(" ".join(cmd))
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
