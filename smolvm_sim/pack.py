"""Pack a machine's entire state into a portable artifact, and restore it.

``pack`` produces two files, mirroring the real workflow:

* ``<out>`` -- a small self-contained stub (here: a launcher script text);
* ``<out>.smolmachine`` -- a tar holding ``manifest.json`` with everything
  needed to rebuild the environment exactly as it is now.

Anyone with the ``.smolmachine`` file can create a named machine from it and
get the same setup -- no image pull, no extra steps.
"""

from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

from .gpu import GpuConfig, Host
from .machine import MicroVM
from .network import NetworkPolicy

STUB = "#!/bin/sh\n# self-contained stub: boots the machine described by {name}.smolmachine\n"


def pack(vm: MicroVM, out: str | Path) -> tuple[Path, Path]:
    out = Path(out)
    stub_path = out
    art_path = out.with_suffix(out.suffix + ".smolmachine") if out.suffix else Path(str(out) + ".smolmachine")
    manifest = json.dumps(vm.state(), indent=2, sort_keys=True).encode()
    with tarfile.open(art_path, "w") as tar:
        info = tarfile.TarInfo("manifest.json")
        info.size = len(manifest)
        tar.addfile(info, io.BytesIO(manifest))
    stub_path.write_text(STUB.format(name=out.name))
    return stub_path, art_path


def restore(artifact: str | Path, name: str, host: Host | None = None) -> MicroVM:
    with tarfile.open(artifact) as tar:
        member = tar.extractfile("manifest.json")
        assert member is not None
        state = json.load(member)
    vm = MicroVM(
        image_ref=state["image"],
        name=name,
        network=NetworkPolicy(enabled=state["network"]["enabled"],
                              allow_hosts=frozenset(state["network"]["allow_hosts"])),
        gpu=GpuConfig(mode=state["gpu_mode"]),
        host=host or Host(),
    )
    vm.files = dict(state["files"])
    vm.packages = set(state["packages"])
    return vm
