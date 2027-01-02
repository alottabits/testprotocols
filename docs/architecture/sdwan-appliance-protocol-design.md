# Design: vendor-neutral SD-WAN **appliance** protocol shape

| Field    | Value                                                                                                          |
| -------- | ------------------------------------------------------------------------------------------------------------- |
| Status   | Implemented; verified 2026-10-23 against the reference corpus                                                 |
| Author   | rjvisser                                                                                                       |
| Date     | 2026-06-11 (updated 2026-06-12: `vpn: SiteToSiteVpn` + L3Firewall VPN rule set)                                |
| Related  | `packages/testprotocols/SPLITS.md` (2026-05-02 netem removal; 2026-05-11 firewall fold; 2026-06-11 sdwan_policy firewall split), `GAPS.md` (2026-06-11 appliance follow-ons; 2026-06-12 static-route + BGP entries), `LEVELS.md`, `devices/sdwan.py`, `models/sdwan_appliance.py`, `models/wan_edge.py`, `site_to_site_vpn.py` |

This document explains why `testprotocols` carries a dedicated **managed
SD-WAN appliance** archetype alongside the existing SD-WAN *router* archetype,
and records the shape that was chosen. It is a clarification of the chosen
implementation as the base starting point for supporting SD-WAN appliances —
not a proposal; the code described here lives in the modules cited above.

## Context and problem statement

The first SD-WAN device archetype in `testprotocols` was `SdwanRouterDevice`,
registered `linux_sdwan_router` (`devices/sdwan.py`). It composes six of a Linux
digital twin's L3 levers: `routing`, `sdwan_policy`, `ip_interface`, `pcap`,
`nat`, `conntrack`. That shape was driven by a docker / FRR / iptables twin —
a *router built from a Linux host* — and is exactly right for that substrate.

A **managed SD-WAN appliance** is a different kind of device. It is not a Linux
host you shell into; it is a closed product driven through a **management API**
(a cloud controller or an on-box REST/CLI plane). Modelling such an appliance
against the Linux-router shape is **both over- and under-specified**:

**Over-specified — four host-substrate levers a managed appliance cannot satisfy.**
A driver for an API-managed appliance can only stub these:

- `conntrack` — the Linux netfilter connection table. A managed appliance has
  no equivalent API surface; connection state is internal.
- `pcap` (`PcapCapture`) — `start_tcpdump` / `tshark_read_pcap`. This is
  Linux-tool-shaped, and packet capture in this framework is the
  **traffic-controller's** job (a separate device sitting in the path), not the
  device-under-test's.
- `ip_interface` (`IpInterface`) — per-interface `ip addr / link / mtu / mac`.
  An appliance manages **WAN uplinks** and **LAN VLANs** as first-class objects
  and satisfies almost none of the per-`netdev` surface.
- `nat` (`Nat`) — iptables `snat / dnat / 1to1`. An appliance exposes
  **appliance-native** 1:1 / 1:Many / port-forwarding NAT, not iptables chains.

**Under-specified — surfaces an appliance exposes that have no capability protocol.**
Traffic shaping, content filtering, L7 (application-aware) firewalling,
intrusion prevention / anti-malware, syslog configuration, and per-VLAN LAN /
DHCP all sit on every managed appliance and had no home in the contract. Even
the "reusable" L3 capabilities leak host assumptions: the firewall protocols
(`PacketFilter` / `Firewall`) are iptables-**chain**-based, whereas an appliance
L3 firewall is a **flat, ordered policy** (not INPUT / OUTPUT / FORWARD chains);
`DhcpServer` is provisioning-shaped, not per-VLAN appliance DHCP; and
`SdwanPolicyManager` had folded firewall rules into SD-WAN steering.

## Decision

Add a vendor-neutral **`SdwanApplianceDevice`** archetype, **alongside** (not
replacing) `SdwanRouterDevice`. It composes what an API-managed SD-WAN appliance
genuinely exposes, excludes the four host-substrate levers, and adds the missing
capabilities. `linux_sdwan_router` is untouched — the twin keeps
`conntrack` / `pcap` / `ip_interface` / `nat` (and their `*WhiteBox` extensions).
Any vendor's appliance driver can target the new archetype.

This mirrors two existing precedents recorded in `SPLITS.md`:

- **2026-05-02** — netem was removed from the SD-WAN archetype because traffic
  impairment is a separate device's concern (the traffic controller). Same
  principle: a capability that structurally belongs to another device does not
  ride on this one.
- **2026-05-11** — capabilities are bundled by **coherent telco domain**, not by
  whatever a single substrate happens to expose together.

### Evidence convention — why these capabilities are built now

`GAPS.md` is firm that net-new protocols land on **tracked evidence — a test
that needs it, ideally two consumers agreeing on the shape**. Two framings apply
to this archetype, and both point the same way:

- **Foundation baseline.** `testprotocols` is pre-1.0 and deliberately
  establishing a *sound, complete baseline* for the managed-appliance archetype
  — the same way the Wi-Fi capability family was built out ahead of any single
  consumer to anchor a stable shape. A capability that **every reviewed
  appliance exposes** belongs in that baseline; the cross-vendor concept check
  (below) is what keeps it from collapsing into a one-vendor convenience.
- **Per-capability evidence.** Each capability maps to a concrete
  appliance-test concern — path/SLA steering, per-link and per-app shaping,
  L3/L7 filtering, content filtering, intrusion/anti-malware behaviour, uplink
  status, LAN/DHCP validation, syslog export.

Guard against one-vendor shapes: **every capability carries a cross-vendor
concept check** — it must be a concept that *all four* reviewed appliance
families expose through their management plane, not a quirk of one. All
capabilities below cleared that bar and are built now. The follow-ons that did
**not** yet have a driving test (typed path-steering methods, an
individual-application registry) are recorded as deferred in `GAPS.md` rather
than guessed at here.

## The archetype

```python
@runtime_checkable
class SdwanApplianceDevice(BaseDeviceProtocol, Protocol):
    routing: Router                       # reuse — read + static/BGP surface
    static_routes: StaticRoutes           # new (2026-06-12 — per-entry CRUD; also on the twin archetype)
    bgp: Bgp                              # new (2026-06-12 — config 5/5; operational reads 4/5; also on the twin archetype)
    sdwan_policy: SdwanPolicyManager      # reuse (reshaped — firewall methods out)
    vpn: SiteToSiteVpn                    # new (2026-06-12 — overlay role/hubs/subnets + peer status)
    traffic_shaping: TrafficShaping       # new
    l3_firewall: L3Firewall               # new
    l7_firewall: L7Firewall               # new
    content_filtering: ContentFiltering   # new
    appliance_nat: ApplianceNat           # new
    security: ThreatPrevention            # new
    uplinks: ApplianceUplinks             # new (replaces ip_interface WAN-read)
    lan: ApplianceVlans                   # new (replaces ip_interface LAN + DhcpServer)
    syslog: SyslogConfig                  # new

register_device_type("sdwan_appliance", SdwanApplianceDevice)
```

Excluded (kept on `linux_sdwan_router`): `conntrack`, `pcap`, `ip_interface`,
`nat`.

## Reshape — `SdwanPolicyManager`

The firewall methods (`apply_firewall_rule` / `remove_firewall_rule` /
`get_firewall_rules`) were removed: firewall is now a separate coherent domain
owned by `L3Firewall` / `L7Firewall`. `SdwanPolicyManager` retains SD-WAN policy,
SLA policy, and application-flow visibility:

```python
class SdwanPolicyManager(Protocol):
    def apply_policy(self, policy: dict[str, object]) -> None: ...   # generic escape hatch (deprecated, no successor; precise-types-design.md)
    def remove_policy(self, name: str) -> None: ...
    def configure_sla_policy(self, policy: SLAPolicy) -> None: ...
    def remove_sla_policy(self, name: str) -> None: ...
    def get_application_flows(self, since_s: int = 60, app_filter: str | None = None) -> list[AppFlow]: ...
    def set_uplink_selection(self, rules: list[UplinkSelectionRule]) -> None: ...   # typed steering (2026-06-12)
    def get_uplink_selection(self) -> list[UplinkSelectionRule]: ...
```

This split is recorded in `SPLITS.md` (2026-06-11). The twin's
`SdwanRouterDevice` is unaffected at the conformance level — its driver still
*has* the methods, so removing them from the Protocol cannot break it.
The typed path-steering surface landed 2026-06-12 (`set_uplink_selection` /
`get_uplink_selection` over ordered `UplinkSelectionRule`s with
`SteeringScope{INTERNET,OVERLAY}` and a `FlowMatch` 5-tuple; performance
classes reuse `SLAPolicy` by name) — the steering/route-decision acceptance
tests drove the exact shape and both existing implementations migrated in
step. Note the cross-vendor v2 caveat: one reviewed family cannot express
arbitrary performance thresholds, so its driver raises
unsupported-capability for rules carrying a `performance_class`.

