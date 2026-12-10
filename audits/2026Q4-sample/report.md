# Claim audit, 2026Q4 sample (paper Audit B, 35 rows)

35 comparisons from 7 sources, classified with Rule P (paper Appendix B) at two-sided alpha = 0.05.

| Verdict | Count |
|---|---:|
| Impossible | 3 |
| Infeasible at R=1 | 6 |
| Undetermined | 1 |
| avg@R, no paired SE | 9 |
| Guaranteed | 16 |

## Rows

Each row cites the exact source location. Verdicts describe what the printed numbers can support under the stated protocol; they are not judgements about the models or the authors.

| Source | Locator | Benchmark | N | R | Comparison | Verdict |
|---|---|---|---:|---:|---|---|
| [DeepSeek-R1 v1 (Tab. 4)](https://arxiv.org/abs/2501.12948v1) | Table 4 (arXiv v1) | AIME 2024 | 30 | 64 | DeepSeek-R1 (79.8%) vs. OpenAI o1-1217 (79.2%) | avg@R, no paired SE |
| [DeepSeek-R1 v1 (Tab. 4)](https://arxiv.org/abs/2501.12948v1) | Table 4 (arXiv v1) | MATH-500 | 500 | 4 | DeepSeek-R1 (97.3%) vs. OpenAI o1-1217 (96.4%) | avg@R, no paired SE |
| [DeepSeek-R1 v1 (Tab. 4)](https://arxiv.org/abs/2501.12948v1) | Table 4 (arXiv v1) | GPQA-Diamond | 198 | 4 | OpenAI o1-1217 (75.7%) vs. DeepSeek-R1 (71.5%) | avg@R, no paired SE |
| [DeepSeek-R1 v1 (Tab. 4)](https://arxiv.org/abs/2501.12948v1) | Table 4 (arXiv v1) | SWE-bench V. | 500 | 1 | DeepSeek-R1 (49.2%) vs. OpenAI o1-1217 (48.9%) | Infeasible at R=1 |
| [s1 v3 (Tab. 1)](https://arxiv.org/abs/2501.19393v3) | Table 1 (arXiv v3) | AIME 2024 | 30 | 1 | s1-32B (BF) (56.7%) vs. s1-32B (no BF) (50.0%) | Impossible |
| [s1 v3 (Tab. 1)](https://arxiv.org/abs/2501.19393v3) | Table 1 (arXiv v3) | AIME 2024 | 30 | 1 | s1-32B (BF) (56.7%) vs. OpenAI o1-preview (44.6%) | Infeasible at R=1 |
| [s1 v3 (Tab. 1)](https://arxiv.org/abs/2501.19393v3) | Table 1 (arXiv v3) | MATH-500 | 500 | 1 | s1-32B (BF) (93.0%) vs. s1-32B (no BF) (92.6%) | Impossible |
| [s1 v3 (Tab. 1)](https://arxiv.org/abs/2501.19393v3) | Table 1 (arXiv v3) | GPQA-Diamond | 198 | 1 | s1-32B (BF) (59.6%) vs. s1-32B (no BF) (56.6%) | Undetermined |
| [LIMO v3 (Tab. 1)](https://arxiv.org/abs/2502.03387v3) | Table 1 (arXiv v3) | AIME 2024 | 30 | 4 | LIMO-32B (63.3%) vs. QwQ-32B-Preview (50.0%) | avg@R, no paired SE |
| [LIMO v3 (Tab. 1)](https://arxiv.org/abs/2502.03387v3) | Table 1 (arXiv v3) | AIME 2024 | 30 | 4 | LIMO-32B (63.3%) vs. OpenAI o1-preview (44.6%) | avg@R, no paired SE |
| [Llama 3.3 Card (Meta 2024)](https://github.com/meta-llama/llama-models/blob/main/models/llama3_3/MODEL_CARD.md) | Benchmark table | HumanEval | 164 | 1 | Llama 3.1 405B (89.0%) vs. Llama 3.3 70B (88.4%) | Impossible |
| [Claude 3.7 Report (2025)](https://www.anthropic.com/news/claude-3-7-sonnet) | Benchmark table and footnotes | SWE-bench V. | 500 | 1 | Claude 3.7 (std) (62.3%) vs. DeepSeek-R1 (49.2%) | Infeasible at R=1 |
| [Claude 3.7 Report (2025)](https://www.anthropic.com/news/claude-3-7-sonnet) | Benchmark table and footnotes | SWE-bench V. | 489 | 1 | Claude 3.7 (parallel+scorer) (70.3%) vs. Claude 3.7 (no scaffold) (63.7%) | Infeasible at R=1 |
| [Claude 3.7 Report (2025)](https://www.anthropic.com/news/claude-3-7-sonnet) | Benchmark table and footnotes | GPQA-Diamond | 198 | 1 | Claude 3.7 (parallel+scorer) (84.8%) vs. Claude 3.7 (std) (68.0%) | Infeasible at R=1 |
| [Claude 3.7 Report (2025)](https://www.anthropic.com/news/claude-3-7-sonnet) | Benchmark table and footnotes | AIME 2024 | 30 | 1 | Claude 3.7 (parallel+scorer) (80.0%) vs. Claude 3.7 (std) (23.3%) | Guaranteed |
| [Ye et al., LIMO: Less is More for Reasoning, arXiv:2502.03387](https://arxiv.org/abs/2502.03387) | Table 1, printed p. 7; protocol Section 5, printed p. 5 | AIME 2024 | 30 | 4 | LIMO (63.3%) vs. Qwen2.5-32B-Instruct (16.5%) | Guaranteed |
| [Ye et al., LIMO: Less is More for Reasoning, arXiv:2502.03387](https://arxiv.org/abs/2502.03387) | Table 1, printed p. 7; protocol Section 5, printed p. 5 | AIME 2024 | 30 | 4 | LIMO (63.3%) vs. OpenThoughts-114k (50.2%) | avg@R, no paired SE |
| [Ye et al., LIMO: Less is More for Reasoning, arXiv:2502.03387](https://arxiv.org/abs/2502.03387) | Table 1, printed p. 7; protocol Section 5, printed p. 5 | AIME 2024 | 30 | 4 | LIMO (63.3%) vs. NuminaMath-100k (6.5%) | Guaranteed |
| [Ye et al., LIMO: Less is More for Reasoning, arXiv:2502.03387](https://arxiv.org/abs/2502.03387) | Table 1, printed p. 7; protocol Section 5, printed p. 5 | MATH-500 | 500 | 1 | LIMO (95.6%) vs. OpenAI-o1-preview (85.5%) | Infeasible at R=1 |
| [Ye et al., LIMO: Less is More for Reasoning, arXiv:2502.03387](https://arxiv.org/abs/2502.03387) | Table 1, printed p. 7; protocol Section 5, printed p. 5 | MATH-500 | 500 | 1 | LIMO (95.6%) vs. Qwen2.5-32B-Instruct (79.4%) | Guaranteed |
| [Ye et al., LIMO: Less is More for Reasoning, arXiv:2502.03387](https://arxiv.org/abs/2502.03387) | Table 1, printed p. 7; protocol Section 5, printed p. 5 | MATH-500 | 500 | 1 | LIMO (95.6%) vs. QwQ-32B-Preview (89.8%) | Guaranteed |
| [Ye et al., LIMO: Less is More for Reasoning, arXiv:2502.03387](https://arxiv.org/abs/2502.03387) | Table 1, printed p. 7; protocol Section 5, printed p. 5 | MATH-500 | 500 | 1 | LIMO (95.6%) vs. OpenThoughts-114k (80.6%) | Guaranteed |
| [Ye et al., LIMO: Less is More for Reasoning, arXiv:2502.03387](https://arxiv.org/abs/2502.03387) | Table 1, printed p. 7; protocol Section 5, printed p. 5 | MATH-500 | 500 | 1 | LIMO (95.6%) vs. NuminaMath-100k (59.2%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | AIME 2024 | 30 | 64 | DeepSeek-R1 (79.8%) vs. Claude-3.5-Sonnet-1022 (16.0%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | AIME 2024 | 30 | 64 | DeepSeek-R1 (79.8%) vs. GPT-4o-0513 (9.3%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | AIME 2024 | 30 | 64 | DeepSeek-R1 (79.8%) vs. DeepSeek-V3 (39.2%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | AIME 2024 | 30 | 64 | DeepSeek-R1 (79.8%) vs. OpenAI-o1-mini (63.6%) | avg@R, no paired SE |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | MATH-500 | 500 | 16 | DeepSeek-R1 (97.3%) vs. Claude-3.5-Sonnet-1022 (78.3%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | MATH-500 | 500 | 16 | DeepSeek-R1 (97.3%) vs. GPT-4o-0513 (74.6%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | MATH-500 | 500 | 16 | DeepSeek-R1 (97.3%) vs. DeepSeek-V3 (90.2%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | MATH-500 | 500 | 16 | DeepSeek-R1 (97.3%) vs. OpenAI-o1-mini (90.0%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | GPQA-Diamond | 198 | 64 | DeepSeek-R1 (71.5%) vs. Claude-3.5-Sonnet-1022 (65.0%) | avg@R, no paired SE |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | GPQA-Diamond | 198 | 64 | DeepSeek-R1 (71.5%) vs. GPT-4o-0513 (49.9%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | GPQA-Diamond | 198 | 64 | DeepSeek-R1 (71.5%) vs. DeepSeek-V3 (59.1%) | Guaranteed |
| [DeepSeek-AI, DeepSeek-R1, arXiv:2501.12948](https://arxiv.org/abs/2501.12948) | Supplementary D.2, Table 8, printed pp. 40-41; run protocol D.1, printed pp. 39-40 | GPQA-Diamond | 198 | 64 | DeepSeek-R1 (71.5%) vs. OpenAI-o1-mini (60.0%) | avg@R, no paired SE |

Generated by `run_audit.py` with `sixitem` 0.1.0. Cite: `sixitem cite`.
