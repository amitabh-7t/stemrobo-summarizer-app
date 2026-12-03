"""Summarizer: English + Hindi (<= 500 words each) summaries of .txt/.pdf/.docx/.doc files."""
from .config import MAX_WORDS
from .extract import extract, ExtractionError, Doc
from .pipeline import summarize_document, Result
from .export import save_txt, save_docx

__all__ = ["MAX_WORDS", "extract", "ExtractionError", "Doc", "summarize_document", "Result", "save_txt", "save_docx"]
