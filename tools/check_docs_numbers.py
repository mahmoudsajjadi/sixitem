# SPDX-License-Identifier: MIT
"""Recompute the numbers typed into docs/ and outreach/ and confirm each appears verbatim.

Run from sixitem-release/: python tools/check_docs_numbers.py
Each check pairs a file with a string built from library output (or from the paper's macro
files for audit and simulation figures, which the library does not compute).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))
import sixitem as s  # noqa: E402


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    w = s.check_counts(500, 360, 350)
    f05, f01 = s.floors(0.05), s.floors(0.01)
    mc = " | ".join(str(s.m_crit(k)) for k in (6, 8, 10, 15))
    rr = s.from_percentages(500, "61", "60")
    checks = [
        ("docs/docs/concepts/verdicts.md", f"| exact McNemar | {f05.exact} | {f01.exact} |"),
        ("docs/docs/concepts/verdicts.md", f"| mid-p | {f05.mid} | {f01.mid} |"),
        ("docs/docs/concepts/verdicts.md", f"| asymptotic, uncorrected | {f05.U} | {f01.U} |"),
        ("docs/docs/concepts/verdicts.md", f"| asymptotic, continuity-corrected | {f05.CC} | {f01.CC} |"),
        ("docs/docs/concepts/mcrit-phistar.md", f"| m_crit(k, 0.05) | {mc} |"),
        ("docs/docs/concepts/mcrit-phistar.md", f"φ\\* = {w.phi_star:.3f} out of a feasible maximum of {w.phi_max:.3f}"),
        ("docs/docs/concepts/mcrit-phistar.md", f"k ≥ {s.min_k_under_cap(500, 0.70, 0.47).k_min} net items (+{s.min_k_under_cap(500, 0.70, 0.47).delta_min_pp:.2f} pp)"),
        ("docs/docs/concepts/rounding.md", f"('{rr.verdict}', {rr.verdict_set!r})"),
        ("docs/docs/concepts/multiplicity.md", f"{s.bonferroni_floor(10)} for J = 10, {s.bonferroni_floor(100)} for\nJ = 100, and {s.bonferroni_floor(595)} for all J = 595"),
        ("docs/docs/concepts/multiplicity.md", f"{s.n_min(0.05)} items for 5 pp, {s.n_min(0.10)} for 10 pp"),
        ("docs/docs/concepts/pooling.md", f"T_F ≤ {s.fisher_range([(100, 50, 47)] * 5).T_max:.2f} and χ²(10) p ≥ {s.fisher_range([(100, 50, 47)] * 5).p_lower:.4f}"),
        ("docs/docs/quickstart.md", s.to_latex_sentence(s.from_percentages(500, "72.0", "70.0"), "SWE-bench Verified")),
        ("docs/docs/index.md", s.to_text(s.from_percentages(500, "72.0", "70.0"))),
        ("README.md", s.to_text(s.from_percentages(500, "72.0", "70.0"))),
        ("outreach/blog_post.md", f"p = {w.p_lower:.4f}"),
        ("outreach/blog_post.md", f"p = {w.p_upper:.3f}"),
        ("outreach/blog_post.md", f"at least **{w.phi_star:.3f}**, out of a maximum of {w.phi_max:.3f}"),
        ("outreach/blog_post.md", f"at most **{w.m_crit}** items"),
        ("docs/docs/design.md", f"| N >= {s.n_required_floor(2.0)} (6 net items) |".replace(">=", "≥")),
        ("docs/docs/design.md", f"N ≥ {s.n_required_guaranteed(2.0, 0.71):,} |"),
        ("docs/docs/design.md", f"N = {s.n_for_power(2.0, 0.70, 0.47):,} |"),
    ]
    for phi, label in ((0.0, "0"), (0.3, "0.30"), (0.47, "0.47"), (0.66, "0.66"), (0.75, "0.75")):
        row = " | ".join(f"{s.n_for_power(d, 0.70, phi):,}" for d in (2.0, 5.0, 10.0))
        checks.append(("docs/docs/design.md", f"| {label} | {row} |"))
    from sixitem.report import fmt_p

    checks.append(("docs/docs/reporting.md", f"| N ≥ {s.n_required_floor(2.0)} |"))
    checks.append(("docs/docs/reporting.md", f"| N = {s.n_for_power(2.0, 0.70, 0.47):,} |"))
    checks.append(("docs/docs/reporting.md", f"| N ≥ {s.n_required_guaranteed(2.0, 0.71):,} |"))
    from decimal import ROUND_HALF_UP, Decimal
    pp = lambda n: str((Decimal(600) / Decimal(n)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    checks.append(("docs/docs/index.md", f"On AIME (30 items) that is {pp(30).rstrip('0').rstrip('.')} percentage points"))
    checks.append(("docs/docs/index.md", f"(500 items), {pp(500).rstrip('0').rstrip('.')} points"))

    checks.append(("teaching/lecture/lecture_50min.md", "| exact p | " + " | ".join(fmt_p(s.p_exact(10, m)) for m in (0, 5, 6, 20, 140)) + " |"))
    checks.append(("teaching/lecture/lecture_50min.md", "| N | " + " | ".join(f"{s.n_for_power(5.0, 0.70, f):,}" for f in (0.0, 0.47, 0.75)) + " |"))
    checks.append(("docs/docs/clinical.md", f"(p ∈ [{fmt_p(s.check_diagnostic(120, 110, 104, 380, 342, 338).sensitivity.p_lower)}, …])"))
    import json

    val = json.loads((ROOT / "priors" / "validation.json").read_text(encoding="utf-8"))
    for key, label in (("swe-bench-verified", "Brier 0.10 on SWE-bench Verified against 0.25"), ("swe-bench-lite", "0.13 against 0.25 on Lite"), ("arc-challenge", "0.03 against 0.24 on ARC-Challenge")):
        b, base = val[key]["brier"], val[key]["brier_base_rate"]
        checks.append(("docs/docs/priors.md", label.replace(label.split()[0] if label.startswith("Brier") else label.split()[0], label.split()[0], 1)))
        assert f"{b:.2f}" in label and f"{base:.2f}" in label, (key, b, base, label)
    fails = 0
    for rel, needle in checks:
        text = (ROOT / rel).read_text(encoding="utf-8")
        ok = needle in text or needle.replace("\n", " ") in text.replace("\n", " ")
        fails += not ok
        print(("PASS " if ok else "FAIL ") + rel + ": " + needle.splitlines()[0][:90])
    print(f"{len(checks) - fails} of {len(checks)} doc numbers match the library")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
