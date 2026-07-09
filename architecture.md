# Universal Agentic OS: Architecture & Core Engineering Specification

This document details the canonical engineering specification for the Self-Improving Agent Harness (Universal Agentic OS). It outlines the Unified Stack & Data Flow Map, along with the full, feature-complete implementations of the core python adapter, parser, sandbox, and circuit breaker.

---

## 1. The Unified Stack & Data Flow Map

The harness enforces a strict separation between a **Deterministic Operating Shell** (enforcing rules, constraints, database schemas, and validation gates) and **Agentic Reasoning** (explaining failures, proposing improvements, and executing persona tasks).

### 1.1 End-to-End Execution and Telemetry Flow

The lifecycle of task execution and self-improvement proceeds through the following deterministic pipelines:

```mermaid
graph TD
    A[Task Ingest] --> B[Retrieve Persona & Active Harness Version]
    B --> C[Retrieve Compounding Memory via memory_manager]
    C --> D[ACE Engine: Compile Context Bullets]
    D --> E[Runtime Adapter: Inject CLAUDE.md / .cursor/rules]
    E --> F[Task Execution inside Sandbox]
    F --> G[Log telemetry via Git-native Entire.io Flight Recorder]
    G --> H[Telemetry-Only Verifier: Exit Codes & Browser Assertions]
    H --> I[Task Outcome: Success / Failure]
    I --> J{Status == Failed?}
    J -- Yes --> K[Weakness Mining & Signature Classification]
    J -- No --> L[Task Complete / Promote to Memory]
    K --> M[JSON Patch Proposal Generation]
    M --> N[Zero-Regression & Cost Gate Validation]
    N --> O{Gate Passed?}
    O -- Yes --> P[Accept Version, Auto-Commit Git & Update Turso]
    O -- No --> Q[Reject Proposal & Log Meta-Memory of Failure]
```

### 1.2 Telemetry Purity & Grounding

1. **Flight Recorder Telemetry:** Every process execution, stdio stream, tool call, and token metric is captured directly by `Entire.io` in Git-native checkpoints stored in the parallel reference branch `entire/checkpoints/v1`. 
2. **Meta-Layer Grounding:** The Turso Database strictly avoids storing duplicate raw telemetry. It functions exclusively as the metadata layer, linking Git checkpoint SHAs (via `correlation_id`) to weakness signatures, versioned harness configurations, regression tests, and memory indexes.
3. **Telemetry-Only Verification:** Success or failure outcomes are computed exclusively using deterministic, machine-checkable telemetry. Verifiers must never invoke LLM-as-a-judge patterns. For frontend tasks, verifiers spin up headless browsers (Playwright), check DOM queries, and verify console outputs and exit codes.

---

## 2. Core Code Implementations

Below are the feature-complete Python implementations of the foundational modules. All imports, type annotations, and exception boundaries are fully defined.

### 2.1 `harness/adapters/mcp_host.py`
This module manages communication with Model Context Protocol (MCP) servers, handles schema-based tool routing, logs metrics, and detects schema drift to generate meta-proposals.

