<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# The paired table and why marginals are not enough

Two systems A and B answer the same N items. Each item falls in one cell of a 2×2 table:
both correct (n11), only A (n10), only B (n01), neither (n00). A paper usually prints only the
margins a = n11 + n10 and b = n11 + n01.

The net gain k = a − b = n10 − n01 is known. The number of *reverse wins* m = n01 (items B
solves and A misses) is not. Every m from 0 to m_max = min(b, N − a) gives a valid table with the
same margins (paper, eq. 1).

The exact McNemar test conditions on the d = k + 2m discordant items:
p_E(k, m) = 2 P(Bin(k + 2m, 1/2) ≤ m) (eq. 2). It increases with m (Lemma 1), so the sharp
range over all compatible tables is [p_E(k, 0), p_E(k, m_max)] with p_E(k, 0) = 2^(1−k)
(Corollary 2).

![Exact p-value against m for 360 vs 350 of 500](../img/paired_table.svg)

*Exact McNemar p-value against the unobserved reverse wins m for a = 360, b = 350, N = 500
(k = 10); dashed line α = 0.05, dotted line m_crit = 5.*

One extra number settles the question: reporting n01 (or n11) identifies the table.

```python
import sixitem
sixitem.check_counts(500, 360, 350).p_lower, sixitem.check_counts(500, 360, 350).p_upper
```
