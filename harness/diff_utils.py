import copy
from typing import Any, List, Dict

JSONPatch = List[Dict[str, Any]]

def apply_json_patch(doc: Any, patch: JSONPatch) -> Any:
    """
    Enforces deterministic RFC 6902 JSON patch applications for config deltas.
    Supports 'add', 'replace', and 'remove' operations.
    """
    new_doc = copy.deepcopy(doc)

    def _parse_path(path_str: str) -> List[str]:
        if not path_str.startswith('/'):
            raise ValueError(f"Invalid path: {path_str}. Must start with '/'")
        return [p.replace('~1', '/').replace('~0', '~') for p in path_str.split('/')][1:]

    def _resolve_parent(current: Any, segments: List[str]) -> tuple[Any, Any]:
        if not segments:
            raise ValueError("Empty path segments")
        curr = current
        for seg in segments[:-1]:
            if isinstance(curr, dict):
                if seg not in curr:
                    raise ValueError(f"Path segment {seg} not found")
                curr = curr[seg]
            elif isinstance(curr, list):
                idx = int(seg)
                curr = curr[idx]
            else:
                raise TypeError(f"Cannot resolve segment {seg} on non-container type")

        last = segments[-1]
        if isinstance(curr, list):
            try:
                return curr, int(last)
            except ValueError:
                if last == '-':
                    return curr, '-'
                raise ValueError(f"List index must be integer or '-', got {last}")
        return curr, last

    for op_idx, operation in enumerate(patch):
        op = operation.get("op")
        path = operation.get("path")
        if not op or not path:
            raise ValueError(f"Operation at index {op_idx} is missing 'op' or 'path'")

        segments = _parse_path(path)
        value = operation.get("value")

        if op == "add":
            if not segments:
                new_doc = value
                continue
            parent, key = _resolve_parent(new_doc, segments)
            if isinstance(parent, list):
                if key == '-':
                    parent.append(value)
                else:
                    parent.insert(key, value)
            else:
                parent[key] = value

        elif op == "replace":
            if not segments:
                new_doc = value
                continue
            parent, key = _resolve_parent(new_doc, segments)
            if isinstance(parent, list):
                if key == '-':
                    raise ValueError("Cannot replace index '-'")
                parent[key] = value
            else:
                if key not in parent:
                    raise ValueError(f"Key {key} not found for replace operation")
                parent[key] = value

        elif op == "remove":
            if not segments:
                raise ValueError("Cannot remove root element")
            parent, key = _resolve_parent(new_doc, segments)
            if isinstance(parent, list):
                if key == '-':
                    raise ValueError("Cannot remove index '-'")
                parent.pop(key)
            else:
                if key not in parent:
                    raise KeyError(f"Key {key} not found for remove operation")
                parent.pop(key)
        else:
            raise ValueError(f"Unsupported operation type: {op}")

    return new_doc
