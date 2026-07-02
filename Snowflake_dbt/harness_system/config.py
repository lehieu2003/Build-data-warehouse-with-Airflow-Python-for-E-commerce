from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv_values(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


def read_setting(name: str, dotenv_values: dict[str, str], default: str | None = None) -> str | None:
    env_value = os.getenv(name)
    if env_value not in (None, ""):
        return env_value
    dotenv_value = dotenv_values.get(name)
    if dotenv_value not in (None, ""):
        return dotenv_value
    return default


@dataclass(frozen=True)
class HarnessConfig:
    project_root: Path
    api_key: str | None
    model_nano: str
    model_mini: str

    @classmethod
    def from_env(cls, project_root: Path | None = None) -> "HarnessConfig":
        root = project_root or Path(__file__).resolve().parents[1]
        dotenv_values = load_dotenv_values(root / ".env")
        return cls(
            project_root=root,
            api_key=read_setting("OPENAI_API_KEY", dotenv_values),
            model_nano=read_setting("GPT_MODEL_NANO", dotenv_values, "gpt-4.1-nano") or "gpt-4.1-nano",
            model_mini=read_setting("GPT_MODEL_MINI", dotenv_values, "gpt-4.1-mini") or "gpt-4.1-mini",
        )

    def require_api_key(self) -> None:
        if not self.api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Add it to your environment or Snowflake_dbt/.env before using ask/chat."
            )
