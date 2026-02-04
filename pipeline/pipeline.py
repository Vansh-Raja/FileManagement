from __future__ import annotations

import os
from pathlib import Path
import time

from dotenv import load_dotenv
from tqdm import tqdm

from .config import load_config_from_env
from .clean import clean_text
from .manifest import load_manifest
from .extract_txt import extract_txt_file
from .extract_docx import extract_docx_file
from .extract_pdf import extract_pdf_file
from .ocr import ocr_image_file


SUPPORTED_EXTS = {
    ".pdf",
    ".txt",
    ".docx",
    ".zip",
    ".png",
    ".jpg",
    ".jpeg",
    ".jfif",
    ".tif",
    ".tiff",
    ".bmp",
    ".webp",
}


def _norm_abs(p: Path) -> str:
    return str(p.expanduser().resolve())


def _is_junk(path: Path) -> bool:
    name = path.name
    if name == ".DS_Store":
        return True
    if name.startswith("._"):
        return True
    if name.endswith(":Zone.Identifier"):
        return True
    return False


def discover_files(input_dir: Path, recursive: bool) -> list[Path]:
    if not input_dir.exists():
        return []
    it = input_dir.rglob("*") if recursive else input_dir.glob("*")
    files: list[Path] = []
    for p in it:
        if not p.is_file():
            continue
        if _is_junk(p):
            continue
        if p.stat().st_size <= 0:
            continue
        if p.suffix.lower() not in SUPPORTED_EXTS:
            continue
        files.append(p)
    files.sort(key=lambda x: str(x).lower())
    return files


def _is_under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except Exception:
        return False


def _extract_any(path: Path, cfg) -> str:
    ext = path.suffix.lower()
    if ext == ".txt":
        return extract_txt_file(path)
    if ext == ".docx":
        return extract_docx_file(path)
    if ext == ".pdf":
        return extract_pdf_file(path, cfg)
    if ext == ".zip":
        from .ocr import ocr_images_zip_file

        return clean_text(ocr_images_zip_file(path, lang=cfg.ocr_lang))
    if ext in {".png", ".jpg", ".jpeg", ".jfif", ".tif", ".tiff", ".bmp", ".webp"}:
        return clean_text(ocr_image_file(path, lang=cfg.ocr_lang))
    return ""


def run_pipeline(input_dir: Path, output_dir: Path) -> dict:
    load_dotenv()
    cfg = load_config_from_env()
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest(output_dir)
    # Ensure manifest exists even if nothing is processed.
    manifest.save()
    # Keep a stable log path even when there are no errors.
    manifest.errors_path.touch(exist_ok=True)

    # Avoid ingesting outputs or venv contents if user points input broadly.
    files_all = discover_files(input_dir, cfg.recursive)
    excluded_roots = [output_dir, Path(".venv"), Path("reference"), Path(".git")]
    files = [p for p in files_all if not any(_is_under(p, r) for r in excluded_roots)]
    if cfg.max_files and cfg.max_files > 0:
        files = files[: cfg.max_files]

    started = time.time()
    counts = {
        "total_discovered": len(files),
        "processed_ok": 0,
        "skipped": 0,
        "errors": 0,
    }

    for p in tqdm(files, desc="Processing", unit="file"):
        src = _norm_abs(p)
        rec = manifest.get_record(src)
        if cfg.skip_existing and rec and rec.get("status") == "ok":
            out_txt = output_dir / (rec.get("out_txt") or "")
            if out_txt.exists():
                counts["skipped"] += 1
                # still update last_seen
                rec["last_seen"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                manifest.save()
                continue

        rec = manifest.ensure_record(src)
        out_path = output_dir / rec["out_txt"]

        try:
            text = _extract_any(p, cfg)
            text = (text or "").strip()
            if not text:
                raise RuntimeError("no text extracted")
            out_path.write_text(text + "\n", encoding="utf-8")
            st = p.stat()
            manifest.mark_ok(src, size=st.st_size, mtime=st.st_mtime)
            manifest.save()
            counts["processed_ok"] += 1
        except Exception as e:
            counts["errors"] += 1
            manifest.mark_error(src, stage="extract", error=str(e))
            manifest.save()

    elapsed_s = round(time.time() - started, 2)
    report = {
        "input_dir": str(input_dir),
        "output_dir": str(output_dir),
        "counts": counts,
        "elapsed_seconds": elapsed_s,
    }
    (output_dir / "run_report.json").write_text(__import__("json").dumps(report, indent=2), encoding="utf-8")
    return report


def run_pipeline_interactive() -> None:
    load_dotenv()

    default_in = Path("input")
    default_out = Path("output") / "texts"

    print("MVP Text Extraction Pipeline")
    print("Supported: PDF, TXT, DOCX, images (handwritten scans)")

    in_raw = input(f"Input directory [{default_in}/]: ").strip()
    out_raw = input(f"Output directory [{default_out}/]: ").strip()

    input_dir = Path(in_raw) if in_raw else default_in
    output_dir = Path(out_raw) if out_raw else default_out

    if not input_dir.exists():
        input_dir.mkdir(parents=True, exist_ok=True)
        print(f"Created missing input dir: {input_dir}")
        print("Add files to it and re-run.")
        return

    proceed = input("Proceed? (Enter=yes, n=no): ").strip().lower()
    if proceed in {"n", "no"}:
        print("Cancelled.")
        return

    report = run_pipeline(input_dir=input_dir, output_dir=output_dir)
    counts = report.get("counts") or {}
    print("\nDone.")
    print(f"- Discovered: {counts.get('total_discovered', 0)}")
    print(f"- Processed:  {counts.get('processed_ok', 0)}")
    print(f"- Skipped:    {counts.get('skipped', 0)}")
    print(f"- Errors:     {counts.get('errors', 0)}")
    print(f"- Outputs:    {output_dir}")
    print(f"- Manifest:   {output_dir / 'manifest.json'}")
    print(f"- Errors log: {output_dir / 'errors.jsonl'}")

    # Optional metadata extraction step (LLM) using output/texts as input.
    import sys
    if not sys.stdin.isatty():
        return

    run_meta = input("Run metadata extraction now? (Enter=yes, n=no): ").strip().lower()
    if run_meta in {"n", "no"}:
        return

    try:
        from .metadata import run_metadata_pipeline
    except Exception as e:
        print(f"Metadata extraction unavailable: {e}")
        return

    meta_dir = output_dir.parent / "metadata"
    try:
        meta_counts = run_metadata_pipeline(texts_dir=output_dir, metadata_dir=meta_dir)
    except Exception as e:
        print(f"Metadata extraction failed: {e}")
        return

    print("\nMetadata extraction done.")
    print(f"- Total texts:   {meta_counts.get('total', 0)}")
    print(f"- Processed:     {meta_counts.get('processed', 0)}")
    print(f"- Skipped:       {meta_counts.get('skipped', 0)}")
    print(f"- Errors:        {meta_counts.get('errors', 0)}")
    print(f"- Metadata dir:  {meta_dir}")
