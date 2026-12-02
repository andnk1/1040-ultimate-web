"""test_manual.py - documents typed by hand (core/manual.py, Lady 2026-12-02, BUILD_NOTES "Manual documents").

A typed document lands in its form tab like a read one: one column, its amounts on the Income and Deduction Summary under
"per document", in the UT data entry export and the Document inventory ("Manual · no file"); kept in the work in progress
and back when the work is opened (with more documents picked too), never listed as a file not found; removed with its
values; possible duplicates and the "replace the typed one" offer. Made-up values, one Sample W-2 as the read document.
"""
from __future__ import annotations

import json

import pytest

import harness as h
from core import formexport, formview, manual, runcheck
import core.wip as wip_mod

W2 = h.SAMPLES / "Sample" / "1.2025 W2_sample.pdf"
R1099 = h.SAMPLES / "Sample" / "3. Anonymus_2025_FORM 1099-R (FIDELITY IRA)_sample.pdf"
FORM = dict(pyret="", karbon="", clientsum="", utscreens="", wip="")


@pytest.fixture()
def r(tmp_path):
    if not W2.is_file():
        pytest.skip("the Sample case isn't on this computer")
    return h.open_run(runcheck.run(dict(FORM), [str(W2)], work_dir=tmp_path / "w1"))


def _type(r, m, values):
    """What the preparer types into the typed document's column (the tab's corrections)."""
    if not isinstance(r.get("formview"), dict):
        r["formview"] = {}
    r["formview"].setdefault(m["family"], {}).setdefault(m["id"] + "#0", {}).update(values)


def _rows(r, text="Manual"):
    inc, ded = runcheck.summaries(r)
    return {(s["key"], x["doc"]): x for s in inc["sections"] + ded["sections"] for x in s["rows"] if text in (x.get("doc") or "")}


def test_every_form_type_gives_one_column(r):
    for fam, label, first in manual.FORMS:
        if fam in manual.K1_FAMILIES:                                 # a typed K-1 lives on the K-1 tab (test below)
            continue
        m = manual.add(r, fam, issuer="DEMO PAYER INC", ein="12-3456789", who="Jane Doe", ssn4="1234")
        d = next(d for d in r["inv"]["docs"] if d["did"] == m["id"])
        assert len(formview.doc_columns(d)) == 1, fam
        assert d["file"] == f"{manual.TAG} — {label} DEMO PAYER INC" and d["path"].startswith("manual:")
        col = next(c for c in formview.columns(r, [], fam) if c["id"] == m["id"] + "#0")
        assert col["manual"] and col["lines"][:len(first)] == first and col["ein"] == "12-3456789"
        assert set(col["lines"]) >= set(manual.all_lines(fam))                 # every box of the form, typed in the column
    tabs = {t["form"] for t in formview.tabs(r, [c for f in formview.FAMILIES for c in formview.columns(r, [], f)])}
    assert {f for f, _, _ in manual.FORMS} <= tabs                    # a tab for every form type


def test_amounts_reach_the_summary_and_the_export(r):
    w2 = manual.add(r, "w2", issuer="DEMO EMPLOYER", ein="98-7654321", who="Jane Doe", ssn4="1234")
    _type(r, w2, {"b1": 50000.0, "b2": 5000.0, "b12:D": 3000.0})
    b = manual.add(r, "1099b", issuer="DEMO BROKER")
    _type(r, b, {"b8949:st:A:proceeds": 1000.0, "b8949:st:A:cost": 800.0})
    div = manual.add(r, "1099div", issuer="DEMO FUND")
    _type(r, div, {"div_1a": 300.0, "div_1b": 200.0, "fit": 10.0})
    rows = _rows(r)
    w = next(x for (k, _), x in rows.items() if k == "w2")
    assert w["cy"] == 50000 and w["fit"] == 5000 and w["status"] == "read"
    st = next(x for (k, doc), x in rows.items() if k == "st" and "DEMO BROKER" in doc)
    assert st["cy"] == 200                                            # box A: the gain worked out from proceeds - cost
    assert next(x for (k, _), x in rows.items() if k == "dividends")["cy"] == 300
    exp = formexport.export_rows(r, "w2")
    mine = [x for x in exp if x[1] == w2["id"] + "#1"]
    assert ["W2", "98-7654321", "DEMO EMPLOYER", "XXX-XX-1234"] == [mine[0][0], mine[0][2], mine[0][3], mine[0][4]]
    assert ["12", "D", "3000.00", "Y"] in [x[5:9] for x in mine]
    inv = [x for x in runcheck.inventory_rows(r) if x["file"].startswith(manual.TAG)]
    assert len(inv) == 3


