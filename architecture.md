# Universal Agentic OS — Canonical Engineering Specification
# Version: 2.0.0 | 2026-07-09
# This document is the ground truth. All implementation must match it exactly.

---

## 1. The Unified Stack & Data Flow Map

### 1.1 Technology Stack (Non-Negotiable)

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| LLM Runtime | Google Gemini Pro 1.5 via Antigravity SDK | latest | Primary inference |
| LLM Adapter | AntigravityAdapter | internal | Provider isolation |
| Tool Protocol | Model Context Protocol | 2025-06-18 | All tool invocations |
| Telemetry | Entire.io | latest CLI | Git-native raw traces |
| Meta DB | Turso / libSQL | latest | Structured meta-state |
| Diff Engine | RFC 6902 JSON Patch | pure Python | Harness config mutations |
| UI Layer | json-render | latest | Generative control plane |
| Framework | Next.js 16 + React 19 | 16.2.9 / 19.2.7 | Dashboard host |
| Language | Python 3.12+ / TypeScript 6.0 | 3.12 / 6.0.3 | Core / Dashboard |
| CI Gate | Git pre-push hook + GitHub Actions | — | Deployment guardrail |

---

### 1.2 End-to-End Data Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│  AGENT RUNTIME (Antigravity SDK via AntigravityAdapter)              │
│                                                                        │
│  1. sync_configuration() → writes .gemini/config                      │
│  2. context_engine.build_context() → ACE bullets injected             │
│  3. execute_task() → agent runs, calls tools via MCP host             │
└────────────────────────┬─────────────────────────────────────────────┘
                         │  Every tool call
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│  MCP HOST LAYER (mcp_host.py)                                         │
│                                                                        │
│  - Validates tool_name against persona allowed_tools.json             │
│  - Routes to correct MCP server via JSON-RPC                          │
│  - Records to mcp_tool_log in Turso                                   │
│  - Detects schema drift, fires schema_drift_events                    │
└────────────────────────┬─────────────────────────────────────────────┘
                         │  On git commit by agent
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│  ENTIRE.IO TELEMETRY LAYER                                            │
│                                                                        │
│  Git hooks fire on commit → Entire bundles:                           │
│    - Full session transcript (prompts + responses)                    │
│    - All tool calls (name, args, result, latency, error)              │
│    - Token usage (prompt / completion / tools)                        │
│    - Session metadata (agent_id, persona_id, timestamps)              │
│                                                                        │
│  Written to: refs/entire/checkpoints/v1/<sha-prefix>/<sha-suffix>.json│
│  Branch: entire/checkpoints/v1 (NEVER touches main)                  │
│  Addressing: git blob objects, content-addressed, immutable           │
└────────────────────────┬─────────────────────────────────────────────┘
                         │  Task completes
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│  HARNESS EVALUATION LAYER                                             │
│                                                                        │
│  entire_parser.parse_checkpoint(git_sha)                              │
│    → CheckpointSession {transcript, tool_calls, token_usage,          │
│                          verifier, metadata}                           │
│                                                                        │
│  verifier_module.verify(artifact_path, test_spec)                     │
│    → {passed: bool, assertions: [...], artifacts: {...}}              │
│    RULE: NO LLM CALLS INSIDE VERIFIERS. Telemetry only.              │
│                                                                        │
│  validator._apply_gates(delta_in, delta_ho, delta_tokens, ...)        │
│    → (status: accepted|shadow|rejected, reason: str)                  │
└────────────────────────┬─────────────────────────────────────────────┘
                         │  Writes to Turso meta-layer
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│  TURSO META-LAYER (SQLite-compatible)                                 │
│                                                                        │
│  Tables (meta-state only — NO raw telemetry):                         │
│    personas                weakness_signatures                        │
│    memories                harness_versions                           │
│    harness_proposals       regression_tests                           │
│    meta_proposals          evaluations                                │
│    mcp_tool_log            mcp_tool_schemas                           │
│    schema_drift_events     system_events                              │
│    knowledge_graph_nodes   knowledge_graph_edges                      │
└────────────────────────┬─────────────────────────────────────────────┘
                         │  API queries
                         ▼
┌──────────────────────────────────────────────────────────────────────┐
│  JSON-RENDER DASHBOARD LAYER                                          │
│                                                                        │
│  dashboard/api/*.ts queries Turso → returns json-render spec          │
│  Spec validated against dashboard/catalog.ts component catalog        │
│  Only whitelisted components and actions can appear in spec           │
│  Human operator sees: personas, weaknesses, proposals,                │
│    metrics, conflicts, schema drift events                            │
│  Human operator can: trigger loops, approve meta-proposals,           │
│    resolve merge conflicts                                            │
└──────────────────────────────────────────────────────────────────────┘
```

### 1.3 json-render Schema Lock

The catalog defines every component and action the AI may emit.
Any spec returned by a dashboard API that references an unlisted
component type is rejected at render time before the browser sees it.
