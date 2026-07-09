import json
import os
from typing import Dict, Any

class ClaudeCodeAdapter:
    def __init__(self, workspace_path: str):
        self.workspace_path = workspace_path
        self.claude_dir = os.path.join(workspace_path, ".claude")
        if not os.path.exists(self.claude_dir):
            os.makedirs(self.claude_dir)

    def compile_persona(self, persona: Dict[str, Any]) -> None:
        """
        Translates a Persona config into Claude Code native instructions.
        """
        settings_path = os.path.join(self.claude_dir, "settings.json")
        markdown_path = os.path.join(self.workspace_path, "CLAUDE.md")

        # Write settings.json
        settings = {
            "customInstructions": persona.get("system_prompt_template", ""),
            "allowedTools": persona.get("tool_allowlist", [])
        }
        with open(settings_path, "w") as f:
            json.dump(settings, f, indent=2)

        # Write CLAUDE.md
        with open(markdown_path, "w") as f:
            f.write(f"# Persona: {persona.get('name', 'Default')}\n\n")
            f.write("## Instructions\n")
            f.write(persona.get("system_prompt_template", ""))
            f.write("\n\n## Allowed Tools\n")
            for tool in persona.get("tool_allowlist", []):
                f.write(f"- {tool}\n")
