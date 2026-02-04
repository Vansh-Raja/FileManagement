from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from tqdm import tqdm


@dataclass(frozen=True)
class MetadataConfig:
    model: str
    skip_existing: bool
    max_chars: int
    retries: int
    throttle_seconds: float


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


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return float(raw.strip())
    except Exception:
        return default


def load_metadata_config() -> MetadataConfig:
    load_dotenv()
    model = (os.getenv("METADATA_MODEL") or "openai/gpt-5-nano").strip()
    return MetadataConfig(
        model=model,
        skip_existing=_env_bool("METADATA_SKIP_EXISTING", True),
        max_chars=_env_int("METADATA_MAX_CHARS", 50000),
        retries=_env_int("METADATA_RETRIES", 3),
        throttle_seconds=_env_float("METADATA_THROTTLE_SECONDS", 0.5),
    )


def _ensure_json_dict(text: str) -> dict:
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            parsed = json.loads(candidate)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}

    return {}


def _truncate_text(text: str, max_chars: int) -> str:
    cleaned = (text or "").strip()
    if max_chars <= 0 or len(cleaned) <= max_chars:
        return cleaned

    # Keep both head and tail; tenders often have IDs early, bids often have signatures/financials late.
    head = int(max_chars * 0.7)
    tail = max_chars - head
    return (cleaned[:head].rstrip() + "\n\n[...TRUNCATED...]\n\n" + cleaned[-tail:].lstrip()).strip()


def _infer_doc_role(source_path: str) -> Optional[str]:
    try:
        p = Path(source_path)
        parts = [x.lower() for x in p.parts]
    except Exception:
        s = (source_path or "").lower()
        parts = s.split("/")

    # Expect repo layout: input/tenders/* and input/bids/*
    if "tenders" in parts:
        return "tender"
    if "bids" in parts:
        return "bid"
    return None


def _is_iso_date(s: str) -> bool:
    # YYYY-MM-DD
    if not isinstance(s, str):
        return False
    s = s.strip()
    if len(s) != 10:
        return False
    if s[4] != "-" or s[7] != "-":
        return False
    y, m, d = s[:4], s[5:7], s[8:10]
    if not (y.isdigit() and m.isdigit() and d.isdigit()):
        return False
    mm = int(m)
    dd = int(d)
    return 1 <= mm <= 12 and 1 <= dd <= 31


def _tender_required_ok(data: dict) -> bool:
    try:
        if not (data.get("tender_id") or "").strip():
            return False
        if not (data.get("project_title") or "").strip():
            return False
        if not (data.get("issuing_authority") or "").strip():
            return False
        if not (data.get("project_location") or "").strip():
            return False
        if float(data.get("estimated_value_inr_cr") or 0) <= 0:
            return False
        if not _is_iso_date(data.get("submission_deadline") or ""):
            return False
        if int(data.get("bid_validity_days") or 0) <= 0:
            return False
        if not (data.get("procurement_method") or "").strip():
            return False
        if int(data.get("completion_months") or 0) <= 0:
            return False
        return True
    except Exception:
        return False


def _bid_required_ok(data: dict) -> bool:
    try:
        if not (data.get("tender_id") or "").strip():
            return False
        if not (data.get("bidder_name") or "").strip():
            return False
        if float(data.get("quoted_amount_inr_cr") or 0) <= 0:
            return False
        if int(data.get("completion_months") or 0) <= 0:
            return False
        if int(data.get("bid_validity_days") or 0) <= 0:
            return False

        summary = (data.get("proposal_summary") or "").strip()
        if not summary:
            return False
        highlights = data.get("key_highlights")
        if not isinstance(highlights, list):
            return False
        cleaned = [str(x).strip() for x in highlights if str(x).strip()]
        if len(cleaned) < 6:
            return False
        if len(cleaned) > 10:
            return False
        return True
    except Exception:
        return False


def _openrouter_chat_json(*, model: str, system_msg: str, user_msg: str) -> str:
    api_key = (os.getenv("OPENROUTER_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY not set")

    try:
        from openai import OpenAI
    except Exception as e:
        raise RuntimeError("openai python package not installed") from e

    client = OpenAI(api_key=api_key, base_url="https://openrouter.ai/api/v1")
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
        temperature=0,
    )
    try:
        return (resp.choices[0].message.content or "").strip()
    except Exception:
        return ""


def _tender_prompt(text: str) -> tuple[str, str]:
    system_msg = (
        "You extract metadata from Indian government tender/NIT documents. "
        "Return strictly valid JSON only (no prose, no markdown). "
        "Do not invent values; if unknown, use empty strings or 0. "
        "Dates must be YYYY-MM-DD. Currency must be a number in INR Crore."
    )
    schema = (
        "{\n"
        "  \"tender_id\": string,\n"
        "  \"project_title\": string,\n"
        "  \"issuing_authority\": string,\n"
        "  \"project_location\": string,\n"
        "  \"estimated_value_inr_cr\": number,\n"
        "  \"submission_deadline\": string,\n"
        "  \"bid_validity_days\": integer,\n"
        "  \"procurement_method\": string,\n"
        "  \"completion_months\": integer\n"
        "}"
    )
    user_msg = (
        "Extract tender metadata from the following tender/NIT text. "
        "Return JSON matching the schema exactly.\n\n"
        "For procurement_method, prefer a short value like 'Single-Envelope' or 'Two-Envelope'.\n\n"
        "Schema:\n"
        + schema
        + "\n\nText:\n"
        + text
        + "\n\nJSON:"
    )
    return system_msg, user_msg


