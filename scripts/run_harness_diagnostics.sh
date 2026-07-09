#!/usr/bin/env bash
set -euo pipefail

echo "==> Deploying local Git pre-push protection hook..."
chmod +x scripts/install_security_hooks.sh
./scripts/install_security_hooks.sh

echo "==> Running verification suites across all layers..."
python -m unittest discover -s tests -p "test_*.py"

echo "==> Executing Git Telemetry Search Validation..."
chmod +x tests/verify_phase2_git_search.sh
./tests/verify_phase2_git_search.sh

echo "======================================================="
echo "🎉 DIAGNOSTIC TEST RUN COMPLETED: HARNESS IS VERIFIED!"
echo "======================================================="
