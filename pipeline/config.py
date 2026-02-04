from __future__ import annotations

from dataclasses import dataclass
import os


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw.strip())
    except Exception:
        return default


@dataclass(frozen=True)
class PipelineConfig:
    skip_existing: bool = True
    recursive: bool = True
    pdf_ocr_fallback: bool = True
    min_text_chars_for_pdf: int = 200
    ocr_lang: str = "eng"
    max_files: int = 0


def load_config_from_env() -> PipelineConfig:
    return PipelineConfig(
        skip_existing=_env_bool("PIPELINE_SKIP_EXISTING", True),
        recursive=_env_bool("PIPELINE_RECURSIVE", True),
        pdf_ocr_fallback=_env_bool("PIPELINE_PDF_OCR_FALLBACK", True),
        min_text_chars_for_pdf=_env_int("PIPELINE_MIN_TEXT_CHARS_FOR_PDF", 200),
        ocr_lang=(os.getenv("PIPELINE_OCR_LANG") or "eng").strip() or "eng",
        max_files=_env_int("PIPELINE_MAX_FILES", 0),
    )
