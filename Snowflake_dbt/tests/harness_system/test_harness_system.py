from __future__ import annotations

import json
from pathlib import Path

import pytest

from harness_system.agents import (
    AirflowExplainerAgent,
    AgentRouter,
    DbtExplainerAgent,
    PipelineExplainerAgent,
)
from harness_system.cli import main
from harness_system.cli import run_ask
from harness_system.config import HarnessConfig
from harness_system.context import ProjectContext
from harness_system.hooks import HarnessHooks
from harness_system.llm import OpenAIResponsesClient
from harness_system.permissions import PermissionDenied, ReadOnlyPermissionPolicy
from harness_system.prompts import PromptParts, assemble_prompt
from harness_system.session import SessionStore


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class FakeLlm:
    def __init__(self) -> None:
        self.config = HarnessConfig(project_root=PROJECT_ROOT, api_key="test", model_nano="nano", model_mini="mini")

    def answer(self, instructions: str, user_input: str, model: str | None = None) -> str:
        return "mocked harness answer"


def test_permission_policy_blocks_env() -> None:
    policy = ReadOnlyPermissionPolicy(PROJECT_ROOT)

    with pytest.raises(PermissionDenied):
        policy.assert_can_read(".env")


def test_permission_policy_blocks_shell_style_actions() -> None:
    policy = ReadOnlyPermissionPolicy(PROJECT_ROOT)

    with pytest.raises(PermissionDenied):
        policy.assert_read_only_action("shell command: docker compose up")


def test_context_discovers_dag_and_dbt_project() -> None:
    context = ProjectContext(PROJECT_ROOT)
    paths = {item.relative_path for item in context.discover_files()}

    assert "dags/e_commerce_snowflake_dbt_dag.py" in paths
    assert "dbt_ecommerce/dbt_project.yml" in paths


def test_agent_router_selects_expected_agent() -> None:
    session = SessionStore(PROJECT_ROOT, session_id="test-router")
    router = AgentRouter(PROJECT_ROOT, FakeLlm(), session, HarnessHooks(PROJECT_ROOT))

    assert router.select_agent_class("Explain the dbt marts") is DbtExplainerAgent
    assert router.select_agent_class("What does the Airflow DAG run?") is AirflowExplainerAgent
    assert router.select_agent_class("What does this pipeline do?") is PipelineExplainerAgent


def test_prompt_assembly_includes_skill_context_and_question() -> None:
    instructions, user_input = assemble_prompt(
        PromptParts(
            skill_name="pipeline_explanation",
            permission_summary="read-only",
            project_context="local context here",
            recent_history="user: previous question",
            question="What does this pipeline do?",
        )
    )

    assert "pipeline_explanation" in instructions
    assert "read-only" in instructions
    assert "local context here" in user_input
    assert "What does this pipeline do?" in user_input


def test_session_persistence_writes_jsonl(tmp_path: Path) -> None:
    session = SessionStore(tmp_path, session_id="test-session")
    session.append("user", "hello")
    session.append("assistant", "world", agent="PipelineExplainerAgent")

    lines = session.session_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["type"] == "user"
    assert "PipelineExplainerAgent" in session.recent_history()


def test_cli_inspect_works_without_openai(capsys: pytest.CaptureFixture[str]) -> None:
    result = main(["inspect"])

    output = capsys.readouterr().out
    assert result == 0
    assert "Harness-visible project files" in output
    assert "dbt_project.yml" in output


def test_cli_ask_runs_with_mocked_llm(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test")

    def fake_answer(self, instructions: str, user_input: str, model: str | None = None) -> str:
        return "mocked cli answer"

    monkeypatch.setattr("harness_system.llm.OpenAIResponsesClient.answer", fake_answer)

    result = main(["ask", "Explain this pipeline"])

    output = capsys.readouterr().out
    assert result == 0
    assert "PipelineExplainerAgent" in output
    assert "mocked cli answer" in output


def test_cli_ask_without_api_key_returns_clear_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    config = HarnessConfig(project_root=PROJECT_ROOT, api_key=None, model_nano="nano", model_mini="mini")
    result = run_ask("Explain this pipeline", config)

    captured = capsys.readouterr()
    assert result == 1
    assert "OPENAI_API_KEY is not set" in captured.err


def test_config_loads_api_key_from_local_dotenv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "OPENAI_API_KEY=from-dotenv\nGPT_MODEL_NANO=dotenv-nano\nGPT_MODEL_MINI=dotenv-mini\n",
        encoding="utf-8",
    )

    config = HarnessConfig.from_env(tmp_path)

    assert config.api_key == "from-dotenv"
    assert config.model_nano == "dotenv-nano"
    assert config.model_mini == "dotenv-mini"


def test_environment_overrides_local_dotenv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / ".env").write_text("OPENAI_API_KEY=from-dotenv\n", encoding="utf-8")
    monkeypatch.setenv("OPENAI_API_KEY", "from-environment")

    config = HarnessConfig.from_env(tmp_path)

    assert config.api_key == "from-environment"


def test_llm_uses_responses_api_when_available() -> None:
    class FakeResponses:
        def create(self, **kwargs: object) -> object:
            return type("Response", (), {"output_text": "responses answer"})()

    class FakeClient:
        responses = FakeResponses()

    config = HarnessConfig(project_root=PROJECT_ROOT, api_key="test", model_nano="nano", model_mini="mini")
    llm = OpenAIResponsesClient(config)

    assert llm.answer_with_client(FakeClient(), "instructions", "input") == "responses answer"


def test_llm_falls_back_to_chat_completions_when_responses_missing() -> None:
    class FakeChatCompletions:
        def create(self, **kwargs: object) -> object:
            message = type("Message", (), {"content": "chat answer"})()
            choice = type("Choice", (), {"message": message})()
            return type("Response", (), {"choices": [choice]})()

    class FakeChat:
        completions = FakeChatCompletions()

    class FakeClient:
        chat = FakeChat()

    config = HarnessConfig(project_root=PROJECT_ROOT, api_key="test", model_nano="nano", model_mini="mini")
    llm = OpenAIResponsesClient(config)

    assert llm.answer_with_client(FakeClient(), "instructions", "input") == "chat answer"
