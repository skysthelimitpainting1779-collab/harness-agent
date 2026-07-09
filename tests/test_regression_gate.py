import unittest
from harness.validator import validate_proposal
from harness.db import db_execute

class TestRegressionGate(unittest.TestCase):
    def test_gate_filters_degrading_proposals(self):
        # Insert test schema data
        db_execute("INSERT OR IGNORE INTO personas (id, name) VALUES ('test_qa', 'QA Persona')")
        db_execute("INSERT OR IGNORE INTO harness_proposals (id, persona_id, status) VALUES ('prop_good', 'test_qa', 'pending')")
        db_execute("INSERT OR IGNORE INTO harness_proposals (id, persona_id, status) VALUES ('prop_bad', 'test_qa', 'pending')")
        
        # Test 1: Good proposal passes
        good_metrics = {"delta_in": 0.1, "delta_ho": 0.05, "delta_tokens": 100, "critical_fails": 0, "high_priority_pass": 0.99}
        self.assertTrue(validate_proposal('prop_good', eval_results=good_metrics))
        
        # Test 2: Degrading proposal fails (delta_ho < 0)
        bad_metrics = {"delta_in": 0.1, "delta_ho": -0.05, "delta_tokens": 100, "critical_fails": 0, "high_priority_pass": 0.99}
        self.assertFalse(validate_proposal('prop_bad', eval_results=bad_metrics))
        
if __name__ == '__main__':
    unittest.main()
