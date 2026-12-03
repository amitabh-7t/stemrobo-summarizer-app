"""Orchestrates extract -> clean -> summarise -> cap -> translate -> cap, with fallbacks at each stage."""
from __future__ import annotations
import re, time
from dataclasses import dataclass, field
from .config import MAX_WORDS, gemini_key
from .extract import Doc
from .chunking import clean_text
from .wordcap import wc, enforce_word_limit
from .fallback_textrank import textrank_summary
from .summarize import summarize_english, _gemini
from .translate import translate_hindi


@dataclass
class Result:
    filename: str; file_type: str; pages: int | None
    source_words: int; english: str; hindi: str | None
    english_words: int; hindi_words: int | None
    target_words: int; method: str; chunks: int; elapsed_s: float
    warnings: list = field(default_factory=list)


def summarize_document(doc: Doc, target: int = 300, engine: str = "Open-source (no key)") -> Result:
    t0, warns = time.time(), []
    text = clean_text(doc.text)
    target = max(50, min(int(target), MAX_WORDS))
    english = hindi = None
    method, chunks = "", 1
    if engine.startswith("Gemini"):
        if not gemini_key():
            warns.append("Gemini selected but no GEMINI_API_KEY secret found; used open-source models instead.")
        else:
            try:
                src = text if wc(text) < 60000 else " ".join(text.split()[:60000])
                english = _gemini(f"Summarise the document below in English in at most {target} words as plain prose "
                                  f"(overview, key points in order, takeaway). No headings or bullets.\n\n<document>\n{src}\n</document>")
                hindi = _gemini("Translate to natural Devanagari Hindi, at most %d words, output only the Hindi text:\n\n%s" % (MAX_WORDS - 20, english))
                method = "Gemini (LLM)"
            except Exception as e:
                warns.append(f"{e}; fell back to open-source models.")
                english = hindi = None
    if english is None:
        try:
            english, chunks, method = summarize_english(text, target)
        except Exception as e:
            warns.append(f"Model unavailable ({type(e).__name__}); used extractive TextRank fallback.")
            english, method = textrank_summary(text, target), "extractive TextRank (fallback)"
    english = enforce_word_limit(english, MAX_WORDS)
    if hindi is None:
        try:
            hindi = translate_hindi(english)
        except Exception as e:
            warns.append(f"Hindi translation unavailable ({type(e).__name__}).")
    if hindi:
        hindi = enforce_word_limit(hindi, MAX_WORDS)
        if not re.search(r"[\u0900-\u097F]", hindi):
            warns.append("Hindi output contained no Devanagari text.")
    return Result(doc.filename, doc.file_type, doc.pages, wc(text), english, hindi, wc(english),
                  wc(hindi) if hindi else None, target, method, chunks, round(time.time() - t0, 1), warns)
