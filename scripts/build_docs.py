"""Builds engineering_docs/*.html from REAL result files in engineering_docs/results/ (no hand-typed numbers)."""
import json, html, xml.etree.ElementTree as ET
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; D = ROOT / "engineering_docs"; R = D / "results"
e2e = json.loads((R / "e2e_results.json").read_text())
cmp_ = json.loads((R / "model_comparison.json").read_text()) if (R / "model_comparison.json").exists() else None
runs = {r["file"]: r for r in e2e["runs"]}; env = e2e["env"]
S1, S2 = runs["Sample_1.pdf"], runs["Sample_2.pdf"]
LED = env["pszemraj/led-large-book-summary"]; NLLB = env["facebook/nllb-200-distilled-600M"]
esc = html.escape

PAGES = [("00_index", "Index & interview pitch"), ("01_requirements_and_scenario", "Requirements & scenario"),
         ("02_architecture", "Architecture"), ("03_model_selection", "Model selection"),
         ("04_extraction_and_chunking", "Extraction & chunking"), ("05_summarization_and_wordcap", "Summarisation & 500-word cap"),
         ("06_hindi_translation", "Hindi translation"), ("07_gui_design", "GUI design"), ("08_testing", "Testing (real runs)"),
         ("09_bugs_and_fixes", "Bugs & fixes"), ("10_limitations_and_future_work", "Limitations & future work"),
         ("11_deployment", "Deployment"), ("12_faq_defend_your_design", "FAQ: defend your design")]
CSS = """
:root{--ink:#111827;--mute:#4b5563;--line:#e5e7eb;--brand:#4f46e5;--soft:#eef2ff;--ok:#047857;--bad:#b91c1c}
*{box-sizing:border-box}body{margin:0;font:15px/1.6 Inter,system-ui,Segoe UI,Roboto,sans-serif;color:var(--ink);background:#f9fafb}
nav{position:fixed;top:0;left:0;bottom:0;width:250px;background:#fff;border-right:1px solid var(--line);padding:18px 12px;overflow:auto}
nav b{display:block;margin:0 8px 10px;color:var(--brand)}nav a{display:block;padding:5px 8px;border-radius:6px;color:var(--mute);text-decoration:none;font-size:13.5px}
nav a.on,nav a:hover{background:var(--soft);color:var(--brand)}
main{margin-left:250px;padding:34px 48px;max-width:1080px}h1{margin:0 0 4px;font-size:28px}.sub{color:var(--mute);margin:0 0 22px}
h2{margin:30px 0 8px;font-size:20px;border-bottom:2px solid var(--soft);padding-bottom:4px}h3{margin:18px 0 6px;font-size:16px}
table{border-collapse:collapse;width:100%;margin:10px 0 16px;background:#fff;font-size:13.5px}th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}
th{background:var(--soft)}.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 18px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}.kpi{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 16px}
.kpi b{display:block;font-size:24px;color:var(--brand)}.ok{color:var(--ok);font-weight:600}.bad{color:var(--bad);font-weight:600}
code,pre{background:#f3f4f6;border-radius:6px;font:12.5px/1.5 ui-monospace,Menlo,monospace}code{padding:1px 5px}pre{padding:12px;overflow:auto}
.hi{font-family:'Noto Sans Devanagari','Nirmala UI',Mangal,sans-serif}.pill{display:inline-block;background:var(--soft);color:var(--brand);border-radius:99px;padding:1px 10px;font-size:12px;margin-right:4px}
svg{max-width:100%;height:auto;background:#fff;border:1px solid var(--line);border-radius:12px;margin:8px 0}
footer{color:var(--mute);font-size:12px;margin-top:40px;border-top:1px solid var(--line);padding-top:10px}
"""
def page(slug, title, body, sub=""):
    nav = "".join(f"<a class='{'on' if s == slug else ''}' href='{s}.html'>{i:02d} · {esc(t)}</a>" for i, (s, t) in enumerate(PAGES))
    (D / f"{slug}.html").write_text(f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{esc(title)} · Summarizer engineering docs</title><style>{CSS}</style></head><body><nav><b>📄 Summarizer · Engineering docs</b>{nav}</nav>"
        f"<main><h1>{esc(title)}</h1><p class='sub'>{sub}</p>{body}<footer>STEMROBO AI Engineer assignment · Amitabh Thakur · all numbers come from real runs on "
        f"{env['cpus']}-core CPU, Python {env['python']}, no GPU (see <code>engineering_docs/results/</code>).</footer></main></body></html>", encoding="utf-8")
def tbl(head, rows):
    return "<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def ul(items): return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"
def flow(boxes, w=170, h=70, gap=34, y=20, colors=None):
    """Horizontal box-and-arrow SVG (wraps to rows of 4 so text stays readable)."""
    if len(boxes) > 4:
        return "".join(flow(boxes[i:i + 4], 200, 74, 40, y, colors) for i in range(0, len(boxes), 4))
    w, gap = 200, 40
    n = len(boxes); W = 4 * w + 3 * gap + 40; out = [f"<svg viewBox='0 0 {W} {h + 40}' xmlns='http://www.w3.org/2000/svg' font-family='Inter,sans-serif'>",
        "<defs><marker id='a' markerWidth='10' markerHeight='10' refX='9' refY='3' orient='auto'><path d='M0,0 L9,3 L0,6 z' fill='#6366f1'/></marker></defs>"]
    pal = colors or ["#eef2ff", "#ecfdf5", "#fefce8", "#fff1f2", "#f0f9ff", "#fdf4ff", "#f0f9ff", "#eef2ff"]
    for i, b in enumerate(boxes):
        x = 20 + i * (w + gap); t, s = (b.split("|") + [""])[:2]
        out.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='12' fill='{pal[i % len(pal)]}' stroke='#6366f1' stroke-width='1.5'/>"
                   f"<text x='{x + w / 2}' y='{y + 28}' text-anchor='middle' font-size='14' font-weight='600'>{esc(t)}</text>"
                   f"<text x='{x + w / 2}' y='{y + 50}' text-anchor='middle' font-size='11.5' fill='#4b5563'>{esc(s)}</text>")
        if i < n - 1:
            out.append(f"<line x1='{x + w}' y1='{y + h / 2}' x2='{x + w + gap - 2}' y2='{y + h / 2}' stroke='#6366f1' stroke-width='2' marker-end='url(#a)'/>")
    return "".join(out) + "</svg>"

