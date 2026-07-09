import json
from typing import List, Dict, Any

class GitFlowMergeResolver:
    """
    Implements a Git-flow 3-way merge conflict resolver for JSON Patches.
    """
    def resolve_patches(self, base_config: dict, patch_a: List[dict], patch_b: List[dict]) -> List[dict]:
        # A simple resolver that takes union of non-conflicting patches
        # For conflicting paths, patch_a takes precedence (e.g. higher priority persona)
        resolved = []
        paths_touched = set()

        for p in patch_a:
            resolved.append(p)
            paths_touched.add(p['path'])

        for p in patch_b:
            if p['path'] not in paths_touched:
                resolved.append(p)
                paths_touched.add(p['path'])

        return resolved
