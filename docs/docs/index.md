<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# sixitem

## Is your benchmark large enough to detect the improvement you are claiming?

**The six-item rule:** at two-sided α = 0.05, a single-run accuracy gain of fewer than six net
items (k = a − b < 6) cannot be significant under an exact McNemar test, on any benchmark and
for any item correlation. On AIME (30 items) that is 20 percentage points; on SWE-bench Verified
(500 items), 1.2 points.

`sixitem` answers three questions, and keeps them apart:

| Question | Where |
|---|---|
| **Before experiments:** how many items does the gain I care about need? | [Designing a benchmark](design.md), [atlas](atlas.md) |
| **After experiments:** what does a reported comparison establish, and what remains unknown? | [Calculator](calculator/index.html), `sixitem check` |
| **When writing:** what should a paper report so readers can check significance? | [Reporting standard](reporting.md) |

For a reported comparison it returns one of three verdicts:

| Verdict | Meaning |
|---|---|
| **Impossible** | No paired table compatible with the reported numbers is significant. |
| **Undetermined** | Significance depends on an unreported overlap count; not the same as "wrong". |
| **Guaranteed** | Every compatible paired table is significant. |

```bash
pip install sixitem
sixitem 500 72.0 70.0
```

```text
Undetermined  (exact McNemar, alpha = 0.05)
  N = 500, A = 72.0%, B = 70.0%, k = 10 net items (+2.00 pp)
  p in [0.0020, 0.597]
  Significant iff A loses at most m_crit = 5 items to B, i.e. item correlation phi >= 0.904 (max 0.953)
  Paired SE in [0.63, 3.41] pp
Cite: sixitem cite
```

The floors establish what is *possible*, not significance or adequate power; the design page
separates the three.

!!! note "Cite"
    If `sixitem` helps your evaluation, please cite the paper (key `sixitem`); `sixitem cite`
    prints the BibTeX entry. See [How to cite](cite.md).