def _bid_prompt(text: str) -> tuple[str, str]:
    system_msg = (
        "You extract metadata from Indian infrastructure bid documents (combined technical + financial). "
        "Return strictly valid JSON only (no prose, no markdown). "
        "Do not invent values; if unknown, use empty strings or 0. "
        "quoted_amount_inr_cr must be a number in INR Crore. "
        "proposal_summary must be a single paragraph of 4-8 sentences. "
        "key_highlights must be an array of 6-10 short strings."
    )
    schema = (
        "{\n"
        "  \"tender_id\": string,\n"
        "  \"bidder_name\": string,\n"
        "  \"quoted_amount_inr_cr\": number,\n"
        "  \"completion_months\": integer,\n"
        "  \"bid_validity_days\": integer,\n"
        "  \"proposal_summary\": string,\n"
        "  \"key_highlights\": [string]\n"
        "}"
    )
    user_msg = (
        "Extract bid metadata from the following bid text. "
        "Return JSON matching the schema exactly.\n\n"
        "Hard requirements:\n"
        "- tender_id must match the NIT number mentioned in the text\n"
        "- proposal_summary: 4-8 sentences, one paragraph\n"
        "- key_highlights: 6-10 items; include materials, QA/QC, methodology/staging, safety/traffic, assumptions/qualifications, and commercial inclusions\n\n"
        "Schema:\n"
        + schema
        + "\n\nText:\n"
        + text
        + "\n\nJSON:"
    )
    return system_msg, user_msg


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


def extract_metadata_for_text(
    *,
    doc_role: str,
    text: str,
    cfg: MetadataConfig,
) -> dict:
    truncate_steps = [cfg.max_chars, 40000, 25000]
    retries = 0

    while True:
        max_chars = truncate_steps[min(retries, len(truncate_steps) - 1)]
        truncated = _truncate_text(text, max_chars=max_chars)

        if doc_role == "tender":
            system_msg, user_msg = _tender_prompt(truncated)
        else:
            system_msg, user_msg = _bid_prompt(truncated)

        raw = _openrouter_chat_json(model=cfg.model, system_msg=system_msg, user_msg=user_msg)
        parsed = _ensure_json_dict(raw)

        ok = _tender_required_ok(parsed) if doc_role == "tender" else _bid_required_ok(parsed)
        if ok:
            return parsed

        retries += 1
        if retries > cfg.retries:
            raise RuntimeError("metadata_invalid_or_incomplete")

        # Small delay to reduce rate-limit/temporary failures.
        time.sleep(1.5)


def run_metadata_pipeline(*, texts_dir: Path, metadata_dir: Path) -> dict[str, int]:
    """Extract metadata for all texts in texts_dir.

    Uses texts_dir/manifest.json to infer source paths and doc roles.
    Writes one JSON per txt into metadata_dir, keeping the same numeric stem.
    """

    load_dotenv()
    cfg = load_metadata_config()

    # Fail fast on missing global config, rather than logging the same error per file.
    if not (os.getenv("OPENROUTER_API_KEY") or "").strip():
        raise RuntimeError("OPENROUTER_API_KEY not set")

    texts_dir = Path(texts_dir)
    metadata_dir = Path(metadata_dir)
    metadata_dir.mkdir(parents=True, exist_ok=True)
    errors_path = metadata_dir / "errors.jsonl"
    errors_path.touch(exist_ok=True)

    manifest_path = texts_dir / "manifest.json"
    if not manifest_path.exists():
        raise RuntimeError(f"manifest.json not found in {texts_dir}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    inv: dict[str, str] = {}
    for src, rec in manifest.items():
        if isinstance(rec, dict) and rec.get("out_txt"):
            inv[str(rec["out_txt"])] = str(src)

    txt_files = sorted([p for p in texts_dir.glob("*.txt") if p.name[:6].isdigit()])
    counts = {"total": 0, "processed": 0, "skipped": 0, "errors": 0}

    with tqdm(total=len(txt_files), desc="Extracting metadata", unit="file") as pbar:
        for txt_path in txt_files:
            counts["total"] += 1
            stem = txt_path.stem
            out_json = metadata_dir / f"{stem}.json"
            if cfg.skip_existing and out_json.exists():
                counts["skipped"] += 1
                pbar.update(1)
                continue

            src = inv.get(txt_path.name) or ""
            doc_role = _infer_doc_role(src)
            if doc_role not in {"tender", "bid"}:
                counts["errors"] += 1
                _append_jsonl(
                    errors_path,
                    {
                        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                        "out_txt": txt_path.name,
                        "source_path": src,
                        "stage": "classify",
                        "error": "unknown_doc_role",
                    },
                )
                pbar.update(1)
                continue

            text = txt_path.read_text(encoding="utf-8", errors="replace")

            try:
                data = extract_metadata_for_text(doc_role=doc_role, text=text, cfg=cfg)
                out_json.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                counts["processed"] += 1
            except Exception as e:
                counts["errors"] += 1
                _append_jsonl(
                    errors_path,
                    {
                        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                        "out_txt": txt_path.name,
                        "source_path": src,
                        "doc_role": doc_role,
                        "stage": "extract",
                        "error": str(e),
                    },
                )

            if cfg.throttle_seconds and cfg.throttle_seconds > 0:
                time.sleep(cfg.throttle_seconds)

            pbar.update(1)

    return {k: int(v) for k, v in counts.items()}
