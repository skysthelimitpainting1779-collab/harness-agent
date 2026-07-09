import os
from agents.base_runtime import BaseRuntimeAdapter

class CursorAdapter(BaseRuntimeAdapter):
    def sync_configuration(self, harness_config: dict):
        super().sync_configuration(harness_config)
        
        persona_policies = harness_config.get("persona_policies", {})
        
        rules_dir = ".cursor/rules"
        os.makedirs(rules_dir, exist_ok=True)
        
        for rule_name, rule_content in persona_policies.items():
            rule_path = os.path.join(rules_dir, f"{rule_name}.mdc")
            with open(rule_path, "w", encoding="utf-8") as f:
                f.write(f"---\ndescription: {rule_name}\nglobs: *\n---\n\n{rule_content}")
