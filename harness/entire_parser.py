import json
import subprocess
from dataclasses import dataclass, field


class CheckpointNotFound(Exception): ...
class CheckpointParseError(Exception): ...


@dataclass
class CheckpointSession:
    transcript:  list[dict]   # [{role, content, timestamp}]
    tool_calls:  list[dict]   # [{tool_name, args, result, duration_ms, tokens_used, error}]
    token_usage: dict         # {prompt_tokens, completion_tokens, total_tokens}
    verifier:    dict         # {name, outcome, failure_cause, logs_path}
    metadata:    dict         # {agent_id, persona_id, started_at, finished_at}


def parse_checkpoint(git_sha: str) -> CheckpointSession:
    """
    Reads Entire.io checkpoint from entire/checkpoints/v1 ref
    using Git plumbing — zero SQLite reads.
    """
    ref = f"refs/remotes/entire/checkpoints/v1"

    # Locate the blob for this commit sha on the checkpoint branch
    try:
        tree_output = subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", ref],
            text=True, stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        raise CheckpointNotFound(
            f"Checkpoint ref {ref} not found. Run `entire enable` first."
        )

    # Find the file matching the sha prefix
    target_path = None
    for line in tree_output.splitlines():
        if git_sha[:2] in line and git_sha[2:] in line:
            target_path = line.strip()
            break

    if not target_path:
        raise CheckpointNotFound(f"No checkpoint blob for sha {git_sha}")

    # Read blob content
    try:
        raw = subprocess.check_output(
            ["git", "show", f"{ref}:{target_path}"],
            text=True,
        )
    except subprocess.CalledProcessError as e:
        raise CheckpointParseError(f"Failed to read checkpoint blob: {e}")

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as e:
        raise CheckpointParseError(f"Checkpoint JSON malformed: {e}")

    # Validate required keys before returning
    required = {"transcript", "tool_calls", "token_usage", "metadata"}
    missing = required - set(payload.keys())
    if missing:
        raise CheckpointParseError(
            f"Checkpoint missing required keys: {missing}"
        )

    return CheckpointSession(
        transcript  = payload["transcript"],
        tool_calls  = payload["tool_calls"],
        token_usage = payload["token_usage"],
        verifier    = payload.get("verifier", {}),
        metadata    = payload["metadata"],
    )


def inject_evaluation_score_into_commit(
    git_sha: str,
    delta_in: float,
    delta_ho: float,
    cost_effectiveness: float,
    gate_passed: bool,
) -> None:
    """
    Appends evaluation metadata as a git note on the checkpoint commit.
    Uses git notes on the entire/checkpoints/v1 ref namespace.
    Non-mutating to the commit itself — notes are separate objects.
    """
    note_content = json.dumps({
        "eval_delta_in":         delta_in,
        "eval_delta_ho":         delta_ho,
        "cost_effectiveness":    cost_effectiveness,
        "gate_passed":           gate_passed,
        "evaluated_at":          __import__("time").time(),
    }, indent=2)

    subprocess.run(
        [
            "git", "notes",
            "--ref=harness/eval-scores",
            "add", "-f",
            "-m", note_content,
            git_sha,
        ],
        check=True,
        capture_output=True,
    )
