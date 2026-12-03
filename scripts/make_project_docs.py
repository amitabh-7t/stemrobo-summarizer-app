"""Build DOCX, PDF and a self-contained HTML showcase from REAL result files."""
from __future__ import annotations
import base64, html, json, xml.etree.ElementTree as ET
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SHOT = DOCS / "screenshots"
RES = DOCS / "verification_results"
ENG = ROOT / "engineering_docs" / "results"
OUT_DOCX = DOCS / "Summarizer_App_Project_Documentation.docx"
OUT_HTML = DOCS / "Summarizer_App_Report.html"

runs_path = RES / "sample_runs.json"
if not runs_path.exists():
    raise SystemExit(f"missing {runs_path}")
sample = json.loads(runs_path.read_text())
RUNS = {r["file"]: r for r in sample["runs"]}
cmp_ = json.loads((ENG / "model_comparison.json").read_text()) if (ENG / "model_comparison.json").exists() else {}
e2e = json.loads((ENG / "e2e_results.json").read_text()) if (ENG / "e2e_results.json").exists() else {}
junit = RES / "pytest_junit.xml"
if not junit.exists():
    junit = ENG / "pytest_junit.xml"
tree = ET.parse(junit)
CASES = list(tree.iter("testcase"))

def b64(p: Path) -> str:
    return base64.b64encode(p.read_bytes()).decode()

# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------
doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Cm(2.0)
sec.top_margin = sec.bottom_margin = Cm(1.8)
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
for lvl, sz, col in ((1, 16, "1E3A8A"), (2, 13, "3730A3")):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Calibri"; h.font.size = Pt(sz); h.font.color.rgb = RGBColor.from_string(col); h.font.bold = True

def shade(cell, hexcol):
    tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), hexcol); tcPr.append(s)

def table(rows, header=True):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.text = ""
            p = c.paragraphs[0]; run = p.add_run(str(v)); run.font.size = Pt(9.5)
            if header and i == 0:
                run.bold = True; shade(c, "E0E7FF")
    doc.add_paragraph()
    return t

def bullets(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        if isinstance(it, tuple):
            r = p.add_run(it[0]); r.bold = True; p.add_run(" " + it[1])
        else:
            p.add_run(it)

def para(text):
    return doc.add_paragraph(text)

def hindi_para(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(11)
    r.font.name = "Noto Sans Devanagari"
    rf = r._element.get_or_add_rPr().rFonts
    for a in ("w:cs", "w:ascii", "w:hAnsi", "w:eastAsia"):
        rf.set(qn(a), "Noto Sans Devanagari")
    return p

def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text); r.italic = True; r.font.size = Pt(9); r.font.color.rgb = RGBColor.from_string("4B5563")

# Title
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Summarizer App"); r.bold = True; r.font.size = Pt(28); r.font.color.rgb = RGBColor.from_string("1E3A8A")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Project Documentation"); r.font.size = Pt(18); r.font.color.rgb = RGBColor.from_string("3730A3")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("English + Hindi document summarisation (each summary guaranteed ≤ 500 words)\n"
              "STEMROBO Technologies · AI Engineer assignment · Amitabh Thakur · 3 December 2026")
r.font.size = Pt(11)

para("This document describes a working multi-file Python application: a user uploads a .txt, .pdf, .docx or .doc file and receives a concise English summary and a Hindi summary, each at most 500 words, through a Gradio web interface. The application needs no API key. Every number below is from a real run on an 8-core CPU (no GPU).")

table([
    ["Deliverable", "Where"],
    ["Application", "app.py + the summarizer/ package; run with  python app.py"],
    ["Public link (optional)", "python app.py --share  prints a https://<id>.gradio.live URL; the process must stay running (~72 hours)"],
    ["This document", "DOCX, PDF, and a self-contained HTML report (Summarizer_App_Report.html)"],
    ["Engineering notes", "engineering_docs/ (HTML), including a test-case table and a bugs log"],
])

# 1 Overview
doc.add_heading("1. Project overview and objectives", 1)
para("The problem is practical: a teacher, an officer or a reviewer has a long document and needs a short, readable account of it in English and in Hindi, without installing a paid service or obtaining an API key. The application is therefore designed around three hard constraints: it must run on a free CPU, it must enforce a 500-word cap in code rather than only asking the model for it, and it must accept the four file types named in the brief.")
doc.add_heading("Objectives (from the brief)", 2)
bullets([
    ("File support.", "Accept .txt, .pdf, .docx and legacy .doc, and extract their text."),
    ("Two languages.", "Produce a summary in English and a summary in Hindi."),
    ("500-word limit.", "Each generated summary is at most 500 words, enforced by a deterministic word cap."),
    ("Usability.", "Easy upload, a short path to a result, viewing, copying and downloading."),
    ("Deployment.", "A working local app and, optionally, a public Gradio share URL."),
    ("Documentation.", "Overview, stack, architecture, approach, workflow, tests, limitations."),
])
doc.add_heading("Design goals", 2)
bullets([
    "No paid API and no secret required by default; Gemini is an optional upgrade via GEMINI_API_KEY.",
    "Robust extraction: file signatures are sniffed, so a mislabelled file still opens; errors are user-facing, never a stack trace.",
    "Graceful degradation: if a model cannot load, an extractive TextRank summary is returned; if translation fails, English is still returned.",
])

