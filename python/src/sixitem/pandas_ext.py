# SPDX-License-Identifier: MIT
"""pandas accessor: ``df.sixitem.check(N=..., a_col=..., b_col=...)`` (needs ``sixitem[data]``).

Importing this module registers the accessor::

    import sixitem.pandas_ext  # noqa: F401
    out = df.sixitem.check(N=500, a_col="score_a", b_col="score_b")

Integer columns are read as counts; float or string columns as printed percentages (keep them as
strings to preserve trailing zeros such as "72.0"). ``N`` may be a number or a column name.
"""

from __future__ import annotations

from typing import Any, Dict, List, Union

try:
    import pandas as pd  # type: ignore[import-untyped]
except ImportError as exc:  # pragma: no cover - only without the extra
    raise ImportError("the pandas accessor needs pandas: pip install sixitem[data]") from exc

from . import check as _check


@pd.api.extensions.register_dataframe_accessor("sixitem")
class SixItemAccessor:
    """Row-wise six-item checks on a DataFrame."""

    def __init__(self, df: pd.DataFrame) -> None:
        self._df = df

    def check(
        self, N: Union[int, str], a_col: str, b_col: str, alpha: float = 0.05, counts: Any = None
    ) -> pd.DataFrame:
        """Return a DataFrame (same index) with verdict, k, p_lower, p_upper, m_crit and phi_star."""
        rows: List[Dict[str, Any]] = []
        for _, row in self._df.iterrows():
            n = int(row[N]) if isinstance(N, str) else int(N)
            a, b = row[a_col], row[b_col]
            if hasattr(a, "item"):
                a = a.item()
            if hasattr(b, "item"):
                b = b.item()
            r = _check(n, a, b, alpha=alpha, counts=counts)
            core = getattr(r, "result", r)
            rows.append(
                {
                    "verdict": r.verdict,
                    "k": getattr(core, "k", None),
                    "p_lower": r.p_lower,
                    "p_upper": r.p_upper,
                    "m_crit": getattr(core, "m_crit", None),
                    "phi_star": getattr(core, "phi_star", None),
                }
            )
        return pd.DataFrame(rows, index=self._df.index)
