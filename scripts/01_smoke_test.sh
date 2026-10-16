#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# shellcheck source=_lib.sh
source "${SCRIPT_DIR}/_lib.sh"
cd "${PROJECT_ROOT}"

banner "01 - Smoke test: ephemeral microVM"
require_smolvm

echo "Booting a throwaway Alpine microVM, running one command inside it, and"
echo "tearing the VM down automatically on exit. Nothing here is persisted -"
echo "this just proves smolvm can boot and run a guest on this host."
echo ""
echo "+ smolvm machine run --net --image alpine -- sh -c \"echo 'Hello from a microVM' && uname -a\""
echo ""

smolvm machine run --net --image alpine -- sh -c "echo 'Hello from a microVM' && uname -a"

echo ""
echo "Smoke test complete - the microVM has already been torn down."
