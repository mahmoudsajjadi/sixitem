<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Reporting benchmark comparisons: a one-page standard

A short, reusable standard for any paper or leaderboard that compares systems on a fixed set of
items. It extends the reporting checklist of the paper (Section 8).

## Always report

1. **N**: the number of items actually evaluated (state subsets and why).
2. **R**: samples or runs per item, with decoding settings.
3. **The two counts** behind each headline percentage, or the percentages with enough decimals
   to recover them.
4. **One overlap count** per headline comparison: n01 (items the baseline solves and the new
   system misses) or n11. With it, readers can run the exact paired test.
5. **The paired test** and its result: exact McNemar for single runs; for R > 1, an item-level
   test over the N items with the paired item-level standard deviation s_d.
6. **Multiplicity**: the number of comparisons and the correction used.

## Never

- Claim a single-run gain below 6/N at α = 0.05: fewer than six net items can never pass an
  exact paired test.
- Test over N·R item-run pairs as if they were independent.

## When only marginals are available (e.g. reviewing someone else's paper)

Report the verdict (Impossible, Undetermined, Guaranteed), the exact p-value range over all
compatible tables, and, for Undetermined claims, the tipping-point correlation φ\*.
An Undetermined result is not an incorrect result: it means the reported numbers alone do not
settle the question.

## Before running experiments

Check that the benchmark can detect the gain you care about ([Designing a benchmark](design.md),
[atlas](atlas.md)). Three different quantities answer three different questions:

| Question | Quantity | Example: +2 pp over 70 %, α = 0.05 |
|---|---|---|
| Is significance even possible? | floor 6/N | N ≥ 300 |
| Is it detected with 80 % power if item correlation is 0.47? | exact power | N = 4,379 |
| Is it significant for every compatible table, any number of runs? | R-invariant guarantee | N ≥ 5,570 |

A copy-paste "significance section" template: `standard/EVAL_REPORT_CARD.md` in the repository.
