"""Gradio GUI entry point for local use and Hugging Face Spaces.

    python app.py                 # binds 0.0.0.0:7860 (Spaces and local)
    python app.py --share         # also prints a public https://<id>.gradio.live URL
"""
from __future__ import annotations
import argparse, inspect, logging, os, sys
from pathlib import Path

import gradio as gr

from summarizer import extract, ExtractionError, summarize_document, save_txt, save_docx
from summarizer.config import (
    MAX_WORDS, LENGTHS, DEFAULT_LENGTH, ENGINES, DEFAULT_ENGINE, SUPPORTED,
    MAX_UPLOAD_MB, SUMMARY_MODEL, TRANSLATION_MODEL,
)

# ZeroGPU requires at least one @spaces.GPU entry point when the Space runs on
# that free hardware. cpu-basic Gradio Spaces now need a Hugging Face PRO plan,
# so this app stays on ZeroGPU with a no-op-if-missing decorator. The package
# is preinstalled on ZeroGPU; locally the decorator is skipped if absent.
try:
    import spaces
except ImportError:
    class spaces:  # type: ignore
        @staticmethod
        def GPU(*args, **kwargs):
            def decorator(fn):
                return fn
            if args and callable(args[0]) and not kwargs:
                return args[0]
            return decorator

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
(page numbers, running headers, publisher boilerplate removed) and summarised. The default **API** engine calls
**Groq** first (`openai/gpt-oss-120b`, then GPT-OSS 20B / Qwen) for the English summary and the Hindi translation, then **Gemini 3.5 Flash**
(or Flash-Lite) if Groq is unavailable. A hard word cap trims both outputs to whole sentences so each is
**≤ {MAX_WORDS} words**. If no API key is set, or both APIs fail, the app can use the local open-source models
(**{SUMMARY_MODEL}** and **{TRANSLATION_MODEL}**) when they are installed, or an extractive TextRank fallback.

**Limitations.** LLMs and abstractive models can misattribute names or paraphrase loosely; Hindi is
machine-translated and may have grammar slips; scanned PDFs need OCR (not included); files up to {MAX_UPLOAD_MB} MB.
The NLLB-200 local translator is licensed **CC-BY-NC-4.0 (non-commercial)**. Uploaded files are processed in
temporary storage only.
"""


def _badge(n, label):
    if n is None:                                          # empty state: no verdict yet
        return f"<span style='color:#6b7280'>{label}: — / {MAX_WORDS} words</span>"
    ok = n <= MAX_WORDS
    cls = "badge-ok" if ok else "badge-bad"
    mark = "✓" if ok else "✗"
    return f"<span class='{cls}'>{label}: {n} / {MAX_WORDS} words {mark}</span>"


@spaces.GPU(duration=60)
def summarize_ui(file, length, engine, progress=gr.Progress()):
    if file is None:
        raise gr.Error("Please upload a .txt, .pdf, .docx or .doc file first.")
    path = Path(file if isinstance(file, str) else file.name)
    try:
        progress(0.05, desc="Extracting text…")
        doc = extract(path.name, path.read_bytes())
        progress(0.25, desc="Summarising and translating…")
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
                "a concise summary in <b>English</b> and <b>हिंदी</b>, each guaranteed ≤ 500 words.</p>"
                "<p style='font-size:0.95rem;color:#6b7280;margin-top:6px'>Default engine: <b>Groq</b>, "
                "then <b>Gemini</b>. Local open-source models remain available when installed.</p></div>")
        with gr.Row(equal_height=False):
            with gr.Column(scale=4, min_width=300):
                f = gr.File(label="Drag & drop a document (or click to browse)", file_types=list(SUPPORTED), type="filepath")
                if SAMPLES:
                    gr.Examples(SAMPLES, inputs=f, label="…or try a sample")
                length = gr.Radio(list(LENGTHS), value=DEFAULT_LENGTH, label="Summary length (English target)")
                engine = gr.Radio(ENGINES, value=DEFAULT_ENGINE, label="Engine")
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


demo = build_ui()
try:
    demo.queue(max_size=4, default_concurrency_limit=1)
except TypeError:
    demo.queue(max_size=4)


def main():
    """Launch for Hugging Face Spaces or a local `python app.py` (no args).

    Binds 0.0.0.0:7860 by default. Pass --share for a temporary gradio.live link.
    Local LED/NLLB models are optional; use --warmup only when you want them preloaded.
    """
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--share", action="store_true", help="create a public gradio.live link")
    ap.add_argument("--port", type=int, default=int(os.environ.get("GRADIO_SERVER_PORT", "7860")))
    ap.add_argument("--host", default=os.environ.get("GRADIO_SERVER_NAME", "0.0.0.0"))
    ap.add_argument("--warmup", action="store_true", help="preload local open-source models before serving")
    a = ap.parse_args()
    if a.warmup:
        from summarizer.models import warm_up
        logging.info("Warming up local models…")
        warm_up()
        logging.info("Local models ready.")
    try:
        sys.stdout.reconfigure(line_buffering=True)
        sys.stderr.reconfigure(line_buffering=True)
    except Exception:
        pass
    _, local_url, share_url = demo.launch(
        share=a.share, server_name=a.host, server_port=a.port,
        prevent_thread_lock=True, **getattr(demo, "_launch_kw", {}),
    )
    print("", flush=True)
    print("=" * 70, flush=True)
    print(f"Local URL        : {local_url or '(not available)'}", flush=True)
    print(f"PUBLIC LIVE URL  : {share_url or '(not created — pass --share, or the tunnel failed)'}", flush=True)
    print("=" * 70, flush=True)
    try:
        demo.block_thread()
    except KeyboardInterrupt:
        print("Shutting down.", flush=True)


if __name__ == "__main__":
    main()
