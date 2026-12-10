<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Harness users: comparing two runs from item logs

When per-item results exist, run the exact paired test instead of bounding it.

```bash
sixitem compare runA.csv runB.csv                                  # columns item_id,correct (or score)
sixitem compare a.jsonl b.jsonl --format jsonl
sixitem compare samples_gsm8k_A.jsonl samples_gsm8k_B.jsonl --format lmeval --metric exact_match --filter strict-match
sixitem compare a.eval b.eval --format inspect --scorer match
sixitem compare A/results.json B/results.json --format swebench --ids verified_ids.txt
```

The output shows the true paired result next to what the marginals alone would have implied:

```text
Paired result from item logs (N = 30): A = 21, B = 12
  n10 (only A) = 9, n01 (only B) = 0, exact McNemar p = 0.0039, item correlation phi = 0.535
  -> A > B is significant at alpha = 0.05
What the marginals alone would have implied:
  Undetermined: p in [0.0039, 0.122], significance iff phi >= -0.059
  Report the overlap count (n01 or n11) so readers can check the paired test.
Cite: sixitem cite
```

(Output for a synthetic 30-item example.)

| Format | Source | Verified against |
|---|---|---|
| `csv`, `jsonl` | generic: `item_id` plus `correct` (0/1) or `score` ([0, 1]) | this package |
| `lmeval` | lm-evaluation-harness `--log_samples` output `samples_<task>_<date>.jsonl` | lm-eval 0.4.13 source |
| `inspect` | Inspect AI `.eval` (zip) or `.json` logs; epochs averaged per sample | inspect-ai 0.3.292 source |
| `swebench` | `results/results.json` with a `resolved` list, plus the official instance ids | paper's Audit A loader |

The two runs must cover the same items; otherwise `compare` stops and reports how many items
differ. Scores that are not 0/1 (for example averaged epochs) are compared with the exact
sign-flip test and, with SciPy, the paired t-test.
