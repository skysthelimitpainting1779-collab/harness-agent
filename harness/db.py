import sqlite3
import os
import json
import time
import uuid
try:
    from dotenv import load_dotenv
    load_dotenv(".env.local")
except ImportError:
    pass

# Path to the sqlite database
DB_PATH = os.environ.get("HARNESS_DB_PATH", "harness.db")
TURSO_URL = os.environ.get("TURSO_DATABASE_URL")
TURSO_TOKEN = os.environ.get("TURSO_AUTH_TOKEN")
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")

def get_connection():
    """Returns a new sqlite3/libsql connection with foreign keys enabled."""
    if TURSO_URL and TURSO_TOKEN:
        import libsql
        conn = libsql.connect(TURSO_URL, auth_token=TURSO_TOKEN)
    else:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def db_query(sql: str, params: list = None) -> list[dict]:
    """Executes a SELECT query and returns the results as a list of dicts."""
    if params is None:
        params = []
    
    with get_connection() as conn:
        cursor = conn.execute(sql, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

def db_execute(sql: str, params: list = None) -> None:
    """Executes an INSERT/UPDATE/DELETE query."""
    if params is None:
        params = []
        
    with get_connection() as conn:
        conn.execute(sql, params)
        conn.commit()

def db_initialize_schema() -> None:
    """Initializes the database schema and seeds a default persona."""
    with get_connection() as conn:
        # Load and execute the schema.sql file
        if os.path.exists(SCHEMA_PATH):
            with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
                schema_sql = f.read()
            conn.executescript(schema_sql)
        else:
            raise FileNotFoundError(f"Schema file not found at {SCHEMA_PATH}")
        
        # Seed default persona if none exists
        cursor = conn.execute("SELECT COUNT(*) FROM personas")
        count = cursor.fetchone()[0]
        
        if count == 0:
            default_persona_id = str(uuid.uuid4())
            now = int(time.time())
            conn.execute(
                """
                INSERT INTO personas (id, name, system_prompt_template, tool_allowlist, cost_threshold, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    default_persona_id,
                    "default",
                    "You are a helpful AI assistant.",
                    json.dumps(["read_file", "write_file", "run_command"]),
                    1.0,
                    now,
                    now
                )
            )
        
        conn.commit()
