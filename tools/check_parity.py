# SPDX-License-Identifier: MIT
"""Recompute every entry of tools/paper_parity.json through the public API.

Usage (from sixitem-release/): python tools/check_parity.py [--skip-slow] [--markdown FILE]
Exit code 0 only if every non-skipped entry matches the paper at its displayed precision.
Display formats: "int", "str", "bool", ".Nf" (float formatting) and "half_up2" (exact
fraction rounded half up to 2 decimals, the paper's convention for 6/(16N)-type floors).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

import sixitem as s  # noqa: E402


def audit_b_counts() -> str:
    spec = importlib.util.spec_from_file_location("run_audit", ROOT / "audits/template/run_audit.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rows = mod.run(str(ROOT / "audits/2026Q4-sample/claims.csv"))
    return ";".join(f"{k}={v}" for k, v in mod.counts(rows).items())


def render(value: Any, fmt: str) -> str:
    if fmt == "int":
        return str(int(value))
    if fmt in ("str", "bool"):
        return str(value)
    if fmt == "half_up2":
        d = Decimal(value.numerator) / Decimal(value.denominator)
        return str(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    return format(float(value), fmt)


def evaluate(entry: Dict[str, Any]) -> str:
    ns: Dict[str, Any] = {"s": s, "Fraction": Fraction, "audit_b_counts": audit_b_counts}
    if entry.get("requires") == "scipy":
        from sixitem import unconditional

        ns["s_unc"] = unconditional
    return render(eval(entry["expr"], ns), entry["fmt"])  # trusted local ledger


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-slow", action="store_true", help="skip SciPy-dependent Suissa-Shuster entries")
    ap.add_argument("--markdown", help="also write a pass/fail table to this file")
    args = ap.parse_args()
    data = json.loads((ROOT / "tools/paper_parity.json").read_text(encoding="utf-8"))
    rows, n_pass, n_fail, n_skip = [], 0, 0, 0
    for e in data["entries"]:
        if e.get("requires") == "scipy":
            if args.skip_slow or importlib.util.find_spec("scipy") is None:
                rows.append((e["id"], e["macro"] or "", e["paper"], "", "SKIP"))
                n_skip += 1
                continue
        try:
            got = evaluate(e)
        except Exception as exc:  # report, never hide
            got = f"ERROR {type(exc).__name__}: {exc}"
        ok = got == e["paper"]
        n_pass += ok
        n_fail += not ok
        rows.append((e["id"], e["macro"] or "", e["paper"], got, "PASS" if ok else "FAIL"))
    width = max(len(r[0]) for r in rows)
    for r in rows:
        print(f"{r[4]:4}  {r[0]:<{width}}  paper={r[2]}  got={r[3]}  {r[1]}")
    print(f"\n{n_pass} pass, {n_fail} fail, {n_skip} skipped of {len(rows)} entries")
    if args.markdown:
        md = ["| Status | Entry | Macro | Paper | Package |", "|---|---|---|---|---|"]
        md += [f"| {r[4]} | {r[0]} | `{r[1]}` | {r[2]} | {r[3]} |" for r in rows]
        md.append(f"\n{n_pass} pass, {n_fail} fail, {n_skip} skipped of {len(rows)} entries.")
        Path(args.markdown).write_text("\n".join(md) + "\n", encoding="utf-8")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
