import unittest
from harness.context_engine import ContextEngine

class TestContextEngineCuration(unittest.TestCase):
    def test_token_pruning_boundary(self):
        engine = ContextEngine()
        sample_bullets = [
            {"id": "b1", "text": "Bullet 1: Establish database connection pool", "tokens": 15, "weight": 1.0},
            {"id": "b2", "text": "Bullet 2: Mitigate production SQL timeouts", "tokens": 100, "weight": 5.0},
            {"id": "b3", "text": "Bullet 3: Avoid client credentials leaking", "tokens": 150, "weight": 2.0}
        ]
        # Restrict budget to 120 tokens. Bullet b2 (highest weight) must survive, Bullet b3 must be pruned.
        curated_context = engine.curate_bullets(sample_bullets, max_budget=120)

        total_tokens = sum([b["tokens"] for b in curated_context])
        self.assertLessEqual(total_tokens, 120)
        self.assertTrue(any(b["id"] == "b2" for b in curated_context))
        self.assertFalse(any(b["id"] == "b3" for b in curated_context))

if __name__ == "__main__":
    unittest.main()
