"""build_site.py - makes the folder that goes on the web (Cloudflare Workers, static files): dist\\

    python tools\\build_site.py          -> dist\\   (Cloudflare runs the same command after every push to GitHub, then
                                         npx wrangler deploy - wrangler.jsonc tells it to hand out dist\\)

Why this step exists: on this computer, web\\serve.py puts the site together while it runs - it maps /static/ to the
static\\ folder and zips the program (app.zip) at each request. A web host does none of that: it only hands out files that
already exist. So this script writes every file the browser will ask for into one folder, in the same places:

  dist\\index.html, k1tab.html, worker.js, mupdf_bridge.mjs, probe.js    the page and its workers (from web\\)
  dist\\vendor\\        Pyodide, the libraries, MuPDF.js (web\\vendor - downloaded by web\\get_vendor.py when missing:
                       it is not in GitHub, about 40 MB)
  dist\\static\\        the shared CSS / JS (static\\)
  dist\\app.zip         the program for the tab - made by serve.py's own bundle(), so it is the same zip as on this computer
  dist\\404.html        the "isn't in the browser version yet" page (serve.py's NOT_YET)
  dist\\_headers        Cloudflare's caching rules - the same as serve.py: vendor kept a week, everything else never cached

Nothing from the client ever goes in: the last step stops the build if a document type, a settings file or a key turns up.
"""
from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DIST = ROOT / "dist"

sys.path.insert(0, str(WEB))
import serve        # noqa: E402  (web\serve.py: bundle() and NOT_YET - one copy of each, shared with the local server)
import get_vendor   # noqa: E402  (web\get_vendor.py: downloads web\vendor)

# web\ files that are tools for this computer, not part of the site
NOT_ON_THE_SITE = {"serve.py", "get_vendor.py"}
# Cloudflare refuses a single file above 25 MiB (the biggest today, MuPDF's .wasm, is about 10 MB)
MAX_FILE = 25 * 1024 * 1024
# never on the web: client documents (the .gitignore list), office settings, keys
FORBIDDEN_SUFFIX = {".pdf", ".xlsx", ".xls", ".xlsm", ".csv", ".docx", ".doc", ".msg", ".eml", ".png", ".jpg", ".jpeg",
                    ".tif", ".tiff", ".heic", ".txt", ".bak", ".key", ".env"}
FORBIDDEN_NAME = {"local_settings.json", "checklist_master.json", ".env"}
# inside app.zip only these data files are expected (public IRS / UltraTax code lists, no client data)
ALLOWED_IN_ZIP = {"reference/K-1 1065 statement codes.csv"}


def make_sure_vendor_is_there() -> None:
    """web\\vendor is left out of GitHub (40 MB of downloads). On Cloudflare it is missing, so it is downloaded here."""
    if not (WEB / "vendor" / "manifest.json").is_file():
        print("web\\vendor is missing - downloading it (Pyodide, the libraries, MuPDF.js)")
        get_vendor.main()


def start_empty() -> None:
    """A fresh dist\\ each time, so a file deleted from the program never stays on the site."""
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()


def copy_the_page() -> None:
    """web\\ -> dist\\ : the page, its workers and vendor\\ - not web\\py (that goes inside app.zip) and not the .py tools."""
    for p in WEB.iterdir():
        if p.is_file() and p.name not in NOT_ON_THE_SITE and p.suffix != ".py":
            shutil.copy2(p, DIST / p.name)
    shutil.copytree(WEB / "vendor", DIST / "vendor")
    shutil.copytree(ROOT / "static", DIST / "static", ignore=shutil.ignore_patterns("__pycache__"))


def write_the_program() -> None:
    """app.zip - the engine (core), the templates and web\\py, exactly as serve.py hands it out on this computer."""
    (DIST / "app.zip").write_bytes(serve.bundle())


def write_not_yet_page() -> None:
    """Cloudflare shows 404.html for an address that has no file - the same page serve.py shows."""
    (DIST / "404.html").write_text(serve.NOT_YET, encoding="utf-8")


def write_caching_rules() -> None:
    """_headers = Cloudflare's file for HTTP headers. Same rule as serve.py: the downloaded libraries rarely change, so the
    browser keeps them a week (fast starts); every other file is fetched fresh, so a push shows at the next Ctrl+F5.
    Each address is listed by itself: two rules matching one file would have their values joined."""
    fresh = sorted("/" + p.name for p in DIST.iterdir() if p.is_file() and p.name != "_headers")
    # Cloudflare serves a page without its ".html" (/k1tab.html is sent on to /k1tab): the rule covers that address too
    fresh += sorted(a[:-len(".html")] for a in fresh if a.endswith(".html") and a not in ("/index.html", "/404.html"))
    lines = ["/vendor/*", "  Cache-Control: public, max-age=604800", "", "/static/*", "  Cache-Control: no-store", "",
             "/", "  Cache-Control: no-store", ""]
    for address in fresh:
        lines += [address, "  Cache-Control: no-store", ""]
    (DIST / "_headers").write_text("\n".join(lines), encoding="utf-8")


def check_nothing_private() -> None:
    """Stops the build (and so the publishing) if anything that must never be on the web is in dist\\."""
    problems = []
    for p in DIST.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(DIST).as_posix()
        if p.suffix.lower() in FORBIDDEN_SUFFIX or p.name in FORBIDDEN_NAME or "secret" in p.name.lower():
            problems.append(f"{rel}: this kind of file never goes on the web")
        if p.stat().st_size > MAX_FILE:
            problems.append(f"{rel}: {p.stat().st_size / 1e6:.0f} MB - Cloudflare takes at most 25 MiB per file")
    with zipfile.ZipFile(DIST / "app.zip") as z:
        for name in z.namelist():
            base = name.rsplit("/", 1)[-1]
            if base in FORBIDDEN_NAME or "secret" in base.lower() or (
                    Path(name).suffix.lower() in FORBIDDEN_SUFFIX and name not in ALLOWED_IN_ZIP):
                problems.append(f"app.zip/{name}: this kind of file never goes on the web")
    if problems:
        shutil.rmtree(DIST)
        raise SystemExit("Build stopped - nothing was published:\n  " + "\n  ".join(problems))


def main() -> None:
    make_sure_vendor_is_there()
    start_empty()
    copy_the_page()
    write_the_program()
    write_not_yet_page()
    write_caching_rules()
    check_nothing_private()
    files = [p for p in DIST.rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files)
    print(f"Done - dist\\ is ready: {len(files)} files, {size / 1e6:.0f} MB.")


if __name__ == "__main__":
    main()
