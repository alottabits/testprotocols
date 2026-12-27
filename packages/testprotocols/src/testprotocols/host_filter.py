"""Host filtering — a per-host block of traffic through the gateway, on a schedule.

A host block denies a host's traffic through the gateway, wired or wireless,
at all times or on a weekly schedule. It is keyed by MAC because that is what
every family keys on. It is not a ``packet_filter`` rule (``FirewallRule``
carries no schedule) and not ``wifi_bss``'s per-network access list (which
admits or refuses a station's association on one network). The block has one
owner: on a family that realises it as a firewall rule, the ``firewall`` driver
refuses ``remove_rule`` on that rule, and ``flush_chain`` and
``set_default_policy`` on the chain that holds it, with ``NotSupportedError``
naming ``host_filter``.

In scope: block, unblock, read one block, list blocks.

Out of scope: the hosts themselves (see ``host_table``), per-network
association control (see ``wifi_bss``), general packet filtering (see
``firewall``, ``packet_filter``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.cpe_gateway import HostBlock


@runtime_checkable
class HostFilter(Protocol):
    """Abstract contract for the gateway's per-host block."""

    def block_host(self, block: HostBlock) -> None:
        """Write the host *block*; paired read ``get_host_block``.

        ``HostBlock.mac`` accepts any case and is normalised to the canonical lowercase
        colon-separated form before the device sees it, so the paired read returns what was
        written.

        After the write the host is blocked at the times ``HostBlock.schedules`` states and at no
        other, also where the device held its block in several entries. Times the family cannot hold
        are refused per value.

        Where the device holds entries of the host both switched on and switched off, the write is
        refused per value, naming the entries, and nothing is sent: ``unblock_host`` first is the
        way out. An entry that names other hosts too is changed for this host only.

        On a family that realises the block as a firewall rule, the rule appears in
        ``firewall.list_rules`` too, named after the host.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found block list where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    def unblock_host(self, mac: str) -> None:
        """Remove the block on *mac* (any case accepted); paired read ``list_host_blocks``.

        Raises ``KeyError`` if no block on that address exists.

        Every entry of the host is removed, one switched off and one the read raises over included.
        An entry that names other hosts too stays for them. Afterwards the device holds no block on
        *mac*.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found block list where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    def get_host_block(self, mac: str) -> HostBlock:
        """Return the block on *mac* (any case accepted), its ``mac`` canonical.

        Raises ``KeyError`` if no block on that address exists.

        Where the device holds entries of the host both switched on and switched off, one record
        cannot state them: the read raises the no-acknowledgement error, naming the entries.
        ``list_host_blocks`` reports them.
        """
        ...

    def list_host_blocks(self) -> list[HostBlock]:
        """Return every host block, every ``mac`` canonical.

        A host has one record, however many entries the device holds for it. Only where some of its
        entries are switched on and others off does it have two: one with the times of the entries
        switched on, and one, ``enabled=False``, with the times of those switched off. A held entry
        whose times cannot be stated makes the read raise the no-acknowledgement error, naming the
        entry.
        """
        ...
