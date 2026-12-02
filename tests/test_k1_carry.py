"""test_k1_carry.py - brief K-1s as documents, step 5 (2026-12-01), on copies of the Sample K-1 PDFs:

1. The K-1 section's work is saved inside the client's one work in progress ("k1w"), not in a K-1 work file of its own.
2. Older K-1 work - K-1 UT's corrections and added lines, K-1 Verification's statement amounts, 11 ZZ, Count / Don't count -
   is carried into the K-1 tab once, when the work is opened (from the work in progress, or from the old K-1 work file).
3. The K-1 lines "Add to Income Summary" put there before: when they differ from the K-1 tab's, the Summary says so.
"""
from __future__ import annotations

import copy
import json
import shutil

import pytest

import harness as h
from core import k1tab, runcheck
import core.wip as wip_mod
from core.k1v import prep, runs

SRC = h.SAMPLES / "Sample"


@pytest.fixture()
def opened(tmp_path):
    k1s = sorted(p.name for p in SRC.glob("*.pdf") if "K-1" in p.name)
    if len(k1s) < 2:
        pytest.skip("the Sample K-1 PDFs aren't there")
    for n in k1s:
        shutil.copy2(SRC / n, tmp_path / n)
    docs = [str(tmp_path / n) for n in k1s]
    form = dict(pyret="", karbon="", clientsum="", utscreens="", wip="")
    r = h.open_run(runcheck.run(form, docs, work_dir=tmp_path / "w1"))
    _, run = runcheck.k1_run(r)
    return dict(r=r, run=run, docs=docs, folder=tmp_path)


def _older_work(run):
    """Work saved the old way on the K-1 pages: a K-1 UT correction, a statement amount typed on K-1 Verification under a
    "see statement" line, a K-1 UT tick on that added line, 11 ZZ to Schedule 1."""
    k = next(k for k in run["k1s"] if any(l.get("amt") and not l.get("check") for l in k["lines"])
             and any(l.get("amt") is None and not l.get("check") for l in k["lines"]))
    line = next(l for l in k["lines"] if l.get("amt") and not l.get("check"))
    stmt = next(l for l in k["lines"] if l.get("amt") is None and not l.get("check"))
    key = stmt["box"] + (stmt.get("code") or "")
    st = run["state"] = run.get("state") or {}
    st.update(pcorr={line["lid"]: "777"}, stmtDone={str(k["page"]): [[key, "1,234.50"]]}, sch11={str(k["page"]): "1"},
              pticks={f'{k["page"]}|i|0': True})
    return k, line, stmt, key


def _reopen(o, snap, tmp_name="w2"):
    wp = o["folder"] / "1040 Ultimate WIP 2025 - Test.json"
    wp.write_text(json.dumps(snap, default=str), encoding="utf-8")
    form = dict(pyret="", karbon="", clientsum="", utscreens="", wip=str(wp))
    r2 = h.open_run(runcheck.run(form, o["docs"], work_dir=o["folder"] / tmp_name))
    return r2, runcheck.k1_run(r2)[1]


def test_k1_work_is_inside_the_work_in_progress(opened):
    r, run = opened["r"], opened["run"]
    run["state"] = dict(run.get("state") or {}, pticks={"x": True})
    snap = wip_mod.snapshot(r)
    assert snap["k1w"]["state"]["pticks"] == {"x": True}
    r2, run2 = _reopen(opened, snap)
    assert run2["state"]["pticks"] == {"x": True}                         # back from the work in progress
    assert not (opened["folder"] / "1040 Ultimate K-1 WIP 2025 - Test.json").exists()   # no K-1 work file written


def test_older_work_is_carried_into_the_k1_tab_once(opened):
    run = opened["run"]
    k, line, stmt, key = _older_work(run)
    r2, run2 = _reopen(opened, wip_mod.snapshot(opened["r"]))
    assert r2["k1_carried"] >= 1
    col = k1tab.column_id(r2, run2, k)
    e = r2["formview"]["k1065"][col]
    assert e["l:" + k1tab.line_key(line)] == 777                          # K-1 UT's correction
    assert e["a:" + key] == 1234.5 and e["au:" + key] == k1tab.line_key(stmt)   # the statement amount, under its line
    has_zz = any(l["box"] == "11" and l.get("code") == "ZZ" for l in k["lines"])
    assert e.get("sch11") is (False if has_zz else None)                  # 11 ZZ to Schedule 1 (unticked) - only when it has 11 ZZ
    assert not any(run2["state"].get(x) for x in k1tab.OLD_KEYS) and run2["state"]["carried"]
    assert run2["state"]["pticks"].get(f'{k["page"]}|a|{key}')            # the tick followed the line to its new id
    d = prep.build(run2, {}, runs.file_ids(run2), tab=k1tab.for_k1ut(r2, run2))     # K-1 UT shows it again
    rows = next(x for x in d["k1s"] if x["page"] == k["page"])["rows"]
    assert next(x for x in rows if x["id"] == line["lid"])["eff"] == 777
    assert any(x["kind"] == "add" and x["eff"] == 1234.5 and x["note"] == "from statement" for x in rows)
    # opened again: nothing carried twice, the tab keeps what it has
    r3, _ = _reopen(opened, wip_mod.snapshot(r2), "w3")
    assert r3["k1_carried"] == 0 and r3["formview"]["k1065"][col] == e


def test_the_tab_wins_over_older_work(opened):
    r, run = opened["r"], opened["run"]
    k, line, *_ = _older_work(run)
    col = k1tab.column_id(r, run, k)
    r.setdefault("formview", {})["k1065"] = {col: {"l:" + k1tab.line_key(line): 5}}
    r2, _ = _reopen(opened, wip_mod.snapshot(r))
    assert r2["formview"]["k1065"][col] == {"l:" + k1tab.line_key(line): 5}


def test_the_old_k1_work_file_is_read_once(opened):
    r, run = opened["r"], opened["run"]
    k, line, *_ = _older_work(run)
    snap = wip_mod.snapshot(r)
    old = snap.pop("k1w")                                                 # work saved before 2026-12-01: a file of its own
    wip_mod.save_k1(str(opened["folder"] / "1040 Ultimate WIP 2025 - Test.json"), old["files"], old["state"])
    r2, run2 = _reopen(opened, snap)
    assert r2["k1_carried"] >= 1 and run2["state"]["carried"]
    assert r2["formview"]["k1065"][k1tab.column_id(r2, run2, k)]["l:" + k1tab.line_key(line)] == 777


def test_lines_added_before_that_differ_are_flagged(opened):
    r = opened["r"]
    pkg = k1tab.package(r)
    assert pkg and k1tab.old_package_diff(r) == []                        # nothing added before
    r["k1"] = copy.deepcopy(pkg)
    assert k1tab.old_package_diff(r) == []                                # the same lines: nothing to say
    r["k1"]["rows"][0]["amt"] = (r["k1"]["rows"][0]["amt"] or 0) + 100
    diff = k1tab.old_package_diff(r)
    assert len(diff) == 1 and diff[0][1] - diff[0][2] == pytest.approx(100)
    st = runcheck.k1_status(r)
    assert st["diff"] == diff
