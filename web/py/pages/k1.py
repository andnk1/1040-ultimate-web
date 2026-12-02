"""k1.py - the K-1 section's pages: K-1 Detail (the K-1 Interpreter / K-1 Verification), the K-1 entry check, K-1 UT.
Since 2026-12-01 (brief K-1s as documents, step 5) there is no K-1s page: the K-1s are documents - their tabs in the Document
inventory (core/k1tab.py) hold their numbers, and K-1 UT / K-1 Detail open from there and from the Summary's K-1 section.

Moved from the desktop app's K-1 pages file (archive python-final, core/k1v/web.py): each address does what it did there.
The engine is core/k1v/ (the reader, the code list, the K-1 runs, K-1 UT's rules). In the browser app the K-1 pages open
inside the app (the desktop opened new browser tabs - conversion plan, question 3); each page has a "←" link back.

    /k1v/k1/<token>         K-1 Interpreter (entry guide, statement amounts, totals, Add to Income Summary)
    /k1v/verify/<token>     K-1 entry check: every K-1 item vs what was typed in UltraTax (the UT input screens print) -
                            no button any more: it moves to Verify return (brief 2026-11-21); the page works until then
    /k1v/prep/<token>       K-1 UT: box E, corrected amounts, Bot / By hand, the UT data entry CSV, the by-hand list

The K-1 run belongs to the client's 1040 run ("owner" = the 1040 run's token). What connects the two (on the desktop these
were "hooks" the 1040 app set):
    _save_state   the K-1 pages' own work -> the client's work in progress (inside it since 2026-12-01)
    _people       the taxpayer / spouse SSN from the prior-year return (box E of each K-1 is matched by the last 4)
    _label        "2025 - Name 1234" from the work-in-progress file's name (the CSV's and the by-hand list's file names)
"""
from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import parse_qs

from core import runcheck
from core.k1v import handoff, k1_codes, prep, ut_entry
from core.k1v import runs as k1runs
from core.k1v.codes_1120s import BOXES_1120S
from core.k1v.k1_rules import ORDER, RULES
from core.k1v.k1_summary import build_summary, write_xlsx
from core.k1v.verify1040_excel import write_verification_xlsx

from . import RUNS as RUNS_1040
from . import NotFound, Reply, data, file, page, render, save_k1_work, save_work

BASE = "/k1v"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _ctx(**kw):
    return dict(k1v_base=BASE, codes_1120s=BOXES_1120S, **kw)


def problem(msg: str, back: str = "") -> Reply:
    """A request the page can't do, with the reason (the desktop answered these with an error page, status 400).
    The reason sits in the first <p>: K-1 UT's download buttons show that text (templates/k1v/prep.html download())."""
    link = f'<p><a class="btn alt" href="{html.escape(back)}">&larr; Back</a></p>' if back else ""
    return page("<!doctype html><html><head><meta charset='utf-8'><link rel='stylesheet' href='/static/style.css'></head>"
                f"<body><div class='wrap'><h1>K-1</h1><p class='banner'>{html.escape(msg)}</p>{link}</div></body></html>", 400)


def _run(token: str) -> dict:
    run = k1runs.RUNS.get(token)
    if not run:
        raise NotFound("This K-1 run isn't open any more (the app was reloaded). Go back to the Summary and open it again.")
    return run


def _back(run) -> str:
    """Where K-1 Detail's, K-1 UT's and the entry check's "←" link goes: the client's Summary (the K-1s page went - step 5)."""
    return f"/summary/{run['owner']}" if run.get("owner") else "/"


# ---------------------------------------------------------------- the connections to the client's 1040 run
def _save_state(owner: str) -> None:
    """The K-1 pages' own work (K-1 UT's ticks and partner, K-1 Detail's ticks, comments, UT #) -> saved inside the client's
    work in progress (pages.save_k1_work - one file since 2026-12-01)."""
    r = RUNS_1040.get(owner)
    if r is None:
        return
    _, run = runcheck.k1_run(r)
    if run is not None:
        save_k1_work(r, [p for p, _ in run.get("files") or []], run.get("state"))


