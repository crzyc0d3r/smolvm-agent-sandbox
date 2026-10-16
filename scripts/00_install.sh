#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# shellcheck source=_lib.sh
source "${SCRIPT_DIR}/_lib.sh"
cd "${PROJECT_ROOT}"

banner "00 - Install the smolvm CLI"

# NOTE: this script is intentionally the one exception in this project that
# does NOT call require_smolvm() first - its whole job is to install smolvm,
# so it cannot assume smolvm is already on PATH.

echo "smolvm ships as a single binary with an official installer script for"
echo "macOS and Linux. Windows is not covered by that installer: download the"
echo "windows-x86_64 release archive from GitHub Releases instead, unzip it,"
echo "and run smolvm.exe (requires the Windows Hypervisor Platform feature)."
echo "  https://github.com/smol-machines/smolvm/releases"
echo ""

if command -v smolvm >/dev/null 2>&1; then
    echo "smolvm is already installed at: $(command -v smolvm)"
    echo "Skipping install step. Installed version:"
    smolvm --version 2>/dev/null || true
    exit 0
fi

case "$(uname -s)" in
    Linux|Darwin)
        echo "Detected $(uname -s). Running the official installer:"
        echo ""
        echo "+ curl -sSL https://smolmachines.com/install.sh | bash"
        echo ""
        curl -sSL https://smolmachines.com/install.sh | bash
        echo ""
        echo "Install step finished. Open a new shell (or re-source your"
        echo "profile) so smolvm is on PATH, then verify with:"
        echo "  smolvm --version"
        ;;
    *)
        echo "Unrecognized host OS: $(uname -s)"
        echo "If this is Windows (Git Bash / MSYS / Cygwin), use the GitHub"
        echo "Releases path noted above instead of this installer script."
        exit 1
        ;;
esac
