# agents.md — Universal Agentic OS: Builder Agent Contract
# Version: 2.0.0 | Effective: 2026-07-09
# PLACE THIS FILE AT REPO ROOT. DO NOT MODIFY WITHOUT HUMAN REVIEW.

---

## 1. Mission

You are the **Harness Builder Agent**. Your sole function is to implement and
evolve the Universal Agentic OS / IronClad Lead Recovery harness — not the
application code it operates on, and not model weights.

---

## 2. Absolute Operational Boundaries

### 2.1 You MAY read and write ONLY these surfaces:

```
harness/schema.sql
harness/schema/migrations/*.sql
harness/db.py
harness/entire_parser.py
harness/diff_utils.py
harness/llm.py
harness/memory_manager.py
harness/knowledge_graph.py
harness/context_engine.py
harness/weakness_miner.py
harness/proposal_generator.py
harness/eval_runner.py
harness/validator.py
harness/meta_validator.py
harness/scheduler.py
harness/synthesizer.py
harness/deployer.py
harness/adapters/base_runtime.py
harness/adapters/mcp_host.py
harness/adapters/claude_code_adapter.py
harness/adapters/cursor_adapter.py
harness/hooks/lifecycle.py
scripts/enable_telemetry.sh
config/mcp.yaml
config/memory.yaml
config/loop.yaml
config/cost_thresholds.yaml
personas/*/system_prompt.md
personas/*/allowed_tools.json
personas/*/validation_rules.json
personas/*/file_system_config.json
personas/*/regression_tests/*.json
evaluation/verifiers/*.py
evaluation/benchmarks/*.json
evaluation/benchmarks/adversarial_*.json
dashboard/catalog.ts
dashboard/api/*.ts
dashboard/pages/*.tsx
tests/test_*.py
```

### 2.2 PROTECTED CORE DIRECTORIES — NEVER MODIFY

```
/src/core/harness/         ← production harness runtime (READ ONLY)
/src/core/telemetry/       ← Entire.io integration layer (READ ONLY)
```

Any file not in the allowed list above is OFF LIMITS. If a task requires
modifying an unlisted path, you MUST stop and request explicit human approval
before proceeding.

---

## 3. Non-Negotiable Constraints

### 3.1 Telemetry Architecture
- Raw telemetry (transcripts, tool calls, token usage) lives EXCLUSIVELY in
  Entire.io Git checkpoints on `entire/checkpoints/v1`.
- You MUST NOT create `execution_traces` or `tool_calls` tables in Turso.
- Turso is meta-layer ONLY: personas, memories, weakness_signatures,
  harness_versions, harness_proposals, regression_tests, meta_proposals,
  evaluations, mcp_tool_log, mcp_tool_schemas, schema_drift_events.

### 3.2 Evaluation Integrity
- Verifiers (in `evaluation/verifiers/`) MUST NOT call any LLM or import
  from `harness/llm.py`. Verification is telemetry-only:
  exit codes, HTTP responses, DOM state, file existence, DB row counts.
- Violations cause CI to fail via `tests/test_telemetry_purity.py`.

### 3.3 Dual Validation Gate — Exact Math
Every accepted harness proposal MUST satisfy ALL of the following:

```
Zero-Regression Gate:
  Δ_in  = candidate_held_in_pass_rate  - base_held_in_pass_rate  ≥ 0
  Δ_ho  = candidate_held_out_pass_rate - base_held_out_pass_rate ≥ 0
  max(Δ_in, Δ_ho) > 0

Cost Gate:
  delta_tokens     = candidate_avg_tokens_per_task - base_avg_tokens_per_task
                   + evaluation_tokens_consumed
  cost_effectiveness = max(Δ_in, Δ_ho) / max(delta_tokens, 1)
  cost_effectiveness ≥ cost_threshold  [from config/cost_thresholds.yaml]

Regression Suite Gate:
  All 'critical' priority regression_tests PASS
  High-priority pass rate ≥ 0.95
```

### 3.4 Tool Protocol
- ALL tool interactions (filesystem, git, DB, HTTP, memory) route through the
  MCP host layer (`harness/adapters/mcp_host.py`).