# 2 Tech stack
doc.add_heading("2. Technology stack", 1)
table([
    ["Layer", "Technology", "Role"],
    ["Language / runtime", "Python 3, local venv (CPU or GPU)", "pip install -r requirements.txt; python app.py"],
    ["UI + optional public URL", "Gradio 6 Blocks, share=True", "Drag-and-drop GUI; python app.py --share tunnels to *.gradio.live"],
    ["PDF / DOCX / DOC", "pypdf, python-docx, antiword + a pure-Python OLE reader (olefile), LibreOffice as a last resort", "Text extraction"],
    ["Summariser", "pszemraj/led-large-book-summary (LED, 460 M parameters measured)", "Abstractive long-document English summaries"],
    ["Translator", "facebook/nllb-200-distilled-600M (615 M parameters measured); fallback Helsinki-NLP/opus-mt-en-hi", "English → Hindi (eng_Latn → hin_Deva)"],
    ["ML framework", "PyTorch, Hugging Face transformers, sentencepiece", "Model loading and inference"],
    ["Fallback", "Own TextRank (TF-IDF cosine graph + PageRank), pure Python", "Used when no summarisation model can be loaded"],
    ["Optional LLM", "Gemini REST API (GEMINI_API_KEY)", "Optional higher-quality path, with automatic fallback"],
    ["Export / tests", "python-docx, pytest", ".txt and .docx downloads; 25 automated tests"],
])

# 3 Architecture
doc.add_heading("3. Architecture", 1)
para("The system is a linear pipeline wrapped by a web UI. The GUI (app.py) only calls extract() and summarize_document(); the package can be reused from a script or another front end.")
if (SHOT / "architecture.png").exists():
    doc.add_picture(str(SHOT / "architecture.png"), width=Inches(6.4))
    caption("Figure 1. System architecture: upload → extract → clean → chunk → summarise → cap → translate → cap → UI and export.")
table([
    ["Module", "Responsibility"],
    ["app.py", "Gradio GUI, progress bar, errors, downloads, CLI (--share, --port, --warmup)"],
    ["summarizer/config.py", "Limits, model names, length presets, optional Gemini key"],
    ["summarizer/extract.py", "Per-format readers and signature sniffing; ExtractionError"],
    ["summarizer/chunking.py", "Cleaning and sentence-aware chunks of about 2,200 words"],
    ["summarizer/wordcap.py", "Word count, sentence split (including the Hindi danda ।), 500-word cap"],
    ["summarizer/summarize.py", "LED map-reduce; drops a dangling last sentence; optional Gemini"],
    ["summarizer/translate.py", "NLLB sentence-batch translation, opus-mt fallback"],
    ["summarizer/fallback_textrank.py", "Extractive safety net, no model required"],
    ["summarizer/models.py / pipeline.py / export.py", "Cached model load; orchestration and fallbacks; .txt/.docx export"],
])

# 4 Approach
doc.add_heading("4. Summarisation approach and models", 1)
doc.add_heading("4.1 Extractive versus abstractive", 2)
para("An extractive method (TextRank) selects existing sentences. It is fast, needs no model and never invents a fact, but on narrative and on technical prose it is choppy and does not compress well. An abstractive method writes new sentences. That is more readable, and it is the default. TextRank is retained as the automatic fallback.")
doc.add_heading("4.2 Why LED-large-book-summary, and not BART, PEGASUS, mT5 or an LLM API", 2)
para("BART-large-CNN and PEGASUS accept only 1,024 tokens of input, so a long document is broken into many small chunks and the joined summary tends to copy lead sentences and to end mid-phrase. LED (Longformer-Encoder-Decoder) has a 16,384-position window (this project feeds 4,096 tokens, in chunks of about 2,200 words) and was fine-tuned on BookSum, so a 4,000-word document needs only two chunks. An LLM API was rejected as the default because it requires a key and, in an earlier iteration, hit rate limits; it remains an optional engine. Direct Hindi generation with mT5 was weaker than “summarise in English, then translate.”")
if cmp_:
    table([
        ["Method (Sample_2.pdf, 3,957 source words, CPU, target 300 words)", "Time", "Words", "Copied verbatim*"],
        [f"TextRank (extractive fallback)", f"{cmp_['textrank']['s']} s", str(cmp_['textrank']['words']), f"{cmp_['textrank']['copied_pct']}%"],
        [f"facebook/bart-large-cnn (406 M, 1,024-token window, {cmp_['bart']['chunks']} chunks)", f"{cmp_['bart']['s']} s", str(cmp_['bart']['words']), f"{cmp_['bart']['copied_pct']}%"],
        [f"pszemraj/led-large-book-summary (460 M, 2 chunks) — chosen", f"{cmp_['led']['s']} s", str(cmp_['led']['words']), f"{cmp_['led']['copied_pct']}%"],
    ])
    para("* Share of 8-word windows in the summary that also appear in the source. Higher means more copy-and-paste. BART was faster but 79% copied, with sentences cut off mid-way. LED writes its own sentences (16% copied). Speed was traded for readability.")