def _people(owner: str) -> dict:
    """K-1 UT: the taxpayer's / spouse's SSN from the prior-year return (box E of each K-1 is matched by the last 4)."""
    r = RUNS_1040.get(owner)
    if r is None:
        return {}
    if "_k1people" not in r:
        out = {}
        try:
            from core.people import read_people
            from core.readcache import remember
            pyret = r["form"].get("pyret")
            for p in (remember("people", pyret, lambda: read_people(pyret)) if pyret else []):
                key = {"Taxpayer": "tp", "Spouse": "sp"}.get(p.get("role"))
                if key and p.get("ssn"):
                    out[key] = p["ssn"]
        except Exception:  # noqa: BLE001 - no SSN found: the preparer types it on K-1 UT
            pass
        r["_k1people"] = out
    return r["_k1people"]


def _label(owner: str) -> str:
    """"2025 - Name 1234" (from the work-in-progress file's name)."""
    stem = Path((RUNS_1040.get(owner) or {}).get("wip_path") or "").stem
    return stem.replace("1040 Ultimate WIP", "").strip(" -") if stem.startswith("1040 Ultimate WIP") else ""


# ---------------------------------------------------------------- shared by the pages (moved unchanged)
def _recheck(run) -> None:
    """The K-1 entry check again (after a change to what counts: K-1s added, a copy choice, a box correction). Its numbers
    are the K-1 tab's (as K-1 UT's - step 3, 2026-12-01) when the run belongs to a client."""
    from core import k1tab
    k1tab.recheck(RUNS_1040.get(run.get("owner")) if run.get("owner") else None, run)


def _summary(k1s, state):
    """The Income Summary of the K-1s that count + "box_corr": {rid: amount} - the lines a K-1 UT box correction moves
    (the totals tab's Correction column starts from it)."""
    s = build_summary(prep.counted(k1s, state or {}))
    s["box_corr"] = {}                    # K-1 UT box corrections are made in the K-1 tab since 2026-12-01 (none here)
    return s


def _from_tab(run):
    """K-1 Verification for a client (brief K-1s as documents, step 4 - 2026-12-01): information only. Its K-1s are the K-1
    1065 / 1120-S tab's - each with the tab's corrections worked in (amounts, added statement lines, 11 S term, 11 ZZ) - and
    Count / Don't count is the tab's. -> (K-1s, copies, summary) or None when the run has no client."""
    from core import k1tab
    r = RUNS_1040.get(run.get("owner")) if run and run.get("owner") else None
    if not r:
        return None
    tabs = {f: k1tab.for_k1ut(r, run, f) for f in ("k1065", "k1120s")}
    pick = lambda k: tabs[k1tab.FORM_KEY.get(k.get("form"), "k1065")]
    every = k1tab.all_k1s(r, run)                         # the K-1 tab's list: read + typed (2026-12-02)
    ks = [k1tab.corrected(k, pick(k)["edits"].get(k["page"]) or {}) for k in every]
    choice = {str(k["page"]): (pick(k)["edits"].get(k["page"]) or {}).get("dup") for k in every}
    dups = prep.find_copies(ks, {p: v for p, v in choice.items() if v in ("count", "skip")})   # copies: corrected K-1s
    counted = [k for k in ks if (dups.get(k["page"]) or {}).get("counted", True)]
    s = build_summary(counted)
    s["box_corr"] = {}                                    # no corrections on this page any more (they are in the K-1 tab)
    return ks, dups, s


