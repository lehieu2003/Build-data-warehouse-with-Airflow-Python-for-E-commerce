from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .permissions import ReadOnlyPermissionPolicy


@dataclass(frozen=True)
class ProjectFile:
    path: Path
    role: str

    @property
    def relative_path(self) -> str:
        return self.path.as_posix()


class ProjectContext:
    def __init__(self, project_root: Path, policy: ReadOnlyPermissionPolicy | None = None) -> None:
        self.project_root = project_root.resolve()
        self.policy = policy or ReadOnlyPermissionPolicy(self.project_root)

    def discover_files(self) -> list[ProjectFile]:
        files: list[ProjectFile] = []
        candidates = [
            ("README.md", "project readme"),
            ("dags/e_commerce_snowflake_dbt_dag.py", "airflow dag"),
            ("plugins/snowflake_raw_loader.py", "raw loader plugin"),
            ("dbt_ecommerce/dbt_project.yml", "dbt project config"),
            ("dbt_ecommerce/models/sources.yml", "dbt sources"),
            ("dbt_ecommerce/models/marts/schema.yml", "dbt mart tests"),
        ]
        for rel, role in candidates:
            path = self.project_root / rel
            if path.exists():
                self.policy.assert_can_read(path)
                files.append(ProjectFile(Path(rel), role))

        for directory, role in (
            ("dbt_ecommerce/models/staging", "dbt staging model"),
            ("dbt_ecommerce/models/marts", "dbt mart model"),
        ):
            base = self.project_root / directory
            if not base.exists():
                continue
            for path in sorted(base.glob("*.sql")):
                self.policy.assert_can_read(path)
                files.append(ProjectFile(path.relative_to(self.project_root), role))
        return files

    def build_context(self, max_chars_per_file: int = 3500) -> str:
        sections: list[str] = []
        for project_file in self.discover_files():
            path = self.project_root / project_file.path
            text = path.read_text(encoding="utf-8", errors="replace")[:max_chars_per_file]
            sections.append(
                f"### {project_file.relative_path} ({project_file.role})\n{text.strip()}"
            )
        return "\n\n".join(sections)

    def inspect_summary(self) -> str:
        files = self.discover_files()
        lines = ["Harness-visible project files:"]
        lines.extend(f"- {item.relative_path} [{item.role}]" for item in files)
        staging = [item for item in files if item.role == "dbt staging model"]
        marts = [item for item in files if item.role == "dbt mart model"]
        lines.append(f"\nDiscovered {len(staging)} staging models and {len(marts)} mart models.")
        return "\n".join(lines)
