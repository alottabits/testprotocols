"""Routed-interface (SVI / routed port / loopback) configuration."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch_routing import RoutedInterface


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

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found routed interface ``interface.name`` (absent if it was absent) where the
        family commits atomically, otherwise the steps applied before the rejection.
        """
        ...
