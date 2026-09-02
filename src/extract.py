"""
PDF Reader / OCR / Text Extractor
===================================
Pulls plain text out of a resolved PDF. Tries a fast text-layer extraction
first (pypdf); if that yields near-nothing (i.e. the PDF is scanned images),
falls back to OCR via pdf2image + pytesseract.

Also pulls lightweight metadata (title guess, page count) to help the LLM
step and to sanity-check that we actually got real content.
"""
import os
import re
import hashlib
import json
import unicodedata
from dataclasses import dataclass, asdict
from typing import Optional

from pypdf import PdfReader
from config import CACHE_DIR, MIN_EXTRACTED_WORDS

# Matches C0/C1 control characters except the whitespace ones we want to keep
# (tab, newline, carriage return). PDF text layers — especially from papers
# with embedded/custom fonts — frequently contain stray control characters,
# lone Unicode surrogates, and private-use-area glyphs that render as nothing
# visible but make the LLM API reject the request with an opaque
# "400 INVALID_ARGUMENT" and no further detail.
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(text: str) -> str:
    if not text:
        return text
    # Drop lone surrogates (produced by some broken font-to-Unicode mappings)
    text = text.encode("utf-8", errors="ignore").decode("utf-8", errors="ignore")
    # Strip control characters other than \t \n \r
    text = _CONTROL_CHARS_RE.sub("", text)
    # Drop unassigned/private-use characters that some embedded PDF fonts map
    # ordinary glyphs to (category "Co" = private use, "Cn" = unassigned)
    text = "".join(ch for ch in text if unicodedata.category(ch) not in ("Co", "Cn"))
    return text


@dataclass
class ExtractedDoc:
    path: str
    page_count: int = 0
    text: str = ""
    word_count: int = 0
    extraction_method: str = ""   # "text_layer" | "ocr" | "failed"
    readable: bool = False


def _cache_key(path: str) -> str:
    # Version suffix so fixes to extraction/sanitization logic (like control-
    # character stripping) auto-invalidate old cached extractions instead of
    # silently continuing to serve pre-fix (possibly bad) text forever.
    EXTRACT_CACHE_VERSION = "v2"
    h = hashlib.sha1(os.path.abspath(path).encode()).hexdigest()[:16]
    return os.path.join(CACHE_DIR, f"extract_{EXTRACT_CACHE_VERSION}_{h}.json")


def _extract_text_layer(path: str) -> tuple[str, int]:
    reader = PdfReader(path)
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    text = "\n\n".join(pages)
    return text, len(reader.pages)


def _extract_ocr(path: str, max_pages: int = 60) -> str:
    """Fallback for scanned PDFs with no text layer. Requires poppler + tesseract installed."""
    try:
        from pdf2image import convert_from_path
        import pytesseract
    except ImportError:
        return ""

    text_chunks = []
    images = convert_from_path(path, dpi=200)
    for i, img in enumerate(images[:max_pages]):
        text_chunks.append(pytesseract.image_to_string(img))
    return "\n\n".join(text_chunks)


def extract(path: str, use_cache: bool = True) -> ExtractedDoc:
    cache_file = _cache_key(path)
    if use_cache and os.path.exists(cache_file):
        with open(cache_file) as f:
            return ExtractedDoc(**json.load(f))

    doc = ExtractedDoc(path=path)

    try:
        text, page_count = _extract_text_layer(path)
        text = _sanitize_text(text)
        doc.page_count = page_count
        doc.text = text
        doc.word_count = len(text.split())
        doc.extraction_method = "text_layer"

        if doc.word_count < MIN_EXTRACTED_WORDS:
            ocr_text = _sanitize_text(_extract_ocr(path))
            if len(ocr_text.split()) > doc.word_count:
                doc.text = ocr_text
                doc.word_count = len(ocr_text.split())
                doc.extraction_method = "ocr"

        doc.readable = doc.word_count >= MIN_EXTRACTED_WORDS

    except Exception as e:
        doc.extraction_method = "failed"
        doc.readable = False
        doc.text = ""
        doc.word_count = 0

    with open(cache_file, "w") as f:
        json.dump(asdict(doc), f)

    return doc
