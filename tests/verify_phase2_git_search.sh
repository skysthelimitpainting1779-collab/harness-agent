#!/usr/bin/env bash
set -euo pipefail

TEMP_DIR=$(mktemp -d)
cd "$TEMP_DIR"
git init --initial-branch=master
git config user.name "Harness Core Admin"
git config user.email "harness-admin@entire.io"

echo "baseline commit" > README.md
git add README.md
git commit -m "Initial commit"

git checkout -b entire/checkpoints/v1
mkdir -p sessions
CORRELATION_ID="corr_stable_9999-8888-7777"
cat <<EOF > sessions/sess_01.json
{
  "session_id": "sess_x123",
  "correlation_id": "$CORRELATION_ID",
  "status": "fail",
  "usage": {"total_tokens": 850, "prompt_tokens": 700, "completion_tokens": 150},
  "tool_calls": [],
  "transcript": "[USER]: Run query."
}
EOF
git add sessions/sess_01.json
git commit -m "Captured session with $CORRELATION_ID"

git checkout master
echo "progressive development" > main.py
git add main.py
git commit -m "Development progress"

FOUND_PATH=$(git grep -l "$CORRELATION_ID" entire/checkpoints/v1)

if [[ "$FOUND_PATH" == "entire/checkpoints/v1:sessions/sess_01.json" ]]; then
    echo "✅ Phase 2 Telemetry Search Verification Passed! Stable UUID resolved successfully."
    exit 0
else
    echo "❌ Phase 2 Telemetry Search Verification Failed. Returned: $FOUND_PATH"
    exit 1
fi