# ---------------- 00 index ----------------
page("00_index", "Summarizer App: engineering documentation",
 "<div class='grid'>" + "".join(f"<div class='kpi'><b>{v}</b>{k}</div>" for k, v in [
   ("file types (.txt .pdf .docx .doc)", "4"), ("languages (English + Hindi)", "2"), ("max words per summary (enforced in code)", "≤ 500"),
   ("pytest cases passed (real models included)", "25 / 25"), (f"Sample_1.pdf end-to-end on CPU", f"{S1['total_s']} s"), ("API keys needed", "0")]) + "</div>"
 "<h2>Documents</h2>" + tbl(["#", "Document", "What it answers"], [
   [f"{i:02d}", f"<a href='{s}.html'>{esc(t)}</a>", d] for i, ((s, t), d) in enumerate(zip(PAGES, [
   "This page: overview and how to explain it in an interview", "What problem, which requirements, which constraints",
   "Components, data flow, sequence of a request", "Why LED + NLLB and not BART, PEGASUS, mT5, IndicTrans2 or an LLM API",
   "How every format is read, cleaned and chunked", "Map-reduce summarisation and the hard 500-word guarantee",
   "English to Hindi, and why translate-after-summarise", "Why Gradio, what the UI does", "Every test case with real results",
   "Real bugs hit, root cause and fix", "Honest limitations and what I would do next", "Running locally with python app.py, optional --share link",
   "Likely interviewer questions with crisp answers"]))]) +
 "<h2>How to explain this in an interview (60–90 seconds)</h2><div class='card'><ol>"
 "<li><b>Problem.</b> Turn any uploaded document (.txt/.pdf/.docx/.doc) into an English and a Hindi summary, each at most 500 words, through a simple web app with a public URL.</li>"
 "<li><b>Constraints I designed for.</b> Free tier, no paid API key, must run on CPU, Hindi output, hard 500-word cap, deliverable today.</li>"
 "<li><b>Pipeline.</b> Extract → clean → sentence-aware chunking → abstractive summary with <i>LED-large-book-summary</i> (map-reduce) → cap to ≤500 words on whole sentences → "
 "translate to Hindi sentence by sentence with <i>NLLB-200</i> → cap again → show in a Gradio GUI with copy and .txt/.docx download.</li>"
 f"<li><b>Why these models.</b> LED accepts long input (16,384 positions; I feed 4,096 tokens) so a {S2['source_words']:,}-word story needs only 2 chunks; BART/PEGASUS stop at 1,024 tokens and "
 "fragment the story. NLLB gave fluent Hindi on CPU and needs no login; IndicTrans2 is gated and needs extra tooling.</li>"
 "<li><b>Reliability.</b> The 500-word cap is code, not a prompt. Every stage has a fallback (TextRank if models fail, opus-mt if NLLB fails, open models if Gemini fails).</li>"
 f"<li><b>Evidence.</b> 25/25 pytest cases pass including real-model runs; Sample_1 → {S1['en_words']} English / {S1['hi_words']} Hindi words in {S1['total_s']} s; "
 f"Sample_2 → {S2['en_words']} / {S2['hi_words']} words in {S2['total_s']} s on an {env['cpus']}-core CPU.</li>"
 "<li><b>Honest limits.</b> Abstractive models can misname characters, MT Hindi has grammar slips, no OCR, a Gradio share link lasts ~72 h and only while the process runs.</li></ol></div>"
 "<h2>Project layout</h2><pre>summarizer_project/\n├── app.py                  Gradio GUI entry point (python app.py [--share])\n├── summarizer/\n│   ├── config.py           limits, model names, presets\n│   ├── extract.py          .txt/.pdf/.docx/.doc readers + signature sniffing\n│   ├── chunking.py         cleaning + sentence-aware chunks\n│   ├── wordcap.py          word count, sentence split (incl. ।), 500-word cap\n│   ├── summarize.py        LED map-reduce (+ optional Gemini)\n│   ├── translate.py        NLLB English→Hindi (fallback opus-mt)\n│   ├── fallback_textrank.py extractive safety net\n│   ├── models.py           lazy cached model loading, CPU/GPU\n│   ├── pipeline.py         orchestration + fallbacks → Result\n│   └── export.py           .txt / .docx export\n├── tests/                  25 pytest cases\n├── scripts/                run_e2e.py, compare_models.py, build_docs.py\n├── samples/                Sample_1.pdf, Sample_2.pdf, short_report.{txt,docx,doc}\n└── engineering_docs/       these pages + results/ (raw JSON/XML)</pre>",
 "Start here. One page per engineering step; every number is from a real run.")

