"""Syslog-destination template.

Defines the abstract contract for configuring where a device sends its syslog
streams and which log roles each destination receives. Small and generic — any
networked device with remote logging can satisfy it. The SD-WAN appliance, switch,
managed router and CPE gateway archetypes compose it, as do the traffic controller and
the QoE client.

In scope: read/replace the syslog-server list.

Out of scope: reading the log contents themselves (that is the collector's job /
the realtime-syslog path), and security-event retrieval (see ``threat_prevention``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.syslog import SyslogServer


@runtime_checkable
class SyslogConfig(Protocol):
    """Abstract contract for configuring syslog destinations."""

    def set_syslog_servers(self, servers: list[SyslogServer]) -> None:
        """Replace the configured syslog-destination list with *servers*.

        The write replaces and removes only what its read reports; an unreported entry is left
        alone, and a write that would have to remove it is refused per value
        (``docs/archetypes/README.md``, "Read and write reach"): a held destination that no rule
        of the family selects any message for is left alone.

        Reading the list back (``get_syslog_servers``) reports the destinations in no particular
        order, each with the roles the device holds for it: a device that holds no per-destination
        roles reports the roles it sends to every destination, whatever roles were written.

        A family with a stated maximum number of destinations refuses a longer list per
        value (``docs/archetypes/README.md``, "Per-value refusal"); an empty role list, a
        role the family cannot map and a port the family cannot set are as ``SyslogServer``
        states.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found syslog-destination list where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    def get_syslog_servers(self) -> list[SyslogServer]:
        """Return the configured syslog destinations.

        Every destination the device holds is reported, one switched off with ``enabled=False``.
        An empty *roles* list means every message of the roles the family can map, never none: a
        destination the device holds that no rule of the family selects any message for cannot be
        stated by the record and is not reported.
        """
        ...
