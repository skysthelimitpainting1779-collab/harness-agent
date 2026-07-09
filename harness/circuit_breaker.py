import time
from collections import deque
from dataclasses import dataclass, field
from harness.db import db_query, db_execute


@dataclass
class CircuitBreakerConfig:
    # Token burn budget per improvement cycle (all proposals + evals)
    max_tokens_per_cycle:      int   = 500_000
    # Token burn budget per 24h window across all personas
    max_tokens_per_day:        int   = 5_000_000
    # Consecutive evaluation failures before halting
    max_consecutive_eval_fails: int  = 5
    # Error spike: if >N proposals rejected in last M cycles, halt
    rejection_spike_threshold:  int  = 8
    rejection_spike_window:     int  = 3   # cycles
    # Minimum time between improvement cycles per persona (seconds)
    min_cycle_interval_s:       int  = 3600
    # Cost gate threshold (improvement per token delta unit)
    cost_threshold:             float = 0.001


_GLOBAL_STATE: dict = {
    "tokens_this_cycle":       0,
    "tokens_today":            0,
    "day_start_ts":            time.time(),
    "consecutive_eval_fails":  0,
    "recent_rejections":       deque(maxlen=3),  # per cycle rejection counts
    "halted":                  False,
    "halt_reason":             None,
}


def check_circuit_breakers(
    cfg: CircuitBreakerConfig,
    tokens_about_to_burn: int = 0,
) -> None:
    """
    Call before any expensive operation.
    Raises CircuitBreakerTripped if any limit exceeded.
    """
    global _GLOBAL_STATE

    if _GLOBAL_STATE["halted"]:
        raise CircuitBreakerTripped(
            f"System halted: {_GLOBAL_STATE['halt_reason']}"
        )

    # Reset daily counter
    now = time.time()
    if now - _GLOBAL_STATE["day_start_ts"] > 86400:
        _GLOBAL_STATE["tokens_today"]   = 0
        _GLOBAL_STATE["day_start_ts"]   = now

    # Token burn checks
    projected_day = _GLOBAL_STATE["tokens_today"] + tokens_about_to_burn
    if projected_day > cfg.max_tokens_per_day:
        _halt("daily_token_budget_exceeded")

    projected_cycle = _GLOBAL_STATE["tokens_this_cycle"] + tokens_about_to_burn
    if projected_cycle > cfg.max_tokens_per_cycle:
        _halt("cycle_token_budget_exceeded")

    # Consecutive eval failure check
    if _GLOBAL_STATE["consecutive_eval_fails"] >= cfg.max_consecutive_eval_fails:
        _halt("consecutive_eval_failures_exceeded")

    # Rejection spike check
    recent = list(_GLOBAL_STATE["recent_rejections"])
    if len(recent) >= cfg.rejection_spike_window:
        if sum(recent) >= cfg.rejection_spike_threshold:
            _halt("proposal_rejection_spike_detected")


def record_tokens_burned(n: int) -> None:
    _GLOBAL_STATE["tokens_this_cycle"] += n
    _GLOBAL_STATE["tokens_today"]      += n


def record_eval_result(passed: bool) -> None:
    if passed:
        _GLOBAL_STATE["consecutive_eval_fails"] = 0
    else:
        _GLOBAL_STATE["consecutive_eval_fails"] += 1


def record_cycle_rejections(n_rejected: int) -> None:
    _GLOBAL_STATE["recent_rejections"].append(n_rejected)


def reset_cycle_state() -> None:
    _GLOBAL_STATE["tokens_this_cycle"]     = 0
    _GLOBAL_STATE["consecutive_eval_fails"] = 0


class CircuitBreakerTripped(Exception): ...


def _halt(reason: str) -> None:
    _GLOBAL_STATE["halted"]      = True
    _GLOBAL_STATE["halt_reason"] = reason

    db_execute(
        """
        INSERT INTO system_events
            (id, event_type, payload, created_at)
        VALUES
            (lower(hex(randomblob(16))), 'circuit_breaker_tripped',
             json(?), strftime('%s','now'))
        """,
        [f'{{"reason": "{reason}"}}'],
    )

    raise CircuitBreakerTripped(f"Circuit breaker tripped: {reason}")
