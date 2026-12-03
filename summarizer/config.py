"""Central configuration. Every tunable lives here; nothing else hard-codes limits or model names."""
from __future__ import annotations
import os

MAX_WORDS = 500                                         # hard limit from the brief (English AND Hindi)
SUMMARY_MODEL = os.environ.get("SUMMARY_MODEL", "pszemraj/led-large-book-summary")   # LED, long-input abstractive
TRANSLATION_MODEL = os.environ.get("TRANSLATION_MODEL", "facebook/nllb-200-distilled-600M")
FALLBACK_TRANSLATION_MODEL = "Helsinki-NLP/opus-mt-en-hi"
GEMINI_MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite"]
CHUNK_WORDS = 2200                                      # ~3,000 LED tokens per chunk, inside the 4,096-token input we feed
LENGTHS = {"Short (up to 150 words)": 150, "Medium (up to 300 words)": 300, "Detailed (up to 400 words)": 400}
DEFAULT_LENGTH = "Medium (up to 300 words)"            # Hindi runs ~10-20% longer than English, still < 500
MAX_UPLOAD_MB = 25
SUPPORTED = (".txt", ".pdf", ".docx", ".doc")
ENGINES = ["Open-source (no key)", "Gemini (needs GEMINI_API_KEY)"]


def gemini_key() -> str | None:
    """Optional Gemini key from the GEMINI_API_KEY environment variable. The app works without it."""
    return os.environ.get("GEMINI_API_KEY")
