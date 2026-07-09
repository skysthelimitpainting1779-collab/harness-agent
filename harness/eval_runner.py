class EvalRunner:
    def __init__(self):
        self.held_in_tasks = []
        self.held_out_tasks = []

    def run_eval_split(self, split_name: str, seed: int = 42):
        """
        Executes evaluation splits against 'held_in' and 'held_out' 
        task sets with rigid parameters (temperature=0, static seed).
        """
        if split_name not in ["held_in", "held_out"]:
            raise ValueError("Invalid split name")
            
        # Simulate running benchmark evaluations
        return {
            "pass_rate": 0.85,
            "avg_tokens": 1200
        }
