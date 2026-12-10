<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Quickstart

## Install

```bash
pip install sixitem          # standard library only
pip install "sixitem[full]"  # adds SciPy: Suissa-Shuster test, paired t-test in `compare`
```

## The worked example (paper, Section 1)

A paper reports 72.0 % for model A and 70.0 % for baseline B on SWE-bench Verified (N = 500),
that is a = 360 and b = 350, k = 10 net items.

```bash
sixitem 500 72.0 70.0                      # printed percentages (decimals are kept)
sixitem check 500 360 350 --counts         # the same claim as item counts
sixitem check --bench swe-bench-verified 72.0 70.0 --latex
```

The LaTeX output is a sentence you can paste into a paper, followed by the BibTeX entry:

```latex
On SWE-bench Verified ($N=500$), $72.0\%$ vs.\ $70.0\%$ ($k=10$ net items) is \textsc{Undetermined} at $\alpha=0.05$: the exact McNemar $p$ lies in $[0.0020, 0.597]$ and significance requires item-level correlation $\widehat\varphi\ge 0.904$ \citep{sixitem}.
```

Input rules: a value with "." or "%" is a percentage; an integer above 100 is a count; integers of
100 or less need `--counts` or `--percent` (the CLI exits with code 2 otherwise).

## Python

```python
import sixitem

r = sixitem.check_counts(500, 360, 350)
r.verdict, r.p_lower, r.p_upper, r.m_crit, r.phi_star
# ('Undetermined', 0.001953125, 0.597..., 5, 0.904...)

rr = sixitem.from_percentages(500, "72.0", "70.0")   # rounding-aware
print(sixitem.to_latex_sentence(rr, "SWE-bench Verified"))
print(sixitem.bibtex())
```

## Other commands

```bash
sixitem floors --J 10                        # Theorem 1 floors and the Bonferroni floor
sixitem avg --N 30 --R 16 --delta 5.0 --pbar 0.5
sixitem table --N 30 60 164 198 500 1319     # the paper's Table 3
sixitem leaderboard scores.csv --N 500 --J auto --format md --out report.md
sixitem compare runA.csv runB.csv            # true paired result from item logs
sixitem pool --file benchmarks.csv           # pooling across benchmarks
sixitem badge 500 72.0 70.0 --out badge.svg
sixitem cite --format bibtex
```

Exit codes: 0 success, 1 when a `--fail-on` condition holds (for CI), 2 usage error.
