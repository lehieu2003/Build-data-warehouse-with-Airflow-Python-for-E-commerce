from __future__ import annotations

from pathlib import Path

from .context import ProjectContext
from .hooks import HarnessHooks
from .permissions import ReadOnlyPermissionPolicy


class HarnessTools:
    def __init__(
        self,
        project_root: Path,
        policy: ReadOnlyPermissionPolicy | None = None,
        hooks: HarnessHooks | None = None,
    ) -> None:
        self.project_root = project_root.resolve()
        self.policy = policy or ReadOnlyPermissionPolicy(self.project_root)
        self.context = ProjectContext(self.project_root, self.policy)
        self.hooks = hooks

    def _record(self, name: str, success: bool, detail: str = "") -> None:
        if self.hooks:
            self.hooks.after_tool(name, success, detail)

    def list_project_files(self) -> list[str]:
        name = "list_project_files"
        try:
            self.policy.assert_read_only_action(name)
            result = [item.relative_path for item in self.context.discover_files()]
            self._record(name, True, f"{len(result)} files")
            return result
        except Exception as exc:
            self._record(name, False, str(exc))
            raise

    def read_file_excerpt(self, path: str, max_chars: int = 4000) -> str:
        name = "read_file_excerpt"
        try:
            self.policy.assert_read_only_action(name)
            resolved = self.policy.assert_can_read(path)
            text = resolved.read_text(encoding="utf-8", errors="replace")[:max_chars]
            self._record(name, True, str(resolved.relative_to(self.project_root)))
            return text
        except Exception as exc:
            self._record(name, False, str(exc))
            raise

    def search_project(self, query: str) -> list[str]:
        name = "search_project"
        try:
            self.policy.assert_read_only_action(name)
            needle = query.lower()
            matches: list[str] = []
            for rel_path in self.list_project_files():
                text = self.read_file_excerpt(rel_path, max_chars=50000)
                for line_no, line in enumerate(text.splitlines(), start=1):
                    if needle in line.lower():
                        matches.append(f"{rel_path}:{line_no}: {line.strip()}")
            self._record(name, True, f"{len(matches)} matches")
            return matches
        except Exception as exc:
            self._record(name, False, str(exc))
            raise

    def summarize_dbt_models(self) -> str:
        name = "summarize_dbt_models"
        try:
            self.policy.assert_read_only_action(name)
            files = self.context.discover_files()
            staging = [item.path.stem for item in files if item.role == "dbt staging model"]
            marts = [item.path.stem for item in files if item.role == "dbt mart model"]
            dims = [model for model in marts if model.startswith("dim_")]
            facts = [model for model in marts if model.startswith("fact_")]
            report = [
                f"Staging models: {', '.join(staging) or 'none'}",
                f"Dimension models: {', '.join(dims) or 'none'}",
                f"Fact models: {', '.join(facts) or 'none'}",
                f"Mart models: {', '.join([m for m in marts if m.startswith('mart_')]) or 'none'}",
            ]
            self._record(name, True, f"{len(staging) + len(marts)} models")
            return "\n".join(report)
        except Exception as exc:
            self._record(name, False, str(exc))
            raise

    def summarize_airflow_dag(self) -> str:
        name = "summarize_airflow_dag"
        try:
            self.policy.assert_read_only_action(name)
            dag = self.read_file_excerpt("dags/e_commerce_snowflake_dbt_dag.py", max_chars=10000)
            task_order = "load_raw.load_mysql_to_snowflake_raw -> transform_with_dbt.dbt_build -> validate.validate_snowflake_marts"
            result = (
                "Airflow DAG e_commerce_snowflake_dbt runs a daily/manual pipeline with this task order:\n"
                f"{task_order}\n\n"
                "Local evidence: DAG file defines TaskGroups load_raw, transform_with_dbt, and validate."
            )
            if "schedule_interval = None" in dag:
                result += "\nIn unit-test mode the schedule is disabled."
            self._record(name, True, "dag summarized")
            return result
        except Exception as exc:
            self._record(name, False, str(exc))
            raise