## New capabilities

Each capability below is intent-level: it describes *what an appliance can be
asked to do*, not how any product's API spells it. Models live in
`models/sdwan_appliance.py` (new) or reuse `models/wan_edge.py`.

### `traffic_shaping: TrafficShaping`
Per-uplink and global per-client bandwidth caps plus an ordered list of shaping
rules (whole-list replace). Uses `ShapingRule` (match, DSCP
tag, bandwidth limit, priority; `wan_edge.TrafficShapingRule` is deprecated, see
`precise-types-design.md`), covering DSCP marking and per-application
shaping. Cross-vendor: per-link + per-app shaping and DSCP marking exist on
every reviewed appliance.

(Correction of the record: the protocol has taken `ShapingRule` since it landed;
the released text, which said it reused `wan_edge.TrafficShapingRule`, was wrong. PR #73.
This is not a design change.)

### `l3_firewall: L3Firewall`
An appliance L3 policy is a **flat ordered list replaced whole**, with separate
outbound and inbound rule sets — deliberately distinct from the chain-based
`PacketFilter`. `L3Rule` carries `policy` (allow/deny), protocol, src/dst CIDR
and ports, a comment, and a per-rule syslog flag. Cross-vendor: all four use
ordered allow/deny rule sets.
As of 2026-06-12 the protocol also carries the site-to-site VPN rule set
(`set_vpn_rules` / `get_vpn_rules`) — same flat-ordered-list contract,
applied to overlay traffic.

### `l7_firewall: L7Firewall`
Application-aware deny rules: `set_rules` / `get_rules` over `L7Rule`
(`match_type` ∈ application / application-category / host / port / IP-range /
URL-pattern, plus a normalized value). Cross-vendor: app-aware firewalling is
universal (app-route + deep inspection, app-control, app-ID).

### `content_filtering: ContentFiltering`
Blocked categories and allow/block URL rules, plus a category listing. Uses the
normalized `ContentCategory` taxonomy. Cross-vendor: URL / category filtering is
universal.

### `appliance_nat: ApplianceNat`
The appliance-native NAT surface — 1:1, 1:Many, and port-forwarding rule sets
(each list-replace), with vendor-neutral models (`OneToOneNatRule`,
`OneToManyNatRule`, `PortForwardRule`). Built now as part of the sound baseline:
1:1 / 1:Many / port-forwarding NAT is present on **all four** reviewed
appliances, so it belongs in the baseline even ahead of a driving test — the
same rationale as the Wi-Fi protocols predating a single consumer.

### `security: ThreatPrevention`
Intrusion (disabled / detection / prevention) and malware (disabled / enabled)
configuration, plus a security-event read. Cross-vendor: IPS + anti-malware/AMP
+ a security-event log are universal. The event read lives here as the
deferred-API augmentation surface; real-time assertions still flow through
`syslog`. Crucially, **IPS signature ids are not modelled** — tests assert
*behaviour* (an attempt was detected/blocked) via `SecurityEvent.action` +
`category`, never "signature N fired."

### `uplinks: ApplianceUplinks`
Read-only WAN uplink status (`get_uplinks` / `get_uplink`). `UplinkStatus`
carries name, normalized `state`, IP, gateway, public IP. Replaces the
`ip_interface` WAN-read for this archetype; WAN *config* is a setter to add on
evidence. Cross-vendor: all expose WAN link state.

### `lan: ApplianceVlans`
Per-VLAN LAN config (`list_vlans` / `get_vlan` / `set_vlan` / `delete_vlan`) and
DHCP lease reads. `VlanConfig` carries subnet, appliance IP, normalized
`dhcp_mode` (server / relay / disabled), lease time, DNS servers, options, fixed
assignments (`reservations: DhcpReservation`) and reserved ranges
(`reserved_ranges: ReservedRange` — see the dated note below). Replaces
`ip_interface` LAN + `DhcpServer` for this archetype.
Cross-vendor: LAN VLAN + DHCP config is universal on SD-WAN edges.
`delete_vlan` (added 2026-06-19) completes the per-object CRUD surface — see the
dated note below.

### `ApplianceVlans.delete_vlan` (added 2026-06-19)
Per-object VLAN removal, completing `ApplianceVlans` from `list/get/set` into a
full CRUD surface — symmetric with `StaticRoutes.remove_static_route` and driven
by the same rationale (LAN VLANs are individual objects on all reviewed
families, not a single list-replace blob).

**Evidence.** A `testoperations` homing operation that repositions a LAN VLAN
between appliances must *withdraw* the prior definition before redefining it
elsewhere (single-definer invariant); `set_vlan` alone cannot remove a VLAN.

**Cross-vendor concept check.** "Remove a LAN VLAN" is expressible on all five
reviewed families, in two shapes: native per-object delete (Meraki MX
`deleteNetworkApplianceVlan`; FortiGate `cmdb/system/interface` delete; Prisma
element interface / LAN-network delete) and whole-module replace (Catalyst
service-VPN parcel push; VeloCloud `deviceSettings` full-blob rewrite). The
whole-module group is the *same* translation `set_vlan` already requires there
(read-modify-write the LAN module), so `delete_vlan` introduces no new neutrality
concern. A plane that cannot remove a required / last LAN VLAN raises
unsupported-capability, per the established convention.

### `ReservedRange` — reserved DHCP ranges carry their label (2026-09-03)
`VlanConfig.reserved_ranges` was typed as bare `(start, end)` pairs; it is now a
list of `ReservedRange(start, end, comment="")` records, the same record the L3
switch's `InterfaceDhcpConfig` reuses (the shared DHCP sub-models, per the
2026-06-14 `SPLITS.md` entry). Binding record with migration impact:
`SPLITS.md` 2026-09-03.

**Evidence.** A consumer's first live init-time reservation write on a Meraki MX
was rejected with `400 — A comment is required for each reserved IP range.` The
platform returns the label on every read and refuses a write without it, so a
model that cannot carry it makes every write of an *existing* range fail: the
model was lossy, not the driver.

**Cross-vendor concept check.** The excluded-range concept was already in the
contract. A label on the range is *required* on Meraki MX
(`updateNetworkApplianceVlan`), *optional* on Meraki MS
(`updateDeviceSwitchRoutingInterfaceDhcp`), the range's identifier on Junos
(`excluded-range name low high`), and absent on Catalyst SD-WAN, FortiGate
(`exclude-range`), Prisma SD-WAN and VeloCloud. An optional string with an empty
default imposes nothing on the families that lack it — the footing
`DhcpReservation.name` stands on. A driver whose plane requires a label supplies
or enforces one at its own boundary; the model does not prescribe raising.

### `syslog: SyslogConfig`
Syslog server configuration (`set_syslog_servers` / `get_syslog_servers`).
`SyslogServer` carries host, port, and normalized `roles`. A small,
arguably-generic capability (any networked device can have syslog), scoped to
the appliance archetype but reusable.

### `vpn: SiteToSiteVpn` (added 2026-06-12)
Overlay participation as one whole-replace config object —
`SiteToSiteVpnConfig(role, hubs, subnets)` with `VpnRole{DISABLED,HUB,SPOKE}`,
per-hub `use_default_route`, per-subnet `advertise` — plus a peer-status read
(`VpnPeerStatus` / `VpnPeerState{REACHABLE,UNREACHABLE,UNKNOWN}`). Hubs and
peers are referenced by testbed-level name; the plugin maps name⇄vendor id.
No `MESH` role and no IPsec crypto parameters yet — both grow on evidence.
Cross-vendor: overlay role/topology control and a peer-reachability read are
published-API surfaces on all four reviewed families. The VPN-scoped firewall
rule set deliberately lives on `L3Firewall` (`set_vpn_rules`/`get_vpn_rules`),
keeping firewall one coherent domain.

### `static_routes: StaticRoutes` (added 2026-06-12)
Per-entry static-route CRUD — `StaticRoute(name, destination_cidr,
next_hop)` with `add_static_route` (idempotent by name) /
`remove_static_route` / `list_static_routes` (config view; the RIB read
stays on `Router.get_routing_table`). Composed on **both** WAN-edge
archetypes; `Router` remains read-only per the 2026-06-12 split.
Cross-vendor: all five reviewed families store static routes as individual
objects, so the contract is per-entry CRUD, not list-replace. (From 0.14.0
the record is one entry per next hop, keyed by `(vrf, destination_cidr,
gateway, interface)`, and the name form of `remove_static_route` is
deprecated: `docs/architecture/static-routes-protocol-design.md`, 2026-12-13.)

