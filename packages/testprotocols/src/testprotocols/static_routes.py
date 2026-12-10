"""Static-route template — WAN edge (twin and managed appliance).

Defines the abstract contract for the static routes the device holds: per-entry
CRUD keyed by ``StaticRoute.name``, plus a configuration-view read. All
reviewed management planes store static routes as individual objects, so the
contract is per-entry CRUD — deliberately not the whole-list-replace shape
used by the firewall/steering policies.

``list_static_routes`` returns the *configured* entries (config view);
the *operational* routing table (RIB) read stays on
``router.Router.get_routing_table``.

In scope: add/update, remove, and list the static routes the device holds, whoever
created them.

Out of scope: RIB reads (see ``router``), dynamic routing — BGP — (deferred
in GAPS.md), and policy-based routing / steering (see
``sdwan_policy_manager``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import StaticRoute


@runtime_checkable
class StaticRoutes(Protocol):
    """Abstract contract for a WAN edge's static routes: the static routes the device holds.

    Every static route the record describes is listed and managed, whoever created it
    (``docs/archetypes/README.md``, "Read and write reach").
    """

    def add_static_route(self, route: StaticRoute) -> None:
        """Create the route ``route.name`` in ``route.vrf``, or update it in place.

        Creates the route, or updates it in place if a route named ``route.name`` exists in
        ``route.vrf`` (``None`` = the main table). A route of the same name in another instance
        is a different route and is not touched. Idempotent by name within the instance —
        repeating a call converges to the same state.

        Reading the routes back (``list_static_routes``) reports them in no particular order.
        A destination with host bits set is malformed (``ValueError``): it is never written as
        the network it lies in (``docs/archetypes/README.md``, "Reads back").
        A next hop of another address family than the destination (an IPv6 next hop for an
        IPv4 destination, or the reverse) is malformed too (``ValueError``).

        A family whose overlay's default route (``SiteToSiteVpn``) is an entry of this route
        table reserves its name: a *route* of that name raises ``ValueError``.

        ``route.vrf`` is the routing instance the route is written in. On a family whose route
        name is the destination prefix, the name is the prefix within the instance: the same
        prefix in two instances is two routes. A non-``None`` ``vrf`` or ``probe`` the family
        cannot write is refused per value (``NotSupportedError``). A ``vrf`` or ``probe`` that is
        well-formed but that the device does not hold raises ``KeyError``, from the driver's own
        read before any write; it is neither a ``ValueError`` nor a refusal, and the member
        creates neither.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found route ``route.name`` in ``route.vrf`` (absent if it was absent) where
        the family commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def remove_static_route(self, name: str, vrf: str | None = None) -> None:
        """Remove the route named *name* in the instance *vrf*.

        ``vrf=None`` is the main table; the main table has no name in this contract, so the
        family's own name or number for it is refused per value (``NotSupportedError``) before
        any write. A ``vrf`` the device does not hold raises ``KeyError``, from the driver's own
        read before any write. Raises KeyError if no route with that name exists in that
        instance. For the name a family reserves for the overlay's default route
        (``add_static_route``) it raises ``KeyError`` too: that route is not a static route.
        Routes of that name in other instances are not touched.
        """
        ...

    def list_static_routes(self) -> list[StaticRoute]:
        """Return the configured static routes (config view, not the RIB).

        These are the routes of every instance, each with its ``vrf``; ``(vrf, name)`` is unique
        in the list. Where the device holds two routes that would share one ``(vrf, name)``, the
        read raises naming it (``docs/archetypes/README.md``, "Ambiguous object"). Adding or
        removing a route of another name is unaffected; ``add_static_route`` of that name raises
        the same way, and ``remove_static_route`` of that name is sent and removes every route
        held under it. A route the device holds with several next hops, or with a next hop that
        is not an address, is such a case in every family: ``StaticRoute.next_hop`` states one
        address, so the record cannot state the route, whether the device holds it as one object
        or as several routes to one destination, and this read raises naming it; the route can
        still be removed by its name. Several next hops on the record are a ``GAPS.md`` entry.

        The overlay's default route (``SiteToSiteVpn``) is not listed, also where the family
        keeps it in this route table.
        """
        ...
