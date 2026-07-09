import unittest
import sqlite3
import os
from harness.db import DatabaseManager

class TestDatabaseConstraints(unittest.TestCase):
    def setUp(self):
        self.db_path = "scratch_test_harness.db"
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        self.db = DatabaseManager(self.db_path)

        with open("harness/schema.sql", "r") as f:
            schema_ddl = f.read()
        self.db.db_execute_script(schema_ddl)
        
        # Insert a dummy persona to satisfy foreign keys
        self.db.db_execute(
            "INSERT INTO personas (id, name, system_prompt_template, tool_allowlist, cost_threshold) VALUES (?, ?, ?, ?, ?)",
            ("p1", "test_persona", "prompt", "[]", 0.05)
        )

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_eval_split_constraint_failure(self):
        # Enforce split validation boundary at SQLite engine level
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.db_execute(
                "INSERT INTO tasks (id, persona_id, eval_split, correlation_id) VALUES (?, ?, ?, ?);",
                ("task_01", "p1", "unauthorized_split_name", "corr_1")
            )

    def test_raw_telemetry_table_absence(self):
        # Ensure execution trace tables do not exist in SQLite
        res = self.db.db_query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('execution_traces', 'tool_calls');"
        )
        self.assertEqual(len(res), 0, "Telemetry tables found in SQLite! Ripped out telemetry rule violated.")

if __name__ == "__main__":
    unittest.main()