### `bgp: Bgp` (added 2026-06-12)
Whole-replace BGP configuration — `BgpConfig(enabled, as_number,
neighbors[BgpNeighbor], advertised_networks)` — plus operational reads:
`get_bgp_neighbors` (`BgpPeerStatus` over the RFC 4271 `BgpSessionState`
vocabulary, seeded in full because it is protocol-standard rather than a
vendor taxonomy) and `get_learned_routes` (reusing `wan_edge.RouteEntry`).
Composed on **both** WAN-edge archetypes. The config/read split is
per-method: the configuration write and its paired read are universal,
the operational reads are not — a product without a published BGP state
read raises unsupported-capability there, and one without per-network
advertise control does the same for a non-empty `advertised_networks`.
(From 0.14.0 no process reads and writes `None` where the family can hold no
process; on a family whose BGP object always exists the delta's rules (a)–(c)
say when, and on 2 of the 5 families `None` is refused per value. `enabled=False`
is a held, switched-off process, and the router IDs have members of their own:
`docs/architecture/bgp-protocol-design.md`, 2026-12-13.)

## Cross-vendor neutrality

Every capability is a concept that **the reviewed managed-appliance
families — Meraki MX, Catalyst SD-WAN, FortiGate, Prisma SD-WAN, and (since
the v2 review below) Arista SD-WAN (VeloCloud) — expose through their
management plane** — none is specific to one product. Endpoint *names* differ
across products; the Protocol is intent-level, so the differences live
entirely in driver translation. Three per-method exceptions found by the v2
review are handled via the unsupported-capability convention and listed in
the v2 subsection.

