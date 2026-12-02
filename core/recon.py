"""recon.py - the Reconciliation Summary (Excel): one workbook for the reviewer (Lady, for her boss, 2026-11-24/25).

Tabs, in this order:
    Notes             the structure only, to be filled in Excel (nothing from the app): heading block, Questions, Documents
                      needed, Prep comments & notes (reminders, notes for reviewer, notes for next year), Reviewer comments
    Document Summary  the Document inventory (Verified, file, issuer, type, read, amount, line, note, AI) - core/excel.py
    Income Summary    the Income and Deduction Summary with its comments - core/excel.py (the same sheet as before)
    Client Info       the Karbon Summary (question, answer, ✓) and the Client Summary items (✓) - only those
    Schedule C        each business: this year's lines (no last year), its ✓, a comment line when there is one
    Schedule E        each property one column: this year's lines, its ✓, its notes / source line
    K-1 Summary       one column per K-1 with its box lines, like the K-1 tab - the data only, no comments

The file: "Reconciliation Summary <year> - <client>.xlsx", written into the client folder when the app may write there,
otherwise downloaded (web/py/pages/summary.py recon_save).
"""
from __future__ import annotations

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from .excel import NUMFMT, documents_sheet, income_sheet

F = "Arial"
NORM, BOLD, SMALL = Font(name=F, size=10), Font(name=F, size=10, bold=True), Font(name=F, size=9, color="555555")
HEAD, HEAD_FILL = Font(name=F, size=10, bold=True, color="FFFFFF"), PatternFill("solid", fgColor="003366")
TITLE = Font(name=F, size=12, bold=True, color="003366")
SEC_FILL, OK_FILL = PatternFill("solid", fgColor="D9D9D9"), PatternFill("solid", fgColor="E6F4EA")
THIN = Border(bottom=Side(style="thin", color="9AA3B2"))
WRAP = Alignment(vertical="top", wrap_text=True)


def recon_xlsx(r: dict, inc: dict, ded: dict, docs: list, k1_cols: list, client: str = "") -> bytes:
    """The workbook. r = the run; inc / ded = the summaries; docs = the inventory rows (runcheck.inventory_export);
    k1_cols = the K-1 tab's columns (core/k1tab.py columns)."""
    wb = Workbook()
    notes_sheet(wb.active)
    documents_sheet(wb, docs, "Document Summary")
    income_sheet(wb.create_sheet("Income Summary"), inc, client, ded)
    client_info_sheet(wb.create_sheet("Client Info"), r)
    schedule_c_sheet(wb.create_sheet("Schedule C"), r)
    schedule_e_sheet(wb.create_sheet("Schedule E"), r)
    k1_sheet(wb.create_sheet("K-1 Summary"), r, k1_cols)
    bio = BytesIO()
    wb.save(bio)
    return bio.getvalue()


def _head(ws, row: int, values: list) -> None:
    for c, v in enumerate(values, 1):
        cell = ws.cell(row=row, column=c, value=v)
        cell.font, cell.fill = HEAD, HEAD_FILL
        cell.alignment = Alignment(horizontal="left" if c <= 2 else "right", vertical="top", wrap_text=True)


def _put(ws, row: int, values: list, money_from: int = 99, font=NORM, fill=None) -> None:
    """One row: text up to column money_from - 1, amounts from there on."""
    for c, v in enumerate(values, 1):
        cell = ws.cell(row=row, column=c, value=v)
        cell.font, cell.border, cell.alignment = font, THIN, WRAP
        if c >= money_from and isinstance(v, (int, float)) and not isinstance(v, bool):
            cell.number_format = NUMFMT
        if fill:
            cell.fill = fill


# ---------------------------------------------------------------- Notes: the structure only (filled in Excel)
NOTES_HEAD = ["Entity Type:", "Tax Year:", "Accounting Method:", "Preparer:", "Reviewer:", "Date:"]
NOTES_SECTIONS = [                         # (section title, [(sub-heading, its note in italics, right-hand column)], empty rows)
    ("Questions", [("Question", "(check off when cleared)", "Answer / Notes / Document Links")], 8),
    ("Documents needed", [("Document", "(check off when received)", "Notes")], 6),
    ("Prep comments & notes", [("Reminders for prep & self-review", "(check off when cleared)", ""),
                               ("Notes for reviewer", "(notes that do not require further action or answers)", ""),
                               ("Notes for next year", "(check off when posted & pinned in Karbon Timeline)", "")], 4),
    ("Reviewer comments", [("", "", "")], 10),
]


