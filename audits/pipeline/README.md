<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Audit pipeline (semi-automated; semiannual to start)

1. **Candidates** (automatic, metadata only):
   `python discover_candidates.py --from 2027-01-01 --to 2027-03-31 --out candidates.csv`
   lists new cs.CL / cs.LG papers whose title or abstract mentions a target benchmark. arXiv API
   terms are respected (one request per 3 s, single connection, cached responses).
2. **Extraction** (human): for each candidate, open the paper, find the headline comparison and
   record it in `<quarter>/claims.csv` (schema in `../README.md`) with the exact table or page.
   A second person re-checks every row. No automatic PDF table extraction is used as ground truth.
3. **Notify authors** of each listed paper with `CONTACT_TEMPLATE.md` and wait for replies.
4. **Classify and report:** `python ../template/run_audit.py <quarter>/claims.csv --out <quarter>/report.md`
   and `python quarterly_report.py */claims.csv --out trends.md` (aggregate shares by benchmark and
   quarter, infeasible-score rate).

Style: aggregate statistics; rows cite exact locations; no characterisation of authors or results.
