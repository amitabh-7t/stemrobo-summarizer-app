"""Measured comparison used in engineering_docs/03_model_selection.html.
Same document, same CPU, same word target: BART-large-CNN (1,024-token window) vs LED-book-summary vs TextRank."""
import json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from summarizer import extract
from summarizer.chunking import clean_text, chunk_text
from summarizer.wordcap import wc, enforce_word_limit
from summarizer.fallback_textrank import textrank_summary
from summarizer.models import load_model
import summarizer.summarize as S
import torch

text = clean_text(extract("Sample_2.pdf", (ROOT / "samples/Sample_2.pdf").read_bytes()).text)
res = {"source_words": wc(text)}
t0 = time.time(); tr = textrank_summary(text, 300); res["textrank"] = dict(s=round(time.time() - t0, 2), words=wc(tr), excerpt=tr[:300])
t0 = time.time(); led, n, m = S.summarize_english(text, 300); res["led"] = dict(s=round(time.time() - t0, 1), words=wc(led), chunks=n, excerpt=led[:300])
name = "facebook/bart-large-cnn"
t0 = time.time(); tok, mdl = load_model(name); load = time.time() - t0
t0 = time.time(); chunks = chunk_text(text, 700)                       # 700 words ~ 950 tokens < 1,024
outs = []
with torch.inference_mode():
    for c in chunks:
        enc = tok(c, return_tensors="pt", truncation=True, max_length=1024)
        g = mdl.generate(**enc, max_new_tokens=int(300 / len(chunks) * 1.45), num_beams=2, no_repeat_ngram_size=3)
        outs.append(tok.decode(g[0], skip_special_tokens=True))
bart = enforce_word_limit(" ".join(outs), 500)
res["bart"] = dict(s=round(time.time() - t0, 1), load_s=round(load, 1), words=wc(bart), chunks=len(chunks), excerpt=bart[:300],
                   params_M=round(sum(p.numel() for p in mdl.parameters()) / 1e6))
flat = " ".join(text.split())
def copied(summary, n=8):
    """% of 8-word windows in the summary copied verbatim from the source (higher = more extractive)."""
    w = summary.split(); g = [" ".join(w[i:i + n]) for i in range(len(w) - n + 1)]
    return round(100 * sum(x in flat for x in g) / max(1, len(g)))
for k, v in (("textrank", tr), ("led", led), ("bart", bart)):
    res[k]["copied_pct"] = copied(v); res[k]["full"] = v
print(json.dumps(res, indent=1, ensure_ascii=False))
(ROOT / "engineering_docs/results/model_comparison.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
