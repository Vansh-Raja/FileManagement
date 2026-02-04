from __future__ import annotations

from pathlib import Path
from io import BytesIO
import shutil
from typing import List

from PIL import Image


def _ensure_tesseract() -> None:
    if shutil.which("tesseract") is None:
        raise RuntimeError(
            "tesseract binary not found. Install system package 'tesseract-ocr' (and language packs like 'tesseract-ocr-eng')."
        )


def _ensure_poppler() -> None:
    # pdf2image typically uses pdftoppm/pdftocairo.
    if shutil.which("pdftoppm") is None and shutil.which("pdftocairo") is None:
        raise RuntimeError(
            "poppler utils not found (pdftoppm/pdftocairo). Install system package 'poppler-utils' for scanned-PDF OCR."
        )


def ocr_image_file(path: Path, *, lang: str = "eng") -> str:
    try:
        import pytesseract
    except Exception as e:
        raise RuntimeError("pytesseract is not installed") from e

    _ensure_tesseract()

    img = Image.open(str(path))
    # minimal preprocessing
    if img.mode not in {"L", "RGB"}:
        img = img.convert("RGB")
    gray = img.convert("L")
    return pytesseract.image_to_string(gray, lang=lang) or ""


def ocr_image_bytes(raw: bytes, *, lang: str = "eng") -> str:
    """OCR an image provided as bytes."""
    try:
        import pytesseract
    except Exception as e:
        raise RuntimeError("pytesseract is not installed") from e

    _ensure_tesseract()
    if not raw:
        return ""
    img = Image.open(BytesIO(raw))
    if img.mode not in {"L", "RGB"}:
        img = img.convert("RGB")
    gray = img.convert("L")
    return pytesseract.image_to_string(gray, lang=lang) or ""


def _natural_key(name: str):
    parts = []
    buf = ""
    is_num = False
    for ch in name:
        if ch.isdigit():
            if not is_num and buf:
                parts.append(buf.lower())
                buf = ""
            buf += ch
            is_num = True
        else:
            if is_num and buf:
                try:
                    parts.append(int(buf))
                except Exception:
                    parts.append(buf)
                buf = ""
            buf += ch
            is_num = False
    if buf:
        if is_num:
            try:
                parts.append(int(buf))
            except Exception:
                parts.append(buf)
        else:
            parts.append(buf.lower())
    return parts


def ocr_images_zip_file(zip_path: Path, *, lang: str = "eng") -> str:
    """OCR a zip containing images; returns a single multi-page text string."""
    import zipfile

    if not zip_path.exists():
        return ""

    allowed = {".png", ".jpg", ".jpeg", ".jfif", ".tif", ".tiff", ".bmp", ".webp"}
    parts: list[str] = []
    with zipfile.ZipFile(str(zip_path), "r") as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        img_names = [n for n in names if Path(n).suffix.lower() in allowed]
        img_names.sort(key=_natural_key)

        for idx, name in enumerate(img_names, start=1):
            with z.open(name) as f:
                raw = f.read()
            txt = (ocr_image_bytes(raw, lang=lang) or "").strip()
            parts.append(f"===== Page {idx} ({Path(name).name}) =====\n\n{txt}".strip())

    return "\n\n".join([p for p in parts if p])


def pdf_to_images(pdf_path: Path, *, dpi: int = 300) -> List[Image.Image]:
    _ensure_poppler()
    try:
        from pdf2image import convert_from_path
    except Exception as e:
        raise RuntimeError("pdf2image is not installed") from e
    return convert_from_path(str(pdf_path), dpi=dpi)


def ocr_scanned_pdf(pdf_path: Path, *, lang: str = "eng", dpi: int = 300) -> str:
    try:
        import pytesseract
    except Exception as e:
        raise RuntimeError("pytesseract is not installed") from e

    _ensure_tesseract()

    pages = pdf_to_images(pdf_path, dpi=dpi)
    out_parts: list[str] = []
    for idx, img in enumerate(pages, start=1):
        if img.mode not in {"L", "RGB"}:
            img = img.convert("RGB")
        gray = img.convert("L")
        txt = pytesseract.image_to_string(gray, lang=lang) or ""
        out_parts.append(f"===== Page {idx} =====\n\n{txt.strip()}".strip())
    return "\n\n".join([p for p in out_parts if p])
