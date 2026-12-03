"""Gradio GUI entry point.

    python app.py                 # local: http://127.0.0.1:7860
    python app.py --share         # also prints a public https://<id>.gradio.live URL
"""
from __future__ import annotations
import argparse, inspect, logging, sys
from pathlib import Path

import gradio as gr

from summarizer import extract, ExtractionError, summarize_document, save_txt, save_docx
from summarizer.config import MAX_WORDS, LENGTHS, DEFAULT_LENGTH, ENGINES, SUPPORTED, MAX_UPLOAD_MB, SUMMARY_MODEL, TRANSLATION_MODEL

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
SAMPLES = sorted(str(p) for p in (Path(__file__).parent / "samples").glob("*") if p.suffix.lower() in SUPPORTED)

# Gradio's API changed between major versions; adapt instead of pinning one version.
_COPY = {"buttons": ["copy"]} if "buttons" in inspect.signature(gr.Textbox.__init__).parameters else {"show_copy_button": True}

CSS = """
.gradio-container {max-width: 1180px !important; margin: auto;}
#hero {text-align:center; padding: 10px 0 0;} #hero h1 {margin-bottom: 2px; font-size: 2rem;}
#hero p {color: #4b5563;}
.badge-ok {color:#047857; font-weight:600;} .badge-bad {color:#b91c1c; font-weight:600;}
.hindi textarea {font-family:'Noto Sans Devanagari','Nirmala UI',Mangal,sans-serif !important; font-size:17px !important; line-height:1.75 !important;}
footer {display:none !important;}
"""

ABOUT = f"""
**How it works.** Text is extracted (pypdf, python-docx, antiword / a pure-Python reader for legacy .doc), cleaned
(page numbers, running headers, publisher boilerplate removed), split into ~2,200-word chunks on sentence boundaries and
summarised abstractively with **{SUMMARY_MODEL}** (map-reduce). The English summary is translated sentence-by-sentence to
Hindi with **{TRANSLATION_MODEL}**. A hard word cap trims both outputs to whole sentences so each is **≤ {MAX_WORDS} words**.
If a model cannot load, an extractive TextRank summary is returned instead. Gemini is optional (key in `GEMINI_API_KEY`).

**Limitations.** Abstractive models can misattribute names or paraphrase loosely; Hindi is machine-translated and may have
grammar slips; scanned PDFs need OCR (not included); files up to {MAX_UPLOAD_MB} MB; first run downloads ~4 GB of models;
CPU is slow (≈1 min per 2–4k-word document on 8 cores), GPU is much faster. A Gradio share link lasts ~72 h and only while
the host process runs. Uploaded files are processed in temporary storage only.
"""


def _badge(n, label):
    if n is None:                                          # empty state: no verdict yet
        return f"<span style='color:#6b7280'>{label}: — / {MAX_WORDS} words</span>"
    ok = n <= MAX_WORDS
    cls = "badge-ok" if ok else "badge-bad"
    return f"<span class='{cls}'>{label}: {n} / {MAX_WORDS} words {'✓' if ok else '✗'}</span>"


def summarize_ui(file, length, engine, progress=gr.Progress()):
    if file is None:
        raise gr.Error("Please upload a .txt, .pdf, .docx or .doc file first.")
    path = Path(file if isinstance(file, str) else file.name)
    try:
        progress(0.05, desc="Extracting text…")
        doc = extract(path.name, path.read_bytes())
        progress(0.25, desc="Summarising and translating (first run downloads the models)…")
        r = summarize_document(doc, LENGTHS[length], engine)
    except ExtractionError as e:
        raise gr.Error(str(e))
    except Exception as e:                                   # never show a stack trace to the user
        logging.exception("summarisation failed")
        raise gr.Error(f"Something went wrong while summarising ({type(e).__name__}). Please try again.")
    progress(0.95, desc="Preparing downloads…")
    info = (f"**{r.filename}** · {r.file_type.upper()}" + (f" · {r.pages} pages" if r.pages else "") +
            f" · {r.source_words:,} source words · {r.method} · {r.elapsed_s}s")
    if r.warnings:
        info += "\n\n" + "\n".join(f"⚠️ {w}" for w in r.warnings)
    return (r.english, _badge(r.english_words, "English"), r.hindi or "Hindi summary unavailable.",
            _badge(r.hindi_words, "Hindi"), info, save_txt(r), save_docx(r))


