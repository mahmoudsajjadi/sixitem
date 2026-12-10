<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# sixitem MCP server

A Model Context Protocol server (stdio) with four tools:

| Tool | Arguments | Returns |
|---|---|---|
| `check_claim` | `N`, `score_a`, `score_b`, `alpha=0.05`, `counts=false`, `benchmark=null` | verdict, p-range, `m_crit`, `phi*`, LaTeX sentence |
| `floors` | `alpha=0.05`, `J=1` | Theorem 1 floors and the Bonferroni floor |
| `avg_guarantee` | `N`, `pbar`, `R=1`, `alpha=0.05` | R-invariant guarantee and avg@R floors (pp) |
| `citation` | none | BibTeX entry |

Built on the official Python SDK (`mcp` 1.30.0, `FastMCP`).

## Install and run

```bash
pip install sixitem "mcp>=1.30"
python server.py
```

## Client configuration

Most MCP clients accept a JSON block of this shape (the file name and location depend on the client):

```json
{
  "mcpServers": {
    "sixitem": {
      "command": "python",
      "args": ["/absolute/path/to/sixitem-release/mcp/server.py"]
    }
  }
}
```

Scores are strings so that printed decimals are preserved ("72.0" has one decimal).
