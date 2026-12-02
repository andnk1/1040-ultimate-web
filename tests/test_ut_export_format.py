"""test_ut_export_format.py - the UT data entry export matches its written format (design\\ut_export_format.md).

The format document is the contract with the separate UT Data Entry app. This test reads the document's two tables (the
columns, the Part II items) and checks every row the export writes against them and against "Rules per column".
Exports checked: a made-up K-1 (always) and the K-1 test samples (when tests\\samples\\K-1_Sample is on this computer); the
form tabs' export (2026-12-01, core\\formexport.py) on made-up forms (always) and on every form type of the Sample client.
"""
from __future__ import annotations

import collections
import csv
import io
import re
from pathlib import Path

import pytest

import harness as h
from core import formexport, formview
from core.k1v import prep, runs, ut_entry

FORMAT = h.APP_DIR / "design" / "ut_export_format.md"


# ---------------------------------------------------------------- what the document says
def _table(title: str) -> list[list[str]]:
    """The rows of the markdown table under the heading `## <title>` (first cell without its `backticks`)."""
    text = FORMAT.read_text(encoding="utf-8")
    part = re.split(r"\n#+ ", text.split(f"## {title}\n", 1)[1], maxsplit=1)[0]       # up to the next heading
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in part.splitlines() if line.strip().startswith("|")]
    return [[r[0].strip("`")] + r[1:] for r in rows[2:]]          # skip the header and the |---| line


COLUMNS = [r[0] for r in _table("Columns")]
ITEMS = {r[0]: r[1] for r in _table("Part II items (K-1 1065)")}   # item -> its entry (bot / hand)
FORMS = {f.strip() for r in _table("Forms") for f in r[1].split(",")}          # the form tabs' `form` values
CODES = {(r[0], b.strip()): r[3].startswith("Y") for r in _table("Codes") for b in r[1].split(",")}   # (form, box) -> Y / N?
TEXT = {(r[0], r[1]) for r in _table("Text boxes")}                             # (form, box) whose amount is text


def test_document_and_code_agree_on_the_columns():
    assert COLUMNS == prep.CSV_COLUMNS, "design\\ut_export_format.md and core\\k1v\\prep.py list different columns"


# ---------------------------------------------------------------- the rules, row by row
def check_export(data: bytes) -> list[dict]:
    """Reads an export the way UT Data Entry does and checks every row against the rules. Returns the rows."""
    rows = list(csv.reader(io.StringIO(data.decode("utf-8"))))
    assert rows and rows[0] == COLUMNS, "rule 1: the header row"
    out = [dict(zip(COLUMNS, r)) for r in rows[1:]]
    who = collections.defaultdict(set)
    for n, x in enumerate(out, start=2):
        where = f"row {n} ({x['box']} {x['code']})"
        assert len(rows[n - 1]) == len(COLUMNS), f"{where}: wrong number of fields"
        k1 = x["form"] == "1065"
        assert k1 or x["form"] in FORMS, f"{where}: rule 2 - form {x['form']!r}"
        assert re.fullmatch(r"[0-9a-f]{16}(~\w+)?#\d+", x["doc_id"]), f"{where}: rule 3 - doc_id {x['doc_id']!r}"
        if k1 and x["box"] in ITEMS:                                      # a Part II item
            assert x["code"] == "" and x["valid_in_ut"] == "", f"{where}: rule 5"
            if x["box"].startswith("K1_"):
                assert re.fullmatch(r"-?\d+\.\d\d", x["amount"]) and float(x["amount"]) != 0, f"{where}: rule 5 - K1 amount"
            if x["entry"]:
                assert x["entry"] == ITEMS[x["box"]], f"{where}: rule 7 - {x['box']} is {ITEMS[x['box']]}"
        else:                                                             # a box line
            assert re.fullmatch(r"\d+[A-Za-z]?", x["box"]) or (not k1 and x["box"] == "gain"), f"{where}: rule 4 - box {x['box']!r}"
            assert (x["amount"] == "X" or re.fullmatch(r"-?\d+\.\d\d", x["amount"])
                    or ((x["form"], x["box"]) in TEXT and x["amount"])), f"{where}: rule 6 - amount {x['amount']!r}"
            if not k1:                                                    # a form tab: Y / N only for a code-list box
                if x["code"]:
                    assert (x["form"], x["box"]) in CODES, f"{where}: a code on a box the table Codes doesn't list"
                if x["code"] and CODES[(x["form"], x["box"])]:
                    assert x["valid_in_ut"] in ("Y", "N"), f"{where}: rule 6 - valid_in_ut"
                else:
                    assert x["valid_in_ut"] == "", f"{where}: rule 6 - valid_in_ut blank"
            elif x["code"]:
                assert x["valid_in_ut"] in ("Y", "N"), f"{where}: rule 6 - valid_in_ut"
            else:
                assert x["valid_in_ut"] == "", f"{where}: rule 6 - no code, valid_in_ut blank"
        assert x["entry"] in ("bot", "hand", ""), f"{where}: rule 7"
        if x["entry"] == "hand":
            assert x["entry_reason"], f"{where}: rule 7 - a hand row says why"
        if x["entry"] == "bot":
            assert x["entry_reason"] == "", f"{where}: rule 7 - a bot row has no reason"
        who[x["doc_id"]].add((x["payer_ein"], x["payer_name"], x["recipient_id"]))
    for doc_id, v in who.items():
        assert len(v) == 1, f"rule 8: {doc_id} has different payer / recipient values"
    return out


