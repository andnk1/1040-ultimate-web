"""test_k1tab.py - the K-1 tabs of the Document inventory (brief 2026-11-24, step 1; core/k1tab.py).

- every K-1 is one column (a PDF with several K-1s: one column each), on the tab of its form, 8 per tab;
- a K-1 flattened to the grid's rows and corrected with nothing gives back the K-1 as read;
- a correction on the tab gives the same K-1 summary (core/k1v/k1_summary.py build_summary) as the same correction made the old
  way (K-1 UT's box correction, its added statement line) - one calculation, not two;
- Part II corrections, a checkbox unticked, 11 S term, 11 ZZ to Schedule E;
- the Summary page draws the K-1 tab.
"""
from __future__ import annotations

import copy

import pytest

import harness as h
from core import k1tab
from core.k1v import prep
from core.k1v.k1_summary import build_summary

SAMPLE = h.SAMPLES / "Sample"
K1S = h.SAMPLES / "K-1_Sample"


def _k1(page=1, lines=None, **kw):
    """A made-up K-1 (no client data)."""
    k = dict(page=page, form="1065", year=2025, name="DEMO PARTNERS LP", ein="12-3456789", E="XXX-XX-1234", G="Limited",
             H1="Domestic", J={"Profit": [1.5, 1.25], "Loss": [1.5, 1.25], "Capital": [2.0, 1.75]},
             K1={"Nonrecourse": [0.0, 100.0], "Qualified nonrecourse financing": [0.0, 0.0], "Recourse": [0.0, 0.0]},
             L={"Beginning capital account": 1000.0, "Ending capital account": 900.0}, M="No", N=None,
             lines=lines if lines is not None else [
                 dict(box="1", code=None, amt=-500.0, stmt=False, check=False, raw="-500"),
                 dict(box="5", code=None, amt=40.0, stmt=False, check=False, raw="40"),
                 dict(box="11", code="S", amt=300.0, stmt=False, check=False, raw="S 300"),
                 dict(box="11", code="ZZ", amt=25.0, stmt=False, check=False, raw="ZZ 25"),
                 dict(box="16", code=None, amt=None, stmt=False, check=True, raw=""),
                 dict(box="20", code="AJ", amt=None, stmt=True, check=False, raw="AJ * STMT")])
    k.update(kw)
    return prep.assign_lids(k)


def test_flatten_and_nothing_corrected():
    k = _k1()
    p = k1tab.flatten(k)
    assert p["l:1|0"] == -500.0 and p["l:16|0"] is True and p["s:20AJ|0"] == 1
    assert p["s11:11S|0"] == "" and p["sch11"] is True                         # 11 ZZ: Schedule E as read (ticked)
    assert p["J:Profit:e"] == 1.25 and p["K1:Nonrecourse"] == 100.0 and p["L:e"] == 900.0 and p["G"] == "Limited"
    assert k1tab.corrected(k, {}) is k and k1tab.corrected(k, None) is k


def test_correction_same_as_k1_ut_box_correction():
    k = _k1()
    tab = build_summary([k1tab.corrected(k, {"l:5|0": 75.0})])
    old = build_summary(prep.apply_corr([copy.deepcopy(k)], {"1|5|0": "75"}))
    assert tab == old
    kc = k1tab.corrected(k, {"l:5|0": 75.0})
    line = next(l for l in kc["lines"] if l["box"] == "5")
    assert line["amt"] == 75.0 and line["read"] == 40.0
    assert next(l for l in k["lines"] if l["box"] == "5")["amt"] == 40.0          # the K-1 as read is never changed


def test_statement_line_same_as_k1_ut_added_line():
    k = _k1()
    tab = k1tab.corrected(k, {"a:20Z": 210.0, "au:20Z": "20AJ|0"})
    old = prep.merge_manual([copy.deepcopy(k)], {"1": [["20Z", "210"]]})[0]
    assert build_summary([tab]) == build_summary([old])
    assert not any(l["box"] == "20" and l.get("amt") is None for l in tab["lines"])  # the "see statement" line it answered goes
    assert any(l["box"] == "20" and l.get("code") == "Z" and l["amt"] == 210.0 for l in tab["lines"])


