"""Read-only routing-table (RIB) read for a switch or router — RouteEntry, shared with Router."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.wan_edge import RouteEntry


@runtime_checkable
class RoutingRead(Protocol):
    """Abstract contract for the switch and router routing-table read.

    A family publishes one of three facets. With a routing table (RIB), the read
    returns it, learned routes included. With its configuration only (connected,
    static and configured routes), the read returns that view, and the driver states
    that learned routes are left out. With neither, the read raises
    unsupported-capability.
    """

    def get_routing_table(self) -> list[RouteEntry]:
        """Return the routing table as RouteEntry records (origin-classified
        where the product exposes it)."""
        ...
