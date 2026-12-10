<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- DRAFT ONLY. Not submitted. Before opening: read the project's current contribution guide
     (the path CONTRIBUTING.md at the repository root returned HTTP 404 on 2026-11-24; check
     docs/ and the README), search existing issues, and follow their template. -->

# Proposal: optional paired-comparison summary from `--log_samples` output

**Problem.** Comparisons between two runs are usually read from aggregate accuracies, but
significance on a fixed item set depends on the paired 2×2 table. For example, 72.0 % vs.
70.0 % on 500 items is consistent with exact McNemar p-values anywhere from 0.0020 to 0.597
depending on how many items the two runs disagree on. The per-sample logs written with
`--log_samples` already contain everything needed for the exact paired test.

**Proposed change (minimal, optional).** A small utility, for example
`python -m lm_eval.compare samples_A.jsonl samples_B.jsonl --metric acc`, that joins two
samples files on `doc_id` (and `filter`) and prints n10, n01, the exact McNemar p-value, and,
for non-binary metrics, a sign-flip test over documents. No change to evaluation itself and no
new required dependency.

**Prior art.** The `sixitem` package (MIT) implements this from the same files
(`sixitem compare --format lmeval`, verified against lm-eval 0.4.13); the utility could
depend on it optionally or reimplement the ~50 lines needed.

**Disclosure.** I am an author of the paper that introduces the six-item rule (https://github.com/mahmoudsajjadi/sixitem)
and of `sixitem`. I am happy to implement and maintain the utility, or to keep it external if
you prefer.
