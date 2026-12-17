"""Routed-interface (SVI / routed port / loopback) configuration."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch_routing import InterfaceService, RoutedInterface


@runtime_checkable
class RoutedInterfaces(Protocol):
    """Abstract contract for L3 interface configuration.

    Scope is the default VRF; multi-VRF is deferred (GAPS.md). A product whose
    SVIs are gateway-anchored or standalone-only raises unsupported-capability on
    the unsupported facets.
    """

    def list_interfaces(self) -> list[RoutedInterface]:
        """Return every routed interface."""
        ...

    def get_interface(self, name: str) -> RoutedInterface:
        """Return the routed interface *name*. Raises KeyError if absent."""
        ...

    def set_interface(self, interface: RoutedInterface) -> None:
        """Write the routed interface ``interface.name``.

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach").

        ``enabled`` follows the interface's nature (``RoutedInterface``). The administrative
        state of the overlay's tunnel is ``SiteToSiteVpn``'s (``set_vpn_config``): a family
        whose tunnel carries one administrative leaf for both refuses per value an
        ``enabled`` that differs from the overlay's state on that interface.

        Reading the interface back (``get_interface``): a device that does not print its default
        MTU reports it as ``None``, also when the write named it.

        ``secondary_addresses`` replaces the interface's set of secondary addresses; reading the
        interface back reports the secondary addresses in no particular order. A family or
        interface kind that cannot hold a secondary address refuses a non-empty
        ``secondary_addresses`` per value (``NotSupportedError``).

        An empty address: ``ip_address=""`` and ``subnet=""`` together state that the interface
        holds no primary address, and the driver removes a held one; ``""`` means the same in both
        directions. One of the two empty and the other not is malformed (``ValueError``) in every
        family. A non-empty ``secondary_addresses`` with an empty primary is refused per value
        where the family cannot hold a secondary address without a primary. ``""`` is a
        configured address only: an address the interface leases as a DHCP client
        (``DhcpClient``) is not a configured primary address and reads ``""``; writing ``""``
        does not stop the client. A write that only changes the administrative state or the MTU
        passes the held address, as ``set(get())`` does; ``""`` never means "leave the
        address". The removal of a held address is sent where the family's cited pages show the
        form; elsewhere a write of ``""`` to an interface that holds an address is refused per
        value (``NotSupportedError``), and a write of ``""`` to a bare interface is accepted
        (nothing to send). The removal names the held primary address: a form that removes every
        address of the interface at once is not used. Where the device requires the secondary
        addresses to be deleted before the primary, a write of ``""`` with secondary addresses
        still given is refused per value, naming them.

        On a family whose routed interfaces sit in a service with an administrative state of
        its own (``list_interface_services``), ``enabled=True`` is refused per value while the
        interface's service is down, naming the service and ``set_interface_service_enabled``
        (the "No side effects" rule); the interface write does not switch the service on.

        A port the device holds in layer-2 (switching) mode is no routed interface. A write naming
        such a port is refused per value (``NotSupportedError``), naming the port, and nothing is
        sent. Where the archetype composes ``SwitchPorts``, a routed port is asked for with
        ``SwitchPorts.set_port`` and ``PortMode.ROUTED`` (a routed / "no-switchport" physical
        port), where the family writes that mode. A family that cannot return a routed port to a
        layer-2 mode through the contract refuses that mode per value, and on it a routed port
        cannot be asked for through the contract.

        On a family where a sub-interface's write would have to enable the physical interface it
        sits on, which enables the physical interface's other sub-interfaces too, the physical
        interface's state is written by ``set_interface`` on the physical interface's own
        record; the sub-interface write is refused per value while the physical interface is
        disabled, naming that record.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found routed interface ``interface.name`` (absent if it was absent) where the
        family commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def remove_interface(self, name: str) -> None:
        """Remove the interface *name*. Raises ``KeyError`` where no interface of that name is held.

        A physical port, which the device cannot remove, is refused per value
        (``NotSupportedError``, naming it): a physical port is not removed through the contract, and
        its way back is the found record written back with ``set_interface``. Where the family
        builds an aggregate interface through ``LinkAggregation``, its removal is
        ``LinkAggregation.remove_group``'s: a family that refuses it here names that member. A
        family may also remove an aggregate interface here. The removal is refused per value (the
        "No side effects" rule) while the interface holds a setting no read reports, naming it, or
        state the read cannot state; there is no way out through the contract
        (``docs/archetypes/README.md``, "A device can hold such text all the same"). It is refused
        per value while the interface holds a setting another member's read reports, naming that
        member: a test takes those away first.
        Objects elsewhere that only name the interface (a static route through it) are left to
        the device: the device rejects the removal, which raises naming the step, or the object
        goes inactive and its read still reports it. A family whose cited pages show no removal
        form refuses the member (``NotSupportedError``); a family whose pages show it for some
        kinds of interface only refuses the others per value, naming the kind.

        What the contract can put on an interface, and the member that takes it away:

        - the primary address: ``RoutedInterfaces.set_interface`` with ``ip_address=""`` and
          ``subnet=""``;
        - secondary addresses: ``RoutedInterfaces.set_interface`` with
          ``secondary_addresses=()`` and the address given;
        - DHCP server or relay: ``InterfaceDhcp.set_interface_dhcp`` with ``DhcpMode.DISABLED``;
        - zone membership: ``FirewallZones.remove_zone_interface``;
        - OSPF participation: ``Ospf.set_ospf_config`` without the interface, or
          ``set_ospf_config(None)``;
        - shaping rules: ``TrafficShaping.set_shaping_rules`` with ``[]``;
        - uplink limits: ``TrafficShaping.set_uplink_bandwidth`` with ``0``, which also takes
          away the binding once no shaping rule needs it;
        - a filter the driver bound: ``AccessLists.set_acl`` with an empty list;
        - a filter bound by another hand: the unbind form of ``AccessLists``;
        - a redundancy group: ``GatewayRedundancy.remove_group``.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found routed interface ``name`` (absent if it was absent) where the family
        commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def list_interface_services(self) -> list[InterfaceService] | None:
        """Return every service that holds routed interfaces, in no particular order.

        Each entry carries the service's own key as the device holds it (its name), its
        administrative state, and the routed interfaces it holds, which is how a test finds the
        service of an interface. An interface in no service is in no entry's ``interfaces``.
        ``[]`` means the device holds no such service; ``None`` means the family holds its
        routed interfaces in no service with a state of its own. A family whose cited pages do
        not show the setting refuses this member and ``set_interface_service_enabled``
        (``NotSupportedError``) until it is established whether the family holds such services;
        it never reads ``None`` for "not read".
        """
        ...

    def set_interface_service_enabled(self, service: str, enabled: bool) -> None:
        """Write the administrative state of the service *service*, and so of its interfaces.

        Writing the state it reports sends no write; a service the device does not hold raises
        ``KeyError``. Switching a service off while its interfaces are enabled is allowed: both
        are readable. The write is sent where the cited pages show its form, otherwise refused
        per value (``NotSupportedError``).

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found state of the service ``service`` where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...
