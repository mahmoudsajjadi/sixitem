# SPDX-License-Identifier: MIT
"""Generate the teaching notebooks and the problem-set solutions (all answers computed here).

Writes teaching/notebooks/*.ipynb (no stored outputs), teaching/problem_set.md and
teaching/solutions.md, and teaching/answers.json (used by tools/check_teaching.py).
Notebooks need only `pip install sixitem` (standard library otherwise).
Run from sixitem-release/: python tools/make_teaching.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

import sixitem as s  # noqa: E402
from sixitem.design import n_for_power  # noqa: E402

T = ROOT / "teaching"
LIC = "Text CC BY 4.0, code MIT. Part of the six-item rule teaching kit."


def nb(cells):
    import nbformat

    book = nbformat.v4.new_notebook()
    book.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    book.cells = [nbformat.v4.new_markdown_cell(c[1]) if c[0] == "md" else nbformat.v4.new_code_cell(c[1]) for c in cells]
    return book


def notebooks() -> None:
    import nbformat

    out = T / "notebooks"
    out.mkdir(parents=True, exist_ok=True)
    install = ("code", "# In Colab or Kaggle, install first:\n# %pip install sixitem\nimport sixitem\nprint(sixitem.__version__)")
    nb1 = [
        ("md", "# Why marginals are not enough\n\nTwo models answer the same N items. The paper reports only their accuracies. "
               "This notebook walks through every paired table compatible with those two numbers.\n\n" + LIC),
        install,
        ("code", "N, a, b = 500, 360, 350          # 72.0% vs 70.0% on SWE-bench Verified\nk = a - b\nm_max = min(b, N - a)\nprint(f'net items k = {k}; the hidden reverse wins m can be anything from 0 to {m_max}')"),
        ("md", "Each value of m gives a valid 2x2 table with the same margins: n10 = k + m, n01 = m, n11 = b - m, n00 = N - a - m."),
        ("code", "print(' m   n11  n10  n01  n00   exact p    phi')\nfor m in [0, 2, 5, 6, 10, 20, 50, 100, 140]:\n    p = sixitem.p_exact(k, m)\n    phi = sixitem.phi_of_m(N, a, b, m)\n    print(f'{m:3d} {b - m:5d} {k + m:4d} {m:4d} {N - a - m:4d}   {p:8.4f}  {phi:6.3f}')"),
        ("md", "**Exercise.** Change `m` until the p-value crosses 0.05. Compare with the library's `m_crit`."),
        ("code", "r = sixitem.check_counts(N, a, b)\nprint(sixitem.to_text(r))"),
        ("md", "**Optional interactive version** (needs `ipywidgets`; skipped otherwise)."),
        ("code", "try:\n    import ipywidgets as w\n    w.interact(lambda m: print(f'p = {sixitem.p_exact(k, m):.4f}, phi = {sixitem.phi_of_m(N, a, b, m):.3f}'), m=(0, m_max))\nexcept ImportError:\n    print('ipywidgets not installed; use the loop above or the web explainer')"),
        ("md", "**Take-away.** The margins fix k but not m. Report one overlap count (n01 or n11) and the paired test is identified."),
    ]
    nb2 = [
        ("md", "# avg@R: add items, not runs\n\nA small simulation with the standard library only. Each item has its own difficulty; "
               "model A is slightly better. We average R runs per item and test over items.\n\n" + LIC),
        install,
        ("code", "import math, random, statistics\n\ndef simulate(N, R, gap=0.05, seed=1):\n    rng = random.Random(seed)\n    X, Y = [], []\n    for _ in range(N):\n        p = rng.uniform(0.2, 0.8)              # item difficulty\n        X.append(sum(rng.random() < min(1, p + gap) for _ in range(R)) / R)\n        Y.append(sum(rng.random() < p for _ in range(R)) / R)\n    return X, Y\n\ndef paired_t_rejects(X, Y, alpha=0.05):\n    d = [x - y for x, y in zip(X, Y)]\n    n = len(d)\n    sd = statistics.stdev(d)\n    if sd == 0:\n        return False\n    t = math.sqrt(n) * statistics.mean(d) / sd\n    return abs(t) >= sixitem.t_crit(n, alpha)"),
        ("code", "def power(N, R, trials=300):\n    return sum(paired_t_rejects(*simulate(N, R, seed=s)) for s in range(trials)) / trials\n\nfor N in (30, 198):\n    print(N, [round(power(N, R), 2) for R in (1, 4, 16)])"),
        ("md", "**Exercise.** Where does power stop growing as R increases for N = 30? Compare with `sixitem.guarantee_threshold(30, 0.5)`, "
               "the gain guaranteed detectable for any R."),
        ("code", "print('floor 6/(NR):', [round(sixitem.signflip_floor(30, R).delta_pp, 2) for R in (1, 4, 16, 64)])\nprint('guarantee (any R):', round(sixitem.guarantee_threshold(30, 0.5), 2), 'pp')"),
        ("md", "**Take-away.** More runs shrink the floor as 1/R; the guaranteed-detectable gain does not move. Power comes from items."),
    ]
    nb3 = [
        ("md", "# Audit a leaderboard\n\nUses the Audit A dataset (`datasets/sixitem-audit-a`): every pair of SWE-bench Verified "
               "submissions with the true paired table and what the marginals alone imply.\n\n" + LIC),
        install,
        ("code", "import csv, os, urllib.request\npath = '../../datasets/sixitem-audit-a/data/pairs_swe-bench-verified.csv'\nif not os.path.exists(path):  # e.g. in Colab: download from the repository\n    url = 'https://github.com/mahmoudsajjadi/sixitem/raw/main/datasets/sixitem-audit-a/data/pairs_swe-bench-verified.csv'\n    urllib.request.urlretrieve(url, 'pairs.csv')\n    path = 'pairs.csv'\nrows = list(csv.DictReader(open(path, encoding='utf-8')))\nprint(len(rows), 'pairs')"),
        ("code", "from collections import Counter\nprint(Counter(r['verdict'] for r in rows))\nsig = lambda r: float(r['p_true_exact']) <= 0.05\nfor v in ('Impossible', 'Undetermined', 'Guaranteed'):\n    sub = [r for r in rows if r['verdict'] == v]\n    print(v, len(sub), 'truly significant:', sum(sig(r) for r in sub))"),
        ("md", "**Check.** Impossible pairs are never significant and Guaranteed pairs always are: the bounds are sharp and always contain the truth."),
        ("code", "und = [r for r in rows if r['verdict'] == 'Undetermined']\nhit = sum((float(r['phi_true']) >= float(r['phi_star'])) == sig(r) for r in und)\nprint(f'phi >= phi* decides significance in {hit} of {len(und)} Undetermined pairs')"),
        ("md", "**Exercise.** Sort the submissions by accuracy and count adjacent pairs with fewer than six net resolved instances "
               "(the paper reports 15 of 31). Hint: `sixitem.audit_leaderboard`."),
    ]
    for name, cells in (("01_marginals_not_enough", nb1), ("02_avgR_items_not_runs", nb2), ("03_audit_a_leaderboard", nb3)):
        nbformat.write(nb(cells), out / f"{name}.ipynb")


def exercises():
    """(question, answer function) pairs; answers are computed, never typed."""
    w = s.check_counts(500, 360, 350)
    ex = [
        ("A model scores 17/30 and the baseline 15/30 on AIME 2024. What is the smallest exact McNemar p-value any compatible table can give?",
         lambda: f"k = 2, so p_E(2, 0) = 2^(1-2) = {s.p_exact(2, 0):.3f}; the claim is {s.check_counts(30, 17, 15).verdict}."),
        ("What is the minimum number of net items for a possible exact McNemar rejection at two-sided alpha = 0.01?",
         lambda: f"{s.floors(0.01).exact} net items (ceil(log2(2/0.01)))."),
        ("For 360 vs 350 of 500 items, give m_max, m_crit and phi*.",
         lambda: f"m_max = {w.m_max}, m_crit = {w.m_crit}, phi* = {w.phi_star:.3f} (feasible maximum {w.phi_max:.3f})."),
        ("A table reports 48.9% on SWE-bench Verified (500 items). Is that a single-run score?",
         lambda: f"No: 48.9% of 500 = {0.489 * 500:g} items, not an integer; verdict {s.from_percentages(500, '48.9', '0.0').verdict}."),
        ("How many items must a benchmark have before a single-run gain of 2 percentage points can possibly be significant (alpha = 0.05)?",
         lambda: f"N >= {s.n_min(0.02)} (6 / 0.02)."),
        ("Under a Bonferroni correction over J = 100 comparisons, what is the net-item floor?",
         lambda: f"{s.bonferroni_floor(100)} net items."),
        ("With 30 items, what gain (pp) is guaranteed detectable by the item-level paired t-test for any number of runs when mean accuracy is 0.5?",
         lambda: f"{s.guarantee_threshold(30, 0.5):.2f} pp, independent of R."),
        ("How many items give 80% power for +5 pp over a 70% baseline if item correlation is 0.47?",
         lambda: f"N = {n_for_power(5.0, 0.70, 0.47)}."),
    ]
    return ex


def problem_set() -> None:
    ex = exercises()
    q = ["<!-- SPDX-License-Identifier: CC-BY-4.0 -->", "# Problem set: the six-item rule", "",
         "Use `pip install sixitem`, the web calculator, or pen and paper. Two-sided alpha = 0.05 unless stated.", ""]
    a = ["<!-- SPDX-License-Identifier: CC-BY-4.0 -->", "# Solutions (generated by tools/make_teaching.py)", ""]
    answers = {}
    for i, (question, fn) in enumerate(ex, 1):
        q += [f"{i}. {question}", ""]
        ans = fn()
        a += [f"{i}. {ans}", ""]
        answers[str(i)] = ans
    (T / "problem_set.md").write_text("\n".join(q), encoding="utf-8", newline="\n")
    (T / "solutions.md").write_text("\n".join(a), encoding="utf-8", newline="\n")
    (T / "answers.json").write_text(json.dumps(answers, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    T.mkdir(exist_ok=True)
    notebooks()
    problem_set()
    print("wrote teaching/notebooks (3), problem_set.md, solutions.md, answers.json")
