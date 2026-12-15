# Copyright (c) 2026 Benjamin Faibussowitsch. Author: Benjamin Faibussowitsch. See LICENSE and AUTHORS.md.
"""Who made SPIKE, in one place.

Single source of truth for the author credit and license line. Every surface that
names the author reads it from here: the app's splash and Help (via ``ui``), and the
foot of the HTML pages (via ``report``). ``LICENSE``, ``CITATION.cff``, ``AUTHORS.md``
and ``pyproject.toml`` state the same facts; ``tests/test_credits.py`` pins them all
to this module so they cannot drift apart.

Pure data: no imports, so the view can use it without touching SpikeInterface.
"""

from __future__ import annotations

APP_NAME = "SPIKE"
AUTHOR = "Benjamin Faibussowitsch"
EMAIL = "bef155@pitt.edu"
YEAR = 2026
LICENSE = "All rights reserved"
DOI = "10.5281/zenodo.25221555"  # all versions; each release also gets its own
REPO_URL = "https://github.com/Faib-Labs/SpikeInterface"

# The one sentence every surface quotes.
CREDIT = f"Created by {AUTHOR}"
COPYRIGHT = f"Copyright (c) {YEAR} {AUTHOR}"


def credit_line() -> str:
    """``Created by <author> · All rights reserved`` - the short line for a splash or a page foot."""
    return f"{CREDIT} · {LICENSE}"


def stamp() -> dict:
    """The author record written into every run's ``run_info.json`` (key ``software``),
    so a sort's output folder names who wrote the tool that made it."""
    return {"name": APP_NAME, "author": AUTHOR, "contact": EMAIL,
            "copyright": COPYRIGHT, "license": LICENSE, "repository": REPO_URL,
            "doi": DOI}


def meta_tags() -> str:
    """``<meta>`` author/copyright tags for the head of every HTML page the tool writes.
    No URL: the pages are pinned self-contained (no external links)."""
    return (f'<meta name="author" content="{AUTHOR}">'
            f'<meta name="copyright" content="{COPYRIGHT}. {LICENSE}.">'
            f'<meta name="generator" content="{APP_NAME} by {AUTHOR}">')


def about_lines() -> "list[str]":
    """The Help screen's About topic. Every line fits the 50-column help pane."""
    return [
        f"{APP_NAME} was designed, written and is maintained",
        f"by {AUTHOR}.",
        "",
        COPYRIGHT,
        f"{LICENSE}. Not open source: see LICENSE.",
        f"Contact: {EMAIL}",
        f"DOI: {DOI}",
        "How to cite it: CITATION.cff. Credits: AUTHORS.md.",
        "",
        "Built on SpikeInterface, which is its own",
        "project with its own authors.",
    ]