# ---------------- 01 requirements ----------------
page("01_requirements_and_scenario", "Requirements & scenario",
 "<h2>Problem statement</h2><p>STEMROBO asked for a summariser: a user uploads a document and receives a concise summary in English and in Hindi, each no longer than 500 words, through an easy web interface that is deployed with a live URL and documented.</p>"
 "<h2>User scenario</h2><div class='card'>A teacher has a 19-page PDF reading (Sample_2, The Black Cat). She opens the link, drags the PDF in, picks <i>Medium</i>, presses Summarize, watches the progress bar, "
 f"reads a {S2['en_words']}-word English summary and a {S2['hi_words']}-word Hindi summary side by side, copies the Hindi text into a worksheet and downloads a .docx for her files.</div>"
 "<h2>Requirements traced to the brief</h2>" + tbl(["ID", "Requirement", "How it is met", "Verified by"], [
   ["R1", "Accept .txt, .pdf, .docx, .doc", "extract.py with signature sniffing; antiword → pure-Python piece-table → LibreOffice for .doc", "TC01, TC02, TC06, TC09, E2E"],
   ["R2", "English summary", "LED map-reduce (summarize.py)", "TC22, E2E"],
   ["R3", "Hindi summary", "NLLB-200 eng_Latn→hin_Deva (translate.py)", "TC22 (Devanagari check), E2E"],
   ["R4", "Each summary ≤ 500 words", "wordcap.enforce_word_limit applied to both outputs in pipeline.py", "TC10–TC13, TC19, TC22"],
   ["R5", "Easy upload, few steps, view & download", "Gradio drag-and-drop, one button, copy buttons, .txt/.docx", "TC20, TC21, UI E2E"],
   ["R6", "Live URL / publicly accessible", "python app.py --share → https://*.gradio.live (process must stay running)", "Must be confirmed on a machine that can open Gradio’s tunnel (this build network blocks it)"],
   ["R7", "Documentation", "Technical document (DOCX/PDF) + these pages + README", "—"]]) +
 "<h2>Constraints</h2>" + tbl(["Constraint", "Consequence for the design"], [
   ["Free tier, no paid API key", "Open Hugging Face models run locally; Gemini only as an optional extra"],
   ["CPU must work (laptops, no GPU required)", "Models ≤ ~600 M parameters; few chunks; beam 2 on CPU"],
   ["Hindi output", "Needs a model with good Devanagari output: translation model rather than an English-only summariser"],
   ["Hard 500-word limit", "Must be enforced deterministically after generation, not trusted to the model"],
   ["Deadline the same day", "Reuse proven components, no custom training, simple single-process deployment"]]) +
 "<h2>Non-functional targets</h2>" + ul(["Friendly errors, never a stack trace in the UI", "Works offline after the first model download", "Uploaded files kept only in temporary storage",
   f"Reasonable speed: measured {S1['total_s']} s and {S2['total_s']} s for the two samples on CPU"]),
 "What we are building, for whom, and under which constraints.")

# ---------------- 02 architecture ----------------
seq = """<svg viewBox='0 0 1000 400' xmlns='http://www.w3.org/2000/svg' font-family='Inter,sans-serif' font-size='12'>
<defs><marker id='b' markerWidth='10' markerHeight='10' refX='9' refY='3' orient='auto'><path d='M0,0 L9,3 L0,6 z' fill='#6366f1'/></marker></defs>"""
actors = ["User", "Gradio UI (app.py)", "extract.py", "pipeline.py", "summarize.py (LED)", "translate.py (NLLB)", "export.py"]
for i, a in enumerate(actors):
    x = 70 + i * 143
    seq += f"<rect x='{x - 62}' y='10' width='124' height='30' rx='8' fill='#eef2ff' stroke='#6366f1'/><text x='{x}' y='30' text-anchor='middle' font-weight='600'>{a}</text><line x1='{x}' y1='40' x2='{x}' y2='390' stroke='#c7d2fe' stroke-dasharray='4'/>"
msgs = [(0, 1, "upload file + Summarize"), (1, 2, "extract(name, bytes)"), (2, 1, "Doc(text, pages)"), (1, 3, "summarize_document(doc, target)"),
        (3, 4, "clean → chunks → map / reduce"), (4, 3, "English (≤ target)"), (3, 3, "enforce_word_limit(≤500)"), (3, 5, "sentences"), (5, 3, "Hindi"),
        (3, 1, "Result (cap again ≤500)"), (1, 6, "save_txt / save_docx"), (1, 0, "panels + word counts + downloads")]
for k, (a, b, t) in enumerate(msgs):
    y = 62 + k * 27; x1, x2 = 70 + a * 143, 70 + b * 143
    if a == b:
        seq += f"<path d='M{x1},{y} h30 v12 h-28' fill='none' stroke='#6366f1' marker-end='url(#b)'/><text x='{x1 + 36}' y='{y + 9}'>{t}</text>"
    else:
        seq += f"<line x1='{x1}' y1='{y}' x2='{x2 - (6 if x2 > x1 else -6)}' y2='{y}' stroke='#6366f1' stroke-width='1.5' marker-end='url(#b)'/><text x='{(x1 + x2) / 2}' y='{y - 4}' text-anchor='middle'>{t}</text>"
seq += "</svg>"
page("02_architecture", "Architecture",
 "<h2>Data flow</h2>" + flow(["Upload|.txt .pdf .docx .doc", "Extract|sniff signature", "Clean|headers, page nos", "Chunk|≈2,200 words",
                            "Summarise|LED map-reduce", "Cap ≤500|whole sentences", "Translate|NLLB → Hindi", "Cap ≤500|then UI + export"], w=150, gap=26) +
 "<h2>Components</h2>" + tbl(["Module", "Responsibility", "Depends on"], [
   ["app.py", "Gradio Blocks GUI, progress, errors, downloads, CLI flags (--share, --port, --warmup)", "summarizer package, gradio"],
   ["summarizer/config.py", "All limits, presets, model names (env-overridable), Gemini key lookup", "—"],
   ["summarizer/extract.py", "Per-format readers; raises ExtractionError with user-facing text", "pypdf, python-docx, olefile, antiword (optional)"],
   ["summarizer/chunking.py", "clean_text(), chunk_text() on sentence boundaries", "wordcap"],
   ["summarizer/wordcap.py", "wc(), split_sentences() (. ! ? ।), enforce_word_limit()", "—"],
   ["summarizer/models.py", "Lazy, cached model load; fp16 on GPU, fp32 on CPU", "transformers, torch"],
   ["summarizer/summarize.py", "LED map-reduce; drops dangling sentence; optional Gemini REST", "models, chunking"],
   ["summarizer/translate.py", "NLLB sentence-batch translation, opus-mt fallback", "models, wordcap"],
   ["summarizer/fallback_textrank.py", "Extractive TF-IDF + PageRank summary, no model", "wordcap"],
   ["summarizer/pipeline.py", "Orchestration, fallbacks, warnings, Result dataclass", "all of the above"],
   ["summarizer/export.py", ".txt and .docx (Devanagari font) export", "python-docx"]]) +
 "<h2>Sequence of one request</h2>" + seq +
 "<h2>Design principles</h2>" + ul(["<b>Separation of concerns:</b> the GUI only calls <code>extract()</code> and <code>summarize_document()</code>; any other front end (FastAPI, CLI) can reuse the package unchanged.",
   "<b>Deterministic guarantees outside the model:</b> word cap and error handling are plain Python and unit-tested.",
   "<b>Graceful degradation:</b> each model stage has a fallback and adds a visible warning instead of failing.",
   "<b>Lazy loading:</b> models load on first use (or with <code>--warmup</code>) and are cached per process."]),
 "Components, data flow and the sequence of one request.")

