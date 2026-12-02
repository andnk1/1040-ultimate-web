"""test_recon.py - the Reconciliation Summary (Excel, core/recon.py; Lady 2026-11-25).

- the seven tabs in Lady's order; the file name "Reconciliation Summary <year> - <client>.xlsx";
- Notes = the structure only (headings, sections, empty lines) - nothing from the app;
- Income Summary / Document Summary = the same cells as the Income and Deduction Summary (Excel)'s two sheets;
- K-1 Summary: one column per K-1 (+ Total), its box lines, the tab's corrections worked in, no comments;
- Schedule E: this year only, one column per property;
- into the client folder when the app may write there, else a download.
"""
from __future__ import annotations

import io

import pytest
from openpyxl import load_workbook

import harness as h

CASE = h.SAMPLES / "Sample"
TABS = ["Notes", "Document Summary", "Income Summary", "Client Info", "Schedule C", "Schedule E", "K-1 Summary"]


@pytest.fixture(scope="module")
def run():
    if not (CASE / h.KEY_NAME).exists():
        pytest.skip("the Sample case isn't on this computer")
    return h.open_run(h.run_case(CASE, h.load_key(CASE / h.KEY_NAME)["roles"]))


def _book(run):
    j = h.page("POST", f"/recon/{run['token']}/save", {})["body"]
    f = h.page("GET", j["download"])
    assert f["kind"] == "file" and f["filename"] == j["file"]
    return f["filename"], load_workbook(io.BytesIO(f["body"]))


def _cells(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]


def test_tabs_and_name(run):
    name, wb = _book(run)
    assert name.startswith("Reconciliation Summary 2025 - ") and name.endswith(".xlsx")
    assert wb.sheetnames == TABS


def test_notes_is_the_structure_only(run):
    _, wb = _book(run)
    text = [str(v) for row in _cells(wb["Notes"]) for v in row if v not in (None, "", "☐", "✓")]
    for want in ("Entity Type:", "Tax Year:", "Preparer:", "Reviewer:", "Questions", "Documents needed",
                 "Prep comments & notes", "Reviewer comments", "Answer / Notes / Document Links"):
        assert any(want in t for t in text), want
    # nothing from the app: no client name, no year value, no document
    assert not any("2025" in t or ".pdf" in t for t in text)


def test_income_and_documents_same_as_before(run):
    from core import runcheck
    from core.excel import income_xlsx
    _, wb = _book(run)
    inc, ded = runcheck.summaries(run)
    old = load_workbook(io.BytesIO(income_xlsx(inc, run.get("client") or "Client", ded, runcheck.inventory_export(run))))
    assert _cells(wb["Income Summary"]) == _cells(old["Income Summary"])
    assert _cells(wb["Document Summary"]) == _cells(old["Documents"])


def test_k1_summary_one_column_per_k1(run):
    from core import k1tab
    _, wb = _book(run)
    rows = _cells(wb["K-1 Summary"])
    head = next(r for r in rows if r and r[0] == "Box")
    assert head[1] == "Description" and head[-1] == "Total" and len([x for x in head[2:-1] if x]) == 3
    box1 = next(r for r in rows if r and r[0] == "1")
    assert -24634.0 in box1
    # a correction on the K-1 tab is in the sheet
    cols = [c for c in k1tab.columns(run, []) if c["form"] == "k1065"]
    c = next(c for c in cols if "l:1|0" in c["parsed"])
    run.setdefault("formview", {})["k1065"] = {c["id"]: {"l:1|0": -20000.0}}
    try:
        rows = _cells(_book(run)[1]["K-1 Summary"])
        assert -20000.0 in next(r for r in rows if r and r[0] == "1")
    finally:
        run["formview"]["k1065"] = {}


def test_schedule_e_this_year(run):
    _, wb = _book(run)
    rows = _cells(wb["Schedule E"])
    assert rows[0][0] == "Schedule E — this year"
    assert not any("Last year" in str(v) or "PY" == v for r in rows for v in r)


def test_folder_or_download(run, tmp_path):
    run["places"] = [tmp_path.as_posix() + "/"]
    run["wip_path"], old = (tmp_path / "1040 Ultimate WIP test.json").as_posix(), run.get("wip_path")
    try:
        j = h.page("POST", f"/recon/{run['token']}/save", {})["body"]
        assert "download" not in j and (tmp_path / j["saved"].rsplit("/", 1)[-1]).is_file()
    finally:
        run["places"], run["wip_path"] = [], old
