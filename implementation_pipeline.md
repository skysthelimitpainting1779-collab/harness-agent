# implementation_pipeline.md — Task Execution & Verification Pipeline

This document defines the sequential implementation pipeline to build the Self-Improving Agent Harness (Universal Agentic OS) from scratch. Each task includes an isolated developer prompt containing official specification links and a mathematical/logic-based Human Evaluation Assertion to verify correctness.

---

## Task 1 — Implement Meta-Layer Schema and DB Client

### Developer Execution Prompt

```text
You are a Staff Database Engineer implementing the Turso/SQLite meta-layer storage for the Self-Improving Agent Harness.

REFERENCES:
- Turso / libSQL SQLite-compatible schema and connection patterns: [Turso Introduction](https://docs.turso.tech/introduction)
- Python sqlite3 library documentation: https://docs.python.org/3/library/sqlite3.html

TASK:
1. Create `harness/schema.sql` to define the following tables:
   - personas(id TEXT PRIMARY KEY, name TEXT UNIQUE, system_prompt_template TEXT, tool_allowlist JSON, cost_threshold REAL, created_at INTEGER, updated_at INTEGER)
   - memories(id TEXT PRIMARY KEY, persona_id TEXT REFERENCES personas(id), memory_type TEXT CHECK(memory_type IN ('episodic','semantic','procedural','meta')), content TEXT, embedding BLOB, source_task_id TEXT, file_path TEXT, tokens_estimate INTEGER, created_at INTEGER)
   - weakness_signatures(id TEXT PRIMARY KEY, persona_id TEXT REFERENCES personas(id), failure_category TEXT, failure_mechanism TEXT, abstract_mechanism TEXT, severity REAL, occurrence_count INTEGER, first_observed_at INTEGER, last_observed_at INTEGER)
   - harness_versions(id TEXT PRIMARY KEY, persona_id TEXT REFERENCES personas(id), parent_version_id TEXT REFERENCES harness_versions(id), version_number INTEGER, harness_config JSON, is_active INTEGER CHECK(is_active IN (0,1)), created_at INTEGER, held_in_pass_rate REAL, held_out_pass_rate REAL, regression_pass_rate REAL, avg_token_usage INTEGER)
   - harness_proposals(id TEXT PRIMARY KEY, persona_id TEXT REFERENCES personas(id), parent_version_id TEXT REFERENCES harness_versions(id), proposal_type TEXT, proposed_change JSON, rationale TEXT, targeted_weaknesses JSON, delta_in REAL, delta_ho REAL, delta_tokens REAL, cost_effectiveness REAL, regression_failures INTEGER, status TEXT CHECK(status IN ('pending','validated','rejected','shadow','accepted')), created_at INTEGER)
   - regression_tests(id TEXT PRIMARY KEY, persona_id TEXT REFERENCES personas(id), test_name TEXT, verifier_module TEXT, expected_outcome JSON, priority TEXT CHECK(priority IN ('critical','high','medium','low')), is_enabled INTEGER, last_passed_at INTEGER, consecutive_failures INTEGER)
   - meta_proposals(id TEXT PRIMARY KEY, proposed_change JSON, rationale, delta_cross_persona REAL, status TEXT, created_at INTEGER)

2. Create `harness/db.py`:
   - Implement `db_query(sql: str, params: list = None) -> list[dict]` and `db_execute(sql: str, params: list = None) -> None` using the standard Python `sqlite3` library.
   - Enforce `PRAGMA foreign_keys = ON;` on connection creation.
   - Implement `db_initialize_schema()` to execute `schema.sql` if tables are missing and seed a default persona.
```

### Human Agent Evaluation Assertion
Verify schema integrity and database connectivity by running the initialization script and checking the SQLite database:
```bash
python -c "from harness.db import db_initialize_schema, db_query; db_initialize_schema(); print(db_query('PRAGMA foreign_key_list(memories)'))"
```
*Assertion Requirement: The output must show the foreign key constraint pointing to the `personas` table.*

---

## Task 2 — Entire.io Telemetry Integration & Flight Parser

### Developer Execution Prompt

