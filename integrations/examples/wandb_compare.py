# SPDX-License-Identifier: MIT
"""Log the paired comparison of two runs to Weights & Biases.

API checked against wandb 0.31.2 source (wandb.init, Run.log, Run.summary, wandb.Table(columns,
data), Run.finish). Usage:
    pip install sixitem wandb
    python wandb_compare.py runA.csv runB.csv --format csv --project my-evals [--offline]
"""

from __future__ import annotations

import argparse

import wandb

import sixitem
from sixitem.adapters import join, load


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_a")
    ap.add_argument("run_b")
    ap.add_argument("--format", default="csv")
    ap.add_argument("--project", default="sixitem-compare")
    ap.add_argument("--offline", action="store_true", help="log locally (WANDB mode offline)")
    args = ap.parse_args()

    ids, x, y = join(load(args.run_a, args.format), load(args.run_b, args.format))
    table = sixitem.exact_mcnemar(x, y)
    hi, lo = (table.a, table.b) if table.a >= table.b else (table.b, table.a)
    marginal = sixitem.check_counts(table.N, hi, lo)

    run = wandb.init(project=args.project, mode="offline" if args.offline else None,
                     config={"run_a": args.run_a, "run_b": args.run_b, "N": table.N})
    run.summary["sixitem/p_exact"] = table.p_exact
    run.summary["sixitem/n10"] = table.n10
    run.summary["sixitem/n01"] = table.n01
    run.summary["sixitem/marginal_verdict"] = marginal.verdict
    run.summary["sixitem/marginal_p_upper"] = marginal.p_upper
    run.log({"sixitem/paired_table": wandb.Table(
        columns=["n11", "n10", "n01", "n00", "p_exact", "marginal_verdict"],
        data=[[table.n11, table.n10, table.n01, table.n00, table.p_exact, marginal.verdict]],
    )})
    run.finish()
    print(f"logged: n10 = {table.n10}, n01 = {table.n01}, exact p = {table.p_exact:.4g}")


if __name__ == "__main__":
    main()
