"""English summarisation: LED map-reduce over sentence-aware chunks (+ optional Gemini)."""
from __future__ import annotations
import json
from .config import MAX_WORDS, GEMINI_MODELS, SUMMARY_MODEL, gemini_key
from .chunking import chunk_text
from .models import load_model, device
from .wordcap import wc, split_sentences


def _summ(texts, words_each):
    import torch
    with torch.inference_mode():
        return __summ(texts, words_each)


def _complete_sentences(text: str) -> str:
    """Generation can stop mid-sentence at the token limit: drop the dangling fragment."""
    text = text.strip()
    if not text or text[-1] in '.!?"”’)।':
        return text
    sents = split_sentences(text)
    return " ".join(sents[:-1]) if len(sents) > 1 else text + "."


def __summ(texts: list[str], words_each: int) -> list[str]:
    """Abstractive summary of each text with the LED model (one at a time: long inputs)."""
    tok, mdl = load_model(SUMMARY_MODEL)
    max_new = int(min(450, max(60, words_each * 1.45)))      # ~1.4 tokens per English word
    outs = []
    for t in texts:
        enc = tok(t, return_tensors="pt", truncation=True, max_length=4096).to(device())
        gen = mdl.generate(**enc, max_new_tokens=max_new, min_new_tokens=int(max_new * 0.4),
                           num_beams=4 if device() == "cuda" else 2, no_repeat_ngram_size=3,
                           length_penalty=1.0, early_stopping=True)
        outs.append(_complete_sentences(tok.decode(gen[0], skip_special_tokens=True)))
    return outs


def summarize_english(text: str, target: int) -> tuple[str, int, str]:
    chunks = chunk_text(text)
    if len(chunks) == 1 and wc(text) <= target * 1.2:        # already short: nothing to compress
        return text, 1, "passthrough (document shorter than target)"
    per = max(80, min(220, target // max(len(chunks), 1)))   # MAP: word budget per chunk
    limit = min(MAX_WORDS - 40, int(target * 1.5))           # REDUCE only if clearly over budget
    joined = " ".join(_summ(chunks, per))
    level = 1
    while wc(joined) > limit and level < 4:                  # REDUCE
        level += 1
        sub = chunk_text(joined)
        joined = " ".join(_summ(sub, max(80, min(220, target // len(sub)))))
    return joined, len(chunks), f"abstractive LED map-reduce ({len(chunks)} chunk{'s' if len(chunks) > 1 else ''}, {level} level{'s' if level > 1 else ''})"


def _gemini(prompt: str) -> str:
    import urllib.request
    last = None
    for m in GEMINI_MODELS:
        try:
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                data=json.dumps({"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                                 "generationConfig": {"temperature": 0.2, "maxOutputTokens": 3000}}).encode(),
                headers={"Content-Type": "application/json", "x-goog-api-key": gemini_key()})
            d = json.load(urllib.request.urlopen(req, timeout=90))
            return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"] if not p.get("thought")).strip()
        except Exception as e:
            last = e
    raise RuntimeError(f"Gemini failed: {last}")
