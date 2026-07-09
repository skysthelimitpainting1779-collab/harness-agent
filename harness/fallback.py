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
        SELECT id, version_number, held_in_performance, held_out_performance
          FROM harness_versions
         WHERE persona_id = ?
           AND is_active = 0
           AND held_in_performance IS NOT NULL
           AND held_out_performance IS NOT NULL
         ORDER BY version_number DESC
         LIMIT 5
        """,
        [persona_id],
    )

    if prior_versions:
        # Roll back to best prior version by held_out_performance
        best = max(prior_versions, key=lambda r: r["held_out_performance"])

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
    # Implementation: call base model with 10 fixed seed prompts,
    # measure latency and expected output match rate.
    # If pass_rate < 0.8 or p95_latency > 30000ms: not healthy.
    # This is intentionally simple — we want this to be stable.
    raise NotImplementedError(
        "Wire to your model provider's health check endpoint"
    )
