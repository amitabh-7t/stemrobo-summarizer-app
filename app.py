"""Gradio GUI entry point for local use and Hugging Face Spaces.

    python app.py                 # binds 0.0.0.0:7860 (Spaces and local)
    python app.py --share         # also prints a public https://<id>.gradio.live URL
"""
from __future__ import annotations
import argparse, inspect, logging, os, sys
from pathlib import Path

import gradio as gr

from summarizer import extract, ExtractionError, summarize_document, save_txt, save_docx
from summarizer.config import MAX_WORDS, SUPPORTED, MAX_UPLOAD_MB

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
SAMPLE_1 = next((p for p in SAMPLES if Path(p).name == "Sample_1.pdf"), SAMPLES[0] if SAMPLES else None)

# Gradio's API changed between major versions; adapt instead of pinning one version.
_MD_KW = {}
_md_params = inspect.signature(gr.Markdown.__init__).parameters
if "buttons" in _md_params:
    _MD_KW["buttons"] = ["copy"]

# Short / Medium / Detailed — always capped at 500 words in code.
LENGTH_CHOICES = {"Short": 150, "Medium": 300, "Detailed": 400}
DEFAULT_LENGTH = "Medium"

CSS = """
@import url("https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;500;600;700&family=Noto+Sans+Devanagari:wght@400;500;600&display=swap");

:root {
  --ink: #14161c;
  --muted: #5d6573;
  --line: #e2ddd4;
  --bg: #f3f0e9;
  --card: #fffcf7;
  --accent: #0f6e62;
  --accent-hover: #0c584e;
  --accent-soft: #e6f4f1;
  --good: #0f7a4f;
  --bad: #b42318;
  --shadow: 0 10px 30px rgba(20, 22, 28, 0.06);
}
.dark, .gradio-container.dark, body.dark {
  --ink: #f4f0e7;
  --muted: #a7b0bd;
  --line: #2c3340;
  --bg: #10131a;
  --card: #181c25;
  --accent: #3dbaa8;
  --accent-hover: #63d2c2;
  --accent-soft: #14302c;
  --good: #3dce86;
  --bad: #ff7a6e;
  --shadow: 0 10px 30px rgba(0, 0, 0, 0.28);
}

html, body, .gradio-container, .gradio-container * {
  font-family: "Source Sans 3", "Noto Sans Devanagari", "Segoe UI", sans-serif !important;
}
html, body, gradio-app { width: 100%; }
.gradio-container {
  max-width: 1080px !important;
  width: min(1080px, calc(100% - 24px)) !important;
  margin: 0 auto !important;
  padding: 12px 16px 32px !important;
  background: var(--bg) !important;
  color: var(--ink) !important;
}
.gradio-container .contain,
.gradio-container .main,
.gradio-container .wrap {
  background: transparent;
  width: 100% !important;
  max-width: none !important;
}

#hero { text-align: center; padding: 22px 8px 8px; }
#hero .eyebrow {
  letter-spacing: 0.12em; text-transform: uppercase; font-size: 0.72rem;
  font-weight: 600; color: var(--muted); margin: 0 0 10px;
}
#hero h1 {
  margin: 0 0 8px; font-size: 2.15rem; font-weight: 700; letter-spacing: -0.03em;
  color: var(--ink); line-height: 1.15;
}
#hero .sub { margin: 0; color: var(--muted); font-size: 1.05rem; }

#upload-card, #upload-card > .block, #upload-card .wrap, #upload-card .empty {
  background: var(--card) !important;
  border-radius: 18px !important;
}
#upload-card {
  border: 1.5px dashed #b9c3b8 !important;
  box-shadow: var(--shadow);
  overflow: hidden;
}
#upload-card .label-wrap, #upload-card [data-testid="block-label"] { display: none !important; }
.dark #upload-card, .gradio-container.dark #upload-card { border-color: #3a4a47 !important; }
#upload-card:hover { border-color: var(--accent) !important; }
#formats {
  text-align: center; color: var(--muted); font-size: 0.92rem;
  margin: 2px 0 4px; padding: 0;
}
#formats b { color: var(--ink); font-weight: 600; }

#length-pills, #length-pills .block, #length-pills .form, #length-pills > div {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding: 0 !important;
}
#length-pills { margin: 4px 0 8px; }
#length-pills .wrap, #length-pills .options {
  gap: 8px !important;
  justify-content: center !important;
}
#length-pills .label-wrap, #length-pills [data-testid="block-info"] {
  text-align: center !important;
  justify-content: center !important;
}
#length-pills label, #length-pills span.label,
#length-pills input[type="radio"] + label, #length-pills .wrap > label {
  border: 1px solid var(--line) !important;
  border-radius: 999px !important;
  padding: 7px 16px !important;
  background: var(--card) !important;
  color: var(--ink) !important;
  font-weight: 600 !important;
}
#length-pills input:checked + span,
#length-pills label:has(input:checked),
#length-pills .selected,
#length-pills label.selected {
  background: var(--accent-soft) !important;
  border-color: var(--accent) !important;
  color: var(--accent) !important;
}

#summarize-btn, #summarize-btn button {
  background: var(--accent) !important;
  border: none !important;
  color: #fff !important;
  font-weight: 700 !important;
  font-size: 1.08rem !important;
  letter-spacing: 0.01em;
  border-radius: 12px !important;
  min-height: 52px !important;
  box-shadow: 0 8px 18px rgba(15, 110, 98, 0.22) !important;
}
#summarize-btn button:hover { background: var(--accent-hover) !important; }
#sample-btn {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: var(--accent) !important;
  font-weight: 600 !important;
  text-decoration: underline;
  text-underline-offset: 3px;
  min-width: auto !important;
  width: auto !important;
  margin: 0 auto !important;
  height: auto !important;
  min-height: 0 !important;
  padding: 4px 10px !important;
}
#sample-btn:hover { color: var(--accent-hover) !important; background: transparent !important; }
div:has(> #sample-btn), .block:has(#sample-btn), .form:has(#sample-btn) {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  display: flex !important;
  justify-content: center !important;
  padding: 0 !important;
  overflow: visible !important;
}

#status { text-align: center; color: var(--muted); min-height: 1.4em; font-size: 0.98rem; }
#status .ready { color: var(--good); font-weight: 600; }
#status .busy { color: var(--accent); font-weight: 600; }
#powered {
  text-align: center; color: var(--muted); font-size: 0.86rem;
  letter-spacing: 0.04em; margin: 4px 0 0;
}

.result-card, .result-card > .block, .result-card .wrap {
  background: var(--card) !important;
  border: 1px solid var(--line) !important;
  border-radius: 16px !important;
  box-shadow: var(--shadow);
}
#results-row > div, .result-card {
  display: flex !important;
  flex-direction: column !important;
}
.result-card .block, .result-card .form, .result-card .wrap {
  flex: 1 1 auto !important;
  display: flex !important;
  flex-direction: column !important;
}
/* Result cards grow with their content. No fixed height and no inner scrollbar. */
.result-card,
.result-card > .block,
.result-card .wrap,
.result-card .md,
.result-card .prose,
.summary-md,
#en-summary,
#hi-summary {
  height: auto !important;
  max-height: none !important;
  overflow: visible !important;
  overflow-y: visible !important;
}
/* Word-count strip should sit inside the card, not as a second boxed block. */
.result-card .html-container,
.result-card .html-container .wrap,
.result-card .html-container .block {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding: 4px 12px 0 !important;
}
.summary-md, #en-summary, #hi-summary {
  padding: 4px 16px 16px !important;
}
.summary-md p, .summary-md li { margin: 0 0 0.85em; line-height: 1.7; }
.summary-md h1, .summary-md h2, .summary-md h3, .summary-md h4, .summary-md strong {
  color: var(--ink);
  font-weight: 650;
  margin: 0.9em 0 0.4em;
  line-height: 1.35;
}
.summary-md h1:first-child, .summary-md h2:first-child, .summary-md h3:first-child, .summary-md p:first-child {
  margin-top: 0;
}
.word-count { font-size: 0.92rem; padding: 2px 2px 0; }
.badge-ok { color: var(--good); font-weight: 650; }
.badge-bad { color: var(--bad); font-weight: 650; }
.badge-idle { color: var(--muted); font-weight: 500; }
.hindi, .hindi p, .hindi li, .hindi h1, .hindi h2, .hindi h3, .hindi h4, .hindi strong, .hindi td {
  font-family: "Noto Sans Devanagari", "Nirmala UI", Mangal, sans-serif !important;
  font-size: 17px !important; line-height: 1.75 !important;
}
#downloads { margin-top: 4px; }

footer, .gradio-container footer, .image-container footer { display: none !important; }

#results-row { flex-wrap: nowrap !important; width: 100% !important; gap: 16px !important; }
#results-row > div {
  flex: 1 1 0 !important;
  min-width: 0 !important;
  max-width: 50% !important;
}
#results-panel { margin-top: 8px; }

@media (max-width: 768px) {
  #hero h1 { font-size: 1.7rem; }
  #hero { padding-top: 8px; }
  .gradio-container { padding: 8px 10px 24px !important; width: calc(100% - 12px) !important; }
  #results-row { flex-wrap: wrap !important; flex-direction: column !important; }
  #results-row > div { max-width: 100% !important; }
}
"""

