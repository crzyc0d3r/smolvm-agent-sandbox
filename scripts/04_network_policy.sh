#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# shellcheck source=_lib.sh
source "${SCRIPT_DIR}/_lib.sh"
cd "${PROJECT_ROOT}"

banner "04 - Network isolation policy"
require_smolvm

echo "smolvm machines have no network access by default. --net opts a"
echo "machine into networking, and --allow-host narrows egress to a DNS"
echo "allowlist. This script runs three checks; TWO of them are EXPECTED"
echo "to fail - that expected failure is what proves the isolation boundary"
echo "works, and it is treated as a PASS below. This script's own exit code"
echo "is 0 only if all three checks behave exactly as expected."
echo ""

OVERALL_PASS=0

echo "--- Check 1/3: no network by default (expected to FAIL) ---"
echo "+ smolvm machine run --image alpine -- ping -c 1 1.1.1.1"
if smolvm machine run --image alpine -- ping -c 1 1.1.1.1; then
    echo "RESULT: FAIL (unexpected success - network should be off by default)"
    OVERALL_PASS=1
else
    echo "RESULT: PASS (failed as expected - no network without --net)"
fi
echo ""

echo "--- Check 2/3: allowlisted host (expected to SUCCEED) ---"
echo "+ smolvm machine run --net --image alpine --allow-host registry.npmjs.org -- wget -q -O /dev/null https://registry.npmjs.org"
if smolvm machine run --net --image alpine --allow-host registry.npmjs.org -- wget -q -O /dev/null https://registry.npmjs.org; then
    echo "RESULT: PASS (succeeded as expected - host is in the allowlist)"
else
    echo "RESULT: FAIL (unexpected failure - allowlisted host should be reachable)"
    OVERALL_PASS=1
fi
echo ""

echo "--- Check 3/3: non-allowlisted host (expected to FAIL) ---"
echo "+ smolvm machine run --net --image alpine --allow-host registry.npmjs.org -- wget -q -O /dev/null https://google.com"
if smolvm machine run --net --image alpine --allow-host registry.npmjs.org -- wget -q -O /dev/null https://google.com; then
    echo "RESULT: FAIL (unexpected success - non-allowlisted host should be blocked)"
    OVERALL_PASS=1
else
    echo "RESULT: PASS (failed as expected - host is not in the allowlist)"
fi
echo ""

banner "Network policy summary"
if [ "${OVERALL_PASS}" -eq 0 ]; then
    echo "All three checks behaved as expected."
    exit 0
fi

echo "One or more checks did NOT behave as expected - see RESULT lines above."
exit 1
