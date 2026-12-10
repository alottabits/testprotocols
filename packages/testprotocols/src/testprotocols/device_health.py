"""Device health — the read-only health a device publishes about itself.

The reads a closed product publishes without a host shell: whether it is
online, its uptime, its processor usage, its memory, its process list and its
event log. Split off ``DeviceManagement`` (``SPLITS.md`` 2026-10-20), which
inherits it, so every implementer of the host-shaped protocol satisfies this
base while a closed product composes the base alone — the decision recorded
in ``GAPS.md`` 2026-06-11 and the ``RoutingRead`` precedent (a read-only
protocol split off ``Router``).

In scope: online check, uptime, processor usage, memory, processes, event log;
the kernel's load average on the white-box extension.

The kernel's load average is the white-box extension ``DeviceHealthWhiteBox``
(``LEVELS.md`` 2026-12-06), carried only by a driver whose family publishes it.

Out of scope: the host-shaped reads (``get_file_content``, ``get_board_logs``,
``get_boottime_log`` — see ``device_management``), the levers (reboot, factory
reset — see ``device_lifecycle``), identity (see ``device_info``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.device_management import (
    CpuLoad,
    CpuScope,
    EventLogEntry,
    LoadAverage,
    MemoryUtilization,
    ProcessInfo,
)


@runtime_checkable
class DeviceHealth(Protocol):
    """Abstract contract for the read-only health of a device."""

    def is_online(self) -> bool:
        """Return True if the device is reachable and operational."""
        ...

    def get_seconds_uptime(self) -> float:
        """Return the device uptime in seconds; raises ``NotSupportedError`` where the family
        publishes no uptime."""
        ...

    def read_cpu_load(self, scope: CpuScope) -> CpuLoad:
        """Return the device's processor-usage percentage over *scope*.

        ``scope=CONTROL_PLANE`` or ``scope=ALL_CPUS`` returns that quantity; a family that
        publishes no percentage for it, including one that does not state what its figure
        covers, refuses per value (``NotSupportedError``) before any request. ``scope=ANY``
        returns the family's percentage, ``percent_scope`` saying what it covers (``UNSTATED``
        where the family does not say); it is refused only where the family publishes no
        percentage at all. ``percent_scope`` is a ``CpuCoverage``. ``percent_window_s`` is the
        window the figure covers, ``None`` where the family states none. The kernel's load
        average is its own read, ``DeviceHealthWhiteBox.read_load_average``: it has no scope.
        """
        ...

    def read_memory_utilization(self) -> MemoryUtilization:
        """Return the device's memory figures, in bytes; raises ``NotSupportedError`` where
        the family publishes none."""
        ...

    def read_running_processes(self) -> list[ProcessInfo]:
        """Return every process running on the device (``ps -A`` on a Linux host); raises
        ``NotSupportedError`` where the family publishes no process list."""
        ...

    def read_log_entries(self) -> list[EventLogEntry]:
        """Return the entries of the device's event log, oldest first. A line the driver
        cannot parse as a syslog entry is left out, so a log none of whose lines parses
        reads as an empty list; raises ``NotSupportedError`` where the family publishes no
        event log."""
        ...


@runtime_checkable
class DeviceHealthWhiteBox(DeviceHealth, Protocol):
    """White-box extension of DeviceHealth: the kernel's load average.

    A router or gateway driver carries it where its family publishes a kernel load average. A
    router or gateway driver whose family publishes none satisfies the base ``DeviceHealth``
    alone. Every host driver carries it, because the host protocol ``DeviceManagement`` extends
    it: through ``DeviceManagement``, a host that hides the load-average figure refuses
    ``read_load_average`` (``NotSupportedError``). Tests that need the figure check
    ``isinstance(device.health, DeviceHealthWhiteBox)`` and accept the skip on drivers that do
    not satisfy it, and the refusal on a host that hides the figure (LEVELS.md).
    """

    def read_load_average(self) -> LoadAverage:
        """Return the kernel's load average.

        A read of its own beside ``DeviceHealth.read_cpu_load``: it has no scope, so it is
        never part of a scoped processor figure. The five- and fifteen-minute figures are
        ``None`` where the family prints only the one-minute figure. A router or gateway driver
        whose family publishes no load average does not carry the extension; a host driver
        carries it through ``DeviceManagement`` and refuses the read (``NotSupportedError``)
        where the host hides the figure.
        """
        ...
