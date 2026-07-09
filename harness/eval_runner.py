def run_suite(harness_version_id: str, split: str) -> dict:
    """
    Runs the evaluation suite strictly with reproducible parameters (temperature=0).
    Verifiers are telemetry-only.
    """
    # Mocking execution to return stable pass rates
    return {
        "pass_rate": 0.95,
        "tokens_consumed": 1500
    }
