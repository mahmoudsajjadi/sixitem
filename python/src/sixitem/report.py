# SPDX-License-Identifier: MIT
"""Renderers: plain text, Markdown, JSON, a LaTeX sentence and an SVG badge."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Union

from .core import Result
from .rounding import RoundedResult

Claim = Union[Result, RoundedResult]

TEST_NAMES = {
    "exact": "exact McNemar",
    "midp": "mid-p McNemar",
    "asymptotic": "asymptotic McNemar",
    "asymptotic-cc": "continuity-corrected McNemar",
}
TEST_NAMES_TEX = {
    "exact": "exact McNemar",
    "midp": "mid-$p$ McNemar",
    "asymptotic": "asymptotic McNemar",
    "asymptotic-cc": "continuity-corrected McNemar",
}


def fmt_p(p: float) -> str:
    """Format a p-value at the paper's display precision (0.597, 0.0020, 6.1e-05)."""
    if p >= 0.01:
        return f"{p:.3f}"
    if p >= 0.001:
        return f"{p:.4f}"
    return f"{p:.1e}"


def _fmt_p_tex(p: float) -> str:
    s = fmt_p(p)
    if "e" in s:
        mant, exp = s.split("e")
        return f"{mant}\\times 10^{{{int(exp)}}}"
    return s


def _unpack(claim: Claim) -> Dict[str, Any]:
    """Common fields for both result types."""
    if isinstance(claim, RoundedResult):
        r = claim.result
        return {
            "N": claim.N,
            "sa": claim.rA,
            "sb": claim.rB,
            "verdict": claim.verdict,
            "p_lower": claim.p_lower,
            "p_upper": claim.p_upper,
            "alpha": claim.alpha,
            "test": claim.test,
            "k": r.k if r is not None else None,
            "res": r,
            "rounded": claim,
        }
    return {
        "N": claim.N,
        "sa": f"{100 * claim.a / claim.N:.1f}% ({claim.a})",
        "sb": f"{100 * claim.b / claim.N:.1f}% ({claim.b})",
        "verdict": claim.verdict,
        "p_lower": claim.p_lower,
        "p_upper": claim.p_upper,
        "alpha": claim.alpha,
        "test": claim.test,
        "k": claim.k,
        "res": claim,
        "rounded": None,
    }


def text_lines(claim: Claim, benchmark: Optional[str] = None) -> List[str]:
    """Short plain-text report as a list of lines (first line is the verdict)."""
    u = _unpack(claim)
    test = TEST_NAMES[u["test"]]
    lines = [f"{u['verdict']}  ({test}, alpha = {u['alpha']:g})"]
    where = f"{benchmark}, N = {u['N']}" if benchmark else f"N = {u['N']}"
    r: Optional[Result] = u["res"]
    if u["verdict"] == "Infeasible":
        lines.append(f"  {where}: {u['rounded'].explanation}")
        return lines
    kpart = f", k = {r.k} net items ({r.delta_pp:+.2f} pp)" if r is not None else ""
    lines.append(f"  {where}, A = {u['sa']}, B = {u['sb']}{kpart}")
    rr: Optional[RoundedResult] = u["rounded"]
    if rr is not None and r is None:
        lines.append(f"  {rr.explanation}")
        lines.append(f"  Verdicts over the rounding box: {', '.join(rr.verdict_set)}")
    lines.append(f"  p in [{fmt_p(u['p_lower'])}, {fmt_p(u['p_upper'])}]")
    if r is not None:
        if r.verdict == "Undetermined" and r.phi_star is not None and r.phi_max is not None:
            lines.append(
                f"  Significant iff A loses at most m_crit = {r.m_crit} items to B, "
                f"i.e. item correlation phi >= {r.phi_star:.3f} (max {r.phi_max:.3f})"
            )
        elif r.verdict == "Impossible" and r.k >= 1:
            lines.append("  Fewer net items than the floor: no compatible table is significant.")
        if r.se_range_pp is not None:
            lines.append(f"  Paired SE in [{r.se_range_pp[0]:.2f}, {r.se_range_pp[1]:.2f}] pp")
        for note in r.notes:
            lines.append(f"  Note: {note}")
    if rr is not None:
        for note in rr.notes:
            lines.append(f"  Note: {note}")
    return lines


def to_text(claim: Claim, benchmark: Optional[str] = None) -> str:
    """Plain-text report ending with the citation hint."""
    return "\n".join(text_lines(claim, benchmark) + ["Cite: sixitem cite"])