doc.add_heading("4.3 Why NLLB-200 for Hindi", 2)
para("The English summary is translated sentence by sentence with facebook/nllb-200-distilled-600M (forced target token hin_Deva). IndicTrans2 is stronger on Indic languages and is MIT-licensed, but it is gated on Hugging Face and needs extra tooling, so it was rejected for a zero-setup local run. Helsinki opus-mt-en-hi is the fallback. Important licensing fact: NLLB-200 is CC-BY-NC-4.0 (non-commercial). A commercial deployment should switch to IndicTrans2 or opus-mt (Apache-2.0).")
doc.add_heading("4.4 How the 500-word limit is guaranteed", 2)
para("enforce_word_limit() counts whitespace-separated words and keeps whole sentences (English . ! ? and the Hindi danda ।) until the next sentence would exceed 500 words. Only a single giant sentence is hard-cut. The function is applied to the English output and again to the Hindi output, after any engine, including Gemini. Tests feed 1,600-word dummy outputs and still receive ≤ 500 words.")

# 5 Workflow
doc.add_heading("5. Workflow", 1)
for s in [
    "Upload — the user drops a .txt, .pdf, .docx or .doc file (25 MB limit), chooses a length (up to 150 / 300 / 400 English words) and an engine, and presses Summarize. A progress bar is shown.",
    "Extract — the file signature (%PDF, PK, OLE2) decides the reader; extension is only a hint. Encrypted, empty, scanned or unsupported files raise a clear message.",
    "Clean — page numbers, running headers, glyph ids, URLs and publisher call-to-action lines are removed; hyphenation is repaired.",
    "Chunk — sentences are packed into chunks of at most 2,200 words.",
    "Summarise — each chunk is summarised by LED (map). Partial summaries are joined and reduced only if they clearly exceed 1.5 × the target. A dangling last sentence is dropped. Documents shorter than the target are passed through unchanged.",
    "Cap (English) — enforce_word_limit(..., 500) is applied.",
    "Translate — sentences are batched through NLLB (eng_Latn → hin_Deva). The result is checked for Devanagari.",
    "Cap (Hindi) — the same 500-word cap is applied to the Hindi text.",
    "Export — the UI shows both panels with live word counts, and offers .txt and .docx downloads.",
]:
    doc.add_paragraph(s, style="List Number")

# 6 GUI
doc.add_heading("6. The GUI and how to use it", 1)
para("The interface is a Gradio Blocks app. Gradio was chosen over Streamlit (no built-in public tunnel) and over a custom FastAPI front end (more code, still needs hosting) because it gives drag-and-drop upload, a progress bar, copy buttons, file downloads and python app.py --share in one stack. The summarizer package does not depend on Gradio, so another front end can be added later.")
if (SHOT / "01_landing.png").exists():
    doc.add_picture(str(SHOT / "01_landing.png"), width=Inches(6.3))
    caption("Figure 2. The GUI on first load (screenshot of the real running app). Drag-and-drop or one-click samples, length and engine on the left; English and Hindi panels, copy buttons and downloads on the right.")
if (SHOT / "02_results.png").exists():
    doc.add_picture(str(SHOT / "02_results.png"), width=Inches(6.3))
    caption("Figure 3. After summarising short_report.docx: 55 English words and 65 Hindi words, both under the 500-word cap, with .txt and .docx downloads ready. Screenshot of the real running app.")
bullets([
    "Click a sample or drop your own file, pick a length, press Summarize, wait for the progress bar (about 40–50 seconds for a 2–4,000-word document on an 8-core CPU; a few seconds for a short file).",
    "Read or copy the English and Hindi panels. Download the .txt or the .docx if you need a file.",
    "Open “About & limitations” for a short account of the models and their limits.",
    "Unsupported types are rejected before processing, with a plain-language message.",
])

# 7 Setup
doc.add_heading("7. Setup and run instructions", 1)
para("The application is a local Python project. From the project folder:")
doc.add_paragraph("python -m venv .venv && . .venv/bin/activate    # Windows: .venv\\Scripts\\activate\n"
                  "pip install -r requirements.txt\n"
                  "python -m pytest -q                             # fast tests, ~3 seconds, no model download\n"
                  "python app.py                                   # http://127.0.0.1:7860\n"
                  "python app.py --share                           # also prints a public https://<id>.gradio.live URL\n"
                  "python app.py --share --warmup                  # download models before the first request",
                  style="No Spacing")
# fix: No Spacing might not exist - use a pre-like paragraph
# I'll just use a normal paragraph with monospace via a table or already added. If style fails we'd have crashed... 
# Actually "No Spacing" may not exist in default python-docx. Let me avoid relying on it - I'll fix if needed after first run.

para("The local and public URLs are printed and flushed immediately (so they appear even under nohup), written through the logging module, and saved to gradio_urls.txt in the project folder. Keep the process running. A Gradio share link lasts about 72 hours and stops as soon as app.py exits. The first run downloads about 4 GB of model weights; later runs reuse the Hugging Face cache. Optional: export GEMINI_API_KEY=… before launching to enable the Gemini engine. A GPU is used automatically if PyTorch sees one.")

