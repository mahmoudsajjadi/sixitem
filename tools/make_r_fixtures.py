# SPDX-License-Identifier: MIT
"""Write CSV parity fixtures for the R package (r/sixitem/inst/extdata/) from the Python package.

Uses the same cases as web/tests/fixtures.json (exact test only) plus design and scalar values.
Run from sixitem-release/: python tools/make_r_fixtures.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

import sixitem as s  # noqa: E402
from sixitem import design as D  # noqa: E402

OUT = ROOT / "r" / "sixitem" / "inst" / "extdata"


def na(x):
    return "NA" if x is None else repr(float(x)) if isinstance(x, float) else x


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fx = json.loads((ROOT / "web" / "tests" / "fixtures.json").read_text(encoding="utf-8"))
    counts, pct = [], []
    for c in fx["cases"]:
        if c["kind"] == "counts" and c["args"][4] == "exact":
            N, a, b, alpha, _ = c["args"]
            r = s.check_counts(N, a, b, alpha=alpha)
            counts.append([N, a, b, alpha, r.k, r.m_max, na(r.p_lower), na(r.p_upper), r.verdict, r.m_crit,
                           na(r.phi_star), na(r.phi_max), na(r.phi_min), *([na(x) for x in r.se_range_pp] if r.se_range_pp else ["NA", "NA"])])
        elif c["kind"] == "percent" and c["args"][5] == "exact":
            N, ra, rb, _, alpha, _ = c["args"]
            rr = s.from_percentages(N, ra, rb, alpha=alpha)
            pct.append([N, ra, rb, alpha, rr.verdict, na(rr.p_lower), na(rr.p_upper)])
    write("counts.csv", ["N", "a", "b", "alpha", "k", "m_max", "p_lower", "p_upper", "verdict", "m_crit",
                         "phi_star", "phi_max", "phi_min", "se_lo", "se_hi"], counts)
    write("percent.csv", ["N", "rA", "rB", "alpha", "verdict", "p_lower", "p_upper"], pct)
    write("guarantee.csv", ["N", "pbar", "alpha", "value"], fx["scalars"]["guarantee"])
    write("power.csv", ["N", "p_a", "p_b", "phi", "power"], [r for r in fx["scalars"]["design"]["power"] if r[0] <= 1500])
    write("n_power.csv", ["delta_pp", "p_b", "phi", "n"], [[5.0, 0.7, 0.3, D.n_for_power(5.0, 0.7, 0.3)],
                                                           [10.0, 0.5, 0.0, D.n_for_power(10.0, 0.5, 0.0)]])
    write("caps.csv", ["N", "p_B", "cap", "k"], [[N, 0.7, c, s.min_k_under_cap(N, 0.7, c).k_min]
                                                 for N, c in ((500, 0.75), (500, 0.65), (500, 0.47), (198, 0.75), (198, 0.65), (1319, 0.75))])
    print(f"wrote {len(counts)} count cases, {len(pct)} percentage cases and scalars to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
