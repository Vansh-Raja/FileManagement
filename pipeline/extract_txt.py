from __future__ import annotations

from pathlib import Path

from .clean import clean_text


def _decode_text_bytes(raw_bytes: bytes) -> str:
    if not raw_bytes:
        return ""
    try:
        return raw_bytes.decode("utf-8", errors="strict")
    except Exception:
        try:
            return raw_bytes.decode("utf-8", errors="replace")
        except Exception:
            try:
                return raw_bytes.decode("latin-1", errors="replace")
            except Exception:
                return ""


def extract_txt_file(path: Path) -> str:
    raw = path.read_bytes()
    return clean_text(_decode_text_bytes(raw))
