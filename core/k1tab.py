"""k1tab.py - the K-1 tabs of the Document inventory: K-1 1065 and K-1 1120-S (brief 2026-11-24, K-1s as documents).

A K-1 is a document like any other: one column per K-1 (a PDF with several K-1s = one column each), built on the form-tab grid
(core/formview.py, static/forms.js). The K-1s themselves are read by the K-1 section (core/k1v: the K-1 run of this client);
this file only turns each K-1 into the grid's rows and back.

    columns(r, order)   every K-1 of the client -> one column each {id, form, defn, path, file, num, page, ssn, parsed, ...}
    flatten(k)          one K-1 as read -> {row key: value}
    corrected(k, e)     one K-1 with the preparer's corrections e = {row key: value} worked in - the K-1 the rest of the
                        program uses (the Income Summary from step 2, K-1 UT from step 3, K-1 Verification from step 4)
    dup_choice(...)     the "Count / Don't count" answers in the form the copy check (core/k1v/prep.py find_copies) reads
    package(r)          the K-1 lines for the Income Summary, worked out from the tab's corrected K-1s on every drawing
                        (step 2) - the same package "Add to Income Summary" made, by the same code (core/k1v/handoff.py)

Row keys (a line's key is its id without the page: box + code | which one, e.g. "20AJ|0" = the first 20 AJ line):
    G, H1, M                     Part II text items
    J:<Profit|Loss|Capital>:b|e  Part II J, beginning / ending percent
    K1:<liability type>          Part II K, ending liabilities (Nonrecourse / Qualified nonrecourse financing / Recourse)
    L:b, L:e                     Part II L, beginning / ending capital account
    N:b, N:e                     Part II N, beginning / ending
    l:<key>                      a line read with an amount (a checkbox line: True)
    s:<key>                      a "see statement" line read with no amount
    a:<box><code>                a line added by the preparer (its amount); au:<box><code> = the "see statement" line it
                                 sits under ("" or none = a free line, "Add a line"); a second line with the same code
                                 gets "~2", "~3" … (a:20Z~2)
    s11:<key>                    box 11 code S: "ST" / "LT" (Short-term / Long-term; "" = not chosen)
    sch11                        box 11 code ZZ goes to Schedule E: True (ticked - as read, the usual case) / False = Schedule 1
                                 (2026-12-01: before, the tick did the opposite of its label)
    dup                          a copy of the same partnership with other amounts: "count" / "skip"
Corrections are kept apart (r["formview"]["k1065" | "k1120s"][<column id>]), like every form tab; the K-1 as read is never
changed.
"""
from __future__ import annotations

import copy
import re

from core.k1v import k1_codes
from core.k1v.k1_rules import ORDER
from core.k1v.prep import CHECK_BOXES, find_copies, split_key

FORM_KEY = {"1065": "k1065", "1120-S": "k1120s"}            # the K-1 form -> its tab
LABELS = {"k1065": "K-1 1065", "k1120s": "K-1 1120-S"}
J_NAMES = ("Profit", "Loss", "Capital")
K1_NAMES = ("Nonrecourse", "Qualified nonrecourse financing", "Recourse")


def line_key(l: dict) -> str:
    """A line's key in the grid: its id without the page ("1001|20AX|0" -> "20AX|0")."""
    lid = l.get("lid") or ""
    return lid.split("|", 1)[1] if "|" in lid else (l["box"] + (l.get("code") or "") + "|0")


def _pair(v):
    return v if isinstance(v, (list, tuple)) and len(v) == 2 else None


