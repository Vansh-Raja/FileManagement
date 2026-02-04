# AGENTS.md

This repo is a small Python MVP for converting tender/bid documents into plain text and then extracting metadata for a procurement portal.

## Product Overview (MVP)
- Tender (NIT) upload -> extract tender identifiers -> create Project
- Bid upload (combined technical+financial) -> extract bid facts -> link to Project via `tender_id`
- Portal: project list -> project detail (tender highlights + bids) -> bid detail (key facts + original doc)
- Success = correct extraction + linking (NOT scoring/evaluation)

## Repo Safety Rules (Non-negotiable)
- Never commit or push without explicit instruction from the user.

## Quick Orientation
- Entrypoint (interactive): `.venv/bin/python -m pipeline`
- Conversion orchestrator: `pipeline/pipeline.py`
- Metadata extractor: `pipeline/metadata.py`
- Extractors: `pipeline/extract_pdf.py`, `pipeline/extract_docx.py`, `pipeline/extract_txt.py`
- OCR helpers: `pipeline/ocr.py` (images, scanned PDFs, zip-of-images)
- Manifest/idempotency: `pipeline/manifest.py`
- Corpus generator: `tools/generate_test_corpus.py` (tenders + bids)
- Generation spec: `generating_guide.md`
- Reference-only: `reference/LegalDraftingSystem/`

Defaults:
- Inputs: `input/` (native), `input/ocr/` (OCR drops)
- Outputs: `output/texts/` (texts + `manifest.json` + `errors.jsonl`)
- Metadata: `output/metadata/` (JSON + `errors.jsonl`)

Recommended corpus layout:
- Tenders: `input/tenders/`
- Bids: `input/bids/pdf/`, `input/bids/docx/`

## Keeping This File Updated
Whenever you add/modify a feature, update `AGENTS.md` in the same change-set:
- Commands: new run/lint/test steps
- Configuration: new `.env` vars (name + purpose + default)
- Inputs/outputs: new folders/files written
- Formats: new file types/OCR behavior
- Schemas: extracted-fields JSON changes

## Setup
Use a venv (system Python is externally-managed):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

OCR system deps (scanned PDFs + images):

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng poppler-utils
```

Optional config:

```bash
cp .env.example .env
```

Common `.env` vars:
- `PIPELINE_SKIP_EXISTING=1`
- `PIPELINE_PDF_OCR_FALLBACK=1`
- `PIPELINE_MIN_TEXT_CHARS_FOR_PDF=200`
- `PIPELINE_OCR_LANG=eng`
- `OPENROUTER_API_KEY`
- `METADATA_MODEL=openai/gpt-5-nano`
- `METADATA_SKIP_EXISTING=1`
- `METADATA_MAX_CHARS=50000`
- `METADATA_RETRIES=3`
- `METADATA_THROTTLE_SECONDS=0.5`

## Build / Lint / Test Commands
No `pytest` yet; treat “tests” as smoke checks + targeted runs.

Interactive conversion (then optional metadata step):

```bash
.venv/bin/python -m pipeline
```

Note: the metadata prompt is only shown in an interactive TTY run.

Non-interactive conversion:

```bash
.venv/bin/python -c "from pathlib import Path; from pipeline.pipeline import run_pipeline; import json; print(json.dumps(run_pipeline(Path('input'), Path('output/texts')), indent=2))"
```

Non-interactive metadata extraction (reads `output/texts/*.txt` + manifest):

```bash
.venv/bin/python -c "from pathlib import Path; from pipeline.metadata import run_metadata_pipeline; import json; print(json.dumps(run_metadata_pipeline(texts_dir=Path('output/texts'), metadata_dir=Path('output/metadata')), indent=2))"
```

Generate corpus:

```bash
.venv/bin/python tools/generate_test_corpus.py
```

Minimum “lint”:

```bash
.venv/bin/python -m compileall -q pipeline tools
.venv/bin/python -c "import pipeline; import pipeline.pipeline; import pipeline.ocr; import pipeline.metadata"
```

Single-file test:

```bash
mkdir -p /tmp/pipeline_one && cp "<file>" /tmp/pipeline_one/
.venv/bin/python -c "from pathlib import Path; from pipeline.pipeline import run_pipeline; import json; print(json.dumps(run_pipeline(Path('/tmp/pipeline_one'), Path('output/one_test')), indent=2))"
```

## Code Style Guidelines
- Python 3.12; keep files ASCII unless required.
- Imports: stdlib, third-party, local; prefer explicit local imports.
- Formatting: 4-space indent; double quotes.
- Types: annotate public functions + non-trivial locals; prefer built-in generics.
- Naming: `snake_case`, constants `UPPER_SNAKE_CASE`, private helpers `_name`.
- Error handling: best-effort per-file; raise `RuntimeError` in helpers; log via `errors.jsonl`.
- Idempotency: never renumber `000001.txt` mapping; respect `manifest.json`.
- OCR: page markers `===== Page N =====`; zip-of-images treated as one report.

## Repository Rules
- No Cursor rules found (`.cursor/rules/` and `.cursorrules` are absent).
- No Copilot rules found (`.github/copilot-instructions.md` is absent).