def notes_sheet(ws) -> None:
    """Lady's notes page, as a blank form: the heading block (labels only), then each section with its column headings and
    empty lines - a ✓ column on the left, the item, the answer / notes column on the right."""
    ws.title = "Notes"
    row = 1
    for label in NOTES_HEAD:
        ws.cell(row=row, column=2, value=label).font = BOLD
        ws.cell(row=row, column=2).alignment = Alignment(horizontal="right")
        ws.cell(row=row, column=3).border = THIN
        row += 1
    for title, subs, empty in NOTES_SECTIONS:
        row += 1
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
        cell = ws.cell(row=row, column=1, value=title)
        cell.font, cell.fill, cell.alignment = Font(name=F, size=12, bold=True), SEC_FILL, Alignment(horizontal="center")
        row += 1
        for name, note, right in subs:
            if name or note or right:
                ws.cell(row=row, column=1, value="✓").font = BOLD
                c = ws.cell(row=row, column=2, value=(name + "  " + note).strip())
                c.font = Font(name=F, size=10, bold=True, italic=not name)
                ws.cell(row=row, column=3, value=right).font = BOLD
                row += 1
            for _ in range(empty):
                ws.cell(row=row, column=1, value="☐").font = NORM
                for col in (2, 3):
                    ws.cell(row=row, column=col).border = THIN
                    ws.cell(row=row, column=col).alignment = WRAP
                row += 1
    for col, w in zip("ABCD", (5, 70, 70, 4)):
        ws.column_dimensions[col].width = w


# ---------------------------------------------------------------- Client Info: Karbon Summary + Client Summary
def client_info_sheet(ws, r: dict) -> None:
    marks = r.get("marks") or {}
    ws["A1"] = "Karbon Summary"
    ws["A1"].font = TITLE
    k = r.get("karbon") or {}
    row = 3
    if not k:
        _put(ws, row, ["", 'No Karbon "Client Request Summary" among the documents.'])
        row += 1
    elif k.get("error"):
        _put(ws, row, ["", f"Couldn't read the Karbon organizer: {k['error']}"])
        row += 1
    else:
        _head(ws, row, ["✓", "Question", "Answer"])
        row += 1
        for i, q in enumerate(k.get("shown") or []):          # the questions answered other than "No" (as on the Summary)
            ok = bool(marks.get(f"k{i}"))
            _put(ws, row, ["✓" if ok else "", q.get("question"), q.get("answer")], fill=OK_FILL if ok else None)
            row += 1
        _put(ws, row, ["", f"{len(k.get('shown') or [])} of {len(k.get('questions') or [])} questions"], font=SMALL)
        row += 1
    row += 1
    ws.cell(row=row, column=1, value="Client Summary").font = TITLE
    row += 2
    cs = r.get("clientsum") or {}
    if not cs:
        _put(ws, row, ["", "No client summary picked."])
    elif cs.get("error"):
        _put(ws, row, ["", f"Couldn't read the client summary: {cs['error']}"])
    else:
        _head(ws, row, ["✓", "Item", ""])
        row += 1
        for i, x in enumerate(cs.get("items") or []):
            ok = bool(marks.get(f"cl{i}"))
            _put(ws, row, ["✓" if ok else "", x.get("title") or x.get("text"), x.get("text") if x.get("title") else ""],
                 fill=OK_FILL if ok else None)
            row += 1
    for col, w in zip("ABC", (5, 60, 80)):
        ws.column_dimensions[col].width = w


