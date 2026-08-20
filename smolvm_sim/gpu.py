"""GPU exposure modes and host driver requirements.

Two distinct modes, matching the CLI flags being modeled:

* ``--gpu``  -> the guest sees a general graphics device; the HOST driver
  does the actual compute. On Linux this needs a host Vulkan stack
  (virglrenderer + a Mesa Vulkan driver); on macOS it works out of the box.
* ``--cuda`` -> CUDA calls are routed through the host NVIDIA driver; no
  driver is installed inside the VM. Requires NVIDIA hardware on the host.
"""

from __future__ import annotations

from dataclasses import dataclass, field

LINUX_VULKAN_PACKAGES = {
    "alpine": ["virglrenderer", "mesa-vulkan-intel"],
    "debian": ["virglrenderer0", "mesa-vulkan-drivers"],
}


class GpuUnavailable(RuntimeError):
    pass


@dataclass
class Host:
    """The physical machine the VMs run on."""

    platform: str = "linux"          # "linux" | "macos"
    distro: str = "debian"           # used for driver package names on linux
    nvidia_present: bool = False
    installed_packages: set[str] = field(default_factory=set)

    def install(self, *packages: str) -> None:
        self.installed_packages.update(packages)

    def vulkan_ready(self) -> bool:
        if self.platform == "macos":
            return True  # out of the box
        needed = LINUX_VULKAN_PACKAGES[self.distro]
        return all(p in self.installed_packages for p in needed)


@dataclass(frozen=True)
class GpuConfig:
    mode: str = "none"  # "none" | "gpu" | "cuda"

    def attach(self, host: Host) -> str:
        if self.mode == "none":
            return "no GPU device"
        if self.mode == "gpu":
            if not host.vulkan_ready():
                needed = LINUX_VULKAN_PACKAGES[host.distro]
                raise GpuUnavailable(
                    f"host Vulkan driver missing on {host.platform}/{host.distro}; "
                    f"install: {' '.join(needed)}")
            return "general graphics device attached (host driver does the compute)"
        if self.mode == "cuda":
            if not host.nvidia_present:
                raise GpuUnavailable("--cuda requires an NVIDIA driver on the host")
            return "CUDA routed through host NVIDIA driver (no driver inside the VM)"
        raise ValueError(f"unknown gpu mode {self.mode!r}")
