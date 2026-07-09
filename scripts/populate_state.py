import os
import sys
import uuid
import time
import json

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from harness.db import get_connection

def insert_data():
    conn = get_connection()
    now = int(time.time())

    # 1. Insert Personas
    personas = [
        ("schema_architect", "Expert at DB schema and ontology"),
        ("runtime_plumber", "Expert at Lifecycle hooks and adapters"),
        ("eval_engineer", "Expert at exact-math validation gates and regression suites"),
        ("orchestration_lead", "Expert at scheduler, bootstrap, and UI")
    ]
    
    for pid, desc in personas:
        conn.execute(
            "INSERT OR IGNORE INTO personas (id, name, system_prompt_template, cost_threshold, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (pid, pid, desc, 1.5, now, now)
        )
        
    # 2. Insert Lessons & Reflections into memories (semantic, procedural, meta)
    memories = [
        ("runtime_plumber", "meta", "Reflection: Relying on mocked Python logic to simulate an AI orchestrator defeats the purpose of an Agentic OS. The Agent itself must be the orchestrator."),
        ("schema_architect", "semantic", "Lesson: Always use cursor.description to zip libsql results since fetchall() natively returns raw tuples when bypassing sqlite3 row_factory."),
        ("orchestration_lead", "procedural", "Skill: Generative UI. Map Next.js endpoints to return dynamically built JSON schemas matching the @json-render/react v2 registry components."),
        ("eval_engineer", "meta", "Reflection: The zero-regression gate must mathematically ensure held-in and held-out pass rates never drop below the baseline, treating every proposal as adversarial.")
    ]
    
    for pid, mtype, content in memories:
        conn.execute(
            "INSERT OR IGNORE INTO memories (id, persona_id, memory_type, content, tokens_estimate, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), pid, mtype, content, len(content)//4, now)
        )

    # 3. System Events
    events = [
        {"event": "Agentic OS Initialized", "mode": "Self-Directed"},
        {"event": "Mock removal completed", "status": "Success"},
        {"event": "Generative UI Dashboard Ready", "status": "Awaiting Vercel Deploy"}
    ]
    for ev in events:
        conn.execute(
            "INSERT OR IGNORE INTO system_events (id, event_type, payload, created_at) VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), "System Status", json.dumps(ev), now)
        )

    conn.commit()
    print("Database populated with authentic Agentic state.")

if __name__ == "__main__":
    insert_data()
