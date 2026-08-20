"""Guest networking: off by default, allow-list when enabled.

The rule set mirrors the runtime being modeled:

* no ``--net``  -> the guest has no route out at all;
* ``--net``     -> outbound traffic allowed;
* ``--net`` + one or more ``--allow-host`` entries -> outbound traffic is
  allowed ONLY to the listed hosts, everything else is refused.
"""

from __future__ import annotations

from dataclasses import dataclass, field


class NetworkDenied(RuntimeError):
    pass


@dataclass(frozen=True)
class NetworkPolicy:
    enabled: bool = False
    allow_hosts: frozenset[str] = frozenset()

    def check(self, host: str) -> None:
        if not self.enabled:
            raise NetworkDenied(f"network disabled: cannot reach {host!r} (no --net)")
        if self.allow_hosts and host not in self.allow_hosts:
            raise NetworkDenied(f"host {host!r} not in allow-list {sorted(self.allow_hosts)}")

    def describe(self) -> str:
        if not self.enabled:
            return "no network (default deny)"
        if self.allow_hosts:
            return "network restricted to: " + ", ".join(sorted(self.allow_hosts))
        return "network enabled (unrestricted)"
