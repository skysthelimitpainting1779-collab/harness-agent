import unittest
from harness.diff_utils import apply_json_patch

class TestJSONPatchCompiler(unittest.TestCase):
    def setUp(self):
        self.config = {
            "personas": {
                "qa_engineer": {
                    "tool_allowlist": ["git.diff", "filesystem.read"],
                    "system_prompt": "Assert always"
                }
            }
        }

    def test_replace_patch_operation(self):
        patch = [{"op": "replace", "path": "/personas/qa_engineer/system_prompt", "value": "New Prompt Specification"}]
        updated = apply_json_patch(self.config, patch)
        self.assertEqual(updated["personas"]["qa_engineer"]["system_prompt"], "New Prompt Specification")

    def test_add_patch_operation(self):
        patch = [{"op": "add", "path": "/personas/qa_engineer/tool_allowlist/2", "value": "postgresql.query"}]
        updated = apply_json_patch(self.config, patch)
        self.assertIn("postgresql.query", updated["personas"]["qa_engineer"]["tool_allowlist"])

    def test_invalid_path_value_error(self):
        patch = [{"op": "replace", "path": "/personas/missing_persona/prompt", "value": "Fail"}]
        with self.assertRaises(ValueError):
            apply_json_patch(self.config, patch)

if __name__ == "__main__":
    unittest.main()