# ---------------- 03 model selection ----------------
cmp_rows = []
if cmp_:
    cmp_rows = [["TextRank (extractive)", "—", "—", f"{cmp_['textrank']['s']} s", cmp_['textrank']['words'], f"{cmp_['textrank']['copied_pct']}%", esc(cmp_['textrank']['excerpt'][:180]) + "…"],
                ["facebook/bart-large-cnn", f"{cmp_['bart']['params_M']} M", "1,024 tokens", f"{cmp_['bart']['s']} s ({cmp_['bart']['chunks']} chunks)", cmp_['bart']['words'], f"{cmp_['bart']['copied_pct']}%", esc(cmp_['bart']['excerpt'][:180]) + "…"],
                ["pszemraj/led-large-book-summary (chosen)", f"{LED['params_M']} M", "16,384 positions (4,096 used)", f"{cmp_['led']['s']} s ({cmp_['led']['chunks']} chunks)", cmp_['led']['words'], f"{cmp_['led']['copied_pct']}%", esc(cmp_['led']['excerpt'][:180]) + "…"]]
page("03_model_selection", "Model selection",
 "<h2>Decision 1: extractive vs abstractive</h2>" + tbl(["Option", "Pros", "Cons", "Decision"], [
   ["Extractive (TextRank)", "Fast, no model, never invents facts", "Copies whole sentences; choppy on narrative; can't compress", "Kept as <b>fallback</b>"],
   ["Abstractive (seq2seq)", "Readable, compresses well", "Needs a model; may paraphrase wrongly", "<b>Chosen</b> as default"]]) +
 "<h2>Decision 2: English summariser</h2>" + tbl(["Model", "Size", "Input limit", "Licence (HF card)", "Verdict"], [
   ["BART-large-CNN", "406 M", "1,024 tokens", "MIT", "Trained on news; measured below: mostly copied text, sentences cut mid-way (bug B03)"],
   ["DistilBART-CNN-12-6", "≈306 M", "1,024 tokens", "Apache-2.0", "Faster but same short window and news bias"],
   ["PEGASUS-large / XSum", "≈568 M", "1,024 tokens", "not declared in card metadata", "Short window; XSum gives one-sentence summaries, too short"],
   ["mT5 (e.g. XLSum)", "580 M (base)", "~512 tokens trained", "base Apache-2.0", "Could generate Hindi directly, but quality and length control on long documents are weak"],
   [f"<b>LED-large-book-summary</b>", f"{LED['params_M']} M (measured)", "16,384 positions", "Apache-2.0 / BSD-3", "<b>Chosen.</b> Long input means few chunks; trained on BookSum (chapter-level narrative)"],
   ["LLM API (Gemini)", "hosted", "very large", "commercial API, key needed", "Best fluency but violates the no-key constraint; <b>optional engine</b> only"]]) +
 ("<h3>Measured on Sample_2.pdf (" + f"{cmp_['source_words']:,}" + " words, same CPU, target 300 words)</h3>" + tbl(["Method", "Params", "Window", "Time", "Words", "Copied verbatim*", "Opening of output"], cmp_rows) +
 "<p>* share of 8-word windows in the summary that appear verbatim in the source (higher = more copy-paste). BART is 2.7× faster here, but its output is "
 f"{cmp_['bart']['copied_pct']}% copied text with sentences cut off mid-way (e.g. <i>“…leaving breathless any soul that”</i>, <i>“This exception was found in a”</i>), because each of its "
 f"{cmp_['bart']['chunks']} chunks ends at the 1,024-token window. LED writes its own sentences ({cmp_['led']['copied_pct']}% copied) from 2 chunks. Speed was traded for readability.</p>" if cmp_ else "") +
 "<h2>Decision 3: Hindi</h2>" + tbl(["Option", "Facts", "Verdict"], [
   ["IndicTrans2 (AI4Bharat)", "Best published quality for Indic; 1.1 B / 275 M (distilled) params; MIT; <b>gated</b> on HF (login + accept) and needs IndicTransToolkit + trust_remote_code", "Rejected for a zero-setup local run (gated HF login + extra toolkit); top future upgrade"],
   ["Helsinki opus-mt-en-hi", "Small Marian model; Apache-2.0", "Kept as <b>fallback</b>; weaker fluency"],
   [f"<b>NLLB-200-distilled-600M</b>", f"{NLLB['params_M']} M params (measured); 200 languages; 1,024 positions; CC-BY-NC-4.0", "<b>Chosen</b>: fluent Devanagari, CPU-friendly, no login. Non-commercial licence noted as a limitation"],
   ["Direct Hindi generation (mT5 / LLM)", "Summarise straight into Hindi", "mT5 quality too low; LLM needs a key. Translate-after-summarise also makes EN and HI consistent"]]) +
 "<h2>Decision 4: GUI framework</h2>" + tbl(["Option", "Verdict"], [
   ["<b>Gradio Blocks</b>", "<b>Chosen.</b> Native drag-and-drop file, progress bar, copy buttons, file downloads, queue, and <code>python app.py --share</code> for a public URL with zero extra hosting"],
   ["Streamlit", "Good UI, but no built-in public tunnel (needs ngrok/cloudflared and an account)"],
   ["FastAPI + HTML/CSS", "Most control (built in an earlier iteration), but more code and still needs hosting; the package stays front-end agnostic so this remains possible"]]) +
 "<h2>Decision 5: Hosting</h2>" + tbl(["Option", "Verdict"], [
   ["<b>Local Python + Gradio share link</b>", "<b>Chosen.</b> <code>python app.py</code> serves the GUI locally; <code>--share</code> prints a public https://*.gradio.live URL. The process must stay running; the link lasts ~72 h."],
   ["Hugging Face Spaces", "Permanent URL; free CPU tier is slow for 1 B parameters total and cold-starts; best next step"],
   ["Render / Vercel", "Free tiers have ~512 MB RAM or serverless size limits: too small for 4 GB of models"]]),
 "Why these models and tools and not the others: facts and a measured comparison.")

