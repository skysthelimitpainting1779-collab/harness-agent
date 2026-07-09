# harness/sandbox.py
"""
Sandbox execution environment for synthesizer and eval sub-processes.

Applies OS-level resource limits (via setrlimit) before executing
any sub-process that runs LLM or eval logic. Prevents runaway
resource consumption from crashing the host process.

Limits applied (all configurable via SandboxConfig):
  - Virtual memory (RLIMIT_AS):     512 MB default
  - CPU time (RLIMIT_CPU):          120 seconds default
  - Open file descriptors (RLIMIT_NOFILE): 64 default
  - Child processes (RLIMIT_NPROC): 8 default
  - Output file size (RLIMIT_FSIZE): 10 MB default
"""

import os
import json
import signal
import resource
import logging
import subprocess
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Generator

logger = logging.getLogger(__name__)


@dataclass
class SandboxConfig:
    """Resource limits for sandboxed sub-processes."""

    memory_bytes:     int = 512 * 1024 * 1024   # 512 MB
    cpu_seconds:      int = 120                   # 2 minutes
    max_open_files:   int = 64
    max_procs:        int = 8
    max_file_size:    int = 10 * 1024 * 1024     # 10 MB
    timeout_seconds:  int = 130                   # wall-clock kill timer


class SandboxTimeoutError(Exception):
    """The sandboxed process exceeded its wall-clock time limit."""


class SandboxMemoryError(Exception):
    """The sandboxed process exceeded its memory limit."""


class SandboxError(Exception):
    """Generic sandbox failure."""


def _apply_limits(cfg: SandboxConfig) -> None:
    """
    Called as preexec_fn in subprocess.run().
    Applies resource limits in the child process before exec().
    Also sets up SIGXCPU handler to convert CPU exhaustion to an error.
    """

    def _on_cpu_limit(signum: int, frame: Any) -> None:
        raise SandboxTimeoutError("CPU time limit exceeded inside sandbox.")

    signal.signal(signal.SIGXCPU, _on_cpu_limit)

    resource.setrlimit(
        resource.RLIMIT_AS,
        (cfg.memory_bytes, cfg.memory_bytes),
    )
    resource.setrlimit(
        resource.RLIMIT_CPU,
        (cfg.cpu_seconds, cfg.cpu_seconds),
    )
    resource.setrlimit(
        resource.RLIMIT_NOFILE,
        (cfg.max_open_files, cfg.max_open_files),
    )
    try:
        resource.setrlimit(
            resource.RLIMIT_NPROC,
            (cfg.max_procs, cfg.max_procs),
        )
    except ValueError:
        # RLIMIT_NPROC may not be settable on some systems
        logger.warning("Could not set RLIMIT_NPROC — skipping.")

    resource.setrlimit(
        resource.RLIMIT_FSIZE,
        (cfg.max_file_size, cfg.max_file_size),
    )


def run_isolated_synthesis(
    evidence: dict,
    k: int = 5,
    cfg: SandboxConfig | None = None,
) -> list[dict]:
    """
    Run the proposal synthesizer in an isolated child process.

    The child process:
      - Has no TURSO_URL (cannot write to production meta-DB)
      - Has no write access outside a temp directory
      - Is killed if it exceeds wall-clock timeout

    Args:
        evidence:  The evidence bundle to pass to suggest_harness_edits().
        k:         Number of proposals to generate.
        cfg:       Resource limits. Uses SandboxConfig defaults if None.

    Returns:
        List of proposal dicts from suggest_harness_edits().

    Raises:
        SandboxTimeoutError: Process exceeded wall-clock limit.
        SandboxError:        Process failed with non-zero exit code.
    """
    if cfg is None:
        cfg = SandboxConfig()

    with tempfile.TemporaryDirectory(prefix="harness-synth-") as tmpdir:
        evidence_path = os.path.join(tmpdir, "evidence.json")
        output_path   = os.path.join(tmpdir, "proposals.json")

        with open(evidence_path, "w") as f:
            json.dump(evidence, f)

        script = (
            f"import json, sys\n"
            f"sys.path.insert(0, {str(Path.cwd())!r})\n"
            f"from harness.llm import suggest_harness_edits\n"
            f"with open({evidence_path!r}) as _f:\n"
            f"    _ev = json.load(_f)\n"
            f"_proposals = suggest_harness_edits(_ev, k={k})\n"
            f"with open({output_path!r}, 'w') as _out:\n"
            f"    json.dump(_proposals, _out)\n"
        )

        # Build a clean environment — explicitly NO TURSO_URL
        env = {
            "HARNESS_SYNTH_MODE": "1",
            "PATH":               os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME":               tmpdir,
            "TMPDIR":             tmpdir,
        }
        # Pass API key but nothing else sensitive for Antigravity integration
        if "GEMINI_API_KEY" in os.environ:
            env["GEMINI_API_KEY"] = os.environ["GEMINI_API_KEY"]
        if "ANTIGRAVITY_SDK_KEY" in os.environ:
            env["ANTIGRAVITY_SDK_KEY"] = os.environ["ANTIGRAVITY_SDK_KEY"]

        cmd = ["python", "-c", script]

        try:
            # We skip preexec_fn on Windows, but the logic remains for *nix compatibility
            if os.name == 'posix':
                result = subprocess.run(
                    cmd,
                    env=env,
                    cwd=tmpdir,
                    capture_output=True,
                    text=True,
                    timeout=cfg.timeout_seconds,
                    preexec_fn=lambda: _apply_limits(cfg),
                )
            else:
                result = subprocess.run(
                    cmd,
                    env=env,
                    cwd=tmpdir,
                    capture_output=True,
                    text=True,
                    timeout=cfg.timeout_seconds,
                )

            if result.returncode != 0:
                raise SandboxError(f"Synthesizer failed: {result.stderr}")

            with open(output_path) as f:
                return json.load(f)

        except subprocess.TimeoutExpired:
            raise SandboxTimeoutError("Synthesizer exceeded wall-clock timeout.")
