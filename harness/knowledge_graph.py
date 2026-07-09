import time
import json
from harness.db import db_query, db_execute, get_connection

def _ensure_kg_schema():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kg_nodes (
                node_id TEXT PRIMARY KEY,
                summary TEXT,
                payload JSON,
                updated_at INTEGER
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kg_subscriptions (
                persona_id TEXT,
                node_id TEXT,
                PRIMARY KEY (persona_id, node_id)
            )
        """)
        
def publish_knowledge_update(node_id: str, summary: str, payload: dict, source_persona_id: str, source_task_id: str) -> None:
    _ensure_kg_schema()
    now = int(time.time())
    db_execute(
        """
        INSERT INTO kg_nodes (node_id, summary, payload, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(node_id) DO UPDATE SET summary=excluded.summary, payload=excluded.payload, updated_at=excluded.updated_at
        """,
        (node_id, summary, json.dumps(payload), now)
    )

def register_persona_dependency(persona_id: str, node_id: str) -> None:
    _ensure_kg_schema()
    db_execute(
        "INSERT OR IGNORE INTO kg_subscriptions (persona_id, node_id) VALUES (?, ?)",
        (persona_id, node_id)
    )
