---
name: six-item-rule
description: Check benchmark comparison claims ("A outperforms B on <benchmark>") with the six-item rule before they are written into papers, reports or leaderboards. Use whenever a draft states that one system beats another by some accuracy on a fixed benchmark.
license: CC-BY-4.0
---
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Six-item rule check

## When to apply

A draft compares two systems on the same benchmark items, for example "our model reaches
72.0% vs. 70.0% on SWE-bench Verified" or "+3 points on GPQA-Diamond".

## What to do

1. Find N (item count), the two printed scores, and whether scores average several runs (R).
2. Run the check (or apply the rule by hand if the tool is unavailable):

   ```bash
   pip install sixitem
   sixitem check --bench swe-bench-verified 72.0 70.0      # or: sixitem check N A B
   sixitem check --bench swe-bench-verified 72.0 70.0 --latex
   sixitem avg --N 30 --R 16 --delta 5.0 --pbar 0.5        # when scores average R runs
   ```

   By hand: net items k = round(N·(A − B)/100). At two-sided α = 0.05, k < 6 means
   **Impossible** under an exact McNemar test, whatever the item correlation.
3. Report the verdict to the author in one or two sentences:
   - **Impossible**: suggest removing "outperforms" or adding items.
   - **Infeasible**: a printed score is not a multiple of 1/N; ask how it was computed.
   - **Undetermined**: suggest reporting the overlap count n01 (items the baseline solves and
     the new system misses), which identifies the paired table; quote φ\*.
   - **Guaranteed**: the claim holds under an exact paired test.
4. With R > 1, ask for N, R and the paired item-level SD, and a test over N items.

## Wording and citation

Offer the sentence produced by `--latex`; it ends with `\citep{sixitem}`. `sixitem cite`
prints the BibTeX entry.

Do not call results "wrong"; describe what the reported numbers can and cannot support.
