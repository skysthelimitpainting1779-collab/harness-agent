# Universal Agentic OS (Self-Improving Harness)

A secure, autonomous, self-improving meta-scaffolding for AI coding agents (AntiGravity, Cursor, Claude Code).

## Overview
This harness operates as a deterministic shell around your AI agents. It intercepts their actions via the Model Context Protocol (MCP), measures their telemetry against a Turso/SQLite database, and automatically executes self-correction loops when agents fail. It allows you to build agents that get continuously smarter on a specific codebase without mutating their underlying LLM weights.

## Key Features
- **Git-Native Telemetry**: Uses Entire.io flight recorders to capture agent session states natively in git blobs.
- **Zero-Regression Gates**: Updates to agent rules must mathematically prove they increase pass rates and don't introduce regressions before being merged via strict RFC 6902 JSON Patches.
- **MCP Proxy Interception**: Fully supports acting as an upstream MCP server to natively block unwhitelisted tools and enforce rigid security boundaries.
- **Adversarial Red-Teaming**: Automatically self-bootstraps by generating synthetic tasks that stress-test system prompts before you ever start coding.
- **Generative UI Dashboard**: Includes a Next.js `json-render` compatible dashboard for human-in-the-loop oversight.

## Setup & Installation

```bash
# 1. Initialize the SQLite/Turso meta-database
python -c "from harness.db import db_initialize_schema; db_initialize_schema()"

# 2. Enable Entire.io telemetry on the repository
bash scripts/enable_telemetry.sh

# 3. Setup Pre-push security hooks
chmod +x scripts/git_pre_push.sh
ln -sf ../../scripts/git_pre_push.sh .git/hooks/pre-push
```

## Connecting your IDE
To force your local AI environment to obey the Harness rules, wire it up as an upstream MCP Proxy. Add this to your IDE's MCP configuration:

```json
{
  "mcpServers": {
    "harness-proxy": {
      "command": "python",
      "args": ["-m", "harness.adapters.mcp_host"]
    }
  }
}
```

## Running the Improvement Loop
Whenever your AI agent fails a task, struggles with a bug, or finishes a session, trigger the orchestrator:
```bash
python -m harness.scheduler
```
The harness will automatically extract weaknesses, propose JSON patch config changes, run regression validations, and automatically rewrite your environment rules to ensure the agent never makes the same mistake twice.
