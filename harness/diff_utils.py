import copy

def _parse_pointer(pointer: str) -> list[str]:
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise ValueError("Invalid JSON pointer")
    parts = pointer.split("/")[1:]
    return [p.replace("~1", "/").replace("~0", "~") for p in parts]

def apply_json_patch(base_doc: dict, patch: list[dict]) -> dict:
    """Applies a JSON patch (RFC 6902) to the base_doc without mutating it."""
    doc = copy.deepcopy(base_doc)
    
    for op in patch:
        op_type = op.get("op")
        path = op.get("path")
        
        if op_type not in ("add", "replace", "remove"):
            continue 
            
        parts = _parse_pointer(path)
        
        if not parts:
            if op_type == "replace":
                doc = copy.deepcopy(op.get("value"))
            elif op_type == "add":
                doc = copy.deepcopy(op.get("value"))
            continue

        target = doc
        for i, part in enumerate(parts[:-1]):
            if isinstance(target, dict):
                if part not in target:
                    raise ValueError(f"Invalid path: {path}")
                target = target[part]
            elif isinstance(target, list):
                try:
                    idx = int(part)
                    target = target[idx]
                except (ValueError, IndexError):
                    raise ValueError(f"Invalid path: {path}")
            else:
                raise ValueError(f"Invalid path: {path}")
                
        last_part = parts[-1]
        
        if isinstance(target, dict):
            if op_type == "add":
                target[last_part] = copy.deepcopy(op.get("value"))
            elif op_type == "replace":
                if last_part not in target:
                    raise ValueError(f"Invalid path: {path}")
                target[last_part] = copy.deepcopy(op.get("value"))
            elif op_type == "remove":
                if last_part not in target:
                    raise ValueError(f"Invalid path: {path}")
                del target[last_part]
        elif isinstance(target, list):
            if op_type == "add":
                if last_part == "-":
                    target.append(copy.deepcopy(op.get("value")))
                else:
                    try:
                        idx = int(last_part)
                        if idx < 0 or idx > len(target):
                            raise ValueError(f"Invalid path: {path}")
                        target.insert(idx, copy.deepcopy(op.get("value")))
                    except ValueError:
                        raise ValueError(f"Invalid path: {path}")
            elif op_type == "replace":
                try:
                    idx = int(last_part)
                    if idx < 0 or idx >= len(target):
                        raise ValueError(f"Invalid path: {path}")
                    target[idx] = copy.deepcopy(op.get("value"))
                except ValueError:
                    raise ValueError(f"Invalid path: {path}")
            elif op_type == "remove":
                try:
                    idx = int(last_part)
                    if idx < 0 or idx >= len(target):
                        raise ValueError(f"Invalid path: {path}")
                    del target[idx]
                except ValueError:
                    raise ValueError(f"Invalid path: {path}")
        else:
            raise ValueError(f"Invalid path: {path}")

    return doc