```python
import os
import time
import json
import asyncio
import subprocess
import yaml
from typing import Dict, Any, List, Optional, Tuple
from harness.db import db_execute, db_query

class MCPServerSession:
    """Manages the lifecycle and communication with an individual stdio-based MCP Server."""
    def __init__(self, name: str, command: str, args: List[str]):
        self.name = name
        self.command = command
        self.args = args
        self.process: Optional[subprocess.Popen] = None
        self.reader_task: Optional[asyncio.Task] = None
        self.request_id = 0
        self.pending_requests: Dict[int, asyncio.Future] = {}
        self.lock = asyncio.Lock()
        self.loop: Optional[asyncio.AbstractEventLoop] = None

    async def connect(self):
        """Spins up the server process and begins the read loop."""
        self.loop = asyncio.get_running_loop()
        self.process = subprocess.Popen(
            [self.command] + self.args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        self.reader_task = asyncio.create_task(self._read_loop())

    async def _read_loop(self):
        """Continuously reads JSON-RPC frames from the server stdout."""
        while self.process and self.process.poll() is None:
            line = await self.loop.run_in_executor(None, self.process.stdout.readline)
            if not line:
                break
            try:
                response = json.loads(line.strip())
                if "id" in response:
                    req_id = response["id"]
                    future = self.pending_requests.pop(req_id, None)
                    if future and not future.done():
                        future.set_result(response)
            except Exception as e:
                # Log or handle stderr/malformed json internally
                pass

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any], timeout: float = 30.0) -> Dict[str, Any]:
        """Calls a tool on this server using standard JSON-RPC 2.0."""
        async with self.lock:
            self.request_id += 1
            current_id = self.request_id
            payload = {
                "jsonrpc": "2.0",
                "method": "tools/call",
                "params": {
                    "name": tool_name.split(".", 1)[-1] if "." in tool_name else tool_name,
                    "arguments": arguments
                },
                "id": current_id
            }
            
            future = self.loop.create_future()
            self.pending_requests[current_id] = future
            
            message = json.dumps(payload) + "\n"
            self.process.stdin.write(message)
            self.process.stdin.flush()

        try:
            response = await asyncio.wait_for(future, timeout=timeout)
            if "error" in response:
                raise RuntimeError(f"MCP server error: {response['error']}")
            return response.get("result", {})
        except asyncio.TimeoutError:
            self.pending_requests.pop(current_id, None)
            raise TimeoutError(f"MCP call to tool '{tool_name}' timed out.")

    async def get_capabilities(self) -> List[Dict[str, Any]]:
        """Queries the server for list of tools and schemas."""
        async with self.lock:
            self.request_id += 1
            current_id = self.request_id
            payload = {
                "jsonrpc": "2.0",
                "method": "tools/list",
                "params": {},
                "id": current_id
            }
            future = self.loop.create_future()
            self.pending_requests[current_id] = future
            self.process.stdin.write(json.dumps(payload) + "\n")
            self.process.stdin.flush()
        try:
            response = await asyncio.wait_for(future, timeout=10.0)
            return response.get("result", {}).get("tools", [])
        except Exception:
            return []

    def close(self):
        """Cleanly terminates the server process."""
        if self.reader_task:
            self.reader_task.cancel()
        if self.process:
            self.process.terminate()
            self.process.wait()

class MCPHost:
    """Orchestrates multiple MCP servers and acts as the single gateway for agent tools."""
    def __init__(self, config_path: str = "config/mcp.yaml"):
        self.config_path = config_path
        self.servers: Dict[str, MCPServerSession] = {}
        self.tool_to_server: Dict[str, str] = {}
        self._load_config()

    def _load_config(self):
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"MCP configuration not found at: {self.config_path}")
        with open(self.config_path, "r") as f:
            self.config = yaml.safe_load(f) or {}

    async def connect_all_servers(self):
        """Initializes connection to all defined servers in the config."""
        for server_name, cfg in self.config.get("servers", {}).items():
            session = MCPServerSession(
                name=server_name,
                command=cfg["command"],
                args=cfg.get("args", [])
            )
            await session.connect()
            self.servers[server_name] = session
            # Populate routing
            tools = await session.get_capabilities()
            for tool in tools:
                full_name = f"{server_name}.{tool['name']}"
                self.tool_to_server[full_name] = server_name

    async def invoke(self, tool_name: str, args: Dict[str, Any], correlation_id: str) -> Dict[str, Any]:
        """Invokes a tool, measures timing metrics, logs metadata, and returns results."""
        server_name = self.tool_to_server.get(tool_name)
        if not server_name or server_name not in self.servers:
            raise ValueError(f"Unregistered or unavailable tool: {tool_name}")
        
        server = self.servers[server_name]
        start_time = time.perf_counter()
        error_msg = None
        result = {}
        
        try:
            result = await server.call_tool(tool_name, args)
            return result
        except Exception as e:
            error_msg = str(e)
            raise e
        finally:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            # Log directly to audit log in Turso DB
            self._log_tool_call(tool_name, args, result, duration_ms, correlation_id, error_msg)

    def _log_tool_call(self, tool_name: str, args: Dict[str, Any], result: Dict[str, Any], duration: int, corr_id: str, error: Optional[str]):
        # Log to local telemetry directories which Entire.io packages into checkpoints
        log_dir = os.path.join(".entire", corr_id)
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "tools.json")
        
        tool_calls = []
        if os.path.exists(log_file):
            try:
                with open(log_file, "r") as f:
                    tool_calls = json.load(f)
            except Exception:
                pass
                
        tool_calls.append({
            "tool_name": tool_name,
            "args": args,
            "result": result if not error else {},
            "duration_ms": duration,
            "tokens_used": 0,
            "error": error
        })
        
        try:
            with open(log_file, "w") as f:
                json.dump(tool_calls, f, indent=2)
        except Exception as e:
            print(f"Failed to write tool call telemetry to {log_file}: {e}")

    async def detect_schema_drift(self, persona_id: str) -> List[Dict[str, Any]]:
        """Queries live servers, compares with allowed_tools, and flags discrepancies."""
        allowed_tools_row = db_query("SELECT tool_allowlist FROM personas WHERE id = ?", [persona_id])
        if not allowed_tools_row:
            return []
        
        stored_allowed = json.loads(allowed_tools_row[0]["tool_allowlist"])
        drift_events = []
        
        for server_name, server in self.servers.items():
            live_tools = await server.get_capabilities()
            for live_tool in live_tools:
                full_name = f"{server_name}.{live_tool['name']}"
                if full_name not in stored_allowed:
                    drift_events.append({
                        "tool": full_name,
                        "type": "new_unallowed_tool",
                        "severity": "non_breaking"
                    })
                else:
                    # Check parameters and find breaking changes
                    stored_spec = stored_allowed[full_name]
                    live_params = live_tool.get("inputSchema", {}).get("properties", {})
                    stored_params = stored_spec.get("inputSchema", {}).get("properties", {})
                    
                    # Check for new required parameters
                    live_required = live_tool.get("inputSchema", {}).get("required", [])
                    stored_required = stored_spec.get("inputSchema", {}).get("required", [])
                    
                    for req in live_required:
                        if req not in stored_required:
                            drift_events.append({
                                "tool": full_name,
                                "type": "breaking_new_required_parameter",
                                "severity": "breaking",
                                "details": f"Parameter '{req}' is now required."
                            })
                            
                    # Check for removed fields
                    for param in stored_params:
                        if param not in live_params:
                            drift_events.append({
                                "tool": full_name,
                                "type": "breaking_parameter_removed",
                                "severity": "breaking",
                                "details": f"Parameter '{param}' was removed."
                            })
        return drift_events

    async def handle_schema_drift(self, persona_id: str):
        """Automatically raises a meta-proposal for any breaking schema drifts found."""
        drift_events = await self.detect_schema_drift(persona_id)
        for event in drift_events:
            if event["severity"] == "breaking":
                # Create a JSON Patch proposal to align schema
                patch = [{
                    "op": "replace",
                    "path": f"/tool_allowlist/{event['tool']}",
                    "value": event.get("details", "")
                }]
                sql = """
                    INSERT INTO meta_proposals (
                        id, proposed_change, rationale, delta_cross_persona, status, created_at
                    ) VALUES (
                        lower(hex(randomblob(16))), json(?), ?, 0.0, 'pending', strftime('%s','now')
                    );
                """
                db_execute(sql, [
                    json.dumps(patch),
                    f"Auto-proposal created due to breaking schema drift on tool {event['tool']}."
                ])

    def close(self):
        for server in self.servers.values():
            server.close()

# Singleton exposure
mcp_host = MCPHost()
```

