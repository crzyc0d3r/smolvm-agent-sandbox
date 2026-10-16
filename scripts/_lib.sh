#!/usr/bin/env bash
# Shared helpers for the smolvm agent sandbox walkthrough scripts.
#
# This file is meant to be sourced by the numbered scripts in this
# directory, not executed directly. It provides:
#   - banner()          a clear, consistent section header for script output
#   - require_smolvm()  the shared "smolvm not found" guard
#
# Every script in this walkthrough sources this file and calls
# require_smolvm() EXCEPT scripts/00_install.sh, which is the script
# responsible for installing smolvm in the first place.

banner() {
    echo ""
    echo "=================================================================="
    echo "  $*"
    echo "=================================================================="
    echo ""
}

require_smolvm() {
    if ! command -v smolvm >/dev/null 2>&1; then
        echo ""
        echo "smolvm not found - run scripts/00_install.sh first"
        echo ""
        exit 1
    fi
}
