import os
import sys
import uuid
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from harness.circuit_breaker import check_circuit_breakers, CircuitBreakerConfig, CircuitBreakerTripped, record_tokens_burned
from harness.adapters.mcp_host import MCPHost
from harness.db import get_connection

def generate_data():
    conn = get_connection()
    persona_id = "persona-" + uuid.uuid4().hex[:8]
    now = int(time.time())
    
    conn.execute(
        "INSERT OR IGNORE INTO personas (id, name, system_prompt_template, created_at) VALUES (?, ?, ?, ?)",
        (persona_id, "frontend_engineer", "You are an expert React dev.", now)
    )
    conn.commit()

    # Create fake MCP host dispatch
    mcp_host = MCPHost()
    def fake_dispatch(server: str, method: str, args: dict):
        return {"content": "hello world"}
    mcp_host._dispatch = fake_dispatch

    # Run tool
    try:
        mcp_host.invoke("filesystem.read_file", {"path": "/app/page.tsx"}, uuid.uuid4().hex, persona_id)
        print("MCP tool invocation logged.")
    except Exception as e:
        print(f"MCP Error: {e}")

    # Trigger circuit breaker
    config = CircuitBreakerConfig(max_tokens_per_day=5000)
    record_tokens_burned(4000)
    try:
        check_circuit_breakers(config, tokens_about_to_burn=2000)
    except CircuitBreakerTripped as e:
        print(f"Circuit breaker tripped as expected: {e}")
        
    print("Real data generated via harness.")

if __name__ == "__main__":
    generate_data()
