"""Export a Result as .txt and .docx (Hindi rendered with a Devanagari-capable font)."""
from __future__ import annotations
import re, tempfile
from datetime import datetime
from pathlib import Path
from .pipeline import Result
from .wordcap import unwrap_markdown
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

OUT_DIR = Path(tempfile.mkdtemp(prefix="summaries_"))

def _stem(name):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(name).stem)[:60] or "document"

def _header(r: Result):
    return [f"Source file: {r.filename}", f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", f"Method: {r.method}"]

def save_txt(r: Result) -> str:
    english = unwrap_markdown(r.english)
    hindi = unwrap_markdown(r.hindi) if r.hindi else r.hindi
    lines = ["SUMMARY REPORT", *_header(r), "", f"ENGLISH SUMMARY ({r.english_words} words)", english]
    if hindi:
        lines += ["", f"HINDI SUMMARY / हिंदी सारांश ({r.hindi_words} words)", hindi]
    p = OUT_DIR / f"{_stem(r.filename)}_summary.txt"
    p.write_text("\n".join(lines), encoding="utf-8")
    return str(p)

def save_docx(r: Result) -> str:
    english = unwrap_markdown(r.english)
    hindi = unwrap_markdown(r.hindi) if r.hindi else r.hindi
    d = Document()
    st = d.styles["Normal"]; st.font.name, st.font.size = "Calibri", Pt(11)
    st.element.rPr.rFonts.set(qn("w:cs"), "Nirmala UI")
    d.add_heading("Summary Report", 0)
    for l in _header(r):
        d.add_paragraph(l).runs[0].italic = True
    d.add_heading(f"English Summary ({r.english_words} words)", 1)
    for para in english.split("\n"):
        if para.strip(): d.add_paragraph(para.strip())
    if hindi:
        d.add_heading(f"हिंदी सारांश / Hindi Summary ({r.hindi_words} words)", 1)
        for para in hindi.split("\n"):
            if para.strip():
                run = d.add_paragraph().add_run(para.strip())
                run.font.name = "Nirmala UI"; run._element.rPr.rFonts.set(qn("w:cs"), "Nirmala UI")
    p = OUT_DIR / f"{_stem(r.filename)}_summary.docx"
    d.save(p)
    return str(p)
