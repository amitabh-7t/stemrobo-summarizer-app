"""LLM providers for the API engine: Groq (primary) and Gemini (fallback).

Stdlib HTTP only — the Space image does not need torch, transformers, or vendor SDKs.
Never include key material in raised error messages.
"""
from __future__ import annotations
import json
import urllib.error
import urllib.request

from .config import GEMINI_MODELS, GROQ_MODELS, gemini_key, groq_key


def _http_json(url: str, payload: dict, headers: dict, timeout: int = 120) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        # Strip anything that looks like a key if a provider echoed it.
        for secret in filter(None, (groq_key(), gemini_key())):
            body = body.replace(secret, "<redacted>")
        raise RuntimeError(f"HTTP {e.code} from {url.split('?')[0]}: {body}") from None


def groq_complete(prompt: str) -> tuple[str, str]:
    """Return (text, model_id) from Groq chat completions. Tries GROQ_MODELS in order."""
    key = groq_key()
    if not key:
        raise RuntimeError("GROQ_API_KEY is not set")
    last = None
    # De-duplicate while keeping order (GROQ_MODEL may repeat a fallback).
    seen, models = set(), []
    for m in GROQ_MODELS:
        if m and m not in seen:
            seen.add(m)
            models.append(m)
    for model in models:
        try:
            data = _http_json(
                "https://api.groq.com/openai/v1/chat/completions",
                {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                    "max_tokens": 3000,
                },
                {
                    "Content-Type": "application-json" if False else "application/json",
                    "Authorization": f"Bearer {key}",
                },
            )
            text = (data["choices"][0]["message"]["content"] or "").strip()
            if not text:
                last = RuntimeError(f"{model} returned an empty completion")
                continue
            return text, model
        except Exception as e:
            last = e
    raise RuntimeError(f"Groq failed: {last}")


def gemini_complete(prompt: str) -> tuple[str, str]:
    """Return (text, model_id) from the Gemini generateContent API."""
    key = gemini_key()
    if not key:
        raise RuntimeError("GEMINI_API_KEY / GOOGLE_API_KEY is not set")
    last = None
    for model in GEMINI_MODELS:
        try:
            data = _http_json(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                {
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.2, "maxOutputTokens": 3000},
                },
                {"Content-Type": "application/json", "x-goog-api-key": key},
            )
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
            if not text:
                last = RuntimeError(f"{model} returned an empty completion")
                continue
            return text, model
        except Exception as e:
            last = e
    raise RuntimeError(f"Gemini failed: {last}")


def english_prompt(text: str, target: int) -> str:
    return (
        f"Summarise the document below in English in at most {target} words as plain prose "
        f"(overview, key points in order, takeaway). No headings or bullets.\n\n"
        f"<document>\n{text}\n</document>"
    )


def hindi_prompt(english: str, max_words: int) -> str:
    return (
        f"Translate the following English text into natural Devanagari Hindi, "
        f"at most {max_words} words. Output only the Hindi text, with no English and no preamble.\n\n"
        f"{english}"
    )
