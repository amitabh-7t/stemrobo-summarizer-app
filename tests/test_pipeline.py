import re
import pytest
import summarizer.pipeline as pl
from summarizer import extract, save_txt, save_docx, MAX_WORDS


def test_tc17_fallback_when_models_unavailable(sample, monkeypatch):
    def boom(*a, **k): raise OSError("no network")
    monkeypatch.setattr(pl, "summarize_english", boom)
    monkeypatch.setattr(pl, "translate_hindi", boom)
    r = pl.summarize_document(extract(*sample("Sample_1.pdf")), 300, "Open-source (local models)")
    assert "TextRank" in r.method and r.english_words <= MAX_WORDS and r.hindi is None
    assert any("TextRank" in w for w in r.warnings)


def test_tc18_gemini_without_key_falls_back(sample, monkeypatch):
    monkeypatch.setattr(pl, "gemini_key", lambda: None)
    monkeypatch.setattr(pl, "summarize_english", lambda t, n: ("An English summary. " * 10, 1, "stub"))
    monkeypatch.setattr(pl, "translate_hindi", lambda e: "एक हिंदी सारांश। " * 10)
    r = pl.summarize_document(extract(*sample("short_report.txt")), 150, "Gemini (needs GEMINI_API_KEY)")
    assert r.method == "stub" and any("GEMINI_API_KEY" in w for w in r.warnings)


def test_tc19_cap_enforced_even_if_model_overshoots(sample, monkeypatch):
    monkeypatch.setattr(pl, "summarize_english", lambda t, n: ("Too long sentence here. " * 400, 1, "stub"))
    monkeypatch.setattr(pl, "translate_hindi", lambda e: "बहुत लंबा वाक्य यहाँ है। " * 400)
    r = pl.summarize_document(extract(*sample("short_report.txt")), 300, "Open-source (local models)")
    assert r.english_words <= MAX_WORDS and r.hindi_words <= MAX_WORDS


def test_tc20_exports_txt_and_docx(sample, monkeypatch):
    monkeypatch.setattr(pl, "summarize_english", lambda t, n: ("English summary.", 1, "stub"))
    monkeypatch.setattr(pl, "translate_hindi", lambda e: "हिंदी सारांश।")
    r = pl.summarize_document(extract(*sample("short_report.txt")), 150, "Open-source (local models)")
    t = open(save_txt(r), encoding="utf-8").read()
    assert "English summary." in t and "हिंदी सारांश।" in t
    import docx
    d = docx.Document(save_docx(r))
    assert any("हिंदी सारांश।" in p.text for p in d.paragraphs)


def test_tc21_ui_builds_without_engine_selector():
    import json
    import app
    demo = app.build_ui()
    assert demo is not None
    cfg = json.dumps(getattr(demo, "config", None) or demo.get_config())
    # Engine / model selection was removed from the UI; the chain runs automatically.
    assert "Open-source (local models)" not in cfg
    assert "API (Groq, then Gemini)" not in cfg
    assert "Gemini (needs GEMINI_API_KEY)" not in cfg
    assert "Summarizer App" in cfg or "Summarizer App" in (getattr(demo, "title", "") or "")


@pytest.mark.models
@pytest.mark.parametrize("name", ["Sample_1.pdf", "Sample_2.pdf"])
def test_tc22_real_models_on_samples(sample, name):
    r = pl.summarize_document(extract(*sample(name)), 300, "Open-source (local models)")
    assert "LED" in r.method and r.english_words <= MAX_WORDS and r.hindi_words <= MAX_WORDS
    assert re.search(r"[\u0900-\u097F]", r.hindi)


def test_tc_api_without_keys_falls_back(sample, monkeypatch):
    monkeypatch.setattr(pl, "groq_key", lambda: None)
    monkeypatch.setattr(pl, "gemini_key", lambda: None)
    monkeypatch.setattr(pl, "summarize_english", lambda t, n: ("An English summary.", 1, "stub"))
    monkeypatch.setattr(pl, "translate_hindi", lambda e: "एक हिंदी सारांश।")
    r = pl.summarize_document(extract(*sample("short_report.txt")), 150, "API (Groq, then Gemini)")
    assert r.method == "stub" and any("GROQ_API_KEY" in w or "GEMINI_API_KEY" in w for w in r.warnings)
    assert r.english_words <= MAX_WORDS and r.hindi_words <= MAX_WORDS