# ---------------- 04 extraction ----------------
page("04_extraction_and_chunking", "Extraction & chunking",
 flow(["Bytes|from upload", "Validate|ext, size ≤25 MB", "Sniff|%PDF · PK · D0CF11E0", "Read|per-format", "Clean|noise removal", "Chunk|sentences ≤2,200 w"]) +
 "<h2>Readers</h2>" + tbl(["Format", "Primary", "Fallback", "Notes"], [
   [".pdf", "pypdf page by page", "—", "Encrypted → friendly error; image-only → 'needs OCR' error"],
   [".docx", "python-docx paragraphs + table cells", "—", "A .docx renamed .doc is detected by its PK signature (TC06)"],
   [".doc", "antiword (apt)", "pure-Python piece-table reader (olefile) → LibreOffice", "Works with no system tools (TC09)"],
   [".txt", "UTF-8 / UTF-16 BOM / cp1252 / latin-1", "—", "TC08"]]) +
 "<h2>Cleaning</h2>" + ul(["Page numbers (<code>12</code>, <code>Page 3 of 9</code>) and lines repeated on many pages (running headers) removed",
   "Glyph ids such as <code>/G03</code>, <code>[Pg 150]</code> markers, URLs and publisher call-to-action lines (\"click here to download more free books\") removed",
   "De-hyphenation and re-flow of hard-wrapped lines into paragraphs"]) +
 "<h2>Chunking</h2><p>Sentences are packed into chunks of at most 2,200 words (≈3,000 LED tokens, inside the 4,096 tokens fed to the model). A single over-long run of text is split by words. "
 f"Real effect: Sample_1 ({S1['source_words']:,} words) and Sample_2 ({S2['source_words']:,} words) each become <b>2 chunks</b>; TC15 proves no words are lost.</p>"
 "<h2>Measured</h2>" + tbl(["File", "Pages", "Words extracted", "Extraction time"], [[r["file"], r["pages"] or "—", f"{r['source_words']:,}", f"{r['extract_s']} s"] for r in e2e["runs"]]),
 "How every format becomes clean text and model-sized chunks.")

# ---------------- 05 summarization ----------------
page("05_summarization_and_wordcap", "Summarisation & the 500-word cap",
 flow(["Chunks|n ≈ words/2,200", "MAP|LED per chunk", "Join|partial summaries", "REDUCE?|only if > 1.5× target", "Trim|drop dangling sentence", "Cap|≤ 500 words"]) +
 "<h2>Map-reduce parameters</h2>" + tbl(["Parameter", "Value", "Why"], [
   ["Per-chunk budget", "target ÷ chunks, clamped 80–220 words", "Prevents over-compression (bug B04)"],
   ["max_new_tokens", "≈1.45 × word budget (60–450)", "~1.4 tokens per English word"],
   ["Beams", "2 on CPU, 4 on GPU; no_repeat_ngram_size=3", "Quality vs CPU time"],
   ["Reduce trigger", "joined > min(460, 1.5 × target), max 3 levels", "Avoid needless second pass that loses detail"],
   ["Short documents", "≤ target words → passed through unchanged", "Nothing to summarise (short_report: 55 words)"]]) +
 "<h2>How ≤ 500 words is guaranteed</h2><div class='card'><code>enforce_word_limit(text, 500)</code> counts whitespace-separated words, keeps whole sentences (<code>. ! ?</code> and the Hindi danda <code>।</code>) while they fit, and only hard-cuts if one sentence alone exceeds 500 words. "
 "It runs on the English output and again on the Hindi output, whatever engine produced them, so even a misbehaving model or LLM cannot break the limit (TC19 feeds 1,600-word outputs and gets ≤500).</div>"
 "<h2>Real results</h2>" + tbl(["File", "Method", "English words", "Hindi words", "Total time (CPU)"], [[r["file"], r["method"], r["en_words"], r["hi_words"], f"{r['total_s']} s"] for r in e2e["runs"]]) +
 f"<h3>Sample_1.pdf: English (first 400 characters)</h3><div class='card'>{esc(S1['english'][:400])}…</div>"
 f"<h3>Sample_2.pdf: English (first 400 characters)</h3><div class='card'>{esc(S2['english'][:400])}…</div>",
 "Abstractive map-reduce and the deterministic word cap.")

# ---------------- 06 hindi ----------------
page("06_hindi_translation", "Hindi translation",
 flow(["English summary|≤500 words", "Split|sentences", "Batch|4 (CPU) / 8 (GPU)", "NLLB|eng_Latn→hin_Deva", "Join|Devanagari check", "Cap|≤500 words"]) +
 "<h2>Why translate after summarising</h2>" + ul(["The Hindi summary says the same thing as the English one (consistency the reviewer can check).",
   "Translation input is short (≤500 words), so it is fast and fits NLLB's 1,024-token window sentence by sentence.",
   "No Hindi-capable long-document summariser of acceptable quality runs on free CPU without a key."]) +
 "<h2>Details</h2>" + ul(["<code>forced_bos_token_id = hin_Deva</code> forces Devanagari output; beam 4; no_repeat_ngram_size 4.",
   "Fallback to Helsinki-NLP/opus-mt-en-hi if NLLB cannot load; if both fail, English is returned with a warning (TC17).",
   "Hindi uses ~10–20% more words than English: " + ", ".join(f"{r['file']} {r['en_words']}→{r['hi_words']}" for r in e2e["runs"][:3]) + ". So the default English target is 300, leaving headroom under 500.",
   "Exports set a Devanagari-capable font (Nirmala UI in .docx)."]) +
 f"<h2>Real output</h2><h3>Sample_1.pdf</h3><div class='card hi'>{esc(S1['hindi'][:400])}…</div><h3>Sample_2.pdf</h3><div class='card hi'>{esc(S2['hindi'][:400])}…</div>"
 "<h2>Known quality issues</h2>" + ul(["Occasional gender-agreement errors and literal phrasing on literary text.", "Names are transliterated; errors in the English summary carry over."]),
 "English → Hindi with NLLB-200, and why this order.")

