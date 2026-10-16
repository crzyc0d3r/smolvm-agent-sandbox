#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# shellcheck source=_lib.sh
source "${SCRIPT_DIR}/_lib.sh"
cd "${PROJECT_ROOT}"

banner "02 - Persistent named VM: agentvm"
require_smolvm

echo "Unlike the ephemeral VM in step 01, a named machine keeps its disk"
echo "between runs - installed packages and files survive stop/start cycles."
echo "This step is idempotent: if agentvm already exists, it is reused."
echo ""

if smolvm machine status --name agentvm >/dev/null 2>&1; then
    echo "Machine 'agentvm' already exists - skipping create, starting it instead."
else
    echo "+ smolvm machine create --net --image python:3.12-alpine --name agentvm"
    echo ""
    smolvm machine create --net --image python:3.12-alpine --name agentvm
fi

echo ""
echo "+ smolvm machine start --name agentvm"
echo ""
smolvm machine start --name agentvm

echo ""
echo "agentvm is running. Use 'smolvm machine exec --name agentvm -- <cmd>'"
echo "to run commands in it, or 'smolvm machine stop --name agentvm' when done."