def to_markdown(claim: Claim, benchmark: Optional[str] = None) -> str:
    """Markdown report."""
    lines = text_lines(claim, benchmark)
    body = "\n".join(f"- {line.strip()}" for line in lines[1:])
    return f"**{lines[0]}**\n\n{body}\n\nCite: `sixitem cite`\n"


def to_dict(claim: Claim) -> Dict[str, Any]:
    """JSON-ready dictionary with a schema version."""
    from ._version import __version__

    kind = "percentages" if isinstance(claim, RoundedResult) else "counts"
    return {"schema": "sixitem.check/1", "version": __version__, "input": kind, "result": claim.to_dict()}


def to_json(claim: Claim) -> str:
    """JSON report."""
    return json.dumps(to_dict(claim), indent=2, sort_keys=True)


def to_latex_sentence(claim: Claim, benchmark: Optional[str] = None) -> str:
    r"""One LaTeX sentence describing the verdict, ending with ``\citep{sixitem}``."""
    u = _unpack(claim)
    alpha = f"{u['alpha']:g}"
    test = TEST_NAMES_TEX[u["test"]]
    where = f"On {benchmark} ($N={u['N']}$)" if benchmark else f"On $N={u['N']}$ common items"
    rr: Optional[RoundedResult] = u["rounded"]
    r: Optional[Result] = u["res"]
    if rr is not None:
        sa, sb = rr.rA.replace("%", r"\%"), rr.rB.replace("%", r"\%")
    else:
        assert r is not None
        sa, sb = f"{r.a}/{r.N}", f"{r.b}/{r.N}"
    head = f"{where}, ${sa}$ vs.\\ ${sb}$"
    cite = r"\citep{sixitem}"
    if u["verdict"] == "Infeasible":
        assert rr is not None
        expl = rr.explanation.split(". The report")[0].replace("%", r"\%")
        return f"{head} cannot be checked as a single-run paired comparison: {expl} {cite}."
    if r is not None:
        head += f" ($k={r.k}$ net items)"
    lo, hi = _fmt_p_tex(u["p_lower"]), _fmt_p_tex(u["p_upper"])
    v = u["verdict"]
    if v == "Rounding-sensitive":
        assert rr is not None
        vs = ", ".join(rr.verdict_set)
        return (
            f"{head} is rounding-sensitive at $\\alpha={alpha}$: the printed values are compatible "
            f"with the verdicts {vs}, and the {test} $p$ lies in $[{lo}, {hi}]$ {cite}."
        )
    tag = f"\\textsc{{{v}}}"
    if v == "Impossible":
        if r is not None and r.k <= 0:
            return f"{head} gives \\textsc{{Impossible}} for the claim that the first system is better: it does not score higher {cite}."
        return (
            f"{head} is {tag} at $\\alpha={alpha}$: no paired table compatible with these "
            f"marginals reaches significance (the {test} $p$ is at least ${lo}$) {cite}."
        )
    if v == "Guaranteed":
        return (
            f"{head} is {tag} at $\\alpha={alpha}$: every compatible paired table gives "
            f"{test} $p\\le {hi}$ {cite}."
        )
    tail = ""
    if r is not None and r.phi_star is not None:
        tail = f" and significance requires item-level correlation $\\widehat\\varphi\\ge {r.phi_star:.3f}$"
    return f"{head} is {tag} at $\\alpha={alpha}$: the {test} $p$ lies in $[{lo}, {hi}]${tail} {cite}."


BADGE_COLORS = {
    "checked": "#0969da",
    "Impossible": "#b42318",
    "Undetermined": "#8a5a00",
    "Guaranteed": "#1a7f37",
    "Rounding-sensitive": "#8a5a00",
    "Infeasible": "#57606a",
}


def to_badge_svg(verdict: str, label: str = "six-item rule") -> str:
    """Flat SVG badge with the verdict as text (colour is never the only cue)."""
    color = BADGE_COLORS.get(verdict, "#57606a")
    lw = 6 * len(label) + 12
    vw = 6 * len(verdict) + 12
    w = lw + vw
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="20" role="img" '
        f'aria-label="{label}: {verdict}"><title>{label}: {verdict}</title>'
        f'<rect width="{lw}" height="20" fill="#555"/>'
        f'<rect x="{lw}" width="{vw}" height="20" fill="{color}"/>'
        f'<g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11">'
        f'<text x="{lw / 2}" y="14" text-anchor="middle">{label}</text>'
        f'<text x="{lw + vw / 2}" y="14" text-anchor="middle">{verdict}</text></g></svg>\n'
    )
