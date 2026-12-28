"""Syslog-destination template.

Defines the abstract contract for configuring where a device sends its syslog
streams and which log roles each destination receives. Small and generic — any
networked device with remote logging can satisfy it. The SD-WAN appliance, switch,
managed router and CPE gateway archetypes compose it, as do the traffic controller and
the QoE client.

In scope: read/replace the syslog-server list, and syslog's own switch.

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

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry the driver's docstring leaves out by design is left as held: a server that is not the
        caller's configuration, one learnt from DHCP (``docs/archetypes/README.md``, "Read and write
        reach"). The list is the whole list, in every routing instance or segment. One that the list
        does not name ends without a destination. Two held entries of one key make the read raise,
        naming them, and the empty list is sent.

        A destination the write keeps, keeps the settings the record has no field for: its facility,
        severity, source and message format. A new destination takes the family's default for each;
        where the family's form requires a value, or its default message format is not a syslog
        format, the driver sends a value, a syslog format for the latter, and its docstring states
        which. The write does not touch such a setting where the family holds it once for the
        device. The write does not touch syslog's own switch (``set_syslog_enabled``).

        Where the family's removal names less than the key, and would also take a destination the
        request keeps, the request is refused per value, naming both. A request that leaves both out
        is sent. Writing the list without both, and then with the one to keep, is the way out.

        Reading the list back (``get_syslog_servers``) reports the destinations in no particular
        order, each with the roles the device holds for it. Only a family with no selection per
        destination accepts any roles but ``SyslogRole.NONE``, and reports the roles it sends to
        every destination, whatever roles were written. A family that can select per destination, in
        whatever form, refuses, per value, a role it cannot map: the destination receives what the
        record says and nothing else.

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

        Every destination the device holds is reported, whatever its transport, one switched off
        with ``enabled=False`` and one in a routing instance with its *vrf*. A destination of a
        segment is reported with the segment's name as *vrf*. *roles* is never empty in a read.
        """
        ...

    def get_syslog_enabled(self, *, vrf: str | None = None) -> bool | None:
        """Return whether syslog's own switch is on: the one switch above the destinations of *vrf*
        that ``get_syslog_servers`` reports.

        Where the family holds one switch per routing instance or segment, *vrf* names the one read
        or written (``docs/archetypes/README.md``, "One meaning of `vrf`"). A family with one switch
        for the device refuses a *vrf* per value.

        ``True``, ``False``, or ``None`` where the family has no such switch. Three cases: where the
        family holds the switch, the read returns its state; where the family's cited pages
        establish that it has no such switch, the read returns ``None`` and the write refuses; where
        the cited pages neither show the switch nor establish its absence, both members raise
        ``NotSupportedError``. The switch of one destination is ``SyslogServer.enabled``, never this
        one, also on a family that holds a single destination.
        """
        ...

    def set_syslog_enabled(self, enabled: bool, *, vrf: str | None = None) -> None:
        """Write syslog's own switch, the one above the destinations of *vrf*; the member writes the
        switch only. Where the switch also governs other logging of the device (a local buffer,
        local files, traps), the write is sent all the same, and the driver's docstring states what
        else it reaches.

        Where the family holds one switch per routing instance or segment, *vrf* names the one read
        or written (``docs/archetypes/README.md``, "One meaning of `vrf`"). A family with one switch
        for the device refuses a *vrf* per value.

        Raises ``NotSupportedError`` where the family has no such switch, and where the cited pages
        neither show the switch nor establish its absence (``get_syslog_enabled``).

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found switch where the family commits atomically, otherwise the steps applied
        before the rejection.
        """
        ...
