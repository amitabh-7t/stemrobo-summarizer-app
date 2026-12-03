"""End-to-end run on the sample files: real models, real timings -> engineering_docs/results/e2e_results.json.
Also drives the GUI through its HTTP API (gradio_client) to prove the app works as a user would use it."""
import json, platform, re, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from summarizer import extract, summarize_document, save_txt, save_docx, MAX_WORDS
from summarizer.models import load_model, device
from summarizer.config import SUMMARY_MODEL, TRANSLATION_MODEL

out = {"env": {"python": platform.python_version(), "device": device(), "cpus": __import__("os").cpu_count()}, "runs": [], "ui": []}
for m in (SUMMARY_MODEL, TRANSLATION_MODEL):
    t0 = time.time(); _, mdl = load_model(m)
    out["env"][m] = {"load_s": round(time.time() - t0, 1), "params_M": round(sum(p.numel() for p in mdl.parameters()) / 1e6)}
for name in ["Sample_1.pdf", "Sample_2.pdf", "short_report.txt", "short_report.docx", "short_report.doc"]:
    t0 = time.time(); doc = extract(name, (ROOT / "samples" / name).read_bytes()); t_ex = time.time() - t0
    r = summarize_document(doc, 300)
    save_txt(r); save_docx(r)
    row = dict(file=name, pages=r.pages, source_words=r.source_words, method=r.method, extract_s=round(t_ex, 2),
               total_s=r.elapsed_s, en_words=r.english_words, hi_words=r.hindi_words, warnings=r.warnings,
               en_ok=r.english_words <= MAX_WORDS, hi_ok=(r.hindi_words or 0) <= MAX_WORDS,
               devanagari=bool(re.search(r"[\u0900-\u097F]", r.hindi or "")), english=r.english, hindi=r.hindi)
    out["runs"].append(row); print({k: v for k, v in row.items() if k not in ("english", "hindi")}, flush=True)

# GUI via its API
import app
from gradio_client import Client, handle_file
demo = app.build_ui(); demo.queue()
_, url, _ = demo.launch(prevent_thread_lock=True, quiet=True, server_port=7871)
c = Client(url, verbose=False)
for name in ["short_report.docx", "Sample_2.pdf"]:
    t0 = time.time()
    res = c.predict(handle_file(str(ROOT / "samples" / name)), "Medium (up to 300 words)", "Open-source (no key)", api_name="/summarize_ui")
    out["ui"].append(dict(file=name, ok=bool(res[0]) and bool(res[2]), en_badge=re.sub("<[^>]+>", "", res[1]),
                          hi_badge=re.sub("<[^>]+>", "", res[3]), txt=Path(res[5]).name, docx=Path(res[6]).name, s=round(time.time() - t0, 1)))
bad = ROOT / "engineering_docs" / "results" / "bad.png"; bad.parent.mkdir(parents=True, exist_ok=True); bad.write_bytes(b"\x89PNG fake")
try:
    c.predict(handle_file(str(bad)), "Medium (up to 300 words)", "Open-source (no key)", api_name="/summarize_ui")
    out["ui"].append(dict(file="bad.png", ok=False, error="no error raised"))
except Exception as e:
    out["ui"].append(dict(file="bad.png", ok=True, error=str(e)[:200]))
bad.unlink()
print(out["ui"])
(ROOT / "engineering_docs" / "results" / "e2e_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
demo.close()
