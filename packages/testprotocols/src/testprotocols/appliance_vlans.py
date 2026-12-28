"""LAN VLAN + DHCP template — managed SD-WAN appliance.

Defines the abstract contract for a managed appliance's LAN side: per-VLAN
subnet/addressing and DHCP configuration, plus observed DHCP leases. This is the
appliance counterpart to a Linux host's interface + DHCP-server surfaces — an
appliance configures DHCP per VLAN, not via a host daemon.

In scope: list/get/set/delete VLAN configuration (incl. per-VLAN DHCP), and read
DHCP leases.

Out of scope: WAN uplink status (see ``appliance_uplinks``), L3 firewall
(see ``l3_firewall``), and host-style per-interface config (see ``ip_interface``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import DhcpLease, VlanConfig


@runtime_checkable
class ApplianceVlans(Protocol):
    """Abstract contract for an appliance's LAN VLANs and DHCP.

    A VLAN is identified by ``(vrf, vlan_id)`` (``docs/proposals/README.md``, question 12,
    *Identity*; ``docs/archetypes/README.md``, "Matched by key"). *vrf* ``None``, also when omitted,
    is the default instance. An id that is not held in the instance raises ``KeyError``; where only
    another instance holds it, the error names that instance. For an instance that is not held, see
    ``docs/archetypes/README.md``, "One meaning of ``vrf``". Only ``get_dhcp_leases`` differs: there
    an omitted *vrf* is no filter. Where a device holds the id on two parent interfaces of one
    instance, ``get_vlan`` and ``list_vlans`` fail with the no-acknowledgement error, naming the id
    and the interfaces, since the record's key cannot be stated ("Ambiguous object"); ``set_vlan``
    of that id raises the same error, and nothing is sent ("Which error"); and ``delete_vlan``
    removes every VLAN held under the id, which is the way out.
    """

    def list_vlans(self) -> list[VlanConfig]:
        """Return every configured LAN VLAN, and every LAN network without a VLAN id.

        A VLAN held switched off is reported, with ``VlanConfig.enabled`` ``False``; no VLAN is
        left out for its state.

        A device that holds one VLAN id on two parent interfaces of one instance makes the read fail
        with the no-acknowledgement error, naming the id and the interfaces ("Ambiguous object"; the
        class docstring).

        The VLANs of every routing instance are listed. An address on a port itself, on a family
        that holds it as an interface and not as a LAN network, is not listed, nor is the single LAN
        of a network without VLANs on a family that publishes too little of it for the record;
        ``GAPS.md`` names both cases.
        """
        ...

    def get_vlan(
        self, vlan_id: int | None = None, *, name: str | None = None, vrf: str | None = None
    ) -> VlanConfig:
        """Return the VLAN with *vlan_id* in *vrf*, or the LAN network without an id named *name*
        there.

        Raises KeyError if no VLAN with that id exists in *vrf*. A device that holds *vlan_id* on
        two parent interfaces of one instance makes the read fail with the no-acknowledgement error,
        naming the id and the interfaces ("Ambiguous object"; the class docstring).

        Pass *vlan_id*, or *name* for a network without an id; both or neither is a caller error
        (``ValueError``). *name* is compared with the networks without an id only. Where two in
        *vrf* have it, the read fails with the no-acknowledgement error, naming both. Raises
        KeyError where none has it. A family that holds no network without an id raises ``KeyError``
        for every *name*: it holds none.
        """
        ...

    def set_vlan(self, config: VlanConfig) -> None:
        """Write the VLAN identified by ``(config.vrf, config.vlan_id)``.

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach").

        A write of a key the device does not hold creates the VLAN and never changes the one another
        instance holds under that id. Where the device takes an id once, it rejects the creation,
        and that is the outcome. A family whose only write form would overwrite the other VLAN
        refuses it per value, naming its instance; ``delete_vlan`` with that *vrf* is the way out.
        The write creates no instance.

        A record without an id writes the network of that name. A family that holds no such network
        refuses it per value, naming the field.

        Requested entries are paired with held ones by the key, *mac* within the VLAN
        (``DhcpReservation``) (``docs/archetypes/README.md``, "Matched by key";
        ``docs/proposals/README.md``, question 12, *Identity*), never by position or by a label, and
        no selector is resolved by a pick ("Nothing picked"): two entries of one request that share
        a label are accepted where the family holds the name as a label; where the family's device
        keys the entry by that name (it refuses a second entry of one name), a request holding two
        entries of one name is refused per value (``NotSupportedError``, naming the name), nothing
        sent.

        The DHCP reservations of the VLAN are keyed by *mac* within it. Where the device holds two
        entries of one key, the read reports both. A write whose list leaves that key out is sent
        and removes both, the empty list included. A write whose list keeps the key is refused per
        value (``NotSupportedError``), naming the entries, and nothing is sent, since the driver
        cannot tell which of the two to keep; writing the list without that key first is the way
        out. What a cut-off write of the same function left, two entries of one key or one object
        the record cannot state, is completed instead (``docs/archetypes/README.md``, "Matched by
        key"). A request holding two entries of one key is a caller error (``ValueError``), naming
        the key, and nothing is sent.

        Where a held option differs from the field that states its code (``DhcpOption``: the subnet
        mask, the default gateway, the DNS servers, the lease time), the read raises, and a write in
        server mode is sent all the same: it sets the field and removes every held option of that
        code. This is a stated exception to "Which error" (``docs/archetypes/README.md``): the
        request states the field, so nothing is unclear about what to write.
        """
        ...

    def delete_vlan(
        self, vlan_id: int | None = None, *, name: str | None = None, vrf: str | None = None
    ) -> None:
        """Remove the LAN VLAN identified by *vlan_id*, or the network without an id named *name*,
        in *vrf* and in no other instance.

        Per-object remove, completing the VLAN CRUD surface (mirrors
        ``StaticRoutes.remove_static_route``). On management planes that model the LAN as one config
        blob, a driver implements this as read-modify-write of that module. Raises KeyError where
        the VLAN is not held in *vrf*; callers needing idempotence check first (``get_vlan``). The
        removal takes the object whole, settings no read reports included. It is refused only where
        the family cannot remove the object, or where the result would not read back. Removing the
        last LAN VLAN is sent: the device decides, and its rejection is reported as one. Where the
        device holds *vlan_id* on two or more parent interfaces, the call is sent and removes every
        VLAN held under the id, so one call can remove several device objects
        (``docs/archetypes/README.md``, "Where two or more held objects answer to the key itself").

        Pass *vlan_id*, or *name* for a network without an id; both or neither is a caller error
        (``ValueError``). *name* is compared with the networks without an id only. Where two in
        *vrf* have it, the call removes both, as for an id held twice. A family that holds no
        network without an id raises ``KeyError`` for every *name*: it holds none.
        """
        ...

    def get_dhcp_leases(
        self, vlan_id: int | None = None, *, vrf: str | None = ...
    ) -> list[DhcpLease]:
        """Return current DHCP leases, optionally filtered to one *vlan_id* or one *vrf*.

        *vrf* is a filter here, as *vlan_id* is: omitted, it filters nothing, and ``None`` is the
        default instance. A lease whose instance the device does not say is never left out for it: a
        call with a *vrf* returns the leases of that instance and those with
        ``LeaseVrf.NOT_REPORTED``, which may be in it. The caller tells them apart by the field.

        Best-effort read: several management planes publish no true lease
        table, so a driver may approximate from observed-client visibility
        (no expiry / binding state) or raise unsupported-capability. Tests
        should treat the result as observational evidence, not an exact
        lease-table assertion.
        """
        ...
