# SPDX-License-Identifier: MIT
"""Single source of the citation text.

The double-brace placeholders below are filled from ``release.toml`` by
``tools/fill_placeholders.py`` at release time. README, docs, CITATION.cff and the
web calculator are checked against this module by ``tools/check_citation_sync.py``.
"""

from __future__ import annotations

from typing import List, Tuple

from ._version import __version__

TITLE = (
    "The Six-Item Rule: What Reported Accuracies Can and Cannot Tell Us About Significance in LLM Benchmarks"
)
SOFTWARE_TITLE = "sixitem: exact checks for benchmark comparisons from reported accuracies"
AUTHORS = "Sajjadi Mohammadabadi, Seyed Mahmoud"  # BibTeX form: "Last, First and Last, First"
YEAR = "2026"
VENUE = "Preprint, under review at Machine Learning"  # the journal only after acceptance; otherwise "arXiv preprint"
URL = "https://github.com/mahmoudsajjadi/sixitem"
ARXIV_ID = "pending"
REPO_URL = "https://github.com/mahmoudsajjadi/sixitem"
ZENODO_DOI = "pending"


def _entry(kind: str, key: str, fields: List[Tuple[str, str]]) -> str:
    body = ",\n".join("  " + name.ljust(7) + " = " + "{" + value + "}" for name, value in fields)
    return "@" + kind + "{" + key + ",\n" + body + "\n}"


BIBTEX = _entry(
    "article",
    "sixitem",
    [
        ("title", TITLE),
        ("author", AUTHORS),
        ("journal", VENUE),
        ("year", YEAR),
        ("url", URL),
        ("eprint", ARXIV_ID),
        ("archivePrefix", "arXiv"),
    ],
)

BIBTEX_SOFTWARE = _entry(
    "software",
    "sixitem_software",
    [
        ("title", SOFTWARE_TITLE),
        ("author", AUTHORS),
        ("version", __version__),
        ("year", YEAR),
        ("doi", ZENODO_DOI),
        ("url", REPO_URL),
    ],
)

APA = AUTHORS + " (" + YEAR + "). " + TITLE + ". " + VENUE + ". " + URL

SUGGESTED_SENTENCE = (
    "Following the six-item rule \\citep{sixitem}, we report the paired verdict, "
    "the exact McNemar p-value range and the tipping-point correlation for each comparison."
)


def bibtex(software: bool = False) -> str:
    """Return the BibTeX entry (key ``sixitem``; ``sixitem_software`` for the package)."""
    return BIBTEX_SOFTWARE if software else BIBTEX


def apa() -> str:
    """Return an APA-style reference."""
    return APA
