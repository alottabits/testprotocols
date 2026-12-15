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

        In server mode the pool is the config's *network* and *gateway* when both are given,
        written as given; when they are absent the driver derives the pool from the interface's
        address (the deprecated form, ``InterfaceDhcpConfig``). One of the two given without the
        other is invalid input: ``ValueError`` before any device I/O.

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
        device holds two entries of one key, the read reports both, and every write of the list is
        refused per value (``NotSupportedError``, naming them), ``set(get())`` included: the list
        cannot be written through this member until the device holds one entry per key. A request
        holding two entries of one key is refused per value (``NotSupportedError``, naming the key),
        before any write. This is not a caller error: a device can hold it.

        ``DhcpMode.DISABLED`` removes the interface's server and relay configuration, its reported
        reserved ranges included, and is what the read reports for an interface that holds none.
        The pool's removal is refused per value, nothing sent, naming the pool and the setting,
        while the pool holds a setting no read reports or state the read cannot state; there is
        no way out through the contract (``docs/archetypes/README.md``, "A device can hold such
        text all the same"). On a family whose one DHCP server cannot be removed, the server's
        switch being the device-wide switch (``get_dhcp_service_enabled``), ``DISABLED`` is
        refused per value, nothing sent, naming ``set_dhcp_service_enabled(False)`` as the way to
        switch DHCP off; the read reports the pool in server mode with its values whether that
        switch is on or off. On a family
        that keeps a reported range as a global excluded range, ``DISABLED`` takes several steps:
        the interface's server or relay lines, the pool, then each global excluded range inside
        the pool's subnet; a step rejected raises naming it.

        A range the device holds that excludes addresses of the interface's pool is reported in
        ``reserved_ranges`` (``InterfaceDhcpConfig``). It is written only when the caller lists
        it, and removed by a write that leaves it out or by ``DISABLED``. The driver adds no range
        of its own (the gateway excluded on pool creation goes): a family whose device leases the
        gateway address unless it is excluded states that in a ``lossy:`` line, and a test lists
        the range.

        The driver does not switch the device-wide DHCP service on: a server or relay write while
        ``get_dhcp_service_enabled`` reports it off is refused per value, naming
        ``set_dhcp_service_enabled``. On a family with a DHCP switch per routing instance, a write
        for an interface in a routing instance other than the one the switch members read is
        refused per value, naming the instance.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found DHCP config of ``config.interface`` (absent if it was absent) where the
        family commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def get_interface_dhcp(self, interface: str) -> InterfaceDhcpConfig:
        """Return the DHCP config for *interface*, in server mode with the network and gateway of
        the pool the device holds, and its held bounds (``pool_start``, ``pool_end``): ``None``
        where the pool is the whole subnet."""
        ...

    def get_dhcp_leases(self, interface: str | None = None) -> list[DhcpLease]:
        """Return current DHCP leases (best-effort; a product without a true
        lease table may approximate or raise unsupported-capability)."""
        ...

    def get_dhcp_service_enabled(self) -> bool | None:
        """Return whether the family's device-wide DHCP service is on.

        ``True``, ``False``, or ``None`` where the family has no such switch. Three cases: where
        the family holds the switch, the read returns its state; where the family's cited pages
        establish that it has no such switch, the read returns ``None`` and the write refuses;
        where the cited pages neither show the switch nor establish its absence, both members
        raise ``NotSupportedError``.

        A switch per routing instance, per server or per pool is not this switch: it stays with
        ``set_interface_dhcp``. The one exception: where the family's device holds exactly one
        DHCP server by construction, not merely by its current configuration, that server's
        switch is the device-wide DHCP service switch.
        """
        ...

    def set_dhcp_service_enabled(self, enabled: bool) -> None:
        """Write the device-wide DHCP service switch.

        Raises ``NotSupportedError`` where the family has no such switch, and, on a family whose
        cited pages show no read of it, for both members (a fourth case beside the three
        ``get_dhcp_service_enabled`` states: the switch shown, its read not). Switching it off
        while interfaces hold a configuration is allowed: both are readable. The switch-off form
        is sent only where the family's cited pages show it; until then a write of ``False`` is
        refused per value on that family. On a family whose switch-off form also deletes the
        device's DHCP configuration, a write of ``False`` is refused per value while the device
        holds any, naming what is held; ``set_interface_dhcp`` with ``DhcpMode.DISABLED`` removes
        the per-interface part. ``set_interface_dhcp`` does not switch the service on: while it
        is off, a server or relay write is refused per value, naming this member.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found switch where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...
