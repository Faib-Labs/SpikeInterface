# Copyright (c) 2026 Benjamin Faibussowitsch. Author: Benjamin Faibussowitsch. See LICENSE and AUTHORS.md.
"""The author credit is stated once (scripts/credits.py) and every surface agrees."""

from pathlib import Path

import credits
import report
import spike_app
import ui

ROOT = Path(__file__).resolve().parent.parent


def test_the_repo_files_name_the_same_author_as_the_app():
    family = credits.AUTHOR.split()[-1]
    assert credits.COPYRIGHT in (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert f"family-names: {family}" in (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert credits.AUTHOR in (ROOT / "AUTHORS.md").read_text(encoding="utf-8")
    assert credits.AUTHOR in (ROOT / "README.md").read_text(encoding="utf-8")
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'name = "{credits.AUTHOR}"' in pyproject
    assert f'license = {{ text = "{credits.LICENSE}" }}' in pyproject


def test_help_about_names_the_author():
    about = dict((k, b) for k, _t, b in ui.HELP_TOPICS)["about"]
    text = "\n".join(about)
    assert credits.AUTHOR in text and credits.LICENSE in text


def test_the_splash_names_the_author():
    class _C:
        def startup_checklist(self):
            return []

    body = spike_app.SplashScreen(_C(), "#7c8cff")._body().plain
    assert credits.credit_line() in body


def test_every_html_page_foot_names_the_author(monkeypatch):
    monkeypatch.setattr(report, "get_plotlyjs", lambda: "")
    page = report._html_document("t", [{"id": "a", "title": "A", "html": "<p>x</p>"}])
    assert credits.AUTHOR in page.split('class="page-foot"')[-1]
