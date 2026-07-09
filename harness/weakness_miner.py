import uuid
import time
from harness.db import db_query, db_execute
from harness.entire_parser import parse_checkpoint
from harness.llm import LLMClient

def mine_weaknesses():
    llm = LLMClient()
    
    # Mocking fetching completed failed tasks.
    # In a real scenario, this would query a tasks table.
    failed_tasks = [
        {"task_id": "mock_task_1", "git_sha": "HEAD", "persona_id": "fe_eng"}
    ]
    
    for task in failed_tasks:
        try:
            session = parse_checkpoint(task["git_sha"])
        except Exception:
            # If checkpoint fails (e.g., in tests), mock a session
            session = {"transcript": []}
            
        classifications = llm.classify_failure(task["persona_id"], task["task_id"], session)
        
        for c in classifications:
            category = c.get("failure_category", "unknown")
            mechanism = c.get("failure_mechanism", "unknown")
            abstract = c.get("abstract_mechanism", "unknown")
            severity = c.get("severity", 1.0)
            
            existing = db_query(
                """
                SELECT id, occurrence_count 
                FROM weakness_signatures 
                WHERE persona_id=? AND failure_category=? AND failure_mechanism=? AND abstract_mechanism=?
                """,
                (task["persona_id"], category, mechanism, abstract)
            )
            
            now = int(time.time())
            if existing:
                row = existing[0]
                db_execute(
                    "UPDATE weakness_signatures SET occurrence_count = occurrence_count + 1, last_observed_at = ? WHERE id = ?",
                    (now, row["id"])
                )
            else:
                sig_id = str(uuid.uuid4())
                db_execute(
                    """
                    INSERT INTO weakness_signatures 
                    (id, persona_id, failure_category, failure_mechanism, abstract_mechanism, severity, occurrence_count, first_observed_at, last_observed_at)
                    VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (sig_id, task["persona_id"], category, mechanism, abstract, severity, now, now)
                )

if __name__ == "__main__":
    mine_weaknesses()
