"""English -> Hindi: NLLB-200 sentence by sentence (fallback: opus-mt-en-hi)."""
from __future__ import annotations
from .config import TRANSLATION_MODEL, FALLBACK_TRANSLATION_MODEL
from .models import load_model, device
from .wordcap import split_sentences


def translate_hindi(english: str) -> str:
    import torch
    from transformers import AutoTokenizer
    with torch.inference_mode():
        return _translate(english, AutoTokenizer)


def _translate(english: str, AutoTokenizer) -> str:
    sents = split_sentences(english)
    name = TRANSLATION_MODEL
    try:
        tok, mdl = load_model(name)
        kw = dict(src_lang="eng_Latn") if "nllb" in name else {}
        tok = AutoTokenizer.from_pretrained(name, **kw) if "nllb" in name else tok
        forced = tok.convert_tokens_to_ids("hin_Deva") if "nllb" in name else None
    except Exception:
        name = FALLBACK_TRANSLATION_MODEL
        tok, mdl = load_model(name); forced = None
    out, bs = [], 8 if device() == "cuda" else 4
    for i in range(0, len(sents), bs):
        enc = tok(sents[i:i + bs], return_tensors="pt", padding=True, truncation=True, max_length=256).to(device())
        gen = mdl.generate(**enc, forced_bos_token_id=forced, num_beams=4, max_new_tokens=300,
                           no_repeat_ngram_size=4) if forced else mdl.generate(**enc, num_beams=4, max_new_tokens=300)
        out += tok.batch_decode(gen, skip_special_tokens=True)
    return " ".join(o.strip() for o in out)
