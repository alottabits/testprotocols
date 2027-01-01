"""Device health records — processor load, memory, processes and the event log — and the
lifecycle's image source.

The typed forms of what ``DeviceManagement.get_memory_utilization``, ``get_running_processes``
and ``read_event_logs`` returned as dicts. Every field comes from the released docstrings and
what the released implementers return (``free``, ``ps -A`` and a BSD-syslog parse of the device
log).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from enum import IntEnum, StrEnum


class CpuScope(StrEnum):
    """The processor-usage figure a caller asks ``DeviceHealth.read_cpu_load`` for.

    ``CONTROL_PLANE``: the control plane or control processor. ``ALL_CPUS``: every processor of
    the device combined, forwarding included. ``ANY``: the family's figure, whatever it covers.
    What the returned figure covers is a ``CpuCoverage``.
    """

    CONTROL_PLANE = "control_plane"  # the control plane or control processor
    ALL_CPUS = "all_cpus"  # every processor of the device combined, forwarding included
    ANY = "any"  # the family's figure, whatever it covers


class CpuCoverage(StrEnum):
    """What a returned processor-usage figure covers, as ``CpuLoad.percent_scope`` reports it.

    ``CONTROL_PLANE``: the control plane or control processor. ``ALL_CPUS``: every processor of
    the device combined, forwarding included. ``UNSTATED``: the family does not state what its
    figure covers. The request side is ``CpuScope``.
    """

    CONTROL_PLANE = "control_plane"  # the control plane or control processor
    ALL_CPUS = "all_cpus"  # every processor of the device combined, forwarding included
    UNSTATED = "unstated"  # the family does not state what its figure covers


@dataclass(frozen=True)
class CpuLoad:
    """A device's processor-usage percentage, as ``DeviceHealth.read_cpu_load`` reads it.

    *percent* is the family's processor-usage figure for the scope asked. *percent_scope* is
    what *percent* covers, a ``CpuCoverage``: ``CONTROL_PLANE``, ``ALL_CPUS`` or ``UNSTATED``.
    *percent_window_s* is the window *percent* covers, in seconds; ``None`` where the family
    states none, a "current" figure with no stated window included. The kernel's load average
    is not a field: it has no scope, and ``DeviceHealthWhiteBox.read_load_average`` reads it.
    """

    percent: float
    percent_scope: CpuCoverage  # what the figure covers
    percent_window_s: float | None = None  # None = the family states no window


@dataclass(frozen=True)
class LoadAverage:
    """The kernel's load average, as ``DeviceHealthWhiteBox.read_load_average`` reads it.

    *one_minute*, *five_minute* and *fifteen_minute* are the averages over those periods, as
    the kernel prints them together; the five- and fifteen-minute figures are ``None`` where
    the family prints only the one-minute figure.
    """

    one_minute: float
    five_minute: float | None = None
    fifteen_minute: float | None = None


@dataclass(frozen=True)
class MemoryUtilization:
    """A device's memory figures, in bytes.

    *total_bytes*, *used_bytes* and *free_bytes* are always reported. *shared_bytes*, *cache_bytes*
    (buffers and page cache) and *available_bytes* (an estimate of what can be allocated without
    swapping) are each ``None`` where the device prints no such figure. An estimate that counts
    memory the device can take back is *available_bytes* and never *free_bytes*. Memory in no use is
    *free_bytes*, whatever word the device has for it. A family that prints only such an estimate
    has no free figure, and its read raises. Every figure is not negative, and *used_bytes* and
    *free_bytes* are at most *total_bytes*.
    """

    total_bytes: int
    used_bytes: int
    free_bytes: int
    shared_bytes: int | None = None
    cache_bytes: int | None = None
    available_bytes: int | None = None


@dataclass(frozen=True)
class ProcessInfo:
    """One running process: its *pid*, controlling terminal (*tty*, ``None`` when it has
    none), the CPU time it has used (*cpu_time*, whole seconds, not negative) and its
    *command*.

    *cpu_time* is ``None`` where the family prints no CPU time for the process, never ``0``
    as a stand-in. A row stays one running process: a family that accounts CPU time per task
    group or per group of services, or that prints process classes, has no process rows and
    raises ``NotSupportedError`` from the process-list read.
    """

    pid: int
    tty: str | None
    cpu_time: timedelta | None
    command: str


class SyslogSeverity(IntEnum):
    """A syslog message severity (RFC 5424, section 6.2.1; the registry closes the set)."""

    EMERGENCY = 0
    ALERT = 1
    CRITICAL = 2
    ERROR = 3
    WARNING = 4
    NOTICE = 5
    INFORMATIONAL = 6
    DEBUG = 7


@dataclass(frozen=True)
class EventLogEntry:
    """One entry of a device's event log, in BSD syslog form (RFC 3164).

    *timestamp* is the device's own text (``"Oct 11 22:14:15"``): the form carries no year,
    so it is not turned into a ``datetime``. *hostname* is the host the line itself carries,
    never the device's own name filled in by the driver; *tag* is the program or facility
    tag (``None`` when the line has none) and *message* the rest of the line. *priority* is
    the ``<PRI>`` value (facility * 8 + severity, 0 to 191) when the line carries one, else
    ``None``.

    Deprecated: ``""`` as "no host" in *hostname*; the field becomes ``str | None``, with
    ``None`` where the log line carries no host, and ``""`` means that until then. Removal
    not before the first release 6 months after the release that deprecates it.
    """

    timestamp: str
    hostname: str
    tag: str | None
    message: str
    priority: int | None = None

    @property
    def severity(self) -> SyslogSeverity | None:
        """The severity carried in *priority*, or ``None`` when the line has no priority."""
        return None if self.priority is None else SyslogSeverity(self.priority % 8)


@dataclass(frozen=True)
class ImageSource:
    """Where ``DeviceLifecycle.upgrade_firmware`` and ``stage_image`` fetch the image: its
    *url* and, where the caller wants the transfer verified, the image's *checksum_sha256*
    (``None`` to skip the check).

    *checksum_sha256* is 64 hexadecimal digits in either letter case, compared lower-cased;
    any other text is a caller error (``docs/archetypes/README.md``, "Caller error"), raised
    before the refusal of a family that verifies no checksum.
    """

    url: str
    checksum_sha256: str | None = None