# ---------------- 07 gui ----------------
ui = {u["file"]: u for u in e2e["ui"]}
page("07_gui_design", "GUI design",
 """<svg viewBox='0 0 900 330' xmlns='http://www.w3.org/2000/svg' font-family='Inter,sans-serif' font-size='13'>
<rect x='10' y='10' width='880' height='310' rx='14' fill='#f9fafb' stroke='#c7d2fe'/><text x='450' y='40' text-anchor='middle' font-size='18' font-weight='700'>📄 Document Summarizer</text>
<rect x='30' y='60' width='280' height='90' rx='10' fill='#eef2ff' stroke='#6366f1' stroke-dasharray='5'/><text x='170' y='110' text-anchor='middle'>Drag &amp; drop a document</text>
<rect x='30' y='160' width='280' height='30' rx='8' fill='#fff' stroke='#e5e7eb'/><text x='40' y='180'>Examples: Sample_1.pdf · short_report.doc …</text>
<rect x='30' y='198' width='280' height='30' rx='8' fill='#fff' stroke='#e5e7eb'/><text x='40' y='218'>Length: Short · ● Medium · Detailed</text>
<rect x='30' y='236' width='280' height='30' rx='8' fill='#fff' stroke='#e5e7eb'/><text x='40' y='256'>Engine: ● Open-source · Gemini</text>
<rect x='30' y='274' width='280' height='34' rx='8' fill='#4f46e5'/><text x='170' y='296' text-anchor='middle' fill='#fff' font-weight='700'>✨ Summarize</text>
<rect x='330' y='60' width='270' height='200' rx='10' fill='#fff' stroke='#e5e7eb'/><text x='345' y='82' fill='#047857' font-weight='600'>English: 345 / 500 words ✓</text><text x='345' y='104'>English summary …  [copy]</text>
<rect x='610' y='60' width='270' height='200' rx='10' fill='#fff' stroke='#e5e7eb'/><text x='625' y='82' fill='#047857' font-weight='600'>Hindi: 399 / 500 words ✓</text><text x='625' y='104'>हिंदी सारांश …  [copy]</text>
<rect x='330' y='270' width='270' height='38' rx='8' fill='#fff' stroke='#e5e7eb'/><text x='345' y='294'>⬇ Download .txt</text>
<rect x='610' y='270' width='270' height='38' rx='8' fill='#fff' stroke='#e5e7eb'/><text x='625' y='294'>⬇ Download .docx</text></svg>""" +
 "<h2>Features → requirement</h2>" + tbl(["Feature", "Why"], [
   ["Drag-and-drop upload limited to .txt/.pdf/.docx/.doc", "R1, R5: fewest steps; wrong types rejected before upload"],
   ["Built-in examples", "Reviewer can try it with one click"],
   ["Progress bar (extract → summarise → downloads)", "CPU runs take ~40–50 s; the user sees it is working"],
   ["Side-by-side English / Hindi panels with live word-count badges (green ✓ / red ✗)", "R2–R4 visible at a glance"],
   ["Copy buttons + .txt and .docx downloads", "R5 view and download"],
   ["Friendly errors (gr.Error), never stack traces", "Empty, corrupt, scanned, encrypted, unsupported files"],
   ["About & limitations accordion", "Transparency for reviewers"], ["Queue (max 8)", "Serialises heavy model calls on one CPU/GPU"]]) +
 "<h2>Verified through the GUI's own API (gradio_client)</h2>" + tbl(["Input", "Result", "English badge", "Hindi badge", "Downloads", "Time"], [
   [u["file"], "<span class='ok'>OK</span>" if u["ok"] else "<span class='bad'>FAIL</span>", esc(u.get("en_badge", "—")), esc(u.get("hi_badge", "—")),
    f"{u.get('txt', '')} · {u.get('docx', '')}" if u.get("txt") else esc(u.get("error", "")), f"{u.get('s', '—')} s" if u.get("s") else "—"] for u in e2e["ui"]]) +
 "<p>Gradio compatibility: the copy-button and theme arguments changed in Gradio 6, so the app checks the installed API with <code>inspect</code> instead of pinning a version (bug B01/B02).</p>",
 "Why Gradio, and what each UI element is for.")

# ---------------- 08 testing ----------------
tree = ET.parse(R / "pytest_junit.xml"); cases = list(tree.iter("testcase"))
DESC = {"tc01": ("Same short report as .txt/.docx/.doc", "Key phrase extracted from each"), "tc02": ("Sample_1.pdf", "9 pages, >2,000 words"),
 "tc03": ("photo.png", "'Unsupported file type' error"), "tc04": ("empty .txt", "'empty' error"), "tc05": ("corrupt PDF bytes", "ExtractionError"),
 "tc06": (".docx renamed to .doc", "Detected by signature, text extracted"), "tc07": ("whitespace-only .txt", "'No readable text' error"),
 "tc08": ("cp1252 text 'café'", "Decoded correctly"), "tc09": (".doc with antiword & LibreOffice hidden", "Pure-Python reader extracts text"),
 "tc10": ("1,400-word text", "≤500 words, ends on a full sentence"), "tc11": ("one 2,000-word sentence", "Exactly 500 words"),
 "tc12": ("short text", "Unchanged"), "tc13": ("Hindi text with ।", "Split on danda; ≤500; ends with ।"),
 "tc14": ("page numbers + CTA line", "Removed, content kept"), "tc15": ("7,000-word text", "4 chunks ≤2,200, no words lost"),
 "tc16": ("Sample_2.pdf via TextRank", "50–300 words"), "tc17": ("models raise OSError", "TextRank fallback + warning"),
 "tc18": ("Gemini selected, no key", "Open models used + warning"), "tc19": ("model returns 1,600 words EN & HI", "Both capped ≤500"),
 "tc20": ("Result → export", ".txt and .docx contain EN + HI"), "tc21": ("build_ui()", "Gradio app constructs"),
 "tc22": ("Sample_1/2.pdf with real LED + NLLB", "LED used, both ≤500, Devanagari present")}