def test_kept_in_the_work_and_back_when_opened(r, tmp_path):
    m = manual.add(r, "1099int", issuer="DEMO BANK", ein="11-2223333")
    _type(r, m, {"int_1": 125.0})
    manual.add_lines(r, m["id"], ["int_8"])
    snap = wip_mod.snapshot(r)
    assert snap["manual"][0]["id"] == m["id"] and m["id"] not in snap["fps"]     # not a file: not in the files' id table
    wp = tmp_path / "1040 Ultimate WIP 2025 - Test.json"
    wp.write_text(json.dumps(snap, default=str), encoding="utf-8")
    docs = [str(W2)] + ([str(R1099)] if R1099.is_file() else [])       # opened with one more document picked (Add more documents…)
    r2 = h.open_run(runcheck.run(dict(FORM, wip=str(wp)), docs, work_dir=tmp_path / "w2"))
    d = next(d for d in r2["inv"]["docs"] if d.get("manual"))
    assert d["did"] == m["id"] and "int_8" in d["lines"] and d["lines"][:2] == ["int_1", "fit"]
    assert not r2.get("fps_kept")                                     # nothing reported as a file not found
    assert next(x for (k, _), x in _rows(r2).items() if k == "interest")["cy"] == 125


def test_removed_with_its_values(r):
    m = manual.add(r, "w2", issuer="DEMO EMPLOYER", who="Jane Doe")
    _type(r, m, {"b1": 1000.0})
    manual.remove(r, m["id"])
    assert not any(d.get("manual") for d in r["inv"]["docs"]) and m["id"] + "#0" not in r["formview"]["w2"]
    assert not _rows(r)


def test_duplicates_and_the_replace_offer(r):
    read = next(d for d in r["inv"]["docs"] if d.get("family") == "w2")
    ein = (read["parsed"]["detail"]["boxes"][0].get("ein") or "")
    m = manual.add(r, "w2", issuer="Somebody", ein=ein, who="Jane Doe")
    _type(r, m, {"b1": read["parsed"]["amounts"]["w2"]})
    out = manual.checks(r, formview.effective_docs(r), [])
    assert out["replace"] and out["replace"][0][0] == m["id"] and out["replace"][0][2] == read["did"]   # same EIN: offered
    assert any("Possible duplicate" in x for x in out["dups"])        # same payer, same amount
    manual.keep_both(r, m["id"], read["did"])
    assert not manual.checks(r, formview.effective_docs(r), [])["replace"]
    # a Summary + line naming a typed document's payer, with its amount
    m2 = manual.add(r, "1099int", issuer="Acme Savings Bank")
    _type(r, m2, {"int_1": 77.0})
    line = dict(doc="Acme Savings Bank interest", cy=77.0)
    assert any("Summary line" in x for x in manual.checks(r, formview.effective_docs(r), [line])["dups"])


def test_details_typed_in_the_column(r):
    m = manual.add(r, "w2")                                           # the + : an empty column, no details yet
    for f, v in (("issuer", "DEMO EMPLOYER"), ("ein", "98-7654321"), ("who", "Jane Doe"), ("ssn4", "XXX-XX-1234")):
        manual.set_info(r, m["id"], f, v)
    d = next(d for d in r["inv"]["docs"] if d["did"] == m["id"])
    assert d["issuer"] == "DEMO EMPLOYER" and d["minfo"]["ssn4"] == "1234" and d["ssn4"] == ["1234"]
    assert r["formview"]["w2"][m["id"] + "#0"] == dict(er="DEMO EMPLOYER", ein="98-7654321", ee="Jane Doe", ssn="XXX-XX-1234")
    manual.set_info(r, m["id"], "who", "")
    assert "ee" not in r["formview"]["w2"][m["id"] + "#0"]


