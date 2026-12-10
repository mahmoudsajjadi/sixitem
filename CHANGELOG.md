# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - unreleased

### Added
- Exact, mid-p and asymptotic McNemar bounds from marginal accuracies, the three verdicts,
  `m_crit`, `phi*`, and the paired standard-error range (pure Python, no dependencies).
- Rounding-aware classification of printed percentages, including infeasibility checks.
- Correlation-constrained bounds, multiplicity floors, avg@R and pass@kappa floors, the
  R-invariant paired-t guarantee, pooling across benchmarks, Suissa-Shuster test (SciPy).
- Exact paired tests from item logs with CSV/JSONL, SWE-bench, lm-evaluation-harness and
  Inspect AI adapters.
- Command-line interface (`sixitem`), leaderboard audit, LaTeX sentence and SVG badges.
- Static web calculator, documentation site, GitHub Action and audit template.
