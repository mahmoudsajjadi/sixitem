# SPDX-License-Identifier: MIT
"""Build audits/2026Q4-sample/claims.csv from the project's Audit B ledger (read-only copy).

Inputs (outside sixitem-release, read only): ../data/audit_b_all.csv and
../data/audit_b_additional_22.csv. URLs for the five Table 6 sources are the ones in the
paper's bibliography. Run from sixitem-release/: python tools/build_audit_sample.py
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT.parent / "data"
OUT = ROOT / "audits" / "2026Q4-sample" / "claims.csv"
FIELDS = ["source", "URL", "locator", "benchmark", "N", "R", "model_A", "score_A", "model_B", "score_B", "notes"]

# Source prefix -> (URL from the paper's bibliography, locator)
TABLE7 = {
    "DeepSeek-R1 v1 (Tab. 4)": ("https://arxiv.org/abs/2501.12948v1", "Table 4 (arXiv v1)"),
    "s1 v3 (Tab. 1)": ("https://arxiv.org/abs/2501.19393v3", "Table 1 (arXiv v3)"),
    "LIMO v3 (Tab. 1)": ("https://arxiv.org/abs/2502.03387v3", "Table 1 (arXiv v3)"),
    "Llama 3.3 Card (Meta 2024)": (
        "https://github.com/meta-llama/llama-models/blob/main/models/llama3_3/MODEL_CARD.md",
        "Benchmark table",
    ),
    "Claude 3.7 Report (2025)": ("https://www.anthropic.com/news/claude-3-7-sonnet", "Benchmark table and footnotes"),
}


def main() -> None:
    with open(DATA / "audit_b_additional_22.csv", newline="", encoding="utf-8") as f:
        extra = list(csv.DictReader(f))
    meta = {}
    for r in extra:
        key = (r["source"], r["benchmark"], r["model_A"], r["model_B"])
        meta[key] = (r["source_url"], r["source_locator"], r.get("source_note", ""))
    with open(DATA / "audit_b_all.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        key = (r["source"], r["benchmark"], r["model_A"], r["model_B"])
        if key in meta:
            url, loc, note = meta[key]
        elif r["source"] in TABLE7:
            url, loc = TABLE7[r["source"]]
            note = "Paper Table 6 row; see the paper's protocol notes (Appendix B)."
        else:
            raise SystemExit(f"no URL for source {r['source']!r}")
        ra, rb = int(r["R_A"]), int(r["R_B"])
        R = max(ra, rb)
        if ra != rb:
            note = (note + f" R_A = {ra}, R_B = {rb}.").strip()
        out.append({
            "source": r["source"], "URL": url, "locator": loc, "benchmark": r["benchmark"], "N": r["N"],
            "R": R, "model_A": r["model_A"], "score_A": r["p_A_pct"], "model_B": r["model_B"],
            "score_B": r["p_B_pct"], "notes": note,
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(f"wrote {len(out)} rows to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
