<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Leaderboard maintainers: adjacent-rank audits

Adjacent ranks are often separated by a handful of items. In the paper's Audit A, 48.4 % of
adjacent rank pairs with unequal accuracy on SWE-bench Verified (15 of 31) and 85.7 % on
SWE-bench Lite (24 of 28) had k < 6 and were Impossible.

```bash
# scores.csv has columns model,score (printed percentages or counts)
sixitem leaderboard scores.csv --bench swe-bench-verified --format md --out audit.md
sixitem leaderboard scores.csv --N 500 --J auto     # Bonferroni over the adjacent pairs
```

The report lists each adjacent pair, its net items, verdict and exact p-value range, and a
summary line such as "15 of 31 adjacent gaps are Impossible".

## GitHub Action

The repository ships a composite action (`action/`) that runs the audit on every change to a
scores file and writes the report to the job summary:

```yaml
- uses: mahmoudsajjadi/sixitem/action@v0
  with:
    scores-file: leaderboard/scores.csv
    N: 500
    fail-on: none
```

See `action/README.md` for inputs and the optional pull-request comment.

## Suggested columns

- "net items vs next rank" (k), and
- a flag when k < 6 ("within the six-item floor").

Publishing per-item results lets anyone compute the exact paired test instead of bounds.
