from typing import Tuple

def eval_call(prompt: str, seed: int = 42) -> Tuple[str, int]:
    # Mock LLM API call, strict temperature = 0.0
    tokens = len(prompt.split())
    return "deterministic completion", tokens