def flatten(k: dict) -> dict:
    """One K-1 as read -> {row key: value}. Lines printed as zero are left out (as on K-1 UT); a checkbox line is True."""
    p: dict = {}
    for f in ("G", "H1", "M"):
        if k.get(f):
            p[f] = k[f]
    J = k.get("J") or {}
    for n in J_NAMES:
        v = _pair(J.get(n))
        if v:
            p[f"J:{n}:b"], p[f"J:{n}:e"] = v
    K = k.get("K1") or {}
    for n in K1_NAMES:
        v = _pair(K.get(n))
        if v:
            p[f"K1:{n}"] = v[1]
    L = k.get("L") or {}
    for side, name in (("b", "Beginning capital account"), ("e", "Ending capital account")):
        if L.get(name) is not None:
            p[f"L:{side}"] = L[name]
    N = _pair(k.get("N"))
    if N:
        p["N:b"], p["N:e"] = N
    one_065 = k.get("form") == "1065"
    for l in k.get("lines") or []:
        key = line_key(l)
        if l.get("check"):
            p["l:" + key] = True
        elif l.get("amt") is None:
            p["s:" + key] = 1
        elif l["amt"] != 0:
            p["l:" + key] = l["amt"]
        if one_065 and l["box"] == "11" and l.get("code") == "S" and not l.get("check"):
            p["s11:" + key] = ""
    if one_065 and any(l["box"] == "11" and l.get("code") == "ZZ" for l in k.get("lines") or []):
        p["sch11"] = True                                     # as read: Schedule E (unticked = Schedule 1)
    return p


def _num(v):
    if v is None or v == "" or isinstance(v, bool):
        return None
    try:
        return float(str(v).replace(",", "").replace("$", ""))
    except ValueError:
        return None


def corrected(k: dict, e: dict | None) -> dict:
    """One K-1 with the corrections worked in, as if the program had read them: Part II values, line amounts (the amount
    read kept in "read"), a checkbox unticked = the line goes, lines added (each like a statement amount; the "see statement"
    line it sits under goes), the 11 S term, 11 ZZ to Schedule E. No corrections = the K-1 as read."""
    if not e:
        return k
    k = copy.deepcopy(k)
    for f in ("G", "H1", "M"):
        if f in e:
            k[f] = e[f] or ""
    for n in J_NAMES:
        for i, side in enumerate("be"):
            if f"J:{n}:{side}" in e:
                v = list(_pair((k.get("J") or {}).get(n)) or [None, None])
                v[i] = _num(e[f"J:{n}:{side}"])
                k.setdefault("J", {})[n] = v
    for n in K1_NAMES:
        if f"K1:{n}" in e:
            v = list(_pair((k.get("K1") or {}).get(n)) or [0.0, 0.0])
            v[1] = _num(e[f"K1:{n}"]) or 0.0
            k.setdefault("K1", {})[n] = v
    for side, name in (("b", "Beginning capital account"), ("e", "Ending capital account")):
        if f"L:{side}" in e:
            k.setdefault("L", {})[name] = _num(e[f"L:{side}"])
    for i, side in enumerate("be"):
        if f"N:{side}" in e:
            v = list(_pair(k.get("N")) or [None, None])
            v[i] = _num(e[f"N:{side}"])
            k["N"] = v
    under = {v for kk, v in e.items() if kk.startswith("au:") and v and _num(e.get("a:" + kk[3:])) is not None}
    lines = []
    for l in k.get("lines") or []:
        key = line_key(l)
        if l.get("check"):
            if e.get("l:" + key) is False:
                continue
        elif l.get("amt") is None:
            if key in under:                                  # the statement's amount was added under it
                continue
        elif "l:" + key in e and _num(e["l:" + key]) is not None:
            l["read"], l["amt"] = l["amt"], _num(e["l:" + key])
        if l["box"] == "11" and l.get("code") == "S" and e.get("s11:" + key) in ("ST", "LT"):
            l["s11"] = e["s11:" + key]
        if l["box"] == "11" and l.get("code") == "ZZ" and e.get("sch11") is False:    # unticked "goes to Schedule E" = Schedule 1
            l["sch1"] = True
        lines.append(l)
    for kk, v in e.items():                                   # lines added by the preparer
        if not kk.startswith("a:") or _num(v) is None:
            continue
        box, code = split_key(kk[2:].split("~")[0])
        lines.append(dict(box=box, code=code or None, amt=_num(v), stmt=True, check=False, raw="added in the K-1 tab",
                          key=box + code, manual=True, lid=f"{k['page']}|{kk[2:]}|a"))
    ob = lambda b: ORDER.index(b) if b in ORDER else 999
    k["lines"] = [l for _, l in sorted(enumerate(lines), key=lambda t: (ob(t[1]["box"]), t[0]))]
    return k


