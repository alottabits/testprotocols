# Design: vendor-neutral **L3Switch** (managed distribution switch) protocol shape

| Field    | Value                                                                                                                                                                                                                                                                                                                       |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Status   | Implemented; verified 2026-10-29 against the reference corpus                                                                                                                                                                                                                                                               |
| Author   | rjvisser                                                                                                                                                                                                                                                                                                                    |
| Date     | 2026-06-14 (updated 2026-06-14: Arista EOS verification — CCS-720XP Series added as a cross-vendor verification column; see *Cross-vendor neutrality v2*; default-VRF scope made explicit + VRF deferral; composed L2 layer gains AAA/RADIUS + FirstHopSecurity + NtpConfig)                                                                                                                                                                       |
| Related  | `docs/architecture/l2-switch-protocol-design.md` (the composed L2 capability layer — read it first), `docs/architecture/sdwan-appliance-protocol-design.md` (the API-managed-device exclusion precedent), `packages/testprotocols/GAPS.md` (L2Bridge HIGH entry; IgmpSnooping / PortMirror / MulticastRouting deferrals), `packages/testprotocols/SPLITS.md` (Router RIB carve-out; ApplianceVlans SVI/DHCP reuse; unified SwitchAcl), `packages/testprotocols/LEVELS.md` (`MacTableWhiteBox`), `devices/switch.py` and `models/switch.py` (authored in the L2Switch doc; this doc adds to / composes them), `models/switch_routing.py` (proposed/new — authored by this doc), `radius_client.py` (composed L2-layer AAA reuse), `ntp_config.py` (composed L2-layer NTP, new) |

This document explains why `testprotocols` carries a dedicated **managed
distribution switch** archetype, `L3Switch`, modelled as a **strict superset**
of the `L2Switch` access-switch archetype, and records the shape proposed for it.
It is a proposal; the L2 capability layer it composes is derived in full in the
sibling document `docs/architecture/l2-switch-protocol-design.md` and is **not** re-derived
here. This document focuses on the **L3-only additions** that `L3Switch` layers
on top of the complete L2 baseline.

## Context and problem statement

`testprotocols` already models WAN-edge devices (`SdwanRouterDevice`,
`SdwanApplianceDevice`) and a managed access switch (`L2Switch`, see the sibling
doc). A **managed distribution switch** is a distinct device class: it does
everything an access switch does — ports, VLANs, spanning tree, link
aggregation, PoE, port security, storm control, ACLs, discovery, FDB/port reads,
QoS, syslog — **and** it routes between those VLANs. It owns routed interfaces
(SVIs and routed ports), reads its RIB, serves or relays DHCP per SVI, runs a
dynamic IGP, provides first-hop gateway redundancy, and enforces L3/L4 ACLs.

Modelling such a switch against any existing archetype is **both over- and
under-specified**:

**Over-specified — the WAN-edge `Router` and host levers carry the wrong shape.**

- The `Router` protocol (and the WAN-edge archetypes that compose it) is built
  around WAN uplinks, default-gateway / ping behaviour, and overlay steering.
  A distribution switch routes **east-west between local SVIs**; its routing
  surface is a RIB read plus IGP and static config, not a WAN-uplink admin
  surface. Forcing the full `Router` shape onto a switch over-specifies it with
  uplink methods it does not have.
- The host-substrate levers an L2-only Linux twin might carry
  (`ip_interface`, `ip_routing`, `packet_filter`, `nat`, `conntrack`,
  `firewall_zones`, `pcap`) are all wrong-shape for an API/controller-managed
  switch — the same boundary the SD-WAN appliance archetype drew when it
  excluded the four host levers. A distribution switch is a closed product
  driven through a management plane (cloud controller, on-box REST/NETCONF, or
  controller UI), not a Linux host you shell into.

**Under-specified — no archetype models routed-switch surfaces.**
SVIs and routed ports, a RIB read carved free of WAN methods, per-SVI DHCP
server/relay, OSPF, an L2+L3 unified port/VLAN-bound ACL, and a normalized
gateway-redundancy concept all sit on every reviewed distribution switch and
have no home in the contract. `ApplianceVlans` is close to the SVI+DHCP shape
but is named and scoped for the WAN edge; `static_routes.py` and `bgp.py` are
reusable as-is but were authored for the WAN edge; the RIB read is buried inside
the WAN-edge `Router`.

The clean answer is a **strict-superset archetype**: `L3Switch` composes the
entire shared L2 capability layer (cross-referenced, not re-derived) **plus** an
L3 layer, and is declared `L3Switch(L2Switch, Protocol)` so the superset
relationship is `runtime_checkable`-verifiable.

## Decision

Add a vendor-neutral **`L3Switch`** archetype that **composes every capability
of `L2Switch`** (see `docs/architecture/l2-switch-protocol-design.md` for the full derivation
of the L2 layer) and **adds the L3 layer**:

```
L3Switch ⊇ L2Switch
         + { RoutedInterfaces, StaticRoutes, RoutingRead, Ospf,
             InterfaceDhcp, SwitchAcl(L3 fields), GatewayRedundancy }
```

`L3Switch` excludes the same host-substrate levers `L2Switch` excludes (a
distribution switch is no more a Linux host than an access switch is), and
excludes the WAN-edge `Router`'s uplink surface, carving the RIB-read kernel out
into a switch-scoped `RoutingRead`.

The concrete peer/driver target is a cloud-managed distribution switch
(Meraki MS355 in the cross-vendor matrix, named there **only** as the concept
check). The Protocol itself is intent-level and vendor-neutral; the design-target
shortfalls (no BGP, no RIB read, warm-spare instead of per-VIP VRRP, RSTP-only,
implicit VLANs) are surfaced as per-method **unsupported-capability** exceptions
in the driver — never as contract leaks.

This mirrors the SD-WAN appliance precedent (`docs/architecture/sdwan-appliance-protocol-design.md`):
an API-managed device gets an archetype that reflects what its management plane
genuinely exposes, excludes host-substrate levers, and adds the missing
capabilities — guarded by a cross-vendor concept check.

### Evidence convention — why these capabilities are built now

`GAPS.md` is firm that net-new protocols land on **tracked evidence — a test
that needs it and a cross-vendor concept check** (a concept a strong majority of
reviewed families expose through their management plane, not a one-vendor quirk).
Two framings apply, and both point the same way:

- **Foundation baseline.** `testprotocols` is pre-1.0 and deliberately
  establishing a *sound, complete baseline* for the switch archetypes — the same
  way the Wi-Fi capability family was built out ahead of any single consumer.
  A capability a strong majority of reviewed distribution switches expose belongs
  in that baseline.
- **Per-capability evidence.** Each L3 capability maps to a concrete
  switch-test concern — inter-VLAN reachability, RIB correctness, per-SVI DHCP
  hand-out, dynamic-route convergence, L3 ACL enforcement, first-hop failover.

Every L3 capability below carries a `K/6` cross-vendor check against the
distribution review set (Meraki MS355, Aruba CX 6300, Juniper EX4400,
Catalyst 9300, UniFi Pro Max, FortiSwitch 400). The bar is the same the L2
sibling sets — a concept a **strong majority (≥ 5/6)** of reviewed families
expose — and the `K/6` count uses **one convention throughout this doc: `◐`
(partial/divergent, maps in via driver translation) counts as present**; only
`✗` (absent) does not. Capabilities that clear the ≥ 5/6 bar **and** carry a
driving switch concern are in the mandatory `L3Switch` baseline. Two capabilities
sit below or beside the bar and are handled like the appliance precedent rather
than forced into the baseline: `Bgp` (4/6 under the ◐-counts-as-present
convention — full on Aruba CX / Juniper / Catalyst, ◐ standalone-only on
FortiSwitch, absent on the design-target MS355 and UniFi — still short of the
≥ 5/6 bar) is composed only on an optional routed variant; `MulticastRouting`
reaches 5/6
present but is deferred to `GAPS.md` on the **driving-test discriminator** — high
surface area and no switch test drives it — not on the headcount. `RoutingRead`'s
dynamic-RIB read is the one mandatory surface that does **not** clear the bar
(3/6); it is admitted as a per-method best-effort read on an otherwise-6/6
capability, with the split stated explicitly below.

## The archetype

`L3Switch` is declared as a subtype of `L2Switch` so the strict-superset
relationship is explicit and `runtime_checkable`-verifiable. The block lists the
**complete** attribute set (the composed L2 layer plus the L3 layer) so the
Protocol is self-contained; the L2 attributes are derived in
`docs/architecture/l2-switch-protocol-design.md` and only summarised here.

```python
@runtime_checkable
class L3Switch(L2Switch, Protocol):
    # ── composed L2 capability layer (full derivation in the L2Switch doc) ──
    switch_ports: SwitchPorts             # per-port mode/PVID/allowed-VLANs/voice/isolation
    switch_vlans: SwitchVlans             # per-VLAN id/name registry (membership target)
    spanning_tree: SpanningTree           # global mode + bridge priority; per-port guard/edge/cost
    link_aggregation: LinkAggregation     # LAG group CRUD by member ports + mode
    port_poe: PortPoe                     # per-port PoE enable + draw/status read
    port_security: PortSecurity           # per-port access policy + MAC allow/sticky limits
    radius: RadiusClient                  # reuse-as-is — RADIUS server registry (802.1X/MAB backend)
    first_hop_security: FirstHopSecurity  # DHCP snooping + Dynamic ARP Inspection
    storm_control: StormControl           # per-port broadcast/multicast/unknown-unicast thresholds
    switch_acl: SwitchAcl                 # unified L2+L3 port/VLAN-bound ACL (see L3 note below)
    discovery: Discovery                  # read — LLDP/CDP neighbour view per port
    mac_table: MacTable                   # read — FDB (MAC/port/VLAN)
    port_status: PortStatus               # read — link state, speed/duplex, counters per port
    switch_qos: SwitchQos                 # QoS rule list + DSCP→CoS map + trust mode
    syslog: SyslogConfig                  # reuse-as-is — remote-logging destinations
    ntp: NtpConfig                        # new — NTP server config (small/generic, the time-sync sibling of syslog)
    placement: PlacementPorts             # composed after this review — the ports a testbed may re-VLAN to place a client
    info: DeviceInfo                      # composed after this review — inventory identity (hardware model)

    # ── L3 capability layer (this document) ──
    routed_interfaces: RoutedInterfaces   # new (reshape of ApplianceVlans) — SVI + routed port
    static_routes: StaticRoutes           # reuse-as-is — per-entry static-route CRUD
    routing_read: RoutingRead             # new (RIB kernel carved out of Router)
    ospf: Ospf                            # new — dynamic IGP (OSPFv2/v3)
    interface_dhcp: InterfaceDhcp         # reuse VlanConfig DHCP fields — per-SVI server/relay
    gateway_redundancy: GatewayRedundancy # new — first-hop redundancy (virtual IP + role)

register_device_type("managed_switch_l3", L3Switch)
```

> Note: the unified `switch_acl: SwitchAcl` attribute is composed once. The L2
> match fields are derived in the L2Switch doc; this document adds the L3/L4
> match fields to the **same** capability — the reviewed switches use one ACL
> engine, so there is one ACL protocol, not two (see *New capabilities →
> `SwitchAcl` (L3 fields)*).

**Optional routed variant.** `Bgp` does **not** clear the L3-switch majority bar
(4/6 under the ◐-counts-as-present convention — full on three families, ◐ on
FortiSwitch, absent on the design-target) and is absent on the design-target. It
is composed only on an optional routed-distribution variant, not on the mandatory
`L3Switch`:

