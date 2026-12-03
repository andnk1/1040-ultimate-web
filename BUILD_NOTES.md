# 1040 Ultimate (browser app) — build notes (read this first)

Hand-off for a new Claude session: the working rules, what's decided but not built, the open questions and the pending list.
Finished, settled work is in **BUILD_HISTORY.md** (moved there unchanged, in date order — the "history:" names below are its
section titles — written for the desktop app: its rules stay, its desktop details don't); a screen with a spec is in
`design\` (e.g. `design\k1_prep.md`). Last updated 2026-12-02.

## One version only — the browser app (Lady, 2026-11-17)
- The desktop app (local Python / Flask server) is **retired**. All work happens on the browser app only: this folder,
  `C:\dev\1040_ultimate_web`, GitHub `1040-ultimate-web` (private). Never rebuild or update the desktop app.
- **Archive:** the desktop app's last code = git tag `python-final` (commit 8e7b150, pushed 2026-11-16) in the old
  repository `1040_ultimate` (`C:\dev\1040_ultimate`). Reference only — never commit or push there again (Lady marks it
  Archived on GitHub). Checked 2026-11-17: nothing Python-only was changed after that push; the later work (phase 1 commit,
  phase 2 files) is web work and lives here.
- **Client documents are read in the browser and never uploaded** to any server.
- **No API key in the web files.** The AI tab will use a Cloudflare Worker or a key each user enters — ask Lady first.
- **UT Data Entry stays a separate app** on Lady's computer; this app only produces the export file. Format:
  `design\ut_export_format.md`; `tests\test_ut_export_format.py` checks the export matches it (both change together).
- **Opening source documents:** PDFs open in a Chrome tab; other files use Google Drive links.
- **Keep the Python logic readable** — Lady studies it. Plain explanations in comments for anything non-obvious.
- **Same results as the archive:** a converted page matches `python-final` on the sample clients before it counts as done
  (`design\conversion_plan.md`).

## Working rules (from Lady)
- **List first, build on "go".** When Lady lists changes ("no changes yet", "keep a tab", "we may have more"), only add
  them to the numbered pending list below and confirm. Build only when she says go / implement / apply.
- **Client data stays local.** Never use unmasked documents; she removes them. Work only with masked (redacted) files.
  The app itself reads unmasked forms (all fields visible, 2026-11-01): parsers are built for full documents, not masked ones;
  its AI tab sends originals too (the firm's API agreement allows it, 2026-11-12). Masking is only for the Mask page's
  redacted copies (e.g. files shared in a Claude Code / Cowork session). Test with samples / public forms.
- **Masking (the separate masking app, not in this app):** always mask the firm EIN kept in `local_settings.json` (never put it in code or GitHub). First names stay
  visible; payer / employer names and amounts are never masked.
- **GitHub:** she removes PDFs herself before pushing; `.gitignore` excludes client data, WIP json, `.bak`, xlsx.
  Keep client names / numbers out of code, README and this file.
- **Don't modify** `k1_summary.py` (shared with PDF_Mask; `redact_pdf.py` stays in the archive / PDF_Mask).
- **Schedule C box:** don't change the design (P&L mapping beside it); no more businesses per page.
- **Style on screen:** whole dollars; negatives black (no red anywhere for negatives); numbers typed by the preparer
  blue, not bold; changed amounts light pink (design rules, 2026-11-01); verified (ticked) light mint; red only for real data-entry differences.
- **Verification is line by line** — never by totals or net amounts (UT doesn't calculate those on the input screens).
  Two sections: (1) document verification, (2) UltraTax entries with no document. Tolerance ±$1 per line.
- **Readers read only labelled IRS boxes** (box number + IRS box name), in table or list layout. A summary page
  without the IRS box names is not read.
- Replies: short, plain language; one question at a time.
- **Decisions go in this file.** When a decision is made or a change is finished, add it here (short, plain language) before
  ending the session. `CLAUDE.md` loads this file and README at the start of every Claude Code session.
- **Where to work:** undecided design (new screen, workflow, "which option?") is talked through in Cowork (project "1040_ultimate"),
  sometimes with a clickable test page in `_work/`; clear changes and all building go straight to Claude Code.
- **`_work` is temporary:** the program deletes it at every start (by design). Nothing meant to be kept goes there — Lady moves
  what she needs out of it by hand.

## How to work on it
- App folder on her computer: `C:\dev\1040_ultimate_web` (start with `run_web.bat`, http://127.0.0.1:5070 in Chrome / Edge).
  PDF_Mask: `C:\dev\PDF_Mask` (web app on port 5069, `run_web.bat`).
- Edit a copy in the cloud workspace, then write it back to her computer and confirm the copy on her computer is
  identical (byte compare). If the computer is offline, send a zip.
- **Testing - match the test to the change** (Lady, 2026-12-01: running everything after every small change took too long):
  | Change | What to run |
  |---|---|
  | Look or wording only (CSS, labels, colors, text) | Nothing - refresh the page and look |
  | Small logic change in one area (e.g. the K-1 tab) | Only that area's test file, e.g. `pytest tests\test_k1tab.py` |
  | Reader / summary / Verify / export change, before reporting it done | The full `tests\run_tests.bat` |
  | End of a session, or before pushing to GitHub | Full suite **plus** the page in Chrome (Sample folder -> "Check against the answer key", the same check with MuPDF.js; no page errors) - once |
  `run_tests.bat` = the engine on this computer's Python, PyMuPDF as the PDF engine. `tools\web_check\compare_pdf.bat "<folder>"`
  when the PDF stand-in changes. Nothing is pushed without the full check.
- A browser refresh (Ctrl+F5) picks up every change (Python, templates, CSS, JS): the program is fetched again at each start.

## Test files (masked) — attach them to a new session
- UT input screens print, 110 pages (W2, B&D with a 3-section statement page, 11 Rent screens):
  the masked UT print in `C:\dev\PDF_Mask\redacted` + the matching W-2 detail (EEW2Detail).
- Older client set (2024 / 2025 returns, Coinbase 1099-B / 1099-MISC, Koinly Schedule D / Schedule 1, UT screens
  print) — used as the regression run (income total must stay 431,704).
- Single forms attached in chat on 2026-10-16: ADP W-2 (3 copies side by side), Fidelity IRA 1099-R (2025 layout,
  code 2), Fidelity 1099-SA (list layout), Morgan Stanley stock plan 1099 summary (1099-DIV + 1099-B box list).
- Also used: a W-2 with a summary page, a second W-2 with a summary page, Schwab / National / Vanguard / Fidelity / M1 /
  Robinhood composites, a mock 1098-T / 1095-A, a 31-page K-1 face-page file.

## Settled rules a change must keep (details in the history)
- Nothing is decided by the file name, except K-1 and Karbon — history: "File names decide nothing" (2026-11-01).
- Per document = what came in, from every source; corrected amount = the preparer's override and wins; a changed per
  document flags the correction — history: "Per document = every source" (2026-11-03). **Since 2026-11-24 a document the
  program read (and a K-1 line) is corrected only on its own screen** (form tab / K-1 UT), not on the Summary (status).
- Saved work is keyed by the file's fingerprint, never its name — history: "Saved work keyed by the file's fingerprint" (2026-11-03).
- K-1 amounts reach the income summary only through "Add to Income Summary" — history: "K-1s: one route" (2026-11-04).
  **Since 2026-11-24 the one route is the K-1 tab:** a K-1's lines go to the Summary from its column on the K-1 1065 tab,
  automatically (brief K-1s as documents, step 2).
- Look: `design\DESIGN_RULES.md` (changed = light pink / blue, verified = light mint, red only for warnings) — history:
  "Design — …" and "Verified = light mint" (2026-11-01).
- Run `tests\run_tests.bat` before reporting a reader / summary / Verify / export change as done; smaller changes follow the testing table above (2026-12-01) — history: "Automated tests" (2026-11-03).
- A test never writes a work in progress (Run check saves nothing; the tests use a temporary folder) — history: "Verified = light mint" (2026-11-01).
- From a cloud session: each changed file to a new output path per commit — history: "K-1 section" (2026-10-21).
- The UltraTax entry rules (Bot / By hand) live in the 1040, only in `core\k1v\ut_entry.py`; UT_Data_Entry types `bot`
  rows and skips `hand` rows; the only link is the CSV — `APPS_ARCHITECTURE.md`, history: "K-1 UT: the UltraTax entry rules
  move to the 1040" (2026-11-11).
- K1 liabilities go to the UT data entry CSV as up to three numeric rows `K1_nonrecourse` / `K1_qualified` / `K1_recourse`
  (ending amount with cents, Bot, a zero left out); still one K1 row on the K-1 UT page (`prep.k1_rows`). UT Data Entry's
  switch to the CSV is not built yet — `APPS_ARCHITECTURE.md` (2026-11-11).

## Browser app — status (brief `design\web_version.md`)
- **2026-11-17 — the new folder:** made from the browser parts of `1040_ultimate`; left out: the Flask server (`app.py`),
  the K-1 / AI page servers (`desktop\`), Windows file windows, the browser launcher, the PDF time limit (`safe_pdf.py`),
  masking (`masking.py`, `redact_pdf.py`, the Mask page), the desktop's first page (`templates\home.html`).
  - Run check, start to end, is now one shared function: `core\runcheck.run` (the first page's checks `check_form`, the
    reading, the K-1 run linked, the UT print loaded `load_ut` - all moved unchanged from `app.py`). The page
    (`web\py\webapp.py`) and the tests (`tests\harness.py`) call it.
  - Tests: `requirements-dev.txt` (pdfplumber, PyMuPDF, openpyxl, python-docx, Jinja2, pytest - for this computer only).
    23 pass; 22 wait for their page (they drove the desktop's pages: work in progress, K-1 pages, K-1 UT) and come back when
    it is converted; `test_cases_found` fails as before (K-1_Sample has no answer key). The Sample case matches its key.
  - `design\ut_export_format.md` + `tests\test_ut_export_format.py`: the UT data entry export checked against its written
    format (a made-up K-1 and the 26 Ready sample K-1s).
  - `APPS_ARCHITECTURE.md` fixed in both apps, still identical (Lady, 2026-11-17): master copy = this folder, the 1040 = the
    browser app, a pointer to `design\ut_export_format.md`, neutral CSV examples (no real partnership / EIN / digits).
  - Next: the page-by-page conversion, `design\conversion_plan.md`.
- **2026-11-17 — step A of the conversion built** (Lady: "Go, step A"; plan `design\conversion_plan.md`):
  - **Pages without a server:** `web\py\routes.py` = one table *address → Python function*, the same addresses the templates
    already use (`/summary/<run>` …); the functions are in `web\py\pages\` (one file per page: `summary.py`, `verify.py`,
    `ai.py`, `k1.py`, `documents.py`; shared helpers in `pages\__init__.py`). In the page frame a few lines (`SHIM` in
    `web\index.html`) hand every link, save and download to the worker. No Flask. An address not converted yet: a page says
    "Not in the browser app yet" (with the step tabs); a save answers "Not saved" (a short message shows).
  - Working now: the step tabs (1 · Summary, 4 · AI Return Review, 5 · AI Advisory as on the desktop; 2 · Verify return,
    3 · AI Doc Review, K-1 Verification say they come later), *Export Template* / *Blank template* (Schedule E) as downloads.
  - **Client folder:** *Add a folder…* now asks Chrome for read + write access; the first folder added is the client folder
    where the app will keep files (the work in progress, next step). Without one, the file is downloaded instead.
  - **Stuck-PDF guard** (`web\probe.js`): before Run check every PDF is opened in a separate small worker with MuPDF.js, with
    the desktop's time limits (documents 60 s, the prior-year return / summary 90 s). A stuck document is left out and listed
    "Not read" with the desktop's text; a stuck return / summary stops with the desktop's message. 17 PDFs: a few seconds.
  - **Open a source document:** a PDF's name on the Document inventory (and the prior-year return's) opens the PDF in a new
    Chrome tab, from the copy in the tab (`/open?path=…`). If Chrome blocks the new tab (pop-ups off for the site) the app says
    so and downloads the PDF instead. Other files: plain name until the Google Drive link question is answered.
  - **The archive check:** `tools\parity\make_reference.py` takes a clean copy of `python-final` (`git archive`, temporary
    folder - the old repository isn't touched) and the archive's own test harness, and writes what the archive reads for each
    sample client into `tests\samples\<case>\archive_reference.json` (local only). `tests\test_archive.py` compares on this
    computer; **Check against the archive** in the page compares in the browser (`web\py\keycheck.py` →
    `harness.check_reference`, one copy). Result: **both sample clients = the archive, 0 differences** — Sample (376 / 22 / 35
    rows, 70 s in the browser) and K-1_Sample (805 / 52 / 50 rows, 126 s), on this computer and in the browser.
  - Tests: 28 pass (incl. the archive check), 22 wait for their page, `test_cases_found` fails as before (K-1_Sample has no answer key).
  - Not proven here: the real new Chrome tab for a PDF and Chrome's real folder windows (the test browser blocks pop-ups and
    can't click the system folder window) — for Lady to try in Chrome.
  - Known: the templates still call `location.reload()` after some saves (it re-shows the same page) — they are changed when
    those saves are converted.
- **2026-11-17 — step 2 built: the work in progress + the Summary's saves** (Lady: "Go"):
  - **Saves on the Summary work** (moved unchanged from the archive's app.py into `web\py\pages\summary.py`): corrected
    amounts + Fed. w/h, Re-confirm, + lines, carryover + lines, Return Comments and "received?" comments, ticks and comments on
    every line, the Document inventory (Verified, amounts, notes, free lines), an inventory note typed on the summary, the AI
    ticks, *Save work in progress*, *Choose a folder…*. After each save the work in progress is saved, as on the desktop
    (`routes.AUTOSAVE`). Still read-only: form tabs, UT summary, Schedule C / E, Excel (next step).
  - **Where the work is saved:** the desktop's rule and file name (next to the Karbon letter, else the prior-year return),
    but only inside a folder Chrome let the app edit — the folder added with *Add a folder…*, a folder chosen with
    *Choose a folder…*, or the work-in-progress file picked with *Browse…* (Chrome's file window with write access).
    The first save of a session keeps the old file as `.bak`, as before. Python writes the file on the tab's in-memory drive,
    `pages.save_work` hands it to the page, the page writes it into the folder (`web\index.html` saveFile / PLACES).
  - **Opening saved work:** *Add a folder…* with a `1040 Ultimate WIP … .json` in it shows *Work in progress found … Continue
    where you left off / Start fresh* (desktop: when the return was picked). *Browse…* on the Work in progress field works.
    The opening itself moved from app.py to `core\runcheck.py` (`open_work`, `put_back_work`): the same checks (another
    client's work is refused), files that moved found by name under the work's folder - also for work saved by the desktop
    app (Windows paths: `wip.file_name`).
  - **Page reloads:** where the desktop reloaded the page after a save (`location.reload()`), the templates call
    `reloadPage()` — the app draws the page again from the run, and open boxes stay open; `window.location = …` → `goTo(…)`.
  - **Proven against the archive** (`tools\parity\scenario.py`: one save of each kind, chosen from the run so any client works,
    applied in the archive through its own addresses and here through `routes.py`): the saved work, the income and deduction
    summary (corrected amounts, flags, totals), and again after the saved work is opened — **the same on both sample clients**
    — on this computer, and in the browser for Sample (K-1_Sample checked on this computer only: in the browser one check
    takes about 10 minutes - each client is read twice). Only clock times are left out of the comparison.
  - **Tried in the browser:** Run check with the folder → the work in progress written into it; a Return Comment, a Verified
    tick and a free inventory line typed on the page → in the file at once (the page redrew itself after the amount); a new
    page → *Work in progress found … Continue* → everything back, and the old file kept as `.bak`. (Tested on the browser's
    own private storage, which has the same folder interface; Chrome's real folder window and its permission prompt are for
    Lady to try.)
  - Tests: 32 pass, 18 wait for the K-1 pages, `test_cases_found` fails as before. `test_docid.py` (4) back - work keyed by fingerprints: an older work file converted, a renamed / re-saved / replaced
    document.
- **2026-11-17 — step 3 built: the rest of the Summary** (Lady: "next step"):
  - Moved unchanged from the archive's app.py into `web\py\pages\summary.py`: the form tabs' corrections (W2, 1098-M), the
    UT summary's typed fields, the Schedule C box (save, **Add P&L…**, the three CSV downloads), the Schedule E box (save,
    **Import Schedule E sheet…**, a property's workpaper CSV), **Income and Deduction Summary (Excel)**, the K-1 box's
    **Remove**. All saved into the work in progress after each change, as before. The whole Summary page now works.
  - **Picking a file on a page** (Add P&L…, Import Schedule E sheet…): the desktop opened a Windows file window and sent the
    path; now the browser's file window opens, the page copies the file onto the in-memory drive and answers its path there
    (`web\index.html` browseFile, worker `putfile`) - `static\schc.js` / `static\sche.js` are unchanged.
  - **Downloads** (Excel, CSV) are made in the tab and saved by the browser as a normal download.
  - Links with their own click code (save first, then download - e.g. the Excel button) run that code first; the frame's
    shim now steps in only for plain links.
  - **Proven against the archive** (`tools\parity\scenario.py` `more_edits` + `downloads`): a W-2 box 1 correction on the form
    tab, UT summary fields, a Schedule C business with a made-up P&L read by Add P&L…, a Schedule E property, every download
    (the Excel cell by cell, the Schedule E templates, the three Schedule C CSVs, the Schedule E workpaper - exactly), then
    the K-1 box's Remove: the saved work, the summaries and the downloads are **the same as python-final on both sample
    clients**, and again after the saved work is reopened (this computer).
  - Tried in the browser: Add P&L… (the file copied into the tab) → 3 accounts, net 48,500 → Calculate → 48,500 on the income
    summary (page redrawn); the Excel button and a Schedule C CSV download. Chrome's own file window is for Lady to try.
- **2026-11-17 — brief `design\brief_2026-11-17.md`:**
  - **1. Add more documents…** (Document inventory, bottom row, left of *Send to AI tab*; *or a folder…* next to it): the
    browser's file window (several files), the ones already in the run left out with a note naming them, the stuck-PDF guard
    on the new PDFs. Then the run is read again with every document and the work put back — Lady's suggested route: the work
    is saved, the run is read with the old + new documents through *Continue*'s own code (`open_work` / `put_back_work`), so
    keeping state needed nothing new (`web\py\webapp.py` `add_documents`). Added on top: a new document gets its default AI
    tick (put back alone would leave it unticked); the run keeps saving to the same work file. The new files are copied onto
    the in-memory drive without wiping it (worker `addmore`).
    **Only the new files are read** (Lady, 2026-11-17): everything Run check reads from a file (its type, its amounts, the
    prior-year return, the K-1s, Karbon, the UT print ...) is kept by the file's fingerprint while the app is open
    (`core\readcache.py` `remember`); the add still works the whole run out again, but the old files come from what was kept.
    A new Run check forgets it all and reads every file. The document scan's reading of one file moved into its own function
    (`core\inventory.py` `_what_it_is`, the loop's code unchanged) so it can be kept the same way.
    Proven: `tests\test_add_documents.py` (Sample: half the documents, a correction + a tick, the rest added → both kept, the
    new ones read and AI-ticked, the summaries equal to a run with every document from the start, and during the add only
    the new files are read - not the old ones, not the prior-year return); in the browser: a W-2
    correction and tick kept through two adds, the duplicate W-2 named and not added, the new lines on the summary.
  - **2. Document name only** on the Income and Deduction Summary and its Excel (`core\income.py` `_disp`): no issuer in front.
    The issuer is still read and shown on the Document inventory and the form tabs. **Intended difference** from the answer
    keys and the archive: `tests\harness.py` translates their old labels ("<issuer> — <name>") before comparing
    (`label_changes`), so only real mismatches count.
  - **3. Test: one tab per document, jump to a page** — built for Lady to try (this test browser blocks new tabs, so none
    of it could be tried here): a document opens in a tab named after it (`window.open("", name)` finds that tab while it is
    open, also after the app is reloaded); a second click does not open another tab — it brings that tab forward (or says
    "Already open in another tab") and, with a page number, changes only `#page=N` (no reload). One blob copy per document.
    Try it: open `http://127.0.0.1:5070/?test=pages` → Run check → Document inventory: each PDF has *p.1* and *p.3* test links.
    Report: second click reuses the tab? jumps without reloading? tab comes forward? after closing the tab? after New run /
    reloading the app? Lady: it works (the same tab is reused and it jumps to the page) - the test links are gone again.
- **2026-11-17 — page links (brief `design\brief_2026-11-17_page_links.md`):**
  - **Income and Deduction Summary:** every document name is a link that opens the PDF at the page where that row's amount
    was read, with **p.N** under the name (Lady); the same tab as the document's other links (one tab per document, it jumps
    to the page with `#page=N`). Rows with no page (typed amounts, Schedule C / E box, not-read documents) open the document
    at its start and show no page; a file that isn't a PDF shows its name only (the Drive link question is still open).
  - **Document inventory:** no page links (the test links removed); the name opens the whole document, same-tab kept.
  - **The readers keep the page** (`core\parsers.py`, 1 = the first page): `page` = where the form starts (the first form
    when a file holds several that are added together), `pages` = per amount when they sit on different pages (a composite:
    the page where its INT / DIV / MISC section was read, the 1099-B summary's page for short / long-term), `part_pages` =
    per Form 8949 row (capital gain distributions → the DIV page, §1256 → box 11's page). W-2, 1099-R (all three layouts
    except the list layout), SSA-1099, 1099-MISC / NEC, 1099-INT (bank forms), 1098, 1098-E, Koinly Schedule D / 1, the
    composites, the box-row / box-list summaries. K-1 rows: the page where that partnership's K-1 starts (the K-1 section
    already kept it). The summary rows carry `src_path` / `src_page` (`core\income.py` `_src`). No amount changed: the
    archive check leaves the two new fields out (written down as new, not different) and compares everything else.
  - Not given a page yet: the list-layout W-2 / 1099-R (mock files only) — their names open the document at its start.
