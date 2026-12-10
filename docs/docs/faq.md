<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# FAQ

**My bootstrap CI excludes zero but the verdict is Impossible. Why?**
A percentile bootstrap and an exact test can disagree when few items are discordant. The paper
(Remark 2) cites a reported 95 % paired bootstrap CI of [−26.7 %, −3.3 %] for 11 vs. 15 correct
on AIME 2024 (N = 30), whereas k = 4 has exact p ≥ 2^(−3) = 0.125 for every compatible table.
With marginals only, a bootstrap interval cannot even be reconstructed; `sixitem` bounds its
standard error instead (Corollary 6).

**Is this Bayesian?**
No. The bounds are frequentist: the exact range of a conditional test's p-value over every
paired table compatible with the reported numbers. Correlation caps (Proposition 3) let you add
assumptions explicitly.

**What if the items are not a sample?**
If the benchmark itself is the whole population of interest, there is no sampling uncertainty
and no test is needed. The tests here treat the N items as a sample from the task distribution
they represent (assumption A3).

**Mid-p or exact?**
The exact conditional test controls type-I error; the mid-p value is less conservative and does
not (paper, Section 1.1). `--test midp` lowers the floor from 6 to 5 net items at α = 0.05.

**One-sided tests?**
If a one-sided test is prespecified, the exact floor becomes ⌈log2(1/α)⌉ = 5 and the mid-p floor
4 at α = 0.05 (Remark 3). A one-sided test at α equals the two-sided computation at 2α:
`sixitem check ... --alpha 0.10`.

**Does it work for open-ended arenas or different item sets?**
No. The bounds apply to paired evaluations on a fixed set of N common items.

**Are the bounds jointly valid for three or more models?**
They are sharp for each pair. Pairwise-compatible tables need not be jointly realizable across
three or more models.
