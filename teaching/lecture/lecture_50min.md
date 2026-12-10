---
marp: true
paginate: true
title: "What benchmark accuracies can and cannot tell us: the six-item rule"
footer: "Six-item rule teaching kit · CC BY 4.0 · cite: \\citep{sixitem}"
---
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# What benchmark accuracies can and cannot tell us
## Paired tests, the six-item rule, and how to report comparisons

<!-- Speaker notes (5 min block 1 of 10): Ask the room: "72% vs 70% on 500 items, is it a real difference?" Collect a show of hands for yes/no/depends. -->

---

# Learning goals

1. Explain why two accuracies on the same items do not identify the paired test
2. Compute the exact McNemar p-value range from reported numbers
3. Apply the six-item floor, and its multiplicity and avg@R versions
4. Say what to report so readers can run the test

<!-- Notes: Point out that the tools are free; students will use the calculator in the exercises. -->

---

# Paired data

Same N items, two systems → each item is one of four cells.

| | B correct | B wrong |
|---|---|---|
| **A correct** | n11 | n10 |
| **A wrong** | n01 | n00 |

<!-- Notes: Contrast with two independent samples. Pairing removes item difficulty from the comparison. -->

---

# McNemar's test

Only discordant items matter: d = n10 + n01.
Under H0 each discordant item is a fair coin: n01 ~ Bin(d, 1/2).

Exact two-sided p: p_E(k, m) = 2 P(Bin(k + 2m, 1/2) ≤ m), with k = n10 − n01 and m = n01.

<!-- Notes: Derive on the board for d = 6 all wins for A: p = 2 * (1/2)^6 = 1/32. -->

---

# What the paper reports

"72.0 % vs 70.0 % on SWE-bench Verified (N = 500)"

- a = 360, b = 350 → **k = 10**
- m = n01 is **not reported**: anything from 0 to 140 fits

<!-- Notes: Ask students to write two different tables with these margins. -->

---

# Same margins, different conclusions

| m | 0 | 5 | 6 | 20 | 140 |
|---|---:|---:|---:|---:|---:|
| exact p | 0.0020 | 0.041 | 0.052 | 0.203 | 0.597 |

Significant **iff m ≤ 5** (m_crit), i.e. item correlation ≥ 0.904.

<!-- Notes: Values from sixitem.p_exact(10, m) (0.0020 at m = 0; 0.597 at m = 140). Live demo: notebook 01 or the explainer page. -->

---

# Monotonicity

Holding k fixed, every extra reverse win can only weaken the evidence (Lemma 1).
So the range is [p_E(k, 0), p_E(k, m_max)] and p_E(k, 0) = 2^(1−k).

<!-- Notes: Coupling argument: add one win for each system = two fair coin flips. -->

---

# The six-item rule

2^(1−k) ≤ 0.05 needs **k ≥ 6**.

- independent of N
- independent of the correlation between models
- mid-p: 5, continuity-corrected: 6, at α = 0.01: 8

<!-- Notes: Ask: what does +2 pp mean on AIME (N = 30)? 0.6 items: impossible. -->

---

# Three verdicts

- **Impossible**: no compatible table is significant
- **Undetermined**: depends on the unreported overlap
- **Guaranteed**: every compatible table is significant

<!-- Notes: Exercise 1 (5 min): classify three claims with the calculator. -->

---

# Printed percentages can be impossible

48.9 % of 500 = 244.5 items → not a single-run score on 500 items.

<!-- Notes: Discuss causes: subsets, repeated runs, copied numbers. The check does not say which. -->

---

# Multiple comparisons

Bonferroni over J comparisons: k ≥ ⌈log2(2J/α)⌉ → 9 for J = 10, 12 for J = 100.

<!-- Notes: Holm's first step equals Bonferroni; later steps need earlier rejections. -->

---

# Repeated runs (avg@R)

- Average runs per item, then test over items
- Floors shrink as 1/R
- The gain guaranteed detectable does **not** depend on R

<!-- Notes: Notebook 02: students run the simulation; power plateaus for N = 30. -->

---

# Designing a benchmark

Items for 80 % power, +5 pp over 70 %:

| item correlation | 0 | 0.47 | 0.75 |
|---|---:|---:|---:|
| N | 1,291 | 700 | 344 |

<!-- Notes: From sixitem design / n_for_power. Ask: how many current benchmarks have that many items? -->

---

# Leaderboards

On SWE-bench Verified, 15 of 31 adjacent rank pairs differ by fewer than six instances.

<!-- Notes: Notebook 03 uses the Audit A dataset; students reproduce the verdict counts. -->

---

# What to report

1. N, the counts, and **one overlap count**
2. No single-run claims below 6/N
3. With repeated runs: N, R, paired item SD; test over items
4. Add items, not runs

<!-- Notes: Wrap-up (5 min). Hand out the cheat sheet. Assign the problem set. -->
