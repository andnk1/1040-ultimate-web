"""formexport.py - "Export for UT data entry" on the form tabs (W2, 1098-M, 1099-R, 1099-Comp ...): one CSV per form type, in the
same format as K-1 UT's export - the file the separate UT Data Entry app reads (design/ut_export_format.md, the contract).

Pending list 2026-11-05 item 2 (decided 2026-11-05: "one generic export CSV for any form type ... an export button in each
form tab"). Nothing new is read or typed for it: each form tab's columns, with the preparer's corrections worked in (the same
values the tab shows), are written out line by line, following the tab's own row list (core/formview.py DEFS) - so a box
added to a tab is exported without a change here.

Rules (written in design/ut_export_format.md, "Other forms"):
- one row per box with a value (an empty box, a 0 and an unticked check box are left out - UltraTax takes blank as 0);
- `doc_id` = the document's id `#` the form's number in the file (1, 2 ... - two W-2s in one PDF are #1 and #2);
- `recipient_id` = the last 4 of the SSN as XXX-XX-1234 (the W-2's own box a, else the first SSN found on the form pages);
- a brokerage statement is split by form (1099-INT / DIV / B / MISC / NEC / OID rows of the same doc_id);
- 1099-B: the totals by Form 8949 box (the firm's way, BUILD_NOTES "Consolidated statements"): proceeds 1d, cost 1e, market
  discount 1f, wash sale 1g with the 8949 box letter as the code; the gain is not exported - UltraTax works it out (lines
  are entered, never net amounts);
- no 1099-DA (Lady, 2026-12-01): digital assets go into UltraTax from the crypto report (Koinly), which includes and
  reconciles the 1099-DA - so no export on the 1099-DA tab, and a statement's Form 8949 boxes G-L are left out;
- `entry` is blank: there are no entry rules for these forms yet (K-1s only, core/k1v/ut_entry.py) - except the lines the bot
  can't type, which are `hand` with the reason (a term with no Form 8949 box printed; only the gain read).
"""
from __future__ import annotations

import csv
import io
import re

from core import formview as F
from core.k1v.prep import CSV_COLUMNS

# the form tab's family -> the `form` value in the CSV ("1099" family: the form comes from the section, SECTION_FORM)
FORM_NAMES = {"w2": "W2", "1098": "1098", "1099r": "1099-R", "1099sa": "1099-SA", "1098e": "1098-E", "ssa": "SSA-1099",
              "1098t": "1098-T", "1095a": "1095-A"}
SECTION_FORM = {"1099-INT": "1099-INT", "1099-OID": "1099-OID", "1099-DIV": "1099-DIV", "1099-MISC": "1099-MISC",
                "1099-NEC": "1099-NEC", "§1256 contracts (Form 6781)": "1099-B"}
B_BOX = {"proceeds": "1d", "cost": "1e", "md": "1f", "wash": "1g"}        # 1099-B box of each of a term's numbers
DA_8949 = set("GHIJKL")                     # Form 8949 boxes of digital assets (1099-DA): not exported - Koinly carries them
TERM_NAME = {"st": "Short-term", "lt": "Long-term", "und": "Term unknown"}
BOXES_8949 = set("ABCDEF")                                               # X = term not known: no such box in UltraTax
NO_BOX = "No Form 8949 box printed - the term only"
GAIN_ONLY = "Only the gain or (loss) was read - no proceeds / cost"


def _money(v) -> str:
    return f"{float(v):.2f}"


def _has(v) -> bool:
    """A value worth a row: not empty, not 0, not an unticked box."""
    if v is None or v is False or (isinstance(v, str) and not v.strip()):
        return False
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return abs(v) >= 0.005
    return True


def _amount(v, t: str) -> str:
    """The `amount` cell: money with cents, X for a ticked box, a text box as printed."""
    if t == "check":
        return "X"
    if t == "money":
        return _money(v)
    return str(v).strip()


def _last4(c: dict, eff: dict) -> str:
    """XXX-XX-1234: the W-2's own box a, else the first SSN found on the form's pages (the column's SSN line)."""
    own = re.sub(r"\D", "", str(eff.get("ssn") or ""))[-4:] if c["form"] == "w2" else ""
    if len(own) == 4:
        return "XXX-XX-" + own
    m = re.search(r"(\d{4})", (c.get("ssn") or [""])[0])
    return "XXX-XX-" + m.group(1) if m else ""


def _payer(c: dict, eff: dict) -> tuple:
    """(payer EIN, payer name) as read: the W-2's box b / c, the 1098's lender, else the issuer the document scan found."""
    if c["form"] == "w2":
        return str(eff.get("ein") or "").strip(), str(eff.get("er") or "").strip()
    if c["form"] == "1098":
        return c.get("ein") or "", str(eff.get("ln") or "").strip()
    return c.get("ein") or "", c.get("issuer") or ""            # (an EIN only for a typed document: the readers keep none)


def _withholding_form(c: dict, eff: dict) -> str:
    """Which form a 1099 column's federal withholding (box 4) goes on: the form the reader read (an IRS-layout MISC / NEC,
    a bank 1099-INT), else - a brokerage statement - the first form on it with an amount."""
    how = c.get("reader") or ""
    if how.endswith("misc"):
        return "1099-MISC"
    if how.endswith("nec"):
        return "1099-NEC"
    if how == "1099int_rows":
        return "1099-INT"
    for prefix, form in (("div_", "1099-DIV"), ("int_", "1099-INT"), ("b", "1099-B"), ("misc_", "1099-MISC"),
                         ("nec_", "1099-NEC"), ("oid_", "1099-OID")):
        if any(k.startswith(prefix) and _has(v) for k, v in eff.items() if k != "fit"):
            return form
    return "1099-DIV"


