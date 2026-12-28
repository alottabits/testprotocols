"""Data models for syslog destinations: the record ``SyslogConfig`` takes and returns, and
its role vocabulary.

Every archetype set that composes ``SyslogConfig`` uses these records, so they live in
their own module; ``testprotocols.models.sdwan_appliance``, where they were first defined,
re-exports them unchanged (``SPLITS.md``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class SyslogRole(StrEnum):
    """Category of log a syslog destination receives."""

    EVENT_LOG = "event_log"
    FLOWS = "flows"
    SECURITY = "security"
    URLS = "urls"


@dataclass
class SyslogServer:
    """A syslog destination and the log roles it receives.

    An empty *roles* list means the destination receives every message of the roles the
    family can map (all messages on a family with no selection per destination); a family
    whose mappable roles do not cover every message it sends states the loss in its driver. A
    family that selects messages per role writes every role it can map for an empty list,
    reads those roles back, and refuses, per value, a role it cannot map
    (``docs/archetypes/README.md``, "Per-value refusal"). A family with no selection per
    destination accepts any roles and sends each destination what the device sends; on a
    read it reports the roles whose messages it sends, at least ``SyslogRole.EVENT_LOG``,
    never an empty list.

    A family whose plane holds no port setting refuses a *port* other than the one it
    sends to per value (``docs/archetypes/README.md``, "Per-value refusal").

    A destination is identified by *host* and *port* (the host an address by value or a name
    without regard to case; ``docs/archetypes/README.md``, "Matched by key"): one host on two
    ports is two destinations, and a family that holds one destination per host refuses the
    second per value. The same host and port twice in a request is refused per value,
    whatever *roles* say; other *roles* on a held host and port edit that entry.

    ``enabled`` is the destination's administrative state. ``False`` means the device holds the
    destination in its configuration switched off; ``True`` otherwise, also on a family whose
    destination has no such switch. A family that cannot switch a destination off refuses
    ``False`` per value. A destination slot switched off that holds a host is a destination with
    ``enabled=False``; a slot that holds no host is none.
    """

    host: str
    port: int = 514
    roles: list[SyslogRole] = field(default_factory=list[SyslogRole])
    enabled: bool = field(default=True, kw_only=True)  # the destination's own state
