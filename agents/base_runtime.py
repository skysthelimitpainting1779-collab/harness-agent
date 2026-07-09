from typing import Dict, Any
import os

class DummyRuntimeAdapter:
    def __init__(self, persona_config: Dict[str, Any]):
        self.persona_config = persona_config
        self.tool_allowlist = persona_config.get("tool_allowlist", [])

    def pre_tool_use_hook(self, tool_name: str, arguments: Dict[str, Any]) -> bool:
        if tool_name not in self.tool_allowlist:
            return False
        return True

    def lazy_load_skill_instructions(self, skill_path: str) -> str:
        """
        Parses Apache 2.0 SKILL.md persona templates lazily, loading full
        instructions only upon target persona activation.
        """
        if not os.path.exists(skill_path):
            raise FileNotFoundError(f"Skill file not found at {skill_path}")
            
        with open(skill_path, 'r', encoding='utf-8') as f:
            content = f.read()
            # Basic parsing of frontmatter vs content would go here
            return content