| Capability                     | Meraki MX | Catalyst SD-WAN     | FortiGate        | Prisma SD-WAN   | Arista (VeloCloud)² |
| ------------------------------ | :-------: | :-----------------: | :--------------: | :-------------: | :-----------------: |
| routing / BGP / static         | ✓         | ✓                   | ✓                | ✓               | ✓ (enterprise route table) |
| static_routes (per-entry CRUD) | ✓ | ✓ (service-VPN parcel push) | ✓ (router/static) | ✓ (element staticroutes) | ✓ (deviceSettings static[]) |
| bgp (config / operational read) | ✓ config, ✗ reads | ✓ / ✓ (/device/bgp/*) | ✓ / ✓ (routing monitor) | ✓ / ✓ (bgppeers status+prefixes) | ✓ / ✓ (BGP peer status) |
| sdwan_policy (steering, SLA)   | ✓         | ✓ (app-route, SLA)  | ✓ (SD-WAN rules) | ✓ (path policy) | ◐ (link steering ✓; arbitrary SLA thresholds ✗ — fixed per-class DMPO SLAs) |
| vpn (overlay config + peer status) | ✓         | ✓ (topology policy)  | ✓ (IPsec + monitor) | ✓ (vpnlinks)     | ✓ (Cloud VPN + SD-WAN peers; relational role model) |
| traffic_shaping (+DSCP)        | ✓         | ✓ (QoS policer)     | ✓                | ✓ (QoS profile) | ✓ (business-rule QoS; per-client cap ✗) |
| l3_firewall (ordered)          | ✓         | ✓                   | ✓                | ✓               | ◐ (outbound ✓; generic inbound list ✗; rule logging segment-scoped) |
| l7_firewall (app-aware)        | ✓         | ✓ (app-route/Snort) | ✓ (app-control)  | ✓ (app-ID)      | ✓ (appid/classid match) |
| content_filtering              | ✓         | ✓ (UTD URL-F)       | ✓                | ✓               | ✓ (EFS URL categories, licensed) |
| appliance_nat (1:1/1:N/PF)     | ✓         | ✓                   | ✓ (VIPs)         | ✓               | ✓ (inbound NAT rules + policy NAT) |
| security (IPS / AV)            | ✓         | ✓ (Snort)           | ✓ (IPS/AV)       | ✓               | ◐ (EFS IDS/IPS ✓; anti-malware ✗) |
| uplinks (WAN status)           | ✓         | ✓                   | ✓                | ✓               | ✓ (link status + WAN module) |
| lan (VLANs + DHCP)             | ✓           | ✓                      | ✓                  | ✓               | ✓ (deviceSettings LAN) |
| syslog                         | ✓           | ✓                      | ✓                  | ✓               | ✓ (syslog collectors) |

The reviewed set spans the major commercial managed-SD-WAN appliance
families; they are named here only to show the concept is genuinely shared
rather than borrowed from one product. The endpoint and feature names in
parentheses are each vendor's term for the same intent — they never leak into
`testprotocols`; they live only in the per-driver mapping. A capability that did
not appear across the reviewed families would not have entered the baseline.

² Fifth column added by the v2 review below; ◐ = supported with the noted
per-method exceptions, handled via the unsupported-capability convention.

### Cross-vendor neutrality v2 (2026-06-12 — fifth-family review)

A fifth managed-appliance family — **Arista SD-WAN (the VeloCloud Edge,
driven through the Orchestrator Portal API)** — was reviewed against the
implemented protocol set, alongside a version-pinned re-verification of
Catalyst SD-WAN at Manager 20.12 (which confirmed the original column
unchanged). No protocol or model was invalidated; the read-only `Router`,
the `WanLinkAdmin` exclusion (VeloCloud publishes **no** operational
link-down at all), whole-list-replace semantics (VeloCloud configuration
modules are explicitly full-blob replace), and the intent-level
`SiteToSiteVpn` shape all held. Three v1 "universal" claims are revised:

- **Anti-malware is 4/5, not universal.** The VeloCloud Edge's security
  services are IDS/IPS, URL category/reputation, and malicious-IP filtering —
  no anti-malware engine. `ThreatPrevention.set_malware` stays in the
  baseline; the VeloCloud driver raises unsupported-capability.
- **Arbitrary SLA thresholds are 4/5.** VeloCloud steers on fixed
  per-traffic-class SLAs; a driver cannot faithfully implement
  "failover if latency > N ms" via `configure_sla_policy` and raises
  unsupported-capability rather than approximating with QoE-scoring knobs
  that mean something else.
- **The global per-client bandwidth cap is 2/5** (decision: **kept** in
  `TrafficShaping` under the unsupported-capability convention — see the
  module's support note). Per-uplink caps, shaping rules, and DSCP marking
  remain universal.

Secondary v2 findings, resolved as documentation rather than contract
changes: per-rule firewall logging is segment-scoped on VeloCloud
(approximation documented on `L3Rule.syslog_enabled`); a generic inbound
rule list is absent on VeloCloud (conformance note on
`set_inbound_rules`); the relational hub-role model is recorded as a
mapping pattern in `site_to_site_vpn.py`; `UplinkState` gained `DEGRADED`
on this evidence (link forwarding but impaired — e.g. unstable/lossy
states — previously collapsed into `UP`); and `get_dhcp_leases` is now
documented as a best-effort read (only one reviewed family publishes a
true lease table).

`UplinkState` later gained `UNKNOWN` (the precise-types change, PR #73):
`LinkStatus.state` and `LinkHealthReport.state` now take this vocabulary,
and the reference implementer reports `"unknown"` for a link with no
health data yet — a value the released string contract did not forbid, so
it must keep working, and one distinct from `DOWN` (a link known to be
down). See `precise-types-design.md` (WAN-edge models).

### Data-model neutrality — vocabulary in commons, mappings in the plugin

`testprotocols` is **completely vendor-agnostic — a model must not name, encode,
or even hint at any specific product.** That rules out the usual leak patterns
(`native_id`, `native: dict`, opaque vendor strings, vendor-tagged ids). One
rule applies everywhere:

> **The normalized *vocabulary* lives in `testprotocols`; the
> vendor⇄normalized *mapping entries* live in the testbed plugin.** A driver
> translates on the way in/out of its API; `testprotocols` neither imports nor
> knows the mapping.

Concretely:

- **Every value vocabulary is a normalized `StrEnum` in `testprotocols`** —
  e.g. `RuleAction{ALLOW,DENY}`, `IntrusionMode{DISABLED,DETECTION,PREVENTION}`,
  `IntrusionSensitivity{LOW,MEDIUM,HIGH}`,
  `UplinkState{UP,DEGRADED,DOWN,STANDBY,NOT_CONNECTED,UNKNOWN}`,
  `DhcpMode{SERVER,RELAY,DISABLED}`, `ShapingPriority{LOW,NORMAL,HIGH}`,
  `L7MatchType{APPLICATION,APPLICATION_CATEGORY,HOST,PORT,IP_RANGE,URL_PATTERN}`,
  `SecurityAction{ALLOWED,BLOCKED,DETECTED}`, `ThreatCategory{…}`,
  `SyslogRole{…}`. Enums grow by adding members **on test evidence**, never per
  vendor.

  (Correction of the record: the `UplinkState` list above read
  `{UP,DOWN,STANDBY,NOT_CONNECTED}`, but `DEGRADED` was already a member, added by
  the cross-vendor review recorded earlier in this document, so the old list was
  wrong. Only `UNKNOWN` is new, from the precise-types change, PR #73. Listing
  `DEGRADED` is not a design change.)

  (Update of the record, 2026-12-07: since the unambiguous-members proposal, P2,
  the `UplinkState` list is `{UP,DEGRADED,CONNECTING,DOWN,STANDBY,NOT_CONNECTED,UNKNOWN}`;
  `CONNECTING` is new and `STANDBY`, a role rather than a state, is deprecated. See the
  dated delta of that day at the end of this document.)
- **Taxonomies are normalized key sets owned by `testprotocols`** —
  `ContentCategory` and `ApplicationCategory`. A test blocks
  `ContentCategory.GAMBLING` or an `ApplicationCategory` member — **never a
  vendor id**. These registries grow on evidence.
- **The plugin holds the mapping.** A testbed plugin ships a translation table
  `{ContentCategory.GAMBLING: "<vendor-category-id>", …}`; the capability impl
  maps normalized→vendor on write and vendor→normalized on read. A vendor
  lacking a mapped entry surfaces as a clear *unsupported-capability* error in
  the driver — a coverage gap, **not** a contract leak. `testprotocols` stays
  clean.
- **Read models carry only normalized fields.** e.g. `SecurityEvent(ts, src_ip,
  dst_ip, protocol, action: SecurityAction, category: ThreatCategory,
  description, *, timestamp)` (`ts` is the deprecated text, widened to `str | None`;
  `timestamp` is keyword-only; see `precise-types-design.md`); `UplinkStatus(name, state: UplinkState, ip, gateway,
  public_ip)`. **No `native` bucket.** If a test needs a vendor-only datum with
  no normalized field, that is the signal to **add a normalized field on
  evidence** — not to smuggle a dict.

The two hardest cases were resolved without any vendor leak:

- **L7 applications** → matched at the `ApplicationCategory` level today (an
  individual-`Application` registry is deferred in `GAPS.md` until a test needs
  named-application granularity); the plugin maps the normalized value to the
  vendor app-id. `L7Rule` carries `match_type` + a normalized value, never a
  vendor string.
- **IPS signatures** → **not modelled at all.** Behaviour is asserted via
  `SecurityEvent.action` + `category`; raw signature ids never enter the
  contract.

## Excluded host-substrate levers (explicit)

`conntrack`, `pcap` (`PcapCapture`), `ip_interface` (`IpInterface`), and `nat`
(`Nat`) are **not** on `SdwanApplianceDevice`. They remain on
`SdwanRouterDevice` (`linux_sdwan_router`) for the twin, with their existing
`*WhiteBox` extensions. No `*WhiteBox` is added for the new appliance
capabilities yet — no appliance-only deep-introspection surface has been
identified; one would be added on signal per `LEVELS.md`.

Forced link-down (admin-down an uplink) is likewise **not** on the appliance: a
managed appliance generally cannot admin-down its own uplink via API, so that is
a traffic-controller / infra-controller concern — the same boundary as the netem
precedent. As of 2026-06-12 this is structural, not just conventional:
`bring_wan_down` / `bring_wan_up` moved off `Router` to `WanLinkAdmin`
(`wan_admin:` on the twin only; see `SPLITS.md` 2026-06-12), so `Router` is a
pure read surface and the appliance keeps it plus `uplinks` status.

## Tracking-file entries

- **`SPLITS.md`** — `SdwanPolicyManager` firewall-method removal (2026-06-11):
  coherent-domain split; firewall now owned by `L3Firewall` / `L7Firewall`.
- **`GAPS.md`** — appliance follow-ons recorded as deferred (2026-06-11): the
  individual-`Application` registry and the typed `SdwanPolicyManager`
  path-steering surface; plus any future `*WhiteBox` candidates if
  appliance-only introspection surfaces later. Added 2026-06-12: static-route
  configuration and BGP config + operational read (deferred follow-ups from
  the `SiteToSiteVpn` seeding round).
- **`LEVELS.md`** — none yet (no white-box extensions added for this archetype).
- **This document** — `ApplianceVlans.delete_vlan` added 2026-06-19 (per-object
  CRUD completion; evidence + cross-vendor check recorded inline in the `lan`
  section above). Not a granularity split (`SPLITS.md`) nor a deferred new
  protocol (`GAPS.md`), so recorded here as a dated contract note.

## Verification

Protocol-conformance tests per capability; archetype registration +
`runtime_checkable` `isinstance` gate in the device-types test; `mypy --strict`;
twin regression (`linux_sdwan_router` unchanged); and a vendor-isolation grep
ensuring no product name or vendor id appears anywhere in the `testprotocols`
**package source** (the contract surface). Product names appear only in design
docs like this one, where they document the cross-vendor concept check — never
in a model, enum, or protocol.

## Verification record (2026-10-23)

The archetype was verified against one reference driver per reviewed family in the
maintainers' private reference corpus, at corpus `main` commit `a616ec01691ae1a44c83a33c6edb81418feff7c0`.
Each driver maps every member of the 17 capabilities onto the family's published
management API, citing the document and section it follows, or raises
unsupported-capability citing where the absence is documented. The shape was taken as
fixed: nothing in the package changed, and the findings below are held for the
harmonisation review.

**Families and version lines.**

| Column | Family | Management plane and version line |
| --- | --- | --- |
| 1 | Meraki MX | Dashboard API v1 (reference v1.75.1); MX 18.2 firmware line, not contradicted |
| 2 | Catalyst SD-WAN | SD-WAN Manager 20.12, configuration groups and policy groups |
| 3 | FortiGate | FortiOS 7.4 REST API, standalone (no FortiManager), one VDOM |
| 4 | Prisma SD-WAN | Prisma SD-WAN API as published 2026-08-24, each resource at its newest published version |
| 5 | Arista SD-WAN (VeloCloud) | Orchestrator 6.0 portal API (the design named no version line; pinned at 6.0, since URL category filtering, which column 5 grades ✓, is new in 6.0.0) |

**Counts over the 79 members.** Mapped; mapped with a stated gap (a `partial:` line on
the member, or on the capability's implementation as a whole, which counts for each of
its members); unsupported.

| Family | Mapped | Mapped with a stated gap | Unsupported | Total |
| --- | --- | --- | --- | --- |
| Meraki MX | 67 | 7 | 5 | 79 |
| Catalyst SD-WAN | 72 | 3 | 4 | 79 |
| FortiGate | 74 | 3 | 2 | 79 |
| Prisma SD-WAN | 48 | 23 | 8 | 79 |
| Arista SD-WAN (VeloCloud) | 52 | 13 | 14 | 79 |
| **All five** | **313** | **49** | **33** | **395** |

The table stands as first written. The 2026-12-28 note on SLA policies below changes the last family's
counts: one member more is unsupported, one fewer is mapped with a stated gap.

Across the five drivers: 216 `lossy:` lines (a rendering that loses information), 40
`partial:` lines (a gap in a supported member) and 138 `unverified:` lines (a field or
reply shape the cited page does not print), counting a line whose first token, after an
optional comment marker, is the annotation.

**Unsupported cells.**

| Member | Families | Where the absence is documented |
| --- | --- | --- |
| `DeviceInfo.manufacturer` | all five | each plane's device read publishes no manufacturer field |
| `SdwanPolicyManager.apply_policy` | all five | deprecated in 0.13.0 with no successor (`DEPRECATIONS.md`) |
| `TrafficShaping.set_global_client_bandwidth`, `get_global_client_bandwidth` | Catalyst SD-WAN, Prisma SD-WAN, Arista SD-WAN (VeloCloud) | QoS per forwarding class and interface (Policy Groups Configuration Guide); bandwidth per business priority and per circuit (Prisma SD-WAN API); rate limiting per flow (VeloCloud 6.0 Administration Guide, "Configure Business Policy") |
| `Bgp.get_bgp_neighbors`, `get_learned_routes` | Meraki MX | the BGP calls publish configuration only |
| `SdwanPolicyManager.remove_policy` | Meraki MX | the uplink preferences are ordered lists with no name or id |
| `SdwanPolicyManager.set_active_active_vpn` | Prisma SD-WAN, Arista SD-WAN (VeloCloud) | no concurrency switch: VPN links are brought up one by one (Prisma SD-WAN API); links steer by default (6.0 Administration Guide, "Configure Business Policy") |
| `ThreatPrevention.set_malware`, `get_malware` | Prisma SD-WAN, Arista SD-WAN (VeloCloud) | the security profile group carries no antivirus profile (Prisma SD-WAN API, "Create a Security Profile Group"); no anti-malware engine (6.0 Administration Guide, "Firewall Overview") |
| `ApplianceVlans.get_dhcp_leases` | Prisma SD-WAN, Arista SD-WAN (VeloCloud) | no lease, binding or client-address read is published |
| `L3Firewall.set_inbound_rules`, `get_inbound_rules` | Arista SD-WAN (VeloCloud) | inbound traffic is blocked unless port-forwarding or 1:1 NAT rules admit it (6.0 Administration Guide, "Firewall Overview") |
| `L3Firewall.set_vpn_rules`, `get_vpn_rules` | Arista SD-WAN (VeloCloud) | the firewall module holds one outbound list per segment, none scoped to overlay traffic |
| `SdwanPolicyManager.configure_sla_policy`, `remove_sla_policy`, `get_sla_policies` | Arista SD-WAN (VeloCloud) | the application SLAs are fixed per traffic class (6.0 Administration Guide, "Configure Business Policy"); the read since 2026-12-28 (the delta of that date) |

`Router.get_telemetry` and `ContentFiltering.get_url_rules`, deprecated in 0.13.0,
return their successors' records in the released form on all five families.

**Corrections to the neutrality table.** One rule for every column: a capability cell
that changes, and a member graded ✗ where the design's cell does not already say ✗, is
listed; a member graded ◐ is counted above under "mapped with a stated gap" and listed
only where it lowers a design cell that reads plain ✓ (a cell already ◐ keeps its ◐
members to the count). The `Router` reads are graded against the "routing / BGP /
static" row. All columns: `DeviceInfo.manufacturer` ✗ (no row); `SdwanPolicyManager.apply_policy`
✗ (deprecated in 0.13.0, no successor); `Router.get_link_health` ◐ (no plane publishes a
route-installed flag) and `Router.read_telemetry` ◐ (no uptime duration). Column 1:
`SdwanPolicyManager.remove_policy` ✗; syslog ✓ with a stated gap (the network-scope call
is marked deprecated by the family); `Router.get_routing_table` ◐ (the static routes and
the VLAN subnets), `SdwanPolicyManager.get_application_flows` ◐ (an aggregate per
application and destination), `ApplianceVlans.get_dhcp_leases` ◐ (a client table).
Column 2: the capability cells stand — no member is reachable only through the legacy
centralized or localized policy API at 20.12; `ApplianceVlans.get_dhcp_leases` ◐ (the
ARP table); the per-client cap ✗. Column 3: the capability cells stand;
`Bgp.get_bgp_neighbors` ◐ (no received-prefix count). Column 4: content_filtering ✓ → ◐
(the profile and URL categories are Strata Cloud Manager candidate configuration; the
push to Branch Security has no target in the published push API); appliance_nat ✓ → ◐
(the translation is an interface's NAT pool); security ✓ → ◐ (anti-malware ✗;
intrusion as the profile attached or detached; security events are policy denials only);
`SdwanPolicyManager.set_active_active_vpn` ✗, `get_uplink_selection_settings` ◐ and
`get_application_flows` ◐ (a flow names a path, not a WAN interface);
`Router.get_routing_table` ◐ (the routes each interface reports);
`ApplianceVlans.get_dhcp_leases` ✗ and the other four `ApplianceVlans` members ◐ (the
VLAN tag is the element subinterface's, not written); the per-client cap ✗. Column 5:
`SdwanPolicyManager.set_active_active_vpn` ✗ and `remove_sla_policy` ✗;
`L3Firewall.set_vpn_rules` / `get_vpn_rules` ✗; URL categories ✓ on an enterprise-wide
object and URL rules ◐ (matched as host names); `get_malware` ✗ beside `set_malware`;
`ApplianceVlans.get_dhcp_leases` ✗; `Router.get_routing_table` ◐ and
`Bgp.get_learned_routes` ◐ (the overlay route table, no edge routing table). The
per-client cap, given as 2/5 above, is Meraki MX and FortiGate.

**Findings for the harmonisation review.** Each changes no shape here.

- `DeviceInfo.manufacturer` is published by none of the five families (all five).
- `SdwanPolicyManager.remove_policy(name)` has no key where the steering rules carry no name (Meraki MX).
- Rule and route names: `UplinkSelectionRule.name` and `ShapingRule.name` are not stored (Meraki MX), `StaticRoute.name` has no field (Catalyst SD-WAN), while `L3Rule` and `L7Rule` carry no name where the plane keys rules by one (Prisma SD-WAN, Arista SD-WAN (VeloCloud)).
- `SdwanPolicyManager.set_active_active_vpn` is a switch on one family (Meraki MX); unsupported on Prisma SD-WAN and Arista SD-WAN (VeloCloud), `False` refused on FortiGate, approximated by the overlay path limit on Catalyst SD-WAN.
- `SdwanPolicyManager.set_default_uplink` has no default-uplink field on FortiGate (member priority, ending the other members' load balancing), Prisma SD-WAN (circuit cost) and Arista SD-WAN (VeloCloud) (a catch-all rule).
- `LinkHealthReport.loss_percent` is a required `float` filled 0.0 where no sample exists (all five); candidate `float | None`.
- `LinkHealthReport.route_installed` is published by no family (all five read it from the uplink state); `sla_compliant` is published by FortiGate only (the other four read it from the uplink state).
- `Telemetry.uptime_seconds`: no family publishes an uptime duration (all five); FortiGate, Prisma SD-WAN and Arista SD-WAN (VeloCloud) publish a boot time.
- `Router.get_routing_table` has no routing-table read on Meraki MX, Prisma SD-WAN and Arista SD-WAN (VeloCloud).
- `SdwanPolicyManager.get_application_flows` is an aggregate, not flows, on Meraki MX, Prisma SD-WAN and Arista SD-WAN (VeloCloud).
- `ApplianceVlans.get_dhcp_leases` is a true lease table on FortiGate only; a client table (Meraki MX), the ARP table (Catalyst SD-WAN), absent (Prisma SD-WAN, Arista SD-WAN (VeloCloud)).
- Write scope: whole-list members realised on a shared object — organization objects (Meraki MX: VPN firewall rules, the BGP AS number), profiles a configuration group can share and the overlay topology (Catalyst SD-WAN), site-bound and tenant policy sets (Prisma SD-WAN), the enterprise profile's Cloud VPN and the URL categories (Arista SD-WAN (VeloCloud)); none on FortiGate.
- `VlanConfig.dhcp_mode` `RELAY` names no relay servers: refused per value (all five).
- `ApplianceVlans.delete_vlan` refuses different VLANs per family: the last or a route-referenced VLAN (Meraki MX), the last LAN network (Prisma SD-WAN, Arista SD-WAN (VeloCloud)), a referenced interface by the unit itself (FortiGate), none (Catalyst SD-WAN).
- `VlanConfig` names no parent interface or tag binding (FortiGate, Prisma SD-WAN).
- DHCP options: an integer option has no type (FortiGate, Catalyst SD-WAN), options are refused (Prisma SD-WAN, Arista SD-WAN (VeloCloud)); `ReservedRange.comment` is required (Meraki MX) and kept by no other family.
- `BgpConfig.enabled` has no off switch (FortiGate, Catalyst SD-WAN, Prisma SD-WAN); `BgpNeighbor` carries no hold time or multi-hop, both required (Meraki MX).
- NAT rule uplinks contradict: a named uplink is required (Meraki MX 1:Many, Arista SD-WAN (VeloCloud)), only `any` is expressible (Catalyst SD-WAN, Prisma SD-WAN); FortiGate's mappings need admitting policies the model does not name.
- Uplink identifiers are family words — `wanX` (Meraki MX), tunnel colors (Catalyst SD-WAN), edge interfaces (Arista SD-WAN (VeloCloud)).
- `UplinkSelectionRule`: no source port (FortiGate); prefixes and applications only, no performance class (Prisma SD-WAN); an internet rule names no uplink at 20.12 (Catalyst SD-WAN).
- `L7Rule`: deny only (Meraki MX); application and category matches only (FortiGate); catalogue applications only (Prisma SD-WAN).
- Taxonomies: `ContentCategory.MALWARE_SITES` and `PHISHING` have no content category (Meraki MX); six `ApplicationCategory` members have no category (FortiGate).
- `ThreatPrevention`: intrusion detection and sensitivity are not settable (Prisma SD-WAN, Arista SD-WAN (VeloCloud)); security events are denials only (Prisma SD-WAN, Arista SD-WAN (VeloCloud)) or IPS alerts only (Catalyst SD-WAN).
- `TrafficShaping`: the per-client cap is one limit for both directions (FortiGate); a per-rule kbps limit is not expressible (Prisma SD-WAN, Arista SD-WAN (VeloCloud)).
- `SyslogServer`: no port or role field (Catalyst SD-WAN), roles not written (FortiGate), flow and URL roles refused (Arista SD-WAN (VeloCloud)).
- IPv6: the models carry one string per address for both families; the planes keep IPv4 and IPv6 apart and the drivers refuse IPv6 values (FortiGate, Arista SD-WAN (VeloCloud)); the embedded-security rules take IPv4 only at 20.12 (Catalyst SD-WAN).
- `RouteEntry.interface` and `metric` are required: `""` and 0 where the plane prints neither — the learned routes (Catalyst SD-WAN, FortiGate, Prisma SD-WAN) and the routing table's metrics (Meraki MX, Prisma SD-WAN); candidate `str | None` and `int | None`, the twin of `loss_percent`.

**Migration already announced (0.13.0, removal 2027-04-15).** A consumer pinned below
0.13.0 already faces: `Router.get_telemetry` → `read_telemetry`; `SdwanPolicyManager.apply_policy`
(no successor); `ContentFiltering.get_url_rules` → `read_url_rules`;
`TrafficShapingRule` and `VPNPeerStatus` (no successor); the port text fields of `NatRule`
(`dst_port`, `translated_port`) and `L3Rule` (`src_port`, `dst_port`) → the typed
ports; `SecurityEvent.ts` → `timestamp`; `NatRule.mode` / `protocol`,
`LinkStatus.state` and `LinkHealthReport.state` narrowing to their enums; the
empty-string absences of `NatRule`, `L3Rule`, `UplinkStatus` and `LinkStatus.ip_address`
→ `None`. The findings propose that a harmonisation change land beside this
migration, so a consumer migrates once; its deprecation period is set by that change.

**`GAPS.md` entries.** `LinkHealthReport.loss_percent`: 0.0 where a family has no
sample (new, low); `ApplianceVlans.get_dhcp_leases`: a lease table one of five
reviewed families publishes (new, low); the 2026-06-11 appliance health entry gains an
update (no uptime duration on any family; a boot time on three). `DeviceInfo.manufacturer` is a harmonisation
candidate on an existing member and has no entry of its own.

**2026-12-03 — the harmonisation items.** The harmonisation proposal
(`docs/proposals/2026-12-02-harmonisation.md`; its `feat:` PR) changed these cells of the
five families; the record above stands as it was verified. P1: `DeviceInfo.manufacturer`
returns `None` on all five instead of raising; `oui` is read on one family, from the
controller's device MAC, inferred, after a cited check of the vendor's virtual-product
names, and is `None` on four, three of which derived it from an address before. P3:
`Telemetry.boot_time` is filled on three families and `None` on two. P4:
`VlanConfig.relay_targets` is written in the plane's relay field on all five, which refused
`RELAY` before, and `RELAY` with no relay targets is a `ValueError` before any request on
all five; `VlanConfig.interface` is written and read on two families, read on one, and a
named interface is refused per value on three. Driver-facing text met after alignment:
`set_active_active_vpn` raises on the three families whose tunnels are always concurrent or
never (one of them mapped the call to a tunnel-count setting before), `False` is refused per
value on one and both values are written on one; a NAT rule kind a family binds to exactly
one uplink refuses `"any"` per value; an `UplinkSelectionRule` match a family cannot express
is refused per value (two families now check it against the plane's forms before any
request), and so is a preferred uplink (one family dropped it with a stated loss before); an
`L7Rule` category match with no counterpart in the family's catalogue is refused per value
(one family wrote the neutral word before); the per-client `ShapingRule` limit one family
writes in both directions keeps its stated loss. The appliance drivers elide URLs and
free text in their error texts as the other sets' drivers do; the redaction of secret
lines those sets apply is not carried over, since no appliance record field is
secret-typed (the proposal's Design delta (2026-12-03) (e)). (2026-12-16: the
rule that no error holds a secret is withdrawn from the contract, so no such
redaction is owed on any set: `docs/archetypes/README.md`, "Error text";
`docs/proposals/2026-12-11-reversible-writes.md`, the note of 2026-12-16 to
items P1 and P10.) The date in the record's
"Migration already announced" line, 2027-04-15, is the earliest removal date, not a fixed
one (the deprecation register's wording).

**2026-12-07 — the unambiguous-members items.** The unambiguous-members proposal
(`docs/proposals/2026-12-05-unambiguous-members.md`; its `feat:` PR) changes these
records of the appliance; the record above stands as it was verified. P2: `UplinkState`
says only whether the uplink is usable. `UP` is usable, whether or not it carries traffic
now; `DEGRADED` forwards but is impaired, and nothing else; the new `CONNECTING` is coming up
and not yet forwarding; `UNKNOWN` is the cannot-tell member, an unrecognised status word
included, which never fails the list; `STANDBY` is deprecated. The role moves to
`UplinkStatus.carrying_traffic` (`True` carrying traffic, `False` reported as not carrying
it, no reason implied; `None` where no role is known: the family publishes none, or the
driver does not recognise the uplink's status word, the proposal's Design delta
(2026-12-07)); two of the five families publish a role. What the state reflects is a tag
per record, `UplinkStatus.state_basis` (`HEALTH_CHECK`, `INTERFACE`,
`CONTROL_CONNECTION`, `COMPOSITE`, `UNSTATED`), set with the state and never derived from
another basis; the proposal grades one family each as health check, interface and control
connection and two as composite, and the reference drivers record each family's basis with
its source. P3 adds `UplinkStatus.transport`, the family's transport label or colour,
readable and never a key: the uplink name of every member is the name `get_uplinks()`
reports (`testprotocols.wan_uplinks`). P4: `UplinkSelectionSettings.default_uplink` and
`SdwanPolicyManager.get_default_uplink` name the uplink the family designates as primary,
which carries all default-routed traffic that no rule steers elsewhere only while
`load_balancing_enabled` is not `True`; `""` (announced; `None` at removal) is "the family
holds no primary", and a driver never names one by position or from a cost or priority.
`load_balancing_enabled` is default-routed internet traffic shared across more than one
uplink, and `active_active_vpn` the setting `set_active_active_vpn` writes; each is `None`
where the family has no such setting, never a constant or an overlay quantity.
`set_default_uplink(None)` removes the primary, and a family that always holds one refuses
`None` per value. The settings record of each family in the verification record above is
superseded on these points. P7: the "flat ordered list replaced whole" of `L3Firewall`, and
the other appliance lists and objects, are written under "Read and write reach"
(`docs/archetypes/README.md`): a write reaches what its read reports, nothing else.

**2026-12-07 — the addendum items.** The addendum to the unambiguous-members proposal
(`docs/proposals/2026-12-07-unambiguous-members-addendum.md`, P1 to P6 and P10 to P12; the same
`feat:` PR) changes these records of the appliance and the delta before this one, which stand
as written. P1 to P4 reach the appliance through `SiteToSiteVpn` and are recorded in the
site-to-site VPN design's delta of the same day (the peer kind, the metrics grain, the subnet
list, the exclusion exit); with P4, on the families whose exclusions are rules of the steering
list, `SdwanPolicyManager.get_uplink_selection` and `set_uplink_selection` neither report nor
write a rule carrying the exclusion members' mark, and `set_uplink_selection` refuses per value
a request whose rules' position relative to a held marked exclusion is not determined by the
request. P2's
placement: `get_vpn_session_metrics` was placed as core on a count of 4 of 5 appliance families
made before the merged proposal's device checks. The recorded counts give 1 family under the
merged proposal's rules, 2 under the addendum's (a figure per tunnel, a figure per pair of local
uplink and remote site), 3 more once a recorded check names a statistic (2) or shows a measuring
side (1), and none without an overlay figure, against this archetype's core threshold, a
majority, 3 of 5. The member is recorded here as **optional**: it stays declared on
`SiteToSiteVpn`, a family without an admitted figure refuses it with the source of the absence,
no core claim of this archetype rests on it, and it becomes core by a dated note here when
recorded checks bring the set over this threshold. P5: `UplinkState.UNKNOWN` gains a third reason, the
product's own indicators for the uplink disagree (two health checks that measure it report
different states), never resolved by picking one; the uplink reads of `WanUplinks` come under
"Ambiguous object" (`docs/archetypes/README.md`): an uplink whose state is ambiguous is reported
with `UNKNOWN` and its role as published, and an ambiguity in `transport`, an address field or
the name makes the read raise naming the uplink, so no uplink is left out. A family that holds no
setting designating a primary uplink reads `""` from `get_default_uplink` on every unit, accepts
`set_default_uplink(None)` as a write that changes nothing and refuses a named uplink; a cost,
priority, weight or position is not a designation. The default uplink is a designation on 1 of 5
families, so the delta above's "`set_default_uplink(None)` removes the primary" holds there
only. P6: `Router.get_active_wan_interface` is deprecated (one carrying uplink, its name; none,
`None`; several, refused naming them; the role is `UplinkStatus.carrying_traffic`, never
inferred); `testoperations.sdwan.carrying_uplinks` partitions the uplinks by that role, and
`measure_failover_convergence` takes `uplinks=` and a required `deadline_ms=` and waits until
the impaired uplink is reported not carrying and another carrying, the released form with
`router` deprecated. P10: `ContentFiltering` gains `get_url_patterns` / `set_url_patterns`, an
action per URL pattern (`WebAction`: `ALLOW`, `BLOCK`, `ALERT`, `DEFER`, `DEFER_LOGGED`), the
match asked per pattern (`UrlMatch`) or tagged per family (`UrlMatchKind`), in evaluation order.
The pair is **core** on this archetype: implementable on 5 of 5 families (on one as rules of a
firewall list two other members write), above the core threshold of 3 of 5; `BLOCK` on 5 of 5,
`ALLOW` on 4 of 5, `ALERT` on 1, `DEFER` and `DEFER_LOGGED` on 1; a match per pattern on 2 of 5,
a fixed match stated on 1, `UNSTATED` on 2 until a device check. The released `set_url_rules`
and `read_url_rules` are deprecated beside them, and the
blocked-category members stay as released. The read refuses on a unit where it would leave an entry out,
until the read of left-out entries of the proposal to follow (`GAPS.md`, 2026-12-07). On the
family whose URL rules sit in the outbound firewall list, `L3Firewall`'s outbound pair and
`L7Firewall` leave the rules carrying the URL members' mark out of their reads and writes and
refuse a request whose rules' position relative to them is not determined by the request. P11: `RuleAction.REJECT`
(the rule itself is set to answer the sender) and `MalwareMode.DETECTION` (detects and logs, does
not block) are added, `DENY` and `ENABLED` narrowing at the end of a deprecation period;
`L3Rule.traffic_logging` (`TrafficLogging`: `OFF`, `SECURITY_EVENTS`, `ALL`) is the typed form
beside the deprecated `syslog_enabled`, and `ShapingRule.priority_level` carries the device's
own priority number. A family whose logging is set per list or per segment writes a request
whose rules agree on the level as that list's setting and refuses one whose rules differ, which
supersedes the "approximation documented on `L3Rule.syslog_enabled`" of the record above. A
write sets only what its read reports back ("Reads back"), so a rule
name, a DHCP range label or reservation name, a bandwidth limit or an allowance the family cannot
hold is refused per value, never dropped, rounded or supplied. P12: the declared read returns
`DeclaredCapacity`, the declared figures with `CapacityEnforcement` (`INFORMATIONAL`,
`ENFORCED`, `UNSTATED`), so whether a declaration also caps traffic is a tag per uplink on
the read, never a field of the write (`SPLITS.md`, the 2026-12-07 note in the entry of the
merged proposal's P1).

**2026-12-09 — the shaping priority optional, a NAT rule with no forwards, the syslog key.** The
`feat:` PR of the unambiguous-members proposals (PR #122) adds these sentences, which no proposal
item records, by the maintainer's decisions of 2026-12-08 (the NAT rule, the syslog key),
2026-12-09 (the optional priority) and 2026-12-10 (a rule with no priority); the record above
and its deltas stand as written. `ShapingRule.priority` is
`ShapingPriority | None`, default `None` (released: `ShapingPriority.NORMAL`), beside
`priority_level`: a rule states at least one of them, both `None` being malformed in every
family. A family whose levels are the three neutral ones reads `priority`, with
`priority_level` `None`; a family with more levels reads `priority_level`, and
`priority` the neutral level the family documents for that value or `None` where it documents
none ("Nothing derived"), where the addendum's P11 made that read raise ("Ambiguous object"); a
given `priority_level` is written with `priority` `None` or its documented neutral level, and
refused per value beside another level, outside the family's scale or where the family has no
numbered scale. This replaces the read's raise and the write's refusal for a device value with
no documented neutral level that the `ShapingRule` docstring stated under P11. A rule the device
holds with no priority reads `NORMAL` with `priority_level` `None`, the device's default
scheduling being `NORMAL` by definition, not a derived value; a write of `NORMAL` to such a
family or rule sends no priority command, and a family whose rules hold no priority reads
`NORMAL` and refuses every other level, and any `priority_level`, per value. The released
type and default change in this release without a deprecation period, by the maintainer's
decision of 2026-12-10, since two forms could not coexist with one meaning; this is a
maintainer departure outside the no-period exception
(`docs/architecture/precise-types-design.md`, "The no-period exception", the paragraph of
2026-12-10).
`OneToManyNatRule`: a rule with no forwards is written where the family holds the rule as an
object of its own, and refused per value where the rule exists on the device only through its
forwards, since it cannot read back ("Reads back"). `SyslogServer` is identified by `host` and
`port` ("Matched by key"), as the L2 switch design's delta of the same day records.

**2026-12-20 — the own state of a VLAN, a firewall rule, a NAT entry, a shaping rule and an
uplink.** The own-state proposal (`docs/proposals/2026-12-18-own-state-per-object.md`, P5, P11, P12,
P13, P17; its `feat!:` PR, PR #132) adds a defaulted, keyword-only own-state field to five
released records of this archetype; the record above and its deltas stand as written. Counts are
of the 5 appliance reference families. P5: `VlanConfig.enabled`; 1 family reports a VLAN it left
out (so `get_vlan` stops raising `KeyError` and `set_vlan` of its id stops being refused) and
writes the state, 1 that read the VLAN as on reads and writes it, 2 read `True` and refuse `False`
per value, 1 the same until its form is established. P11: `L3Rule.enabled`; 2 families report a
switched-off rule in its place and write the state, instead of leaving it out and counting it for
placement, 1 refuses `False` per value (no switch), 2 refuse it per value until the form is
established. P12: `enabled` on `PortForwardRule` and `OneToOneNatRule` (as `appliance_nat`); 2
read and write it (1 as the router family of its operating system; 1 reports instead of leaving
out and stops creating every entry on), 1 refuses `False` per value, 2 refuse it until its form is
established. P13: `ShapingRule.enabled`; 2 report instead of leaving out and write the state (1
drops its placement count for an off rule), 1 refuses `False` per value, 2 until established.
P17: `UplinkStatus.admin_enabled: bool | None`, the uplink's own setting apart from its state:
filled on the 5 families from the setting (1 needs one more read of the uplink settings); `None`
is the cannot-tell reading, never a guess, and is what the one family whose field's meaning is
inferred reads if its device check finds the field is not the uplink's own setting. The write is
`WanLinkAdmin`, which the archetype composes as `wan_admin` (round 2 of the proposal, an
`extend` of the released archetype): every reviewed appliance family shows the setting, 4 with
its meaning on a page or the same operating system's page, 1 with the field on its API document
and its meaning inferred (a device check), and the 5 drivers implement `bring_wan_down` and
`bring_wan_up` (`SPLITS.md`, the note of 2026-12-22 under the entry of 2026-06-12, which
reverses that move for the appliance). The archetype gate asserts `wan_admin`. A held-off object is reported in the place the
device holds it, a whole-list write that omits it removes it and a request of its key writes the
state the request gives. A hand-built record without the field states "on". The static routes, VPN,
BGP and DHCP members of this archetype are in the deltas of 2026-12-20 of their own designs.

**2026-12-25 — rules with a condition the record has no field for; removals.** The driver-rules
proposal (`docs/proposals/2026-12-24-driver-rules.md`, P2, P3 and P4; its `feat:` PR) changes
these members on the appliance columns; the record above and its deltas stand as first written.
The rule and NAT records gain `unreported_matches`, since every one of the 5 appliance families
holds a match condition the records do not state: such a rule is reported with the condition
named, where it was left out. A list that leaves out a key the device holds twice is sent and
removes both entries. `ApplianceVlans.delete_vlan` is sent for every VLAN, the last LAN VLAN
included; what the device refuses is reported as a rejection. On a family whose outbound address
rules, application rules and URL rules, or two of these, are one first-match list, a block of one
list goes ahead of an allow of another, where the write was refused before (the proposal's Design
delta; accepted 2026-12-26). `ApplianceVlans.set_vlan`: where a held DHCP option differs from the
field that states its code, the read raises, and a write in server mode sets the field and removes
the option (accepted 2026-12-26).

**2026-12-26 — discard routes, own switches of DHCP entries, keys and order.** The
router-and-switch-records proposal (`docs/proposals/2026-12-25-router-and-switch-records.md`,
P7, P8 and P15; its `feat:` PR) changes these records on the appliance columns; the record
above and its deltas stand as first written. P7: `DhcpReservation.enabled` and
`DhcpOption.enabled` reach `VlanConfig`; no driver of the 5 families found such a switch, so
they read `True` and refuse `False` per value. P8: 2 of the 5 hold a discard route, 1 with a
documented notice (silent) and 1 that reads `UNSTATED`; 3 refuse `discard=True`. P15: a BGP
neighbour is identified by *peer_ip*, *advertised_networks*, *relay_targets* and
*reserved_ranges* are sets, and *dns_servers* is ordered.

**2026-12-26 — several addresses per side; a DSCP match; the scope of a limit.** The filter and NAT
rules proposal (`docs/proposals/2026-12-25-filter-and-nat-rules.md`, P3, P6, P7, P8 and P9; its
`feat:` PR) changes these records, which stand above as first written. `L3Rule` gains `src_cidrs`
and `dst_cidrs` beside the deprecated texts, so that a rule with several addresses on a side no
longer makes the read raise; 3 of the 5 appliance families can fill more than one.
`unreported_matches` names the value of each condition and is part of the key. `TrafficMatch` gains
`DscpMatch`, and a rule whose every condition is a word has no match. `ShapingRule.limit_scope` says
whether all matched traffic shares the limit or each client has it for itself. On the inbound NAT
records a read gives `"any"` only where the device's own entry names no uplink.

**2026-12-27 — syslog: the four-part key, the TLS object, the switch.** The syslog-transport
proposal (`docs/proposals/2026-12-25-syslog-transport.md`, P1 to P3; its `feat:` PR) changes
these members; the record above and its deltas stand as first written, save the key of
`SyslogServer` in the delta of 2026-12-09, which is replaced: *host*, *port*, *transport* and
*vrf* together identify a destination. `SyslogServer` also carries `tls_profile`, the device's
name of the object that verifies the server. Counts are of the 5 appliance families. P1: 1
writes all four transports, 1 writes UDP, TCP and TLS, 1 writes UDP and TCP, 1 writes UDP until
the words of the others are confirmed for the server, and 1 writes TLS, and with TLS off
`SyslogTransport.UNSTATED`, since its setting names no transport there (the maintainer's decision
of 2026-12-27). On the 2 that write UDP and TCP, or UDP, a held entry that prints a port and no
transport reads `UNSTATED` too, and a new one is written so. 1 writes a *vrf*; the others
refuse one per value. The 1 that holds its destinations per segment reports those of the
segment its driver manages, as the docstring of `get_syslog_servers` says, and leaves the
others as held. P2: 1 writes *tls_profile*; on 2 an entry that names a certificate makes
the read raise until its role is established. P3: 1 implements the switch pair, for the
segment (`GAPS.md`, 2026-12-27).

**2026-12-27 — every rule, every instance.** The every-rule-shown proposal
(`docs/proposals/2026-12-27-every-rule-shown.md`, P1 to P8; its `feat:` PR) changes these
members; the record above and its deltas stand as first written, and where they say otherwise
this delta replaces them. Counts are of the 5 appliance families, from the proposal. P1: `vrf`
names the part of the device with its own routes, a segment or a service VPN included
(`docs/archetypes/README.md`, "One meaning of `vrf`"). The rule lists of `L3Firewall`,
`L7Firewall`, `NatRules`, `TrafficShaping`, `SdwanPolicyManager` and `SiteToSiteVpn` take it: 1
family on every list, 1 on the NAT, VPN, shaping, steering and exclusion lists, 1 on the steering
rules only; the other 2 refuse every value but `None`. P3: `SiteToSiteVpn.get_policy_routes`
returns the entries that
send a flow around the routing table: 1 family implements it, 1 refuses it until its driver can
read them (`GAPS.md`, 2026-12-26), and 3 refuse it because each such entry they hold is one that `get_vpn_exclusions` or
`SdwanPolicyManager.get_uplink_selection` returns. P4
and P5: `L3Firewall.get_rule_table`
returns the one rule table of the device in its own order, on 3 families; on 1 it needs a later
controller release than the one its driver is built for, and 1 holds each list apart. P6:
`ShapingRule.limit_group` says which rules share one limit, on 1. P8: on 1 family the rule lists
cover every policy set of the stack.

**2026-12-27 — LAN networks of every instance; one without a VLAN id; what BGP advertises.** The
lan-and-routing-records proposal (`docs/proposals/2026-12-27-lan-and-routing-records.md`, P2 to
P5). P2: each of the 5 families can put a LAN network in a routing instance, so a VLAN is
identified by *vrf* and *vlan_id*, and a lease states its instance or `LeaseVrf.NOT_REPORTED`.
P3: 1 family holds LAN networks without a VLAN id, identified by *vrf* and *name*; the others
refuse `vlan_id=None` on a write and hold none of any name. The single LAN of a network without
VLANs is a named gap on 1 (`GAPS.md`, 2026-12-26). P4: each reports its `advertisement_rules`.
P5: 1 holds `neighbor_ranges`.

**2026-12-27 — syslog of every segment, and a destination that receives other messages.** The
servers-channels-bindings proposal (`docs/proposals/2026-12-27-servers-channels-bindings.md`, P4
and P5) replaces two statements of the syslog delta above. The 1 family that holds its
destinations per segment reports and writes those of every segment, the segment named by *vrf*,
and no destination is left out by design; its switch pair takes *vrf* too. So 2 of the 5 write a
*vrf*, and the others refuse one per value. 2 families hold destinations that receive messages no
role covers, named in *other_messages*.

**2026-12-27 — one key twice in a request.** One key twice in a request is the caller's error on
every family: where the contract states the key of a list, a request with two entries of one key
raises `ValueError`, naming the key, before anything is sent (the maintainer's decision of
2026-12-27). It covers the steering, shaping and NAT rules, the exclusions, the URL patterns,
the syslog destinations and the DHCP reservations and options of the five families, which
refused it per value. Two entries of two keys that a family's device can hold only as one stay
refused per value.

**2026-12-27 — the burst of a rate limit** (the proposal's date; accepted 2026-12-28). The burst-size proposal
(`docs/proposals/2026-12-27-burst-size.md`, P1 and P2) adds `ShapingRule.limit_burst`, the two
bursts of `BandwidthLimit` and the two arguments of `TrafficShaping.set_uplink_bandwidth`. Counts
are of the 5 appliance families, from the proposal. P1: 1 holds a burst for a rule's limit, an
amount in bytes; 2 hold a limit without one and refuse a burst per value; the other 2 refuse a
limit in kbit/s on a rule already. P2: none holds a burst for an uplink's limit: 2 refuse it per
value, and 3 refuse the member whole, as before.

**2026-12-28 — an SLA policy that says what the device judges a path by.** The SLA-policy proposal
(`docs/proposals/2026-12-27-sla-policy-thresholds.md`, P1 and P2; its `feat!:` PR) changes these
members; the record above and its deltas stand as first written, save the row of the refused SLA
members, which gains `get_sla_policies`. Counts are of the 5 appliance families, from the proposal;
each family's form is in the tables of that date in `typed-path-steering-protocol-design.md`. P1:
the three thresholds of `SLAPolicy` are `float | None`, default `None`: the policy states no such
threshold. 4 hold a policy with a threshold left out. The 1 whose classes are fixed refuses
`get_sla_policies` whole, as it refuses both writes: its stored latency thresholds serve a quality
score, and `[]` would say that no class steers the traffic. Its count of unsupported members above
rises by one, and its members mapped with a stated gap fall by one. 2 hold `min_mos`; 1 each holds
`use_remote_status`, `probe_thresholds`, `best_path_fallback` and `utilization_thresholds`; of the 4,
those without a field refuse a value per value. `unreported_conditions` names what no field states, on 1 for a
documented form. P2: 1 holds `UplinkSelectionRule.when_no_path_meets`. The four fields that 1 family
holds, and the values of P2, are the maintainer's stated exception of 2026-12-28 to the bar of two
families, which stands (`docs/archetypes/README.md`, "The evidence bar").

**2027-01-01 — uplink limits and shaping rules; the overlay participation; a peer the device does
not report.** The router-state-as-found proposal
(`docs/proposals/2027-01-01-router-state-as-found.md`, P6 and P12; its `feat!:` PR) changes the
texts of these members; the records above and their deltas stand as first written.
`get_uplink_limits` of a family that marks no uplinks reports every routed interface, a family
whose shaping rules act only beside a limit says so, and a limit written over a held policy of the
limit's own kind that states no limit raises the no-acknowledgement error (`0` is sent there, as the
removal), while a policy of another function in the slot stays refused per value (row 23). `set_vpn_config(None)` is not reversible on a
family that marks the participation by a value no field states (row 10). An exemption from source
NAT the device already holds alone may be written back (row 22). P6 is in `bgp-protocol-design.md`,
the delta of this date.

**2027-01-02 — settings held on a neighbour, a log destination and a hub.** The router-settings
proposal (`docs/proposals/2027-01-02-router-settings.md`, P2, P4 and P5; its `feat:` PR) changes
these members; the records above and their deltas stand as first written, and where they say
otherwise this delta replaces them. Counts are of the 5 appliance families. P2: 1 holds a BGP
password on the neighbour and on a group, only from a later release, and 4 on the neighbour only; 2
can hold one switched off, over which the read raises; 3 hold a description. P4: 4 hold a source on
the syslog destination (1 as an address, 3 as an interface), and 1 a facility; the others read
`None` and refuse a value. P5: none holds a hub's tunnel address on the hub's entry, so
`VpnHub.tunnel_address` reads `None` and *name* is as before; `VpnPeerStatus.tunnel_address` is part
of the session's key. The reasons are in `bgp-protocol-design.md` and
`site-to-site-vpn-protocol-design.md`, the deltas of this date.