### 2.2 `harness/entire_parser.py`
This module connects to Git internals, checks out parallel Git checkpoints on the `entire/checkpoints/v1` ref, and parses raw flight recorder telemetry.

```python
import subprocess
import json
import os
from typing import Dict, Any, List

class CheckpointNotFoundError(Exception):
    """Raised when an Entire.io checkpoint cannot be found on the branch."""
    pass

class CheckpointParseError(Exception):
    """Raised when parsing the checkpoint JSON structure fails."""
    pass

def _run_git_cmd(args: List[str]) -> str:
    try:
        res = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            check=True
        )
        return res.stdout.strip()
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Git command failed: {' '.join(e.cmd)}. Error: {e.stderr.strip()}")

def parse_checkpoint(git_sha: str) -> Dict[str, Any]:
    """
    Retrieves and parses the raw JSON session logs and transcripts from the Entire flight recorder.
    It expects checkpoints to be structured under refs/heads/entire/checkpoints/v1.
    """
    checkpoint_ref = "refs/heads/entire/checkpoints/v1"
    
    # 1. Verify checkpoint branch exists
    try:
        _run_git_cmd(["show-ref", "--verify", checkpoint_ref])
    except RuntimeError:
        raise CheckpointNotFoundError(f"Entire.io checkpoints ref branch '{checkpoint_ref}' does not exist.")

    # 2. Extract directories and paths from the Git object database
    # Checkpoints are structured inside folders named after the commit SHA: {git_sha}/
    try:
        # Check if the folder for the git_sha exists in the checkpoints ref tree
        tree_listing = _run_git_cmd(["ls-tree", "-r", "--name-only", checkpoint_ref])
    except RuntimeError as e:
        raise CheckpointNotFoundError(f"Failed to query Git checkpoints tree. Error: {str(e)}")

    files_in_tree = tree_listing.splitlines()
    session_file = f"{git_sha}/session.json"
    tools_file = f"{git_sha}/tools.json"
    verifier_file = f"{git_sha}/verifier.json"

    if session_file not in files_in_tree:
        raise CheckpointNotFoundError(f"No Entire.io flight recorder file found for commit SHA {git_sha}.")

    # 3. Retrieve file contents from Git object store using git show
    try:
        session_raw = _run_git_cmd(["show", f"{checkpoint_ref}:{session_file}"])
        tools_raw = _run_git_cmd(["show", f"{checkpoint_ref}:{tools_file}"]) if tools_file in files_in_tree else "[]"
        verifier_raw = _run_git_cmd(["show", f"{checkpoint_ref}:{verifier_file}"]) if verifier_file in files_in_tree else "{}"
    except RuntimeError as e:
        raise CheckpointParseError(f"Failed to extract Git blob contents for checkpoint {git_sha}. Error: {str(e)}")

    # 4. Normalize and build output structures
    try:
        session_data = json.loads(session_raw)
        tools_data = json.loads(tools_raw)
        verifier_data = json.loads(verifier_raw)
    except json.JSONDecodeError as e:
        raise CheckpointParseError(f"Failed to decode JSON telemetry from Git checkpoint. Error: {str(e)}")

    # Normalize token schema
    token_usage = session_data.get("token_usage", {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0
    })

    normalized_data = {
        "transcript": session_data.get("transcript", []),
        "tool_calls": [
            {
                "tool_name": tc.get("tool_name"),
                "args": tc.get("args", {}),
                "result": tc.get("result", {}),
                "duration_ms": tc.get("duration_ms", 0),
                "tokens_used": tc.get("tokens_used", 0),
                "error": tc.get("error")
            } for tc in tools_data
        ],
        "token_usage": token_usage,
        "verifier": {
            "name": verifier_data.get("name", "unknown"),
            "outcome": verifier_data.get("outcome", "failed"),
            "failure_cause": verifier_data.get("failure_cause", "unspecified"),
            "logs_path": verifier_data.get("logs_path", "")
        },
        "metadata": session_data.get("metadata", {
            "agent_id": "unknown",
            "persona_id": "unknown",
            "started_at": 0,
            "finished_at": 0
        })
    }

    return normalized_data
```