```python
@runtime_checkable
class L3SwitchRouted(L3Switch, Protocol):
    bgp: Bgp                              # reuse-as-is (bgp.py) — composed only here

register_device_type("managed_switch_l3_routed", L3SwitchRouted)
```

Excluded host-substrate levers (same as `L2Switch`): `conntrack`, `pcap`
(`PcapCapture`), `ip_interface`, `nat`, `packet_filter` /
`PacketFilterWhiteBox`, `firewall_zones`, `wan_link_admin`. Also excluded: the
WAN-uplink methods of `Router`, `l3_firewall` (LAN/WAN/VPN triad),
`dhcp_server` (CPE-provisioning), and `ip_routing` (host ping / default-gw) —
superseded by `RoutingRead`, `SwitchAcl`, and `InterfaceDhcp`. See *Excluded
host-substrate levers*.

## Reuse notes — capabilities taken from existing protocols

The full L2-layer reuse map (which L2 capabilities are NEW, REUSE, or RESHAPE) is
in `docs/architecture/l2-switch-protocol-design.md`. For the L3 layer the reuse decisions are:

| L3 capability                | Existing protocol / model                                   | Action                                            |
| ---------------------------- | ----------------------------------------------------------- | ------------------------------------------------- |
| `RoutedInterfaces` (SVI)     | `appliance_vlans.py` `VlanConfig` (SVI IP, DHCP fields)     | **RESHAPE** — rename `appliance_ip → svi_ip`, add routed-port mode |
| `StaticRoutes`               | `static_routes.py` (`StaticRoute`)                          | **REUSE-AS-IS** — vendor-neutral, no WAN coupling |
| `RoutingRead` (RIB)          | `router.py` `get_routing_table()` + `models/wan_edge.py` `RouteEntry` | **RESHAPE** — carve the RIB kernel, drop WAN methods; `RouteEntry` gains an `origin` field (back-compat default — see note) |
| `Ospf`                       | —                                                           | **NEW** (`models/switch_routing.py`)              |
| `Bgp` (optional variant)     | protocol `Bgp` in `bgp.py`; `BgpConfig` / `BgpPeerStatus` / `BgpNeighbor` / `BgpSessionState` in `models/sdwan_appliance.py` (`bgp.py` imports them) | **REUSE-AS-IS** — composed only on the routed variant |
| `InterfaceDhcp`              | `VlanConfig` DHCP fields + `DhcpMode` StrEnum               | **REUSE** fields, new per-SVI accessor surface    |
| `SwitchAcl` (L3 fields)      | `L3Rule` / `FirewallRule` record + `RuleAction` / `RuleProtocol` | **RESHAPE/MERGE** — one engine, add L3/L4 fields to the unified `SwitchAcl` |
| `GatewayRedundancy`          | —                                                           | **NEW** (`models/switch_routing.py`)              |

The strongest reuse is `RoutedInterfaces`: `VlanConfig` already carries an SVI
IP and the `DhcpMode{SERVER,RELAY,DISABLED}` field, so `RoutedInterfaces` and
`InterfaceDhcp` are reshapes of one existing model rather than greenfield. The
RIB carve-out keeps the `RouteEntry` *model* (`models/wan_edge.py`) shared
between the WAN-edge `Router` and the switch's `RoutingRead`; the WAN-uplink
methods stay on the WAN-edge `Router`. Note this is a **reshape, not pure
reuse-as-is** of `RouteEntry`: today it is
`RouteEntry(destination, gateway, interface, metric)` with **no origin field**,
and the switch read wants the route source. Adding `origin: RouteOrigin` is
back-compatible **only because the new field carries a default**
(`RouteOrigin.STATIC` / unknown), so existing consumers —
`Router.get_routing_table()` on the WAN edge and `Bgp.get_learned_routes()` —
keep constructing `RouteEntry` unchanged. That cross-consumer impact is recorded
explicitly in `SPLITS.md` (below) rather than described as a no-op.

## New capabilities

Each capability below is intent-level: it describes *what a distribution switch
can be asked to do*, not how any product's API spells it. New models live in
`models/switch_routing.py` (new); reshaped models reuse `models/switch.py` (the
L2 module) and the existing WAN-edge / appliance models. Each carries its
cross-vendor `K/6` concept check.

**Scope — default VRF only.** `RoutedInterfaces`, `StaticRoutes`, `RoutingRead`,
and `Ospf` operate in the device's **global / default routing table**. Multi-VRF
segmentation is deliberately out of scope here, and the assumption is stated
rather than left implicit: the design-target (Meraki MS225 / MS355) does **not**
support VRF at all — on Meraki it is an IOS-XE-only feature limited to MS390 /
Cloud-Managed Catalyst (IOS-XE 17.18+), so the native MS line has a single global
table — and VRF patterns exactly like `Bgp` (present on the enterprise on-box
families Catalyst / Aruba CX / Juniper / Arista, absent on the cloud target).
Rather than bake a global-table assumption in silently or add speculative fields,
VRF-awareness is recorded as a `GAPS.md` deferral with a precise design note (an
optional `vrf: str | None` field on these four models + a `vrf` selector on the
reads), to be added when a VRF-capable driver and a driving test arrive. See
§"Tracking-file entries".

*Replaced for `Ospf` on 2026-12-26: its members select a process by routing instance and
version; the delta of that date at the end. `StaticRoutes` and `RoutingRead` had
left it before: `StaticRoute.vrf` and `RouteEntry.vrf` name the instance, and
`StaticRoutes.list_vrfs` lists them. For `RoutedInterfaces` on 2027-01-02: `RoutedInterface.vrf`
names the instance, the last delta.*

### `routed_interfaces: RoutedInterfaces` — **6/6**
SVIs (one L3 interface per VLAN) and routed ports, reshaped from the appliance's
`VlanConfig`. `RoutedInterfaces` lists/gets/sets routed interfaces; each carries
an `InterfaceMode{SVI,ROUTED,LOOPBACK}`, the renamed `svi_ip` (was
`appliance_ip`), subnet, VLAN binding (for SVIs), and the DHCP fields reused by
`InterfaceDhcp`. **Cross-vendor:** every reviewed family exposes SVI-style L3
interfaces (Meraki `RoutingInterface`, Aruba CX `interface vlan`, Juniper IRB,
Catalyst `interface Vlan`); UniFi anchors them to the gateway (◐) and
FortiSwitch exposes them standalone-only (◐) — both raise unsupported-capability
on the unsupported facets, not a contract leak.

### `static_routes: StaticRoutes` — **6/6** (reuse-as-is)
The existing `StaticRoute(name, destination_cidr, next_hop)` per-entry CRUD
surface (from 0.14.0 one record per next hop, keyed by `(vrf, destination_cidr,
gateway, interface)`: the 2026-12-13 delta) is vendor-neutral with no WAN coupling and directly satisfies the switch
role. **Cross-vendor:** all six store static routes as individual objects;
UniFi caps the GUI route count (◐) and FortiSwitch is standalone-only (◐).

**2026-12-04 — the route name.** `StaticRoute.name` has a stated meaning (the harmonisation
proposal's Design delta (2026-12-04) (f), the maintainer's decision;
`docs/architecture/static-routes-protocol-design.md`, 2026-12-04): a free name where the
family holds one (a name, description or comment field); a family with no such field accepts
only the destination prefix as the name and refuses another name per value. The rule holds
for every archetype that composes `StaticRoutes`; on this tier it concerns one family. The
record above stands as written.

### `routing_read: RoutingRead` — **6/6 capability (dynamic-RIB facet 3/6)**
*Later evidence:* "Verification record (2026-10-29)" below and the `RoutingRead` docstring
supersede the counts in this section (kept as history).

A read-only routing-table surface — `get_routing_table() -> list[RouteEntry]` —
carved out of the WAN-edge `Router`. `RouteEntry` is shared; the WAN-uplink
methods stay on `Router`. The capability splits per-method, and the split is what
clears it for the mandatory baseline:

- **Config-view read — 6/6.** *Every* reviewed family can return the routes it is
  configured to carry: connected/SVI routes, static routes, and (where present)
  the OSPF config. All six expose this view, so the `RoutingRead` *capability*
  itself is 6/6 — every mandatory-archetype driver satisfies the route-read
  surface for the configured/connected/static `RouteEntry` set.
- **Dynamic-learned facet — 3/6.** Only Aruba CX, Juniper, and Catalyst expose a
  clean *learned*-RIB endpoint (routes learned via the IGP). Meraki MS355, UniFi,
  and FortiSwitch-via-controller are config-only on routing state and raise
  **per-method unsupported-capability** on the dynamic/learned facet only — a
  best-effort read, the same per-method discipline `bgp.py` uses for its
  operational reads.

So the carve-out is mandatory on the strength of the 6/6 config-view read; only
the 3/6 dynamic-learned facet is best-effort, and that is stated as a per-method
caveat rather than a sub-bar capability. (This is the inverse of `Bgp`, where the
*whole* capability — config and reads alike — is sub-bar at 4/6 and therefore
moves to the optional variant.) **Cross-vendor:** config-view read 6/6;
learned-RIB facet 3/6 full, 3/6 config-only (per-method unsupported-capability).

### `ospf: Ospf` — **5/6 ✓**
Dynamic IGP that clears the bar: whole-config-replace plus per-interface settings,
with RFC-standard vocabulary seeded in full (`OspfVersion{V2,V3}`). Model shape,
consistent with how the other new L3 capabilities name their record fields:

- `OspfConfig(enabled, version: OspfVersion, router_id, areas, interfaces)` —
  whole-config replace (`set_ospf_config` / `get_ospf_config`), where `areas` is
  the configured area list and `interfaces` the per-interface settings below.
- `OspfInterfaceSettings(interface, area, cost, passive)` — per-routed-interface
  participation: area binding, metric `cost`, and a `passive` toggle.

`OspfNetworkType` / `OspfAreaType` are **not** seeded now — they grow on
evidence (the open-taxonomy rule), unlike `OspfVersion` which is the standardized
v2/v3 set. **Cross-vendor:** Meraki, Aruba CX, Juniper, Catalyst, and
FortiSwitch (standalone) all run OSPF; UniFi runs OSPF only on its gateways,
never on the L3 switch (✗) and raises unsupported-capability. OSPF is the
dynamic-routing capability in the mandatory `L3Switch` baseline.

### `interface_dhcp: InterfaceDhcp` — **6/6**
Per-SVI DHCP server **and** relay, reusing the `DhcpMode{SERVER,RELAY,DISABLED}`
StrEnum and the DHCP fields already on `VlanConfig`. Each SVI carries a
`dhcp_mode`, relay target IPs, and (for server mode) pools / options /
reservations. Deliberately **not** the host-shaped `dhcp_server` (which is
CPE-provisioning). **Cross-vendor:** per-SVI server+relay is universal; only
FortiSwitch is standalone-only (◐).

### `switch_acl: SwitchAcl` (L3 fields) — **6/6**
The reviewed switches enforce L2 and L3/L4 ACLs through **one engine** (on Meraki
literally the same endpoint), so there is **one** `SwitchAcl` capability carrying
both L2 (MAC) and L3 (5-tuple) match fields — not two protocols. The capability
is composed once (the attribute is shared with the L2 layer); this document adds
the L3/L4 match fields. Bindings are by port/VLAN and `AclDirection{INGRESS,
EGRESS}`; the rule record reuses `L3Rule` / `FirewallRule` with `RuleAction` and
`RuleProtocol`. It deliberately does **not** compose `l3_firewall` (the
appliance LAN/WAN/VPN triad) or `packet_filter` (host chains). **Cross-vendor:**
all six match L3/L4; Meraki exposes a single network-wide ordered list (◐) and
UniFi expresses ACLs as controller isolation/policy constructs (◐) — ordering and
named-ACL divergence is handled in driver translation.

