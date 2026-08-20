"""Verification suite: `python selfcheck.py`. Exit code 0 = all pass."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from smolvm_sim.gpu import GpuConfig, GpuUnavailable, Host
from smolvm_sim.machine import DEFAULT_MEM_MIB, MicroVM
from smolvm_sim.network import NetworkDenied, NetworkPolicy
from smolvm_sim.pack import pack, restore

FAILURES: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" -- {detail}" if detail else ""))
    if not cond:
        FAILURES.append(name)


def main() -> int:
    host = Host(platform="linux", distro="debian")

    print("1. isolation and boot")
    a = MicroVM("alpine", host=host); b = MicroVM("alpine", host=host)
    ms_a, ms_b = a.start(), b.start()
    check("each VM gets its own kernel", a.kernel_id != b.kernel_id)
    check("boots stay under 200ms (simulated)", ms_a < 200 and ms_b < 200, f"{ms_a}ms / {ms_b}ms")
    check("guest cannot see host files", "no such file" in _err(lambda: a.exec(["cat", "/etc/host-secret"])))

    print("2. ephemeral vs persistent")
    a.write_file("/tmp/x", "1"); a.stop()
    fresh = MicroVM("alpine", host=host); fresh.start()
    check("ephemeral state does not leak into a new VM", "/tmp/x" not in fresh.files)

    print("3. network policy")
    off = MicroVM("alpine", host=host); off.start()
    check("default deny blocks ping", "network disabled" in _err(lambda: off.exec(["ping", "-c", "1", "1.1.1.1"])))
    allowed = MicroVM("alpine", host=host,
                      network=NetworkPolicy(True, frozenset({"registry.npmjs.org"})))
    allowed.start()
    ok = allowed.exec(["wget", "-q", "-O", "/dev/null", "https://registry.npmjs.org"])
    check("allow-listed host is reachable", "registry.npmjs.org" in ok)
    check("host off the list is refused", "not in allow-list" in _err(
        lambda: allowed.exec(["wget", "-q", "-O", "/dev/null", "https://google.com"])))

    print("4. GPU modes")
    g = MicroVM("python:3.12-alpine", gpu=GpuConfig("gpu"), host=Host(platform="linux", distro="debian"))
    check("--gpu requires host Vulkan driver on linux", "driver missing" in _err(g.start))
    g.host.install("virglrenderer0", "mesa-vulkan-drivers"); g.start()
    check("--gpu works once host drivers exist", g.running)
    check("macOS needs no extra installs", MicroVM("alpine", gpu=GpuConfig("gpu"),
          host=Host(platform="macos")).start() < 200)
    check("--cuda demands host NVIDIA driver", "NVIDIA" in _err(
        MicroVM("alpine", gpu=GpuConfig("cuda"), host=Host(nvidia_present=False)).start))

    print("5. pack / restore")
    src = MicroVM("python:3.12-alpine", name="agentvm", host=host)
    src.start(); src.packages.add("requests"); src.write_file("/workspace/a.py", "print(1)")
    with tempfile.TemporaryDirectory() as td:
        stub, art = pack(src, Path(td) / "agentvm")
        check("pack writes stub + .smolmachine", stub.exists() and art.name.endswith(".smolmachine"))
        cp = restore(art, "agentvm-copy", host=host)
        check("restore reproduces the exact state", cp.state()["files"] == src.state()["files"]
              and cp.state()["packages"] == src.state()["packages"])
        cp.start()
        check("restored machine executes", "3.12" in cp.exec(["python3", "--version"]))

    print("6. forking")
    fork = src.fork("agentvm-b"); fork.start()
    fork.write_file("/workspace/a.py", "print(2)")
    check("fork starts from the exact current state", fork.packages == src.packages)
    check("fork mutations never touch the original", src.files["/workspace/a.py"] == "print(1)")
    check("fork runs on its own kernel", fork.kernel_id != src.kernel_id)

    print("7. elastic resources")
    peak = src.observe_usage(3000); idle = src.observe_usage(250)
    check("allocation tracks usage and shrinks back", peak == 3000 and idle == 250)
    check("usage is capped at the default budget", src.observe_usage(99999) == DEFAULT_MEM_MIB)

    print("8. CLI end to end (subprocess)")
    env = dict(os.environ)
    with tempfile.TemporaryDirectory() as td:
        env["SMOLVM_SIM_STATE"] = td
        run = lambda *args: subprocess.run([sys.executable, "-m", "smolvm_sim.cli", *args],
                                           capture_output=True, text=True, env=env,
                                           cwd=Path(__file__).parent)
        r1 = run("machine", "run", "--net", "--image", "alpine", "--",
                 "sh", "-c", "echo Hello from a microVM && uname -a")
        check("ephemeral run works", r1.returncode == 0 and "Hello from a microVM" in r1.stdout)
        run("machine", "create", "--net", "--image", "python:3.12-alpine", "--name", "agentvm")
        run("machine", "start", "--name", "agentvm")
        r2 = run("machine", "exec", "--name", "agentvm", "--", "python3", "--version")
        check("named machine persists across processes", "3.12" in r2.stdout)
        r3 = run("pack", "create", "--image", "python:3.12-alpine", "-o", str(Path(td) / "agentvm"))
        r4 = run("machine", "create", "--name", "agentvm-copy", "--from", str(Path(td) / "agentvm.smolmachine"))
        run("machine", "start", "--name", "agentvm-copy")
        r5 = run("machine", "exec", "--name", "agentvm-copy", "--", "python3", "--version")
        check("pack -> create --from -> exec round-trips", r3.returncode == 0
              and r4.returncode == 0 and "3.12" in r5.stdout)

    print()
    if FAILURES:
        print(f"selfcheck: {len(FAILURES)} FAILURE(S): {FAILURES}")
        return 1
    print("selfcheck: all checks passed")
    return 0


def _err(fn) -> str:
    try:
        fn()
        return ""
    except (NetworkDenied, GpuUnavailable, RuntimeError) as e:
        return str(e)


if __name__ == "__main__":
    sys.exit(main())
