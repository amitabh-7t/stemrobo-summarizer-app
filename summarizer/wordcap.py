"""Word counting, sentence splitting (English + Hindi danda) and the hard 500-word cap."""
from __future__ import annotations
import re
from .config import MAX_WORDS

_SENT = re.compile(r"(?<=[.!?।])[\"”’)]*\s+(?=[\"“‘(]?[A-Z0-9\u0900-\u097F])")

def wc(text: str) -> int:
    return len(text.split())

def split_sentences(text: str) -> list[str]:
    out = []
    for para in text.split("\n"):
        para = para.strip()
        if para:
            out += [s.strip() for s in _SENT.split(para) if s.strip()]
    return out

def enforce_word_limit(text: str, limit: int = MAX_WORDS) -> str:
    """Guarantee wc(result) <= limit by keeping whole sentences."""
    text = text.strip()
    if wc(text) <= limit:
        return text
    kept, used = [], 0
    for sent in split_sentences(text):
        n = wc(sent)
        if used + n > limit:
            break
        kept.append(sent); used += n
    if kept:
        return " ".join(kept)
    return " ".join(text.split()[:limit]).rstrip(",;:") + "…"       # one enormous sentence

def unwrap_markdown(text: str) -> str:
    """Turn common Markdown markers into plain text, keeping the words themselves.

    Used for .txt / .docx exports so downloads do not show raw asterisks. The
    on-screen cards render Markdown instead.
    """
    if not text:
        return text or ""
    out = text.replace("\r\n", "\n")
    out = re.sub(r"```[\w]*\n?", "", out)
    out = re.sub(r"`+", "", out)
    out = re.sub(r"^[ \t]{0,3}#{1,6}[ \t]*", "", out, flags=re.M)
    out = re.sub(r"\*\*(.+?)\*\*", r"\1", out)
    out = re.sub(r"__(.+?)__", r"\1", out)
    out = re.sub(r"~~(.+?)~~", r"\1", out)
    out = re.sub(r"(?<!\*)\*(?!\*)([^\*\n]+?)(?<!\*)\*(?!\*)", r"\1", out)
    out = re.sub(r"(?<![A-Za-z0-9_\u0900-\u097F])_([^_\n]+)_(?![A-Za-z0-9_\u0900-\u097F])", r"\1", out)
    out = re.sub(r"^[ \t]*[-*+][ \t]+", "", out, flags=re.M)
    return out