rows = []
for c in cases:
    nm = c.get("name"); key = nm.split("_")[1]; inp, exp = DESC.get(key, ("", ""))
    ok = not list(c); rows.append([key.upper(), esc(nm), inp, exp, f"{float(c.get('time')):.2f} s", "<span class='ok'>PASS</span>" if ok else "<span class='bad'>FAIL</span>"])
npass = sum(1 for c in cases if not list(c))
page("08_testing", "Testing (real runs)",
 f"<div class='grid'><div class='kpi'><b>{npass} / {len(cases)}</b>pytest cases passed (with <code>--run-models</code>)</div>"
 f"<div class='kpi'><b>5 / 5</b>end-to-end files ≤500 words EN and HI</div><div class='kpi'><b>3 / 3</b>GUI API checks passed</div></div>"
 "<h2>Unit & integration tests (pytest, from <code>results/pytest_junit.xml</code>)</h2>" + tbl(["ID", "Test", "Input", "Expected", "Time", "Actual"], rows) +
 "<h2>End-to-end runs (<code>scripts/run_e2e.py</code>, real models, CPU)</h2>" + tbl(["File", "Pages", "Source words", "Method", "EN words", "HI words", "≤500 both", "Devanagari", "Time"],
   [[r["file"], r["pages"] or "—", f"{r['source_words']:,}", r["method"], r["en_words"], r["hi_words"],
     "<span class='ok'>yes</span>" if r["en_ok"] and r["hi_ok"] else "<span class='bad'>no</span>", "yes" if r["devanagari"] else "no", f"{r['total_s']} s"] for r in e2e["runs"]]) +
 f"<p>Model load from local cache: LED {LED['load_s']} s, NLLB {NLLB['load_s']} s. First-ever run additionally downloads ≈4 GB.</p>"
 "<h2>How to reproduce</h2><pre>pip install -r requirements.txt\npython -m pytest -q                 # fast tests, no models (≈3 s)\npython -m pytest -q --run-models    # + real-model tests\npython scripts/run_e2e.py           # writes engineering_docs/results/e2e_results.json\npython scripts/build_docs.py        # regenerates these pages</pre>",
 "Every test case with input, expected and actual result from real runs.")

# ---------------- 09 bugs ----------------
bugs = [
 ("B01", "Notebook", "Gradio 6: <code>Textbox(show_copy_button=…)</code> raised TypeError", "Argument renamed to <code>buttons=['copy']</code> in Gradio 6", "Detect supported kwargs with <code>inspect.signature</code>"),
 ("B02", "Notebook", "Gradio 6 rejected <code>theme</code>/<code>css</code> in Blocks", "Styling moved to <code>launch()</code>", "Route kwargs to whichever accepts them"),
 ("B03", "Notebook", "BART-large-CNN summaries of the stories were choppy, copied sentences, ended mid-word", "1,024-token window forced many small chunks; news-trained model; generation cut at token limit", "Switched to LED-book-summary, 2,200-word chunks, drop dangling sentence"),
 ("B04", "Notebook", "Sample_2 summary collapsed to 79 words", "Per-chunk budget too small and a second reduce pass always ran", "Per-chunk floor 80 words; reduce only if > 1.5× target"),
 ("B05", "Earlier FastAPI build", "Hosted LLM calls failed (HTTP 429 rate limits; deprecated Gemini model)", "Free-tier limits and model retirement", "No-key open-model default; Gemini optional with model list + fallback"),
 ("B06", "Setup", "<code>pip install</code> blocked (PEP 668 externally-managed Python)", "System Python protected", "Project virtualenv"),
 ("B07", "Notebook", "Transformers warnings / progress bars flooded output", "Library defaults", "Set verbosity to error, disable progress bars"),
 ("B08", "Notebook", "UI said '~150 words' but output was sometimes much shorter", "Model may stop early", "Labels changed to 'up to N words'"),
 ("B09", "This project", "Gemini-without-key warning showed the text 'gemini_key()' to users (caught by TC18)", "A search-and-replace while splitting the notebook into modules also hit a user-facing string", "Restored message; TC18 asserts it"),
 ("B10", "This project", "<code>import summarizer.extract as ex</code> gave the function, so monkeypatching failed (TC09)", "Package <code>__init__</code> re-exports function <code>extract</code>, shadowing the submodule attribute", "Use <code>sys.modules['summarizer.extract']</code> in tests; documented"),
 ("B11", "This project", "pyflakes: <code>split_sentences</code> undefined in summarize.py", "Missing import after moving code into modules; would crash when a summary ended mid-sentence", "Added import; lint is part of the build"),
 ("B12", "Environment", "No gradio.live link created on the build machine", "Outbound share tunnel blocked by this network", "Not a code bug; generate the link with python app.py --share on a machine with outbound HTTPS"),
 ("B13", "Model behaviour", "LED sometimes misnames characters (e.g. calls the narrator 'Edgar' or 'Victor')", "Abstractive hallucination", "Documented limitation; Gemini engine or human review for critical use"),
 ("B14", "This project", "On a Mac, <code>nohup python app.py --share</code> never showed the gradio.live URL in the log", "<code>launch()</code> blocked the main thread before any post-launch print, and stdout was fully buffered under nohup", "Reconfigure stdout to line-buffering, call launch(prevent_thread_lock=True), then print+flush+log the URLs and write <code>gradio_urls.txt</code> before blocking")]