# ---------------------------------------------------------------- the K-1 tab owns the list of K-1s (Lady, 2026-12-02)
# The K-1s of the client = the ones the K-1 reader read (the K-1 run, core/k1v/runs.py: one per PDF page) + the ones typed by
# hand on the K-1 tabs (core/manual.py). Every screen asks all_k1s for the list: the tab's columns, the Summary's K-1 lines
# (package), K-1 UT and its export, K-1 Detail, the copy check and the K-1 entry check. The reader only reads the PDFs.
# A typed K-1 has no file, so it gets a run number past the run's files: 900001, 901001 ... (page // 1000 = 900 + n).
TYPED_FROM = 900_000
FAMILY_FORM = {"k1065": "1065", "k1120s": "1120-S"}            # a typed K-1's tab -> its form


def typed_k1s(r: dict) -> list:
    """The K-1s typed by hand, as K-1 records like the reader's (lines added with the tab's "Add a line")."""
    from core import manual
    from core.k1v import prep
    out = []
    for i, m in enumerate(e for e in manual.entries(r) if e["family"] in FAMILY_FORM):
        k = dict(page=TYPED_FROM + 1000 * i + 1, form=FAMILY_FORM[m["family"]], year=r.get("cy_year"),
                 name=m.get("issuer") or "", ein=m.get("ein") or "", E=("XXX-XX-" + m["ssn4"]) if m.get("ssn4") else "",
                 amended=False, final=False, lines=[], warnings=[], typed=True, mid=m["id"])
        out.append(prep.assign_lids(k))
    return out


def all_k1s(r: dict | None, run: dict | None) -> list:
    """Every K-1 of the client: read (the K-1 run) + typed by hand - as read / typed, the tab's corrections not worked in."""
    return list((run or {}).get("k1s") or []) + (typed_k1s(r) if r else [])


def ensure_run(r: dict, state: dict | None = None) -> None:
    """A typed K-1 with no K-1 PDF at all: an empty K-1 run, so K-1 UT and K-1 Detail have somewhere to open (state = the
    K-1 pages' saved work, when the work in progress is opened)."""
    if r.get("k1v_token") or not typed_k1s(r):
        return
    from core.k1v import runs as k1runs
    tok, _, _ = k1runs.make_run([], state=state)
    k1runs.set_owner(tok, r["token"])
    r["k1v_token"] = tok


def corrected_all(r: dict, run: dict) -> list:
    """Every K-1 with its tab's corrections worked in (each from the tab of its form)."""
    fv = r.get("formview") or {}
    return [corrected(k, (fv.get(FORM_KEY.get(k.get("form"), "k1065")) or {}).get(column_id(r, run, k))) for k in all_k1s(r, run)]


def dup_choice(k1s: list, edits_by_page: dict) -> dict:
    """{page: "count" | "skip"} from the tab's "Count / Don't count" rows, as find_copies reads it."""
    return {str(p): e["dup"] for p, e in edits_by_page.items() if (e or {}).get("dup") in ("count", "skip")}


def column_id(r: dict, run: dict, k: dict) -> str:
    """A K-1's column id: the fingerprint id of its document + "#" + its page in the PDF ("" when its file isn't a document
    of the run)."""
    if k.get("typed"):                                       # typed by hand: the typed document's id
        return k["mid"] + "#0"
    files = run.get("files") or []
    fi = k["page"] // 1000
    if fi >= len(files):
        return ""
    d = next((d for d in r["inv"]["docs"] if d["path"] == files[fi][0]), None)
    return f"{d['did']}#{k['page'] % 1000}" if d else ""


