import subprocess
import json
import os


def open_signed_proposal_pr(
    proposal_id: str,
    persona_id: str,
    cycle_number: int,
    patch: list[dict],
    gate_result: dict,
) -> str:
    """
    Creates a signed branch commit and opens a PR.
    The production main branch has branch protection requiring:
    - All CI status checks (gate suite) to pass
    - Signed commits only
    - No direct pushes
    """
    branch = f"harness/opt/{persona_id}/cycle-{cycle_number}"

    subprocess.run(
        ["git", "checkout", "-b", branch, "main"],
        check=True, capture_output=True,
    )

    # Write patch as a versioned config file
    config_path = f"harness_configs/{persona_id}/proposal_{proposal_id}.json"
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    with open(config_path, "w") as f:
        json.dump(
            {
                "proposal_id": proposal_id,
                "patch":       patch,
                "gate_result": gate_result,
                "cycle":       cycle_number,
            },
            f,
            indent=2,
        )

    subprocess.run(
        ["git", "add", config_path],
        check=True, capture_output=True,
    )

    # GPG-signed commit
    commit_msg = (
        f"harness({persona_id}): cycle-{cycle_number} proposal {proposal_id[:8]}\n\n"
        f"delta_in={gate_result['delta_in']:.4f} "
        f"delta_ho={gate_result['delta_ho']:.4f} "
        f"cost_eff={gate_result['cost_effectiveness']:.4f}\n"
        f"PROPOSAL_ID={proposal_id}"
    )

    subprocess.run(
        ["git", "commit", "-S", "-m", commit_msg],
        check=True, capture_output=True,
    )

    subprocess.run(
        ["git", "push", "origin", branch],
        check=True, capture_output=True,
    )

    # Open PR via GitHub CLI
    result = subprocess.run(
        [
            "gh", "pr", "create",
            "--base", "main",
            "--head", branch,
            "--title", f"[Harness] {persona_id} cycle-{cycle_number}",
            "--body",
            f"Automated harness proposal.\n\n"
            f"- Δ_in: `{gate_result['delta_in']:.4f}`\n"
            f"- Δ_ho: `{gate_result['delta_ho']:.4f}`\n"
            f"- Cost effectiveness: `{gate_result['cost_effectiveness']:.4f}`\n"
            f"- Proposal ID: `{proposal_id}`\n\n"
            f"All gates passed. CI must pass before merge.",
        ],
        capture_output=True, text=True, check=True,
    )

    pr_url = result.stdout.strip()
    return pr_url
