# SPDX-License-Identifier: MIT
"""Recompute every problem-set answer and confirm teaching/answers.json and solutions.md match.

Run from sixitem-release/: python tools/check_teaching.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from make_teaching import exercises  # noqa: E402


def main() -> int:
    stored = json.loads((ROOT / "teaching" / "answers.json").read_text(encoding="utf-8"))
    sol = (ROOT / "teaching" / "solutions.md").read_text(encoding="utf-8")
    fails = 0
    for i, (_, fn) in enumerate(exercises(), 1):
        ans = fn()
        ok = stored.get(str(i)) == ans and f"{i}. {ans}" in sol
        fails += not ok
        print(("PASS " if ok else "FAIL ") + f"exercise {i}: {ans}")
    print(f"{8 - fails} of 8 answers reproduced")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
