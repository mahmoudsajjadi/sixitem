<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Authors: before you write "outperforms"

1. **Count net items.** k = a − b. At α = 0.05 a single-run claim needs k ≥ 6 (exact McNemar).
   `sixitem table --N <your N>` prints the floor in percentage points.
2. **Report one overlap count.** Give n01 (items the baseline solves and your model misses) or
   n11. With it, readers can run the exact paired test; without it, `sixitem` can only bound it.
3. **If you average runs (avg@R),** test over the N items, report N, R and the paired item SD
   s_d, and check `sixitem avg`.
4. **Paste the sentence.** `sixitem check --bench <id> A B --latex` prints a sentence ending in
   `\citep{sixitem}` and the matching BibTeX entry.

The paper's reporting checklist (Section 8):

- R = 1: report (N, a, b) and one overlap count (n01 or n11). With marginals only, report the
  verdict, [p_E(k, 0), p_E(k, m_max)], the SE range and φ\*.
- Never claim a single-run gain below 6/N.
- R > 1: report N, R and the paired item s_d, and test over N items rather than N·R runs.
- Gain power by adding items, not runs.

Suggested wording: *"Following the six-item rule \citep{sixitem}, we report the paired verdict,
the exact McNemar p-value range and the tipping-point correlation for each comparison."*