# ---------------------------------------------------------------- Schedule C: each business, this year only
def schedule_c_sheet(ws, r: dict) -> None:
    from .py_return import SCHC_LINES
    marks = r.get("marks") or {}
    ws["A1"] = "Schedule C — this year"
    ws["A1"].font = TITLE
    row = 3
    biz = [b for b in r.get("schc") or [] if b.get("name") or b.get("py") or b.get("cy") or b.get("final") or b.get("pl")]   # every business in the box
    if not biz:
        _put(ws, row, ["", "No Schedule C business."])
    for i, b in enumerate(biz):
        name = b.get("name") or ((b.get("pl") or {}).get("company")) or f"Business {i + 1}"
        ok = bool(marks.get("schc|" + name))
        ws.cell(row=row, column=1, value=name).font = BOLD
        row += 1
        _head(ws, row, ["Line", "Description", "This year"])
        row += 1
        final = b.get("final") or {}
        if b.get("total_only"):                               # "Enter total only": just the net profit / (loss)
            _put(ws, row, ["Total", "Net profit (loss) — total only", _num((b.get("totals") or {}).get("31"))], money_from=3)
            row += 1
        else:
            for k, label in SCHC_LINES.items():
                v = final.get(k)
                if v in (None, "", 0):
                    continue
                _put(ws, row, [k, label, _num(v)], money_from=3, font=BOLD if k in ("7", "28", "29", "31") else NORM)
                row += 1
        _put(ws, row, ["", "Reviewed ✓", "✓" if ok else ""], fill=OK_FILL if ok else None)
        row += 1
        if b.get("note") or b.get("notes"):                   # a comment line, when the business has one
            _put(ws, row, ["", "Comment", b.get("note") or b.get("notes")])
            row += 1
        row += 1
    for col, w in zip("ABC", (8, 52, 16)):
        ws.column_dimensions[col].width = w


# ---------------------------------------------------------------- Schedule E: each property one column, this year only
def schedule_e_sheet(ws, r: dict) -> None:
    from .py_return import SCHE_LINES
    marks = r.get("marks") or {}
    ws["A1"] = "Schedule E — this year"
    ws["A1"].font = TITLE
    props = [(j, p) for j, p in enumerate(r.get("sche") or []) if not p.get("placeholder")]   # every property in the box (blank = nothing typed this year)
    if not props:
        _put(ws, 3, ["", "No Schedule E property."])
        return
    _head(ws, 3, ["Line", "Description"] + [p.get("name") or f"Property {j + 1}" for j, p in props])
    row = 4
    info = [("Type", lambda p: (p.get("info") or {}).get("type")),
            ("Fair rental days", lambda p: (p.get("info") or {}).get("fair_days")),
            ("Personal use days", lambda p: (p.get("info") or {}).get("personal_days"))]
    for label, f in info:
        _put(ws, row, ["", label] + [f(p) for _, p in props])
        row += 1
    for k, label in SCHE_LINES.items():
        vals = []
        for _, p in props:
            if k in ("20", "21"):
                vals.append(_num((p.get("totals") or {}).get(k)))
            else:
                vals.append(_num((p.get("cy") or {}).get(k)))
        _put(ws, row, [k, label] + vals, money_from=3, font=BOLD if k in ("20", "21") else NORM)
        row += 1
    ok = [bool(marks.get("sche|" + (p.get("name") or f"Property {j + 1}"))) for j, p in props]
    _put(ws, row, ["", "Reviewed ✓"] + ["✓" if x else "" for x in ok])
    for c, x in enumerate(ok, 3):
        if x:
            ws.cell(row=row, column=c).fill = OK_FILL
    row += 1
    if any(p.get("notes") or (p.get("info") or {}).get("source") for _, p in props):
        _put(ws, row, ["", "Notes / source"] + ["; ".join(x for x in (p.get("notes"), (p.get("info") or {}).get("source")) if x)
                                                for _, p in props])
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 6, 40
    for c in range(3, 3 + len(props)):
        ws.column_dimensions[ws.cell(row=3, column=c).column_letter].width = 22


