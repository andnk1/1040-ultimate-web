"""test_fillable.py - fillable PDFs are flattened before reading (2026-12-02; decided 2026-11-02, BUILD_HISTORY "AI (Claude API)").

A PDF typed into on a computer keeps the typed values in form fields on top of the page. pdfplumber (the K-1, Koinly,
prior-year return and carryover readers) sees only the page, so it gets a flattened copy in memory (core/pdfutil.py plumber,
core/pdfengine.py flat_bytes); the AI's copy of a PDF is flattened too (core/ai/docs.py pdf_bytes). Made-up PDFs only.
"""
from __future__ import annotations

import io

import pdfplumber
import pymupdf
import pytest

import harness  # noqa: F401 - puts the app folder on the path
from core import pdfengine
from core.pdfutil import plumber


def _form(path, value="52,345.67", password=None):
    """A one-page PDF: a printed label and a filled-in text field (+ a ticked check box) next to it."""
    d = pymupdf.open()
    p = d.new_page()
    p.insert_text((50, 80), "1 Ordinary business income (loss)")
    w = pymupdf.Widget()
    w.field_type, w.field_name, w.rect, w.field_value = pymupdf.PDF_WIDGET_TYPE_TEXT, "box1", pymupdf.Rect(250, 65, 400, 85), value
    p.add_widget(w)
    c = pymupdf.Widget()
    c.field_type, c.field_name, c.rect, c.field_value = pymupdf.PDF_WIDGET_TYPE_CHECKBOX, "final", pymupdf.Rect(50, 100, 62, 112), True
    p.add_widget(c)
    if password:
        d.save(str(path), encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw=password)
    else:
        d.save(str(path))
    return path


@pytest.fixture(autouse=True)
def _fresh():
    pdfengine.forget()
    yield
    pdfengine.forget()


def test_pdfplumber_sees_what_was_typed_into_the_form(tmp_path):
    f = _form(tmp_path / "fillable.pdf")
    before = f.read_bytes()
    with pdfplumber.open(str(f)) as pdf:                       # pdfplumber alone misses the field's value
        assert "52,345.67" not in (pdf.pages[0].extract_text() or "")
    with plumber(str(f), password="") as pdf:                  # through the helper it is on the page
        assert "52,345.67" in pdf.pages[0].extract_text()
    assert f.read_bytes() == before                            # the file itself is never changed
    with pdfengine.open(str(f)) as doc:
        assert pdfengine.filled_fields(doc) == 2               # the text field and the ticked box


def test_an_ordinary_pdf_is_read_as_it_is(tmp_path):
    d = pymupdf.open()
    d.new_page().insert_text((50, 80), "1 Wages, tips, other compensation 1,000.00")
    d.save(str(tmp_path / "plain.pdf"))
    assert pdfengine.flat_bytes(str(tmp_path / "plain.pdf")) is None
    with plumber(str(tmp_path / "plain.pdf")) as pdf:
        assert "1,000.00" in pdf.pages[0].extract_text()


def test_an_empty_form_is_not_flattened(tmp_path):
    f = _form(tmp_path / "empty.pdf", value="")
    with pdfengine.open(str(f)) as doc:                         # only the check box is ticked: 1 field
        assert pdfengine.filled_fields(doc) == 1


def test_a_password_protected_form(tmp_path):
    f = _form(tmp_path / "locked PW-4321.pdf", password="4321")
    assert pdfengine.flat_bytes(str(f)) is None                # no password: read as before (the reader asks for it)
    data = pdfengine.flat_bytes(str(f), "4321")
    with pdfplumber.open(io.BytesIO(data)) as pdf:             # flattened, and no password on the copy
        assert "52,345.67" in pdf.pages[0].extract_text()


def test_the_ai_copy_is_flattened(tmp_path):
    from core.ai.docs import pdf_bytes
    f = _form(tmp_path / "fillable.pdf")
    with pdfplumber.open(io.BytesIO(pdf_bytes(str(f)))) as pdf:
        assert "52,345.67" in pdf.pages[0].extract_text()
    plain = tmp_path / "plain.pdf"
    d = pymupdf.open()
    d.new_page().insert_text((50, 80), "text")
    d.save(str(plain))
    assert pdf_bytes(str(plain)) == plain.read_bytes()         # an ordinary PDF still goes as it is
