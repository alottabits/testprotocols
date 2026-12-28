"""Static-route template — WAN edge (twin and managed appliance).

Defines the abstract contract for the static routes the device holds: per-entry CRUD, one entry per
next hop keyed by ``(vrf, destination_cidr, gateway, interface, gateway_learned, gateway_vrf)``
(``StaticRoute``), plus a configuration-view read. All reviewed management planes store static
routes as individual objects, so the contract is per-entry CRUD — deliberately not the
whole-list-replace shape used by the firewall/steering policies.

``list_static_routes`` returns the *configured* entries (config view);
the *operational* routing table (RIB) read stays on
``router.Router.get_routing_table``.

In scope: add/update, remove, and list the static routes the device holds, whoever created them, and
the listing of the instances *vrf* names (``list_vrfs``).

Out of scope: RIB reads (see ``router``), dynamic routing — BGP — (deferred
in GAPS.md), and policy-based routing / steering (see
``sdwan_policy_manager``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import GatewayVrf, StaticRoute


@runtime_checkable
class StaticRoutes(Protocol):
    """Abstract contract for a WAN edge's static routes: the static routes the device holds.

    Every static route the record describes is listed and managed, whoever created it
    (``docs/archetypes/README.md``, "Read and write reach").
    """

    def add_static_route(self, route: StaticRoute) -> None:
        """Create the entry ``route`` states, or update its non-key fields in place.

        Creates the entry, or updates its non-key fields (``name``, ``probe`` with ``probe_owner``
        and ``probe_id``, ``distance``, ``tag``, ``enabled``, ``discard_notice``) in place where the
        entry of ``route``'s key ``(vrf, destination_cidr, gateway, interface, gateway_learned,
        gateway_vrf)`` is held (``StaticRoute``, *Identity*; ``route.vrf`` ``None`` = the instance
        the driver works in by default). Changing a next hop is a removal and an add. An entry of
        another key, in this instance or another, is not touched. A family that cannot hold a
        discard route beside a next hop for one destination (one route object, or one entry, per
        destination) refuses the add of either per value (``NotSupportedError``) while the other is
        held, naming it. A field a discard route of the family cannot hold (a *probe*, a *tag*) is
        refused per value on such a route. Idempotent by key — repeating a call converges to the
        same state.

        On a family that holds a field per route rather than per next hop (a name, a distance, a
        tag, the administrative state), the write is sent: it changes the field for the sibling
        entries of the same route too, and the read shows that. The driver's docstring states which
        fields the route shares (``docs/archetypes/README.md``, "Shared-object scope"). On a family
        whose route object holds a list of next hops, the write adds the next hop to the route
        object, creating the object where none is held.

        Reading the routes back (``list_static_routes``) reports them in no particular order. A
        destination with host bits set is malformed (``ValueError``): it is never written as the
        network it lies in (``docs/archetypes/README.md``, "Reads back"). A next hop of another
        address family than the destination (an IPv6 next hop for an IPv4 destination, or the
        reverse) is malformed too (``ValueError``). An entry whose ``gateway`` and ``interface`` are
        both ``None`` is malformed (``ValueError``) unless ``discard`` or ``gateway_learned`` is
        ``True``, or ``gateway_vrf`` names another instance. A ``tag`` of ``0`` or outside ``1`` to
        ``4294967295`` is malformed (``ValueError``) on every family, before anything is sent.

        ``discard_notice`` is a non-key field: where the destination already holds a discard route,
        writing the other value changes that route and adds no second one. On a family where one
        setting decides the notice for every discard route (a setting of the null interface, say), a
        value other than the one in effect is written there, and every other discard route reads the
        new value too; the driver states that reach in a ``lossy:`` line ("Shared-object scope"),
        which also names the order of the two steps. A value equal to the one in effect leaves the
        setting alone.

        Writing that setting is one of the steps the failure outcome covers. After a rejection the
        setting and the entry are as found where the family commits atomically; otherwise the steps
        applied before the rejection stay, the setting included where it was written first.

        Two entries that differ in ``gateway_learned`` or ``gateway_vrf`` only are two entries.
        Where the device would replace an entry of another key by the new one, the call is refused
        per value, naming the held entry: the driver's own command would destroy a route the caller
        did not name.

        A tracking object the driver created for a route stays when the route goes, since something
        else may have come to use it. ``ReachabilityProbe.remove_probe`` takes it away with its
        probe, unless a route or another line names it.

        A family whose overlay's default route (``SiteToSiteVpn``) is an entry of this route
        table reserves its name: a *route* of that name raises ``ValueError``.

        ``route.vrf`` is the routing instance the entry is written in; the same destination and next
        hop in two instances is two entries. A non-``None`` ``vrf`` or ``probe`` the family cannot
        write is refused per value (``NotSupportedError``). A ``vrf`` or ``probe`` that is
        well-formed but that the device does not hold raises ``KeyError``, from the driver's own
        read before any write; it is neither a ``ValueError`` nor a refusal, and the member creates
        neither. A record equal to the held entry sends nothing, also where its probe is gone. A
        ``tag`` other than ``None``, or ``enabled=False``, on a family whose entry cannot
        hold it is refused per value (``NotSupportedError``) before anything is sent; a write of a
        key whose entry takes its tag from a setting held above the route raises the error the read
        raises over it, naming that setting. A write of a key whose held entry
        ``list_static_routes`` raises over raises the same no-acknowledgement error, and nothing is
        sent (``docs/archetypes/README.md``, "Which error").

        Two cases keep a raise for now, each to be lifted as its way out is made: a family whose
        reference prints no default for the entry's state raises over an entry that prints no state
        until the default is established, and a write of that entry's key raises the same error; a
        family whose configuration groups can hold static-route statements raises over the routes of
        a static block where an applied group holds them, or where the driver cannot tell what an
        applied group holds, and a write of an affected key or into that block raises the same
        error.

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
        gateway_learned: bool = False,
        gateway_vrf: str | GatewayVrf | None = GatewayVrf.SAME_AS_ROUTE,
    ) -> None:
        """Remove the entry of the key given, or, deprecated, the entry named *name* in *vrf*.

        Key form: *destination_cidr*, *gateway* and *interface* given, *vrf* given or ``None`` for
        the instance the driver works in by default, removes the entry of that key (``StaticRoute``,
        *Identity*). *gateway* and *interface* are passed explicitly in the key form, ``None``
        meaning the entry names none: the protocol declares the default ``...`` only so that the
        name form stays callable (as ``GatewayRedundancy.get_group`` declares one), and omitting
        either in the key form is a ``ValueError``. ``gateway=None`` with ``interface=None`` names
        the discard route of the destination, whatever its ``discard_notice``, and with
        ``gateway_learned=True`` the route whose next hop is learned on no named interface. With a
        *gateway_vrf* other than ``GatewayVrf.SAME_AS_ROUTE`` it names the entry that names that
        instance alone. ``gateway_learned=True`` belongs to the key form: with an address in
        ``gateway``, or with ``name``, it is a caller error (``ValueError``). So is another
        *gateway_vrf* than the default beside ``name``. Where the device's removal cannot tell two
        held entries apart, the call is refused per value, naming the other entry. A setting that
        decides the notice for every discard route stays as held. Raises ``KeyError`` where no entry
        answers. Where two or more held entries answer to the key (a family whose own key is a
        number it assigns), the call removes every one (``docs/archetypes/README.md``, "Where two or
        more held objects answer to the key itself"). On a family whose route object holds a list of
        next hops, removing the last next hop removes the route object. The removal takes the object
        whole, settings no read reports included. It is refused only where the family cannot remove
        the object, or where the result would not read back. It is sent too where
        ``list_static_routes`` raises over the entry that answers: a removal by key needs nothing
        the read could not state. Where a held entry cannot be read and may be the one named
        (nothing readable of its key differs from the request), the call raises the
        no-acknowledgement error naming the entry, never ``KeyError``, and nothing is sent; where
        any readable part of its key differs, it is another entry (``docs/archetypes/README.md``,
        "Which error").

        Name form (deprecated): *name* given, *destination_cidr* ``None``, *gateway* and *interface*
        omitted (given with *name*, a ``ValueError``). It selects, on the pattern of
        ``LinkAggregation.remove_group``, the entry whose ``name`` is *name* in *vrf*: ``KeyError``
        where none answers, and refused per value (``NotSupportedError``, naming the entries,
        nothing removed) where two or more answer ("Nothing picked"), since a name is a label: the
        key form removes each of them by its key. The name form too is sent where
        ``list_static_routes`` raises over the entry that answers. On a family with no name field no
        entry answers to a name. The driver warns (``DeprecationWarning``, attributed to the
        caller's line) when the name form is used; nothing in ``testprotocols`` warns. A consumer
        that runs with warnings as errors migrates the call before it upgrades, or filters this
        ``DeprecationWarning`` for the period. Exactly one of *name* and *destination_cidr* is given
        (``ValueError`` otherwise).

        A tracking object the driver created for a route stays when the route goes, since something
        else may have come to use it. ``ReachabilityProbe.remove_probe`` takes it away with its
        probe, unless a route or another line names it.

        In both forms ``vrf=None`` is the instance the driver works in by default, which its
        docstring names; it has no other name here (``docs/archetypes/README.md``, "One meaning of
        ``vrf``"). A ``vrf`` the device does not hold raises ``KeyError``, from the driver's own
        read before any write. For the name a family reserves for the overlay's default route
        (``add_static_route``) it raises ``KeyError`` too: that route is not a static route. Entries
        in other instances are not touched.

        At removal the member is ``remove_static_route(*, destination_cidr, gateway, interface,
        gateway_learned, gateway_vrf, vrf)``, the key alone, keyword-only, so a positional call
        fails loudly.

        Deprecated: *name*; pass the key (*destination_cidr*, *gateway*, *interface*,
        *gateway_learned*, *gateway_vrf* and *vrf*). At removal *name* goes and the member takes the
        key alone, keyword-only. Removal not before the first release 6 months after the release
        that deprecates it.
        """
        ...

    def list_static_routes(self) -> list[StaticRoute]:
        """Return the configured static routes (config view, not the RIB).

        Reports every entry the device holds but those named below, of every instance, each with its
        ``vrf``, one record per next hop, in no particular order (``StaticRoute``, *Identity*).
        Where the device holds two entries of one key (a family whose own key is a number it
        assigns), the read raises naming them (``docs/archetypes/README.md``, "Ambiguous object"). A
        route the record cannot state, in any part, makes the whole list raise, naming it. So does
        an entry bound to a deleted probe of which neither the name nor the identifier can be read
        any more (``StaticRoute.probe``), and one whose tracking object ``StaticRoute`` cannot
        state. So does an entry of which a reported field would be false: one that holds a second
        ranking beside the distance, or one that follows a health check the record cannot name,
        where ``probe`` ``None`` would say that it follows none. So does an entry that holds a
        second tag, or a tag with a type qualifier, which ``tag`` cannot state (``StaticRoute``).
        The error names the entry and the setting (``docs/archetypes/README.md``, "Error text"). Any
        other setting the record has no field for is no obstacle: the entry is reported with the
        fields the record has, the driver's docstring states which settings it knows it does not
        report, and a write that keeps the entry keeps them (``docs/archetypes/README.md``, "Read
        and write reach"; ``GAPS.md``, 2026-12-15). A numeric route tag and the entry's own
        administrative state are reported (``StaticRoute.tag``, ``enabled``). A driver that does not
        yet state the tag raises over an entry that holds one, as does every driver over an entry
        that takes its tag from a setting held above the route, the error naming that setting. Two
        cases keep a raise for now: a family whose reference prints no default for the entry's state
        raises over an entry that prints no state until the default is established; a family whose
        configuration groups can hold static-route statements raises over the routes of a static
        block where an applied group holds them, or where the driver cannot tell what an applied
        group holds. On a family whose entry holds a preference per route and one per next hop, a
        held per-route preference is such an entry (``StaticRoute.distance``), on a released switch
        family as on the router family. The two raises named above do not extend to ``distance`` or
        the interface next hop; no other released read newly raises for them, save in the one case
        the next paragraph states. A route the device installs itself, with no configured entry
        behind it (a route a DHCP client installs, say), is no static entry: it is not listed, and
        no write of this capability touches it.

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

        The routes of every part of the device with its own routes are reported, each with its
        ``vrf``, whichever one the driver's inventory names. On one router family that ``GAPS.md``
        (2026-12-26, "objects that a read leaves out on some families") counts for this member, a
        route of another logical device on the same router is left out, for now; the driver's
        docstring says so.
        """
        ...

    def list_vrfs(self) -> list[str | None]:
        """Return every instance the device holds, by the names *vrf* takes in every member of this
        device: ``None`` first, the others sorted.

        ``[None]`` means that it holds no other. A name listed here can still be refused per value
        by a member whose list holds for every instance or that does not reach that one. Where the
        management interface shows only the instances in which something is held, the driver's
        docstring says so.
        """
        ...
