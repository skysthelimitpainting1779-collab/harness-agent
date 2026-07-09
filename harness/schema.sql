PRAGMA foreign_keys = ON;

-- Core Persona and Isolation
CREATE TABLE personas (
    id TEXT PRIMARY KEY,
    name TEXT,
    system_prompt_template TEXT,
    tool_allowlist TEXT,
    cost_threshold REAL
);

-- Hybrid Memory (Relational + Graphified)
CREATE TABLE memories (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id) ON DELETE CASCADE,
    memory_type TEXT CHECK(memory_type IN ('episodic', 'semantic', 'procedural', 'meta')),
    content TEXT,
    embedding F8_BLOB(384),
    source_task_id TEXT,
    file_path TEXT,
    tokens_estimate INTEGER,
    created_at TIMESTAMP,
    last_accessed_at TIMESTAMP,
    access_count INTEGER
);

-- Weakness Signatures from Mining
CREATE TABLE weakness_signatures (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id) ON DELETE CASCADE,
    failure_category TEXT,
    failure_mechanism TEXT,
    abstract_mechanism TEXT,
    severity REAL,
    occurrence_count INTEGER,
    first_observed_at TIMESTAMP,
    last_observed_at TIMESTAMP
);

-- Harness Versions and Proposals
CREATE TABLE harness_versions (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id) ON DELETE CASCADE,
    parent_version_id TEXT,
    version_number TEXT,
    harness_config TEXT,
    is_active INTEGER CHECK(is_active IN (0, 1)),
    created_at TIMESTAMP,
    held_in_pass_rate REAL,
    held_out_pass_rate REAL,
    regression_pass_rate REAL,
    avg_token_usage INTEGER
);

CREATE TABLE harness_proposals (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id) ON DELETE CASCADE,
    parent_version_id TEXT,
    proposal_type TEXT,
    proposed_change TEXT,
    rationale TEXT,
    targeted_weaknesses TEXT,
    delta_in REAL,
    delta_ho REAL,
    delta_tokens INTEGER,
    cost_effectiveness REAL,
    regression_failures TEXT,
    status TEXT CHECK(status IN ('pending', 'validated', 'rejected', 'shadow', 'accepted')),
    created_at TIMESTAMP
);

CREATE TABLE regression_tests (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id) ON DELETE CASCADE,
    test_name TEXT,
    verifier_module TEXT,
    expected_outcome TEXT,
    priority TEXT CHECK(priority IN ('critical', 'high', 'medium', 'low')),
    is_enabled INTEGER CHECK(is_enabled IN (0, 1)),
    last_passed_at TIMESTAMP,
    consecutive_failures INTEGER
);

CREATE TABLE tasks (
    id TEXT PRIMARY KEY,
    persona_id TEXT REFERENCES personas(id) ON DELETE CASCADE,
    current_harness_version_id TEXT,
    eval_split TEXT CHECK(eval_split IN ('none', 'held_in', 'held_out')),
    correlation_id TEXT UNIQUE,
    status TEXT,
    tokens_used INTEGER,
    created_at TIMESTAMP
);
