"""Site-to-site VPN template — managed SD-WAN appliance.

Defines the abstract contract for an appliance's participation in the
site-to-site VPN overlay: its role (hub / spoke / disabled), the hubs a
spoke connects to (including whether the default route points into the
overlay), the local subnets advertised into the overlay, and a read of peer
reachability.

The configuration is one ``SiteToSiteVpnConfig``, read and written as one record
(``docs/archetypes/README.md``, "Read and write reach") —
role and hubs are semantically coupled (hubs are only meaningful for a
spoke), and a managed appliance exposes overlay participation as a single
configuration surface. "Point the default route into the overlay" is a
config edit: get, flip ``use_default_route`` on a hub entry, set.

Mapping pattern — relational role models: on some management planes the
role is not stored on the device. Hub-ness exists only relationally (an
edge *is* a hub because other sites' configs reference it), and the
default-route intent is a backhaul designation rather than a per-hub flag.
A driver for such a product synthesizes the role on read (referenced as
hub anywhere → ``HUB``; overlay enabled with hub list → ``SPOKE``) and on
write registers/dereferences the device in the relevant site configs. The
round-trip is intent-preserving even where the stored shape differs.

In scope: overlay participation (role, hubs + default route, subnets),
overlay exclusions (flow-level membership carve-outs — local breakout),
peer status, and observed overlay path quality at the family's grain
(``get_vpn_session_metrics``, an optional member — the *tunnel* quantity, distinct from the
underlay probe metrics on ``Router.get_wan_path_metrics``; see SPLITS.md),
with the per-local-uplink read ``get_vpn_path_metrics`` deprecated.

*One grain per family.* ``get_vpn_session_metrics`` reports figures at one grain, fixed for
the family: per session, per tunnel, per pair of local uplink and remote site, or per local
uplink; each part of the peer record's key the figures are not attributed to is ``None``,
"not resolved" (``VpnSessionMetrics``).

*The join.* A ``VpnSessionMetrics`` record and a ``VpnPeerStatus`` record join where every
part the metrics record resolves equals the peer record's part. A part the metrics record does
not resolve matches any value; a part the peer record does not report (``uplink`` ``""``
during the period, ``None`` after it) joins only a metrics record that does not resolve it.
Since one read has one grain, a peer record joins at most one metrics record; a metrics record
that resolves fewer parts joins every peer record its parts match.

Overlay *membership* — which flows are in the overlay at all
(role, hubs + default route, subnets, exclusions) — lives here; path
selection *within* a domain (e.g. which overlay uplink, or which internet
uplink) lives in ``sdwan_policy_manager``.

Out of scope: VPN-scoped firewall rules (see ``l3_firewall``), IPsec crypto
parameters (no driving test; highly vendor-divergent — add on evidence), and
path steering across the overlay (see ``sdwan_policy_manager``). Tunnels to
endpoints that are not sites of the overlay are reported by ``get_vpn_peers``
with ``VpnPeerKind.GATEWAY``; no member configures or resets them.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.sdwan_appliance import (
    FlowMatch,
    SiteToSiteVpnConfig,
    VpnPeerStatus,
    VpnSessionMetrics,
)
from testprotocols.models.wan_edge import PathMetrics


@runtime_checkable
class SiteToSiteVpn(Protocol):
    """Abstract contract for an appliance's site-to-site VPN overlay."""

    def set_vpn_config(self, config: SiteToSiteVpnConfig) -> None:
        """Write the appliance's overlay participation *config*.

        The config is complete — role, hubs (spoke only, priority order),
        and subnet advertisement. The reported fields are written; an object in the record
        is created or updated in place, one absent is removed only if the read reports it;
        unreported parameters keep their values (``docs/archetypes/README.md``, "Read and
        write reach"). The administrative state of the overlay's tunnel is this write's: on a
        family where the tunnel is also a routed interface, ``RoutedInterfaces.set_interface``
        refuses an ``enabled`` that differs from it. The sentence that removes an absent
        reported object holds for ``hubs``; the subnets follow the paragraphs below.

        ``subnets`` lists the local subnets the family can advertise into the overlay, each with
        whether it is advertised. The read reports every such subnet, advertised or not. The
        write sets the flag of each; it neither creates nor removes a subnet: a subnet is local
        through the member that owns the local network (``ApplianceVlans``,
        ``RoutedInterfaces``, ``StaticRoutes``). The local subnets are the prefixes those
        members' reads report on the unit that the family can advertise into the overlay (the
        driver's docstring states which, with its source); on a router that is every such
        prefix ``RoutedInterfaces`` and ``StaticRoutes`` report, never a subset the driver
        picks, so the set is the same on every driver of the family. An omitted subnet is
        refused per value (proposal question 12, "Omission"), and so is a requested subnet the
        read does not report (``NotSupportedError``, naming the subnet), before any write. To
        stop advertising a subnet, list it with ``advertise=False``. A requested subnet the read
        does not report is a per-value refusal and not a ``KeyError``: it is an entry of a list
        write that the write cannot make read back (the write never creates a subnet), not a
        selector naming an absent object.

        On a family whose overlay advertises from a prefix list of the device's own, a subnet's
        flag is that list's evaluation of the subnet's exact prefix: ``True`` where the list
        admits it, ``False`` otherwise. The write sets ``True`` by adding an admitting entry for
        the exact prefix and ``False`` by removing the admitting entry for it; it removes, moves
        or rewrites no other entry. Where the flag would not read back, the write is refused per
        value, naming the entry that prevents it: ``True`` where a refusing entry for the exact
        prefix is held, or where an entry for another prefix decides the subnet's prefix before
        the added entry would; ``False`` where another entry would still admit the prefix once
        the subnet's own entry is removed. On a list evaluated in order, the admitting entry is
        added after every held entry (the next position the family numbers), and a family with
        no free position there refuses per value; a family whose entries are not ordered (one
        object per advertised prefix) places none. An entry for a prefix that is not a local
        subnet (an aggregate, a prefix no local network holds) is not reported and is left
        alone. These sentences apply "Reads back" and "Matched by key"
        (``docs/archetypes/README.md``): each refusal is where the flag would not read back, and
        the unreported entries count for the added entry's position.

        Where the object the overlay's advertisement reads is also written by
        ``Bgp.set_bgp_config`` (``BgpConfig.advertised_networks``), the two members share one
        device list (proposal question 12, "One device list"). ``set_bgp_config`` owns that
        object, since its record states the whole list: ``set_vpn_config`` refuses per value a
        flag change that would change what ``get_bgp_config`` reports (``NotSupportedError``,
        naming the object and ``Bgp.set_bgp_config``), and its read still reports the flags.
        Each router driver states, with its source, whether its family's overlay advertisement
        and BGP networks are one object; until it has, its ``set_vpn_config`` refuses per value
        every flag change on a family that advertises from a prefix list and composes ``Bgp``.
        A family that advertises local subnets in neither form refuses the subnet part.

        Reading the configuration back (``get_vpn_config``) reports no hubs for any role but
        ``VpnRole.SPOKE``, whatever hubs were written.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found overlay participation where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    def get_vpn_config(self) -> SiteToSiteVpnConfig:
        """Return the current overlay-participation configuration."""
        ...

    def get_vpn_peers(self) -> list[VpnPeerStatus]:
        """Return the observed status of every tunnel the device holds, one record per session,
        whatever the far end is.

        ``VpnPeerStatus.kind`` says what the far end is, and which namespace ``name`` is in: on a
        ``VpnPeerKind.SITE`` record ``name`` is the name ``VpnHub.name`` takes for the same site;
        a ``VpnPeerKind.GATEWAY`` record names an endpoint that is not a site of the overlay, by
        the device's own name, which no hub write takes; a tunnel whose far end the driver
        cannot place reads ``VpnPeerKind.UNKNOWN``, and is never left out. Each record carries
        the device's own key for the session, complete and unique,
        ``(kind, name, uplink, remote_device, remote_transport)`` (``VpnPeerStatus``). A driver
        refuses ``get_vpn_peers`` (``NotSupportedError``) only where it cannot name a peer at
        all (the device prints no identifier for it), or where it cannot state the key: on a
        unit that holds an IPv4 and an IPv6 session to one peer over one uplink where the
        device's identifier of the tunnel does not include the address family
        (``VpnPeerStatus``, *Address family*). A family that cannot name the remote
        transport of its sessions reports one record per ``(name, uplink)`` with the state the
        device itself prints for that pair, or refuses ``get_vpn_peers`` where the device prints
        only per-session states; disagreeing sessions are never reported as
        ``VpnPeerState.UNKNOWN``. The two reads join as the module docstring states (*The
        join*).

        Empty list when the device participates in no overlay.
        """
        ...

    def get_vpn_exclusions(self) -> list[FlowMatch]:
        """Return the flow matches excluded from the overlay (local breakout).

        Flows matching an entry bypass the site-to-site overlay and egress
        the local uplink, even when an overlay route — including an overlay
        default learned from a routing protocol — covers the destination.
        Empty list when every flow is eligible for overlay routing.
        """
        ...

    def set_vpn_exclusions(self, rules: list[FlowMatch]) -> None:
        """Replace the overlay-exclusion rule set with *rules*.

        Whole-replace; read-modify-write is the caller's responsibility.
        Products that cannot express a constrained field (e.g. source-side
        matches) raise rather than approximate. A successful write leaves
        vendor rule kinds outside this contract (e.g. application-based
        exclusions) unchanged.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found overlay-exclusion rule set where the family commits atomically,
        otherwise the steps applied before the rejection, the vendor rule kinds outside this
        contract included.
        """
        ...

    def get_vpn_session_metrics(self, timespan_s: int) -> list[VpnSessionMetrics]:
        """Return observed overlay path quality over the last *timespan_s* seconds, at the
        family's grain.

        An optional member: it is declared on every implementer, and a family without a figure
        the rules below admit refuses it (``NotSupportedError``, citing the source of the
        absence); a family that publishes an overlay figure at any of the grains
        ``VpnSessionMetrics`` states implements the member; one that publishes none refuses it.

        One record per key the family's grain resolves, on the key of the peer record,
        ``(kind, name, uplink, remote_device, remote_transport)``, each part the figures are not
        attributed to ``None``, "not resolved" (``VpnSessionMetrics``); ``uplink`` is the uplink
        name (``testprotocols.wan_uplinks``). All records of one read resolve the same parts,
        and the key is unique in the list; nothing is aggregated across sessions, peers or
        uplinks by the driver. A family that publishes figures at more than one grain reports
        the one whose resolved parts include those of every other; where none does, it refuses
        the member (``NotSupportedError``, naming the grains), and a driver never picks between
        grains (``docs/archetypes/README.md``, "Nothing picked"). The two reads join as the
        module docstring states (*The join*). A key with no measurement in the window is
        absent: presence is evidence the session, uplink or pair carried measured traffic.

        A figure is admitted where its recorded source names its statistic
        (``docs/archetypes/README.md``, "Named statistic") and the side that measures it;
        otherwise it is ``None``. Each figure is the one the device publishes over the window;
        a driver never computes one from others, whether from the samples of one session or
        across sessions (``docs/archetypes/README.md``, "Nothing derived"). A family whose
        documentation names no statistic or no measuring side for any figure refuses the
        member, and lists it with the driver as a check. There is no *peer* filter: the
        caller selects by any key part. This is the **tunnel** quantity — the path quality the
        product's own overlay steering evaluates — not the underlay probe metrics of
        ``Router.get_wan_path_metrics``.

        *timespan_s* is the window the caller asks: the caller owns the freshness/staleness
        trade and sizes its observation intervals beyond the product's reporting lag. What the
        figures cover is stated on each record from the source
        (``VpnSessionMetrics.figures_span``); a test that compares figures across families
        requires the same span on both.

        An empty list means that nothing had a measurement in the window, a device in no
        overlay included; a test that needs "no overlay" reads ``get_vpn_peers``.
        """
        ...

    @deprecated(
        "Deprecated: use get_vpn_session_metrics. Removal not before the first release 6 "
        "months after the release that deprecates it.",
        category=None,
    )
    def get_vpn_path_metrics(
        self, timespan_s: int, peer: str | None = None
    ) -> dict[str, PathMetrics]:
        """Return observed overlay path quality per local uplink.

        Keyed by the uplink name (``testprotocols.wan_uplinks``) of the local
        uplink (``PathMetrics.link_name`` repeats the key). Each figure is the device's own
        per-uplink figure, the one the product's own overlay steering evaluates; the member is
        implemented only where the device itself publishes a figure per local uplink, and a
        driver that would have to average or otherwise combine sessions refuses the member
        (``NotSupportedError``). *peer* is refused per value (``NotSupportedError``) where that
        figure is not a figure for the named peer; *peer* is a peer's name as
        ``get_vpn_peers`` reports it, the name ``VpnHub.name`` takes for the same site. This is
        the **tunnel** quantity, not the underlay probe metrics of
        ``Router.get_wan_path_metrics``.

        *timespan_s* is the window the caller asks: the caller owns the freshness/staleness
        trade and sizes its observation intervals beyond the product's reporting lag. Where the
        device publishes a current value rather than a figure over *timespan_s*, the driver says
        so in its docstring's ``lossy:`` line, or refuses the read. An uplink absent from the
        result carried no measured overlay path in the window — presence is itself evidence a
        tunnel rode that uplink. Empty dict when the device participates in no overlay.
        During the period a family whose per-uplink figure the rules of
        ``get_vpn_session_metrics`` admit reports it on both reads, on the session read as
        records whose ``kind`` and ``name`` are ``None``.

        Deprecated: use :meth:`get_vpn_session_metrics`. Removal not before the first release 6
        months after the release that deprecates it.
        """
        ...


@runtime_checkable
class SiteToSiteVpnWhiteBox(SiteToSiteVpn, Protocol):
    """White-box extension of SiteToSiteVpn: operator levers with no intent-level equivalent.

    Drivers with exec-level access to the device satisfy it; drivers that only
    reach an intent-level management plane satisfy the base ``SiteToSiteVpn`` alone.
    Tests that need a lever pin against ``SiteToSiteVpnWhiteBox`` and accept the
    collection-skip on drivers that do not satisfy it (LEVELS.md).
    """

    def reset_tunnel(self, peer: str) -> None:
        """Tear down the tunnel to *peer* (its name as ``get_vpn_peers`` reports it).

        *peer* is the name of a ``VpnPeerKind.SITE`` record; a name that only
        ``VpnPeerKind.GATEWAY`` or ``VpnPeerKind.UNKNOWN`` records carry is refused
        (``NotSupportedError``, naming the peer), nothing sent: resetting a gateway tunnel is not
        this member's.

        The tunnel is torn down and it re-establishes on its own. The member tears down the
        key-exchange association with the peer, and with it everything negotiated under it, so
        the tunnel is re-established from the key exchange. The member tears the association
        down over every session with the peer. Raises KeyError if *peer* is not a known peer.
        A family that can only reset every peer at once refuses the member. A family that can
        only clear the data associations of a peer refuses the member (``NotSupportedError``,
        nothing sent).

        The reset is confirmed by the peer's ``uptime_seconds`` restarting (``VpnPeerStatus``)
        where the family prints it, otherwise by a capture of the new key exchange. It is
        confirmed on each record of the peer: the uptime fields are per record.
        """
        ...