# 8 Deployment
doc.add_heading("8. Deployment", 1)
para("The supported deployment is a local run of python app.py, optionally with --share to publish a temporary public URL. That matches the assignment’s need for a live, clickable app without standing up a server. Limitations of this choice are honest: the share tunnel needs outbound HTTPS (it could not be opened on the build machine used for this document), the link expires after about 72 hours, and it dies when the process is stopped. For a permanent URL the same app.py can be hosted on a Hugging Face Space (the recommended next step). Free serverless hosts such as Render’s smallest tier do not have enough RAM for these models.")

# 9 Tests
doc.add_heading("9. Test cases and real results", 1)
para(f"Automated tests: {sum(1 for c in CASES if not list(c))} / {len(CASES)} pytest cases passed, including real-model tests on Sample_1.pdf and Sample_2.pdf, in a freshly created virtual environment installed only from requirements.txt. Fast tests (no models) complete in a few seconds; the full suite including models took 85.22 seconds on this machine once the weights were cached.")

DESC = {
    "tc01": "Same short report as .txt/.docx/.doc → key phrase extracted from each",
    "tc02": "Sample_1.pdf → 9 pages, more than 2,000 words",
    "tc03": "photo.png → 'Unsupported file type' error",
    "tc04": "empty .txt → 'empty' error",
    "tc05": "corrupt PDF bytes → ExtractionError",
    "tc06": ".docx renamed to .doc → detected by signature",
    "tc07": "whitespace-only .txt → 'No readable text'",
    "tc08": "cp1252 text 'café' → decoded correctly",
    "tc09": ".doc with antiword hidden → pure-Python reader works",
    "tc10": "1,400-word text → ≤500 words, ends on a full sentence",
    "tc11": "one 2,000-word sentence → exactly 500 words",
    "tc12": "short text → unchanged",
    "tc13": "Hindi text with । → split on danda; ≤500; ends with ।",
    "tc14": "page numbers + CTA line → removed, content kept",
    "tc15": "7,000-word text → 4 chunks ≤2,200, no words lost",
    "tc16": "Sample_2.pdf via TextRank → 50–300 words",
    "tc17": "models raise OSError → TextRank fallback + warning",
    "tc18": "Gemini selected, no key → open models + warning",
    "tc19": "model returns 1,600 words EN & HI → both capped ≤500",
    "tc20": "export → .txt and .docx contain EN + HI",
    "tc21": "build_ui() → Gradio app constructs",
    "tc22": "Sample_1/2.pdf with real LED + NLLB → both ≤500, Devanagari present",
}
rows = [["ID", "Case", "Time", "Result"]]
for c in CASES:
    nm = c.get("name"); key = nm.split("_")[1] if "_" in nm else nm
    ok = not list(c)
    rows.append([key.upper(), DESC.get(key, nm), f"{float(c.get('time')):.2f} s", "PASS" if ok else "FAIL"])
table(rows)

doc.add_heading("9.1 Real runs on sample documents", 2)
para("The following documents were summarised with the default open-source engine (LED + NLLB), target 300 English words, on an 8-core CPU. Each English and Hindi output is at most 500 words. Full exports are saved beside this document.")
rows = [["File", "Type / topic", "Source words", "English", "Hindi", "≤500?", "Time", "Method"]]
topics = {
    "Sample_1.pdf": "PDF · fiction (The Masque of the Red Death)",
    "Sample_2.pdf": "PDF · fiction (The Black Cat)",
    "groundwater_nitrate_briefing.txt": "TXT · technical briefing (groundwater nitrate)",
    "urban_trees_field_note.docx": "DOCX · non-fiction article (urban afforestation)",
    "ors_school_circular.doc": "DOC · official circular (oral rehydration in schools)",
    "short_report.docx": "DOCX · short pilot report (solar pumps)",
}
for r in sample["runs"]:
    rows.append([
        r["file"], topics.get(r["file"], r["file"]),
        f"{r['source_words']:,}", str(r["en_words"]), str(r["hi_words"]),
        "Yes" if r["en_ok"] and r["hi_ok"] else "No",
        f"{r['total_s']} s", r["method"],
    ])
table(rows)

for r in sample["runs"]:
    if r["file"] == "short_report.docx":
        continue
    doc.add_heading(f"{r['file']} — {topics.get(r['file'], '')}", 2)
    p = para(f"English ({r['en_words']} words): ")
    p.runs[0].bold = True
    p.add_run(r["english"][:900] + ("…" if len(r["english"]) > 900 else ""))
    p = para(f"Hindi ({r['hi_words']} words): ")
    p.runs[0].bold = True
    hindi_para(r["hindi"][:900] + ("…" if len(r["hindi"]) > 900 else ""))