def _report_ctx(run=None, error=None, filename=None, token=None):
    dicts = run["k1s"] if run else []
    state = (run or {}).get("state")
    tab = _from_tab(run)
    if tab:                                               # a client's K-1s: the K-1 tab's numbers, information only
        dicts, dups, summary = tab
        return _ctx(k1s=dicts, rules=RULES, order=ORDER, summary=summary, info=True,
                    filename=filename or run["k1name"], error=error, static=False, codes=k1_codes.dropdown(),
                    code_boxes=k1_codes.CODE_BOXES, token=token, owner=run.get("owner"), state=state, dups=dups, plines={},
                    back=_back(run), docs=[[p, n] for p, n in run.get("files") or []])
    return _ctx(k1s=dicts, rules=RULES, order=ORDER, summary=_summary(dicts, state),
                filename=filename or (run["k1name"] if run else None), error=error, static=False,
                codes=k1_codes.dropdown(), code_boxes=k1_codes.CODE_BOXES, token=token, owner=(run or {}).get("owner"),
                state=state, dups=prep.find_copies(dicts, (state or {}).get("dup")), plines=prep.plines_entries(state),
                back=_back(run) if run else f"{BASE}/",
                # the run's K-1 PDFs [path, name]: a K-1's page number says which one (2nd file = 1001+, 3rd = 2001+) - its
                # name on the page opens that PDF at that K-1's page
                docs=[[p, n] for p, n in (run or {}).get("files") or []])


def _prep_data(run):
    """K-1 UT's data: its numbers from the client's K-1 tab (core/k1tab.py for_k1ut - step 3, read-only here)."""
    from core import k1tab
    owner = run.get("owner")
    people = _people(owner) if owner else {}
    label = _label(owner) if owner else ""
    r = RUNS_1040.get(owner) if owner else None
    tab = k1tab.for_k1ut(r, run) if r else None
    return prep.build(run, people, k1runs.file_ids(run), client=re.sub(r"^\d{4}\s*-\s*", "", label), tab=tab)


# ---------------------------------------------------------------- K-1 Detail by form
# K-1 Detail opened from the K-1 1065 / K-1 1120-S tab (?form=1065 / 1120-S) shows only that form's K-1s. (The K-1s page that
# had one tab per form went on 2026-12-01 - brief K-1s as documents, step 5.)
FORM_TABS = [dict(key="k1065", form="1065", title="K-1 1065", k1ut=True),
             dict(key="s1120", form="1120-S", title="K-1 1120-S", k1ut=False)]


def interpreter(token: str, query: str = ""):
    """?tabs=1: the K-1s as tabs instead of one long page. ?form=1065 / 1120-S: opened from that tab of the K-1s page - only
    that form's K-1s are shown (Lady, 2026-11-21). The others stay on the page, hidden, so its saves, totals and Add to
    Income Summary work on the whole run as before."""
    q = parse_qs(query)
    tabs = (q.get("tabs") or [""])[0] == "1"
    form = (q.get("form") or [""])[0]
    form = form if form in {t["form"] for t in FORM_TABS} else None
    ctx = _report_ctx(_run(token), token=token)
    return page(render("k1v/report.html", **ctx, tabs=tabs, form=form))


def totals(sent: dict):
    """The Interpreter's totals: the Income Summary of the K-1s that count, with the statement amounts."""
    d = sent or {}
    run = k1runs.RUNS.get(d.get("token") or "")
    if run and run.get("owner"):                          # a client's K-1s (step 4): the page sends the tab's K-1s, counted
        s = build_summary(d.get("k1s") or [])
        s["box_corr"] = {}
        return data(s)
    return data(_summary(d.get("k1s") or [], (run or {}).get("state")))


def save_state(token: str, sent: dict):
    """The K-1 page's own work (statement amounts, 11 S / 11 ZZ ticks, Verified ticks, comments, UT numbers, corrections) -
    kept with the run and saved next to the client's work in progress."""
    run = _run(token)
    if isinstance(sent, dict):
        run["state"] = prep.keep_prep_keys(run.get("state"), sent)      # what K-1 UT saved is not the Interpreter's to change
        if run.get("owner"):
            _save_state(run["owner"])
    return data({"ok": True})


def interpreter_excel(sent: dict):
    """The Interpreter's Excel summary."""
    d = sent or {}
    k1s = d.get("k1s") or []
    if not k1s:
        return Reply("json", dict(error="No K-1 data"), status=400)
    content = write_xlsx(k1s, ut=d.get("ut"), pcomments=d.get("pc"), items=d.get("items"), filename=d.get("filename", ""),
                         corr=d.get("corr"))
    return file(content, (Path(d.get("filename") or "K-1").stem or "K-1") + "_Income_Summary.xlsx", XLSX)


