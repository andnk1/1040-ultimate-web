"""test_save_folder.py - "Save my work in" on the first page, and Save as… on the Summary (Lady, 2026-11-26).

1. A folder picked in "Save my work in": the work in progress is saved there (not next to the prior-year return).
2. No folder: the old rule (next to the prior-year return / Karbon letter, where the app may write), else not saved.
3. Work continued from a file inside the folder keeps its own file; continued from elsewhere: a new file in the folder.
4. Save as… on the Summary: the work is saved into the file chosen, then after every change.
(A test never writes a work in progress - tests/harness.py - so these check where it would go.)
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

import harness as h
from core import runcheck
import core.wip as wip_mod

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web" / "py"))
from pages import RUNS, summary as summary_page          # noqa: E402

CASE = h.SAMPLES / "Sample"
EMPTY = dict(pyret="", karbon="", clientsum="", utscreens="", wip="")


def _docs(tmp_path) -> tuple[Path, list]:
    if not (CASE / h.KEY_NAME).exists():
        pytest.skip("the Sample case isn't on this computer")
    roles = h.load_key(CASE / h.KEY_NAME)["roles"]
    pdfs = sorted(n for n, x in roles.items() if x == "Document" and n.lower().endswith(".pdf") and "K-1" not in n)[:2]
    folder = tmp_path / "client"
    folder.mkdir()
    for n in pdfs:
        shutil.copy2(CASE / n, folder / n)
    return folder, [str(folder / n) for n in pdfs]


def test_work_saved_in_the_folder_picked(tmp_path):
    client, docs = _docs(tmp_path)
    save_in = tmp_path / "work folder"
    save_in.mkdir()
    r = runcheck.run(EMPTY, docs, work_dir=tmp_path / "w", save_in=str(save_in))
    assert Path(r["wip_path"]).parent == save_in                      # (a test never writes it: harness.py)


def test_no_folder_old_rule(tmp_path):
    client, docs = _docs(tmp_path)
    r = runcheck.run(EMPTY, docs, work_dir=tmp_path / "w")               # no return, no Karbon letter, no folder
    assert r["wip_path"] is None
    r = runcheck.run(EMPTY, docs, work_dir=tmp_path / "w2", can_write=lambda p: False, save_in="")
    assert r["wip_path"] is None


def test_continued_work_inside_keeps_its_file_outside_gets_a_new_one(tmp_path):
    client, docs = _docs(tmp_path)
    r = runcheck.run(EMPTY, docs, work_dir=tmp_path / "w")
    sub = client / "2025"
    sub.mkdir()
    wp = sub / "1040 Ultimate WIP 2025 - kept name.json"
    wp.write_text(json.dumps(wip_mod.snapshot(r), default=str), encoding="utf-8")
    inside = runcheck.run(dict(EMPTY, wip=str(wp)), docs, work_dir=tmp_path / "w2", save_in=str(client))
    assert inside["wip_path"] == str(wp)                                # in the folder (a sub-folder): its own file
    other = tmp_path / "elsewhere"
    other.mkdir()
    outside = runcheck.run(dict(EMPTY, wip=str(wp)), docs, work_dir=tmp_path / "w3", save_in=str(other))
    assert Path(outside["wip_path"]).parent == other and outside["wip_path"] != str(wp)


def test_save_as_on_the_summary(tmp_path):
    client, docs = _docs(tmp_path)
    r = runcheck.run(EMPTY, docs, work_dir=tmp_path / "w")
    assert r["wip_path"] is None
    RUNS[r["token"]] = r
    try:
        assert summary_page.wip_saveas(r["token"], {"cancelled": True}).body["cancelled"]
        assert r["wip_path"] is None
        target = tmp_path / "chosen" / "my work.json"
        target.parent.mkdir()
        j = summary_page.wip_saveas(r["token"], {"file": str(target)}).body
        assert j["file"] == "my work.json" and not j.get("cancelled")
        assert r["wip_path"] == str(target)                             # this save and the next ones go to that file
        assert "id=\"wipLine\"" not in summary_page.show(r["token"]).body  # the "isn't being saved" line is gone
    finally:
        RUNS.pop(r["token"], None)


def test_summary_offers_save_as_when_not_saved(tmp_path):
    client, docs = _docs(tmp_path)
    r = runcheck.run(EMPTY, docs, work_dir=tmp_path / "w")
    RUNS[r["token"]] = r
    try:
        html = summary_page.show(r["token"]).body
        assert "wipSaveAs()" in html and "Save as…" in html and "Choose a folder…" not in html
        assert "1040 Ultimate WIP" in html                               # the name offered in Chrome's save window
    finally:
        RUNS.pop(r["token"], None)
