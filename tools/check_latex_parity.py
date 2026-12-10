# SPDX-License-Identifier: MIT
"""Python <-> Lua parity for latex/sixitem.lua, run inside a real LuaLaTeX job.

Uses the exact-test cases of web/tests/fixtures.json (counts and printed percentages),
writes them as a Lua table, compiles a small document with lualatex that evaluates every case
and writes the formatted results, then compares verdict, p_lower, p_upper (as printed), k,
m_crit, phi* (3 decimals) and the full LaTeX sentence with the Python package.
Run from sixitem-release/: python tools/check_latex_parity.py   (needs lualatex on PATH)
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

import sixitem as s  # noqa: E402
from sixitem.report import fmt_p, to_latex_sentence  # noqa: E402


def lua_str(x: str) -> str:
    return json.dumps(x)  # JSON string escapes are valid Lua string escapes for this ASCII content


def main() -> int:
    if shutil.which("lualatex") is None:
        print("lualatex not found: Lua parity NOT VERIFIED")
        return 2
    fx = json.loads((ROOT / "web" / "tests" / "fixtures.json").read_text(encoding="utf-8"))
    cases = []
    for c in fx["cases"]:
        if c["kind"] == "counts":
            N, a, b, alpha, test = c["args"]
            if test != "exact":
                continue
            claim = s.check_counts(N, a, b, alpha=alpha)
            cases.append(("counts", N, str(a), str(b), alpha, c["bench"], claim))
        else:
            N, ra, rb, _dec, alpha, test = c["args"]
            if test != "exact":
                continue
            claim = s.from_percentages(N, ra, rb, alpha=alpha)
            cases.append(("pct", N, ra, rb, alpha, c["bench"], claim))
    lines = ["local S = require('sixitem')", "local out = io.open('lua_results.txt', 'w')", "local cases = {"]
    for kind, N, a, b, alpha, bench, _ in cases:
        lines.append(f"  {{{lua_str(kind)}, {N}, {lua_str(a)}, {lua_str(b)}, {alpha!r}, {lua_str(bench or '')}}},")
    lines += [
        "}",
        "for _, c in ipairs(cases) do",
        "  local r = c[1] == 'pct' and S.from_percentages(c[2], c[3], c[4], c[5]) or S.check_counts(c[2], tonumber(c[3]), tonumber(c[4]), c[5])",
        "  local core; if r.rounded then core = r.result else core = r end",
        "  local f = {r.verdict, r.p_lower and S.fmt_p(r.p_lower) or '', r.p_upper and S.fmt_p(r.p_upper) or '',",
        "    core and tostring(core.k) or '', core and tostring(core.m_crit) or '',",
        "    (core and core.phi_star) and string.format('%.3f', core.phi_star) or '',",
        "    S.sentence(r, c[6] ~= '' and c[6] or nil, 'citep')}",
        "  out:write(table.concat(f, '\\t') .. '\\n')",
        "end",
        "out:close()",
    ]
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        shutil.copy(ROOT / "latex" / "sixitem.lua", t / "sixitem.lua")
        shutil.copy(ROOT / "latex" / "sixitem.sty", t / "sixitem.sty")
        (t / "cases.lua").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (t / "parity.tex").write_text(
            "\\documentclass{article}\\usepackage{sixitem}\\begin{document}\\directlua{dofile('cases.lua')}ok\\end{document}\n",
            encoding="utf-8",
        )
        proc = subprocess.run(["lualatex", "-interaction=nonstopmode", "-halt-on-error", "parity.tex"],
                              cwd=t, capture_output=True, text=True, timeout=1200)
        if proc.returncode != 0:
            print(proc.stdout[-2000:])
            return 1
        got = (t / "lua_results.txt").read_text(encoding="utf-8").splitlines()
    fails = 0
    for (kind, N, a, b, alpha, bench, claim), line in zip(cases, got):
        core = claim.result if isinstance(claim, s.RoundedResult) else claim
        exp = [
            claim.verdict,
            fmt_p(claim.p_lower) if claim.p_lower is not None else "",
            fmt_p(claim.p_upper) if claim.p_upper is not None else "",
            str(core.k) if core else "", str(core.m_crit) if core else "",
            f"{core.phi_star:.3f}" if core and core.phi_star is not None else "",
            to_latex_sentence(claim, bench),
        ]
        if line.split("\t") != exp:
            fails += 1
            if fails <= 10:
                print("MISMATCH", kind, N, a, b, alpha, "\n  lua:", line.split("\t"), "\n  py: ", exp)
    print(f"Lua parity: {len(cases) - fails} of {len(cases)} cases identical (verdict, printed p range, k, m_crit, phi*, sentence)")
    return 1 if fails or len(got) != len(cases) else 0


if __name__ == "__main__":
    sys.exit(main())
