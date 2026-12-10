# SPDX-License-Identifier: MIT
"""Log the paired comparison of two runs to MLflow.

API checked against mlflow(-skinny) 3.18.0 source (mlflow.start_run, log_metrics, set_tag,
log_dict, log_table). Usage:
    pip install sixitem mlflow
    python mlflow_compare.py runA.csv runB.csv --format csv [--tracking-uri sqlite:///mlflow.db]
(MLflow 3.18 refuses the plain ./mlruns file store unless MLFLOW_ALLOW_FILE_STORE=true.)
"""

from __future__ import annotations

import argparse

import mlflow

import sixitem
from sixitem.adapters import join, load


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_a")
    ap.add_argument("run_b")
    ap.add_argument("--format", default="csv")
    ap.add_argument("--tracking-uri")
    args = ap.parse_args()
    if args.tracking_uri:
        mlflow.set_tracking_uri(args.tracking_uri)

    ids, x, y = join(load(args.run_a, args.format), load(args.run_b, args.format))
    table = sixitem.exact_mcnemar(x, y)
    hi, lo = (table.a, table.b) if table.a >= table.b else (table.b, table.a)
    marginal = sixitem.check_counts(table.N, hi, lo)

    with mlflow.start_run(run_name="sixitem-compare"):
        mlflow.log_metrics({"sixitem_p_exact": table.p_exact, "sixitem_n10": table.n10, "sixitem_n01": table.n01,
                            "sixitem_marginal_p_upper": marginal.p_upper})
        mlflow.set_tag("sixitem_marginal_verdict", marginal.verdict)
        mlflow.log_dict({"paired": table.to_dict(), "marginal_only": marginal.to_dict()}, "sixitem/compare.json")
        mlflow.log_table({"n11": [table.n11], "n10": [table.n10], "n01": [table.n01], "n00": [table.n00],
                          "p_exact": [table.p_exact]}, "sixitem/paired_table.json")
    print(f"logged: n10 = {table.n10}, n01 = {table.n01}, exact p = {table.p_exact:.4g}")


if __name__ == "__main__":
    main()
