class BaseRuntimeAdapter:
    def __init__(self):
        self.hooks = {
            "decide": [],
            "transform": [],
            "inspect": []
        }
        self.hook_order_index = 0
        self.tool_allowlist = []
        
    def register_hook(self, stage: str, hook_fn):
        if stage not in self.hooks:
            raise ValueError(f"Unknown hook stage: {stage}")
        self.hooks[stage].append(hook_fn)
        
    def execute_task(self, task: dict):
        pass
        
    def inject_context(self, context: list):
        pass
        
    def sync_configuration(self, harness_config: dict):
        self.tool_allowlist = harness_config.get("tool_allowlist", [])
        
        # Register a strict whitelist decide hook automatically based on sync
        def whitelist_check(tool_name, args):
            if tool_name not in self.tool_allowlist:
                raise PermissionError(f"Tool {tool_name} is not in the allowlist. Blocked immediately.")
            return True
            
        # We prepend it so it's the very first decide hook
        self.hooks["decide"].insert(0, whitelist_check)
        
    def run_hooks(self, tool_name: str, args: dict):
        """Runs the registered hooks in sequence: decide -> transform -> inspect."""
        # Decide phase
        for hook in self.hooks["decide"]:
            self.hook_order_index += 1
            if not hook(tool_name, args):
                raise PermissionError(f"Tool {tool_name} blocked by Decide hook at index {self.hook_order_index}.")
                
        # Transform phase
        for hook in self.hooks["transform"]:
            self.hook_order_index += 1
            args = hook(tool_name, args)
            
        # Inspect phase
        for hook in self.hooks["inspect"]:
            self.hook_order_index += 1
            hook(tool_name, args)
            
        return args
