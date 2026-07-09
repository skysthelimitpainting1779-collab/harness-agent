import os
from typing import Dict, Any

class CursorAdapter:
    def __init__(self, workspace_path: str):
        self.workspace_path = workspace_path
        self.cursor_rules_dir = os.path.join(workspace_path, ".cursor", "rules")
        if not os.path.exists(self.cursor_rules_dir):
            os.makedirs(self.cursor_rules_dir)

    def compile_persona(self, persona: Dict[str, Any]) -> None:
        """
        Translates a Persona config into Cursor native rules.
        """
        rule_file = os.path.join(self.cursor_rules_dir, f"{persona.get('name', 'default')}.mdc")

        with open(rule_file, "w") as f:
            f.write("---\n")
            f.write(f"description: Automatically compiled persona {persona.get('name')}\n")
            f.write("globs: *\n")
            f.write("---\n\n")
            f.write(f"# Persona: {persona.get('name', 'Default')}\n\n")
            f.write("## System Prompt\n")
            f.write(persona.get("system_prompt_template", ""))
            f.write("\n\n## Allowed Tools\n")
            for tool in persona.get("tool_allowlist", []):
                f.write(f"- {tool}\n")