# ---------------------------------------------------------------- K-1 Summary: one column per K-1, data only
def k1_sheet(ws, r: dict, cols: list) -> None:
    """Like the K-1 tab: one column per K-1 (its corrections worked in, k1tab.corrected), Part II then the box lines in box
    order with their code and description, a Total column for the amounts. No comments. 1065 first, then 1120-S."""
    ws["A1"] = "K-1 Summary"
    ws["A1"].font = TITLE
    if not cols:
        _put(ws, 3, ["", "No K-1 read."])
        return
    row = 3
    for form, label in (("k1065", "K-1 1065"), ("k1120s", "K-1 1120-S")):
        fc = [c for c in cols if c["form"] == form]
        if fc:
            row = _k1_table(ws, r, form, label, fc, row) + 2
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 7, 46
    for c in range(3, 4 + max(len([c for c in cols if c["form"] == f]) for f in ("k1065", "k1120s"))):
        ws.column_dimensions[ws.cell(row=1, column=c).column_letter].width = 16


PART2 = [("G", "G", "General / limited partner"), ("H1", "H1", "Domestic / foreign partner"),
         ("J:Profit:b", "J", "Profit share — beginning %"), ("J:Profit:e", "J", "Profit share — ending %"),
         ("J:Loss:b", "J", "Loss share — beginning %"), ("J:Loss:e", "J", "Loss share — ending %"),
         ("J:Capital:b", "J", "Capital share — beginning %"), ("J:Capital:e", "J", "Capital share — ending %"),
         ("K1:Nonrecourse", "K", "Liabilities, ending — nonrecourse"),
         ("K1:Qualified nonrecourse financing", "K", "Liabilities, ending — qualified nonrecourse financing"),
         ("K1:Recourse", "K", "Liabilities, ending — recourse"), ("L:b", "L", "Capital account — beginning"),
         ("L:e", "L", "Capital account — ending"), ("M", "M", "Contributed property with a built-in gain (loss)"),
         ("N:b", "N", "Net unrecognized section 704(c) gain (loss) — beginning"),
         ("N:e", "N", "Net unrecognized section 704(c) gain (loss) — ending")]


def _k1_table(ws, r: dict, form: str, label: str, fc: list, row: int) -> int:
    from . import k1tab
    from .k1v.k1_rules import ORDER
    from .k1v.prep import split_key
    run = k1tab._run_of(r)
    by_page = {k["page"]: k for k in (run or {}).get("k1s") or []}
    edits = (r.get("formview") or {}).get(form) or {}
    vals = [k1tab.flatten(k1tab.corrected(by_page[c["k1page"]], edits.get(c["id"]))) for c in fc]
    ws.cell(row=row, column=1, value=label).font = BOLD
    row += 1
    heads = [(c.get("name") or c["file"].rsplit(".", 1)[0]) + (f" ({c['num']})" if c.get("of", 1) > 1 else "") for c in fc]
    _head(ws, row, ["Box", "Description"] + heads + ["Total"])
    row += 1
    _put(ws, row, ["", "EIN"] + [c.get("ein") or "" for c in fc], font=SMALL)
    row += 1
    _put(ws, row, ["", "Document"] + [c["file"] for c in fc], font=SMALL)
    row += 1
    for key, box, desc in PART2:
        line = [v.get(key) for v in vals]
        if all(x in (None, "") for x in line):
            continue
        _put(ws, row, [box, desc] + line, money_from=99 if box == "J" else 3)      # (J: the percent as read, not money)
        row += 1
    codes = k1tab.codes(form)
    keys = {k for v in vals for k in v if k.startswith("l:")}
    ob = lambda b: ORDER.index(b) if b in ORDER else 999

    def rank(k):
        box, code = split_key(k[2:].split("|")[0])
        return (ob(box), code, k)
    for key in sorted(keys, key=rank):
        box, code = split_key(key[2:].split("|")[0])
        code = code.split("~")[0]
        hit = next((d for c, d in codes["codes"].get(box, []) if c == code), None)
        desc = (code + " " if code else "") + (hit or codes["boxes"].get(box) or f"Box {box}")
        line = [("X" if v.get(key) is True else v.get(key)) for v in vals]
        nums = [x for x in line if isinstance(x, (int, float)) and not isinstance(x, bool)]
        _put(ws, row, [box, desc] + line + [round(sum(nums), 2) if nums else None], money_from=3)
        row += 1
    return row


def _num(v):
    if v is None or v == "":
        return None
    try:
        return round(float(str(v).replace(",", "").replace("$", "")), 2)
    except ValueError:
        return None
