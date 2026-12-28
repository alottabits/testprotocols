# Proposal: unambiguous members, addendum

| Field | Value |
| --- | --- |
| Date | 2026-12-07 |
| Use case | `pre-release-sweep` — give an explicit member, field, tag or sentence to each reading the reference drivers had to make while implementing the unambiguous-members proposal, before 0.14.0 |
| Round | 2 |
| Status | `accepted` |

## Summary

`docs/proposals/2026-12-05-unambiguous-members.md` (merged; its items are cited below as UM-P1
to UM-P11) is being implemented in the reference drivers of every reviewed family before
0.14.0. Where a driver met a case its contract did not fix, it had two choices: refuse, or read
the case one way and state the reading in a `lossy:` line. Both are visible only to the driver's
reader. A refusal makes a whole member unusable on a typical unit (a VPN peer no hub write can
name; two health checks that disagree on one uplink); a reading is a driver's case-by-case
interpretation, and a test written on one family is silently wrong on another that reads the
case differently. Each such case becomes an explicit part of the contract here: a member, a
field, a tag, or a sentence a test can rely on, P1 to P14. P14 renames the released operation
names that carry a vendor's product word.

The items apply the rules of the merged proposal and question 12 of `docs/proposals/README.md`,
as the maintainer restated them on 2026-12-07:

> one meaning per member; a value carries its meaning (a tag or an enum member, never a value
> with two readings); ask for what the caller can choose, tag what the device fixes; identity is
> the device's own complete key; a paired read and write reach the same parameters; nothing is
> derived on a guess; an explicit member is better than a driver's case-by-case interpretation.

Question 12 states seven checks: *One meaning*, *Values carry their meaning*, *Ask or tag*,
*Identity*, *Omission*, *Partial reads* and *One device list*. The driver-facing rules of
`docs/archetypes/README.md` include five that bind the members added or changed from 0.14.0
on: "Reads back", "Matched by key", "Ambiguous object", "Nothing picked" and "Named statistic".
The items cite those checks and rules by name. Where a rule already states the contract
sentence an item needs, the item cites the rule and states only what is particular to its
member. Where an item brings a released member under one of the five rules, that is the item's
rung-5 change. *One device list*, with the position of entries across members, and the
caller's view of the entries a list read leaves out (*Partial reads*) belong to the concerns
that follow in a proposal of their own (Out of scope). Until then the items here refuse where
they cannot be right. Each item names, before its Mechanism, the checks and driver-facing
rules it answers and how it stands against questions 10 and 11.

Item ids P1 to P14 are this document's own (the `hygiene` check reads `### P<n>` blocks); the
merged proposal's items keep the prefix `UM-`.

| Item | Member | Released in 0.13.0 | Question 12 check | Mechanism |
| --- | --- | --- | --- | --- |
| P1 | `VpnPeerStatus.kind`: every tunnel reported, the hub namespace binding site peers; `verify_home` over site peers | `VpnPeerStatus`, `get_vpn_peers`, `verify_home` | Identity | defaulted field |
| P2 | `VpnSessionMetrics`: one stated key with "not resolved" parts, one grain per family, the join rule, the admission rule; the session read an optional member | `get_vpn_path_metrics` (deprecated by UM-P11) | Identity; Values carry their meaning | extend |
| P3 | `set_vpn_config`: the subnet list states the advertisement of local subnets, one form; the homing operations withdraw before they delete; `VpnSubnet.advertise`'s default deprecated | `set_vpn_config`, `SiteToSiteVpnConfig`, `VpnSubnet`, `set_subnet_advertised`, `home_client`, `realize` | One meaning; Omission; One device list | extend |
| P4 | `VpnExclusion`: an exclusion with its required exit, an uplink, a class of uplinks or the device's choice; the exclusion pair retyped | `set_vpn_exclusions`, `get_vpn_exclusions` | Ask or tag; One meaning; Values carry their meaning; Identity; One device list | deprecate |
| P5 | `UplinkState.UNKNOWN` third reason; the uplink reads under "Ambiguous object"; the undesignated default uplink | `UplinkState`, `get_default_uplink`, `set_default_uplink` | Values carry their meaning; Partial reads | extend |
| P6 | `Router.get_active_wan_interface` deprecated; `testoperations.sdwan.carrying_uplinks`; a bounded wait in `measure_failover_convergence` | `get_active_wan_interface`, `measure_failover_convergence` | One meaning | deprecate |
| P7 | the key of every name-selected member and name-carrying list record; duplicates under "Matched by key"; redundancy and aggregation groups re-keyed; a SIP registration removed by a member of its own | the members listed in the item | Identity; One meaning | deprecate |
| P8 | `SdwanPolicyManager.remove_policy` deprecated; `WanLinkAdmin` takes the uplink | `remove_policy`, `bring_wan_down`, `bring_wan_up` | Identity | deprecate |
| P9 | a member for every recorded origin and medium: `OMP`, `NHRP`, `ODR`, `LISP`, `POWERLINE`, `MOCA`, `HPNA`, `G_HN`, and `OTHER` for a medium outside the gateway's own list; `LanHost.attachment` per host | `RouteOrigin` | Values carry their meaning | extend |
| P10 | `ContentFiltering`: an action per URL pattern; the match asked per pattern or tagged per family | the URL members of `ContentFiltering` | One meaning; Values carry their meaning; Ask or tag; Identity; Partial reads; One device list | extend |
| P11 | `RuleAction.REJECT`, `MalwareMode.DETECTION` (the narrowed values on a period), `ShapingRule.priority_level`, `TrafficLogging`; a write sets only what its read reports back | `RuleAction`, `MalwareMode`, `ShapingRule`, `L3Rule`, `ReservedRange`, `DhcpReservation`, `build_deny_rule`, `find_matching_deny` | Values carry their meaning; Ask or tag | extend |
| P12 | the declared capacity's enforcement tag | none (new in 0.14.0) | Ask or tag | extend |
| P13 | the basis of `BgpPeerStatus.admin_stopped` | `BgpPeerStatus` (`admin_stopped` new in 0.14.0) | Ask or tag | defaulted field |
| P14 | `testoperations.segmentation`: the spoke's model field and the role selector's model keyword renamed to neutral names; the module's wording | `SpokeCandidate`, `select_roles` | none (question 0, neutrality) | deprecate |

Release status is read from the tag `v0.13.0`. The members and records the merged proposal adds
(`VpnSessionMetrics`, `get_vpn_session_metrics`, `UplinkCapacity`, `get_uplink_declared_capacities`,
`BgpPeerStatus.admin_stopped`, `VpnPeerStatus.remote_device` and `remote_transport`), and the
records new in 0.14.0 that the items touch (`HostAttachment`, `LanHost`, `L2Bridge`, `BridgeMember`,
`DnsForwarder`, `DnsHostOverride`, `AccessLists`, `SiteToSiteVpnWhiteBox.reset_tunnel`,
`GatewayRedundancy.get_group_status`), change here without a deprecation; their unreleased changelog
rows are amended in place. Vendor and tool names appear only in Neutrality evidence. A count "from
the reference corpus" is a count of the reference drivers' families per archetype set: 5 SD-WAN
appliance families, 8 managed-router families, 5 CPE gateway families and 9 switch groups.

## Items

### P1 — model `VpnPeerStatus`: the peer kind

**Item**: `P1`, model (`VpnPeerStatus`, released; `VpnPeerKind`, new), capability protocol
(`SiteToSiteVpn.get_vpn_peers`, released; `SiteToSiteVpnWhiteBox.reset_tunnel`, new in 0.14.0)
and operation (`testoperations.homing.verify_home` and `HomeDetails`, released).

**Need**: UM-P6 binds `VpnPeerStatus.name` to the name `VpnHub.name` takes for the same site,
and a driver that cannot map a peer's identifier to that name refuses `get_vpn_peers`. On the
families whose device also holds tunnels to endpoints that are not sites of the overlay (a
gateway the overlay itself provides, or a VPN endpoint configured on the device outside the
overlay), one such tunnel makes the whole read refuse. In the reference corpus that is the case
on 2 of the 5 appliance families, on a typical unit. Leaving those tunnels out instead would let
"every tunnel is up" pass with a gateway tunnel down. Separately, a family that runs an IPv4 and
an IPv6 session to one peer over one uplink holds two sessions whose four key parts
(`name`, `uplink`, `remote_device`, `remote_transport`) can be equal.

*How a test is misled today.* "Every peer reads `REACHABLE`" cannot be asserted at all on a unit
that holds a gateway tunnel (loud). A driver that left gateway tunnels out to keep the read
usable would let the same assertion pass with the gateway path down (silent).

**Proposed design**:
```python
class VpnPeerKind(StrEnum):
    SITE = "site"        # a site of the overlay: name is the name VpnHub.name takes for it
    GATEWAY = "gateway"  # an endpoint that is not a site of the overlay: name is the device's own
    UNKNOWN = "unknown"  # the driver cannot tell whether the far end is a site

@dataclass
class VpnPeerStatus:                   # released and 0.14.0 fields unchanged; one defaulted field
    name: str
    state: VpnPeerState
    uplink: str = ""
    uptime_seconds: int | None = None
    uptime_start: UptimeStart | None = None
    remote_device: str | None = None
    remote_transport: str | None = None
    kind: VpnPeerKind = VpnPeerKind.SITE   # new: what the far end is
```
`get_vpn_peers` reports every tunnel the device holds, one record per session, whatever the far
end is. `kind` says what the far end is, and which namespace `name` is in:

- `SITE`: a site of the overlay. UM-P6's sentence binds it: `name` is the name `VpnHub.name`
  takes for the same site, one namespace per family.
- `GATEWAY`: an endpoint that is not a site of the overlay, as the family documents it (a
  gateway the overlay provides, a VPN endpoint configured on the device outside the overlay).
  `name` is the device's own name for it; no hub write takes it.
- `UNKNOWN`: the driver cannot tell whether the far end is a site: the device prints an
  identifier the driver cannot place, or a kind word the driver does not recognise
  (`docs/archetypes/README.md`, "Unrecognised word"). `name` is the device's own identifier.

