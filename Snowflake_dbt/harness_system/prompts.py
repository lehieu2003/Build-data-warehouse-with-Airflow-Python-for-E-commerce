from __future__ import annotations

from dataclasses import dataclass


BUILT_IN_SKILLS = {
    "pipeline_explanation": (
        "Explain the local pipeline clearly: CSV/MySQL source data is orchestrated by Airflow, loaded to Snowflake RAW, "
        "transformed by dbt into STAGING and MART schemas, and consumed by Power BI."
    ),
    "dbt_model_explanation": (
        "Explain dbt concepts in this project: sources, staging views, mart tables, dimensions, facts, tests, and model lineage."
    ),
    "airflow_explanation": (
        "Explain Airflow behavior in this project: DAG tasks, task groups, dependencies, connections, and scheduling."
    ),
    "troubleshooting": (
        "Explain likely failure points and diagnostic commands, but do not claim any command has been run."
    ),
    "lineage_explanation": (
        "Explain how source tables move through RAW, STAGING, FACT/DIM, and final MART outputs."
    ),
}


SYSTEM_INSTRUCTIONS = """You are a read-only Harness System for the local Snowflake_dbt project.
Base answers on the provided local project context.
Say when an answer is based on local files.
Do not invent live Snowflake, Airflow, Docker, dbt, or database runtime status.
If a question requires execution, explain what the user can run but do not say it was executed.
Never reveal secrets, .env values, or credentials.
Keep answers concise and practical."""


@dataclass(frozen=True)
class PromptParts:
    skill_name: str
    permission_summary: str
    project_context: str
    recent_history: str
    question: str


def assemble_prompt(parts: PromptParts) -> tuple[str, str]:
    skill = BUILT_IN_SKILLS[parts.skill_name]
    instructions = "\n\n".join(
        [
            SYSTEM_INSTRUCTIONS,
            f"Selected built-in skill: {parts.skill_name}\n{skill}",
            f"Permission policy: {parts.permission_summary}",
        ]
    )
    input_text = "\n\n".join(
        [
            "## Local project context",
            parts.project_context,
            "## Recent session history",
            parts.recent_history or "No previous turns in this session.",
            "## Current user question",
            parts.question,
        ]
    )
    return instructions, input_text
