<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- DRAFT for a GitHub discussion. Not posted. -->

# RFC: a minimal item-level log format for benchmark results

**Status:** draft for discussion · **Authors:** Sajjadi Mohammadabadi, Seyed Mahmoud (authors of the six-item rule
paper and the `sixitem` package; we have an interest in this proposal)

## Problem

Most benchmark results are published as aggregate accuracies. For two systems on the same N
items, those aggregates leave the paired table unidentified: 72.0 % vs 70.0 % on 500 items is
consistent with exact McNemar p-values from 0.0020 to 0.597. With repeated runs, aggregate
scores also hide the per-item averages that item-level tests need. Harnesses already write
per-item results, but in different, tool-specific formats.

## Proposal

Seven required fields per record (`benchmark_id`, `benchmark_version`, `item_id`, `run_id`,
`system_id`, `score` in [0, 1], `run_index`) and four optional ones (`seed`, `temperature`,
`timestamp`, `cluster_id`), as JSON Lines, with `x_`-prefixed extensions. Full text:
`ITEM_LOG_SPEC.md`; schema: `item_log.schema.json`; validator: `sixitem validate-log`.

## Non-goals

No prompts, completions or model outputs; no aggregation rules; no new storage service.
Harnesses keep their native logs and add an export.

## Open questions

1. Is `run_index` enough for avg@R, or should samples within an item also carry a sample id?
2. Should item identifiers be namespaced (e.g. `dataset:split:id`)?
3. How should partial credit be recorded when the metric is not in [0, 1]?
4. Where should a shared registry of `benchmark_id` values live?

Feedback welcome in this discussion; we will version the format and keep converters for the
harnesses that adopt it.
