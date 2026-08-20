"""Named-machine registry so CLI invocations persist across processes.

Ephemeral runs never touch the store; named machines live as one JSON file
each under the state directory (``SMOLVM_SIM_STATE`` or ``./state``).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from .gpu import GpuConfig, Host
from .machine import MicroVM
from .network import NetworkPolicy


def state_dir() -> Path:
    d = Path(os.environ.get("SMOLVM_SIM_STATE", "state"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _path(name: str) -> Path:
    return state_dir() / f"{name}.json"


def save(vm: MicroVM, started: bool | None = None) -> None:
    assert vm.name, "only named machines are persisted"
    record = vm.state() | {"name": vm.name,
                           "started": vm.running if started is None else started}
    _path(vm.name).write_text(json.dumps(record, indent=2, sort_keys=True))


def exists(name: str) -> bool:
    return _path(name).exists()


def load(name: str, host: Host | None = None) -> MicroVM:
    if not exists(name):
        raise FileNotFoundError(f"no machine named {name!r}; create it first")
    rec = json.loads(_path(name).read_text())
    vm = MicroVM(
        image_ref=rec["image"], name=name,
        network=NetworkPolicy(enabled=rec["network"]["enabled"],
                              allow_hosts=frozenset(rec["network"]["allow_hosts"])),
        gpu=GpuConfig(mode=rec["gpu_mode"]), host=host or Host(),
    )
    vm.files = dict(rec["files"]); vm.packages = set(rec["packages"])
    vm.running = rec.get("started", False)
    return vm


def remove(name: str) -> None:
    _path(name).unlink(missing_ok=True)


def list_machines() -> list[str]:
    return sorted(p.stem for p in state_dir().glob("*.json"))
