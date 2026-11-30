import json
import os
import re
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from api.schemas.plans import PlanOut

ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")


def new_id() -> str:
    return uuid.uuid4().hex


def now() -> datetime:
    return datetime.now(UTC)


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


class PlanStore(Protocol):
    def save(self, plan: PlanOut, markdown: str) -> None: ...
    def get(self, plan_id: str) -> PlanOut | None: ...
    def report(self, plan_id: str) -> str | None: ...
    def recent(self, limit: int) -> tuple[list[PlanOut], int]: ...


class StaffStore(Protocol):
    def all(self) -> list[dict]: ...
    def add(self, record: dict) -> dict: ...
    def remove(self, staff_id: str) -> bool: ...


class FilePlanStore:
    """Plans as JSON plus Markdown files. Swap for a PostgreSQL implementation of PlanStore later."""

    def __init__(self, root: Path):
        self.root = root / "plans"

    def save(self, plan: PlanOut, markdown: str) -> None:
        _write_atomic(self.root / f"{plan.id}.md", markdown)
        _write_atomic(self.root / f"{plan.id}.json", plan.model_dump_json())

    def get(self, plan_id: str) -> PlanOut | None:
        if not ID_PATTERN.match(plan_id):
            return None
        path = self.root / f"{plan_id}.json"
        return PlanOut.model_validate_json(path.read_text(encoding="utf-8")) if path.exists() else None

    def report(self, plan_id: str) -> str | None:
        if not ID_PATTERN.match(plan_id):
            return None
        path = self.root / f"{plan_id}.md"
        return path.read_text(encoding="utf-8") if path.exists() else None

    def recent(self, limit: int) -> tuple[list[PlanOut], int]:
        if not self.root.exists():
            return [], 0
        plans = [PlanOut.model_validate_json(p.read_text(encoding="utf-8")) for p in self.root.glob("*.json")]
        plans.sort(key=lambda p: p.created_at, reverse=True)
        return plans[:limit], len(plans)


class FileStaffStore:
    def __init__(self, root: Path):
        self.path = root / "additional_staff.json"
        self._lock = threading.Lock()

    def all(self) -> list[dict]:
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def add(self, record: dict) -> dict:
        with self._lock:
            records = self.all()
            records.append(record)
            _write_atomic(self.path, json.dumps(records, indent=2))
        return record

    def remove(self, staff_id: str) -> bool:
        with self._lock:
            records = self.all()
            kept = [r for r in records if r["id"] != staff_id]
            if len(kept) == len(records):
                return False
            _write_atomic(self.path, json.dumps(kept, indent=2))
        return True