ABOUT = f"""
Upload a **.txt**, **.pdf**, **.doc** or **.docx** file (up to {MAX_UPLOAD_MB} MB). The app writes a concise English summary and a Hindi translation, and then trims each one to whole sentences so both stay **at most {MAX_WORDS} words**.

The engine is chosen automatically: **Groq** first, then **Gemini** if Groq is unavailable, then a local open-source model if it is installed, and finally an extractive TextRank fallback. There is no model picker — you only choose a length (Short, Medium or Detailed). A small “Powered by …” note under the result tells you which engine was used.

**Limitations.** Language models can misattribute names or paraphrase loosely; Hindi is machine-translated and may have grammar slips; scanned PDFs need OCR (not included). Uploaded files are processed in temporary storage only.
"""

HERO = """
<div id="hero">
  <p class="eyebrow">STEMROBO · AI Engineer assignment</p>
  <h1>Summarizer App</h1>
  <p class="sub">English and Hindi summaries, at most 500 words.</p>
</div>
"""


def _badge(n, label):
    if n is None:
        return f"<div class='word-count'><span class='badge-idle'>{label}: — / {MAX_WORDS} words</span></div>"
    ok = n <= MAX_WORDS
    cls = "badge-ok" if ok else "badge-bad"
    return f"<div class='word-count'><span class='{cls}'>{label}: {n} / {MAX_WORDS} words</span></div>"


