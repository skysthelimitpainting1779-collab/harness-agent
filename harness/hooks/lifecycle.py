class LifecycleHooks:
    def pre_tool_use(self, tool_name: str, allowlist: list) -> bool:
        return tool_name in allowlist
