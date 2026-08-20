"""The microVM itself: own kernel, fast boot, elastic resources, forking.

Every machine gets a full VM boundary (modeled as a private kernel id and a
private filesystem dict), boots in well under 200 simulated milliseconds,
defaults to 4 vCPUs / 8 GiB, returns memory it is not using, and can be
forked: an exact, independent copy of its current state.
"""

from __future__ import annotations

import copy
import hashlib
import itertools
from dataclasses import dataclass, field

from .gpu import GpuConfig, Host
from .images import Image, pull
from .network import NetworkPolicy

_vm_counter = itertools.count(1)

DEFAULT_VCPUS = 4
DEFAULT_MEM_MIB = 8192
TYPICAL_VM_BOOT_MS = (15_000, 30_000)


class ExecError(RuntimeError):
    pass


def _boot_ms(seed: str) -> int:
    """Deterministic sub-200ms boot time per machine identity."""
    h = int(hashlib.sha256(seed.encode()).hexdigest(), 16)
    return 90 + h % 100  # 90..189 ms


@dataclass
class MicroVM:
    image_ref: str
    name: str | None = None                  # None -> ephemeral
    network: NetworkPolicy = field(default_factory=NetworkPolicy)
    gpu: GpuConfig = field(default_factory=GpuConfig)
    host: Host = field(default_factory=Host)

    vm_id: int = field(default_factory=lambda: next(_vm_counter))
    running: bool = False
    files: dict[str, str] = field(default_factory=dict)
    packages: set[str] = field(default_factory=set)
    mem_used_mib: int = 256
    mem_allocated_mib: int = 256
    boot_log: list[str] = field(default_factory=list)

    # -- identity ----------------------------------------------------------
    @property
    def kernel_id(self) -> str:
        """Each VM runs its OWN kernel -- nothing is shared with the host."""
        return f"kernel-{self.vm_id}"

    @property
    def image(self) -> Image:
        return pull(self.image_ref)

    # -- lifecycle ---------------------------------------------------------
    def start(self) -> int:
        ms = _boot_ms(f"{self.vm_id}:{self.name or 'ephemeral'}")
        gpu_state = self.gpu.attach(self.host)  # raises if host drivers missing
        self.running = True
        self.boot_log.append(
            f"vm{self.vm_id} [{self.kernel_id}] booted {self.image_ref} in {ms}ms; "
            f"{gpu_state}; {self.network.describe()}")
        return ms

    def stop(self) -> None:
        self.running = False
        self.mem_allocated_mib = 0

    # -- elastic resources ---------------------------------------------------
    def observe_usage(self, mem_used_mib: int) -> int:
        """Allocation follows real usage (capped at the default) and shrinks
        again when usage drops -- unused memory goes back to the host."""
        self.mem_used_mib = min(mem_used_mib, DEFAULT_MEM_MIB)
        self.mem_allocated_mib = self.mem_used_mib
        return self.mem_allocated_mib

    # -- exec ----------------------------------------------------------------
    def exec(self, argv: list[str]) -> str:
        if not self.running:
            raise ExecError(f"vm{self.vm_id} is not running")
        binary = argv[0]
        if binary == "sh" and argv[1:2] == ["-c"]:
            return self._exec_shell(argv[2])
        if not (self.image.has(binary) or binary in self.packages):
            raise ExecError(f"{binary}: not found in {self.image_ref}")
        if binary == "ping":
            self.network.check(argv[-1]); return f"1 packet transmitted to {argv[-1]}, 1 received"
        if binary == "wget":
            host = argv[-1].split("//")[-1].split("/")[0]
            self.network.check(host); return f"saved output from {host}"
        if binary == "python3":
            if "-c" in argv:
                code = argv[argv.index("-c") + 1]
                if "sys.version" in code:
                    return f"GPU VM running Python {self.image.python_version}" \
                        if self.gpu.mode != "none" else f"Python {self.image.python_version}"
                return "(python ran)"
            if "--version" in argv:
                return f"Python {self.image.python_version}"
            return "(python ran)"
        if binary == "uname":
            return f"Linux vm{self.vm_id} {self.kernel_id} (guest kernel, not the host's)"
        if binary == "apk" and argv[1:2] == ["add"]:
            self.packages.update(argv[2:]); return "installed: " + " ".join(argv[2:])
        if binary == "echo":
            return " ".join(argv[1:]).strip("'\"")
        if binary == "cat":
            path = argv[1]
            if path not in self.files:
                raise ExecError(f"cat: {path}: no such file (host files are invisible in here)")
            return self.files[path]
        return f"({binary} ran)"

    def _exec_shell(self, script: str) -> str:
        return "\n".join(self.exec(part.strip().split()) for part in script.split("&&"))

    def write_file(self, path: str, content: str) -> None:
        self.files[path] = content

    # -- forking ---------------------------------------------------------------
    def fork(self, new_name: str) -> "MicroVM":
        """Exact copy of the CURRENT state, running independently from here.

        Like forking a repo: the copy starts from the same files/packages,
        and nothing done inside it ever touches the original.
        """
        clone = copy.deepcopy(self)
        clone.vm_id = next(_vm_counter)
        clone.name = new_name
        clone.boot_log = list(self.boot_log) + [f"forked from vm{self.vm_id} as {new_name!r}"]
        return clone

    # -- snapshot for pack/restore ----------------------------------------------
    def state(self) -> dict:
        return {
            "image": self.image_ref,
            "files": dict(self.files),
            "packages": sorted(self.packages),
            "network": {"enabled": self.network.enabled,
                        "allow_hosts": sorted(self.network.allow_hosts)},
            "gpu_mode": self.gpu.mode,
        }
