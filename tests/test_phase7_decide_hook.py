import unittest
from agents.base_runtime import DummyRuntimeAdapter

class TestLifecycleDecideHook(unittest.TestCase):
    def test_unwhitelisted_tool_execution_rejection(self):
        # QA engineer persona with locked tools
        persona_config = {
            "persona_id": "qa_engineer",
            "tool_allowlist": ["git.diff", "filesystem.read"]
        }
        adapter = DummyRuntimeAdapter(persona_config)

        # Attempting to call an unwhitelisted tool
        allowed = adapter.pre_tool_use_hook(tool_name="postgresql.query", arguments={})

        self.assertFalse(
            allowed,
            "Decide hook failed to block unwhitelisted tool call! Persona boundary breached."
        )

if __name__ == "__main__":
    unittest.main()
