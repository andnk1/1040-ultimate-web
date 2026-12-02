"""pdfengine.py - the one PDF door: every use of the PDF engine in core\\ goes through this module.

In the browser (Pyodide): web\\py\\pymupdf_js.py, a stand-in built on MuPDF.js with the same names - PyMuPDF has no
browser version. On this computer's Python (the tests, tools\\web_check): the real PyMuPDF, so the tests can check the same
engine fast. Both give the same text and words (proven page by page: tools\\web_check\\compare_pdf.bat).
The rest of core\\ never writes "import pymupdf"; it writes

    from . import pdfengine
    doc = pdfengine.open(path)

What the engine's readers use - the list the browser stand-in has to cover:
  open(path) / open("pdf", bytes) / open() (a new, empty PDF)
  doc:   needs_pass, authenticate(pw), metadata["producer"], len(doc), doc[i], for page in doc, page_count,
         with doc: / close(), select(pages), insert_pdf(doc, from_page=, to_page=), save(path), tobytes(...)
  page:  rect.width, get_text(), get_text("words"), get_text("blocks", sort=True), get_text("dict"[, clip=rect]),
         get_drawings() (fill colour + rect)
  fillable PDFs: is_form_pdf, page.widgets() (field_value), bake(annots=, widgets=) - the stand-in: filled_fields(), bake()
  (the by-hand list is a page Chrome prints - k1v\\ut_entry.py hand_html - so no PDF is drawn)

Page-text memory (pending list 2026-11-23 item 2, built 2026-12-01): the document scan, the reader and the SSN search each
open the same PDF and ask for the same pages - in the browser every ask goes to MuPDF.js again. So a page's text, words and
blocks are kept the first time they are pulled out, and handed back after that. Nothing else changes: the same engine
gives the same answer for the same page, so a kept answer is the answer it would give again (the archive check proves it).
- Kept per file (its path, size and last change - a file that changes gets new entries) + page + what was asked
  (get_text("text" / "words" / "blocks", sort)). "dict" and clip= are not kept (nested, and asked rarely).
- A copy of the kept list is handed out, so a reader that sorts or changes its list can't change what is kept.
- Forgotten at every Run check (core/runcheck.py run -> forget()). A PDF whose pages were cut or added (select, insert_pdf)
  or opened from bytes is never kept: its page numbers no longer match the file's.
"""
from __future__ import annotations

import os
import sys

if sys.platform == "emscripten":          # in the browser tab (Pyodide)
    import pymupdf_js as _engine          # the MuPDF.js stand-in (web/py/pymupdf_js.py)
else:                                     # this computer's Python: the tests and the check tools
    import pymupdf as _engine

NAME = _engine.__name__

_KEPT: dict = {}                          # (file key, page, option, sort) -> what get_text gave
_FLAT: dict = {}                          # file key -> the flattened copy's bytes (None: not a filled-in form)
KEEP = ("text", "words", "blocks")        # the answers that are kept (flat: a string, or a list of tuples)
ASKED = {"engine": 0, "kept": 0}          # how often the engine was asked / a kept answer was handed out (for the speed check)


def forget() -> None:
    """A new Run check: nothing from before is kept."""
    _KEPT.clear()
    _FLAT.clear()
    ASKED.update(engine=0, kept=0)


def _file_key(path) -> tuple | None:
    try:
        st = os.stat(path)
    except (OSError, TypeError, ValueError):
        return None
    return (os.path.abspath(path), st.st_size, st.st_mtime_ns)


def open(*args, **kw):                    # noqa: A001 - same name as PyMuPDF's, on purpose
    """The engine's open(): a file path is opened with the page-text memory; bytes or a new PDF as the engine has them."""
    doc = _engine.open(*args, **kw)
    key = _file_key(args[0]) if len(args) == 1 and isinstance(args[0], (str, os.PathLike)) and not kw else None
    return _Doc(doc, key)


def _real(x):
    return x._doc if isinstance(x, _Doc) else x


