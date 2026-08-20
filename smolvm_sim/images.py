"""A tiny OCI-style image catalog.

Real microVM runtimes boot any Docker Hub image without a Docker install.
The simulator models just enough of an image to make the walkthrough
faithful: which binaries exist inside, and what `python3 --version`-style
probes report.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Image:
    ref: str
    binaries: frozenset[str]
    python_version: str | None = None
    size_mib: int = 8

    def has(self, binary: str) -> bool:
        return binary in self.binaries


_COMMON = {"sh", "echo", "uname", "ping", "wget", "apk", "cat", "ls"}

CATALOG: dict[str, Image] = {
    "alpine": Image(ref="alpine", binaries=frozenset(_COMMON), size_mib=8),
    "python:3.12-alpine": Image(
        ref="python:3.12-alpine",
        binaries=frozenset(_COMMON | {"python3", "pip"}),
        python_version="3.12.6",
        size_mib=52,
    ),
}


def pull(ref: str) -> Image:
    """Resolve an image ref (no network involved in the simulator)."""
    try:
        return CATALOG[ref]
    except KeyError:
        raise ValueError(f"unknown image {ref!r}; catalog has: {sorted(CATALOG)}") from None
