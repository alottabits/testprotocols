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