# ---------------------------------------------------------------- fillable PDFs: flattened before reading (and for the AI)
# A fillable PDF (an IRS form typed into on a computer) keeps what was typed in form fields that sit on top of the page, not
# in the page itself. This engine (PyMuPDF / MuPDF.js) reads the fields' values with the page anyway, but pdfplumber - the
# other PDF library, used by the K-1, Koinly, prior-year return and carryover readers - sees only the page, so the amounts
# typed into a fillable K-1 would be missing. "Flattening" prints the field values onto the page (decided 2026-11-02,
# BUILD_HISTORY "AI (Claude API)"; built 2026-12-02). The file itself is never changed: the flattened copy lives in memory.
def filled_fields(doc) -> int:
    """How many form fields of the PDF have a value (0 = not a fillable form, or nothing typed into it). An unticked check
    box ("Off") doesn't count."""
    real = _real(doc)
    if hasattr(real, "filled_fields"):                 # the browser stand-in counts them in MuPDF.js
        return real.filled_fields()
    if not getattr(real, "is_form_pdf", 0):            # no form field list: the usual printed PDF - nothing to look at
        return 0
    return sum(1 for page in real for w in (page.widgets() or [])
               if str(w.field_value if w.field_value is not None else "") not in ("", "Off", "False"))


def flatten(doc) -> bool:
    """Prints the form fields' values onto the pages of an open PDF (in memory). True when there was something to print."""
    if not filled_fields(doc):
        return False
    _real(doc).bake(annots=False, widgets=True)        # the fields only: comments / highlights stay as they are
    return True


def flat_bytes(path, password: str | None = None) -> bytes | None:
    """The flattened copy of a filled-in fillable PDF, as bytes with no password (made once per file while a Run check
    lasts); None when the PDF has no filled fields, or can't be opened - then the reader opens the file as it is."""
    key = _file_key(path)
    if key is not None and key in _FLAT:
        return _FLAT[key]
    data = None
    try:
        doc = _engine.open(str(path))
        try:
            if doc.needs_pass and not (password and doc.authenticate(password)):
                return None
            if flatten(doc):
                data = doc.tobytes(garbage=1)
        finally:
            doc.close()
    except Exception:  # noqa: BLE001 - a PDF the engine can't open: the reader opens the file itself, as before
        return None
    if key is not None:
        _FLAT[key] = data
    return data


class _Doc:
    """The engine's document with the page-text memory; everything else is the engine's own."""

    def __init__(self, doc, key):
        self._doc, self._key = doc, key

    def __getattr__(self, name):
        return getattr(self._doc, name)

    def __len__(self):
        return len(self._doc)

    def __getitem__(self, i):
        n = len(self._doc)
        return _Page(self._doc[i], self._key, i % n if isinstance(i, int) and n else i)

    def __iter__(self):
        for i in range(len(self._doc)):
            yield self[i]

    def __enter__(self):
        self._doc.__enter__()
        return self

    def __exit__(self, *exc):
        return self._doc.__exit__(*exc)

    def select(self, pages):              # the pages are renumbered: nothing kept for this document any more
        self._key = None
        return self._doc.select(pages)

    def insert_pdf(self, src, *args, **kw):
        self._key = None
        return self._doc.insert_pdf(_real(src), *args, **kw)


class _Page:
    """A page: get_text("text" / "words" / "blocks") from what is kept, else from the engine (then kept)."""

    def __init__(self, page, key, i):
        self._page, self._at = page, (key, i) if key else None

    def __getattr__(self, name):
        return getattr(self._page, name)

    def get_text(self, option: str = "text", *args, **kw):
        sort = kw.get("sort", False)
        if self._at is None or args or option not in KEEP or set(kw) - {"sort"}:
            return self._page.get_text(option, *args, **kw)
        k = (*self._at, option, bool(sort))
        if k in _KEPT:
            ASKED["kept"] += 1
        else:
            ASKED["engine"] += 1
            _KEPT[k] = self._page.get_text(option, sort=sort) if "sort" in kw else self._page.get_text(option)
        v = _KEPT[k]
        return list(v) if isinstance(v, list) else v


def __getattr__(name):                    # any other engine name - looked up when used
    return getattr(_engine, name)
