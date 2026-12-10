<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Evaluation report card: significance section (template)

A one-page "significance section" for papers and leaderboards, in the spirit of model cards.
Fill one row per headline comparison. LaTeX: `report_card.tex`; HTML: `report_card.html`.

## Significance of headline comparisons

| Field | Value |
|---|---|
| Benchmark and version | e.g. SWE-bench Verified, dataset revision `…` |
| Items N | e.g. 500 (state any subset and why) |
| Runs per item R | 1, or R with decoding settings; scores averaged per item before testing |
| Systems compared | A = …, B = … (same items, same harness) |
| Scores | a = … (…%), b = … (…%); net items k = a − b |
| Paired test | exact McNemar (R = 1) / item-level sign-flip or paired t over N items (R > 1) |
| Overlap count | n01 = … (items B solves and A misses), or "not available" |
| Result | p = … if the overlap is reported; otherwise the six-item verdict: Impossible / Undetermined / Guaranteed with p ∈ [p_L, p_U] |
| φ\* (if Undetermined) | tipping-point item correlation, e.g. 0.904 |
| Multiplicity | number of comparisons J and correction (e.g. Holm) |
| Item log | link to per-item results in the item-level log format (`ITEM_LOG_SPEC.md`) |

Suggested sentence: "Following the six-item rule \citep{sixitem}, Table X reports for each comparison
the overlap count and the exact paired test; per-item results are available at <link>."

`sixitem check N A B --latex` produces the result sentence for a single comparison.
