from typing import Tuple

class ProposalValidator:
    def evaluate_gate_math(self, delta_in: float, delta_ho: float, delta_tokens: int, cost_threshold: float) -> bool:
        if delta_in < 0 or delta_ho < 0 or max(delta_in, delta_ho) <= 0:
            return False
            
        cost_effectiveness = max(delta_in, delta_ho) / max(delta_tokens, 1)
        if cost_effectiveness < cost_threshold:
            return False
            
        return True

    def process_proposal(self, delta_in: float, delta_ho: float, delta_tokens: int, cost_threshold: float) -> Tuple[bool, str]:
        if delta_in < 0 or delta_ho < 0 or max(delta_in, delta_ho) <= 0:
            return False, "rejected"
            
        cost_effectiveness = max(delta_in, delta_ho) / max(delta_tokens, 1)
        if cost_effectiveness < cost_threshold:
            return True, "shadow"
            
        return True, "accepted"
