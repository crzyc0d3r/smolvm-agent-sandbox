"""Scripted, fully offline run of the whole walkthrough against the simulator.

    python demo.py
"""

from __future__ import annotations

from smolvm_sim.gpu import GpuConfig, GpuUnavailable, Host
from smolvm_sim.machine import TYPICAL_VM_BOOT_MS, MicroVM
from smolvm_sim.network import NetworkDenied, NetworkPolicy
from smolvm_sim.pack import pack, restore

import tempfile
from pathlib import Path


def h(title: str) -> None:
    print(f"\n=== {title} " + "=" * max(0, 54 - len(title)))


def main() -> None:
    host = Host(platform="linux", distro="debian")

    h("1. ephemeral VM (nothing persists)")
    vm = MicroVM("alpine", network=NetworkPolicy(enabled=True), host=host)
    ms = vm.start()
    print(f"boot: {ms}ms (typical full VM: {TYPICAL_VM_BOOT_MS[0]}-{TYPICAL_VM_BOOT_MS[1]}ms)")
    print(vm.exec(["sh", "-c", "echo 'Hello from a microVM' && uname -a"]))
    vm.stop()

    h("2. persistent machine on python:3.12-alpine")
    agentvm = MicroVM("python:3.12-alpine", name="agentvm",
                      network=NetworkPolicy(enabled=True), host=host)
    agentvm.start()
    agentvm.write_file("/workspace/notes.txt", "agent scratch state")
    print(agentvm.exec(["python3", "--version"]), "| files:", list(agentvm.files))

    h("3. GPU: host driver gate, --gpu vs --cuda")
    gpu_vm = MicroVM("python:3.12-alpine", gpu=GpuConfig("gpu"), host=host)
    try:
        gpu_vm.start()
    except GpuUnavailable as e:
        print("before drivers:", e)
    host.install("virglrenderer0", "mesa-vulkan-drivers")
    gpu_vm.start()
    print("after drivers: ", gpu_vm.exec(["python3", "-c", "import sys; print('GPU VM running Python', sys.version)"]))
    cuda_host = Host(nvidia_present=True)
    cuda_vm = MicroVM("python:3.12-alpine", gpu=GpuConfig("cuda"), host=cuda_host)
    cuda_vm.start()
    print("cuda mode:     ", cuda_vm.boot_log[-1].split("; ")[1])

    h("4. network: default deny, then allow-list")
    for policy, target, label in [
        (NetworkPolicy(), "1.1.1.1", "no --net, ping 1.1.1.1"),
        (NetworkPolicy(True, frozenset({"registry.npmjs.org"})), "https://registry.npmjs.org", "allow-listed host"),
        (NetworkPolicy(True, frozenset({"registry.npmjs.org"})), "https://google.com", "host off the list"),
    ]:
        nvm = MicroVM("alpine", network=policy, host=host); nvm.start()
        cmd = ["ping", "-c", "1", target] if "ping" in label else ["wget", "-q", "-O", "/dev/null", target]
        try:
            nvm.exec(cmd); print(f"  {label}: ALLOWED")
        except NetworkDenied as e:
            print(f"  {label}: DENIED ({e})")

    h("5. pack -> portable artifact -> restore")
    with tempfile.TemporaryDirectory() as td:
        stub, art = pack(agentvm, Path(td) / "agentvm")
        print("artifacts:", stub.name, "+", art.name)
        copy_vm = restore(art, "agentvm-copy", host=host)
        copy_vm.start()
        print("restored exec:", copy_vm.exec(["python3", "--version"]),
              "| state carried:", copy_vm.files == agentvm.files)

    h("6. forking a live environment")
    forked = agentvm.fork("agentvm-b")
    forked.start()
    forked.write_file("/workspace/notes.txt", "fork diverged here")
    print("fork sees:    ", forked.exec(["cat", "/workspace/notes.txt"]))
    print("original sees:", agentvm.exec(["cat", "/workspace/notes.txt"]))

    h("7. elastic resources")
    peak = agentvm.observe_usage(3200)
    idle = agentvm.observe_usage(300)
    print(f"allocation follows usage: peak {peak} MiB -> idle {idle} MiB (rest returned to host)")

    h("8. the trilemma, runtime by runtime")
    rows = [
        ("container (shared kernel)", "no", "yes (some runtimes)", "no"),
        ("typical full VM", "yes", "rarely", "no"),
        ("microVM runtime (modeled here)", "yes", "yes (--gpu / --cuda)", "yes"),
    ]
    print(f"  {'runtime':34s} {'kernel isolation':17s} {'GPU inside':20s} fork live state")
    for r in rows:
        print(f"  {r[0]:34s} {r[1]:17s} {r[2]:20s} {r[3]}")


if __name__ == "__main__":
    main()
