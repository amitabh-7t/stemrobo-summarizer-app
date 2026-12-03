"""Text cleaning (headers, page numbers, glyph ids, CTA lines) and sentence-aware chunking."""
from __future__ import annotations
import re
from collections import Counter
from .config import CHUNK_WORDS
from .wordcap import wc, split_sentences

_PAGENO = re.compile(r"^\s*(page\s*)?\d{1,4}\s*(of\s*\d{1,4})?\s*$", re.I)

_GLYPH = re.compile(r"(?:/G[0-9A-Fa-f]{2,4}\s*)+")

_BRACKET_PG = re.compile(r"\[\s*Pg\.?\s*\d+\s*\]", re.I)

_URL = re.compile(r"https?://\S+|www\.\S+")

_CTA = re.compile(r"(click on|click here|visit the following|visit this page|visit our|corresponding links?|"
                  r"read and download|download more|free books|digital library|in pdf format|all rights reserved)", re.I)

_SITE = re.compile(r"\b[\w-]+\.(org|com|net|in)\b", re.I)

def clean_text(text: str) -> str:
    text = text.replace("\u00ad", "").replace("\ufeff", "")
    text = _GLYPH.sub(" ", _BRACKET_PG.sub("", text))
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    lines = [l.strip() for l in text.splitlines()]
    counts = Counter(l for l in lines if 0 < len(l) <= 60)
    running = {l for l, c in counts.items() if c >= 3 and not l.endswith((".", "?", "!"))}   # headers/footers
    def boiler(l):
        return bool((_CTA.search(l) or _SITE.search(l)) and (len(l.split()) <= 25 or l.startswith(("●", "•", "-"))))
    lines = [l for l in lines if l not in running and not _PAGENO.match(l) and not boiler(l)]
    text = "\n".join(lines)
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)                     # de-hyphenate
    text = re.sub(r"(?<![\n.!?:;\"”])\n(?!\n)", " ", text)             # re-flow soft wraps
    text = re.sub(r" {2,}", " ", re.sub(r"\n{3,}", "\n\n", text))
    paras = []
    for p in text.split("\n"):                                         # sentence-level CTA removal
        paras.append(" ".join(s for s in re.split(r"(?<=[.!?:])\s+", p) if not (_CTA.search(s) and len(s.split()) <= 30)))
    return _URL.sub("", re.sub(r"\n{3,}", "\n\n", "\n".join(paras))).strip()

def chunk_text(text: str, size: int = CHUNK_WORDS) -> list[str]:
    chunks, cur, n = [], [], 0
    for s in split_sentences(text):
        w = wc(s)
        if w > size:                                   # pathological unbroken run: split by words
            words = s.split()
            pieces = [" ".join(words[i:i + size]) for i in range(0, len(words), size)]
        else:
            pieces = [s]
        for p in pieces:
            pw = wc(p)
            if cur and n + pw > size:
                chunks.append(" ".join(cur)); cur, n = [], 0
            cur.append(p); n += pw
    if cur: chunks.append(" ".join(cur))
    return chunks