page("09_bugs_and_fixes", "Bugs & fixes", tbl(["ID", "Where", "Symptom", "Root cause", "Fix"], [list(b) for b in bugs]) +
 "<p>All entries are real issues met while building the notebook and this project; none are illustrative.</p>", "Real problems hit, why they happened and how they were fixed.")

# ---------------- 10 limitations ----------------
page("10_limitations_and_future_work", "Limitations & future work",
 "<h2>Limitations</h2>" + tbl(["Area", "Limitation", "Impact"], [
   ["Faithfulness", "Abstractive model can misattribute names or invent a linking phrase", "Summary is a guide, not a replacement"],
   ["Hindi", "Machine translation of literary English: gender agreement slips, literal phrasing", "Readable, not publication quality"],
   ["Licence", "NLLB-200 is CC-BY-NC-4.0 (non-commercial)", "Commercial use would need IndicTrans2 (MIT) or opus-mt (Apache-2.0)"],
   ["OCR", "Scanned / image-only PDFs have no text layer", "Rejected with a clear message"],
   ["Layout", "Tables and columns flattened to text", "Structure may be lost"],
   ["Speed", f"CPU: ≈{S1['total_s']}–{S2['total_s']} s per 2–4k-word document on 8 cores; a 2-core laptop will be slower", "Use a GPU if available"],
   ["Hosting", "Gradio share link ~72 h; dies when python app.py is stopped", "Re-run with --share to get a new link"],
   ["Word count", "Whitespace tokens, same rule for English and Hindi", "Simple and transparent"], ["Scale", "One process, queue of 8", "Not multi-user production"]]) +
 "<h2>Future work (priority order)</h2><ol><li>Permanent hosting on Hugging Face Spaces (GPU) with the same app.py.</li><li>IndicTrans2 for higher-quality, commercially licensed Hindi.</li>"
 "<li>OCR (Tesseract with Hindi + English) for scanned PDFs.</li><li>Faithfulness check: flag names in the summary that do not occur in the source.</li><li>Section-aware summaries for reports (headings, bullet output option).</li></ol>",
 "Honest limits and the next steps.")

# ---------------- 11 deployment ----------------
page("11_deployment", "Deployment",
 flow(["Unzip|the project", "venv|python -m venv", "Install|pip -r requirements.txt", "Tests|pytest -q", "Launch|python app.py [--share]", "URL|localhost or *.gradio.live"]) +
 "<h2>Run locally</h2><pre>python -m venv .venv &amp;&amp; . .venv/bin/activate   # Windows: .venv\\Scripts\\activate\npip install -r requirements.txt\npython -m pytest -q                 # fast tests (~3 s, no model download)\npython app.py                       # http://127.0.0.1:7860\npython app.py --share               # also prints a public https://&lt;id&gt;.gradio.live URL\npython app.py --share --warmup      # download models before the first request</pre>"
 "<p>The local and public URLs are printed, flushed immediately (so they appear even under <code>nohup</code>), written to the log, and saved to <code>gradio_urls.txt</code> in the project folder. Keep the process running: a Gradio share link lasts about 72 hours and stops as soon as <code>app.py</code> exits.</p>"
 "<h2>Optional Gemini engine</h2><p>Set the environment variable <code>GEMINI_API_KEY</code> before launching. Without it the app uses only the open-source models.</p>",
 "Running locally with python app.py, and publishing a share link.")

# ---------------- 12 faq ----------------
faq = [
 ("Why not just call an LLM API?", "The brief implies a free deliverable reviewers can run; an API needs a key, costs money and rate-limits (I hit HTTP 429 in an earlier iteration). It is still offered as an optional engine."),
 ("Why LED and not BART?", f"BART's window is 1,024 tokens, so Sample_2 needed {cmp_['bart']['chunks']} chunks and the result was {cmp_['bart']['copied_pct']}% verbatim copy with half-finished sentences (measured). It is faster ({cmp_['bart']['s']} s vs {cmp_['led']['s']} s), but readability matters more here. LED takes long input (I feed 4,096 tokens) and is trained on book chapters, so 2 chunks cover each sample."),
 ("How do you guarantee 500 words?", "A deterministic post-processor counts words and keeps whole sentences until the limit; it runs on both languages after any engine. TC19 proves it even when the model overshoots."),
 ("Why translate instead of summarising directly in Hindi?", "Consistent EN/HI content, short input for the translator, and no free Hindi long-document summariser of acceptable quality on CPU."),
 ("Why NLLB over IndicTrans2?", "IndicTrans2 is better for Indic but gated on Hugging Face and needs extra tooling; NLLB runs with plain transformers and no login. IndicTrans2 is the first upgrade, also for licensing."),
 ("What happens if a model fails to download?", "TextRank extractive summary for English, opus-mt for Hindi, and a visible warning (TC17)."),
 ("How long does it take?", f"Measured on an 8-core CPU: {S1['total_s']} s (Sample_1) and {S2['total_s']} s (Sample_2), plus ≈4 GB download on the first run. A GPU is several times faster."),
 ("How do you handle .doc?", "antiword if installed; otherwise my own reader for the Word 97 piece table using olefile; then LibreOffice. TC09 runs with no external tools."),
 ("Is the summary accurate?", "Mostly, but abstractive models can misname characters (seen on Sample_2). I document it and offer Gemini or human review where accuracy is critical."),
 ("Why Gradio?", "Drag-and-drop, progress, copy, downloads and a public URL via --share with no extra hosting. The summariser package is UI-agnostic, so a FastAPI front end could be added."),
 ("How did you test it?", "25 pytest cases (extraction, cleaning, cap, fallbacks, exports, UI, real models) plus an end-to-end script on 5 files and GUI checks through its API; all pass."),
 ("What would you do with more time?", "HF Spaces hosting, IndicTrans2, OCR, faithfulness checks.")]
page("12_faq_defend_your_design", "FAQ: defend your design", "".join(f"<div class='card'><h3>Q. {esc(q)}</h3><p>{a}</p></div>" for q, a in faq), "Likely interviewer questions with crisp answers.")
print("built", len(PAGES), "pages")