### `gateway_redundancy: GatewayRedundancy` — **5/6 ✓**
First-hop redundancy normalized to a **redundancy-group** concept — a virtual IP
plus a `RedundancyRole{PRIMARY,SPARE}` — **not** raw VRRP/HSRP group internals.
This lets Meraki's whole-switch warm-spare map into the same concept as Aruba CX
/ Juniper / Catalyst VRRP. Behaviour is asserted via virtual-IP + role (the
IPS-signature precedent: assert behaviour, not vendor protocol internals). The
record is whole-config-replace per redundancy group:
`RedundancyGroup(group_id, virtual_ip, role: RedundancyRole, interface)`, listed
/ get / set on the bound routed interface (from 0.14.0 the record also holds
`secondary_virtual_ips`, `priority` and `preempt`, required keyword-only, and
`remove_group` removes a group: the 2026-12-13 delta). **Cross-vendor (5/6, counting ◐ as
present, the same convention used for `RoutedInterfaces` / `StaticRoutes` /
`InterfaceDhcp`):** Aruba CX / Juniper VRRP and Catalyst HSRP/VRRP/GLBP are full
(3 ✓); Meraki warm-spare (◐) and FortiSwitch standalone-only (◐) map in (2 ◐);
UniFi has no switch-side FHR (✗). The absent families raise
unsupported-capability. It clears the strong-majority bar **and** carries a
driving test (first-hop failover), so it is in the mandatory baseline —
distinguishing it from `MulticastRouting`, which reaches the same 5/6 present but
is deferred precisely because it carries **high surface area and no driving
switch test** (the deferral discriminator, not the headcount).

### `bgp: Bgp` (optional routed variant only) — **4/6 ✗**
The existing `Bgp` protocol (`bgp.py`) and its models (`BgpConfig` /
`BgpPeerStatus` / `BgpNeighbor` and the RFC-4271 `BgpSessionState` FSM, all in
`models/sdwan_appliance.py`) are reusable as-is, but BGP **fails the L3-switch
majority bar** — under the ◐-counts-as-present convention it is 4/6 (full on
Aruba CX, Juniper, and Catalyst; ◐ standalone-only on FortiSwitch; absent on the
design-target MS355 and on UniFi), still short of the ≥ 5/6 bar. **Decision:**
`Bgp` is an
**optional/conditional** capability composed only on `L3SwitchRouted`, never on
the mandatory `L3Switch`. Products without BGP raise unsupported-capability per
the documented convention. This mirrors the appliance's per-method discipline
rather than forcing a one-segment-of-the-market shape onto every L3 switch.

## Normalized vocabulary (commons-owned `StrEnum`; mappings in the plugin)

The L2 vocabularies (`PortMode`, `PortAdminState`, `LinkState`, `Duplex`,
`StpMode`, `StpGuard`, `StpPortState`, `AggregationMode`, `PoeStatus`,
`PoePriority`, `AccessPolicyType`, `AclDirection` (the ACL action reuses
`RuleAction`, not a new `AclAction`), `DiscoveryProtocol`, `StormControlType`,
`QosTrustMode`, and the `LinkSpeed`
int-Mbps-field decision) are authored in `models/switch.py` and derived in
`docs/architecture/l2-switch-protocol-design.md`. They are **not** repeated here.

The L3 layer adds these `StrEnum`s in `models/switch_routing.py`, authored as
`StrEnum` from day one per the legacy-`str`→`StrEnum` GAPS rule. The plugin holds
the vendor⇄normalized mapping table; `testprotocols` never imports it. Records are
plain `@dataclass`es composing these enums.

- `InterfaceMode(StrEnum)`: `SVI`, `ROUTED`, `LOOPBACK`.
- `DhcpMode(StrEnum)`: **REUSE existing** `SERVER` / `RELAY` / `DISABLED` from
  `models/sdwan_appliance.py` — not re-declared.
- `OspfVersion(StrEnum)`: `V2`, `V3`. `OspfNetworkType` / `OspfAreaType` grow on
  evidence.
- `BgpSessionState`: **REUSE existing** full RFC-4271 FSM enum from
  `models/sdwan_appliance.py` (where `BgpConfig` / `BgpPeerStatus` / `BgpNeighbor`
  also live; the `Bgp` protocol in `bgp.py` imports them). Seeded in full because
  it is protocol-standard, not a vendor taxonomy.
- `RedundancyRole(StrEnum)`: `PRIMARY`, `SPARE` — normalizes warm-spare and
  VRRP master/backup. Raw VRRP/HSRP group internals are **not** modelled;
  behaviour is asserted via virtual-IP + role. **Candidate `ACTIVE_ACTIVE`**
  (shared/anycast-gateway) recorded on the 2026-06-14 Arista review (symmetric
  active/active VARP, which has no "spare"); not seeded now — a driver maps both
  VARP nodes to `PRIMARY` today, and the member lands only on a test asserting
  active/active explicitly (open-taxonomy rule). See the v2 subsection.
- `RouteOrigin(StrEnum)` (new `origin` field on `RouteEntry`): `STATIC`,
  `CONNECTED`, `OSPF`, `BGP`, `LOCAL` — standardized, full seed. Adding it
  **reshapes** the shared `RouteEntry` (`models/wan_edge.py`); the field carries a
  default so the WAN-edge `Router.get_routing_table()` and
  `Bgp.get_learned_routes()` consumers stay source-compatible. Tracked in
  `SPLITS.md`, not treated as pure reuse. **Candidate `ISIS` / `RIP`** recorded on
  the 2026-06-14 Arista review (its RIB exposes those origins); not seeded now —
  added on a driving test per the open-taxonomy rule. See the v2 subsection.

**Commons owns the vocabulary; the plugin owns the mappings.** Every value
vocabulary is a normalized `StrEnum` in `testprotocols`; the testbed plugin ships
the `{normalized → vendor-id}` translation table and the driver maps on the way
in/out of its API. A vendor lacking a mapped entry surfaces as a clear
**unsupported-capability** error — a coverage gap, not a contract leak. Read
models carry only normalized fields (no `native` bucket); a vendor-only datum
with no normalized field is the signal to add a normalized field on evidence.

**Per-method unsupported-capability exceptions surfaced by the cross-vendor data
(driver-side, not contract leaks):**

- Meraki MS355: **no BGP**, no RIB read (config-only routing state), warm-spare
  instead of per-VIP VRRP, RSTP-only (no MSTP), VLANs implicit, single
  network-wide ordered ACL.
- UniFi Pro Max: no OSPF/BGP, no switch-side `GatewayRedundancy`, no
  `MulticastRouting`, RIB read CLI-only, static-route count capped, SVIs
  gateway-anchored / IPv6-less.
- FortiSwitch 400 (FortiLink mode): the **entire L3 layer** is unsupported via
  the controller (standalone-only, advanced-features-licensed); a FortiLink
  deployment raises unsupported-capability across the L3 layer.
- LLDP-only families (Aruba CX / Juniper / UniFi / FortiSwitch): `CDP` field
  unsupported (an L2-layer exception, noted in the L2 doc).

## Cross-vendor neutrality

Every L3 capability is a concept the reviewed **distribution-switch families —
Cisco Meraki MS355, Aruba CX 6300, Juniper EX4400, Catalyst 9300, UniFi Pro Max,
FortiSwitch 400, and (since the v2 review below) the Arista CCS-720XP Series² —
expose through their management plane** (subject to the per-method exceptions
above). Vendor names appear **only** here, as the concept check; they never
enter the package source. Endpoint and feature names differ
across products; the Protocol is intent-level, so the differences live entirely
in driver translation. `✓` full · `◐` partial/divergent · `✗` absent.

| Capability                       | Meraki MS355      | Aruba CX 6300       | Juniper EX4400        | Catalyst 9300       | UniFi Pro Max      | FortiSwitch 400      | Arista CCS-720XP² (verification) |
| -------------------------------- | :---------------: | :-----------------: | :-------------------: | :-----------------: | :----------------: | :------------------: | :------------------------------: |
| RoutedInterfaces (SVI)           | ✓ (RoutingInterface) | ✓ (interface vlan) | ✓ (IRB)               | ✓ (interface Vlan)  | ◐ (gateway-anchored) | ◐ (standalone only)  | ✓ (interface Vlan / no switchport) |
| StaticRoutes                     | ✓ (RoutingStaticRoute) | ✓ (ip route)    | ✓ (routing-options)   | ✓ (ip route)        | ◐ (GUI-capped)     | ◐ (standalone only)  | ✓ (ip route, VRF-aware) |
| RoutingRead (config-view 6/6; learned-RIB facet) | ◐ (config-view; no learned RIB) | ✓ (show ip route) | ✓ (show route RPC) | ✓ (show ip route)   | ◐ (CLI-only learned) | ◐ (standalone only)  | ✓ (show ip route eAPI JSON; full learned RIB) |
| Ospf                             | ✓ (RoutingOspf)   | ✓ (ospf_router)     | ✓ ([protocols ospf])  | ✓ (router ospf)     | ✗ (gateway-only)   | ◐ (standalone only)  | ✓ (router ospf, OSPFv2/v3) |
| Bgp (optional variant)           | ✗ (MS355 none)    | ✓ (bgp_router)      | ✓ ([protocols bgp])   | ✓ (router bgp)      | ✗ (gateway-only)   | ◐ (standalone only)  | ✓ (router bgp, MP-BGP) |
| InterfaceDhcp                    | ✓ (Interface DHCP) | ✓ (relay+server)   | ✓ (dhcp-relay/server) | ✓ (ip dhcp/helper)  | ◐ (Local Networks) | ◐ (standalone only)  | ✓ (ip helper-address / DHCP server) |
| SwitchAcl (L3 fields)            | ◐ (single ordered list) | ✓ (acl ip)     | ✓ (firewall filter inet) | ✓ (ip access-list) | ◐ (policy constructs) | ✓ (acl ingress)   | ✓ (ip access-list, one unified engine) |
| GatewayRedundancy                | ◐ (warm spare/VRRP) | ✓ (VRRP)          | ✓ (VRRP)              | ✓ (HSRP/VRRP/GLBP)  | ✗ (gateway-only)   | ◐ (VRRP standalone)  | ✓ (VRRP + Virtual-ARP/VARP) |
| *MulticastRouting (deferred)*    | ✓ (PIM-SM + RP)   | ✓ (PIM)             | ✓ (PIM)               | ✓ (PIM)             | ✗                  | ◐ (standalone only)  | ✓ (PIM-SM/SSM/BiDiR) |

The full L2-layer matrix (the access-switch capabilities `L3Switch` inherits) is
in `docs/architecture/l2-switch-protocol-design.md` and is not repeated here. The endpoint and
feature names in parentheses are each vendor's term for the same intent — they
live only in the per-driver mapping, never in `testprotocols`. A capability that
did not clear the ≥ 5/6 strong-majority bar (counting ◐ as present) did not enter
the mandatory baseline — `Bgp` (4/6) → optional variant; `MulticastRouting`
(5/6 present, but high surface area and no driving test) → deferred on the
driving-test discriminator.

