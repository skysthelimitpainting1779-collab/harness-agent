class LLMClient:
    def __init__(self):
        pass
        
    def eval_call(self, prompt: str, seed: int = 42) -> tuple[str, int]:
        """
        Deterministic evaluation LLM call.
        Locks temperature to 0.0 implicitly by design.
        """
        # Mock functionality simulating a deterministic LLM response
        # In a real implementation this would invoke the underlying model.
        return ("Mocked deterministic response", len(prompt.split()))

    def classify_failure(self, persona_id: str, task_id: str, session: dict) -> list[dict]:
        """
        Classifies an observed session failure into specific weakness signatures.
        """
        return [{"failure_category": "mock_category", "severity": 0.5}]

    def suggest_harness_edits(self, evidence: dict, k: int = 5) -> list[dict]:
        """
        Proposes RFC 6902 JSON patch edits to the harness based on the evidence.
        """
        return [{"op": "add", "path": "/new_key", "value": "new_value"}]
