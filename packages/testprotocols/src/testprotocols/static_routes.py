"""Static-route template — WAN edge (twin and managed appliance).

Defines the abstract contract for the static routes the device holds: per-entry
CRUD, one entry per next hop keyed by ``(vrf, destination_cidr, gateway, interface)``
(``StaticRoute``), plus a configuration-view read. All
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
        """Create the entry ``route`` states, or update its non-key fields in place.

        Creates the entry, or updates its non-key fields (``name``, ``probe``, ``distance``,
        ``tag``, ``enabled``) in place where the entry of ``route``'s key ``(vrf,
        destination_cidr, gateway, interface)`` is held (``StaticRoute``, *Identity*;
        ``route.vrf`` ``None`` = the main table). Changing a next hop is a removal and an add. An
        entry of another key, in this instance or another, is not touched. Idempotent by key —
        repeating a call converges to the same state.

        On a family that holds a field per route rather than per next hop (a name, a distance, a
        tag, the administrative state), a write that would give one entry a value its sibling
        entries of the same route do not hold is refused per value (``NotSupportedError``), naming
        the siblings: the write would change what the read reports for them. On a family whose
        route object holds a list of next hops, the write adds the next hop to the route object,
        creating the object where none is held.

        Reading the routes back (``list_static_routes``) reports them in no particular order.
        A destination with host bits set is malformed (``ValueError``): it is never written as
        the network it lies in (``docs/archetypes/README.md``, "Reads back").
        A next hop of another address family than the destination (an IPv6 next hop for an
        IPv4 destination, or the reverse) is malformed too (``ValueError``). An entry whose
        ``gateway`` and ``interface`` are both ``None`` is malformed (``ValueError``). A ``tag`` of
        ``0`` or outside ``1`` to ``4294967295`` is malformed (``ValueError``) on every family,
        before anything is sent.

        A family whose overlay's default route (``SiteToSiteVpn``) is an entry of this route
        table reserves its name: a *route* of that name raises ``ValueError``.

        ``route.vrf`` is the routing instance the entry is written in; the same destination and
        next hop in two instances is two entries. A non-``None`` ``vrf`` or ``probe`` the family
        cannot write is refused per value (``NotSupportedError``). A ``vrf`` or ``probe`` that is
        well-formed but that the device does not hold raises ``KeyError``, from the driver's own
        read before any write; it is neither a ``ValueError`` nor a refusal, and the member
        creates neither. A ``tag`` other than ``None``, or ``enabled=False``, on a family whose
        entry cannot hold it is refused per value (``NotSupportedError``) before anything is sent;
        so is a write of a key whose entry takes its tag from a setting held above the route,
        naming that setting.

        Two cases keep a raise and a refusal for now, each to be lifted as its way out is made: a
        family whose reference prints no default for the entry's state raises over an entry that
        prints no state until the default is established, and a write of that entry's key is
        refused per value; a family whose configuration groups can hold static-route statements
        raises over the routes of a static block where an applied group holds them, or where the
        driver cannot tell what an applied group holds, and a write of an affected key or into
        that block is refused per value.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found entry of ``route``'s key (absent if it was absent) where the family
        commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def remove_static_route(
        self,
        name: str | None = None,
        vrf: str | None = None,
        *,
        destination_cidr: str | None = None,
        gateway: str | None = ...,
        interface: str | None = ...,
    ) -> None:
        """Remove the entry of the key given, or, deprecated, the entry named *name* in *vrf*.

        Key form: *destination_cidr*, *gateway* and *interface* given, *vrf* given or ``None`` for
        the main table, removes the entry of that key (``StaticRoute``, *Identity*). *gateway* and
        *interface* are passed explicitly in the key form, ``None`` meaning the entry names none:
        the protocol declares the default ``...`` only so that the name form stays callable (as
        ``GatewayRedundancy.get_group`` declares one), and omitting either in the key form is a
        ``ValueError``. Raises ``KeyError`` where no entry answers. Where two or more held entries
        answer to the key (a family whose own key is a number it assigns), the call removes every
        one (``docs/archetypes/README.md``, "Where two or more held objects answer to the key
        itself"). On a family whose route object holds a list of next hops, removing the last
        next hop removes the route object. The removal is refused per value
        (``NotSupportedError``) while the entry holds a setting the record does not report
        (``docs/archetypes/README.md``, "No side effects"), naming it. The key form is also refused
        per value (``NotSupportedError``), naming the entry, where ``list_static_routes`` would
        raise over the entry that answers (an entry the record cannot state), and nothing is
        removed; there is no way out through the contract (``docs/archetypes/README.md``, "A
        device can hold such text all the same").

        Name form (deprecated): *name* given, *destination_cidr* ``None``, *gateway* and
        *interface* omitted (given with *name*, a ``ValueError``). It selects, on the pattern of
        ``LinkAggregation.remove_group``, the entry whose ``name`` is *name* in *vrf*:
        ``KeyError`` where none answers, and refused per value (``NotSupportedError``, naming the
        entries, nothing removed) where two or more answer ("Nothing picked"), since a name is a
        label: the key form removes each of them by its key. The name form too is refused per
        value (``NotSupportedError``), naming the entry, where ``list_static_routes`` would raise
        over the entry that answers, and nothing is removed. On a family with no name field no
        entry answers to a name. The driver warns (``DeprecationWarning``, attributed to the
        caller's line) when the name form is used; nothing in ``testprotocols`` warns. A consumer
        that runs with warnings as errors migrates the call before it upgrades, or filters this
        ``DeprecationWarning`` for the period.
        Exactly one of *name* and *destination_cidr* is given (``ValueError`` otherwise).

        In both forms ``vrf=None`` is the main table; the main table has no name in this
        contract, so the family's own name or number for it is refused per value
        (``NotSupportedError``) before any write. A ``vrf`` the device does not hold raises
        ``KeyError``, from the driver's own read before any write. For the name a family reserves
        for the overlay's default route (``add_static_route``) it raises ``KeyError`` too: that
        route is not a static route. Entries in other instances are not touched.

        At removal the member is ``remove_static_route(*, destination_cidr, gateway, interface,
        vrf)``, the key alone, keyword-only, so a positional call fails loudly.

        Deprecated: *name*; pass the key (*destination_cidr*, *gateway*, *interface* and *vrf*).
        At removal *name* goes and the member takes the key alone, keyword-only. Removal not
        before the first release 6 months after the release that deprecates it.
        """
        ...

    def list_static_routes(self) -> list[StaticRoute]:
        """Return the configured static routes (config view, not the RIB).

        Reports every entry the device holds, of every instance, each with its ``vrf``, one record
        per next hop, in no particular order (``StaticRoute``, *Identity*). Where the device holds
        two entries of one key (a family whose own key is a number it assigns), the read raises
        naming them (``docs/archetypes/README.md``, "Ambiguous object"). An entry the record cannot
        state still raises naming it: a discard or blackhole entry, a next hop learned from DHCP, a
        next hop in another routing instance. So does an entry holding a setting off its documented
        default that the record cannot state (a second ranking beside the distance, or a liveness
        check bound to the route, say), the error naming the entry and the setting (``GAPS.md``,
        2026-12-15; ``docs/archetypes/README.md``, "Error text"); such an entry is never left
        out of the read (the leaving out "Read and write reach" allows for a meaning-changing
        parameter does not apply here). A numeric route tag and the entry's own administrative
        state are reported (``StaticRoute.tag``, ``enabled``). A driver that does not yet state
        the tag raises over an entry that holds one, as does every driver over an entry that takes
        its tag from a setting held above the route, the error naming that setting. Two cases keep
        a raise for now: a family whose reference prints no default for the entry's state raises
        over an entry that prints no state until the default is established; a family whose
        configuration groups can hold static-route statements raises over the routes of a static
        block where an applied group holds them, or where the driver cannot tell what an applied
        group holds. On a family whose entry holds a preference per route and one per next hop, a
        held per-route preference is such an entry (``StaticRoute.distance``), on a released switch
        family as on the router family. The two raises named above do not extend to
        ``distance`` or the interface next hop; no other released read newly raises for them, save
        in the one case the next paragraph states. A route the device installs itself, with no
        configured entry behind it (a route a DHCP client installs, say), is no static entry: it is
        not listed, and no write of this capability touches it.

        Where the family's cited pages do not show the distance or the interface next hop but the
        driver's parse carries it, the read reports it, with an ``unverified:`` mark on the driver's
        line; a write of such a value is refused per value until the page shows its form. A driver
        whose parse does not yet carry the value adds it from the output its read already fetches
        and reports it the same way; the read never reports ``None`` for a value it did not read.
        Where no output the read fetches carries the value, the read raises the no-acknowledgement
        error naming the entry and the field. An entry the read refuses today for an interface next
        hop is still refused until the page shows the form.

        The overlay's default route (``SiteToSiteVpn``) is not listed, also where the family
        keeps it in this route table.
        """
        ...
