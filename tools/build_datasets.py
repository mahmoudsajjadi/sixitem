# SPDX-License-Identifier: MIT
"""Build the release-ready dataset packages under datasets/ (nothing is uploaded).

- datasets/sixitem-audit-a/       per-pair tables (SWE-bench Verified, Lite, ARC-Challenge) + item folds
- datasets/sixitem-claims-ledger/ the 35 Audit B claims with Rule P verdicts (version v2026Q4)
- datasets/sixitem-phi-priors/    quantile summaries of the item-correlation priors
Each gets CSV + Parquet (pyarrow), SHA256SUMS and .zenodo.json. Cards are written by hand.
Run from sixitem-release/: python tools/build_datasets.py
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT.parent
sys.path.insert(0, str(ROOT / "python" / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import sixitem as s  # noqa: E402
from build_priors import load_pairs  # noqa: E402

PAIR_FIELDS = ["benchmark", "N", "model_A", "model_B", "family_A", "family_B", "same_family", "cross_family",
               "a", "b", "k", "m_max", "n11", "n10", "n01", "n00", "p_true_exact", "phi_true", "phi_star",
               "verdict", "m_crit", "p_lower", "p_upper"]


def write_table(rows: List[Dict], fields: List[str], base: Path) -> None:
    base.parent.mkdir(parents=True, exist_ok=True)
    with open(base.with_suffix(".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    import pyarrow as pa
    import pyarrow.parquet as pq

    table = pa.Table.from_pylist([{k: r[k] for k in fields} for r in rows])
    pq.write_table(table, base.with_suffix(".parquet"))


def checksums(folder: Path) -> None:
    lines = []
    for p in sorted((folder / "data").rglob("*")):
        if p.is_file() and p.name not in ("SHA256SUMS",):
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(folder).as_posix()}")  # data files only
    (folder / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def zenodo(folder: Path, title: str, description: str, keywords: List[str]) -> None:
    meta = {
        "title": title, "upload_type": "dataset", "description": description,
        "creators": [{"name": "Sajjadi Mohammadabadi, Seyed Mahmoud"}], "license": "cc-by-4.0", "access_right": "open",
        "keywords": keywords, "version": "v2026Q4",
        "related_identifiers": [{"identifier": "https://github.com/mahmoudsajjadi/sixitem", "relation": "isSupplementTo", "resource_type": "publication-article"}],
    }
    (folder / ".zenodo.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")


def audit_a() -> Dict[str, int]:
    out = ROOT / "datasets" / "sixitem-audit-a"
    counts = {}
    for key, pairs in load_pairs().items():
        rows = []
        for p in pairs:
            N, a, b = p["N"], p["a"], p["b"]
            hi, lo = (a, b) if a >= b else (b, a)
            r = s.check_counts(N, hi, lo)
            n11 = a - p["n10"]
            rows.append({
                "benchmark": key, "N": N, "model_A": p["model_A"], "model_B": p["model_B"],
                "family_A": p["fam_A"], "family_B": p["fam_B"], "same_family": p["same_family"],
                "cross_family": p["cross_family"], "a": a, "b": b, "k": a - b, "m_max": r.m_max,
                "n11": n11, "n10": p["n10"], "n01": p["n01"], "n00": N - n11 - p["n10"] - p["n01"],
                "p_true_exact": p["p_true"], "phi_true": p["phi"], "phi_star": r.phi_star,
                "verdict": r.verdict, "m_crit": r.m_crit, "p_lower": r.p_lower, "p_upper": r.p_upper,
            })
        write_table(rows, PAIR_FIELDS, out / "data" / f"pairs_{key}")
        counts[key] = len(rows)
    # item folds of the paper's two-fold cross-fit (SWE-bench only; instance ids are public identifiers)
    fold_rows = []
    for split, fname in (("swe-bench-verified", "swebench_verified_matrix_canonical.json"), ("swe-bench-lite", "swebench_lite_matrix_canonical.json")):
        ids = json.loads((PAPER / "data" / "audit_a_cache" / fname).read_text(encoding="utf-8"))["instances"]
        for iid in ids:
            fold_rows.append({"benchmark": split, "instance_id": iid,
                              "fold": hashlib.sha256(f"20261123:{iid}".encode()).digest()[0] & 1})
    write_table(fold_rows, ["benchmark", "instance_id", "fold"], out / "data" / "item_folds_swe_bench")
    counts["folds"] = len(fold_rows)
    zenodo(out, "sixitem Audit A: paired 2x2 tables of public LLM leaderboard submissions",
           "Per-pair paired statistics (true 2x2 table, exact McNemar p-value, item correlation, marginal-only verdict "
           "and bounds) for SWE-bench Verified, SWE-bench Lite and ARC-Challenge model pairs, from the six-item rule paper's Audit A.",
           ["McNemar test", "benchmark evaluation", "SWE-bench", "ARC-Challenge", "item correlation"])
    checksums(out)
    return counts


def claims() -> int:
    out = ROOT / "datasets" / "sixitem-claims-ledger"
    spec = importlib.util.spec_from_file_location("run_audit", ROOT / "audits/template/run_audit.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rows = mod.run(str(ROOT / "audits/2026Q4-sample/claims.csv"))
    fields = ["source", "URL", "locator", "benchmark", "N", "R", "model_A", "score_A", "model_B", "score_B", "notes", "verdict", "rule"]
    for r in rows:
        r["rule"] = "P"
    write_table(rows, fields, out / "data" / "claims_v2026Q4")
    zenodo(out, "sixitem claims ledger v2026Q4: published LLM benchmark comparisons classified by the six-item rule",
           "Hand-verified headline comparisons from technical reports and papers with exact source locators, protocol notes "
           "and Rule P verdicts (paper Appendix B). Quarterly versions.",
           ["benchmark evaluation", "reproducibility", "McNemar test", "audit"])
    checksums(out)
    return len(rows)


def priors() -> int:
    out = ROOT / "datasets" / "sixitem-phi-priors"
    data = json.loads((ROOT / "python/src/sixitem/data/phi_priors.json").read_text(encoding="utf-8"))
    rows = []
    for key, p in data["priors"].items():
        for fam in ("cross_family", "same_family"):
            row = {"prior": key, "family_relation": fam, "n_pairs": p[fam]["n_pairs"], "n_models": p["n_models"],
                   "revision": p["revision"] if isinstance(p["revision"], str) else "", "built": data["built"]}
            for qn in ("q05", "q10", "q25", "q50", "q75", "q90", "q95"):
                row[qn] = p[fam].get(qn)
            rows.append(row)
    fields = ["prior", "family_relation", "n_pairs", "n_models", "q05", "q10", "q25", "q50", "q75", "q90", "q95", "revision", "built"]
    write_table(rows, fields, out / "data" / "phi_quantiles")
    (out / "data" / "phi_priors.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    zenodo(out, "sixitem item-correlation priors for LLM benchmarks",
           "Empirical distributions of item-level correlation between model pairs on SWE-bench Verified, SWE-bench Lite and ARC-Challenge.",
           ["item correlation", "benchmark evaluation", "prior"])
    checksums(out)
    return len(rows)


if __name__ == "__main__":
    print("audit-a", audit_a())
    print("claims", claims())
    print("priors rows", priors())
