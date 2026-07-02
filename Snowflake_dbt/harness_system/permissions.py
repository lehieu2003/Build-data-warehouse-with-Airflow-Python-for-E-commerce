from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class PermissionDenied(ValueError):
    pass


@dataclass(frozen=True)
class ReadOnlyPermissionPolicy:
    project_root: Path

    blocked_names = {
        ".env",
        ".harness",
        "logs",
        "target",
        "dbt_packages",
        "__pycache__",
        ".pytest_cache",
    }
    allowed_suffixes = {".md", ".py", ".yml", ".yaml", ".sql", ".txt"}

    def resolve_project_path(self, path: str | Path) -> Path:
        candidate = Path(path)
        if not candidate.is_absolute():
            candidate = self.project_root / candidate
        resolved = candidate.resolve()
        try:
            resolved.relative_to(self.project_root.resolve())
        except ValueError as exc:
            raise PermissionDenied(f"Path is outside Snowflake_dbt: {path}") from exc
        return resolved

    def assert_can_read(self, path: str | Path) -> Path:
        resolved = self.resolve_project_path(path)
        rel_parts = set(resolved.relative_to(self.project_root.resolve()).parts)
        if rel_parts & self.blocked_names:
            raise PermissionDenied(f"Reading {path} is blocked by the harness read-only policy.")
        if resolved.is_file() and resolved.suffix.lower() not in self.allowed_suffixes:
            raise PermissionDenied(f"File type is not approved for harness reading: {path}")
        return resolved

    def assert_read_only_action(self, action: str) -> None:
        normalized = action.lower()
        blocked_terms = (
            "shell",
            "docker",
            "airflow trigger",
            "dbt run",
            "dbt build",
            "snowflake connect",
            "mysql connect",
            "write",
            "delete",
            "update file",
        )
        if any(term in normalized for term in blocked_terms):
            raise PermissionDenied(f"Action is blocked by the harness read-only policy: {action}")

    def summary(self) -> str:
        return (
            "Read-only permissions: may list, read approved text files, and search project context. "
            "Blocked: shell, Docker, Airflow triggers, dbt execution, database connections, file writes, and .env secrets."
        )