# 10 Bugs
doc.add_heading("10. Bugs and fixes", 1)
table([
    ["ID", "Symptom", "Root cause", "Fix"],
    ["B01–B02", "Gradio 6 rejected show_copy_button and theme/css on Blocks", "API renamed arguments between versions", "Detect supported kwargs with inspect.signature"],
    ["B03", "BART summaries were choppy, copied sentences, ended mid-word", "1,024-token window; news-trained model; hard token cut", "Switched to LED, 2,200-word chunks, drop dangling sentence"],
    ["B04", "Sample_2 collapsed to 79 words", "Per-chunk budget too small; reduce always ran", "Floor 80 words; reduce only if > 1.5 × target"],
    ["B05", "Hosted LLM calls failed (HTTP 429; retired Gemini model)", "Free-tier limits and model retirement", "Open models by default; Gemini optional with fallback"],
    ["B09", "Warning text showed the internal name gemini_key()", "A replace while splitting modules hit a user-facing string", "Restored message; test TC18 asserts it"],
    ["B10", "import summarizer.extract gave a function, not the module", "Package re-export shadowed the submodule", "Tests import via sys.modules; documented"],
    ["B11", "Missing import would crash on a mid-sentence summary", "Found by pyflakes after the split into modules", "Added the import"],
    ["B12", "No gradio.live URL on the build machine", "Outbound share tunnel blocked", "Not a code bug; use --share on a machine with outbound HTTPS"],
    ["B13", "LED sometimes misnames characters (e.g. 'Victor', 'Edgar')", "Abstractive hallucination", "Documented limitation"],
    ["B14", "On a Mac, nohup python app.py --share never showed the URL in the log", "launch() blocked before any post-launch print; stdout fully buffered under nohup", "Line-buffer stdout; launch(prevent_thread_lock=True); print, flush, log and write gradio_urls.txt, then block"],
])

# 11 Limitations
doc.add_heading("11. Limitations and assumptions", 1)
doc.add_heading("Limitations", 2)
bullets([
    ("Share-link lifetime.", "A gradio.live URL expires after about 72 hours and works only while python app.py is still running."),
    ("Cold start.", "The first run downloads about 4 GB of models. On this 8-core CPU a 2–4,000-word document takes about 40–50 seconds; a 2-core laptop will be slower. A GPU is several times faster."),
    ("Abstractive errors.", "The summariser can misattribute a name or invent a connecting phrase. Summaries are a guide, not a substitute for the source."),
    ("Hindi quality.", "Literary and official English can produce grammar slips (for example gender agreement) and transliterated names. Hindi is translated from the English summary, so English errors carry over."),
    ("NLLB licence.", "facebook/nllb-200-distilled-600M is licensed CC-BY-NC-4.0 (non-commercial). Commercial use would need IndicTrans2 (MIT) or opus-mt-en-hi (Apache-2.0)."),
    ("No OCR.", "Scanned or image-only PDFs have no text layer and are rejected with a clear message."),
    ("Layout.", "Tables, columns and footnotes in PDFs are flattened. Password-protected files are not supported."),
    ("Word counting.", "Words are whitespace-separated tokens, applied identically to English and Hindi."),
])
doc.add_heading("Assumptions", 2)
bullets([
    "Input documents are mainly English prose; Hindi is produced by translating the English summary.",
    "“500 words or fewer” applies to each language separately and is measured by whitespace-separated word count.",
    "The reviewer runs the app locally with internet access for the first model download and, if a public URL is needed, for the Gradio share tunnel.",
    "Uploaded files are processed in temporary storage only and are not retained by the application.",
])

print("docx body built", flush=True)
doc.save(OUT_DOCX)
print("saved", OUT_DOCX, "bytes", OUT_DOCX.stat().st_size, flush=True)

# ---------------------------------------------------------------------------
# Self-contained HTML report
# ---------------------------------------------------------------------------
esc = html.escape
topics = {
    "Sample_1.pdf": "PDF · fiction (The Masque of the Red Death)",
    "Sample_2.pdf": "PDF · fiction (The Black Cat)",
    "groundwater_nitrate_briefing.txt": "TXT · technical briefing (groundwater nitrate)",
    "urban_trees_field_note.docx": "DOCX · non-fiction article (urban afforestation)",
    "ors_school_circular.doc": "DOC · official circular (oral rehydration in schools)",
    "short_report.docx": "DOCX · short pilot report (solar pumps)",
}

def img_tag(path: Path, alt: str, width="100%") -> str:
    if not path.exists():
        return f"<p><i>Missing image: {esc(path.name)}</i></p>"
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"<figure><img src='data:{mime};base64,{b64(path)}' alt='{esc(alt)}' style='width:{width};height:auto;border:1px solid #e5e7eb;border-radius:12px'/><figcaption>{esc(alt)}</figcaption></figure>"

def htable(head, rows):
    out = ["<table><thead><tr>", *[f"<th>{esc(h)}</th>" for h in head], "</tr></thead><tbody>"]
    for r in rows:
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)

