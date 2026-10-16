#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_lib.sh
source "${SCRIPT_DIR}/scripts/_lib.sh"
cd "${SCRIPT_DIR}"

banner "smolvm agent sandbox - full walkthrough (01-07)"

echo "This runs scripts/01 through scripts/07 in order."
echo ""
echo "scripts/00_install.sh is NOT included here - run it manually once,"
echo "first:"
echo ""
echo "  bash scripts/00_install.sh"
echo ""
echo "The walkthrough stops at the first hard failure and prints a summary."
echo "scripts/03_gpu_check.sh warns and continues past GPU failures (not"
echo "every host has a GPU), and scripts/04_network_policy.sh treats two"
echo "EXPECTED command failures as passing checks - see each script's own"
echo "output for details."

STEPS=(
    "01_smoke_test.sh"
    "02_create_agentvm.sh"
    "03_gpu_check.sh"
    "04_network_policy.sh"
    "05_pack.sh"
    "06_restore_from_pack.sh"
    "07_create_from_smolfile.sh"
)

RESULTS=()
HARD_FAILURE=0

for step in "${STEPS[@]}"; do
    echo ""
    echo ">>> scripts/${step}"
    if "${SCRIPT_DIR}/scripts/${step}"; then
        RESULTS+=("PASS  ${step}")
    else
        step_rc=$?
        RESULTS+=("FAIL  ${step} (exit ${step_rc})")
        HARD_FAILURE=1
        break
    fi
done

banner "Walkthrough summary"
for line in "${RESULTS[@]}"; do
    echo "  ${line}"
done
echo ""

if [ "${HARD_FAILURE}" -eq 1 ]; then
    echo "Stopped early after a hard failure. If the message above says"
    echo "'smolvm not found - run scripts/00_install.sh first', install the"
    echo "CLI with that script and re-run."
    exit 1
fi

echo "All steps completed."
exit 0