² Seventh column added by the v2 review below as an additional cross-vendor
verification point. The original six-family review set and its `K/6` counts
remain the primary bar; Arista is presented as a verification column (the same
way the SD-WAN appliance doc kept its original counts and footnoted its fifth
family). `✓` / `◐` / `✗` carry the same meaning as the primary columns.

### Cross-vendor neutrality v2 (2026-06-14 — Arista EOS verification)

A seventh distribution-switch family — the **Arista CCS-720XP Series** (campus
PoE switch running the full **Arista EOS** image, managed interchangeably
through **CloudVision** state-streaming, **eAPI** JSON-RPC, **NETCONF/OpenConfig**,
and the EOS CLI) — was reviewed against the proposed L3 protocol set as an
additional cross-vendor verification point. All CCS-720XP variants run the same
full EOS feature set, so the surface reviewed is EOS itself, not a stripped
campus subset. No protocol, model, or enum was invalidated; the proposed shape
**held in full**, and on several axes Arista is a stronger confirmation than the
design-target.

**What held.** Every mandatory L3 capability is present and first-class on EOS
across all four management planes: `RoutedInterfaces` (SVIs via `interface Vlan`,
routed ports via `no switchport`, loopbacks, VRF-aware), `StaticRoutes`
(per-entry `ip route`, VRF-aware), `Ospf` (OSPFv2 **and** OSPFv3),
`InterfaceDhcp` (relay incl. Smart Relay **and** server mode per L3 interface),
`SwitchAcl`, and `GatewayRedundancy`. Two design decisions are confirmed
especially cleanly:

- **The unified-ACL decision is confirmed exactly.** EOS exposes a *single*
  ACL engine (ingress/egress, L2/L3/L4 fields, MAC ACLs, IPv4/IPv6, with
  logging/counters and atomic hitless restart) rather than separate L2 and L3
  ACL surfaces — matching the proposed one-`SwitchAcl`-engine decision rather
  than two protocols.
- **The `RoutingRead` dynamic-learned facet is fully supported here.** EOS
  returns the learned RIB with route origin (connected/static/OSPF/BGP, and
  also IS-IS/RIP) via `show ip route` over eAPI JSON, NETCONF, and CloudVision.
  This does **not** change the primary `RoutingRead` count — the dynamic-learned
  facet stays **3/6** on the original review set and remains a per-method
  best-effort read on the families that lack it. Arista is simply a fourth
  family that *does* expose it; with Arista counted the facet would be 4/7, but
  the 3/6 best-effort framing is kept as the primary bar.
- **`Bgp` is fully supported here, but the optional-variant decision stands.**
  EOS runs BGP and MP-BGP (also IS-IS, RIPv2) — unlike the design-target MS355,
  which has none. This does **not** promote `Bgp` into the mandatory baseline:
  the primary count stays **4/6** under the ◐-counts-as-present convention (full
  on Aruba CX / Juniper / Catalyst, ◐ standalone-only on FortiSwitch, absent on
  MS355 and UniFi), and Arista becomes a fifth present BGP family (5/7) — still
  short of the ≥ 5/6 primary bar, so it reinforces the *optional* `L3SwitchRouted`
  placement rather than changing BGP's mandatory/optional status. No primary K/6
  count is revised by the Arista review.

**Arista-specific shapes, handled via driver translation / the
unsupported-capability convention** (named here and in the matrix only, never in
a proposed protocol/model/enum name):

- **Multi-chassis link aggregation (MLAG).** EOS offers MLAG (up to 128 ports)
  as its active/active distribution-uplink shape, but the datasheet states it
  *"Uses IEEE 802.3ad LACP."* MLAG therefore satisfies a LACP-LAG intent and
  normalizes onto the existing `AggregationMode.LACP` (an L2-layer vocabulary);
  the multi-chassis property is a **topology attribute**, not a distinct
  aggregation mode. A driver maps a LAG intent to either a single-chassis
  port-channel or an MLAG. **No new `AggregationMode` member is justified** by
  this evidence — confirmation, not a revision. (If a test ever needs to assert
  multi-chassis specifically, that is a separate boolean/attribute, not an
  `AggregationMode` member.)
- **Virtual-ARP (VARP) alongside VRRPv2/v3.** EOS offers both VRRP and VARP for
  first-hop redundancy, with VARP preferred under MLAG because it avoids
  peer-link traversal. Both map onto the normalized `GatewayRedundancy` concept
  (virtual IP + role): VRRP has explicit master/backup → `RedundancyRole`;
  VARP is **symmetric active/active** (both nodes share the virtual IP/MAC, with
  no "spare"). VARP is not cleanly captured by `RedundancyRole{PRIMARY,SPARE}`
  — see the vocabulary note below. A driver can normalize VARP to both nodes
  presenting `PRIMARY` rather than forcing a primary/spare split, so the
  capability still holds without a contract change.
- **sFlow / IPFIX traffic visibility.** EOS offers RFC 3176 sFlow and
  IPFIX/FlowTracker (statistical/flow export) in addition to SPAN/mirror
  sessions (16 configured, 4 active, with L2/3/4 filtering and Enhanced Remote
  mirroring). sFlow is a flow-sampling visibility intent distinct from a
  `PortMirror`/capture-session intent; both sit on the **deferred** `PortMirror`
  / multicast-adjacent surface area (the L2-layer `PortMirror` deferral), so no
  proposed protocol is affected — recorded here as the mechanism a driver would
  select between when that capability is seeded.
- **Whole-config / multi-plane management model.** eAPI and the CLI apply config
  as ordered EOS CLI commands (running-config replace/merge per command), while
  NETCONF/OpenConfig supports incremental `edit-config` with lock/candidate
  semantics, and CloudVision provides config plus state-streaming telemetry. A
  driver chooses incremental (NETCONF) vs command-list (eAPI) per operation;
  the intent-level protocols are agnostic to this, so the whole-config shape is
  absorbed entirely in driver translation.

**No capability's mandatory/optional/deferred status changed.** The Arista
evidence is uniformly confirming: it does not force any capability out of the
baseline, into the baseline, or out of deferral. It strengthens (does not
revise) the `RoutingRead` dynamic-learned facet and the `Bgp` optional-variant
placement. (Separately, this review pass corrected the `Bgp` primary count from a
mis-stated 3/6 to **4/6** so the ◐-counts-as-present convention is applied to BGP
the same way it is to OSPF and GatewayRedundancy — FortiSwitch's standalone-only
◐ counts as present throughout. The correction does not move BGP past the ≥ 5/6
bar, so its optional placement is unchanged.) The `RoutingRead` dynamic-learned
facet keeps its **3/6** primary count, which is genuinely sub-bar (Meraki, UniFi,
and FortiSwitch are config-only ◐ on the learned-RIB facet, so even counting ◐ as
present it does not reach 5/6).

- **VRF segmentation (deferred — outside the default-VRF scope).** Arista (like
  Catalyst / Aruba CX / Juniper) is **VRF-aware** — the matrix and "what held"
  notes mark `StaticRoutes` / `RoutedInterfaces` as VRF-capable. The proposed L3
  models are scoped to the **default VRF** (see §New capabilities → *Scope*),
  because the design-target Meraki MS line has no VRF at all. Multi-VRF is a
  `GAPS.md` deferral carrying an optional-`vrf`-field design note; Arista is one
  of the enterprise families that would exercise it once a test drives it. No
  contract change now.

**Vocabulary candidates recorded on this evidence** (candidates, not mandatory —
each grows on a driving test per the open-taxonomy rule):

- **`RedundancyRole` — candidate `ACTIVE_ACTIVE`.** VARP's symmetric
  active/active (both nodes share the virtual IP, neither is a "spare") is not
  cleanly captured by `RedundancyRole{PRIMARY,SPARE}`. An `ACTIVE_ACTIVE` (or
  shared/anycast-gateway) member would let a VARP/active-active gateway avoid a
  primary/spare framing it does not have. Marked a **candidate**: the driver can
  also map both VARP nodes to `PRIMARY`, so `GatewayRedundancy` holds today
  without it; the member lands only if a test needs to assert active/active
  explicitly. Reflected in the *Normalized vocabulary* section below.
- **`RouteOrigin` — candidate `ISIS`, `RIP`.** Arista's RIB exposes IS-IS and
  RIP origins in addition to the seeded `STATIC`/`CONNECTED`/`OSPF`/`BGP`/`LOCAL`
  set. If those route sources must be represented, `ISIS` and `RIP` members are
  justified (open taxonomy, add on a driving test). Reflected in the
  *Normalized vocabulary* section below.

## Excluded host-substrate levers (explicit)

Mirroring the SD-WAN appliance exclusion and the L2Switch exclusion: a managed
distribution switch is API/controller-managed, not a Linux host.

| Excluded lever                          | File                  | Why excluded                                                                                          |
| --------------------------------------- | --------------------- | ---------------------------------------------------------------------------------------------------- |
| `conntrack` (+ WhiteBox)                | `conntrack.py`        | Stateful-host/firewall concept; a switch is not a flow tracker.                                       |
| `pcap` (`PcapCapture`)                   | `pcap_capture.py`     | tcpdump/tshark on the box shell; packet capture is the `TrafficControllerDevice`'s job (SPLITS.md).   |
| `ip_interface` (`IpInterface`)           | `ip_interface.py`     | Host `ip addr/link/mtu/mac` per-NIC admin; replaced by `PortStatus` read + SVI config.               |
| `nat` (host iptables `Nat`)              | `nat.py`              | iptables SNAT/DNAT primitives; a switch is not a NAT box.                                             |
| `packet_filter` / `PacketFilterWhiteBox` | `packet_filter.py`   | Linux netfilter INPUT/OUTPUT/FORWARD chains + kernel dumps; switch ACLs are port/VLAN-bound.          |
| `firewall_zones`                         | `firewall_zones.py`   | OpenWrt/firewalld gateway zone+masquerade model; not a switch ACL surface.                            |
| `wan_link_admin`                         | (WAN twin)            | Forced link up/down is host-substrate-only; port enable/disable lives on `SwitchPorts.enabled`.      |
| `l3_firewall`, `dhcp_server`, `ip_routing`, WAN methods of `Router` | various | Wrong-shape per the inventory; superseded by `SwitchAcl`, `InterfaceDhcp`, `RoutingRead`. |

No `*WhiteBox` is added for the L3 capabilities yet — no L3-only deep-introspection
surface has been identified beyond the L2 `MacTableWhiteBox` candidate (recorded
in `LEVELS.md`); one would be added on signal.

## Tracking-file entries

### `GAPS.md`

- **`MulticastRouting` [MEDIUM]** — PIM-SM + RP reaches 5/6 present (4 ✓
  Meraki/Aruba/Juniper/Catalyst, 1 ◐ FortiSwitch, ✗ UniFi) — the same count as
  `GatewayRedundancy` — but is deferred on the **driving-test discriminator**: it
  has high surface area and no switch test drives it, whereas
  `GatewayRedundancy` carries a first-hop-failover test. Defer; reuse
  `RouteEntry` and the multicast vocab when seeded. Trigger: a switch scenario
  asserting routed multicast distribution.
- **`Bgp` on `L3Switch` [LOW/note]** — `bgp.py` is reused as-is, but BGP fails
  the L3-switch majority bar (4/6 under the ◐-counts-as-present convention —
  full on three families, ◐ standalone-only on FortiSwitch, absent on the
  design-target — short of the ≥ 5/6 bar). Recorded as composed only on the
  optional `L3SwitchRouted` variant; revisit if a switch test drives it into the
  mandatory baseline.
