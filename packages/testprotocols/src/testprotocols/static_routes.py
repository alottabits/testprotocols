"""Static-route template — WAN edge (twin and managed appliance).

Defines the abstract contract for testbed-managed static routes: per-entry
CRUD keyed by ``StaticRoute.name``, plus a configuration-view read. All
reviewed management planes store static routes as individual objects, so the
contract is per-entry CRUD — deliberately not the whole-list-replace shape
used by the firewall/steering policies.

``list_static_routes`` returns the *configured* entries (config view);
the *operational* routing table (RIB) read stays on
``router.Router.get_routing_table``.

In scope: add/update, remove, and list testbed-managed static routes.

Out of scope: RIB reads (see ``router``), dynamic routing — BGP — (deferred
in GAPS.md), and policy-based routing / steering (see
``sdwan_policy_manager``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import StaticRoute


@runtime_checkable
class StaticRoutes(Protocol):
    """Abstract contract for a WAN edge's testbed-managed static routes."""

    def add_static_route(self, route: StaticRoute) -> None:
        """Create the route, or update it in place if ``route.name`` exists.

        Idempotent by name — repeating a call converges to the same state.

        Reading the routes back (``list_static_routes``) reports them in no particular order,
        and a destination written with host bits set may read back network-normalised (host
        bits cleared).

        A family whose overlay's default route (``SiteToSiteVpn``) is an entry of this route
        table reserves its name: a *route* of that name raises ``ValueError``.

        ``route.vrf`` is the routing instance the route is written in, and ``name`` is the one
        handle across instances. A *route* whose ``name`` is held in another instance raises
        ``ValueError``: remove it first. On a family whose route name is the destination
        prefix, the same prefix cannot exist in two instances: a route whose prefix is held in
        another instance is refused per value (``NotSupportedError``) instead, and the driver
        states that loss in a ``lossy:`` line. A non-``None`` ``vrf`` or ``probe`` the family
        cannot write is refused per value (``NotSupportedError``). A ``vrf`` or ``probe`` that is
        well-formed but that the device does not hold raises ``KeyError``, from the driver's own
        read before any write; it is neither a ``ValueError`` nor a refusal, and the member
        creates neither.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found route ``route.name`` (absent if it was absent) where the family commits
        atomically, otherwise the steps applied before the rejection.
        """
        ...

    def remove_static_route(self, name: str) -> None:
        """Remove the route named *name*.

        Raises KeyError if no route with that name exists. For the name a family reserves for
        the overlay's default route (``add_static_route``) it raises ``KeyError`` too: that route
        is not a static route.
        """
        ...

    def list_static_routes(self) -> list[StaticRoute]:
        """Return the configured static routes (config view, not the RIB).

        These are the routes of every instance, each tagged with its ``vrf``.

        The overlay's default route (``SiteToSiteVpn``) is not listed, also where the family
        keeps it in this route table.
        """
        ...
