# SPDX-License-Identifier: MIT
"""Aggregate quarterly claim ledgers into a trend report (aggregate statistics only).

Usage: python quarterly_report.py ../2026Q4-sample/claims.csv [more quarters ...] --out trends.md
Each ledger must be named <quarter>/claims.csv (the folder name is the quarter label) and is
classified with Rule P (../template/run_audit.py). The report shows verdict shares by benchmark
and quarter and the rate of printed scores that are infeasible as single runs. Rows are not
reproduced here; the per-quarter report.md lists them with exact source locators.
"""

from __future__ import annotations

import argparse
import importlib.util
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List

HERE = Path(__file__).resolve().parent
ORDER = ["Impossible", "Infeasible at R=1", "Rounding-sensitive", "Undetermined", "avg@R, no paired SE", "Guaranteed"]


def _run_audit():
    spec = importlib.util.spec_from_file_location("run_audit", HERE.parent / "template" / "run_audit.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build(ledgers: List[str]) -> str:
    ra = _run_audit()
    by_q: Dict[str, List[dict]] = {}
    for path in ledgers:
        by_q[Path(path).resolve().parent.name] = ra.run(path)
    lines = ["<!-- SPDX-License-Identifier: CC-BY-4.0 -->", "# Claim audit trends", "",
             "Aggregate statistics only; each quarter's report.md lists rows with exact source locators. "
             "Verdicts describe what printed numbers can support under the stated protocol.", "",
             "| Quarter | Comparisons | " + " | ".join(ORDER) + " | Infeasible rate |",
             "|---|---:|" + "---:|" * (len(ORDER) + 1)]
    for q, rows in sorted(by_q.items()):
        c = Counter(r["verdict"] for r in rows)
        n = len(rows)
        lines.append(f"| {q} | {n} | " + " | ".join(str(c.get(v, 0)) for v in ORDER)
                     + f" | {100 * c.get('Infeasible at R=1', 0) / n:.1f}% |")
    lines += ["", "## By benchmark", "", "| Quarter | Benchmark | Comparisons | Impossible | Undetermined | Guaranteed | Other |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for q, rows in sorted(by_q.items()):
        groups: Dict[str, Counter] = defaultdict(Counter)
        for r in rows:
            groups[r["benchmark"]][r["verdict"]] += 1
        for b, c in sorted(groups.items()):
            n = sum(c.values())
            other = n - c["Impossible"] - c["Undetermined"] - c["Guaranteed"]
            lines.append(f"| {q} | {b} | {n} | {c['Impossible']} | {c['Undetermined']} | {c['Guaranteed']} | {other} |")
    lines += ["", "Cite: The six-item rule \\citep{sixitem}.", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ledgers", nargs="+")
    ap.add_argument("--out", default="trends.md")
    a = ap.parse_args()
    Path(a.out).write_text(build(a.ledgers), encoding="utf-8", newline="\n")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
