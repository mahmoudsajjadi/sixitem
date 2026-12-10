<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Reviewers: checking a claimed gain in 30 seconds

1. Find N (the benchmark's item count) and the two printed scores.
2. Run `sixitem check N A B` or open the [calculator](../calculator/index.html).
3. Read the verdict:
    - **Impossible**: the gain cannot be significant under an exact paired test.
    - **Infeasible**: a printed score is not a multiple of 1/N; ask how it was computed.
    - **Undetermined**: ask for the overlap count n01; quote φ\*.
    - **Guaranteed**: the gain is significant for every compatible table.

## Comment template

> The reported +X pp on N = … items corresponds to k = … net items. Across all paired tables
> compatible with the reported accuracies, the exact McNemar p-value for this comparison lies
> in [p_L, p_U], so the reported numbers alone do not establish significance at α = 0.05.
> Could the authors report the number of items solved by the baseline but not by the proposed
> method (n01), or the paired test result? If scores average several runs, please report N, R
> and the paired item-level standard deviation.

Keep the comment factual and ask for information, not citations: an Undetermined result is not
an incorrect result, and the verdict describes what the printed numbers can support, not the
quality of the method. If you are an author of the six-item rule paper, do not use your review
to suggest citing it. A longer neutral checklist is in `outreach/review_checklist.md`.