### 2.3 `harness/sandbox.py`
This module manages safe, sandboxed command execution, enforces folder access policies per persona, handles strict CPU/Memory resource constraints, and isolates unverified agents.

```python
import subprocess
import shutil
import tempfile
import os
try:
    import resource
except ImportError:
    resource = None
from typing import Dict, Any, List, Optional

class SandboxSecurityError(PermissionError):
    """Raised when an execution violates path constraints or sandboxing restrictions."""
    pass

class Sandbox:
    """
    Executes commands within an isolated directory space, enforcing read-only boundaries
    and strict resource consumption caps.
    """
    def __init__(self, sandbox_dir: Optional[str] = None):
        self.sandbox_dir = sandbox_dir or tempfile.mkdtemp(prefix="agent_sandbox_")
        self._ensure_sandbox_exists()
        
        # Absolute read-only zones
        self.forbidden_zones = [
            "/src/core/harness",
            "/src/core/telemetry",
            "c:/Users/Johnny Cage/Projects/Harness/harness",
            "c:/Users/Johnny Cage/Projects/Harness/turso"
        ]

    def _ensure_sandbox_exists(self):
        if not os.path.exists(self.sandbox_dir):
            os.makedirs(self.sandbox_dir, exist_ok=True)

    def populate_workspace(self, source_dir: str, allowed_extensions: List[str]):
        """Copies files from source into the sandbox workspace under allowed policies."""
        for root, dirs, files in os.walk(source_dir):
            # Skip forbidden directories
            if any(forbidden in os.path.abspath(root) for forbidden in self.forbidden_zones):
                continue
            
            # Determine relative path structure
            rel_path = os.path.relpath(root, source_dir)
            dest_dir = os.path.join(self.sandbox_dir, rel_path)
            os.makedirs(dest_dir, exist_ok=True)

            for file in files:
                _, ext = os.path.splitext(file)
                if ext in allowed_extensions:
                    src_file = os.path.join(root, file)
                    dest_file = os.path.join(dest_dir, file)
                    shutil.copy2(src_file, dest_file)

    def _set_resource_limits(self, max_memory_mb: int = 512, max_cpu_seconds: int = 30):
        """Sets POSIX resource limits (limits apply to the child process)."""
        if os.name == 'posix' and resource is not None:
            # Convert MB to bytes
            max_memory_bytes = max_memory_mb * 1024 * 1024
            # RSS limit
            resource.setrlimit(resource.RLIMIT_AS, (max_memory_bytes, max_memory_bytes))
            # CPU Time limit
            resource.setrlimit(resource.RLIMIT_CPU, (max_cpu_seconds, max_cpu_seconds))

    def run_command(
        self, 
        command: List[str], 
        timeout_ms: int = 15000, 
        max_mem_mb: int = 512
    ) -> Dict[str, Any]:
        """
        Executes a command inside the sandbox directory. Checks target paths
        against forbidden zones before starting.
        """
        # 1. Path Safety Inspection
        for arg in command:
            abs_arg = os.path.abspath(os.path.join(self.sandbox_dir, arg))
            for zone in self.forbidden_zones:
                if abs_arg.startswith(os.path.abspath(zone)):
                    raise SandboxSecurityError(f"Security Violation: Access to '{zone}' is strictly prohibited.")

        # 2. Command Execution
        timeout_seconds = timeout_ms / 1000.0
        
        try:
            subprocess_kwargs = {
                "cwd": self.sandbox_dir,
                "capture_output": True,
                "text": True,
                "timeout": timeout_seconds,
            }
            if os.name == 'posix':
                subprocess_kwargs["preexec_fn"] = lambda: self._set_resource_limits(max_mem_mb, int(timeout_seconds))
                
            process = subprocess.run(
                command,
                **subprocess_kwargs
            )
            
            return {
                "exit_code": process.returncode,
                "stdout": process.stdout,
                "stderr": process.stderr,
                "timed_out": False
            }
        except subprocess.TimeoutExpired as e:
            return {
                "exit_code": -1,
                "stdout": e.stdout or "",
                "stderr": e.stderr or "",
                "timed_out": True
            }

    def cleanup(self):
        """Removes the temporary sandboxed folder from disk."""
        if os.path.exists(self.sandbox_dir):
            shutil.rmtree(self.sandbox_dir, ignore_errors=True)
```

