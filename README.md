# File Management MVP: Text Extraction Pipeline

Interactive CLI that converts these inputs into plain text files:

- PDF files (`.pdf`) (text extraction + OCR fallback for scanned PDFs)
- Text files (`.txt`)
- Word documents (`.docx`)
- Handwritten/scanned notes as images (`.png`, `.jpg`, `.tif`, ...)

Also supported for OCR bundles:

- Image archives (`.zip`) containing images like `page_001.png`, `page_002.png`, etc.
- JFIF images (`.jfif`)

Outputs are written into `output/texts/` as sequential IDs with a stable `manifest.json`.

## Setup

Python deps:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

System deps (Ubuntu/Debian) for OCR + scanned PDF OCR:

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng poppler-utils
```

Config:

```bash
cp .env.example .env
```

Most behavior is configured via `.env` (not CLI). See `.env.example` for:

- `PIPELINE_SKIP_EXISTING`
- `PIPELINE_PDF_OCR_FALLBACK`
- `PIPELINE_MIN_TEXT_CHARS_FOR_PDF`
- `PIPELINE_OCR_LANG`

Metadata extraction (OpenRouter):

- `OPENROUTER_API_KEY`
- `METADATA_MODEL` (default: `openai/gpt-5-nano`)
- `METADATA_SKIP_EXISTING`
- `METADATA_MAX_CHARS`
- `METADATA_RETRIES`
- `METADATA_THROTTLE_SECONDS`

## Run

```bash
.venv/bin/python -m pipeline
```

After conversion, the CLI can optionally run an LLM metadata extraction step.
Configure OpenRouter in `.env` (see `.env.example`).

To run metadata extraction non-interactively (after conversion):

```bash
.venv/bin/python -c "from pathlib import Path; from pipeline.metadata import run_metadata_pipeline; import json; print(json.dumps(run_metadata_pipeline(texts_dir=Path('output/texts'), metadata_dir=Path('output/metadata')), indent=2))"
```

Press Enter to accept defaults:

- input directory: `input/`
- output directory: `output/texts/`

## Output

- `output/texts/000001.txt` etc
- `output/texts/manifest.json`
- `output/texts/errors.jsonl`

Metadata output:

- `output/metadata/000001.json` etc
- `output/metadata/errors.jsonl`

## Generate Test Corpus

```bash
.venv/bin/python tools/generate_test_corpus.py
```

See `generating_guide.md` for the document requirements and ground-truth index format.
