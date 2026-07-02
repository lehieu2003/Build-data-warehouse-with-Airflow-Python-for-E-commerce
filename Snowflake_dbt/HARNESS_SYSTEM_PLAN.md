# Harness System Implementation Plan

## Summary

Build a read-only Python CLI Harness System inside `Snowflake_dbt` that explains the existing Airflow + Snowflake + dbt pipeline. The system demonstrates 9 components: while loop, context management, skills & tools, sub-agents, built-in skills, session persistence, prompt assembly, lifecycle hooks, and permissions.

The first version does not run Airflow, dbt, Snowflake, Docker, or shell commands. It only inspects approved project files and answers questions using OpenAI.

## Step-by-Step Plan

### Step 1: Add Project Structure

Create a new harness package:

```text
Snowflake_dbt/
  harness.py
  harness_system/
    __init__.py
    agents.py
    cli.py
    config.py
    context.py
    hooks.py
    llm.py
    permissions.py
    prompts.py
    session.py
    tools.py
```

### Step 2: Add Environment Configuration

Add these variables to `Snowflake_dbt/.env.example`:

```text
OPENAI_API_KEY=
GPT_MODEL_NANO=gpt-4.1-nano
GPT_MODEL_MINI=gpt-4.1-mini
```

`GPT_MODEL_MINI` is the default answer model. `GPT_MODEL_NANO` is reserved for cheaper routing and summarization.

### Step 3: Add Dependency

Add the OpenAI Python SDK to `Snowflake_dbt/requirements.txt`:

```text
openai
```

Use the Responses API through `client.responses.create(...)`.

### Step 4: Implement Permissions

Create a central read-only permission policy.

Allowed actions:

- List files inside `Snowflake_dbt`.
- Read approved text files.
- Search approved project files.
- Summarize dbt models and DAG structure.

Blocked actions:

- Shell execution.
- Docker commands.
- Airflow DAG triggers.
- dbt runs.
- Snowflake/MySQL connections.
- File writes from harness tools.
- Reading `.env` secrets.

### Step 5: Implement Context Management

Discover and summarize:

- `README.md`
- `dags/e_commerce_snowflake_dbt_dag.py`
- `plugins/snowflake_raw_loader.py`
- `dbt_ecommerce/dbt_project.yml`
- `dbt_ecommerce/models/sources.yml`
- `dbt_ecommerce/models/marts/schema.yml`
- dbt SQL files under `models/staging` and `models/marts`

Avoid `.env`, logs, dbt `target`, credentials, and large generated files.

### Step 6: Implement Tools

Create read-only tools:

- `list_project_files()`
- `read_file_excerpt(path, max_chars)`
- `search_project(query)`
- `summarize_dbt_models()`
- `summarize_airflow_dag()`

Each tool checks permissions before running.

### Step 7: Implement Built-In Skills

Add built-in skill prompts:

- `pipeline_explanation`
- `dbt_model_explanation`
- `airflow_explanation`
- `troubleshooting`
- `lineage_explanation`

### Step 8: Implement Sub-Agents

Add lightweight specialist agents:

- `PipelineExplainerAgent`
- `DbtExplainerAgent`
- `AirflowExplainerAgent`

Route dbt/model/mart/staging/fact/dim questions to the dbt agent, Airflow/DAG/task/scheduler/connection questions to the Airflow agent, and everything else to the pipeline agent.

### Step 9: Implement Prompt Assembly

For every question, assemble:

```text
System instructions
+ selected built-in skill
+ permission policy summary
+ selected project context
+ recent session history
+ current user question
```

The prompt must avoid inventing runtime status and must never expose secrets.

### Step 10: Implement Session Persistence

Store sessions under:

```text
Snowflake_dbt/.harness/sessions/
```

Use JSONL records for user and assistant turns.

### Step 11: Implement Lifecycle Hooks

Store logs under:

```text
Snowflake_dbt/.harness/logs/harness.log
```

Hooks:

- `before_turn`
- `after_tool`
- `after_model`
- `on_error`

### Step 12: Implement CLI Commands

Support:

```powershell
python harness.py inspect
python harness.py ask "What does this pipeline do?"
python harness.py chat
python harness.py sessions
```

The interactive loop uses `harness> ` and exits on `exit`, `quit`, or Ctrl+C.

### Step 13: Add Tests

Add tests under:

```text
Snowflake_dbt/tests/harness_system/
```

Tests cover permissions, context discovery, agent routing, prompt assembly, session persistence, CLI inspect, and CLI ask with a mocked LLM client.

### Step 14: Update README

Add setup, required env vars, commands, safety limits, and example questions to `Snowflake_dbt/README.md`.

## Test Plan

Run:

```powershell
python -m pytest Snowflake_dbt/tests/harness_system
```

Manual smoke checks:

```powershell
cd Snowflake_dbt
python harness.py inspect
python harness.py ask "Explain this pipeline"
python harness.py chat
```

Expected results:

- `inspect` works without OpenAI.
- `ask` requires `OPENAI_API_KEY`.
- `chat` starts a loop and saves session history.
- No command mutates the Airflow/dbt/Snowflake pipeline.

## Assumptions

- The harness is educational and read-only in v1.
- It lives beside the existing Snowflake/dbt pipeline, not inside the Airflow DAG.
- The first version uses OpenAI directly, not LangChain or a separate agent framework.
- `GPT_MODEL_MINI` is the default model.
- `GPT_MODEL_NANO` is reserved for routing and summarization.
- Runtime operations can be added later behind explicit permission approval.
