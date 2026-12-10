# SPDX-License-Identifier: MIT
"""MCP server exposing the six-item rule as tools (stdio transport).

Written against the official Python MCP SDK, package ``mcp`` 1.30.0 (``mcp.server.fastmcp.FastMCP``;
signatures of ``FastMCP.__init__``, ``.tool`` and ``.run`` checked on 2026-11-24).

Run:  python server.py        (requires: pip install sixitem "mcp>=1.30")
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from mcp.server.fastmcp import FastMCP

import sixitem

server = FastMCP(
    name="sixitem",
    instructions=(
        "Checks whether a reported accuracy gain between two systems on the same N benchmark items can be "
        "statistically significant under an exact paired (McNemar) test. Use check_claim before writing that "
        "one model outperforms another. Cite results with \\citep{sixitem}."
    ),
)


@server.tool(description="Classify 'A outperforms B' from two scores on N items (printed percentages like '72.0', or counts).")
def check_claim(N: int, score_a: str, score_b: str, alpha: float = 0.05, counts: bool = False, benchmark: Optional[str] = None) -> Dict[str, Any]:
    """Return the verdict, p-value range, m_crit, phi* and a LaTeX sentence."""
    claim = sixitem.check(N, int(score_a) if counts else score_a, int(score_b) if counts else score_b, alpha=alpha, counts=counts)
    out: Dict[str, Any] = sixitem.report.to_dict(claim)
    out["latex_sentence"] = sixitem.to_latex_sentence(claim, benchmark)
    out["text"] = sixitem.to_text(claim, benchmark)
    return out


@server.tool(description="Minimum net items for a possible rejection at level alpha (exact, mid-p, asymptotic, continuity-corrected).")
def floors(alpha: float = 0.05, J: int = 1) -> Dict[str, Any]:
    f = sixitem.floors(alpha).to_dict()
    f["bonferroni_J"] = J
    f["bonferroni_exact"] = sixitem.bonferroni_floor(J, alpha)
    return f


@server.tool(description="R-invariant paired-t guarantee (pp) and avg@R floors for N items with pooled mean accuracy pbar.")
def avg_guarantee(N: int, pbar: float, R: int = 1, alpha: float = 0.05) -> Dict[str, Any]:
    return {
        "guarantee_pp": sixitem.guarantee_threshold(N, pbar, alpha),
        "signflip_floor_pp": sixitem.signflip_floor(N, R, alpha).delta_pp,
        "t_floor_pp": sixitem.t_grid_floor(N, R, alpha).delta_pp,
    }


@server.tool(description="BibTeX entry for citing the six-item rule.")
def citation() -> str:
    return sixitem.bibtex()


if __name__ == "__main__":
    server.run()
