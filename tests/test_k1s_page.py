"""test_k1s_page.py - the K-1 pages of a client, on copies of the Sample K-1 PDFs. The K-1s page itself went on 2026-12-01
(brief K-1s as documents, step 5): the K-1s are documents - their tabs in the Document inventory, the Summary's K-1 section -
and K-1 Detail / K-1 UT open from there; their "←" goes back to the client's Summary."""
from __future__ import annotations

import json
import shutil

import pytest

import harness as h

SRC = h.SAMPLES / "Sample"


@pytest.fixture(scope="module")
def case(tmp_path_factory):
    k1s = sorted(p.name for p in SRC.glob("*.pdf") if "K-1" in p.name)
    if len(k1s) < 2:
        pytest.skip("the Sample K-1 PDFs aren't there")
    folder = tmp_path_factory.mktemp("k1s_page")
    for n in k1s:
        shutil.copy2(SRC / n, folder / n)
    from core import readcache
    readcache.clear()                                         # as a new Run check does (web/py/webapp.py)
    a = h._app()
    c = a.app.test_client()
    first = k1s
    resp = c.post("/run", data=dict(mode="summary", pyret="", utscreens="", karbon="", clientsum="", wip="",
                                    docs=json.dumps([dict(path=str(folder / n), on=True) for n in first])))
    r = a.RUNS[resp.headers["Location"].rsplit("/", 1)[-1]]
    r["wip_path"] = str(folder / "1040 Ultimate WIP 2025 - Test.json")        # the K-1 work file goes next to it
    tok, run = a.k1v_web.run_for(r["token"])                  # (Run check made the K-1 run: the K-1 PDFs are documents)
    html = c.get(f"/summary/{r['token']}").get_data(as_text=True)
    return dict(folder=folder, files=k1s, first=first, r=r, c=c, a=a, tok=tok, run=run, html=html)


def test_no_k1s_page_the_summary_has_the_k1_section(case):
    """Step 5 (2026-12-01): no K-1s page, no Add K-1 PDFs… (K-1 PDFs are added with Add more documents…), no "Open K-1 Tab".
    The Summary's K-1 section lists the K-1s (each opening its column on the K-1 tab) and opens K-1 UT and K-1 Detail."""
    import routes
    c, tok, html, run = case["c"], case["tok"], case["html"], case["run"]
    assert not any(a in ("/k1v/", "/k1v/files/<token>") for _, a, *_ in routes.ROUTES)
    assert "Not in the browser app yet" in c.get("/k1v/").get_data(as_text=True)              # nothing answers the old address
    assert "Open K-1 Tab" not in html and "/k1v/?for=" not in html
    assert f'href="/k1v/prep/{tok}"' in html and f'href="/k1v/k1/{tok}?form=1065"' in html
    n1065 = sum(1 for k in run["k1s"] if k["form"] == "1065")
    assert html.count('class="k1col"') == len(run["k1s"]) and f"{n1065} K-1" in html
    for page in (f"/k1v/prep/{tok}", f"/k1v/k1/{tok}?form=1065"):                              # "←" = the client's Summary
        assert f'href="/summary/{case["r"]["token"]}"' in c.get(page).get_data(as_text=True)


def test_k1_verification_by_form(case):
    """Each tab's K-1 Verification shows only that form's K-1s (Lady, 2026-11-21): the others stay on the page, hidden,
    so its saves and totals are unchanged. 1120-S: no totals or Excel (1065 only). No Add to Income Summary on either since
    2026-11-24 (brief K-1s as documents, step 2: the K-1 lines come from the K-1 tab)."""
    c, tok = case["c"], case["tok"]
    p1065 = c.get(f"/k1v/k1/{tok}?form=1065").get_data(as_text=True)
    assert 'const FORM = "1065"' in p1065 and 'id="upbtn"' not in p1065 and 'id="calc"' in p1065
    p1120 = c.get(f"/k1v/k1/{tok}?form=1120-S").get_data(as_text=True)
    assert 'const FORM = "1120-S"' in p1120 and 'id="upbtn"' not in p1120 and 'id="calc"' not in p1120
    assert f'href="/summary/{case["r"]["token"]}"' in p1120                         # "←" = the client's Summary (step 5)
    assert 'const FORM = ""' in c.get(f"/k1v/k1/{tok}?form=W-2").get_data(as_text=True)   # anything else: every K-1
    assert all(f'"page": {k["page"]}' in p1120 for k in case["run"]["k1s"])        # every K-1 is still on the page