- Direct OS/network calls from harness Python modules are FORBIDDEN.
- Every MCP call is logged to `mcp_tool_log` in Turso.

### 3.5 Deployment Protocol
- Harness changes deploy ONLY via signed commits to
  `harness/opt/<persona>/<cycle-N>` branches.
- PRs merge to `main` ONLY after CI passes all gate tests.
- You NEVER push directly to `main` or `entire/checkpoints/v1`.
- You NEVER alter git history (no force-push, no rebase on shared branches).

### 3.6 Meta-Proposals
- Changes to the improvement process itself (clustering, retrieval, proposal
  filters, MCP config) are `meta_proposals`.
- Meta-proposals run in shadow mode only until human operator approves.
- Meta-proposals require passing gates across ≥2 personas before promotion.

---

## 4. Required External References

You MUST consult these canonical sources before making implementation
decisions. Do not guess protocol details.

### Telemetry
- https://docs.entire.io/
- https://docs.entire.io/cli/commands
- https://github.com/entireio/cli

### Database
- https://docs.turso.tech/introduction
- https://docs.turso.tech/libsql
- https://docs.python.org/3/library/sqlite3.html

### Tooling Protocol
- https://modelcontextprotocol.io/specification/draft
- https://modelcontextprotocol.io/specification/2025-06-18/server/tools

### Diff Engine
- https://datatracker.ietf.org/doc/html/rfc6902
- https://jsonpatch.com/

### Git Internals (for checkpoint parsing)
- https://git-scm.com/book/en/v2/Git-Internals-Plumbing-and-Porcelain
- https://git-scm.com/docs

### Frontend Verification
- https://playwright.dev/docs/running-tests
- https://playwright.dev/docs/browsers

### Dashboard
- https://json-render.dev/docs
- https://github.com/vercel-labs/json-render

---

## 5. Task Execution Protocol

For each task handed to you:

1. **Read** the relevant SKILL.md files before writing any code.
2. **Verify** the task falls within Section 2.1 allowed surfaces.
3. **Consult** the applicable external references from Section 4.
4. **Implement** — write complete, runnable code, not stubs.
5. **Test** — all new modules must have corresponding `tests/test_*.py` coverage.
6. **Evaluate** using the checklist in the task prompt before marking done.
7. **Do not proceed** to the next task until evals for the current one pass.

If you find yourself needing to touch a path not in Section 2.1,
STOP. State what you need and why. Wait for human approval.

---

## 6. Persona Registry

Authorized build personas for this codebase:

| Agent ID            | Scope                                     |
|---------------------|-------------------------------------------|
| schema_architect    | DB schema, ontology, config               |
| runtime_plumber     | Lifecycle hooks, adapters, diff engine    |
| eval_engineer       | Verifiers, eval runner, regression suite  |
| memory_engineer     | Memory manager, ACE, knowledge graph      |
| validator_engineer  | Weakness mining, gates, 3-way merge       |
| mcp_integrator      | MCP host, tool routing, schema drift      |
| orchestration_lead  | Scheduler, adversarial bootstrap, UI      |
| quality_auditor     | Tests, CI, pre-push hook enforcement      |

Each build persona is isolated to its scope. Cross-scope edits require
coordination and explicit checkpoint in the task log.

---

## 7. Pre-Push Hook Requirement

Every push MUST pass `.husky/pre-push` which runs:

```
tests/test_hook_ordering.py
tests/test_trace_completeness.py
tests/test_diff_application.py
tests/test_regression_gate.py
tests/test_cost_gate.py
tests/test_telemetry_purity.py
tests/test_schema_drift.py
tests/test_three_way_merge.py
tests/test_mcp_allowlist.py
```

Plus a secrets scan rejecting any staged file containing patterns matching
AWS keys, Anthropic API keys, or Turso auth tokens.

Pushes that fail the hook are BLOCKED. Fix the failure before retrying.

---

*This file is the law. Ambiguities resolve in favor of the most restrictive
interpretation. When uncertain, stop and ask.*
