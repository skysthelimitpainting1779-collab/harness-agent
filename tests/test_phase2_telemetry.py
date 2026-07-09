import unittest
import subprocess
import tempfile
import os
import json
from harness.entire_parser import EntireTelemetryParser

class TestTelemetryParser(unittest.TestCase):
    def setUp(self):
        # We need a real git repo for this test to work, since entire_parser uses git subprocesses.
        # But setting up a full git repo in a unit test can be flaky if git is not configured.
        # We'll mock subprocess.run to simulate git grep and git show.
        pass

    def test_stable_uuid_lookup(self):
        # Mocking subprocess behavior for git grep and show
        original_run = subprocess.run
        
        def mock_run(cmd, *args, **kwargs):
            class MockResult:
                def __init__(self, stdout):
                    self.stdout = stdout
            
            if cmd[0] == "git" and cmd[1] == "grep":
                return MockResult("entire/checkpoints/v1:sessions/sess_x123.json\n")
            elif cmd[0] == "git" and cmd[1] == "show":
                mock_json = {
                    "session_id": "sess_x123",
                    "correlation_id": "corr_999",
                    "status": "success",
                    "total_tokens": 100,
                    "prompt_tokens": 50,
                    "completion_tokens": 50,
                    "tool_calls": [],
                    "transcript": "mock transcript"
                }
                return MockResult(json.dumps(mock_json))
            return original_run(cmd, *args, **kwargs)
            
        subprocess.run = mock_run
        
        try:
            parser = EntireTelemetryParser()
            session = parser.get_session("corr_999")
            self.assertEqual(session["session_id"], "sess_x123")
            self.assertEqual(session["status"], "success")
        finally:
            subprocess.run = original_run

if __name__ == "__main__":
    unittest.main()
