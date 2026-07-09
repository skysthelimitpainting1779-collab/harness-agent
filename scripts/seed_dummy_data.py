import os
import sys
import time
import json
import uuid

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from harness.db import get_connection

def seed():
    conn = get_connection()
    now = int(time.time())

    # Persona
    persona_id = "persona-" + uuid.uuid4().hex[:8]
    conn.execute(
        "INSERT OR IGNORE INTO personas (id, name, system_prompt_template, created_at) VALUES (?, ?, ?, ?)",
        (persona_id, "frontend_engineer", "You are an expert React dev.", now)
    )

    # MCP Tool Log
    conn.execute(
        "INSERT INTO mcp_tool_log (id, correlation_id, persona_id, tool_name, args, result, duration_ms, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (uuid.uuid4().hex, uuid.uuid4().hex, persona_id, "filesystem.read_file", json.dumps({"path": "/app/page.tsx"}), json.dumps({"content": "hello world"}), 45, now - 1000)
    )

    # System Events
    conn.execute(
        "INSERT INTO system_events (id, event_type, payload, created_at) VALUES (?, ?, ?, ?)",
        (uuid.uuid4().hex, "circuit_breaker_tripped", json.dumps({"reason": "daily_token_budget_exceeded", "persona": "frontend_engineer"}), now - 500)
    )
    conn.execute(
        "INSERT INTO system_events (id, event_type, payload, created_at) VALUES (?, ?, ?, ?)",
        (uuid.uuid4().hex, "improvement_loop_frozen", json.dumps({"persona_id": persona_id, "reason": "consecutive_eval_failures_exceeded"}), now)
    )

    conn.commit()
    print("Database seeded with dummy data.")
    conn.close()

if __name__ == "__main__":
    seed()
