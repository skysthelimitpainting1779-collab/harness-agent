import os
from agents.base_runtime import BaseRuntimeAdapter

class ClaudeCodeAdapter(BaseRuntimeAdapter):
    def sync_configuration(self, harness_config: dict):
        super().sync_configuration(harness_config)
        
        whitelist = harness_config.get("tool_allowlist", [])
        content = "# Claude Configuration\n\nAllowed Tools:\n"
        for tool in whitelist:
            content += f"- {tool}\n"
            
        with open("CLAUDE.md", "w", encoding="utf-8") as f:
            f.write(content)
