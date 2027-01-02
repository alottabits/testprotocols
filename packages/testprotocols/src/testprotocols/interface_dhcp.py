"""Per-SVI DHCP server/relay configuration (reuses appliance DHCP models)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import DhcpLease
from testprotocols.models.switch_routing import InterfaceDhcpConfig


@runtime_checkable
class InterfaceDhcp(Protocol):
    """Abstract contract for per-interface DHCP server/relay.

    Best-effort lease read: a product without a true lease table may approximate
    or raise unsupported-capability on ``get_dhcp_leases``.
    """

    def set_interface_dhcp(self, config: InterfaceDhcpConfig) -> None:
        """Write the DHCP config for ``config.interface``.

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach").

        In server mode with a *network*, the pool is that *network* with *gateways*, written as
        given; ``[]`` makes it a pool that hands out no gateway. Without a *network* (the deprecated
        form, ``InterfaceDhcpConfig``), the pool is the interface's subnet and hands out the
        interface's own address as the gateway. Gateways without a *network* are invalid input:
        ``ValueError`` before any device I/O.

        Reading the configuration back (``get_interface_dhcp``) reports a reserved range with an
        empty ``comment`` on a device that keeps no comment with a range.

        Requested entries are paired with held ones by the key, *mac* within the interface's DHCP
        scope (``DhcpReservation``) (``docs/archetypes/README.md``, "Matched by key";
        ``docs/proposals/README.md``, question 12, *Identity*), never by position or by a label, and
        no selector is resolved by a pick ("Nothing picked"): two entries of one request that share
        a label are accepted where the family holds the name as a label; where the family's device
        keys the entry by that name (it refuses a second entry of one name), a request holding two
        entries of one name is refused per value (``NotSupportedError``, naming the name), nothing
        sent.

        The DHCP reservations of the interface's scope are keyed by *mac* within it. Where the
        device holds two entries of one key, the read reports both. A write whose list leaves that
        key out is sent and removes both, the empty list included. A write whose list keeps the key
        is refused per value (``NotSupportedError``), naming the entries, and nothing is sent, since
        the driver cannot tell which of the two to keep; writing the list without that key first is
        the way out. What a cut-off write of the same function left, two entries of one key or one
        object the record cannot state, is completed instead (``docs/archetypes/README.md``,
        "Matched by key"). A request holding two entries of one key is a caller error
        (``ValueError``), naming the key, and nothing is sent. A key the device itself holds twice
        is none (``InterfaceDhcpConfig``).

        ``DhcpMode.DISABLED`` removes the interface's server and relay configuration, its reported
        reserved ranges included, and is what the read reports for an interface that holds none. A
        server or relay held switched off reads with its mode, its settings and ``enabled=False``
        (``InterfaceDhcpConfig``); ``enabled`` on a write sends its own switch-off or switch-on
        form. The removal takes the object whole, settings no read reports included. It is refused
        only where the family cannot remove the object, or where the result would not read back. A
        family that cannot end the interface's service without ending another interface's cannot
        remove the object, and the refusal names those interfaces (``docs/archetypes/README.md``,
        "Refusal grounds" and "Undo", on removals). A change after which the server would start or
        stop serving another interface is refused per value, naming it, as the removal is. A write
        that changes a held server into a relay, or a relay into a server, is sent too: on a family
        that holds the two as separate objects, the old one goes whole, and the driver's docstring
        states the loss. On a family that keeps a reported range as a global excluded range,
        ``DISABLED`` takes several steps; a step rejected raises naming it.

        Where a held option differs from the field that states its code (``DhcpOption``: the subnet
        mask, the default gateway, the DNS servers, the lease time), the read raises, and a write in
        server mode is sent all the same: it sets the field and removes every held option of that
        code. The same holds where a held range bound, mask, gateways or DNS server list is one the
        record cannot state: the write sets it to the value asked for. This is a stated exception to
        "Which error" (``docs/archetypes/README.md``): the request states the field, so nothing is
        unclear about what to write.

        A range the device holds that excludes addresses of the interface's pool is reported in
        ``reserved_ranges`` (``InterfaceDhcpConfig``). It is written only when the caller lists
        it, and removed by a write that leaves it out or by ``DISABLED``. The driver adds no range
        of its own (the gateway excluded on pool creation goes): a family whose device leases the
        gateway address unless it is excluded states that in a ``lossy:`` line, and a test lists
        the range.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found DHCP config of ``config.interface`` (absent if it was absent) where the
        family commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def get_interface_dhcp(self, interface: str) -> InterfaceDhcpConfig:
        """Return the DHCP config for *interface*, in server mode with the network and gateways of
        the pool the device holds, and its held bounds (``pool_start``, ``pool_end``): ``None``
        where the pool is the widest range (``InterfaceDhcpConfig``).
        """
        ...

    def get_dhcp_leases(self, interface: str | None = None) -> list[DhcpLease]:
        """Return current DHCP leases (best-effort; a product without a true
        lease table may approximate or raise unsupported-capability)."""
        ...

    def get_dhcp_service_enabled(self) -> bool | None:
        """Return whether the family's device-wide DHCP service is on. It reads the switch only.

        ``True``, ``False``, or ``None`` where the family has no such switch. Three cases: where
        the family holds the switch, the read returns its state; where the family's cited pages
        establish that it has no such switch, the read returns ``None`` and the write refuses;
        where the cited pages neither show the switch nor establish its absence, both members
        raise ``NotSupportedError``.
        """
        ...

    def set_dhcp_service_enabled(self, enabled: bool) -> None:
        """Write the device-wide DHCP service switch.

        Raises ``NotSupportedError`` where the family has no such switch, and, on a family whose
        cited pages show no read of it, for both members (a fourth case beside the three
        ``get_dhcp_service_enabled`` states: the switch shown, its read not). The switch-off form
        is sent only where the family's cited pages show it; until then a write of ``False`` is
        refused per value on that family. The member writes the switch only.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found switch where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...
