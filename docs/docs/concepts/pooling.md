<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Pooling across benchmarks

Small gains on several benchmarks can add up, if they are pooled at the item level
(paper, Proposition 4).

- **Stratified pooled McNemar.** With K = Σ k_j ≥ 1, the pooled reverse wins range over
  [L, U] with L = Σ max(0, −k_j) and U = Σ min(b_j, N_j − a_j); the sharp bounds are
  [p_E(K, L), p_E(K, U)]. This assumes (A3) jointly across the pooled discordant items.
- **Fisher combination** of one-sided per-benchmark p-values has a sharp range for
  T_F = −2 Σ ln p_j; the χ²(2J) reference is conservative for discrete p-values.

Five benchmarks with k_j = 3 each: Fisher gives T_F ≤ 20.79 and χ²(10) p ≥ 0.0226, while
stratified pooling has K = 15 and can reach p_E(15, 0) = 2^(−14).

![Pooling against Fisher](../img/pooling.svg)

*Smallest attainable p across J benchmarks with three net items each: stratified pooled exact
McNemar (two-sided) and Fisher's combination of one-sided p-values (χ²(2J) reference); dashed
line α = 0.05.*

```bash
sixitem pool --file benchmarks.csv     # columns N,a,b
```
