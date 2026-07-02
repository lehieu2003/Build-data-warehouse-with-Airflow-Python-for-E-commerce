from __future__ import annotations

import argparse
import sys

from .agents import AgentRouter
from .config import HarnessConfig
from .context import ProjectContext
from .hooks import HarnessHooks
from .llm import OpenAIResponsesClient
from .session import SessionStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Read-only Harness System for Snowflake_dbt.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ask = subparsers.add_parser("ask", help="Ask one question and exit.")
    ask.add_argument("question", help="Question to ask about the local pipeline.")

    subparsers.add_parser("chat", help="Start an interactive harness session.")
    subparsers.add_parser("inspect", help="Print discovered read-only project context.")
    subparsers.add_parser("sessions", help="List saved harness sessions.")
    return parser


def create_router(config: HarnessConfig, session: SessionStore, hooks: HarnessHooks) -> AgentRouter:
    return AgentRouter(
        project_root=config.project_root,
        llm=OpenAIResponsesClient(config),
        session=session,
        hooks=hooks,
    )


def run_ask(question: str, config: HarnessConfig) -> int:
    session = SessionStore(config.project_root)
    hooks = HarnessHooks(config.project_root)
    router = create_router(config, session, hooks)
    try:
        config.require_api_key()
        session.append("user", question)
        result = router.answer(question)
        session.append("assistant", result.answer, agent=result.agent_name)
        print(f"[{result.agent_name}]")
        print(result.answer)
        return 0
    except Exception as exc:
        hooks.on_error(exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def run_chat(config: HarnessConfig) -> int:
    session = SessionStore(config.project_root)
    hooks = HarnessHooks(config.project_root)
    router = create_router(config, session, hooks)
    try:
        config.require_api_key()
        print(f"Harness session: {session.session_id}")
        while True:
            question = input("harness> ").strip()
            if question.lower() in {"exit", "quit"}:
                return 0
            if not question:
                continue
            session.append("user", question)
            result = router.answer(question)
            session.append("assistant", result.answer, agent=result.agent_name)
            print(f"[{result.agent_name}]")
            print(result.answer)
    except KeyboardInterrupt:
        print()
        return 0
    except Exception as exc:
        hooks.on_error(exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def run_inspect(config: HarnessConfig) -> int:
    print(ProjectContext(config.project_root).inspect_summary())
    return 0


def run_sessions(config: HarnessConfig) -> int:
    sessions = SessionStore.list_sessions(config.project_root)
    if not sessions:
        print("No harness sessions found.")
        return 0
    for session_id in sessions:
        print(session_id)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = HarnessConfig.from_env()

    if args.command == "inspect":
        return run_inspect(config)
    if args.command == "sessions":
        return run_sessions(config)
    if args.command == "ask":
        return run_ask(args.question, config)
    if args.command == "chat":
        return run_chat(config)
    parser.error(f"Unknown command: {args.command}")
    return 2
