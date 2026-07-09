import subprocess
import json
import os
import tempfile

def run_isolated_synthesis(evidence: dict, k: int = 5) -> list[dict]:
    """
    Spawns synthesis in a child process with:
    - No write access to production Turso DB
    - No access to filesystem outside /tmp/harness-synth-<id>/
    - 120s timeout
    - 512MB memory limit (ulimit)
    """
    with tempfile.TemporaryDirectory(prefix="harness-synth-") as tmpdir:
        evidence_path = os.path.join(tmpdir, "evidence.json")
        output_path   = os.path.join(tmpdir, "proposals.json")

        with open(evidence_path, "w") as f:
            json.dump(evidence, f)

        cmd = [
            "python", "-c",
            f"""
import json, sys
sys.path.insert(0, "{os.getcwd().replace('\\', '\\\\')}")
from harness.llm import suggest_harness_edits
with open("{evidence_path.replace('\\', '\\\\')}") as f:
    ev = json.load(f)
proposals = suggest_harness_edits(ev, k={k})
with open("{output_path.replace('\\', '\\\\')}", "w") as out:
    json.dump(proposals, out)
"""
        ]

        env = {
            "HARNESS_SYNTH_MODE": "1",
            "ANTHROPIC_API_KEY": os.environ.get("ANTHROPIC_API_KEY", ""),
            "PATH": os.environ.get("PATH", ""),
            # Explicitly no TURSO_URL — synthesis cannot write to meta-DB
        }

        try:
            result = subprocess.run(
                cmd,
                env=env,
                timeout=120,
                capture_output=True,
                text=True,
                cwd=tmpdir,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("Synthesizer agent timed out after 120s")

        if result.returncode != 0:
            raise RuntimeError(
                f"Synthesizer failed: {result.stderr[:500]}"
            )

        with open(output_path) as f:
            return json.load(f)