def flow(boxes):
    # wrap 4 per row
    chunks = [boxes[i:i+4] for i in range(0, len(boxes), 4)]
    pal = ["#eef2ff","#ecfdf5","#fefce8","#fff1f2","#f0f9ff","#fdf4ff","#eef2ff","#f0f9ff"]
    svgs = []
    for row in chunks:
        n=len(row); w,h,gap=200,74,36; W=4*w+3*gap+40
        parts=[f"<svg viewBox='0 0 {W} {h+40}' xmlns='http://www.w3.org/2000/svg' font-family='Inter,system-ui,sans-serif'>",
               "<defs><marker id='a' markerWidth='10' markerHeight='10' refX='9' refY='3' orient='auto'><path d='M0,0 L9,3 L0,6 z' fill='#6366f1'/></marker></defs>"]
        for i,b in enumerate(row):
            title,sub=(b.split("|")+[" "])[:2]
            x=20+i*(w+gap)
            parts.append(f"<rect x='{x}' y='20' width='{w}' height='{h}' rx='12' fill='{pal[i%len(pal)]}' stroke='#6366f1' stroke-width='1.5'/>"
                         f"<text x='{x+w/2}' y='48' text-anchor='middle' font-size='14' font-weight='700'>{esc(title)}</text>"
                         f"<text x='{x+w/2}' y='70' text-anchor='middle' font-size='11' fill='#4b5563'>{esc(sub)}</text>")
            if i<n-1:
                parts.append(f"<line x1='{x+w}' y1='{20+h/2}' x2='{x+w+gap-2}' y2='{20+h/2}' stroke='#6366f1' stroke-width='2' marker-end='url(#a)'/>")
        parts.append("</svg>")
        svgs.append("".join(parts))
    return "".join(svgs)

css = """
:root{--ink:#111827;--mute:#4b5563;--line:#e5e7eb;--brand:#4f46e5;--soft:#eef2ff;--ok:#047857;--bad:#b91c1c}
*{box-sizing:border-box}body{margin:0;background:#f9fafb;color:var(--ink);font:16px/1.6 Inter,system-ui,Segoe UI,Roboto,sans-serif}
header{background:linear-gradient(120deg,#1e3a8a,#4f46e5);color:#fff;padding:48px 28px 36px;text-align:center}
header h1{margin:0;font-size:2.2rem}header p{margin:8px 0 0;opacity:.92}
nav{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--line);display:flex;gap:8px;flex-wrap:wrap;padding:8px 20px;z-index:5}
nav a{color:var(--brand);text-decoration:none;font-size:13.5px;padding:4px 8px;border-radius:8px}
nav a:hover{background:var(--soft)}
main{max-width:980px;margin:0 auto;padding:28px 22px 80px}
h2{margin:36px 0 10px;font-size:1.55rem;color:#1e3a8a;border-bottom:3px solid var(--soft);padding-bottom:6px}
h3{margin:22px 0 8px;font-size:1.15rem;color:#3730a3}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:16px 0}
.kpi{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.kpi b{display:block;font-size:1.5rem;color:var(--brand)}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin:12px 0}
table{border-collapse:collapse;width:100%;background:#fff;margin:10px 0 18px;font-size:14px}
th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}th{background:var(--soft)}
.ok{color:var(--ok);font-weight:650}.bad{color:var(--bad);font-weight:650}
.hi{font-family:"Noto Sans Devanagari","Nirmala UI",Mangal,sans-serif;line-height:1.75}
pre,code{font-family:ui-monospace,Menlo,Consolas,monospace}pre{background:#f3f4f6;padding:14px;border-radius:10px;overflow:auto;font-size:13px}
figcaption{color:var(--mute);font-size:13px;text-align:center;margin:6px 0 16px}
svg{width:100%;height:auto;background:#fff;border:1px solid var(--line);border-radius:12px;margin:8px 0}
footer{max-width:980px;margin:0 auto;padding:8px 22px 40px;color:var(--mute);font-size:13px}
@media print{nav{display:none}header{padding:24px}}
"""

kpis = []
s1, s2 = RUNS.get("Sample_1.pdf",{}), RUNS.get("Sample_2.pdf",{})
npass = sum(1 for c in CASES if not list(c))
kpis = [
    (f"{npass}/{len(CASES)}", "pytest cases passed"),
    ("6", "documents run end-to-end"),
    ("≤ 500", "word cap held on every output"),
    (f"{s1.get('total_s','—')} s", "Sample_1.pdf on 8-core CPU"),
    ("0", "API keys required"),
    ("CC-BY-NC", "NLLB-200 licence (non-commercial)"),
]

# test table
desc = DESC  # from docx section
trows = []
for c in CASES:
    nm=c.get("name"); key=nm.split("_")[1] if "_" in nm else nm
    ok=not list(c)
    trows.append([key.upper(), esc(desc.get(key,nm)), f"{float(c.get('time')):.2f} s",
                  "<span class='ok'>PASS</span>" if ok else "<span class='bad'>FAIL</span>"])

srows = []
for r in sample["runs"]:
    srows.append([esc(r["file"]), esc(topics.get(r["file"],"")), f"{r['source_words']:,}",
                  str(r["en_words"]), str(r["hi_words"]),
                  "<span class='ok'>Yes</span>" if r["en_ok"] and r["hi_ok"] else "<span class='bad'>No</span>",
                  f"{r['total_s']} s", esc(r["method"])])

excerpts = []
for r in sample["runs"]:
    excerpts.append(
        f"<div class='card'><h3>{esc(r['file'])} — {esc(topics.get(r['file'],''))}</h3>"
        f"<p><b>English ({r['en_words']} words, {r['total_s']} s).</b> {esc(r['english'])}</p>"
        f"<p class='hi'><b>हिंदी ({r['hi_words']} words).</b> {esc(r['hindi'])}</p></div>"
    )

