"""test_wip_open.py - opening a work in progress (core/runcheck.py open_work; Lady 2026-11-25).

1. Merge, don't replace: a work in progress opened with documents picked too uses its saved documents + the picked ones (no
   duplicates - matched by fingerprint, so a saved document picked again under another name counts once). A saved document
   that can't be found stays on the list ("not found") and its saved work stays.
2. The client check by content: the prior-year return picked now vs the one saved with the work - the same file (renamed)
   opens it; another taxpayer's return is refused with both names ("Clear one of them").
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import harness as h
from core import runcheck
import core.wip as wip_mod

CASE = h.SAMPLES / "Sample"
OTHER = h.SAMPLES / "1040_Complete"


def _roles():
    if not (CASE / h.KEY_NAME).exists():
        pytest.skip("the Sample case isn't on this computer")
    return h.load_key(CASE / h.KEY_NAME)["roles"]


def _save(r, folder: Path) -> str:
    wp = folder / "1040 Ultimate WIP test.json"
    wp.write_text(json.dumps(wip_mod.snapshot(r), default=str), encoding="utf-8")
    return str(wp)


def test_wip_plus_one_new_document_keeps_every_saved_document(tmp_path):
    roles = _roles()
    pdfs = sorted(n for n, x in roles.items() if x == "Document" and n.lower().endswith(".pdf") and "K-1" not in n)[:4]
    folder = tmp_path / "client"
    folder.mkdir()
    for n in pdfs:
        shutil.copy2(CASE / n, folder / n)
    first, new_one = [str(folder / n) for n in pdfs[:3]], str(folder / pdfs[3])
    form = dict(pyret="", karbon="", clientsum="", utscreens="", wip="")
    r = runcheck.run(form, first, work_dir=tmp_path / "w1")
    d0 = next(d for d in r["inv"]["docs"] if d["path"] == first[0])
    r["invstate"] = dict(verified={d0["did"]: True}, amt={}, notes={d0["did"]: "kept through the merge"}, free=[])
    wp = _save(r, folder)
    Path(first[2]).unlink()                                   # a saved document that can't be found any more
    form = dict(pyret="", karbon="", clientsum="", utscreens="", wip=wp)
    r2 = runcheck.run(form, [new_one, first[0]], work_dir=tmp_path / "w2")      # one new + one already saved (once)
    paths = [d["path"] for d in r2["inv"]["docs"]]
    assert first[0] in paths and first[1] in paths and new_one in paths
    assert paths.count(first[0]) == 1                        # picked again: counted once
    assert first[2] in r2["inv"]["missing"]                  # not found: still on the list
    assert r2["invstate"]["verified"] == {d0["did"]: True} and r2["invstate"]["notes"][d0["did"]] == "kept through the merge"


def test_saved_document_picked_again_under_another_name_counts_once(tmp_path):
    roles = _roles()
    n = sorted(x for x, role in roles.items() if role == "Document" and x.lower().endswith(".pdf") and "K-1" not in x)[0]
    folder = tmp_path / "client"
    folder.mkdir()
    shutil.copy2(CASE / n, folder / n)
    r = runcheck.run(dict(pyret="", karbon="", clientsum="", utscreens="", wip=""), [str(folder / n)], work_dir=tmp_path / "w1")
    wp = _save(r, folder)
    renamed = tmp_path / "elsewhere" / ("renamed " + n)
    renamed.parent.mkdir()
    shutil.copy2(CASE / n, renamed)
    r2 = runcheck.run(dict(pyret="", karbon="", clientsum="", utscreens="", wip=wp), [str(renamed)], work_dir=tmp_path / "w2")
    assert [d["path"] for d in r2["inv"]["docs"]] == [str(renamed)]


def test_renamed_copy_of_the_prior_year_return_opens_the_wip(tmp_path):
    roles = _roles()
    py = next(CASE / n for n, x in roles.items() if x == "Prior-year return")
    folder = tmp_path / "client"
    folder.mkdir()
    shutil.copy2(py, folder / py.name)
    r = runcheck.run(dict(pyret=str(folder / py.name), karbon="", clientsum="", utscreens="", wip=""), [], work_dir=tmp_path / "w1")
    snap = wip_mod.snapshot(r)
    assert snap["pyret_id"]["fp"] and snap["pyret_id"]["last"]                 # the return remembered with the work
    wp = _save(r, folder)
    copy = tmp_path / "Prior year return (renamed copy).pdf"
    shutil.copy2(py, copy)
    r2 = runcheck.run(dict(pyret=str(copy), karbon="", clientsum="", utscreens="", wip=wp), [], work_dir=tmp_path / "w2")
    assert r2["wip_loaded"]
    # an older work file (no record of its return) whose return can't be found: the file names decide, as before
    data = json.loads(Path(wp).read_text(encoding="utf-8"))
    data.pop("pyret_id")
    (folder / py.name).unlink()
    Path(wp).write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(runcheck.Problem, match="Clear one of them"):
        runcheck.run(dict(pyret=str(copy), karbon="", clientsum="", utscreens="", wip=wp), [], work_dir=tmp_path / "w3")


def test_another_clients_return_is_refused_with_both_names(tmp_path):
    roles = _roles()
    other = next(iter(OTHER.glob("US_1040_*2024*.pdf")), None)
    if other is None:
        pytest.skip("no second client's prior-year return on this computer")
    py = next(CASE / n for n, x in roles.items() if x == "Prior-year return")
    r = runcheck.run(dict(pyret=str(py), karbon="", clientsum="", utscreens="", wip=""), [], work_dir=tmp_path / "w1")
    wp = _save(r, tmp_path)
    with pytest.raises(runcheck.Problem) as e:
        runcheck.run(dict(pyret=str(other), karbon="", clientsum="", utscreens="", wip=wp), [], work_dir=tmp_path / "w2")
    msg = str(e.value)
    a, b = runcheck.return_person(str(py))["name"], runcheck.return_person(str(other))["name"]
    assert a in msg and b in msg and "Clear one of them" in msg
