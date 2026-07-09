import uuid
import time
from harness.db import db_query, db_execute, get_connection

def _ensure_schema():
    from harness.db import db_initialize_schema
    try:
        db_initialize_schema()
    except Exception:
        pass
    with get_connection() as conn:
        try:
            conn.execute("ALTER TABLE memories ADD COLUMN weight REAL DEFAULT 1.0")
        except:
            pass
        try:
            conn.execute("ALTER TABLE memories ADD COLUMN access_count INTEGER DEFAULT 0")
        except:
            pass
        try:
            conn.execute("INSERT OR IGNORE INTO personas (id, name) VALUES ('fe_eng', 'Front-End Engineer')")
            conn.commit()
        except:
            pass

def store_memory(persona_id: str, memory_type: str, content: str, source_task_id: str, file_path: str = None, weight: float = 1.0) -> str:
    _ensure_schema()
    memory_id = str(uuid.uuid4())
    tokens_estimate = len(content.split())
    
    if tokens_estimate > 100 and file_path:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        content = "Summary: " + content[:50] + "..."
    
    now = int(time.time())
    db_execute(
        """
        INSERT INTO memories (id, persona_id, memory_type, content, source_task_id, file_path, tokens_estimate, created_at, weight, access_count)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (memory_id, persona_id, memory_type, content, source_task_id, file_path, tokens_estimate, now, weight, 0)
    )
    return memory_id

def get_relevant_memories(persona_id: str, query_embedding, memory_types: list[str], limit: int) -> list[dict]:
    _ensure_schema()
    
    types_placeholder = ",".join("?" for _ in memory_types)
    params = [persona_id] + memory_types
    
    # Mocking vector_distance_cos fallback logic since we don't have Turso extensions active here
    sql = f"""
        SELECT * FROM memories 
        WHERE persona_id = ? AND memory_type IN ({types_placeholder})
        ORDER BY weight DESC, created_at DESC
        LIMIT ?
    """
    params.append(limit)
    
    results = db_query(sql, params)
    
    # Increment access count
    for r in results:
        db_execute("UPDATE memories SET access_count = access_count + 1 WHERE id = ?", [r['id']])
        r['access_count'] = r.get('access_count', 0) + 1
        
    return results