def test_terms_schedule_e_checkbox_and_part2():
    k = _k1()
    kc = k1tab.corrected(k, {"s11:11S|0": "LT", "sch11": False, "l:16|0": False, "G": "General", "J:Profit:e": 2.5,
                             "K1:Recourse": 50.0, "L:e": 950.0})
    assert next(l for l in kc["lines"] if l.get("code") == "S")["s11"] == "LT"
    assert next(l for l in kc["lines"] if l.get("code") == "ZZ")["sch1"] is True
    assert not any(l["box"] == "16" for l in kc["lines"])
    assert kc["G"] == "General" and kc["J"]["Profit"] == [1.5, 2.5] and kc["K1"]["Recourse"] == [0.0, 50.0]
    assert kc["L"]["Ending capital account"] == 950.0
    # the same 11 S / 11 ZZ answers given the old way (K-1 Verification's flags) -> the same summary
    old = prep.merge_manual([copy.deepcopy(k)], {}, {"1|0": "LT"})[0]
    for l in old["lines"]:
        if l.get("code") == "ZZ":
            l["sch1"] = True
    assert build_summary([k1tab.corrected(k, {"s11:11S|0": "LT", "sch11": False})]) == build_summary([old])
    # "goes to Schedule E" ticked (as read) = no Schedule 1 flag - the summary of the K-1 as read
    assert not any(l.get("sch1") for l in k1tab.corrected(k, {"sch11": True})["lines"])


def _run(case, add_k1=False):
    if not case.is_dir():
        pytest.skip(f"{case.name} isn't on this computer")
    key = case / h.KEY_NAME
    roles = h.load_key(key)["roles"] if key.exists() else h.guess_roles(case)
    return h.open_run(h.run_case(case, roles, add_k1=add_k1))


def test_sample_columns_and_tab():
    from core import runcheck
    r = _run(SAMPLE)
    inc, ded = runcheck.summaries(r)
    fv = runcheck.form_view_data(r, inc, runcheck.inventory_rows(r), ded)
    cols = [c for c in fv["cols"] if c["defn"] == "k1"]
    assert len(cols) == 3 and all(c["form"] == "k1065" for c in cols)
    tabs = [t for t in fv["tabs"] if t["defn"] == "k1"]
    assert [t["label"] for t in tabs] == ["K-1 1065", "K-1 1120-S"] and tabs[0]["n"] == 3 and tabs[1]["n"] == 0   # always both
    labels = [t["label"] for t in fv["tabs"]]
    assert labels.index("K-1 1065") > labels.index("1099-SA")                     # alphabetical after the 1099s
    assert fv["k1"]["token"] and "20" in fv["k1"]["codes"]["k1065"]["codes"]
    page = h.page("GET", f"/summary/{r['token']}")["body"]
    assert '"defn": "k1"' in page or '"defn":"k1"' in page


def test_k1_sample_eight_per_tab():
    from core import runcheck
    r = _run(K1S)
    inc, ded = runcheck.summaries(r)
    fv = runcheck.form_view_data(r, inc, runcheck.inventory_rows(r), ded)
    tabs = [t for t in fv["tabs"] if t["defn"] == "k1"]
    assert [t["n"] for t in tabs] == [8, 8, 8, 8, 0]                              # + the empty K-1 1120-S tab (always shown)
    cols = [c for c in fv["cols"] if c["defn"] == "k1"]
    assert len({c["id"] for c in cols}) == 32                                    # one column per K-1, ids distinct
    many = [c for c in cols if c["of"] > 1]
    assert many and all(c["num"][-1].isalpha() for c in many)                    # several K-1s in one PDF: #13a, #13b ...


def test_two_added_lines_with_the_same_code():
    """A second statement line with the same code (2026-11-25: the code + amount pair makes a new line each time) is its own
    line (a:20Z~2), and both count."""
    k = _k1()
    kc = k1tab.corrected(k, {"a:20Z": 100.0, "au:20Z": "20AJ|0", "a:20Z~2": 50.0, "au:20Z~2": "20AJ|0"})
    z = [l for l in kc["lines"] if l["box"] == "20" and l.get("code") == "Z"]
    assert sorted(l["amt"] for l in z) == [50.0, 100.0] and len({l["lid"] for l in z}) == 2
    old = prep.merge_manual([copy.deepcopy(k)], {"1": [["20Z", "100"], ["20Z", "50"]]})[0]
    assert build_summary([kc]) == build_summary([old])
