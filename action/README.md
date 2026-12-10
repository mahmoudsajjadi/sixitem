<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# six-item rule leaderboard audit (GitHub Action)

Classifies every adjacent pair of a leaderboard as Impossible, Undetermined or Guaranteed
(exact McNemar from reported scores) and writes a Markdown report to the job summary.

## Inputs

| Input | Default | Meaning |
|---|---|---|
| `scores-file` | required | CSV with columns `model,score`; scores as printed (`72.0`) or as counts |
| `N` | | number of items (or use `bench`) |
| `bench` | | registry id, e.g. `swe-bench-verified`, `gpqa-diamond` |
| `alpha` | `0.05` | two-sided level |
| `J` | | Bonferroni over J comparisons; `auto` = number of adjacent pairs |
| `fail-on` | `none` | `impossible` fails the step when any adjacent gap is Impossible |
| `sixitem-version` | `sixitem` | pip requirement, e.g. `sixitem==0.1.0` |
| `comment-on-pr` | `false` | `true` posts the report as a PR comment with `gh`; needs `pull-requests: write` |

The step needs Python on the runner (`actions/setup-python`). See `example-workflow.yml`.

## Output

`report`: path of the Markdown report (`sixitem-report.md`).

Verdicts describe what the reported numbers can support under an exact paired test; they are
not judgements of the models. Publishing per-item results lets readers run the paired test
directly. Cite: `sixitem cite`.