def _b_rows(eff: dict) -> list:
    """1099-B lines: per Form 8949 box (b8949:<term>:<box>:<number>) its proceeds / cost / market discount / wash sale, the
    box letter as the code; a term with no box printed: its totals (b:<term>:<number>), to type by hand. The gain goes only
    when nothing else was read (by hand). Boxes G-L (digital assets) are left out: Koinly's report carries them."""
    out = []
    for t in F.TERMS:
        boxes = {}
        for k, v in eff.items():
            m = re.fullmatch(rf"b8949:{t}:(\w+):(\w+)", k)
            if m:
                boxes.setdefault(m.group(1), {})[m.group(2)] = v
        groups = sorted(boxes.items()) or ([("", {f: eff.get(f"b:{t}:{f}") for f in F.B_FIELDS})]
                                           if any(_has(eff.get(f"b:{t}:{f}")) for f in F.B_FIELDS) else [])
        for box, nums in groups:
            if box in DA_8949:
                continue
            hand = "" if box else NO_BOX
            valid = ("Y" if box in BOXES_8949 else "N") if box else ""
            where = f"{TERM_NAME[t]}" + (f", Form 8949 box {box}" if box else "")
            lines = [(B_BOX[f], nums.get(f), F.B_LABELS[f]) for f in B_BOX if _has(nums.get(f))]
            if not any(b in ("1d", "1e") for b, *_ in lines) and _has(nums.get("gain")):
                lines.append(("gain", nums["gain"], F.B_LABELS["gain"]))
                hand = GAIN_ONLY
            out += [dict(form="1099-B", box=b, code=box, amount=_money(v), valid=valid, entry="hand" if hand else "",
                         why=hand, note=f"{where} - {label}") for b, v, label in lines]
    return out


def _dyn_rows(sec: dict, eff: dict, form: str) -> list:
    """The rows of a repeatable group (W-2 box 12 / 14 / state / local, 1098 box 10): one per key found."""
    out = []
    for k, v in eff.items():
        if not k.startswith(sec["dyn"]) or not _has(v):
            continue
        rest = k[len(sec["dyn"]):]
        kind = sec.get("kind")
        if kind == "code12":                     # W-2 box 12: the code, checked against the IRS code list
            out.append(dict(form=form, box="12", code=rest, amount=_money(v), valid="Y" if rest in F.W2_12 else "N",
                            note=F.W2_12.get(rest, "")))
        elif kind == "label":                    # W-2 box 14 / 1098 box 10: the description as printed
            out.append(dict(form=form, box=sec["box"], code="", amount=_money(v), valid="", note=rest))
        elif kind in ("state", "local"):         # st:<state>:<box> / lc:<locality>:<box>
            where, _, box = rest.rpartition(":")
            label = (sec.get("pair") or {}).get(box) or ("State ID number" if box == "15" else "")
            out.append(dict(form=form, box=box, code="" if where == "-" else where,
                            amount=_money(v) if box != "15" else str(v).strip(), valid="", note=label))
    return out


def column_rows(c: dict, eff: dict) -> list:
    """One form tab column (its values with the corrections worked in) -> its export lines, in the tab's row order."""
    defn = F.DEFS[F.FAMILIES[c["form"]]["defn"]]
    out = []
    for sec in defn["sections"]:
        form = SECTION_FORM.get(sec["title"], FORM_NAMES.get(c["form"], ""))
        if sec.get("kind") == "b8949":
            out += _b_rows(eff)
            continue
        if sec.get("dyn"):
            out += _dyn_rows(sec, eff, form)
            continue
        for row in sec["rows"]:
            v = eff.get(row["k"])
            if row["k"].startswith("b:") or not _has(v):     # 1099-B totals: with their 8949 boxes (_b_rows)
                continue
            if row["k"] == "fit" and defn is F.DEFS["1099"]:
                form = _withholding_form(c, eff)
            out.append(dict(form=form, box=row["box"], code="", amount=_amount(v, row["t"]), valid="", note=row["label"]))
    return out


def export_rows(r: dict, family: str, order: list | None = None) -> list:
    """Every form of that type the client has, one column each (the tab's order), as CSV rows (CSV_COLUMNS)."""
    edits = (r.get("formview") or {}).get(family) or {}
    out = []
    for c in F.columns(r, order or [], family):
        eff = F.effective(c["parsed"], edits.get(c["id"]))
        c = dict(c, reader=((_doc(r, c) or {}).get("parsed") or {}).get("reader"))
        did, _, i = c["id"].rpartition("#")
        head = [did + "#" + str(int(i) + 1), *_payer(c, eff), _last4(c, eff)]
        for x in column_rows(c, eff):
            out.append([x["form"], head[0], head[1], head[2], head[3], x["box"], x["code"], x["amount"], x["valid"],
                        x.get("entry", ""), x.get("why", ""), x["note"]])
    return out


def _doc(r: dict, c: dict) -> dict | None:
    did = c["id"].rpartition("#")[0]
    return next((d for d in r["inv"]["docs"] if d.get("did") == did), None)


def export_csv(r: dict, family: str, order: list | None = None) -> bytes:
    buf = io.StringIO(newline="")
    w = csv.writer(buf)
    w.writerow(CSV_COLUMNS)
    w.writerows(export_rows(r, family, order))
    return buf.getvalue().encode("utf-8")


def can_export(family: str) -> bool:
    """A form tab with a reader (not the K-1 tabs: K-1 UT has their export; not 1099-G / K / 5498: no reader yet; not 1099-DA:
    Koinly's report carries digital assets - Lady, 2026-12-01)."""
    return family in F.FAMILIES and family != "1099da"