```text
You are a Systems and Telemetry Engineer implementing the git-native flight recorder integration.

REFERENCES:
- Entire.io CLI Telemetry and concepts: [Entire.io CLI Documentation](https://docs.entire.io/cli/commands)
- Git Internal Plumbing & Porcelain: https://git-scm.com/book/en/v2/Git-Internals-Plumbing-and-Porcelain

TASK:
1. Create `scripts/enable_telemetry.sh`:
   - Enforce `set -euo pipefail`.
   - Check that `entire` CLI is available.
   - Run `entire enable` to configure Git-native flight telemetry recording on `entire/checkpoints/v1`.

2. Create `harness/entire_parser.py`:
   - Implement `parse_checkpoint(git_sha: str) -> dict` which queries Git internals using subprocess calls.
   - Run `git show refs/heads/entire/checkpoints/v1:{git_sha}/session.json` (and matching files for `tools.json` and `verifier.json`).
   - Extract and normalize data:
     * transcript: ordered list of messages.
     * tool_calls: list of tool calls with timings and errors.
     * verifier: status outcome and exit status.
     * token_usage: prompt/completion metrics.
   - Raise `CheckpointNotFoundError` if the Git ref cannot be located.
```

### Human Agent Evaluation Assertion
Mock a flight checkpoint directory on the git ref, then invoke the parser:
```bash
git update-ref refs/heads/entire/checkpoints/v1 HEAD
python -c "import harness.entire_parser as ep; ep.parse_checkpoint('HEAD')"
```
*Assertion Requirement: Command must fail with CheckpointNotFoundError or return a valid JSON structure without touching SQLite.*

---

## Task 3 — RFC 6902 JSON Patch Compiler & LLM Wrapper

### Developer Execution Prompt

```text
You are a Core Systems Engineer building the JSON Patch compilation engine and the deterministic LLM client.

REFERENCES:
- RFC 6902 Specification (JSON Patch operations): [RFC 6902 Specification](https://datatracker.ietf.org/doc/html/rfc6902)
- JSON Pointer RFC 6901 navigation details: https://datatracker.ietf.org/doc/html/rfc6901

TASK:
1. Create `harness/diff_utils.py`:
   - Implement a pure Python RFC 6902 compiler.
   - Provide `apply_json_patch(base_doc: dict, patch: list[dict]) -> dict` supporting `add`, `replace`, and `remove`.
   - Handle nested lists and pointers (e.g. `/prompt/instructions/0`). Raise `ValueError` for invalid keys/indices.
   - Ensure the function is pure (does not mutate `base_doc`).

2. Create `harness/llm.py`:
   - Implement `LLMClient` with `eval_call(prompt: str, seed: int = 42) -> tuple[str, int]` which locks temperature to 0.0 for deterministic evaluation.
   - Implement `classify_failure(persona_id: str, task_id: str, session: dict) -> list[dict]` and `suggest_harness_edits(evidence: dict, k: int = 5) -> list[dict]`.
```

### Human Agent Evaluation Assertion
Execute the patch tests and check determinism:
```bash
python -c "from harness.diff_utils import apply_json_patch; doc = {'a': {'b': [1, 2]}}; patch = [{'op': 'replace', 'path': '/a/b/1', 'value': 9}]; print(apply_json_patch(doc, patch))"
```
*Assertion Requirement: The script must output `{'a': {'b': [1, 9]}}` and leave the original `doc` unchanged.*

---

## Task 4 — Memory Manager, Context Engine (ACE) & Knowledge Graph

### Developer Execution Prompt

```text
You are an AI Memory Architect implementing the vector-backed memory layer, context curator, and cross-persona knowledge graph.

REFERENCES:
- Turso / libSQL Vector Similarity & SQL documentation: [Turso Introduction](https://docs.turso.tech/introduction)

TASK:
1. Create `harness/memory_manager.py`:
   - Implement `store_memory(persona_id, memory_type, content, source_task_id, file_path=None, weight=1.0) -> str`.
   - Estimate token counts. If content exceeds token limit, write text to `file_path` and save only a summary in Turso.
   - Implement `get_relevant_memories(persona_id, query_embedding, memory_types, limit) -> list[dict]` using `vector_distance_cos` if embedding is present (and fallback to weight DESC, created_at DESC otherwise).

2. Create `harness/knowledge_graph.py`:
   - Implement a cross-persona dependency router that tracks relationships between personas and shared architectural nodes (e.g. `schema:public.users`, `api:GET /users/{id}`, `infra:turso`).
   - Provide `publish_knowledge_update(node_id: str, summary: str, payload: dict, source_persona_id: str, source_task_id: str) -> None` which inserts updates into a DB graph mapping.
   - Provide `register_persona_dependency(persona_id: str, node_id: str) -> None` to register persona subscriptions.

3. Create `harness/context_engine.py`:
   - Implement `build_context(persona: dict, task: dict) -> list[dict]` to fetch local memories via `memory_manager` plus relevant active subscriptions/updates from the `knowledge_graph`.
   - Deduplicate near-duplicates, sort by weight DESC, recency, then id, and format into structured context bullets.
   - Truncate bullets to fit a strict global token budget.
```

