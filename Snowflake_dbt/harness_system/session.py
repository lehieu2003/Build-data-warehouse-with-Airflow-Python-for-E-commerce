from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SessionStore:
    project_root: Path
    session_id: str | None = None

    def __post_init__(self) -> None:
        if self.session_id is None:
            self.session_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:8]
        self.session_dir = self.project_root / ".harness" / "sessions"
        self.session_path = self.session_dir / f"{self.session_id}.jsonl"

    def append(self, record_type: str, content: str, **extra: object) -> None:
        self.session_dir.mkdir(parents=True, exist_ok=True)
        record = {
            "type": record_type,
            "timestamp": utc_now(),
            "content": content,
            **extra,
        }
        with self.session_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=True) + "\n")

    def recent_history(self, limit: int = 6) -> str:
        if not self.session_path.exists():
            return ""
        lines = self.session_path.read_text(encoding="utf-8").splitlines()[-limit:]
        rendered: list[str] = []
        for line in lines:
            record = json.loads(line)
            speaker = record.get("agent") if record.get("type") == "assistant" else "user"
            rendered.append(f"{speaker}: {record.get('content', '')}")
        return "\n".join(rendered)

    @classmethod
    def list_sessions(cls, project_root: Path) -> list[str]:
        session_dir = project_root / ".harness" / "sessions"
        if not session_dir.exists():
            return []
        return [path.stem for path in sorted(session_dir.glob("*.jsonl"), reverse=True)]
