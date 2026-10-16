#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# shellcheck source=_lib.sh
source "${SCRIPT_DIR}/_lib.sh"
cd "${PROJECT_ROOT}"

banner "03 - GPU-enabled VM check"
require_smolvm

echo "smolvm exposes the host GPU to guests via virtio-gpu / Venus"
echo "(Vulkan-over-virtio) using the --gpu flag. Host driver prerequisites:"
echo ""

case "$(uname -s)" in
    Linux)
        if [ -f /etc/alpine-release ]; then
            echo "  Detected Alpine Linux host. Install with:"
            echo "    apk add virglrenderer mesa-vulkan-intel"
            echo "  (use mesa-vulkan-ati instead of mesa-vulkan-intel on AMD hosts)"
        elif [ -f /etc/debian_version ]; then
            echo "  Detected Debian/Ubuntu host. Install with:"
            echo "    apt install virglrenderer0 mesa-vulkan-drivers"
        else
            echo "  Detected a Linux host of unknown distro. Common packages:"
            echo "    Alpine:        apk add virglrenderer mesa-vulkan-intel"
            echo "    Debian/Ubuntu: apt install virglrenderer0 mesa-vulkan-drivers"
        fi
        ;;
    Darwin)
        echo "  Detected macOS host. No extra driver install is needed -"
        echo "  virglrenderer and MoltenVK ship bundled in the smolvm distribution."
        ;;
    *)
        echo "  Unrecognized host OS ($(uname -s)) - GPU passthrough support varies."
        ;;
esac

echo ""
echo "Note: CUDA workloads on NVIDIA hardware use a separate --cuda flag"
echo "instead of --gpu. --cuda routes CUDA calls through the host's NVIDIA"
echo "driver via API remoting, so no CUDA driver install is required inside"
echo "the guest."
echo ""
echo "+ smolvm machine run --gpu --net --image python:3.12-alpine -- python3 -c \"import sys; print('GPU VM running Python', sys.version)\""
echo ""

if smolvm machine run --gpu --net --image python:3.12-alpine -- python3 -c "import sys; print('GPU VM running Python', sys.version)"; then
    echo ""
    echo "GPU check passed."
else
    gpu_rc=$?
    echo ""
    echo "WARNING: the GPU-enabled run failed (exit ${gpu_rc})."
    echo "This is expected on hosts without a compatible GPU/driver stack."
    echo "Treating this as non-fatal for the walkthrough - continuing."
    exit 0
fi
