<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Data redistribution: status and permission requests

Decision (2026-11-25): release aggregate statistics first; ask the source maintainers before
publishing anything item-level. Public accessibility is not permission to redistribute; equally,
the absence of a declared license does not by itself make independently computed factual
statistics unpublishable. The owner decides each row.

| Package / file | What it contains | Source license (checked 2026-11-24) | Plan |
|---|---|---|---|
| `sixitem-phi-priors` | quantiles and per-pair item correlations (one number per model pair) | sources declare none (SWE-bench experiments, Open LLM Leaderboard details); ARC CC BY-SA 4.0 | **release with the first public version** (aggregate) |
| `sixitem-claims-ledger` | 35 published comparisons, printed scores, locators | public reports; facts and short citations | release after author notification (2 weeks) and second-person verification |
| `sixitem-audit-a` pair tables | per-pair 2x2 counts, p-values, correlations | as above | **hold** until the SWE-bench and Open LLM Leaderboard maintainers reply; per-pair counts are derived statistics but allow partial reconstruction |
| `sixitem-audit-a` item folds | public instance ids + fold bit | instance ids from princeton-nlp/SWE-bench_* (no declared license) | hold with the pair tables |
| Paper supplement (`../supplement.zip`, outside this folder) | **item-level** matrices: SWE-bench Verified 35 x 500, Lite 35 x 300; ARC `predictions.csv` (1.6 MB); no license file | as above | **owner action:** check what is visible on OpenReview; if needed, ask the action editor about replacing it with retrieval scripts + checksums; add a license for the original code |

## Request 1: SWE-bench maintainers (draft, send by hand)

**Subject:** Permission to redistribute derived per-pair statistics from SWE-bench/experiments

Dear SWE-bench maintainers,

In a paper on significance testing for benchmark comparisons we computed, from the public
`results/results.json` files in SWE-bench/experiments (commit 40f164d), paired statistics for
pairs of submissions on Verified and Lite: for each pair, the 2x2 table of resolved/unresolved
counts, the exact McNemar p-value and the item-level correlation. We do not redistribute
per-instance results, trajectories or patches.

The repository does not state a license. May we publish these per-pair statistics (about 1,200
rows) as a CC BY 4.0 dataset with attribution to SWE-bench and the submitting teams? If you
prefer, we will publish only aggregate summaries and a script that rebuilds the tables from your
repository.

Best regards,
<SENDER>

## Request 2: Open LLM Leaderboard (archived) maintainers (draft, send by hand)

**Subject:** Redistribution of derived statistics from open-llm-leaderboard-old details datasets

Dear maintainers,

We used the archived `details_*` datasets (ARC-Challenge, 25-shot acc_norm) for 23 open models to
compute item-level correlations between model pairs for a paper on significance testing. The
datasets do not declare a license. May we publish derived per-pair statistics (253 rows: paired
counts, p-values, correlations), with attribution and file checksums, under CC BY 4.0? We would
not redistribute the per-item predictions themselves.

Best regards,
<SENDER>

Record replies here (date, sender, decision) before changing any "hold" above.
