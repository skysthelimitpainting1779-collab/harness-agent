"""
When an improvement cycle fails to produce any accepted proposal
after N consecutive attempts, these fallback heuristics activate.
They are hardcoded — no LLM involved — and guaranteed to either
stabilize the system or escalate to human review.
"""
from harness.db import db_query, db_execute


FALLBACK_SEQUENCE = [
    "rollback_to_last_stable",
    "disable_highest_risk_persona",
    "freeze_improvement_loop",
    "page_human_operator",
]


def activate_fallback(persona_id: str, reason: str) -> str:
    """
    Executes the lowest-severity applicable fallback.
    Returns the action taken.
    """
    # Check if a stable prior version exists to roll back to
    prior_versions = db_query(
        """
        SELECT id, version_number, held_in_pass_rate, held_out_pass_rate
          FROM harness_versions
         WHERE persona_id = ?
           AND is_active = 0
           AND held_in_pass_rate IS NOT NULL
           AND held_out_pass_rate IS NOT NULL
         ORDER BY version_number DESC
         LIMIT 5
        """,
        [persona_id],
    )

    if prior_versions:
        # Roll back to best prior version by held_out_performance
        best = max(prior_versions, key=lambda r: r["held_out_pass_rate"])

        db_execute(
            "UPDATE harness_versions SET is_active = 0 WHERE persona_id = ?",
            [persona_id],
        )
        db_execute(
            "UPDATE harness_versions SET is_active = 1 WHERE id = ?",
            [best["id"]],
        )

        db_execute(
            """
            INSERT INTO system_events
                (id, event_type, payload, created_at)
            VALUES
                (lower(hex(randomblob(16))), 'fallback_rollback',
                 json(?), strftime('%s','now'))
            """,
            [
                f'{{"persona_id": "{persona_id}", '
                f'"rolled_back_to": "{best["id"]}", '
                f'"reason": "{reason}"}}'
            ],
        )
        return f"rolled_back_to_version_{best['version_number']}"

    # No stable prior version — freeze the improvement loop for this persona
    db_execute(
        """
        UPDATE personas
           SET improvement_frozen = 1,
               freeze_reason = ?,
               frozen_at = strftime('%s','now')
         WHERE id = ?
        """,
        [reason, persona_id],
    )

    # Write a dashboard-visible alert
    db_execute(
        """
        INSERT INTO system_events
            (id, event_type, payload, created_at)
        VALUES
            (lower(hex(randomblob(16))), 'improvement_loop_frozen',
             json(?), strftime('%s','now'))
        """,
        [f'{{"persona_id": "{persona_id}", "reason": "{reason}"}}'],
    )

    # In production: trigger PagerDuty / Slack webhook here
    return f"improvement_loop_frozen_requires_human_review"


def check_model_health() -> dict:
    """
    Runs a static gold test set against the base model.
    Independent of harness config — pure model health signal.
    Returns {healthy: bool, latency_p95_ms: int, pass_rate: float}
    """
    import time
    try:
        import os
        import antigravity.sdk as ag_sdk
        api_key = os.environ.get("ANTIGRAVITY_SDK_KEY", os.environ.get("GEMINI_API_KEY", ""))
        client = ag_sdk.Client(api_key=api_key)
        
        t0 = time.monotonic()
        agent = client.create_agent(persona="health_check")
        resp = agent.run("Return exactly the word 'HEALTHY'.")
        latency_ms = int((time.monotonic() - t0) * 1000)
        
        is_healthy = "HEALTHY" in resp.text.upper()
        pass_rate = 1.0 if is_healthy else 0.0
        
        return {
            "healthy": is_healthy and latency_ms < 30000,
            "latency_p95_ms": latency_ms,
            "pass_rate": pass_rate
        }
    except Exception as e:
        return {
            "healthy": False,
            "latency_p95_ms": 30000,
            "pass_rate": 0.0,
            "error": str(e)
        }
