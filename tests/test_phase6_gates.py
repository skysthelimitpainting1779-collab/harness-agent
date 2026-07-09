import unittest
from harness.validator import ProposalValidator

class TestValidatorGates(unittest.TestCase):
    def setUp(self):
        self.validator = ProposalValidator()
        self.persona_threshold = 0.05 # 5% pass increase per 1000 tokens

    def test_zero_regression_rejection(self):
        # Case: Performance improved on held-in (+10%) but regressed on held-out (-2%)
        gate_passed = self.validator.evaluate_gate_math(
            delta_in=0.10,
            delta_ho=-0.02,
            delta_tokens=100,
            cost_threshold=self.persona_threshold
        )
        self.assertFalse(gate_passed, "Gate passed despite held-out regression! Zero-Regression rule breached.")

    def test_cost_gate_shadow_flag(self):
        # Case: Passes zero-regression (+5% held-in, +5% held-out) but burns 500,000 additional tokens
        # cost_effectiveness = 0.05 / 500000 = 0.0000001 (far below threshold)
        gate_passed, status = self.validator.process_proposal(
            delta_in=0.05,
            delta_ho=0.05,
            delta_tokens=500000,
            cost_threshold=self.persona_threshold
        )
        self.assertEqual(status, "shadow", "High cost proposal was not quarantined to shadow status!")

if __name__ == "__main__":
    unittest.main()