- **`SwitchStacks` / stack-scoped routing [LOW]** — physical stacking and
  stack-level L3 are exposed by Meraki/Aruba/UniFi/Catalyst; no current test.
  Defer.
- **`Vrf` / multi-VRF awareness [MEDIUM]** — VRF-based segmentation is present on
  the enterprise on-box families (Catalyst 9300, Aruba CX 6300, Juniper EX4400,
  Arista CCS-720XP — its matrix cells note "VRF-aware") but **absent on the
  design-target**: Meraki MS225/MS355 have a single global routing table — VRF on
  Meraki is IOS-XE-only (MS390 / Cloud-Managed Catalyst, 17.18+) — and absent on
  UniFi. That is ~4/6 (5/7 with Arista), patterning exactly like `Bgp`, so the L3
  models are scoped to the **default VRF** (stated in §New capabilities →
  *Scope*). *Trigger:* a VRF-capable driver **and** a test asserting per-VRF
  segmentation / overlapping addressing. *Design notes:* add an optional
  `vrf: str | None = None` field (default → global table, back-compatible) to
  `RoutedInterfaces` / `StaticRoutes` / `RoutingRead` / `Ospf` + a `vrf` selector
  on the reads; a driver without VRF ignores it or raises unsupported-capability
  for a non-default value. Do **not** add the field speculatively before the
  trigger. Cross-reference the Arista v2 "VRF-aware" note.
- **`Vxlan` / EVPN fabric [LOW–MEDIUM]** — VXLAN + EVPN campus fabric is a
  defining modern-distribution feature (Catalyst 9300, Aruba CX 6300, Arista
  720XP) but has **massive surface area** and no driving test — deferred
  alongside `MulticastRouting`. *Trigger:* a campus-fabric test scenario.
  *Design notes:* a dedicated capability (VNI↔VLAN mapping, VTEP, EVPN address
  family) seeded on real evidence — large enough to warrant its own design doc.
- **`RoutingPolicy` (route redistribution / route-maps / prefix-lists) [MEDIUM]**
  — L3 switches running OSPF/BGP commonly redistribute connected/static routes
  into the IGP via route-maps / prefix-lists. Present on the on-box families but
  **highly vendor-divergent in expression** (route-map grammar) and limited on
  the cloud target; no driving test. *Trigger:* a test asserting redistribution
  / route filtering. *Design notes:* either a `RoutingPolicy` capability
  (normalized match/set + redistribution rules) or bounded redistribution fields
  on `Ospf` / `Bgp`; the expression divergence is the hard part — seed
  intent-level on evidence.
- **`Bfd` (Bidirectional Forwarding Detection) [LOW]** — fast-convergence failure
  detection for OSPF/BGP uplinks; present on the on-box families, limited/absent
  on the cloud target; no driving test. *Trigger:* a convergence-time test.
  *Design notes:* model as an optional toggle (interval / multiplier) on
  `OspfInterfaceSettings` and `BgpNeighbor` when seeded, **not** a standalone
  capability.
- Inherited L2-layer deferrals (`IgmpSnooping` [HIGH], `PortMirror` [MEDIUM])
  are recorded in `docs/architecture/l2-switch-protocol-design.md` / its GAPS entries and
  cross-referenced here; `IgmpSnooping` cross-references `MulticastRouting` for
  shared multicast vocab.
- **L2Bridge HIGH entry [UPDATE] — owned by the L2 doc, cross-referenced here.**
  The deferred `L2Bridge` (2026-05-02, Linux-bridge-shaped: `brctl` / `ip link` /
  `nft table bridge` / `bridge fdb show`,
  `br-lan`-is-both-a-bridge-and-an-interface, CPE-triggered) is **NOT** realized
  by the switch archetypes — the realize-as-switch-native decision applies to the
  whole switch family (L2 + L3). To avoid the same mandatory edit being performed
  twice or not at all, the **single owner of the L2Bridge `[UPDATE]` is the L2
  doc** (`docs/architecture/l2-switch-protocol-design.md`, *Tracking-file entries → `GAPS.md`
  → `L2Bridge` HIGH entry*): the shared STP/FDB vocabulary the update points at
  (`StpMode`, `StpGuard`, `StpPortState`, `MacTableEntry`) is authored in
  `models/switch.py`, which is the L2 layer's module — so the cross-reference
  logically belongs to the L2 layer. This L3 doc records **only** that the L3
  layer likewise does not realize `L2Bridge` (its first-class object is the
  routed switchport / SVI, not "add port to bridge"; LAG/PoE/SVI have no home in
  `L2Bridge`), and defers the actual `GAPS.md` edit to the L2 doc rather than
  duplicating its three obligations here.

### `SPLITS.md`

- **`Router` RIB carve-out + `RouteEntry` reshape** — `get_routing_table()` /
  `RouteEntry` shared into `RoutingRead` for the switch; the WAN-uplink methods
  stay on the WAN-edge `Router`. `RouteEntry` (`models/wan_edge.py`) is
  **reshaped**: an `origin: RouteOrigin` field is added with a default. Log
  Signal / Decision(reshape) / Rationale / Migration. Cross-consumer impact: the
  field touches **both** existing `RouteEntry` consumers —
  `Router.get_routing_table()` and `Bgp.get_learned_routes()` — but the default
  keeps them source-compatible (no call-site change required); the switch gets a
  new read surface composing the same `RouteEntry`. The method carve-out itself
  leaves `Router` consumers unaffected (it keeps its methods).
- **`ApplianceVlans` SVI/DHCP reuse** — the SVI + DHCP fields of `VlanConfig` are
  shared into `RoutedInterfaces` / `InterfaceDhcp`, with `appliance_ip` renamed
  to `svi_ip`. Log the rename and any appliance-consumer migration.
  (2026-09-03: the `reserved_ranges` field both configs share was later reshaped
  from address pairs to `ReservedRange` records on appliance-side evidence — the
  one change that did touch `VlanConfig`; see the `SPLITS.md` 2026-09-03 entry.)
- **`SwitchAcl` unified L2+L3** — record the decision to model **one** ACL
  surface (not separate L2 and L3 protocols) reusing `L3Rule`, since the reviewed
  switches use one engine.

### `LEVELS.md`

- **`MacTableWhiteBox(MacTable, Protocol)`** — raw FDB dump (`show mac
  address-table` / `show ethernet-switching table` equivalent) for kernel/ASIC
  FDB pinning; analogous to the L2Bridge `bridge fdb show` WhiteBox note.
  Black-box impact: base `MacTable` returns normalized entries; the raw dump
  lives on the WhiteBox only (LSP rule). Drivers expected to satisfy:
  Aruba CX / Juniper / Catalyst / Omada; **not** Meraki (no FDB API). No L3-only
  WhiteBox candidate identified yet — record "none yet" for the L3 capabilities.

### Registration

Add a new `switch` module to the auto-import tuple in `devices/__init__.py`.
Register at module scope: `register_device_type("managed_switch_l2", L2Switch)`
(in the L2 doc) and `register_device_type("managed_switch_l3", L3Switch)` here,
plus `register_device_type("managed_switch_l3_routed", L3SwitchRouted)` for the
optional BGP-bearing variant. `L3Switch(L2Switch, Protocol)` makes the
strict-superset relationship explicit and `runtime_checkable`-verifiable.

## Verification

Protocol-conformance tests per L3 capability; archetype registration +
`runtime_checkable` `isinstance` gate in the device-types test, including an
explicit assertion that any `L3Switch` is also an `L2Switch` (the strict-superset
invariant) and that `L3SwitchRouted` is an `L3Switch`; `mypy --strict`; the
RIB-carve-out regression confirming existing `Router` consumers are unaffected;
and a vendor-isolation grep ensuring no product name or vendor id appears
anywhere in the `testprotocols` **package source** (the contract surface).
Product names appear only in design docs like this one, where they document the
cross-vendor concept check — never in a model, enum, or protocol.

## Verification record (2026-10-29)

The archetype was verified against one reference driver per column of the neutrality table
in the maintainers' private reference corpus, at corpus `main` commit
`d4cf5c46ffc431e0a53535f5500b3bf204a48144`. Each driver maps every member of the 24 capabilities `L3Switch`
composes as shipped — the composed L2 layer with `placement: PlacementPorts` and
`info: DeviceInfo`, which the archetype block above predates, and the L3 layer; 70
members — and, on the five columns carrying the routed variant, the four `Bgp` members of
`L3SwitchRouted` (25 capabilities, 74 members), onto the family's published
machine-readable or scripted management plane, citing the document and section it follows,
or raises unsupported-capability citing where the absence is documented. The inherited L2
layer is counted as each L3 driver itself grades it; on the five columns that share a
management plane with a column of the L2 document's table, it equals that column's cells
in the L2 document's verification record. A cell is graded by the published plane, never
by a web UI. The shape was taken as fixed: nothing in the package changed, and the
findings below are held for the harmonisation review.

**Families and version lines.**

| Column | Family | Management plane and version line |
| --- | --- | --- |
| 1 | Meraki MS355 | Dashboard API v1 (reference v1.75.1) with the switch routing calls; MS firmware line, not contradicted |
| 2 | Aruba CX 6300 | AOS-CX 10.15 REST API, login session |
| 3 | Juniper EX4400 | Junos OS 23.4 CLI (ELS) over SSH, `configure private` and `commit` |
| 4 | Catalyst 9300 | IOS-XE 17.12 CLI over SSH |
| 5 | UniFi Pro Max | UniFi Network application Integration API, 9.4 line (reference 9.4.19), which publishes no L3 operation; the PoE variant, as for the L2 column sharing the plane |
| 6 | FortiSwitch 400 | FortiSwitchOS 7.6 REST API, standalone (no FortiLink), administrator session login (the 7.6 documentation publishes no API-token user); the documents read are the FortiSwitchOS 7.6.7 CLI Reference and Administration Guide |
| 7 | Arista CCS-720XP | EOS 4.33 eAPI (JSON-RPC over HTTPS); the EOS manual read at 4.36.2F |

**Counts over the 70 members.** Mapped; mapped with a stated gap (a `partial:` line on the
member, or on the capability's implementation as a whole, which counts for each of its
members); unsupported (the product lacks the member, or its classification is unverified:
in parentheses); unsupported, plane reach (the product has the feature — its UI
or its CLI reaches it — and the published plane does not).

| Family | Mapped | Mapped with a stated gap | Unsupported | Unsupported, plane reach | Total |
| --- | --- | --- | --- | --- | --- |
| Meraki MS355 | 45 | 14 | 11 | 0 | 70 |
| Aruba CX 6300 | 68 | 0 | 0 | 2 | 70 |
| Juniper EX4400 | 68 | 1 | 1 | 0 | 70 |
| Catalyst 9300 | 69 | 0 | 1 | 0 | 70 |
| UniFi Pro Max | 7 | 1 | 22 (12) | 40 | 70 |
| FortiSwitch 400 | 66 | 2 | 1 | 1 | 70 |
| Arista CCS-720XP | 66 | 2 | 2 | 0 | 70 |
| **All seven** | **389** | **20** | **38 (12)** | **43** | **490** |

**Counts over the 4 `Bgp` members (the routed variant).**