### Human Agent Evaluation Assertion
Verify that memory query retrieval logs accesses:
```bash
python -c "from harness.memory_manager import store_memory, get_relevant_memories; store_memory('fe_eng', 'semantic', 'react testing pattern', None); print(get_relevant_memories('fe_eng', None, ['semantic'], 1)[0]['access_count'])"
```
*Assertion Requirement: Access count must equal 1 after fetching.*

---

## Task 5 — Weakness Miner & Proposal Engine

### Developer Execution Prompt

```text
You are a Machine Learning Platform Engineer writing the weakness signature miner and patch proposer.

REFERENCES:
- Entire.io Git-Native Telemetry format: [Entire.io CLI Documentation](https://docs.entire.io/cli/commands)
- RFC 6902 JSON Patch spec: [RFC 6902 Specification](https://datatracker.ietf.org/doc/html/rfc6902)

TASK:
1. Create `harness/weakness_miner.py`:
   - Query Turso tasks for completed failed tasks.
   - Call `entire_parser.parse_checkpoint(git_sha)` to pull traces.
   - Call `llm.classify_failure(persona_id, task_id, session)` to get the semantic `abstract_mechanism`.
   - Upsert a unique tuple signature: (failure_category, failure_mechanism, abstract_mechanism) into `weakness_signatures`.

2. Create `harness/proposal_generator.py`:
   - Fetch the top unresolved weakness cluster.
   - Feed the active configuration, traces of failures, and examples of positive instances to `llm.suggest_harness_edits()`.
   - Write candidate proposals into the `harness_proposals` table as `pending`.
```

### Human Agent Evaluation Assertion
Query the weakness signatures table:
```bash
python -c "from harness.db import db_query; print(db_query('SELECT failure_category, occurrence_count FROM weakness_signatures'))"
```
*Assertion Requirement: Output must return the aggregated failure count matching the processed checkpoints.*

---

## Task 6 — Evaluation Runner, Validation Gates & 3-Way Merge

### Developer Execution Prompt

```text
You are a Principal QA Engineer implementing the validation gates (Zero-Regression & Cost Gates) and Git-flow three-way merging.

REFERENCES:
- Playwright headless browser automation: https://playwright.dev/docs/running-tests
- RFC 6902 Specification: [RFC 6902 Specification](https://datatracker.ietf.org/doc/html/rfc6902)

TASK:
1. Create `harness/merge_utils.py`:
   - Implement `three_way_merge(base_config: dict, ours_config: dict, theirs_config: dict) -> tuple[dict, dict]`:
     * Given `base` (parent config), `ours` (current active config head), and `theirs` (patch-applied configuration).
     * Resolve paths: If ours has not modified a path but theirs did, apply theirs. If both modified to the same value, apply it.
     * If both modified a path to different values, flag it as a conflict.
     * Return `(candidate_config, conflicts_dict)`.

2. Create `harness/eval_runner.py`:
   - Implement `run_suite(harness_version_id, split) -> dict` returning pass rates and tokens consumed. Enforce strict reproducible parameters (temperature=0).
   - Write test runners that execute verifiers. Verifiers must be telemetry-only (no LLM usage allowed).

3. Create `harness/validator.py`:
   - Implement `validate_proposal(proposal_id: str) -> bool` that:
     * A: Load base (parent), ours (active head), and theirs (patch applied on base).
     * B: Call `three_way_merge(base, ours, theirs)`. If conflicts are found, save them in `harness_proposals.validation_result` and mark status as `shadow`/`pending` for manual review.
     * C: If no conflicts, run held-in evaluation. If delta_in < 0 ➜ Reject.
     * D: Run held-out evaluation. If delta_ho < 0 ➜ Reject.
     * E: Require max(delta_in, delta_ho) > 0.
     * F: Run regressions. If any critical fails or high-priority passes < 95% ➜ Reject.
     * G: Calculate cost effectiveness: max(delta_in, delta_ho) / max(delta_tokens, 1). If < cost_threshold ➜ Reject or demote to shadow.
```