# ---------------------------------------------------------------- the K-1 entry check (against the UT input screens)
NO_SCREENS = "No Input Screens PDF was read — go back and add the UltraTax Input Screens PDF."


def entry_check(token: str):
    run = _run(token)
    _recheck(run)                                    # the K-1 tab may have changed since (its numbers are the check's)
    if not run["result"]:
        return problem(NO_SCREENS, _back(run))
    return page(render("k1v/verify.html", **_ctx(res=run["result"], k1name=run["k1name"], retname=run["scrname"], token=token,
                                                 manual=run.get("manual") or {}, flags=run.get("flags") or {},
                                                 back=_back(run))))


def entry_check_excel(token: str):
    run = _run(token)
    _recheck(run)                                    # the K-1 tab may have changed since (its numbers are the check's)
    if not run["result"]:
        return problem(NO_SCREENS, _back(run))
    content = write_verification_xlsx(run["result"], run["k1name"], run["scrname"])
    return file(content, Path(run["scrname"] or "UltraTax").stem + "_K1_verification.xlsx", XLSX)


# ---------------------------------------------------------------- K-1 UT (spec design/k1_prep.md)
NO_TP = "Enter the taxpayer SSN (last 4) on K-1 UT first - box E is matched to it."


def k1_ut(token: str):
    run = _run(token)
    if not run.get("owner"):
        return problem("Open K-1 UT from the 1040 (the K-1 1065 tab of the Document inventory).", _back(run))
    return page(render("k1v/prep.html", **_ctx(token=token, owner=run["owner"], data=_prep_data(run))))


def k1_ut_save(token: str, sent: dict):
    """A change on K-1 UT (a corrected amount, a tick, count / don't count, the taxpayer / spouse SSN) - also used by the
    Interpreter for count / don't count. Saved in the K-1 work file; the entry check runs again."""
    run = _run(token)
    prep.save(run, sent or {})
    _recheck(run)
    if run.get("owner"):
        _save_state(run["owner"])
    return data(dict(ok=True, data=_prep_data(run)))


def ut_export(token: str):
    """Export for UT data entry: the CSV the separate UT Data Entry app reads (its format: design/ut_export_format.md)."""
    run = _run(token)
    d = _prep_data(run)
    if not d["people"].get("tp"):
        return problem(NO_TP)
    if not prep.export_rows(d):
        return problem("Nothing to export - no K-1 is Ready.")
    label = _label(run.get("owner")) if run.get("owner") else ""
    return file(prep.export_csv(d), ("UT data entry K-1 " + label).strip() + ".csv", "text/csv")


def by_hand(token: str, fmt: str):
    """The lines to enter by hand in UltraTax (core/k1v/ut_entry.py), Ready K-1s, in the page's order.
    fmt "xlsx" = the Excel file; "print" = the same list as a page in a new tab, to print or save as PDF with Chrome
    (the desktop drew the PDF itself; MuPDF.js in the browser can't turn HTML into a PDF - conversion plan, question 5)."""
    if fmt not in ("xlsx", "print") or not ut_entry.on():
        raise NotFound("No such list.")
    run = _run(token)
    d = _prep_data(run)
    if not d["people"].get("tp"):
        return problem(NO_TP)
    items = d["hand"]
    if not items:
        return problem("Nothing to enter by hand - no Ready K-1 has a by-hand line.")
    label = _label(run.get("owner")) if run.get("owner") else ""
    m = re.match(r"(\d{4})\s*-\s*", label)
    year = m.group(1) if m else next((k["year"] for k in d["k1s"] if k.get("year")), "")
    h = ut_entry.head(d["client"], year, items)
    name = ("UT by hand K-1 " + (label or str(year))).strip()
    if fmt == "xlsx":
        return file(ut_entry.hand_xlsx(items, h), name + ".xlsx", XLSX)
    return file(ut_entry.hand_html(items, h).encode("utf-8"), name + ".html", "text/html", inline=True)
