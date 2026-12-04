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

    An empty *roles* list means the destination receives every message the device sends. A
    family that selects messages per role refuses a role it cannot map per value. A family
    that cannot select per destination sends every message whatever the roles, and on a read
    reports the roles it sends, never an empty list.

    A family whose plane holds no port setting refuses a *port* other than the one it
    sends to per value (``docs/archetypes/README.md``, "Per-value refusal").
    """

    host: str
    port: int = 514
    roles: list[SyslogRole] = field(default_factory=list[SyslogRole])
