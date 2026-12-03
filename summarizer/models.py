"""Lazy, cached loading of Hugging Face seq2seq models (CPU or GPU)."""
from __future__ import annotations
import logging, time, warnings

_cache: dict = {}
log = logging.getLogger("summarizer")


def device() -> str:
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


def load_model(name: str):
    if name not in _cache:
        import torch, transformers
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        transformers.logging.set_verbosity_error(); transformers.logging.disable_progress_bar()
        warnings.filterwarnings("ignore")
        t0, dev = time.time(), device()
        dtype = torch.float16 if dev == "cuda" else torch.float32
        tok = AutoTokenizer.from_pretrained(name)
        try:
            mdl = AutoModelForSeq2SeqLM.from_pretrained(name, dtype=dtype)
        except TypeError:                                   # older transformers
            mdl = AutoModelForSeq2SeqLM.from_pretrained(name, torch_dtype=dtype)
        _cache[name] = (tok, mdl.to(dev).eval())
        log.info("loaded %s on %s in %.0fs", name, dev, time.time() - t0)
    return _cache[name]


def warm_up() -> None:
    from .config import SUMMARY_MODEL, TRANSLATION_MODEL
    load_model(SUMMARY_MODEL); load_model(TRANSLATION_MODEL)
