# SPDX-License-Identifier: MIT
"""Generate web/tests/fixtures.json (Python reference values for the JS port) and web/data.js.

Run from sixitem-release/: python tools/make_web_fixtures.py
~500 random cases (fixed seed) plus every paper parity case.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

import sixitem as s  # noqa: E402
from sixitem import _citation  # noqa: E402
from sixitem.report import fmt_p, to_latex_sentence  # noqa: E402

FIELDS = ["k", "m_max", "p_lower", "p_upper", "verdict", "m_crit", "phi_star", "phi_max", "phi_min", "se_range_pp", "wald_width_range_pp"]


def counts_case(N, a, b, alpha=0.05, test="exact", bench=None):
    r = s.check_counts(N, a, b, alpha=alpha, test=test)
    d = r.to_dict()
    return {"kind": "counts", "args": [N, a, b, alpha, test], "bench": bench,
            "expect": {f: d[f] for f in FIELDS}, "latex": to_latex_sentence(r, bench)}


def pct_case(N, ra, rb, alpha=0.05, test="exact", bench=None):
    rr = s.from_percentages(N, ra, rb, alpha=alpha, test=test)
    exp = {"feasible": rr.feasible, "verdict": rr.verdict, "verdict_set": list(rr.verdict_set),
           "p_lower": rr.p_lower, "p_upper": rr.p_upper, "box": [list(x) for x in rr.box] if rr.box else None,
           "convention": rr.convention, "rA": rr.rA, "rB": rr.rB, "explanation": rr.explanation}
    if rr.result is not None:
        exp["result"] = {f: rr.result.to_dict()[f] for f in FIELDS}
    return {"kind": "percent", "args": [N, ra, rb, None, alpha, test], "bench": bench, "expect": exp,
            "latex": to_latex_sentence(rr, bench)}


def main() -> None:
    rng = random.Random(20261124)
    cases = []
    # paper parity cases
    for N, a, b in [(30, 24, 18), (198, 150, 142), (198, 150, 140), (500, 360, 350), (500, 365, 350),
                    (500, 350, 360), (30, 30, 20), (30, 8, 0), (100, 51, 50), (100, 50, 50)]:
        cases.append(counts_case(N, a, b))
    cases.append(counts_case(500, 360, 350, bench="SWE-bench Verified"))
    for N, ra, rb in [(500, "72.0", "70.0"), (30, "56.7", "50.0"), (500, "93.0", "92.6"), (164, "89.0", "88.4"),
                      (198, "59.6", "56.6"), (30, "80.0", "23.3"), (500, "49.2", "48.9"), (30, "56.7", "44.6"),
                      (500, "62.3", "49.2"), (489, "70.3", "63.7"), (198, "84.8", "68.0"), (1000, "60", "58"),
                      (3, "66.6", "33.3"), (198, "72.8", "50.0")]:
        cases.append(pct_case(N, ra, rb))
    cases.append(pct_case(500, "72.0", "70.0", bench="SWE-bench Verified"))
    tests = ["exact", "midp", "asymptotic", "asymptotic-cc"]
    for _ in range(300):
        N = rng.choice([rng.randint(1, 60), rng.randint(60, 600), rng.randint(600, 6000)])
        a, b = rng.randint(0, N), rng.randint(0, N)
        cases.append(counts_case(N, a, b, rng.choice([0.05, 0.01, 0.1]), rng.choice(tests)))
    for _ in range(12):  # large d: log-space path in JS (d > 5000) and Python (d > 20000)
        N = rng.randint(20_000, 60_000)
        b = rng.randint(N // 3, N // 2)
        cases.append(counts_case(N, b + rng.randint(1, 400), b))
    for _ in range(180):
        N = rng.choice([30, 60, 164, 198, 300, 489, 500, 1172, 1319, rng.randint(5, 3000)])
        dec = rng.choice([0, 1, 1, 1, 2])
        ra = f"{rng.uniform(0, 100):.{dec}f}"
        rb = f"{rng.uniform(0, 100):.{dec}f}"
        cases.append(pct_case(N, ra, rb, rng.choice([0.05, 0.01])))
    scalars = {
        "guarantee": [[N, p, a, s.guarantee_threshold(N, p, a)] for N in (5, 30, 60, 164, 198, 500, 1319, 4999)
                      for p in (0.5, 0.8, 0.9, 0.517) for a in (0.05, 0.01)],
        "tquantile": [[q, df, s.t_crit(df + 1, 2 * (1 - q))] for q in (0.975, 0.995) for df in (1, 2, 4, 29, 197, 4999)],
        "floors": [[a, s.floors(a).to_dict()] for a in (0.05, 0.01, 0.1, 0.001)],
        "fmt_p": [[p, fmt_p(p)] for p in (0.0625, 0.125, 0.5972, 0.001953125, 0.00231, 6.1e-05, 1.0, 0.0105, 0.0099999)],
        "tgrid": [[N, s.t_grid_floor(N).K] for N in (2, 3, 4, 5, 30, 500, 2000)],
    }
    from sixitem import design as D

    power_cases = []
    for _ in range(40):
        N = rng.choice([30, 60, 198, 500, 1500, 3000])
        p_b = round(rng.uniform(0.3, 0.85), 3)
        p_a = round(min(0.98, p_b + rng.uniform(0.0, 0.12)), 3)
        phi = round(rng.uniform(-0.1, 0.8), 3)
        try:
            power_cases.append([N, p_a, p_b, phi, D.mcnemar_power(N, p_a, p_b, phi)])
        except ValueError:
            continue
    scalars["design"] = {
        "power": power_cases,
        "n_floor": [[d, R, D.n_required_floor(d, R=R)] for d in (0.5, 1.0, 2.0, 5.0, 7.3) for R in (1, 4, 16)],
        "n_guar": [[d, pb, D.n_required_guaranteed(d, pb)] for d in (2.0, 5.0, 10.0) for pb in (0.5, 0.71, 0.9)],
        "n_power": [[d, pb, f, D.n_for_power(d, pb, f)] for d, pb, f in ((5.0, 0.7, 0.3), (2.0, 0.7, 0.47), (10.0, 0.5, 0.0))],
        "r_bounds_600": D.rejection_bounds(600),
    }
    out = {"generated_by": "tools/make_web_fixtures.py", "sixitem_version": s.__version__, "cases": cases, "scalars": scalars}
    path = ROOT / "web" / "tests" / "fixtures.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {len(cases)} cases to {path.relative_to(ROOT)}")

    benches = [{"id": b.id, "name": b.name, "N": b.N} for b in s.all_benchmarks()]
    data = (
        "// SPDX-License-Identifier: MIT\n// Generated by tools/make_web_fixtures.py from the Python package. Do not edit.\n"
        f"var SIXITEM_DATA = {json.dumps({'version': s.__version__, 'benchmarks': benches, 'bibtex': _citation.bibtex(), 'apa': _citation.apa()}, indent=1)};\n"
    )
    (ROOT / "web" / "data.js").write_text(data, encoding="utf-8", newline="\n")
    print("wrote web/data.js")


if __name__ == "__main__":
    main()
