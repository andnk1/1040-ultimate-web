"""manual.py - documents typed by hand (Lady, 2026-12-02, BUILD_NOTES "Manual documents").

A person typing is the third way a document gets in, after the Python reader and the (coming) AI reader, and it lands in the
same form tabs, in the same row shape:

- "+ Add document" on a form tab (or "+ Add form" for a form type the client has no document of yet) makes a document with
  no file: the issuer, the EIN and the recipient (name, last 4 of the SSN) are asked; the app gives it an id (16 hex
  characters, like a file's fingerprint id, so everything keyed by document id works).
- It is kept in the work in progress: r["manual"] = [{id, family, issuer, ein, who, ssn4, lines, keep}], and its amounts are
  the tab's own corrections (r["formview"][family]["<id>#0"]) - the same place a read document's corrections go.
- At every Run check (and when the work is opened, and after each change) it joins the run's documents (inject): a document
  record like a read one ("Manual · no file — …" in the Document inventory), whose result is worked out from its column by
  the form's own "result again" step (core/formview.py FAMILIES redo) - so its amounts reach the Income and Deduction
  Summary under "per document", the UT data entry export and Verify return exactly like a read document's.
- K-1s are not typed here (the K-1 tab feeds K-1 UT / K-1 Detail through its own route), nor 1099-DA (Koinly carries it).

Duplicates: the same payer (EIN, else issuer name) and the same amount on two documents or on a Summary + line -> a
"possible duplicate" warning; a read document of the same form type and payer as a typed one -> an offer to replace the
typed one (when the client sends the PDF later and it is added with Add more documents…).
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime

# the form types that can be typed: (family, tab label, the boxes shown at once - the rest come from "+ line")
FORMS = [
    ("w2", "W2", ["b1", "b2"]),
    ("1098", "1098-M", ["b1"]),
    ("1098e", "1098-E", ["b1"]),
    ("1098t", "1098-T", ["b1", "b5"]),
    ("1095a", "1095-A", ["aptc"]),
    ("1099b", "1099-B", ["b8949:st:A:proceeds", "b8949:st:A:cost", "b8949:lt:D:proceeds", "b8949:lt:D:cost"]),
    ("1099div", "1099-DIV", ["div_1a", "div_1b", "fit"]),
    ("1099int", "1099-INT", ["int_1", "fit"]),
    ("1099misc", "1099-MISC", ["misc_3", "fit"]),
    ("1099nec", "1099-NEC", ["nec_1", "fit"]),
    ("1099oid", "1099-OID", ["oid_1", "fit"]),
    ("1099r", "1099-R", ["b1", "b2a", "b4", "code"]),
    ("1099sa", "1099-SA", ["b1", "b3"]),
    ("ssa", "SSA-1099", ["b5", "b6"]),
    ("k1065", "K-1 1065", []),            # a typed K-1 (core/k1tab.py typed_k1s): Part II at the top, box lines with "Add a line"
    ("k1120s", "K-1 1120-S", []),
]
K1_FAMILIES = {"k1065": "k1p", "k1120s": "k1s"}       # a typed K-1's tab -> the document family of a read K-1
LABEL = {f: lbl for f, lbl, _ in FORMS}
# the 1099s share one tab layout (every 1099 section): a typed 1099-INT offers only its own boxes in "+ line"
SECTIONS = {"1099int": ["1099-INT", "Withholding"], "1099div": ["1099-DIV", "Withholding"],
            "1099misc": ["1099-MISC", "Withholding"], "1099nec": ["1099-NEC", "Withholding"],
            "1099oid": ["1099-OID", "Withholding"],
            "1099b": ["1099-B by Form 8949 box", "§1256 contracts (Form 6781)", "Withholding"]}
FIRST = {f: keys for f, _, keys in FORMS}
TAG = "Manual · no file"


def _seed(family: str) -> dict:
    """The "read" result of a document with nothing typed yet - one empty form, so its tab has one column. The amounts come
    later from the column (core/formview.py effective_docs -> the form's result step)."""
    from core import parsers as P
    if family == "w2":
        p = dict(status="read", amounts={"w2": 0.0}, detail={"boxes": [{}]}, notes=[], checks=[], fit=0.0, page=None)
    elif family == "1098":
        p = P.m1098_result([{}])
    elif family == "1099r":
        p = P.r1099_result([{}], None)
    elif family == "1099sa":
        p = P.sa_result([{}])
    elif family == "1098e":
        p = P.e1098_result([{}], None)
    elif family == "ssa":
        p = P.ssa_result(0, 0, None, False)
    elif family == "1098t":
        p = P.t1098_result({}, [], False)
    elif family == "1095a":
        p = P.a1095_result(0, False)
    else:                                   # the 1099s: a brokerage-style statement (one column, every 1099 section)
        p = dict(reader="1099_statement", status="read", amounts={}, detail={}, notes=[], checks=[], fit=0.0, parts=[],
                 redo_inputs=dict(missing={}, boxes={}), page=None)
    return dict(p, status="read", manual=True)


def entries(r: dict) -> list:
    return [m for m in (r.get("manual") or []) if isinstance(m, dict) and m.get("family") in LABEL]


def name_of(m: dict) -> str:
    """The document's name: "Manual · no file — W2 ACME CORP"."""
    return f"{TAG} — {LABEL.get(m['family'], m['family'])} {m.get('issuer') or ''}".strip()


def all_lines(family: str) -> list:
    if family in K1_FAMILIES:                            # a typed K-1: every Part II item (its box lines come with "Add a line")
        from core import formview as F
        return [row["k"] for row in F.DEFS["k1"]["sections"][0]["rows"]]
    return _form_lines(family)


def _form_lines(family: str) -> list:
    """Every box of the form, shown in a typed document's column so it can all be typed there (Lady, 2026-12-02): the usual
    boxes first, then each fixed row of the form's tab (a 1099: only its own sections - SECTIONS). Repeatable lines (W-2
    box 12 / 14 / state / local, 1098 box 10) keep their own + on the row. A typed 1099-B shows Form 8949 boxes A-F."""
    from core import formview as F
    defn = F.DEFS[F.FAMILIES[family]["defn"]]
    only = SECTIONS.get(family)
    keys = list(FIRST[family])
    if family == "1099b":
        keys += [f"b8949:{t}:{b}:proceeds" for t, bs in (("st", "ABC"), ("lt", "DEF")) for b in bs]
    for sec in defn["sections"]:
        if (only and sec["title"] not in only) or sec.get("dyn"):
            continue
        keys += [row["k"] for row in sec["rows"] if not row.get("grp") and not row.get("optkey")]
    return list(dict.fromkeys(keys))


INFO = ("issuer", "ein", "who", "ssn4")          # the details typed at the top of the column


def doc(m: dict) -> dict:
    """One typed document as a document record, like the ones the document scan makes for files. A typed K-1 is a K-1
    document (route "k1v"): its amounts reach the Summary from the K-1 tab, as a read K-1's do."""
    if m["family"] in K1_FAMILIES:
        last4 = re.sub(r"\D", "", m.get("ssn4") or "")[-4:]
        return dict(file=name_of(m), name=name_of(m), path="manual:" + m["id"], ext="", size=0, pages=0, text="manual",
                    year=None, issuer=m.get("issuer") or "", ein=m.get("ein") or "", doc_type=LABEL[m["family"]].replace(" ", " (", 1) + ")",
                    family=K1_FAMILIES[m["family"]], forms=[], route="k1v", read="manual", note="Manual — typed by the preparer, no file",
                    ai_pages="", password=False, fp="", did=m["id"], tfp="", ssn4=[last4] if last4 else [], ssn4_first=[],
                    on_py=False, manual=True, parsed=dict(status="read", amounts={}, notes=[], checks=[]))
    last4 = re.sub(r"\D", "", m.get("ssn4") or "")[-4:]
    return dict(file=name_of(m), name=name_of(m), path="manual:" + m["id"], ext="", size=0, pages=0, text="manual", year=None,
                issuer=m.get("issuer") or "", ein=m.get("ein") or "", doc_type=LABEL[m["family"]], family=m["family"],
                forms=[], route="program", note="Manual — typed by the preparer, no file", ai_pages="", password=False,
                fp="", did=m["id"], tfp="", read="manual", parsed=_seed(m["family"]), ssn4=[last4] if last4 else [],
                ssn4_first=[], on_py=False, manual=True,
                lines=list(dict.fromkeys(all_lines(m["family"]) + list(m.get("lines") or []))),
                minfo={f: m.get(f) or "" for f in INFO})


def inject(r: dict) -> None:
    """The typed documents join the run's documents (again: a changed list replaces the old records)."""
    inv = r.get("inv")
    if not inv:
        return
    inv["docs"] = [d for d in inv["docs"] if not d.get("manual")] + [doc(m) for m in entries(r)]


# ---------------------------------------------------------------- the page's saves
def add(r: dict, family: str, issuer: str = "", ein: str = "", who: str = "", ssn4: str = "") -> dict:
    """A new typed document (the + in a form tab's band): an empty column with every box of the form; the issuer, EIN and
    recipient are typed at the top of the column (set_info). A W-2 / 1098 also keeps the names in its own boxes (the column
    header reads them there), the others show the issuer."""
    if family not in LABEL:
        raise ValueError(f"A {family} can't be typed here.")
    m = dict(id=uuid.uuid4().hex[:16], family=family, issuer=(issuer or "").strip(), ein=(ein or "").strip(),
             who=(who or "").strip(), ssn4=re.sub(r"\D", "", ssn4 or "")[-4:], lines=list(FIRST[family]), keep=[],
             added=datetime.now().strftime("%Y-%m-%d %H:%M"))
    r["manual"] = list(r.get("manual") or []) + [m]
    _head(r, m)
    inject(r)
    if family in K1_FAMILIES:                            # no K-1 PDF yet: an empty K-1 run for K-1 UT / K-1 Detail
        from core import k1tab
        k1tab.ensure_run(r)
    return m


def _head(r: dict, m: dict) -> None:
    """A W-2's details are its own boxes (c employer, b EIN, e employee, a SSN) and a 1098's its lender / borrower: they are
    kept in the column too, so the tab's header and the export read them as for a read document."""
    if m["family"] == "w2":
        head = dict(er=m.get("issuer"), ein=m.get("ein"), ee=m.get("who"), ssn=("XXX-XX-" + m["ssn4"]) if m.get("ssn4") else "")
    elif m["family"] == "1098":
        head = dict(ln=m.get("issuer"), br=m.get("who"))
    else:
        return
    if not isinstance(r.get("formview"), dict):
        r["formview"] = {}
    col = r["formview"].setdefault(m["family"], {}).setdefault(m["id"] + "#0", {})
    for k, v in head.items():
        if v:
            col[k] = v
        else:
            col.pop(k, None)


def set_info(r: dict, mid: str, field: str, value: str) -> None:
    """A detail typed at the top of a typed document's column: issuer, EIN, recipient name, SSN last 4."""
    if field not in INFO:
        return
    for m in entries(r):
        if m["id"] == mid:
            value = (value or "").strip()
            m[field] = re.sub(r"\D", "", value)[-4:] if field == "ssn4" else value
            _head(r, m)
    inject(r)


def remove(r: dict, mid: str) -> None:
    """A typed document goes, with its values."""
    m = next((m for m in entries(r) if m["id"] == mid), None)
    if not m:
        return
    r["manual"] = [x for x in r["manual"] if x.get("id") != mid]
    fam = (r.get("formview") or {}).get(m["family"])
    if isinstance(fam, dict):
        fam.pop(mid + "#0", None)
    inject(r)


def add_lines(r: dict, mid: str, keys: list) -> None:
    """Boxes chosen from "+ line": shown in the document's column from now on (empty until a value is typed)."""
    for m in entries(r):
        if m["id"] == mid:
            m["lines"] = list(dict.fromkeys(list(m.get("lines") or []) + [k for k in keys if isinstance(k, str) and k]))
    inject(r)


def keep_both(r: dict, mid: str, other: str) -> None:
    """The replace offer answered "Keep both": not asked again for that pair."""
    for m in entries(r):
        if m["id"] == mid:
            m["keep"] = list(dict.fromkeys(list(m.get("keep") or []) + [other]))


# ---------------------------------------------------------------- duplicates
def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def _payer(d: dict) -> tuple:
    """(EIN digits, issuer name) of a document - a W-2's employer / EIN from its boxes when the scan found no issuer."""
    p = d.get("parsed") or {}
    boxes = (p.get("detail") or {}).get("boxes")          # W-2 / 1098: a list of forms; some readers keep a dict here
    b0 = boxes[0] if isinstance(boxes, list) and boxes and isinstance(boxes[0], dict) else {}
    ein = re.sub(r"\D", "", d.get("ein") or b0.get("ein") or "")
    name = _norm(d.get("issuer") or b0.get("er") or b0.get("ln") or "")
    return ein, name


def _same_payer(a: dict, b: dict) -> bool:
    ea, na = _payer(a)
    eb, nb = _payer(b)
    if ea and eb:
        return ea == eb
    return bool(na and nb and (na == nb or na in nb or nb in na))


def _amount(d: dict) -> float:
    return round(sum(v for v in ((d.get("parsed") or {}).get("amounts") or {}).values() if isinstance(v, (int, float))), 2)


def checks(r: dict, docs: list, added_lines: list | None = None) -> dict:
    """What the page shows about typed documents (docs = the documents with the corrections worked in):
    replace = a read document of the same form type and payer as a typed one ([typed id, typed name, read id, read name]),
    dups = "possible duplicate" texts (same payer and same amount: typed vs any document, a Summary + line vs a document)."""
    man = [d for d in docs if d.get("manual")]
    read = [d for d in docs if not d.get("manual") and d.get("route") == "program"]
    keep = {m["id"]: set(m.get("keep") or []) for m in entries(r)}
    replace, dups = [], []
    for m in man:
        for d in read:
            if d.get("family") == m.get("family") and _same_payer(m, d) and d["did"] not in keep.get(m["did"], set()):
                replace.append([m["did"], m["file"], d["did"], d["file"]])
        amt = _amount(m)
        if not amt:
            continue
        for d in man + read:
            if d is m or (d.get("manual") and d["did"] < m["did"]):
                continue
            if _same_payer(m, d) and abs(_amount(d) - amt) < 1:
                dups.append(f"Possible duplicate: {m['file']} and {d['file']} — same payer, same amount ({amt:,.0f}).")
    for line in added_lines or []:                     # a Summary + line naming a document's payer, with its amount
        text, amt = _norm(line.get("doc") or ""), line.get("cy")
        if not text or not isinstance(amt, (int, float)) or not amt:
            continue
        for d in man + read:
            _, name = _payer(d)
            if name and len(name) > 3 and name in text and abs(_amount(d) - amt) < 1:
                dups.append(f"Possible duplicate: the Summary line \"{line.get('doc')}\" and {d['file']} — same payer, same "
                            f"amount ({amt:,.0f}). A document belongs on its form tab.")
    return dict(replace=replace, dups=dups)
