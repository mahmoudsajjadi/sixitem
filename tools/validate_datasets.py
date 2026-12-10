# SPDX-License-Identifier: MIT
"""Validate the dataset packages in datasets/.

Checks: schema, row counts against the paper (591 / 588 / 253 pairs; 35 claims with
3/6/1/9/16 verdicts), internal consistency of every 2x2 table and recomputed exact p-values,
no personal data (e-mail or phone patterns), SHA256SUMS, CSV == Parquet.
Run from sixitem-release/: python tools/validate_datasets.py
"""

from __future__ import annotations

import csv
import hashlib
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import sixitem as s  # noqa: E402
from build_datasets import PAIR_FIELDS  # noqa: E402

D = ROOT / "datasets"
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?<![\w.])\+?\(?\d{3}\)?[ -]\d{3}[ -]\d{4}(?![\w.])")  # e.g. (555) 123-4567
errors: List[str] = []


def check(cond: bool, msg: str) -> None:
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        errors.append(msg)


def read(path: Path) -> List[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parquet_equals(csv_path: Path) -> bool:
    import pyarrow.parquet as pq

    rows = read(csv_path)
    table = pq.read_table(csv_path.with_suffix(".parquet")).to_pylist()
    if len(rows) != len(table):
        return False
    for r, t in zip(rows, table):
        for k, v in r.items():
            tv = t[k]
            if tv is None:
                if v not in ("", "None"):
                    return False
            elif isinstance(tv, float):
                if not math.isclose(float(v), tv, rel_tol=1e-12, abs_tol=0):
                    return False
            elif str(tv) != v:
                return False
    return True


def main() -> int:
    expected = {"swe-bench-verified": 591, "swe-bench-lite": 588, "arc-challenge": 253}
    for key, n in expected.items():
        path = D / "sixitem-audit-a" / "data" / f"pairs_{key}.csv"
        rows = read(path)
        check(list(rows[0].keys()) == PAIR_FIELDS, f"{key}: schema")
        check(len(rows) == n, f"{key}: {len(rows)} pairs (paper {n})")
        bad = 0
        for r in rows:
            N, a, b = int(r["N"]), int(r["a"]), int(r["b"])
            n11, n10, n01, n00 = (int(r[c]) for c in ("n11", "n10", "n01", "n00"))
            ok = n11 + n10 + n01 + n00 == N and n11 + n10 == a and n11 + n01 == b and min(n11, n10, n01, n00) >= 0
            hi, lo = max(n10, n01), min(n10, n01)
            ok &= math.isclose(s.p_exact(hi - lo, lo), float(r["p_true_exact"]), rel_tol=1e-9)
            ok &= float(r["p_lower"]) - 1e-15 <= float(r["p_true_exact"]) <= float(r["p_upper"]) + 1e-15 or a == b
            bad += not ok
        check(bad == 0, f"{key}: tables consistent, recomputed p equals stored p, true p inside marginal bounds ({bad} bad)")
        check(parquet_equals(path), f"{key}: CSV equals Parquet")
    folds = read(D / "sixitem-audit-a" / "data" / "item_folds_swe_bench.csv")
    check(Counter(r["benchmark"] for r in folds) == {"swe-bench-verified": 500, "swe-bench-lite": 300}, "item folds: 500 + 300 ids")
    check(all(int(r["fold"]) == hashlib.sha256(f"20261123:{r['instance_id']}".encode()).digest()[0] & 1 for r in folds), "item folds: rule reproduced")

    claims = read(D / "sixitem-claims-ledger" / "data" / "claims_v2026Q4.csv")
    check(len(claims) == 35, f"claims: {len(claims)} rows (paper 35)")
    check(len({r["source"] for r in claims}) == 7, "claims: 7 sources (paper \\auditBAllNsources)")
    c = Counter(r["verdict"] for r in claims)
    check(c == {"Impossible": 3, "Infeasible at R=1": 6, "Undetermined": 1, "avg@R, no paired SE": 9, "Guaranteed": 16},
          f"claims: verdict counts {dict(c)}")
    check(all(r["URL"].startswith("https://") and r["locator"] for r in claims), "claims: every row has a URL and a locator")
    check(parquet_equals(D / "sixitem-claims-ledger" / "data" / "claims_v2026Q4.csv"), "claims: CSV equals Parquet")

    pq_rows = read(D / "sixitem-phi-priors" / "data" / "phi_quantiles.csv")
    check(len(pq_rows) == 6, "priors: 3 benchmarks x 2 family relations")

    for pkg in sorted(p for p in D.iterdir() if p.is_dir()):
        sums = (pkg / "SHA256SUMS").read_text(encoding="utf-8").split("\n")
        ok = True
        listed = set()
        for line in filter(None, sums):
            digest, rel = line.split("  ", 1)
            listed.add(rel)
            ok &= hashlib.sha256((pkg / rel).read_bytes()).hexdigest() == digest
        actual = {p.relative_to(pkg).as_posix() for p in (pkg / "data").rglob("*") if p.is_file()}
        check(ok and listed == actual, f"{pkg.name}: SHA256SUMS match all data files")
        pii = []
        for p in pkg.rglob("*"):
            if p.is_file() and p.suffix in (".csv", ".json", ".md"):
                text = p.read_text(encoding="utf-8")
                pii += [m.group(0) for m in EMAIL.finditer(text)] + [m.group(0) for m in PHONE.finditer(text)]
        check(not pii, f"{pkg.name}: no e-mail addresses or phone numbers {pii[:3]}")
        check((pkg / "README.md").exists() and (pkg / ".zenodo.json").exists(), f"{pkg.name}: card and .zenodo.json present")
    print(f"\n{'FAIL' if errors else 'OK'}: {len(errors)} failed checks")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
