-- harness/schema.sql
CREATE TABLE IF NOT EXISTS personas (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE,
    system_prompt_template TEXT,
    tool_allowlist JSON,
    cost_threshold REAL,
    created_at INTEGER,
    updated_at INTEGER
);

CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id),
    memory_type TEXT CHECK(memory_type IN ('episodic', 'semantic', 'procedural', 'meta')),
    content TEXT,
    embedding BLOB,
    source_task_id TEXT,
    file_path TEXT,
    tokens_estimate INTEGER,
    created_at INTEGER
);

CREATE TABLE IF NOT EXISTS weakness_signatures (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id),
    failure_category TEXT,
    failure_mechanism TEXT,
    abstract_mechanism TEXT,
    severity REAL,
    occurrence_count INTEGER,
    first_observed_at INTEGER,
    last_observed_at INTEGER
);

CREATE TABLE IF NOT EXISTS harness_versions (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id),
    parent_version_id TEXT REFERENCES harness_versions(id),
    version_number INTEGER,
    harness_config JSON,
    is_active INTEGER CHECK(is_active IN (0, 1)),
    created_at INTEGER,
    held_in_pass_rate REAL,
    held_out_pass_rate REAL,
    regression_pass_rate REAL,
    avg_token_usage INTEGER
);

CREATE TABLE IF NOT EXISTS harness_proposals (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id),
    parent_version_id TEXT REFERENCES harness_versions(id),
    proposal_type TEXT,
    proposed_change JSON,
    rationale TEXT,
    targeted_weaknesses JSON,
    delta_in REAL,
    delta_ho REAL,
    delta_tokens REAL,
    cost_effectiveness REAL,
    regression_failures INTEGER,
    status TEXT CHECK(status IN ('pending', 'validated', 'rejected', 'shadow', 'accepted')),
    created_at INTEGER
);

CREATE TABLE IF NOT EXISTS regression_tests (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id),
    test_name TEXT,
    verifier_module TEXT,
    expected_outcome JSON,
    priority TEXT CHECK(priority IN ('critical', 'high', 'medium', 'low')),
    is_enabled INTEGER,
    last_passed_at INTEGER,
    consecutive_failures INTEGER
);

CREATE TABLE IF NOT EXISTS meta_proposals (
    id TEXT PRIMARY KEY,
    proposed_change JSON,
    rationale TEXT,
    delta_cross_persona REAL,
    status TEXT,
    created_at INTEGER
);

CREATE TABLE IF NOT EXISTS system_events (
    id TEXT PRIMARY KEY,
    event_type TEXT,
    payload JSON,
    created_at INTEGER
);

CREATE TABLE IF NOT EXISTS mcp_tool_log (
    id TEXT PRIMARY KEY,
    correlation_id TEXT,
    persona_id TEXT REFERENCES personas(id),
    tool_name TEXT,
    args JSON,
    result JSON,
    duration_ms INTEGER,
    error TEXT,
    created_at INTEGER
);

CREATE TABLE IF NOT EXISTS schema_drift_events (
    id TEXT PRIMARY KEY,
    tool_name TEXT,
    drift_type TEXT CHECK(drift_type IN ('breaking', 'non_breaking')),
    detected_at INTEGER
);

CREATE TABLE IF NOT EXISTS mcp_tool_schemas (
    tool_name TEXT PRIMARY KEY,
    schema_json JSON
);
