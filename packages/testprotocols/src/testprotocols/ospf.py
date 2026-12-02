"""OSPF dynamic-routing configuration (whole-config replace)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch_routing import OspfConfig


@runtime_checkable
class Ospf(Protocol):
    """Abstract contract for OSPF configuration.

    A product that runs OSPF only on a gateway (not the L3 switch) raises
    unsupported-capability.
    """

    def set_ospf_config(self, config: OspfConfig) -> None:
        """Replace the OSPF configuration.

        Reading the configuration back (``get_ospf_config``) reports areas and interfaces in no
        particular order; a device that renders area IDs dotted reports ``0`` as ``0.0.0.0``; a
        device that derives areas from its interfaces reports an area for every area an interface
        names; a device that chooses a router ID reports it for an empty ``router_id``; and a
        device that removes a disabled process reports it as ``enabled=False`` with no router ID,
        areas or interfaces.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found OSPF configuration where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_ospf_config(self) -> OspfConfig:
        """Return the OSPF configuration."""
        ...
