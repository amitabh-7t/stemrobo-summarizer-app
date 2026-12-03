from summarizer.wordcap import wc, split_sentences, enforce_word_limit
from summarizer.chunking import clean_text, chunk_text
from summarizer.fallback_textrank import textrank_summary


def test_tc10_wordcap_keeps_whole_sentences():
    text = " ".join(f"Sentence number {i} has exactly seven words." for i in range(200))
    out = enforce_word_limit(text, 500)
    assert wc(out) <= 500 and out.endswith(".") and wc(out) > 480


def test_tc11_wordcap_single_giant_sentence_hard_cut():
    out = enforce_word_limit("word " * 2000, 500)
    assert wc(out) == 500


def test_tc12_wordcap_noop_when_under_limit():
    assert enforce_word_limit("Short text. Two sentences.", 500) == "Short text. Two sentences."


def test_tc13_hindi_danda_split_and_cap():
    hi = " ".join(["यह एक छोटा हिंदी वाक्य है।"] * 200)
    assert len(split_sentences("पहला वाक्य। दूसरा वाक्य।")) == 2
    out = enforce_word_limit(hi, 500)
    assert wc(out) <= 500 and out.endswith("।")


def test_tc14_clean_removes_page_numbers_and_cta():
    raw = "Real content here.\n\n12\n\nClick here to download more free books at example.com.\n\nMore content."
    out = clean_text(raw)
    assert "12" not in out.split() and "Click here" not in out and "Real content" in out


def test_tc15_chunking_respects_size_and_keeps_all_words():
    text = " ".join(f"This is sentence {i} of the test." for i in range(1000))   # 7,000 words
    chunks = chunk_text(text, 2200)
    assert len(chunks) == 4 and all(wc(c) <= 2200 for c in chunks)
    assert sum(wc(c) for c in chunks) == wc(text)


def test_tc16_textrank_fallback_within_budget(sample):
    from summarizer.extract import extract
    text = clean_text(extract(*sample("Sample_2.pdf")).text)
    out = textrank_summary(text, 300)
    assert 50 < wc(out) <= 300


def test_unwrap_markdown_strips_asterisks_in_english_and_hindi():
    from summarizer.wordcap import unwrap_markdown
    en = unwrap_markdown("**Day 1 (4 December)** opens the conference.")
    hi = unwrap_markdown("**दिन 1 (4 दिसंबर)** कार्यक्रम की शुरुआत है।")
    assert en == "Day 1 (4 December) opens the conference."
    assert hi == "दिन 1 (4 दिसंबर) कार्यक्रम की शुरुआत है।"
    assert "**" not in en and "**" not in hi
