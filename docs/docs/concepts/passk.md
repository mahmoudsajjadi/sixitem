<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# pass@κ and other bounded scores

For any per-item scores X_i, Y_i in [0, 1] (avg@R, unbiased pass@κ, rubric or F1 scores), the
exact sign-flip p-value is at least 2^(1 − n0), where n0 counts items with a nonzero difference
(paper, Corollary 5(i)). A rejection at α = 0.05 therefore needs at least six items that differ.

Unbiased pass@κ scores lie on the lattice C(R, κ)^(−1)·ℤ, so the smallest attainable gain is
6 / (N·C(R, κ)) at α = 0.05:

```python
sixitem.passk_lattice_floor(30, 16, 4)   # pp, N = 30, R = 16 samples, pass@4
```

![pass@kappa lattice floor](../img/passk.svg)

*Sign-flip floor for unbiased pass@κ on N = 30 against samples per item R, for κ = 1 and κ = 4
(α = 0.05).*

With continuous scores there is no positive effect-size floor once N ≥ 6 (Corollary 5(ii)), and
the R-invariant t-guarantee of Theorem 2(b) holds unchanged for any scores in [0, 1]
(Corollary 5(iii)).
