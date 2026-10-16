#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# shellcheck source=_lib.sh
source "${SCRIPT_DIR}/_lib.sh"
cd "${PROJECT_ROOT}"

banner "05 - Pack a portable .smolmachine artifact"
require_smolvm

echo "Packing bakes an OCI image and its configuration into a self-contained"
echo "artifact: a small stub binary plus an accompanying .smolmachine state"
echo "file. Copy both files anywhere and they rehydrate the exact same"
echo "machine - no registry pull and no install step required."
echo ""

if [ -e "agentvm" ] || [ -e "agentvm.smolmachine" ]; then
    echo "Note: agentvm and/or agentvm.smolmachine already exist in"
    echo "${PROJECT_ROOT} and will be overwritten by this run."
    echo ""
fi

echo "+ smolvm pack create --image python:3.12-alpine -o ./agentvm"
echo ""

smolvm pack create --image python:3.12-alpine -o ./agentvm

echo ""
echo "Produced in ${PROJECT_ROOT}:"
echo "  agentvm             - stub binary (run directly with: ./agentvm)"
echo "  agentvm.smolmachine - state file the stub reads at boot"
echo ""
echo "Both are build output, ignored by this project's .gitignore, and are"
echo "what step 06 rehydrates into a brand-new named machine."
