from harness.db import db_query, db_execute
from evaluation.benchmarks.adversarial_generator import generate_adversarial_tasks
import uuid

def run_improvement_cycle(persona_id: str) -> None:
    """
    Orchestrator scheduler for autonomous self-improvement.
    """
    persona = db_query("SELECT * FROM personas WHERE id = ?", (persona_id,))
    if not persona:
        print(f"Persona {persona_id} not found.")
        return
        
    # Checking if it has regression tests to infer bootstrap status
    tests = db_query("SELECT count(*) as count FROM regression_tests WHERE persona_id = ?", (persona_id,))
    is_new = tests[0]["count"] == 0
    
    if is_new:
        print(f"Bootstrapping {persona_id} with adversarial red-teaming...")
        output_dir = f"evaluation/benchmarks/{persona_id}"
        generate_adversarial_tasks(persona_id, output_dir)
        
        # Promote adversarial failures to permanent regression tests
        db_execute(
            """
            INSERT OR IGNORE INTO regression_tests (id, persona_id, test_name, verifier_module, expected_outcome, priority, is_enabled)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), persona_id, "adversarial_boundary_test", "telemetry_verifier", "{}", "critical", 1)
        )
        print("Bootstrapping complete.")
    else:
        print(f"Running standard optimization loop for {persona_id}...")
        
if __name__ == "__main__":
    run_improvement_cycle("fe_eng")
