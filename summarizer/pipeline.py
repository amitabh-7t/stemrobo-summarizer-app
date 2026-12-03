"""Orchestrates extract -> clean -> summarise -> cap -> translate -> cap, with fallbacks at each stage."""
from __future__ import annotations
import re, time
from dataclasses import dataclass, field
from .config import MAX_WORDS, DEFAULT_ENGINE, gemini_key, groq_key
from .extract import Doc
from .chunking import clean_text
from .wordcap import wc, enforce_word_limit
from .fallback_textrank import textrank_summary
from .summarize import summarize_english, _gemini  # _gemini kept for older imports/tests
from .translate import translate_hindi
from .llm import groq_complete, gemini_complete, english_prompt, hindi_prompt


@dataclass
class Result:
    filename: str; file_type: str; pages: int | None
    source_words: int; english: str; hindi: str | None
    english_words: int; hindi_words: int | None
    target_words: int; method: str; chunks: int; elapsed_s: float
    warnings: list = field(default_factory=list)


def _clip_source(text: str, limit: int = 60000) -> str:
    return text if wc(text) < limit else " ".join(text.split()[:limit])


def _api_complete(prompt: str, providers: list[str]) -> tuple[str, str, str]:
    """Try providers in order. Returns (text, method_label, provider_name)."""
    last = None
    for name in providers:
        try:
            if name == "groq":
                if not groq_key():
                    continue
                text, model = groq_complete(prompt)
                return text, f"Groq {model} (LLM)", "groq"
            if name == "gemini":
                if not gemini_key():
                    continue
                text, model = gemini_complete(prompt)
                return text, f"Gemini {model} (LLM)", "gemini"
        except Exception as e:
            last = e
            continue
    raise RuntimeError(last or "No API provider was configured")


def summarize_document(doc: Doc, target: int = 300, engine: str | None = None) -> Result:
    t0, warns = time.time(), []
    text = clean_text(doc.text)
    target = max(50, min(int(target), MAX_WORDS))
    engine = engine or DEFAULT_ENGINE
    english = hindi = None
    method, chunks = "", 1

    want_api = engine.startswith("API") or engine.startswith("Gemini")
    providers = ["gemini"] if engine.startswith("Gemini") else ["groq", "gemini"]

    if want_api:
        if engine.startswith("Gemini") and not gemini_key():
            warns.append("Gemini selected but no GEMINI_API_KEY secret found; used open-source models instead.")
        elif not groq_key() and not gemini_key():
            warns.append("No GROQ_API_KEY or GEMINI_API_KEY; used open-source models instead.")
        else:
            src = _clip_source(text)
            try:
                english, method, used = _api_complete(english_prompt(src, target), providers)
                # Prefer the same provider for Hindi; fall back to the remaining ones.
                hi_order = [used] + [p for p in providers if p != used]
                try:
                    hindi, hi_method, hi_used = _api_complete(hindi_prompt(english, MAX_WORDS - 20), hi_order)
                    if hi_used != used:
                        method = f"{method}; Hindi via {hi_method}"
                except Exception as e:
                    warns.append(f"API Hindi translation failed ({type(e).__name__}); will try the local translator.")
                    hindi = None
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
        # If the API path produced English only, try API translation before NLLB.
        if want_api and (groq_key() or gemini_key()):
            try:
                hindi, hi_method, _ = _api_complete(hindi_prompt(english, MAX_WORDS - 20), providers)
                if "LLM" not in method:
                    method = f"{method}; Hindi via {hi_method}"
            except Exception:
                hindi = None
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
