from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class HarnessHooks:
    def __init__(self, project_root: Path) -> None:
        self.log_path = project_root / ".harness" / "logs" / "harness.log"

    def _write(self, event: str, **payload: object) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            **payload,
        }
        with self.log_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=True) + "\n")

    def before_turn(self, session_id: str, agent: str, question: str) -> None:
        self._write("before_turn", session_id=session_id, agent=agent, question_length=len(question))

    def after_tool(self, tool: str, success: bool, detail: str = "") -> None:
        self._write("after_tool", tool=tool, success=success, detail=detail[:300])

    def after_model(self, model: str, response: str) -> None:
        self._write("after_model", model=model, response_length=len(response))

    def on_error(self, error: Exception) -> None:
        self._write("on_error", error_type=type(error).__name__, message=str(error)[:300])
