<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# m_crit and the tipping-point correlation phi*

For an Undetermined claim, significance holds if and only if A loses at most
**m_crit(k, α)** items to B (paper, Proposition 2). m_crit depends only on k and α:

| k | 6 | 8 | 10 | 15 |
|---|---:|---:|---:|---:|
| m_crit(k, 0.05) | 0 | 2 | 5 | 18 |

The item-level Pearson correlation is a decreasing affine function of m (eq. 12):

φ(m) = (b(N − a) − N m) / √(a(N − a) b(N − b)).

So m ≤ m_crit is the same as φ ≥ **φ\* = φ(m_crit)**. In the worked example (360 vs 350 of
500), φ\* = 0.904 out of a feasible maximum of 0.953: the two models would have to agree on
almost every item.

![phi* against gain](../img/phistar.svg)

*Tipping-point correlation φ\* against the gain over a 70 % baseline at α = 0.05 for N = 500,
198 and 60; dotted line at 0.47.*

## Correlation caps

If domain knowledge or calibration data bound φ, the p-value range tightens (Proposition 3):

```python
sixitem.constrained_range(500, 360, 350, phi_lo=-1, phi_hi=0.75).status   # 'Impossible under cap'
sixitem.min_k_under_cap(500, 0.70, 0.75).k_min                            # 16
```

In the paper's Audit A, the 90th percentile of cross-family item correlations on SWE-bench
Verified is 0.47; at that cap a 70 % baseline needs k ≥ 22 net items (+4.40 pp). An empirical
percentile is a predictive calibration, not a proof that a specific pair cannot exceed it.
