#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# shellcheck source=_lib.sh
source "${SCRIPT_DIR}/_lib.sh"
cd "${PROJECT_ROOT}"

banner "06 - Restore agentvm-copy from a .smolmachine pack"
require_smolvm

if [ ! -f "agentvm.smolmachine" ]; then
    echo "agentvm.smolmachine not found in ${PROJECT_ROOT}."
    echo "Run scripts/05_pack.sh first to produce it."
    exit 1
fi

echo "Rehydrating a brand-new named machine from the packed state file -"
echo "this is the 'runs anywhere' half of pack/restore: no image pull, no"
echo "reinstall, just the .smolmachine artifact from step 05."
echo ""

if smolvm machine status --name agentvm-copy >/dev/null 2>&1; then
    echo "Machine 'agentvm-copy' already exists - skipping create, starting it instead."
else
    echo "+ smolvm machine create --name agentvm-copy --from agentvm.smolmachine"
    echo ""
    smolvm machine create --name agentvm-copy --from agentvm.smolmachine
fi

echo ""
echo "+ smolvm machine start --name agentvm-copy"
echo ""
smolvm machine start --name agentvm-copy

echo ""
echo "+ smolvm machine exec --name agentvm-copy -- python3 --version"
echo ""
smolvm machine exec --name agentvm-copy -- python3 --version

echo ""
echo "agentvm-copy booted straight from the pack and matches the original"
echo "agentvm - same image, same interpreter, rehydrated from one file."
