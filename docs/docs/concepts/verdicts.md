<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# The three verdicts

For the directional claim "A outperforms B" with sharp bounds [p_L, p_U] (paper, Definition 1):

- **Impossible** if k ≤ 0 or p_L > α. No compatible table is significant.
- **Guaranteed** if k ≥ 1 and p_U ≤ α. Every compatible table is significant.
- **Undetermined** if k ≥ 1 and p_L ≤ α < p_U.

Because p_L = p_E(k, 0) = 2^(1−k) does not depend on N, the Impossible zone is a floor on net
items (Theorem 1):

| Test | α = 0.05 | α = 0.01 |
|---|---:|---:|
| exact McNemar | 6 | 8 |
| mid-p | 5 | 7 |
| asymptotic, uncorrected | 4 | 7 |
| asymptotic, continuity-corrected | 6 | 9 |

`sixitem floors --alpha 0.01` prints these values from the library.

![Verdict zones by N](../img/verdicts.svg)

*Single-run gain against item count N at α = 0.05 (exact McNemar): floor 6/N and the boundary
above which every compatible table is significant when mean accuracy is 0.5.*

A gain in percentage points is k/N × 100, so the same "+2 pp" is 0.6 net items on AIME 2024
(N = 30, Impossible) and 10 net items on SWE-bench Verified (N = 500, Undetermined).

Degenerate margins (a = N or b = 0) give a single table: p_L = p_U and the item correlation is
undefined (Remark 1). `sixitem` reports `phi_star = None` and a note.
