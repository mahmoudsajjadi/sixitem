# SPDX-License-Identifier: MIT
"""Command-line interface: ``sixitem check 500 72.0 70.0`` and friends.

Exit codes: 0 success; 1 when ``--fail-on`` condition holds; 2 usage error.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, TextIO, Union

from . import _citation
from ._parse import AmbiguousScores, as_count, score_mode
from ._version import __version__
from .avgr import check_avg, guarantee_threshold, passk_lattice_floor, signflip_floor, t_grid_floor
from .benchmarks import get_benchmark
from .core import Result, check_counts, floors
from .leaderboard import audit_leaderboard
from .multiplicity import bonferroni_floor
from .pooling import fisher_range, pooled_bounds
from .report import fmt_p, to_badge_svg, to_json, to_latex_sentence, to_markdown, to_text
from .rounding import RoundedResult, from_percentages

SUBCOMMANDS = (
    "check",
    "floors",
    "avg",
    "pool",
    "leaderboard",
    "compare",
    "badge",
    "table",
    "cite",
    "design",
    "validate-log",
    "to-itemlog",
    "lint",
)
COLORS = {
    "Impossible": "31",
    "Undetermined": "33",
    "Guaranteed": "32",
    "Infeasible": "90",
    "Rounding-sensitive": "33",
}


class UsageError(Exception):
    """Raised for invalid command-line input (exit code 2)."""


def _use_color(args: argparse.Namespace, stream: TextIO) -> bool:
    if getattr(args, "no_color", False) or os.environ.get("NO_COLOR"):
        return False
    return hasattr(stream, "isatty") and stream.isatty()


def _paint(text: str, verdict: str, on: bool) -> str:
    code = COLORS.get(verdict)
    return f"\033[{code};1m{text}\033[0m" if on and code else text


# ---------------------------------------------------------------------------
# Parsers
# ---------------------------------------------------------------------------


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--alpha", type=float, default=0.05, help="two-sided level (default 0.05)")
    p.add_argument("--test", default="exact", choices=["exact", "midp", "asymptotic", "asymptotic-cc"])
    p.add_argument("--quiet", action="store_true", help="print only the verdict")
    p.add_argument("--no-color", action="store_true", help="disable colour")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="sixitem",
        description="Check what reported benchmark accuracies can and cannot say about paired significance.",
        epilog="Run 'sixitem <command> -h' for details. Cite: sixitem cite",
    )
    ap.add_argument("--version", action="version", version=f"sixitem {__version__}")
    sub = ap.add_subparsers(dest="command")

    c = sub.add_parser("check", help="classify 'A outperforms B' (default command)")
    c.add_argument("values", nargs="+", help="N SCORE_A SCORE_B, or SCORE_A SCORE_B with --bench")
    c.add_argument("--bench", help="benchmark id for N (see the registry)")
    c.add_argument("--counts", action="store_true", help="scores are item counts")
    c.add_argument("--percent", action="store_true", help="scores are percentages")
    c.add_argument("--decimals", type=int, help="printed decimals (default: inferred)")
    fmt = c.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true", help="JSON output")
    fmt.add_argument("--latex", action="store_true", help="LaTeX sentence plus BibTeX")
    fmt.add_argument("--markdown", action="store_true", help="Markdown output")
    c.add_argument(
        "--fail-on", choices=["impossible", "not-guaranteed"], help="exit 1 when the condition holds"
    )
    c.add_argument(
        "--prior", help="empirical correlation prior: swe-bench-verified, swe-bench-lite, arc-challenge"
    )
    _add_common(c)

    f = sub.add_parser("floors", help="impossibility floors (Theorem 1)")
    f.add_argument("--J", type=int, help="also show the Bonferroni floor for J comparisons")
    f.add_argument("--json", action="store_true")
    _add_common(f)

    a = sub.add_parser("avg", help="avg@R floors and the R-invariant guarantee (Theorem 2)")
    a.add_argument("--N", type=int, required=True)
    a.add_argument("--R", type=int, default=1)
    a.add_argument("--delta", type=float, help="reported gain in percentage points")
    a.add_argument("--pbar", type=float, default=0.5, help="pooled mean accuracy (proportion)")
    a.add_argument("--kappa", type=int, help="also show the pass@kappa lattice floor")
    a.add_argument("--json", action="store_true")
    _add_common(a)

    p = sub.add_parser("pool", help="pooled McNemar and Fisher ranges across benchmarks (Proposition 4)")
    p.add_argument("--file", required=True, help="CSV with columns N,a,b (optional: name)")
    p.add_argument("--json", action="store_true")
    _add_common(p)

    lb = sub.add_parser("leaderboard", help="adjacent-rank audit of a scores CSV (columns model,score)")
    lb.add_argument("file")
    lb.add_argument("--N", type=int)
    lb.add_argument("--bench")
    lb.add_argument("--J", help="Bonferroni over J comparisons, or 'auto'")
    lb.add_argument("--counts", action="store_true")
    lb.add_argument("--percent", action="store_true")
    lb.add_argument("--format", choices=["md", "html", "json", "text"], default="md")
    lb.add_argument("--out", help="write the report to this file")
    lb.add_argument("--fail-on", choices=["impossible"], help="exit 1 if any adjacent gap is Impossible")
    _add_common(lb)

    cp = sub.add_parser("compare", help="true paired result from two per-item logs")
    cp.add_argument("run_a")
    cp.add_argument("run_b")
    cp.add_argument(
        "--format",
        dest="log_format",
        default="csv",
        choices=["csv", "jsonl", "swebench", "lmeval", "inspect", "itemlog"],
    )
    cp.add_argument("--ids", help="official instance ids (swebench)")
    cp.add_argument("--metric", help="metric key (lmeval)")
    cp.add_argument("--filter", dest="filter_name", help="filter name (lmeval)")
    cp.add_argument("--scorer", help="scorer name (inspect)")
    cp.add_argument("--system-a", help="system_id in run_a (itemlog)")
    cp.add_argument("--system-b", help="system_id in run_b (itemlog)")
    cp.add_argument("--json", action="store_true")
    _add_common(cp)

    li = sub.add_parser("lint", help="warn about comparison claims in .md/.tex files (pre-commit hook)")
    li.add_argument("files", nargs="*")
    li.add_argument("--config", default="sixitem.yaml", help="benchmark names and N (default sixitem.yaml)")
    li.add_argument("--strict", action="store_true", help="exit 1 when anything is flagged")

    vl = sub.add_parser("validate-log", help="check a file against the item-level log spec (standard/)")
    vl.add_argument("file")

    ti = sub.add_parser("to-itemlog", help="convert a per-item log to the item-level log format")
    ti.add_argument("file")
    ti.add_argument(
        "--format",
        dest="log_format",
        required=True,
        choices=["csv", "jsonl", "swebench", "lmeval", "inspect"],
    )
    ti.add_argument("--benchmark-id", required=True)
    ti.add_argument("--benchmark-version", required=True)
    ti.add_argument("--system-id", required=True)
    ti.add_argument("--run-id", required=True)
    ti.add_argument("--ids", help="official instance ids (swebench)")
    ti.add_argument("--metric")
    ti.add_argument("--filter", dest="filter_name")
    ti.add_argument("--scorer")
    ti.add_argument("--out", required=True)

    b = sub.add_parser("badge", help="write an SVG verdict badge")
    b.add_argument("values", nargs="+")
    b.add_argument("--bench")
    b.add_argument("--counts", action="store_true")
    b.add_argument("--percent", action="store_true")
    b.add_argument("--out", required=True)
    _add_common(b)

    t = sub.add_parser("table", help="benchmark reference thresholds (paper Table 3)")
    t.add_argument("--N", type=int, nargs="+", default=[30, 60, 164, 198, 500, 1319])
    t.add_argument("--R", type=int, default=16, help="runs for the sign-flip column (default 16)")
    t.add_argument("--J", type=int, default=10, help="comparisons for the Bonferroni column (default 10)")
    t.add_argument("--json", action="store_true")
    _add_common(t)

    dz = sub.add_parser("design", help="items needed for a target gain (floor, guarantee, power)")
    dz.add_argument("--delta", type=float, required=True, help="target gain in percentage points")
    dz.add_argument("--pb", type=float, required=True, help="baseline accuracy (proportion)")
    dz.add_argument("--phi", type=float, default=0.47, help="assumed item correlation (default 0.47)")
    dz.add_argument("--power", type=float, default=0.8)
    dz.add_argument("--json", action="store_true")
    _add_common(dz)

    ct = sub.add_parser("cite", help="print the citation")
    ct.add_argument("--format", choices=["bibtex", "apa", "cff", "software"], default="bibtex")
    return ap


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def _claim_from_values(
    values: Sequence[str],
    bench: Optional[str],
    counts: bool,
    percent: bool,
    alpha: float,
    test: str,
    decimals: Optional[int] = None,
) -> tuple[Union[Result, RoundedResult], Optional[str]]:
    bench_name = None
    if bench:
        try:
            bm = get_benchmark(bench)
        except KeyError as exc:
            raise UsageError(str(exc.args[0])) from None
        if len(values) != 2:
            raise UsageError("with --bench give exactly two scores: SCORE_A SCORE_B")
        N, sa, sb = bm.N, values[0], values[1]
        bench_name = bm.name
    else:
        if len(values) != 3:
            raise UsageError("give N SCORE_A SCORE_B (or --bench NAME SCORE_A SCORE_B)")
        try:
            N = as_count(values[0])
        except ValueError:
            raise UsageError(f"N must be an integer, got {values[0]!r}") from None
        sa, sb = values[1], values[2]
    try:
        mode = score_mode([sa, sb], counts=counts, percent=percent)
    except AmbiguousScores as exc:
        raise UsageError(str(exc)) from None
    except ValueError as exc:
        raise UsageError(str(exc)) from None
    try:
        if mode == "counts":
            return check_counts(N, as_count(sa), as_count(sb), alpha=alpha, test=test), bench_name
        return from_percentages(N, sa, sb, decimals=decimals, alpha=alpha, test=test), bench_name
    except ValueError as exc:
        raise UsageError(str(exc)) from None


def _prior_line(claim: Union[Result, RoundedResult], prior: str, alpha: float) -> str:
    from .priors import prob_significant

    r = claim if isinstance(claim, Result) else claim.result
    if r is None:
        return "Prior: not applied (the printed values allow several count pairs)."
    hi, lo = (r.a, r.b) if r.a >= r.b else (r.b, r.a)
    try:
        ps = prob_significant(r.N, hi, lo, prior=prior, alpha=alpha)
    except KeyError as exc:
        raise UsageError(str(exc.args[0])) from None
    return (
        f"Estimated P(significant) under the {prior} prior: {ps.probability:.2f} "
        f"({ps.n_reference_pairs} reference pairs; predictive, not a test)"
    )


def cmd_check(args: argparse.Namespace, out: TextIO) -> int:
    claim, bench = _claim_from_values(
        args.values, args.bench, args.counts, args.percent, args.alpha, args.test, args.decimals
    )
    prior_line = _prior_line(claim, args.prior, args.alpha) if args.prior else None
    if args.json:
        out.write(to_json(claim) + "\n")
    elif args.latex:
        out.write(to_latex_sentence(claim, bench) + "\n\n" + _citation.bibtex() + "\n")
    elif args.markdown:
        out.write(to_markdown(claim, bench))
    elif args.quiet:
        out.write(claim.verdict + "\n")
    else:
        text = to_text(claim, bench)
        first, _, rest = text.partition("\n")
        out.write(_paint(first, claim.verdict, _use_color(args, out)) + "\n" + rest + "\n")
    if prior_line and not (args.quiet or args.json or args.latex):
        out.write(prior_line + "\n")
    if args.fail_on == "impossible" and claim.verdict in ("Impossible", "Infeasible"):
        return 1
    if args.fail_on == "not-guaranteed" and claim.verdict != "Guaranteed":
        return 1
    return 0


def cmd_floors(args: argparse.Namespace, out: TextIO) -> int:
    f = floors(args.alpha)
    data = f.to_dict()
    if args.J:
        data["bonferroni_J"] = args.J
        data["bonferroni_exact"] = bonferroni_floor(args.J, args.alpha)
    if args.json:
        out.write(json.dumps(data, indent=2) + "\n")
        return 0
    out.write(f"Minimum net items k for a possible rejection at alpha = {args.alpha:g} (Theorem 1)\n")
    out.write(f"  exact McNemar           {f.exact}\n  mid-p                   {f.mid}\n")
    out.write(f"  asymptotic (no CC)      {f.U}\n  continuity-corrected    {f.CC}\n")
    if args.J:
        out.write(f"  exact, Bonferroni J={args.J:<4} {data['bonferroni_exact']}\n")
    return 0


def cmd_avg(args: argparse.Namespace, out: TextIO) -> int:
    try:
        sf = signflip_floor(args.N, args.R, args.alpha)
        tf = t_grid_floor(args.N, args.R, args.alpha)
        g = guarantee_threshold(args.N, args.pbar, args.alpha)
        res: dict[str, Any] = {
            "N": args.N,
            "R": args.R,
            "alpha": args.alpha,
            "pbar": args.pbar,
            "signflip_floor_pp": sf.delta_pp,
            "t_floor_pp": tf.delta_pp,
            "guarantee_pp": g,
        }
        if args.kappa:
            res["passk_floor_pp"] = passk_lattice_floor(args.N, args.R, args.kappa, args.alpha)
        if args.delta is not None:
            chk = check_avg(args.N, args.R, args.delta, args.pbar, args.alpha)
            res["delta_pp"] = args.delta
            res["verdict"] = chk.verdict
    except ValueError as exc:
        raise UsageError(str(exc)) from None
    if args.json:
        out.write(json.dumps(res, indent=2) + "\n")
        return 0
    if "verdict" in res:
        out.write(
            _paint(str(res["verdict"]), "", False)
            + f"  (avg@{args.R}, N = {args.N}, alpha = {args.alpha:g})\n"
        )

    def fmt(v: Optional[float]) -> str:
        return "n/a" if v is None else f"{v:.2f} pp"

    out.write(f"  Exact sign-flip floor  {fmt(sf.delta_pp)}   (shrinks as 1/R)\n")
    out.write(f"  Paired-t grid floor    {fmt(tf.delta_pp)}\n")
    out.write(f"  Guarantee (any R)      {g:.2f} pp at pbar = {args.pbar:g}   (Theorem 2b)\n")
    if args.kappa:
        out.write(f"  pass@{args.kappa} lattice floor  {res['passk_floor_pp']:.4f} pp\n")
    out.write("  Report the paired item SD s_d and test over N items, not N*R runs.\nCite: sixitem cite\n")
    return 0


def _read_csv(path: str) -> List[Dict[str, str]]:
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except OSError as exc:
        raise UsageError(f"cannot read {path}: {exc}") from None


def cmd_pool(args: argparse.Namespace, out: TextIO) -> int:
    rows = _read_csv(args.file)
    try:
        tabs = [(int(r["N"]), int(r["a"]), int(r["b"])) for r in rows]
        pb = pooled_bounds(tabs, args.alpha, args.test)
        fr = fisher_range(tabs)
    except (KeyError, ValueError) as exc:
        raise UsageError(f"{args.file}: need integer columns N,a,b ({exc})") from None
    if args.json:
        out.write(json.dumps({"pooled": pb.to_dict(), "fisher": fr.to_dict()}, indent=2) + "\n")
        return 0
    out.write(
        _paint(pb.verdict, pb.verdict, _use_color(args, out)) + f"  (stratified pooled McNemar, J = {pb.J})\n"
    )
    out.write(f"  K = {pb.K} net items, pooled reverse wins in [{pb.L}, {pb.U}]\n")
    out.write(f"  p in [{fmt_p(pb.p_lower)}, {fmt_p(pb.p_upper)}]\n")
    out.write(
        f"  Fisher T_F in [{fr.T_min:.2f}, {fr.T_max:.2f}], chi2_{2 * fr.J} p in [{fmt_p(fr.p_lower)}, {fmt_p(fr.p_upper)}] (conservative)\n"
    )
    out.write("Cite: sixitem cite\n")
    return 0


def cmd_leaderboard(args: argparse.Namespace, out: TextIO) -> int:
    rows = _read_csv(args.file)
    if args.bench:
        N = get_benchmark(args.bench).N
    elif args.N:
        N = args.N
    else:
        raise UsageError("give --N or --bench")
    try:
        pairs = [(r["model"], r["score"].strip()) for r in rows]
        J = args.J if args.J in (None, "auto") else int(args.J)
        audit = audit_leaderboard(pairs, N, args.alpha, J, args.counts, args.percent, args.test)
    except AmbiguousScores as exc:
        raise UsageError(str(exc)) from None
    except (KeyError, ValueError) as exc:
        raise UsageError(f"{args.file}: {exc}") from None
    if args.format == "md":
        text = audit.to_markdown()
    elif args.format == "html":
        text = audit.to_html()
    elif args.format == "json":
        text = json.dumps(audit.to_dict(), indent=2)
    else:
        text = audit.summary
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + ("\n" if not text.endswith("\n") else ""))
        out.write(audit.summary + "\n")
    else:
        out.write(text + ("\n" if not text.endswith("\n") else ""))
    if args.fail_on == "impossible" and audit.counts.get("Impossible", 0):
        return 1
    return 0


def cmd_lint(args: argparse.Namespace, out: TextIO) -> int:
    from .lint import lint_text, load_config

    try:
        benchmarks = load_config(args.config)
    except OSError:
        out.write(f"sixitem lint: no {args.config}; nothing to check\n")
        return 0
    findings = []
    for path in args.files:
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        findings += lint_text(text, benchmarks, path)
    for f in findings:
        out.write(f"warning: {f}\n")
    return 1 if (args.strict and findings) else 0


def cmd_validate_log(args: argparse.Namespace, out: TextIO) -> int:
    from .itemlog import validate_lines

    try:
        with open(args.file, encoding="utf-8") as f:
            rep = validate_lines(f)
    except OSError as exc:
        raise UsageError(str(exc)) from None
    if rep.ok:
        out.write(
            f"OK: {rep.n_records} records conform to the item-level log spec v1 "
            f"(systems: {', '.join(f'{k} ({v})' for k, v in rep.systems.items())})\n"
        )
        return 0
    out.write(f"{len(rep.errors)} problems in {rep.n_records} records:\n")
    for e in rep.errors[:50]:
        out.write(f"  {e}\n")
    return 1


def cmd_to_itemlog(args: argparse.Namespace, out: TextIO) -> int:
    from .adapters import load
    from .itemlog import from_scores

    opts: Dict[str, Any] = {}
    if args.log_format == "swebench":
        opts["instance_ids"] = args.ids or ""
    if args.log_format == "lmeval":
        opts.update(metric=args.metric, filter_name=args.filter_name)
    if args.log_format == "inspect":
        opts["scorer"] = args.scorer
    try:
        scores = load(args.file, args.log_format, **opts)
    except (OSError, ValueError) as exc:
        raise UsageError(str(exc)) from None
    recs = from_scores(scores, args.benchmark_id, args.benchmark_version, args.system_id, args.run_id)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    out.write(f"wrote {len(recs)} records to {args.out}\n")
    return 0


def cmd_compare(args: argparse.Namespace, out: TextIO) -> int:
    from .adapters import join, load
    from .paired import bounds_vs_truth, paired_avg

    opts: Dict[str, Any] = {}
    if args.log_format == "swebench":
        opts["instance_ids"] = args.ids or ""
    if args.log_format == "lmeval":
        opts.update(metric=args.metric, filter_name=args.filter_name)
    if args.log_format == "inspect":
        opts["scorer"] = args.scorer
    opts_a, opts_b = dict(opts), dict(opts)
    if args.log_format == "itemlog":
        opts_a["system_id"], opts_b["system_id"] = args.system_a, args.system_b
    try:
        ra = load(args.run_a, args.log_format, **opts_a)
        rb = load(args.run_b, args.log_format, **opts_b)
        ids, x, y = join(ra, rb)
    except (OSError, ValueError) as exc:
        raise UsageError(str(exc)) from None
    N = len(ids)
    if ra.binary and rb.binary:
        bt = bounds_vs_truth(x, y, args.alpha)
        t, m = bt.table, bt.marginal
        if args.json:
            out.write(
                json.dumps({"N": N, "paired": t.to_dict(), "marginal_only": m.to_dict()}, indent=2) + "\n"
            )
            return 0
        winner = "A" if t.a >= t.b else "B"
        out.write(f"Paired result from item logs (N = {N}): A = {t.a}, B = {t.b}\n")
        out.write(f"  n10 (only A) = {t.n10}, n01 (only B) = {t.n01}, exact McNemar p = {fmt_p(t.p_exact)}")
        out.write(f", item correlation phi = {t.phi:.3f}\n" if t.phi is not None else "\n")
        sig = "significant" if t.p_exact <= args.alpha and t.a != t.b else "not significant"
        out.write(f"  -> {winner} > {'B' if winner == 'A' else 'A'} is {sig} at alpha = {args.alpha:g}\n")
        out.write("What the marginals alone would have implied:\n")
        out.write(f"  {m.verdict}: p in [{fmt_p(m.p_lower)}, {fmt_p(m.p_upper)}]")
        if m.phi_star is not None:
            out.write(f", significance iff phi >= {m.phi_star:.3f}")
        out.write(
            "\n  Report the overlap count (n01 or n11) so readers can check the paired test.\nCite: sixitem cite\n"
        )
        return 0
    pa = paired_avg(x, y)
    if args.json:
        out.write(json.dumps({"N": N, "paired_avg": pa.to_dict()}, indent=2) + "\n")
        return 0
    out.write(f"Paired item-level comparison (N = {N}, scores in [0, 1])\n")
    out.write(
        f"  Delta = {pa.delta:+.2f} pp, paired item SD s_d = {pa.s_d:.2f} pp, nonzero differences = {pa.n_nonzero}\n"
    )
    mc = f", {pa.mc_draws} draws" if pa.mc_draws else ""
    out.write(f"  exact sign-flip p = {fmt_p(pa.p_signflip)} ({pa.signflip_method}{mc})\n")
    out.write(
        "  paired t p = "
        + (fmt_p(pa.p_ttest) if pa.p_ttest is not None else "n/a (needs SciPy: pip install sixitem[full])")
        + "\n"
    )
    out.write("Cite: sixitem cite\n")
    return 0


def cmd_badge(args: argparse.Namespace, out: TextIO) -> int:
    claim, _ = _claim_from_values(args.values, args.bench, args.counts, args.percent, args.alpha, args.test)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(to_badge_svg(claim.verdict))
    out.write(f"{claim.verdict}: wrote {args.out}\n")
    return 0


def _half_up(x: Fraction) -> str:
    """Exact fraction rounded half up to 2 decimals (the paper's convention: 0.625 -> 0.63)."""
    d = Decimal(x.numerator) / Decimal(x.denominator)
    return str(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def cmd_table(args: argparse.Namespace, out: TextIO) -> int:
    fl = floors(args.alpha)
    bj = bonferroni_floor(args.J, args.alpha)
    rows = []
    for N in args.N:
        rows.append(
            {
                "N": N,
                "exact_pp": float(Fraction(100 * fl.exact, N)),
                "midp_pp": float(Fraction(100 * fl.mid, N)),
                f"bonferroni_J{args.J}_pp": float(Fraction(100 * bj, N)),
                f"signflip_R{args.R}_pp": float(Fraction(100 * fl.exact, N * args.R)),
                "guar_50_pp": guarantee_threshold(N, 0.5, args.alpha),
                "guar_80_pp": guarantee_threshold(N, 0.8, args.alpha),
                "guar_90_pp": guarantee_threshold(N, 0.9, args.alpha),
            }
        )
    if args.json:
        out.write(json.dumps(rows, indent=2) + "\n")
        return 0
    hdr = f"{'N':>6} {'exact':>7} {'mid-p':>7} {'J=' + str(args.J):>7} {'avg@' + str(args.R):>7} {'guar.50':>8} {'guar.80':>8} {'guar.90':>8}"
    out.write(f"Reference thresholds in pp at alpha = {args.alpha:g} (paper Table 3)\n{hdr}\n")
    for N in args.N:
        exact = [
            Fraction(100 * fl.exact, N),
            Fraction(100 * fl.mid, N),
            Fraction(100 * bj, N),
            Fraction(100 * fl.exact, N * args.R),
        ]
        guar = [guarantee_threshold(N, p, args.alpha) for p in (0.5, 0.8, 0.9)]
        cells = [f"{_half_up(x):>7}" for x in exact] + [f"{g:>8.2f}" for g in guar]
        out.write(f"{N:>6} " + " ".join(cells) + "\n")
    return 0


def cmd_cite(args: argparse.Namespace, out: TextIO) -> int:
    if args.format == "bibtex":
        out.write(_citation.bibtex() + "\n")
    elif args.format == "software":
        out.write(_citation.bibtex(software=True) + "\n")
    elif args.format == "apa":
        out.write(_citation.apa() + "\n")
    else:
        out.write(
            "cff-version: 1.2.0\nmessage: If you use sixitem, please cite the paper.\n"
            f'title: "{_citation.SOFTWARE_TITLE}"\nversion: {__version__}\n'
            f'preferred-citation:\n  type: article\n  title: "{_citation.TITLE}"\n'
            f'  url: "{_citation.URL}"\n# Full metadata: CITATION.cff in the repository.\n'
        )
    return 0


def cmd_design(args: argparse.Namespace, out: TextIO) -> int:
    from .design import design

    try:
        rep = design(args.delta, args.pb, args.phi, args.power, args.alpha)
    except ValueError as exc:
        raise UsageError(str(exc)) from None
    if args.json:
        out.write(json.dumps(rep.to_dict(), indent=2) + "\n")
        return 0

    def n(v: Optional[int]) -> str:
        return "n/a (infeasible phi or > 200000)" if v is None else str(v)

    lines = [
        f"Items needed for +{args.delta:g} pp over a {100 * args.pb:g}% baseline "
        f"(exact McNemar, alpha = {args.alpha:g})",
        f"  {100 * args.power:g}% power at phi = {args.phi:g}:  N = {n(rep.n_power)}",
        f"  for comparison, phi = 0:     N = {n(rep.n_power_phi0)}",
        f"  for comparison, phi = 0.75:  N = {n(rep.n_power_phi075)}",
        f"  not Impossible (floor):      N >= {rep.n_floor}",
        f"  guaranteed for any R (t):    N >= {rep.n_guaranteed}",
        "Cite: sixitem cite",
    ]
    out.write("\n".join(lines) + "\n")
    return 0


COMMANDS = {
    "check": cmd_check,
    "floors": cmd_floors,
    "avg": cmd_avg,
    "pool": cmd_pool,
    "leaderboard": cmd_leaderboard,
    "compare": cmd_compare,
    "badge": cmd_badge,
    "table": cmd_table,
    "design": cmd_design,
    "validate-log": cmd_validate_log,
    "to-itemlog": cmd_to_itemlog,
    "lint": cmd_lint,
    "cite": cmd_cite,
}


def main(argv: Optional[Sequence[str]] = None, out: Optional[TextIO] = None) -> int:
    """Entry point; returns the exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)
    out = out or sys.stdout
    if argv and argv[0] not in SUBCOMMANDS and argv[0] not in ("-h", "--help", "--version"):
        argv = ["check", *argv]
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse exits 2 on errors, 0 on --help
        return int(exc.code or 0)
    if not args.command:
        parser.print_help(out)
        return 2
    try:
        return COMMANDS[args.command](args, out)
    except UsageError as exc:
        sys.stderr.write(f"sixitem: error: {exc}\n")
        return 2


def run() -> None:  # pragma: no cover - console script wrapper
    sys.exit(main())


if __name__ == "__main__":  # pragma: no cover
    run()
