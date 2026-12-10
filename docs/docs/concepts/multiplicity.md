<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Multiplicity

Comparing many pairs raises the floor. Under a Bonferroni correction across J comparisons, an
exact McNemar rejection needs k ≥ ⌈log2(2J/α)⌉ net items (paper, eq. 9): 9 for J = 10, 12 for
J = 100, and 15 for all J = 595 pairs of 35 SWE-bench Verified submissions.

Under Holm's step-down procedure, the comparison at rank r of the true (unobserved) ordered
p-values needs k ≥ ⌈log2(2(J − r + 1)/α)⌉ and all earlier rejections (eq. 10). The ordering by
p-value need not match the ordering by reported gain.

![Bonferroni floor against J](../img/multiplicity.svg)

*Minimum net items for a possible exact McNemar rejection under Bonferroni across J comparisons
at familywise α = 0.05.*

```python
sixitem.bonferroni_floor(10), sixitem.holm_floor(10, r=3)
```

To plan a benchmark: possibly detecting a single-run gain Δ needs
N ≥ N_min = ⌈6/Δ⌉ items at α = 0.05 (Corollary 3): 120 items for 5 pp, 60 for 10 pp
(`sixitem.n_min(0.05)`).
