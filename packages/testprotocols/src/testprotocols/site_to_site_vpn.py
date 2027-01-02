"""Site-to-site VPN template — managed SD-WAN appliance.

Defines the abstract contract for an appliance's participation in the
site-to-site VPN overlay: its role (hub / spoke / disabled), the hubs a
spoke connects to (and a hub's entries for other hubs, where the family
holds them), including whether the default route points into the
overlay, the local subnets advertised into the overlay, and a read of peer
reachability.

The configuration is one ``SiteToSiteVpnConfig``, read and written as one record
(``docs/archetypes/README.md``, "Read and write reach") —
role and hubs are semantically coupled (a spoke's hubs on every family; under
another role, the entries for other hubs a device in that role holds, where the
family holds them), and a managed appliance exposes overlay participation as a single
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
the read of every policy route the device holds (``get_policy_routes``, an optional member),
peer status, and observed overlay path quality at the family's grain
(``get_vpn_session_metrics``, an optional member — the *tunnel* quantity, distinct from the
underlay probe metrics on ``Router.get_wan_path_metrics``; see SPLITS.md),
with the per-local-uplink read ``get_vpn_path_metrics`` deprecated.

*One grain per family.* ``get_vpn_session_metrics`` reports figures at one grain, fixed for
the family: per session, per tunnel, per pair of local uplink and remote site, or per local
uplink; each part of the peer record's key the figures are not attributed to is ``None``,
"not resolved" (``VpnSessionMetrics``).

*The join.* A ``VpnSessionMetrics`` record and a ``VpnPeerStatus`` record join where every part the
metrics record resolves equals the peer record's part. A part the metrics record does not resolve
matches any value; a part the peer record does not report (``uplink`` ``""`` during the period,
``None`` after it) joins only a metrics record that does not resolve it. *tunnel_address*, which no
metrics record resolves, plays no part in the join. Since one read has one grain, a peer record
joins at most one metrics record; a metrics record that resolves fewer parts joins every peer record
its parts match.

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

from collections.abc import Sequence
from typing import Literal, Protocol, overload, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.firewall import PolicyRoute
from testprotocols.models.sdwan_appliance import (
    FlowMatch,
    SiteToSiteVpnConfig,
    VpnExclusion,
    VpnPeerStatus,
    VpnSessionMetrics,
)
from testprotocols.models.wan_edge import PathMetrics


@runtime_checkable
class SiteToSiteVpn(Protocol):
    """Abstract contract for an appliance's site-to-site VPN overlay."""

    def set_vpn_config(self, config: SiteToSiteVpnConfig | None) -> None:
        """Write the appliance's overlay participation *config*.

        The config is complete — role, hubs (a spoke's in priority order; a hub's entries for other
        hubs where the family holds them and its hub-role write form is cited), and subnet
        advertisement. The reported fields are written; an object in the record is created or
        updated in place, one absent is removed only if the read reports it; unreported parameters
        keep their values (``docs/archetypes/README.md``, "Read and write reach"). The
        participation's own administrative state is ``config.enabled``; on a family that switches
        the overlay off on its tunnel interface it is that interface's setting, which
        ``RoutedInterfaces.set_interface`` writes too: both reads report it, and the driver's
        docstring states the shared place. ``None`` removes the overlay participation
        (``get_vpn_config``, the current form): the role, the hub entries, and what a write of this
        member put inside the participation. A removed entry goes whole, the settings no read
        reports included; a setting outside those entries stays as held. Writing back ``None`` where
        none is held sends nothing. A family on which a device always holds a role refuses it per
        value. ``None`` is not reversible on a family that marks the participation by a value no
        field states; the driver's docstring names it. A configuration may be written over a
        participation that states no role. The sentence that removes an absent reported object holds
        for ``hubs``; the subnets follow the paragraphs below.

        ``subnets`` lists the local subnets the family can advertise into the overlay, each with
        whether it is advertised. The read reports every such subnet, advertised or not. The write
        sets the flag of each; it neither creates nor removes a subnet: a subnet is local through
        the member that owns the local network (``ApplianceVlans``, ``RoutedInterfaces``,
        ``StaticRoutes``). The local subnets are the prefixes those members' reads report on the
        unit that the family can advertise into the overlay (the driver's docstring states which,
        with its source); on a router that is every such prefix ``RoutedInterfaces`` and
        ``StaticRoutes`` report, never a subset the driver picks, so the set is the same on every
        driver of the family. A source's own state plays no part: a static route or an interface
        switched off is a source like any other. An omitted subnet is refused per value (proposal
        question 12, "Omission"), and so is a requested subnet the read does not report
        (``NotSupportedError``, naming the subnet), before any write. To stop advertising a subnet,
        list it with ``advertise=False``. A requested subnet the read does not report is a per-value
        refusal and not a ``KeyError``: it is an entry of a list write that the write cannot make
        read back (the write never creates a subnet), not a selector naming an absent object.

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

        Where the object the overlay's advertisement reads is also written by ``Bgp.set_bgp_config``
        (``BgpConfig.advertised_networks``), the two members share one device list (proposal
        question 12, "One device list"). Both are sent: a flag change also changes what
        ``get_bgp_config`` reports, and the driver's docstring states the shared place
        (``docs/archetypes/README.md``, "Shared-object scope"). Each router driver states, with its
        source, whether its family's overlay advertisement and BGP networks are one object. A flag
        that would not read back stays refused, as above. A family that advertises local subnets in
        neither form refuses the subnet part.

        Reading the configuration back (``get_vpn_config``) reports the hubs the device holds
        entries for, under any role. A write carrying hubs is accepted under ``VpnRole.SPOKE``, and
        under ``VpnRole.HUB`` on a family whose hub-role form for an entry for another hub is cited;
        otherwise it is refused per value (``NotSupportedError``, naming the role). An empty hub
        list is accepted under every role that then reads back; otherwise it is refused per value
        (``NotSupportedError``), naming the role.

        On a family whose advertisement is a prefix list evaluated in order, a write of
        ``advertise=False`` is refused per value, naming the entry, where a later held entry
        would decide the subnet's prefix once the subnet's own admitting entry is removed: the
        write that turns it back on would add its entry after that one and be refused, so the
        change could not be undone. This joins the refusals above for a flag that would not read
        back.

        In a write, ``role=DISABLED`` keeps the 0.13.0 request of the family, which the driver's
        docstring states with its source: on a family that holds the overlay's switch it sends that
        switch's off form; on the others it removes the participation. ``enabled`` does not change
        what ``DISABLED`` requests, save that ``enabled=False`` is refused per value on a family
        without the switch.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found overlay participation where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    @overload
    @deprecated(
        "pass form='current': the default becomes 'current' at the end of the period",
        category=None,
    )
    def get_vpn_config(self, form: Literal["legacy"] = "legacy") -> SiteToSiteVpnConfig: ...
    @overload
    def get_vpn_config(self, form: Literal["current"]) -> SiteToSiteVpnConfig | None: ...
    def get_vpn_config(
        self, form: Literal["legacy", "current"] = "legacy"
    ) -> SiteToSiteVpnConfig | None:
        """Return the current overlay-participation configuration, in the form *form* names.

        The two forms differ in how they read a device that holds no participation and one
        that holds it switched off by its own setting:

        - no participation: legacy ``role=DISABLED``, ``enabled=True``, no hubs, no subnets;
          current ``None``;
        - a participation switched on: the held role, ``enabled=True``, the hubs and subnets,
          in both forms;
        - a participation switched off by its own setting: legacy ``role=DISABLED``,
          ``enabled=False``, the held hubs and subnets; current the held role,
          ``enabled=False``, the held hubs and subnets.

        The legacy form keeps the 0.13.0 reading of ``role`` on every family. The current form
        never returns ``DISABLED``. So ``set(get())`` in the legacy form sends nothing in
        every row above (``set_vpn_config``, the ``DISABLED`` write rule).

        *form* is the opt-in selector of the placement ladder's retype, declared by two
        overloads: ``form: Literal["legacy"] = "legacy"`` returning ``SiteToSiteVpnConfig``,
        marked ``deprecated(..., category=None)`` (a type checker reports every call that
        resolves to it, the call with no argument included; nothing warns at run time), and
        ``form: Literal["current"]`` returning ``SiteToSiteVpnConfig | None``; a call with
        ``form="current"`` is not reported. Each implementer adds the *form* parameter and
        declares both overloads, stated verbatim in its docstring, its legacy overload marked
        with the same ``deprecated(..., category=None)``, which its docstring says: a single
        legacy signature does not satisfy the protocol, and the marker on the protocol's
        overload reaches only calls typed by the protocol. A driver not yet updated returns the
        legacy form and refuses ``"current"`` per value (``NotSupportedError``, naming the
        migration: implement the current form). At the end of the period the default moves to
        the ``"current"`` overload and ``VpnRole.DISABLED`` is removed; the selector is removed
        after a second period.

        Deprecated: ``form="legacy"`` as the default; pass ``form="current"``. The default
        becomes ``"current"`` at the end of the period. Removal not before the first release 6
        months after the release that deprecates it.
        """
        ...

    def get_vpn_peers(self) -> list[VpnPeerStatus]:
        """Return the observed status of every tunnel the device holds, one record per session,
        whatever the far end is.

        ``VpnPeerStatus.kind`` says what the far end is, and which namespace ``name`` is in: on a
        ``VpnPeerKind.SITE`` record ``name`` is the name ``VpnHub.name`` takes for the same site; a
        ``VpnPeerKind.GATEWAY`` record names an endpoint that is not a site of the overlay, by the
        device's own name, which no hub write takes; a tunnel whose far end the driver cannot place
        reads ``VpnPeerKind.UNKNOWN``, and is never left out. Each record carries the device's own
        key for the session, complete and unique, ``(kind, name, uplink, remote_device,
        remote_transport, tunnel_address)`` (``VpnPeerStatus``). A driver refuses ``get_vpn_peers``
        (``NotSupportedError``) where it cannot name a peer at all (the device prints no identifier
        for it). Where it cannot state the key, the read fails with the no-acknowledgement error,
        naming the peer (``docs/archetypes/README.md``, "Ambiguous object"): on a unit that holds an
        IPv4 and an IPv6 session to one peer over one uplink where the device's identifier of the
        tunnel does not include the address family and the two do not differ in *tunnel_address*
        (``VpnPeerStatus``, *Address family*). A family that cannot name the remote transport of its
        sessions reports one record per ``(name, uplink, tunnel_address)``, the last ``None`` where
        the device prints none, with the state the device itself prints for those, or refuses
        ``get_vpn_peers`` where the device prints only per-session states; disagreeing sessions are
        never reported as ``VpnPeerState.UNKNOWN``. The two reads join as the module docstring
        states (*The join*).

        Empty list when the device participates in no overlay.
        """
        ...

    @overload
    @deprecated(
        "pass form='current': the default becomes 'current' at the end of the period",
        category=None,
    )
    def get_vpn_exclusions(
        self, form: Literal["legacy"] = "legacy", *, vrf: str | None = None
    ) -> list[FlowMatch]: ...
    @overload
    def get_vpn_exclusions(
        self, form: Literal["current"], *, vrf: str | None = None
    ) -> list[VpnExclusion]: ...
    def get_vpn_exclusions(
        self, form: Literal["legacy", "current"] = "legacy", *, vrf: str | None = None
    ) -> list[FlowMatch] | list[VpnExclusion]:
        """Return the exclusions from the overlay (local breakout), in the form *form* names.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Flows matching an exclusion bypass the site-to-site overlay and leave by the
        exclusion's exit, even when an overlay route — including an overlay default learned
        from a routing protocol — covers the destination. Empty list when every flow is
        eligible for overlay routing, but for the case below.

        The list is in evaluation order; the first match decides. A condition the match does not
        state is reported in ``VpnExclusion.unreported_matches``. ``form="legacy"`` has no place for
        it and raises the no-acknowledgement error, naming the exclusion.

        The LAN interfaces a write binds an exclusion to are the device's form of it and no
        condition. Only an exclusion that does not apply on all of them names, as words, the
        interfaces it does apply on.

        On a family that does not evaluate its exclusions in list order, two held exclusions with
        different exits and overlapping matches each name the other in ``unreported_matches``, by
        its match in the device's own words: the list cannot say which of them decides. This word is
        not part of the key, so a request that gives the pair back is paired by the matches and the
        other words. It is no condition either: alone it does not make the legacy form raise.

        A policy entry that lets traffic past a tunnel without the driver's mark is reported by
        ``get_policy_routes``; the driver's docstring says so and names the mark. On a family that
        ``GAPS.md`` (2026-12-26, "rules without the driver's mark that no function reports") counts
        for this capability, the driver cannot read such an entry yet and refuses that member.

        ``form="current"`` returns one ``VpnExclusion`` per held exclusion, its match and its exit
        as the device holds it: an uplink name, an ``UplinkClass`` with the device's own labels
        (never resolved to uplink names, whatever the number of uplinks that carry them today), or
        ``ExclusionExit.DEVICE_CHOICE``. An exclusion whose exit the driver cannot state, or whose
        exit the record does not state (backup paths, failure paths, a wildcard other than the
        family's documented whole-category form, a mix of a direct and an overlay path), makes the
        current-form read raise, naming the exclusion and what its exit holds
        (``docs/archetypes/README.md``, "Ambiguous object"). Two held exclusions of one key are both
        reported. ``form="legacy"`` returns each exclusion's ``FlowMatch``, its exit not stated; a
        caller that needs the exit opts into ``form="current"``, the paired read of
        ``set_vpn_exclusions``.

        *form* is the opt-in selector of the placement ladder's retype, declared by two
        overloads: ``form: Literal["legacy"] = "legacy"`` returning ``list[FlowMatch]``, marked
        ``deprecated(..., category=None)`` (a type checker reports every call that resolves to
        it, the call with no argument included; nothing warns at run time), and
        ``form: Literal["current"]`` returning ``list[VpnExclusion]``; a call with
        ``form="current"`` is not reported. Each implementer adds the *form* parameter and
        declares both overloads, stated verbatim in its docstring, its legacy overload marked
        with the same ``deprecated(..., category=None)``, which its docstring says: a single
        legacy signature does not satisfy the protocol, and the marker on the protocol's
        overload reaches only calls typed by the protocol. A driver not yet updated returns the
        legacy form and refuses ``"current"`` per value (``NotSupportedError``, naming the
        migration: implement the current form). At the end of the period the default moves to
        the ``"current"`` overload, and every implementer moves it too; the selector is removed
        after a second period.

        Deprecated: ``form="legacy"`` as the default; pass ``form="current"``. The default
        becomes ``"current"`` at the end of the period. Removal not before the first release 6
        months after the release that deprecates it.
        """
        ...

    def set_vpn_exclusions(
        self, rules: Sequence[FlowMatch | VpnExclusion], *, vrf: str | None = None
    ) -> None:
        """Replace the ordered list of overlay exclusions with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        The write replaces and removes the exclusions its read (``get_vpn_exclusions``) reports, a
        reported entry the list leaves out whole. A rule of another function of the same device list
        is left as held. Read-modify-write is the caller's responsibility
        (``docs/archetypes/README.md``, "Read and write reach"). Products that cannot express a
        constrained field (e.g. source-side matches) raise rather than approximate.

        *The exit.* ``VpnExclusion.exit`` is required: an uplink name
        (``testprotocols.wan_uplinks``), the uplink the excluded traffic leaves by; an
        ``UplinkClass``, the class of uplinks it leaves by; or ``ExclusionExit.DEVICE_CHOICE``,
        breakout by the device's own selection among the uplinks the family breaks out to the
        internet by, which is the caller's explicit choice, never a default. That set of
        uplinks is fixed by the family, not by the driver, and the driver's docstring states
        it with its source. Each family holds one or more of the three forms, and the
        driver's docstring states which, with its source. A family refuses per value each form
        it does not hold (``NotSupportedError``, the message asking for the form the family
        holds): a named uplink where the family holds a class there, since its read would
        report the class and a write never sets what its read would not report back
        (``docs/archetypes/README.md``, "Reads back"); an ``UplinkClass`` where it holds none;
        ``DEVICE_CHOICE`` where it cannot leave the exit to its own selection. An empty class,
        a label outside the family's label form and a class holding a wildcard are refused per
        value (``UplinkClass``); a label no uplink of the unit carries is accepted where the
        family's label form admits it: the label is a value of a list entry, not a selector of
        a held object, so it is not a ``KeyError``. Where a family holds different forms at
        different scopes (a class where the exit is set for many units, an uplink where it is
        set for one), the form a write takes is the one the family holds at the scope
        "Shared-object scope" (``docs/archetypes/README.md``) gives the unit, and the read
        reports the form the device holds.

        *The key.* An exclusion is identified by ``(match, unreported_matches)``, the words compared
        as a set, and its exit is not part of the key. The word by which two overlapping exclusions
        name each other (``get_vpn_exclusions``) is not part of the key either. The position is not
        part of the key. A request that holds the same exclusions in another order is sent. Two
        matches are the same where they agree on ``protocol``, on ``src_cidr`` and ``dst_cidr``
        (each by value, whatever its spelling, as "Reads back" states; ``"any"`` and ``None`` being
        one value, "any address", during the fields' announced narrowing) and on the ports as
        ``testoperations.pairs.flow_match_src_ports`` and ``flow_match_dst_ports`` read them (the
        typed form when filled, else the text parsed, so ``"any"`` and ``()`` are one value)
        (``docs/archetypes/README.md``, "Matched by key"). Where the device holds two exclusions of
        one key, the read reports both. A write whose list leaves that key out is sent and removes
        both, the empty list included. A write whose list keeps it is refused per value
        (``NotSupportedError``), naming the entries, and nothing is sent, since the driver cannot
        tell which of the two to keep; writing the list without that key first is the way out. What
        a cut-off write of the same function left, two entries of one key or one object the record
        cannot state, is completed instead (``docs/archetypes/README.md``, "Matched by key"). A
        request holding two entries of one key is a caller error (``ValueError``), naming the match,
        whatever their exits, and nothing is sent. Where an exclusion is held whose exit cannot be
        stated (``get_vpn_exclusions``), a non-empty list raises the same no-acknowledgement error,
        naming it, and nothing is sent; the empty list is sent and removes it
        (``docs/archetypes/README.md``, "Which error").

        A family that binds its exclusions to interfaces binds each new one to every LAN interface
        of the overlay: those whose network the overlay advertises (``get_vpn_config``). An
        exclusion written with the empty tuple therefore reads back with the empty tuple.

        A family that does not evaluate its exclusions in list order refuses per value a request in
        which two exclusions with different exits overlap in their match, naming both, unless both
        are held and given back as read. Where no such pair exists, the order decides no packet.

        *A released call during the period.* A ``FlowMatch`` entry states no exit and no conditions.
        It is the exclusion with that match and the empty tuple. By "Reads back" and "Read and write
        reach" (``docs/archetypes/README.md``), an entry whose key the device already holds keeps
        that exclusion's exit, so ``set_vpn_exclusions(get_vpn_exclusions())`` sends no write on
        every family where that read answers. An entry whose key the device does not hold is created
        as follows: a family that holds an exit per exclusion creates it with the device's own
        selection where it can leave the exit to it, the created exclusion then reading back as
        ``DEVICE_CHOICE`` in the current form, and refuses it per value otherwise
        (``NotSupportedError``, naming the match and asking for a ``VpnExclusion``); a family whose
        exclusions leave by the device's choice creates it as released; a family whose exclusions
        must name an exit refuses it (``NotSupportedError``, naming the match and asking for a
        ``VpnExclusion`` with a named uplink), nothing sent: on that family a released call that
        adds an exclusion fails, during the period and after it.

        *One device list.* On a family whose exclusion is a rule of the policy list
        ``SdwanPolicyManager.set_uplink_selection`` writes, the two members write one device list
        (proposal question 12, "One device list"). The driver's member docstrings state the mark the
        driver writes that tells an exclusion from a steering rule (a tag or a name mark), under
        "Read and write reach" (ownership by a mark the driver writes): a rule without the mark is a
        steering rule, which this member neither reports nor writes. A write whose entries' position
        relative to the steering rules is not determined by the request is refused per value, naming
        the rule ("Matched by key"). Where what the two lists mean fixes the order, the position
        counts as determined (``docs/archetypes/README.md``, "Matched by key"). Where the family's
        rules cannot carry the mark, the member refuses (``NotSupportedError``, naming the rule).

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found list of overlay exclusions where the family commits atomically,
        otherwise the steps applied before the rejection.

        Deprecated: ``FlowMatch`` entries in *rules*; pass ``VpnExclusion`` entries. At removal
        *rules* narrows to ``Sequence[VpnExclusion]``. Removal not before the first release 6
        months after the release that deprecates it.
        """
        ...

    def get_policy_routes(self) -> list[PolicyRoute]:
        """Return every entry by which the device forwards a flow otherwise than its routing table
        or its tunnels would, whoever wrote it.

        ``PolicyRoute.is_exclusion`` marks the ones ``get_vpn_exclusions`` returns. A steering rule
        that ``SdwanPolicyManager.get_uplink_selection`` returns is not repeated here. The entries
        of every routing instance are returned; an instance the entry itself names is a condition
        and stands in ``PolicyRoute.unreported_matches``, and an entry bound to an interface acts in
        that interface's instance. The entries of one device list are in evaluation order; where the
        family keeps them in several places,
        the driver's docstring names the places and which decides first. An entry held off is
        returned. A list that also filters traffic is returned whole where one of its entries
        diverts a flow. A policy bound to nothing is not returned; the driver's docstring says so.

        The member has no write, and it is optional. A family refuses it (``NotSupportedError``)
        where it can hold no such entry beside those ``get_vpn_exclusions`` and
        ``SdwanPolicyManager.get_uplink_selection`` return, or where the driver cannot read them
        yet; the message says
        which, and ``GAPS.md`` names the latter.
        """
        ...

    def get_vpn_session_metrics(self, timespan_s: int) -> list[VpnSessionMetrics]:
        """Return observed overlay path quality over the last *timespan_s* seconds, at the
        family's grain.

        An optional member: it is declared on every implementer, and a family without a figure
        the rules below admit refuses it (``NotSupportedError``, citing the source of the
        absence); a family that publishes an overlay figure at any of the grains
        ``VpnSessionMetrics`` states implements the member; one that publishes none refuses it.

        One record per key the family's grain resolves, on the key of the peer record but
        *tunnel_address*, which no metrics record resolves: ``(kind, name, uplink, remote_device,
        remote_transport)``, each part the figures are not attributed to ``None``, "not resolved"
        (``VpnSessionMetrics``); ``uplink`` is the uplink name (``testprotocols.wan_uplinks``). All
        records of one read resolve the same parts, and the key is unique in the list; nothing is
        aggregated across sessions, peers or uplinks by the driver. A family that publishes figures
        at more than one grain reports the one whose resolved parts include those of every other;
        where none does, it refuses the member (``NotSupportedError``, naming the grains), and a
        driver never picks between grains (``docs/archetypes/README.md``, "Nothing picked"). The two
        reads join as the module docstring states (*The join*). A key with no measurement in the
        window is absent: presence is evidence the session, uplink or pair carried measured traffic.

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
        key-exchange association with the peer, and with it everything negotiated under it, so the
        tunnel is re-established from the key exchange. The member tears the association down over
        every session with the peer. A name that several hubs carry resets the sessions of each of
        them. Raises KeyError if *peer* is not a known peer. A family that can only reset every peer
        at once refuses the member. A family that can only clear the data associations of a peer
        refuses the member (``NotSupportedError``, nothing sent).

        The reset is confirmed by the peer's ``uptime_seconds`` restarting (``VpnPeerStatus``)
        where the family prints it, otherwise by a capture of the new key exchange. It is
        confirmed on each record of the peer: the uptime fields are per record.
        """
        ...