def build_ui() -> gr.Blocks:
    style = dict(theme=gr.themes.Soft(primary_hue="indigo", secondary_hue="violet"), css=CSS)
    blocks_kw = {k: v for k, v in style.items() if k in inspect.signature(gr.Blocks.__init__).parameters}
    with gr.Blocks(title="Summarizer · English & Hindi", **blocks_kw) as demo:
        demo._launch_kw = {k: v for k, v in style.items() if k not in blocks_kw}
        gr.HTML("<div id='hero'><h1>📄 Document Summarizer</h1><p>Drop a <b>PDF, DOCX, DOC or TXT</b> file → "
                "a concise summary in <b>English</b> and <b>हिंदी</b>, each guaranteed ≤ 500 words.</p></div>")
        with gr.Row(equal_height=False):
            with gr.Column(scale=4, min_width=300):
                f = gr.File(label="Drag & drop a document (or click to browse)", file_types=list(SUPPORTED), type="filepath")
                if SAMPLES:
                    gr.Examples(SAMPLES, inputs=f, label="…or try a sample")
                length = gr.Radio(list(LENGTHS), value=DEFAULT_LENGTH, label="Summary length (English target)")
                engine = gr.Radio(ENGINES, value=ENGINES[0], label="Engine")
                btn = gr.Button("✨ Summarize", variant="primary", size="lg")
                info = gr.Markdown()
            with gr.Column(scale=7):
                with gr.Row():
                    with gr.Column():
                        en_count = gr.HTML(_badge(None, "English"))
                        en = gr.Textbox(label="English summary", lines=18, interactive=False, **_COPY)
                    with gr.Column():
                        hi_count = gr.HTML(_badge(None, "Hindi"))
                        hi = gr.Textbox(label="हिंदी सारांश (Hindi summary)", lines=18, interactive=False, elem_classes="hindi", **_COPY)
                with gr.Row():
                    d_txt = gr.File(label="⬇ Download .txt", interactive=False)
                    d_docx = gr.File(label="⬇ Download .docx", interactive=False)
        with gr.Accordion("ℹ️ About & limitations", open=False):
            gr.Markdown(ABOUT)
        btn.click(summarize_ui, [f, length, engine], [en, en_count, hi, hi_count, info, d_txt, d_docx])
    return demo


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--share", action="store_true", help="create a public gradio.live link")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--warmup", action="store_true", help="download/load the models before serving")
    a = ap.parse_args()
    if a.warmup:
        from summarizer.models import warm_up
        warm_up()
    demo = build_ui()
    demo.queue(max_size=8)
    # Line-buffer stdout so the URLs appear immediately under nohup / when piped to a log file.
    try:
        sys.stdout.reconfigure(line_buffering=True)
        sys.stderr.reconfigure(line_buffering=True)
    except Exception:
        pass
    # prevent_thread_lock so we can print/flush the URLs before the process blocks.
    # (launch() otherwise never returns, which is why a nohup log can miss the URL.)
    _, local_url, share_url = demo.launch(
        share=a.share, server_name=a.host, server_port=a.port,
        prevent_thread_lock=True, **demo._launch_kw
    )
    _announce_urls(local_url, share_url)
    try:
        demo.block_thread()
    except KeyboardInterrupt:
        print("Shutting down.", flush=True)


def _announce_urls(local_url, share_url):
    """Print, flush and log the local and share URLs (so they are visible under nohup)."""
    lines = [
        "",
        "=" * 70,
        f"Local URL        : {local_url or '(not available)'}",
        f"PUBLIC LIVE URL  : {share_url or '(not created — pass --share, or the tunnel failed)'}",
        "=" * 70,
    ]
    if share_url:
        lines.append("Copy the public URL above into your submission. Keep this process running.")
    else:
        lines.append("No public share link. Re-run with --share, or open the local URL.")
    text = "\n".join(lines) + "\n"
    print(text, flush=True)
    logging.info("Local URL: %s", local_url)
    logging.info("Public live URL: %s", share_url)
    try:
        Path("gradio_urls.txt").write_text(text, encoding="utf-8")
        logging.info("URLs also written to %s", Path("gradio_urls.txt").resolve())
        print(f"URLs also written to {Path('gradio_urls.txt').resolve()}", flush=True)
    except Exception as e:
        logging.warning("Could not write gradio_urls.txt: %s", e)


if __name__ == "__main__":
    main()
