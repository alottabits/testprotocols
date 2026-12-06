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

In scope: zone creation (``add_zone``; ``create_zone`` is deprecated) and
deletion, interface / network membership, zone defaults, masquerade and
MSS-clamping toggles, and zone-pair forwarding policy.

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
from testprotocols.models.firewall import DefaultAction, Zone, ZonePolicy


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

        A driver implements it by delegating: ``add_zone`` with the zone's three default
        actions, ``add_zone_interface`` for each interface, ``add_zone_network`` for each
        network, then ``set_zone_defaults`` for masquerade and MSS clamping where the zone sets
        them.

        Reading the zone back (``get_zone``) reports its interfaces in no particular order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found zones where the family commits atomically, otherwise the steps applied
        before the rejection.

        Deprecated: use :meth:`add_zone`, :meth:`add_zone_interface`, :meth:`add_zone_network`
        and :meth:`set_zone_defaults`. Removal not before the first release 6 months after the
        release that deprecates it.
        """
        ...

    def delete_zone(self, name: str) -> None:
        """Delete the zone identified by *name*.

        Raises KeyError if no zone with that name exists.
        """
        ...

    def list_zones(self) -> list[Zone]:
        """Return all zones currently configured on the device."""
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

        Raises KeyError if no zone with that name exists.
        Raises ValueError on a bad action value.

        Outbound translation has one writer per device: on a device whose ``NatRules`` writes
        outbound translation, by either pair (``set_outbound_rules`` or
        ``set_uplink_translation``), this member refuses ``masquerade=True`` per value.

        Deprecated: the plain ``str`` form of *input_action*, *forward_action* and
        *output_action*; the parameter narrows to :class:`~testprotocols.models.DefaultAction`.
        Removal not before the first release 6 months after the release that deprecates it.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found defaults of the zone where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    # --- Zone-pair forwarding ---

    def set_forwarding(self, src_zone: str, dst_zone: str, action: DefaultAction | str) -> None:
        """Set the default forwarding action between *src_zone* and *dst_zone*.

        *action* is one of ``"accept"``, ``"drop"``, ``"reject"``.

        Raises KeyError if either zone is unknown.
        Raises ValueError on a bad action value.

        Deprecated: the plain ``str`` form of *action*; the parameter narrows to
        :class:`~testprotocols.models.DefaultAction`. Removal not before the first release 6
        months after the release that deprecates it.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found forwarding action between the two zones where the family commits
        atomically, otherwise the steps applied before the rejection.
        """
        ...

    def list_forwarding(self) -> list[ZonePolicy]:
        """Return every configured zone-pair forwarding policy."""
        ...
