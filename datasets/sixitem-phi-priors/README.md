---
license: cc-by-4.0
language:
  - en
pretty_name: sixitem item-correlation priors
tags:
  - evaluation
  - benchmark
  - statistics
---
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# sixitem item-correlation priors

Empirical distributions of item-level correlation between model pairs on SWE-bench Verified,
SWE-bench Lite and ARC-Challenge. `data/phi_priors.json` is the file the `sixitem` package uses;
`data/phi_quantiles.{csv,parquet}` summarise it (quantiles 5-95 by family relation).

Construction, sources, licenses, calibration results and limitations: see
`priors/DATASET_CARD.md` and `priors/VALIDATION.md` in the repository (copied here at release).

## Schema of `phi_quantiles`

`prior`, `family_relation` (`cross_family` | `same_family`), `n_pairs`, `n_models`,
`q05` … `q95`, `revision` (source commit where a single one applies), `built` (date).

## Citation

Cite the paper (`sixitem cite`) and the dataset DOI: pending.
