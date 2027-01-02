# Design: SD-WAN appliance `SiteToSiteVpn` capability (+ `L3Firewall` VPN rule set)

| Field   | Value                                                              |
| ------- | ------------------------------------------------------------------ |
| Status  | Implemented                                                        |
| Author  | rjvisser                                                           |
| Date    | 2026-06-12                                                         |
| Related | `docs/architecture/sdwan-appliance-protocol-design.md`, `packages/testprotocols/GAPS.md`, `models/sdwan_appliance.py`, `l3_firewall.py`, `devices/sdwan.py` |

## Purpose

Seed the vendor-neutral **site-to-site / overlay VPN** capability for the
`sdwan_appliance` archetype, and add the **VPN-scoped firewall rule set** to
`L3Firewall`. Driving evidence: operator acceptance-test scope for managed
SD-WAN appliances requires API control of overlay participation (role,
default route into the overlay, advertised subnets), a peer-reachability
read, and a firewall policy applied to overlay traffic. Both capabilities
pass the four-vendor concept check (see Cross-vendor section).

## Conventions

Normalized `StrEnum` vocabularies, dataclass models in
`models/sdwan_appliance.py`, `runtime_checkable` Protocols, grow-on-evidence
for vendor taxonomies, `mypy --strict` clean. Evidence in `GAPS.md` and
docstrings is phrased generically ("operator acceptance scope") and cites
**public vendor API documentation** only.

## Models (`models/sdwan_appliance.py`)

```python
class VpnRole(StrEnum):
    """Role a device plays in the site-to-site VPN overlay."""
    DISABLED = "disabled"
    HUB = "hub"
    SPOKE = "spoke"

class VpnPeerState(StrEnum):
    """Reachability of a site-to-site VPN peer."""
    REACHABLE = "reachable"
    UNREACHABLE = "unreachable"
    UNKNOWN = "unknown"

@dataclass
class VpnHub:
    """A hub a spoke connects to. ``name`` is the testbed-level hub
    identifier; the plugin maps it to the vendor's id."""
    name: str
    use_default_route: bool = False

@dataclass
class VpnSubnet:
    """A local subnet and whether it participates in the overlay."""
    subnet: str           # CIDR
    advertise: bool = True

@dataclass
class SiteToSiteVpnConfig:
    """Complete overlay participation config — read and replaced whole."""
    role: VpnRole
    hubs: list[VpnHub] = field(default_factory=list)      # spoke: priority order
    subnets: list[VpnSubnet] = field(default_factory=list)

@dataclass
class VpnPeerStatus:
    """Observed status of one VPN peer (read-only)."""
    name: str             # peer site name (normalized; plugin maps)
    state: VpnPeerState
    uplink: str = ""      # uplink carrying the tunnel, when known
```

Decisions recorded:

- **No `MESH` role member.** Mesh-capable products exist, but not all four
  reviewed families can express it through the same surface; grows on
  evidence per the enum rule.
- **No IPsec crypto parameters** (proposals, lifetimes, PSKs). No driving
  test; highly vendor-divergent. Out of scope until evidenced.
- **Peers/hubs by testbed-level name**, never vendor ids — same
  normalized-vocabulary-vs-plugin-mapping rule as content categories.
- New normalized `VpnPeerStatus` is used; `wan_edge.VPNPeerStatus`
  (free-string reachability, zero consumers) is deprecated, with no successor
  (see `precise-types-design.md`). This replaces the earlier "left untouched
  for the twin": the twin never gained the site-to-site peer read the 2026-06-12
  note reserved `wan_edge.VPNPeerStatus` for (it composes no `SiteToSiteVpn`), and
  no protocol in either package uses the class, so it is deprecated with no
  successor, as the deprecation register
  (`packages/testprotocols/DEPRECATIONS.md`) records.

## Protocol (`site_to_site_vpn.py`)

```python
@runtime_checkable
class SiteToSiteVpn(Protocol):
    """Abstract contract for an appliance's site-to-site VPN overlay."""

    def set_vpn_config(self, config: SiteToSiteVpnConfig) -> None: ...
    def get_vpn_config(self) -> SiteToSiteVpnConfig: ...
    def get_vpn_peers(self) -> list[VpnPeerStatus]: ...
```

