import io

from docx import Document
from openpyxl import Workbook

from emma.documents import extract


def test_docx():
    d = Document()
    d.add_paragraph("Bonjour Sofian")
    d.add_table(rows=1, cols=2).rows[0].cells[0].text = "cellule"
    b = io.BytesIO()
    d.save(b)
    text = extract("a.docx", b.getvalue())
    assert "Bonjour Sofian" in text and "cellule" in text


def test_xlsx():
    wb = Workbook()
    wb.active.append(["or", 12])
    b = io.BytesIO()
    wb.save(b)
    assert extract("a.xlsx", b.getvalue()) == "or | 12"


def test_pdf():
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
            b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]/Contents 4 0 R"
            b"/Resources<</Font<</F1 5 0 R>>>>>>", None,
            b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    s = b"BT /F1 12 Tf 20 100 Td (Bonjour PDF) Tj ET"
    objs[3] = b"<</Length %d>>stream\n%s\nendstream" % (len(s), s)
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (i, o)
    x = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % x
    assert "Bonjour PDF" in extract("a.pdf", out)
