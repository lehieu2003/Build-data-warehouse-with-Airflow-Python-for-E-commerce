from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .context import ProjectContext
from .hooks import HarnessHooks
from .llm import OpenAIResponsesClient
from .permissions import ReadOnlyPermissionPolicy
from .prompts import PromptParts, assemble_prompt
from .session import SessionStore
from .tools import HarnessTools


@dataclass(frozen=True)
class AgentResult:
    agent_name: str
    answer: str


class BaseExplainerAgent:
    name = "PipelineExplainerAgent"
    skill_name = "pipeline_explanation"

    def __init__(
        self,
        project_root: Path,
        llm: OpenAIResponsesClient,
        session: SessionStore,
        hooks: HarnessHooks,
    ) -> None:
        self.project_root = project_root
        self.llm = llm
        self.session = session
        self.hooks = hooks
        self.policy = ReadOnlyPermissionPolicy(project_root)
        self.context = ProjectContext(project_root, self.policy)
        self.tools = HarnessTools(project_root, self.policy, hooks)

    def answer(self, question: str) -> AgentResult:
        project_context = "\n\n".join(
            [
                self.context.build_context(),
                self.tools.summarize_dbt_models(),
                self.tools.summarize_airflow_dag(),
            ]
        )
        instructions, input_text = assemble_prompt(
            PromptParts(
                skill_name=self.skill_name,
                permission_summary=self.policy.summary(),
                project_context=project_context,
                recent_history=self.session.recent_history(),
                question=question,
            )
        )
        answer = self.llm.answer(instructions, input_text)
        self.hooks.after_model(self.llm.config.model_mini, answer)
        return AgentResult(self.name, answer)


class PipelineExplainerAgent(BaseExplainerAgent):
    name = "PipelineExplainerAgent"
    skill_name = "pipeline_explanation"


class DbtExplainerAgent(BaseExplainerAgent):
    name = "DbtExplainerAgent"
    skill_name = "dbt_model_explanation"


class AirflowExplainerAgent(BaseExplainerAgent):
    name = "AirflowExplainerAgent"
    skill_name = "airflow_explanation"


class AgentRouter:
    dbt_terms = ("dbt", "model", "mart", "staging", "fact", "dim", "schema", "sql")
    airflow_terms = ("airflow", "dag", "task", "scheduler", "connection", "operator")

    def __init__(
        self,
        project_root: Path,
        llm: OpenAIResponsesClient,
        session: SessionStore,
        hooks: HarnessHooks,
    ) -> None:
        self.project_root = project_root
        self.llm = llm
        self.session = session
        self.hooks = hooks

    def select_agent_class(self, question: str) -> type[BaseExplainerAgent]:
        normalized = question.lower()
        if any(term in normalized for term in self.airflow_terms):
            return AirflowExplainerAgent
        if any(term in normalized for term in self.dbt_terms):
            return DbtExplainerAgent
        return PipelineExplainerAgent

    def answer(self, question: str) -> AgentResult:
        agent_class = self.select_agent_class(question)
        agent = agent_class(self.project_root, self.llm, self.session, self.hooks)
        self.hooks.before_turn(self.session.session_id or "unknown", agent.name, question)
        return agent.answer(question)