def package(r: dict) -> dict | None:
    """The K-1 lines of the Income Summary (brief 2026-11-24, step 2): every Form 1065 K-1 with its corrections from the
    K-1 1065 tab, the copies that don't count left out (the tab's Count / Don't count), through the same steps "Add to
    Income Summary" used: build_summary (core/k1v/k1_summary.py) then build_package (core/k1v/handoff.py) - so the rows and
    their keys ("k1|<EIN>|<line>") are the same as the package's. Each row also gets "col" = its K-1's column on the tab
    (the Summary's link "change it on the K-1 1065 tab"). None = no 1065 K-1 read. Worked out again on every drawing, so a
    change on the tab shows at once - nothing to add, nothing that goes stale."""
    from core.k1v import handoff, runs as k1runs
    from core.k1v.k1_summary import build_summary
    run = _run_of(r)
    if not run or not all_k1s(r, run):
        return None
    edits = (r.get("formview") or {}).get("k1065") or {}
    ks, col = [], {}
    for k in all_k1s(r, run):
        if k.get("form") not in handoff.FORMS:
            continue
        cid = column_id(r, run, k)
        col[k["page"]] = cid
        ks.append(corrected(k, edits.get(cid)))
    choice = {str(p): (edits.get(c) or {}).get("dup") for p, c in col.items() if (edits.get(c) or {}).get("dup") in ("count", "skip")}
    marks = find_copies(ks, choice)                         # copies found on the corrected K-1s (read + typed; 2026-12-02)
    ks = [k for k in ks if (marks.get(k["page"]) or {}).get("counted", True)]
    if not ks:
        return None
    pkg = handoff.build_package(ks, {}, build_summary(ks), [n for _, n in run["files"]], "", k1runs.file_ids(run))
    for x in pkg["rows"]:
        x["col"] = col.get(x.get("page"), "")
    return pkg


def for_k1ut(r: dict, run: dict, form: str = "k1065") -> dict:
    """What K-1 UT shows from this tab (step 3: K-1 UT is read-only for numbers): {"edits": {page: the tab's corrections},
    "cols": {page: column id}, "verified": [column ids ticked Verified]} - see core/k1v/prep.py build."""
    edits = (r.get("formview") or {}).get(form) or {}
    ks = all_k1s(r, run)
    cols = {k["page"]: column_id(r, run, k) for k in ks}
    marks = r.get("marks") or {}
    return dict(edits={p: edits.get(c) or {} for p, c in cols.items() if c}, cols=cols, k1s=ks,
                verified=[c for c in cols.values() if c and marks.get("k1ver|" + c)])


# ---------------------------------------------------------------- older K-1 work -> the K-1 tab, once (step 5, 2026-12-01)
# Before the K-1 tab, a K-1's numbers were changed on the K-1 pages and kept in the K-1 run's state (the old K-1 work file):
OLD_KEYS = ("pcorr", "plines", "stmt", "stmtDone", "s11s", "sch11", "dup")
#   pcorr     K-1 UT: a box's corrected amount            {line id: amount}
#   plines    K-1 UT: lines added (under a "see statement" line, or "+ Add line")
#   stmt / stmtDone   K-1 Verification: statement amounts typed in its "Statement amounts" boxes
#   s11s      K-1 Verification: 11 S Short-term / Long-term {"page|n": "ST" | "LT"} (n = the n-th 11 S line)
#   sch11     K-1 Verification: 11 ZZ goes to Schedule 1 {page: "1"} (blank / "E" = Schedule E)
#   dup       K-1 UT / K-1 Verification: Count / Don't count on a copy with other amounts {page: "count" | "skip"}


# The K-1 pages key their own saved work (K-1 UT's ticks, K-1 Detail's ticks / comments / UT #) by the K-1's run number
# (file number x 1000 + page). The file number follows the documents' names, so adding a K-1 PDF that sorts earlier moved
# the others' numbers. Since 2026-12-02 the work in progress saves those keys by the K-1's column id ("c:<document id>#<page>"
# - it never moves), and they are turned back into this run's numbers when the work is opened. Work saved before still
# opens as before (its keys are numbers already).
_PAGE_KEY = re.compile(r"^(\d+)(\|.*)?$")


def _page_cols(r: dict, run: dict) -> dict:
    return {k["page"]: column_id(r, run, k) for k in all_k1s(r, run)}