def test_the_page_addresses(r):
    c = h.Client()
    j = c.post(f"/manual/{r['token']}/add", json={"family": "1099r", "issuer": "DEMO PLAN", "ssn4": "1234"}).get_json()
    assert j["ok"] and j["family"] == "1099r"
    mid = j["id"]
    c.post(f"/manual/{r['token']}/lines", json={"id": mid, "keys": ["b9b"]})
    assert "b9b" in r["manual"][0]["lines"]
    assert not c.post(f"/manual/{r['token']}/add", json={"family": "1099da", "issuer": "X"}).get_json()["ok"]   # Koinly's
    c.post(f"/manual/{r['token']}/remove", json={"id": mid})
    assert not r["manual"]


# ---------------------------------------------------------------- typed K-1s (the K-1 tab owns the list, 2026-12-02)
def test_typed_k1_reaches_every_k1_screen(r):
    from core import k1tab
    from core.k1v import prep, runs as k1runs
    m = manual.add(r, "k1065", issuer="DEMO PARTNERS LP", ein="12-3456789", who="Jane Doe", ssn4="1234")
    tok, run = runcheck.k1_run(r)
    assert run is not None and not run.get("k1s")                     # no K-1 PDF here: an empty K-1 run made for it
    col = m["id"] + "#0"
    c = next(c for c in k1tab.columns(r, []) if c["id"] == col)
    assert c["manual"] and c["name"] == "DEMO PARTNERS LP" and "G" in c["lines"]      # Part II open at the top
    _type(r, dict(m, family="k1065"), {"a:5": 120.0})                 # box 5 interest, with "Add a line"
    pkg = k1tab.package(r)                                            # the Summary's K-1 lines
    assert pkg and any(x.get("col") == col and x.get("amt") == 120 for x in pkg["rows"])
    d = prep.build(run, {"tp": "1234"}, k1runs.file_ids(run), tab=k1tab.for_k1ut(r, run))     # K-1 UT
    k = next(x for x in d["k1s"] if x.get("typed"))
    assert k["doc_id"] == m["id"] + "#1" and k["file"] == "Typed by hand (no file)"
    assert any(x["kind"] == "add" and x["eff"] == 120 for x in k["rows"])
    assert any(x[1] == m["id"] + "#1" for x in prep.export_rows(d)) or not k["ready"]          # the UT export, when Ready
    assert any(x.get("typed") for x in prep.for_check(run, k1tab.for_k1ut(r, run)))           # the K-1 entry check


def test_k1_work_saved_by_column_and_back(r, tmp_path):
    """The K-1 pages' saved keys follow the K-1 (its column id), not the run's numbers - and come back when the work opens."""
    from core import k1tab
    m = manual.add(r, "k1065", issuer="DEMO PARTNERS LP", ssn4="1234")
    _, run = runcheck.k1_run(r)
    page = k1tab.typed_k1s(r)[0]["page"]
    run["state"] = dict(run.get("state") or {}, pticks={f"{page}|i|0": True}, ut={str(page): "7"})
    snap = wip_mod.snapshot(r)
    assert snap["k1w"]["state"]["pticks"] == {f"c:{m['id']}#0|i|0": True} and snap["k1w"]["state"]["ut"] == {f"c:{m['id']}#0": "7"}
    wp = tmp_path / "1040 Ultimate WIP 2025 - Test.json"
    wp.write_text(json.dumps(snap, default=str), encoding="utf-8")
    r2 = h.open_run(runcheck.run(dict(FORM, wip=str(wp)), [str(W2)], work_dir=tmp_path / "w2"))
    _, run2 = runcheck.k1_run(r2)
    page2 = k1tab.typed_k1s(r2)[0]["page"]
    assert run2["state"]["pticks"] == {f"{page2}|i|0": True} and run2["state"]["ut"] == {str(page2): "7"}