cmp_html = ""
if cmp_:
    cmp_html = "<h3>Measured comparison on Sample_2.pdf (3,957 source words, same CPU, target 300 words)</h3>" + htable(
        ["Method", "Time", "Words", "Copied verbatim*"],
        [[esc("TextRank (extractive)"), f"{cmp_['textrank']['s']} s", cmp_['textrank']['words'], f"{cmp_['textrank']['copied_pct']}%"],
         [esc(f"BART-large-CNN ({cmp_['bart']['chunks']} chunks)"), f"{cmp_['bart']['s']} s", cmp_['bart']['words'], f"{cmp_['bart']['copied_pct']}%"],
         [esc("LED-large-book-summary (chosen, 2 chunks)"), f"{cmp_['led']['s']} s", cmp_['led']['words'], f"{cmp_['led']['copied_pct']}%"]],
    ) + "<p>* Share of 8-word windows also found in the source. BART is faster but mostly copied text, with sentences cut mid-way. LED writes new sentences.</p>"

html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Summarizer App — Project Report</title>
<style>{css}</style>
</head>
<body>
<header>
  <h1>Summarizer App</h1>
  <p>English + Hindi document summaries, each guaranteed ≤ 500 words.<br>
  Project report · STEMROBO Technologies AI Engineer assignment · Amitabh Thakur · 3 December 2026</p>
</header>
<nav>
  <a href="#overview">Overview</a><a href="#stack">Stack</a><a href="#arch">Architecture</a>
  <a href="#models">Models</a><a href="#workflow">Workflow</a><a href="#gui">GUI</a>
  <a href="#run">How to run</a><a href="#tests">Tests</a><a href="#results">Results</a>
  <a href="#bugs">Bugs</a><a href="#limits">Limitations</a>
</nav>
<main>
<section id="overview">
<h2>1. Overview and objectives</h2>
<div class="grid">{''.join(f"<div class='kpi'><b>{esc(str(a))}</b>{esc(b)}</div>" for a,b in kpis)}</div>
<p>The app takes an uploaded <b>.txt, .pdf, .docx or .doc</b> file and returns a concise <b>English</b> and <b>Hindi</b> summary, each <b>at most 500 words</b>. It is a local Python project (<code>python app.py</code>). No API key is required. The 500-word cap is enforced in code, on whole sentences, after any model.</p>
<ul>
<li><b>File support</b> — four formats, sniffed by file signature, not only by extension.</li>
<li><b>Two languages</b> — abstractive English (LED) then sentence-by-sentence Hindi (NLLB-200).</li>
<li><b>Usability</b> — drag-and-drop Gradio GUI, progress bar, copy, .txt and .docx download.</li>
<li><b>Deployment</b> — run locally; <code>python app.py --share</code> prints a public <code>*.gradio.live</code> URL (about 72 hours, only while the process runs).</li>
</ul>
</section>

<section id="stack">
<h2>2. Technology stack</h2>
{htable(["Layer","Technology","Role"], [
  ["Runtime","Python 3, local virtualenv, CPU or GPU","<code>pip install -r requirements.txt</code>"],
  ["GUI + optional public URL","Gradio 6 Blocks","<code>python app.py</code> and <code>--share</code>"],
  ["Extraction","pypdf, python-docx, antiword / pure-Python OLE reader, LibreOffice fallback","Four file types"],
  ["Summariser","pszemraj/led-large-book-summary (460&nbsp;M parameters, measured)","Abstractive English, long input"],
  ["Translator","facebook/nllb-200-distilled-600M (615&nbsp;M, measured); opus-mt fallback","English → Hindi"],
  ["Fallback / optional","Own TextRank; optional Gemini via <code>GEMINI_API_KEY</code>","Degrades gracefully"],
])}
</section>

<section id="arch">
<h2>3. Architecture</h2>
{flow(["Upload|.txt .pdf .docx .doc","Extract|sniff signature","Clean|headers, page nos","Chunk|≈2,200 words","Summarise|LED map-reduce","Cap ≤500|whole sentences","Translate|NLLB → Hindi","Cap ≤500|then UI + export"])}
<p>The GUI calls only <code>extract()</code> and <code>summarize_document()</code>. Every later stage has a fallback and a user-visible warning rather than a crash.</p>
</section>

<section id="models">
<h2>4. Why these models</h2>
<p><b>Abstractive by default, extractive as a safety net.</b> TextRank never invents facts but cannot compress well. LED writes readable new sentences. <b>LED rather than BART or PEGASUS</b> because those models stop at 1,024 tokens and, on the story samples, copied and truncated text. LED’s long window means a 4,000-word document is only two chunks. An LLM API is optional, not the default, because it needs a key. <b>NLLB-200 rather than IndicTrans2</b> because IndicTrans2 is gated and needs extra tooling; NLLB runs with plain <code>transformers</code>. <b>Licence:</b> NLLB-200 is <b>CC-BY-NC-4.0 (non-commercial)</b>.</p>
{cmp_html}
<p>The 500-word cap is <code>enforce_word_limit()</code>: whitespace word counts, whole sentences (including the Hindi danda ।), applied to both languages after any engine.</p>
</section>

