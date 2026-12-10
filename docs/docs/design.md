<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Designing a benchmark: how many items?

Three different questions have three different answers.

| Question | Function | Result for +2 pp over a 70 % baseline |
|---|---|---|
| Can a +2 pp single-run gain be significant at all? | `n_required_floor(2.0)` | N ≥ 300 (6 net items) |
| Is it significant for every compatible table, any number of runs? | `n_required_guaranteed(2.0, pbar=0.71)` | N ≥ 5,570 |
| Is it detected with 80 % power if item correlation is 0.47? | `n_for_power(2.0, p_b=0.70, phi=0.47)` | N = 4,379 |

```bash
sixitem design --delta 2.0 --pb 0.70 --phi 0.47 --power 0.8
```

## Exact power

For true accuracies p_A, p_B and item correlation φ, eq. (12) of the paper fixes the cell
probabilities: p11 = p_A p_B + φ √(p_A(1−p_A)p_B(1−p_B)), p10 = p_A − p11, p01 = p_B − p11.
`sixitem` computes the exact power of the exact McNemar test for "A > B" by summing over the
number of discordant items, D ~ Bin(N, p10 + p01); given D = d the test rejects if and only if the
reverse wins are at most r_d. The power agrees with a 100,000-draw Monte Carlo simulation within
three Monte Carlo standard errors on 20 random configurations (test suite). Infeasible
correlations (outside the Fréchet bounds) raise an error.

Higher item correlation means fewer discordant items and fewer items needed:

| φ | +2 pp | +5 pp | +10 pp |
|---:|---:|---:|---:|
| 0 | 8,178 | 1,291 | 313 |
| 0.30 | 5,755 | 914 | 223 |
| 0.47 | 4,379 | 700 | 174 |
| 0.66 | 2,840 | 457 | 112 |
| 0.75 | 2,111 | 344 | 82 |

*Items for 80 % power at α = 0.05 over a 70 % baseline.* The values 0.47 and 0.66 are the
cross-family 90th percentiles of item correlation on SWE-bench Verified and ARC-Challenge in the
paper's Audit A; your models may differ.

![Items needed against gain](img/design.svg)

*Items needed for 80 % power against the target gain over a 70 % baseline for five item
correlations (log scales); dashed line: the floor below which the gain is Impossible.*

Power is not exactly monotone in N because the test is discrete; `n_for_power` returns the
first N (found by bisection and checked downward) at which power reaches the target.

## Repeated runs

Averaging R runs per item lowers the floor (`n_required_floor(delta, R=R)`) but not the
R-invariant guarantee; see [avg@R](concepts/avg-r.md).