def _rekey(state: dict, fn) -> dict:
    """Every key of the K-1 state's tables passed through fn (key -> new key or None = unchanged)."""
    out = {}
    for name, table in (state or {}).items():
        if isinstance(table, dict):
            table = {(fn(k) or k) if isinstance(k, str) else k: v for k, v in table.items()}
        out[name] = table
    return out


def state_to_saved(r: dict, run: dict) -> dict:
    """The K-1 state as the work in progress saves it: run numbers -> "c:<column id>"."""
    cols = _page_cols(r, run)

    def fn(key):
        m = _PAGE_KEY.match(key)
        c = m and cols.get(int(m.group(1)))
        return "c:" + c + (m.group(2) or "") if c else None
    return _rekey(run.get("state") or {}, fn)


def state_from_saved(r: dict, run: dict) -> None:
    """When the work is opened: "c:<column id>" keys -> this run's numbers (a K-1 no longer here keeps its saved key)."""
    if not run or not run.get("state"):
        return
    pages = {c: p for p, c in _page_cols(r, run).items() if c}

    def fn(key):
        if not key.startswith("c:"):
            return None
        col, _, rest = key[2:].partition("|")
        return f"{pages[col]}{'|' + rest if rest else ''}" if col in pages else None
    run["state"] = _rekey(run["state"], fn)


def recheck(r: dict, run: dict | None) -> None:
    """The K-1 entry check (the K-1 run's UT print against its K-1s) worked out again from the K-1 tab's K-1s - their
    corrections and Count / Don't count, the numbers K-1 UT shows. Nothing else is used (2026-12-02: before, loading the UT
    print used the K-1 run's own saved values until something re-ran it)."""
    if not run or not run.get("scr"):
        return
    from core.k1v import prep
    from core.k1v.screen_verify import verify_screens
    run["result"] = verify_screens(prep.for_check(run, for_k1ut(r, run)), run["scr"])


def carry_over(r: dict) -> int:
    """Moves older K-1 work into the K-1 tab, once, when a work in progress is opened (brief K-1s as documents, step 5): each
    K-1's corrections, added lines, statement amounts, 11 S term, 11 ZZ and Count choice become the tab's corrections for its
    column - so K-1 UT, K-1 Detail and the Income Summary show them again. A K-1 whose column already has corrections in the
    tab keeps the tab's (the tab wins). The old keys then leave the K-1 run's state ("carried" = the day), so nothing is
    carried twice; the ticks for the added lines on K-1 UT follow them to their new line ids.
    -> how many K-1s got work from before (the Summary's K-1 section says so)."""
    from datetime import date
    from core.k1v import prep
    run = _run_of(r)
    if not run or not run.get("k1s"):
        return 0
    st = run.get("state")
    if not isinstance(st, dict) or not any(st.get(k) for k in OLD_KEYS):
        return 0
    if not isinstance(r.get("formview"), dict):
        r["formview"] = {}
    manual, plines = prep.manual_of(st), prep.plines_of(st)
    pcorr, s11s, sch, dup = st.get("pcorr") or {}, st.get("s11s") or {}, st.get("sch11") or {}, st.get("dup") or {}
    ticks = st.setdefault("pticks", {}) if isinstance(st.get("pticks", {}), dict) else {}
    moved = 0
    for k in run["k1s"]:
        pg, col = str(k["page"]), column_id(r, run, k)
        if not col:
            continue
        tab = r["formview"].setdefault(FORM_KEY.get(k.get("form"), "k1065"), {})
        if tab.get(col):
            continue                                          # the tab already has work for this K-1: it wins
        e, new_ticks = _old_work(k, pg, prep, manual, plines, pcorr, s11s, sch, dup, ticks)
        if e:
            tab[col] = e
            ticks.update(new_ticks)
            moved += 1
    for key in OLD_KEYS:
        st.pop(key, None)
    st["carried"] = date.today().isoformat()
    run["manual"], run["flags"] = {}, {}                      # (the old statement amounts / 11 S flags of the K-1 run)
    return moved