# ---------------------------------------------------------------- a made-up K-1 (no client data)
def _k(page, **kw):
    lines = [("1", None, 1500.0), ("5", None, 100.0), ("11", "ZZ", -40.0), ("20", "A", 63.0), ("13", "AE", 12.0)]
    k = dict(page=page, form="1065", year=2025, name="DEMO, LP", ein="12-3456789", E="XXX-XX-1234", amended=False,
             G="Limited", H1="Domestic", M="No",
             lines=[dict(box=b, code=c, amt=a, stmt=False, check=False, key=b + (c or "")) for b, c, a in lines], **kw)
    return prep.assign_lids(k)


def test_made_up_k1_export_matches_the_format():
    k = _k(3, K1={"Nonrecourse": [80.0, 67.0], "Qualified nonrecourse financing": [0.0, 0.0], "Recourse": [5.0, 12.5]})
    rows = prep._rows_tab(k, k, {}, {})
    data = dict(k1s=[dict(ready=True, doc_id="0123456789abcdef#3", ein=k["ein"], name=k["name"], E=k["E"],
                          rows=ut_entry.decide(rows))])
    out = check_export(prep.export_csv(data))
    boxes = [x["box"] for x in out]
    assert "K1_nonrecourse" in boxes and "K1_recourse" in boxes and "K1_qualified" not in boxes    # a 0 is left out
    assert boxes.index("K1_nonrecourse") < boxes.index("1")                                        # items before box lines
    assert any(x["payer_name"] == "DEMO, LP" for x in out)                                         # a comma survives (quoted)


# ---------------------------------------------------------------- the K-1 test samples (local only)
def test_sample_k1s_export_matches_the_format():
    src = h.SAMPLES / "K-1_Sample"
    files = sorted(p for p in src.glob("*") if p.suffix.lower() == ".pdf") if src.is_dir() else []
    if not files:
        pytest.skip("tests\\samples\\K-1_Sample isn't on this computer")
    tok, problems, _ = runs.make_run([(str(p), p.name) for p in files])
    run = runs.RUNS[tok]
    # box E of the samples ends in the same 4 digits: that is the taxpayer, so the K-1s can be Ready
    last4 = collections.Counter(re.sub(r"\D", "", k.get("E") or "")[-4:] for k in run["k1s"]).most_common(1)[0][0]
    data = prep.build(run, {"tp": last4}, runs.file_ids(run))
    out = check_export(prep.export_csv(data))
    assert data["ready"] and out, "no Ready K-1 in the samples - nothing was checked"
    assert {x["doc_id"] for x in out} == {k["doc_id"] for k in data["k1s"] if k["ready"]}       # every Ready K-1, nothing else


# ---------------------------------------------------------------- the form tabs' export (made-up forms, no client data)
def _csv(cols: list) -> bytes:
    """Made-up form tab columns [(form tab, values, reader)] -> the export, the way formexport.export_rows writes it."""
    buf = io.StringIO(newline="")
    w = csv.writer(buf)
    w.writerow(prep.CSV_COLUMNS)
    for i, (fam, eff, reader) in enumerate(cols):
        c = dict(form=fam, id=f"{i:016x}#0", issuer="DEMO BROKER, INC", ssn=["***-**-1234"], reader=reader)
        for x in formexport.column_rows(c, eff):
            w.writerow([x["form"], f"{i:016x}#1", "", "DEMO BROKER, INC", "XXX-XX-1234", x["box"], x["code"], x["amount"],
                        x["valid"], x.get("entry", ""), x.get("why", ""), x["note"]])
    return buf.getvalue().encode("utf-8")


