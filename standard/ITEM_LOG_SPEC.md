<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Item-level evaluation log: specification, version 1 (proposal)

A minimal, tool-independent format for releasing per-item evaluation results, so that any
reader can run the exact paired test between two systems instead of guessing it from
aggregate accuracies.

## Why per-item results

- Two aggregate accuracies on the same N items do not identify the paired 2×2 table. One
  overlap count (n01 or n11) does, and with it the exact McNemar test (paper, Section 1 and
  Corollary 2). An item log gives every overlap count for every pair of systems.
- With repeated runs (avg@R), the inferential units are the N items, not the N·R item-run pairs;
  item-level tests need per-item averages, which aggregate scores cannot provide (paper,
  assumption A4 and Theorem 2).
- Clustered items (e.g. several issues from one repository) need a cluster label for cluster-level
  sensitivity checks (paper, Audit A).

## Records

JSON Lines (UTF-8, one JSON object per line). One record per system, run, item and repetition.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `benchmark_id` | string | yes | stable identifier, e.g. `swe-bench-verified` |
| `benchmark_version` | string | yes | dataset revision, commit or release tag |
| `item_id` | string or integer | yes | item identifier as published by the benchmark |
| `run_id` | string | yes | evaluation run (configuration and date) |
| `system_id` | string | yes | model or system |
| `score` | number in [0, 1] | yes | 0/1 correctness or a bounded score (pass@κ estimate, F1, rubric) |
| `run_index` | integer ≥ 0 | yes | repetition r within the run; 0 for single-run evaluations |
| `seed` | integer | no | sampling seed |
| `temperature` | number | no | decoding temperature |
| `timestamp` | ISO 8601 string | no | completion time |
| `cluster_id` | string or integer | no | group of dependent items |

Extensions use field names starting with `x_`. Any other field is an error. The tuple
(`system_id`, `run_id`, `item_id`, `run_index`) must be unique.

Machine-readable schema: `item_log.schema.json` (JSON Schema 2020-12).

## Example

```json
{"benchmark_id": "swe-bench-verified", "benchmark_version": "c104f840cc", "item_id": "django__django-11099", "run_id": "2026-11-01-default", "system_id": "model-a", "score": 1, "run_index": 0}
{"benchmark_id": "swe-bench-verified", "benchmark_version": "c104f840cc", "item_id": "django__django-11099", "run_id": "2026-11-01-default", "system_id": "model-b", "score": 0, "run_index": 0, "cluster_id": "django"}
```

More: `examples/valid.jsonl`, `examples/invalid.jsonl`.

## Tools

```bash
sixitem validate-log results.jsonl                     # conformance check
sixitem to-itemlog samples_gsm8k.jsonl --format lmeval --metric exact_match --filter strict-match \
    --benchmark-id gsm8k --benchmark-version main-test --system-id model-a --run-id r1 --out a.jsonl
sixitem compare log.jsonl log.jsonl --format itemlog --system-a model-a --system-b model-b
```

Converters exist for the verified adapters: generic CSV/JSONL, SWE-bench `results.json`,
lm-evaluation-harness `--log_samples` output (verified against 0.4.13) and Inspect AI logs
(verified against 0.3.292; epochs are averaged and marked `x_aggregated`).

## Status

Version 1 is a proposal for discussion (`RFC_DRAFT.md`). Changes will be versioned; readers
must ignore unknown `x_` fields.
