"""Load average — the kernel's load average, an optional single read.

A capability of its own, carried only by a device that publishes a kernel load
average: it has no scope, so it is not part of the scoped processor read
``DeviceHealth.read_cpu_load``, and too few reviewed families publish it for a
base member. The released host protocol ``DeviceManagement`` composes it (a
host always has the figure). On an archetype whose ``health`` is
``DeviceHealth`` (the managed router, the CPE gateway) a driver may carry it on
the same object, and a test checks ``isinstance(device.health,
LoadAverageRead)`` before it reads.

In scope: the one-, five- and fifteen-minute load averages.

Out of scope: processor usage (``device_health.DeviceHealth.read_cpu_load``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.device_management import LoadAverage


@runtime_checkable
class LoadAverageRead(Protocol):
    """Abstract contract for the read of the kernel's load average."""

    def read_load_average(self) -> LoadAverage:
        """Return the kernel's load average.

        A read of its own beside ``DeviceHealth.read_cpu_load``: it has no scope, so it is
        never part of a scoped processor figure. The five- and fifteen-minute figures are
        ``None`` where the family prints only the one-minute figure; a family that publishes
        none refuses the member (``NotSupportedError``).
        """
        ...