- **2026-11-18 — step 5 built: the K-1 pages** (Lady: "the client may have K-1s and without it the verifier won't work.
  Proceed to step 5"; Verify return, step 4, comes after):
  - The 14 addresses of the desktop's K-1 pages file moved unchanged into `web\py\pages\k1.py` (K-1 Verification, the
    Interpreter with its statement amounts / totals / Add to Income Summary / Excel, the K-1 entry check + its Excel, K-1 UT
    with its saves, the UT data entry CSV and the by-hand list). What the desktop app plugged in ("hooks") is now four plain
    functions there: Add to Income Summary -> the client's run (+ the work in progress saved), the K-1 page's work -> the
    K-1 work file next to the work in progress (written into the client folder, `pages\__init__.py` `save_k1_work`), the
    taxpayer / spouse SSN from the prior-year return, the client's name for the file names.
  - **The K-1 pages open inside the app** (conversion plan, question 3 - the run lives in this tab): K-1 Verification has
    "← 1040 Ultimate (this client)"; the Interpreter and the entry check got "← K-1 Verification" (the desktop opened them in
    new tabs, so they had none); K-1 UT already had it. The Interpreter's totals still open in their own tab, as before.
  - **The by-hand list as PDF** is now a page in a new tab with **Print / Save as PDF** (Chrome prints it: landscape letter,
    the list name + client at the bottom left, "Page n of N" at the bottom right) - MuPDF.js can't draw a PDF from HTML
    (question 5). The button says "By-hand list (print / PDF)". `ut_entry.hand_pdf` replaced by `hand_html`; the PDF door
    no longer needs Story / DocumentWriter.
  - **Add K-1 PDFs…** opens the browser's file window (several PDFs at once). A picked file that is one of the client's
    documents keeps its place in the client folder, so the K-1 work file finds it again next time; a file from elsewhere
    is found only while the app is open (pick it again after a reload).
  - **The K-1 reader on its own** (`/k1v/` with no client) is kept: its form's files are copied into the tab and read there
    (`web\index.html` u1040.submit). Its Interpreter's "←" goes back to an empty reader (the result isn't kept).
  - Frame changes: a form on a page, `navigator.sendBeacon` (the Interpreter saves with it when it is left) and downloads'
    file names now go to the app; `location.reload()` in the K-1 templates → `reloadPage()`; the template's
    `request.args` (Interpreter `?tabs=1`) is passed in by the page function. Messages that said "is run.bat running?"
    reworded; after Add to Income Summary: "the Summary shows them".
  - **Proven against the archive** (`tools\parity\scenario.py` `k1_pages`, both sample clients, a fresh run): the K-1s read,
    a statement amount typed on the Interpreter, the totals, K-1 UT (box E matched, a corrected amount, a tick), Add to
    Income Summary (the package and the income / deduction summary after it), the K-1 page's saved work, and every K-1
    download (the CSV exactly, the Excel files cell by cell) - **the same as python-final on both
    sample clients** (0 differences; K-1_Sample: 32 K-1s, 26 Ready, 169 by-hand lines, the CSV and both Excel files).
    Full suite: 55 passed, the one known failure (K-1_Sample has no answer key).
  - Tests back: `tests\test_k1route.py` (6) and `tests\test_k1prep.py` (13), unchanged in what they check - the addresses
    go through the app's route table (`tests\harness.py` Client, the page frame's way). The by-hand PDF test checks the
    print page instead.
  - Tried in the browser (Sample): Run check → K-1 box → K-1 Verification (3 K-1 PDFs) → Interpreter → Add to Income
    Summary (3 K-1s, 3 lines) → back to the Summary: "K-1s added" with the lines; K-1 UT with its refusals shown ("Nothing
    to export - no K-1 is Ready"); the reader on its own with a picked K-1. The new tabs (totals, by-hand print page) are
    for Lady to try in Chrome (the test pane blocks pop-ups).
- **2026-11-23 — copies vs different forms: the W-2 rule everywhere** (Lady; first part of the form tabs brief
  `design\brief_2026-11-23_form_tabs.md`, whose decisions are written at its top):
  - Two forms in one file are the same form (Copy B / C / 1 / 2 …) when their **federal key boxes** match; state / local
    boxes never count. The copies are merged: a later copy only fills in boxes the first one missed. Key boxes
    (`core\parsers.py` `KEY_BOXES`): W-2 1, 2, 3, 5 (unchanged) · 1099-R 1, 2a, 4 + box 7 code · MISC 1, 2, 3, 4 ·
    NEC 1 (1a), 4 · INT 1, 3, 4 · 1099-SA 1, 2 (SSA 5, 4, 1098-T 1, 5 and 1095-A line 33 column C are for the brief's
    "more than one form" note - Lady, 2026-11-23).
    1098-E unchanged (its reader already compares box 1 only).
  - Before, the 1099-R / MISC / NEC / INT (bank layout) / SA readers compared every amount, so a state copy with other
    state tax counted twice. Now it counts once. Also new: two 1099-Rs with the same amounts but another code are two forms
    (before: one).
  - Changed: `parse_1099_form`, `parse_1099r` (IRS and list layout), `parse_1099int_rows`, `parse_1099sa`; shared
    helpers `_key`, `_add_copy`, `_add_up`.
  - Tests: `tests\test_copies.py` (made-up forms: state copy once, different forms added, a copy filling a missing box,
    another code = another form); 6 of its 7 fail on the old code. Full suite: 69 passed, the known `test_cases_found`.
    Both sample clients = the archive (this computer); Sample = the archive in the browser (0 differences). No sample has
    a state copy with other amounts, so the samples didn't change.
- **2026-11-23 — form tabs for every document type** (Lady: "Go"; brief `design\brief_2026-11-23_form_tabs.md`, its decisions
  at its top): no more "Form view coming soon".
  - **One column per form, never added together** (also 1099-R, 1098-E, bank 1099-INT, MISC, NEC). The readers keep each
    different form (`per_form`) and say which reader made the result (`reader`); the income summary still gets one line per
    document with the forms added, as before (as W-2).
  - **Built:** 1099-R, 1099-SA, 1098-E, SSA-1099, 1098-T, 1095-A (own layouts), and one layout ("1099") for 1099-Comp,
    1099-B, 1099-DA, 1099-DIV, 1099-INT, 1099-OID, 1099-MISC, 1099-NEC — a brokerage statement = one column; sections show
    only when a form in the tab has them (INT, OID, DIV, MISC, NEC, 1099-B totals by term, Form 8949 box lines, §1256,
    withholding). Header = the issuer (these readers keep no person / payer name), else the file name.
  - **Corrections = the reader's own result again:** each reader's "boxes → summary" step is now its own function, code
    moved, not changed (`form_1099_result`, `r1099_result`, `int_rows_result`, `e1098_result`, `ssa_result`, `sa_result`,
    `t1098_result`, `a1095_result`; brokerage statements `statement_again`, which reruns `_amounts_1099` and keeps what the
    first read took from the page text, e.g. "not read: 1099-DIV" - dropped once the preparer types that box). `parse_1099`
    keeps the no-basis proceeds and the Form 8949 box rows for it (`redo_inputs`). `core\formview.py` `FAMILIES`: per
    form type its columns and its result again. No tab is view-only.
  - **1099-B:** the Form 8949 box lines are corrected; a term's gain is their sum (shown, not typed) when the term has box
    lines, typed when it has none - so the box rows always add up (Lady's "Yes" to the recommendation).
  - **1099-SA, 1098-T, 1095-A** are not income: a correction changes their note on the Document inventory.
  - **"This file seems to hold more than one <form> — check"** (SSA-1099 box 5 / 4, 1098-T 1 / 5, 1095-A line 33C on
    another page with other amounts): SSA in the summary comment, 1098-T / 1095-A at the end of the inventory note.
  - **1099-G, 1099-K, 5498:** no reader - their tabs list the documents (the name opens it), "no reader for this form yet".
    Under every table, the documents of that type with no column (not read, excluded - e.g. a 1099-DA when a crypto report
    is used) with the reason.
  - `tests\harness.py` keeps its per-form rows for W-2 / 1098 only (fixed list), so the answer keys and the archive check
    compare the same rows as before.
  - Tests: `tests\test_form_tabs.py` (14): made-up PDFs read with one value and corrected to another = the same PDF read with
    the other value (MISC, NEC, 1099-R with two forms, bank INT, 1098-E, SSA, 1098-T, a "BOX n:" statement); a composite's
    8949 box line; 1095-A / 1099-SA; the list tabs; on Sample every document's columns give back exactly what its reader
    gave, the tabs, a composite dividend correction reaching the summary. Full suite: 83 passed, the known `test_cases_found`.
    Both sample clients = the archive (this computer); Sample = the archive in the browser (0 differences).
  - **Tried in the browser (Sample):** the tabs (1099-Comp 5 columns with INT / DIV / 1099-B totals / 8949 box lines /
    withholding, 1099-R, 1099-SA, the empty and list tabs); a 1099-R box 2a correction → the refresh banner → the income
    summary shows it.
  - **Built, not tried on a real document** (no sample has them): 1098-T, 1098-E, SSA-1099, 1095-A, stand-alone 1099-INT /
    DIV / B / OID / DA, 1099-MISC, 1099-NEC (made-up forms only). On real documents: 1099-R, 1099-SA, the composites.
- **2026-11-23 — 1099-B box groups, 8 columns, SSN, document link** (Lady: "Go"; asked first, her answers below):
  - **Form 8949 boxes keep all five numbers** (proceeds, cost, market discount, wash sale, gain): `_box_rows` and the Interactive
    Brokers path (`IB_BOXES`) keep them (`B_FIVE`); a box row is (box, gain, proceeds, five). The form tab shows each box found
    as its own group headed with its name (`formview.BOX_NAMES`: "Box A — basis reported to the IRS", B not reported, C 1099-B
    not received, D–F long-term, G–L 1099-DA, X term not known). **A term with box groups: its five totals = the boxes' sums**,
    shown not typed (Lady); corrections go on the boxes and re-run `statement_again`; a term whose boxes weren't changed keeps
    its printed totals. **Check** (`parsers._box_sum_notes`): each term's boxes must add up to its five printed totals (±$1);
    if not, the note "1099-B Short-term: the Form 8949 box lines don't add up to the term totals (cost 750.00 vs 800.00) —
    check" in the document's comment on the Income Summary (Lady: also the Summary). Summary amounts unchanged. Later feeds
    the per-form export for UltraTax.
  - **8 columns per tab** (+ Total), every tab (`PER_TAB = 8`); narrower description and inputs.
  - **Recipient SSN, last 4, on every document** — one shared search (`core\ssn.py` `last4s`): `ddd-dd-dddd` / `XXX-XX-dddd` /
    `***-**-dddd` with spaces allowed around the dashes, never an EIN; only the last 4 kept, shown `***-**-1234`, several in the
    order found, none = "SSN not read". **Form pages only, from text already read** (Lady, same day - no page is read again for
    it; Run check's `read_ssns`): each reader keeps the SSNs found on the pages it took its amounts from (`ssn4`: the 1099
    form / summary pages, the box-row / box-list pages, the 1099-R / MISC / NEC / INT / 1098 / 1098-E / 1098-T / 1095-A /
    SSA / 1099-SA form pages - the readers hand the page's words to their helpers instead of reading them twice); a W-2 keeps
    its box a; a document whose reader keeps no form pages (no reader, K-1, Koinly, list layouts) = the first 3 pages, from
    the text the document scan reads anyway (`inventory` `ssn4_first`). Not a PDF (Word, Excel …): "SSN not read". **Name:** the taxpayer's / spouse's last 4 on
    the prior-year return give the name ("***-**-1234 · Jane Doe" - Lady: match now, for the name only; the check comes later).
    Shown as a narrow **SSN** column on the Document inventory (screen only - the Excel Documents sheet is unchanged) and as the
    **SSN / Name** line at the top of every form-tab column (a W-2 whose own box a is among them shows just that one).
  - **Document line** under it in every column: the file name's first 16 letters + "…" (no .pdf), small grey, two lines at
    most, full name on hover, a link opening the PDF at the document's (first) form page like the Income Summary.
  - Tests: `tests\test_form_tabs.py` (now 18; + box groups, the add-up note, `_box_rows`' five numbers, the SSN search, the SSN on
    documents / columns). Tried in the browser (Sample, 1400 px wide): 8 columns, the SSN / Name and Document lines, Box A /
    Box D groups, a box A correction → the ST totals' sums and the Income Summary's ST (A) line follow.
  - Full suite: 88 passed, the known `test_cases_found`. Both sample clients = the archive (this computer); Sample = the
    archive in the browser (0 differences).
  - **Speed (Sample, Run check with the prior-year return, nothing kept from before):** this computer - with the first SSN
    search (every page read again) 40.1 s / 31.7 s (first / second run), with the form-pages search 28.0 s / 28.6 s; the
    browser's archive check 75 s (it was 105 s before the SSN search; the 131 s measured with the first search ran beside the
    test suite, so it was too high). Some readers now also hand the page's words to their helpers instead of reading the page
    twice. The page-text memory in `core\pdfengine.py` is on the pending list (2026-11-23 item 2).
  - Samples: no 1099-B box group is out of balance (no note). Names: the masked prior-year return gives no names, so the
    samples show the SSN alone; several samples carry a third last 4 (probably left from masking).
- **2026-11-24 — form tabs: only the client's types** (Lady): every form tab, W2 included, shows only when the client has at
  least one document of that type (skipped files don't count, excluded ones do - their tab lists them). One list
  (`core\formview.py` `TABS`, W2 first, then alphabetical) instead of TABS + TABS_IF. The Summary tab always shows; a document
  added later gets its tab when the page is drawn again. The archive check doesn't compare the tab list (the archive had
  "Form view coming soon" tabs), so no intended difference was needed. Test: `tests\test_form_tabs.py`.
- **2026-11-24 — step 4, part 1 built: Verify return, the plain conversion** (Lady: "We move to step 4"):
  - The archive's 4 addresses moved unchanged into `web\py\pages\verify.py` (the page, Check, the checklist, Save review);
    `templates\verify.html` almost unchanged. Nothing new in what it checks.
  - **Picking the files:** Browse… = the browser's file window (PDFs); the file is copied into the tab, the field shows its
    name. Before reading, the stuck-PDF guard opens each picked PDF with the desktop's 90 s (`web\index.html` guardVerify);
    a stuck one gets the desktop's message and is not read. The prior-year return picked again (another copy) is refused
    as before (compared by content - each pick gets its own place in the tab).
  - **Master checklist = a file on the shared drive** (question 2, Lady: option (a)): *Choose the master checklist file…*
    (or *Create a new one…*) once; Chrome keeps the file's handle (IndexedDB) and finds it again next session, asking once
    if it needs to (*Allow access*). Its text is kept at `core\verify.py` MASTER in the tab, so master_load / master_save are
    unchanged, and each change is written back to the shared file. Without it: the built-in list, and the save says
    "not kept for other clients". A checklist not changed yet starts again from the shared list when it is connected; one
    already changed keeps its lines, but only the shared list's lines are master lines (found in the browser test: before,
    a save pushed the 9 built-in lines into the office's file).
  - **Save review (Excel):** into the work-in-progress folder when Chrome lets the app write there (a folder added with
    Add a folder… or chosen with Choose a folder… - kept as `r["places"]`), otherwise downloaded. Same file name.
  - **Proven against the archive** (`tools\parity\scenario.py` `verify_page`: a fresh run without the UT print, the page,
    the UT print picked and checked, a tick + comment, the checklist with a line for this return and one for every client,
    Save review): the check result, the saved work, the master list and the **review Excel cell by cell = python-final on
    both sample clients** (this computer), and Sample in the browser (*Check against the archive*: every sheet and page,
    Verify included, 0 differences). The archive reference was made again to add this page; its other parts are unchanged
    (checked; K-1_Sample's by-hand heading now holds "(date)", which the check already left out).
    The review's "saved <time>" heading is left out like the other clock times.
  - **Readers changed after the archive** (1099-R / NEC / MISC / 1098-E per form, 1099-B five numbers per 8949 box): no
    difference on those documents - the UT check sheet, the review Excel and its Documents sheet match the archive. (Sample
    has a 1099-R; no NEC / MISC / 1098-E; no 8949 box out of balance.)
  - Not tested: the checks without the input screens (no sample has a finished 2025 return - question 4); Chrome's real
    file windows and its permission prompt for the shared file (the test browser can't click them; tried with the browser's
    own storage, which has the same interface).
  - Tried in the browser (Sample): Run check → Verify return → Browse… the UT print → Check (14 data-entry differences, 7 UT
    entries with no document) → a tick, a checklist note → Save review → `Review 2025 - Sample.xlsx` in the client folder;
    the remembered master file found by itself on a new run, a Stays Y line written back to it.
  - Tests: `tests\test_verify_page.py` (4: stuck PDF, prior-year return again, folder or download, the master file). Full suite: 92 passed, the known `test_cases_found`.
  - Next (part 2): the K-1 section, then the entry check's old page and Excel addresses go.
- **2026-11-24 — new test case `tests\samples\1040_Complete` + Verify return fixes** (Lady):
  - **Draft answer key** made (`tests\make_key.py 1040_Complete`), nothing ticked - Lady checks it. Roles: the 2024 return =
    Prior-year return, the 2025 return = Current-year return, `UT_data_entry.pdf` = UT input screens, every other file a
    Document (the `Sch E` sub-folder isn't read - a case is its top-level files). Rows: Documents 383, Summary 25, UT check 35.
    No archive reference for it (Lady). Sample unchanged.
  - **Role guess fixed** (`tests\harness.py` `guess_roles`): the 2024 return also passed the "looks like a UT print" test, so
    it was only tried as a UT print (the real print won) and the 2025 return became the prior-year return. A file that loses
    the UT pick is now still tried as a return.
  - **Digital Assets Transactions on the UT print** (`core\utscreens.py` `_digital_assets`, Lady): the section is printed
    misaligned - on a record's first line each value sits one column right of its header (units sold "1" under "1=S,2=L",
    the term under "Force", the price cut off). Now its own section (before, it was read as part of "Capital Gains and Losses"
    above it, with those columns): the gain / (loss) comes from the second line's **AMT Gain -Loss** column (its TOTAL is the
    sum), the term from the digit under "Force" (none = short), the box from "H/K" / "I/L" by term. The units and the price
    are never used, so the "1" entries under *UltraTax entries with no document* are gone. New case: Koinly Schedule D B/H
    649, C/I -140, F/L 5 now tie (UT 648 / -140 / 5, boxes H / I / L), on this computer and in the browser.
    Test: `tests\test_verify_page.py` `test_digital_assets_misaligned_print` (made-up words laid out like the print).
  - **2 · UltraTax entries with no document:** screen, entry, what, amount and page only as wide as needed, side by side on
    the left (a long entry wraps); the comment takes the rest of the line.
  - Seen on the new case, not changed: Koinly Schedule 1 line 8v 225,816 vs UT Other income 21,033 ("not entered"); a K1-3
    "Ordinary business income" line under no-document entries (the K-1 section, part 2, takes the K-1s).
  - Full suite: 95 passed + the new digital-assets test, the known `test_cases_found`; Sample and K-1_Sample still = the
    archive (their UT prints have no Digital Assets section).
- **2026-11-24 — read documents are corrected on their own screen, not on the Summary** (Lady: "Go, build the lock"; her
  rule, never written down before):
  - **Locked on the Income and Deduction Summary:** the corrected amount and Fed. w/h of every document the program read and
    of every K-1 line (`core\income.py` `where_to_correct` -> the row's `lock` = where to change it: "the W2 tab (Document
    inventory)", "the 1099-Comp tab …", "K-1 UT (Open K-1 Tab)"). The boxes are read-only; a key typed or a paste in one
    shows "Read from the document — change the amount on <screen>." (`templates\summary.html` lockWarn). The save refuses a
    new amount too (`web\py\pages\summary.py` `_without_locked`): only the comment is taken.
  - **Still typed on the Summary:** not-read documents, lines added with +, add-backs, the Schedule C / E box results, and
    the crypto reports' Schedule D / Schedule 1 rows - they have no screen of their own yet, so locking them would leave
    nowhere to correct them (when they get a form tab, `where_to_correct` locks them by itself). Inventory lines were
    read-only on the Summary already (changed on the inventory).
  - **Corrections saved before** (an older work in progress) **are kept** (Lady): they still count, and the row says
    "corrected here before amounts from documents were locked — still counts; move the correction to <screen>". A new amount
    can't replace it.
  - **Archive check:** the scenario's test correction typed on the first document row (a W-2) is now refused, so it moved to
    the first row still typed on the Summary (a crypto report's row, a Schedule C / E result or a not-read row) - in both
    apps - and the archive reference was made again (its other parts unchanged, checked). Intended difference written in
    `design\conversion_plan.md`. Side effect seen: the scenario's W-2 form-tab correction (12,345.67) now reaches the summary,
    as it should - before, the old summary correction on the same row hid it.
  - Tests: `tests\test_lock.py` (5: which rows lock, a new amount refused but the comment kept, a typeable row still takes
    one, a saved correction kept and not replaceable, the locked boxes on the page). Tried in the browser (Sample): 23 locked
    boxes; a key typed in the W-2's corrected amount -> the warning under it, the amount unchanged.
  - The archive check leaves out the two new row fields `lock` / `kept` (new, not different - like `src_path`). K-1_Sample
    has only K-1 lines, all locked, so its scenario no longer types a correction or a tick (Sample still covers both).
    Full suite: 99 passed + both archive cases = the archive (re-run after the fields were left out), the known
    `test_cases_found`. The in-browser archive check was not re-run for this change (same Python and template).
- **2026-11-24 — brief `design\brief_2026-11-24_k1_documents.md`, step 1 built: K-1 tabs in the Document inventory**
  (Lady: "step by step"; her answers first - pending list 2026-11-24 item 3):
  - **K-1 1065 / K-1 1120-S tabs** on the form-tab grid, shown only when a K-1 of that form was read, in the alphabetical
    order (after the 1099s); 8 K-1s per tab (`K-1 1065_2` …) + Total. **One column per K-1** - a PDF with several K-1s gives
    one column each (#13a, #13b …), each linking to its own page. Header: the partnership name (else the file name, with
    "Partnership name not read"), the EIN on hover; SSN / Name (box E's last 4); the Document line. `core\k1tab.py`.
  - **Rows:** Part II (G, H1, J beginning / ending %, K ending liabilities, L beginning / ending, M, N) - shown when a K-1
    on the tab has them, correctable; **Part III box lines** in box order with their code and description (`k1_codes.py`;
    1120-S: `codes_1120s.py`), a line showing when any K-1 on the tab has it; a K-1 without that line has an empty cell.
    **"See statement"** lines: orange "See statement", red "Missing amount — see statement" until a line is added under it
    with its **+** (code dropdown pre-set to the printed code, amount); **+ Add line** (box + code typed, e.g. 13W) for a
    line the face doesn't show - an added line shows "(added)" and goes with its ↺. Under each 11 S line its **term**
    (Short-term / Long-term, Lady's answer 2). **Decisions:** "Same partnership, other amounts — count this K-1?" (only on
    the K-1s the copy check marks) and "11 ZZ goes to Schedule E" (only on K-1s with 11 ZZ). Lines printed as zero are left
    out, as on K-1 UT.
  - **Verified:** one tick on top of each K-1 column ("Verified (against the K-1)", a mark `k1ver|<column>`), no ticks on
    the left; the status line counts K-1s verified.
  - **Corrections** are kept apart like every form tab, in the client's one work in progress (Lady's answer 1):
    `r["formview"]["k1065" | "k1120s"][<document id>#<page in the PDF>]`. `k1tab.corrected(k, edits)` = the K-1 with them
    worked in, as if read (the amount read kept in "read"; an added line like a statement amount, the "see statement" line
    it answers goes; 11 S term / 11 ZZ flags as K-1 Verification set them). Tested: the same correction gives the same K-1
    summary (`k1_summary.build_summary`) as the old route (K-1 UT's box correction, its added line, K-1 Verification's
    11 S / 11 ZZ) - one calculation.
  - **Buttons on the K-1 tab:** K-1 UT (1120-S: "not built yet", greyed) and K-1 Verification (`?form=`) - from the Summary
    every `/k1v/` link now opens in the K-1 browser tab (`web\index.html` go). 1120-S tab: "not added to the Income Summary
    yet (no routing rules)".
  - **State K-1s:** a K-1 document with no federal K-1 read is listed under the K-1 1065 tab ("No federal K-1 read …"), no
    column. (K-1_Sample has none as a file of its own.)
  - **Not yet (later steps):** the tab feeds nothing yet - the Income Summary still comes from "Add to Income Summary"
    (step 2), and K-1 UT / K-1 Verification still keep their own corrections (steps 3-4); their old saved work is carried
    into the tab in step 5. Until then a correction typed in the tab shows only in the tab.
  - Tests: `tests\test_k1tab.py` (6: rows, nothing corrected = as read, same summary as the old route for a box correction /
    a statement line / 11 S + 11 ZZ, Part II, Sample's columns and tab, K-1_Sample 32 columns on 4 tabs, #13a …).
    Full suite: 107 passed (test_sample_tabs now expects the K-1 tab), the known `test_cases_found`; the archive check is
    unchanged (it compares no tabs). Tried in the browser (Sample): the K-1 1065 (3) tab, its rows, + on the 20 AJ "see statement" → the line added under
    the right K-1 and the warning gone, a Verified tick ("1 of 3 K-1s verified").
- **2026-11-25 — brief K-1s as documents, step 2 built: the Income Summary from the K-1 tab** (Lady: "Go, step 2"):
  - **Automatic:** the Summary's K-1 lines are worked out on every drawing from the K-1 1065 tab's corrected K-1s
    (`core\k1tab.py` `package`): every 1065 K-1 with its tab corrections, the copies that don't count left out (the tab's
    Count / Don't count, as the page's Add did), then the same two steps Add used - `build_summary` and
    `handoff.build_package` - so the rows and keys ("k1|<EIN>|<line>") are the same. A tab correction is per document, like
    every form tab. `runcheck.summaries` passes it to the income summary; the old package (`r["k1"]`) is no longer read.
  - **Gone:** K-1 Verification's "Add to Income Summary" button, "changed since added — add again" (K-1 box and the box of
    problems), the K-1 box's **Remove** (its address stays, does nothing visible). The K-1 box says "n K-1s on the Income
    Summary, from the K-1 1065 tab". The K-1 tab shows the "Refresh the income summary" banner after a change that feeds it
    (box lines, added lines, 11 S term, the decisions - not Part II).
  - **Locked:** a K-1 line on the Summary says "change the amount on the K-1 1065 tab (Document inventory)"; the warning has
    an **Open it** link that opens the Document inventory on that K-1's column (it flashes) - every locked row has it (a
    document's first column for the other form tabs; `forms.js` `fvOpenCol`).
  - **Manual lines stay manual:** "minus losses carried over …", the add-backs, + lines (they were never in the package).
  - **Same results:** with no corrections, the Summary's K-1 lines = what Add made, on Sample (3 lines) and K-1_Sample (52)
    - neither has a copy that doesn't count.
  - **Archive check (intended differences, 2026-11-24 in `design\conversion_plan.md`):** the scenario no longer clicks the
    K-1 box's Remove (gone), and in the K-1 pages part compares the package Add built but not the income summary after it
    (the Summary no longer takes that package, so K-1 UT's 777 correction doesn't reach it). The reference was made again;
    its other parts are unchanged (checked); `k1col` (a K-1 line's column) is left out as a new field. Both sample clients =
    the archive.
  - Tests: `tests\test_k1route.py` rewritten for the new route (lines on the Summary from the start, a tab correction
    reaching it, back after reopening, no Remove / Add); `test_k1prep` keeps the export part (K-1 UT still keeps its own
    corrections until step 3); `test_k1s_page` and `test_lock` follow the new texts. Full suite: 104 passed, the known
    `test_cases_found`, and two 1040_Complete answer-key tests - two files were taken out of that folder (the Coinbase 1099-DA
    and the Koinly Form 8949 statement), their rows are still in the key (`tests\make_key.py 1040_Complete` drops them; left
    for Lady, who is checking that key).
  - Tried in the browser (Sample): the K-1 box "3 K-1s on the Income Summary, from the K-1 1065 tab"; a key typed in a K-1
    line on the Summary → the warning with **Open it** → the K-1 1065 tab, that K-1's column flashing; box 1 corrected on the
    tab → "K-1 amounts changed — … Refresh the income summary" → the Summary's K-1 line shows -20,000.
- **2026-11-25 — look and feel, pending list 2026-11-24 item 4 a–h built** (Lady: "Go, list first"):
  - **a. Column tint:** a ticked column gets the light green on every cell, header to the last row (not the Total column),
    unticking takes it off; boxes stay white; display only. K-1 tabs (the Verified tick, `forms.js` refresh), the Schedule E
    box (each property's Reviewed ✓) and the Schedule C box (its "This year" column) - one shared helper
    `static\ui.js` `tintColumns`.
  - **b. Schedule E:** the property's name / address is a box two lines tall and the text wraps (`sche.js`, `textarea.ename`).
  - **c./d. K-1 tab "See statement":** only "See statement" (the red "Missing amount" is gone). Under it a code + amount pair
    is always there (code pre-set to the printed one until a line is added); leaving the amount box (Tab / Enter / click
    away) with a code makes the line at once and a new empty pair shows; an amount with no code makes no line - the pair is
    outlined red with "Pick a code". No Add button. A second line with the same code is kept as its own line (`a:20Z~2`,
    `core\k1tab.py`).
  - **e. ×:** an added K-1 line has × (remove) where the other lines have ↺; the Income and Deduction Summary's + lines have
    a × after the description box (the line goes, the totals and the saved lines follow).
  - **f. K-1 tab buttons:** K-1 UT and the renamed **K-1 Detail** (was K-1 Verification - its page title / heading, the
    reviewer copy, the K-1s page, the tooltips) under the table, at the small size.
  - **g. Buttons inside the boxes:** one size on every page - the small one ("Choose a folder…": .82rem, 7 × 14 px); widths
    still equal per page (`ui.js`), measured at that size.
  - **h. "Add a line":** the last row of the K-1 tab's box lines - in each K-1's column a box / code dropdown (every code of
    the list; a box without codes on its own) + amount, made the same way as d; the × takes it off. Replaces the "13W"
    prompt.
  - Tests: `test_k1tab` + the same-code case; `test_k1s_page` follows the new name. Full suite: 105 passed, the known
    `test_cases_found` and the two 1040_Complete key rows of the files taken out of that folder. Tried in the browser
    (Sample): every item above (the K-1 tab, Schedule E / C ticks, a Summary + line removed with ×, one button size).
- **2026-11-25 — Reconciliation Summary (Excel) built** (Lady: pending list 2026-11-24 item 2; her answers 2026-11-25; K-1 UT,
  step 3 of the K-1 brief, skipped for now):
  - **One workbook, seven tabs in Lady's order** (`core\recon.py` `recon_xlsx`):
    - **Notes** - the structure only, nothing from the app (Lady): the heading block labels (Entity Type, Tax Year, Accounting
      Method, Preparer, Reviewer, Date), then Questions (✓ / question / answer, notes, document links), Documents needed,
      Prep comments & notes (reminders for prep & self-review, notes for reviewer, notes for next year), Reviewer comments,
      each with empty ☐ lines;
    - **Document Summary** - the Document inventory (the same cells as the old Excel's Documents sheet, notes included);
    - **Income Summary** - the Income and Deduction Summary with its comments (the same sheet: its drawing moved, unchanged,
      into `core\excel.py` `income_sheet`, shared with the old Excel);
    - **Client Info** - the Karbon Summary (question, answer, ✓) and the Client Summary items (✓) - only those (Lady);
    - **Schedule C** - each business: this year's lines (no last year), its Reviewed ✓, a comment line when it has one;
      "total only" = the net profit line;
    - **Schedule E** - each property one column: type, days, lines 3-22 this year, its Reviewed ✓, notes / source; a property
      with nothing typed this year still has its column (blank);
    - **K-1 Summary** - one column per K-1 like the K-1 tab (Part II, the box lines with code and description, a Total
      column), the tab's corrections worked in (`k1tab.corrected`), no comments; 1065 first, then 1120-S.
  - **Saved like the review Excel:** "Reconciliation Summary <year> - <client>.xlsx" into the work-in-progress folder when
    Chrome lets the app write there, otherwise downloaded (`web\py\pages\summary.py` `recon_save` / `recon_file`).
  - **Summary's bottom bar:** **Print Page** gone; **Income and Deduction Summary (Excel)** replaced by **Reconciliation
    Summary** (what is typed is saved first). The old Excel's address stays (the archive check downloads it), no button.
  - **Fixed on the way:** the page frame's `goTo()` (`web\index.html` SHIM) resolved an address against `location.href`,
    which is "about:srcdoc" inside the frame, so a relative address failed - the new download, Verify return's "Save review"
    when it downloads, and the inventory's "Send to AI tab" (`goTo('/ai/…')`). It now resolves against the page's base
    address.
  - Tests: `tests\test_recon.py` (6: tabs and name, Notes = structure only, Income / Document sheets = the old Excel's cells,
    K-1 Summary one column per K-1 with a tab correction in it, Schedule E this year only, folder or download). Tried in the
    browser (Sample): the bottom bar, the button → "Downloaded: Reconciliation Summary 2025 - Sample.xlsx". Full suite: 111
    passed, the known `test_cases_found` and the two 1040_Complete key rows of the files taken out of that folder.
- **2026-11-25 — opening a work in progress: two fixes** (Lady):
  - **1. Merge, don't replace** (`core\runcheck.py` `open_work`): work opened with documents picked too now uses the saved
    documents **plus** the picked ones (before: only the picked ones when any were picked). No duplicates, matched by
    fingerprint: a saved document picked again - renamed or moved - counts once (a saved file not found gets its id from the
    work's own fingerprint table, by name). A saved document that can't be found stays on the list - the Summary's "not found"
    line, like moved files - and its saved work stays.
  - **2. The client check by content, not file name** (`same_client`): the prior-year return picked now vs the one saved with
    the work. Same fingerprint = OK, even renamed. Otherwise the taxpayer on page 1 of both (`return_person`: last name +
    first word of the first name, and the last 4 of the SSN when both show it): same person = OK (a re-printed copy);
    another person = refused, both names in the message, "Clear one of them and run again." kept. The work now remembers its
    return (`pyret_id` = fingerprint + taxpayer name / last 4, `core\wip.py` snapshot). Work saved before has no such record:
    its return is read if it can be found by name under the work's folder; if not, the file names decide, as before.
  - The archive check leaves `pyret_id` out (new, not different).
  - Tests: `tests\test_wip_open.py` (4: a WIP + one new document keeps every saved document and its edits, a missing one
    listed not found; a saved document picked again under another name counts once; a renamed copy of the prior-year return
    opens the WIP, an older WIP with its return gone falls back to the names; another client's return refused with both
    names).
  - Full suite: 115 passed (the archive check included), the known `test_cases_found` and the two 1040_Complete key rows of
    the files taken out of that folder. Not tried in the browser (no page change: the same Run check code).
- **2026-11-25 — Verify return: the K1-2 screen read box by box** (Lady: the K-1 interest is on "Schedule K-1, 1065/1120S -
  Current Income", boxes 1-11ZZ for 1065 / 1-10ZZ for 1120-S, but Document verification said "not entered"):
  - **Why:** the K1-2 screens were read like any screen - only amounts written with a comma or a point, all as one "K-1"
    category - so a K-1's interest of 1 was never read, and nothing on K1-2 could match a K-1's interest / dividend / gain line.
  - **Now** (`core\utscreens.py` `k1_current_income`): the K1-2 screens (one per K-1 unit) are read box by box by the K-1
    entry check's own reader (`core\k1v\screen_parser.py` - one reader for the K-1 screens), each box into the category the
    1040's K-1 lines use (`K12_CAT`, as `k1_summary.k1_section_rows`): 5 interest, 6a dividends, 8 short-term, 9a + 10
    long-term, 2 + 3 + 7 rental, 1 + guaranteed payments + box 11 ordinary, 11C §1256, 11 S short / long by its label. 6b,
    9b, 9c are left out (inside 6a / 9a on the 1040). An entry is labelled "Unit n · <partnership> · <box> <label>".
  - **Result:** Sample and 1040_Complete - the K-1 interest lines (1 and 2) now tie with their K1-2 entries; the K1-2 box 1
    entry is matched to its K-1 line (nothing left under "UltraTax entries with no document").
  - **Intended difference from the archive** (it read K1-2 the old way): the archive check gives the lines matched to a K1-2
    entry today's result (UT check sheet, the review Excel's UT sheet) and compares everything else (`tests\harness.py`
    `k12_lines` / `apply_k12_ut_check` / `apply_k12_review`). Written in `design\conversion_plan.md`.
  - **The answer keys still say "not entered"** on the K-1 interest rows (they were drafted from the old reading): Sample (2
    rows: K-1 page 1001 / 2001 Interest) and 1040_Complete (2 rows: the two Lifelike Capital Fund K-1s' Interest) - those
    4 rows now fail `test_samples` (key "not entered", now "ok"). **Set to "ok" on 2026-12-01 (Lady: "yes")** - the "Expected"
    cell of those 4 rows only ("Checked" left blank for Lady); both keys' UT check sheets pass. The known failures are now 3:
    `test_cases_found` (K-1_Sample has no key) and the 1040_Complete Documents / Summary rows of the two files taken out of
    that folder. Full suite otherwise: 114 passed (the archive check included), the known `test_cases_found`
    and the two 1040_Complete key rows of the files taken out of that folder.
  - Test: `tests\test_verify_page.py` `test_k1_current_income_screen_read_box_by_box`. The Verify return K-1 section (step 4
    part 2) - the full K-1 entry check per K-1 - is still to come.
- **2026-11-30 — "Save my work in" folder + K-1 "See statement" + (pending list 2026-11-26, Lady: "apply the changes"):**
  - **First page, "Save my work in"** (under Documents): **Pick a folder…** (Chrome's folder window, read + write) and ✕.
    **Add a folder…** fills it with that folder (the note says so; Pick a folder… changes it). The work in progress is saved
    in it after every change, and the K-1 work file next to it (`core\runcheck.py` `run(save_in=…)` / `put_back_work`): the
    folder shown is where the work goes. Work continued from a file inside that folder (or a sub-folder) keeps its own file;
    continued from elsewhere: a new file in the folder. No folder: the old rule (next to the Karbon letter / prior-year return,
    where the app may write).
  - **Remembered:** the last folder picked with Pick a folder… is kept in this site's storage (IndexedDB, like the master
    checklist) and shown at the next start ("The folder picked last time"); Chrome's "allow" question comes at Run check (the
    click). A folder that only came from Add a folder… is not remembered (so a client folder doesn't become the next client's
    save folder). ✕ forgets it.
  - **.bak kept:** the work-in-progress files already in a picked folder are copied into the tab at Run check, so the first
    save of the session keeps the old one as `.bak`, as always.
  - **"Saved hh:mm — <file> in <folder>"** on the bar at the top of the pages (every page), after each save; a failed save
    shows "Not saved: <why>" in red; no place to save: "Work in progress isn't being saved — Save as… on the Summary".
  - **Save as…** on the Summary (replaces Choose a folder…; Verify return's message points to it): Chrome's save window, name
    offered = the usual WIP name; then the work is saved into that file after every change (`pages\summary.py` `wip_saveas`).
    Chrome gives that one file only, so the K-1 work file and the Excel files can't be written next to it (the Excel files are
    downloaded; the K-1 work isn't kept until it moves into the one WIP - K-1 brief step 5). The old `/wip/<run>/folder`
    address stays (no button).
  - **No "safety copy in the browser"** (Lady's point 3) in this build: with no folder, the work is kept only after Save as….
    Described later the same day - pending list 2026-11-30.
  - **Fixed on the way:** a folder picked to save in had nothing in the tab yet, so the first write failed ("No such file or
    directory") - `pages.save_work` now makes the folder first (Choose a folder… had the same gap).
  - **K-1 tab, "See statement" lines:** no code dropdown - the code is printed on the line, so it shows as text ("20 AJ") with
    an amount box under it; leaving the box makes the line. After that, a **+** beside "See statement" opens another amount box
    (same code, kept as its own line, `20AJ~2`). A "See statement" line with no code: no box - use **Add a line** at the end
    (its dropdown is unchanged). `static\forms.js` `k1Pair` / `k1Commit`.
  - Tests: `tests\test_save_folder.py` (5: saved in the folder picked, no folder = the old rule, continued inside / outside,
    Save as…, the Summary's Save as… line). Full suite: 119 passed (the archive check included); the 5 known failures
    (`test_cases_found`, the 1040_Complete key rows of the files taken out of that folder, the 4 K-1 interest rows waiting for
    Lady's OK - 2026-11-25). Tried in the browser (the browser's own private storage as
    the folders - Chrome's real folder / save windows and its permission prompt are for Lady to try): Pick a folder… → Add a
    folder… fills it → Pick a folder… again → Run check → the WIP in the picked folder, the old one kept as .bak, "Saved 22:33
    … in Work Folder"; a comment typed → the time moves; after a reload the folder is shown again ("picked last time"); no folder
    → the red line + Save as… → saved into the chosen file, "Saved 22:34 — my work.json"; K-1 tab: 20 AJ amount 1,500 → the +
    → 250 → two added lines, both in the saved WIP. No page errors.
- **2026-12-01 — safety copy, Download WIP, the WIP name** (pending list 2026-11-30, Lady: "Go"):
  - **WIP name** "1040 Ultimate WIP <year> - <client>" (`core\runcheck.py` `wip_client` / `wip_year`, `core\wip.py` `label`):
    - client = the client folder added with **Add a folder…** (never the Save my work in folder) → the taxpayer on the
      prior-year return (page 1) → the client's name on the Karbon letter (the name over their answers) → a W-2's employee
      (box e; the 1099 readers keep no recipient name) → "Client <yyyy-mm-dd hhmm>" (the time of Run check). Names printed in
      capitals become "Jane Doe". The tab's own place names ("_files", "pyret" …) never count.
    - year = the prior-year return + 1 → the tax year on most documents → last calendar year (this season's returns). Only the
      name: `r["cy_year"]`, which the summaries use, is unchanged.
    - **Never the same name for two clients** (`wip.new_path` / `same_work`): a file of that name already in the folder that is
      another client's (another prior-year return - fingerprint or taxpayer - or, without one, no document in common) → the new
      file gets the date and time added ("… - Smith 2026-12-01 1602.json"). The same client's file is saved over (.bak first).
    - Before: the taxpayer's name was never used (the reader `read_people` leaves names blank), so the name was the folder of
      the first file picked - with single files, an in-memory place name.
    - The page passes the client folder (the first document's folder from Add a folder…); the tests pass the case folder
      (`tests\harness.py`), so the samples keep their names ("Sample") and the archive check is unchanged.
  - **Safety copy** (`web\index.html` safetyCopy / offerSafety, `pages.safety_copy`): after every save Python hands the work to
    the page with its name, the prior-year return's fingerprint and the documents' ids. No place to save, or the save failed →
    kept in this browser's storage (IndexedDB, key `safety:<id>`, one copy per run, the 30 newest kept) and the top bar says
    "Saved in this browser only hh:mm — Save as… to keep it with the client" (a failed save: "Not saved (<why>) — saved in this
    browser only"); the Summary's line says "Saved in this browser only — Save as… to keep it with the client". Saved in a real
    place (folder or Save as… file) → the copy and any older copy of the same client are deleted.
    **Start page:** "A safety copy of this client's work is kept in this browser: <name> (saved <date, time>). Continue from it /
    Discard it" - when the prior-year return picked has the copy's fingerprint, or (no prior-year return) a document picked
    shares a fingerprint with the copy's (SHA-1 worked out in the page, as Python's). Continue = the copy opened like a work in
    progress (Run check starts; the run keeps the same copy). A re-printed copy of the return (other fingerprint) isn't matched
    here - the work's own check by taxpayer still applies once it is opened.
  - **Download WIP** - a small link beside Save work in progress on the Summary: the work as it is now, named like the work's file
    (`/wip/<run>/download`).
  - Tests: `tests\test_wip_name.py` (5: folder first / no in-memory names, Karbon then W-2 then the time, the year, the label,
    another client's file of the same name → date and time). Full suite: 124 passed (the archive check included - the samples
    keep their names), the 5 known failures (2026-11-30). Tried in the browser (the samples, the browser's own storage as
    folders): no folder → "Saved in this browser only", the copy kept and updated after a comment; the app reloaded → the same
    prior-year return picked → the offer → Continue → the comment back, still one copy; Save as… → "Saved 16:01 — chosen.json",
    the copy gone; documents only → the name "Client 2026-12-01 1602", Download WIP → that file name; a save that fails
    ("disk full") → "Not saved (disk full) — saved in this browser only"; documents only → offered, with another prior-year
    return → not offered. No page errors.
- **2026-12-01 — brief K-1s as documents, step 3 built: K-1 UT read-only for numbers** (Lady: "K-1 steps 3–5"; step by
  step, stopping after each):
  - **K-1 UT's numbers come from the K-1 1065 tab** (`core\k1v\prep.py` `build(…, tab=)` / `_rows_tab`, `core\k1tab.py`
    `for_k1ut`): each K-1 with the tab's corrections worked in (`k1tab.corrected` - one calculation, as the Summary's). Per
    document = as read; corrected amount = the tab's (light pink when changed, note "corrected (read …)"); the lines added in
    the tab under a "see statement" line follow it ("from statement"), lines added from a statement with no such line next,
    the "Add a line" lines last ("added line") - the old page's order, so the export doesn't change. Count / Don't count and
    unticked checkboxes come from the tab too.
  - **Read-only:** no amount boxes, no +, no "+ Add line", no Count / Don't count boxes (it says "Counted / Not counted —
    chosen in the K-1 tab"). A click on an amount: "Change this in the K-1 tab — Open it"; each K-1 card's header: "Change in
    the K-1 tab" (+ "Verified ✓" when ticked in the tab). The link brings the Summary forward on the K-1 1065 tab at that
    K-1's column, which flashes (`web\index.html` `openCol`, `web\k1tab.html` - from the K-1 browser tab it brings the 1040
    tab forward). A "see statement" line with nothing under it: "Missing amount — add the statement line in the K-1 tab".
  - **Still changed on K-1 UT:** the partner (last 4) and the ✓ checked for UltraTax. The save ignores `pcorr` / `pline` /
    `dup` sent to it (`prep.save`, `EDITABLE`). The old editing code (`_rows`, `_pline`) is gone.
  - **Banner:** "… still to verify: n K-1s not Verified in the K-1 tab, n lines not checked for UltraTax …".
  - **The K-1 entry check** (its page and Excel, no link) takes the same numbers from the tab (`prep.for_check(run, tab)`),
    worked out again when opened.
  - **Not yet (step 5):** older work's K-1 UT corrections / added lines / Count choices and the Interpreter's statement amounts
    are not carried into the K-1 tab yet - until step 5 they no longer show on K-1 UT. K-1 Verification (the Interpreter) still
    has its own inputs until step 4.
  - **Archive check (intended difference, `design\conversion_plan.md` 2026-12-01):** the scenario makes its corrected amount
    and statement amount in the K-1 tab in this app; the UT data entry CSV, the by-hand list, the entry check and its Excel =
    python-final on both sample clients; K-1 UT's page data, the state's `pcorr` and the old Add package are left out.
  - Tests: `tests\test_k1prep.py` follows the new route (corrections made in the K-1 tab with the page's own save; K-1 UT
    refuses them; the export takes them); `test_ut_export_format` uses `_rows_tab`. Full suite: 124 passed (the archive check
    included), the 5 known failures (2026-11-30). Tried in the browser (Sample's 3 K-1s):
    13 AE corrected to 2,500 in the K-1 tab → K-1 UT shows 2,408 / 2,500 (pink), no input boxes, the banner's "still to
    verify", a click on 2,500 → "Change this in the K-1 tab — Open it" → the Summary on the K-1 1065 tab at that K-1's column.
    No page errors. The K-1 browser tab's link (pop-ups on) is for Lady to try in Chrome.
- **2026-12-01 — brief K-1s as documents, step 4 built: K-1 Detail (K-1 Verification) information only** (Lady: "Go, step 4"):
  - **Its K-1s are the K-1 tab's** (`web\py\pages\k1.py` `_from_tab`): each with the tab's corrections worked in
    (`k1tab.corrected`: amounts, added statement lines, 11 S term, 11 ZZ), Count / Don't count from the tab, 1065 and 1120-S
    each from its own tab. Its totals page and Excel summary are worked out from them (`build_summary`; no box corrections).
  - **Line at the top:** "Information only — the Income Summary is the official total. The amounts here are the K-1 tab's …".
  - **Removed from the page** (`templates\k1v\report.html`, `INFO`): the Statement amounts boxes, "remove" on added lines (they
    say "Added in the K-1 tab"), the 11 S Short-term / Long-term and 11 ZZ Schedule E / 1 ticks (now text: "Capital gain:
    Short-term — chosen in the K-1 tab", "Reported on: Schedule E — chosen in the K-1 tab"), Count / Don't count (text), the
    "K-1 UT: corrected to …" tag, the totals page's Correction boxes (read-only; its Excel gets no corrections). Old statement
    amounts / ticks saved on this page are not used for a client's K-1s (step 5 carries them into the tab).
  - **Kept:** the K-1 view (and the "as tabs" view), Verified ticks and comments per line, partnership comments, UT #, Calculate
    totals (totals page, 8582), Excel summary, print, reviewer copy, Save / Load my entries. A K-1 run with no client (none in the
    app since the stand-alone reader went) keeps the old page.
  - Found in the browser, not by the tests: the page's script used `INFO` before it was declared, so nothing was drawn - fixed
    (the tests don't run the page's script).
  - Archive check: unchanged - both sample clients = python-final (the scenario's statement amount and correction are made in
    the K-1 tab since step 3, so the totals and the Excel summary come out the same).
  - Tests: `tests\test_k1s_page.py` `test_k1_verification_is_information_only` (a tab correction and an added 13 W line on the
    page's K-1s, the "Information only" line, no box corrections). Tried in the browser (Sample's 3 K-1s): 13 AE 2,500 in the
    K-1 tab → K-1 Detail shows $ 2,500, no statement / 11 S / 11 ZZ / Count boxes, the 3 K-1 cards drawn. Full suite: 125
    passed (the archive check included), the 5 known failures (2026-11-30).
- **2026-12-01 — brief K-1s as documents, step 5 built: no K-1s page; older K-1 work carried over** (Lady: "Go, step 5").
  The brief is done (steps 1-5).
  - **The K-1s page is gone** (`templates\k1v\home.html`, its addresses `/k1v/` and `/k1v/files/<run>` = Add K-1 PDFs…): K-1 PDFs
    are documents, added with the inventory's **Add more documents…**. K-1 UT / K-1 Detail open from the K-1 1065 tab's buttons
    and from the Summary's K-1 section, in the K-1 browser tab as before (`web\k1tab.html` remembers the page it was opened on).
    Their "←" (and the entry check's) is now **"← 1040 Ultimate (this client)"** (`k1.py` `_back`).
  - **The Summary's K-1 box is now its K-1 section** (no "Open K-1 Tab"): "n K-1s on the Income Summary, from the K-1 1065 tab",
    one line per K-1 (its name opens its column on the K-1 tab; form; ✓ when Verified there), **K-1 UT** and **K-1 Detail**
    buttons, and the two notes below. `core\runcheck.py` `k1_status` (`cols`, `carried`, `diff`).
  - **One file:** the K-1 section's work (K-1 UT's ticks and partner, K-1 Detail's ticks, comments, UT #, the K-1 PDFs of its
    run) is saved **inside the work in progress** (`core\wip.py` `k1_work`, key `k1w`). The old "1040 Ultimate K-1 WIP …"
    file is read once when a work without `k1w` is opened, and never written again (`pages.save_k1_work` = save the work).
    Save as… therefore keeps the K-1 work too now.
  - **Older work carried into the K-1 tab, once** (`core\k1tab.py` `carry_over`, when a work is opened): K-1 UT's corrected
    amounts (`l:`), its added lines and K-1 Verification's statement amounts (`a:` + `au:` = the "see statement" line they sat
    under, or "stmt" when none), the 11 S terms (`s11:`), 11 ZZ to Schedule 1 (`sch11`), Count / Don't count (`dup`). A K-1
    whose column already has tab corrections keeps the tab's. The old keys then leave the K-1 state (`carried` = the day), so
    nothing is carried twice; K-1 UT ticks on those lines follow them to the new line ids. The K-1 section says "Work saved
    before on K-1 UT / K-1 Verification … was moved into the K-1 tab for n K-1s".
  - **Lines added before that differ:** a work saved with "Add to Income Summary" lines (`r["k1"]`) whose amounts differ from
    the K-1 tab's → the K-1 section lists them ("<line>: was X, now Y"), the problems box at the top says "K-1 lines differ from
    the ones added before", and **Forget the lines added before** drops them (`k1tab.old_package_diff`; the K-1 box's old
    Remove address). The Income Summary already shows the tab's amounts (since step 2); nothing changes silently.
  - **Fixed the same day (Lady: "Yes, fix it"):** the K-1 tab's row "11 ZZ goes to Schedule E (not Schedule 1)" did the
    opposite (ticked = Schedule 1). Now it does what it says: **ticked = Schedule E**, and it starts ticked (as read - Schedule E,
    the old default, so the samples and the archive check don't change); unticked = Schedule 1 (`k1tab.flatten` /
    `corrected`). The carry-over turns K-1 Verification's old "Schedule 1" into unticked. A K-1 ticked in the tab before the fix
    (which then went to Schedule 1) now goes to Schedule E, as its label said. Tests: `test_k1tab` (ticked as read, unticked =
    Schedule 1, the same summary as the old route), `test_k1_carry`; the archive check unchanged. Not tried in the browser
    (no page change: the row's value only; no sample K-1 tried there has 11 ZZ).
  - Archive check: the scenario no longer opens the K-1s page in this app (Run check makes the K-1 run); the work's new `k1w`
    is left out of the comparison (new, not different). Both sample clients = python-final.
  - Tests: new `tests\test_k1_carry.py` (5: the K-1 work inside the work in progress and no K-1 work file, older work carried
    once - correction, statement amount under its line, 11 ZZ, a tick following its line, K-1 UT showing it - the tab wins,
    the old K-1 work file read once, lines added before that differ flagged); `test_k1s_page` (no K-1s page, the K-1 section,
    "←" to the Summary; the K-1s-page / Add K-1 PDFs… tests removed), `test_k1prep` / `test_k1route` follow (the K-1 work from
    the work in progress). Tried in the browser (Sample's 3 K-1s): the K-1 section (3 K-1s, a name → the K-1 1065 tab), K-1 UT
    and K-1 Detail from its buttons and back with "← 1040 Ultimate (this client)". Full suite: 127 passed (the archive check
    included), the 5 known failures (2026-11-30).
- **2026-12-01 — 1099-R box numbers apart, export per form tab, page-text memory, clean-up** (Lady: "do this now"; pending
  lists 2026-11-21 item 1, 2026-11-05 items 2 and 5, 2026-11-23 item 2):
  - **1099-R (and MISC / NEC / SA / 1098-E) when the box number is printed apart from its name:** `core\parsers.py`
    `_page_copies` also takes a label whose box number ("1", "2a" …) is a word of its own just left of the name on the same
    row (`_number_left_of`); `_r_extras` finds "IRA/SEP/" with "SIMPLE" on the next line. Test: `tests\test_copies.py`
    `test_1099r_box_number_apart_from_its_name` (a made-up 401(k) 1099-R, 3 copies on one page, amounts with "$"; fails on
    the old code). Not tried on the client's file (not here - masked or made-up files only).
  - **Export for UT data entry on every form tab** (`core\formexport.py`, the button under the table): every form of that
    type, with the tab's corrections (saved first), as the same CSV as K-1 UT's export - "UT data entry <tab> <year> -
    <client>.csv". Follows each tab's own row list, so a box added to a tab is exported too. One row per box with a value
    (blank / 0 / unticked left out), the description in `note`; `doc_id` = the document's id # the form's number in the file;
    `recipient_id` = XXX-XX + the last 4 (W-2 box a, else the form pages' SSN); a brokerage statement split by form
    (1099-INT / DIV / B / MISC / NEC / OID rows); 1099-B as totals per Form 8949 box (1d / 1e / 1f / 1g, the box letter as
    the code), the gain left out (UltraTax works it out); **no 1099-DA** (Lady, same day: "Skip the 1099DA. We will use
    Koinly, that includes + reconciles 1099DA") - no button on the 1099-DA tab, a statement's 8949 boxes G-L left out; W-2 box 12 codes checked
    against the IRS list (`valid_in_ut`), states / localities as the code. `entry` blank (entry rules exist for K-1s only),
    except what the bot can't type: `hand` + reason (a term with no Form 8949 box; only the gain read). No button on the K-1
    tabs (K-1 UT exports them) or on 1099-G / K / 5498 (no reader). **The contract** `design\ut_export_format.md` has the new
    part "Other forms (the form tabs)" (tables Forms, Codes, Text boxes) and rules 2-4 / 6 widened; `tests\test_ut_export_format.py`
    reads those tables and checks made-up forms and every Sample form type (a W-2 correction reaching the export).
    **UT Data Entry reads only K-1s:** these files wait for its Tab maps (W-2, 1099 …) - built there, with Lady.
    Open (decide when UT Data Entry's side for these forms is built): whether "entry blank" stays, or every row gets `bot`.
  - **Page-text memory** (`core\pdfengine.py`): a page's text, words and blocks are kept the first time they are pulled out
    (per file - path, size, last change - and page) and handed back after that (a copy); forgotten at every Run check
    (`runcheck.run`); never kept for a PDF whose pages were cut / added or one opened from bytes. On Sample (Run check with
    the prior-year return) MuPDF is asked 300 times instead of 1,285; the results are the same with and without it (summaries
    and inventory compared), and the archive check passes. Time on this computer: within the noise (pdfplumber is the slow
    part here); in the browser each ask crosses to MuPDF.js, so that is where it saves time.
  - **Clean-up:** `core\k1v\screen_verify.py` no longer borrows from the old return-based check: `norm` moved in (unchanged)
    and the three FYI texts it took from the old map (13AE, 20N, 20V) are in its own FYI list - the same result.
    `core\k1v\verify1040_parser.py` and `verify1040_rules.py` deleted; `verify1040_excel.py` stays (the entry check's Excel).
  - Full suite: 132 passed (the archive check included - both sample clients = python-final), the 3 known failures (test_cases_found, the 1040_Complete Documents / Summary rows of the two files taken out of that folder). Browser (Sample): the archive check 0 differences on every sheet and page;
    the export buttons (W2, 1098-M, 1099-Comp, 1099-R, 1099-SA) download, a W-2 box 1 typed just before the click is in the
    file; none on the K-1 tab.
- **2026-12-02 — fillable PDFs flattened; the Sample K-1s' missing EIN / name explained** (Lady: "Do the other smaller items";
  readers: "we will only need readers for K-1" - the 1099-G / 1099-K / 5498 readers belong with UT data entry, skipped for now;
  per-form reading of SSA-1099 / 1098-T / 1095-A is reader work, left on the list):
  - **Fillable PDFs** (decided 2026-11-02, BUILD_HISTORY "AI (Claude API)"): found first - the PDF engine (PyMuPDF / MuPDF.js)
    already reads what was typed into form fields, but pdfplumber (the K-1, Koinly, prior-year return, carryover and people
    readers) sees only the page and missed it. Now those readers open the PDF through `core\pdfutil.py` `plumber`: a
    filled-in fillable PDF gets a flattened copy in memory (`core\pdfengine.py` `flat_bytes` / `flatten`: the fields' values
    printed onto the pages, comments left alone, no password on the copy, made once per file while a Run check lasts); any
    other PDF is opened as before. The file itself is never changed. The AI's copy of a PDF is flattened too
    (`core\ai\docs.py` `pdf_bytes`). Browser engine: `filledFields` / `bake` in `web\mupdf_bridge.mjs`, `filled_fields` /
    `bake` in `web\py\pymupdf_js.py` (the form's field list is looked at first, so an ordinary PDF costs nothing).
    The UT print reader (`screen_parser`, pypdfium) is unchanged - UT prints aren't fillable.
    No sample PDF is a fillable form, so the samples' results can't change.
  - Tests: new `tests\test_fillable.py` (5, made-up PDFs: pdfplumber sees the typed value only through the helper and the file
    is unchanged; an ordinary PDF as before; an unfilled form; a password-protected form; the AI copy) - pass. **Not run** (Lady,
    2026-12-02: "Do not run the test") at first; both done later the same day with the manual documents (full suite 143 passed;
    the MuPDF.js side tried in the browser - see the next entry).
  - **Sample K-1s with no EIN / name (pending list 2026-11-05 item 7) - not a reader problem:** on the three K-1s in
    `tests\samples\Sample` the masking app typed placeholders over the EIN and partnership name ("12-3456789", "ANONYMOUS") in
    Helvetica; the K-1's own values are in Courier, and the reader takes Part I values in the values' font only, so it treats the
    placeholders as label text. On K-1_Sample (masked another way) it reads a name on 26 of 27 K-1s and an EIN on all 27.
    Not changed: all three Sample K-1s carry the same placeholder EIN, so reading it would make them look like copies of one
    partnership (Count / Don't count). The Sample K-1s keep using the file's fingerprint in their summary keys.
- **2026-12-02 — manual documents built; the Summary + line's ×** (Lady: "do this now"; the plan "Manual documents" below):
  - **× on a Summary + line** sits right of its name now, on the same line (before it wrapped under the full-width name box):
    `templates\summary.html` `span.namex`, `static\style.css`.
  - **Documents typed by hand** (`core\manual.py`): **+ Add document** at the top of each form tab and **+ Add form** (a
    dashed tab button: pick the form type) - issuer, EIN, recipient name, SSN last 4. The document gets an id made by the app
    (16 hex characters, like a file's), is kept in the work in progress (`r["manual"]`, a new key in `core\wip.py` KEYS), and
    its amounts are the tab's own corrections (`r["formview"][<form>]["<id>#0"]`). At Run check / opening the work / each change
    it joins the run's documents (`manual.inject`) as a document with no file - "Manual · no file — <form> <issuer>" in the
    Document inventory and on the Income and Deduction Summary - and its result is worked out from its column by the form's
    own "result again" step, so it reaches the Summary under per document, the UT data entry export (with its EIN and the
    recipient's last 4) and Verify return like a read document. Not listed in the saved files' id table (`core\docid.py`
    fps), so reopening never calls it a file not found; Add more documents… keeps it.
  - **Form types:** W2, 1098-M, 1098-E, 1098-T, 1095-A, 1099-B, 1099-DIV, 1099-INT, 1099-MISC, 1099-NEC, 1099-OID, 1099-R,
    1099-SA, SSA-1099. **Not:** K-1s (the K-1 tab feeds K-1 UT / K-1 Detail through its own route - a separate job, said before
    building), 1099-DA (Koinly). **Tabs:** as planned, only tabs with documents + "+ Add form" (Lady to confirm).
  - **Lines:** the 2-4 usual boxes are shown at once (`manual.FORMS`: W-2 1 / 2, 1099-INT 1 + withholding, 1099-B box A / D
    proceeds and cost …); **Add a box** (a dropdown under the Document line) offers every other box of that form not shown yet
    (a typed 1099-INT only the 1099-INT boxes + withholding: `manual.SECTIONS`); W-2 box 12 / 14 / state / local keep their own
    + on the row. **× on the column header** removes the typed document and its values.
  - **Complete box lists** (`core\formview.py` DEFS): the boxes the tabs lacked were added as rows shown only when a form has
    a value there - 1099-R 6, 8, 9a, 10-13, 15, 17-19; SSA 3, 4; 1095-A 33A / 33B; 1098 box 11; 1099-INT 7, 14, 17; 1099-OID
    2-11, 14; 1099-DIV 2b-2f, 6, 8-10, 13, 16; 1099-MISC 7, 14; 1099-NEC 2; 1099-B §1256 8-10. A read document's tab looks as
    before. The new text boxes are in `design\ut_export_format.md` "Text boxes" (the export checks them).
  - **1099-B typed:** box groups added on the tab are worked out like read ones; a typed box's gain = proceeds - cost + market
    discount + wash sale, and a term's totals = its boxes' sums (`formview._stmt_redo`, only for typed documents - read
    statements unchanged).
  - **Summary "+" stays** (single-amount items); a new + line shows under it: "For a W-2, 1099 or K-1, add it on the form's tab
    instead … here only the amount and withholding are checked." (goes with the line's ×).
  - **Duplicates** (above the form tabs, every tab): a read document of the same form type and payer (EIN, else issuer name)
    as a typed one -> "looks like the typed one … **Replace the typed one** / **Keep both**" (the offer when the client's PDF
    is added later); same payer + same amount on two documents, or a Summary + line naming a document's payer with its amount
    -> "Possible duplicate". `manual.checks`.
  - Archive check: `manual` is left out of the comparison (new, not different); no sample has a typed document.
  - Tests: new `tests\test_manual.py` (6: every form type one column + its tab; amounts on the Summary (W-2 with withholding,
    1099-B box A gain 200, dividends) and in the export (EIN, last 4, box 12 code); kept in the work and back when opened with
    one more document, not "not found"; removed with its values; duplicates / replace / keep both / a Summary line; the page
    addresses, 1099-DA refused). Full suite: 143 passed (the archive check included - both sample clients = python-final; also the fillable-PDF change of the same day), the 3 known failures. Tried in the browser (two Sample documents): + Add form →
    1099-INT tab made and opened, 125 typed → on the Income Summary; Add a box → box 13; a typed W-2 with the read W-2's EIN and
    box 1 → the replace offer + "Possible duplicate" → Replace the typed one → gone; × on a typed 1099-INT → the tab goes; the
    Summary + → the warning, × right of the name. Also the fillable-PDF flattening ran in the browser's engine (a made-up
    fillable K-1: filled field found, flattened, copy written - MuPDF.js's only message: the "decrypt" save option is
    deprecated, from the stand-in's older `tobytes`; left as is).
- **2026-12-02 — every form tab always shown; the + in the tab's band** (Lady: "I want all the document tabs always visible. The
  + on the top, on the band … even if no documents on the tab"; "yes"):
  - **All 21 form tabs always** (W2 … SSA-1099 and K-1 1065 / K-1 1120-S), with or without documents (`core\formview.py` tabs);
    they wrap onto a second row. **Replaces the 2026-11-24 rule** (a tab only for the client's form types). A tab's count
    "(n)" shows only when it has documents.
  - **The dark band (Box / Description / the column slots / Total) shows on every tab**, also empty ones; a tab with no reader
    (1099-G, 1099-K, 5498) shows the band and lists its documents under it.
  - **The + is in the band**: in the first empty column slot after the last document (a full tab: beside Total). It opens the
    issuer / EIN / recipient box and makes a typed document in that column. It replaces the "+ Add document" button above the
    table and the "+ Add form" tab button (both gone). No + on the K-1 tabs, 1099-DA, 1099-Comp, 1099-G / 1099-K / 5498.
  - The K-1 UT / K-1 Detail buttons and Export for UT data entry show only on a tab with documents.
  - Fixed on the way: the header refresh rewrote every column header and wiped the + (as it did the × earlier) - the + slot is
    left alone (`static\forms.js` refresh).
  - Tests: `test_form_tabs` / `test_k1tab` follow (every tab listed, empty ones with n = 0; K-1_Sample's tabs 8, 8, 8, 8 + the
    empty 1120-S). The area's test files: 37 passed (form tabs, K-1 tab, typed documents, K-1 pages). Tried in the browser
    (two Sample documents): 22 buttons (Summary + 21), the band and + on the empty 1099-INT / W2 tabs, no + on K-1 1120-S /
    1099-G / 1099-DA, the + → "Demo Bank" typed → 1099-INT (1), the + moved to the next slot. Full suite not run (a page change
    in one area - the testing table).
- **2026-12-02 — a typed document is filled in its own column** (Lady: "do we need this band? I want the + … to make all the
  fields in the tab editable so all the info can be added directly on the document column"; "yes. no testing, i will test"):
  - **The + in the band adds the column at once** - no "New document typed by hand" box (removed). The cursor goes to the new
    column's Issuer box.
  - **Details typed at the top of the column:** an **Issuer / EIN** line (shown when the tab has a typed document; read
    documents show their issuer there) and the **SSN / Name** line as two boxes (recipient name, SSN last 4). Saved as typed
    (`/manual/<run>/info`, `core\manual.py` `set_info`), no page redraw; the column's heading follows. A W-2's details are
    also its boxes c / b / e / a, a 1098's its lender / borrower (`manual._head`), kept in step on the page (`forms.js`
    setInfo) so the tab's next save can't undo them.
  - **Every box of the form is open in the column** (`manual.all_lines`: the form's fixed rows; a 1099 only its own sections +
    withholding; a typed 1099-B shows Form 8949 boxes A-F). The "Add a box" dropdown is gone. W-2 box 12 / 14 / state / local
    and 1098 box 10 keep their + on the row. Rows are shared on a tab, so a read document shows blank cells on the extra boxes.
  - **Not tested here** (Lady: "no testing, i will test") - only checked that the changed files parse. `tests\test_manual.py`
    follows (every box in the column; a new test for the details typed in the column) but was not run.
- **2026-12-02 — the K-1 tab owns the list of K-1s; typed K-1s** (Lady: the plan "K-1 tab owns the list of K-1s", "yes, go
  on that order"):
  - **The search first (her ask): nothing from K-1 Detail (K-1 Verification) reaches the Summary or Verify return.** The
    Summary's K-1 lines come only from the K-1 tab (`k1tab.package`, no totals-page corrections); Verify return's K1-2 check
    compares the UT print with those lines; the old K-1 UT / K-1 Verification values are read once, at the carry-over (step 5).
    **Leftovers found and fixed:** (1) the K-1 entry check, when the UT print was loaded, used the K-1 run's own saved values
    until something re-ran it - now always the tab's K-1s (`k1tab.recheck`; `runs.attach_screens` only reads the print);
    (2) the old addresses `/k1v/add` (Add to Income Summary, no button since step 2) and `/k1v/manual` (statement amounts, no
    boxes since step 4) are gone, with their code (`k1.add_to_income_summary`, `statement_amounts`, `_added`) and K-1 Detail's
    dead "upload" script (`report.html`; its statement post does nothing when information only); (3) dead code:
    `prep.effective`, `prep.summary_corr`, the no-client path of `prep.for_check` (every K-1 run belongs to a client).
    Archive check: in this app the scenario no longer posts to the two removed addresses; their answers ("manual", "add")
    are left out of the comparison (`tests\harness.py`).
  - **One list** (`core\k1tab.py` `all_k1s`): the K-1s the reader read (the K-1 run) + the K-1s typed by hand. The tab's
    columns, the Summary's K-1 lines, K-1 UT and its export, K-1 Detail, the copy check and the K-1 entry check all take it
    from there (K-1 UT / K-1 Detail / the entry check get it through `for_k1ut`'s `k1s`). The reader only reads the PDFs.
  - **The copy check** (same partnership + partner) now runs on the corrected K-1s, read and typed (before: on the K-1s as
    read). The samples have no copies, so nothing changed there.
  - **Saved K-1 work keyed by the K-1, not the run's number** (found while planning): K-1 UT's ticks and K-1 Detail's ticks /
    comments / UT # were saved under the run number (file number x 1000 + page) - the file number follows the documents'
    names, so adding a K-1 PDF that sorts earlier moved them onto other K-1s. The work in progress now saves those keys as
    "c:<column id>" (`k1tab.state_to_saved`, in `wip.k1_work`) and they are turned back into this run's numbers when the work is
    opened (`state_from_saved`, Run check). Older work (number keys) opens as before and is saved the new way from then on.
  - **Typed K-1s:** the + in the K-1 1065 / K-1 1120-S band (as on the other tabs). Issuer (the partnership), EIN, recipient,
    SSN last 4 (= box E) at the top of the column; Part II open below; box lines with the tab's "Add a line". The typed K-1
    gets a run number past the files (900001 …; `k1tab.typed_k1s`), its column id is the typed document's id + "#0", its
    export `doc_id` the id + "#1". With no K-1 PDF at all an empty K-1 run is made for it (`k1tab.ensure_run`), so K-1 UT and
    K-1 Detail open ("Typed by hand (no file)" where a read K-1 shows its PDF page). A typed K-1 1120-S shows on its tab only
    (no Summary route / K-1 UT for 1120-S yet - pending list 2026-11-02 item 6). Document inventory: a K-1 document "Manual ·
    no file" (`manual.doc`).
  - Tests: `tests\test_manual.py` + 2 (a typed K-1 in the tab's columns, on the Summary, on K-1 UT with its doc_id, in the entry
    check; the K-1 pages' saved keys by column and back on reopening); `test_k1route` loses the Add test (address gone). Full
    suite: 145 passed (the archive check re-run after leaving out K-1 Detail's ticks the scenario sent with the old Add, state 'items' - both sample clients = python-final), the 3 known failures; in 1040_Complete's Documents rows one new line: the IBM 401(k) 1099-R is now read (key: not read) - the 2026-12-01 box-number fix working on that file. **Key updated (Lady: "Yes, update it")**: Program read = read, its boxes (1 = 35,000, 5 = 35,000, code G, 2a blank) and its Summary row now Pension and annuities 0 ("Checked" left blank for Lady); 1040_Complete's only differences left are the two files taken out of that folder. Tried in the browser (a Sample W-2 + K-1): the + on the K-1 1065 band → a typed column beside the
    read K-1, Part II + Add a line; box 5 = 120 → "K-1 Demo Partners LP 120" on the Income Summary, "2 K-1s" in the K-1
    section; K-1 UT and K-1 Detail list it as #2 "Typed by hand (no file)"; no page errors.
- **2026-12-02 — the site folder for Cloudflare (phase 4 prep)** (Lady: "Add the build script and test it locally - do
  this"):
  - **Cloudflare Workers, not Pages** (Lady, 2026-12-02): Cloudflare now builds new things on Workers (static files are
    served free there); Pages still works but gets no new features. No Worker program - Cloudflare only hands out files.
  - `python tools\build_site.py` writes `dist\` = every file the browser asks for, in place: the page and its workers (from
    `web\`, not the `.py` tools, not `web\py`), `vendor\` (downloaded by `get_vendor.py` when missing - it isn't in GitHub),
    `static\`, `app.zip` (made by `serve.py`'s own `bundle()`: one copy of the zip rules), `404.html` (`serve.py`'s NOT_YET page)
    and `_headers` (Cloudflare's caching: vendor kept a week, everything else never cached - the same as `serve.py`).
  - `wrangler.jsonc` (repo root) = Cloudflare's settings: name `1040-ultimate`, hand out `./dist`, `404.html` for a missing
    address. Cloudflare serves a page without ".html" (`/k1tab.html` → `/k1tab`, the #part kept), so `_headers` lists both.
  - Why: a web host only hands out files that exist; `serve.py` builds `/static/` and `app.zip` while it runs.
  - Safety: the build stops (and nothing is published) if a client-document type, `local_settings.json`, `.env`, a key or a
    file over Cloudflare's 25 MiB limit turns up in `dist\` or in `app.zip`. `dist/` added to `.gitignore` (Cloudflare makes its
    own on every push).
  - Cloudflare settings (when Lady sets it up): Workers & Pages → Create → Import a repository, build command
    `python tools/build_site.py`, deploy command `npx wrangler deploy` (the default), branch `main`; then Cloudflare Access (the
    firm's login) in front of the `.workers.dev` address and its preview addresses.
  - Checked (cloud workspace): 40 files, 40 MB; every address byte-identical to `serve.py` (39 files incl. `app.zip`, and the
    404 page); `wrangler deploy --dry-run` reads `dist\`; on Cloudflare's own local server (`wrangler dev`, 4.170) the app
    starts in Chrome (Python, libraries, MuPDF.js, the program) with no page errors - only `favicon.ico` missing, as on
    `serve.py` - and the caching labels are right. Not checked: the download path (`web\vendor` missing) - the cloud workspace
    can't reach cdn.jsdelivr.net; the first Cloudflare build is its test.
- **Phase 1 built (2026-11-16, in the old folder):**
  - `core\pdfengine.py` is the one PDF door: nothing else in `core\` imports PyMuPDF (`pdfutil.py`, `utscreens.py`,
    `ai\docs.py`, `k1v\ut_entry.py` go through it). Its header lists what the browser stand-in (MuPDF.js) must cover.
    Exception: `masking.py` / `redact_pdf.py` keep their own import (desktop only, never loaded in the browser).
  - Desktop-only code moved out of `core\` into `desktop\`: `safe_pdf.py`, `k1v_web.py` (was `core\k1v\web.py`),
    `ai_web.py` (was `core\ai\web.py`). `core\` no longer imports Flask or subprocess. Older notes that name the old
    paths mean these files. The statement-amount merge (`merge_manual`) was engine code inside the K-1 web file: it is
    now in `core\k1v\prep.py`, unchanged.
  - `ocrmypdf` and `pytesseract` removed from `requirements.txt` (never imported).
  - `wip.py` / `inventory.py` file walking stays (ordinary folder calls, fine on Pyodide's in-memory drive).
- **Phase 2 built ("see how it looks", local, read-only) - Lady: "it works" (2026-11-17):**
  - Start: `run_web.bat` -> http://127.0.0.1:5070 (Chrome / Edge). The first start downloads Pyodide 314.0.7, the libraries
    and MuPDF.js 1.28.6 into `web\vendor` (about 40 MB, `web\get_vendor.py`, versions fixed there; not in GitHub). After that
    it works offline. `web\serve.py` only hands out files - it has no upload address.
  - First page = the desktop's fields, same order (Lady, 2026-11-16: not folder-only): Prior-year return (PDF), Summary
    (PDF or Word), Work in progress (greyed out until phase 3), Documents with **Add documents…** and **Add a folder…**,
    the Use / ✕ list. The Browse buttons open the browser's own file / folder windows. A prior-year return that is also
    in the documents list counts once (same name, size and date). Then Run check -> the Summary page, drawn by the
    desktop's own template and CSS / JS files inside a frame. Read-only: a save answers "ok"
    without saving; links to pages that aren't built yet say so. Python runs in a Web Worker.
  - **Run check is shared:** the reading steps moved from `app.py` to `core\runcheck.py` (`read`, `summaries`,
    `inventory_rows`, `form_view_data`, `k1_status` ...) and the K-1 runs from the K-1 web file to `core\k1v\runs.py` -
    unchanged code; `app.py` and `web\py\webapp.py` call the same functions.
  - **PDF stand-in:** `web\py\pymupdf_js.py` + `web\mupdf_bridge.mjs`. Rules found by comparing with PyMuPDF: a turned page
    is read with the turn taken off (as PyMuPDF does); PyMuPDF's own character box (font ascender - descender < 1 -> the box
    is one font size high; stretched text counted); the word box carry-over stays inside one block; "dict" leaves out lines
    with no width. Not covered: `insert_text`; the by-hand list PDF is a print page since step 5 (no PDF drawn).
  - **Checked on the two sample folders (35 PDFs):** text, words, blocks and "dict" lines identical to the desktop on every
    page; filled shapes the same except rounding in the last decimal and a slightly different grey on a few pages (colour
    conversion; Karbon's pink bubbles read the same: 46 questions, same answers). The Sample case in the browser = its
    answer key: Documents 376 rows, Summary 22, UT check 35 - 0 differences.
  - **Answer keys in the browser:** pick a folder that has `answer_key.xlsx` -> "Check against the answer key"
    (`web\py\keycheck.py`, the desktop harness's own rows and compare). `tools\web_check\compare_pdf.bat "<folder>"`
    compares the PDF door desktop vs browser engine page by page (needs Node; replaces `tools\mupdfjs_test`).
  - **Speed:** Sample (17 documents + a 179-page return) 153 s the first time in the tab, 75 s the second; pdfplumber is the
    slow part (the prior-year return alone is 18 s on the desktop).
  - Known: the banner "Work in progress isn't being saved" shows (true in this phase). The Node check tool can't run the
    whole Run check (the cryptography library doesn't start under Node 26) - the page can.

## AI requests (Claude API) — 2026-11-12, in progress (spec `design\ai_requests.md`)
- **Status:** Step 1 was built in the desktop app (archive: settings, `.env` key, the sending function, the AI tab, cost log).
  In the browser app the AI tab waits: no API key in the web files - a Cloudflare Worker or a key each user enters, Lady
  decides first. The request files (`ai_requests\`, `ai_settings.json`) and `core\ai\` are kept. Steps 2-3 not built.
- All AI code is in `core\ai\`; `core\ai\client.py` → `send()` is the only place that calls the API. Request types are files:
  `ai_requests\<name>.md` (system prompt) + an entry in `ai_settings.json` (label, model, effort; reply size / timeout).
  `schedule_e.md` copied in unchanged.
- The AI screen is step tab 3 "AI Doc Review" (Lady, 2026-11-12 — the brief said tab 4); its name is `tab_name` in
  `ai_settings.json`. Tab 4 "AI Return Review" keeps its placeholder (the later review of the finished return).
- Model for Create Schedule E: `claude-opus-5-5`, effort high (accuracy on messy client sheets; one call per client, cents per call).
- **No masking for the AI (Lady, 2026-11-12):** the firm's API agreement allows client data, so the AI tab sends the
  originals (PDF as is; Excel / Word / text as text from the original; file names and template unmasked). Long PDFs still
  send only their AI pages (cut in memory); password PDFs go without the password. `send_unmasked` setting removed.
  The Mask page itself is unchanged.
- Schedule E template for the AI = `sche_template.template_rows()` on the Schedule E screen's properties, written by
  `write_template` in memory (Export Template uses the same function on last year's properties — unchanged).
- Calls run streamed in a background thread (time limit enforced in the loop); only a successful, valid-JSON reply is kept.
  No server-side refusal fallback to another model (the model stays the one in the settings; a refusal is shown as an error).
- `AI_logs\cost_log.csv` (one line per call, no client data; `.gitignore` lets it through). Request + raw reply in `_work\ai\`.

## Decided, not built (full text in the history)
- **Brief 2026-11-21 (K-1s tab, `design\brief_2026-11-21_k1_tab.md`) — all 6 steps built.** Decisions (Lady, 2026-11-21):
  - IRA distributions and pensions/annuities **stay two categories** (1040 line 4 vs line 5). The prior-year comparison and
    Verify return check them line by line.
  - The K-1 section opens in **its own browser tab, driven by the main tab**: one Python, one set of documents. It is not a
    second copy of the app and not a SharedWorker.
  - The K-1 page is called **"K-1s"**. **"K-1 Verification"** is the new name of the K-1 Interpreter.
  - The **stand-alone K-1 reader is dropped**. K-1s are reached only from a 1040 run.
  - The **K-1 entry check leaves the K-1 pages** and moves to Verify return, with K-1s included by default and an option to
    leave them out. The checking code stays.
  - The K-1s page is **split by form**: a K-1 1065 tab and a K-1 1120-S tab. 1120-S is not built yet; it will mirror 1065.
  - **K-1 Verification is split by form too** (asked while building): each tab shows its own form's K-1s.
  - Until Verify return is built, the entry check's pages and addresses (`/k1v/verify/<token>`, its Excel) keep working with
    no link to them, so the archive check (`tools\parity\scenario.py`) still covers them. They are removed when the check
    moves to Verify return.
  - **Step 6 built:** `design\conversion_plan.md` updated:
    - page 6 is now K-1s: its own tab, split by form, the stand-alone reader dropped;
    - page 7 is now K-1 Verification;
    - Verify return gets a **K-1 section**: included by default, an option to leave the K-1s out, one row per K-1 (name,
      Verified / n differences) that opens to the detail, its Excel, and the reason when the UT print has no K-1 screens;
    - the intended differences and question 3 are updated.

    That reason is now kept in the run: `attach_screens` stores it as the K-1 run's `scr_error`, and `load_ut` / the K-1s
    page copy it to `r["k1_scr_error"]`. Test: `test_no_k1_screens_reason_is_kept`. README's K-1 text is updated.
  - **Step 1 built (Lady: "Go, Step 1"):** Income and Deduction Summary: the page number is now on the same line as the
    document name ("… .pdf p.3", `srclink` in `templates\summary.html`). K-1 box: "K-1 documents found, review K-1's tab"
    in bold, not red, and no longer in the box of problems at the top ("changed since added — add again" stays red there).
    The button is now **Open K-1 Tab** (until Step 5 it still opens inside the app); the K-1 entry check button is gone.
    The two K-1 messages that named the old button were changed too. Tests: `test_k1route` checks the new text.
    The archive check now leaves out the date in the by-hand list's heading ("Tax year 2025 · <the day it was made> · …",
    `tools\parity\scenario.py`). Before, K-1_Sample failed on any day except the day its reference was made.
  - **Step 3 built (Lady: "Go, Step 3"): the K-1s page** (`templates\k1v\home.html`, `web\py\pages\k1.py`). Title "K-1s".
    Tabs **K-1 1065 (n)** / **K-1 1120-S (n)**: n counts K-1s, not files. Each tab is one section drawn by the same macro
    (`FORM_TABS` / `_form_tabs`, so 1120-S can later get what 1065 has). From top to bottom:
    - **Add K-1 PDFs…**
    - the K-1 PDFs, each name opening the PDF (`/open?path=…`) with "n K-1s" beside it;
    - the "Not read" lines;
    - **K-1 Verification** and **K-1 UT** (1120-S: "K-1 UT — not built yet", greyed). Both open in the same tab.

    A file goes on the tab of the K-1s found in it (both kinds: both tabs). A file with no K-1 read (e.g. a state K-1) is
    listed on both tabs with "no K-1 read". The banner and the entry check button are gone. The 1120-S code table stays.
    Back links say "← K-1s" (K-1 Verification, K-1 UT, the unlinked entry check page).
    **Stand-alone reader dropped:** the Read form, `POST /k1v/`, `read_on_its_own` and the frame's form code (`u1040.submit`
    and the SHIM's submit listener in `web\index.html` - no page has a form now). `/k1v/` without `?for=` shows "Open the
    K-1s from a client's Summary (K-1 box → Open K-1 Tab)." No test drove the stand-alone form.
    **K-1 Verification split by form (Lady: "Split by form"):** each tab's button opens it with `?form=1065` / `?form=1120-S`
    and only that form's K-1s show: the cards, "Jump to K-1", the count line, Verified n of N, print and the reviewer copy.
    The other K-1s stay on the page, hidden, not left out, because its saves (statement amounts, ticks, comments) are kept
    for the whole run by page number. Totals and Add to Income Summary work as before. The 1120-S view has no Calculate
    totals, Excel or Add to Income Summary (1065 only). "← K-1s" goes back to the tab it came from. A K-1 keeps its
    number (#1, #2 …) on both views. Without `?form=` every K-1 shows, as before.
    New `tests\test_k1s_page.py`:
    - the page itself;
    - which tab a file goes to;
    - no stand-alone reader;
    - adding one K-1 PDF reads only that file.
  - **Step 4 built (Lady: "Go, Step 4"): K-1 Verification** (the former K-1 Interpreter, `templates\k1v\report.html`).
    - **`#` links fixed for every page**, in the frame's `SHIM` (`web\index.html`). A link starting with `#` scrolls to that
      part of the page and never loads anything. The page's own click code runs first (the tabs view still switches tabs
      with the same links). Before, "#k1-3" loaded the app inside the frame, because a page drawn from text has the app's
      address. Checked in the app's frame: the jump scrolls, the frame stays on the page.
    - **Each K-1's name in its card header opens its PDF at that K-1's page** (`/open?path=…&page=N`, in the PDF's own
      tab). The page knows the run's PDFs in order (`DOCS`): the file is `DOCS[page / 1000]`, the page in it is
      `page % 1000`. The header shows the real page ("PDF page 3", the file name on hover). "Copy of PDF page …" now says
      "PDF page 3 of <file>" when there are several PDFs. The reviewer's copy keeps the name as plain text. Checked on the
      K-1 sample client: all 32 names link to the right file and page, and no file-coded page number is left.
    - **Renamed:** page title, heading and the reviewer copy's heading say **K-1 Verification**, and so do the two
      tooltips that named the Interpreter (K-1 UT, the entry check). The saved-entries file keeps its old tag ("K-1
      Interpreter entries") so files saved before still load. The code keeps its names (`interpreter`, `/k1v/k1/…`).
    - Tests: `tests\test_k1s_page.py` (the name, the PDFs in order, the link, no file-coded page).
  - **Step 5 built (Lady: "Go, Step 5"): the K-1 tab.** "Open K-1 Tab" on the Summary opens the K-1s in a browser tab of
    their own: `web\k1tab.html`, a page frame with no Python. The 1040 Ultimate tab (its `window.opener`) draws every page
    in it and does every save through its one worker (`web\index.html`, `u1040.k1`). The pages and their SHIM are
    unchanged: the K-1 tab's `u1040` passes each link, save, download and `sendBeacon` to the 1040 tab.
    - **One K-1 tab per app tab:** its name carries the app tab's id, which a reload of the app keeps (sessionStorage). A
      second click brings the open tab back; after a reload or a New run, the click fills the same tab again.
    - **PDF links in the K-1 tab** (the K-1 PDFs list, the K-1 names): the PDF's tab is opened by the K-1 tab's click, then
      filled from the 1040 tab's copy (`showDocument`).
    - **Add K-1 PDFs…** opens its file window in the K-1 tab; the files go to the 1040 tab's worker.
    - **After a change in the K-1 tab** (Add to Income Summary, K-1 PDFs added, any K-1 save) the 1040 tab draws the Summary
      again, 1.2 s after the last save, at the same scroll position. The K-1 box and the totals change.
    - **"← 1040 Ultimate (this client)"** in the K-1 tab brings the 1040 tab forward. If Chrome won't, it says "Switch to the
      1040 Ultimate tab"; it never loads the Summary in the K-1 tab.
    - **The 1040 tab closed or reloaded:** the K-1 tab checks every 2 s and before every request. It then shows "The 1040
      Ultimate tab was closed or reloaded — open the K-1 tab again from the Summary (K-1 box → Open K-1 Tab)." (the tab's
      name says "not connected"). Nothing saved is lost.
    - **Refresh (F5) in the K-1 tab:** the address keeps the page shown (`#/k1v/…`), so the same page comes back.
    - **A save sent as the K-1 tab closes** (K-1 Verification's `sendBeacon`): the 1040 tab reads the data, not the closing
      tab (the SHIM now calls `u1040.beacon`).
    - **Pop-ups blocked:** the document tabs' message, then the K-1s open inside the app as before. The K-1 pages' own new
      tabs (the totals, the by-hand print page) open from the page's click as before.
    - **Tried in the test browser:** it blocks real pop-ups, so the K-1 tab was loaded into a test frame of the 1040 tab with
      the 1040 tab as its opener (the same calls). Shown through the 1040 tab's worker: the K-1s page, K-1 Verification and
      "← K-1s". Add to Income Summary redrew the 1040 tab's Summary ("3 K-1s added", same scroll). Also checked: the
      "reloaded" message, a refresh on K-1 Verification, a closing-tab save, and the blocked-pop-up message with the K-1s
      inside the app. **For Lady to try in Chrome:**
      - the real K-1 tab: a second click, after reloading the app, after closing the app tab;
      - a PDF link from the K-1 tab;
      - "← 1040 Ultimate" bringing the tab forward;
      - Add K-1 PDFs… in the K-1 tab.
  - **Step 2 — nothing built (Lady, 2026-11-21).** IRA and pensions/annuities stay two categories (1040 line 4 vs line 5).
    The flag for an unread IRA/SEP/SIMPLE box already exists: the 1099-R note says "IRA/SEP/SIMPLE: box not read — placed
    under pensions, confirm" (`core\parsers.py` `_r_result`). It stays as it is. Known limits: on the IRS layout, a tick
    drawn as a picture reads as "not checked"; the broker-form text reader can't see an empty box, so an unchecked one
    says "not read".
- **Consolidated statements (Lady, 2026-11-12):** entered in UltraTax by form type, not through UltraTax's Consolidated
  Brokerage Statement (the keyboard can't move between its tabs, and its 1099-B is a grid). The 1040 keeps one document per
  statement; its summary covers 1099-DIV, 1099-INT and 1099-B (1099-B as totals by 8949 category, the way the firm enters it).
  The export splits a statement into rows with `form` = 1099-DIV / 1099-INT / 1099-B (same payer, one `doc_id` per
  statement + form). Separate DIV / INT entries per broker in UltraTax are fine for the firm. The CSV needs an account
  number (agree in `APPS_ARCHITECTURE.md`). 1099-DA is not on UltraTax's consolidated list: decide separately.
- **AI (Claude API):** "Parse with AI" on ticked documents, one call per document, nothing counts until confirmed, two models,
  saved by fingerprint, guidance not training, scans as images (no OCR) — history: "AI (Claude API)" (2026-11-02).
  Learning plan: https://claude.ai/artifact/UF1Bn9myJWtaZPaJq6XyYF
- **Fillable PDFs flattened** before the readers and the AI — built 2026-12-02 (see the status).
- **Masking and the Print return app = separate apps;** the masking code to take out of the 1040 is listed there —
  history: "Masking and printing = separate apps" (2026-11-02).
- **Form view — what is left** (the form tabs were built 2026-11-23, see the status): a reader for 1099-G, 1099-K and 5498 (their
  tabs only list the documents); per-form reading for SSA-1099, 1098-T, 1095-A (pending list 2026-11-23).
- **Generic export CSV for every form + an export button per form tab** — built 2026-12-01 (see the status); UT Data Entry's
  side (Tab maps for these forms) is not built.
- **AI reader for the form tabs (Lady, 2026-12-02) — plan, not built.** The AI reads standard forms Python can't read (scans,
  odd layouts) and returns **the same rows the Python reader returns**, so the document lands in its form tab and everything
  after it works unchanged: the Document inventory, the Income and Deduction Summary (through the existing routing), the UT
  data entry export and Verify return. All boxes are kept, not only the Summary ones (e.g. K-1 20AE, Item K, state codes).
  - **Generic, one reader for every form type:** one instruction file (`ai_requests\read_form.md`: identify the form, read
    every box, never guess - blank + flag, copy amounts exactly, give the page of each value). The box list is added
    automatically from the matching tab's row list (K-1 codes from `core\k1v\k1_codes.py`), so there is no second list to keep.
  - The AI names the form type itself (no separate "what form is this?" step); the app sends the result to that tab.
  - **Many documents at once:** the preparer ticks the documents and clicks once; the app sends **one call per document**, in
    small parallel waves (accuracy, one bad scan fails alone, results fill in as they arrive).
  - **AI cells are marked** ("AI read") and count only after the preparer ticks the line green (the existing rule: AI amounts
    count only once confirmed).
  - **Checks before the rows are taken:** every box / code must exist on the tab's list or in `k1_codes.py` (an invented
    code comes back as a flag, not a value); amounts must be numbers.
  - **Order: K-1 first, then W-2,** then the other forms (they should mostly just work once the reader is generic).
  - **Not for:** brokerage composites (long - Python only, or AI on the summary pages only); 1099-DA (Koinly); forms with no
    tab row list yet (1099-G, 1099-K, 5498) until their tab has one.
  - Needs the API key decision first (Cloudflare Worker or a key each user enters - see AI requests above).
- **Manual documents (Lady, 2026-12-02) — built the same day (see the status; K-1s and 1099-DA not typed).** A person typing is the third way a document gets in (after the
  Python reader and the AI reader), and it lands in the same form tabs, in the same row shape.
  - **"+ Add document" at the top of each form tab:** a whole new document typed by hand. It also shows in the **Document
    inventory** as "Manual · no file" (the inventory stays the one complete list). Needs issuer, EIN, employee / recipient.
    It gets an id made by the app (today ids come from the file's fingerprint) and is kept in the work in progress. Its
    amounts go under "per document", tagged "Manual". It goes to the UT export and Verify return like any read document.
  - **Tabs:** only tabs with documents are shown, plus one **"+ Add form"** button with a dropdown of every form type -
    picking one creates the tab with a blank document. (Lady first thought of always showing every tab; this gives the same
    choice without ~18 empty tabs. Lady to confirm.)
  - **Lines of a new document:** the 2-3 boxes almost every form has are pre-filled (W-2 1 and 2; 1099-INT 1); the rest come
    from a **"+ line" dropdown** of every possible box for that form (not all boxes shown at once).
  - **Needed first: a complete box list per form** (every IRS box and code, like `k1_codes.py` for K-1s) - built 2026-12-02
    in the tabs' row lists (`core\formview.py` DEFS); the AI reader uses the same lists.
  - **The Income and Deduction Summary "+" stays** (checked in the code 2026-12-02: a "+" line IS in the UT verification -
    `core\utscreens.py` checks its amount and Fed. w/h against UT as "line added by preparer", and `core\verify.py` counts it
    in the category ties and looks for it on the return). What it lacks: **only the amount and Fed. w/h are checked** (no
    detail boxes - W-2 state / box 12 / box 14, 1099-DIV qualified / foreign tax / 199A …) and **it is not in the UT data
    entry export** (the export comes from the form tabs). So the Summary "+" is for single-amount items with no form (other
    income, an adjustment, a carryover). When + is clicked, a warning: *"For a W-2, 1099 or K-1, add it on the form's tab
    instead. Then every box is verified and goes to the UT export; here only the amount and withholding are checked."*
  - **Duplicates:** a rule check - same EIN (or issuer name) and same amount on two documents / Summary lines → "possible
    duplicate" warning. When "Add more documents" reads a document that matches a manual one (the client uploads the PDF
    later), it offers to **replace the manual one** with the read one.
  - Also: the work in progress keeps manual documents; "Add more documents" never wipes them; the archive check lists them as
    new, not different.
- **K-1 tab owns the list of K-1s (Lady, 2026-12-02) — plan, not built; do this before typed K-1s.** Today the K-1 tab sits on
  top of the K-1 run (`core\k1v\runs.py`, the K-1s as read, each one = a PDF page) - history: K-1s were built first as their
  own app and the tab was added on top. The run owns the list of which K-1s exist, so a typed K-1 (no file, no page) is
  invisible to K-1 UT, K-1 Detail, the Summary, the export, the copy check and Verify return's K1-2 check.
  - **Target (same as every other form tab):** the K-1 tab owns the list - read K-1s + typed K-1s - and the corrections.
    The K-1 reader (`k1_parser.py`, the rules) is shared code: it reads the PDFs and hands the K-1s to the tab, nothing else.
  - **K-1 UT and K-1 Detail (K-1 Verification) are appendices:** separate screens that only **read the tab's corrected K-1s,
    read-only**, and feed nothing back to the 1040, the Summary or Verify return. K-1 UT keeps only its own "checked for
    UltraTax" ticks and the partner's last 4. K-1 Detail adds its own value (rules: where in UT / why, statement detail,
    totals, Excel). Lady's rule: one reading and logic; only the screens, the deliverable and the UT interpretation differ.
  - **No separate K-1 engine / app** (Lady asked; decided against): a separate run would not see the tab's corrections, typed
    K-1s or Count / Don't count, and would be a second place to fix a bad read. A K-1-only package is reviewed by starting a
    1040 run with only the K-1 PDFs (no prior-year return - box E then shows its problem unless the last 4 are typed).
  - Verify return's K1-2 check and the copy check read from the tab too. The copy check (same EIN + same partner) later joins
    the general duplicate check planned for all forms.
  - **First, confirm with a search** that nothing from K-1 Verification still reaches the Summary or Verify return (its old
    statement amounts were carried into the K-1 tab once, step 5 - that should be the only link). Report what is found.
  - Then typed K-1s = "+ Add document" on the K-1 tab: Part II at the top of the column, box lines with "Add a line". Re-run
    the K-1 screens' tests and the archive check afterwards.

## Open questions
- The conversion plan's open questions (Drive links, master checklist, more sample clients; K-1 pages inside the app and
  the by-hand print page were built in step 5) — `design\conversion_plan.md`.
- The copied K-1 UT mock-up `design\k1_prep_mockup.html` has real partnership names / EINs and partner digits:
  kept local, not in git.
- One start file for all the apps, or each started on its own? — history: "Masking and printing = separate apps".
- 1099 composite joint accounts: how UltraTax carries them (decide when the composite is built) — history: "Form view — next forms".
- ~~The Sample K-1s read with no EIN and no partnership name~~ — explained 2026-12-02 (masking placeholders, see the status).
- 1120-S K-1s: box E untested (no sample) — history: "K-1 reader: box E".
- 13 AE by hand: where it goes in UltraTax (Lady adds it; the reason now says just "By hand") — `ut_entry.py`.
- Test case `tests\samples\K-1_Sample` has no answer key yet (`make_key`), so `test_cases_found` fails until it has one.

## Pending list (each list in full: history, "Pending list")
List of 2026-11-02:
- 4. `AI_logs/` folder (corrections + cost log, goes to GitHub, no client data) — cost log built 2026-11-12; corrections log
  comes with Accept (AI requests step 3).
- 6. 1120-S K-1s through the same route as 1065 (`handoff.FORMS`).

List of 2026-11-05:
- 2. ~~Generic export CSV + export button per form tab~~ — built 2026-12-01 (see the status).
- 4. One UT check for K-1s: Verify return skips the K-1 lines and shows the K-1 entry check's result — now planned as Verify
  return's K-1 section (`design\conversion_plan.md`, 2 · Verify return; brief 2026-11-21).
- 5. ~~Clean-up: move what `screen_verify` borrows into it; delete the old `verify1040_*` files~~ — done 2026-12-01.
- 7. ~~Sample K-1s: no EIN / name read~~ — explained 2026-12-02 (masking placeholders in another font; reader unchanged).

List of 2026-11-21 (after the K-1s tab brief):
- 1. ~~**1099-R not read when the box number is printed apart from its name**~~ — built 2026-12-01 (see the status). (a 401(k) plan's 1099-R, IRS layout, 3 copies on
  one page, amounts with "$"). The "1" sits just left of "Gross distribution" on the page but was written as separate
  text, so `_page_copies` (`core\parsers.py`) finds no "1 Gross distribution" line and reads nothing. Fix: also accept
  the box number as the word just left of the name on the same row. The function is shared with MISC / NEC / SA / 1098-E,
  so check the archive. Also `_r_extras`: find the label printed as "IRA/SEP/" + "SIMPLE" on the next line. Test with a
  made-up form built the same way (not the client's file).

List of 2026-11-23 (form tabs brief):
- 1. **Per-form reading for SSA-1099, 1098-T, 1095-A** (later, Lady). Until then they read one form per file; the brief adds
  the note "This file seems to hold more than one <form> — check." Today the 1098-T takes the first value of each box from
  any page and the 1095-A the last line 33 it finds, so a file with two forms can mix them.
- 2. ~~**Page-text memory in `core\pdfengine.py`**~~ — built 2026-12-01 (see the status). (later speed-up, Lady): keep each page's text / words the first time they are
  pulled out (by the file's fingerprint + page number, cleared at each Run check), so the document scan, the readers and the
  SSN search never ask MuPDF for the same page twice. Results don't change; the archive check proves it.

List of 2026-11-24:
- 1. ~~Read documents can't be changed on the Summary~~ — built 2026-11-24 (see the status).
- 2. ~~Reconciliation Summary (Excel)~~ — built 2026-11-25 (see the status).

- 3. **Brief `design\brief_2026-11-24_k1_documents.md` — K-1s as documents** (Lady: "step by step, stopping after each";
  before Verify return's K-1 section, then the Reconciliation Summary). Answers to the questions asked first (Lady,
  2026-11-24):
  - **One file:** everything the K-1 tab and K-1 UT keep (corrections, statement lines, Verified ticks, Count / Don't
    count, 11 ZZ, 11 S, notes, ticks, partner, UT #) goes into the client's one work in progress, like the other form tabs,
    keyed by the file's fingerprint + page. The old K-1 work file is read once to carry its work over (step 5), then not
    written any more.
  - **11 S Short-term / Long-term** choice: in the K-1 tab, on each 11 S line (next to the 11 ZZ → Schedule E tick).
  - **All 5 steps built** (steps 3-5 on 2026-12-01) - see the status. Next in Lady's order: Verify return's K-1 section.
  - The K-1 tab's "11 ZZ goes to Schedule E" row now works as labelled (fixed 2026-12-01, status step 5).

- 4. ~~Form tabs / K-1 tab / buttons — look and feel (a–h)~~ — built 2026-11-25 (see the status).

List of 2026-11-26 (Lady) - built 2026-11-30 (see the status):
- 1. ~~**First page: "Save my work in" folder.**~~ A new field with **Pick a folder…** (Chrome's folder window, read + write).
  Documents added with **Add a folder…** fill it with that folder automatically (still changeable). The WIP and the K-1 WIP
  save there on every change (as today when a writable folder is known). The Summary shows "Saved hh:mm" or the error.
  The last folder picked is remembered between sessions (its handle kept in IndexedDB, like the master checklist; Chrome
  asks again with one click). No folder picked: Run check still works - the safety copy in the browser (Lady's point 3,
  not written down yet) and a **Save as…** on the Summary instead of **Choose a folder…**.
  The safety copy in the browser: left out at first (Lady, 2026-11-30) - then described: list of 2026-11-30.
- 2. ~~**K-1 tab, "See statement" lines: no code dropdown**~~ - the code is already printed on the line. Instead a **+** to add
  more amounts under it (same code). A "See statement" line with no code: the preparer uses **Add a line** instead.

List of 2026-11-30 (Lady) - built 2026-12-01 (see the status):
- 1. ~~**Safety copy in the browser.**~~ While the work has no place to be saved, and after any failed save, the latest WIP is
  kept in the browser's private storage (Origin Private File System or IndexedDB - IndexedDB already holds the remembered
  folder / master checklist). The Summary says "Saved in this browser only — Save as… to keep it with the client". On the
  start page, when a safety copy exists for the same prior-year return (matched by its fingerprint / taxpayer, as
  `same_client`), offer to continue from it. No prior-year return picked: offer the newest safety copy that shares at least
  one document (same fingerprint) with the documents picked (Lady, 2026-12-01). Cleared once the WIP is saved in a real place
  (folder or Save as… file).
- 2. ~~**Download WIP**~~ - a small link on the Summary: the work in progress as a normal download (a manual backup).
- 3. ~~**WIP name**~~ (the file and the safety copy's label): "1040 Ultimate WIP <year> - <client>".
  - **Year:** prior-year return + 1 → else the tax year read from the documents (the most common) → else the current tax
    season. Never blank.
  - **Client:** the client folder's name (Add a folder… only - never the save folder, which is often one folder shared by every
    client: Lady, 2026-12-01) → the taxpayer's name from the prior-year return →
    the client name on the Karbon letter → the person's name on the documents (W-2 employee, 1099 recipient) →
    "Client <yyyy-mm-dd hhmm>". Never a place name from the tab's in-memory drive (e.g. "_files", "pyret").
  - The safety copy: the same label + the time saved. **Two different clients must never get the same file name.**
    Decided (Lady, 2026-12-01): at save time, if a file of that name already exists there and belongs to another client
    (its prior-year return / documents differ), the new file gets the date and time added to its name.
  - Before (the old `client_label` in core/runcheck.py): the taxpayer's name was meant to come first, else the folder name of the
    first file picked - which could be an in-memory place name.

Decided not to build: a document-type dropdown — history: "Decided not to build" (2026-11-02).

## Known gaps
- Schedule C vs the UT "C" screen: label-based, untested (no C screen print yet).
- B&D statement reader built from one print (column positions from the header rows); other layouts may need tuning.
- UT HSA / 8889 screen match for the 1099-SA: untested (no print with that screen).
- 1098: Prior Year from Schedule A line 8a untested (no return with a Schedule A); not checked against a UT input screen yet.
- List-layout W-2 / 1099-R tested on mock files only.
- A 2024 return once stopped both the desktop app and PDF_Mask (a PDF that crashes the reader) — cause unknown. In the browser
  app the PDF time limit comes back as a worker that can be stopped (conversion plan); until then a stuck PDF stops Run check.
