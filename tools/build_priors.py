# SPDX-License-Identifier: MIT
"""Build the empirical item-correlation priors and their held-out validation.

Inputs (read only, outside sixitem-release): ../outputs/audit_a_pairs.csv (SWE-bench Verified
and Lite, experiments commit in ../manuscript/audit_a_numbers.tex) and
../artifacts/audit_a_noncoding/pairwise_bounds.csv + manifest.json (ARC-Challenge, archived
Open LLM Leaderboard details). Only derived pair statistics are used.

Outputs:
  python/src/sixitem/data/phi_priors.json   prior used by sixitem.priors.prob_significant
  priors/validation.json, priors/VALIDATION.md   leave-pair-models-out Brier score and calibration
Run from sixitem-release/: python tools/build_priors.py
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path
from statistics import quantiles
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT.parent
sys.path.insert(0, str(ROOT / "python" / "src"))

QS = (5, 10, 25, 50, 75, 90, 95)
DATE = "2026-11-24"


def q(values: List[float]) -> Dict[str, float]:
    # Linear interpolation between order statistics (numpy's default, used by the paper's scripts)
    cuts = quantiles(sorted(values), n=100, method="inclusive")
    return {f"q{p:02d}": round(cuts[p - 1], 6) for p in QS}


def load_pairs() -> Dict[str, List[dict]]:
    out: Dict[str, List[dict]] = {"swe-bench-verified": [], "swe-bench-lite": [], "arc-challenge": []}
    with open(PAPER / "outputs" / "audit_a_pairs.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = "swe-bench-verified" if r["benchmark"] == "SWE-bench Verified" else "swe-bench-lite"
            cross = r["same_family"] == "False" and "other" not in (r["fam_A"], r["fam_B"])
            out[key].append({
                "model_A": r["model_A"], "model_B": r["model_B"], "fam_A": r["fam_A"], "fam_B": r["fam_B"],
                "N": int(r["N"]), "a": int(r["a"]), "b": int(r["b"]), "n10": int(r["n10"]), "n01": int(r["n01"]),
                "phi": float(r["phi_true"]), "p_true": float(r["p_true"]), "same_family": r["same_family"] == "True",
                "cross_family": cross,
            })
    with open(PAPER / "artifacts" / "audit_a_noncoding" / "pairwise_bounds.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            same = r["same_family"] == "True"
            out["arc-challenge"].append({
                "model_A": r["model_A"], "model_B": r["model_B"], "fam_A": r["family_A"], "fam_B": r["family_B"],
                "N": int(r["n_common"]), "a": int(r["a"]), "b": int(r["b"]), "n10": int(r["n10"]), "n01": int(r["n01"]),
                "phi": float(r["phi"]), "p_true": float(r["p_true"]), "same_family": same, "cross_family": not same,
            })
    return out


def sources() -> Dict[str, dict]:
    tex = (PAPER / "manuscript" / "audit_a_numbers.tex").read_text(encoding="utf-8")
    commit = re.search(r"\\auditACommit\}\{(\w+)\}", tex).group(1)  # type: ignore[union-attr]
    manifest = json.loads((PAPER / "artifacts" / "audit_a_noncoding" / "manifest.json").read_text(encoding="utf-8"))
    swe = {
        "source": "https://github.com/SWE-bench/experiments (evaluation/<split>/*/results/results.json)",
        "revision": commit,
        "license_note": "Repository declares no license; only derived pair statistics are included.",
    }
    return {
        "swe-bench-verified": {**swe, "items": "princeton-nlp/SWE-bench_Verified (500 instance ids)"},
        "swe-bench-lite": {**swe, "items": "princeton-nlp/SWE-bench_Lite (300 instance ids)"},
        "arc-challenge": {
            "source": "https://huggingface.co/open-llm-leaderboard-old (details_* datasets, arc:challenge 25-shot acc_norm)",
            "revision": "per-model run timestamps and SHA-256 in artifacts/audit_a_noncoding/manifest.json",
            "files": [{"model": m["model_id"], "sha256": m["sha256"]} for m in manifest],
            "license_note": "Details datasets declare no license; items from allenai/ai2_arc (CC BY-SA 4.0). Only derived pair statistics are included.",
        },
    }


def build_prior(pairs: List[dict]) -> dict:
    cross = [p["phi"] for p in pairs if p["cross_family"]]
    same = [p["phi"] for p in pairs if p["same_family"]]
    models = {p["model_A"] for p in pairs} | {p["model_B"] for p in pairs}
    return {
        "n_pairs": len(pairs),
        "n_models": len(models),
        "cross_family": {"n_pairs": len(cross), **q(cross), "values": sorted(round(v, 6) for v in cross)},
        "same_family": {"n_pairs": len(same), **(q(same) if len(same) >= 2 else {})},
    }


def validate(pairs: List[dict], alpha: float = 0.05) -> dict:
    """Leave-pair-models-out: the prior for pair (A, B) uses cross-family pairs sharing neither model."""
    import sixitem as s

    rows = []
    for p in pairs:
        hi, lo = (p["a"], p["b"]) if p["a"] >= p["b"] else (p["b"], p["a"])
        r = s.check_counts(p["N"], hi, lo, alpha=alpha)
        if r.verdict != "Undetermined":
            continue
        train = [x["phi"] for x in pairs if x["cross_family"] and not ({x["model_A"], x["model_B"]} & {p["model_A"], p["model_B"]})]
        if not train:
            continue
        prob = sum(v >= r.phi_star for v in train) / len(train)
        rows.append((prob, 1.0 if p["p_true"] <= alpha else 0.0))
    n = len(rows)
    brier = sum((pr - y) ** 2 for pr, y in rows) / n
    base = sum(y for _, y in rows) / n
    brier_base = sum((base - y) ** 2 for _, y in rows) / n
    bins = []
    edges = [0.0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0001]
    for lo_e, hi_e in zip(edges, edges[1:]):
        sel = [(pr, y) for pr, y in rows if lo_e <= pr < hi_e]
        if sel:
            bins.append({"bin": f"[{lo_e:.1f}, {min(hi_e, 1.0):.1f}{']' if hi_e > 1 else ')'}", "n": len(sel),
                         "mean_predicted": round(sum(pr for pr, _ in sel) / len(sel), 3),
                         "observed_rate": round(sum(y for _, y in sel) / len(sel), 3)})
    return {"n_undetermined_pairs": n, "brier": round(brier, 4), "brier_base_rate": round(brier_base, 4),
            "base_rate": round(base, 3), "calibration": bins}


def main() -> None:
    all_pairs = load_pairs()
    src = sources()
    priors = {"schema": "sixitem.phi_priors/1", "built": DATE, "note": "Empirical item-correlation priors. Predictive, not a test.", "priors": {}}
    vals = {}
    for key, pairs in all_pairs.items():
        priors["priors"][key] = {**build_prior(pairs), **src[key]}
        vals[key] = validate(pairs)
    out = ROOT / "python" / "src" / "sixitem" / "data" / "phi_priors.json"
    out.write_text(json.dumps(priors, indent=1) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "priors").mkdir(exist_ok=True)
    (ROOT / "priors" / "validation.json").write_text(json.dumps(vals, indent=1) + "\n", encoding="utf-8", newline="\n")
    lines = ["<!-- SPDX-License-Identifier: CC-BY-4.0 -->", "# Validation of `prob_significant` (generated by tools/build_priors.py)", "",
             "Undetermined pairs only; prior for each pair built from cross-family pairs that share neither model. "
             "Outcome: exact McNemar p <= 0.05 on the true table. Lower Brier is better; "
             "'base rate' predicts the overall share of significant pairs for every pair.", ""]
    for key, v in vals.items():
        lines += [f"## {key}", "", f"- Undetermined pairs: {v['n_undetermined_pairs']}; significant share {v['base_rate']}",
                  f"- Brier score: {v['brier']} (base-rate predictor: {v['brier_base_rate']})", "",
                  "| Predicted probability | Pairs | Mean predicted | Observed rate |", "|---|---:|---:|---:|"]
        lines += [f"| {b['bin']} | {b['n']} | {b['mean_predicted']} | {b['observed_rate']} |" for b in v["calibration"]]
        lines.append("")
    (ROOT / "priors" / "VALIDATION.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    for k, p in priors["priors"].items():
        print(k, p["n_pairs"], p["n_models"], "cross q90", p["cross_family"]["q90"], "| val", vals[k]["n_undetermined_pairs"], vals[k]["brier"], vals[k]["brier_base_rate"])


if __name__ == "__main__":
    main()
