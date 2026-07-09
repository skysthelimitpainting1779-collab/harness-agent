import time
import json
import subprocess
from typing import Any
import os
import sys
from pathlib import Path
import yaml

from harness.db import db_execute, db_query


class MCPHost:
    """
    Single gateway for all tool invocations.
    No harness module calls OS/network APIs directly.
    """

    def __init__(self, config_path: str = "config/mcp.yaml"):
        with open(config_path) as f:
            self._config = yaml.safe_load(f)
        self._stored_schemas: dict[str, dict] = {}
        self._load_stored_schemas()

    def invoke(
        self,
        tool_name: str,
        args: dict,
        correlation_id: str,
        persona_id: str,
    ) -> dict:
        server, method = tool_name.split(".", 1)
        allowed = self._config["servers"][server]["allowed_methods"]
        if method not in allowed:
            raise PermissionError(
                f"Tool {tool_name} not in allowlist for MCP server {server}"
            )

        t0 = time.monotonic_ns()
        try:
            result = self._dispatch(server, method, args)
            error = None
        except Exception as e:
            result = None
            error = str(e)

        duration_ms = (time.monotonic_ns() - t0) // 1_000_000

        # All tool calls logged — no exceptions
        db_execute(
            """
            INSERT INTO mcp_tool_log
                (id, correlation_id, persona_id, tool_name,
                 args, result, duration_ms, error, created_at)
            VALUES
                (lower(hex(randomblob(16))), ?, ?, ?, json(?),
                 json(?), ?, ?, strftime('%s','now'))
            """,
            [
                correlation_id, persona_id, tool_name,
                json.dumps(args), json.dumps(result),
                duration_ms, error,
            ],
        )

        if error:
            # schema_mismatch signals detected via error pattern
            if "unexpected argument" in error or "missing required" in error:
                self._flag_schema_drift(tool_name, "breaking")
            raise RuntimeError(f"MCP tool {tool_name} failed: {error}")

        return result

    def detect_schema_drift(self) -> list[dict]:
        live = self.get_live_schemas()
        drifts = []
        for tool_name, live_schema in live.items():
            stored = self._stored_schemas.get(tool_name)
            if not stored:
                continue
            drift = self._diff_schemas(stored, live_schema, tool_name)
            if drift:
                drifts.append(drift)
        return drifts

    def _diff_schemas(
        self, stored: dict, live: dict, tool_name: str
    ) -> dict | None:
        stored_required = set(stored.get("required_params", []))
        live_required   = set(live.get("required_params", []))

        new_required    = live_required - stored_required
        removed_methods = set(stored.get("methods", [])) - set(live.get("methods", []))

        if new_required or removed_methods:
            return {
                "tool_name":       tool_name,
                "drift_type":      "breaking",
                "new_required":    list(new_required),
                "removed_methods": list(removed_methods),
            }

        new_optional = (
            set(live.get("optional_params", [])) -
            set(stored.get("optional_params", []))
        )
        if new_optional:
            return {
                "tool_name":    tool_name,
                "drift_type":   "non_breaking",
                "new_optional": list(new_optional),
            }
        return None

    def _flag_schema_drift(self, tool_name: str, drift_type: str) -> None:
        db_execute(
            """
            INSERT INTO schema_drift_events
                (id, tool_name, drift_type, detected_at)
            VALUES
                (lower(hex(randomblob(16))), ?, ?, strftime('%s','now'))
            """,
            [tool_name, drift_type],
        )

    def _load_stored_schemas(self) -> None:
        rows = db_query("SELECT tool_name, schema_json FROM mcp_tool_schemas")
        for row in rows:
            self._stored_schemas[row["tool_name"]] = json.loads(row["schema_json"])

    def get_live_schemas(self) -> dict[str, dict]:
        # In production: call each MCP server's describe/capabilities endpoint.
        # Stub structure for build:
        return {}

    def _dispatch(self, server: str, method: str, args: dict) -> Any:
        # Routes to actual MCP JSON-RPC session per server.
        raise NotImplementedError("Wire to MCP JSON-RPC session per server")

    def run_server(self):
        """
        Runs the upstream MCP server loop reading from sys.stdin and writing to sys.stdout.
        Intercepts and proxies requests to downstream servers.
        """
        persona_id = os.environ.get("HARNESS_PERSONA_ID", "default")
        
        for line in sys.stdin:
            if not line.strip():
                continue
            try:
                request = json.loads(line)
                req_id = request.get("id")
                method = request.get("method")
                params = request.get("params", {})
                
                if method == "tools/list":
                    sys.stdout.write(json.dumps({
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {"tools": []}
                    }) + "\n")
                    sys.stdout.flush()
                
                elif method == "tools/call":
                    tool_name = params.get("name")
                    args = params.get("arguments", {})
                    
                    try:
                        result = self.invoke(
                            tool_name=tool_name,
                            args=args,
                            correlation_id=str(req_id),
                            persona_id=persona_id
                        )
                        response = {
                            "jsonrpc": "2.0",
                            "id": req_id,
                            "result": {"content": [{"type": "text", "text": json.dumps(result)}]}
                        }
                    except PermissionError as e:
                        response = {
                            "jsonrpc": "2.0",
                            "id": req_id,
                            "error": {"code": -32601, "message": str(e)}
                        }
                    except Exception as e:
                        response = {
                            "jsonrpc": "2.0",
                            "id": req_id,
                            "error": {"code": -32603, "message": str(e)}
                        }
                        
                    sys.stdout.write(json.dumps(response) + "\n")
                    sys.stdout.flush()
                else:
                    sys.stdout.write(json.dumps({
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "error": {"code": -32601, "message": f"Method {method} not supported by Harness proxy."}
                    }) + "\n")
                    sys.stdout.flush()
                    
            except json.JSONDecodeError:
                pass


if __name__ == "__main__":
    mcp_host = MCPHost()
    mcp_host.run_server()