def _old_work(k, pg, prep, manual, plines, pcorr, s11s, sch, dup, ticks) -> tuple:
    """One K-1's older work as the tab's corrections ({row key: value}) + K-1 UT ticks under the new line ids."""
    e, new_ticks = {}, {}
    lines = k.get("lines") or []
    stmts = [l for l in lines if l.get("amt") is None and not l.get("check")]

    def add(key, v, au, old_id):                              # an added line: "a:<box+code>" (~2 for a second one) + where it sits
        if v is None or v == 0:
            return
        box, code = split_key(key)
        base = box + (code or "")
        akey, n = base, 1
        while "a:" + akey in e:
            n += 1
            akey = f"{base}~{n}"
        e["a:" + akey], e["au:" + akey] = v, au
        if old_id and ticks.get(old_id):
            new_ticks[f"{pg}|a|{akey}"] = True

    for l in lines:                                           # 1. box corrections typed on K-1 UT
        v = _num(pcorr.get(l.get("lid"))) if l.get("lid") else None
        if v is not None and not l.get("check") and l.get("amt") is not None and abs(v - l["amt"]) > 0.005:
            e["l:" + line_key(l)] = v
    for j, (key, a) in enumerate(manual.get(pg, [])):         # 2. statement amounts typed on K-1 Verification
        box, code = split_key(key)
        cand = [l for l in stmts if l["box"] == box]
        hit = next((l for l in cand if (l.get("code") or "") == code), cand[0] if cand else None)
        add(key, _num(a), line_key(hit) if hit else "stmt", f"{pg}|i|{j}")     # "stmt": from a statement, no such line
    for x in plines.get(pg, []):                              # 3. lines added on K-1 UT
        under = str(x.get("under") or "")
        if x.get("box"):
            add((x.get("box") or "") + (x.get("code") or ""), _num(x.get("amt")),
                under.split("|", 1)[1] if "|" in under else "", f"{pg}|+|{x.get('n')}")
    s_lines = [l for l in lines if l["box"] == "11" and l.get("code") == "S"]
    for i, l in enumerate(s_lines):                           # 4. 11 S Short-term / Long-term
        if s11s.get(f"{pg}|{i}") in ("ST", "LT"):
            e["s11:" + line_key(l)] = s11s[f"{pg}|{i}"]
    if sch.get(pg) == "1" and any(l["box"] == "11" and l.get("code") == "ZZ" for l in lines):
        e["sch11"] = False                                    # 5. 11 ZZ to Schedule 1 (the tab's "goes to Schedule E" unticked)
    if dup.get(pg) in ("count", "skip"):                      # 6. Count / Don't count
        e["dup"] = dup[pg]
    return e, new_ticks


def old_package_diff(r: dict) -> list:
    """The K-1 lines that "Add to Income Summary" put on the Summary before (r["k1"], kept in older work) against the lines
    the K-1 tab gives now: [(the line, the amount then, the amount now)] for every line whose amount isn't the same - the
    Summary says so (brief step 5: "flag it, don't change silently"). [] = the same, or no package from before."""
    old = r.get("k1")
    if not old or not old.get("rows"):
        return []
    now = package(r) or {}
    val = lambda x: x.get("corr") if x.get("corr") is not None else x.get("amt")
    a = {x["key"]: x for x in old["rows"]}
    b = {x["key"]: x for x in now.get("rows") or []}
    out = []
    for key in list(a) + [k for k in b if k not in a]:
        va, vb = val(a.get(key) or {}), val(b.get(key) or {})
        if abs((va or 0) - (vb or 0)) > 0.5:
            x = a.get(key) or b.get(key)
            out.append((f"{x.get('doc') or x.get('name') or key}", va, vb))
    return out


def _run_of(r: dict):
    from core import runcheck
    _, run = runcheck.k1_run(r)
    return run


