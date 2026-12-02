"""test_wip_name.py - the work in progress's name (Lady, 2026-12-01): "1040 Ultimate WIP <year> - <client>".

Client: the client folder added with Add a folder… -> the taxpayer on the prior-year return -> the client's name on the Karbon
letter -> a W-2's employee -> "Client <yyyy-mm-dd hhmm>". Never an in-memory place name, never blank.
Year: the prior-year return + 1 -> the tax year on most documents -> the tax season now.
Two different clients never get the same file name: a file of that name that is another client's -> date and time added.
"""
from __future__ import annotations

import json
import re
from datetime import datetime

import harness  # noqa: F401 - puts the app on the path
from core import runcheck
import core.wip as wip_mod


def _r(docs=(), karbon=None, cy_year=None, pyret=""):
    return dict(form=dict(pyret=pyret, karbon="", clientsum="", utscreens="", wip=""), karbon=karbon,
                inv=dict(docs=list(docs)), cy_year=cy_year)


def test_client_folder_first_never_an_in_memory_place():
    r = _r(docs=[dict(family="w2", parsed=dict(per_form=[dict(ee="JANE Q DOE")]))])
    assert runcheck.wip_client(r, "Doe, Jane 2025") == "Doe, Jane 2025"
    assert runcheck.wip_client(r, "_files") == "Jane Q Doe"            # "_files" is the tab's own place: skipped
    assert runcheck.wip_client(r, "a/b:c") == "a b c"                  # no characters a file name can't hold


def test_karbon_then_w2_then_time():
    karbon = dict(questions=[dict(answer="Yes", who="Pat Smith"), dict(answer="No", who="Pat Smith"),
                             dict(answer=None, who="")])
    w2 = dict(family="w2", parsed=dict(per_form=[dict(ee="Lee Park")]))
    assert runcheck.wip_client(_r(docs=[w2], karbon=karbon)) == "Pat Smith"
    assert runcheck.wip_client(_r(docs=[w2])) == "Lee Park"
    assert re.fullmatch(r"Client \d{4}-\d{2}-\d{2} \d{4}", runcheck.wip_client(_r()))


def test_year_rules():
    assert runcheck.wip_year(_r(cy_year=2025)) == 2025
    docs = [dict(year=2025), dict(year=2025), dict(year=2024), dict(year=None), dict(family="return", year=2023)]
    assert runcheck.wip_year(_r(docs=docs)) == 2025
    assert runcheck.wip_year(_r()) == datetime.now().year - 1


def test_label_and_path():
    r = dict(client="Doe, Jane", wip_year=2025, inv=dict(docs=[]), form=dict(pyret=""))
    assert wip_mod.label(r) == "1040 Ultimate WIP 2025 - Doe, Jane"


def test_another_clients_file_of_the_same_name_gets_date_and_time(tmp_path):
    r = dict(client="Smith", wip_year=2025, form=dict(pyret=""), inv=dict(docs=[dict(did="aaaa000011112222", file="w2.pdf")]))
    first = wip_mod.new_path(str(tmp_path), r)
    assert first.endswith("1040 Ultimate WIP 2025 - Smith.json")
    # the file there is another Smith's (no document in common): the new one gets the date and time
    (tmp_path / "1040 Ultimate WIP 2025 - Smith.json").write_text(json.dumps(dict(fps={"bbbb000011112222": {}})), encoding="utf-8")
    other = wip_mod.new_path(str(tmp_path), r)
    assert re.search(r"1040 Ultimate WIP 2025 - Smith \d{4}-\d{2}-\d{2} \d{4}\.json$", other)
    # the file there is this client's (a document in common): the same name - it is saved over (the first save keeps a .bak)
    (tmp_path / "1040 Ultimate WIP 2025 - Smith.json").write_text(json.dumps(dict(fps={"aaaa000011112222": {}})), encoding="utf-8")
    assert wip_mod.new_path(str(tmp_path), r) == first
