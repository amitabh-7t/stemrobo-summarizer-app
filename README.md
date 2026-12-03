# STEMROBO Summarizer App

English and Hindi document summaries, each guaranteed **≤ 500 words**.

Upload a **.txt**, **.pdf**, **.docx** or **.doc** file and get a concise English summary and a Devanagari Hindi translation through a Gradio web interface. The engine is chosen automatically: **Groq** first (`openai/gpt-oss-120b`, then GPT-OSS 20B / Qwen) for the English summary and the Hindi translation, then **Gemini 3.5 Flash** (or Flash-Lite) if Groq is unavailable. There is no model picker in the UI. The 500-word cap is enforced in code. If both APIs fail, two Hugging Face models can run locally (`pszemraj/led-large-book-summary` and `facebook/nllb-200-distilled-600M`), with a TextRank fallback. The live Space uses the API engine (keys are Space secrets, not in this repo).

STEMROBO Technologies AI Engineer assignment · Amitabh Thakur

**Live demo:** [Hugging Face Space](https://huggingface.co/spaces/amitabhthakur/stemrobo-summarizer) ([direct app](https://amitabhthakur-stemrobo-summarizer.hf.space))

## Features

- Drag-and-drop upload for `.txt`, `.pdf`, `.docx` and legacy `.doc` files (up to 25 MB)
- Abstractive English summary with a hard **500-word** cap, then sentence-by-sentence Hindi translation (also capped at 500 words)
- Short / Medium / Detailed length targets (150 / 300 / 400 English words); no model or engine picker
- Side-by-side English and Hindi cards with word counts (`243 / 500 words`), copy buttons, and `.txt` / `.docx` download
- A prominent Summarize button with progress and status, plus a “Try a sample document” shortcut
- Clear error messages (unsupported type, empty file, extraction failure)
- Automatic API engine (Groq, then Gemini) when `GROQ_API_KEY` and/or `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) are set; a subtle “Powered by …” note shows which engine served the result
- Works offline with local open-source models if they are installed and no vendor key is set; TextRank is the last-resort fallback

## Architecture

The pipeline is a small Python package (`summarizer/`) behind a Gradio GUI (`app.py`):

1. **Extract** — `pypdf` for PDFs, `python-docx` for `.docx`, and `antiword` (or a built-in pure-Python reader) for legacy `.doc`.
2. **Clean** — strip page numbers, running headers and publisher boilerplate.
3. **Chunk** — split long documents into ~2,200-word windows on sentence boundaries, inside the LED model's 4,096-token input.
4. **Summarise** — abstractive map-reduce with `pszemraj/led-large-book-summary`. Short documents below the target length are passed through unchanged.
5. **Cap** — trim to whole sentences so the English summary is ≤ 500 words.
6. **Translate** — sentence-by-sentence Hindi with `facebook/nllb-200-distilled-600M` (fallback: `Helsinki-NLP/opus-mt-en-hi`).
7. **Cap again** — the Hindi text is also trimmed to ≤ 500 words.
8. **Export** — on-screen display plus downloadable `.txt` and `.docx`.

```
file → extract → clean → chunk → LED summary → word cap → NLLB (en→hi) → word cap → GUI / export
```

## Models

| Role | Model | Why this one |
|---|---|---|
| Default English + Hindi | Groq (`openai/gpt-oss-120b`, then `openai/gpt-oss-20b` / `qwen/qwen3.8-27b`) | Fast hosted LLM; no local GPU or 4 GB model download. Used by the live Space. Override with `GROQ_MODEL`. |
| API fallback | Gemini 3.5 Flash, then Gemini 3.5 Flash-Lite | Used when Groq is unset or fails. Accepts `GEMINI_API_KEY` or `GOOGLE_API_KEY`. |
| Optional local English | `pszemraj/led-large-book-summary` (LED, ~460M) | Long-document abstractive model for offline use; writes its own sentences rather than copying the source. On Sample_2, BART was faster but **79%** of its output was copied word-for-word from the story, against **16%** for LED. |
| Optional local Hindi | `facebook/nllb-200-distilled-600M` | Sentence-level English→Hindi; Devanagari output. Licensed **CC-BY-NC-4.0 (non-commercial)**. |
| Translation fallback | `Helsinki-NLP/opus-mt-en-hi` | Used if NLLB cannot load. |
| Last-resort summary | TextRank (extractive) | No model download; picks key source sentences. |

## How to run locally

Tested with Python 3.12+, Gradio 6.33.0, transformers 5.25.1 and torch 2.15.0 (CPU). On Debian/Ubuntu, install `antiword` for the best legacy `.doc` fidelity (`sudo apt-get install antiword`); a pure-Python fallback is built in.

```bash
python -m venv .venv && . .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q                             # 25 fast tests, no model download
python app.py                                   # http://127.0.0.1:7860
python app.py --share                           # also prints a public https://<id>.gradio.live URL
python app.py --warmup                          # download/load models before serving
```

The local and public URLs are printed immediately, written to the log, and saved to `gradio_urls.txt`. Keep the process running: a Gradio share link lasts about 72 hours and stops when the process exits.

Optional API keys (used by the default engine): `export GROQ_API_KEY=…` and `export GEMINI_API_KEY=…` (or `GOOGLE_API_KEY`). The live Space already has these set as secrets.

The first run of the **open-source** engine downloads about **4 GB** of model weights into the local Hugging Face cache. Later runs reuse the cache.

### Layout

| Path | Purpose |
|---|---|
| `app.py` | Gradio Blocks GUI |
| `summarizer/` | Extract, clean, chunk, summarise, translate, cap, export, TextRank fallback |
| `tests/` | 25 pytest cases (`pytest -q`; add `--run-models` for real-model tests) |
| `scripts/` | End-to-end runner, model comparison, documentation builders |
| `samples/` | The six files used in the measured runs below |
| `Documentation/` | HTML presentation report, project write-up (PDF/DOCX), engineering notes, test cases and real outputs |

Open `Documentation/Summarizer_App_Report.html` in a browser for the presentation report, or start at `Documentation/engineering_docs/00_index.html` for the step-by-step notes.

## Test results

All **25 / 25** pytest cases passed, including a clean-venv rerun. The table below is from the verified CPU runs recorded in `Documentation/test_results/sample_runs.json` (8-core CPU, no GPU). Every English and Hindi summary stayed under 500 words.

| File | Type | Source words | English | Hindi | Time |
|---|---|---|---|---|---|
| Sample_1.pdf (9 pages) | PDF, story | 2,447 | 298 | 330 | 67.8 s |
| Sample_2.pdf (19 pages) | PDF, story | 3,957 | 345 | 399 | 46.3 s |
| groundwater_nitrate_briefing.txt | TXT, technical | 767 | 228 | 246 | 27.9 s |
| urban_trees_field_note.docx | DOCX, article | 741 | 263 | 313 | 23.3 s |
| ors_school_circular.doc | Legacy Word `.doc` | 737 | 238 | 278 | 24.3 s |
| short_report.docx | DOCX, short | 55 | 55 | 65 | 3.9 s |

Exported English/Hindi `.txt` and `.docx` files for each run are in `Documentation/test_results/exports/`.

## Limitations

- Abstractive models can misattribute names or paraphrase loosely. On the urban-trees article the model invented an author name ("Jacobs") that is not in the source.
- Hindi is machine-translated and can have grammar slips; NLLB-200 is licensed **CC-BY-NC-4.0 (non-commercial)** — fine for this assignment, not for commercial production without a different translator.
- Scanned/image-only PDFs are not supported (no OCR).
- The first run downloads ~4 GB of models; CPU inference is about 20–70 seconds for a 700–4,000-word document on 8 cores.
- A Gradio `--share` link lasts ~72 hours and only while `python app.py` keeps running. Uploaded files are processed in temporary storage only.

See `Documentation/engineering_docs/10_limitations_and_future_work.html` for the full list.

## License

Application source in this repository is provided for the STEMROBO assignment. Third-party model licenses apply to the weights you download: LED (see the model card) and NLLB-200 distilled (**CC-BY-NC-4.0**).
