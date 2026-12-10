# SPDX-License-Identifier: MIT
"""Hugging Face Space (Gradio) wrapping `check` and `compare`. Files only; not uploaded."""

from __future__ import annotations

import gradio as gr

import sixitem
from sixitem.cli import main as cli_main

BENCH = {b.name: b.N for b in sixitem.all_benchmarks()}


def check(bench: str, N: float, a: str, b: str, alpha: float):
    n = BENCH.get(bench) or int(N)
    claim = sixitem.check(n, a.strip(), b.strip(), alpha=alpha)
    name = bench if bench in BENCH else None
    return sixitem.to_text(claim, name), sixitem.to_latex_sentence(claim, name), sixitem.bibtex()


def compare(file_a, file_b, fmt: str):
    import io

    out = io.StringIO()
    code = cli_main(["compare", file_a.name, file_b.name, "--format", fmt], out)
    return out.getvalue() if code == 0 else "Could not compare the files (check the format and that both cover the same items)."


with gr.Blocks(title="Six-item rule") as demo:
    gr.Markdown("# Six-item rule\nCan a reported gain on the same N items be significant under an exact paired test?")
    with gr.Tab("Check a claim"):
        bench = gr.Dropdown(["Custom N", *BENCH], value="SWE-bench Verified", label="Benchmark")
        N = gr.Number(value=500, precision=0, label="N (for custom)")
        a = gr.Textbox(value="72.0", label="Score of A (as printed)")
        b = gr.Textbox(value="70.0", label="Score of B (as printed)")
        alpha = gr.Dropdown([0.05, 0.01, 0.1], value=0.05, label="alpha")
        btn = gr.Button("Check")
        text = gr.Textbox(label="Result", lines=7)
        tex = gr.Textbox(label="LaTeX sentence", lines=3)
        bib = gr.Textbox(label="BibTeX", lines=9)
        btn.click(check, [bench, N, a, b, alpha], [text, tex, bib])
    with gr.Tab("Compare two item logs"):
        fa = gr.File(label="Run A")
        fb = gr.File(label="Run B")
        fmt = gr.Dropdown(["csv", "jsonl", "lmeval", "inspect"], value="csv", label="Format")
        res = gr.Textbox(label="Paired result", lines=9)
        gr.Button("Compare").click(compare, [fa, fb, fmt], res)
    gr.Markdown("Cite: `\\citep{sixitem}` (see the BibTeX above). Code MIT.")

if __name__ == "__main__":
    demo.launch()
