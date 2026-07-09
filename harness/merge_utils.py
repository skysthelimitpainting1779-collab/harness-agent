def three_way_merge(base_config: dict, ours_config: dict, theirs_config: dict) -> tuple[dict, dict]:
    candidate_config = {}
    conflicts = {}

    all_keys = set(base_config.keys()) | set(ours_config.keys()) | set(theirs_config.keys())
    
    for key in all_keys:
        base_val = base_config.get(key)
        ours_val = ours_config.get(key)
        theirs_val = theirs_config.get(key)
        
        # If ours hasn't modified a path but theirs did, apply theirs.
        if ours_val == base_val:
            if theirs_val != base_val:
                candidate_config[key] = theirs_val
            else:
                candidate_config[key] = base_val
        # If both modified to the same value, apply it.
        elif ours_val == theirs_val:
            candidate_config[key] = ours_val
        # If both modified a path to different values, flag it as a conflict
        else:
            if theirs_val != base_val:
                conflicts[key] = {"ours": ours_val, "theirs": theirs_val, "base": base_val}
            else:
                candidate_config[key] = ours_val

    candidate_config = {k: v for k, v in candidate_config.items() if v is not None}
    
    return candidate_config, conflicts
