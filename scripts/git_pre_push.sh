#!/usr/bin/env bash
set -euo pipefail

echo "Executing Harness Pre-Push Hook..."

# 1. Run core tests
echo "Running core validation tests..."
python -m unittest tests.test_regression_gate || { echo "ERROR: Core tests failed! Push rejected."; exit 1; }

# 2. Secret-scanning checks on staged changes
echo "Scanning staged files for exposed secrets..."
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if git diff --cached | grep -qiE "(API_KEY|PASSWORD|harness\.db)"; then
        echo "ERROR: Secrets or sensitive database files detected in staged changes! Push rejected."
        exit 1
    fi
else
    echo "Warning: Not a git repository, skipping secret scan."
fi

echo "Pre-push validation passed. Safe to push."
exit 0
