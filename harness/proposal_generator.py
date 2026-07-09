from typing import List, Dict

class ProposalGenerator:
    """
    Compiles evidence contexts consisting of targeted weakness signatures, 
    passing histories, and previously failed proposals to generate JSON Patches.
    """
    def generate_proposals(self, weaknesses: Dict[tuple, Dict]) -> List[dict]:
        proposals = []
        for key, weakness_data in weaknesses.items():
            # Generate RFC 6902 JSON Patches for each weakness cluster
            patch = [{"op": "add", "path": "/personas/default/tool_allowlist/-", "value": "retry"}]
            proposals.append({
                "targeted_weakness": key,
                "proposed_change": patch
            })
        return proposals