| Family | Mapped | Mapped with a stated gap | Unsupported | Unsupported, plane reach | Total |
| --- | --- | --- | --- | --- | --- |
| Aruba CX 6300 | 4 | 0 | 0 | 0 | 4 |
| Juniper EX4400 | 4 | 0 | 0 | 0 | 4 |
| Catalyst 9300 | 4 | 0 | 0 | 0 | 4 |
| FortiSwitch 400 | 3 | 0 | 0 | 1 | 4 |
| Arista CCS-720XP | 4 | 0 | 0 | 0 | 4 |
| **All five** | **19** | **0** | **0** | **1** | **20** |

Across the seven drivers' own modules: 173 `lossy:` lines (a rendering that loses
information), 8 `partial:` lines (a gap in a supported member) and 74 `unverified:` lines
(a field, reply shape or classification the cited page does not print); with the L2
modules the five shared-plane drivers run, 293, 21 and 131; counting a line whose first
token, after an optional comment marker (`#` or `#:`), is the annotation.

**Unsupported cells.**

| Member | Families | Where the absence is documented |
| --- | --- | --- |
| `DeviceInfo.manufacturer` | Meraki MS355, Juniper EX4400, Catalyst 9300, UniFi Pro Max, FortiSwitch 400 | each plane's device read publishes no manufacturer field |
| the other inherited L2 cells of a shared plane | Meraki MS355 (10), UniFi Pro Max (14, of which 10 classification unverified), Arista CCS-720XP (2) | as the L2 document's verification record lists them for the column sharing the plane |
| `Ospf.set_ospf_config`, `get_ospf_config`; `GatewayRedundancy.list_groups`, `get_group`, `set_group` | UniFi Pro Max | the datasheet's layer 3 features name no OSPF and no first-hop redundancy; the application's OSPF requires a gateway |
| `RoutingRead.get_routing_table` | UniFi Pro Max (classification unverified) | no routing endpoint; the vendor's article shows the routing inputs, not a route-table view |
| `InterfaceDhcp.get_dhcp_leases` | UniFi Pro Max (classification unverified) | no endpoint; the clients read prints an address but no lease, network or VLAN |

**Unsupported, plane reach.** Aruba CX 6300: `FirstHopSecurity.set_dai`, `set_arp_trust`
(the CLI configures Dynamic ARP Inspection; the 10.15 REST reference carries no attribute
for it). FortiSwitch 400: `RadiusClient.test_server_reachable` and, on the routed variant,
`Bgp.get_bgp_neighbors` (both published as CLI commands only; the REST monitor reads carry
neither). UniFi Pro Max: the L2 column's 32, plus `RoutedInterfaces` (3), `StaticRoutes`
(3), `InterfaceDhcp.set_interface_dhcp` and `get_interface_dhcp` (2) — 8 L3 cells — each sourced to the Integration API reference (no endpoint) and
the vendor's article that shows the feature in the application.

`QosRule.match`, deprecated in 0.13.0, is filled beside `classifier` on every rule read,
and every rule write reads `classifier` first.

**Corrections to the neutrality table.** One rule for every column: a capability cell that
changes, and a member graded ✗ where the design's cell does not already say ✗, is listed;
a member graded ◐ is counted above under "mapped with a stated gap" and listed only where
it lowers a design cell that reads plain ✓ (a cell already ◐ keeps its ◐ members to the
count). A plane-reach ✗ records the published plane's coverage, not the product's: the
family has the member. A classification-unverified ✗ is counted as unsupported with its
classification open: the published material settles neither a product absence nor a UI
feature (12 cells, all in column 5). The archetype block above lists the composed L2 layer
without `placement` and `info`: `L3Switch` composes 24 capabilities as shipped,
`L3SwitchRouted` 25. The table grades the L3 layer; the inherited L2 layer has no row
here, and on the five shared-plane columns it is corrected in the L2 document's record.
Column 1: `InterfaceDhcp.get_dhcp_leases` ◐ (the network's client table, filtered to the
interface's VLAN); gateway redundancy ◐ stands (warm spare: one group, no virtual IP or
interface; a virtual IP is refused per value); the routing read ◐ stands (configuration
view). Column 2: the L3 cells stand; on the inherited layer, Dynamic ARP Inspection ✗,
plane reach, and `DeviceInfo.manufacturer` ✓. Columns 3 and 4: the L3 cells stand. Column
5: routed interfaces, static routes, interface DHCP and the L3 ACL fields ◐ → ✗, plane
reach (the application's UI routes networks on the switch, holds static routes and serves
DHCP); the routing read ◐ → ✗ and `InterfaceDhcp.get_dhcp_leases` ✗ (classification
unverified); OSPF and
gateway redundancy ✗ stand (absent from the product). Column 6: the seven archetype rows graded ◐
standalone (six "standalone only", gateway redundancy "VRRP standalone"; the deferred
multicast row aside) are ✓ on the standalone plane — routed interfaces, static routes, the
routing read with the learned routing table, OSPF, interface DHCP, gateway redundancy
(whose two reads are ◐: the role is read from the configured priority, the elected state
being CLI-only) and BGP, whose `get_bgp_neighbors` is ✗, plane reach; on the inherited
layer, the RADIUS test ✗, plane reach, and `DeviceInfo.manufacturer` ✗. With the
learned routing table published here, the design's dynamic-RIB facet count of 3/6 reads
4/6 on the original review set and 5/7 with Arista: still below the 5/6 bar, so the
best-effort framing holds. Column 7: the L3
cells stand; gateway redundancy on Virtual ARP reads both nodes `PRIMARY`, as the v2 note
says.

**Findings for the harmonisation review.** Each changes no shape here. The findings on the
inherited L2 layer are those of the L2 document's record, which hold for the five
shared-plane columns; those below add the L3 layer and the two columns with an L2 layer of
their own.

- `DeviceInfo.manufacturer` is published on two of the seven columns (Aruba CX 6300, Arista CCS-720XP).
- The archetype block lists the composed L2 layer without `placement` and `info` (24 capabilities shipped; 25 on the routed variant).
- No member or model carries a VRF: the on-box planes (Aruba CX 6300, Juniper EX4400, Catalyst 9300, FortiSwitch 400, Arista CCS-720XP) address the default VRF or routing instance, and a non-default VRF has no input to refuse.
- `RouteEntry.gateway`, `interface` and `metric` are `""` and 0 where the plane prints none, on every column that reads a routing table (Meraki MS355, Aruba CX 6300, Juniper EX4400, Catalyst 9300, FortiSwitch 400, Arista CCS-720XP), and in the learned BGP routes (Aruba CX 6300, Juniper EX4400, Catalyst 9300, FortiSwitch 400, Arista CCS-720XP); candidate `str | None`, `int | None`, as the SD-WAN appliance's record proposes.
- `RouteOrigin` seeds five protocols: IS-IS, RIP and other printed protocols read `UNKNOWN` on every column with a learned routing table (Aruba CX 6300, Juniper EX4400, Catalyst 9300, FortiSwitch 400, Arista CCS-720XP).
- `RedundancyGroup.virtual_ip` and `interface` have no counterpart on a warm spare (Meraki MS355); a group that prints no address reads `""` (Juniper EX4400, Aruba CX 6300, Catalyst 9300).
- `RedundancyRole` is elected, not configured: the non-forwarding states of HSRP and VRRP read `SPARE` and a write sets a priority (Catalyst 9300, Juniper EX4400, Aruba CX 6300); the role is read from the configured priority where the elected state is not published (FortiSwitch 400); Virtual ARP is numberless and active-active (Arista CCS-720XP), as the vocabulary's `ACTIVE_ACTIVE` candidate notes.
- `OspfConfig.router_id` is required text the plane does not publish, and OSPFv3 has no interface settings (Meraki MS355).
- `RoutedInterface` names no default gateway, which the plane requires on the first IPv4 interface (Meraki MS355).
- `RoutingRead`: the learned routing table is published on five of the seven columns, the configuration view only on Meraki MS355 (UniFi Pro Max publishes neither, classification unverified); the design's best-effort framing holds.
- `RadiusClient`: the registry is keyed by address (Aruba CX 6300); accounting off on one server (`acct_port=None`) has no per-server form there (accounting is global) and is refused.
- `StormControlConfig`: one rate per port over the enabled types (FortiSwitch 400).
- `SwitchQos`: `set_dscp_cos_map` maps DSCP to a queue, not an 802.1p value (FortiSwitch 400); the QoS policy applies switch-wide (Aruba CX 6300) or on every interface (FortiSwitch 400).
- `FirstHopSecurity`: `GLOBAL` is refused where snooping and inspection are per VLAN only (FortiSwitch 400); the docstring does not say what a per-VLAN call without its VLAN is (the drivers raise `ValueError`).
- `SwitchAcl`: VLAN lists bind ingress only (Aruba CX 6300); bindings are ports only (FortiSwitch 400); a rule holds one port range (Aruba CX 6300, FortiSwitch 400).
- `SwitchPort.isolated` has no port column (Aruba CX 6300) or is a private-VLAN port type (FortiSwitch 400); the voice VLAN is a VLAN flag (Aruba CX 6300) or an LLDP-MED policy (FortiSwitch 400); port mode follows the allowed VLANs (FortiSwitch 400).
- Write scope: the network's OSPF settings (Meraki MS355), and on-box named objects shared between ports and methods (Aruba CX 6300, FortiSwitch 400); each written with the sharing stated, none graded unsupported.

**Migration already announced (0.13.0; earliest removal: the first release on or after 2027-04-15, six months after 0.13.0).** A consumer pinned below
0.13.0 already faces `QosRule.match` → `classifier` (at removal `match` goes and
`classifier` becomes required). The findings propose that a harmonisation change land
beside this migration, so a consumer migrates once; its deprecation period is set by that
change.

**`GAPS.md` entries.** The 2026-10-23 `LinkHealthReport.loss_percent` entry gains an
update (the companion `RouteEntry` sentinels on every column that reads a routing table,
and `RedundancyGroup.virtual_ip` `""` on three); the 2026-06-14 `Vrf` / multi-VRF entry gains
an update (no switch member carries a VRF; the on-box planes address the default one).
`DeviceInfo.manufacturer`, `RouteOrigin` and `RedundancyRole` are harmonisation candidates
on existing members and vocabularies and have no entry of their own.

