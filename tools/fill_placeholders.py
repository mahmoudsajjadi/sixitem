# SPDX-License-Identifier: MIT
"""Render {{PLACEHOLDER}} tokens from release.toml.

Usage (from sixitem-release/):
  python tools/fill_placeholders.py --check       list every placeholder; exit 1 if any remain
  python tools/fill_placeholders.py --in-place    substitute filled values in all text files
  python tools/fill_placeholders.py --out DIR     write a rendered copy to DIR (tree unchanged)

Only tokens of the form two braces + UPPER_CASE + two braces are touched; GitHub
Actions expressions such as "${{ github.ref }}" are not matched.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parents[1]
TOKEN = re.compile(r"\{\{([A-Z][A-Z0-9_]*)\}\}")
TEXT_EXT = {
    ".py", ".md", ".toml", ".cfg", ".txt", ".yml", ".yaml", ".json", ".cff", ".html", ".js", ".mjs",
    ".css", ".tex", ".sty", ".bib", ".R", ".r", ".Rd", ".Rmd", ".ipynb", ".svg", ".csv", "",
}
SKIP_DIRS = {".git", "dist", "build", "site", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules", ".local"}


def load_config() -> tuple[Dict[str, str], List[str]]:
    cfg = tomllib.loads((ROOT / "release.toml").read_text(encoding="utf-8"))
    return dict(cfg.get("placeholders", {})), list(cfg.get("fill", {}).get("exclude", []))


def files(exclude: List[str]) -> List[Path]:
    out = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel in exclude or p.suffix not in TEXT_EXT:
            continue
        out.append(p)
    return out


def scan(paths: List[Path]) -> Dict[str, Dict[str, int]]:
    found: Dict[str, Dict[str, int]] = defaultdict(dict)
    for p in paths:
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for name in TOKEN.findall(text):
            rel = p.relative_to(ROOT).as_posix()
            found[name][rel] = found[name].get(rel, 0) + 1
    return found


def render(text: str, values: Dict[str, str]) -> str:
    return TOKEN.sub(lambda m: values[m.group(1)] if values.get(m.group(1)) else m.group(0), text)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--in-place", action="store_true")
    g.add_argument("--out")
    args = ap.parse_args()
    values, exclude = load_config()
    paths = files(exclude)
    if args.check:
        found = scan(paths)
        unknown = sorted(set(found) - set(values))
        for name in sorted(found):
            state = "filled" if values.get(name) else "EMPTY"
            total = sum(found[name].values())
            print(f"{name:<14} {state:<7} {total:>4} occurrences in {len(found[name])} files")
        if unknown:
            print(f"Unknown placeholders (not in release.toml): {unknown}")
        remaining = [n for n in found if not values.get(n)]
        if remaining or unknown:
            print(f"\nFAIL: {len(remaining)} placeholders still empty; release builds must not proceed.")
            return 1
        print("\nOK: every placeholder has a value (run --in-place to render).")
        return 0
    empty = sorted(k for k, v in values.items() if not v)
    if empty:
        print(f"refusing to render: empty values for {empty}", file=sys.stderr)
        return 1
    if args.out:
        dest = Path(args.out).resolve()
        if dest.exists():
            print(f"{dest} exists; choose a new directory", file=sys.stderr)
            return 1
        shutil.copytree(ROOT, dest, ignore=shutil.ignore_patterns(*SKIP_DIRS))
        base = dest
    else:
        base = ROOT
    n = 0
    for p in paths:
        target = base / p.relative_to(ROOT)
        text = target.read_text(encoding="utf-8")
        new = render(text, values)
        if new != text:
            target.write_text(new, encoding="utf-8", newline="")
            n += 1
    print(f"rendered placeholders in {n} files under {base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