### Human Agent Evaluation Assertion
Execute evaluation validation tests:
```bash
python -m unittest tests.test_regression_gate
```
*Assertion Requirement: Output must show `OK` indicating the gates successfully filter degrading proposals.*

---

## Task 7 — Runtime Adapters & Lifecycles

### Developer Execution Prompt

```text
You are a Systems Architect implementing the BaseRuntimeAdapter, Claude Code compiler, and Cursor rule compile engines.

REFERENCES:
- Anthropic MCP Specification: [MCP Specification](https://modelcontextprotocol.io/specification/draft)
- Model Context Protocol tools: [MCP Specification](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)

TASK:
1. Create `agents/base_runtime.py`:
   - Define `BaseRuntimeAdapter` with `execute_task`, `inject_context`, and `sync_configuration`.
   - Register deterministic hooks (Decide hooks, Transform hooks, Inspect hooks). Run hooks in strict sequence and compute `hook_order_index` monotonically.

2. Create `agents/claude_code_adapter.py`:
   - Write `CLAUDE.md` to disk containing tool whitelists compiled from harness_config.

3. Create `agents/cursor_adapter.py`:
   - Compile rules into `.cursor/rules/*` based on persona policies.
```

### Human Agent Evaluation Assertion
Register hooks and test ordering:
```bash
python -c "from agents.base_runtime import BaseRuntimeAdapter; # Register decide and transform hooks, then assert that the adapter raises error when unwhitelisted tools are called."
```
*Assertion Requirement: Unwhitelisted tools must be blocked immediately by Decide hooks without calling an LLM.*

---

## Task 8 — Dashboard Catalog & json-render Views

### Developer Execution Prompt

```text
You are a Senior Frontend Engineer implementing the Generative UI control dashboard.

REFERENCES:
- json-render docs: [json-render Docs](https://json-render.dev/docs)

TASK:
1. Create `dashboard/catalog.ts` exporting the json-render catalog components (Card, Metric, Table, Button, Tabs, LineChart).
2. Wire backend APIs to return json-render schemas:
   - `dashboard/api/getPersonas.ts`, `getHarnessVersions.ts`, `getWeaknesses.ts`, `getMetrics.ts`.
3. Implement `dashboard/api/postTriggerLoop.ts` to receive payloads from buttons and trigger the `scheduler.run_improvement_cycle(persona_id)`.
```

### Human Agent Evaluation Assertion
Query the getMetrics API and check JSON structure:
```bash
curl -s http://localhost:3000/api/getMetrics | jq '.root.type'
```
*Assertion Requirement: The output must return '"Page"' or a valid json-render layout component name.*

---

## Task 9 — Scheduler, Adversarial Bootstrapping & Git Pre-Push Hook

### Developer Execution Prompt

```text
You are a Staff Systems & Security Engineer implementing the orchestrator scheduler, cold-start red teaming, and Git pre-push validation hooks.

REFERENCES:
- Git Customizing Git Hooks: https://git-scm.com/book/en/v2/Customizing-Git-Git-Hooks
- SQLite / Turso Schema & libSQL: [Turso Introduction](https://docs.turso.tech/introduction)

TASK:
1. Create `evaluation/benchmarks/adversarial_generator.py`:
   - Generate synthetic adversarial tasks stressing system prompt boundaries, tool constraints, and edge case parameters using an LLM evaluator.
   - Save these as `adversarial_tasks.json` under persona benchmark directories.

2. Create `harness/scheduler.py`:
   - Implement `run_improvement_cycle(persona_id: str) -> None`:
     * Query persona state. If persona `bootstrap_status == 'new'`, trigger synthetic red-teaming: execute adversarial tasks, extract weaknesses, and run improvement patches.
     * Promote adversarial failures that reveal key flaws to permanent `regression_tests` in Turso.
     * Run standard optimization loop tasks once bootstrapped.

3. Create Git Pre-Push Hook (`scripts/git_pre_push.sh` / `.git/hooks/pre-push`):
   - Write a shell script that blocks pushes unless:
     * Core tests (`test_hook_ordering.py`, `test_trace_completeness.py`, `test_regression_gate.py`, `test_cost_gate.py`) pass.
     * Staged changes pass secret-scanning checks (no API keys, SQLite paths, or DB passwords staged).
```

### Human Agent Evaluation Assertion
Run the pre-push hook manually in a mock fail state:
```bash
bash scripts/git_pre_push.sh
```
*Assertion Requirement: Script must exit with code 0 on clean repositories and non-zero if validation tests fail or secrets are detected.*
