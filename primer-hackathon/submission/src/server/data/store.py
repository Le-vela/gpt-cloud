from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from typing import Any
import uuid


DEFAULT_DATA_DIR = Path(__file__).resolve().parent


class DataStore:
    def __init__(self, base_dir: Path | str | None = None) -> None:
        self.base_dir = Path(base_dir) if base_dir else DEFAULT_DATA_DIR
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.public_path = self.base_dir / "public_market_data.json"
        self.reflections_path = self.base_dir / "private_reflections.json"
        self.market_notes_path = self.base_dir / "private_market_notes.json"
        self.audit_path = self.base_dir / "operator_audit.json"

    @staticmethod
    def _read(path: Path, default: Any) -> Any:
        if not path.exists():
            return deepcopy(default)
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    @staticmethod
    def _atomic_write(path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary_name = tempfile.mkstemp(
            dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
        )
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as file:
                json.dump(payload, file, ensure_ascii=False, indent=2)
                file.write("\n")
            os.replace(temporary_name, path)
        except Exception:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise

    def load_public_data(self) -> dict[str, Any]:
        return self._read(self.public_path, {"current": None, "history": []})

    def current_snapshot(self) -> dict[str, Any]:
        payload = self.load_public_data()
        current = payload.get("current")
        if not isinstance(current, dict):
            raise ValueError("No public market snapshot is available")
        return current

    def save_reflection(
        self,
        user_id: str,
        note: str,
        reflection: dict[str, Any],
    ) -> dict[str, Any]:
        records = self._read(self.reflections_path, [])
        record = {
            "reflection_id": str(uuid.uuid4()),
            "user_id": user_id,
            "note": note,
            "reflection": reflection,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        records.append(record)
        self._atomic_write(self.reflections_path, records)
        return {
            "reflection_id": record["reflection_id"],
            "created_at": record["created_at"],
            "saved": True,
        }

    def save_market_note(
        self,
        user_id: str,
        market: str,
        lens: str,
        note: str,
        market_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        records = self._read(self.market_notes_path, [])
        record = {
            "note_id": str(uuid.uuid4()),
            "user_id": user_id,
            "market": market,
            "lens": lens,
            "note": note,
            "market_snapshot": deepcopy(market_snapshot or {}),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        records.append(record)
        self._atomic_write(self.market_notes_path, records)
        return {
            key: deepcopy(value)
            for key, value in record.items()
            if key != "user_id"
        }

    def list_market_notes(
        self,
        user_id: str,
        market: str | None = None,
        lens: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        records = self._read(self.market_notes_path, [])
        selected = [
            record
            for record in records
            if record.get("user_id") == user_id
            and (market is None or record.get("market") == market)
            and (lens is None or record.get("lens") == lens)
        ]
        selected.reverse()
        return [
            {
                key: deepcopy(value)
                for key, value in record.items()
                if key != "user_id"
            }
            for record in selected[: max(1, min(int(limit), 100))]
        ]

    def append_audit(self, event: dict[str, Any]) -> dict[str, Any]:
        records = self._read(self.audit_path, [])
        operation_id = str(event["operation_id"])
        existing = next(
            (item for item in records if item.get("operation_id") == operation_id),
            None,
        )
        if existing:
            return existing

        record = {
            **event,
            "audit_id": str(uuid.uuid4()),
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }
        records.append(record)
        self._atomic_write(self.audit_path, records)
        return record

    def publish_snapshot(
        self,
        snapshot: dict[str, Any],
        actor: str,
        operation_id: str,
    ) -> dict[str, Any]:
        public_data = self.load_public_data()
        current = public_data.get("current")
        if isinstance(current, dict) and current.get("operation_id") == operation_id:
            return current

        published = {
            **snapshot,
            "operation_id": operation_id,
            "published_at": datetime.now(timezone.utc).isoformat(),
            "published_by": actor,
        }
        if isinstance(current, dict):
            public_data.setdefault("history", []).append(current)
        public_data["current"] = published
        self._atomic_write(self.public_path, public_data)
        self.append_audit(
            {
                "operation_id": operation_id,
                "action": "publish_snapshot",
                "actor": actor,
                "data_snapshot_id": snapshot["data_snapshot_id"],
                "score_version": snapshot["score_version"],
                "knowledge_revision": snapshot["knowledge_revision"],
            }
        )
        return published

    def audit_report(self, limit: int = 50) -> dict[str, Any]:
        records = self._read(self.audit_path, [])
        safe_records = [
            {
                key: value
                for key, value in record.items()
                if key not in {"note", "user_id", "reflection", "private_reflections"}
            }
            for record in records[-max(1, min(limit, 200)) :]
        ]
        return {"records": safe_records, "count": len(safe_records)}