def columns(r: dict, order: list) -> list:
    """Every K-1 the program read for this client, one column each, in the Document inventory's order (K-1s in one PDF by
    page): {id, form ("k1065" / "k1120s"), defn "k1", path, file, num, issuer, of, page, ssn, parsed, name, ein, dup}.
    id = the document's fingerprint id + "#" + the K-1's page in the PDF (stays with the K-1 when the file is renamed)."""
    from core.ssn import shown
    run = _run_of(r)
    if not run or not all_k1s(r, run):
        return []
    by_path = {d["path"]: d for d in r["inv"]["docs"]}
    files = run.get("files") or []
    rank = {p: i for i, p in enumerate(order)}
    names = r.get("ssn_names") or {}
    marks = find_copies(corrected_all(r, run), {})            # copies on the corrected K-1s, read + typed (2026-12-02)
    groups: dict = {}
    for k in run["k1s"]:
        if k.get("form") not in FORM_KEY:
            continue
        fi = k["page"] // 1000
        if fi >= len(files):
            continue
        d = by_path.get(files[fi][0])
        if d is None:
            continue
        groups.setdefault(d["did"], (d, []))[1].append(k)
    cols = []
    for did, (d, ks) in sorted(groups.items(), key=lambda g: rank.get(g[0], len(rank))):
        m = re.match(r"^\s*(\d+)", d["file"])
        n = m.group(1) if m else str(rank.get(did, len(rank)) + 1)
        ks = sorted(ks, key=lambda k: k["page"])
        for i, k in enumerate(ks):
            e4 = re.sub(r"\D", "", k.get("E") or "")[-4:]
            mk = marks.get(k["page"])
            cols.append(dict(id=f"{did}#{k['page'] % 1000}", form=FORM_KEY[k["form"]], defn="k1", path=d["path"], file=d["file"],
                             num="#" + n + (chr(97 + i) if len(ks) > 1 else ""), issuer=d.get("issuer") or "", of=len(ks),
                             page=k["page"] % 1000, k1page=k["page"], ssn=[shown(e4, names)] if e4 else [],
                             parsed=dict(flatten(k), **({"dup": "count" if mk["counted"] else "skip"} if mk and mk["kind"] == "check" else {})),
                             copy_of=bool(mk and mk["kind"] == "copy"), name=k.get("name") or "", ein=k.get("ein") or ""))
    from core import manual                                  # the K-1s typed by hand, after the read ones
    typed = {m["id"]: m for m in manual.entries(r)}
    for k in typed_k1s(r):
        m, mk = typed[k["mid"]], marks.get(k["page"])
        cols.append(dict(id=k["mid"] + "#0", form=FORM_KEY[k["form"]], defn="k1", path="manual:" + k["mid"],
                         file=manual.name_of(m), num="#T", issuer=m.get("issuer") or "", of=1, page=None, k1page=k["page"],
                         ssn=[shown(m["ssn4"], names)] if m.get("ssn4") else [],
                         parsed=dict(flatten(k), **({"dup": "count" if mk["counted"] else "skip"} if mk and mk["kind"] == "check" else {})),
                         copy_of=bool(mk and mk["kind"] == "copy"), name=k["name"], ein=k["ein"], manual=True,
                         lines=manual.all_lines(m["family"]), minfo={f: m.get(f) or "" for f in manual.INFO}))
    return cols


def no_column_docs(r: dict, cols: list) -> list:
    """K-1 documents with no federal K-1 read (e.g. a state K-1): listed under the K-1 1065 tab, no column."""
    have = {c["id"].rpartition("#")[0] for c in cols}
    return [dict(file=d["file"], path=d["path"], why="No federal K-1 read (a state K-1, or not read) — the document is listed only")
            for d in r["inv"]["docs"] if d.get("route") == "k1v" and d.get("did") not in have]


# ---------------------------------------------------------------- what the page needs to name the rows
def codes(form: str) -> dict:
    """{box: [[code, description], ...]} for the code dropdowns, and {box: name} - the 1065 list (k1_codes.py) or the 1120-S
    names (codes_1120s.py)."""
    if form == "k1120s":
        from core.k1v.codes_1120s import BOXES_1120S
        return dict(codes={b: [[c, t] for c, t in cs] for b, _, cs in BOXES_1120S},
                    boxes={b: name for b, name, _ in BOXES_1120S})
    return dict(codes=k1_codes.codes_by_box(), boxes={b: k1_codes.box_name(b) for b in k1_codes.BOXES})


BOX_ORDER = ORDER
CHECKS = list(CHECK_BOXES)
