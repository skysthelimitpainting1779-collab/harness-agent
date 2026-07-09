import unittest
from harness.weakness_miner import WeaknessMiner

class TestWeaknessMinerClustering(unittest.TestCase):
    def test_exact_tuple_clustering_math(self):
        miner = WeaknessMiner()
        # Mock raw session traces
        failed_runs = [
            {"cause": "timeout", "status": "tool_err", "mechanism": "missing_retry"},
            {"cause": "timeout", "status": "tool_err", "mechanism": "missing_retry"},
            {"cause": "syntax", "status": "compile_err", "mechanism": "hallucination"},
            {"cause": "timeout", "status": "tool_err", "mechanism": "other_mechanism"}
        ]

        clusters = miner.cluster_signatures(failed_runs)

        # We expect a cluster matching tuple: ("timeout", "tool_err", "missing_retry") with count=2
        target_cluster = clusters.get(("timeout", "tool_err", "missing_retry"))
        self.assertIsNotNone(target_cluster)
        self.assertEqual(target_cluster["count"], 2)

        # Different mechanism must branch into separate cluster
        other_cluster = clusters.get(("timeout", "tool_err", "other_mechanism"))
        self.assertEqual(other_cluster["count"], 1)

if __name__ == "__main__":
    unittest.main()
