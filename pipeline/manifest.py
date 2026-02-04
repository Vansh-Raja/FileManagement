from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import time
from typing import Any, Dict, Optional


MANIFEST_FILENAME = "manifest.json"


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _write_json_atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _append_jsonl(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


@dataclass
class Manifest:
    out_dir: Path
    data: Dict[str, Any]

    @property
    def manifest_path(self) -> Path:
        return self.out_dir / MANIFEST_FILENAME

    @property
    def errors_path(self) -> Path:
        return self.out_dir / "errors.jsonl"

    def save(self) -> None:
        _write_json_atomic(self.manifest_path, self.data)

    def max_id(self) -> int:
        max_seen = 0
        for rec in (self.data or {}).values():
            try:
                max_seen = max(max_seen, int(rec.get("id") or 0))
            except Exception:
                continue
        return max_seen

    def get_record(self, source_path: str) -> Optional[dict]:
        rec = (self.data or {}).get(source_path)
        return rec if isinstance(rec, dict) else None

    def ensure_record(self, source_path: str) -> dict:
        rec = self.get_record(source_path)
        if rec is not None:
            return rec

        new_id = self.max_id() + 1
        rec = {
            "id": new_id,
            "out_txt": f"{new_id:06d}.txt",
            "status": "seen",
            "first_seen": _now_iso(),
            "last_seen": _now_iso(),
        }
        self.data[source_path] = rec
        return rec

    def mark_ok(self, source_path: str, *, size: int, mtime: float) -> None:
        rec = self.ensure_record(source_path)
        rec["status"] = "ok"
        rec["last_seen"] = _now_iso()
        rec["size"] = int(size)
        rec["mtime"] = float(mtime)

    def mark_error(self, source_path: str, *, stage: str, error: str) -> None:
        rec = self.ensure_record(source_path)
        rec["status"] = "error"
        rec["last_seen"] = _now_iso()
        rec["last_error"] = {"stage": stage, "error": error, "time": _now_iso()}
        _append_jsonl(self.errors_path, {
            "time": _now_iso(),
            "source_path": source_path,
            "stage": stage,
            "error": error,
        })


def load_manifest(out_dir: Path) -> Manifest:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / MANIFEST_FILENAME
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
    else:
        data = {}
    return Manifest(out_dir=out_dir, data=data)
