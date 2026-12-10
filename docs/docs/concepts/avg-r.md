<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# avg@R: add items, not runs

With R runs per item, average each item first (X_i, Y_i on the grid {0, 1/R, …, 1}) and test
over the N items, not the N·R item-run pairs (paper, assumption A4).

- **Floors shrink as 1/R.** The exact item-level sign-flip test needs |Δ| ≥ 6/(N R) at α = 0.05
  and N ≥ 6 (Corollary 4); the paired t-test needs |Δ| ≥ 4/(N R) for N ≥ 5 (Theorem 2(a)).
- **The guarantee does not shrink.** Whatever R is, every configuration with pooled mean p̄ rejects
  under the item-level paired t-test once |Δ| ≥ Δ_guar = c √(2 min(p̄, 1 − p̄) / (N − 1 + c²)),
  with c the t quantile on N − 1 degrees of freedom (Theorem 2(b)).

![avg@R floors and guarantee](../img/avg_r.svg)

*Sign-flip floor 6/(N R) (dashed) and the R-invariant paired-t guarantee at p̄ = 0.5 (solid)
against R, for N = 30 and N = 198, α = 0.05.*

More runs lower the floor but never the guarantee, so beyond a few runs power comes from
items. In the paper's simulation (Design 2, +5.0 pp), item-level power at N = 30 rises from
6.8 % (R = 1) to 36.2 % (R = 64) with a ceiling of 40.8 % as R → ∞, while N = 198 reaches
98.8 % at R = 64.

```bash
sixitem avg --N 30 --R 16 --delta 5.0 --pbar 0.5
```

Pooling all N·R pairs as independent inflates false positives under item heterogeneity
(paper, Section 7.2): report N, R and the paired item SD s_d.
