from __future__ import annotations

from pathlib import Path

from pdfminer.high_level import extract_text as _pdfminer_extract_text

from .clean import clean_text
from .ocr import ocr_scanned_pdf
from .config import PipelineConfig


def extract_pdf_file(path: Path, cfg: PipelineConfig) -> str:
    raw = _pdfminer_extract_text(str(path)) or ""
    cleaned = clean_text(raw)

    if not cfg.pdf_ocr_fallback:
        return cleaned

    if len(cleaned) >= max(0, int(cfg.min_text_chars_for_pdf)):
        return cleaned

    # OCR fallback for scanned PDFs
    ocr_txt = ocr_scanned_pdf(path, lang=cfg.ocr_lang)
    return clean_text(ocr_txt)