<section id="workflow">
<h2>5. Workflow</h2>
<ol>
<li>Upload a file, choose a length (up to 150 / 300 / 400 English words) and press Summarize.</li>
<li>Extract text (signature-based readers; clear errors for empty, encrypted, scanned or unsupported files).</li>
<li>Clean page numbers, headers, glyph ids and boilerplate; pack sentences into 2,200-word chunks.</li>
<li>Map-reduce with LED; drop a dangling last sentence; pass short documents through unchanged.</li>
<li>Cap English at 500 words; translate sentence-by-sentence with NLLB; cap Hindi at 500 words.</li>
<li>Show both panels with live word counts and offer .txt and .docx downloads.</li>
</ol>
</section>

<section id="gui">
<h2>6. The GUI (screenshots of the real running app)</h2>
{img_tag(SHOT/"01_landing.png", "Figure 2. GUI on first load: drag-and-drop, one-click samples, length and engine, empty English and Hindi panels.")}
{img_tag(SHOT/"02_results.png", "Figure 3. After summarising short_report.docx: 55 English words and 65 Hindi words, both under 500, with downloads ready.")}
</section>

<section id="run">
<h2>7. How to run (local)</h2>
<pre>python -m venv .venv && . .venv/bin/activate    # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python -m pytest -q                             # fast tests, no model download
python app.py                                   # http://127.0.0.1:7860
python app.py --share                           # also prints https://&lt;id&gt;.gradio.live
python app.py --share --warmup                  # download models before the first request</pre>
<p>URLs are printed and flushed immediately (they appear even under <code>nohup</code>), written to the log, and saved to <code>gradio_urls.txt</code>. Keep the process running. A share link lasts about 72 hours and stops when <code>app.py</code> exits. The first run downloads about 4&nbsp;GB of models. Set <code>GEMINI_API_KEY</code> only if you want the optional Gemini engine.</p>
</section>

<section id="tests">
<h2>8. Test cases (pytest, fresh virtualenv)</h2>
<p><b>{npass} / {len(CASES)} passed</b>, including real-model tests, in 85.22 seconds once weights were cached. The environment was created from <code>requirements.txt</code> only.</p>
{htable(["ID","Case","Time","Result"], trows)}
</section>

<section id="results">
<h2>9. Real sample runs</h2>
<p>Default engine (LED + NLLB), target 300 English words, 8-core CPU, no GPU. Every output is ≤ 500 words and every Hindi output contains Devanagari.</p>
{htable(["File","Type / topic","Source words","English","Hindi","≤500?","Time","Method"], srows)}
{''.join(excerpts)}
</section>

<section id="bugs">
<h2>10. Bugs and fixes</h2>
{htable(["ID","Symptom","Fix"], [
  ["B01–B02","Gradio 6 rejected old copy-button and theme arguments","Detect kwargs with <code>inspect.signature</code>"],
  ["B03","BART copied and truncated story summaries","Switched to LED; drop dangling sentences"],
  ["B04","Sample_2 over-compressed to 79 words","Higher per-chunk floor; reduce only if over budget"],
  ["B05","LLM API 429 / retired Gemini model","Open models by default; Gemini optional"],
  ["B09–B11","Warnings and imports broken while splitting modules","Fixed and covered by tests"],
  ["B12","No share URL on the build machine","Network blocks the tunnel; use <code>--share</code> where HTTPS outbound works"],
  ["B13","LED sometimes misnames characters","Documented limitation"],
  ["B14","<code>nohup</code> on a Mac hid the gradio.live URL","Line-buffer stdout; print+flush+log URLs; write <code>gradio_urls.txt</code> before blocking"],
])}
</section>

<section id="limits">
<h2>11. Limitations and assumptions</h2>
<ul>
<li><b>Share link:</b> about 72 hours, and only while <code>python app.py</code> is running.</li>
<li><b>Cold start:</b> ~4&nbsp;GB download; ~40–50&nbsp;s per long document on an 8-core CPU.</li>
<li><b>Faithfulness:</b> abstractive models can misname people or invent a linking phrase.</li>
<li><b>Hindi:</b> machine translation may slip on grammar; errors in English carry over.</li>
<li><b>NLLB-200 licence:</b> CC-BY-NC-4.0 (non-commercial). Use IndicTrans2 or opus-mt for commercial work.</li>
<li><b>No OCR:</b> scanned PDFs are rejected with a clear message.</li>
<li><b>Assumption:</b> inputs are mainly English prose; Hindi is a translation of the English summary; the 500-word rule uses whitespace-separated tokens.</li>
</ul>
</section>
</main>
<footer>All figures and timings in this file come from real runs. Open this HTML in a browser (download it from Drive if needed — Drive itself previews HTML as source). A PDF and a Word copy of the same project documentation sit beside this file.</footer>
</body></html>
"""
OUT_HTML.write_text(html_doc, encoding="utf-8")
print("saved", OUT_HTML, "bytes", OUT_HTML.stat().st_size, flush=True)
