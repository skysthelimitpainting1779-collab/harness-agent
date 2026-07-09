from typing import List, Dict, Any

class WeaknessMiner:
    def cluster_signatures(self, failed_runs: List[Dict[str, Any]]) -> Dict[tuple, Dict[str, Any]]:
        clusters = {}
        for run in failed_runs:
            key = (run.get("cause"), run.get("status"), run.get("mechanism"))
            if key not in clusters:
                clusters[key] = {"count": 0, "runs": []}
            clusters[key]["count"] += 1
            clusters[key]["runs"].append(run)
        
        return self.score_addressability(clusters)

    def score_addressability(self, clusters: Dict[tuple, Dict]) -> Dict[tuple, Dict]:
        """
        Assign 1.0 to harness-addressable bugs (e.g., tool errors) 
        and 0.2 to model-limited failures (e.g., reasoning failures).
        """
        for key, data in clusters.items():
            cause, status, mechanism = key
            if status in ["tool_err", "timeout", "compile_err"]:
                data["addressability_score"] = 1.0
            else:
                data["addressability_score"] = 0.2
        return clusters