In scope: overlay participation (role, hubs + default route, subnets) as one
whole-replace config object, and the peer-status read. Out of scope (module
docstring states each): VPN-scoped firewall rules (`l3_firewall`), IPsec
crypto parameters (deferred), path steering (`sdwan_policy_manager`), and
third-party/non-overlay tunnels (deferred).

Whole-config replace was chosen over per-facet setters because role and hubs
are semantically coupled (a spoke's hubs on every family; under another role, the entries
for other hubs a device in that role holds, where the family holds them: the 2026-12-13
delta) and the
management planes expose participation as one object; "toggle default route
into overlay" = get → modify hub entry → set.

## `L3Firewall` extension (`l3_firewall.py`)

```python
def set_vpn_rules(self, rules: list[L3Rule]) -> None:
    """Replace the ordered site-to-site VPN policy with *rules*."""

def get_vpn_rules(self) -> list[L3Rule]:
    """Return the site-to-site VPN rules in evaluation order."""
```

Same whole-list-replace contract and `L3Rule` model as outbound/inbound.
Docstring notes: the rule set governs traffic traversing the site-to-site
VPN; on some products it is broader than one device (e.g. fleet-wide) —
a driver/testbed concern, not a contract one. Firewall stays one coherent
domain (consistent with the 2026-06-11 `SdwanPolicyManager` split; this is
an addition, not a split).

## Archetype (`devices/sdwan.py`)

Add `vpn: SiteToSiteVpn` to `SdwanApplianceDevice`. `SdwanRouterDevice`
(twin) is untouched.

## Cross-vendor concept check (public API references)

| Intent | Meraki MX | Catalyst SD-WAN | FortiGate | Prisma SD-WAN |
|---|---|---|---|---|
| role / hubs / default route / subnets | `GET/PUT …/appliance/vpn/siteToSiteVpn` (mode, hubs[].useDefaultRoute, subnets[].useVpn) | hub-and-spoke / mesh topology policy + OMP advertised routes (SD-WAN Manager policy API) | `vpn.ipsec/phase1-interface` + `phase2-interface` + static route into tunnel | service labels / binding maps + network-policy `service_context`; vpnlink admin state |
| peer status read | `GET /organizations/{org}/appliance/vpn/statuses` | `GET /device/bfd/sessions` | `GET /api/v2/monitor/vpn/ipsec` | `GET …/vpnlinks/{id}/status` |
| VPN-scoped firewall rules | `GET/PUT /organizations/{org}/appliance/vpn/vpnFirewallRules` | ZBFW zone-pairs over service VPNs | policies with tunnel interfaces as src/dst | security zones bound to WAN overlays (`wanoverlay_ids`) |

All cells are published-API surfaces (developer.cisco.com/meraki/api-v1,
developer.cisco.com/sdwan, docs.fortinet.com, pan.dev/sdwan). Endpoint names
stay in docs; only normalized intent enters the package.

## Error handling

Protocols define intent only; drivers raise the framework's
unsupported-capability error where a product cannot satisfy a method (e.g.
a product whose overlay role is fixed by the controller). No new error
types are introduced.

## Deltas

