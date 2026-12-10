<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Dataset card: sixitem empirical item-correlation priors

**File:** `python/src/sixitem/data/phi_priors.json` (shipped with the package; also packaged
as `datasets/sixitem-phi-priors/`). **Built by:** `tools/build_priors.py` on 2026-11-24.

## What it contains

For each benchmark, the distribution of item-level correlation φ̂ between the correctness
vectors of two models evaluated on the same items:

| Prior id | Items N | Models | Pairs | Cross-family pairs | Cross-family q90 |
|---|---:|---:|---:|---:|---:|
| `swe-bench-verified` | 500 | 35 | 591 | 152 | 0.473 |
| `swe-bench-lite` | 300 | 35 | 588 | 108 | 0.478 |
| `arc-challenge` | 1,172 | 23 | 253 | see file | 0.660 |

Per benchmark: quantiles 5, 10, 25, 50, 75, 90, 95 for cross-family and same-family pairs, the
sorted list of cross-family φ̂ values (used by `prob_significant`), counts, source and revision.

## Construction

The pair statistics are those of the paper's Audit A:

- **SWE-bench Verified and Lite**: per-instance `resolved` lists from `SWE-bench/experiments` at
  commit `40f164d`, mapped to the official instance ids; an instance absent from `resolved` counts
  as unresolved. Backbone families come from a hand-checked table; submissions with an undocumented
  backbone (`other`) are excluded from cross-family summaries.
- **ARC-Challenge**: 25-shot `acc_norm` per-item results from the archived Open LLM Leaderboard
  `details_*` datasets (organization `open-llm-leaderboard-old` on the Hugging Face Hub). Each file
  is identified by its run timestamp and SHA-256 in the JSON.
- Quantiles use linear interpolation between order statistics.

## Licenses and redistribution

| Source | Declared license (checked 2026-11-24) | What is included here |
|---|---|---|
| github.com/SWE-bench/experiments | none declared (GitHub API) | derived pair statistics only |
| princeton-nlp/SWE-bench_Verified, _Lite (HF) | none declared on the dataset card | none (ids only inside the source) |
| open-llm-leaderboard-old/details_* (HF) | none declared | derived pair statistics only |
| allenai/ai2_arc (HF) | CC BY-SA 4.0 | none (questions are not used) |

No item-level model outputs or benchmark items are redistributed. The priors themselves are
released under CC BY 4.0. Rebuild locally from the sources with the paper's scripts and
`tools/build_priors.py`.

## Intended use

Turning an Undetermined verdict into an *estimated* probability of significance, labelled as
predictive. It is not a hypothesis test and must not replace reporting the overlap count.

## Limitations

- Panels are small (21 of 35 SWE-bench submissions have a documented backbone; 23 open 2023-2024
  models on ARC) and older than current frontier models; re-estimate for new model families.
- Same-family and derived models can be much more correlated than the cross-family prior assumes.
- Held-out calibration (`priors/VALIDATION.md`) shows good discrimination but **poor calibration
  in the middle range on SWE-bench**: pairs given 0.2-0.7 were almost always significant. Treat
  mid-range probabilities as conservative.

## Citation

Cite the paper (`sixitem cite`) and, for the data, the dataset DOI once minted (pending).