The record's key becomes `(kind, name, uplink, remote_device, remote_transport)`: a gateway and a
site may carry the same name on a family. UM-P6's refusal narrows: a driver refuses
`get_vpn_peers` only where it cannot name a peer at all (the device prints no identifier for it),
or where it cannot state the key (below). `VpnPeerKind` is a result enum only (rule 2 of "The
cannot-tell member"). The default `SITE` is true of every driver that meets UM-P6: under UM-P6 a
driver that met a peer it could not map refused the read, so the records it returns are site
peers. A `v0.13.0` driver that listed gateway tunnels among its peers reads them `SITE` until it
is updated. The default is not `UNKNOWN`, the value a driver not yet updated would leave under the
`state_basis` precedent of UM-P2: that precedent defaults a result tag, while `kind` is a key part
that `verify_home` judges by, and an `UNKNOWN` default would turn `verify_home` `False` on every
driver not yet updated, the drivers that meet UM-P6 included.

*Address family.* Two sessions with one peer over one uplink that differ only in address family
are two records only where the device's own identifier of the tunnel includes the address
family; the remote transport the device names then differs between them, and `remote_transport`
carries the device's word as printed. Where it does not, the two sessions share every key part
the device prints, the key cannot be stated, and the driver refuses `get_vpn_peers`
(`NotSupportedError`, naming the peer) on a unit that holds both sessions, until a recorded reply
shows how the family tells the two apart (Device checks, 1). A family that prints the address
family in a field of its own beside the tunnel (a path type), not in the remote transport's word,
is refused the same way on such a dual-stack unit: the record has no field for it; a `GAPS.md` entry, landing with the `feat:` PR, records that `get_vpn_peers` refuses such
units.

`reset_tunnel(peer)` takes a `SITE` peer's name, as UM-P6 states. A name that only `GATEWAY` or
`UNKNOWN` records carry is refused (`NotSupportedError`, naming the peer), nothing sent: resetting
a gateway tunnel is not this member's (Out of scope).

*The homing verdict.* `testoperations.homing.verify_home` states its verdict over the overlay's
site peers, the peers its released docstring names ("every VPN peer is REACHABLE", the peers of
the site-to-site overlay). `peers_reachable` is `True` when at least one record reads
`kind is VpnPeerKind.SITE` and every record whose kind is `SITE` or `UNKNOWN` reads
`VpnPeerState.REACHABLE`. A `GATEWAY` record takes no part in the verdict. An `UNKNOWN`-kind
record is counted neither as a site nor as a gateway: it never makes the verdict `True`, and one
that does not read `REACHABLE` makes it `False`, which says "not every peer that may be a site
reads reachable", never "a site is unreachable". The docstring's opening loses its vendor word
(P14). The operation's docstring states the verdict in
those words: `peers_reachable` is "at least one site record, and every record that may be a site
reads reachable". `HomeDetails.peers` keeps every record as read, the kind included. The
deprecated `HomeDetails.peer_states`, keyed by name, holds the `SITE` records only: a gateway or
an unknown record that shares a site's name never merges into the site's entry, and a caller
that needs their states reads `HomeDetails.peers`.

*Checks.* Question 12, *Identity*: the key is the device's complete key, the kind among its
parts; `peer_states`, keyed by name alone, holds one kind. *Values carry their meaning*: `name`
has one namespace per kind, and `UNKNOWN` is the cannot-tell value of a result enum. The
operation checks on `verify_home`: *Cannot-tell values*, an `UNKNOWN`-kind record never counts
as a site and never as a gateway, as above; *The caller's choice*, the members it composes take
none and it makes none; *No mixed figures*, one field of one member over the records that may be
sites. Driver-facing rule "Ambiguous object": a tunnel whose far end the driver cannot place is
reported with `UNKNOWN`, not left out. Question 10: one enum of three members and one defaulted
field. Question 11: no member overlaps; `reset_tunnel` keeps one target, site peers.

**Mechanism**: defaulted field
A defaulted field on a released read-only record (rung 3) beside an enum new with it. The key
and refusal sentences it amends are UM-P6's, new in 0.14.0. The released operation's verdict is
restated over site peers, a docstring change of the operation recorded under *Changed*. No lower
rung fits: no field of the record can say that a name is outside the hub namespace, and a driver
that reports the tunnel without saying so gives `name` two meanings.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance` (the enum
and the field), `testprotocols.site_to_site_vpn` (the `get_vpn_peers` and `reset_tunnel`
sentences, and the module docstring, whose out-of-scope list loses "third-party / non-overlay
tunnels": they are reported with kind `GATEWAY`), `testoperations.homing` (`verify_home` and `HomeDetails`); the unreleased changelog
rows of UM-P6 are amended in place; the site-to-site VPN design's dated delta of UM-P6 names the
kind.

**Affected**: `SiteToSiteVpn` on `SdwanApplianceDevice` (released) and `ManagedRouterDevice`
(unreleased); `testoperations.homing.verify_home` and `HomeDetails` (the verdict over site
peers; `peer_states` of `SITE` records). From the reference corpus: the 2 appliance families
that refuse the read on a gateway or third-party peer report the tunnel with its kind; every
managed-router family builds tunnels per peer address and reports `SITE` only; 1 appliance
family holds sessions per address family, a device check (Device checks, 1). Not breaking for
drivers: a driver not updated keeps its behaviour, which the default describes where the driver
meets UM-P6.

**Neutrality evidence**: gateways of the overlay: VeloCloud edges hold tunnels to the overlay's
cloud gateways beside the tunnels to other edges, named by the orchestrator. Third-party VPN
peers: Meraki MX lists the non-Meraki VPN peers in the organisation's VPN status beside the
overlay's peers: the status read `GET /organizations/{organizationId}/appliance/vpn/statuses`
gives each network `merakiVpnPeers` and `thirdPartyVpnPeers` ("Third Party VPN Peers"), the
latter with `name`, `publicIp` and `reachability`, and no address-family field (Meraki Dashboard API OpenAPI document, Cisco Meraki, <https://raw.githubusercontent.com/meraki/openapi/master/openapi/spec3.json>, version 1.77.0, read 2026-12-07).
FortiGate holds IPsec phase-1 interfaces outside its SD-WAN members (whether such a tunnel is a
`GATEWAY` peer or left to the routing reads is a device check; no published source settles
it). Prisma SD-WAN and Catalyst SD-WAN: no peer
outside the overlay's sites is recorded. The managed-router families (IOS-XE and the others of
UM-P6): one namespace, the peer's tunnel address. Address family in the tunnel identifier:
VeloCloud path records carry an IPv4 or IPv6 path type (Vendor facts to confirm); the other
families: not recorded.

**Migration**: old shape — a peer outside the hub namespace made `get_vpn_peers` refuse; new
shape — every tunnel is reported with `kind`, and the key has five parts. *Added*: `VpnPeerKind`,
`VpnPeerStatus.kind`. *Changed*: `verify_home`'s verdict is stated over site peers: on a family
whose driver reported tunnels to endpoints outside the overlay among its peers, those tunnels no
longer decide `peers_reachable`, and a record whose kind the driver cannot tell counts against
it; `HomeDetails.peer_states` holds `SITE` records only. *Consumer action*: a test that asserts
over every record and means the sites selects `kind is VpnPeerKind.SITE`; a test that keyed
records by the four parts of UM-P6 adds `kind`; a caller of `verify_home` that meant every
tunnel, gateways included, reads `details.peers`.

**Verification**: read-only, apart from `reset_tunnel`, a lever confirmed as UM-P6 states.

### P2 — model `VpnSessionMetrics`: one stated key, the join rule and the admission rule

**Item**: `P2`, model (`VpnSessionMetrics`, new in 0.14.0) and capability protocol
(`SiteToSiteVpn.get_vpn_session_metrics`, new in 0.14.0).

**Need**: UM-P11 gives every metrics record the peer record's key and refuses the session read
where the device publishes no per-session figure. The reference drivers found three grains the
record cannot state: a figure per local uplink, which covers every peer the uplink carries and
has no peer; a figure per tunnel on a family whose metrics name no local uplink; and a figure
per pair of WAN interface and remote site. `name: str` cannot say "no peer", and `uplink=None`
already means "the family does not report it". Separately, UM-P11's rule admits a figure only
where its window is known, so a family whose documentation names the statistic and the side that
measures it, but states no window, refuses the whole read. From the reference corpus the session
read is implementable on 1 of the 5 appliance families and 2 of the 8 managed-router families,
against the 4 of 5 and 5 of 8 on which the merged proposal was accepted (below).

*How a test is misled today.* A test that joins a peer record to its metrics by name and uplink
finds nothing where one record names the uplink and the other does not, and concludes that the
session carried no measured traffic.

**Proposed design**:
```python
@dataclass(frozen=True)
class VpnSessionMetrics:                  # new in 0.14.0; amended
    kind: VpnPeerKind | None              # new; None = not resolved to a peer
    name: str | None                      # retyped: None = not resolved to a peer
    uplink: str | None                    # None = not resolved to one local uplink
    remote_device: str | None             # None = not resolved to one remote device
    remote_transport: str | None          # None = not resolved to one remote transport
    latency_ms: float | None
    jitter_ms: float | None
    loss_percent: float | None
    mos: float | None
    figures_span: VpnMetricsSpan
```
*The key.* Every metrics record has the identifying parts of the peer record (P1), and each part
the figures are not attributed to is `None` with one meaning, **not resolved**: the device does
not attribute the figures to one value of that part. A figure per local uplink has `kind` and
`name` `None` (it covers every peer the uplink carries); a figure per tunnel on a family whose
metrics name no local uplink has `uplink` `None`; a figure per pair of local uplink and remote
site has the remote parts `None`. `kind` is `None` exactly when `name` is. All records of one
read resolve the same parts (one grain per family), and the key is unique in the list. This
replaces UM-P11's `uplink` sentence ("`None` = the family does not report it") and its refusal
of a family that publishes no per-session figure: a family that publishes an overlay figure at
any of these grains implements the member; one that publishes none refuses it.

*Several grains.* A family that publishes figures at more than one grain reports one, fixed for
the family and recorded in the archetype's matrix: the grain whose resolved parts include the
resolved parts of every other grain the family publishes. Where no grain it publishes includes
the others (one resolves the remote site and not the uplink, another the uplink and not the
remote site), the family refuses the member (`NotSupportedError`, naming the grains) until a
later proposal names which one is reported; a driver never picks between grains ("Nothing
picked").

*The join*, stated once, in the `site_to_site_vpn` module docstring and cited by both reads: a
metrics record and a peer record join where every part the metrics record resolves equals the
peer record's part. A part the metrics record does not resolve matches any value; a part the
peer record does not report (`uplink` `""` during the period, `None` after it) joins only a
metrics record that does not resolve it. Since one read has one grain, a peer record joins at
most one metrics record; a metrics record that resolves fewer parts joins every peer record its
parts match.

*The admission rule.* The driver-facing rule "Named statistic" (`docs/archetypes/README.md`) admits
a figure whose recorded source names its statistic. The record adds one condition of its own: the
source also names the side that measures it (which end, over which tunnel or uplink). A figure that
fails either is `None` ("Nothing derived"). `figures_span` is the span tag that rule names, and it
states what the source says the figures cover: `DEVICE_WINDOW` where it names a window the device
fixes, `UNSTATED` where it names none, `REQUESTED_WINDOW` and `CURRENT` as UM-P11 defines them. The
record has one tag: where the documentation states a window for some of the record's figures and not
for others, the record reads `UNSTATED` (Open points, 2). Where it states a window the device
fixes for every figure, of different lengths per figure, the record reads `DEVICE_WINDOW`, and
the driver's docstring states each figure's window. A window the documentation states for
something else (a threshold check evaluated over the last probes) is not a window of the
published figure. A family whose documentation names no statistic or no measuring side for any
figure refuses the member, and lists it with the driver as a check. The per-uplink family's
figures keep UM-P11's recorded `CURRENT`, on the deprecated per-uplink read, until a source
states what its published figures cover (Vendor facts to confirm, P2); until its statistic and
measuring side are recorded, it refuses the session read (Device checks, 2).

*Corpus impact and placement.* The merged proposal placed the member as core because
it was reachable on 4 of 5 appliance families and 5 of 8 managed-router families, the three
trigger families of the managed router among them. That count was made before the device checks
of the merged proposal; the checks found fewer families whose documentation names the figure, so
the basis is answered here with the recorded counts, per archetype set (reference corpus; a
family counts where its recorded documentation shows a figure the rules above admit):

| Archetype set | Core threshold | Under UM-P11 | Under this item | Further, once a recorded check settles it | No overlay figure |
| --- | --- | --- | --- | --- | --- |
| SD-WAN appliance (5) | a majority, 3 of 5 (its design names no trigger family) | 1 | 2 (per tunnel; per pair) | 3: a statistic to be named (2), a measuring side to be shown (1) | 0 |
| Managed router (8) | the 3 trigger families and 5 of 8 | 2, neither a trigger family | 2 | 4: the 3 trigger families (what a printed result covers, unread), a statistic to be named (1) | 2 |

Confirmed, the member is below the core threshold of both sets. It is placed as an **optional
member**: it stays declared on `SiteToSiteVpn`, where UM-P11 put it beside the read it replaces
(a capability of its own for one read would be a rung-6 split of a concern the protocol owns);
the SD-WAN appliance and managed-router designs record it as optional with these counts, so that
no core claim of either archetype rests on it; a family without a figure the rules admit refuses
it (`NotSupportedError`, citing the source of the absence); and the condition on the `feat:` PR
is that every reference driver implements it or refuses it with its cited source. It becomes
core by a dated note in an archetype's design when recorded checks bring that set over its
threshold (on the managed router, the three trigger families' checks first). The deprecated
per-uplink read's removal does not wait on it: a family whose per-uplink figure the rules above
admit reports it on the session read at that grain, and one whose figure they do not admit has
no overlay figure in the contract after the removal.

*Checks.* Question 12, *Identity*: one stated key, each part resolved or `None`. *Values carry their
meaning*: `None` on a key part means "not resolved" only, and `figures_span` tags what the source
states. *One meaning*, nothing left for a driver to interpret: the grain of a family that publishes
several is fixed by the rule, or the member is refused. Driver-facing rules: "Named statistic" (the
admission; the measuring side is this record's own condition), "Nothing picked" (no pick between
grains) and "Nothing derived" (no figure filled from others). Question 7: the corpus impact above,
and the placement it argues. Question 10: one added field and a retype on an unreleased record, no
grain field. Question 11: the session read is the one writer-free read of overlay figures; the
per-uplink figure of the deprecated path read moves into it.

**Mechanism**: extend
Changes to a member and a record new in 0.14.0 (the retype of `name`, the added key field, the
narrowed and widened sentences). Nothing released changes, so no deprecation; the rung is named
for the change, as UM-P10 does. A separate record per grain would give the read several record
types; a grain field beside the key would repeat what the `None` parts already state.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`,
`testprotocols.site_to_site_vpn` (the member's docstring, the grain sentence and the join
sentence in the module docstring); the unreleased changelog rows of UM-P11 are amended in place;
the SD-WAN appliance and managed-router designs record the member as optional, with the counts.

**Affected**: `SiteToSiteVpn` on `SdwanApplianceDevice` and `ManagedRouterDevice`. Every driver
that builds the record fills `kind`; the drivers that refuse the read for want of a grain or a
window implement it under the rules above, or refuse it with the source. From the reference
corpus: the read moves from 1 to 2 of 5 appliance families (the per-pair family joins the
per-tunnel one) and stays on 2 of 8 router families; the further families of the table follow
their checks. During the period of `get_vpn_path_metrics`, a family whose per-uplink figure the
rules admit reports it on both reads; a caller migrates to the session read and selects
`name is None`. At the per-uplink read's removal, 3 of 5 appliance families have no overlay figure
in the contract until their checks admit one.

**Neutrality evidence**: a figure per local uplink: FortiGate and FortiOS (the SD-WAN
health-check member's latency, jitter and loss, UM-P11; the statistic and the measured side to
be confirmed, Vendor facts to confirm). A figure per pair of WAN interface and remote site: Prisma SD-WAN (the
link-quality series per WAN interface filtered by remote site, one-minute datapoints). A figure
per tunnel: Catalyst SD-WAN (`DEVICE_WINDOW`, UM-P11). A per-peer figure whose measuring side is
not stated: Meraki MX (the organisation VPN statistics per sender and receiver uplink; which end
measures is UM-P11's device check 7). A per-path figure whose statistic is not named: VeloCloud.
Per session on the managed router: Junos OS and Comware 7 (a probe per peer); IOS-XE, VRP and
OneOS6 run a probe per peer whose printed result's coverage is not yet read
(`REQUESTED_WINDOW`, UM-P11, once read); RouterOS and SR OS publish no overlay figure. Windows:
FortiGate and FortiOS state windows for the health check's threshold checks, "Latency threshold:
Calculated based on last 30 probes", "Jitter threshold: Calculated based on last 30 probes" and
"Packet Loss threshold: Calculated based on last 100 probes", and show a configurable
`probe-count` ("Link health monitor", FortiOS 8.0.0 Administration Guide, Fortinet,
<https://docs.fortinet.com/document/fortigate/8.0.0/administration-guide/580649/link-health-monitor>,
read 2026-12-07); the page does not state what the published latency, jitter and loss figures
cover, so UM-P11's `CURRENT` stands for them; Prisma SD-WAN the datapoint's minute.

**Migration**: none for consumers: unreleased. *Breaking for driver authors* within the release:
the record gains `kind` and `name` widens to `str | None`; a driver states every field (C5).
*Consumer action*: a test that reads overlay figures from the deprecated per-uplink read moves to
the session read before the removal; on a family that has no admitted figure then, it has none
to read.

**Verification**: read-only.

### P3 — capability protocol `SiteToSiteVpn.set_vpn_config`: the subnet list states the advertisement of local subnets

**Item**: `P3`, capability protocol (`SiteToSiteVpn.set_vpn_config`, released), model
(`SiteToSiteVpnConfig.subnets`, released) and operation (`testoperations.homing`:
`set_subnet_advertised`, `home_client` and `realize`, released, the module docstring and the
private helper behind `home_client` and `realize`).

**Need**: UM-P7 brought `set_vpn_config` under "Read and write reach": an object absent from the
record is removed only if the read reports it. For the subnet list that sentence has two
readings, because the reviewed families hold advertisement in two forms. On some, the overlay
subnets are the unit's local networks, each with a flag for whether it is advertised: the write
cannot remove a subnet, which exists through the member that owns the LAN, and a driver either
ignores the omission, so the subnet stays advertised, or withdraws it; both are found in the
reference corpus. On others, the device holds a list of prefixes of its own that the overlay
advertises, which can hold prefixes no local network has; their drivers report the list's
entries, and one of them does not report an entry written with `advertise=False`. The homing
operations delete a subnet's VLAN before they withdraw its advertisement, so on the second form
the withdrawal finds no subnet to withdraw and the admitting entry stays.

*How a test is misled today.* A test writes the configuration back without one subnet and
expects the subnet withdrawn from the overlay. It is withdrawn on one family and stays advertised
on another, with no refusal. A test that lists a subnet with `advertise=False` finds it absent on
one family and listed on another. A client re-homed back to an appliance whose VLAN was deleted
earlier is advertised there again before the operation asks for it.

**Proposed design**: sentences on `set_vpn_config` and on `SiteToSiteVpnConfig.subnets`, no
signature change. One form is modelled, the advertisement of local subnets:

> `subnets` lists the local subnets the family can advertise into the overlay, each with
> whether it is advertised. The read reports every such subnet, advertised or not. The write
> sets the flag of each; it neither creates nor removes a subnet: a subnet is local through the
> member that owns the local network (`ApplianceVlans`, `RoutedInterfaces`, `StaticRoutes`).
> The local subnets are the prefixes those members' reads report on the unit that the family can
> advertise into the overlay (the driver's docstring states which, with its source); on a router
> that is every such prefix `RoutedInterfaces` and `StaticRoutes` report, never a subset the
> driver picks, so the set is the same on every driver of the family.
> An omitted subnet is refused per value (proposal question 12, "Omission"), and so is a
> requested subnet the read does not report (`NotSupportedError`, naming the subnet), before
> any write. To stop advertising a subnet, list it with `advertise=False`.
>
> On a family whose overlay advertises from a prefix list of the device's own, a subnet's flag
> is that list's evaluation of the subnet's exact prefix: `True` where the list admits it,
> `False` otherwise. The write sets `True` by adding an admitting entry for the exact prefix
> and `False` by removing the admitting entry for it; it removes, moves or rewrites no other
> entry. Where the flag would not read back, the write is refused per value, naming the entry
> that prevents it: `True` where a refusing entry for the exact prefix is held, or where an
> entry for another prefix decides the subnet's prefix before the added entry would; `False`
> where another entry would still admit the prefix once the subnet's own entry is removed. On a
> list evaluated in order, the admitting entry is added after every held entry (the next
> position the family numbers), and a family with no free position there refuses per value; a
> family whose entries are not ordered (one object per advertised prefix) places none. An entry
> for a prefix that is not a local subnet (an aggregate, a prefix no local network holds) is not
> reported and is left alone.
>
> Where the object the overlay's advertisement reads is also written by `Bgp.set_bgp_config`
> (`BgpConfig.advertised_networks`), the two members share one device list (proposal question
> 12, "One device list"). `set_bgp_config` owns that object, since its record states the whole
> list: `set_vpn_config` refuses per value a flag change that would change what
> `get_bgp_config` reports (`NotSupportedError`, naming the object and `Bgp.set_bgp_config`),
> and its read still reports the flags.

A requested subnet the read does not report is a per-value refusal and not a `KeyError`: it is
an entry of a list write that the write cannot make read back (the write never creates a
subnet), not a selector naming an absent object (P7). Each router driver states, with its
source, whether its family's overlay advertisement and BGP networks are one object (Vendor facts
to confirm, P3); until it has, its `set_vpn_config` refuses per value every flag change on a
family that advertises from a prefix list and composes `Bgp`, so that no write changes the other
member's read on a guess.

The sentence of UM-P7 that removes an absent reported object stays for `hubs`. The device's own
advertised-prefix list, as an object of its own with entries for any prefix, is not modelled
(Out of scope): on the families that hold it, only the entries for local subnets are reached,
through the flag. A pair for it (`get_advertised_prefixes` / `set_advertised_prefixes`, refused
whole on the families that hold no such list) is the larger change, and it is not taken: it adds
two members to every implementer of a protocol that both archetypes compose, for prefixes no test
asks for, while the advertisement of local subnets, which the homing operations and the tests
flip, is served on both forms by the one member. A family that advertises local subnets in
neither form refuses the subnet part as today.

*Changed operation texts and order.* The module docstring of `testoperations.homing` states the
write's reach as "a request lists every subnet the read reports and states each one's
advertisement; the write never creates or removes a subnet", in place of "a subnet absent from
the record that the read reports is removed". `set_subnet_advertised`'s docstring loses the same
sentence and its bullet "an absent entry is appended with `advertise=True` when advertising": a
subnet the read does not report is not local, so advertising it is refused by the write (the
driver's `NotSupportedError` reaches the caller), and withdrawing it writes nothing. The private
helper withdraws a subnet by writing its entry with `advertise=False` (nothing where the read
does not report it) and advertises one by setting the flag of the entry the read reports, a
subnet the read does not report being passed as requested so that the driver's refusal reaches
the caller; it never drops or appends an entry. `home_client` and `realize` withdraw before they
delete: on the previous appliance (`home_client`) and on every appliance that is not the target
(`realize`) they write the subnet's advertisement off, then delete the VLAN; on the target they
define the VLAN, then advertise its subnet. Their docstrings read "Withdraw-before-delete: the
advertisement is withdrawn while the subnet is still local, then the VLAN definition is
removed", in place of "remove the VLAN definition and its advertisement there first", and add:
"An admitting entry an earlier delete-then-withdraw run left behind is for a prefix that is no
longer local, so the read does not report it and these operations do not clean it; it is removed
on the device."

*`VpnSubnet.advertise`'s default.* Every request now states each subnet's flag, and
`advertise=False` is the only withdrawal, so the released default `True` is a caller's choice
made silently. The default is deprecated in 0.14.0 (register row below) and the field becomes
required at the end of the period; no run-time warning (rule C1).

*Checks.* Question 12, *One meaning*: the list states the advertisement of local subnets, one
form; the device's own prefix list as a form of its own is not modelled, and its other entries
are left alone, never read as subnets. *Values carry their meaning*: `advertise=False` is "not
advertised" on every family, and a subnet is reported whether or not it is advertised, so
absence means "not a local subnet the family can advertise", one meaning. *Omission*: the merged
check states this list's rule (each local subnet the read reports is listed, with `advertise`
false where it is not advertised); the item adds what is particular to the member, the refusal
of an unreported subnet and the prefix-list mapping. *Partial reads*: an entry for a prefix no
local network holds is not a local subnet, so the list is complete without it. *One device
list*: the admitting entry's position is stated, an entry that decides the prefix first is
refused per value, never moved, and where BGP's advertised networks are the same object the
member that does not own it refuses the write that would change the other's read.
Driver-facing rules: "Reads back" (the flag the write sets is the flag the read reports; each
refusal above is where it would not) and "Matched by key" (the unreported entries count for the
added entry's position, which the contract states). The operation checks on `home_client`,
`realize` and `set_subnet_advertised`: *Cannot-tell values*, they act on `VpnSubnet.advertise`,
a `bool` with one meaning, and on `get_vlan`'s `KeyError`, and read no tagged value; *The
caller's choice*, `set_subnet_advertised` passes the caller's `advertise` through, `home_client`
and `realize` withdraw on the appliances that are not the target and advertise on the target,
which is what homing means and their docstrings say, and the members they compose take no other
choice; *No mixed figures*, they combine no figures. Question 10: sentences and an order, no
member. Question 11, *Orthogonal*: a subnet's existence has one writer, the member that owns the
local network, and its advertisement one, `set_vpn_config` or, where the object is shared,
`set_bgp_config`; *Orchestration*: the homing operations own the order, withdraw before delete.

**Mechanism**: extend
A narrowing of a released docstring that breaks the drivers that ignore or act on an omission,
and the drivers that report their prefix list's entries rather than the local subnets, effective
at once and recorded under *Breaking for driver authors* and, for what a caller gets, *Changed*,
as UM-P7 does; the signatures are unchanged. The operation texts and the homing order change
with it (*Changed*).

**Placement**: promote (maintainer change) — `testprotocols.site_to_site_vpn`,
`testprotocols.models.sdwan_appliance`, `testoperations.homing` (the module docstring,
`set_subnet_advertised`, `home_client`, `realize` and the private helper); a row in
`DEPRECATIONS.md`.

**Affected**: `SiteToSiteVpn` on both archetypes; `Bgp` on the managed router, where its
networks are the overlay's object. `testoperations.homing`: the module docstring,
`set_subnet_advertised` (a request to advertise a subnet that is not local is now the driver's
refusal), the helper, `home_client` and `realize` (withdraw before delete; withdrawal keeps the
entry with the flag off). From the reference corpus: 2 appliance drivers change (one ignores an
omission, one removes the subnet); the managed-router drivers that report their prefix list's
entries report the local subnets with their flags instead, a count each driver confirms.

**Neutrality evidence**: the local networks with a participation flag: Meraki MX (each local subnet
of the site-to-site VPN settings carries `useVpn`); VeloCloud (an Advertise flag per VLAN and per
interface: "Select the Advertise checkbox to advertise the VLAN to other branches in the network.";
"VMware SD-WAN Administration Guide", VMware SD-WAN 3.4, VMware by Broadcom,
<https://techdocs.broadcom.com/content/dam/broadcom/techdocs/us/en/dita/sde/velocloud-sase/velocloud-legacy-pdfs/user-guides-legacy/VMware-SD-WAN-Administration-Guide_3.4.pdf>,
no date printed, read 2026-12-07; an old release, the current guide not readable by an automated
fetch on that date). Advertised prefixes of the device's own: the managed-router families that list
the networks the overlay advertises (each router driver names the object it reads, with its
documentation; no family-specific source is recorded); IOS-XE (a prefix list of permit and deny
entries) and RouterOS (one tunnel policy per advertised subnet, none for a
subnet not advertised) among them. Whether a family's overlay advertisement and its BGP networks
are one object: not recorded for any family. Prisma SD-WAN, FortiGate and Catalyst SD-WAN: not
recorded. SR OS: no advertised-subnet model published (the subnet part refused).

**Migration**: old shape — an omitted subnet's fate was the driver's, a subnet's absence meant
"not advertised" on some families, and the homing operations deleted before they withdrew; new
shape — every local subnet the family can advertise is reported with its flag, an omission is
refused, withdrawal is `advertise=False`, and the homing operations withdraw before they delete.
*Changed*: "**member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config`,
`SiteToSiteVpnConfig.subnets` — the list states the advertisement of local subnets: an omitted
reported subnet and a requested subnet the read does not report are refused per value, a subnet
is withdrawn with `advertise=False`, and on a prefix-list family the flag is the list's
evaluation of the exact prefix. Migration: list every reported subnet; withdraw with
`advertise=False`." "**operation** `testoperations.homing:home_client`, `realize` — on an
appliance that is not the target the advertisement is withdrawn before the VLAN is deleted, and
withdrawal keeps the subnet's entry with `advertise=False`. Migration: none." "**operation**
`testoperations.homing:set_subnet_advertised` — advertising a subnet the read does not report
raises the driver's `NotSupportedError`, where the entry was appended. Migration: define the
subnet first." *Breaking for driver authors*: a driver reports every local subnet it can
advertise, refuses an omitted reported subnet and an unreported requested one, applies the
prefix-list sentences and, on a router family, the BGP sentence. *Consumer action*: a test that
withdrew a subnet by omitting it lists it with `advertise=False`; a test that advertised a prefix
no local network holds through `subnets` is refused (Out of scope); a caller of
`set_subnet_advertised` that advertised a subnet not yet local defines it first; a caller that
builds `VpnSubnet(subnet)` passes `advertise=` explicitly. *Deprecated*, register row:

| item | replacement | kind |
| --- | --- | --- |
| `testprotocols.models.sdwan_appliance:VpnSubnet.advertise` default `True` | `advertise` passed; at removal the field is required | field |

**Verification**: `get_vpn_config` is the paired read; `set(get())` sends no write.

### P4 — model `VpnExclusion`: an exclusion with its exit; `SiteToSiteVpn` exclusions retyped

**Item**: `P4`, model (`VpnExclusion`, `UplinkClass` and `ExclusionExit`, new; `FlowMatch`, released,
unchanged) and capability protocol (`SiteToSiteVpn.set_vpn_exclusions` /
`get_vpn_exclusions`, released, retyped).

**Need**: an excluded flow "egresses the local uplink". On a unit with several uplinks that is
the device's own choice on some families, and a setting the family holds per exclusion on
others; one family requires every exclusion to name its exit. The contract names none of these,
so a driver either picks one uplink by position or refuses every write on a unit with two
uplinks; both are found in the reference corpus. `FlowMatch`, the released list's record, is "a
match only — no action", and it is also the match of `UplinkSelectionRule`, whose own
`preferred_uplink` says where its traffic goes.

*How a test is misled today.* "An excluded flow leaves by the internet path of wan2" cannot be
written; "an excluded flow leaves locally" passes on a family that sent it out of an uplink the
driver picked by position.

**Proposed design**:
```python
class ExclusionExit(Enum):              # request and result; a plain Enum, so the union below
    DEVICE_CHOICE = "device_choice"     # stays distinct from str: breakout by the device's own
                                        # selection among the uplinks the family breaks out to the
                                        # internet by (a set the family fixes; the driver states it)

@dataclass(frozen=True)
class UplinkClass:                      # request and result
    transports: frozenset[str]          # the uplinks whose UplinkStatus.transport reads one of
                                        # these labels, the device choosing among them; non-empty

@dataclass(frozen=True)
class VpnExclusion:                     # compares by field, does not hash
    match: FlowMatch                    # the key
    exit: str | UplinkClass | ExclusionExit   # required: an uplink name, a class of uplinks,
                                              # or ExclusionExit.DEVICE_CHOICE

# SiteToSiteVpn, released, during the period
def set_vpn_exclusions(self, rules: Sequence[FlowMatch | VpnExclusion]) -> None: ...   # widened
@overload
@deprecated("pass form='current': the default becomes 'current' at the end of the period",
            category=None)               # type checkers only, as P14's released keyword
def get_vpn_exclusions(self, form: Literal["legacy"] = "legacy") -> list[FlowMatch]: ...
@overload
def get_vpn_exclusions(self, form: Literal["current"]) -> list[VpnExclusion]: ...

# after the period: set_vpn_exclusions(rules: Sequence[VpnExclusion]); the default of form is
# "current": get_vpn_exclusions(self, form: Literal["legacy"]) -> list[FlowMatch] and
# get_vpn_exclusions(self, form: Literal["current"] = "current") -> list[VpnExclusion]
# after a second period: get_vpn_exclusions() -> list[VpnExclusion], the selector removed
```
*The exit.* `VpnExclusion.exit` is required: an uplink name (`testprotocols.wan_uplinks`), the
uplink the excluded traffic leaves by; an `UplinkClass`, the class of uplinks it leaves by; or
`ExclusionExit.DEVICE_CHOICE`, breakout by the device's own selection among the uplinks the
family breaks out to the internet by, which is the caller's explicit choice, never a default
(rule 2 of "The cannot-tell member"). That set of uplinks is fixed by the family, not by the
driver, and the driver's docstring states it with its source: on the device's-choice family,
every uplink it breaks out by; on the path-policy family, its public circuits (that "public"
names its internet circuits is to be confirmed by the family's driver with its source, Device
checks, 3); on the business-policy family, the links its direct breakout uses, chosen by its
automatic link steering (that this steering applies to the direct breakout is to be confirmed by
the family's driver, Device checks, 3). Each family holds
one or more of the three forms, and the driver's docstring states which, with its source:

- A named uplink: written and reported where the family holds an uplink as the exit. Where the
  family holds a class there, it is refused per value (`NotSupportedError`, asking for the
  class): its read would report the class, not the uplink, and a write never sets what its read
  would not report back ("Reads back").
- An `UplinkClass`: written and reported where the family holds a class as the exit; refused per
  value where it holds none.
- `DEVICE_CHOICE`: written and reported where the family can leave the exit to its own
  selection; refused per value elsewhere, the message asking for the form the family holds.

A family refuses per value each form it does not hold. Where a family holds different forms at
different scopes (a class where the exit is set for many units, an uplink where it is set for
one), the form a write takes is the one the family holds at the scope "Shared-object scope"
(`docs/archetypes/README.md`) gives the unit, and the read reports the form the device holds.

*The class of uplinks.* `UplinkClass(transports)` is "the uplinks whose `UplinkStatus.transport`
reads one of *transports*, the device choosing among them": one meaning, whatever the number of
labels, and a one-label class, `UplinkClass(frozenset({"label"}))`, is the common case. The labels
are in the same namespace as `UplinkStatus.transport`, which UM-P3 made readable and never a key
of an uplink, since two uplinks may share it. The field is a `frozenset`, after `days:
frozenset[Weekday]` (`testprotocols.models.cpe_gateway`): the labels have no order and none occurs
twice, so two classes holding the same labels are equal and hash alike, with no code in the
record. "Non-empty" is stated in the field's docstring, and a driver refuses an empty class per
value (`NotSupportedError`).
Here the labels are the device's own keys of the exit, not a list of uplinks: the read reports
`UplinkClass(labels)` where the device holds the exit as a class, whatever the number of uplinks
that carry the labels on the unit today, and never resolves them to uplink names; a class that
one uplink carries today is still the class, and is reported as the uplink only where the device
itself holds the uplink. A caller that needs the
uplinks reads `get_uplinks()` and selects by `transport`. A label no uplink of the unit carries
is accepted where the family's label form admits it: the device holds the exit as written and its
read reports it back, and the label is a value of a list entry, not a selector of a held object,
so it is not a `KeyError` (P3 states the same distinction). A label outside the family's label
form is refused per value (`NotSupportedError`, naming the form), and so is an `UplinkClass`
holding a wildcard, which the family's label form admits but which is not a label any
`UplinkStatus.transport` reads (below). A family whose class
vocabulary is not shown to be the one its `UplinkStatus.transport` reads refuses an
`UplinkClass` per value and raises on a class exit in the read ("Ambiguous object"), until a
recorded check shows it (Device checks, 3).

*What the path-policy family's exit holds.* Its exit (the rule's required allowed paths) holds
active paths, backup paths and failure paths, each a list of paths, and each path a path type
and a circuit label, where the label may also be a wildcard over a whole circuit category. The
record states two of these exits:

- Active paths only, every one a direct breakout with a concrete label: the read reports
  `UplinkClass` with those labels, one or more, and a write of an `UplinkClass` writes one active
  direct path per label.
- One active direct path whose label is the family's documented wildcard over the whole public
  circuit category: the caller names no circuit and the device picks among its public circuits,
  the set this family breaks out to the internet by, so it reads and writes as
  `ExclusionExit.DEVICE_CHOICE`. The driver's docstring states the
  mapping, the one device form `DEVICE_CHOICE` is written as and read from; written and read
  back as that one form only ("Reads back"). A wildcard is never a label of an `UplinkClass`,
  since no `UplinkStatus.transport` reads it. A direct exit by the device's selection among the
  private circuits (the wildcard over the private category) is not `DEVICE_CHOICE`, whose set is
  the public circuits there, and stays under "Ambiguous object" below; a direct path with a
  concrete private label is a class, as above.

Every other exit is not stated by the record and comes under "Ambiguous object": the read raises
naming the exclusion and what its exit holds (backup paths, failure paths, a wildcard other than
the documented whole-public-category form, a mix of a direct and an overlay path), and a write whose
entry would replace such an exit is refused per value, naming it, since the request cannot state
what it removes. A `GAPS.md` entry names these exits; how many units hold them is a device check
(Device checks, 3).

`ExclusionExit` has no cannot-tell member (rule 2): an exclusion whose exit the driver cannot
state falls under "Ambiguous object", reported with no cannot-tell value to give it, so the read
raises naming it.

*The key.* An exclusion is identified by its match, and its exit is not part of the key. Two
matches are the same where they agree on `protocol`, on `src_cidr` and `dst_cidr` (each as
written, `"any"` and `None` being one value, "any address", during the fields' announced
narrowing) and on the ports as `testoperations.pairs.flow_match_src_ports` and
`flow_match_dst_ports` read them (the typed form when filled, else the text parsed, so `"any"`
and `()` are one value). The same comparison keys `UplinkSelectionRule.match` (P7). Duplicates
follow P7: two held exclusions of one match are both reported, and every write of the list is
refused per value naming them, `set(get())` included; a request holding two entries of one match
is refused per value (`NotSupportedError`, naming the match), whatever their exits.

*A released call during the period.* A `FlowMatch` entry states no exit. By "Reads back" and
"Read and write reach", an entry whose match the device already holds keeps that exclusion's
exit, so `set_vpn_exclusions(get_vpn_exclusions())` sends no write on every family. An entry
whose match the device does not hold is created as follows:

- a family that holds an exit per exclusion creates it with the device's own selection where it
  can leave the exit to it, and refuses it per value otherwise (`NotSupportedError`, naming the
  match and asking for a `VpnExclusion`); on the path-policy family the device's own selection is
  the whole-category wildcard, so the created exclusion reads back as `DEVICE_CHOICE` in the
  current form, and the released call and the exclusions it created stay usable; on the
  business-policy family the device's own selection is its automatic link steering, the
  family's default, so the created exclusion reads back as `DEVICE_CHOICE` likewise;
- a family whose exclusions leave by the device's choice creates it as released;
- the family whose exclusions must name an exit **refuses it** (`NotSupportedError`, naming the
  match and asking for a `VpnExclusion` with a named uplink), nothing sent: on that family a
  released call that adds an exclusion fails, during the period and after it.

The legacy read reports each exclusion's match, its exit not stated; a caller that needs the
exit opts into `form="current"`. Each implementer adds the `form` parameter and declares both
overloads, stated verbatim in its docstring (a single legacy signature does not satisfy the
protocol); a driver not yet updated returns the legacy form and refuses `"current"` per value
(`NotSupportedError`, naming the migration: implement the current form), the stub of the
migration line.

*The flip.* At the end of the period the default moves from the legacy overload to the current
one. Every implementer moves it too: an implementer that keeps the period's overloads no longer
satisfies `SiteToSiteVpn` once `"current"` is the default (both type checkers report it). A caller
that passes no argument gets `list[VpnExclusion]` from then on. During the period that caller is
told by the `deprecated` marker on the legacy overload (`category=None`, so a type checker reports
every call that resolves to it, the call with no argument included, and nothing warns at run
time), as P14 marks its released keyword's overload; a call with `form="current"` is not
reported. The marker reaches only calls typed by the protocol: a call on a driver's own class
resolves to the driver's overloads. So each implementer marks its own legacy overload with the
same `deprecated(..., category=None)`, and its docstring says so (a rule for the driver
docstrings). Nothing changes on `FlowMatch` or on `UplinkSelectionRule`.

*Checks.* Question 12, *Ask or tag*: the exit is the caller's choice, so it is asked, as a
required field; the device's own choice is the explicit member `DEVICE_CHOICE`. *One meaning*:
`DEVICE_CHOICE` is breakout by the device's selection among the uplinks the family breaks out to
the internet by, that set fixed by the family and stated in the driver's docstring, on every
family;
`FlowMatch` stays a match; the exit is a field of the exclusion, the one record that has an
action. *Values carry their meaning*: each label of `UplinkClass.transports` has the one meaning
`UplinkStatus.transport` has, a class is never read as one uplink, and the whole-category wildcard
is the device's choice, not a label. *Identity*: the
exclusion's key is its match, compared as stated above; a class exit is identified by the
device's own labels, not resolved to uplinks. *One device
list*: on the families whose exclusion is a rule of the policy list `set_uplink_selection` writes
(the path-policy, business-policy and data-policy families of the evidence; on the data-policy
family a sequence with the NAT action and a sequence with a colour action sit in one sequence
list), the two members write one device list. Until the proposal to follow (Out of scope), `set_vpn_exclusions` there refuses per value a
write whose entries' position relative to the steering rules is not determined by the request
("Matched by key"), naming the rule. With a class exit an exclusion and a steering rule have one
device shape, so the member docstrings state the mark the driver writes that tells them apart (a
tag or a name mark), under "Read and write reach" (ownership by a mark the driver writes); a rule
without the mark is a steering rule, which this member neither reports nor writes. The steering
members change with it on those families: `SdwanPolicyManager.get_uplink_selection` and
`set_uplink_selection` neither report nor write a rule carrying the exclusion members' mark,
which their docstrings state, and `set_uplink_selection` refuses per value, naming the rule, a
request whose steering rules' position relative to a held marked exclusion is not determined by
the request ("Matched by key"; question 12, *One device list*). Where the family's rules cannot
carry the mark, the four members refuse (`NotSupportedError`, naming the rule). Driver-facing
rules: "Matched by key" (the pairing and the duplicates), "Reads back" (a named uplink refused
where the read reports a class) and "Ambiguous object" (an exit the driver cannot state; an exit
the record does not state). "Reads back" also binds the wildcard to `DEVICE_CHOICE`. Question 7: the class of uplinks is a concept one of five appliance
families is recorded holding as an exclusion's exit, and two more may (Device checks, 3), added only so that the exit of an existing member can be stated where the device
holds a class. Question 9: `str | UplinkClass | ExclusionExit` with a plain `Enum` follows the
recorded `LoginSource = str | LocalAccounts` (`docs/architecture/managed-router-protocol-design.md`,
`OperatorLogin`), so that no uplink name equals the member; the `form` selector is a `Literal`,
the ladder's own spelling of the opt-in selector, and its first use (Open points, 3). Question
10: two records, one of a single field, and a one-member enum; the retype follows the ladder's two
forms; the class exit is one field, a `frozenset` of labels the device chooses among, with no
code in the record, and the family-wide
wildcard is the existing member `DEVICE_CHOICE`, not a form of its own. Question 11,
*Orthogonal*: the exit of an exclusion has one writer, `set_vpn_exclusions`; a steering rule's
destination stays its own `preferred_uplink`.

**Mechanism**: deprecate
A retype of a released list member in both directions, by the ladder's two forms (rung 5,
"Retype, keeping the name"): the values going in are widened, then narrowed
(`Sequence[FlowMatch | VpnExclusion]`, narrowing to `Sequence[VpnExclusion]` at the end of the
period; a `Sequence`, so a released caller's `list[FlowMatch]` still type-checks);
the values coming out take an opt-in selector (`form="legacy"` the default for the period,
`form="current"` opted into; the default flips at the end of the period and the selector is
removed after a second period). A defaulted field on `FlowMatch` is not taken: the record is a
match only and is shared with `UplinkSelectionRule`, where an exit would be a caller error, and
its default would be a defaulted choice. A parameter on `set_vpn_exclusions` could not give each
exclusion its own exit.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance` (the records
and the enum), `testprotocols.site_to_site_vpn` (the two members' signatures and docstrings),
`testprotocols.sdwan_policy_manager` (the docstrings of `get_uplink_selection` and
`set_uplink_selection`: the mark and the refusal); rows in `DEPRECATIONS.md`; a `GAPS.md` entry for
the exclusion exits the record does not state.

**Affected**: `SiteToSiteVpn` on both archetypes; `SdwanPolicyManager.get_uplink_selection` and
`set_uplink_selection` on the families whose exclusion is a rule of the steering list (released).
*Breaking for driver authors*: every implementer accepts `VpnExclusion` entries and adds the
`form` parameter (the stub above); on those families the steering members leave the marked
exclusions out of their read and their write, and `set_uplink_selection` refuses a request that
does not determine its rules' position relative to a held marked exclusion. The
drivers whose family holds an exit per exclusion implement it; the driver that refuses a unit
with two uplinks accepts a named exit where its family can write it. From the reference corpus:
an exit per exclusion on 3 of 5 appliance families, the device's choice on 1, a named exit
required on 1 (each to be confirmed by the family's driver). Of the three families with an exit
per exclusion, one is recorded holding it as a class of uplinks, and two more may (Device checks,
3), as question 7 states: the path-policy family always, as circuit
labels, which `UplinkClass` states, one label or several, with its whole-public-category wildcard
read and written as `DEVICE_CHOICE`, so an exclusion a released call created there reads back in
the current form; the business-policy family as a transport group where the exit is set for many
units, and as an interface or a WAN link where it is set for one unit, its transport-group
vocabulary to be shown the one its `UplinkStatus.transport` reads (Device checks, 3) and its class
exit refused until then; its automatic link steering, the family's default, is its
`DEVICE_CHOICE` form, written and read back as that one form ("Reads back"), so an exclusion a
released call created there also reads back in the current form. `DEVICE_CHOICE` is written and
reported on 3 of 5: the device's-choice family, the path-policy family and the business-policy
family. The data-policy family holds a colour list as a steering action, which is an
`UplinkClass` over the colours its `UplinkStatus.transport` reads; whether the NAT action
combines with a colour list in one sequence, and which transport a sequence with the NAT action
and no colour action leaves by, are device checks (Device checks, 3). Until they are recorded,
no new exclusion is written on that family: it refuses `UplinkClass`, `DEVICE_CHOICE` and a named
uplink per value (the source states no exit form for a NAT sequence, so no form is one its source
states), a new released entry is refused per value too, and its current-form read raises
("Ambiguous object") on an exclusion whose exit it cannot state. On the
3 families whose exclusion is a rule of the steering list, a write whose position relative to the
steering rules the request does not determine is refused (*One device list*). An exclusion whose
exit holds backup or failure paths, another wildcard or a mix of a direct and an overlay path
raises (the `GAPS.md` entry above). No `testoperations`
operation calls the exclusion members.

**Neutrality evidence**: an exit per exclusion: Prisma SD-WAN (a path-policy rule's required
`paths_allowed`, with `active_paths`, `backup_paths` and `l3_failure_paths`, each path a
`path_type` of `vpn`, `direct`, `servicelink` or `pa_vpn` and a circuit `label`: the exit names a
path type and a circuit label, a class of circuits, not one circuit, the label of the form
`(public|private)-(1..32|*)`, so a wildcard over a circuit category is a label too; the status
read's `transport` carries the circuit label on this family (UM-P3's evidence); "Latest Prisma SD-WAN APIs", the Prisma SD-WAN OpenAPI document published by Palo Alto Networks, <https://raw.githubusercontent.com/PaloAltoNetworks/pan.dev/master/openapi-specs/sdwan/unified/open_api_unified.json>, last changed 2026-08-24, read 2026-12-07); VeloCloud (a
business policy steers by transport group, by interface or by WAN link, and steering by interface
or WAN link "is only allowed at the Edge override level", so at profile level the exit is a
transport group (the guide names "Public Wired, Public Wireless or Private Wired"); that the
steering applies to the direct breakout is implied, not stated in one sentence; the steering has
four modes, "In the Business Policy, there are four link steering modes: Auto, Transport Group,
WAN Link, and Interface." (p. 211), and the automatic one is the default and the device's own
choice, "By default, all applications are given the automatic Link steering mode. This means the
DMPO automatically picks the best links based on the application type and automatically enables
on-demand remediation when necessary." (p. 212): the automatic mode is `DEVICE_CHOICE`; whether the
transport group is what the family's `UplinkStatus.transport` reads is not recorded (UM-P3's
evidence names the edge interface as the status read's uplink, and no transport word); "VMware SD-WAN Administration Guide", VMware SD-WAN 3.4, VMware by Broadcom, <https://techdocs.broadcom.com/content/dam/broadcom/techdocs/us/en/dita/sde/velocloud-sase/velocloud-legacy-pdfs/user-guides-legacy/VMware-SD-WAN-Administration-Guide_3.4.pdf>, no date printed, read 2026-12-07, pp. 207, 211–213; an old release, the current guide not readable by an automated fetch on that date). The device's choice: Meraki MX (the exclusion rules of
`PUT /networks/{networkId}/appliance/trafficShaping/vpnExclusions` carry `custom` (protocol,
destination, port, source), `majorApplications` and `applications`, and no uplink field;
Meraki Dashboard API OpenAPI document, Cisco Meraki, <https://raw.githubusercontent.com/meraki/openapi/master/openapi/spec3.json>, version 1.77.0, read 2026-12-07; which uplink carries the excluded traffic is not stated: a device check).
A named exit required: FortiGate (an exclusion is a policy route through one SD-WAN member; to be
confirmed by the family's driver with its source).
An exit per exclusion, in the steering list: Catalyst SD-WAN (a centralized data-policy sequence
with the NAT VPN (DIA) action is an exclusion, "Enables NAT functionality, so that traffic can be
redirected directly to the internet…", and its local-TLOC and local-TLOC-list actions are
steering, "Enables sending packets to one of the TLOCs that matches the color and
encapsulation.", the sequences in one sequence list; "Centralized Policy", Cisco Catalyst SD-WAN
Policies Configuration Guide, Cisco IOS XE Catalyst SD-WAN Release 17.x, Cisco,
<https://www.cisco.com/c/en/us/td/docs/routers/sdwan/configuration/policies/ios-xe-17/policies-book-xe/centralized-policy.html>,
read 2026-12-07; the colour is what the family's `UplinkStatus.transport` carries (UM-P3's
evidence); the page does not say whether the NAT action combines with a local-TLOC list in one
sequence, or which transport a NAT sequence without one leaves by: device checks; the page states
no exit form for a NAT sequence, so no exit form is written there until they are recorded).

**Migration**: old shape — the exit was the driver's pick; new shape — each exclusion names its
exit, names its class of uplinks, or asks for the device's choice. *Added*: `VpnExclusion`,
`UplinkClass`, `ExclusionExit`, the `form`
parameter of `get_vpn_exclusions`. *Deprecated*: `FlowMatch` entries in the *rules* of
`SiteToSiteVpn.set_vpn_exclusions` (kind `parameter`, replacement `VpnExclusion`; narrows to
`Sequence[VpnExclusion]`); `form="legacy"` as the default of `get_vpn_exclusions` (kind `parameter`,
replacement `form="current"`; the default flips at the end of the period, and the selector's own
row is added then, for its removal after a second period). In the release that flips the
default, *Breaking for driver authors*: "**member**
`testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_exclusions` — the default of `form` is
`"current"`; an implementer that keeps the period's overloads no longer satisfies the protocol.
Migration: move the default to the `"current"` overload." and *Changed*: "**member**
`testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_exclusions` — a call with no argument
returns `list[VpnExclusion]`, where it returned `list[FlowMatch]`. Migration: pass
`form="legacy"` for the old form until the selector's removal, or read the exits." In this
release, *Changed*: "**member**
`testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions` — a `FlowMatch` entry the
device does not hold is refused per value where the family cannot leave its exit to the device,
and a request holding two entries of one match is refused per value. Migration: pass
`VpnExclusion` entries." "**member**
`testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_uplink_selection`,
`set_uplink_selection` — on a family whose exclusions are rules of the steering list, a rule
carrying the exclusion members' mark is neither reported nor written, and a request whose rules'
position relative to a held marked exclusion is not determined by the request is refused per
value, naming the rule. Migration: read and write exclusions through `SiteToSiteVpn`; give each
steering rule a position the request determines." *Breaking for driver authors*: "**member**
`testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_uplink_selection`,
`set_uplink_selection` — on those families the driver leaves out the marked exclusions and adds
the refusal. Migration: apply the exclusion members' mark in both members." *Consumer action*: a released call
keeps working where the exclusions already exist or the family leaves the exit to the device; on
the family that requires a named exit, and on any unit where the test means one uplink, the test
passes `VpnExclusion` entries; on a family whose exit is a class, it passes
`UplinkClass` with the labels read from `get_uplinks()`, and `DEVICE_CHOICE` where the device is
to choose among the uplinks the family breaks out to the internet by; a reader of exits passes
`form="current"`, and a caller that passes no argument passes `form="current"` before the flip
(the type checker reports the call until then).

**Verification**: `get_vpn_exclusions(form="current")` is the paired read and reports the exit.

### P5 — rule: uplink reads — `UplinkState.UNKNOWN`, "Ambiguous object", the undesignated default

**Item**: `P5`, model (`UplinkState` and `UplinkStatus`, released) and capability protocol
(`SdwanPolicyManager.get_default_uplink` / `set_default_uplink`, released), and a driver-facing
rule for every read of the reference archetypes.

**Need**: three readings the reference drivers had to make on the uplink reads.

1. Two of the product's own indicators for one uplink disagree (two health checks that measure
   it report different states). `UplinkState.UNKNOWN` states two reasons (the product cannot
   determine it; an unrecognised word), so one driver raised and failed the whole list.
2. One ambiguous object (a label that maps to two interfaces, a malformed row, two indicators
   that disagree) made the whole read raise in drivers of 3 of 5 appliance families, hiding every
   other object, also where the ambiguous part was the state, which the record can say is not
   known.
3. A family that holds no setting designating a primary uplink: UM-P4 says the read is `""`
   (`None` after the period) and no default is named by inference, but not what the write does.
   Drivers either refused `None` or named a member by priority.

*How a test is misled today.* "wan2 reads `DOWN`" fails on a whole-read raise about wan1's
label. A driver that picks one of two disagreeing health checks reports `UP` or `DOWN` by
configuration order.

**Proposed design**:

- `UplinkState.UNKNOWN` gains its third reason: the driver cannot say whether the uplink is
  usable "because the product says it cannot determine it, because it printed a word the driver
  does not map, or because the product's own indicators for this uplink disagree (two health
  checks that measure it report different states)". A driver never picks one indicator
  ("Nothing picked"); the record's `state_basis` names the basis the indicators share. `UNKNOWN`
  keeps one meaning: the driver cannot say. `carrying_traffic` is unchanged by it: a family that
  publishes a role reports the role it publishes beside an `UNKNOWN` state, and a family that
  publishes none reads `None` as released (the one family recorded with disagreeing indicators
  publishes no role).
- The uplink reads come under the driver-facing rule "Ambiguous object"
  (`docs/archetypes/README.md`), which the docstrings of `UplinkStatus` and
  `WanUplinks.get_uplinks` cite. Of the record's fields only `state` has a cannot-tell value,
  `UNKNOWN`: an uplink whose state is ambiguous is reported with `state` `UNKNOWN`, and
  `carrying_traffic` as the family publishes it. `transport` `None` means "it has none" and the address fields' empty
  values mean "not reported", so neither says "not known": where the ambiguous part is one of
  those fields, or the uplink's name, the read raises (`NotSupportedError`, naming the uplink).
  Their docstrings name no uplink they leave out, so an ambiguous uplink is reported or named in
  a raise, never left out. The rule binds members added or changed from 0.14.0 on; these released
  reads come under it through this item, and the peer read through P1's change. The remaining
  raises are recorded with each driver and are candidates for a later public addition, not for
  this release.
- `get_default_uplink`, `UplinkSelectionSettings.default_uplink` and `set_default_uplink`: "A
  designation is a setting the family documents as the default or primary uplink; a cost, priority,
  weight or position is not one ("Nothing picked"). A family that holds no such setting reads `""`
  (`None` after the period) on every unit, accepts `set_default_uplink(None)` as a write that
  changes nothing, and refuses a named uplink (`NotSupportedError`, nothing sent)."

*Checks.* Question 12, *Values carry their meaning*: `UNKNOWN` keeps one meaning (the driver cannot
say), `carrying_traffic` `None` one (no role known), `transport` `None` one (it has none), and `""`
the one meaning "no designation". *Partial reads*: an uplink whose state is ambiguous stays in the
read with `UNKNOWN`, and any other ambiguity makes the read raise naming it; the uplink reads leave
none out. Driver-facing rules: "Ambiguous object" (the uplink reads brought under it) and "Nothing
picked" (no indicator and no default picked). Question 10: no new member. Question 11:
`set_default_uplink(None)` on a family without a designation writes nothing, so the member does not
reach the costs or priorities another member writes.

**Mechanism**: extend
Narrowings of released docstrings (`UplinkState`, the default-uplink pair, and the uplink reads
brought under the merged rule "Ambiguous object", a correction rung 5 carries), effective at once
and recorded under *Breaking for driver authors*, as UM-P7 and UM-P8 do; no signature changes. A new
member for "indicators disagree" would be a second cannot-tell value with the same consequence for a
test (it cannot rely on a state); a field naming the disagreement would carry a cause beside the
state, which UM-P8 declined for BGP.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`,
`testprotocols.sdwan_policy_manager`, `testprotocols.wan_uplinks`; the rule is in
`docs/archetypes/README.md` already, cited from `UplinkStatus` and `WanUplinks.get_uplinks`; a
dated line in `docs/architecture/precise-types-design.md`, "The cannot-tell member", adds to the
`UNKNOWN` spelling a third source, an object the driver cannot state under "Ambiguous object"
(indicators that disagree, here; an identifier the driver cannot place, P1).

**Affected**: `WanUplinks` on `SdwanApplianceDevice`, and `SdwanPolicyManager` on it and on the
Linux `SdwanRouterDevice` twin; the reads of `WanUplinks`, under the rule.
From the reference corpus: one appliance driver reads `UNKNOWN` for a member measured by two
disagreeing health checks instead of raising; the drivers of 3 appliance families stop failing a
whole read on one uplink whose state is ambiguous, and raise naming the uplink where another field
is; the default uplink is a designation on 1 of 5 appliance families and reads `""`
on the other 4, whose drivers accept `None` and refuse a name.

**Neutrality evidence**: indicators that disagree: FortiGate (an SD-WAN member measured by
several health checks, each reporting the member's state). One ambiguous object: Prisma SD-WAN
(a circuit label shared by two WAN interfaces); FortiGate (a member under two health checks);
VeloCloud (a peer whose name maps to no hub). A designated default: Meraki MX (`defaultUplink`
of the uplink-selection settings). No designation: FortiGate (member priority and cost),
Prisma SD-WAN (circuit cost), VeloCloud (every link used), Catalyst SD-WAN (none configured is
read as none).

**Migration**: old shape — a disagreement, an ambiguous object or a missing designation was the
driver's reading; new shape — `UNKNOWN`, a cannot-tell field or a raise naming the object, and a
stated write. *Changed*: "**model** `testprotocols.models.sdwan_appliance:UplinkState`,
`UplinkStatus` — `UNKNOWN` also covers an uplink whose own indicators disagree; an uplink whose state is ambiguous is reported with `UNKNOWN`, and one
ambiguous in another field makes `get_uplinks` raise naming it. Migration: none." "**member**
`testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_default_uplink` — on a family that
holds no designation, `None` writes nothing and a named uplink is refused per value. Migration:
pass `None` there." *Breaking for driver authors*: a driver reads disagreeing indicators as
`UNKNOWN`, reports an uplink whose state is ambiguous instead of
failing the read, raises naming an uplink ambiguous in another field, never leaves an ambiguous
uplink out, and implements `set_default_uplink(None)` as a no-op where its family holds no
designation. *Consumer action*: none; a test that needs a state requires it, and a test that sets
a default uplink on a family without a designation is refused.

**Verification**: `get_default_uplink` is the paired read of `set_default_uplink` (UM-P4); the
rest is read-only.

### P6 — capability protocol `Router.get_active_wan_interface`: deprecated

**Item**: `P6`, capability protocol (`Router.get_active_wan_interface`, released) and operation
(`testoperations.sdwan.carrying_uplinks`, new; `measure_failover_convergence`, released).

**Need**: the member returns "the name of the active WAN interface": one uplink. With load
balancing, or on a family that uses every link, several uplinks carry traffic. In the reference
corpus the drivers of 3 appliance families return the first carrying uplink by table order, by
position or by the first stable link; one returns the first operational interface as "active";
one raises. The value names one of several, chosen by the driver, and the `flow_dst` variant
answers a question most families cannot.

*How a test is misled today.* "After wan1 is pulled, the active interface is wan2" passes before
the pull on a family that lists wan2 first, and `measure_failover_convergence` measures a switch
that never happened; where the switch never happens, the operation never returns.

**Proposed design**: the member is deprecated, with this behaviour during the period on every
family: one uplink carrying traffic, its name; none, `None`; several, `NotSupportedError` naming
them; never a pick by position or table order ("Nothing picked"). "Carrying traffic" is the role the
family reports (`UplinkStatus.carrying_traffic`), never inferred from an operational or health
state; a family that publishes no role refuses the member. `flow_dst` is answered only where the
device itself reports the path for a destination, and refused per value otherwise.

The replacement is `WanUplinks.get_uplinks()` with `UplinkStatus.carrying_traffic`, and one new
operation that reads it:
```python
# testoperations.sdwan, new
@dataclass(frozen=True)
class CarryingUplinks:             # each tuple in get_uplinks() order
    carrying: tuple[str, ...]      # reported as carrying traffic
    not_carrying: tuple[str, ...]  # reported as not carrying traffic
    role_unknown: tuple[str, ...]  # carrying_traffic is None: no role known

def carrying_uplinks(uplinks: WanUplinks) -> CarryingUplinks: ...

# testoperations.sdwan, released; during the period
@overload
def measure_failover_convergence(               # the released form
    netem_controller: NetemController, router: Router, impaired_wan: str, timeout_ms: int = 3000
) -> float: ...
@overload
def measure_failover_convergence(               # new: the role read, with a deadline
    netem_controller: NetemController, *, impaired_wan: str, uplinks: WanUplinks,
    deadline_ms: int, timeout_ms: int = 3000,
) -> float: ...
# the implementation: router: Router | None = None, impaired_wan: str | None = None,
# checked at run time against the two forms

# at the removal of get_active_wan_interface: the second form alone, unchanged
def measure_failover_convergence(
    netem_controller: NetemController, *, impaired_wan: str, uplinks: WanUplinks,
    deadline_ms: int, timeout_ms: int = 3000,
) -> float: ...
```
Question 12's checks of an operation, applied to `carrying_uplinks`. *Cannot-tell values*: an
uplink whose `carrying_traffic` is `None` is never counted as carrying and never as not
carrying; it is listed in `role_unknown`. *The caller's choice*: `get_uplinks` takes none, and
the operation makes none. *No mixed figures*: one field of one member, partitioned. The operation
asserts nothing.

`measure_failover_convergence` with `uplinks` waits until `impaired_wan` is in `not_carrying` and
another uplink is in `carrying`, and returns the milliseconds from the injection to the
first read that shows it. An uplink in `role_unknown` never ends the wait. `deadline_ms` bounds
the wait: when it passes first, the operation raises `TimeoutError` naming `impaired_wan`,
`deadline_ms` and the last `CarryingUplinks` it read. The elapsed time and the deadline count
from the injection call's return, as released. `NetemController.inject_event` returns at once and
schedules the blackout's restore itself, so the operation leaves nothing to undo on any exit, the
expiry and an exception from a read included, and it does not wait for the blackout to end before
it raises. A controller with only the deprecated `inject_transient`, whose docstring states no
return timing, may return only after the blackout ends; the wait then starts after the restore.

The new form is keyword-only and takes no `router`, so a call written to it during the period is
unchanged at the removal. The implementation takes `router` and `impaired_wan` defaulted to
`None` and checks at run time that the call is one of the two forms: the released form with
`router` and no `uplinks`, or the new form with `impaired_wan`, `uplinks` and `deadline_ms` and no
`router` (`ValueError` otherwise, the class the released code raises for a wrong combination of
arguments, as `WifiMesh.add_agent` does for its credentials). The two overloads state the forms for a type
checker. The released form calls the deprecated member as released, and so takes its period
behaviour: it raises `NotSupportedError` where several uplinks carry traffic or the family
publishes no role (*Changed*), and a `None` read, "no uplink carries traffic", ends its wait as
released, so that form measures to the first read in which `impaired_wan` is not the one
carrying uplink; the operation's docstring says so. At the member's removal the released form
goes (register row, kind `parameter`).

*The Linux twin.* `SdwanRouterDevice` composes `Router` and no `WanUplinks`, so the contract
gives the twin no role read. Its driver applies the period behaviour from the role its own
source reports, which the driver states, and refuses where it has none. The member's removal
waits until the twin's archetype composes a role read, proposed with the removal, so that the
twin keeps a route to `measure_failover_convergence`.

*Checks.* Question 12, *One meaning*: one name cannot say which of several uplinks carry
traffic, so the member is deprecated and its period behaviour never picks (driver-facing rule
"Nothing picked", which names this case: no first match by position or table order); the
interpretation a test needs, which uplinks carry, is the `testoperations` operation that names
it, as that rule asks. Question 12's operation checks are applied above; on
`measure_failover_convergence` they are those of `carrying_uplinks`, whose `carrying` alone ends
the wait, and the caller's `impaired_wan`, `timeout_ms` and `deadline_ms` pass through. Question 10:
one operation and two keyword parameters, no new capability member. Question 11, *Orchestration*:
the waiting stays in the operation, which owns every exit, the abandoned wait included.

**Mechanism**: deprecate
A released member deprecated with a replacement on another capability, and a released
operation's parameter added and later made required. No rung keeps the member: one name cannot
answer "which uplinks carry traffic" truthfully, and a list-returning variant would duplicate
`get_uplinks`.

**Placement**: promote (maintainer change) — `testprotocols.router` (the marker and the period
sentence), `testoperations.sdwan` (the operation and the parameter); rows in `DEPRECATIONS.md`.

**Affected**: `Router`, composed by `SdwanApplianceDevice` and the Linux `SdwanRouterDevice` twin
(which composes no `WanUplinks`, above). Every driver of the member applies the period
behaviour; from the reference corpus 4 of 5 appliance drivers change (no pick by position, a
raise on several). `measure_failover_convergence` is the one operation that calls the member.

**Neutrality evidence**: several uplinks carrying traffic: Meraki MX with load balancing on
(both uplinks `active`), FortiGate (members of equal priority share load, UM-P4), VeloCloud (every
link used, UM-P4). An operational state that is not a role: Prisma SD-WAN (the WAN interface's
operational flag, UM-P2). No role published, so the member is refused: FortiGate, Prisma SD-WAN and
Catalyst SD-WAN (UM-P2). A path per destination: not recorded on any family; the Linux twin reads
its kernel's route for the destination.

**Migration**: old shape — one active interface, the driver's pick; new shape — the role of
each uplink, partitioned by the operation. *Added*: `testoperations.sdwan.carrying_uplinks`,
`CarryingUplinks`, the `uplinks` and `deadline_ms` keywords of `measure_failover_convergence`.
*Deprecated*, register rows:

| item | replacement | kind |
| --- | --- | --- |
| `testprotocols.router:Router.get_active_wan_interface` | `WanUplinks.get_uplinks` and `UplinkStatus.carrying_traffic`, read through `testoperations.sdwan.carrying_uplinks`; the removal also waits on a role read for the Linux SD-WAN router twin (Out of scope) | member |
| `testoperations.sdwan:measure_failover_convergence(router)` | pass `impaired_wan=`, `uplinks=` and `deadline_ms=` by keyword and drop `router`; that call is unchanged at the removal of `Router.get_active_wan_interface`, when the released form goes | parameter |

*Changed*: "**operation** `testoperations.sdwan:measure_failover_convergence` — without
`uplinks=` it raises the `NotSupportedError` of `Router.get_active_wan_interface` where several
uplinks carry traffic or the family publishes no role, where it took the driver's pick; with
`uplinks=` and `deadline_ms=` it waits on the reported role and raises `TimeoutError` at the
deadline; on the released form a `None` read ends the wait, so that form measures to the first
read in which `impaired_wan` is not the one carrying uplink. Migration: pass `impaired_wan=`,
`uplinks=` and `deadline_ms=` by keyword and drop `router`." *Breaking for driver authors*: the
period behaviour above. *Consumer action*: a test reads `carrying_uplinks(device.uplinks).carrying`,
and calls `measure_failover_convergence(netem, impaired_wan=..., uplinks=..., deadline_ms=...)`
by keyword, without `router`; that call is unchanged at the removal. With several uplinks carrying, the released call now raises and the test moves to the
role read; on a family that publishes no role neither form measures a switch (the role read lists
every uplink in `role_unknown`, so the wait reaches its deadline).

**Verification**: read-only; the package's tests cover the expiry path of the wait (the raise,
the last read named, nothing left to undo).

### P7 — rule: the key of every name-selected member and name-carrying list record

**Item**: `P7`, capability protocol and model (docstrings of the members and records listed;
`GatewayRedundancy.get_group`, `LinkAggregation.remove_group`, `LinkAggregationGroup` and
`SipServer.remove_endpoint`, released, re-keyed, beside `SipServer.remove_registration`, new; `IpRouting.delete_route`, released, its key
stated; three signatures new in 0.14.0 amended).

**Need**: question 12's Identity check asks that a name parameter and a record's key be the
device's own complete key. Of the 250 public members that select one object by an argument, 209
state their key, 24 rely on a creator taking the same selector (6 of them doubtful), 6 take a
label, and 11 select nothing (their argument is a filter or a remote object); of the 16 list
writes whose records carry a name, 6 state no entry key. The label-taking, doubtful and
select-nothing members are listed at the end of this item. Two stated keys are incomplete: a VLAN
id beside a parent interface, and a redundancy group id beside its interface (RFC 5798 scopes a
VRRP group id to its LAN, so one router or L3 switch holds group 1 on several interfaces as a
matter of course). The released aggregation group is selected by `LinkAggregationGroup.name`
("Create or replace the group ``group.name``"; "Remove the group *name*"), which one family's
driver reads as the group's identifier and another's as its description. One SIP argument names
a user account or a registered device's address of record. A route that `add_route` installs is
selected for removal by its destination alone, although a host may hold two routes to one
destination. Drivers met each gap with their own reading: same-named requests refused on one
family, merged on another, the first match taken on a third.

*How a test is misled today.* `remove_group("uplinks")` on a switch holding two groups described
"uplinks" removes one of them, chosen by the driver. A shaping-rule list written with two rules
named "voice" is refused on one family and accepted on another. `get_group(1)` on a router that
holds group 1 on two interfaces returns one of them.

**Proposed design**: one sentence per member or record, citing question 12's *Identity* and the
driver-facing rule "Matched by key", and three re-keys of released selectors through rung 5.

*Ordered list records.* Each record's key is stated in its docstring as the exact fields that make
an entry unique; where a field has a text and a typed form, the key compares the value the
`testoperations.pairs` reader gives, never the raw fields:

- `ShapingRule`: its match, as `testoperations.pairs.shaping_rule_match` reads it.
- `UplinkSelectionRule`: `(scope, match)`, the `FlowMatch` compared as P4 states (`"any"` and
  `None` alike in the addresses; the ports as `flow_match_src_ports` and `flow_match_dst_ports`
  read them). A family with split steering surfaces holds one match in both scopes, and both
  rules are live.
- `QosRule`: its selection, as `testoperations.pairs.qos_rule_classifier` reads it; where that
  reads `None` (every frame, or a selection a classifier cannot express), the `match` text is a
  key part as well (`None` read as `""`), so an every-frame rule and an inexpressible selection
  are two keys.

"Its position is its place in the evaluation order and not part of its key, so a write pairs
requested entries with held ones by the key ("Matched by key"). `name` is a label: no member
addresses a rule by it, and two rules may share it." Where the plane stores no rule name, the read
reports `name` `""` and a write refuses a non-empty name per value (P11 replaces the 0.14.0
sentence).

*Duplicates*, stated in the docstring of every list write this item, P4 and P10 key: "Where the
device holds two entries of one key, the read reports both, and every write of the list is refused
per value (`NotSupportedError`, naming them), `set(get())` included: the list cannot be written
through this member until the device holds one entry per key. A request holding two entries of
one key is refused per value (`NotSupportedError`, naming the key), before any write." It is not a
caller error: a device can hold it, so it is not text no family could accept
(`docs/archetypes/README.md`, "Caller error").

*Unordered NAT records*: `PortForwardRule` is identified by `(protocol, public ports, uplink)`, the
public ports as `testoperations.pairs.port_forward_rule_public_ports` reads them;
`OneToOneNatRule` by `(public_ip, uplink)`; `name` is a label on both. `OneToManyNatRule` carries
no name: it is identified by `(public_ip, uplink)`. Each of its forwards is identified by the
parent's key and its own `(protocol, public ports)`: a nested forward takes the parent's uplink,
and its own `uplink` field takes no part in it. The read fills a nested forward's `uplink` with
the parent's; on a request the field is the parent's value or left at its default `"any"`, which
reads "the parent's uplink" there (the docstring says so), and any other
value is a caller error (`ValueError`, before any read): no family holds a forward on another
uplink than its parent's. `DhcpReservation` is identified by `mac` within its VLAN (within its
interface's DHCP scope on `InterfaceDhcpConfig`); `name` is a label (P11 adds its write rule).

*Selection.* Question 12's *Identity* (a selector two held objects answer to is refused, never
resolved by picking) and the driver-facing rule "Matched by key" (requested entries paired with
held ones by the key, never by position or by a label) state the rule; each list write's and
selector's docstring cites them. What is particular to these members, stated in the same
docstrings: two entries of one request that share a label are accepted where the family holds
the name as a label; where the family's device keys the entry by that name (it refuses a second
entry of one name), a request holding two entries of one name is refused per value
(`NotSupportedError`, naming the name), nothing sent. A member that selects one object raises
`KeyError` where none answers, and refuses per value (`NotSupportedError`, naming the objects)
where two do.

*Released selectors, docstrings narrowed:*

- `SLAPolicy.name` and `SdwanPolicyManager.configure_sla_policy` / `remove_sla_policy`: `name`
  is the key, one policy per name; `configure_sla_policy` creates the policy `policy.name` or
  updates it in place. `UplinkSelectionRule.performance_class` pairs by this key.
- `ApplianceVlans` (`vlan_id`): the id is unique on the device. A device that holds the id on two
  parent interfaces is refused per value by every member that names it (`NotSupportedError`,
  naming the interfaces), and `list_vlans` raises naming the id and the interfaces, since the
  record's key cannot be stated ("Ambiguous object"). A re-key by `(interface, vlan_id)` is for a
  later proposal, on a family that holds such a state (Out of scope).
- `IpRouting.delete_route(destination)` keeps its key, *destination*: "Delete the static route to
  *destination*; `KeyError` where the host holds none. A host that holds two static routes to
  *destination* refuses the call (`NotSupportedError`, naming the interfaces), nothing removed."
  The CPE, client and WAN host archetypes that compose `IpRouting` compose no `RoutingRead`, so no
  read in the contract shows the static routes `add_route` installs, and a key with the gateway
  interface could not be confirmed either; the missing read is a `GAPS.md` entry, and a re-key
  waits on it. For the period of that entry, the observation that confirms a deletion is a
  reachability probe toward *destination* from the host (the route's traffic no longer takes the
  deleted route), as the lever rule asks a lever to name its observation.

*`SipServer`, its two namespaces in two members* (rung 5, `deprecate`, and a member added):
```python
# SipServer, released; during the period (endpoint: a user or a device), after it (a user only)
def remove_endpoint(self, endpoint: str) -> None: ...
# SipServer, new
def remove_registration(self, aor: str) -> None: ...
```
`remove_registration` removes the registration of the device under the address of record *aor*:
every contact registered for that address of record, the account left in place; one contact of
several is not a selector this member has. It raises `KeyError` where none answers. A family
that holds no administrative removal of an inbound registration refuses the member
(`NotSupportedError`, citing its source); on the recorded voice families the proxy/registrar
implements it and the PBX refuses it, and `get_online_users` shows the registrations on both. `remove_endpoint` removes the user account *endpoint*,
a name `add_user` took, and raises `KeyError` where none answers. During the period *endpoint*
keeps its released reading, a user or a device: it removes the user where a user of that name is
held and no registration answers to it; where only a registration answers, it removes the
registration and the driver warns (`DeprecationWarning`, attributed to the caller's line), and
on a family that refuses `remove_registration` (the PBX) it is refused per value instead
(`NotSupportedError`, naming the absence of a registration removal there); where both answer, it
is refused per value, naming both. After the period *endpoint* names a user
only. Each member means one transition. No syntactic rule makes the two value spaces disjoint:
`add_user(user: str)` admits a name in the `user@domain` form, which is also how an address of
record is written.

*`GatewayRedundancy`, re-keyed by `(interface, group_id)`* (rung 5, `deprecate`):
```python
# GatewayRedundancy, released
def get_group(self, group_id: int) -> RedundancyGroup: ...
# during the period
def get_group(self, group_id: int, interface: str | None = ...) -> RedundancyGroup: ...
# at removal
def get_group(self, group_id: int, interface: str | None) -> RedundancyGroup: ...

# new in 0.14.0, amended in place to its final form
def get_group_status(self, group_id: int, interface: str | None) -> RedundancyGroupStatus: ...
```
A group is identified by `(interface, group_id)`, the parts `RedundancyGroup` already carries;
the same id on another interface is another group. *interface* `None` states "the group holds no
interface" (a pair of appliances), the meaning `RedundancyGroup.interface` `None` takes at the end
of that field's announced narrowing (`""` until then, which a driver reads alike); it never means
"omitted". `set_group(group)` writes the group `(group.interface, group.group_id)` and leaves a
group of that id on another interface alone. During the period *interface* may be omitted: the
protocol declares a default (`...`) and holds no sentinel object (rule C1 of
`docs/architecture/precise-types-design.md`), and each implementer detects the omission with a
private sentinel default of its own. Omitted, `get_group` is the released form, selecting by id
alone: it returns the group *group_id* where one group holds that id, raises `KeyError` where none
does, and refuses per value (`NotSupportedError`, naming the interfaces) where two do; the driver
warns (`DeprecationWarning`, attributed to the caller's line) as UM-P3's shape does, and nothing in
`testprotocols` warns. Positional callers keep their order: the new parameter comes last, and
nothing shifts at removal. `get_group_status`, new in 0.14.0, takes the full key now.

*`LinkAggregation`, keyed by the device's own group identifier* (rung 5, `deprecate`):
```python
@dataclass
class LinkAggregationGroup:            # released fields unchanged; one defaulted keyword field
    name: str                          # the period: the released selector; after it: the description
    member_ports: list[str]
    mode: AggregationMode = AggregationMode.LACP
    group_id: str | None = field(default=None, kw_only=True)   # new: the device's identifier

# LinkAggregation, released
def remove_group(self, name: str) -> None: ...
# during the period
def remove_group(self, name: str | None = None, *, group_id: str | None = None) -> None: ...
# at removal: keyword-only, so the released first position never changes its meaning
def remove_group(self, *, group_id: str) -> None: ...
```
`group_id` is the device's own identifier of the group, as the family writes it (a group number,
or the aggregate interface's name); the read fills it on every record. During the period `name`
keeps its released reading, the group's selector, as each family's released driver read it: the
family's group identifier, or the group's description where that driver selected by
description; the driver's docstring states which, with its source, and the read fills `name` the
same way. On a write, a given `group_id` selects the group: it is updated in place, or created
under that identifier where the family lets the caller choose identifiers; where the plane
assigns them, an identifier no group holds is refused per value. Beside a given `group_id`,
`name` is written by its reading: where it is the identifier, a `name` other than `group_id` is
refused per value; where it is the description, it is written as the description. `group_id`
`None` is the released form: `name` selects, the one group it names is updated, two answering is
refused per value, and otherwise a group is created, under `name` where `name` is the identifier
and the caller chooses identifiers, under the identifier the plane assigns where the plane assigns
them, and refused per value asking for `group_id` where `name` is a description and the caller
chooses identifiers (a driver never chooses a number). `remove_group` keeps its released
positional `name`, read the same way, and takes the keyword `group_id`; exactly one is given
(`ValueError` otherwise), and the driver warns when `name` is used. After the period `name` is
the group's description only (`""` where the group holds none; P11), `group_id` selects, `None`
creates a group only where the plane assigns identifiers and is refused per value elsewhere, and
`remove_group` takes the identifier as the keyword `group_id` only: the released first position
goes with `name` rather than change its meaning, so a positional call fails loudly. The 0.14.0 sentences of
`LinkAggregationGroup` on free names and identifier forms are replaced by these.

*Members new in 0.14.0*, amended in place:
```python
# L2Bridge
def remove_member(self, bridge: str, member: BridgeMember) -> None: ...   # was member_name: str
# DnsForwarder
def remove_host_override(self, override: DnsHostOverride) -> None: ...    # was name: str
```
`remove_member` removes the member with that name and kind (`KeyError` if *bridge* has none);
`remove_host_override` removes the override with that name and address (`KeyError` if none). A
`BridgeMember` of kind `WIRELESS_NETWORK` is named by the `WifiBss` name
(`WifiBss.create_bss(name)`); one of kind `PORT` by the port's name as the family names it.

*The members apart from a stated key*, by public name:

| Class | Members |
| --- | --- |
| Take a label (6) | `Router.get_link_health` (keyword `wan_label`, already deprecated); `SdwanPolicyManager.remove_policy` (P8); `WanLinkAdmin.bring_wan_down`, `WanLinkAdmin.bring_wan_up` (P8); `LinkAggregation.set_group`, `LinkAggregation.remove_group` (this item) |
| Paired with a creator, doubtful (6) | `SdwanPolicyManager.configure_sla_policy`, `SdwanPolicyManager.remove_sla_policy`, `SipServer.remove_endpoint`, `IpRouting.delete_route`, `L2Bridge.remove_member`, `DnsForwarder.remove_host_override` (all this item) |
| Select nothing: the argument is a filter or a remote object (11) | `ApplianceVlans.get_dhcp_leases`, `InterfaceDhcp.get_dhcp_leases`, `Conntrack.list_connections`, `Conntrack.count_connections`, `Nat.list_nat_rules`, `MacTable.get_mac_table`, `Discovery.get_neighbors`, `RadiusServer.get_accounting_records`, `Router.get_active_wan_interface` (its `flow_dst`; P6), `HwConsole.connect_to_consoles`, `WifiClient.wifi_client_connect` |

*Checks.* Question 12, *Identity*: each selector and list record states the device's own complete
key, the text/typed pairs compared through their readers, and a label is never a key; the
redundancy and aggregation groups gain the parts that make them unique, and a static route keeps
the key its read could confirm. *One meaning*: a removal acts on exactly one object, and a user
account and a device registration are removed by two members. *Values carry their
meaning*: *interface* `None` is "no interface", never "omitted". Driver-facing rules: "Matched by
key" (each list write; held and requested duplicates), "Nothing picked" (no selector resolved by a
pick) and "Ambiguous object" (`list_vlans`). Question 10: sentences, one defaulted field, one
parameter, one keyword, one member, three re-keyed released selectors and three amended
unreleased signatures. Question 7: `remove_registration` is implemented on the proxy/registrar
family and refused on the PBX family, which documents no removal of an inbound registration.
Question 8: `get_online_users` confirms a registration's removal on both families. Question 11:
each member means one transition; the removals stay atomic, one object each.

**Mechanism**: deprecate
Three released selectors re-keyed with a deprecation period (rung 5, "Retype, keeping the
name"): `get_group` gains the missing key part as a trailing parameter, omissible for the period
and required at removal; `remove_group` takes the identifier, with the released `name` kept in
its position for the period (UM-P3's shape), and `LinkAggregationGroup.name` keeps its released
reading for the period beside the defaulted `group_id`; `remove_endpoint`'s *endpoint* narrows
to a user at the end of the period, beside the added `remove_registration`. The other sentences narrow released
docstrings, effective at once and recorded under *Breaking for driver authors* and *Changed*; the
three signature changes to `get_group_status`, `remove_member` and `remove_host_override` are to
members new in 0.14.0. Keeping the description as the aggregation group's key, unique by refusal,
is not taken: it is a label used as a key. A trailing *gw_interface* on `delete_route` is not taken:
no read in the contract could confirm the route it would select.

**Placement**: promote (maintainer change) — the modules of the members and records listed;
rows in `DEPRECATIONS.md`; a `GAPS.md` entry for a static-route read on the archetypes that
compose `IpRouting`.

**Affected**: `TrafficShaping`, `SdwanPolicyManager`, `SwitchQos`, `NatRules`, `ApplianceVlans`,
`InterfaceDhcp`, `LinkAggregation`, `GatewayRedundancy`, `SipServer`, `IpRouting`, `L2Bridge`,
`DnsForwarder`, across the four reference archetypes and the voice and host twins;
`GatewayRedundancy` and `LinkAggregation` are composed by `ManagedRouterDevice` and the switch
archetype, `IpRouting` by the CPE, client and WAN host archetypes. *Breaking for driver
authors*: every implementer of `get_group` adds the parameter, of `remove_group` the keyword
`group_id`; every `SipServer` implementer adds `remove_registration` (or a stub raising
`NotSupportedError`): implemented on the proxy/registrar family, refused with its source on the
PBX family, the confirming read `get_online_users` on both; every `LinkAggregation` implementer fills
`group_id` and states its reading of `name`. From the reference corpus: the drivers of 3
appliance families change the exception class or the matching of same-named entries; no
reviewed family is recorded holding a VLAN id on two parent interfaces. No `testoperations`
operation calls the re-keyed members.

**Neutrality evidence**: names as labels: Meraki MX firewall, shaping and uplink-preference rules
carry no name (a comment on L3 rules); Prisma SD-WAN firewall rules carry no name in the public
record; Catalyst SD-WAN sequence names are the rule's comment; VeloCloud rules carry a name
whose uniqueness the documentation does not state; FortiGate SD-WAN rule and shaping-policy names
are stored, uniqueness not recorded. Keys the device enforces: IOS-XE access-list sequence
numbers (a held number is refused), VRP rule ids (re-entering one modifies it). Free text: Junos
OS term names, SR OS entry descriptions. Device-enforced unique rule names: recorded for none of
the appliance families. A group id scoped per LAN: VRRP (RFC 5798), on every router and L3
switch family that runs it. Aggregation group identifiers: a port-channel or group number on the
CLI families, an aggregate interface name on others (per family at the `feat:` PR, with each
driver's released reading of `name`).

A registration removed apart from the account, per recorded voice family. The proxy/registrar:
Kamailio's location-table command `ul.rm table AOR`, "Deletes an entire AOR record (including its
contacts).", beside `ul.rm_contact table AOR contact`, "Deletes a contact from an AOR record.",
and the read `ul.dump`, "Dumps the content of the location table" ("usrloc Module", Kamailio
project, <https://kamailio.org/docs/modules/stable/modules/usrloc.html>, stable branch, no version
shown, read 2026-12-07); the credentials are in another table, `subscriber`, "This table is used
to provide authentication information." ("Kamailio Database Tables", Kamailio project,
<https://www.kamailio.org/docs/db-tables/kamailio-db-devel.html>, read 2026-12-07), so removing a
registration leaves the account; an account removal command is to be confirmed by the family's
driver with its source. OpenSIPS's `ul_rm table_name aor`, "Deletes an entire AOR record
(including its contacts).", and the read `ul_dump`, "Dumps the entire content of the USRLOC in
memory cache" ("USRLOC module", OpenSIPS project,
<https://docs.opensips.org/html/docs/modules/3.4.x/usrloc.html>, labelled 3.4, read 2026-12-07);
its account removal, the opensips-cli `user` module's `delete`, "removes an username from the
database; accepts the user as parameter" ("user" module, opensips-cli, OpenSIPS project,
<https://github.com/OpenSIPS/opensips-cli/blob/master/docs/modules/user.md>, read 2026-12-07),
its effect on registrations not stated. The PBX: Asterisk documents no administrative command
that removes an inbound registration's contact; its one unregister action is outbound only,
`PJSIPUnregister`, "Unregister an outbound registration." ("PJSIPUnregister", Asterisk
documentation, Asterisk project,
<https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/PJSIPUnregister/>, branch 23,
read 2026-12-07), so `remove_registration` is refused there. Pages searched: the AMI action index
and its PJSIP actions, the `PJSIPUnregister` page and the res_pjsip module's configuration page
(Asterisk documentation, Asterisk project, branch 23, read 2026-12-07). The REST interface also
documents `DELETE /asterisk/config/dynamic/{configClass}/{objectType}/{id}`, "Delete a dynamic
configuration object" (Asterisk REST API, docs.asterisk.org, read 2026-12-07), and does not state
whether that reaches a registered contact: an open fact (Vendor facts to confirm). The registered contacts are read by
`PJSIPShowContacts`, "Lists PJSIP Contacts." ("PJSIPShowContacts", Asterisk documentation,
Asterisk project,
<https://docs.asterisk.org/Latest_API/API_Documentation/AMI_Actions/PJSIPShowContacts/>, branch
23, read 2026-12-07), which backs `get_online_users`; its endpoint removal is to be confirmed by
the family's driver with its source.

**Migration**: old shape — keys unstated or incomplete, duplicates handled per driver; new shape —
each key stated and complete, and duplicates under "Matched by key". *Added*: the `interface`
parameter of `GatewayRedundancy.get_group`, `LinkAggregationGroup.group_id`, the `group_id`
keyword of `LinkAggregation.remove_group`, `SipServer.remove_registration`.
*Deprecated*, register rows:

| item | replacement | kind |
| --- | --- | --- |
| `testprotocols.gateway_redundancy:GatewayRedundancy.get_group` without `interface` | `interface`, the group's interface or `None` for a group that holds none; at removal `interface` becomes required | parameter |
| `testprotocols.link_aggregation:LinkAggregation.remove_group(name)` | `group_id=`; at removal `name` goes and `group_id` is keyword-only (`remove_group(*, group_id)`), so the first position never changes its meaning | parameter |
| `testprotocols.models.switch:LinkAggregationGroup.name` as the group's selector | `group_id` selects; at removal `name` is the group's description only | field |
| `testprotocols.models.switch:LinkAggregationGroup.group_id` `None` on a write as "the group `name` selects" | a named `group_id`; at removal `None` only creates a group where the plane assigns identifiers | field |
| `testprotocols.sip_server:SipServer.remove_endpoint(endpoint)` as an address of record | `remove_registration`; at removal `endpoint` names a user only | parameter |

*Changed*: "**member** `TrafficShaping.set_shaping_rules`, `SdwanPolicyManager.set_uplink_selection`,
`SwitchQos.set_rules`, the `NatRules` writes, `ApplianceVlans`, `InterfaceDhcp` — each list
record's key is stated; where the device holds two entries of one key every write of the list is
refused per value, and a request holding two entries of one key is refused per value, where some
drivers merged them or took one. Migration: a test names each entry by its key." "**member**
`testprotocols.ip_routing:IpRouting.delete_route` — a host that holds two static routes to
*destination* refuses the call. Migration: none." "**member**
`testprotocols.gateway_redundancy:GatewayRedundancy.set_group` — writes the group
`(group.interface, group.group_id)` and leaves a group of that id on another interface alone,
where it wrote the group `group.group_id`. Migration: set `interface` to the group's own." "**member**
`testprotocols.sip_server:SipServer.remove_endpoint` — during the period, on a family that holds
no removal of an inbound registration (the PBX), a call whose name answers only to a
registration is refused per value, where elsewhere it removes the registration and warns.
Migration: none; `remove_registration` is refused there too."
*Breaking for driver authors*: the refusals and
exception classes above; the added parameters, keywords and field; the three amended signatures
(unreleased). *Consumer action*: a test that relied on a driver's pick between two same-named
objects names the object by its key; a test that reads one redundancy group passes its interface,
or `None` for a group that holds none; a test that removes an aggregation group passes its
identifier as the keyword `group_id=`, during the period and after it (the positional `name` is
kept only for the period); a test that removes a
registered device calls `remove_registration`; a test that writes a list the device holds duplicates in removes
them on the device first.

**Verification**: each write's paired read is unchanged (`list_groups` and `get_group`,
`get_members`, `list_host_overrides`); the removals are confirmed by the list read the member
names. `remove_registration` is confirmed by `get_online_users`; the removal of a user account
by a registration attempt of the removed user, which the server refuses. `delete_route` has no read in the contract on the
archetypes that compose it (the `GAPS.md` entry above); meanwhile a reachability probe toward
*destination* confirms the deletion.

### P8 — capability protocols `SdwanPolicyManager.remove_policy` and `WanLinkAdmin`: deprecated selectors

**Item**: `P8`, capability protocol (`SdwanPolicyManager.remove_policy`, released;
`WanLinkAdmin.bring_wan_down` / `bring_wan_up`, released, their parameter renamed).

**Need**: `remove_policy(name)` selects a "policy" whose only creator is the deprecated untyped
`apply_policy(dict)`; no record defines the name, and on the families whose typed members write
rules it may answer a steering rule, an exclusion or nothing. `WanLinkAdmin` takes a `label`;
UM-P3 made a label `UplinkStatus.transport`, readable and never a key, and on the WAN edge
nothing says what the label is.

*How a test is misled today.* `remove_policy("voice")` removes a steering rule on one family and
is refused on another; `bring_wan_down(label)` with a transport label acts on every interface
that carries it on a family where labels are shared.

**Proposed design**:
```python
# SdwanPolicyManager, released, deprecated (with apply_policy)
def remove_policy(self, name: str) -> None: ...

# WanLinkAdmin, during the period
def bring_wan_down(self, uplink: str | None = None, *, label: str | None = None) -> None: ...
def bring_wan_up(self, uplink: str | None = None, *, label: str | None = None) -> None: ...
# WanLinkAdmin, at removal
def bring_wan_down(self, uplink: str) -> None: ...
def bring_wan_up(self, uplink: str) -> None: ...
```
`apply_policy`'s docstring names what it writes, an SD-WAN policy; the period sentence of
`remove_policy` ties *name* to that one object kind: "During the period this member removes the
SD-WAN policy object of the kind `apply_policy` writes (the driver's docstring names the kind per
family, with its source) whose name is *name*, where exactly one is held, and refuses per value
(`NotSupportedError`, naming *name*), nothing sent, where none of that kind or several answer.
Who created the object plays no part. On a family whose policy object is a kind another member of
this capability writes (an uplink-selection rule, which `set_uplink_selection` owns; an SLA
policy, which `configure_sla_policy` and `remove_sla_policy` own), the member is refused whole
(`NotSupportedError`)." The member selects nothing by a label (P7 makes `UplinkSelectionRule.name`
one) and reaches no concern another member writes. Replacement: none, as for `apply_policy`; a
rule is removed by writing `set_uplink_selection` without it, a policy by `remove_sla_policy`.

`uplink` is the uplink name: on a WAN edge that composes `WanUplinks`, the name `get_uplinks()`
reports (`testprotocols.wan_uplinks`); on the Linux twin, which composes no `WanUplinks`, a key of
`Router.get_wan_interface_status()`, the twin's read of its WAN interfaces; on a gateway, the
connection's name (`WanConnectionConfig.name`). The period behaviour is UM-P3's for
`get_link_health`: a driver reads whichever of `uplink` and `label` is given, raises `ValueError`
when both or neither is given, and warns (`DeprecationWarning`, attributed to the caller's line)
when `label` is used; a positional caller is unaffected; nothing in `testprotocols` warns.

*Checks.* Question 12, *Identity*: `remove_policy` selects by a name no record defines, so it
is deprecated rather than given a key, and its period behaviour reaches one object kind, the one
`apply_policy` writes, by its name, never by who created it; `WanLinkAdmin` selects by the uplink
name, the key UM-P3 set, defined on each composing archetype by a read it composes, not by a
label. Driver-facing rules: "Read and write reach" (no creator provenance) and "Nothing picked"
(several answering objects refused).
Question 10: no new member; the `label` keyword is renamed rather than given a docstring
sentence, because a parameter named `label` that selects an uplink gives the name a second
meaning under *Identity*, and the rename mirrors UM-P3's `wan_label` → `uplink`. Question 11, *Orthogonal*: a steering rule and an SLA policy each
keep one writer; `remove_policy` reaches neither.

**Mechanism**: deprecate
A released member deprecated with no successor, and a released parameter renamed with both
names declared for the period (UM-P3's shape). Stating a key for `remove_policy` would define a
name no record carries; keeping `label` would keep a label as a key against UM-P3.

**Placement**: promote (maintainer change) — `testprotocols.sdwan_policy_manager`,
`testprotocols.wan_link_admin`; rows in `DEPRECATIONS.md`.

**Affected**: `SdwanPolicyManager` on `SdwanApplianceDevice` and the Linux twin; `WanLinkAdmin`
composed by the Linux twin (`wan_admin`) and the CPE gateway (`wan_admin`). *Breaking for driver
authors*: every `WanLinkAdmin` implementer adds the keyword `label` beside the renamed `uplink`;
every `remove_policy` implementer names the object kind `apply_policy` writes and applies the
period sentence.

**Neutrality evidence**: a named path rule: Prisma SD-WAN (path-policy rules carry a name; its
uniqueness is not recorded). No name: Meraki MX (the member refuses). FortiGate, VeloCloud and
Catalyst SD-WAN: not recorded. `WanLinkAdmin` names no family: it is composed by the Linux twin
and by the CPE gateway, where the released module docstring already takes the connection's name.

**Migration**: *Deprecated*, register rows:

| item | replacement | kind |
| --- | --- | --- |
| `testprotocols.sdwan_policy_manager:SdwanPolicyManager.remove_policy` | none, as for `apply_policy`: a rule is removed by writing `set_uplink_selection` without it, an SLA policy by `remove_sla_policy` | member |
| `testprotocols.wan_link_admin:WanLinkAdmin.bring_wan_down(label)`, `bring_wan_up(label)` | `uplink`; at removal `uplink` becomes required and `label` goes | parameter |

*Changed*: "**member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.remove_policy` —
removes only an object of the kind `apply_policy` writes, by its name; where none or several answer,
or the kind is one another member writes, it is refused, where a driver removed what the name
matched. Migration: remove a typed rule or policy through its own member." *Breaking for driver
authors*: the period sentence of `remove_policy`; the keyword `label`. *Consumer action*: a keyword
caller passes `uplink=`; a caller of `remove_policy` that removed a typed rule or policy by it
writes the typed list without the rule, or calls `remove_sla_policy`.

**Verification**: `remove_policy` has no paired read, as released (no read reports the objects
`apply_policy` writes); `WanLinkAdmin` is confirmed by `WanSession.get_wan_state` on the gateway
and `Router.get_wan_interface_status` on the twin.

### P9 — model `RouteOrigin` and `HostAttachment`: a member for every printed origin and medium; `LanHost.attachment` per host

**Item**: `P9`, model (`RouteOrigin`, released; `HostAttachment` and `LanHost`, new in 0.14.0).

**Need**: UM-P9 admits a member for every origin a reviewed family prints, and UM-P10 a member
for every medium a reviewed CPE family documents. The device checks of the merged proposal found
printed origins and documented media that neither set holds yet: an SD-WAN overlay's route
distribution protocol, NHRP resolution, on-demand routing and locator/identifier routes among the
origins; powerline and coaxial attachment, attachment by the HomePNA and G.hn home-wiring
standards, and the standard data model's own value for a medium outside its list, among the
media. Until each has
a member, the driver reads the word as `UNKNOWN`, which then says two things: the driver does not
recognise the word, or it recognises it and the enum lacks the member. Separately, UM-P10's
`None` reads "the family does not publish it", a statement about the family, while the standard
data model states a host's attachment per host and leaves a host's layer-1 interface (a parameter
beside its interface type) empty where it is not known: whether a gateway states the medium is a
fact per host.

*How a test is misled today.* "No route reads `UNKNOWN`" fails on a family that prints overlay
routes, although the driver recognised every word; a host on a powerline adapter reads like a host
whose medium word the driver could not parse.

**Proposed design**: the admission rules of UM-P9 and UM-P10 stand, and the members whose printed
or documented word this item's evidence records are admitted, each named for the protocol, the
route kind or the medium, never for a vendor's word:
```python
class RouteOrigin(StrEnum):            # released and 0.14.0 members unchanged
    ...
    OMP = "omp"     # learned by OMP, an SD-WAN overlay's route distribution protocol
    NHRP = "nhrp"   # installed by NHRP resolution (RFC 2332)
    ODR = "odr"     # learned by on-demand routing from a stub neighbour's discovery protocol
    LISP = "lisp"   # installed by the Locator/ID Separation Protocol (RFC 9300)

class HostAttachment(StrEnum):         # new in 0.14.0; the complete list of this item
    ETHERNET = "ethernet"
    WIFI = "wifi"
    POWERLINE = "powerline"    # over the mains wiring (HomePlug, UPA)
    MOCA = "moca"              # over coaxial cable (MoCA)
    HPNA = "hpna"              # by HomePNA (ITU-T G.9954); phone or coaxial wiring, which is not stated
    G_HN = "g_hn"              # by ITU-T G.hn over home wiring; which wiring is not stated
    OTHER = "other"            # the gateway states a medium outside the list it can name
    UNKNOWN = "unknown"        # a word the driver does not recognise, and nothing else
```
These are the member lists of both enums as this item proposes them, each member supported by a word
its evidence records. A word whose printing is not yet recorded is not in the list: label-switched
and multicast routes in the routing tables of the label-switching and multicast families are not
admitted here. A medium member is named for the medium where the word fixes one, so two standards
on one medium share it (HomePlug and UPA are both powerline), and otherwise for the standard:
G.hn runs over power, coaxial or telephone wiring, and HomePNA over telephone or coaxial wiring,
and neither word says which, so each has a member of its own; `MOCA` is named for its standard,
which runs over coaxial cable. USB is not admitted: the standard data
model's host interface type has no USB value, and no reviewed family's source is recorded listing
it. IEEE 802.15.4 radio is not a host interface type in that model (it is modelled as an interface
of the gateway), so it is not admitted either. The lists grow by later proposals as reviewed
families are shown to print further words, under the same admission rules (Device checks, 6).

`UNKNOWN` keeps the meaning each enum's docstring gives it. On `HostAttachment` it is "a word the
driver does not recognise", and nothing else. On `RouteOrigin` it is "the origin is not known: the
producer does not classify the route, or the driver does not recognise the printed word", as
UM-P9 restated it. On neither is it the name for an origin or medium a reviewed family prints: a
word the driver's family documents and the enum does not yet name is the gap UM-P9's rule closes,
and the driver reads it `UNKNOWN` only until its member lands, listing it with the driver as a
check ("Unrecognised word"). `LanHost.attachment` `None` keeps its one meaning at the grain of the
host: "the gateway does not state how this host attaches" (a family that publishes the medium for
some hosts and leaves it empty for this one reads `None` for this one; a family that publishes no
medium reads `None` for every host). A host whose medium the gateway states in a word the driver
does not recognise reads `UNKNOWN`; the two never overlap.

*`HostAttachment.OTHER`.* The standard data model's host interface type ends with the value
`Other`: the gateway reports, in a word the driver recognises, that the host is on a medium
outside the list the gateway can name. That is a closed remaining case, which question 12 of
`docs/proposals/README.md` ("Values carry their meaning") lets a member name, as
`UplinkTranslationState.OTHER` does (translated, but not to the uplink's own address). It is not
the open-vocabulary `OTHER` question 10 rejects: it is never used for a device word the enum
lacks; such a word gets its own member by a later proposal, or reads `UNKNOWN` until then.
`RouteOrigin` gets no such member. The three values, side by side, as the item and
`LanHost.attachment`'s docstring state them: `None` on the host, the gateway does not state how
the host attaches; `UNKNOWN`, the gateway states it in a word the driver does not recognise;
`OTHER`, the gateway states that the host is on a medium outside its own list.

*The fallback trigger.* UM-P9's fallback trigger is a prompt with two clauses, and this item
argues why the enum stays. First clause, the count: 14 members have been admitted to
`RouteOrigin` since the tag `v0.13.0`, 11 of them under UM-P9's rule (its seven and these four),
and 9 of those 11 rest on one reviewed family's evidence alone, under the threshold of ten, so the
clause does not fire. Second clause, an origin that can be named only by a vendor's word: `OMP` and `ODR` are protocols of one vendor,
and the name each member carries is that protocol's own name, the only one it has. The clause
guards against a member that names a vendor's display word for an origin another vocabulary
already names; it does not fire against a protocol that one vendor defined and named, since a
neutral word for that protocol does not exist, and a member named otherwise would be a word no
family prints. Each member's comment says what the route is in neutral terms (an overlay's route
distribution protocol; a stub neighbour's discovery protocol), and no member carries a display
code. The enum stays because tests assert on the origins it names (a learned default route, a
static route, a protocol's routes, the overlay's routes), which a text field would leave
unchecked; the next proposal that adds an origin argues it again.

*Checks.* Question 12, *Values carry their meaning*: every printed word in the evidence is a
member; `UNKNOWN` on `HostAttachment` is one thing, an unrecognised word, and `None` per host is
another, the gateway not stating the medium; no member stands for words the enum does not name
(question 10). `OTHER` on `HostAttachment` names one closed case, a medium the gateway states is
outside its own list, apart from `UNKNOWN` and from `None`. Question 11: read-only, no member
overlaps.

**Mechanism**: extend
Added members on a released result enum (`RouteOrigin`) and on an unreleased one
(`HostAttachment`), with the restated `None`; an exhaustive consumer adds the cases. A retype to
text, the maintainer's recorded fallback, is not taken: it gives up the closed set the tests use.

**Placement**: promote (maintainer change) — `testprotocols.models.wan_edge`,
`testprotocols.models.cpe_gateway`; the unreleased changelog rows of `HostAttachment` and
`LanHost` are amended in place; the managed-router and L3-switch designs' origin lines get dated
deltas.

**Affected**: `RoutingRead`, `Router.get_routing_table`, `Bgp.get_learned_routes`
(`RouteEntry.origin`); `HostTable` (`LanHost.attachment`). From the reference corpus: the
drivers of 1 appliance family map `OMP`, of 1 router family `NHRP`, `ODR` and `LISP`; 3 of 5 CPE
families map at least one medium beyond Ethernet and Wi-Fi.

**Neutrality evidence**: OMP: Catalyst SD-WAN route tables print OMP as a route source, the protocol
of one vendor's overlay. NHRP, on-demand and LISP routes: IOS-XE route codes, printed in the `show
ip route` legend as "H - NHRP", "o - ODR" and "l - LISP", beside "m - OMP" ("Understand
Administrative Distance", Cisco technical note, Cisco,
<https://www.cisco.com/c/en/us/support/docs/ip/border-gateway-protocol-bgp/15986-admin-distance.html>,
updated 2026-07-20, read 2026-12-07); the same legend prints further codes (`a` application routes,
`n`, `Ni`, `No` and `Nd` translation routes, `G` and `g` NHRP registrations) for a later proposal
(Device checks, 6); on-demand routing is one vendor's protocol. Label-switched and multicast routes:
Junos OS names `ldp`, `mpls`, `rsvp`, `pim`, `msdp` and `dvmrp` as protocol keywords of `show route
protocol` ("show route protocol", Junos OS CLI Reference, Hewlett Packard Enterprise,
<https://networkingdocs.hpe.com/documentation/us/en/software/junos/cli-reference/topics/ref/command/show-route-protocol.html>,
no date shown, read 2026-12-07), but a command keyword is not the printed word, which the page's
empty sample output does not show; SR OS not recorded (not admitted). Media: FRITZ!OS powerline
hosts (HomePlug); prplOS and RDK-B the TR-181 host interface type,
`Device.Hosts.Host.{i}.InterfaceType`, "Type of physical interface through which this host is
connected.", enumerated as `Ethernet`, `G.hn`, `HPNA`, `HomePlug`, `MoCA`, `UPA`, `Wi-Fi` and
`Other`, with no USB value (USB appears in the older TR-098 host table only); IEEE 802.15.4 appears
as an interface object (`Device.Thread.Radio.{i}.`), not as a host interface type (Broadband Forum,
"TR-181 Issue 2 Amendment 22" CWMP data model,
<https://raw.githubusercontent.com/BroadbandForum/cwmp-data-models/master/tr-181-2-22-0-cwmp-full.xml>,
committed 2026-11-10, read 2026-12-07; the same list in Amendments 13 and 17, the parameter absent
in Amendment 11). OpenWrt and RouterOS publish no medium word (Wi-Fi from the wireless client list).
A host published without a medium among hosts that have one: the same data model's `Layer1Interface`
is empty "If either the layer 1 interface isn't known or the host isn't directly connected to this
device" (Broadband Forum, "TR-181 Issue 2 Amendment 22" CWMP data model,
<https://raw.githubusercontent.com/BroadbandForum/cwmp-data-models/master/tr-181-2-22-0-cwmp-full.xml>,
committed 2026-11-10, read 2026-12-07; the same list in Amendments 13 and 17, the parameter absent
in Amendment 11); that RDK-B leaves it empty for some hosts is not recorded.

**Migration**: old shape — a printed origin or medium with no member read `UNKNOWN`; new shape —
each recorded word has a member. *Added*: `RouteOrigin.OMP`, `NHRP`, `ODR`, `LISP`;
`HostAttachment.POWERLINE`, `MOCA`, `HPNA`, `G_HN`, `OTHER` (unreleased). *Changed*: the
docstring of `LanHost.attachment` (`None` per host, unreleased). *Breaking for driver authors*: a
driver maps the words its family prints. *Consumer action*: an exhaustive match of `RouteOrigin`
adds the cases.

**Verification**: read-only.

### P10 — capability protocol `ContentFiltering`: an action per URL pattern

**Item**: `P10`, capability protocol (`ContentFiltering`, released; two members added, two
deprecated) and model (`WebAction`, `UrlPattern`, `UrlPatternList`, `UrlMatch`, `UrlMatchKind`,
new).

**Need**: the released URL members hold two actions, allow and block lists. The reviewed families
hold more: a pattern may be monitored (allowed and logged as an alert); on one family an entry
of the URL list may give no verdict and leave the URL to the filters after the list; and on one
family's profile a pattern may be put behind a warning page the user may pass. What an allowed
pattern does against a category block differs too: on one family it is reachable whatever its
category, on another it is handed on to the category filter. URL patterns in lists the member does not own block its writes on one
family. How a pattern matches (the host alone, the domain and its subdomains, a substring, a
wildcard) differs by family and is stated nowhere; on one family it is a setting of each pattern,
which a driver now picks.

*How a test is misled today.* A capture-and-restore through `read_url_rules` / `set_url_rules`
drops a monitored pattern. "An allowed pattern is reachable" fails on a family whose allow entry
is still subject to its category's block. "Blocking `example.com` blocks `www.example.com`" holds on one family
and not on another.

**Proposed design**:
```python
class WebAction(StrEnum):            # request and result
    ALLOW = "allow"        # the list's verdict: not blocked by the URL list or by a category;
                           # not logged as an alert
    BLOCK = "block"        # the list's verdict: denied whatever its category's action
    ALERT = "alert"        # as ALLOW, and the visit is logged
    DEFER = "defer"        # no verdict: the filters after the list decide
    DEFER_LOGGED = "defer_logged"  # as DEFER, and the visit is logged

class UrlMatch(StrEnum):             # request and result: how one pattern matches
    EXACT_HOST = "exact_host"  # the URL's host equals the pattern's; a path in it is a prefix
    DOMAIN = "domain"          # the host equals the pattern's or is a subdomain of it; a path
                               # in the pattern is a prefix of the URL's path
    SUBSTRING = "substring"    # the URL contains the pattern
    WILDCARD = "wildcard"      # the URL matches the pattern, "*" standing for any characters

class UrlMatchKind(StrEnum):         # result tag on the list, fixed by the family
    PER_PATTERN = "per_pattern"  # each pattern carries its own UrlMatch, the caller's choice
    EXACT_HOST = "exact_host"    # the family matches every pattern this way
    DOMAIN = "domain"
    SUBSTRING = "substring"
    WILDCARD = "wildcard"
    UNSTATED = "unstated"        # the family does not state how a pattern matches

@dataclass(frozen=True)
class UrlPattern:
    pattern: str
    action: WebAction
    match: UrlMatch | None = None    # the pattern's own match; None = the family's fixed one

@dataclass(frozen=True)
class UrlPatternList:
    patterns: tuple[UrlPattern, ...]  # in evaluation order
    match_kind: UrlMatchKind


# ContentFiltering, new
def get_url_patterns(self) -> UrlPatternList: ...
def set_url_patterns(self, patterns: Sequence[UrlPattern]) -> None: ...   # takes the read's tuple

# ContentFiltering, released, deprecated
def set_url_rules(self, allowed: list[str], blocked: list[str]) -> None: ...
def read_url_rules(self) -> UrlRules: ...
```
*The action of a pattern.* `ALLOW`, `BLOCK` and `ALERT` are the URL list's own verdict, which a
category action does not change: `ALLOW` is not blocked by the URL list or by a category, whatever its category's action (the
released promise that allowed patterns take precedence over category blocks, kept), `BLOCK` is
denied whatever its category's action, and `ALERT` is as `ALLOW`, the visit logged. `DEFER` gives
no verdict for a matching URL: the filters after the list decide (its use is an exception carved
out of a broader entry of the same ordered list), and `DEFER_LOGGED` is as `DEFER`, the visit
logged. `ALERT` and `DEFER_LOGGED` are both logged and are two members because their verdicts
differ, not their logging: an `ALERT` pattern is reachable, a `DEFER_LOGGED` one is reachable only
if the filters after the list allow it. This is the precedence of each `WebAction` over a
category action on the same URL. A family reports the members it holds and refuses the others per
value (`NotSupportedError`; a family with allow and block lists only holds `ALLOW` and `BLOCK`). A
family whose documentation does not state whether its allow list overrides a category block
refuses `ALLOW` per value, and its read raises on a held allow entry ("Ambiguous object"), until
a device check settles it (Device checks, 5): the meaning is never guessed.

The families are named here by their URL lists: the two-stage family (an ordered list whose
allow entry hands the URL on to the category filter), the allow-list family (allowed and blocked
patterns matched by reduction, beside blocked categories), the regular-expression family
(allowed and blocked regular expressions), the custom-category family (patterns held as custom
URL categories) and the business-policy family (URL rules in a firewall list, below). The regular-expression
family states it in words; the allow-list family states an order in which a URL reaches
the categories only where no list entry matches, which is read as the statement (a device check
confirms it); the custom-category family states it for its profile; all three hold `ALLOW`. The
business-policy family's documentation read does not state it, so that family refuses `ALLOW`
until the device check.

*The two-stage family.* Its URL list is evaluated top-down, first match, before the category
filter. Its four entry actions map one to one: the exemption is `ALLOW`, block is `BLOCK`, allow
(which hands the URL on to the category filter) is `DEFER`, and monitor (allow, with a log) is
`DEFER_LOGGED`; it holds no `ALERT`, which is refused per value. The exemption also has a scope,
the inspections it skips. `ALLOW` is written as the exemption narrowed to the category filter
only: a wider exemption would switch off scanning no read shows, and a write never sets what its
read does not report ("Reads back"). A held exemption whose scope is wider, or whose scope the
read cannot state, has no `WebAction` value, so the read raises naming the entry ("Ambiguous
object"). The default scope is not documented, and two vendor texts disagree on whether the
exemption skips antivirus scanning, so an exemption held with no scope of its own is one whose
scope the read cannot state until a device check settles the default (Device checks, 5; Vendor
facts to confirm).

A pattern held under
an action the family has and `WebAction` does not name is not reported: the read's docstring says
so, the write leaves it alone, and a request that names its key is refused per value ("Read and
write reach"); a warning page the user may pass, and its password-gated variant, are such
actions. `WebAction` has no member for the warning page: the one family whose URL profile holds
it does not state that its appliance enforces it, so no driver could report the member (Vendor
facts to confirm), and the member is left to the proposal to follow (Out of scope); until then a
pattern under it is not reported and the URL read refuses on a unit that holds one (*Entries left
out*, below). `ALLOW` and `ALERT` differ by logging only: `ALERT` is logged as an alert, `ALLOW`
is not. A pattern under an action word the
driver does not recognise makes the read raise, naming the pattern: `WebAction` is passed and
returned, so it has no cannot-tell member (rule 2 of "The cannot-tell member"), and "Ambiguous
object" applies.

*The match of a pattern.* Where the family holds the match per pattern, it is the caller's choice,
asked per pattern: `UrlPattern.match` names it, the list reads `PER_PATTERN`, the read fills each
pattern's `match`, and a request whose pattern has `match` `None` is refused per value
(`NotSupportedError`, asking for the match), as is a `UrlMatch` the family does not hold. Where the
family fixes one match for every pattern, `match` is `None` on the read and the list's `match_kind`
names the fixed match, or `UNSTATED` where the family's documentation does not say how a pattern
matches (a family whose patterns are regular expressions, with what they are matched against not
stated, reads `UNSTATED`); a request whose pattern names a `match` is refused per value, since the
family fixes it. Where a pattern's match follows from its text (a pattern with a wildcard token
matches as a wildcard, a plain one as an exact host), the list reads `PER_PATTERN`, the read fills
each `match` from the text, and a request whose `match` disagrees with its text is refused per
value. Where a setting of the list decides how one type of pattern matches (subdomains included
or not), the read reports the match the setting gives, and a request that would need the setting
changed is refused per value: the member does not write it.
The driver never picks a match ("Nothing picked"). A pattern the device holds with a match the
family has and `UrlMatch` does not name is not reported, under "Read and write reach" as above. A
test that compares match results across families requires the same match on both.

*URL patterns.* The list is in evaluation order. A pattern's key is its text where the family
fixes the match, its text and match where the family holds the match per pattern, and, on a
family that can hold one text in several action lists, its action besides. Duplicates follow P7:
held ones are both reported and make every write of the list refused per value, and a request
holding two entries of one key is refused per value. A family that evaluates by action
precedence rather than by a held order (on the allow-list and regular-expression families an
allowed pattern wins over a blocked one; on the custom-category family the strictest action of
the patterns a URL matches applies, `BLOCK` before `ALERT` before `ALLOW`) reports the patterns in
that precedence, so that, as on an ordered family, the first reported pattern a URL matches gives
its verdict: the order `UrlPatternList.patterns` states is still the evaluation order, with no
field added. Patterns of one action have no order among them there; they are reported sorted by
key and compared as a set, and a request whose actions are in another precedence is refused per
value, so that `set(get())` sends no write and no write is reordered silently. The member manages the lists it owns. A pattern held in a list it does not
own is not reported, the read's docstring says so, and the write leaves it alone; where such a
list is evaluated before or among the member's own patterns, so that the reported order is not
the order the device evaluates, the read and the write refuse (`NotSupportedError`, naming the
list): the member cannot be right there (question 12, "One device list"). Named URL lists as
objects of their own are not proposed.

*One device list on the business-policy family.* There the URL patterns are rules of the edge's
outbound firewall rule list, matched by host name with an allow or a block action: the one rule
list per segment whose rules `L3Firewall` and `L7Firewall` also write (the family's
documentation states that list for address, port and application rules; that the URL rules sit
in it is Device checks, 5). The three members write one device list. Until the proposal to
follow (Out of scope), `set_url_patterns` there refuses per value a write whose patterns'
position relative to the firewall rules is not determined by the request ("Matched by key"),
naming the rule, as P4 does for exclusions and steering rules. Each member owns its rules by a
name mark the driver writes, which the member docstrings state under "Read and write reach"
(ownership by a mark the driver writes): a rule without the URL members' mark is a firewall
rule, which the URL members neither report nor write, and a rule with it is not reported by
`L3Firewall` or `L7Firewall`. Where the family's rule names cannot carry the mark (a name the
device does not keep, or two rules holding one marked name), the URL read and write refuse
(`NotSupportedError`, naming the rule). The firewall members change with it on that family:
`L3Firewall.get_outbound_rules` / `set_outbound_rules` and `L7Firewall.get_rules` / `set_rules`
leave out of their reads the rules carrying the URL members' mark, and their writes leave those
rules alone; each write refuses per value, naming the rule, a request whose rules' position
relative to a held marked URL rule is not determined by the request ("Matched by key"; question
12, *One device list*); and where the family's rule names cannot carry the mark, they refuse as
the URL members do (`NotSupportedError`, naming the rule). Their docstrings state both.

*Entries left out.* A pattern under an action `WebAction` does not name, a pattern held with a
match `UrlMatch` does not name, and a pattern held in a list the member does not own are left out
under "Read and write reach", and the read's docstring names them. Question 12's *Partial reads*
asks that the caller can also see that entries were left out, and why. That is the read of
left-out entries of the proposal to follow (Out of scope). Until that read covers
`ContentFiltering`, `get_url_patterns` refuses (`NotSupportedError`, naming the entries and why)
on a unit where it would leave an entry out, so that the read does not look complete when it is
not (Open points, 11).

*Failure outcome.* `set_url_patterns`, which a family may realise in more than one device step,
states in its docstring: a write rejected at any step raises naming the step, the driver puts
nothing back, and the state is the as-found one where the family commits atomically, otherwise the
steps applied before the rejection.

*The released members.* `set_blocked_categories` and `get_blocked_categories` stay as released,
not deprecated and not changed: the category actions are the proposal to follow's (Out of scope).
*One device list* with them: the entries are disjoint on every family (a category member reads
and writes the family's predefined categories through `ContentCategory`, a URL member its
patterns, and on the family that holds URL patterns as custom URL categories a custom category
has no `ContentCategory` counterpart); the object holding them is shared where the evidence says
so, and there each pair writes only its own entries and leaves the other's as held ("Read and
write reach"). Per family: on the allow-list family, the
patterns and the blocked categories are fields of one content-filtering settings object; on the
custom-category family, the custom URL categories and the predefined categories' actions are
entries of one URL filtering profile; on the two-stage family, the URL list is a table of its
own; on the regular-expression family and the business-policy family, which object holds the
categories beside the URL entries is a device check (Device checks, 5). Evaluation between them
is the precedence each `WebAction` states above.

During the period, `read_url_rules` reports the `ALLOW` and `BLOCK` patterns, and refuses
(`NotSupportedError`, naming the pattern) where one text is held with two matches, and the
already deprecated `get_url_rules` follows it; `set_url_rules` replaces them and leaves the
patterns under other actions alone. On the two-stage family its allowed patterns are written and
read as `ALLOW`, the narrowed exemption, so it is not refused there, and a unit it populates reads
back. It keeps its released promise that *allowed* takes precedence over *blocked* and over
category blocks: a category block is not "a block" in that sentence, since `ALLOW` holds against
it by its meaning. On a family that evaluates in order, the allowed patterns are written before the
blocked ones. On the custom-category family, where the strictest action applies among the
patterns a URL matches, a blocked pattern can win over an allowed one; the promise is never kept
falsely, and the refusal is the smallest the driver can decide from the request: `set_url_rules`
accepts a request where no blocked pattern can match a URL an allowed pattern matches, and refuses
it per value (`NotSupportedError`, naming the two patterns) where one can, or where the driver
cannot show that the two are disjoint. The test is conservative, and the driver's docstring
states it. A family where a block can win and no such test exists would refuse every request
whose *allowed* list is not empty; none of the five appliance families is such a family
(on the allow-list and regular-expression families an allowed pattern wins, and on the ordered
families the allowed patterns are written first). On a family whose documentation does not
state that its allow list overrides a category block, the released member keeps its released
behaviour, as it already promises the precedence there, and the device check is recorded (Device
checks, 5), not a new refusal; the new pair refuses `ALLOW` there as above. The released record holds no match: on a family that
holds the match per pattern, an existing pattern keeps its match, and a new one takes the match
the family documents as its default, or is refused per value where it documents none ("Reads
back"; "Read and write reach").

*Checks.* Question 12, *One meaning*: each pattern carries one action; no member reads two actions
as one, and `ALLOW` has one meaning against category blocks on every family that holds it.
*Values carry their meaning*: each `WebAction` states the list's verdict and its precedence over a
category action; a verdict of the list and its absence are different members, and logging is
not what separates `ALERT` from `DEFER_LOGGED`. *Ask or tag*: the action is asked; the match is asked per pattern where the family holds it
per pattern, and tagged on the list where the family fixes it; no driver picks it. *Identity*: a
pattern's key includes its match where the match is the caller's, and its action where one text
can sit in two action lists; duplicates follow P7. *Partial reads*: the entries left out are named
in the docstring, and the read refuses on a unit where the caller could not see them (above). *One
device list*: an order the member cannot state is refused; on the business-policy family the
firewall list the URL and firewall members share is named, with its interim refusal and the
ownership mark (above). Driver-facing rules: "Matched by key"
(the patterns), "Read and write reach" (the mark; the shared settings objects), "Nothing picked"
(the match), "Reads back" (a new pattern's match; the exemption's scope), "Ambiguous object" (an
unrecognised action word; an exemption of another scope; an allow entry whose meaning is not
documented). Question 8: the write's paired read shows its effect, and
the failure outcome is stated (above). Question 7: `DEFER` and `DEFER_LOGGED` rest on one family, the
two-stage family; they are admitted so that an existing member, the released allow list, has one
meaning there (its allow entry is not `ALLOW`). `ALERT` also rests on one family, the
custom-category family, whose alert is the list's verdict with a log; it is admitted so that a
capture-and-restore of that family's URL list keeps a monitored pattern, which the released
members drop (the Need), and no existing member can state it. Question 10: two members, two records, three
enums, `WebAction` of five members; `WebAction` and `UrlMatch` have no `OTHER`. Question 11, *Orthogonal*: the released URL members
are deprecated so that the URL patterns have one writer.

**Mechanism**: extend
Two members on the released protocol that owns web filtering (rung 5, stubs as the migration
line), and the two released URL members deprecated beside them: the two writers of one setting
would otherwise overlap (question 11, Orthogonal). A defaulted field on `UrlRules` could not carry
an action per pattern. The request side of the match is `UrlMatch` and the result tag is
`UrlMatchKind`, two enums, since `UNSTATED` and `PER_PATTERN` are values only a device reports
(question 12, Ask or tag).

**Placement**: promote (maintainer change) — `testprotocols.content_filtering`; the records in
`testprotocols.models.sdwan_appliance`; the docstrings of `testprotocols.l3_firewall`
(`get_outbound_rules`, `set_outbound_rules`) and `testprotocols.l7_firewall` (`get_rules`,
`set_rules`): the mark and the refusals; rows in `DEPRECATIONS.md`.

**Affected**: `ContentFiltering`, composed by `SdwanApplianceDevice` (released); on the
business-policy family, `L3Firewall`'s outbound pair and `L7Firewall` (released). *Breaking for
driver authors*: two members, or stubs raising `NotSupportedError`; on the business-policy family
the firewall members leave the marked URL rules out of their reads and writes and add the two
refusals. From the reference corpus:
the URL pattern pair is implementable on 5 of 5 appliance families, on one as rules of a
firewall list two other members write, above the appliance core threshold of 3 of 5, so it is core, and every reference driver implements
it, or refuses with its cited source, before the `feat:` PR merges. `BLOCK` on 5 of 5; `ALLOW` on
4 of 5, the fifth refusing it until a device check (there the released `set_url_rules` keeps its
released behaviour, and `get_url_patterns` raises on a unit holding an allow entry); `ALERT` on 1;
`DEFER` and `DEFER_LOGGED` on 1, the two-stage family, where the released allowed patterns are
written and read as the narrowed exemption, `ALLOW`. On the custom-category family the released
`set_url_rules` refuses per value a request whose allowed and blocked patterns can match one URL,
or that the driver cannot show disjoint (the strictest action applies there). URL actions beyond allow and
block on 2 of 5; a match per pattern on 2 of 5 (on one by the pattern's text), a fixed match stated
on 1, `UNSTATED` on 2 until a device check (on one, regular expressions; on the other, a host-name
match whose subdomains are not stated).

**Neutrality evidence**: actions: Prisma SD-WAN: its branch
security uses the URL Filtering profile of the vendor's firewall platform, managed in a global
scope ("Configure Security Profile Groups for Branch Security", Prisma SD-WAN Administration, Palo Alto Networks, <https://docs.paloaltonetworks.com/prisma-sd-wan/administration/prisma-sd-wan-stacked-security-policies/advanced-security-services>, updated 2026-11-18, read 2026-12-07); that profile's site-access actions are alert, allow, block, continue,
override and none, a sixth: "override: The user will see a response page indicating that a
password is required to allow access to websites", and "The none action only applies to custom
URL categories." ("URL Filtering Profiles", Advanced URL Filtering Administration, Palo Alto Networks, <https://docs.paloaltonetworks.com/advanced-url-filtering/administration/url-filtering-basics/url-filtering-profiles>, updated 2026-09-02, read 2026-12-07); continue and override not reported; whether the SD-WAN appliance enforces
continue and override is not stated. Precedence: a custom URL category's action takes precedence
over a predefined category's, and of several custom categories a URL matches the strictest action
applies ("URL Categories", Advanced URL Filtering Administration, Palo Alto Networks, <https://docs.paloaltonetworks.com/advanced-url-filtering/administration/url-filtering-basics/url-categories>, updated 2026-09-02, read 2026-12-07); that this
holds on the SD-WAN appliance is a device check, the appliance using that profile (the branch
security page above): `ALLOW`, `ALERT` and `BLOCK` held. The cited text says of none only that it
"only applies to custom URL categories", not that the URL falls through to its predefined
category, so it is not read as `DEFER`: a custom category the profile names under none is not an
entry of the URL list, and is not a left-out entry either. URL pattern actions: FortiGate URL filter
entries exempt, block, allow ("Allow matches (no log)") and monitor ("Allow matches (with log)"),
mapped `ALLOW`, `BLOCK`, `DEFER` and `DEFER_LOGGED` ("config webfilter urlfilter", FortiOS 7.6.5 CLI Reference, Fortinet, <https://docs.fortinet.com/document/fortigate/7.6.5/cli-reference/333203621/config-webfilter-urlfilter>, read 2026-12-07); allow "will permit the firewall to
continue scanning against FortiGuard Web Filter", so a category can still block it ("Technical Tip: The difference between 'Allow' and 'Exempt' in the Web Filter URL filter", Fortinet Community knowledge base, Fortinet, <https://community.fortinet.com/fortigate-3/technical-tip-the-difference-between-allow-and-exempt-in-the-web-filter-url-filter-138006>, 2023-06-22, read 2026-12-07); the list is evaluated top-down, first match, before the FortiGuard categories
("Technical Tip: Using a static URL filter feature to allow/block web sites", Fortinet Community knowledge base, Fortinet, <https://community.fortinet.com/t5/FortiGate/Technical-Tip-Using-a-static-URL-filter-feature-to-allow-block/ta-p/193086>, 2019-08-12, read 2026-12-07); the exemption's scope is set per entry from av,
web-content, activex-java-cookie, dlp, fortiguard, range-block, pass, antiphish and all, the GUI
exempting from all, the default not stated, and the guide and the knowledge-base article disagree
on whether antivirus is skipped ("Static URL filter", FortiGate / FortiOS 7.4.5 Administration Guide, Fortinet, <https://docs.fortinet.com/document/fortigate/7.4.5/administration-guide/371670/static-url-filter>, no date shown, read 2026-12-07). Meraki MX allowed and blocked patterns, "The allow list always
takes precedence over the blocklist", and "If there is no match, the request is subject to the
category filtering settings", so a matched allowed pattern does not reach the categories (an
inference from the stated order; a device check confirms it) ("Content Filtering", Cisco Meraki Documentation, Cisco Meraki, <https://documentation.meraki.com/SASE_and_SD-WAN/MX/Operate_and_Maintain/Content_Filtering_and_Threat_Protection/Content_Filtering>, no date shown, read 2026-12-07); the patterns and the blocked categories are fields of one settings object, `allowedUrlPatterns`, `blockedUrlPatterns` and `blockedUrlCategories` of `PUT /networks/{networkId}/appliance/contentFiltering` (Meraki Dashboard API OpenAPI document, Cisco Meraki, <https://raw.githubusercontent.com/meraki/openapi/master/openapi/spec3.json>, version 1.77.0, read 2026-12-07); Prisma SD-WAN holds URL patterns as custom URL
categories, each taking a category action ("URL Filtering Profiles", Advanced URL Filtering Administration, Palo Alto Networks, <https://docs.paloaltonetworks.com/advanced-url-filtering/administration/url-filtering-basics/url-filtering-profiles>, updated 2026-09-02, read 2026-12-07); Catalyst SD-WAN an allowed and a blocked
list, "If the same item is configured under both the allowed and blocked lists, the traffic is
allowed.", and "URLs that are allowed are not subjected to any category-based filtering (even if
they are configured)." ("URL Filtering", Cisco Catalyst SD-WAN Security Configuration Guide, Cisco IOS XE Catalyst SD-WAN Release 17.x, Cisco, <https://www.cisco.com/c/en/us/td/docs/routers/sdwan/configuration/security/ios-xe-17/security-book-xe/url-filtering.html>, updated 2026-01-12, read 2026-12-07); VeloCloud rules of the outbound firewall list, whose actions are P11's evidence (allow, drop,
reject, skip) ("Configure Firewall Rule", "VMware SD-WAN Administration Guide", VMware SD-WAN 3.4, VMware by Broadcom, <https://techdocs.broadcom.com/content/dam/broadcom/techdocs/us/en/dita/sde/velocloud-sase/velocloud-legacy-pdfs/user-guides-legacy/VMware-SD-WAN-Administration-Guide_3.4.pdf>, no date printed, read 2026-12-07: "The firewall uses the parameters such as source IP address/port, destination IP address/port, applications, application categories, and DSCP tags to create firewall rules."; that guide predates URL filtering, so that URL rules sit in the list is a device check), rules carrying a name whose uniqueness the documentation does not state (P7's evidence); whether
an allow rule overrides a category block is not found in the documentation read. Match: FortiGate a type per entry, "Filter type
(simple, regex, or wildcard).", `PER_PATTERN`, with the list's `include-subdomains`, "Enable/disable
matching subdomains. Applies only to simple type (default = enable).", deciding whether a simple
entry matches as `DOMAIN` or `EXACT_HOST`; regular-expression entries not reported ("config webfilter urlfilter", FortiOS 7.6.5 CLI Reference, Fortinet, <https://docs.fortinet.com/document/fortigate/7.6.5/cli-reference/333203621/config-webfilter-urlfilter>, read 2026-12-07).
Meraki MX a reduction match, `DOMAIN` with a path prefix: "The MX removes subdomains from left to
right", and "The MX removes pieces of the directory structure one level at a time" ("Content Filtering", Cisco Meraki Documentation, Cisco Meraki, <https://documentation.meraki.com/SASE_and_SD-WAN/MX/Operate_and_Maintain/Content_Filtering_and_Threat_Protection/Content_Filtering>, no date shown, read 2026-12-07).
Prisma SD-WAN by the pattern's text, `PER_PATTERN`: "In non-wildcard domain entries, the trailing
slash limits matches to the given domain and its subdirectories" (`EXACT_HOST`), and for
`*.example.com` "a URL must include at least one subdomain and end with the root domain"
(`WILDCARD`; the `^` token not modelled) ("Guidelines for URL Category Exceptions", Advanced URL Filtering Administration, Palo Alto Networks, <https://docs.paloaltonetworks.com/advanced-url-filtering/administration/configuring-url-filtering/url-category-exceptions/guidelines-for-url-category-exceptions>, updated 2026-09-02, read 2026-12-07). Catalyst SD-WAN regular expressions, "The
allowed list/blocked list pattern supports only regex pattern", what a pattern is matched against
not stated (`UNSTATED`; "URL Filtering", Cisco Catalyst SD-WAN Security Configuration Guide, Cisco IOS XE Catalyst SD-WAN Release 17.x, Cisco, <https://www.cisco.com/c/en/us/td/docs/routers/sdwan/configuration/security/ios-xe-17/security-book-xe/url-filtering.html>, updated 2026-01-12, read 2026-12-07). VeloCloud a host-name match (to be confirmed by the
family's driver with its source), whether a subdomain matches not stated (`UNSTATED` until a
device check).

**Migration**: old shape — two actions, the others invisible, the match unstated or picked; new
shape — an action per pattern, and the match asked or tagged. *Added*: `WebAction`, `UrlMatch`,
`UrlMatchKind`, `UrlPattern`, `UrlPatternList`, `ContentFiltering.get_url_patterns`,
`set_url_patterns`. *Deprecated*, register rows:

| item | replacement | kind |
| --- | --- | --- |
| `testprotocols.content_filtering:ContentFiltering.set_url_rules` | `set_url_patterns` | member |
| `testprotocols.content_filtering:ContentFiltering.read_url_rules` | `get_url_patterns` | member |

*Changed*: "**member** `testprotocols.content_filtering:ContentFiltering.set_url_rules`,
`read_url_rules`, `get_url_rules` — the released URL members act on the `ALLOW` and `BLOCK`
patterns only and leave other actions alone; `set_url_rules` writes allowed patterns before
blocked ones on an ordered family, writes them as the exemption narrowed to the category filter
on the family whose allow entry defers to it, and on the custom-category family, where the
strictest action applies, is refused per value (naming the two patterns) where a blocked pattern
can match a URL an allowed pattern matches or the driver cannot show they are disjoint;
`read_url_rules` and `get_url_rules` refuse where one text is held with two
matches. Migration: move to the URL pattern pair." "**member**
`testprotocols.l3_firewall:L3Firewall.get_outbound_rules`, `set_outbound_rules`,
`testprotocols.l7_firewall:L7Firewall.get_rules`, `set_rules` — on a family whose URL rules sit in
the firewall list, a rule carrying the URL members' mark is neither reported nor written; a
request whose rules' position relative to a held marked URL rule is not determined by the
request, and every request where the family's rule names cannot carry the mark, is refused per
value, naming the rule. Migration: read and write URL rules through `ContentFiltering`; give each
firewall rule a position the request determines." *Breaking for driver authors*: "**member**
`testprotocols.l3_firewall:L3Firewall.get_outbound_rules`, `set_outbound_rules`,
`testprotocols.l7_firewall:L7Firewall.get_rules`, `set_rules` — on that family the driver leaves out the marked URL rules and adds the refusals. Migration: apply
the URL members' mark in the four members." *Consumer action*: a restore reads
`get_url_patterns` and writes it back (`set_url_patterns` takes the list's `patterns`); a test on
a family that holds the match per pattern names it; a test that means "the filters after the list
decide" passes `DEFER` where the family holds it; on the custom-category family a test keeps its
allowed and blocked patterns disjoint; on the two-stage family, a unit whose allowed patterns an
earlier driver wrote as exemptions of a wider scope, which the new read raises on, is rewritten
through the URL pair after upgrading (`set_url_patterns` with the patterns as `ALLOW`).

**Verification**: `get_url_patterns` is the paired read; the filtering is observed by an HTTP
fetch through the unit.

### P11 — model: `REJECT`, malware detection, the shaping priority level, traffic logging; a write sets only what its read reports back

**Item**: `P11`, model (`RuleAction`, `MalwareMode`, `ShapingRule`, `L3Rule`, `ReservedRange`,
`DhcpReservation`, released; `TrafficLogging`, new), operation
(`testoperations.segmentation.build_deny_rule` and `find_matching_deny`, released) and the
docstrings that contradict the driver-facing rule "Reads back".

**Need**: in each case below two device settings read as one public value, so a write of the read
value changes the device, or a write accepts a value its read cannot report back.

- A rule that discards traffic and one that is itself set to answer the sender (a TCP reset, an
  ICMP unreachable) both read `RuleAction.DENY`, in the firewall rules and in the access-list rules
  that reuse the enum.
- Anti-malware that detects and logs, and anti-malware that blocks, both read
  `MalwareMode.ENABLED`.
- A family with more shaping priority levels than `LOW`, `NORMAL`, `HIGH` reads two of its levels
  as one.
- A rule that logs every session and one that logs only the sessions a security function acted
  on both read `syslog_enabled=True`.
- A DHCP range label written to a family that holds none, or a reservation name left empty on a
  family that requires one, is supplied, dropped or derived by the driver, and does not read back.

*How a test is misled today.* A capture-and-restore of the firewall turns every reject rule into
a plain discard; a restore of the malware mode turns monitoring into blocking.

**Proposed design**:
```python
class RuleAction(StrEnum):
    ALLOW = "allow"
    DENY = "deny"        # the rule discards the traffic (after the period: and is not set to answer)
    REJECT = "reject"    # new: the rule discards the traffic and is itself set to answer the sender

class MalwareMode(StrEnum):
    DISABLED = "disabled"
    ENABLED = "enabled"      # narrowed after the period: detects and blocks
    DETECTION = "detection"  # new: detects and logs, does not block

class TrafficLogging(StrEnum):
    OFF = "off"
    SECURITY_EVENTS = "security_events"  # only sessions a security function acted on
    ALL = "all"

@dataclass
class ShapingRule:                     # released fields unchanged; one defaulted keyword field
    ...
    priority_level: int | None = field(default=None, kw_only=True)   # new

@dataclass
class L3Rule:                          # released fields unchanged; one defaulted keyword field
    ...
    syslog_enabled: bool = False       # deprecated: use traffic_logging
    traffic_logging: TrafficLogging | None = field(default=None, kw_only=True)   # new

# after the period: syslog_enabled gone; traffic_logging: TrafficLogging =
#     field(default=TrafficLogging.OFF, kw_only=True)
```
- `RuleAction` states what the rule says. `DENY`: the rule discards the traffic. `REJECT`: the
  rule itself is configured to answer the sender, with whichever answer the device's reject
  sends (an ICMP unreachable, a TCP reset); the form of the answer is not modelled. Whether the
  device answers a discard because of an interface or device-wide setting is outside the rule
  record: these members neither read nor write it, and `RuleAction`'s docstring says so. `DENY`
  makes no claim that a discard goes unanswered. Per family: a family whose rules have one
  discarding action and no option to answer reports `DENY` and refuses `REJECT` per value; a
  family with a separate reject action, or whose deny carries an explicit option to answer,
  reports `REJECT` for a rule with that action or that option set, and `DENY` for the others. The
  same holds in an access-list rule (`SwitchAclRule`): an interface's unreachables setting is
  outside the record. `REJECT` has the meaning `FirewallRuleAction.REJECT` already has on the
  packet-filter record (the rule answers the sender). The two enums stay separate:
  `FirewallRuleAction` serves the per-chain host rules and also holds `LOG` and `ALERT`, which
  are not actions of these rule lists; one vocabulary for both is not proposed here.
- `MalwareMode`, after the period: a family with an on/off switch only holds `ENABLED` and
  refuses `DETECTION` per value; a family whose only "on" monitors reads `DETECTION` and refuses
  `ENABLED`. A family that sets the mode per protocol reads the mode its protocols share; where
  they differ, the configuration has no one mode, and under "Ambiguous object" the read raises,
  naming the protocols (`MalwareMode` has no cannot-tell member); a write sets every protocol the
  family scans to the requested mode.
- *The period* (the `UplinkState.STANDBY` treatment of the merged proposal): the narrowed meanings
  of `DENY` and `ENABLED` take effect at the end of the deprecation period of the released meanings,
  not at once. It is needed for `DENY` because a released driver of a family whose rule can be set
  to answer (a reject action, a deny with an option to answer) had no other blocking value and
  reported such a rule as `DENY`. During the period a driver not yet updated may still report
  `DENY` with its released meaning (the rule blocks, whether or not it is set to answer) and
  `ENABLED` with its released meaning (anti-malware is on, whether it blocks or only detects), and
  writes either as it did. An updated driver reports `REJECT` and `DETECTION` where its family's
  form is those and accepts them on a write; on a family that holds both forms it writes `DENY` as
  the discard and `ENABLED` as blocking, the narrowed meanings, never a pick between the two
  ("Nothing picked"), and on a family with one blocking form or one "on" it writes that form.
  After the period `DENY` and `ENABLED` have the narrowed meanings only. The narrowing is recorded
  on the row of each field that carries the enum (kind `field`), as `STANDBY`'s was:
  `L3Rule.action`, `L7Rule.action`, `SwitchAclRule.action` and `MalwareConfig.mode`, with the
  parameter `ThreatPrevention.set_malware(mode)`.
- `ShapingRule.priority_level`: the device's own priority value on the family's documented scale,
  which the driver's docstring states. On a read it is set where the family has more levels than
  the three neutral ones, and `None` where its levels are those three; `priority` reads the neutral
  level the family documents for the value. `priority` has no value for "none documented" and
  `ShapingPriority` no cannot-tell member, so a rule whose device value has no documented neutral
  level cannot be stated: the read raises naming the rule ("Ambiguous object"), never reporting a
  picked level. On a write, a given `priority_level` is written as given; it is refused per value
  (`NotSupportedError`, another family accepting the combination) where the family documents no
  neutral level for it, or where `priority` is not that level. With `None`, `priority` is written,
  and refused per value where the family maps the neutral level to more than one of its values
  ("Nothing picked"). `set(get())` is then exact. `priority_level` is an `int`, the device's
  own number; a family whose levels are words, not numbers, refuses a given `priority_level` per
  value and raises on a read of a rule whose level it cannot state, until a proposal that would
  retype the field to the device's word (`str`); this item does not retype it (Device checks, 4).
- `L3Rule.traffic_logging`: the typed form beside the released `syslog_enabled`, by the
  text/typed pair pattern (widen, then narrow): an updated driver fills both on a read
  (`syslog_enabled` is `traffic_logging is not OFF`). On a write it takes `traffic_logging` when
  filled; with it `None`, `syslog_enabled=False` writes `OFF`, and on a family that holds more
  than one logging level a rule with `traffic_logging` `None` and `syslog_enabled=True` is refused
  per value, naming the rule and asking for `traffic_logging`; on a family with one level, `True`
  writes it. A family without the security-only setting refuses `SECURITY_EVENTS` per value.
  `testoperations.pairs` gains `l3_rule_traffic_logging(rule: L3Rule) -> TrafficLogging | None`:
  `traffic_logging` when filled; else `OFF` where `syslog_enabled` is `False`; else `None`, which
  means "the record states only that the rule logs": the released `True` also covered
  security-only logging, so the reader never reads it as `ALL`. After the period, by rule C3 of
  `docs/architecture/precise-types-design.md` (a text field with a released default), the typed
  field defaults to the typed form of that default: `traffic_logging: TrafficLogging =
  TrafficLogging.OFF`, `syslog_enabled`'s released `False`.
- An unrecognised logging or action word makes the read raise, naming the rule ("Unrecognised
  word": `TrafficLogging` and `RuleAction` have no `UNKNOWN` member), as P10 does for `WebAction`.
- `ReservedRange.comment`: "a family that holds no label refuses a non-empty comment per value;
  a family whose plane requires a label refuses an empty one per value", replacing "a driver
  whose management plane requires a label supplies or enforces one at its own boundary".
  `DhcpReservation.name`: "a family that requires a name refuses an empty one per value; a family
  that holds none refuses a non-empty one per value".
- The driver-facing rule "Reads back" (`docs/archetypes/README.md`) states the write rule: a
  value the write cannot make read back is refused per value, never dropped, rounded or
  substituted, and a parameter the paired read does not report is carried on an existing
  object and takes the device's own default on a new one ("Read and write reach"). The
  records above cite it; the docstrings below contradict it and are amended. A `None` that a
  released field's docstring defines, on a write, as a default the driver states
  (`VlanConfig.interface`, `StormControlConfig.unit`) is that field's stated meaning and is not
  changed by this item; under question 12 such a default in a released member is a note, for a
  later proposal under *Ask or tag*.

*The docstrings that contradict "Reads back"*, each amended (old → new):

| Docstring | Released in 0.13.0 | Old | New |
| --- | --- | --- | --- |
| `L3Rule` | yes | "Products whose firewall logging is only list- or segment-scoped approximate it in the driver (enable scoped logging when any rule requests it) — an accepted, documented approximation, not a contract violation." | "A family whose logging is set per list or per segment, not per rule, writes a request whose rules agree on the logging level as that list's setting, and reads each rule with it; a request whose rules differ is refused per value, naming the rules." |
| `ShapingRule`, `UplinkSelectionRule`, `QosRule` | no (0.14.0 text) | "Where the plane stores no rule name, a written *name* is dropped, the driver states the loss, and the read names each rule by its position." | "Where the plane stores no rule name, the read reports `name` `""`, and a write refuses a non-empty *name* per value." |
| `ShapingRule` | no (0.14.0 text) | "A `bandwidth_limit_kbps` the family cannot express is refused per value, or written in the nearest form the family has with the loss stated" | "A `bandwidth_limit_kbps` the family cannot express is refused per value" |
| `LinkAggregationGroup` | no (0.14.0 text) | "A family whose plane assigns the group id and holds no name creates the group under the assigned id and states the loss of the name." | "After the period of `name`'s released reading, a family whose groups hold no description reads `name` `""` and refuses a non-empty one per value." (P7 gives the record its key and the period.) |
| `OneToOneNatRule` | no (0.14.0 text) | "A family whose plane requires an allowance on every rule writes the widest one for an empty list and reads that rule back with that widest allowance, not as an empty list, so a test sees that inbound traffic is admitted; the driver states the loss." | "A family whose plane requires an allowance on every rule refuses an empty list per value." |
| `FirstHopSecurity.set_dhcp_snooping`, `set_dai` | no (0.14.0 text) | "where the plane has no switch-wide form, the driver applies `GLOBAL` to every VLAN and states the loss." | "where the plane has no switch-wide form, `GLOBAL` is refused per value." |
| `ReservedRange` | yes | "a driver whose management plane requires a label supplies or enforces one at its own boundary, never through this model." | the two refusals above |

The `FirstHopSecurity` refusal rests on *One meaning*: `GLOBAL` is switch-wide, the VLANs created
later included, and applying it to every VLAN held now is another setting; the two members have
no paired read (UM-P7). P3 no longer reads an entry written with `advertise=False` as absent, so
it agrees with "Reads back".

*The operations.* `testoperations.segmentation.build_deny_rule` builds a `RuleAction.DENY` rule
with the caller's `syslog_enabled` (released default `True`), and `find_matching_deny` finds a
rule whose action is `DENY`:
```python
# testoperations.segmentation, during the period
def build_deny_rule(
    *, scope: DenyScope | str, proto: RuleProtocol | str, source_subnet: str, source_host: str,
    dest_subnet: str, dest_host: str, comment: str = "",
    syslog_enabled: bool | None = None,              # deprecated: use traffic_logging
    traffic_logging: TrafficLogging | None = None,   # new
    action: RuleAction = <omitted>,                  # new: DENY or REJECT
) -> L3Rule: ...
def find_matching_deny(
    rules: Sequence[L3Rule], *, protocol: RuleProtocol, src_cidr: str, dst_cidr: str,
    action: RuleAction = <omitted>,                  # new: DENY or REJECT
) -> L3Rule | None: ...
# <omitted>: a private sentinel of testoperations; omitted, action is DENY and the call warns

# after the period: traffic_logging: TrafficLogging and action: RuleAction required,
# syslog_enabled gone
```
`action` takes `DENY` or `REJECT` (`ALLOW` is a caller error, `ValueError`), so the caller names
the blocking form its family holds; `find_matching_deny` returns the rule whose action equals it.
It is typed `RuleAction`, the type of `L3Rule.action` it fills and compares, rather than a second
enum of two of its members. Omitted, it is `DENY`, which builds and finds the released rule, and
the call warns (`DeprecationWarning`, at the caller), since `action` becomes required at the end
of the period. `build_deny_rule` takes the logging from the caller: `traffic_logging` when given;
else `syslog_enabled` when given, which warns and gives `ALL` for `True` and `OFF` for `False`;
with neither, `ALL`, as the released default `True` built, and the call warns, since
`traffic_logging` becomes required; both given raise `ValueError`. It fills both forms of the rule (`syslog_enabled` is
`traffic_logging is not OFF`), so a driver not yet updated reads the released field.

*Checks.* Question 12, *Values carry their meaning*: `DENY` and `REJECT`, `ENABLED` and
`DETECTION`, the logging levels and the device's priority value each read as one device setting
after the period, the period states which meaning a driver may still report and which form an
updated driver writes, and the pair reader's `None` is "logs, level not stated", never `ALL`.
*Ask or tag*: each is the caller's choice and is asked; the operations take the blocking form and
the logging from the caller. The operation checks on `build_deny_rule` and `find_matching_deny`:
*Cannot-tell values*, they read no tagged value, and `find_matching_deny` compares the action
exactly; *The caller's choice*, `action` and the logging are the caller's and pass into the rule;
*No mixed figures*, none. Driver-facing rules: "Reads back" (the refusals and the docstrings
amended), "Nothing picked" (a neutral level that maps to several device values is refused; no pick
between two blocking forms; no logging level picked for `syslog_enabled=True`) and "Ambiguous object" (a priority with no documented neutral level;
malware modes that differ by protocol).
Question 10: added members and the device's own number rather than a member per vendor level; no
raw-word companion. Question 11, *Orthogonal*: `syslog_enabled` and `traffic_logging` are one
setting, the field deprecated with its reader.

**Mechanism**: extend
Added members on released enums, with the narrowed meanings of `DENY` and `ENABLED` taking effect
after a deprecation period of the released meanings (the `STANDBY` precedent), two keyword fields
with defaults on released records, a deprecated released field with its typed successor, a
keywords added to two released operations with one released keyword deprecated, and narrowed
docstrings. A raw-word companion field
beside each enum would be the `OTHER` question 10 rejects; a member per vendor level would
enumerate an open vocabulary, which the device's own number avoids.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`,
`testprotocols.models.switch`, `testprotocols.models.switch_routing` (the docstrings above),
`testprotocols.first_hop_security`; `testoperations.pairs` (the reader),
`testoperations.segmentation` (the two operations); rows in `DEPRECATIONS.md`.

**Affected**: `L3Firewall`, `L7Firewall` (`RuleAction`, `L3Rule`), `SwitchAcl` (released) and
`AccessLists` (new in 0.14.0), which reuse `RuleAction` through `SwitchAclRule` on the 8
managed-router families and the 9 switch groups, `ThreatPrevention` (`MalwareMode`),
`TrafficShaping` (`ShapingRule`), `SdwanPolicyManager` (`UplinkSelectionRule`), `SwitchQos`
(`QosRule`), `NatRules` (`OneToOneNatRule`), `LinkAggregation`, `FirstHopSecurity`,
`ApplianceVlans` and `InterfaceDhcp` (the DHCP records), on the appliance, router and switch
archetypes that compose them; `testoperations.segmentation.build_deny_rule` and
`find_matching_deny`. From the reference corpus: a reject form on 2 of 5 appliance families, a
detect-only malware mode on 1, a security-only logging setting on 1, more than three shaping
levels on a count the device check gives (Device checks, 4). From the recorded sources, a rule
set to answer on 3 of 5 appliance families (a reject action on 2, a deny with an option to answer
on 1), and a separate reject action on 2 of the 8 router families, none on 2, 4 not recorded.

**Neutrality evidence**: the appliance families. VeloCloud: allow, drop, reject and skip;
"Drop - Drops the data packets silently without sending any notification to the source.",
"Reject - Drops the packets and notifies the source by sending an explicit reset message.", and
"Skip - Skips the rule during lookups and processes the next rule.", which is not an action of
`RuleAction` ("VMware SD-WAN Administration Guide", VMware SD-WAN 3.4, VMware by Broadcom, <https://techdocs.broadcom.com/content/dam/broadcom/techdocs/us/en/dita/sde/velocloud-sase/velocloud-legacy-pdfs/user-guides-legacy/VMware-SD-WAN-Administration-Guide_3.4.pdf>, no date printed, read 2026-12-07; an old release, the current guide not readable by an automated fetch on that date): drop is `DENY`, reject `REJECT`. Prisma SD-WAN: allow, deny and reject;
"Deny: Traffic that matches this rule is dropped with no RESET or ICMP HOST UNREACHABLE message
sent to the client or server.", "Reject: TCP traffic that matches this rule sends a RESET message
to both the client and the server." ("Prisma SD-WAN ZBFW", Prisma SD-WAN Administration, Palo Alto Networks, <https://docs.paloaltonetworks.com/prisma-sd-wan/administration/prisma-sd-wan-stacked-security-policies/prisma-sd-wan-security-policies/prisma-sd-wan-zbfw>, updated 2026-11-18, read 2026-12-07): deny is `DENY`, reject `REJECT`, its answer a
TCP reset only. FortiGate: a deny with an option, `send-deny-packet`, "Enable to send a reply when
a session is denied or blocked by a firewall policy.", default `disable` ("config firewall policy", FortiOS 7.6.0 CLI Reference, Fortinet, <https://docs.fortinet.com/document/fortigate/7.6.0/cli-reference/333889629/config-firewall-policy>, read 2026-12-07; the
`action` values from "config firewall policy", FortiOS 7.6.6 CLI Reference, Fortinet, <https://docs.fortinet.com/document/fortigate/7.6.6/cli-reference/333889629/config-firewall-policy>, read 2026-12-07): `REJECT` where the option is set, `DENY` otherwise; the page does
not say what the reply is. Meraki MX: allow and deny only, `policy` `allow` or `deny`
(Meraki Dashboard API OpenAPI document, Cisco Meraki, <https://raw.githubusercontent.com/meraki/openapi/master/openapi/spec3.json>, version 1.77.0, read 2026-12-07; "Select whether matching traffic is allowed or denied.", "MX Firewall Settings", Cisco Meraki Documentation, Cisco Meraki, <https://documentation.meraki.com/SASE_and_SD-WAN/MX/Design_and_Configure/Configuration_Guides/Firewall_and_Traffic_Shaping/MX_Firewall_Settings>, no date shown, read 2026-12-07): `DENY`, and
`REJECT` refused; whether a deny is answered is not stated. Catalyst SD-WAN: Inspect, Pass and
Drop, no reject ("Enterprise Firewall with Application Awareness", Cisco Catalyst SD-WAN Security Configuration Guide, Cisco IOS XE Catalyst SD-WAN Release 17.x, Cisco, <https://www.cisco.com/c/en/us/td/docs/routers/sdwan/configuration/security/ios-xe-17/security-book-xe/m-firewall-17.html>, updated 2026-01-12, read 2026-12-07): drop is `DENY`, `REJECT` refused (Inspect and Pass both admit
traffic, with and without inspection). The router families' access-list rules. IOS-XE: "when you
configure a deny statement, packets are discarded." ("IP Access List Overview", Security Configuration Guide: Access Control Lists, Cisco IOS XE 17, Cisco, <https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/sec_data_acl/configuration/xe-17/sec-data-acl-xe-17-book/sec-access-list-ov.html>, updated 2021-01-11, read 2026-12-07); an interface setting outside the
rule answers a discard, "By default, the input interface sends ICMP Unreachable messages whenever
a packet is discarded" ("Configuring IPv4 ACLs", Security Configuration Guide, Cisco IOS XE Cupertino 17.9.x (Catalyst 9300 Switches), Cisco, <https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst9300/software/release/17-9/configuration_guide/sec/b_179_sec_9300_cg/configuring_ipv4_acls.html>, updated 2022-08-01, read 2026-12-07, a switch platform; the router book is silent), and
`no ip unreachables` "Disables the sending of ICMP protocol unreachable and host unreachable
messages. This command is enabled by default." ("Configuring IP Services", IP Addressing Configuration Guide, Cisco IOS XE 17.x, Cisco, <https://www.cisco.com/c/en/us/td/docs/routers/ios/config/17-x/ip-addressing/b-ip-addressing/m_iap-ipserv-xe.html>, updated 2022-11-15, read 2026-12-07): deny is `DENY`, `REJECT` refused.
Junos OS: discard, "Discard a packet silently, without sending an Internet Control Message
Protocol (ICMP) message.", and reject, "Reject the packet and return an ICMPv4 or ICMPv6 message"
("Firewall Filter Terminating Actions", Junos OS Routing Policy guide, Hewlett Packard Enterprise, <https://networkingdocs.hpe.com/documentation/us/en/software/junos/routing-policy/topics/concept/firewall-filter-actions-terminating.html>, no date shown, read 2026-12-07): `DENY` and `REJECT`. RouterOS: "drop - drop the packet." and "reject - reject the
packet and send an ICMP response.", the answer chosen by `reject-with` (ICMP errors or a TCP
reset) ("ip/firewall/filter", RouterOS Manual, MikroTik, <https://manual.mikrotik.com/docs/cli-reference/ip/firewall/filter/>, RouterOS 7.26, read 2026-12-07): `DENY` and `REJECT`. SR OS: an IP filter entry's actions include drop and no
reject ("Filter policies", 7x50 Router Configuration Guide, SR OS 25.7.R1, Nokia, <https://documentation.nokia.com/sr/25-7/7x50-shared/router-configuration/filter-policies-router-configuration.html>, read 2026-12-07): `DENY`, `REJECT` refused. VRP, OneOS6, Comware 7 and FortiOS, and the switch groups:
not recorded. Detect-only malware: FortiGate antivirus, set per protocol section, `av-scan`
"block: Block the virus infected files." or "monitor: Log the virus infected files." ("config antivirus profile", FortiOS 7.6.6 CLI Reference, Fortinet, <https://docs.fortinet.com/document/fortigate/7.6.6/cli-reference/110338989/config-antivirus-profile>, read 2026-12-07);
Meraki MX anti-malware `mode` `disabled` or `enabled` only (Meraki Dashboard API OpenAPI document, Cisco Meraki, <https://raw.githubusercontent.com/meraki/openapi/master/openapi/spec3.json>, version 1.77.0, read 2026-12-07); the others not
recorded. Security-only logging: FortiGate policy `logtraffic`, "all | Log all sessions accepted
or denied by this policy.", "utm | Log traffic that has a security profile applied to it.",
"disable | Disable all logging for this policy.", default `utm` ("config firewall policy", FortiOS 7.6.6 CLI Reference, Fortinet, <https://docs.fortinet.com/document/fortigate/7.6.6/cli-reference/333889629/config-firewall-policy>, read 2026-12-07); per-list logging: not
recorded. Shaping levels: to be surveyed per family (Device checks, 4). A DHCP label or name the
plane requires or does not hold: one appliance family, each driver stating its source at the
`feat:` PR.

**Migration**: old shape — two device settings per public value; new shape — a value each, the
narrowed values after a period. *Added*: `RuleAction.REJECT`, `MalwareMode.DETECTION`,
`TrafficLogging`, `ShapingRule.priority_level`, `L3Rule.traffic_logging`,
`testoperations.pairs.l3_rule_traffic_logging`, the `action` keyword of `build_deny_rule` and
`find_matching_deny`, the `traffic_logging` keyword of `build_deny_rule`. *Deprecated*, register
rows:

| item | replacement | kind |
| --- | --- | --- |
| `testprotocols.models.sdwan_appliance:L3Rule.syslog_enabled` | `traffic_logging`; read through `testoperations.pairs.l3_rule_traffic_logging` | field |
| `testprotocols.models.sdwan_appliance:L3Rule.action`: `RuleAction.DENY` in its released meaning | `DENY` for a discard, `REJECT` for a rule set to answer | field |
| `testprotocols.models.sdwan_appliance:L7Rule.action`: `RuleAction.DENY` in its released meaning | as `L3Rule.action` | field |
| `testprotocols.models.switch:SwitchAclRule.action`: `RuleAction.DENY` in its released meaning | as `L3Rule.action` | field |
| `testprotocols.models.sdwan_appliance:MalwareConfig.mode`: `MalwareMode.ENABLED` in its released meaning | `ENABLED` for blocking, `DETECTION` for detect-only | field |
| `testprotocols.threat_prevention:ThreatPrevention.set_malware(mode)` with `ENABLED` in its released meaning | as `MalwareConfig.mode` | parameter |
| `testoperations.segmentation:build_deny_rule(syslog_enabled)`, and the call with neither logging keyword | `traffic_logging`; at removal `traffic_logging` becomes required | parameter |
| `testoperations.segmentation:build_deny_rule`, `find_matching_deny` called without `action` | `action` passed; required at removal | parameter |

*Changed*: "**field** `testprotocols.models.sdwan_appliance:ReservedRange.comment`,
`DhcpReservation.name` — a family that holds no label or name refuses a non-empty one, and one
whose plane requires it refuses an empty one, where a driver supplied or dropped it. Migration: pass
a value the family holds." "**field** `L3Rule.syslog_enabled` and `traffic_logging` — a family whose
logging is set per list writes a request whose rules agree as the list's setting and refuses one
whose rules differ, where the driver enabled the list's logging when any rule asked. Migration: the
rules of one list agree." "**field** `testprotocols.models.sdwan_appliance:L3Rule.syslog_enabled`
— on a family that holds more than one logging level, a rule written with `syslog_enabled=True`
and `traffic_logging` `None` is refused per value, where a driver picked a level. Migration: pass
`traffic_logging`." "**field** `ShapingRule.name`, `UplinkSelectionRule.name`, `QosRule.name`
— where the plane stores no rule name, a non-empty name is refused and the read reports `""`.
Migration: write `name=""` there." The `ShapingRule` bandwidth, `LinkAggregationGroup`,
`OneToOneNatRule` and `FirstHopSecurity` `GLOBAL` sentences are 0.14.0 text: their unreleased rows
are amended in place. *Breaking for driver authors*: the refusals of the DHCP records, the name,
the bandwidth, the allowance and the snooping scope above; the priority read and write; the write
of `DENY` and `ENABLED` on a family with both forms; the narrowed `DENY` and `ENABLED` after the
period. *Consumer action*: a test that means "blocked" reads `action
in {RuleAction.DENY, RuleAction.REJECT}`, and one that means a rule set to answer reads `REJECT`
after the period; a test that means "anti-malware on" reads `mode in {MalwareMode.ENABLED,
MalwareMode.DETECTION}`; an exhaustive match of the two enums adds the cases; a reader of
`syslog_enabled` reads `l3_rule_traffic_logging` and treats its `None` as "logs, level not
stated"; a writer of `L3Rule` on a family with several logging levels passes `traffic_logging`; a
caller of `build_deny_rule` passes `traffic_logging=` in place of `syslog_enabled=`; a caller of
`build_deny_rule` or `find_matching_deny` passes `action=`, `RuleAction.REJECT` for a rule set to
answer the sender. On a
family whose plane requires a range label or a reservation name, the released default `""` of
`ReservedRange.comment` and `DhcpReservation.name` is refused, and a test passes a non-empty one; on
a family that holds none, a test passes `""`. On a family that stores no rule name, a test writes
`name=""`; on a family whose logging is per list, the rules of one list agree.

**Verification**: each write's paired read reports the new values; the action is observed by a
capture (a reset or an unreachable for `REJECT`; a discard may be answered too where an
interface or device setting outside the record says so).

### P12 — model: the declared capacity's enforcement tag

**Item**: `P12`, model (`UplinkCapacity`, new in 0.14.0; `DeclaredCapacity` and
`CapacityEnforcement`, new) and capability protocol
(`TrafficShaping.get_uplink_declared_capacities`, new in 0.14.0).

**Need**: UM-P1 defines a declared capacity as a figure that "limits no traffic", and moves a
family whose declaration is shown to cap traffic to the limit pair. On one appliance family the
declared figure also caps the uplink's traffic, but only on circuits whose QoS setting is on: the
same setting is a declaration on one uplink and a limit on another. Neither pair fits, so the
driver refuses the whole declared read on a unit with one such circuit.

*How a test is misled today.* The declared read is unusable on a unit with one QoS circuit, and a
throughput test written against the declared figure of another uplink cannot tell whether it
caps.

**Proposed design**:
```python
class CapacityEnforcement(StrEnum):    # result tag, fixed by the device per uplink
    INFORMATIONAL = "informational"    # the device schedules or steers against it; it caps no traffic
    ENFORCED = "enforced"              # the device also shapes the uplink's traffic to it
    UNSTATED = "unstated"              # the family does not state whether it caps traffic

@dataclass(frozen=True)
class DeclaredCapacity:
    capacity: UplinkCapacity
    enforcement: CapacityEnforcement

def get_uplink_declared_capacities(self) -> dict[str, DeclaredCapacity]: ...   # return amended
def set_uplink_declared_capacity(self, uplink: str, capacity: UplinkCapacity) -> None: ...  # unchanged
```
`UplinkCapacity` loses "it limits no traffic": whether a declaration caps traffic is
`DeclaredCapacity.enforcement`. A setting that is a declaration stays on the declared pair whether
or not the device also enforces it; the limit pair keeps the settings that are only limits; one
device setting has one writer (UM-P1). UM-P1's sentence "a family whose declaration is shown to
cap traffic implements the limit pair on that setting" is replaced by this one. A write to an
uplink the read tags `ENFORCED` also caps its traffic; the write's docstring says so, and a test
reads the tag first. `set(get())` writes `capacity`.

The tag is the family's documented behaviour, per uplink where the family sets it per uplink; the
driver's docstring cites the source. `INFORMATIONAL` needs a source that states the figure caps
nothing; `ENFORCED` one that states the device shapes to it; anything less reads `UNSTATED`. The
sentences that say a declaration "limits no traffic" change with it:

| Docstring | New |
| --- | --- |
| `TrafficShaping.set_uplink_bandwidth` | "a capacity the operator declares is `set_uplink_declared_capacity`'s, whether or not the device also shapes to it; `get_uplink_limits` does not report a declaration the declared read tags `ENFORCED`" |
| `TrafficShaping.set_uplink_declared_capacity` | "the figure the operator entered, which the device schedules or steers against; whether it also caps traffic is the declared read's tag" |
| `TrafficShaping.get_uplink_declared_capacities` | "the capacity the operator declared for each uplink, with whether the device also caps traffic to it (`DeclaredCapacity.enforcement`)" |
| `UplinkCapacity` | "the figure the device schedules or steers against" (the clause "it limits no traffic" removed) |

*Checks.* Question 12, *Ask or tag*: the enforcement is fixed by the device per uplink, so it
is a tag on the read, never a field of the write. *One meaning*: the declared figure keeps its
meaning; whether it also caps traffic is stated beside it. *Values carry their meaning*:
`UNSTATED` is the cannot-tell member of a result enum (rule 2 of "The cannot-tell member"), read
wherever no source states the behaviour, never a guess at `INFORMATIONAL`. Question 10: one record and one enum
on an unreleased read. Question 11, *Orthogonal*: one device setting keeps one writer.

**Mechanism**: extend
A changed return type of a member new in 0.14.0 and a new record and tag; nothing released
changes. A defaulted field on `UplinkCapacity` would be a value the write cannot take (the device
fixes it), which question 12's Ask or tag puts on the result only.

**Placement**: promote (maintainer change) — `testprotocols.traffic_shaping`,
`testprotocols.models.sdwan_appliance`; the unreleased changelog rows of UM-P1 are amended in
place; the `SPLITS.md` entry of UM-P1 gains a dated note.

**Affected**: `TrafficShaping` on `SdwanApplianceDevice` and `ManagedRouterDevice` (the declared
pair unsupported on all eight router families, UM-P1). From the reference corpus, the tag per
appliance family: circuits with QoS on read `ENFORCED` and circuits with QoS off `UNSTATED` on 1
(the declared read becomes usable there); `UNSTATED` on 2 until a device check (Device checks, 7);
the declared read refused on 2, whose uplink setting is a limit (UM-P1). No family reads
`INFORMATIONAL` yet.

**Neutrality evidence**: enforced per circuit: Prisma SD-WAN, a circuit's declared link speeds:
"These values of Link Up/Link Down are used for QoS Shaping rates." and "(Optional) Select Yes for
QoS to enable shaping and queuing of traffic as defined in your application policy rules."
("Configure Circuits", Prisma SD-WAN Administration, Palo Alto Networks, <https://docs.paloaltonetworks.com/prisma-sd-wan/administration/prisma-sd-wan-sites-and-devices/set-up-sites/configure-circuits>, updated 2026-11-18, read 2026-12-07): QoS on reads `ENFORCED`; what the declared values do with QoS off is not stated, so QoS off reads `UNSTATED`. The WAN-interface schemas
from API version 2.6 on annotate `link_bw_up` and `link_bw_down` "JsonIgnore(value = true)",
earlier versions not ("Latest Prisma SD-WAN APIs", the Prisma SD-WAN OpenAPI document published by Palo Alto Networks, <https://raw.githubusercontent.com/PaloAltoNetworks/pan.dev/master/openapi-specs/sdwan/unified/open_api_unified.json>, last changed 2026-08-24, read 2026-12-07); the document does not say in words that the fields are ignored
on write, nor where a declared bandwidth is written instead. Unstated: VeloCloud (the
user-defined upstream and downstream bandwidth, "available only when you choose Do Not Measure
(define manually)" ("VMware SD-WAN Administration Guide", VMware SD-WAN 3.4, VMware by Broadcom, <https://techdocs.broadcom.com/content/dam/broadcom/techdocs/us/en/dita/sde/velocloud-sase/velocloud-legacy-pdfs/user-guides-legacy/VMware-SD-WAN-Administration-Guide_3.4.pdf>, no date printed, read 2026-12-07; an old release, the current guide not readable by an automated fetch on that date); whether the value only feeds path selection or also shapes is not
stated: a device check) and Catalyst SD-WAN (UM-P1's device check 1). The declared read refused,
the uplink setting a limit (UM-P1): Meraki MX and FortiGate.

**Migration**: none for consumers: unreleased. *Added*: `CapacityEnforcement`, `DeclaredCapacity`.
The unreleased rows of UM-P1 for `get_uplink_declared_capacities` and `UplinkCapacity` are amended
in place. *Breaking for driver authors* within the release: the read returns `DeclaredCapacity`
with the tag its family's source supports.

**Verification**: `get_uplink_declared_capacities` is the paired read; an `ENFORCED` figure is
observed by a throughput measurement through the uplink.

### P13 — model `BgpPeerStatus.admin_stopped`: the basis

**Item**: `P13`, model (`BgpPeerStatus`, released; `admin_stopped`, new in 0.14.0;
`AdminStopBasis`, new).

**Need**: UM-P8 fills `admin_stopped` "from what the family publishes for the session (a state
word, a flag, the neighbour's shutdown setting)". These are three different facts: a word in the
device's operational report says the session is stopped now; a shutdown setting in the device's
configuration says it is configured stopped; a setting a controller holds says it is configured
there and may not yet be on the device.

*How a test is misled today.* "After `admin_stopped` reads `True`, the session is down" fails on a
controller-managed family whose setting has not yet reached the device.

**Proposed design**:
```python
class AdminStopBasis(StrEnum):
    OPERATIONAL = "operational"                            # the device's operational report for the session
    DEVICE_CONFIGURATION = "device_configuration"          # the neighbour's shutdown setting on the device
    CONTROLLER_CONFIGURATION = "controller_configuration"  # the shutdown setting a controller holds

@dataclass
class BgpPeerStatus:                   # released and 0.14.0 fields unchanged; one defaulted field
    ...
    admin_stopped: bool | None = None
    admin_stopped_basis: AdminStopBasis | None = None   # new: set exactly when admin_stopped is
```
`admin_stopped_basis` says where the value comes from; it is set exactly when `admin_stopped` is
set and `None` together with it, as `uptime_start` is with `uptime_seconds`. A configuration basis
states the setting, not that the device has applied it: a test that needs the session stopped on
the device requires `state is IDLE` beside it. A configured shutdown value under which the family
documents that the session stays up (a soft graceful shutdown) is not an administrative stop: it
reads `admin_stopped` `False`, on the configuration basis.

*Checks.* Question 12, *Values carry their meaning*: `admin_stopped` alone read three facts;
the basis names which. *Ask or tag*: a tag on a read-only record. Question 10: one field and one
enum. Question 11: read-only.

**Mechanism**: defaulted field
A defaulted field on a released read-only record (rung 3); its companion field is new in 0.14.0.
No lower rung: one field cannot tell the three sources apart.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`; the
unreleased changelog row of UM-P8's field is amended in place.

**Affected**: `Bgp` on the SD-WAN appliance, the routed L3 switch, the managed router and the
Linux twin. Every
driver that fills `admin_stopped` fills the basis. From the reference corpus: the operational
basis on 1 family, the device configuration on 4, the controller configuration on 2; the others
read `None`.

**Neutrality evidence**: operational: IOS-XE `Idle (Admin)` in the neighbour summary (UM-P8).
Device configuration: FortiOS and FortiGate, `set shutdown [enable|disable]` under
`config neighbor` ("config router bgp", FortiOS 7.6.6 CLI Reference, Fortinet, <https://docs.fortinet.com/document/fortigate/7.6.6/cli-reference/225427711/config-router-bgp>, read 2026-12-07), extended in 8.0.0 to "shutdown {enable | disable | graceful |
graceful-soft}", where under graceful-soft "BGP sessions will not be closed." ("Graceful BGP shutdown", FortiOS 8.0.0 New Features, Fortinet, <https://docs.fortinet.com/document/fortigate/8.0.0/new-features/86434/graceful-bgp-shutdown>, read 2026-12-07);
RouterOS and Comware 7 (the neighbour's shutdown setting in the configuration read, not
recorded: a device check). Controller
configuration: Prisma SD-WAN and Catalyst SD-WAN (the shutdown setting the controller holds for
the neighbour). Not published or not recorded: VeloCloud (the meaning of its administrative word
is not recorded, so the field reads `None`), Junos OS and Juniper EX, VRP, SR OS, OneOS6,
Meraki MX, Arista EOS, Aruba CX.

**Migration**: none for consumers. *Added*: `AdminStopBasis`, `BgpPeerStatus.admin_stopped_basis`.

**Verification**: read-only.

### P14 — operation `testoperations.segmentation`: neutral names for the spoke's model

**Item**: `P14`, operation (`testoperations.segmentation`: `SpokeCandidate` and `select_roles`,
released; the module docstring and one error message) and the docstring of
`testoperations.homing.verify_home`, released.

**Need**: the released record `SpokeCandidate` names its second field, the spoke's appliance
model, with one vendor's product word, and `select_roles` names its model parameter after that
field. The module docstring, the record's docstring and `select_roles`'s error message use the
same product word and that vendor's overlay name where they mean an appliance model, an overlay
hub and an overlay domain. The names and texts predate the neutrality rule of
`docs/proposals/README.md`, and they are the only identifiers of `testoperations` that carry such
a word. One other text does: the opening of `verify_home`'s docstring names the appliance by the
same product word (P1 restates that docstring). A search of the docstrings and texts of
`packages/testoperations/src` finds no other, so P14 covers the segmentation identifiers and
texts and that one docstring. The released identifiers and texts are named in Neutrality evidence only; elsewhere this
item calls them the released field and the released keyword. No behaviour changes: the
selection, its ordering and its errors stay as released.

**Proposed design**: the field and the parameter take neutral names; the texts take neutral
words.
```python
# testoperations.segmentation, during the period
@dataclass(frozen=True, init=False)
class SpokeCandidate:
    name: str
    <released field>: str   # declared as released: same position, same type
    hub: str
    subnet: str

    @overload
    def __init__(self, name: str, model: str, hub: str, subnet: str) -> None: ...
    @overload
    @deprecated("use model", category=None)   # type checkers only
    def __init__(self, name: str, *, <released field>: str, hub: str, subnet: str) -> None: ...

    @property
    def model(self) -> str: ...              # read-only: the released field's value

def select_roles(candidates: Sequence[SpokeCandidate], source_model: str | None = None,
                 *, <released keyword>: str | None = None) -> RoleAssignment: ...

# after the period
@dataclass(frozen=True)
class SpokeCandidate:
    name: str
    model: str     # the field, in the released field's position
    hub: str
    subnet: str

def select_roles(candidates: Sequence[SpokeCandidate], source_model: str) -> RoleAssignment: ...
```
*During the period* the released field stays declared, so `dataclasses.fields`, `asdict`, `repr`,
equality, hashing and a `dataclasses.replace` that names the released field keep their released
behaviour. The record declares its own `__init__`, which sets the four fields with
`object.__setattr__`, as a frozen dataclass requires; a positional call is unchanged. It takes
`model` or the released keyword, exactly one (`ValueError` naming both otherwise, the class the
released code raises for a wrong combination of arguments, as in P6, P7 and P8), and the read-only property
`model` returns the value. The overload with the released keyword carries the `deprecated` marker
`testprotocols` uses, with `category=None`, so a type checker reports it and nothing warns at run
time: `dataclasses.replace` passes every declared field to `__init__` by keyword, the released one
included, so a run-time warning on that keyword would fire on every `replace` call. For the same
reason `dataclasses.replace(c, model=...)` raises `ValueError` during the period (it passes both
names); a caller replaces through the released field until the removal. `select_roles` keeps the
released parameter's position for `source_model`, so a positional call is unchanged; the released
keyword is keyword-only, exactly one of the two is given (`ValueError` otherwise), and the released
keyword warns (`DeprecationWarning`, attributed to the caller's line), as the released forms of
`testoperations` operations do. At the removal `model` becomes the field, in the same position,
and the released name goes from the record, its constructor and `select_roles`.

*The marker.* Rule C2 of `docs/architecture/precise-types-design.md` gives the marker to a
deprecated member or class and not to a parameter or field: the record keeps its name and carries
none, the released keyword of its constructor carries it on one overload, and `select_roles`
warns at run time. The record's docstring and `select_roles`'s docstring carry the C2 sentence,
"Deprecated: use `model`." (and "use `source_model`."), followed by "Removal not before the first
release 6 months after the release that deprecates it."

*The texts*, new wording: the module docstring, "a *source* spoke of a requested appliance
model, and a *destination* and *control* drawn deterministically from the remaining spokes in
the same overlay domain"; the record's docstring, "*name* is the spoke's network identity,
*model* its appliance model (joined from inventory), *hub* the overlay hub it homes to (the
domain key: two spokes can peer only if they share a hub), and *subnet* its advertised overlay
subnet"; `select_roles`'s docstring, "whose `model` equals *source_model*"; its error message,
"no spoke with appliance model {source_model!r}; available models: [...]"; `verify_home`'s
docstring opens "Appliance-side verification".

*Checks.* Question 0: after the period no identifier or text of the module, and no text of `verify_home`, carries a vendor's
word. Question 12: none apply; the meaning of each name is unchanged. Question 10: no new
member; one field and one parameter renamed. Question 11: no member changes.

**Mechanism**: deprecate
A released field and a released parameter renamed with both names kept for the period (rung 5,
"Rename"). The record keeps its released fields, positional shape and dataclass behaviour for the
period, which is the least that keeps every released construction, read and `replace` working.
Not taken: declaring `model` as a second field, which would need a default and so defaults or
keyword-only on `hub` and `subnet`, changing the released positional shape, with equality,
hashing and `repr` carrying both names; and making the released name the property and `model`
the field at once, which changes `asdict` keys and breaks a `replace` that names the released
field. Not taken either: an alias, since the class keeps its name.

**Placement**: promote (maintainer change) — `testoperations.segmentation`; the docstring of
`testoperations.homing.verify_home`; rows in `DEPRECATIONS.md`.

**Affected**: consumers of `testoperations.segmentation` that build `SpokeCandidate` by keyword,
read its model field, or pass the model to `select_roles` by keyword. The package's own tests
of the module move to the new names, with a test of each released form and of `select_roles`'s
warning. No driver and no `testprotocols` symbol is affected.

**Neutrality evidence**: the released identifiers and texts carry the product word of one SD-WAN
appliance family, Meraki MX, and the name of its overlay, AutoVPN: the field `mx_model` of
`SpokeCandidate` and the parameter `source_mx_model` of `select_roles` (at `v0.13.0` and on
`main`); the module docstring's "a requested MX model" and "the same AutoVPN domain"; the
record's docstring "*mx_model* the MX behind it" and "the AutoVPN hub it homes to";
`select_roles`'s docstring "``mx_model`` equals *source_mx_model*"; and the error message "no
spoke with MX model {source_mx_model!r}"; and the opening of `verify_home`'s docstring,
"MX-side verification". The neutral words hold for every reviewed appliance
family: each has a model, and each that builds an overlay has hubs and a domain of peers. The
register rows and changelog lines name the released identifiers, so they are given here:

| item | replacement | kind | deprecated in | earliest removal |
| --- | --- | --- | --- | --- |
| `testoperations.segmentation:SpokeCandidate.mx_model` (the field and its constructor keyword: docstring and type-checker marker, no run-time warning) | `model`, the same position; at removal `model` is the field and `mx_model` goes | field | next release | next release + 6 months |
| `testoperations.segmentation:select_roles(source_mx_model=)` as a keyword | `source_model`, the same position; at removal the keyword goes | parameter | next release | next release + 6 months |

Changelog, `testoperations`. *Deprecated*: "**field**
`testoperations.segmentation:SpokeCandidate.mx_model` — deprecated. Replacement: `model`, the
same position; at removal `model` is the field and `mx_model` goes. Earliest removal: the first
release 6 months after the release that deprecates it."; the same for "**parameter**
`testoperations.segmentation:select_roles(source_mx_model=)` as a keyword" (replacement
`source_model`); each ends "Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md`
P14; register `packages/testprotocols/DEPRECATIONS.md`". *Added*: "**operation**
`testoperations.segmentation:SpokeCandidate.model` (read-only during the period) and the
constructor keyword `model`; `select_roles(source_model=)`." *Changed*: "**operation**
`testoperations.segmentation:SpokeCandidate` — `dataclasses.replace(c, model=...)` raises
`ValueError` during the period. Migration: replace through `mx_model` until the removal." *Fixed*:
"**docstrings** `testoperations.segmentation` (module, `SpokeCandidate`, `select_roles` and its
error message) and `testoperations.homing:verify_home` — neutral words in place of a vendor's
product and overlay names. Text only."

**Migration**: old shape — the released field and keyword; new shape — `model` and
`source_model`. *Deprecated*: the released field of `SpokeCandidate` (kind `field`) and the
released keyword of `select_roles` (kind `parameter`), each replaced by the new name. *Changed*:
the error message's words; `replace` by `model` refused during the period. *Fixed*: the three
texts. *Consumer action*: a keyword caller passes `model=` and `source_model=`, and a reader reads
`.model`; a consumer that runs with warnings as errors migrates its `select_roles` calls before
it upgrades, or filters the `DeprecationWarning` for the period; a consumer that reads `asdict`
keys or calls `dataclasses.replace` with the released field moves to `model` at the removal.

**Verification**: read-only; the package's tests cover both forms of each name, `select_roles`'s
warning and its line, the `ValueError` for both and for neither, `replace` with each name, and a
type-checker run that reports the released keyword.

## Out of scope

- Modelling the reasons an entry is left out as fields of the records (a disabled flag first), so
  that such entries are reported: a recorded plan after 0.14.0.
- Named URL lists as objects of their own (P10).
- An activity flag per LAN host: the CPE families' drivers report whether each publishes one,
  for a later proposal (P9).
- A read of the path for one destination, the `flow_dst` question of
  `Router.get_active_wan_interface` (P6): no reviewed family is recorded publishing it.
- Resetting a gateway tunnel (P1).
- The whole-read raises that remain under "Ambiguous object" (P5), recorded per driver:
  candidates for later public additions.
- A re-key of `ApplianceVlans` by parent interface and VLAN id (P7): no reviewed family is
  recorded holding a VLAN id on two parent interfaces.
- The device's own advertised-prefix list as an object of its own, with entries for prefixes no
  local network holds (P3): a later proposal, triggered by a test that advertises such a prefix.
- A role read on the Linux SD-WAN router twin (P6): proposed with the removal of
  `get_active_wan_interface`.
- The defaults a write takes for `None` on `VlanConfig.interface` and `StormControlConfig.unit`
  (P11): a later proposal under question 12's Ask or tag.
- A URL pattern behind a warning page the user may pass (`WebAction`, P10): to the proposal to
  follow, once a family's evidence states that its appliance enforces it.
- An action per content category (`ContentFiltering`'s category members, P10): to the proposal
  to follow, with the read of left-out entries it depends on; until then the released
  blocked-category members stay as released.

**To follow, in a proposal of its own.** Three concerns the reference drivers also met are named
gaps here, to be proposed together later. Question 12's *One device list* and *Partial reads*
state what they must meet; the members that meet them are that proposal's: which members share
one device list, and the position of an entry across them (a first-match list that holds the
entries of several members, or a policy table that holds firewall rules and translation rules);
a read of the entries a list read leaves out, each with the reason it leaves it out; and whether
a unit's configuration is its own or taken from a shared object, with the switch between the
two. Until that proposal lands, a member this document adds or changes refuses where it cannot
be right (`NotSupportedError`, naming the object, the list or the setting, before any write): a
write that would move an entry it reports across an entry it does not report ("Matched by key"),
a read whose order is not the order the device evaluates, a read that would leave entries out
where the caller cannot see it (P10); a unit whose configuration of that kind is taken from a
shared object follows "Shared-object scope" (`docs/archetypes/README.md`); the switch between own
and shared configuration is the proposal to follow's. A released read that leaves entries out keeps its docstring's statement
under "Read and write reach"; under question 12 that is a note on a released member, and the
proposal to follow is its rung-5 correction. A `GAPS.md` entry naming this proposal lands with
the `feat:` PR.

## Release and migration

- **All in 0.14.0**, beside the merged proposal, already a MINOR release.
- *Breaking for driver authors*: P2 (the record's key fields, unreleased); P3 (an omitted or
  unreported subnet refused; every local subnet reported with its flag); P4 (`VpnExclusion`
  entries and the `form` parameter); P5 (`UNKNOWN` for disagreeing indicators, "Ambiguous
  object", the undesignated default); P6 (the period behaviour of `get_active_wan_interface`);
  P7 (the refusals and exception classes; the re-keyed `get_group`, `set_group` and
  `remove_group`, `LinkAggregationGroup.group_id`; `remove_endpoint`'s period reading and the new
  `remove_registration`; `delete_route`'s refusal; three unreleased signatures); P8 (the `label` keyword beside `uplink`; the period sentence of `remove_policy`);
  P9 (recognised words mapped); P10 (two members); P11 (the DHCP record, name, bandwidth,
  allowance and snooping-scope refusals; the priority read and write; the refusal of
  `syslog_enabled=True` without a level on a family with several; the write of `DENY` and
  `ENABLED` on a family with both forms; the narrowed `DENY` and `ENABLED` after the period); P12
  (the declared read's type and tag, unreleased). Each carries its migration line as written in the item.
- *Added*: `VpnPeerKind`, `VpnPeerStatus.kind` (P1); `VpnSessionMetrics.kind` (P2, unreleased);
  `VpnExclusion`, `UplinkClass`, `ExclusionExit`, the `form` parameter of `get_vpn_exclusions` (P4);
  `testoperations.sdwan.carrying_uplinks`, `CarryingUplinks`, the `uplinks` and `deadline_ms`
  keywords of `measure_failover_convergence` (P6); `LinkAggregationGroup.group_id`, the
  `interface` parameter of `GatewayRedundancy.get_group`, the `group_id` keyword of
  `LinkAggregation.remove_group`, `SipServer.remove_registration` (P7);
  `RouteOrigin.OMP`, `NHRP`, `ODR`, `LISP`, `HostAttachment.POWERLINE`, `MOCA`, `HPNA`,
  `G_HN`, `OTHER` (P9); `WebAction`, `UrlMatch`, `UrlMatchKind`, `UrlPattern`,
  `UrlPatternList` and the two `ContentFiltering` URL members (P10); `RuleAction.REJECT`,
  `MalwareMode.DETECTION`, `TrafficLogging`, `ShapingRule.priority_level`,
  `L3Rule.traffic_logging`, `testoperations.pairs.l3_rule_traffic_logging`, the `action` keyword of
  `testoperations.segmentation.build_deny_rule` and `find_matching_deny`, the `traffic_logging`
  keyword of `build_deny_rule` (P11); `CapacityEnforcement`, `DeclaredCapacity` (P12);
  `AdminStopBasis`, `BgpPeerStatus.admin_stopped_basis` (P13); the field `model` of
  `SpokeCandidate` (a read-only property for the period) and the `source_model` parameter of
  `select_roles` (P14).
- *Changed*: `testoperations.homing.verify_home`'s verdict, stated over site peers, and
  `HomeDetails.peer_states`, `SITE` records only (P1); `set_vpn_config` and
  `SiteToSiteVpnConfig.subnets`, `set_subnet_advertised`, and the withdraw-before-delete order of
  `home_client` and `realize` (P3); `set_vpn_exclusions` (P4); `UplinkState`, `UplinkStatus` and
  `set_default_uplink` (P5); `measure_failover_convergence` without `uplinks` (P6); the list
  writes P7 keys, `GatewayRedundancy.set_group` and `IpRouting.delete_route` (P7);
  `remove_policy` (P8); `RouteOrigin` and `LanHost.attachment` (P9); the released
  `ContentFiltering` URL members (P10); `ReservedRange`, `DhcpReservation`, the per-list logging,
  `syslog_enabled=True` without a level, and the rule-name refusal (P11); `dataclasses.replace` by `model` during the period, and the error message of
  `select_roles` (P14). Each line is written in its item.
- *Fixed*: the wording of the `testoperations.segmentation` module, `SpokeCandidate` and
  `select_roles` docstrings (P14).
- *Deprecated*, each with a `DEPRECATIONS.md` row, earliest removal six months after 0.14.0:
  `VpnSubnet.advertise`'s default `True` (P3, kind `field`); `FlowMatch` entries in
  `SiteToSiteVpn.set_vpn_exclusions` and `form="legacy"` as the default of `get_vpn_exclusions`
  (P4, kind `parameter`); `Router.get_active_wan_interface` (P6, kind `member`) and the released
  form of `measure_failover_convergence`, with `router` (P6, kind `parameter`); `GatewayRedundancy.get_group` without
  `interface`, the `name` parameter of `LinkAggregation.remove_group` (announced with its
  positional shift) and `SipServer.remove_endpoint(endpoint)` as an address of record (P7, kind
  `parameter`); `LinkAggregationGroup.name` as the group's selector and
  `LinkAggregationGroup.group_id` `None` as a selection by `name` (P7, kind `field`);
  `SdwanPolicyManager.remove_policy`
  (P8, kind `member`); the `label` keyword of `WanLinkAdmin.bring_wan_down` and `bring_wan_up`
  (P8, kind `parameter`); `ContentFiltering.set_url_rules`, `read_url_rules` (P10, kind
  `member`); `L3Rule.syslog_enabled` (P11, kind
  `field`); the released meanings of `RuleAction.DENY` and `MalwareMode.ENABLED` on the fields
  and the parameter that carry them, the `syslog_enabled` keyword of `build_deny_rule` and a call
  with neither logging keyword, and a call of the two segmentation operations without `action`
  (P11, kind `field` and `parameter`); the released field of `testoperations.segmentation.SpokeCandidate` (P14, kind
  `field`) and the released keyword of `select_roles` (P14, kind `parameter`), their rows and
  changelog lines given in P14's Neutrality evidence.
- *Consumer action*: P1 (select `kind`; add it to a five-part key; read `details.peers` for
  every tunnel); P3 (withdraw with `advertise=False`; define a subnet before advertising it; pass
  `advertise=` when building a `VpnSubnet`); P4
  (pass `VpnExclusion` entries where an exit is meant or required, an `UplinkClass` on a family
  whose exit is a class; read with `form="current"`);
  P5 (treat `UNKNOWN` as "cannot tell"; pass `None` for no
  designation); P6 (read `carrying_uplinks`; call `measure_failover_convergence` with
  `impaired_wan=`, `uplinks=` and `deadline_ms=` by keyword and without `router`); P7 (name an
  object by its key; pass the group's interface or `None`, and set it on a group written; pass the
  aggregation group's `group_id=`; remove a registered device with `remove_registration`; remove
  device-held duplicates before writing a list); P8 (pass `uplink=`; remove a typed rule or policy through its own member); P9 (an
  exhaustive match adds the cases); P10 (restore through the URL pattern read; name
  the match where the family holds it per pattern; keep allowed and blocked patterns disjoint on
  the custom-category family; rewrite wider exemptions through the URL pair on the two-stage
  family); P11 (read `DENY` or `REJECT` for "blocked"
  and `ENABLED` or `DETECTION` for "on"; an exhaustive match adds the cases; read
  `l3_rule_traffic_logging`, its `None` "logs, level not stated"; pass `traffic_logging` on a
  family with several logging levels; pass `traffic_logging=` and `action=` to the segmentation
  operations; pass the label, name and rule names each family
  holds); P14 (pass `model=` and `source_model=`, read `.model`). A consumer that runs with
  warnings as errors migrates the P7, P8, P11 and P14 calls before it upgrades, or filters
  their `DeprecationWarning` for the period.
- Unreleased rows amended in place, never doubled: UM-P6's key and refusal (P1); UM-P11's record
  and member (P2); `GatewayRedundancy.get_group_status`, `L2Bridge.remove_member`,
  `DnsForwarder.remove_host_override`, `BridgeMember`, the 0.14.0 sentences of
  `LinkAggregationGroup` (P7); `HostAttachment`, `LanHost` (P9); the 0.14.0 docstrings of P11's
  table, `FirstHopSecurity`'s `GLOBAL` sentence among them (P11); UM-P1's declared pair (P12); UM-P8's `admin_stopped` (P13).
- With the `feat:` PR: the citations of the driver-facing rules "Reads back", "Matched by key",
  "Ambiguous object", "Nothing picked" and "Named statistic" in the docstrings the items name (the
  rules themselves are in `docs/archetypes/README.md` already); the module docstring of
  `testprotocols.site_to_site_vpn` (P1); the module docstring of `testoperations.homing`,
  `set_subnet_advertised` and its private helper (P3); `GAPS.md` entries for the concerns to
  follow (Out of scope), for the dual-stack units `get_vpn_peers` refuses (P1), for the exclusion
  exits the record does not state (P4) and for a
  static-route read on the archetypes that compose `IpRouting` (P7); a dated note in the `SPLITS.md` entry of UM-P1 (P12); dated lines in
  `docs/architecture/precise-types-design.md`: "The cannot-tell member", the third source of
  `UNKNOWN` (P5, P1), and "The precise-types rule", the ladder's `Literal` form selector as the one
  place a `Literal` is used, the exception confined to that selector (a closed set of values
  is an enum, never a `Literal`, as before), with the plain `Enum` in a `str` union after `LocalAccounts` (P4);
  dated deltas in the designs of the site-to-site VPN (P1, P2, P3, P4), the SD-WAN appliance (P2's
  placement, P5, P6, P10, P11, P12), BGP (P13), the managed router (P2's placement, P7, P9) and the
  L3 switch (P7, P9).
- Reference corpus, before the `feat:` PR merges: every reference driver implements or refuses,
  with its cited source, each member these items add or change on the capabilities it
  implements; the device checks below are recorded per family, not guessed. A condition on the
  `feat:` PR: the companion reference implementations of P10's core URL pair and of P2's optional
  session read, each reference driver implementing the member, or refusing it with its cited
  source, in "the plugin driver shape" (`docs/archetypes/README.md`, "The reference corpus"), and
  each acknowledging every call: "No call is one-shot. Every call — write, read and lever —
  checks the device's immediate response before using its result", it "raises a rejection
  error", "Where the family publishes a positive acknowledgement … the driver requires it and
  fails when it is missing", and a write's resulting state is confirmed "never by a read-back
  inside the driver" (ibid., "Acknowledged calls" and "Write outcome").
- With the `feat:` PR: each family's subnet-advertisement form, with its source, for the three
  families whose form P3's evidence leaves not recorded (P3).

## Reviewer questions

0. **Neutrality.** Vendor and tool names appear only in Neutrality evidence; the use case is the
   neutral sweep id of the merged proposal. The table of vendor facts to confirm names no family:
   it points at the item whose evidence names it. P14's released identifiers, which carry a
   product word, are named only in its Neutrality evidence, with the register rows and
   changelog lines that must name them.
1. **Recorded decisions.** The items amend the merged proposal: UM-P1's rule for a declaration that
   caps traffic (P12); UM-P4's undesignated default, completed with its write (P5); UM-P6's refusal
   and key (P1); UM-P7's absent-object sentence, for subnets (P3); UM-P8's `admin_stopped` source
   (P13); UM-P9 and UM-P10's admission rules (P9); UM-P11's key, `uplink` sentence and refusal, and
   its core basis for the session read, answered with the recorded counts (P2), while UM-P11's
   `CURRENT` on the per-uplink read stands until a source states what its figures cover. P5 adds a
   third source to the `UNKNOWN` spelling of "The cannot-tell member" and P4 makes the first use of
   the ladder's `Literal` selector, each recorded by a dated line in
   `docs/architecture/precise-types-design.md`. P9
   keeps question 10's flag on `OTHER` and rule 1 of "The cannot-tell member": every recorded origin
   and medium gets a member, `UNKNOWN` keeps the meaning each enum states, and
   `HostAttachment.OTHER` names a closed remaining case, as `UplinkTranslationState.OTHER` does. P11
   follows the `UplinkState.STANDBY` precedent for a released value whose meaning narrows. Rule C1
   is kept: the warnings of P7 and P8 are raised by each driver, as UM-P3's, and an omitted
   parameter is detected by the implementer's own sentinel, the protocol declaring `...`; P11's and
   P14's are raised by `testoperations`, whose released forms warn at their caller, and P14's
   record keyword is marked for type checkers only (its own reasons in the item).
2. **Vendor and tool neutrality.** Each item grades the families of its domain's reviewed list:
   the SD-WAN appliance families (P1 to P8, P10, P11, P12), the managed-router families (P1, P2,
   P7, P9, P11, P13), the CPE families (P7, P9) and the switch groups (P7, P11, P13). Where only
   one family shows a concept (a per-circuit enforcement, P12; a designated default, P5; a named
   exit required, P4; a match per pattern, P10), the item says so, and the others hold a fixed tag
   or refuse per value. Every cell left to be confirmed is collected in "Vendor facts to confirm".
   P14 grades no family: it takes one family's word out of released names.
3. **Placement ladder.** Rung 3: P1, P13 (`defaulted field`). Rung 5: P2, P3, P5, P9, P10, P11,
   P12 (`extend`; P10 and P11 also deprecate released members or meanings), P4, P6, P7, P8 and
   P14 (`deprecate`). No rung 6: each concern has an owning protocol; P2 keeps the session read on
   `SiteToSiteVpn` as an optional member.
4. **Correct home.** All in `testprotocols`, apart from P6's operation, P11's reader and the
   changes to `testoperations.homing` (P1, P3) and `testoperations.segmentation` (P11, P14), which
   follow the records they read or, for P14, are the operations renamed.
5. **Overlap with capability protocols.** P6's operation reads `WanUplinks` and replaces a member
   that answered the same question by a pick; P10's new URL pair replaces the released two-action
   URL members, deprecated beside them; P4's record leaves `FlowMatch` and `UplinkSelectionRule` as
   they are.
6. **Overlap with operations.** `measure_failover_convergence` (P6), `set_subnet_advertised`,
   `home_client`, `realize`, the module docstring and their private helper (P3), `verify_home` and
   `HomeDetails` (P1), `build_deny_rule` and `find_matching_deny` (P11), and `SpokeCandidate` and
   `select_roles` (P14) change. One operation is added, `carrying_uplinks` (P6). Question 12's
   three operation checks are in the items: P1 (`verify_home`), P3 (`home_client`, `realize`,
   `set_subnet_advertised`), P6 (`carrying_uplinks`, `measure_failover_convergence`) and P11 (the
   two segmentation operations).
7. **One consumer, and why now.** The evidence is the reference drivers of each domain's reviewed
   families, which met each case and had to read it; every count is from the reference corpus.
   P2 states its corpus impact per archetype set against each core threshold and is placed as an
   optional member below it. P4's class of uplinks is a concept one of five appliance families
   is recorded holding as an exclusion's exit, and two more may (Device checks, 3), added only so that an existing member's exit can be stated where the device holds a
   class. P10's `DEFER` and `DEFER_LOGGED` rest on one family, the two-stage family, and are
   admitted only so that an existing member, the released allow list, has one meaning there.
   P10's `ALERT` rests on one family, the custom-category family, and is admitted so that a
   capture-and-restore of its URL list keeps a monitored pattern the released members drop.
   Why now: the merged proposal's members are unreleased and change
   free before 0.14.0; the released members touched here are already changing in the same
   release.
8. **Every write verifiable.** `set_url_patterns` / `get_url_patterns` (P10); `set_vpn_exclusions` /
   `get_vpn_exclusions(form="current")` with the exit (P4); `set_vpn_config` / `get_vpn_config`
   (P3); `set_default_uplink` / `get_default_uplink` (P5); `set_group` / `get_group` and
   `list_groups`, `remove_group` / `list_groups`, `remove_registration` / `get_online_users`,
   `remove_endpoint` / a registration attempt of the removed user, refused (P7; `remove_registration`
   refused on the PBX family); `bring_wan_down`
   / `bring_wan_up` / the gateway's and the twin's WAN reads (P8). Without a paired read, as
   released: `delete_route` on the archetypes that compose `IpRouting` (a `GAPS.md` entry, P7) and
   `remove_policy` (P8). `set_url_patterns` states its failure outcome (P10). The
   driver-facing rule "Reads back" makes a write reach only what its read reports back; P11
   amends the docstrings that contradict it.
9. **Precise types.** Every closed set is an enum (`VpnPeerKind`, `ExclusionExit`, `WebAction`,
   `UrlMatch`, `UrlMatchKind`, `TrafficLogging`, `CapacityEnforcement`, `AdminStopBasis`), or a
   `Literal` for the ladder's `form` selector (P4), the first use, recorded by a dated line; the
   plain `Enum` in `str | UplinkClass | ExclusionExit` follows `LoginSource = str | LocalAccounts`,
   and the class of uplinks is a record of its own, so no uplink name equals it. Records are
   frozen dataclasses where new (`VpnExclusion`, `UplinkClass`, `CarryingUplinks`, `UrlPattern`,
   `UrlPatternList`, `DeclaredCapacity`); `VpnExclusion` compares by field and does not hash
   (its `match` is a `FlowMatch`, a record that does not hash), as `HomeVerification`, whose `peer_states`
   is a dict, does not; open values are `str` (a pattern, an uplink
   name, a group identifier, an address of record) or `int` (`priority_level`, `deadline_ms`);
   each `None` has one stated meaning (`RedundancyGroup.interface` and *interface*: "holds no
   interface"; the pair reader's `None`:
   "logs, level not stated").
10. **Proportionality.** Fourteen items with one origin and one deadline. No enum gains the open
    `OTHER` question 10 rejects or a raw-word companion (`HostAttachment.OTHER` names a closed
    case); P9 admits a member per recorded origin and medium, and argues both clauses of UM-P9's
    fallback prompt. `priority_level` is the device's own number, not a member per vendor level. P3
    models one form rather than adding a pair; P4 adds one record rather than a field on a shared
    match, and its class exit one single-field record holding a set of labels, the family-wide
    wildcard read as the existing `DEVICE_CHOICE`, the labels a `frozenset` with no code in the
   record, the exits that hold more raising; P10 leaves the category actions to the proposal to follow. No transition code in `testprotocols`.
11. **Method grain.** *Orthogonal*: P10 deprecates the released URL members that would write
    the same setting as the new ones; P4's exit is a field of the exclusion, so a steering rule's
    destination keeps its one writer, and a class exit is the device's own labels, not a second
    writer of the uplinks' transport; P8's `remove_policy` reaches one object kind by its name and
    is refused whole where another member writes that kind; P7's SIP removals are two members, one
    transition each; P3's flag yields to `set_bgp_config`
    where the object is shared. *Orchestration*: P6's operation owns its bounded wait and P3's
    operations their withdraw-before-delete order; no member waits.
12. **Unambiguous members.** Per item: P1, *Identity* (the kind is a key part) and the operation
    checks of `verify_home`; P2, *Identity* and *Values carry their meaning* ("not resolved"; one
    grain per family); P3, *One meaning* (advertisement of local subnets, one form); P4, *Ask or
    tag* (the exit is asked, the device's choice an explicit member), *Values carry their meaning*
    (a class is a set of labels `UplinkStatus.transport` reads, never one uplink; the whole-category
    wildcard is `DEVICE_CHOICE`), *One meaning*
    (`FlowMatch` stays a match), *Identity* (the match is the key; a class exit is the device's
    labels) and *One device list* (exclusions and steering rules in one policy list); P5, *Values carry their meaning*; P6, *One meaning* (a role per uplink, not one name);
    P7, *Identity* and *One meaning* (a removal acts on one object; a user account and a device
    registration removed by two members); P8, *Identity*; P9, *Values carry their meaning* (a member per recorded word;
    `UNKNOWN` and `None` per host apart); P10, *One meaning* (`ALLOW` one meaning against category blocks), *Values carry their meaning*
    (each `WebAction` states its precedence over a category action), *Ask or tag* (the action
    asked; the match asked per pattern or tagged) and *Identity* (a pattern's key); P11, *Values carry their meaning* and
    *Ask or tag*; P12, *Ask or tag*, `UNSTATED` where no source states the enforcement; P13, *Ask or
    tag*; P14, none (a rename for question 0, no behaviour changes). *Omission*: P3. *Partial
    reads*: P3 (non-local prefixes are not subnets), P5 (the uplink reads leave none out), P10 (the
    reads refuse where the caller could not see a left-out entry). *One device list*: P3 (the BGP
    second writer), P4 (exclusions and steering rules in one policy list on three families, both sides' members
    stating the mark and the refusal), P10 (an order it cannot state; the
    firewall list the business-policy family shares; the settings objects shared with the category
    members), and the concerns of
    Out of scope. The driver-facing rules each item cites:
    "Ambiguous object" (P1); "Named statistic" and "Nothing picked" (P2); "Reads back" and "Matched
    by key" (P3); "Matched by key", "Reads back", "Read and write reach" and "Ambiguous object"
    (P4); "Ambiguous object" and "Nothing
    picked" (P5); "Nothing picked" (P6); "Matched by key", "Nothing picked" and "Ambiguous object"
    (P7); "Read and write reach" and "Nothing picked" (P8); "Matched by key", "Reads back", "Read
    and write reach", "Nothing picked" and "Ambiguous object" (P10); "Reads back", "Nothing picked" and "Ambiguous object"
    (P11).

## Open points for the maintainer

Where an item's shape is a choice, the item takes the choice below, and the maintainer confirms or
picks the alternative.

1. **P1**: `kind` is a defaulted field (`SITE`), true of every driver that meets UM-P6; the
   alternative, a required keyword-only field, breaks every constructor of the released record.
   A third-party VPN peer configured on the device is `GATEWAY`; the alternative is a fourth
   member for it. `kind` joins the key, since a gateway and a site may share a name.
   `verify_home` judges site peers, an `UNKNOWN`-kind record counting against the verdict; the
   alternative keeps the verdict over every record, gateways included.
2. **P2**: one span tag per record: `UNSTATED` where the source states a window for some figures
   and not for others, and `DEVICE_WINDOW` where it states a device-fixed window for each figure,
   of different lengths, with each figure's window in the driver's docstring; the alternative is
   a span tag per figure. A family with several grains reports the grain that includes the
   others, or refuses; the alternative is a grain the caller asks for. The session read is an
   optional member of `SiteToSiteVpn`; the alternative is a tier of its own. Under
   `DEVICE_WINDOW` with lengths that differ per figure, a test cannot read each figure's window,
   which is only in the driver's docstring; the per-figure tag would make it readable.
3. **P4**: the exit is a required field of a new `VpnExclusion`, reached by widening the released
   write and an opt-in selector on the read; the alternative, a defaulted field on `FlowMatch`,
   is not taken (a match-only record shared with steering rules, and a defaulted choice). The
   selector is `form: Literal["legacy", "current"]`, the ladder's own spelling and the first
   `Literal` in the contract, recorded in `docs/architecture/precise-types-design.md` as an
   exception confined to the ladder's selector (a closed set of values stays an enum); the
   alternative is a two-member enum.
4. **P6**: the operation `carrying_uplinks` lives in `testoperations.sdwan`, and
   `measure_failover_convergence` gains a keyword-only form with `uplinks=` and a required
   `deadline_ms=`; the alternative is a new operation for the convergence measurement.
   `carrying_uplinks` partitions one field, at the edge of plumbing, kept as the named
   interpretation "Nothing picked" asks for; the alternative is a sentence telling tests to
   partition `get_uplinks()` themselves.
5. **P10**: the released URL members are deprecated beside the new pair; the alternative keeps
   them as views of the block and allow subsets, which leaves two writers of one setting. A family
   that evaluates URL patterns by action precedence refuses a request in another order. The match
   is an optional field of the pattern, required where the family holds it per pattern and
   refused where the family fixes it; the alternative is a required field on every family, the
   fixed match passed back as given.
6. **P11**: malware detection is named `DETECTION`, after `IntrusionMode`. The segmentation
   operations take the blocking form as a keyword typed `RuleAction`; the alternatives are a
   separate reject builder, or a two-member enum of blocking forms.
7. **P12**: the read returns `DeclaredCapacity` (the figures and the tag); the alternative, a
   defaulted tag on `UplinkCapacity`, would put a field the write cannot take on the write's
   record.
8. **P9**: the member lists are the item's: every origin and medium a reviewed source is
   recorded printing gets a member, two standards on one medium share it, a word that fixes no
   medium is named for its standard, and USB is not admitted; further words come by later
   proposals (Device checks, 6).
9. **P7**: the unreleased `remove_member` and `remove_host_override` take the whole record
    (`BridgeMember`, `DnsHostOverride`), as their `add_` members do; the alternative adds a
    `kind` or an `address` parameter beside the name. The aggregation group gains a `group_id`
    and keeps `name` as its description after the period; the alternative, narrowing `name` to the
    identifier, would leave no field for the description. A device registration is removed by a
    member of its own, `remove_registration`; the alternatives, a keyword on `remove_endpoint` or a
    syntactic rule on *endpoint*, keep two transitions in one member or fail because a user name
    may take the address form. `delete_route` keeps *destination* as its key and refuses two
    routes to it; a re-key waits on a static-route read.
10. **P3**: one form is modelled, the advertisement of local subnets, and the device's own
    prefix list is reached only through its entries for local subnets; the alternative is a pair
    for the prefix list, refused whole on the families that hold none. Where the overlay's
    object is also `BgpConfig.advertised_networks`, `set_bgp_config` owns it; the alternative,
    `set_vpn_config` as owner, would let a flag rewrite a list another member states whole.
11. **P10**: until the read of left-out entries of the proposal to follow covers
    `ContentFiltering`, `get_url_patterns` refuses on a unit where it would leave an entry out, so
    that it does not look complete when it is not (question 12, *Partial reads*). The alternative
    is to ship it leaving entries out with the docstring as the only statement, which question 12
    makes a condition on an added member.
12. **P14**: the period keeps the released field declared, so construction, the field read,
    `fields`, `asdict`, `repr` and `replace` by the released field work unchanged, and `model` is
    a read-only property; the record's keyword is marked for type checkers only, and `replace` by
    `model` raises `ValueError` until the removal. The alternative, `model` as the field at once
    with the released name a warning property, changes `asdict` keys and breaks `replace` by the
    released field at once.
13. **P8**: `WanLinkAdmin`'s `label` is renamed `uplink` by deprecation, for the *Identity* check:
    a parameter named for a label, used as a selector, names the wrong thing; the lighter
    alternative is a docstring sentence saying the label is the uplink or connection name, with no
    keyword change.

## Device checks

Each is made on a device or in the family's documentation by the reference driver, recorded per
family with its source, and not guessed; until it is made, the driver acts as stated.

1. **P1**: for each family that can hold an IPv4 and an IPv6 session to one peer over one uplink,
   whether its printed tunnel identifier includes the address family. Until then a driver that
   meets two such sessions refuses `get_vpn_peers`, naming the peer.
2. **P2**: for each family, the grain of its overlay figures, the statistic and measuring side its
   documentation names, and the window it states per figure; for the three managed-router
   trigger families, what a printed probe result covers. Until then the family refuses the
   session read.
3. **P4**: for each appliance family, whether an exclusion holds its own exit, leaves by the
   device's choice, or must name its exit, or names a class; for a family whose exit is a
   class, whether its class vocabulary is the one its `UplinkStatus.transport` reads, how a WAN
   link it steers by maps to an uplink, and how many units hold an exit the record does not state
   (backup paths, failure paths, a wildcard other than the documented whole-public-category form, a mix
   of a direct and an overlay path); for the path-policy family, that "public" names the circuits
   it breaks out to the internet by; for the business-policy family, that its link steering,
   the automatic mode included, applies to the direct breakout, how a WAN link it steers by maps
   to an uplink, and whether its `UplinkStatus.transport`
   should carry the transport group, where its evidence names no transport word (P4's evidence);
   for the data-policy family, whether the NAT action combines with a colour list in one
   sequence, and which transport a sequence with the NAT action and no colour action leaves by
   (whether it is the device's own selection, its `DEVICE_CHOICE` form); until both are recorded
   that family writes no new exclusion, a named uplink, a class and `DEVICE_CHOICE` all refused
   per value. Until then the driver
   writes only the exit form its source states and refuses the others per value, and its
   current-form read raises naming an exclusion whose exit it cannot state ("Ambiguous object").
4. **P11**: for each family, the shaping priority levels it holds, whether a rule can itself be
   set to answer the sender (a reject action, or an option on its deny), and whether its
   anti-malware has a detect-only mode, and whether each family's priority value is a number.
   Until then the priority read raises on a rule whose value has no documented neutral level,
   and `REJECT` and `DETECTION` are refused per value; a family whose levels are words refuses
   `priority_level` per value until a proposal retypes it.
5. **P10**: for each appliance family, the actions it holds per URL pattern, and
   how a pattern matches (per pattern or fixed, and which); on the business-policy family,
   whether the URL rules sit in the outbound firewall list the firewall members write, whether a
   host-name rule matches subdomains, and whether an allow rule overrides a category block; on
   the allow-list family, that an allowed pattern escapes a category block; on the
   custom-category family, that a custom category's precedence over a predefined one holds on the
   SD-WAN appliance; on the two-stage family, the exemption's default scope and whether the
   exemption skips antivirus scanning, that the scope narrowed to the category filter reads
   back, and that monitor, like allow, hands the URL on to the category filter (until then
   monitor is read as `DEFER_LOGGED` from the CLI reference's parallel wording, "Allow matches
   (with log)" beside allow's "Allow matches (no log)"); on the regular-expression and business-policy families, which object holds the
   categories beside the URL entries. Until then a family whose match is not documented reads
   `UNSTATED`; the business-policy family's URL members act as P10 states for the shared list
   and refuse `ALLOW`; the two-stage family's read raises on an exemption held with no scope of
   its own. The business-policy family's check of whether an allow rule overrides a category
   block blocks the `feat:` PR: until it is settled, `get_url_patterns` raises on every unit
   holding an allow rule, which the released write creates.
6. **P9**: for each routing family, the origin words its route tables print; for each CPE family,
   the attachment media it documents per host. A recorded word gets a member named for its
   protocol, route kind or medium by a later proposal; until it lands, the driver reads it
   `UNKNOWN` and lists it.
7. **P12**: for the two appliance families whose declared bandwidth is not stated to cap traffic,
   whether it does. Until then the declared read tags it `UNSTATED`.

## Vendor facts to confirm

Every vendor fact an item leaves open, in one place so that each can be settled with its
published source or a device check. The family is the one the item's Neutrality evidence names
for the fact; the facts the evidence cites with a source are settled there.

| Item | Fact | What would settle it | Until then |
| --- | --- | --- | --- |
| P1 | Whether a phase-1 tunnel outside the SD-WAN members of the evidence's family is a `GATEWAY` peer or left to the routing reads | A device check of the tunnel status read and what it covers | a tunnel the driver cannot place reads kind `UNKNOWN` (P1), counted against `verify_home` |
| P1 | The IPv4 / IPv6 path type in the path records of the evidence's family | The path record's published schema | a dual-stack unit refused (Device checks, 1) |
| P2 | The statistic and the measured side of the per-member health-check figure of the two families the evidence names | The health-check monitor's field descriptions, or the SLA page naming the statistic | the figure reads `None` ("Named statistic") |
| P2 | What the per-uplink family's published overlay figures cover (a window, a current value or a running total) | The figures' published field descriptions, or a device check | the deprecated per-uplink read keeps UM-P11's `CURRENT`; the session read refused (Device checks, 2) |
| P3 | Per managed-router family, the object the overlay's advertised networks are read from | Each router driver names the object it reads, with its command reference | the subnet part refused where the driver cannot name the object |
| P3 | Per managed-router family that advertises from a prefix list, whether the overlay's object is the one `BgpConfig.advertised_networks` writes | Each router driver's command reference, or a device check | every flag change refused per value on such a family that composes `Bgp` |
| P4 | That a business policy's link steering applies to the direct breakout, on the family the evidence names | The current business-policy documentation | as Device checks, 3 |
| P4 | Which uplink carries an excluded flow on the family whose exclusions name none | A device check | as Device checks, 3 |
| P4 | Whether the NAT action combines with a colour list in one sequence, and which transport a sequence with the NAT action and no colour action leaves by, on the family whose exclusion is a data-policy sequence | A device check | a named uplink, `UplinkClass` and `DEVICE_CHOICE` refused per value, so no new exclusion is written; the current-form read raises on an exit it cannot state (Device checks, 3) |
| P4 | Whether the transport group a business policy steers by is the label the family's `UplinkStatus.transport` reads | A device check: the status read beside a policy's transport group | the class exit refused per value and raised on in the read (P4) |
| P7 | Whether the PBX family's REST deletion of a dynamic configuration object reaches a registered contact | The family's driver, with its source, before it refuses `remove_registration` | `remove_registration` refused per value (safe either way) |
| P7 | How a user account is removed on the proxy/registrar family whose documentation read names no command, and on the PBX family | Each family's account or endpoint documentation, or the family's driver with its source | `remove_endpoint` keeps the account removal its released driver performs; the driver records the command with its source |
| P9 | The printed words of label-switched and multicast routes of the two families the evidence names | A route-table capture per family | read `UNKNOWN` and listed (Device checks, 6) |
| P9 | An empty interface field for some hosts on the family the evidence names | A recorded host-table reply | that host's `attachment` reads `None` |
| P10 | The exemption's default scope on the two-stage family, and whether it skips antivirus scanning (two vendor texts disagree) | A device check: an exemption written with no scope, read back | the read raises on an exemption held with no scope of its own; `ALLOW` written with the scope narrowed to the category filter (P10) |
| P10 | Whether an allow rule overrides a category block on the business-policy family | Its URL-filtering documentation, or a device check | `ALLOW` refused per value, the read raises on a held allow entry; the released `set_url_rules` keeps its released behaviour (P10) |
| P10 | That an allowed pattern escapes a category block on the allow-list family (read from the stated order), and that a custom category's precedence holds on the custom-category family's SD-WAN appliance | A device check per family | `ALLOW` held as the evidence reads (P10) |
| P10 | Whether the appliance of the family whose URL profile holds continue and override enforces them | The appliance's URL-filtering documentation, or a device check | patterns under those actions not reported and left alone; the URL read refuses on a unit that holds one (P10) |
| P10 | On the business-policy family, that the URL rules sit in the outbound firewall list, and whether a host-name rule matches subdomains | Its current URL-filtering and firewall documentation, or a device check (Device checks, 5) | the shared list's refusal and the name mark as P10 states; `match_kind` reads `UNSTATED` |
| P10 | What the regular-expression patterns of one family are matched against (host, server name or URL; anchored or not) | Its URL-filtering documentation, or a device check | `match_kind` reads `UNSTATED` |
| P11 | The access-list rule actions of four router families and of the switch groups | Each family's command reference | `REJECT` refused per value |
| P11 | The malware modes of the families not recorded | Each family's anti-malware documentation | `DETECTION` refused per value |
| P11 | A DHCP range label or reservation name the plane requires or does not hold | That family's DHCP schema | a value the driver cannot make read back refused per value ("Reads back") |
| P12 | What a circuit's declared values do with its QoS off | The circuit's QoS documentation, or a device check | reads `UNSTATED` |
| P12 | Whether the annotated bandwidth fields are ignored on write, and where the declared bandwidth is written instead | A controller check: write the fields with a newer API version and read them back | a declared write refused per value where the driver cannot make it read back ("Reads back") |
| P12 | Whether the user-defined bandwidth only feeds path selection | A device check | reads `UNSTATED` (Device checks, 7) |
| P13 | The neighbour's shutdown setting in the configuration read, for two families | Each family's BGP configuration reference | `admin_stopped` and its basis read `None` |

## Round 2 — response to conditions

Every item above is revised in place.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P4) | The data-policy family is added with its published exclusion form: a sequence with the NAT action is an exclusion, its colour actions are steering, in one sequence list. A colour list is an `UplinkClass` over the colours its `UplinkStatus.transport` reads (UM-P3's evidence). Its exclusions are rules of the list `set_uplink_selection` writes. Whether the NAT action combines with a colour list in one sequence, and which transport a NAT sequence without one leaves by, are device checks; until then the family refuses `UplinkClass` and `DEVICE_CHOICE` per value and its current-form read raises on an exit it cannot state. Counts: an exit per exclusion on 3 of 5; 3 families with exclusions in the steering list. | P4 *One device list*, Affected, Neutrality evidence; Device checks 3; Vendor facts to confirm |
| C2 (P4) | `SdwanPolicyManager.get_uplink_selection` and `set_uplink_selection` neither report nor write a rule carrying the exclusion members' mark, as their docstrings state; `set_uplink_selection` refuses per value, naming the rule, a request that does not determine its rules' position relative to a held marked exclusion. Recorded under *Changed* and *Breaking for driver authors*. | P4 *One device list*, Placement, Affected, Migration |
| C3 (P10) | On the business-policy family, `L3Firewall`'s outbound pair and `L7Firewall` leave the marked URL rules out of their reads and writes, refuse per value a request that does not determine its rules' position relative to a held marked URL rule, and refuse where the rule names cannot carry the mark. Recorded under *Changed* and *Breaking for driver authors*. | P10 *One device list on the business-policy family*, Placement, Affected, Migration |
| C4 (P7) | Evidence per recorded voice family: the proxy/registrar removes a registration apart from the account by its location-table command, which deletes the address of record's record with all its contacts, and its location dump shows the removal; the PBX documents no removal of an inbound registration (its one unregister action is outbound), so `remove_registration` is refused there, and its contact read backs `get_online_users`. During the period a `remove_endpoint` call whose name answers only to a registration is refused on the PBX family. Account removal on two families is to be confirmed by their drivers. | P7 Proposed design, Checks, Affected, Neutrality evidence; Reviewer question 8; Vendor facts to confirm |
| C5 (P2, P10) | The companion reference implementations of P10's URL pair and P2's session read are a condition on the `feat:` PR, in the plugin driver shape and acknowledging every call, quoting "The reference corpus" of `docs/archetypes/README.md`. | "Release and migration" |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P1) | `verify_home`'s docstring loses its vendor word; P14 now covers it, and states that a search of `packages/testoperations/src` finds no other such text. | P1; P14 Item, Need, texts, Placement, Neutrality evidence |
| N2 (P6) | The wait ends when `impaired_wan` is in `not_carrying` and another uplink is in `carrying`. | P6 Proposed design |
| N3 (P3) | Each family's subnet-advertisement form, with its source, for the three families not recorded, is a line of the `feat:` PR. | "Release and migration" |
| N4 (P7) | The confirming observation for `delete_route` during the `GAPS.md` entry's period: a reachability probe toward *destination*. | P7 Proposed design, Verification |
| N5 (P11) | Device check 4 asks whether each family's priority value is a number; a family whose levels are words refuses `priority_level` until a proposal retypes it. The field is not retyped here. | P11 Proposed design; Device checks 4 |
| N6 (P11) | After the period `L3Rule.traffic_logging` defaults to `TrafficLogging.OFF` (rule C3 of the precise-types design: a released default keeps its typed form). An unrecognised logging or action word makes the read raise ("Unrecognised word"). | P11 Proposed design |
| N7 (P7) | At removal `remove_group(*, group_id: str)` is keyword-only, so the released first position never changes its meaning. | P7 Proposed design, register row, Consumer action; the open point is removed |
| N8 (P8) | The rename is kept; its reason is in P8's question 10 line. | P8 Checks |
| N9 (P4) | No change needed. | — |
| N10 (P2) | Open point 2 names the consequence of `DEVICE_WINDOW` with lengths that differ per figure. | Open points 2 |
| N11 (P6) | The register row of `Router.get_active_wan_interface` says that the removal also waits on a role read for the router twin. | P6 Migration |
| N12 (P10) | `ALLOW` reads "not blocked by the URL list or by a category". | P10 Proposed design |

## Round 2 — notes of the status refresh

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P7) | The PBX refusal is kept; the pages searched are named, and the REST interface's deletion of a dynamic configuration object is recorded as an open fact, confirmed by the family's driver with its source before it refuses `remove_registration`; the interim is the refusal. | P7 Neutrality evidence; Vendor facts to confirm |
| N2 (P7) | The `remove_endpoint` narrowing on the PBX family is a *Changed* line beside `set_group` and `delete_route`. | P7 Migration |
| N3 (P4) | The data-policy family's interim is stated in one place: until device checks 3 are recorded no new exclusion is written there, a named uplink refused too, since the source states no exit form for a NAT sequence. | P4 Affected, Neutrality evidence; Device checks 3 |

## Outcome

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted | 2026-12-07 | the item's device check 1; its vendor facts to confirm; the `GAPS.md` entry for the dual-stack units `get_vpn_peers` refuses |
| P2 | accepted | 2026-12-07 | the item's device check 2; its vendor facts to confirm; the companion reference implementations of the session read |
| P3 | accepted | 2026-12-07 | its vendor facts to confirm; each family's subnet-advertisement form, with its source, for the three families not recorded |
| P4 | accepted | 2026-12-07 | the item's device check 3; its vendor facts to confirm; the `GAPS.md` entry for the exclusion exits the record does not state |
| P5 | accepted | 2026-12-07 | none |
| P6 | accepted | 2026-12-07 | none |
| P7 | accepted | 2026-12-07 | its vendor facts to confirm; the `GAPS.md` entry for a static-route read on the archetypes that compose `IpRouting` |
| P8 | accepted | 2026-12-07 | none |
| P9 | accepted | 2026-12-07 | the item's device check 6; its vendor facts to confirm |
| P10 | accepted | 2026-12-07 | the item's device check 5, its business-policy check first; its vendor facts to confirm; the companion reference implementations of the URL pattern pair |
| P11 | accepted | 2026-12-07 | the item's device check 4; its vendor facts to confirm |
| P12 | accepted | 2026-12-07 | the item's device check 7; its vendor facts to confirm; the dated note in the `SPLITS.md` entry of UM-P1 |
| P13 | accepted | 2026-12-07 | its vendor facts to confirm |
| P14 | accepted | 2026-12-07 | none |

---

## Review response (testprotocols review team, 2026-12-07)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | a defaulted key tag (rung 3); the `verify_home` verdict is restated over site peers and passes the operation checks |
| P2 | accept with conditions | yes | the key and grain rules hold; optional placement argued from counts; the companion-driver condition needs the acknowledgement terms (C5) |
| P3 | accept | yes | one form, omission refused, BGP owner stated; the homing order is fixed |
| P4 | accept with conditions | yes | design sound; one reviewed family shares the steering list and is missing from the evidence (C1); the steering members the shared list changes are not recorded (C2) |
| P5 | accept | yes | `UNKNOWN` keeps one meaning; the undesignated default gets its write |
| P6 | accept | yes | the deprecation and the role read are sound; the bounded wait owns its exits |
| P7 | accept with conditions | yes | the keys are stated and complete; `SipServer.remove_registration` has no neutrality evidence across the voice families (C4) |
| P8 | accept | heavier than needed | the `remove_policy` period is sound; the `WanLinkAdmin` rename adds a period that a docstring sentence would give as well (N8) |
| P9 | accept | yes | members follow UM-P9/UM-P10 admission; `HostAttachment.OTHER` names a closed case |
| P10 | accept with conditions | yes | sound action/match model; the business-policy family's shared list changes `L3Firewall`/`L7Firewall`, which are not recorded (C3); core companion condition (C5) |
| P11 | accept | yes | each value has one meaning after a `STANDBY`-style period; the docstrings that contradict "Reads back" are amended |
| P12 | accept | yes | enforcement is a result tag; one writer kept |
| P13 | accept | yes | the basis tag names the source of `admin_stopped` |
| P14 | accept | yes | the vendor word leaves the released names; the period keeps every released use working |

### 0. Neutrality
Met. No organisation, site, host, address, person or ticket identifiers. Vendor and tool names appear only inside the Neutrality evidence paragraphs, with two exceptions, and neither breaches the rule:
- "the Linux twin": the repository's established name for `SdwanRouterDevice`, used in the released `devices/sdwan.py` and in the merged designs.
- HomePlug, UPA and MoCA in P9's code comments: industry standards, used as RFC numbers are used, and already present in merged proposals.

The use-case id is the merged proposal's sweep id. P14's released identifiers appear only in its Neutrality evidence. PR #120 adds one file, as `KIND=proposal` expects.

### 1. Recorded decisions
Every reopening is explicit and argued with new evidence:
- UM-P1's capping sentence (P12).
- UM-P4's undesignated default (P5).
- UM-P6's refusal and key (P1).
- UM-P7's absent-object sentence for subnets (P3).
- UM-P8's source (P13).
- UM-P11's key, refusal and core basis (P2, answered with recorded counts).

Two changes to the precise-types rule are argued and recorded by dated lines in `docs/architecture/precise-types-design.md`:
- P4's `Literal` `form` selector. It is the ladder's own spelling in `docs/proposals/README.md` ("an opt-in selector: `form="legacy"`"), confined to that selector.
- P5's third source of `UNKNOWN`. It does not breach rule 1 of "The cannot-tell member": disagreeing indicators are not a state the enum lacks.

P9 argues both clauses of UM-P9's fallback prompt. P11 follows the `UplinkState.STANDBY` precedent. No silent reopening.

### 2. Vendor and tool neutrality
The reviewed lists are the recorded ones: 5 SD-WAN appliance families, 8 managed-router families, 5 CPE families and the switch groups. The voice list is in `docs/architecture/precise-types-families.md` §3 (a proxy/registrar and a PBX). Two gaps could change a decision:
- **P4, Catalyst SD-WAN** (C1). The evidence says "not recorded". But the published centralized data policy holds, in one sequence list, both the NAT VPN (DIA) action and the local-TLOC / preferred-colour steering actions: "Enables NAT functionality, so that traffic can be redirected directly to the internet…" and "Enables sending packets to one of the TLOCs that matches the color and encapsulation." (Cisco Catalyst SD-WAN Policies Configuration Guide, IOS XE 17.x, "Centralized Policy", <https://www.cisco.com/c/en/us/td/docs/routers/sdwan/configuration/policies/ios-xe-17/policies-book-xe/centralized-policy.html>, read 2026-12-07). The reference corpus (commit 1008aa9) also has this family's exclusion write and steering write on one published policy feature. So this is likely a third family whose exclusions share the steering list. Its exit is likely a class of uplinks by colour. The page does not say whether the NAT action combines with a local-TLOC list in one sequence; that combination is a device check.
- **P7, `SipServer.remove_registration`** (C4). There is no voice-family evidence at all.

The other "not recorded" cells are covered by a stated interim refusal and do not change a decision (N3, N9).

### 3. Placement ladder walked
Met for every item. The rungs named match the designs:
- Rung 3: P1, P13.
- Rung 5 `extend`: P2, P3, P5, P9, P10, P11, P12.
- Rung 5 `deprecate`: P4, P6, P7, P8, P14.

Each rung-5 item says why no lower rung fits. I searched for a cheaper rung on each:
- P4 rejects a defaulted exit on `FlowMatch` correctly: the record is shared with `UplinkSelectionRule`, and the default would be a defaulted choice.
- P10 cannot be a defaulted field on `UrlRules`: that record has no per-pattern action.
- P2 stays on `SiteToSiteVpn` rather than going to rung 6.

Every rename or retype names its procedure. The `testoperations` callers are named:
- `measure_failover_convergence` (P6): both forms checked at run time.
- `build_deny_rule` and `find_matching_deny` (P11).
- The homing operations (P1, P3).
- `SpokeCandidate` and `select_roles` (P14).

No exclusion operation exists (I confirmed this in the index). P7's `remove_group` reuses the released first position at removal; open point 14 records this (N7).

### 4. Correct home
Met. The contracts are in `testprotocols`. Logic is in `testoperations`: `carrying_uplinks`, the bounded wait, the homing order, `l3_rule_traffic_logging` and the segmentation keywords. The P14 constructor and warnings sit in `testoperations`, so C1 and C5 hold.

### 5. Overlap with capability protocols
P10 deprecates the released URL pair, so each setting has one writer. P6's replacement reads `WanUplinks` and does not duplicate it. P12 keeps one writer per device setting. One overlap is not fully worked through: the shared device lists in P4 and P10, under question 12 below (C2, C3).

### 6. Overlap with operations
The operations that change are all named (the document's question 6). `carrying_uplinks` partitions one field. It is kept as the named interpretation that "Nothing picked" asks for, not a duplicate.

### 7. One consumer, and why now
The substitute is the reference drivers of each domain's reviewed families. Each met the case it describes, and the counts are against the reference corpus (commit 1008aa9). Accepted per item:
- **P2**: the item's recorded counts are below the core threshold on both sets (appliance 2 of 5 under the item; router 2 of 8). Placing it as an optional member with the "implements or refuses with its source" condition is the right result for below-threshold counts.
- **P10**: 5 of 5 appliance families implement the released URL pair today, so the new pair is core. Its companion condition needs the acknowledgement terms (C5).
- **P4**: the class of uplinks, and **P10**: `DEFER`, `DEFER_LOGGED` and `ALERT`. These rest on one family each. Question 12 admits them because they make an existing member unambiguous rather than adding a concern.
- Why now: the merged proposal's members are unreleased.

### 8. Every write verifiable
Members judged:
- `set_vpn_config` ↔ `get_vpn_config` (P3). The prefix-list mapping says what reads back. The released multi-step failure outcome stands.
- `set_vpn_exclusions` ↔ `get_vpn_exclusions(form="current")` (P4).
- `set_default_uplink` ↔ `get_default_uplink` (P5).
- `set_group` ↔ `get_group` / `list_groups`; `remove_group` ↔ `list_groups` (P7).
- `remove_registration` ↔ `get_online_users`; `remove_endpoint` ↔ a refused registration attempt, a named observation (P7).
- `bring_wan_down` / `bring_wan_up` ↔ `WanSession.get_wan_state` or `Router.get_wan_interface_status` (P8).
- `set_url_patterns` ↔ `get_url_patterns`, with the failure outcome stated (P10).
- P11's writes ↔ their paired reads.

`remove_policy` has no read, as released, and is deprecated. `delete_route` has no read on the archetypes that compose it. It gets a `GAPS.md` entry but no named confirming observation (N4). No member promises the resulting state or asks for a read-back.

### 9. Precise types
Met:
- Every closed set is an enum, apart from the recorded `Literal` selector.
- New records are frozen dataclasses with no code. `VpnExclusion` is documented as non-hashing.
- `str` is used only for open values.
- Each `None` has one stated meaning: P2's "not resolved", P7's "no interface", the P11 reader's "logs, level not stated".
- `str | UplinkClass | ExclusionExit` follows `LoginSource`.

`ShapingRule.priority_level: int` rests on a scale no family is recorded for yet (N5). `L3Rule.traffic_logging`'s form after the period is not stated (N6).

### 10. Proportionality
No `OTHER` for open words and no raw-word companion. `HostAttachment.OTHER` names a closed remaining case: the data model's own `Other`, alongside the medium members. No runtime code in `testprotocols`; P7's and P8's warnings are the driver's, as UM-P3's are. The `priority_level` number avoids a member per vendor level.

P8's `label` → `uplink` rename is heavier than needed. It adds a keyword to every implementer and a period, for no check a type checker gains over a docstring sentence (N8, open point 13). P14's hand-written constructor is heavy but argued as the least that keeps `replace`, `asdict` and positional construction working.

### 11. Method grain
- **Atomic.** No new windows. The homing operations now withdraw before they delete (P3), which removes the window where a stale admitting entry remained.
- **Orthogonal.** One writer per concern: P10 deprecates the second URL writer; P12 keeps one capacity writer; P3 makes `set_bgp_config` the owner where the object is shared. P4 and P10 do not finish the shared-list split for the *other* writers of the list (C2, C3).
- **Covered.** P2's optional placement follows its count.
- **Orchestration.** P6's wait is in the operation. It is bounded, leaves nothing to undo, and its expiry path is tested (Verification). No member waits.

### 12. Unambiguous members
Checks run per item:
- **P1, *Identity*.** `kind` joins the key. `peer_states` holds one kind. `verify_home` never counts `UNKNOWN` as a site; this matches the released `bool(peers)` behaviour, now over site records.
- **P2, *Identity* / *Values*.** One grain per family. A `None` key part means "not resolved" only. No pick between grains.
- **P3, *One meaning* / *Omission* / *One device list*.** Advertisement of local subnets only, with omission refused per value. Where the object is shared, the BGP owner is named and the VPN write refuses.
- **P4, *Ask or tag* / *Identity*.** The exit is asked, and `DEVICE_CHOICE` is explicit. The match is the key. A class is never resolved to uplinks.
- **P5, *Values* / *Partial reads*.** `UNKNOWN` keeps "cannot tell". The reads leave nothing out.
- **P6, operation checks.** `role_unknown` never ends the wait (N2 on wording).
- **P7, *Identity*.** Complete keys, and both kinds of duplicate are refused. A user and a registration are two members.
- **P8, *Identity*.** The uplink name is the selector.
- **P9, *Values*.** `UNKNOWN`, `OTHER` and a per-host `None` are kept apart.
- **P10, *Ask or tag* / *Identity* / *Partial reads*.** Ask or tag for the action and the match. The key includes the match and the action where they are the caller's. The read refuses where it would leave entries out.
- **P11–P13.** One value per device setting; the tags are on reads only.

**One device list, the gap.** The P4 path-policy and business-policy families, and per C1 likely Catalyst SD-WAN, hold exclusions as rules of the list `set_uplink_selection` writes. On the business-policy family (P10), URL rules sit in the list `L3Firewall` and `L7Firewall` write. Each item gives its *own* member the ownership mark and the "Matched by key" refusal. But each item also changes what the *other* members' reads report: "a rule with it is not reported by `L3Firewall` or `L7Firewall`" (P10), and a marked exclusion is no longer a steering rule (P4). Neither item records that change, or gives those writes the refusal that stops them displacing the new member's entries. The question-12 rule, "a write that would change what another member's read reports is refused", binds both sides (C2, C3).

### Conditions
- **C1 (P4).** Add Catalyst SD-WAN to the evidence with its published exclusion form. A centralized data-policy sequence with a NAT VPN (DIA) action is an exclusion. Its local-TLOC / local-TLOC-list colour actions are steering, in the same sequence list (source in §2 above). State:
  - which exit forms the family holds: a colour list is an `UplinkClass` over the colours its `UplinkStatus.transport` reads, if the device check shows that vocabulary;
  - whether its exclusions are rules of the list `set_uplink_selection` writes.

  If they are, add the family to the *One device list* sentence, the ownership-mark sentence and the Affected counts ("an exit per exclusion on 2 of 5"; "the 2 families whose exclusion is a rule of the steering list"). Add it to Device checks 3 by name.
- **C2 (P4).** On each family whose exclusions are rules of the steering list:
  - add `SdwanPolicyManager.get_uplink_selection` / `set_uplink_selection` to the item's Affected and Placement, and record the change under *Changed* and *Breaking for driver authors*;
  - state in their docstrings that a rule carrying the exclusion members' mark is neither reported nor written by them;
  - state that `set_uplink_selection` refuses per value, naming the rule, a request whose steering rules' position relative to a held marked exclusion is not determined by the request ("Matched by key"; question 12, *One device list*).
- **C3 (P10).** On the business-policy family:
  - add `L3Firewall` (the outbound pair) and `L7Firewall` to the item's Affected and Placement, and record the change under *Changed* and *Breaking for driver authors*: their reads leave out rules carrying the URL members' mark, and their writes leave those rules alone;
  - state that their writes refuse per value, naming the rule, a request whose rules' position relative to a held marked URL rule is not determined by the request;
  - state the same refusal where the family's rule names cannot carry the mark, as the URL members already do.
- **C4 (P7).** Add Neutrality evidence for the split of `SipServer.remove_endpoint` across the recorded voice families: the proxy/registrar (Kamailio or OpenSIPS) and the PBX (Asterisk). For each, state with a source:
  - how a registration is removed apart from a user account, or that the member is refused;
  - that `get_online_users` shows the removal.

  Until this is recorded, the item gives no evidence that the new member means one thing on the families that implement it.
- **C5 (P2, P10; the "Reference corpus, before the `feat:` PR merges" line).** Make the companion reference implementations of P10's core URL pair, and of P2's optional session read, a condition on the `feat:` PR. Each reference driver implements the member, or refuses it with its cited source, in the plugin driver shape. Each acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

### Notes
- **N1 (P1).** `verify_home`'s released docstring opens "MX-side verification". P1 restates that docstring, so take the vendor word out there too. P14's claim that segmentation holds the only such words in `testoperations` is true of identifiers, but not of docstring text.
- **N2 (P6).** Write the wait condition in the partition's terms: "`impaired_wan` is in `not_carrying` and another uplink is in `carrying`". The current "no longer in `carrying`" reads as also satisfied by `role_unknown`, which the next sentence then excludes.
- **N3 (P3).** The subnet-advertisement form of Prisma SD-WAN, FortiGate and Catalyst SD-WAN is "not recorded". The "neither form refuses" fallback covers them, so record each family's form, with its source, at the `feat:` PR.
- **N4 (P7).** `IpRouting.delete_route` has no paired read on the archetypes that compose it. Name a confirming observation for the period of the `GAPS.md` entry, such as a reachability probe toward *destination*.
- **N5 (P11).** No family's shaping scale is recorded (Device checks, 4). Add to that check whether each family's priority value is a number. A family whose levels are words would need `priority_level` to be the device's word (`str`), not an `int` the driver assigns.
- **N6 (P11).** State `L3Rule.traffic_logging`'s form after the period. By C3 it becomes required, or defaults to `OFF`, the typed form of `syslog_enabled`'s released default. Also state that an unrecognised logging or action word makes the read raise ("Unrecognised word" for an enum without `UNKNOWN`), as P10 does for `WebAction`.
- **N7 (P7).** On open point 14: at removal, `remove_group`'s first position keeps its type and changes meaning. That is silent on the description-reading families for a caller that filtered the warning. Rename-then-reclaim, or a keyword-only `group_id` at removal, avoids it.
- **N8 (P8).** The `label` → `uplink` rename (open point 13) costs every `WanLinkAdmin` implementer a keyword and a period. A docstring sentence naming the selector as the uplink or connection name gives a type checker the same.
- **N9 (P4).** Catalyst SD-WAN aside (C1), the other exit forms awaiting device checks are covered by the stated interim refusals.
- **N10 (P2).** Under `DEVICE_WINDOW` with different lengths per figure, a test cannot read each figure's window: it is only in the driver's docstring. Open point 2's per-figure tag would make it readable.
- **N11 (P6).** The `DEPRECATIONS.md` row for `Router.get_active_wan_interface` could say that removal also waits on a role read for the Linux twin, as the item states.
- **N12 (P10).** `WebAction.ALLOW`'s comment says "reachable". On the two-stage family the exemption is narrowed to the category filter, so other inspections may still block. "Not blocked by the URL list or a category" states the promise exactly.


---

## Review response (testprotocols review team, 2026-12-07)

Status refresh after the approve-with-conditions review on 98f8400; not a round.

The delta answers C1–C5 and folds in notes N1–N12. Three note answers revise the design: `remove_group` becomes keyword-only at removal (N7), `traffic_logging` gets a default after the period (N6), and `priority_level` is refused on families whose levels are words (N5). Each takes the form the prior review itself suggested. I checked them in full (below) and they add no member, placement or recorded decision beyond that fold-back.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | carried from 98f8400; the delta only drops the vendor word from the docstring (P14) |
| P2 | accept | yes | prior C5 met: the companion session read is a `feat:` condition, with the acknowledgement terms |
| P3 | accept | yes | carried from 98f8400 |
| P4 | accept | yes | prior C1 and C2 met: the data-policy family is in the evidence, the counts and Device checks 3; the steering members state the mark and the refusal, recorded under *Changed* and *Breaking for driver authors* |
| P5 | accept | yes | carried from 98f8400 |
| P6 | accept | yes | the wait is stated in the partition's terms; the register row names the twin's role read |
| P7 | accept | yes | prior C4 met with sourced voice-family evidence; `remove_group(*, group_id)` at removal is sound (escalated check, no finding) |
| P8 | accept | yes | the rename is argued under *Identity*: a selector named `label` would name an attribute, not the key; it mirrors UM-P3's `wan_label` → `uplink` |
| P9 | accept | yes | carried from 98f8400 |
| P10 | accept | yes | prior C3 and C5 met: `L3Firewall`'s outbound pair and `L7Firewall` state the mark and the refusals on the business-policy family; the core URL pair's companion condition carries the acknowledgement terms |
| P11 | accept | yes | the post-period default follows rule C3; unrecognised words raise; `priority_level` stays an `int`, and families whose levels are words refuse it |
| P12 | accept | yes | carried from 98f8400 |
| P13 | accept | yes | carried from 98f8400 |
| P14 | accept | yes | `verify_home`'s docstring is now in scope; the claim that no other `testoperations` text names a vendor holds (checked against public `main`) |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-07-unambiguous-members-addendum.md:769`, `:824`, `:837`, `:872`, `:3159`, `:3210` |
| C2 | met | `docs/proposals/2026-12-07-unambiguous-members-addendum.md:776`, `:812`, `:816`, `:902` |
| C3 | met | `docs/proposals/2026-12-07-unambiguous-members-addendum.md:1936`, `:2032`, `:2036`, `:2116` |
| C4 | met | `docs/proposals/2026-12-07-unambiguous-members-addendum.md:1287`, `:1399`, `:1427`, `:1447` |
| C5 | met | `docs/proposals/2026-12-07-unambiguous-members-addendum.md:2916` |

- **C1.** The data-policy family is in the Neutrality evidence with its published form. A NAT-action sequence is an exclusion, and local-TLOC actions are steering, in one sequence list. The *One device list* sentence, the ownership-mark sentence and the counts ("3 of 5"; "3 families") include it. Device checks 3 and the vendor-facts table name the open combinations. Until those are recorded, `UplinkClass` and `DEVICE_CHOICE` are refused, and the current-form read raises on an exit the family cannot state.
- **C2.** Placement names `testprotocols.sdwan_policy_manager` (the docstrings). Affected and both changelog sections record the steering members' change. `set_uplink_selection` refuses per value, naming the rule. Where the family's rules cannot carry the mark, all four members refuse.
- **C3.** The same structure is applied to the four firewall members on the business-policy family: Placement, Affected, *Changed* and *Breaking for driver authors*.
- **C4.** I checked the quotes against the published pages:
  - Kamailio's `ul.rm`: "Deletes an entire AOR record (including its contacts)." Its `ul.dump`: "Dumps the content of the location table."
  - Asterisk's `PJSIPUnregister`: "Unregister an outbound registration." Its description reads "Unregisters the specified (or all) outbound registration(s)…".

  The member now states that it removes every contact of the address of record and leaves the account. The refusal on the PBX is sourced, and `get_online_users` confirms on both families. See N1 on the PBX's negative claim.
- **C5.** The condition sits under "Reference corpus, before the `feat:` PR merges". It quotes "Acknowledged calls" and "Write outcome" of `docs/archetypes/README.md`.

### 0. Neutrality
Met. The new vendor and tool names (Catalyst SD-WAN, Kamailio, OpenSIPS, Asterisk, MX) appear only in Neutrality evidence paragraphs, and in the Round 2 response that points to them. Elsewhere the delta uses neutral names: "the data-policy family", "the proxy/registrar", "the PBX", "Appliance-side". P14 now also takes the vendor word out of `verify_home`'s released docstring. A search of public `main`'s `packages/testoperations/src` confirms that docstring and the segmentation module are the only such texts.

### 1. Recorded decisions
No reopening. P11's post-period default is the one rule C3 of `docs/architecture/precise-types-design.md` prescribes: "where the text field had a released default, defaults to the typed form of that default". The `remove_group` change only moves the removal form of a period this item already opened.

### 2. Vendor and tool neutrality
- **P4.** The data-policy family is now evidenced. The interim refusals cover its open combinations, so no decision rests on an unverified fact.
- **P7.** Both recorded voice families are evidenced. The refusal on the PBX rests on a documented absence (N1). A refusal is the safe fallback, so the absence does not change the decision.

### 3. Placement ladder walked
Escalated check of the `remove_group` change at removal. The period form is unchanged: `remove_group(name=None, *, group_id=None)`. At removal it becomes `remove_group(*, group_id)`. That is rung 5 `remove` of a parameter the period deprecated, and the register row names it. A caller using `group_id=` works throughout. A positional caller fails loudly at removal instead of silently selecting by another key. Public `main`'s `testoperations` does not call `remove_group`, `get_uplink_selection`, `set_uplink_selection` or the firewall outbound pair, so no operation needs a fallback.

### 7. One consumer, and why now
- **P4.** An exit per exclusion on 3 of 5 appliance families: one recorded as a class, two that may be (device checks).
- **P7.** `remove_registration` is implemented on the proxy/registrar and refused on the PBX. Neutrality evidence across the recorded voice families is the substitute.

Otherwise as carried from 98f8400.

### 8. Every write verifiable
- `remove_registration` ↔ `get_online_users` on both voice families. The PBX read is backed by the contact listing.
- `delete_route` now names a lever-style confirming observation for the period of its `GAPS.md` entry: a reachability probe toward *destination*.
- The steering and firewall writes keep their released paired reads, which now state what they leave out.

### 9. Precise types
- `traffic_logging: TrafficLogging = TrafficLogging.OFF` after the period: one meaning, the released default's.
- `priority_level: int` is kept, with the word-level families refusing it. That is an explicit gap with a stated retype path rather than an imprecise type.
- `TrafficLogging` and `RuleAction` raise on an unrecognised word ("Unrecognised word"), since neither has `UNKNOWN`.

### 10. Proportionality
P8: the response argues the `label` → `uplink` rename under question 12 *Identity*. A selector parameter named after a device label tells a caller to pass the label, which "Identity" makes an attribute, not the key. That is a static-reading gain a docstring sentence gives less directly, and it matches UM-P3. I accept it as proportionate. The other delta changes are sentences and one default; none adds runtime code to `testprotocols`.

### 11. Method grain
No new windows or overlaps. The steering and firewall members now refuse instead of displacing the new members' entries, which completes the *Orthogonal* split on the shared lists.

### 12. Unambiguous members
- **P4 / P10, *One device list*.** Both sides of each shared list now state the mark, leave the other member's entries out, and refuse a request that does not fix its position. That answers the gap the prior review raised. It is no *Partial reads* finding: the left-out entries are the other member's, read there, under "Read and write reach".
- **P7, *One meaning*.** `remove_registration` is the whole address of record, every contact, and the account stays. One contact of several is stated as not a selector. During the period, `remove_endpoint` is refused on the PBX where only a registration answers, instead of being resolved some other way.
- **P7, `remove_group`.** The first position no longer changes meaning at removal.
- **P11.** A cannot-tell word raises rather than reading as a value.

No finding.

### Conditions
None.

### Notes
- **N1 (P7).** The PBX's "documents no administrative command that removes an inbound registration's contact" is a negative claim backed by one action page. The Asterisk REST Interface also documents `DELETE /asterisk/config/dynamic/{configClass}/{objectType}/{id}`, "Delete a dynamic configuration object" (Asterisk REST API, docs.asterisk.org, read 2026-12-07). Whether that reaches a registered contact is not stated there. Ask the family's driver to confirm it with its source before it refuses `remove_registration`, or name the pages searched. The refusal is safe either way.
- **N2 (P7).** During the period, `remove_endpoint` on the PBX is now refused where only a registration answers. P7's *Changed* line could name this narrowing for consumers next to the `set_group` and `delete_route` entries. The released docstring promises nothing per family, so the record is not wrong without it.
- **N3 (P4).** On the data-policy family the interim refuses `UplinkClass` and `DEVICE_CHOICE`. The source states no exit form for a NAT sequence, so Device checks 3's fallback implies a named uplink is refused too. Saying so in the P4 Affected sentence would make the family's interim state readable in one place: no new exclusion is written there until the device checks are recorded.

---

## Review response (testprotocols review team, 2026-12-07)

Status refresh after the approve review on 7a35705; not a round.

The delta does four things:
- answers the three notes of the 7a35705 refresh (N1–N3);
- sets Status to `accepted`;
- adds an **Outcome** section;
- appends the two review responses of round 2 below it.

It adds no member, signature, placement or recorded decision. The one behavioural sentence it adds is P4's named-uplink refusal on the data-policy family. The 7a35705 review's own N3 said Device checks 3's fallback already implied that refusal. The delta now writes it down, so it is not new design.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | carried from 7a35705 |
| P2 | accept | yes | carried from 7a35705 |
| P3 | accept | yes | carried from 7a35705 |
| P4 | accept | yes | prior N3 folded in. Until Device checks 3 is recorded, the data-policy family writes no new exclusion: a named uplink, a class and `DEVICE_CHOICE` are all refused per value. This is stated in Affected, Neutrality evidence and Device checks 3 |
| P5 | accept | yes | carried from 7a35705 |
| P6 | accept | yes | carried from 7a35705 |
| P7 | accept | yes | prior N1 and N2 folded in: the pages searched are named, the REST deletion is an open vendor fact with the refusal as its interim, and the PBX narrowing of `remove_endpoint` is a *Changed* line |
| P8 | accept | yes | carried from 7a35705 |
| P9 | accept | yes | carried from 7a35705 |
| P10 | accept | yes | carried from 7a35705 |
| P11 | accept | yes | carried from 7a35705 |
| P12 | accept | yes | carried from 7a35705 |
| P13 | accept | yes | carried from 7a35705 |
| P14 | accept | yes | carried from 7a35705 |

### Prior conditions
The 7a35705 review raised no conditions (Conditions: None), so there is nothing to mark met, not met or deferred. Its notes are not conditions; the delta's answers to them are read below only as changed hunks.

### Outcome
- **Every item has a decision and a date.** The table at `docs/proposals/2026-12-07-unambiguous-members-addendum.md:3278` lists P1–P14, each `accepted` and dated 2026-12-07.
- **It matches the review table.** The 7a35705 table has every item at `accept`, so no item is upgraded past its review decision. Status `accepted` (`:9`) is one of the values `docs/proposals/README.md` lists, and it fits an approve verdict with no conditions.
- **The "Binds the `feat:` PR" column matches the body:**
  - Device check numbers: 1 → P1, 2 → P2, 3 → P4, 4 → P11, 5 → P10, 6 → P9, 7 → P12 (`:3153`–`:3205`).
  - "Vendor facts to confirm" has rows for exactly P1, P2, P3, P4, P7, P9, P10, P11, P12 and P13. Those are the items the Outcome says carry vendor facts. P5, P6, P8 and P14 have no rows and read `none`.
  - The three `GAPS.md` entries and the `SPLITS.md` note are the ones listed in "Release and migration" (`:2914`–`:2917`).
  - The companion-implementation condition on P2 and P10 matches `:2928`.
  - P3's per-family subnet-advertisement line matches `:2936`.
- **The appended responses follow precedent.** They sit after the Outcome, as in the merged `docs/proposals/2026-12-05-unambiguous-members.md`, and the second one is the 7a35705 review body unchanged.

### 0. Neutrality
Met.
- The new vendor and tool names in the delta are inside P4's and P7's Neutrality evidence (`:879`–`:883`, `:1465`–`:1475`).
- The new vendor-facts row, the Device checks sentence and the Outcome use neutral names: "the PBX family", "the data-policy family".
- Vendor names also appear in the appended review responses. That is the review team's record, appended as the merged unambiguous-members proposal does, not the proposal's design text.
- No organisation, site, host, address, person or ticket identifiers.

### 1. Recorded decisions
No reopening. The delta records refusals and an open fact, and touches no recorded decision.

### 2. Vendor and tool neutrality
- **P7.** The PBX refusal now names the pages searched. The REST interface's "Delete a dynamic configuration object" is recorded as an open fact for the family's driver to settle with its source before it refuses (`:3224`). A refusal is the safe interim, so no decision rests on the open fact.
- **P4.** The data-policy family's interim is now a full refusal of new exclusions until Device checks 3 is recorded. This rests on the source stating no exit form for a NAT sequence (`:882`).

### 3. Placement ladder walked
Unchanged. The P7 *Changed* line (`:1505`–`:1509`) records, for consumers, a refusal the design already states at `:1299`–`:1300`. It is not a new signature or rung.

### 7. One consumer, and why now
Carried from 7a35705.

### 8. Every write verifiable
- **P4.** No new write. On the data-policy family no new exclusion is written in the interim, so there is nothing to confirm there.
- **P7.** `remove_registration` ↔ `get_online_users` is unchanged. The PBX refusal is a refusal, not a write.

### 9. Precise types
No typing change in the delta.

### 10. Proportionality
No typing or contract change in the delta (`yes`).

### 11. Method grain
No new members, windows or overlaps.

### 12. Unambiguous members
- **P4, *Ask or tag*.** The data-policy family now refuses every exit form it cannot show its source states, instead of writing a named uplink whose exit the device might treat otherwise. That removes a reading a driver would otherwise have had to make.
- **P7, *One meaning*.** The *Changed* line matches the period behaviour at `:1296`–`:1301`: removed with a warning where `remove_registration` exists, refused per value on the PBX.

No finding.

### Conditions
None.

### Notes
- **N1 (P4).** The P4 data-policy row of "Vendor facts to confirm" (`:3223`) still gives its interim as "`UplinkClass` and `DEVICE_CHOICE` refused per value". Affected (`:841`) and Device checks 3 (`:3172`–`:3174`) now refuse a named uplink as well. The row cites Device checks 3, so the body is not wrong. Still, read alone, the row suggests a named exit is written there. Adding "and a named uplink; no new exclusion written" would align it.
- **N2.** In "Vendor facts to confirm", the new P7 row sits between P4 rows (a P4 row follows the two P7 rows at `:3226`). Grouping the rows by item would make the table easier to scan.

## Design delta (2026-12-09)

P9, `HostAttachment`. The `feat:` PR adds `USB`, `XPON` and `THREAD` beside the members P9
admits, by the maintainer's decision of 2026-12-08 outside P9's text, which admits neither USB
nor IEEE 802.15.4 radio as a host medium. The CPE-gateway design's delta of 2026-12-09
(`docs/architecture/cpe-gateway-protocol-design.md`, "2026-12-09 — delta: the WAN addressing
method not stated, three more attachment media, a held port mapping, the passphrase format")
records them and names their source.

P11, `ShapingRule.priority` (*added 2026-12-10*). The read P11 made raise for a device level
with no documented neutral level now reports `priority` `None` beside `priority_level`, by the
maintainer's decision of 2026-12-09: the SD-WAN appliance design's delta of 2026-12-09
(`docs/architecture/sdwan-appliance-protocol-design.md`, "2026-12-09 — the shaping priority
optional, a NAT rule with no forwards, the syslog key") records it.
