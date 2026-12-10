# SPDX-License-Identifier: MIT
"""Warning-only linter for comparison claims in Markdown and LaTeX ("72.0% vs 70.0% on SWE-bench").

A line is flagged only when it contains a percentage comparison (``X% vs Y%``, ``X% versus Y%``,
``X% compared to/with Y%``; LaTeX ``\\%`` and ``vs.\\`` accepted) AND, within the same line, the
name or alias of a benchmark listed in the project's ``sixitem.yaml``. The linter prints the
six-item verdict and suggests ``sixitem check``; it never fails a commit unless ``--strict``.

``sixitem.yaml`` (PyYAML optional; without it a simple ``name: N`` per line format is read)::

    benchmarks:
      SWE-bench Verified: 500
      GPQA-Diamond: 198
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from .rounding import from_percentages

PCT = r"(\d{1,3}(?:\.\d+)?)\s*\\?%"
SEP = r"\s*(?:vs\.?(?:\\ |\\,|~)?|versus|compared (?:to|with))\s*"
PATTERN = re.compile(PCT + SEP + PCT, re.IGNORECASE)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    text: str
    benchmark: str
    N: int
    verdict: str

    def __str__(self) -> str:
        return (
            f"{self.path}:{self.line}: '{self.text}' on {self.benchmark} (N = {self.N}) is {self.verdict} "
            f"under the six-item rule; run `sixitem check {self.N} ...` and report the overlap count"
        )


def load_config(path: str) -> Dict[str, int]:
    """Benchmark name -> N from ``sixitem.yaml`` (keys are matched case-insensitively)."""
    text = Path(path).read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore[import-untyped]

        data = yaml.safe_load(text) or {}
        bm = data.get("benchmarks", data)
        return {str(k): int(v) for k, v in bm.items()}
    except ImportError:
        out: Dict[str, int] = {}
        for line in text.splitlines():
            m = re.match(r"^\s*([^#:][^:]*):\s*(\d+)\s*$", line)
            if m:
                out[m.group(1).strip().strip("'\"")] = int(m.group(2))
        return out


def lint_text(
    text: str, benchmarks: Dict[str, int], path: str = "<text>", alpha: float = 0.05
) -> List[Finding]:
    """Return findings for every comparison next to a configured benchmark name."""
    names = sorted(benchmarks, key=len, reverse=True)
    found: List[Finding] = []
    in_code = False
    for no, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code or line.lstrip().startswith("%"):
            continue
        low = line.lower()
        bench: Optional[str] = next((n for n in names if n.lower() in low), None)
        if bench is None:
            continue
        for m in PATTERN.finditer(line):
            a, b = m.group(1), m.group(2)
            if float(a) > 100 or float(b) > 100:
                continue
            hi, lo = (a, b) if float(a) >= float(b) else (b, a)
            try:
                verdict = from_percentages(benchmarks[bench], hi, lo, alpha=alpha).verdict
            except ValueError:
                continue
            if verdict == "Guaranteed":  # nothing to suggest
                continue
            found.append(Finding(path, no, m.group(0), bench, benchmarks[bench], verdict))
    return found
