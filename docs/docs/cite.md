<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# How to cite

Please cite the paper when you use the rule, the package, the calculator or the audit template.

## BibTeX

```bibtex
@article{sixitem,
  title   = {The Six-Item Rule: What Reported Accuracies Can and Cannot Tell Us About Significance in LLM Benchmarks},
  author  = {Sajjadi Mohammadabadi, Seyed Mahmoud},
  journal = {Preprint, under review at Machine Learning},
  year    = {2026},
  url     = {https://github.com/mahmoudsajjadi/sixitem},
  eprint  = {pending},
  archivePrefix = {arXiv}
}
```

To cite a specific software version, add the software record (`sixitem cite --format software`),
whose DOI comes from Zenodo: pending.

## APA

Sajjadi Mohammadabadi, Seyed Mahmoud (2026). The Six-Item Rule: What Reported Accuracies Can and Cannot Tell Us About
Significance in LLM Benchmarks. Preprint, under review at Machine Learning. https://github.com/mahmoudsajjadi/sixitem

## CFF

`CITATION.cff` in the repository (GitHub shows a "Cite this repository" button).

## Suggested wording

- "Following the six-item rule \citep{sixitem}, we report the paired verdict, the exact McNemar
  p-value range and the tipping-point correlation for each comparison."
- "All single-run gains exceed the six-item floor \citep{sixitem}; we report the overlap count
  n01 for each comparison."
- `sixitem check ... --latex` writes a ready sentence ending in `\citep{sixitem}`.
