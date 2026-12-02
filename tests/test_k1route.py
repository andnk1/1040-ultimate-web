"""test_k1route.py - K-1s: one route, on copies of the Sample K-1 PDFs.

Since 2026-11-24 (brief K-1s as documents, step 2) the route is: the K-1 is read -> its column on the K-1 1065 tab of the
Document inventory (the only place its numbers change) -> the Income Summary, automatically. No "Add to Income Summary", no
package that goes stale, no Remove. (Before: nothing reached the income summary until "Add to Income Summary" - pending item 5,
2026-11-03.) The K-1 page is still opened from the 1040 (?for=<run>); the tab's corrections are saved with the client's work
in progress and come back when the client is opened again."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import harness as h

SRC = h.SAMPLES / "Sample"


@pytest.fixture(scope="module")
def case(tmp_path_factory):
    k1s = sorted(p.name for p in SRC.glob("*.pdf") if "K-1" in p.name)
    if len(k1s) < 2:
        pytest.skip("the Sample K-1 PDFs aren't there")
    folder = tmp_path_factory.mktemp("k1route")
    for n in k1s:
        shutil.copy2(SRC / n, folder / n)
    a = h._app()
    c = a.app.test_client()
    resp = c.post("/run", data=dict(mode="summary", pyret="", utscreens="", karbon="", clientsum="", wip="",
                                    docs=json.dumps([dict(path=str(folder / n), on=True) for n in k1s])))
    tok = resp.headers["Location"].rsplit("/", 1)[-1]
    r = a.RUNS[tok]
    r["wip_path"] = str(folder / "1040 Ultimate WIP 2025 - Test.json")
    return dict(folder=folder, files=k1s, r=r, c=c, a=a)


def _k1_rows(r):
    inc, _ = h._app()._summaries(r)
    return {x["id"]: x for s in inc["sections"] for x in s["rows"] if x["id"].startswith("k1|")}


def test_k1_lines_are_on_the_summary_from_the_start(case):
    r, a = case["r"], case["a"]
    rows = _k1_rows(r)
    assert rows and all(k.startswith("k1|") for k in rows)
    assert not any(n in k for k in rows for n in case["files"])                   # never by file name (rename-proof)
    assert all(x["lock"] == "the K-1 1065 tab (Document inventory)" for x in rows.values())
    st = a.k1_status(r)
    assert st["found"] and st["pkg"] and not st["changed"]
    html = case["c"].get(f"/summary/{r['token']}").get_data(as_text=True)
    assert "on the Income Summary, from the K-1 1065 tab" in html and "changed since added" not in html
    assert "k1Remove" not in html                                                  # nothing to remove: the tab is the source


def test_k1_page_opened_from_the_1040(case):
    r, c, a = case["r"], case["c"], case["a"]
    html = c.get(f"/summary/{r['token']}").get_data(as_text=True)
    assert "Add K-1 PDFs" not in html and "Open K-1 Tab" not in html                # no K-1s page any more (step 5)
    tok, run = a.k1v_web.run_for(r["token"])
    assert tok == r["k1v_token"] and run["owner"] == r["token"]
    page = c.get(f"/k1v/k1/{tok}").get_data(as_text=True)
    assert 'id="upbtn"' not in page and "Upload to 1040" not in page              # no Add to Income Summary any more


def test_tab_correction_reaches_the_summary(case):
    """A box line corrected on the K-1 1065 tab: the Summary's line follows at once (per document = the tab's amount, like
    every form tab), the K-1 as read is untouched."""
    from core import k1tab
    r, c = case["r"], case["c"]
    _, run = h._app().k1v_web.run_for(r["token"])
    k = next(k for k in run["k1s"] if any(l["box"] == "1" and l.get("amt") for l in k["lines"]))
    line = next(l for l in k["lines"] if l["box"] == "1" and l.get("amt"))
    col = k1tab.column_id(r, run, k)
    before = {x["id"]: x["cy"] for x in _k1_rows(r).values()}
    c.post(f"/formview/{r['token']}/k1065", json={col: {"l:" + k1tab.line_key(line): 4321.0}})
    rows = _k1_rows(r)
    hit = next(x for x in rows.values() if x["k1col"] == col and x["cy"] == 4321.0)
    assert hit["doc_cy"] == 4321.0 and before[hit["id"]] == line["amt"]           # was the amount read
    assert line["amt"] != 4321.0                                                   # the K-1 as read is never changed
    case["key"], case["col"] = hit["id"], col


def test_saved_and_reopened(case):
    """The client opened again: the K-1 tab's correction comes back from the work in progress, and the Summary shows it."""
    r, c, a = case["r"], case["c"], case["a"]
    import core.wip as wip_mod
    snap = json.loads(json.dumps(wip_mod.snapshot(r), default=str))
    assert snap["formview"]["k1065"][case["col"]]
    Path(r["wip_path"]).write_text(json.dumps(snap), encoding="utf-8")
    resp = c.post("/run", data=dict(mode="summary", pyret="", utscreens="", karbon="", clientsum="", wip=r["wip_path"], docs="[]"))
    r2 = a.RUNS[resp.headers["Location"].rsplit("/", 1)[-1]]
    run2 = a.k1v_web.RUNS[r2["k1v_token"]]
    assert run2["owner"] == r2["token"]
    assert _k1_rows(r2)[case["key"]]["cy"] == 4321.0
