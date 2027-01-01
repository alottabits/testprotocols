"""Firewall / Zones template.

Defines the abstract contract for zone-based firewall administration —
the OpenWrt / firewalld / pfSense interface-group model in which traffic
policy is expressed at the zone level rather than as flat chain rules.

A zone groups one or more interfaces and / or CIDR networks under a
shared default-input / default-forward / default-output action. Per-zone-
pair forwarding policy controls fall-through traffic between zones; more
specific rules go in the ``packet_filter`` template (or the inherited
rule-administration surface on ``firewall.Firewall`` for gateway
devices) — on a zone-aware device they target a zone instead of a
chain, which drivers map internally.

In scope: zone creation (``add_zone``; ``create_zone`` is deprecated) and deletion, the listing of
the interface groups that rules can name, a zone's own switch, interface / network membership, zone
defaults, masquerade and MSS-clamping toggles, zone-pair forwarding policy with the pair's own
switch and its removal, and the device-wide zone firewall switch.

Out of scope: per-flow filtering (see ``packet_filter`` / ``firewall``),
NAT rules (see ``nat``), and per-zone counters (deferred — not all
drivers expose them).

Devices on a flat-chain firewall (no zones) should not compose this
template; ``packet_filter`` (or ``firewall`` for gateways) alone is
sufficient for them.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.firewall import DefaultAction, InterfaceGroup, Zone, ZonePolicy


@runtime_checkable
class FirewallZones(Protocol):
    """Abstract contract for zone-based firewall administration."""

    # --- Zone lifecycle ---

    def add_zone(
        self,
        name: str,
        *,
        default_input: DefaultAction,
        default_forward: DefaultAction,
        default_output: DefaultAction,
    ) -> None:
        """Create the zone *name* with these default actions, no interfaces and no networks.

        Membership is added with ``add_zone_interface`` and ``add_zone_network``; masquerade and
        MSS clamping stay off until ``set_zone_defaults`` sets them. Raises ValueError on a
        duplicate *name*. A family whose zones cannot hold a default-action value refuses it per
        value, before any change.

        Where the family holds its zones in a named container, the member does not create one. The
        zone goes into the container that holds the zones; where none holds any, into the only one
        the device has. None, or several without a zone: refused per value.

        ``DefaultAction.ACCEPT`` covers every protocol, as in ``set_forwarding``. A family that
        cannot accept every protocol there refuses it per value.

        On a family that holds the rules of all interfaces in one table, a zone's default is written
        at the place "One rule table" (``docs/archetypes/README.md``) gives.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found zones where the family commits atomically, otherwise the steps applied
        before the rejection.
        """
        ...

    @deprecated(
        "Deprecated: use add_zone, add_zone_interface, add_zone_network and set_zone_defaults. "
        "Removal not before the first release 6 months after the release that deprecates it.",
        category=None,
    )
    def create_zone(self, zone: Zone) -> None:
        """Create a new zone.

        Raises ValueError on a duplicate ``zone.name`` or on default
        action values outside ``{"accept", "drop", "reject"}``.

        A driver implements it by delegating: ``add_zone`` with the zone's three default actions;
        then ``set_zone_enabled(zone.name, False)`` where the zone's ``enabled`` is ``False``,
        before any interface or network is added, so the zone is never on with members;
        ``add_zone_interface`` for each interface, ``add_zone_network`` for each network, then
        ``set_zone_defaults`` for masquerade and MSS clamping where the zone sets them.

        Reading the zone back (``get_zone``) reports its interfaces in no particular order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found zones where the family commits atomically, otherwise the steps applied
        before the rejection.

        Deprecated: use :meth:`add_zone`, :meth:`add_zone_interface`, :meth:`add_zone_network`
        and :meth:`set_zone_defaults`. Removal not before the first release 6 months after the
        release that deprecates it.
        """
        ...

    def set_zone_enabled(self, name: str, enabled: bool) -> None:
        """Switch the zone *name* on or off, keeping its members and defaults; the member writes
        the zone's own switch only.

        Paired read: ``get_zone(name).enabled``. Raises ``KeyError`` if no zone with that name
        exists. A family whose zones have no switch refuses ``False`` per value
        (``NotSupportedError``) before anything is sent; ``True`` there sends nothing.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found zone where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...

    def delete_zone(self, name: str) -> None:
        """Delete the zone identified by *name*.

        It removes the zone with its memberships and the pairs that name it, which
        ``list_forwarding`` reports. The removal takes the object whole, settings no read reports
        included. It is refused only where the family cannot remove the object, or where the result
        would not read back.

        Raises KeyError if no zone with that name exists.
        """
        ...

    def list_zones(self) -> list[Zone]:
        """Return all zones currently configured on the device.

        An interface group that is no zone is reported by ``list_interface_groups``.
        """
        ...

    def list_interface_groups(self) -> list[InterfaceGroup]:
        """Return every named group of interfaces that firewall rules can refer to, whoever made it,
        the built-in ones included.

        *is_zone* says whether ``list_zones`` returns it. *interfaces* are its members, sorted;
        ``None``: the device works them out itself (a built-in group, or one that takes in or leaves
        out other groups), and the driver's docstring says how to see them. Where a group holds a
        member that is held off, the read raises the no-acknowledgement error, naming the group and
        the member (``docs/archetypes/README.md``, "Own state"). The member has no write:
        ``add_zone`` of a held name is sent, and the device answers. A family that holds no such
        group beside its zones refuses the member (``NotSupportedError``).
        """
        ...

    def get_zone(self, name: str) -> Zone:
        """Return the zone identified by *name*.

        Raises KeyError if no zone with that name exists.
        """
        ...

    # --- Membership ---

    def add_zone_interface(self, zone_name: str, interface: str) -> None:
        """Add *interface* to *zone_name*. No-op if already a member.

        Raises KeyError if no zone with that name exists.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found interfaces of the zone where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    def remove_zone_interface(self, zone_name: str, interface: str) -> None:
        """Remove *interface* from *zone_name*. No-op if not a member.

        Raises KeyError if no zone with that name exists.
        """
        ...

    def add_zone_network(self, zone_name: str, cidr: str) -> None:
        """Add the *cidr* network to *zone_name*. No-op if already a member.

        Raises KeyError if no zone with that name exists.
        Raises ValueError if *cidr* is malformed. A family whose zones keep only interfaces
        refuses it.
        """
        ...

    def remove_zone_network(self, zone_name: str, cidr: str) -> None:
        """Remove the *cidr* network from *zone_name*. No-op if not a member.

        Raises KeyError if no zone with that name exists. A family whose zones keep only
        interfaces refuses it.
        """
        ...

    # --- Per-zone defaults ---

    def set_zone_defaults(
        self,
        zone_name: str,
        *,
        input_action: DefaultAction | str | None = None,
        forward_action: DefaultAction | str | None = None,
        output_action: DefaultAction | str | None = None,
        masquerade: bool | None = None,
        mss_clamping: bool | None = None,
    ) -> None:
        """Update one or more default-policy fields of *zone_name*.

        Only fields passed (non-None) are changed. Action values must be
        one of ``"accept"``, ``"drop"``, ``"reject"``.

        ``DefaultAction.ACCEPT`` covers every protocol, as in ``set_forwarding``. A family that
        cannot accept every protocol there refuses it per value.

        On a family that holds the rules of all interfaces in one table, a zone's default is written
        at the place "One rule table" (``docs/archetypes/README.md``) gives.

        Raises KeyError if no zone with that name exists.
        Raises ValueError on a bad action value.

        On a device whose ``NatRules`` also writes outbound translation, *masquerade* is sent like
        any other field. It is the zone's own setting: ``get_zone_defaults`` reports it, and
        ``NatRules.get_outbound_rules`` leaves it out. ``masquerade=False`` removes a held
        masquerade rule of the zone.

        Deprecated: the plain ``str`` form of *input_action*, *forward_action* and
        *output_action*; the parameter narrows to :class:`~testprotocols.models.DefaultAction`.
        Removal not before the first release 6 months after the release that deprecates it.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found defaults of the zone where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    # --- Zone-pair forwarding ---

    def set_forwarding(
        self,
        src_zone: str,
        dst_zone: str,
        action: DefaultAction | str,
        *,
        enabled: bool = True,
    ) -> None:
        """Set the default forwarding action between *src_zone* and *dst_zone*.

        *action* is one of ``"accept"``, ``"drop"``, ``"reject"``.

        ``ACCEPT`` lets the traffic from *src_zone* to *dst_zone* pass whatever its protocol, never
        a selection of protocols. A family that cannot accept every protocol refuses ``ACCEPT`` per
        value (``NotSupportedError``), naming the protocols it can accept, before anything is sent.
        It promises the traffic from *src_zone* to *dst_zone* only. Replies are promised only where
        the pair from *dst_zone* to *src_zone* accepts too. The driver adds no rule for them.

        On a family that holds the rules of all interfaces in one table, the pair is written at the
        place "One rule table" (``docs/archetypes/README.md``) gives, or refused per value where no
        order gives it. A pair that blocks goes behind an access-list allow rule for replies
        (``SwitchAclRule.replies_only``).

        *enabled* is the pair's own switch (``ZonePolicy.enabled``): ``False`` writes the pair
        held switched off, ``True`` writes it on. A family whose pairs have no switch refuses
        ``False`` per value. On a family that holds one switch for both directions of a pair,
        the write sets that one switch, which both directions read.

        Raises KeyError if either zone is unknown.
        Raises ValueError on a bad action value.

        A family on which a written action would not read back (a ``DROP`` that the family holds
        as "no pair") refuses that action per value and names ``remove_forwarding``, unless its
        cited pages show that it can hold the action as a pair. On a family that holds a pair as
        one object for both directions, a write to one direction of a pair that holds no policy
        also writes the other direction's action, as the treatment it had (the traffic passes
        where no policy is held), so that the other direction's traffic is unchanged;
        ``list_forwarding`` then lists both directions.

        Deprecated: the plain ``str`` form of *action*; the parameter narrows to
        :class:`~testprotocols.models.DefaultAction`. Removal not before the first release 6
        months after the release that deprecates it.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found forwarding action between the two zones where the family commits
        atomically, otherwise the steps applied before the rejection.
        """
        ...

    def list_forwarding(self) -> list[ZonePolicy]:
        """Return every configured zone-pair forwarding policy but those named below.

        On a family that tells its pairs from other rules by the driver's mark, a policy of a zone
        pair without the mark is left out; the driver's docstring says so and names the mark.
        ``AccessLists.get_rule_table`` returns that rule among those that decide the traffic of an
        interface it names.

        ``ACCEPT`` is reported only for a pair that accepts every protocol. A pair that accepts some
        and drops the rest is neither ``ACCEPT`` nor ``DROP``: the read raises the
        no-acknowledgement error, naming the pair.
        """
        ...

    def remove_forwarding(self, src_zone: str, dst_zone: str) -> None:
        """Remove the policy the pair *src_zone* to *dst_zone* holds.

        Raises ``KeyError`` where either zone is unknown or the pair holds no policy. The pair of
        zones is the object. A policy that other pairs can name is another object. A pair absent
        from ``list_forwarding`` means, on every family, that it holds no policy and the device's
        default for traffic between zones with no policy applies; the driver's docstring states that
        default with its source. On a family that holds a pair as one device object for both
        directions, the removal removes both directions: it is refused per value while the other
        direction holds an action that differs from the treatment its absence gives, naming the
        other direction, and otherwise both directions leave ``list_forwarding``. A family whose
        cited pages show no removal form refuses the member (``NotSupportedError``). The removal
        takes the policy whole, settings no read reports included; it is refused only on the grounds
        above, or where the result would not read back.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found forwarding action between the two zones where the family
        commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    # --- Zone firewall switch ---

    def get_zone_firewall_enabled(self) -> bool | None:
        """Return whether the family's zone firewall is active for the whole device.

        ``True``, ``False``, or ``None`` where the family has no such device-wide switch (the
        zones apply as soon as they exist). Three cases: where the family holds the switch, the
        read returns its state; where the family's cited pages establish that it has no such
        switch, the read returns ``None`` and the write refuses; where the cited pages neither
        show the switch nor establish its absence, both members raise ``NotSupportedError``.

        On a family whose switch is an activation of a named profile per address family, with the
        zone pairs held inside a named profile, it reads ``True`` where both address families
        activate the profile that holds the capability's zone pairs, and ``False`` where neither
        activates a profile. Where the two differ in state or in profile, or activate a profile that
        does not hold the zone pairs, it raises naming them. Where more than one held profile holds
        the zone pairs it raises naming the profiles, whatever is activated, as a write of ``True``
        does there: it reports ``True`` only where exactly one held profile holds them, so a found
        ``True`` can always be written back.

        Where the family holds its zones in a named container (``add_zone``), the switch covers the
        default instance, and raises where the same container is active in another instance too.
        """
        ...

    def set_zone_firewall_enabled(self, enabled: bool) -> None:
        """Write the device-wide zone firewall switch.

        Raises ``NotSupportedError`` where the family has no such switch. The switch-off form is
        sent only where the family's cited pages show it. It writes the switch alone; no other
        member of this capability reads it or depends on it (``docs/archetypes/README.md``, "Own
        state").

        On a family whose switch is an activation of a named profile per address family, ``False``
        removes both activations. ``True`` is accepted wherever exactly one held profile holds the
        capability's zone pairs, whatever other profiles the device holds: the profile is then
        determined without a choice, the state ``get_zone_firewall_enabled`` requires for ``True``,
        and the write activates that profile for both address families. Where no held profile holds
        the zone pairs, ``True`` is refused per value (``NotSupportedError``), saying so. Where more
        than one does, ``True`` raises the no-acknowledgement error the read raises there, naming
        the profiles, and nothing is sent. No member creates the profile, and the driver never picks
        one.

        Where the family holds its zones in a named container (``add_zone``), the switch covers the
        default instance, and raises where the same container is active in another instance too.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found switch where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...