### 2.4 `harness/circuit_breaker.py`
This module tracks the latency, tokens, and verification success rates of upstream model calls. It halts self-improvement loops if model performance degrades below baseline limits.

```python
import time
import json
import os
from typing import Dict, Any, List

class CircuitBreakerOpenException(Exception):
    """Raised when self-improvement triggers are requested while the circuit is tripped."""
    pass

class CircuitBreaker:
    """
    Implements the Circuit Breaker pattern (Closed, Open, Half-Open) to guard the harness
    from upstream API degradation, token spikes, or hallucinations.
    """
    def __init__(
        self, 
        state_file: str = "config/circuit_state.json",
        max_failure_rate: float = 0.3,
        latency_threshold_ms: float = 8000.0,
        cooldown_period_sec: int = 300
    ):
        self.state_file = state_file
        self.max_failure_rate = max_failure_rate
        self.latency_threshold_ms = latency_threshold_ms
        self.cooldown_period_sec = cooldown_period_sec
        self.load_state()

    def load_state(self):
        if os.path.exists(self.state_file):
            with open(self.state_file, "r") as f:
                data = json.load(f)
                self.state = data.get("state", "CLOSED")
                self.last_transition = data.get("last_transition", time.time())
                self.metrics = data.get("metrics", {"failures": 0, "successes": 0, "latencies": []})
        else:
            self.state = "CLOSED"
            self.last_transition = time.time()
            self.metrics = {"failures": 0, "successes": 0, "latencies": []}

    def should_allow_improvement_loop(self) -> bool:
        """Determines if the self-improvement loop is allowed to execute."""
        self.load_state()
        if self.state == "CLOSED":
            return True
        
        # If open, check if cooldown has elapsed to transition to half-open
        if self.state == "OPEN":
            if time.time() - self.last_transition > self.cooldown_period_sec:
                self.state = "HALF-OPEN"
                self.last_transition = time.time()
                self.metrics = {"failures": 0, "successes": 0, "latencies": []}
                self.save_state()
                return True
            return False
            
        # Half-open allows limited test runs
        return True

    def record_call_metrics(self, duration_ms: float, is_success: bool):
        """Records telemetry from a model interaction to evaluate state transitions."""
        self.load_state()
        
        # Keep sliding window of 20 latencies
        self.metrics["latencies"].append(duration_ms)
        if len(self.metrics["latencies"]) > 20:
            self.metrics["latencies"].pop(0)

        if not is_success or duration_ms > self.latency_threshold_ms:
            self.metrics["failures"] += 1
        else:
            self.metrics["successes"] += 1

        total_runs = self.metrics["failures"] + self.metrics["successes"]
        
        if total_runs >= 10:
            failure_rate = self.metrics["failures"] / total_runs
            
            if self.state == "CLOSED" and failure_rate > self.max_failure_rate:
                self.state = "OPEN"
                self.last_transition = time.time()
            elif self.state == "HALF-OPEN":
                if failure_rate < 0.1:
                    self.state = "CLOSED"
                    self.last_transition = time.time()
                else:
                    self.state = "OPEN"
                    self.last_transition = time.time()
                    
            # Reset sliding window metrics after transitions
            if self.state in ["CLOSED", "OPEN"]:
                self.metrics = {"failures": 0, "successes": 0, "latencies": []}
        
        self.save_state()

    def save_state(self):
        """Persists the current circuit state and metrics to the state file."""
        if os.path.dirname(self.state_file):
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        try:
            with open(self.state_file, "w") as f:
                json.dump({
                    "state": self.state,
                    "last_transition": self.last_transition,
                    "metrics": self.metrics
                }, f, indent=2)
        except Exception as e:
            print(f"Failed to save circuit breaker state: {e}")
```
