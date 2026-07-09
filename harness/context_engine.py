from typing import List, Dict, Any

class ContextEngine:
    def curate_bullets(self, bullets: List[Dict[str, Any]], max_budget: int) -> List[Dict[str, Any]]:
        # Sort by weight descending
        bullets = sorted(bullets, key=lambda b: b['weight'], reverse=True)
        
        curated = []
        current_tokens = 0
        
        for b in bullets:
            if current_tokens + b['tokens'] <= max_budget:
                curated.append(b)
                current_tokens += b['tokens']
                
        return curated
