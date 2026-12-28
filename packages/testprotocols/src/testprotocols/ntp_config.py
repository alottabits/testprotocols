"""NTP-server configuration — the time-sync sibling of syslog_config.

Small and generic. Distinct from the operational ``ntp_client`` (get/set/sync
time): this is server-list config plus the synchronisation state the list
produces. A cloud-managed product that sets time itself (timezone-only) raises
unsupported-capability.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import NtpServer, NtpSyncState


@runtime_checkable
class NtpConfig(Protocol):
    """Abstract contract for NTP-server configuration."""

    def set_ntp_servers(self, servers: list[NtpServer]) -> None:
        """Replace the NTP-server list. The list is the whole list, in every routing instance.

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry the driver's docstring leaves out by design is left as held: a server that is not the
        caller's configuration, one learnt from DHCP (``docs/archetypes/README.md``, "Read and write
        reach"). Two held entries of one key make the read raise, naming them, and the empty list is
        sent.

        Where the family's removal names less than the key, and would also take a server the request
        keeps, the request is refused per value, naming both. A request that leaves both out is
        sent. Writing the list without both, and then with the one to keep, is the way out.

        Reading the list back (``get_ntp_servers``) reports the servers in no particular order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found NTP-server list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_ntp_servers(self) -> list[NtpServer]:
        """Return every NTP server the device holds, one switched off with ``enabled=False``.

        The list is the whole list, in every routing instance. A server that is not the caller's
        configuration (one learnt from DHCP) is not reported, and the driver's docstring says so
        (``set_ntp_servers``).
        """
        ...

    def get_sync_state(self) -> NtpSyncState:
        """Return the clock's synchronisation state, the effect of the server list.

        ``status`` is an ``NtpSyncStatus``, each member with the one meaning its docstring
        gives: a status word the driver does not recognise is ``UNKNOWN``, never raised and
        never mapped to another member; a reply that carries no status at all raises.
        ``server`` is the server the clock follows, set only under ``SYNCHRONISED``:
        ``SYNCHRONISED`` with ``server=None`` has one meaning: synchronised, the server not
        published. ``offset_ms`` is ``None`` where the family publishes no such figure. Raises
        ``NotSupportedError`` where the family publishes no synchronisation state at all.
        """
        ...

    def get_ntp_enabled(self) -> bool | None:
        """Return whether the device's NTP client is switched on.

        ``True``, ``False``, or ``None`` where the family has no such switch. Three cases: where
        the family holds the switch, the read returns its state; where the family's cited pages
        establish that it has no such switch, the read returns ``None`` and the write refuses;
        where the cited pages neither show the switch nor establish its absence, both members
        raise ``NotSupportedError``.
        """
        ...

    def set_ntp_enabled(self, enabled: bool) -> None:
        """Write the switch of the device's NTP client; the member writes the switch only.

        Raises ``NotSupportedError`` where the family has no such switch, and where the cited
        pages neither show the switch nor establish its absence (``get_ntp_enabled``).

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found switch where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...
