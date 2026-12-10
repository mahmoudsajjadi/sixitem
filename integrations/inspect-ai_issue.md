<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- DRAFT ONLY. Not submitted. Inspect AI's CONTRIBUTING.md (fetched 2026-11-24) requires an
     issue labelled `accepted` before any PR (PRs without one are closed automatically),
     Conventional Commit PR titles, `uv sync --locked`, `make hooks`, `uv run make check` and
     `uv run make test`, and asks contributors to disclose tooling used to prepare a PR.
     Open this as an issue first; do not open a PR until a maintainer accepts it. -->

# Feature request: paired comparison of two eval logs on the same samples

**Problem.** When two models are evaluated on the same dataset, the headline accuracies alone
do not determine whether the difference is significant: that depends on the paired table of
per-sample outcomes. For example, 72.0 % vs. 70.0 % on 500 samples corresponds to exact
McNemar p-values between 0.0020 and 0.597 across the paired tables compatible with those
accuracies.

**Proposal (optional, small).** A helper (CLI or function) that reads two logs, joins samples by
`id` (averaging epochs), and reports n10, n01 and the exact McNemar p-value for binary scores,
or an exact sign-flip test for scores in [0, 1]. It would use the existing `value_to_float`
conventions ("C" → 1, "P" → 0.5, "I"/"N" → 0).

**Prior art.** `sixitem compare --format inspect` (MIT) does this for `.eval` and `.json` logs;
it was checked against the inspect-ai 0.3.292 source.

**Disclosure.** I am an author of the six-item rule paper (https://github.com/mahmoudsajjadi/sixitem) and of `sixitem`. If
the maintainers accept the issue, I can implement it following the contribution guide.
