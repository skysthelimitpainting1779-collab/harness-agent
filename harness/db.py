import sqlite3
import os
from typing import List, Dict, Any, Optional

class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def db_query(self, sql: str, params: tuple = None) -> List[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cur = conn.execute(sql, params or ())
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def db_execute(self, sql: str, params: tuple = None) -> None:
        conn = self._get_conn()
        try:
            with conn:
                conn.execute(sql, params or ())
        finally:
            conn.close()

    def db_execute_script(self, sql_script: str) -> None:
        conn = self._get_conn()
        try:
            with conn:
                conn.executescript(sql_script)
        finally:
            conn.close()

def db_initialize_schema(db_path: str, schema_path: str) -> None:
    db = DatabaseManager(db_path)
    with open(schema_path, "r") as f:
        db.db_execute_script(f.read())
