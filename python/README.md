# sixitem

Check what a reported benchmark comparison can and cannot say about paired
significance. Given two accuracies on the same N items, `sixitem` returns one of
three verdicts (Impossible, Undetermined, Guaranteed) with the sharp exact McNemar
p-value range, the allowable reverse wins `m_crit` and the tipping-point item
correlation `phi*`.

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

The rule in one line: at two-sided alpha = 0.05, a single-run gain of fewer than
six net items cannot be significant under an exact McNemar test, on any benchmark
and for any item correlation.

- Zero required dependencies (standard library only). `pip install sixitem[full]`
  adds SciPy for the Suissa-Shuster test and cross-checks.
- Documentation: https://mahmoudsajjadi.github.io/sixitem
- Web calculator: https://mahmoudsajjadi.github.io/sixitem/calculator/
- Paper and citation: `sixitem cite` prints the BibTeX entry (key `sixitem`).

License: MIT.