def test_k1_verification_name_links(case):
    """Step 4: the page is called K-1 Verification; each K-1's name opens its PDF at its page - the page knows the run's PDFs in
    order (a K-1's page 1003 = the 2nd PDF's page 3) and shows the real page, never the file-coded number."""
    import re
    p = case["c"].get(f"/k1v/k1/{case['tok']}?form=1065").get_data(as_text=True)
    assert "<title>K-1 Detail</title>" in p and ">K-1 Detail</h1>" in p and "K-1 Interpretation" not in p
    docs = json.loads(re.search(r"const DOCS = (\[.*?\]);\n", p).group(1))
    assert [n for _, n in docs] == [n for _, n in case["run"]["files"]]
    assert "nameLink(k)" in p and "PDF page ${k.page}" not in p and "pageLbl(k)" in p
    assert "/open?path=${encodeURIComponent(d[0])}&page=${k.page % 1000}" in p


def test_k1_verification_is_information_only(case):
    """Step 4 of the brief K-1s as documents (2026-12-01): K-1 Verification shows the K-1 tab's numbers (a correction made in
    the tab is on the page), says it is information only, and has no statement-amount boxes, no 11 S / 11 ZZ / Count ticks
    and no corrections of its own."""
    import re
    from core import k1tab
    c, tok, run, r = case["c"], case["tok"], case["run"], case["r"]
    k = next(k for k in run["k1s"] if k["form"] == "1065" and any(l.get("amt") for l in k["lines"]))
    line = next(l for l in k["lines"] if l.get("amt") and not l.get("check"))
    col = k1tab.for_k1ut(r, run)["cols"][k["page"]]
    key = k1tab.line_key(line)
    try:
        assert c.post(f"/formview/{r['token']}/k1065", json={col: {"l:" + key: 98765.43, "a:13W": 75, "au:13W": "stmt"}}).get_json()["ok"]
        html = c.get(f"/k1v/k1/{tok}?form=1065").get_data(as_text=True)
        assert "Information only — the Income Summary is the official total." in html
        assert "const INFO = true;" in html
        k1s = json.loads(re.search(r"const K1S = (.*);$", html, re.M).group(1))
        mine = next(x for x in k1s if x["page"] == k["page"])
        assert any(l.get("amt") == 98765.43 and l.get("read") == line["amt"] for l in mine["lines"])       # the tab's amount
        assert any(l["box"] == "13" and l.get("code") == "W" and l.get("amt") == 75 and l.get("manual") for l in mine["lines"])
        assert '"box_corr": {}' in html                                                # no corrections of its own
        s = c.post("/k1v/summary", json={"k1s": k1s, "token": tok}).get_json()
        assert s["box_corr"] == {}
    finally:
        c.post(f"/formview/{r['token']}/k1065", json={})


def test_no_k1_screens_reason_is_kept(monkeypatch, tmp_path):
    """Step 6: a UT print without K-1 screens - the reason is kept in the K-1 run and in the 1040 run (for Verify return)."""
    from core import runcheck
    from core.k1v import runs
    tok, _, _ = runs.make_run([])
    monkeypatch.setattr(runs, "parse_screens", lambda path: {"units": []})
    err = runs.attach_screens(tok, tmp_path / "print.pdf")
    assert err.startswith("No K-1 input screens") and runs.RUNS[tok]["scr_error"] == err
    r = {"token": "t-noscr", "k1v_token": tok}
    monkeypatch.setattr(runcheck, "read_ut_screens", lambda path: {"entries": [1]})
    runcheck.load_ut(r, str(tmp_path / "print.pdf"))
    assert r["k1_scr_error"] == err
