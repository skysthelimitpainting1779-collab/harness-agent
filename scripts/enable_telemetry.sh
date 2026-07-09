#!/usr/bin/env bash
set -euo pipefail

if ! command -v entire &> /dev/null; then
    echo "Error: 'entire' CLI is not available in PATH." >&2
    exit 1
fi

entire enable