def _powered(method: str) -> str:
    """Subtle note of which engine produced the result. Never lists a picker."""
    if not method:
        return ""
    m = method.lower()
    primary = "the fallback engine"
    if "groq" in m:
        primary = "Groq"
    elif "gemini" in m:
        primary = "Gemini"
    elif "led" in m or "nllb" in m:
        primary = "local open-source models"
    elif "textrank" in m:
        primary = "TextRank"
    note = f"Powered by {primary}"
    if "hindi via" in m:
        if "hindi via" in m and "gemini" in m.split("hindi via", 1)[-1].lower() and primary != "Gemini":
            note += " · Hindi via Gemini"
        elif "groq" in m.split("hindi via", 1)[-1].lower() and primary != "Groq":
            note += " · Hindi via Groq"
    return note


def _empty_outputs(status: str, show_results: bool = False):
    return (
        "",
        _badge(None, "English"),
        "",
        _badge(None, "Hindi"),
        status,
        None,
        None,
        "",
        "",
        gr.update(visible=show_results),
    )


@spaces.GPU(duration=60)
def summarize_ui(file, length, progress=gr.Progress()):
    if file is None:
        raise gr.Error("Please upload a .txt, .pdf, .doc or .docx file first.")
    path = Path(file if isinstance(file, str) else getattr(file, "name", file))
    if path.suffix.lower() not in SUPPORTED:
        raise gr.Error(f"That file type is not supported. Please upload a {', '.join(SUPPORTED)} file.")
    target = LENGTH_CHOICES.get(length, 300)

    yield _empty_outputs("<span class='busy'>Extracting text from your document…</span>")
    try:
        progress(0.08, desc="Extracting text…")
        doc = extract(path.name, path.read_bytes())
        yield _empty_outputs("<span class='busy'>Writing the English and Hindi summaries…</span>")
        progress(0.30, desc="Summarising and translating…")
        r = summarize_document(doc, target)
    except ExtractionError as e:
        raise gr.Error(str(e))
    except Exception as e:  # never show a stack trace to the user
        logging.exception("summarisation failed")
        raise gr.Error(
            f"Something went wrong while summarising ({type(e).__name__}). "
            "Please try again in a moment."
        )

    progress(0.95, desc="Preparing downloads…")
    meta = (
        f"<span class='ready'>Done.</span> {r.filename} · {r.file_type.upper()}"
        + (f" · {r.pages} pages" if r.pages else "")
        + f" · {r.source_words:,} source words · {r.elapsed_s}s"
    )
    if r.warnings:
        meta += "<br>" + "<br>".join(f"⚠️ {w}" for w in r.warnings)
    yield (
        r.english,
        _badge(r.english_words, "English"),
        r.hindi or "Hindi summary unavailable.",
        _badge(r.hindi_words, "Hindi"),
        meta,
        save_txt(r),
        save_docx(r),
        _powered(r.method),
        r.method,
        gr.update(visible=True),
    )


