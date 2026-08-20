#!/usr/bin/env bash
# The real-CLI walkthrough (macOS / Linux with virtualization support).
# Every command below is the actual smolvm session the simulator models.
# Safe to run top to bottom on a machine with smolvm installed; each step
# is guarded so the script explains itself instead of failing blind.
set -uo pipefail

step() { printf '\n### %s\n' "$*"; }

if ! command -v smolvm >/dev/null 2>&1; then
  echo "smolvm is not installed. Install it first (macOS / Linux):"
  echo '  curl -sSL https://smolmachines.com/install.sh | bash'
  echo "Then re-run this script. (See https://github.com/smol-machines/smolvm)"
  exit 0
fi

step "Ephemeral VM: runs, prints, cleans itself up"
smolvm machine run --net --image alpine -- sh -c "echo 'Hello from a microVM' && uname -a"

step "Persistent machine on python:3.12-alpine"
smolvm machine create --net --image python:3.12-alpine --name agentvm || true  # ok if it already exists
smolvm machine start --name agentvm

step "GPU-enabled run (--gpu: general graphics device, host does the compute)"
# Linux hosts need a Vulkan stack first:
#   Alpine:        apk add virglrenderer mesa-vulkan-intel
#   Debian/Ubuntu: apt install virglrenderer0 mesa-vulkan-drivers
# macOS works out of the box. For CUDA on NVIDIA hardware use --cuda instead,
# which routes CUDA through the host NVIDIA driver (no driver inside the VM).
smolvm machine run --gpu --net --image python:3.12-alpine -- \
  python3 -c "import sys; print('GPU VM running Python', sys.version)" \
  || echo "(GPU step skipped: host driver not ready -- see the comment above)"

step "Network is off by default; allow-list specific hosts"
echo "-- no network: expected to fail"
smolvm machine run --image alpine -- ping -c 1 1.1.1.1 || echo "   denied (as designed)"
echo "-- allow-listed host: expected to succeed"
smolvm machine run --net --image alpine --allow-host registry.npmjs.org -- \
  wget -q -O /dev/null https://registry.npmjs.org && echo "   allowed"
echo "-- host off the list: expected to fail"
smolvm machine run --net --image alpine --allow-host registry.npmjs.org -- \
  wget -q -O /dev/null https://google.com || echo "   denied (as designed)"

step "Pack the environment into a portable artifact"
smolvm pack create --image python:3.12-alpine -o ./agentvm
ls -l agentvm agentvm.smolmachine

step "Anyone can rebuild the exact machine from the artifact"
smolvm machine create --name agentvm-copy --from agentvm.smolmachine || true
smolvm machine start --name agentvm-copy
smolvm machine exec --name agentvm-copy -- python3 --version

step "Done. (Forking a running machine is exposed via the runtime/SDK.)"
