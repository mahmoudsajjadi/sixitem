<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# sixitem (LaTeX package)

Six-item rule checks inside a LuaLaTeX document: from two reported accuracies on the same N
items, the package typesets the exact McNemar p-value range, the verdict (Impossible,
Undetermined, Guaranteed), m_crit, phi* and a standard sentence ending with `\citep{sixitem}`.

```latex
\usepackage{natbib}
\usepackage{sixitem}
...
\sixitemcheckpct[SWE-bench Verified]{500}{72.0}{70.0}\sixitemsentence
```

Requires **LuaLaTeX** (Overleaf: Menu > Compiler > LuaLaTeX). Under other engines the package
raises an error. Files: `sixitem.sty`, `sixitem.lua` (both required), `sixitem-doc.tex` and
`sixitem-doc.pdf` (documentation).

Tested with LuaHBTeX from MiKTeX (2026-11-24): 283 of 283 cases identical to the Python package.

License: MIT (code); CC BY 4.0 (documentation). Cite the paper: BibTeX key `sixitem`.
