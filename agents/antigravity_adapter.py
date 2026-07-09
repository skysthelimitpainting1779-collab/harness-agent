import os
from pathlib import Path
from agents.base_runtime import BaseRuntimeAdapter

class AntiGravityAdapter(BaseRuntimeAdapter):
    def sync_configuration(self, harness_config: dict):
        super().sync_configuration(harness_config)
        
        # AntiGravity reads project-scoped behavioral rules from the `.agents/` directory
        agents_dir = Path(".agents")
        agents_dir.mkdir(parents=True, exist_ok=True)
        
        policies = harness_config.get("validation_rules", {})
        allowed_tools = harness_config.get("tool_allowlist", [])
        
        # Construct the AGENTS.md rule file
        content = "# AntiGravity Harness Rules\n\n"
        content += "You are operating under the Universal Agentic OS Harness. You MUST obey the following strictures:\n\n"
        
        content += "## 1. Allowed Tool Whitelist\n"
        content += "You may only use the following tools. If a tool is not on this list, you must not use it:\n"
        for tool in allowed_tools:
            content += f"- `{tool}`\n"
            
        content += "\n## 2. Validation Policies\n"
        for rule_name, rule_content in policies.items():
            content += f"### {rule_name}\n{rule_content}\n\n"
            
        # Write directly to the workspace customization root
        (agents_dir / "AGENTS.md").write_text(content, encoding="utf-8")
