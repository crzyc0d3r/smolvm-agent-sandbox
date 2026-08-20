"""CLI mirroring the walkthrough commands.

    python -m smolvm_sim.cli machine run --net --image alpine -- sh -c "echo hi && uname -a"
    python -m smolvm_sim.cli machine create --net --image python:3.12-alpine --name agentvm
    python -m smolvm_sim.cli machine start --name agentvm
    python -m smolvm_sim.cli machine exec --name agentvm -- python3 --version
    python -m smolvm_sim.cli machine fork --name agentvm --as agentvm-b
    python -m smolvm_sim.cli pack create --image python:3.12-alpine -o ./agentvm
    python -m smolvm_sim.cli machine create --name agentvm-copy --from agentvm.smolmachine

(The real runtime exposes forking via runtime/SDK; the simulator surfaces it
on the CLI for convenience.)
"""

from __future__ import annotations

import argparse
import sys

from . import manager, pack as packmod
from .gpu import GpuConfig, Host
from .machine import MicroVM
from .network import NetworkPolicy


def _split_cmd(argv: list[str]) -> tuple[list[str], list[str]]:
    if "--" in argv:
        i = argv.index("--")
        return argv[:i], argv[i + 1:]
    return argv, []


def _vm_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--net", action="store_true")
    p.add_argument("--gpu", action="store_true")
    p.add_argument("--cuda", action="store_true")
    p.add_argument("--allow-host", action="append", default=[], dest="allow_hosts")
    p.add_argument("--image", default="alpine")


def _build(args, name=None) -> MicroVM:
    gpu = "cuda" if args.cuda else ("gpu" if args.gpu else "none")
    host = Host(platform="macos") if sys.platform == "darwin" else Host()
    if gpu == "gpu" and host.platform == "linux":
        host.install("virglrenderer0", "mesa-vulkan-drivers")  # sim host has drivers
    if gpu == "cuda":
        host.nvidia_present = True
    return MicroVM(image_ref=args.image, name=name,
                   network=NetworkPolicy(args.net, frozenset(args.allow_hosts)),
                   gpu=GpuConfig(gpu), host=host)


def main(argv: list[str] | None = None) -> int:
    argv, cmd = _split_cmd(list(sys.argv[1:] if argv is None else argv))
    ap = argparse.ArgumentParser(prog="smolvm-sim", description=__doc__)
    sub = ap.add_subparsers(dest="group", required=True)

    m = sub.add_parser("machine").add_subparsers(dest="action", required=True)
    for action in ("run", "create"):
        p = m.add_parser(action); _vm_flags(p)
        p.add_argument("--name"); p.add_argument("--from", dest="from_artifact")
    for action in ("start", "stop", "exec", "list"):
        p = m.add_parser(action)
        if action != "list":
            p.add_argument("--name", required=True)
    p = m.add_parser("fork"); p.add_argument("--name", required=True)
    p.add_argument("--as", dest="as_name", required=True)

    pk = sub.add_parser("pack").add_subparsers(dest="action", required=True)
    p = pk.add_parser("create"); _vm_flags(p)
    p.add_argument("-o", "--out", required=True); p.add_argument("--name")

    args = ap.parse_args(argv)

    if args.group == "machine" and args.action == "run":
        vm = _build(args)                       # ephemeral: nothing persisted
        ms = vm.start()
        print(f"[boot {ms}ms] " + vm.boot_log[-1])
        if cmd:
            print(vm.exec(cmd))
        vm.stop()
        return 0

    if args.group == "machine" and args.action == "create":
        if args.from_artifact:
            vm = packmod.restore(args.from_artifact, args.name)
        else:
            vm = _build(args, name=args.name)
        if not vm.name:
            ap.error("machine create requires --name")
        manager.save(vm, started=False)
        print(f"created machine {vm.name!r} from "
              f"{args.from_artifact or args.image} (persistent)")
        return 0

    if args.group == "machine" and args.action == "start":
        vm = manager.load(args.name)
        ms = vm.start(); manager.save(vm, started=True)
        print(f"[boot {ms}ms] {args.name} started")
        return 0

    if args.group == "machine" and args.action == "stop":
        vm = manager.load(args.name); vm.stop(); manager.save(vm, started=False)
        print(f"{args.name} stopped"); return 0

    if args.group == "machine" and args.action == "exec":
        vm = manager.load(args.name)
        if not vm.running:
            print(f"{args.name} is not started", file=sys.stderr); return 1
        print(vm.exec(cmd)); manager.save(vm, started=True)
        return 0

    if args.group == "machine" and args.action == "fork":
        vm = manager.load(args.name)
        clone = vm.fork(args.as_name); manager.save(clone, started=False)
        print(f"forked {args.name!r} -> {args.as_name!r} (independent copy)")
        return 0

    if args.group == "machine" and args.action == "list":
        for n in manager.list_machines():
            print(n)
        return 0

    if args.group == "pack" and args.action == "create":
        vm = manager.load(args.name) if args.name else _build(args)
        stub, art = packmod.pack(vm, args.out)
        print(f"wrote {stub} (stub) and {art} (portable machine state)")
        return 0

    ap.error("unhandled command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
