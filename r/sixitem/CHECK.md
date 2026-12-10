<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# R package status and check instructions

**Status: NOT RUN.** R was not installed on the build machine (2026-11-24), so neither the tests
nor `R CMD check --as-cran` have been executed. The code is a direct port of the tested Python
functions using base R and `stats` (`pbinom`, `dbinom`, `pchisq`, `qt`, `qnorm`), and the
parity fixtures in `inst/extdata/` were generated from the Python package
(`tools/make_r_fixtures.py`), but agreement to 1e-9 is unverified until the steps below pass.

## Steps (owner, with R >= 4.1)

```r
install.packages(c("roxygen2", "testthat", "knitr", "rmarkdown"))
setwd("r/sixitem")
roxygen2::roxygenise()          # writes man/*.Rd and refreshes NAMESPACE from the roxygen tags
testthat::test_local()          # parity tests against the Python fixtures
```

```bash
cd r
R CMD build sixitem
R CMD check --as-cran sixitem_0.1.0.tar.gz
```

Fix every ERROR and WARNING; explain any remaining NOTE in the CRAN submission comment.
Expected NOTE: "New submission".

## CRAN policy points (https://cran.r-project.org/web/packages/policies.html, fetched 2026-11-24)

- Submit through https://CRAN.R-project.org/submit.html with the tarball from `R CMD build`.
- Must pass `R CMD check --as-cran` without warnings or significant notes.
- DESCRIPTION names a single maintainer (a person) with an e-mail address: fill
  `mahmoud.sajjadi@unr.edu` with a monitored address before submission.
- Examples should run in a few seconds; no internet access in examples or tests (none used).
- Should run on at least two major platforms: check on win-builder and R-hub before submitting.
- Package name must not clash with current or archived CRAN packages: verify `sixitem` on CRAN
  (not checked).
