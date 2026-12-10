"""OSPF dynamic-routing configuration (one configuration record)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch_routing import OspfConfig, OspfNeighborStatus


@runtime_checkable
class Ospf(Protocol):
    """Abstract contract for OSPF configuration.

    A product that runs OSPF only on a gateway (not the L3 switch) raises
    unsupported-capability.
    """

    def set_ospf_config(self, config: OspfConfig) -> None:
        """Write the OSPF configuration *config*.

        The reported fields are written; an object in the record is created or updated in place,
        one absent is removed only if the read reports it; unreported parameters keep their
        values (``docs/archetypes/README.md``, "Read and write reach").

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

    def get_ospf_neighbors(self) -> list[OspfNeighborStatus]:
        """Return the state of every OSPF neighbour (operational read).

        A family that prints the state with a designated-router role reports the state alone.
        ``uptime_seconds`` is the up time the family prints for the adjacency, and
        ``uptime_start`` says what started that clock; with ``UptimeStart.ESTABLISHED`` it is
        the time since the adjacency was last established (it reached ``FULL``, or
        ``TWO_WAY`` where that is its final state). Both are ``None`` while it is not
        established, and where the family prints no such time. ``address`` and ``interface``
        are each ``None`` where the family does not print them. A family with no neighbour
        read refuses the member.
        """
        ...