def test_made_up_forms_export_matches_the_format():
    w2 = {"b1": 50000.0, "b2": 6000.0, "b12:D": 3000.0, "b12:ZZ": 1.0, "b13ret": True, "b14:NY-PFL": 25.5,
          "st:NY:15": "12-345", "st:NY:16": 50000.0, "st:NY:17": 2500.0, "lc:NYC:18": 50000.0, "b3": 0}
    stmt = {"int_1": 12.0, "div_1a": 100.0, "fit": 4.0, "s1256_11": -50.0,
            "b8949:st:A:proceeds": 1000.0, "b8949:st:A:cost": 900.0, "b8949:st:A:gain": 100.0,
            "b:lt:proceeds": 500.0, "b:lt:cost": 400.0, "b:lt:gain": 100.0,                   # long-term: no 8949 box printed
            "b8949:st:G:proceeds": 70.0, "b8949:st:G:gain": 7.0}                              # 1099-DA box G: Koinly carries it
    r = {"b1": 1000.0, "b2a": 1000.0, "code": "7", "ira": True, "td": False}
    out = check_export(_csv([("w2", w2, None), ("composite", stmt, "1099_statement"), ("1099r", r, None),
                             ("1098", {"b1": 900.0, "b3": "01/02/2020", "b10:Real estate taxes": 300.0}, None)]))
    got = {(x["form"], x["box"], x["code"]): x for x in out}
    assert got[("W2", "12", "D")]["valid_in_ut"] == "Y" and got[("W2", "12", "ZZ")]["valid_in_ut"] == "N"
    assert ("W2", "3", "") not in got                                                 # a 0 is left out
    assert got[("W2", "16", "NY")]["amount"] == "50000.00" and got[("W2", "13", "")]["amount"] == "X"
    assert got[("1099-B", "1d", "A")]["amount"] == "1000.00" and ("1099-B", "gain", "A") not in got   # UT works out the gain
    assert got[("1099-B", "1d", "")]["entry"] == "hand"                               # a term with no 8949 box: by hand
    assert not any(x["code"] == "G" or x["form"] == "1099-DA" for x in out)          # no 1099-DA (Koinly's report has it)
    stmt_gain = {"b8949:lt:D:gain": 50.0}                                             # only the gain read: by hand
    assert check_export(_csv([("composite", stmt_gain, "1099_statement")]))[0]["entry"] == "hand"
    assert not formexport.can_export("1099da")
    assert got[("1099-DIV", "4", "")]["amount"] == "4.00"                             # withholding: the statement's first form
    assert got[("1099-B", "11", "")]["amount"] == "-50.00"
    assert {x["amount"] for x in out if x["form"] == "1099-R" and x["box"] == "7"} == {"7", "X"}   # the code, IRA/SEP/SIMPLE


def test_sample_form_tabs_export_matches_the_format(tmp_path):
    case = h.SAMPLES / "Sample"
    if not (case / h.KEY_NAME).exists():
        pytest.skip("the Sample case isn't on this computer")
    from core import runcheck
    roles = h.load_key(case / h.KEY_NAME)["roles"]
    docs = [str(case / n) for n, x in roles.items() if x == "Document" and (case / n).is_file()]
    r = h.open_run(runcheck.run(dict(pyret="", karbon="", clientsum="", utscreens="", wip=""), docs, work_dir=tmp_path))
    fams = sorted({d.get("family") for d in r["inv"]["docs"] if formexport.can_export(d.get("family"))})
    assert "w2" in fams
    for fam in fams:
        assert check_export(formexport.export_csv(r, fam)), f"{fam}: nothing exported"
    # a correction typed on the W2 tab is what goes out
    col = formview.columns(r, [], "w2")[0]
    r["formview"] = {"w2": {col["id"]: {"b1": 12345.67}}}
    out = check_export(formexport.export_csv(r, "w2"))
    did = col["id"].rpartition("#")[0]
    assert [x["amount"] for x in out if x["doc_id"] == did + "#1" and x["box"] == "1"] == ["12345.67"]