**2026-12-07 — the peer name, the session key and the metrics per session.** The
unambiguous-members proposal (`docs/proposals/2026-12-05-unambiguous-members.md`, P6, P7 and
P11; its `feat:` PR) changes the records above, which stand as first written. P6:
`VpnPeerStatus.name` is the name `VpnHub.name` takes for the same site, one namespace per
family, superseding "peer site name (normalized; plugin maps)"; a driver that cannot map the
peer's identifier to that name refuses `get_vpn_peers`. The `VpnHub` record is unchanged. The
record's key is the device's own key for the session, complete and unique:
`(name, uplink, remote_device, remote_transport)`, with two new defaulted fields,
`remote_device` (the device's own identifier for the far-end device) and `remote_transport`
(the peer's transport the session runs to), each `None` where the record names none. A
family reports one record per session with the state the device prints for it: nothing
folded, nothing repeated, and a pair's state never derived from its sessions' states; a
family that cannot name the remote transport reports one record per `(name, uplink)` with the
state the device prints for that pair, or refuses the read. `VpnPeerState.UNKNOWN` keeps its
cannot-tell meaning and is never the state of disagreeing sessions. The reset of
`SiteToSiteVpnWhiteBox.reset_tunnel(peer)` tears down the key-exchange association with the
peer over every session and is confirmed on each record of the peer; the peer name stays its
handle, and that of the configuration pair. `testoperations.homing.verify_home` keeps every
record as read in `HomeDetails.peers`, and the mapping by name, `peer_states`, is
deprecated. P7: `set_vpn_config` is written under "Read and write reach"
(`docs/archetypes/README.md`) and no longer "replaced whole": the reported fields are
written, a hub or subnet in the record is created or updated in place, one absent is
removed only if the read reports it, and unreported parameters keep their values. P11:
`get_vpn_session_metrics(timespan_s) -> list[VpnSessionMetrics]` reads the overlay path
quality per session, on the peer record's key, each figure the one the device publishes for
the session over the window (`None` where the family publishes none, never computed by the
driver), with `figures_span` (`VpnMetricsSpan`: `REQUESTED_WINDOW`, `DEVICE_WINDOW`,
`CURRENT`, `UNSTATED`) saying what the figures cover. A device figure for a `(name, uplink)`
pair that covers several sessions is one record with the remote parts `None`; an empty list
means no session had a measurement in the window. A family that publishes no per-session
figure refuses the member. `get_vpn_path_metrics`, per local uplink, is deprecated: during
the period it is implemented only where the device itself publishes a figure per local
uplink, and a driver that would have to combine sessions refuses it (`SPLITS.md`,
2026-08-10, update of 2026-12-07).

**2026-12-07 — the peer kind, the metrics grain, the subnet list and the exclusion exit.** The
addendum to the unambiguous-members proposal (`docs/proposals/2026-12-07-unambiguous-members-addendum.md`,
P1 to P4; the same `feat:` PR) changes the records above and the delta before this one, which
stand as written. P1: `get_vpn_peers` reports every tunnel the device holds, one record per
session, whatever the far end is, and the new defaulted field `VpnPeerStatus.kind`
(`VpnPeerKind`: `SITE`, `GATEWAY`, `UNKNOWN`; default `SITE`) says what the far end is and which
namespace `name` is in: on `SITE` the name `VpnHub.name` takes for the site, as the delta above
binds it; on `GATEWAY`, an endpoint that is not a site of the overlay, and on `UNKNOWN`, a far
end the driver cannot place, the device's own name. The key of the delta above gains the kind,
`(kind, name, uplink, remote_device, remote_transport)`, and its refusal narrows: a driver
refuses `get_vpn_peers` where it cannot name a peer at all, beside the refusal the delta above
states for a family that cannot name the remote transport. Where it cannot state the key
(two sessions with one peer over one uplink that differ only in address family, where the
device's tunnel identifier names none; `GAPS.md`, 2026-12-07), the read fails with the
no-acknowledgement error, naming the peer ("Ambiguous object", `docs/archetypes/README.md`).
"Third-party / non-overlay tunnels" leave
the out-of-scope list: they are reported with kind `GATEWAY`. `SiteToSiteVpnWhiteBox.reset_tunnel`
takes a `SITE` peer's name and refuses a name only `GATEWAY` or `UNKNOWN` records carry.
`testoperations.homing.verify_home` states its verdict over site peers: at least one `SITE`
record, and every record that may be a site (`SITE` or `UNKNOWN`) reads `REACHABLE`; a `GATEWAY`
record takes no part, and the deprecated `HomeDetails.peer_states` holds the `SITE` records
only. P2: `VpnSessionMetrics` gains `kind` and `name` widens to `str | None`; each key part the
figures are not attributed to is `None`, "not resolved", one grain per family (a figure per
local uplink, per tunnel without a local uplink, or per pair of local uplink and remote site), a
family that publishes several grains reporting the one that includes the others or refusing.
This replaces UM-P11's `uplink` sentence ("`None` = the family does not report it") and the
delta above's refusal of a family that publishes no per-session figure. A metrics record and a peer record join
where every part the metrics record resolves equals the peer record's part (the module docstring
states the join). A figure is admitted where its source names the statistic ("Named
statistic", `docs/archetypes/README.md`) and the side that measures it, and `figures_span`
gains its `UNSTATED` reading for a source that states a window for some figures and not others.
The session read is an optional member of `SiteToSiteVpn`, below the core threshold of both
archetypes that compose it (the SD-WAN appliance and managed-router designs record the counts).
P3: `SiteToSiteVpnConfig.subnets` lists the local subnets the family can advertise into the
overlay, each with its flag, advertised or not; the write sets the flags and neither creates nor
removes a subnet, an omitted reported subnet and a requested unreported one being refused per
value. On a family whose overlay advertises from a prefix list of the device's own, the flag is
that list's evaluation of the subnet's exact prefix, and an entry for a prefix that is no local
subnet is left alone; where `BgpConfig.advertised_networks` writes the same object,
`set_bgp_config` owns it. The delta above's "one absent is removed only if the read reports it"
holds for `hubs` only. `VpnSubnet.advertise`'s default `True` is deprecated, and the homing
operations withdraw an advertisement before they delete the subnet's VLAN. P4: the exclusion
list's record is `VpnExclusion(match, exit)`, the exit required: an uplink name, an
`UplinkClass` (the uplinks whose `UplinkStatus.transport` reads one of its labels, the device
choosing among them), or `ExclusionExit.DEVICE_CHOICE` (the device's own selection among the
uplinks the family breaks out to the internet by). `set_vpn_exclusions` takes `FlowMatch` and
`VpnExclusion` entries for the period, and `get_vpn_exclusions(form=...)` returns the legacy
`FlowMatch` list by default and the exclusions with their exits for `form="current"`, the
default flipping at the end of the period. An exclusion is keyed by its match; an exit the record
does not state is under "Ambiguous object" (`GAPS.md`, 2026-12-07). Where the exclusions are rules
of the steering list `SdwanPolicyManager.set_uplink_selection` writes, the two members tell them
apart by a mark the driver writes and refuse a write whose position relative to the other's rules
the request does not determine.

**2026-12-13 — hubs under a non-spoke role; turning a subnet off.** The reversible-writes
proposal (`docs/proposals/2026-12-11-reversible-writes.md`, P9, the maintainer's decision of
2026-12-11 on hubs; its `feat!:` PR) supersedes the released sentence "`hubs` is only
meaningful for `VpnRole.SPOKE`" of `SiteToSiteVpnConfig` and the protocol paragraph's "hubs are
only meaningful for a spoke", which is corrected in place; the rest stands as written. `hubs` lists the hubs the device holds entries for,
under any role; under `VpnRole.SPOKE` it is ordered by priority. On the managed router, a device
in the hub role holds entries for other hubs on 2 of 8 router families (shown) and 1 more
(probable, a device check): there `get_vpn_config` reports them under any role, and a write
carrying hubs under `VpnRole.HUB` is accepted on the 1 family whose form for such an entry is a
cited command with no role restriction, and refused per value on the other 2, naming the role
("hub entries under the hub role are read, not written", `GAPS.md`, 2026-12-13). On the router
families whose pages are silent (4 of 8) a write carrying hubs under a non-spoke role is refused
per value before any write, where it was dropped without a word; under `VpnRole.DISABLED` it is
refused on every family; an empty hub list is accepted under every role. On a family whose
advertisement is a prefix list evaluated in order (2 of the 7 router families that publish the
member), `advertise=False` is refused per value, naming the entry, where a later held entry would
decide the subnet's prefix once its own admitting entry is removed: turning it back on would be
refused, so the change could not be undone. The SD-WAN appliance families are unchanged in this
cycle; their read and write of hubs under any role are the appliance pass's (`GAPS.md`,
2026-12-13).

**2026-12-17 — a static route held switched off is not a local subnet.** With
`StaticRoute.enabled` (`docs/proposals/2026-12-17-static-route-base-fields.md`, P2; its `feat:`
PR, PR #128), the static-route read reports an entry the device holds switched off, where it
raised before. By the maintainer's decision of 2026-12-17, such an entry is not a local subnet
of `SiteToSiteVpn.set_vpn_config`: the device does not route it. A driver that derives the
local subnets on a router from the static routes leaves an entry with `enabled=False` out of
`subnets`. The subnet set of the 2026-12-07 delta stands otherwise as written.

**2026-12-20 — the overlay's own state; no participation is `None`; every source's prefix is a
local subnet.** The own-state proposal (`docs/proposals/2026-12-18-own-state-per-object.md`, P4; its
`feat!:` PR, PR #132) adds two defaulted, keyword-only fields to released records: `enabled: bool
= True` on `SiteToSiteVpnConfig`, placed after `role`, the participation's own administrative
state, and `default_route_enabled: bool = True` on `VpnHub`, the state of the entry that points
the spoke's default route into the overlay. Both read `True` on a family without the setting, which
refuses `False` per value; `use_default_route=False` with `default_route_enabled=False` is
`ValueError`. Of the 13 families (8 router, 5 appliance; 1 router family refuses the role model),
`enabled` is read and written on 6 router and 1 appliance families, and read as `True` with `False`
refused on 1 router and 3 appliance families, and on 1 more appliance family until its form is
established. `get_vpn_config` gains the opt-in selector `form` of the placement ladder: the legacy
form, the default for the period, keeps the 0.13.0 reading of `role`, `DISABLED` for a device with
no participation and for one switched off; the current form returns `None` for no participation
(`set_vpn_config(None)` removes it: the role, the hub entries and what a write of this member put
inside the participation, a removed entry whole, the settings no read reports included, which
the proposal's Design delta of 2026-12-25, (a), decides in place of P4's refusal; it is refused per
value on a family whose device always holds a role; a write of `role=DISABLED` keeps the 0.13.0
request of the family, which need not be the one `None` sends, (b))
and never returns `DISABLED`, reporting the held role and hubs of a participation switched off (4
router and 1 appliance family hid them). `VpnRole.DISABLED` is deprecated, with the register row;
the default moves to `"current"` at the end of the period. The administrative fact is not a peer
state: `VpnPeerStatus.state` reports the operational finding only. This reverses the delta of
2026-12-17, by the maintainer's decision of 2026-12-18 that a derived read keeps a source that is
switched off: a static route held switched off is a source of the local subnets like any other, so
`subnets` lists its prefix (1 router family dropped it) and a request that names it is not refused;
an advertisement object held switched off, which `advertise` has no field to state, makes the read
raise naming it and a write that would change it is refused per value (1 router family; rule (f)
of the proposal, settling its open point 6), an advertisement kept and not applied reads as none
held, and a default-route entry held switched off reads
`use_default_route=True` with `default_route_enabled=False` (2 router and 1 appliance family
read `False`, the value for no entry). The drivers drop the role-write refusals that protected
statements no read reported (2 router families) and the removal of held hub entries on a round trip
of a switched-off participation (1). The owner of the tunnel's administrative state is as the
delta of 2026-10-18 in `SPLITS.md` has it, now with a field to write it; `RoutedInterfaces` carries
the matching sentence.

**2026-12-25 — an advertisement whose list BGP also writes; the tunnel's own state; error
classes.** The driver-rules proposal (`docs/proposals/2026-12-24-driver-rules.md`, P2, P3, P5
and P7; its `feat:` PR) replaces these statements above, which stand as first written. Where
`BgpConfig.advertised_networks` writes the object the overlay's advertisement reads,
`set_bgp_config` no longer owns it alone: a flag change is sent, both reads agree afterwards,
and the driver's docstring states the shared place. A flag that would not read back, because
another entry decides it, stays refused. On a family that switches the overlay off on its tunnel
interface, `RoutedInterfaces.set_interface` writes that state too. `set_vpn_config(None)` is
refused only where the family cannot remove the participation. An exclusion key the device holds
twice is removed by a list that leaves it out; `set_vpn_exclusions` over an exclusion whose exit
cannot be stated raises the no-acknowledgement error the read raises over it.

**2026-12-26 — exclusions in order, with their conditions; a role with no hub.** The filter and NAT
rules proposal (`docs/proposals/2026-12-25-filter-and-nat-rules.md`, P4 and P10; its `feat:` PR)
replaces these statements above, which stand as first written. The exclusions are a list in
evaluation order, and a reorder is sent; a family that does not evaluate them in list order refuses
two overlapping ones with different exits. `VpnExclusion.unreported_matches` names a condition the
match does not state, and the key is the match with those words. The write therefore also replaces
the exclusions 0.13.0 left alone as kinds outside the contract. An empty hub list is accepted under
every role that then reads back, and refused per value otherwise.

**2026-12-27 — every policy route; exclusions per instance.** The every-rule-shown proposal
(`docs/proposals/2026-12-27-every-rule-shown.md`, P1 and P3; its `feat:` PR) adds
`get_policy_routes`, a read without a write: every entry by which the device forwards a flow
otherwise than its routing table or its tunnels would, whoever wrote it. *is_exclusion* marks the
entries `get_vpn_exclusions` returns, so a policy of another hand no longer stays hidden behind
an empty list of exclusions. Of the 13 families that implement the capability 8 implement the
member, 2 refuse it until their driver can read the entries (`GAPS.md`, 2026-12-26), and 3 refuse it because each such entry they hold is one that `get_vpn_exclusions` or
`SdwanPolicyManager.get_uplink_selection` returns. The exclusion pair takes *vrf*, in the
vocabulary of `RouteEntry.vrf`; `VpnSubnet` names no
instance (`GAPS.md`, 2026-12-27).

**2026-12-27 — one exclusion twice in a request; the advertisement keeps two functions.** One
key twice in a request is the caller's error on every family: where the contract states the key
of a list, a request with two entries of one key raises `ValueError`, naming the key, before
anything is sent (the maintainer's decision of 2026-12-27). For `set_vpn_exclusions` that is one
`(match, unreported_matches)` twice, whatever the exits. The advertisement that
`BgpConfig.advertised_networks` also writes keeps both functions (`GAPS.md`, 2026-12-25, update
of 2026-12-27): the two ask different questions, and on 3 of the 5 appliance families
`VpnSubnet.advertise` is the only lever.

**2027-01-01 — a participation that states no role.** The router-state-as-found proposal
(`docs/proposals/2027-01-01-router-state-as-found.md`, P12, row 10; its `feat!:` PR): `None` is
not reversible on a family that marks the participation by a value no field states, which its
driver's docstring names. A configuration may be written over a participation that states no role.

**2027-01-02 — the hub's address inside the overlay, and the key of a session.** The router-settings
proposal (`docs/proposals/2027-01-02-router-settings.md`, P5; its `feat:` PR) changes `VpnHub`,
`VpnPeerStatus` and `reset_tunnel`; the records above and their deltas stand as first written, and
where they say otherwise this delta replaces them. `VpnHub` gains *tunnel_address*, and *name* and
*tunnel_address* together identify a hub. 3 of the 11 reference drivers with hubs hold the address
on the hub's entry, all three of router families, and 2 of these require it; the other 8 read `None`
and refuse a value. On those 3 *name* is always the address or host name the hub is reached at,
never a name of the test bed (`precise-types-design.md`, the note of this date). `VpnPeerStatus`
gains *tunnel_address*, and the key of the record is `(kind, name, uplink, remote_device,
remote_transport, tunnel_address)`. So an IPv4 and an IPv6 session with one peer over one uplink are
two records also where only their tunnel addresses tell them apart, and the read fails only where
nothing in the key does (`GAPS.md`, 2026-12-07). A family that cannot name the remote transport
reports one record per `(name, uplink, tunnel_address)`. `VpnSessionMetrics` keeps its five parts:
no metrics record resolves the tunnel address (`GAPS.md`, 2027-01-02). `reset_tunnel` takes a name
and resets the sessions of every hub that carries it.
