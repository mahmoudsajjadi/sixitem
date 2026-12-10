# SPDX-License-Identifier: MIT
"""Phase 0 extraction: write tools/paper_parity.json from the paper's macro files.

Each entry pairs a value printed in the paper (macro or literal in main.tex) with the
public-API expression that must reproduce it. Literal values were transcribed from
main.tex; macro values are read from ../manuscript/numbers.tex and asserted equal.
Run from sixitem-release/: python tools/extract_paper_parity.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NUMBERS = ROOT.parent / "manuscript" / "numbers.tex"


def main() -> None:
    mac = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", NUMBERS.read_text(encoding="utf-8")))
    entries = []

    def add(id_, expr, paper, fmt, loc, macro=None, requires=None):
        if macro:
            assert mac[macro] == paper, (macro, mac[macro], paper)
        entries.append(
            {"id": id_, "macro": ("\\" + macro) if macro else None, "paper": paper, "fmt": fmt,
             "expr": expr, "location": loc, "requires": requires}
        )

    for a, vals in ((0.05, (6, 5, 4, 6)), (0.01, (8, 7, 7, 9))):
        for name, v in zip(("exact", "mid", "U", "CC"), vals):
            add(f"floor_{name}_{a}", f"s.floors({a}).{name}", str(v), "int", "Theorem 1 (eqs. 7-8)")
    for J, v in ((10, 9), (100, 12), (595, 15)):
        add(f"bonferroni_J{J}", f"s.bonferroni_floor({J})", str(v), "int", "Theorem 1 (eq. 9); Sec. 7.1 for J=595")
    add("nmin_0.05", "s.n_min(0.05)", "120", "int", "Corollary 3")
    add("nmin_0.10", "s.n_min(0.10)", "60", "int", "Corollary 3")
    add("onesided_exact", "s.min_k(0.10, 'exact')", "5", "int", "Remark 3: one-sided 0.05 equals two-sided 0.10")
    add("onesided_mid", "s.min_k(0.10, 'midp')", "4", "int", "Remark 3 (one-sided mid-p)")

    w = "s.check_counts(500, 360, 350)"
    add("worked_k", f"{w}.k", "10", "int", "Sec. 1 worked example")
    add("worked_mmax", f"{w}.m_max", "140", "int", "Sec. 1 worked example")
    add("worked_plower", f"{w}.p_lower", "0.0020", ".4f", "Sec. 1 worked example (2^(1-10))")
    add("worked_plower_exact", "s.p_exact_fraction(10, 0) == Fraction(1, 512)", "True", "bool", "Corollary 2")
    add("worked_pupper", f"{w}.p_upper", mac["sweTenPupper"], ".3f", "Sec. 1 worked example", "sweTenPupper")
    add("worked_mcrit", f"{w}.m_crit", mac["sweTenMcrit"], "int", "Sec. 1 worked example", "sweTenMcrit")
    add("worked_phistar", f"{w}.phi_star", mac["sweTenPhi"], ".3f", "Sec. 1 worked example", "sweTenPhi")
    add("worked_phimax", f"{w}.phi_max", "0.953", ".3f", "Sec. 1 worked example")
    add("worked_se_min", f"{w}.se_range_pp[0]", mac["sweTenSEmin"], ".2f", "Sec. 1; Corollary 6", "sweTenSEmin")
    add("worked_se_max", f"{w}.se_range_pp[1]", mac["sweTenSEmax"], ".2f", "Sec. 1; Corollary 6", "sweTenSEmax")
    add("pE_15_18", "s.p_exact(15, 18)", mac["mcritFifteenPex"], ".4f", "Table 2 boundary", "mcritFifteenPex")
    add("pE_15_19", "s.p_exact(15, 19)", mac["mcritFifteenPnext"], ".4f", "Table 2 boundary", "mcritFifteenPnext")
    add("mcrit_15", "s.m_crit(15)", mac["sweFifteenMcrit"], "int", "Table 2", "sweFifteenMcrit")

    rows = [
        ((30, 24, 18), (6, 6, 0, 6, "0.612", "0.612"), None),
        ((198, 150, 142), (8, 48, 2, 12, "0.848", "0.901"), "gpqaEightPhi"),
        ((198, 150, 140), (10, 48, 5, 20, "0.749", "0.879"), None),
        ((500, 360, 350), (10, 140, 5, 20, "0.904", "0.953"), "sweTenPhi"),
        ((500, 365, 350), (15, 135, 18, 51, "0.752", "0.929"), "sweFifteenPhi"),
    ]
    for (N, a, b), (k, mm, mc, dc, ps, pm), phi_macro in rows:
        r = f"s.check_counts({N}, {a}, {b})"
        t = f"table2_{N}_{a}_{b}"
        add(t + "_k", f"{r}.k", str(k), "int", "Table 2")
        add(t + "_mmax", f"{r}.m_max", str(mm), "int", "Table 2")
        add(t + "_mcrit", f"{r}.m_crit", str(mc), "int", "Table 2")
        add(t + "_Dcrit", f"{r}.k + 2 * {r}.m_crit", str(dc), "int", "Table 2")
        add(t + "_phistar", f"{r}.phi_star", ps, ".3f", "Table 2", phi_macro)
        add(t + "_phimax", f"{r}.phi_max", pm, ".3f", "Table 2")
    add("gpqa8_mcrit", "s.check_counts(198, 150, 142).m_crit", mac["gpqaEightMcrit"], "int", "Table 2", "gpqaEightMcrit")

    pref = {30: "aime", 60: "aimeSixty", 164: "he", 198: "gpqa", 500: "swe", 1319: "gsm"}
    for N, p in pref.items():
        add(f"t3_{N}_exact", f"Fraction(100 * s.floors().exact, {N})", mac[p + "FloorOne"], "half_up2", "Table 3", p + "FloorOne")
        add(f"t3_{N}_mid", f"Fraction(100 * s.floors().mid, {N})", mac[p + "MidFloorOne"], "half_up2", "Table 3", p + "MidFloorOne")
        add(f"t3_{N}_J10", f"Fraction(100 * s.bonferroni_floor(10), {N})", mac[p + "MultTenFloor"], "half_up2", "Table 3", p + "MultTenFloor")
        add(f"t3_{N}_avg16", f"Fraction(100 * s.signflip_floor({N}, 16).K, {N} * 16)", mac[p + "FloorSixteen"], "half_up2",
            "Table 3 (Corollary 4)", p + "FloorSixteen")
        for pb, nm in ((0.5, "Fifty"), (0.8, "Eighty"), (0.9, "Ninety")):
            add(f"t3_{N}_guar{nm}", f"s.guarantee_threshold({N}, {pb})", mac[p + "Guar" + nm], ".2f",
                "Table 3 (Theorem 2b)", p + "Guar" + nm)
    add("t3_30_avg64", "Fraction(100 * s.signflip_floor(30, 64).K, 30 * 64)", mac["aimeFloorSixtyFour"], "half_up2",
        "Sec. 5 (Corollary 4)", "aimeFloorSixtyFour")
    add("Kt_4_for_5_to_2000", "all(s.t_grid_floor(n).K == 4 for n in range(5, 2001))", "True", "bool", "Theorem 2(a)")

    caps = (
        (500, 0.75, "sweCorrKSeventyFive", "sweCorrFloorSeventyFive"),
        (500, 0.65, "sweCorrKSixtyFive", "sweCorrFloorSixtyFive"),
        (500, 0.47, "sweCorrKFiftyFive", "sweCorrFloorFiftyFive"),
        (198, 0.75, "gpqaCorrKSeventyFive", "gpqaCorrFloorSeventyFive"),
        (198, 0.65, "gpqaCorrKSixtyFive", "gpqaCorrFloorSixtyFive"),
        (1319, 0.75, "gsmCorrKSeventyFive", "gsmCorrFloorSeventyFive"),
    )
    for N, cap, kk, pm in caps:
        e = f"s.min_k_under_cap({N}, 0.70, {cap})"
        add(f"cap_{N}_{cap}_k", f"{e}.k_min", mac[kk], "int", "Proposition 3; worked example", kk)
        add(f"cap_{N}_{cap}_pp", f"{e}.delta_min_pp", mac[pm], ".2f", "Proposition 3", pm)

    for N, x in ((500, "48.9"), (30, "44.6"), (500, "62.3"), (489, "63.7"), (198, "68.0")):
        add(f"auditB_infeasible_{N}_{x}", f"s.from_percentages({N}, '{x}', '0.0').feasible", "False", "bool", "Table 6 (Audit B)")
    add("auditB_feasible_489_70.3", "s.from_percentages(489, '70.3', '0.0').feasible", "True", "bool", "Table 6 (Audit B)")
    for N, a, b, k, pl in ((30, "56.7", "50.0", 2, "0.500"), (500, "93.0", "92.6", 2, "0.500"), (164, "89.0", "88.4", 1, "1.000")):
        e = f"s.from_percentages({N}, '{a}', '{b}')"
        add(f"auditB_imp_{N}_{a}_verdict", f"{e}.verdict", "Impossible", "str", "Table 6")
        add(f"auditB_imp_{N}_{a}_k", f"{e}.result.k", str(k), "int", "Table 6")
        add(f"auditB_imp_{N}_{a}_pL", f"{e}.p_lower", pl, ".3f", "Table 6")
    add("auditB_undet_198_verdict", "s.from_percentages(198, '59.6', '56.6').verdict", "Undetermined", "str", "Table 6")
    add("auditB_undet_198_phistar", "s.from_percentages(198, '59.6', '56.6').result.phi_star", "0.940", ".3f", "Table 6; Sec. 7.2")
    add("auditB_guar_30_verdict", "s.from_percentages(30, '80.0', '23.3').verdict", "Guaranteed", "str", "Table 6")
    add("auditB_guar_30_pU", "s.from_percentages(30, '80.0', '23.3').p_upper", "0.0023", ".4f", "Table 6")
    add("auditB_guar_t_30_0517", "s.guarantee_threshold(30, 0.517)", "34.9", ".1f", "Table 6 note (i)")

    pool = "[(100, 50, 47)] * 5"
    add("fisher_Tmax", f"s.fisher_range({pool}).T_max", "20.79", ".2f", "Appendix A, Proposition 4 example")
    add("fisher_p", f"s.fisher_range({pool}).p_lower", "0.0226", ".4f", "Appendix A, Proposition 4 example")
    add("pooled_K", f"s.pooled_bounds({pool}).K", "15", "int", "Appendix A, Proposition 4 example")
    add("pooled_pE_15_0", "s.p_exact_fraction(15, 0) == Fraction(1, 2**14)", "True", "bool", "Appendix A, Proposition 4 example")
    add("bootstrap_remark_k4", "s.p_exact(4, 0)", "0.125", ".3f", "Remark 2 (bootstrap): k=4 has exact p >= 2^-3")
    add("auditB_all_counts", "audit_b_counts()",
        "Impossible=3;Infeasible at R=1=6;Undetermined=1;avg@R, no paired SE=9;Guaranteed=16", "str",
        "Sec. 7.2 (auditBAll macros)", requires="audits")
    for N in (20, 60, 100, 200, 500):
        add(f"ss_3_0_{N}", f"s_unc.p_suissa_shuster(3, 0, {N}) >= 0.097", "True", "bool", "Proposition 1 (computed)", requires="scipy")
        add(f"ss_5_0_{N}", f"s_unc.p_suissa_shuster(5, 0, {N}) <= 0.05", "True", "bool", "Proposition 1 (computed)", requires="scipy")
    for N in (20, 60, 100):
        add(f"ss_4_0_{N}", f"s_unc.p_suissa_shuster(4, 0, {N}) > 0.05", "True", "bool", "Proposition 1 (computed)", requires="scipy")

    out = {
        "description": "Closed-form claims and numeric examples of the paper with the public-API expression "
        "that must reproduce them at the paper's displayed precision. Checked by tools/check_parity.py.",
        "sources": {
            "numbers.tex": "scripts/generate_numbers_and_figs.py",
            "audit_*.tex": "scripts/run_audit_*.py",
            "sim_numbers.tex": "scripts/run_avg_r_illusion.py",
        },
        "entries": entries,
    }
    path = ROOT / "tools" / "paper_parity.json"
    path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(entries)} entries ({sum(1 for e in entries if e['macro'])} tied to macros) -> {path.name}")


if __name__ == "__main__":
    main()
