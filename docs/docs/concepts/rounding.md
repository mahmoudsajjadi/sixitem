<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Rounding and infeasible reports

A percentage printed with ℓ decimals is compatible with every count c whose share c/N lies within
h = ½·10^(−ℓ)/100 of the printed value. The compatible counts form a box B_N (paper, eq. 18).
`sixitem` reads the printed string exactly, so "72.0" keeps one decimal.

**Infeasible.** If neither the rounding interval [r − h, r + h] nor the truncation interval
[r, r + 2h) contains a multiple of 1/N, the value cannot come from a single run of unweighted
binary scoring on N items (Proposition 5(0)):

```bash
$ sixitem 500 49.2 48.9
Infeasible  (exact McNemar, alpha = 0.05)
  N = 500: 48.9% of 500 = 244.5 items; not attainable under single-run binary scoring. ...
```

The check flags an inconsistency; it does not say which cause applies (different denominator,
item subset, repeated runs, or a score copied from another report).

**Rounding-sensitive.** When the box contains pairs with different verdicts, the printed values
cannot settle the claim (Proposition 5(1)).

![Verdicts over a rounding box](../img/rounding.svg)

*Every integer pair (a, b) compatible with "61 %" and "60 %" printed without decimals on
N = 500, coloured by verdict at α = 0.05.*

```python
rr = sixitem.from_percentages(500, "61", "60")
rr.verdict, rr.verdict_set     # ('Rounding-sensitive', ('Impossible', 'Undetermined'))
```