**2026-12-03 — the harmonisation items.** The harmonisation proposal
(`docs/proposals/2026-12-02-harmonisation.md`; its `feat:` PR) changed these cells of the
seven columns; the record above stands as it was verified. P1: `DeviceInfo.manufacturer` and
`serial_number` return `None` where the family publishes no field instead of raising
(`manufacturer` read on two columns, `None` on five; `serial_number` `None` on one); `oui`
is six upper-case hexadecimal digits, from the address the vendor calls the base or system
MAC on four columns and from the controller's device MAC, inferred, on two, and `None` on
the one column whose only source was an interface address. P5: `RouteOrigin.RIP` is read on
five columns, `ISIS` on four and `AGGREGATE` on three (P5's evidence counted two: the
third reads an IS-IS summary route as `AGGREGATE`, under P5's sentence on the origin a
family's cited reference describes that way). P6: `SpanningTree.get_mode` reads
`StpMode.OFF` on five columns; one column refuses `set_mode(StpMode.OFF)` per value. P8:
`SwitchQos.get_trust_mode` is read on five columns and `get_dscp_cos_map` on five; the
column that maps DSCP to a queue writes the map with its stated loss and refuses the read.
P2: the column that printed an all-zero router id reports `""`;
`GatewayRedundancy.set_group` with an empty virtual address writes a group holding none on
three columns (on one of them only for a new group or one holding no address; a held group
holding one is refused per value after the read) and is refused per value on three; an empty
interface is refused per value on five, and the warm-spare column, which holds no interface,
accepts an empty one and refuses any other per value. Driver-facing text met after
alignment: `FirstHopSecurity`'s global scope is every VLAN, the column that refused `GLOBAL`
mapping it with a stated loss; a per-VLAN call without its VLAN is a `ValueError` before any
request on every column that implements the member (the record's line, "the drivers raise
`ValueError`", held as verified on the columns with the per-VLAN scope; a switch-wide plane
refused the scope per value first); `DhcpMode.RELAY` with no relay targets, a pool bound out
of order or outside a given *network*, and *network* or *gateway* given alone are each a
`ValueError` before any I/O on the six columns that implement `InterfaceDhcp`;
`get_interface_dhcp` returns the pool's network and gateway in server mode on those six,
from the pool's own fields on five and, on the one whose plane serves only the interface's
own subnet, as that interface's subnet and address (on one of the five a pool written under
a network other than the interface's is not found by the read, a limit the driver states); a
group holding several virtual addresses reads back with its first;
`LinkAggregationGroup.name` is carried as the group's description or as a free name on five
columns, and on one the plane assigns the group id and the free name is dropped, a stated
loss; a voice VLAN on a non-access port is refused on four columns and written as given on
two, where whether the plane applies it there is not established. The 2026-10-23
`LinkHealthReport.loss_percent` entry this record updated is closed (`GAPS.md`,
"Implemented", 2026-12-03); its closure names the `RedundancyGroup.virtual_ip` sentinel the
update recorded.

**2026-12-07 — a member for every printed origin.** The unambiguous-members proposal
(`docs/proposals/2026-12-05-unambiguous-members.md`, P9; its `feat:` PR) supersedes the
findings line "`RouteOrigin` seeds five protocols: IS-IS, RIP and other printed protocols
read `UNKNOWN`" above, whose IS-IS and RIP the 2026-12-03 delta already records as read.
`RouteOrigin` admits a member for every origin a reviewed family prints, named for the
protocol or the route kind, never for a vendor's word; the two-vendor admission rule of the
harmonisation proposal goes. Seven members are added (`EIGRP`, `KERNEL`, `SUBSCRIBER`,
`DHCP`, `PPP`, `VPN`, `CELLULAR`), and `UNKNOWN` means only that the origin is not known: the
producer does not classify the route, or the driver does not recognise the printed word. A
column maps each origin its family prints to its member, with the cited word; the
reference drivers record each column's printed origin list as a device check of the
proposal, and an origin found with no member gets one under the same rule. The inherited L2
layer's `switch_qos` changes with the L2 document's delta of the same day (P5), and the
paired writes of both layers are written under "Read and write reach" (P7,
`docs/archetypes/README.md`).

**2026-12-07 — the redundancy group's key, four more origins, and writes that read back.** The
addendum to the unambiguous-members proposal
(`docs/proposals/2026-12-07-unambiguous-members-addendum.md`, P7, P9 and P11; the same `feat:`
PR) changes these records; the record above and its deltas stand as written. P7: a redundancy
group is identified by `(interface, group_id)`, the parts `RedundancyGroup` already carries,
since a VRRP group id is scoped to its LAN (RFC 5798) and one switch holds group 1 on several
interfaces as a matter of course. `GatewayRedundancy.get_group(group_id, interface)` gains the
trailing parameter, omissible for the deprecation period (the released form, selecting by id
alone, refusing per value where two interfaces hold the id) and required at removal;
`get_group_status`, new in 0.14.0, takes the full key now; `set_group(group)` writes the group
`(group.interface, group.group_id)` and leaves a group of that id on another interface alone.
*interface* `None` states "the group holds no interface" (the warm-spare column), never
"omitted". The inherited layer's aggregation group, rule keys and "Reads back" refusals change
with the L2 document's delta of the same day, the `GLOBAL` mapping with a stated loss recorded
in the 2026-12-03 delta above among them: `GLOBAL` is now refused per value where the plane has
no switch-wide form. P9: `RouteOrigin` gains `OMP` (an SD-WAN overlay's route distribution
protocol), `NHRP`, `ODR` (on-demand routing) and `LISP`, a member for each origin the item's
evidence records printed, beside the seven of the delta above. From the reference corpus the
drivers of one appliance family map `OMP` and of one router family `NHRP`, `ODR` and `LISP`; no
switch column is recorded printing them, and the columns' route-table origin words stay a device
check (an origin found with no member reads
`UNKNOWN` until a later proposal names it). P11: `RuleAction.REJECT` reaches the routed
access-list rules (`SwitchAclRule`) as the L2 delta states.

**2026-12-09 — the routed interface's subnet is a prefix.** The `feat:` PR of the
unambiguous-members proposals (PR #122), by the maintainer's decision of 2026-12-08, states the
form of `RoutedInterface.subnet`, which this record
leaves unstated (the managed-router design recorded it as a dotted mask on its eight families)
and no proposal item records; the record and its deltas stand as written.
`subnet` is the network the interface address lies in, as a prefix (`192.0.2.0/24`;
`192.0.2.1/32` for a host address), read in the standard spelling in every family
(`docs/archetypes/README.md`, "Reads back"); `RoutedInterfaces.set_interface` accepts any valid
spelling of the network, `192.0.2.0/255.255.255.0` included. A mask alone, a prefix with host
bits set and an `ip_address` that does not lie in `subnet` are caller errors in every family; a
family or interface kind that holds only IPv4 there refuses an IPv6 `subnet` per value. The
stated form takes effect in this release without a deprecation period, by the maintainer's
decision of 2026-12-10, since two forms could not coexist with one meaning; this is a
maintainer departure outside the no-period exception
(`docs/architecture/precise-types-design.md`, "The no-period exception", the paragraph of
2026-12-10). The inherited layer's `SwitchVlans.delete_vlan` refusal, and the keys of
`NtpServer` and `SyslogServer`, change with the L2 document's delta of the same day.

**2026-12-13 — reversible writes on the switch columns.** The reversible-writes proposal
(`docs/proposals/2026-12-11-reversible-writes.md`, P2, P3, P4, P6 and P7; its `feat!:` PR)
changes these shared members as they reach the switch families; the record above and its
deltas stand as written, save the two capability paragraphs this delta corrects
(`static_routes`, `gateway_redundancy`). Counts are of the 7 switch reference families that
compose these capabilities, from the reference corpus. P2: `StaticRoute` is one record per next
hop (keyword-only; `next_hop` renamed `gateway`; `interface` and `distance` added; identified by
`(vrf, destination_cidr, gateway, interface)`), and `remove_static_route` takes that key, its
name form deprecated (`docs/architecture/static-routes-protocol-design.md`, 2026-12-13); the new
identity and the key form are implemented on every switch family, `distance` and the interface
next hop where cited or carried by the driver's parse, and on the switch family that runs the
operating system of a router family with a per-route preference, a held per-route preference
makes the read raise naming the route and a write onto that route is refused per value, as on
the router family (the maintainer's decision of 2026-12-15; `distance` reads `None` only for
none configured). P3:
`RoutedInterfaces.remove_interface` is added; the switch families implement it where their
cited pages show the removal form (4 of 7) and refuse it for now otherwise; `""` for both `ip_address`
and `subnet` on a write removes the held primary address on every switch family (a stated
departure, the maintainer's decision of 2026-12-11); the interface-service pair
(`list_interface_services`, `set_interface_service_enabled`) is refused on 5 of the 7 until it is
established whether they hold their interfaces in services of their own; 2 read `None`, their
cited pages establishing that they hold none. P4:
`GatewayRedundancy.remove_group(group_id, interface)` is added, and `RedundancyGroup` gains
`secondary_virtual_ips`, `priority` and `preempt`, required keyword-only (a stated departure, the
maintainer's decision of 2026-12-11): `priority` is sourced on 4 of 7, `None` on the 2 that have
no priority setting, and 1 refuses the capability; `preempt` is read on 4 of 7 (on 1 from a
page saved after the first count) and `None` on the same 2, which have no preemption setting;
no family reads `None` for a value it did not read; further virtual addresses are read on 4 of 7 (on 3 with
`unverified:`) and `()` exactly on 2. `remove_group` is built on 3 of 7 (on 1 of them from
2026-12-17, by the device check on a router family of the same operating system, under the
rule of the reversible-writes proposal's *Device checks*, which sends and checks "each form taken
from the same operating system on another release or platform", with an open device check of its
own) and refused on 4 of 7: on 3 whose
cited pages show no group-removal form, and on the 1 that refuses the capability; by the maintainer's
decision of 2026-12-17, `set_group` refuses to create a group on each family that refuses
`remove_group` (`NotSupportedError`, nothing sent), and a write onto a group the device already
holds stays allowed (`GAPS.md`, the 2026-12-13 refusals entry). P6: `InterfaceDhcp.get_dhcp_service_enabled` and
`set_dhcp_service_enabled` are added; they are read and written on 3 switch families: one
whose cited pages show a DHCP server switch per routing instance, which reads and writes the
switch of the main instance and refuses per value a server or relay write for an interface in
another instance, naming it, one that runs the operating system of a router family with the
switch, which reads and writes it as that family does, and one more whose pages show the
switch; 1 reads `None`, its cited pages establishing that it holds no such switch, and the others
refuse both members, as an absence the cited pages do not establish refuses. P7: `get_ospf_config()`
and `get_bgp_config()` return `None` where no process is held, `None` on the write removes the
process, and `enabled=False` is a held, switched-off process, refused per value where none can
be held; `OspfConfig.router_id` is the configured ID only; the running router IDs are read where
sourced and refused for now otherwise (BGP's on 3 of the 5 switch families that compose `Bgp`,
OSPF's on 3 of the 7 that compose `Ospf`); the configured BGP router ID pair is implemented on
the 5 switch families that compose `Bgp`, whose pages show it; `get_device_router_id` is
implemented on 1 switch family, whose one router ID setting it reads, and refused on the others
this cycle (`GAPS.md`, 2026-12-13).

The shared families were graded before the `feat!:` PR (the proposal's record, "Record — shared
families graded for `enabled=False`", 2026-12-12). On the switch columns:

| Capability | Families | Hold a switched-off process | Refuse `enabled=False` (of which accepted only with AS 0) | `None` by the form sent today | by a newly cited form | by the never-configured state | `None` refused | Capability refused whole |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `Bgp` | 5 | 3 | 2 (1) | 2 | 2 | 1 | 0 | 0 |
| `Ospf` | 7 | 5 | 1 (0) | 1 | 3 | 1 | 1 | 1 |

For `Bgp`, 4 decisions agree with the driver's present form and 1 follows the documentation
where the driver differs; for `Ospf`, 4 agree, 1 follows the documentation where the driver
differs, and 2 rest on an absence established over the family's full reference. Every held
off state carries a device check.
1 switch family can neither switch OSPF off nor remove it, a stated gap: the never-configured
state of its always-present object is on no page.

The rules for an object that always exists, ruled by the maintainer on 2026-12-12, bind every
`Bgp` and `Ospf` cell whose object cannot be created or deleted:

- (a) where the never-configured state is on a page, it is the `None` state: the read returns
  `None` exactly for it, and `set(None)` writes it;
- (b) where it is on no page, `set(None)` is refused per value, the read never returns `None`,
  and the driver's docstring states the gap with the page or device check that closes it;
- (c) the read returns `None` only when the record's fields are empty, no scalar outside the
  record is held at a value other than its documented default, and no table outside the record
  holds an entry; otherwise it returns a record, and `set(None)` is refused per value naming the
  field or table; scalars with no documented default are listed in the driver's `lossy:` note;
- (d) a setting the documentation says is shared beyond the managed object (a value that holds
  for a whole organization) is read, never written, and a write that would change it is refused
  per value naming the effect;
- (e) where the off state cannot hold a field (the switch is that field itself), `enabled=False`
  is accepted only with the field at its off value and refused per value otherwise, and a state
  read that way is written back unchanged.

`set(get())` over a held state equal to the request compares first and sends nothing, also on a
family that refuses the value per value.

**2026-12-20 — the own state of an interface, an OSPF interface and area, and a redundancy
group; the DHCP server held off.** The own-state proposal
(`docs/proposals/2026-12-18-own-state-per-object.md`, P3, P7, P8, P14; its `feat!:` PR, PR #132)
changes these shared members as they reach the switch families; the record above and its deltas
stand as written, save the sentences that made one member answer for another object, which are
removed. Counts are of the 7 routing-switch reference families that compose these capabilities.
P3: `RoutedInterface.enabled` and `InterfaceService.enabled` state the object's own setting, and
`set_interface` and `set_interface_service_enabled` are sent whatever the state of the service or
of the physical interface under them; 4 families read and write the setting (on 1 the write stops
switching the interface on unasked, on 1 the read stops raising over a unit kept but not applied),
1 refuses `False` per value (no such setting; the write was accepted and not sent), 2 are
unchanged (1 reads and writes it, 1 refuses the capability). P7: `OspfInterfaceSettings.enabled`
is read and written on 4 of the 6 families that implement `Ospf` (the 4 listed a held-off
statement as on; 1 also stops raising over a statement its operating system keeps without
applying) and read as `True` with `False` refused per value on 2; `OspfConfig.disabled_areas` is
read and written on 1 and read as `[]` with a non-empty list refused per value on 5; both fields
are keyword-only (rule (g) of the proposal), and `disabled_areas` is compared as a set. P8:
`RedundancyGroup.enabled` is read and written on 4 of the 6 families that implement
`GatewayRedundancy` (1 that left a held-off group out lists it, 2 that raised list it, 1 that read
it as running reports it) and read as `True` with `False` refused per value on 2 (1 has no form, 1
until its form is established); `RedundancyState.INIT` is operational only and is never filled
from the configured switch. P14: `InterfaceDhcpConfig.enabled` states a server or relay held
switched off, with its mode (1 family reports what it read as `DISABLED`, 1 reads the off form it
missed, 1 has no such switch, its DHCP handling being a mode, and keeps `DISABLED`, reads `True`
and refuses `False`, 1 reads `True` and refuses `False`, 3 unchanged), and 3 families drop the pre-check of the
device-wide DHCP switch, so a server write is sent whatever `get_dhcp_service_enabled` reports.
The routing-instance sentence of `set_interface_dhcp` goes too (round 2 of the proposal): under
"Own state" the instance's switch plays no part in the write, whether a member reads it or not, so
the 1 family with a DHCP switch per routing instance drops the refusal of a write for an
interface in another instance. Bgp and the static routes of these families
are in the delta of 2026-12-20 of their own designs.

**2026-12-25 — removals, the shared router ID, a routed port's state.** The driver-rules
proposal (`docs/proposals/2026-12-24-driver-rules.md`, P2, P5 and P7; its `feat:` PR) changes
these shared members on the switch columns; the record above and its deltas stand as first
written. `set_ospf_config(None)`, `set_bgp_config(None)`, `RoutedInterfaces.remove_interface`,
`GatewayRedundancy.remove_group` and `DhcpMode.DISABLED` take the object whole, settings no read
reports included; a family whose documents show no removal form keeps its refusal on that
ground. Where OSPF and BGP read one router ID, a write through either is sent and both reads
agree. Of the rules of 2026-12-12 for an object that always exists, (c) and (d) are replaced
(P1): `None` is judged on the record's fields alone, so nothing held outside the record refuses
`set(None)`, and a setting shared beyond the managed object is written, the driver stating its
reach. A routed port's administrative state is written by `RoutedInterfaces.set_interface` as
well as by `SwitchPorts.set_port`, the driver stating the shared place. A write onto a route
whose entry the read raises over raises the same no-acknowledgement error, where the delta of
2026-12-13 says "refused per value".

**2026-12-26 — several gateways or none, IPv4 groups, OSPF keys.** The router-and-switch-records
proposal (`docs/proposals/2026-12-25-router-and-switch-records.md`, P2, P4, P6, P7, P8, P14 and
P15; its `feat:` PR) changes these members on the routing switches; the record above and its
deltas stand as first written. P6: `InterfaceDhcpConfig.gateways` is a list and takes the place
of `gateway`; `[]` beside a *network* is a pool that hands out no gateway, where the text above
has *network* or *gateway* given alone as a `ValueError` (gateways without a *network* still
are). `None` bounds mean the widest range the device's own form holds, and each driver states
whether the gateways' addresses are in it. Until a page or a device shows what a pool without a
gateway hands out on a family, its read raises over such a pool and `[]` is refused per value (the
proposal's Design delta names the families).
P7: a reservation and an option carry their own switch, which no driver of these families found:
they read `True` and refuse `False`. P8: a discard route is stated by `StaticRoute` (its delta
of this date in `docs/architecture/static-routes-protocol-design.md`). P14: `GatewayRedundancy`
covers the IPv4 groups; 2 families that read IPv6 addresses stop doing so, and the key gains an
address family after 0.14.0 (`GAPS.md`, 2026-12-26). P15: an OSPF interface statement is
identified by *interface* and *area*, so one interface in two areas is two statements; area IDs
are compared by value and read dotted; the removal of a process takes several steps in no fixed
order. P2 and P4 are as in the delta of this date of
`docs/architecture/l2-switch-protocol-design.md`, its open device check on the native VLAN
included; `SwitchQos.get_port_rules` is implemented on 6 of the 7 families on this list.

**2026-12-26 — OSPF and BGP name the process they are about.** The routing-processes proposal
(`docs/proposals/2026-12-25-routing-processes.md`, P1 to P5; its `feat:` PR) ends "Scope —
default VRF only" for `Ospf`, and for `Bgp` on the routed tier; the record above and its deltas
stand as first written. The members take `vrf`, and those of `Ospf` take `version`;
`list_ospf_processes` and `list_bgp_processes` list what the device holds. Of the 7 switch
families that compose `Ospf`, 5 can take a non-`None` `vrf`, 1 has no process per instance and
refuses it per value, and 1 refuses the capability; 3 keep refusing OSPF version 3 per value.

On the 1 switch family whose protocols hold no router ID of their own, `OspfConfig.router_id`
now reads `""` and refuses a value, and `Bgp.set_device_router_id` writes the device's.
`L3Switch` composes `Ospf` without `Bgp`, so a test typed to it has no route to that setting;
`L3SwitchRouted` has (`GAPS.md`, 2026-12-26).

**2026-12-27 — syslog.** The syslog-transport proposal
(`docs/proposals/2026-12-25-syslog-transport.md`, P1 to P3; its `feat:` PR) changes
`SyslogServer` and adds the switch pair to `SyslogConfig`, as the delta of this date of
`docs/architecture/l2-switch-protocol-design.md` records.

**2026-12-27 — gateway groups by kind and address family; interfaces OSPF cannot place; what BGP
advertises.** The lan-and-routing-records proposal
(`docs/proposals/2026-12-27-lan-and-routing-records.md`, P1 and P4 to P7; its `feat:` PR) changes
these members; the record above and its deltas stand as first written, and where they say
otherwise this delta replaces them. Counts are of the 7 routing-switch families; 1 of them
refuses `GatewayRedundancy` and `Ospf`. P1: a group is identified by *interface*, *group_id*,
*kind* and *family*. Of the 6 families that hold groups, 1 holds VRRP, HSRP and GLBP, 2 hold VRRP
and an anycast gateway, 2 hold VRRP only and 1 holds a warm spare. The candidate `ACTIVE_ACTIVE`
of 2026-06-14 is now a member of `RedundancyRole` (the maintainer's decision of 2026-12-28): the
role of every member of an anycast gateway, and of no other kind. It replaces the mapping of
both nodes to `PRIMARY`. "IPv4 groups" of 2026-12-26
ends: a driver that covers the IPv6 groups lists them, and any other refuses `IpFamily.V6` and
says so (`GAPS.md`, 2026-12-26). P6: 3 families place interfaces in OSPF by network, so an
interface with an address the configuration does not state is named in
`OspfConfig.unplaced_interfaces`; the other 3 read `()`. On the routed tier 5 families implement
`Bgp`: every one reports its `advertisement_rules` (P4), and 4 hold `neighbor_ranges` (P5). P7: a
process that only another device can run is not listed.

**2026-12-27 — routes of every instance, and their next hops.** `StaticRoutes.list_vrfs` lists
the instances (`docs/proposals/2026-12-27-every-rule-shown.md`, P1), and a `StaticRoute` states a
learned next hop and one in another instance
(`docs/proposals/2026-12-27-probes-and-routes-shown.md`, P4 and P5):
`static-routes-protocol-design.md`, the delta of this date. The servers, port channels and
bindings are in the delta of this date of `l2-switch-protocol-design.md`. "Scope — default VRF
only" stays for `RoutedInterfaces` (`GAPS.md`, 2026-06-14).

**2027-01-01 — addresses taken at run time; keys held twice; removals.** The router-state-as-found
proposal (`docs/proposals/2027-01-01-router-state-as-found.md`, P6 and P12; its `feat!:` PR)
changes these members; the records above and their deltas stand as first written, and where they
say otherwise this delta replaces them. An address the interface takes at run time, as a DHCP
client or negotiated, reads `""`, and writing `""` sends nothing for it; a virtual address a
redundancy group learns is not configured (row 24). A tracking object the driver created stays
while a static route names it (row 5). An OSPF area left out of a write goes whole, and a DHCP key
the device itself holds twice is refused per value when written back (row 22); a DHCP change that
would start or stop serving another interface is refused (row 18). P6 is in
`bgp-protocol-design.md`, and the servers and ports in `l2-switch-protocol-design.md`, both the
delta of this date.

**2027-01-02 — the instance and the description of an interface; a neighbour's password.** The
router-settings proposal (`docs/proposals/2027-01-02-router-settings.md`, P1 and P2; its `feat:` PR)
changes these members; the records above and their deltas stand as first written, and where they say
otherwise this delta replaces them. `RoutedInterface` gains *vrf* and *description*, and
`RoutedInterfaces` says that its lists cover every routing instance. This ends "Scope — default VRF
only" for `RoutedInterfaces`, which the delta of 2026-12-27 kept, and closes `GAPS.md`, 2026-06-14.
Counts are of the 6 switch families that implement the member; the seventh refuses it whole. The
instance is stated on the interface on 4, 1 of which fixes it when the interface is made, and listed
in the instance on 1; on 1 it was not found for the reviewed model. A move takes the addresses away
on any change on 1, on leaving an instance on 1, and on 1 by an extract of the vendor's guide; on 2
it was not found, and 1 fixes the instance when the interface is made. The driver enters the
addresses again. 3 hold one text on the interface, 2 two texts, of which the field states one, and 1
none beside the key: it refuses a value. On some families the text is also `SwitchPort.description`
or `LinkAggregationGroup.name` (`GAPS.md`, 2026-12-25, update of 2027-01-02). P2 is in
`bgp-protocol-design.md`, and the servers in `l2-switch-protocol-design.md`, both the delta of this
date.
