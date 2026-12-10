# sixitem

[![six-item rule: checked](assets/badges/checked.svg)](https://mahmoudsajjadi.github.io/sixitem)
[![PyPI](https://img.shields.io/pypi/v/sixitem)](https://pypi.org/project/sixitem/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25070286.svg)](https://doi.org/10.5281/zenodo.25070286)

**What reported benchmark accuracies can and cannot say about significance.**

![The Six-Item Rule explainer preview](assets/six_item_rule_preview.gif)

*[Watch the 56-second explainer video with narration and music (1080p MP4)](assets/six_item_rule_explainer.mp4)*

At two-sided α = 0.05, a single-run gain of fewer than **six net items** cannot be significant
under an exact McNemar test, on any benchmark and for any item correlation. Above that floor,
`sixitem` computes the sharp range of the paired p-value over every 2×2 table compatible with
two reported accuracies and returns **Impossible**, **Undetermined** or **Guaranteed**.

```bash
pip install sixitem
sixitem 500 72.0 70.0
```

```text
Undetermined  (exact McNemar, alpha = 0.05)
  N = 500, A = 72.0%, B = 70.0%, k = 10 net items (+2.00 pp)
  p in [0.0020, 0.597]
  Significant iff A loses at most m_crit = 5 items to B, i.e. item correlation phi >= 0.904 (max 0.953)
  Paired SE in [0.63, 3.41] pp
Cite: sixitem cite
```

- **Interactive Space (Hugging Face)**: https://huggingface.co/spaces/sajjadi/sixitem
- **Calculator** (offline, no tracking): https://mahmoudsajjadi.github.io/sixitem/calculator/
- **Documentation**: https://mahmoudsajjadi.github.io/sixitem
- **Paper (Preprint)**: https://doi.org/10.5281/zenodo.25070286

## What is in this repository

| Path | Content |
|---|---|
| `python/` | the `sixitem` package (standard library only; SciPy optional) |
| `web/` | static calculator, a JavaScript port tested against Python |
| `docs/` | documentation site (MkDocs) |
| `action/` | GitHub Action for leaderboard audits |
| `audits/` | claim-audit template and the paper's 35-row sample |
| `mcp/`, `space/`, `agent-skill/` | optional front ends |
| `integrations/` | upstream proposals (drafts) and a conda-forge recipe |
| `tools/` | parity checks against the paper, fixture and release tools |

## Features

- Exact, mid-p, asymptotic and continuity-corrected McNemar bounds; `m_crit` and `phi*`.
- Printed percentages read exactly ("72.0" keeps its decimal); infeasible scores flagged.
- Correlation caps, Bonferroni/Holm floors, minimum benchmark size.
- avg@R and pass@kappa floors and the R-invariant paired-t guarantee.
- Pooling across benchmarks (stratified McNemar and Fisher).
- Exact paired tests from item logs (CSV/JSONL, SWE-bench, lm-evaluation-harness, Inspect AI).
- Leaderboard audits, a LaTeX sentence for papers, SVG badges.

Every number the package prints for the paper's examples is checked against the paper
(`python tools/check_parity.py`, 154 entries).

## How to cite

```bibtex
@article{sixitem,
  title   = {The Six-Item Rule: What Reported Accuracies Can and Cannot Tell Us About Significance in LLM Benchmarks},
  author  = {Sajjadi Mohammadabadi, Seyed Mahmoud},
  journal = {Preprint, under review at Machine Learning},
  year    = {2026},
  doi     = {10.5281/zenodo.25070286},
  url     = {https://doi.org/10.5281/zenodo.25070286}
}
```

Suggested wording: "Following the six-item rule \citep{sixitem}, we report the paired verdict,
the exact McNemar p-value range and the tipping-point correlation for each comparison."
`sixitem check ... --latex` writes such a sentence for a specific comparison.

## License

Code: MIT (`LICENSE`). Documentation, figures and texts: CC BY 4.0 (`LICENSE-docs`).
