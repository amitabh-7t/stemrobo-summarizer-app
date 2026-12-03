import pytest
from summarizer.extract import extract, ExtractionError

KEY = "120 solar water pumps"


@pytest.mark.parametrize("name", ["short_report.txt", "short_report.docx", "short_report.doc"])
def test_tc01_formats_extract_same_text(sample, name):
    doc = extract(*sample(name))
    assert KEY in " ".join(doc.text.split())
    assert doc.file_type == name.rsplit(".", 1)[1]


def test_tc02_pdf_pages_and_words(sample):
    doc = extract(*sample("Sample_1.pdf"))
    assert doc.pages == 9 and len(doc.text.split()) > 2000


def test_tc03_unsupported_extension():
    with pytest.raises(ExtractionError, match="Unsupported file type"):
        extract("photo.png", b"\x89PNG....")


def test_tc04_empty_file():
    with pytest.raises(ExtractionError, match="empty"):
        extract("a.txt", b"")


def test_tc05_corrupt_pdf():
    with pytest.raises(ExtractionError):
        extract("bad.pdf", b"%PDF-1.4 garbage")


def test_tc06_mislabelled_docx_named_doc_is_sniffed(sample):
    _, data = sample("short_report.docx")
    assert KEY in " ".join(extract("renamed.doc", data).text.split())


def test_tc07_whitespace_only_file():
    with pytest.raises(ExtractionError, match="No readable text"):
        extract("blank.txt", b"   \n\n  ")


def test_tc08_txt_cp1252_decoding():
    assert "café" in extract("x.txt", "café au lait".encode("cp1252")).text


def test_tc09_doc_pure_python_reader_without_antiword(sample, monkeypatch):
    import sys
    ex = sys.modules["summarizer.extract"]          # package attr `extract` is the function, not the module
    monkeypatch.setattr(ex.shutil, "which", lambda _: None)        # no antiword, no LibreOffice
    assert KEY in " ".join(extract(*sample("short_report.doc")).text.split())
