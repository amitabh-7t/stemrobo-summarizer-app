"""Text extraction for .txt, .pdf, .docx and legacy .doc (format sniffed by file signature)."""
from __future__ import annotations
import io, shutil, struct, subprocess, tempfile
from dataclasses import dataclass
from pathlib import Path
from .config import SUPPORTED, MAX_UPLOAD_MB

class ExtractionError(ValueError):
    """Raised for unreadable, empty or unsupported files (shown to the user as a message)."""

@dataclass
class Doc:
    filename: str
    file_type: str
    text: str
    pages: int | None = None

def extract(filename: str, data: bytes) -> Doc:
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise ExtractionError(f"Unsupported file type '{ext or 'none'}'. Please upload one of: {', '.join(SUPPORTED)}")
    if not data:
        raise ExtractionError("The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise ExtractionError(f"File is larger than {MAX_UPLOAD_MB} MB.")
    if data.startswith(b"%PDF"):
        doc = _pdf(filename, data)
    elif data.startswith(b"PK\x03\x04") and ext in (".docx", ".doc"):
        doc = _docx(filename, data)
    elif data.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
        doc = _doc(filename, data)
    elif ext == ".txt":
        doc = _txt(filename, data)
    else:
        raise ExtractionError(f"'{filename}' does not look like a valid {ext} file.")
    if not doc.text.split():
        raise ExtractionError("No readable text found (scanned/image-only files need OCR, which is out of scope).")
    return doc

def _txt(name, data):
    for enc in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        try:
            if enc == "utf-16" and data[:2] not in (b"\xff\xfe", b"\xfe\xff"):
                continue
            return Doc(name, "txt", data.decode(enc))
        except UnicodeDecodeError:
            pass
    raise ExtractionError("Could not decode the text file.")

def _pdf(name, data):
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try: reader.decrypt("")
            except Exception: raise ExtractionError("The PDF is password-protected.")
        pages = [(p.extract_text() or "") for p in reader.pages]
    except ExtractionError:
        raise
    except Exception as e:
        raise ExtractionError(f"Could not read the PDF: {e}")
    return Doc(name, "pdf", "\n\n".join(pages), pages=len(pages))

def _docx(name, data):
    import docx
    try:
        d = docx.Document(io.BytesIO(data))
    except Exception as e:
        raise ExtractionError(f"Could not read the DOCX: {e}")
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        parts += [" | ".join(c.text for c in r.cells) for r in t.rows]
    return Doc(name, "docx", "\n".join(parts))

def _doc(name, data):
    text = None
    if shutil.which("antiword"):                         # 1) antiword (best fidelity)
        with tempfile.NamedTemporaryFile(suffix=".doc") as f:
            f.write(data); f.flush()
            r = subprocess.run(["antiword", "-m", "UTF-8.txt", f.name], capture_output=True, text=True)
            if r.returncode == 0 and r.stdout.strip():
                text = r.stdout
    if text is None:                                     # 2) pure-Python piece-table parser
        try:
            text = _doc_piece_table(data)
        except Exception:
            text = None
    if text is None and (shutil.which("soffice") or shutil.which("libreoffice")):   # 3) LibreOffice
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "in.doc").write_bytes(data)
            subprocess.run([shutil.which("soffice") or "libreoffice", "--headless", "--convert-to", "txt:Text",
                            "--outdir", tmp, str(Path(tmp, "in.doc"))], capture_output=True, timeout=90)
            out = Path(tmp, "in.txt")
            text = out.read_text(errors="replace") if out.exists() else None
    if text is None:
        raise ExtractionError("Could not read this .doc file. Please save it as .docx and retry.")
    return Doc(name, "doc", text)

def _doc_piece_table(data: bytes) -> str:
    """Read Word 97+ text via the CLX piece table ([MS-DOC] 2.9.38). Pure Python."""
    import olefile
    ole = olefile.OleFileIO(io.BytesIO(data))
    word = ole.openstream("WordDocument").read()
    table = ole.openstream("1Table" if struct.unpack_from("<H", word, 0x0A)[0] & 0x0200 else "0Table").read()
    csw = struct.unpack_from("<H", word, 32)[0]
    lw = 34 + csw * 2
    cslw = struct.unpack_from("<H", word, lw)[0]
    fc_clx, lcb_clx = struct.unpack_from("<II", word, lw + 2 + cslw * 4 + 2 + 66 * 4)
    clx = table[fc_clx: fc_clx + lcb_clx]
    pos = 0
    while clx[pos] == 0x01:
        pos += 3 + struct.unpack_from("<H", clx, pos + 1)[0]
    lcb = struct.unpack_from("<I", clx, pos + 1)[0]
    plc = clx[pos + 5: pos + 5 + lcb]
    n = (lcb - 4) // 12
    cps = struct.unpack_from(f"<{n + 1}I", plc, 0)
    out = []
    for i in range(n):
        pcd = plc[(n + 1) * 4 + i * 8: (n + 1) * 4 + (i + 1) * 8]
        fc = struct.unpack_from("<I", pcd, 2)[0]
        length = cps[i + 1] - cps[i]
        if fc & 0x40000000:
            fc = (fc & 0x3FFFFFFF) // 2
            out.append(word[fc: fc + length].decode("cp1252", "replace"))
        else:
            fc &= 0x3FFFFFFF
            out.append(word[fc: fc + 2 * length].decode("utf-16-le", "replace"))
    text = "".join(out)
    for a, b in (("\r", "\n"), ("\x07", "\t"), ("\x0b", "\n"), ("\x0c", "\n")):
        text = text.replace(a, b)
    return "".join(c for c in text if c in "\n\t" or ord(c) >= 32)
