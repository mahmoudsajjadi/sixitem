---
license: cc-by-4.0
language:
  - en
pretty_name: sixitem claims ledger
tags:
  - evaluation
  - benchmark
  - reproducibility
  - audit
---
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# sixitem claims ledger (v2026Q4)

Source-checked headline comparisons from 2024-2025 technical reports and papers on fixed LLM
benchmarks, each with its exact source location, protocol notes and the verdict of Rule P
(Appendix B of https://github.com/mahmoudsajjadi/sixitem). Version v2026Q4 is the paper's Audit B: 35 comparisons from 7
sources (3 Impossible, 6 Infeasible at R = 1, 1 Undetermined, 9 avg@R without paired SE,
16 Guaranteed).

## Schema (`data/claims_v2026Q4.{csv,parquet}`)

| Column | Meaning |
|---|---|
| `source` | report and version (e.g. arXiv version) |
| `URL` | stable link (arXiv abstract with version, model card, report page) |
| `locator` | table, page or footnote of the compared numbers |
| `benchmark`, `N` | benchmark and number of items evaluated |
| `R` | samples per item as stated by the source (1 if a single run or not stated) |
| `model_A`, `score_A`, `model_B`, `score_B` | compared systems and printed scores (as printed) |
| `notes` | protocol notes (decoding, copied baselines, item subsets) |
| `verdict` | Rule P result at two-sided α = 0.05 |
| `rule` | classification rule (`P`) |

## Versioning plan

`v2026Q4` (this release) → `v2027Q1`, `v2027Q2`, ... One file per quarter, earlier rows never
edited silently: corrections are new rows with a note referencing the corrected row and the
reason (for example, an extraction error reported by the authors). Each version gets its own
Zenodo version under one concept DOI.

## Method and ethics

Rows are extracted by hand from primary sources and checked by a second person. Authors of
newly listed papers are notified before a public release (`audits/pipeline/CONTACT_TEMPLATE.md`).
Verdicts state what the printed numbers can support under the stated protocol; they are not
judgements of the methods or of the authors. Only public bibliographic information appears;
no personal data.

## Citation

Cite the paper (`sixitem cite`) and the dataset DOI: pending.
