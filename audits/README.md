<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Claim audits

`template/` holds a reusable audit: a claims ledger and `run_audit.py`, which classifies each
row with Rule P from the paper (Appendix B) and writes `report.md` and a verdict figure.

`2026Q4-sample/` reproduces the paper's Audit B: 35 source-checked comparisons from 7 sources.
Rule P gives 3 Impossible, 6 Infeasible at R = 1, 1 Undetermined, 9 avg@R without a paired
SE, and 16 Guaranteed, matching the paper (`tools/check_parity.py` checks this).

## claims.csv schema

| Column | Content |
|---|---|
| `source` | citation of the report and version |
| `URL` | stable URL (arXiv abs with version, model card, blog post) |
| `locator` | exact table, page or footnote |
| `benchmark`, `N` | benchmark and number of items actually evaluated |
| `R` | samples per item as stated in the source (1 if single run or not stated) |
| `model_A`, `score_A` | system claimed better and its score **as printed** |
| `model_B`, `score_B` | comparator and its score as printed |
| `notes` | protocol notes: decoding, copied baselines, subsets |

## Producing an audit (semiannual to start; quarterly once demand and capacity allow)

1. Fix the inclusion rule before looking at results (benchmarks, date window, how the headline
   comparison is chosen); write it down and keep it with the ledger.
2. Extract each row by hand from the primary source; a second person re-checks every row.
3. Run `python template/run_audit.py claims.csv --out report.md --figure verdicts.png`.
4. Before any public mention of a specific paper, notify its authors (see the contact template
   in `pipeline/`, Phase 24) and correct the ledger if they point out an extraction error.

Style: report counts and exact source locations; describe what printed numbers can support
under a stated protocol. Do not characterise authors or results as wrong or misleading.
