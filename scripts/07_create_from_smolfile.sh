#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# shellcheck source=_lib.sh
source "${SCRIPT_DIR}/_lib.sh"
cd "${PROJECT_ROOT}"

banner "07 - Declarative variant: create from Smolfile"
require_smolvm

if [ ! -f "Smolfile" ]; then
    echo "Smolfile not found in ${PROJECT_ROOT}."
    exit 1
fi

echo "Everything step 02 configured with CLI flags (image, network, resource"
echo "sizing, allowlist) can also be declared once in a checked-in Smolfile -"
echo "the smolvm equivalent of a Dockerfile. See ./Smolfile in this project."
echo ""

if smolvm machine status --name agentvm-smolfile >/dev/null 2>&1; then
    echo "Machine 'agentvm-smolfile' already exists - skipping create, starting it instead."
else
    echo "+ smolvm machine create --name agentvm-smolfile -s Smolfile"
    echo ""
    smolvm machine create --name agentvm-smolfile -s Smolfile
fi

echo ""
echo "+ smolvm machine start --name agentvm-smolfile"
echo ""
smolvm machine start --name agentvm-smolfile

echo ""
echo "agentvm-smolfile is running, configured entirely from ./Smolfile -"
echo "identical machine shape to agentvm, defined declaratively instead of"
echo "via CLI flags."