def load_sample():
    if not SAMPLE_1:
        raise gr.Error("No sample file is bundled with this app.")
    return SAMPLE_1


def build_ui() -> gr.Blocks:
    theme = gr.themes.Soft(
        primary_hue="teal",
        secondary_hue="slate",
        neutral_hue="stone",
        font=gr.themes.GoogleFont("Source Sans 3"),
        radius_size="lg",
    ).set(
        body_background_fill="#f3f0e9",
        body_background_fill_dark="#10131a",
        button_primary_background_fill="#0f6e62",
        button_primary_background_fill_hover="#0c584e",
        button_primary_text_color="#ffffff",
        button_primary_background_fill_dark="#3dbaa8",
        button_primary_background_fill_hover_dark="#63d2c2",
        button_primary_text_color_dark="#10211e",
        block_radius="16px",
    )
    style = dict(theme=theme, css=CSS)
    blocks_kw = {k: v for k, v in style.items() if k in inspect.signature(gr.Blocks.__init__).parameters}
    with gr.Blocks(title="Summarizer App", fill_width=False, **blocks_kw) as demo:
        demo._launch_kw = {k: v for k, v in style.items() if k not in blocks_kw}
        gr.HTML(HERO)
        f = gr.File(
            label="Drop a document here, or click to browse",
            file_types=list(SUPPORTED),
            type="filepath",
            height=220,
            elem_id="upload-card",
            show_label=False,
        )
        gr.HTML(
            "<p id='formats'>Supported formats: "
            "<b>.txt</b> &nbsp;·&nbsp; <b>.pdf</b> &nbsp;·&nbsp; <b>.doc</b> &nbsp;·&nbsp; <b>.docx</b></p>"
        )
        sample_btn = gr.Button("Try a sample document", elem_id="sample-btn")
        length = gr.Radio(
            list(LENGTH_CHOICES),
            value=DEFAULT_LENGTH,
            label="Length",
            show_label=False,
            container=False,
            elem_id="length-pills",
        )
        btn = gr.Button("Summarize", variant="primary", size="lg", elem_id="summarize-btn")
        status = gr.HTML("", elem_id="status")
        with gr.Column(visible=False, elem_id="results-panel") as results_panel:
            with gr.Row(elem_id="results-row", equal_height=False):
                with gr.Column(elem_classes="result-card"):
                    en_count = gr.HTML(_badge(None, "English"))
                    en = gr.Markdown(
                        value="",
                        label="English summary",
                        elem_id="en-summary",
                        elem_classes=["summary-md"],
                        **_MD_KW,
                    )
                with gr.Column(elem_classes="result-card"):
                    hi_count = gr.HTML(_badge(None, "Hindi"))
                    hi = gr.Markdown(
                        value="",
                        label="हिंदी सारांश  ·  Hindi summary",
                        elem_id="hi-summary",
                        elem_classes=["summary-md", "hindi"],
                        **_MD_KW,
                    )
            with gr.Row(elem_id="downloads"):
                d_txt = gr.DownloadButton("Download .txt", variant="secondary")
                d_docx = gr.DownloadButton("Download .docx", variant="secondary")
            powered = gr.Markdown("", elem_id="powered")
        # Hidden, used by API clients that want the raw engine label.
        method = gr.Textbox(visible=False, label="engine_used")
        with gr.Accordion("About this app", open=False):
            gr.Markdown(ABOUT)
        sample_btn.click(load_sample, inputs=None, outputs=[f], api_name="load_sample")
        btn.click(
            summarize_ui,
            [f, length],
            [en, en_count, hi, hi_count, status, d_txt, d_docx, powered, method, results_panel],
            api_name="summarize",
        )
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
