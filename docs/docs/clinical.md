<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Comparing diagnostic tests from published sensitivity and specificity

!!! warning "Experimental; not yet validated for clinical use"
    This module applies the paired-binary bounds to each stratum. It does **not** yet handle
    patient-level clustering (several lesions, images or readings per patient), repeated
    measurements, verification bias, prevalence-dependent quantities (predictive values),
    reader variability, or clinically meaningful (non-inferiority) margins. Use it as a quick check
    of what published marginals can support, and involve a clinical biostatistician before
    drawing conclusions. A clinical edition will be developed with clinical collaborators.

When two diagnostic tests are applied to the same subjects, sensitivity and specificity are paired
comparisons: among the n_pos diseased subjects (sensitivity) and among the n_neg healthy subjects
(specificity). A report that gives only the two sensitivities and the two specificities leaves both
paired 2×2 tables unidentified, exactly as for benchmark accuracies, so the six-item bounds apply
to each stratum separately.

```python
from sixitem import check_diagnostic

# synthetic example: 120 diseased, 380 healthy subjects; counts of correct classifications
c = check_diagnostic(n_pos=120, sens_a=110, sens_b=104, n_neg=380, spec_a=342, spec_b=338)
c.sensitivity.verdict, c.specificity.verdict    # ('Undetermined', 'Impossible')
c.sensitivity_holm, c.specificity_holm          # ('Impossible', 'Impossible')
c.both_better                                   # 'Impossible'
```

Scores may also be printed percentages (`"91.3"`), read exactly as on the benchmark side.

## Three questions, three verdicts

| Question | Field | Rule |
|---|---|---|
| Is A more sensitive (or specific) than B? | `sensitivity.verdict`, `specificity.verdict` | exact McNemar per stratum at α |
| Is A better on at least one, with familywise control? | `sensitivity_holm`, `specificity_holm` | Holm over J = 2, valid over every compatible pair of tables |
| Is A better on both? | `both_better` | intersection-union: both strata significant at α, no adjustment |

In the example, the 6-subject sensitivity gain is Undetermined on its own (p ∈ [0.031, …]) but
cannot pass Holm's first step at α/2 = 0.025, and the 4-subject specificity gain is below the
floor, so under Holm neither can be claimed. The Holm verdicts are checked in the test suite by
enumerating every compatible pair of tables.

## Relation to other work

Alve et al. (medRxiv, September 2026; DOI 10.64898/2026.09.01.26361874) study the same marginal
problem for clinical AI comparisons with a three-zone decision map and Tango-score and Berger-Boos
outer bounds. This module is complementary: exact conditional McNemar bounds, the six-item floor,
tipping-point correlations, and the per-stratum and joint verdicts above.

All examples on this page are synthetic.
