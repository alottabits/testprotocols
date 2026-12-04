# Proposal: managed-router scope completion

| Field | Value |
| --- | --- |
| Date | 2026-12-04 |
| Use case | `—` (maintainer-originated; the consumer is the approved managed-router request) — serve the needs of that request that the managed-router archetype leaves unserved, before the archetype's first release |
| Round | 1 |
| Status | `under review` |

## Summary

The managed-router archetype first ships in 0.14.0. About a third of the needs in its
approved request are unserved on `main`. Some were deferred "until a test needs it",
although the request asks for them. Some were mapped onto members that do not deliver them:
`NatRules` holds inbound mappings only, `Ospf` and `GatewayRedundancy` read configuration
only, `TrafficShaping` returns no counter. This proposal closes them before the first
release, when an addition to the router's own capabilities costs no released driver
anything, and while the unreleased `WanConnection` can still be split for free.

The principles, set by the maintainer on 2026-12-04:

- The approved request is the demand. A need in it waits for no further "first consumer".
- Small members: a member holds only what a test of the need sets or asserts on, with one
  meaning stated in its own docstring. **This proposal adds no cross-cutting rule.**
- Simple records: plain fields, `X | None` for absence, an enum for a closed set, no
  text/typed pairs, no field that no reviewed family can fill.
- A family that lacks a feature refuses the member. A value it cannot hold is refused per
  value (`docs/archetypes/README.md`, "Per-value refusal"), never dropped. A read never
  invents: a field the family does not publish is `None`.

There are 20 items. P1 to P11 add to existing capabilities, P12 to P17 are new core
capabilities of `ManagedRouterDevice`, P18 to P20 are optional access tiers. Where an
addition lands on a capability a released archetype also composes, **Affected** states the
cost. Every item lands in 0.14.0.

Evidence is the vendors' published documentation for the eight ratified families of the
managed-router design (`docs/architecture/managed-router-protocol-design.md`, section 1),
graded per family: *documented*, *partly* (the feature is documented, but a read, a field
or an action the shape uses was not found) or *not supported*. The *trigger families* are
the three the design names. New records are frozen dataclasses in a new module
`testprotocols.models.router`, except those placed beside the record they extend; each new
protocol has a module named after it.

## Items

### P1 — capability protocol `NatRules`: outbound source NAT

**Item**: `P1`, capability protocol (`NatRules`, released as `ApplianceNat`) and model.

**Need**: Traffic leaving through a WAN uplink is translated to a WAN-side address with
port overload, and a test configures that. The three lists of `NatRules` each describe an
inbound mapping. The zone `masquerade` flag of `FirewallZones` gives the outcome on one
router family only.

**Proposed design**:
```python
@dataclass(frozen=True)
class OutboundNatRule:
    name: str                               # the rule's handle
    uplink: str                             # the WAN interface traffic leaves through
    source_cidrs: tuple[str, ...] = ()      # inside sources translated; () = every inside source
    translated_address: str | None = None   # None = the uplink's own address; else one public address

def set_outbound_rules(self, rules: list[OutboundNatRule]) -> None: ...
def get_outbound_rules(self) -> list[OutboundNatRule]: ...
```

Replace semantics, an unordered read and the failure-outcome sentence, as the three
sibling lists. Port overload always; `translated_address` is a pool of one; no `"any"`
uplink. A family refuses per value a non-empty `source_cidrs` it cannot narrow to, or a
`None` address where it cannot use the uplink's own; a family with no source NAT on its
plane refuses both members. The router family that writes source NAT through the zone
`masquerade` flag moves to this member; the flag stays for the CPE gateway.

**Mechanism**: extend
A defaulted inside-source field on `OneToManyNatRule` would give that record two meanings.

**Placement**: promote (maintainer change) — `testprotocols.nat_rules`, core. Documented on
7 of 8 families, all three trigger families among them.

**Affected**: `ManagedRouterDevice` (unreleased) and `SdwanApplianceDevice` (released).
*Breaking for driver authors*: a released appliance driver adds the two members, or the
stub `raise NotSupportedError("outbound NAT rules")` in each.

**Neutrality evidence**: IOS-XE `ip nat inside source list <acl> {pool | interface}
overload` (the source limit is an ACL reference); VRP and Comware 7 `nat outbound` on the
outside interface, read by `display nat outbound`; Junos OS `security nat source`
rule-sets; FortiOS the `nat` and `ippool` fields of a forwarding policy, or the central
source-NAT table; RouterOS the `srcnat` chain with `masquerade` or `src-nat`; OneOS6 `ip
nat inside overload [user-list <acl>]` on the WAN interface (unmatched traffic is then
dropped). Partly: SR OS, carrier NAT with an outside pool only, never an interface address.

**Verification**: `get_outbound_rules` is the paired read. The effect on traffic is shown
by a capture on the WAN side, or by P2.

### P2 — capability protocol `NatRules`: translation table read

**Item**: `P2`, capability protocol (`NatRules`) and model.

**Need**: A test reads the active translations, to assert that a flow from an inside host
is translated to the expected WAN-side address. `NatRules` reads configuration only.

**Proposed design**:
```python
@dataclass(frozen=True)
class NatTranslation:
    protocol: RuleProtocol | None        # None = an address-only entry, or a protocol outside the set
    inside_address: str                  # the inside host as it sends
    inside_port: int | None
    translated_address: str              # what the outside sees
    translated_port: int | None
    destination_address: str | None      # the remote end; None where the entry has none
    destination_port: int | None

def get_translations(self) -> list[NatTranslation]: ...
```

An operational read of every entry the family's table holds at the time of the call.
`RuleProtocol.ANY` is never reported; a port is `None` for a protocol without ports. No
clear member: the clear is all-sessions on several families and disturbs other traffic. A
family that publishes no table refuses the member.

**Mechanism**: extend
The design placed this as a white-box raw dump (section 7). A test cannot assert on an
opaque payload across families, so a typed read is proposed instead.

**Placement**: promote (maintainer change) — `testprotocols.nat_rules`, core. Documented on
7 of 8, partly on 1.

**Affected**: as P1. *Breaking for driver authors*: a released appliance driver adds the
member or the stub `raise NotSupportedError("NAT translation read")`.

**Neutrality evidence**: IOS-XE `show ip nat translations` (protocol, inside global and
local, outside local and global); VRP `display nat session all verbose`; Comware 7
`display nat session verbose`; SR OS `tools dump nat sessions` (inside, outside and foreign
address and port); OneOS6 `show ip nat sessions`; Junos OS and FortiOS have no separate
table and read the session table filtered to NAT (`show security flow session nat`,
`diagnose sys session list`). Partly: RouterOS, connection-tracking rows with original and
reply tuples.

**Verification**: a read-only member; nothing to confirm.

### P3 — capability protocol `Ospf`: neighbour state read

**Item**: `P3`, capability protocol (`Ospf`, released) and model.

**Need**: A test asserts that a dynamic-routing adjacency establishes and re-establishes.
`Bgp` has `get_bgp_neighbors`; `Ospf` has the configuration pair only, and a route's origin
in `RoutingRead` cannot tell "no adjacency" from "an adjacency with no routes".

**Proposed design**:
```python
class OspfNeighborState(StrEnum):        # the RFC 2328 neighbour states, seeded whole
    DOWN = "down"; ATTEMPT = "attempt"; INIT = "init"; TWO_WAY = "two_way"
    EXSTART = "exstart"; EXCHANGE = "exchange"; LOADING = "loading"; FULL = "full"
    UNKNOWN = "unknown"                  # a printed state that maps to none of these

@dataclass(frozen=True)
class OspfNeighborStatus:
    router_id: str
    address: str | None                  # the neighbour's interface address
    interface: str | None                # the local interface the adjacency is on
    state: OspfNeighborState
    uptime_seconds: int | None           # time in the current state

def get_ospf_neighbors(self) -> list[OspfNeighborStatus]: ...
```

A family that prints the state with a designated-router role reports the state alone.
`address`, `interface` and `uptime_seconds` are each `None` where the family does not print
them. A family with no neighbour read refuses the member.

**Mechanism**: extend
A new mandatory member, in the form of `Bgp.get_bgp_neighbors` and `BgpSessionState`.

**Placement**: promote (maintainer change) — `testprotocols.ospf`,
`testprotocols.models.switch_routing`, core. Documented on 7 of 8, partly on 1.

**Affected**: `ManagedRouterDevice` (unreleased) and `L3Switch` (released). *Breaking for
driver authors*: a released switch driver adds the member or the stub
`raise NotSupportedError("OSPF neighbour read")`.

**Neutrality evidence**: IOS-XE `show ip ospf neighbor` (uptime in the `detail` form); VRP
`display ospf peer` (state, "Neighbor is up for"); Junos OS `show ospf neighbor [detail]`;
SR OS `show router ospf neighbor [detail]`; Comware 7 `display ospf peer [verbose]`;
FortiOS `get router info ospf neighbor` (no uptime); RouterOS `/routing/ospf/neighbor` (no
interface). Partly: OneOS6, a trigger family: `show ip ospf neighbor [detail]` is
documented, its output fields are not printed in the reference.

**Verification**: a read-only member.

### P4 — model `BgpPeerStatus`: uptime and transition count

**Item**: `P4`, model (`BgpPeerStatus`, released, read-only).

**Need**: `BgpWhiteBox.reset_session` cannot be confirmed: a session that returns fast
reads `ESTABLISHED` before and after (`GAPS.md`, 2026-10-06).

**Proposed design**: two defaulted fields after `prefixes_received`:
```python
uptime_seconds: int | None = None            # time in the current state
established_transitions: int | None = None   # times the session reached or left established
```

`established_transitions` is the family's own count, as the family counts it: a test
asserts that it moved, never on its value. Each is `None` where the family publishes none.

**Mechanism**: defaulted field
A read-only record: released drivers compile unchanged.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`.
Uptime is published on 8 of 8 families, a count on 6.

**Affected**: every archetype that composes `Bgp` (the router, the SD-WAN appliance and
twin, `L3SwitchRouted`). No driver must change.

**Neutrality evidence**: IOS-XE, FortiOS and OneOS6 print "up for" and "Connections
established N; dropped N" per neighbour; VRP "Up for" and "BGP Peer Up count"; Junos OS
`Flaps` and `Last Up/Dwn`; SR OS `Up/Down` and `Num of Flaps`. Partly: Comware 7 (`Up/Down`,
no counter) and RouterOS (session `uptime`, no counter).

**Verification**: read-only fields. They are the observation that confirms the
`reset_session` lever: an uptime lower than the time since the call, or a count that moved.

### P5 — capability protocol `NetworkProbe`: ping size, source and don't-fragment

**Item**: `P5`, capability protocol (`NetworkProbe.icmp_can_reach`, released).

**Need**: A test pings from the router with a chosen packet size and source, and proves
that a full-size packet passes without fragmentation. The member takes none of the three.

**Proposed design**:
```python
def icmp_can_reach(
    self, host: str, count: int = 1, timeout: int = 5, *,
    size: int | None = None,        # the IP packet length in bytes, header included
    source: str | None = None,      # an interface name, or an address the device holds
    dont_fragment: bool = False,
) -> bool: ...
```

`size` has one meaning, the length of the IP packet; a driver converts it to the form its
plane takes, and `None` is the family's default. A family that cannot set one of the three
refuses that value per value: a `size` it cannot convert exactly, a `source` given as an
interface where it takes an address only, `dont_fragment=True` where it has no such option.

**Mechanism**: extend
Defaulted keyword-only inputs on a released member; existing calls are unchanged. A new
member with a result record would break `isinstance` for every released driver.

**Placement**: promote (maintainer change) — `testprotocols.network_probe`. Documented on
6 of 8 families, partly on 2.

**Affected**: `ManagedRouterDevice`, and four released archetypes (LAN client, measurement
client, WAN server, CPE). *Breaking for driver authors*: a released driver still passes
`isinstance`, but a call that passes a new keyword to it raises `TypeError`. Migration: add
the three keywords and, where they are not implemented, refuse a non-default value:

```python
if size is not None or source is not None or dont_fragment:
    raise NotSupportedError("ping size, source or don't-fragment")
```

`testoperations.waiting.await_reachability` passes none of the three and is unchanged.

**Neutrality evidence**: IOS-XE `ping … size <n> df-bit source <address | interface>` (size
is the whole datagram, inferred from the vendor's own trace); VRP and Comware 7 `ping -s
<payload> -a <source> -f`; Junos OS `ping size <payload> do-not-fragment source`; SR OS
`ping size … source-address … do-not-fragment` (the size is stated two ways in the
reference); OneOS6 `ping <target> [<source-address>] -f size <IP bytes>` (source is an
address only). Partly: FortiOS, options set as session state before `execute ping`, size is
the payload (inferred); RouterOS, `size` is the IP packet (inferred), API names inferred.

**Verification**: the member writes nothing; its result is the observation.

### P6 — model `RoutedInterface.secondary_addresses`

**Item**: `P6`, model (`RoutedInterface`, released).

**Need**: A test configures further addresses on a routed interface. The record holds one.

**Proposed design**: one defaulted field after `mtu`:
```python
secondary_addresses: tuple[str, ...] = ()   # each "address/prefix-length"
```

`ip_address` and `subnet` stay the primary. A write (`RoutedInterfaces.set_interface`)
replaces the set; the read reports it in no particular order. A family or interface kind
that cannot hold one refuses a non-empty tuple per value. On a family whose addresses are
equal rows with no primary flag, the driver's existing rule for the primary decides.

**Mechanism**: defaulted field
The path `mtu` took.

**Placement**: promote (maintainer change) — `testprotocols.models.switch_routing`. The
write is documented on 8 of 8 families.

**Affected**: `ManagedRouterDevice` and `L3Switch` (released). No released driver must
change; as for every defaulted field, a driver not yet updated ignores a non-empty value.

**Neutrality evidence**: IOS-XE `ip address <a> <m> secondary`; Junos OS several equal
`address` statements with `primary` / `preferred` markers; SR OS secondary addresses with
an `Address Type` in the detail read; Comware 7 `ip address … sub` (`display ip interface`
prints `Primary` or `Sub`); FortiOS `config secondaryip`; RouterOS one equal row per
address. Partly: VRP (`… sub`) and OneOS6 (`… secondary`), read from the configuration only.

**Verification**: `get_interface` and `list_interfaces` are the paired reads.

### P7 — model `StaticRoute.vrf`

**Item**: `P7`, model (`StaticRoute`, released).

**Need**: A test adds and removes a static route in a routing instance. The read side is
served (`RouteEntry.vrf`); the write record has no instance.

**Proposed design**: one defaulted field after `next_hop`:
```python
vrf: str | None = None   # the routing instance; None = the default table
```

The vocabulary is that of `RouteEntry.vrf`. The instance must exist: this member does not
create it. A family that cannot write a route into an instance refuses a non-`None` value
per value. `name` stays the one handle across instances, so `remove_static_route(name)` is
unchanged, and `list_static_routes` returns the routes of every instance, each tagged.

**Mechanism**: defaulted field
The field `GAPS.md` (2026-06-14, `Vrf`) pre-designed, on this one record only.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`.
Documented on 8 of 8.

**Affected**: every archetype that composes `StaticRoutes` (the router, the appliance and
twin, `L3Switch`). No released driver must change.

**Neutrality evidence**: IOS-XE `ip route vrf <v> …`; VRP and Comware 7 `ip route-static
vpn-instance <v> …`; Junos OS `routing-instances <n> routing-options static`; SR OS static
routes under a routed service; FortiOS `config router static` with `set vrf <0-63>` (the
instance is a number, carried as text); RouterOS `/ip route` with `routing-table=<vrf>`;
OneOS6 `ip route [vrf <name>] …`.

**Verification**: `list_static_routes` is the paired read; `RoutingRead` shows the route
installed in the instance.

### P8 — capability protocol `GatewayRedundancy`: group status read

**Item**: `P8`, capability protocol (`GatewayRedundancy`, released) and model.

**Need**: A test asserts that first-hop redundancy converges when the active member
fails, so it reads which member is active. `RedundancyGroup.role` is the configured side.

**Proposed design**:
```python
class RedundancyState(StrEnum):
    ACTIVE = "active"        # this member answers for the virtual address
    STANDBY = "standby"      # it backs the active member up
    INIT = "init"            # the group is not running here yet (starting, interface down)
    UNKNOWN = "unknown"

@dataclass(frozen=True)
class RedundancyGroupStatus:
    state: RedundancyState
    active_address: str | None    # the address of the member that is active now
    priority: int | None          # the priority in use on this member
    preempt: bool | None

def get_group_status(self, group_id: int) -> RedundancyGroupStatus: ...
```

Keyed as `get_group`; `KeyError` if the group is absent. Each optional field is `None`
where the family does not print it. No forced-failover member: a test forces a failover
with existing writes (`set_group` with the roles changed, or the group's interface set
administratively down). A state field on `RedundancyGroup` was rejected: that record is
the argument of `set_group`, and the field would need a rule that a write ignores it.

**Mechanism**: extend
A new mandatory member with its own read record, as `BgpConfig` beside `BgpPeerStatus`.

**Placement**: promote (maintainer change) — `testprotocols.gateway_redundancy`,
`testprotocols.models.switch_routing`, core. Documented on 6 of 8, partly on 2.

**Affected**: `ManagedRouterDevice` and `L3Switch` (released). *Breaking for driver
authors*: a released switch driver adds the member or the stub
`raise NotSupportedError("redundancy group status")`.

**Neutrality evidence**: IOS-XE `show standby`, `show vrrp brief`, `show vrrp detail`
(three state vocabularies); VRP `display vrrp` (Master, Backup or Initialize, master IP,
running priority, preempt); Junos OS `show vrrp detail`; SR OS `show router vrrp instance`;
Comware 7 `display vrrp verbose`; OneOS6 `show vrrp interface <if>`. Partly: FortiOS `get
router info vrrp` and RouterOS `/interface vrrp` print state, priority and preemption but
no current master. A forced-switchover command is documented on one family only.

**Verification**: a read-only member, and the read that shows a failover took place.

### P9 — capability protocol `TrafficShaping`: per-class counters

**Item**: `P9`, capability protocol (`TrafficShaping`, released) and model.

**Need**: A test asserts that traffic classes received their configured treatment under
load: the priority class matched traffic and dropped none, the limited class dropped
some. Every `TrafficShaping` read returns configuration.

**Proposed design**:
```python
@dataclass(frozen=True)
class ClassCounters:
    class_name: str                 # ShapingRule.name, as get_shaping_rules reports it
    direction: AclDirection         # INGRESS or EGRESS on the uplink
    matched_packets: int | None
    matched_bytes: int | None
    dropped_packets: int | None
    dropped_bytes: int | None

def get_class_counters(self, uplink: str) -> list[ClassCounters]: ...
```

One record per class and direction the family counts. A counter the family does not
publish is `None`. A family that counts per queue reports the queue's counters under the
class the queue serves, and its driver states that. No clear member: a test reads twice
and subtracts. A family with no per-class counter refuses the member.

**Mechanism**: extend
The design placed this as a white-box raw dump; a typed read, for the reason under P2.

**Placement**: promote (maintainer change) — `testprotocols.traffic_shaping`, core.
Documented on 5 of 8, all three trigger families among them; partly on 3.

**Affected**: `ManagedRouterDevice` and `SdwanApplianceDevice` (released). *Breaking for
driver authors*: a released appliance driver adds the member or the stub
`raise NotSupportedError("per-class counters")`; the appliance families are expected to
refuse.

**Neutrality evidence**: IOS-XE `show policy-map interface` (per direction and class:
packets, bytes, queue drops in packets, policer counts); VRP `display traffic policy
statistics interface … verbose classifier-base` (matched, passed, dropped; needs `statistic
enable` on the policy); Junos OS `show interfaces queue` (per egress queue); RouterOS
`queue tree print stats` (drops in packets); OneOS6 `show policy-interface [input |
output]`. Partly: SR OS (per queue, no match counter); Comware 7 (`Matched` only, drops
where the class polices); FortiOS (per class id, egress only, no match counter).

**Verification**: a read-only member.

### P10 — WhiteBox extension `SiteToSiteVpnWhiteBox.reset_tunnel`, and `VpnPeerStatus.uptime_seconds`

**Item**: `P10`, WhiteBox extension (of `SiteToSiteVpn`, released) and model.

**Need**: A test resets an overlay tunnel and asserts that it comes back. The peer read
exists; no reset does, and a tunnel that returns fast reads `REACHABLE` before and after.

**Proposed design**:
```python
@runtime_checkable
class SiteToSiteVpnWhiteBox(SiteToSiteVpn, Protocol):
    def reset_tunnel(self, peer: str) -> None: ...
```

and one defaulted field on `VpnPeerStatus`, after `uplink`:

```python
uptime_seconds: int | None = None   # time the tunnel to this peer has been up
```

`reset_tunnel` tears down the tunnel to *peer* (its name as `get_vpn_peers` reports it);
it re-establishes on its own. `KeyError` if *peer* is not a known peer. A family that can
only reset every peer at once refuses the member. `uptime_seconds` is `None` where the
family prints no uptime; a driver never computes one from a remaining lifetime. The name
is not the design's `clear_security_associations`: on three families the peer object is
not a security association.

**Mechanism**: white-box
A lever no cloud-managed appliance publishes, as `BgpWhiteBox.reset_session`. The uptime
is a defaulted field (rung 3).

**Placement**: promote (maintainer change) — `testprotocols.site_to_site_vpn`,
`LEVELS.md`. A per-peer reset is documented on 7 of 8; an uptime or age on 4.

**Affected**: no driver must change. Router drivers with a per-peer reset satisfy the
extension; appliance drivers satisfy the base alone.

**Neutrality evidence**: IOS-XE `clear crypto sa peer <ip>` (the read prints remaining key
lifetime, not uptime); VRP `reset ipsec sa remote`, then `reset ike sa` ("Holding time");
Junos OS `clear security ike security-associations <peer>` (remaining lifetime); SR OS
`clear ipsec tunnel <name>` (an absolute "Established" time); Comware 7 `reset ipsec sa
remote <ip>` (remaining duration); FortiOS `diagnose vpn ike gateway clear name <name>`
("created: n s ago"); OneOS6 `clear crypto sa remote <address>` ("Life/Active Time").
Partly: RouterOS, whose clears act on all peers; its `active-peers` read prints `uptime`.

**Verification**: `reset_tunnel` is a lever. The observation is `get_vpn_peers`: the
peer's `uptime_seconds` restarts, or, where the family prints none, its state leaves
`REACHABLE` and returns.

### P11 — capability protocol `OperatorLogin.set_command_authorization`: one docstring sentence

**Item**: `P11`, capability protocol (`OperatorLogin`, unreleased). No member, no
parameter.

**Need**: The request asks for authorisation levels under central authorisation. There the
level an operator holds is the server's answer; the router is told where to ask, which the
member does. The contract does not say which operators the order covers, and the reference
drivers differ: some write it for the top privilege level only.

**Proposed design**: one sentence in the docstring:

> The order applies to operators of every privilege level the family authorises
> separately; the member sets where commands are authorised, never which level, class or
> profile an operator holds.

A level parameter was rejected: a number means something on about half the families and is
a class, profile or group on the others.

**Mechanism**: driver-only
The reference drivers that cover one level align to the sentence.

**Placement**: promote (maintainer change) — `testprotocols.operator_login`.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: numeric levels with per-level command authorisation on IOS-XE,
VRP, Comware 7 (as level roles) and OneOS6; login classes on Junos OS; named profiles on
SR OS and FortiOS; policy groups on RouterOS. FortiOS and RouterOS document no per-command
authorisation.

**Verification**: `get_command_authorization` is the paired read; the effect is observed
by logging in from the test host as operators of different levels.

### P12 — capability protocol `ReachabilityProbe`

**Item**: `P12`, capability protocol (new), core.

**Need**: A test configures a probe that the router keeps running, and reads its state.
`NetworkProbe` is one-shot.

**Proposed design**:
```python
@dataclass(frozen=True)
class ProbeConfig:
    name: str
    target: str                    # an IP address; ICMP echo only
    source: str | None = None      # an interface name or an address the device holds
    interval_s: int = 60
    timeout_ms: int | None = None  # None = the family's default
    vrf: str | None = None         # the routing instance; None = the default table

@dataclass(frozen=True)
class ProbeState:
    reachable: bool | None         # None = no result yet
    rtt_ms: float | None
    loss_percent: float | None
    last_change: datetime | None   # when reachable last changed; timezone-aware

@runtime_checkable
class ReachabilityProbe(Protocol):
    def set_probe(self, probe: ProbeConfig) -> None: ...
    def get_probe(self, name: str) -> ProbeConfig: ...
    def list_probes(self) -> list[ProbeConfig]: ...
    def remove_probe(self, name: str) -> None: ...
    def get_probe_state(self, name: str) -> ProbeState: ...
```

`set_probe` creates or replaces the probe `probe.name` and leaves it running until
removed; the other three keyed members raise `KeyError` for an unknown name. A value the
family cannot hold is refused per value; a state field it does not publish is `None`.
**No route or track binding** in this release: it differs on every family. A probe changes
no forwarding, and the decision it would drive is observed through `RoutingRead`. The
state does not reuse `PathMetrics`, as the design note proposed: its `jitter_ms` and
`link_name` are required, and an echo probe has neither.

**Mechanism**: new capability
No protocol owns a configured probe; the design rules it a sea-level capability (section 7).

**Placement**: promote (maintainer change) — `testprotocols.reachability_probe`;
`ManagedRouterDevice.probes`, core. Documented on 8 of 8.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: IOS-XE `ip sla <n>` with `icmp-echo` and a schedule (numbered;
state and last change print on a tracked object); VRP `nqa test-instance <admin> <name>`,
`display nqa results`; Junos OS `services rpm probe <owner> test <name>`; SR OS a named,
continuous test, `show saa`; Comware 7 `nqa entry <admin> <tag>` (state on a track entry);
FortiOS `config system link-monitor` with route updates disabled; RouterOS `/tool/netwatch`
(`status`, `since`); OneOS6 `rtr session <id>` with a schedule (no loss ratio; a scheduled
probe cannot be edited).

**Verification**: `get_probe` and `list_probes` are the paired reads of `set_probe` and
`remove_probe`. `get_probe_state` is operational.

### P13 — capability protocol `FlowExport`

**Item**: `P13`, capability protocol (new), core.

**Need**: A test configures the export of flow records to a collector.

**Proposed design**:
```python
class FlowExportProtocol(StrEnum):
    NETFLOW_V5 = "netflow_v5"; NETFLOW_V9 = "netflow_v9"; IPFIX = "ipfix"; SFLOW = "sflow"

@dataclass(frozen=True)
class FlowExportConfig:
    collector_address: str
    collector_port: int                  # required: the class has no single standard port
    protocol: FlowExportProtocol
    interfaces: tuple[str, ...]          # the interfaces whose traffic is exported
    source: str | None = None            # the interface or address export packets leave from
    sampling_rate: int | None = None     # one packet in N; None = the family's default

@runtime_checkable
class FlowExport(Protocol):
    def set_flow_export(self, config: FlowExportConfig | None) -> None: ...
    def get_flow_export(self) -> FlowExportConfig | None: ...
```

One collector. `set_flow_export(None)` removes the export, and the read is `None` when
none is configured. A family refuses per value a protocol it does not export, a sampling
rate it cannot set, and a subset of interfaces where it exports for all. The protocol is a
field, where the design note called it a driver detail: the test decodes what it
captures, and the families export different versions. No flow-cache read.

**Mechanism**: new capability
No protocol owns flow export. `SyslogConfig` is the neighbouring shape, not a home.

**Placement**: promote (maintainer change) — `testprotocols.flow_export`;
`ManagedRouterDevice.flow_export`, core. Documented on 6 of 8, partly on 2.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: IOS-XE record, exporter, monitor and sampler objects, bound per
interface and direction; VRP one global export configuration (versions 5, 9, 10), enabled
per interface and direction; SR OS a collector with version and template set, per-interface
sampling; Comware 7 one global collector, version 5 or 9; FortiOS `config system netflow`,
one collector, no sampling rate and no version selector, sFlow likewise; RouterOS `/ip
traffic-flow` with targets (versions 1, 5, 9, IPFIX) and a global interface list. Partly:
Junos OS (the recipe differs per platform line); OneOS6 (version 9 only, no sampling).

**Verification**: `get_flow_export` is the paired read. The export itself is asserted by a
capture toward the collector address; the harness needs no collector.

### P14 — capability protocol `PortLink`

**Item**: `P14`, capability protocol (new), core.

**Need**: A test sets the speed, duplex and negotiation of a physical port, to prove that
link negotiation follows what the neighbour offers. `PortStatus` reads the result; nothing
writes the setting.

**Proposed design**:
```python
@dataclass(frozen=True)
class PortLinkConfig:
    auto_negotiate: bool
    speed_mbps: int | None = None    # None = not restricted
    duplex: Duplex | None = None     # FULL or HALF; None = not restricted

@runtime_checkable
class PortLink(Protocol):
    def set_port_link(self, port: str, config: PortLinkConfig) -> None: ...
    def get_port_link(self, port: str) -> PortLinkConfig: ...
```

*port* is a port name as `PortStatus` lists it; `KeyError` if absent. With
`auto_negotiate=True`, both values `None` negotiates freely and a set value is the only one
advertised. `auto_negotiate=False` forces the port to the speed and duplex given; both are
then required (`ValueError`). `Duplex.AUTO` is not a value of this record (`ValueError`).
`get_port_link` returns the configured setting; the negotiated result stays on
`PortStatus`. A speed the port cannot run, or a combination the family cannot express, is
refused per value.

**Mechanism**: new capability
No composed protocol owns a port's link settings. Two defaulted fields on `RoutedInterface`
(rung 3) fit the wrong object: where an address sits on a logical unit, speed belongs to
the physical port beneath several units. A member on `PortStatus` breaks released drivers.

**Placement**: promote (maintainer change) — `testprotocols.port_link`;
`ManagedRouterDevice.port_link`, core. Documented on 6 of 8, partly on 2.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: VRP forced `speed` / `duplex` under `undo negotiation auto`,
advertised `auto speed` / `auto duplex`; Junos OS `speed`, `link-mode`, `gigether-options
(no-)auto-negotiation`; SR OS port speed, duplex and auto-negotiate, with configured and
operational values in `show port`; Comware 7 `speed`, `duplex`; RouterOS
`auto-negotiation=no speed=<link mode>` and an `advertise` list; OneOS6 `speed`, `duplex`.
Partly: IOS-XE (`speed`, `duplex`, `[no] negotiation auto`; the read sample is from a
neighbouring release); FortiOS (one combined `set speed auto | 10full | …`).

**Verification**: `get_port_link` is the paired read; `PortStatus` on both ends of the
link shows the negotiated outcome.

### P15 — capability protocol `ControlPlaneProtection`

**Item**: `P15`, capability protocol (new), core. Read only.

**Need**: A test aims traffic at the device itself, asserts that it stays manageable
(`DeviceHealth`), and reads the device's own control-plane counters.

**Proposed design**:
```python
@dataclass(frozen=True)
class ControlPlaneClassCounters:
    class_name: str                # the family's own class, protocol or policer name
    passed_packets: int | None
    dropped_packets: int | None

@runtime_checkable
class ControlPlaneProtection(Protocol):
    def get_control_plane_counters(self) -> list[ControlPlaneClassCounters]: ...
```

`class_name` is the device's own word, an open value: the classes are fixed packet types
on some families and user-defined on others. A counter the family does not publish is
`None`; a family with no control-plane counter refuses the member. **No write**: the
families protect the control plane by five different mechanisms with no shared shape, and
the limit is provisioned on the test bed.

**Mechanism**: new capability
No protocol owns it. `AccessLists` with a `ManagementBinding` filters traffic to the device
and has no rate and no counter.

**Placement**: promote (maintainer change) — `testprotocols.control_plane_protection`;
`ManagedRouterDevice.control_plane`, core. Counters are documented on 6 of 8, all three
trigger families among them.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: IOS-XE a QoS policy on `control-plane`, `show policy-map
control-plane`; VRP `display cpu-defend statistics` (packet type, pass, drop); Junos OS a
loopback filter with policers, and per-protocol `show ddos-protection protocols statistics`
(platform-dependent); SR OS the control-processor filter (dropped, forwarded per entry);
Comware 7 `display qos policy control-plane` (green and red packets per class); OneOS6
`show ddos-protection cpu-policer statistics`. Partly: FortiOS (a local-in filter and
anomaly thresholds, no drop counter per class); RouterOS (firewall `input` rules with rate
matchers, packets per rule).

**Verification**: a read-only member.

### P16 — capability protocol `ManagementServices`

**Item**: `P16`, capability protocol (new), core.

**Need**: A test reads which management services the device runs and disables unused ones.

**Proposed design**:
```python
class ManagementService(StrEnum):    # the existing unreleased enum; FTP and TFTP are new
    SSH = "ssh"; TELNET = "telnet"; HTTP = "http"; HTTPS = "https"
    NETCONF = "netconf"; RESTCONF = "restconf"; SNMP = "snmp"
    FTP = "ftp"; TFTP = "tftp"

@dataclass(frozen=True)
class ManagementServiceState:
    service: ManagementService
    enabled: bool

@runtime_checkable
class ManagementServices(Protocol):
    def list_services(self) -> list[ManagementServiceState]: ...
    def set_service_enabled(self, service: ManagementService, enabled: bool) -> None: ...
```

`list_services` lists the services the family has; a service it lacks is absent, and
`set_service_enabled` refuses it per value. A driver refuses, before any write, to disable
the service its own session uses. Out: password hashing, banners, timeouts and stored
secrets, which stay verified from the test host. This is not the `ManagementAccess` bundle
the design declined: one concern, a service on or off.

**Mechanism**: new capability
No protocol owns a service's enabled state. `AccessLists` filters a service; it does not
turn one off.

**Placement**: promote (maintainer change) — `testprotocols.management_services`;
`ManagedRouterDevice.management_services`, core. Documented on 2 of 8, partly on 6: every
family documents per-service switches, and most have no single read of all services.

**Affected**: `ManagedRouterDevice` only; unreleased. `ManagementService` is also the key
of `ManagementBinding`; a family with no filter slot for `FTP` or `TFTP` refuses that
binding per value, as for any service today.

**Neutrality evidence**: Junos OS `system services` statements, present or absent; SR OS
`show system security management` (no web or TFTP service). Partly: IOS-XE (per-service
lines; remote login is a per-line transport value; SNMP is on from its first configuration
line); VRP (one status read per service; NETCONF enabling not found); Comware 7
(per-service reads, none for Telnet); FortiOS (services are allowed per interface, with no
global switch); RouterOS (`/ip service print` with a disabled flag; SNMP apart); OneOS6
(per-service switches; Telnet cannot be re-enabled without a reboot).

**Verification**: `list_services` is the paired read; a port scan from the test host shows
the effect.

### P17 — capability protocol `SnmpAgent`

**Item**: `P17`, capability protocol (new), core.

**Need**: A test configures the device's SNMP access and asserts that monitoring reads are
answered only from the permitted sources.

**Proposed design**:
```python
class SnmpAccess(StrEnum):
    READ_ONLY = "read_only"; READ_WRITE = "read_write"

class SnmpAuthProtocol(StrEnum):
    MD5 = "md5"; SHA1 = "sha1"; SHA224 = "sha224"
    SHA256 = "sha256"; SHA384 = "sha384"; SHA512 = "sha512"

class SnmpPrivProtocol(StrEnum):
    DES = "des"; AES128 = "aes128"; AES192 = "aes192"; AES256 = "aes256"

@dataclass(frozen=True)
class SnmpCommunity:
    name: str                                 # the community string
    access: SnmpAccess
    allowed_sources: tuple[str, ...] = ()     # CIDRs that may use it; () = any source

@dataclass(frozen=True)
class SnmpUser:
    name: str
    auth_protocol: SnmpAuthProtocol
    auth_secret: str | None                   # required on a write; None on every read
    priv_protocol: SnmpPrivProtocol | None    # None = no privacy
    priv_secret: str | None                   # required with privacy on a write; None on every read
    access: SnmpAccess

@runtime_checkable
class SnmpAgent(Protocol):
    def set_communities(self, communities: list[SnmpCommunity]) -> None: ...
    def get_communities(self) -> list[SnmpCommunity]: ...
    def set_users(self, users: list[SnmpUser]) -> None: ...
    def get_users(self) -> list[SnmpUser]: ...
```

Each write replaces its list. Reads report in no particular order and never return a
secret, as `PppoeCredentials` reads. An algorithm, an access level or a source list the
family cannot hold is refused per value.

**The source restriction lives on the community.** The design carried it on the
`management` binding of `AccessLists` and rejected a per-service prefix list. The evidence
reopens that: on most families the restriction attaches to the community, and three router
reference drivers refuse the `management` binding for SNMP for that reason. They keep
refusing it. A family with both an agent-wide filter and a per-community one keeps both,
and neither member writes the other's object.

**Mechanism**: new capability
No protocol owns the agent's configuration; `SnmpClient` is the test-side reader.

**Placement**: promote (maintainer change) — `testprotocols.snmp_agent`;
`ManagedRouterDevice.snmp_agent`, core. Documented on 8 of 8.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: IOS-XE `snmp-server community <string> [ro | rw] [<acl>]` and
`snmp-server user … v3 auth … priv …` (access through a group); VRP `snmp-agent community`
and `usm-user v3`, an ACL on each (the community reads back as cipher text only); Junos OS
`snmp community` with `clients` and `authorization`, `v3 usm` and `vacm`; SR OS a community
with an access level and a source access list (the string is an encrypted leaf); Comware 7
`snmp-agent community {read | write} … acl`, `usm-user v3`; FortiOS `system snmp community`
with `hosts`, `system snmp user` (no read-only or read-write field); RouterOS `/snmp
community` with `address` and read and write access (a v3 user is a community row with a
security level); OneOS6 `snmp set-read-community` / `set-write-community` with an ACL,
`snmp user … v3`.

**Verification**: `get_communities` and `get_users` are the paired reads. The source
restriction is asserted from the test hosts with `SnmpClient`, which speaks version 2c: a
v3 user's secrets have no test-side check today (see "Open for the maintainer").

### P18 — capability protocol `CellularWan`, on the tier `CellularRouterDevice`

**Item**: `P18`, capability protocol (new) and archetype extension (optional tier). Read
only.

**Need**: A test reads the radio and subscription state of a cellular backup link:
signal, operator, technology, access-point name, session.

**Proposed design**:
```python
class CellularTechnology(StrEnum):
    GSM = "gsm"; UMTS = "umts"; LTE = "lte"; NR = "nr"

@dataclass(frozen=True)
class CellularState:
    registered: bool | None
    operator: str | None
    technology: CellularTechnology | None
    rssi_dbm: float | None
    rsrp_dbm: float | None
    rsrq_db: float | None
    sinr_db: float | None
    apn: str | None
    ip_address: str | None
    session_up: bool | None

@runtime_checkable
class CellularWan(Protocol):
    def get_cellular_state(self, interface: str) -> CellularState: ...

@runtime_checkable
class CellularRouterDevice(ManagedRouterDevice, Protocol):
    cellular_wan: CellularWan
```

*interface* is the cellular interface's name; `KeyError` if absent. Every field is `None`
where the family, or the technology in use, reports none. No write: disabling the
interface is `RoutedInterfaces.set_interface`. The tier is not registered: a test pins
against it with `isinstance`, as the CPE gateway tiers.

**Mechanism**: new capability
No protocol carries a cellular link.

**Placement**: promote (maintainer change) — `testprotocols.cellular_wan`,
`testprotocols.devices.router`; optional tier. Documented on 7 of 8, which meets the tier
bar (`docs/archetypes/README.md`, "The evidence bar"); the eighth family's driver does not
satisfy the tier.

**Affected**: none; new.

**Neutrality evidence**: IOS-XE `show cellular <unit> network | radio | profile |
connection` (platform-scoped); VRP `display cellular <n> all` (modem and SIM status,
operator, RSSI, RSRP, RSRQ, SINR, APN, session status); Junos OS `show modem wireless
network` (platform-scoped); Comware 7 `display cellular <n>`; FortiOS the modem status API
reply (model-limited); RouterOS `/interface lte monitor` (`status`, `current-operator`,
`data-class`, signal figures); OneOS6 `show cellular-radio network | context | profiles`.
Not supported: SR OS, on the reviewed product lines.

**Verification**: a read-only member.

### P19 — capability protocol `DslWan`, on the tier `DslRouterDevice`

**Item**: `P19`, capability protocol (new) and archetype extension (optional tier). Read
only.

**Need**: A test asserts that loss and restoration of an xDSL access line is detected: the
line lost synchronisation and regained it, at a rate.

**Proposed design**:
```python
class DslLineStatus(StrEnum):
    UP = "up"; TRAINING = "training"; DOWN = "down"; UNKNOWN = "unknown"

@dataclass(frozen=True)
class DslLineState:
    state: DslLineStatus                # UP = synchronised, carrying data
    mode: str | None                    # the trained standard, in the family's own word
    downstream_kbps: int | None
    upstream_kbps: int | None
    snr_margin_down_db: float | None
    snr_margin_up_db: float | None

@runtime_checkable
class DslWan(Protocol):
    def get_dsl_state(self, interface: str) -> DslLineState: ...

@runtime_checkable
class DslRouterDevice(ManagedRouterDevice, Protocol):
    dsl_wan: DslWan
```

*interface* is the DSL line's name as the family names it; `KeyError` if absent. `mode` is
an open value. Every optional field is `None` where the family does not print it, and the
rates are `None` unless the line is up. Thin on purpose: the evidence is thin. Not
registered, as P18. DSL fields on `PortStatusEntry` were rejected: on that released record
they would be meaningless for every Ethernet port.

**Mechanism**: new capability
No protocol carries a DSL line.

**Placement**: promote (maintainer change) — `testprotocols.dsl_wan`,
`testprotocols.devices.router`; optional tier. Documented on 2 of 8 and partly on 4: a
line-state read with rates on 6, which meets the tier bar by count and by no margin.

**Affected**: none; new.

**Neutrality evidence**: IOS-XE `show controller vdsl` (modem status, trained mode, noise
margin, speed; platform-scoped; the line is a controller, not an interface); VRP `display
dsl interface` (training status, mode, rates, SNR margin). Partly: Junos OS (an ADSL status
block in the interface read; VDSL2 fields not found); Comware 7 (`display dsl status
interface atm`; ADSL and SHDSL modules only); FortiOS (the mode write on DSL models; the
status read is listed with no vendor-printed output); OneOS6 (`show vdsl`, `show adsl`; the
training-state spelling is not printed). Not supported: SR OS. Not found: RouterOS.

**Verification**: a read-only member.

### P20 — capability protocol `WanSession`, split from `WanConnection`, on the tier `PppRouterDevice`

**Item**: `P20`, capability protocol (split of the unreleased `WanConnection`) and
archetype extension (optional tier).

**Need**: A test reads the state of the router's upstream PPP or PPPoE session and resets
it. The design planned a new `PppSession`. Since then the CPE gateway's `WanConnection`
landed, unreleased, with exactly that read and that lever.

**Proposed design**:
```python
@runtime_checkable
class WanSession(Protocol):
    def get_wan_state(self, name: str) -> WanConnectionState: ...
    def reset_session(self, name: str) -> None: ...

@runtime_checkable
class WanConnection(WanSession, Protocol):    # the gateway keeps composing this
    def set_wan_connection(self, config: WanConnectionConfig) -> None: ...
    def get_wan_connection(self, name: str) -> WanConnectionConfig: ...
    def list_wan_connections(self) -> list[WanConnectionConfig]: ...

@runtime_checkable
class PppRouterDevice(ManagedRouterDevice, Protocol):
    wan_session: WanSession
```

The two members move to `WanSession` with signatures and records unchanged, and
`WanConnection` inherits them, so the gateway and its drivers change nothing. On a router,
*name* is the PPP-negotiated interface as `RoutedInterfaces` lists it. A router fills what
`WanConnectionState` it has: a printed status is mapped onto `WanStatus`, and an address,
resolver list or uptime it does not print is `None` or empty. A family with no session
reset refuses `reset_session`. No session configuration on the router. Not registered, as
P18.

**Mechanism**: new capability
A split of an unreleased protocol: free now, a deprecation after 0.14.0. Composing
`WanConnection` whole would encode its `DHCP` and `STATIC` modes a second time beside
`RoutedInterfaces` and `DhcpClient`; a separate `PppSession` would be a second
`reset_session` and status vocabulary in one release.

**Placement**: promote (maintainer change) — `testprotocols.wan_session`,
`testprotocols.wan_connection`, `testprotocols.devices.router`; optional tier; a
`SPLITS.md` entry. A session state read is documented in some form on 8 of 8, a reset on 5.

**Affected**: `CpeGatewayDevice` (unreleased): no driver change; its unreleased changelog
row is amended and its design gets a dated delta.

**Neutrality evidence**: IOS-XE `show pppoe session` (session id, state; no reset command
found); Junos OS `show pppoe interfaces` (state, session id, uptime), `request pppoe
disconnect` / `connect`; Comware 7 `display pppoe-client session summary`, `reset
pppoe-client` (no address or uptime in the session read); RouterOS `/interface pppoe-client
monitor` (`status`, `uptime`, addresses; no redial command printed). Partly: VRP (session
summary and `reset pppoe-client`; no uptime); SR OS (a client only inside the virtual
residential gateway); FortiOS (PPPoE as an interface mode, `execute interface
pppoe-reconnect`; no session read); OneOS6 (`show pppoe interface status`, `clear
interface dialer <n>`; no negotiated-address or uptime read found).

**Verification**: `reset_session` is a lever, confirmed as today by `get_wan_state`
showing the status leave `CONNECTED` and return.

## Out of scope

- a route or track binding of a probe (P12);
- a write of a control-plane limit (P15);
- a clear of the NAT table or of any counter (P2, P9, P15);
- password, banner, timeout and stored-secret posture (P16);
- a flow-cache read (P13);
- the IPv6 form of any item above;
- cellular and DSL writes (P18, P19), and PPP session configuration on a router (P20);
- any `testoperations` operation: the waits and sequences named under Verification are
  candidates for a separate review.

Each gets, or keeps, a `GAPS.md` pointer naming this proposal.

## Open for the maintainer

The shapes above are defaults chosen from the evidence. The maintainer is asked to
confirm each point below, or take its alternative.

1. **P1, the home.** Default: on `NatRules`, because the appliance does source NAT too and
   reuse is the point; released appliance drivers add two members or two stubs.
   Alternative: a small separate capability, so that they gain no member.
2. **P2, include at all.** Default: include. Alternative: drop it; a capture on the WAN
   side already proves translation.
3. **P9, sparse records.** Default: accept records that are mostly `None` on the families
   that publish only part of the counters. Alternative: defer the member.
4. **P12, probe plus state.** Default: enough for this release; the decision is observed
   through `RoutingRead`. Alternative: wait for a binding, which has no shared shape yet.
5. **P15, counters only.** Default: acceptable; the limit is provisioned on the test bed.
   Alternative: defer the capability until a write has one meaning.
6. **P16, the scope.** Default: service state read and write; secrets and unsafe defaults
   stay checked from the test host. Alternative: defer until the posture half has a shape.
7. **P17, v3 users.** Default: in. Alternative: communities only, until `SnmpClient` can
   verify a v3 user.
8. **P20, the split.** Default: accept `WanSession`. Alternative: the design's separate
   `PppSession`.

Points the drafter met while checking the decided shapes against the evidence. Each shape
is written as decided; the default here is the drafter's.

9. **P1 and P12, names.** Several families hold no name on a NAT rule, and two key a
   probe by number. Default: for P1 the rule of `StaticRoute.name` (a family with no name
   field accepts only the uplink's name and refuses another per value); for P12 a
   driver-side mapping.
10. **P13, direction.** The record does not say in which direction traffic on
    `interfaces` is accounted, and several families bind per direction. Default: ingress
    on each listed interface.
11. **P14, the combinations** of `auto_negotiate` with the two values are the drafter's
    reading of the decided record.
12. **P17, the enum members and the community read.** The algorithm sets are the standard
    ones (a triple-DES privacy user cannot be expressed). Two families read a community
    back as cipher text only, so `get_communities` cannot return `name` there.
13. **P18 and P19, the enum members** of `CellularTechnology`, and the meaning of
    `DslLineStatus.UP`.

## Release and migration

- **All in 0.14.0**, with the harmonisation changes, before the archetype's first release.
  0.14.0 is already a MINOR release.
- *Breaking for driver authors*: P1 and P2 (`NatRules`), P3 (`Ospf`), P5
  (`NetworkProbe.icmp_can_reach`), P8 (`GatewayRedundancy`), P9 (`TrafficShaping`), each
  with its stub as the migration line. They reach released drivers of the SD-WAN appliance
  (P1, P2, P9), the L3 switch (P3, P8) and the host and CPE archetypes (P5).
- *Added*: P4, P6, P7 (defaulted fields), P10 (the white-box extension and the field), P12
  to P17 (new protocols and records), P18 to P20 (the tier protocols and capabilities).
- Unreleased rows amended in place, never doubled: `ManagedRouterDevice` (six new core
  attributes: `probes`, `flow_export`, `port_link`, `control_plane`,
  `management_services`, `snmp_agent`), `ManagementService` (two members), `WanConnection`
  (extends `WanSession`), `OperatorLogin` (P11's sentence).
- No deprecation and no register row: nothing released is renamed or retyped.
- `GAPS.md` entries closed, each naming its item: 2026-09-28 `ReachabilityProbe` (P12),
  `FlowExport` (P13), interface speed / duplex / auto-negotiation writes (P14), first-hop
  redundancy operational state (P8), `PppSession` with 2026-09-29 `PppRouterDevice` (P20);
  2026-10-06 `BgpPeerStatus` (P4); 2026-12-04 outbound source NAT (P1), OSPF
  neighbour-state read (P3), on-box ping (P5), secondary addresses (P6), per-class shaping
  counters, NAT translation read, tunnel reset (P9, P2, P10).
- `GAPS.md` entries narrowed to what is left out: 2026-09-28 SNMP-agent configuration
  (P17; the interface operational-state half stays), control-plane protection (P15; the
  write), management-plane posture (P16; secrets and defaults), `CellularRouterDevice` and
  `CellularWan` (P18; writes), 2026-09-29 `DslRouterDevice` and 2026-09-28 `DslWan` (P19;
  writes). 2026-06-14 `Vrf` stays open and gains a line naming P7.
- `LEVELS.md` records `SiteToSiteVpnWhiteBox`; the NAT white-box, `TrafficShapingWhiteBox`
  and `GatewayRedundancyWhiteBox` candidates are withdrawn, naming P2, P9 and P8.
- The managed-router design document gets dated deltas, not a rewrite: section 6 (NAT,
  reachability, flow telemetry, the placement table, the SNMP source restriction), section
  7 (the candidates above), section 12 (rows M12, M15, M16, M19, M39 to M41, M43 to M45,
  M47, M50 and M51 move from `tier-staged` to `core` or `tier — <name>`; M45 names
  `WanSession`). The CPE gateway design gets one for P20.
- Reference corpus, before the `feat:` PR merges: the eight router drivers implement or
  refuse every member of P1 to P17, each with its cited source, and the tier members of
  P18 to P20 on the families that have them; the five appliance drivers P1, P2 and P9; the
  seven L3 switch columns P3 and P8. The host drivers P5 reaches are outside the corpus.
  `conformance` runs the corpus pinned to the `feat:` branch.
- `testoperations` 0.14.0, in lockstep, changes nothing for this proposal.

## Reviewer questions

0. **Neutrality.** Vendor and product names appear only in the Neutrality evidence blocks.
   The request is cited as "the approved managed-router request"; nothing of it is quoted.
1. **Recorded decisions.** The proposal amends the managed-router design, and says where:
   deferred rows become core on the request's demand; two white-box raw reads become typed
   reads (P2, P9); `clear_security_associations` becomes `reset_tunnel` (P10); the
   forced-failover candidate is withdrawn (P8); the probe state does not reuse
   `PathMetrics` (P12); the export protocol is a field (P13); the SNMP source restriction
   moves to the community, reopened on the evidence stated there (P17); `PppSession`
   becomes `WanSession` (P20). The tiers are built under the evidence bar as amended on
   2026-10-19.
2. **Vendor and tool neutrality.** The family list is the design's ratified one. Each item
   grades all eight and marks the partly documented and unsupported ones.
3. **Placement ladder.** One item is rung 1 (P11), three rung 3 (P4, P6, P7), one rung 4
   (P10), six rung 5 (P1, P2, P3, P5, P8, P9), nine rung 6 (P12 to P20). Each item above
   rung 2 says why no lower rung fits.
4. **Correct home.** All in `testprotocols`. Waits, sequences and comparisons over time
   are left to `testoperations`.
5. **Overlap with capability protocols.** Checked per item: `NatRules` against the zone
   `masquerade` flag (P1); `ReachabilityProbe` against `NetworkProbe` and `PathMetrics`
   (P12); `PortLink` against `PortStatus`, `SwitchPorts` and `RoutedInterface` (P14);
   `ControlPlaneProtection` and `ManagementServices` against `AccessLists` (P15, P16);
   `SnmpAgent` against the `management` binding (P17); `WanSession` against
   `WanConnection`, `DhcpClient` and `RoutedInterfaces` (P20).
6. **Overlap with operations.** None exists for these members, and none is proposed.
7. **One consumer, and why now.** The consumer is the approved request. The ratified
   family list, the per-family evidence here and the reference corpus substitute for a
   second consumer. Corpus impact: every core item is documented on a majority of the
   eight, and on all three trigger families with these exceptions: P3 is partly documented
   on one trigger family (the output fields), P14 on one (the read sample), P16 on all
   three (no single services read). The tiers: 7 of 8 (P18); 2 documented and 4 partly
   (P19); 8 for the read and 5 for the reset (P20). Why now: after 0.14.0 every addition
   to a router capability is a breaking row for released router drivers, and the
   `WanConnection` split is a deprecation.
8. **Every write verifiable.** Each write has its paired read: `set_outbound_rules` /
   `get_outbound_rules`; `set_probe`, `remove_probe` / `get_probe`, `list_probes`;
   `set_flow_export` / `get_flow_export`; `set_port_link` / `get_port_link`;
   `set_service_enabled` / `list_services`; `set_communities`, `set_users` /
   `get_communities`, `get_users`; the fields of P6 and P7 through the released reads. Two
   levers name their observation: `reset_tunnel` (the peer's uptime or state) and
   `reset_session` (the status). Secrets are write-only by design, as `PppoeCredentials`.
   The list replaces carry the siblings' failure-outcome sentence.
9. **Precise types.** No `Any`, `object`, `dict` or bare tuple record. Closed sets are
   enums. `str` holds open values only: names, addresses, `class_name` (P15), `mode`
   (P19), `operator` (P18). Absence is `X | None`.
10. **Proportionality.** Twenty items in one document because they have one origin (one
    request), one deadline (the archetype's first release) and one argument (free now,
    breaking later); the format batches by originating use case. Each item is small: nine
    protocols of one to five members, no transition code, no text/typed pair. Three enums
    have an `UNKNOWN` member (`OspfNeighborState`, `RedundancyState`, `DslLineStatus`) for
    a printed state outside the set, as `BgpSessionState` has; none has `OTHER` or a
    raw-word companion. The enums over vocabularies that vendors extend (`SnmpAuthProtocol`,
    `SnmpPrivProtocol`, `CellularTechnology`, `FlowExportProtocol`) hold standard values
    only; a reviewer may prefer an honest `str` there.
11. **Method grain.** *Atomic*: the list replaces (P1, P17), and `set_probe` on a family
    that cannot edit a running probe, take several device steps on some families; the
    window is the siblings', stated per family as a `lossy:` line. *Orthogonal*: three
    overlaps are named and kept apart: P1 beside the zone `masquerade` flag; P16's `SNMP`
    beside P17 on the family where the agent is on from its first configuration line;
    P17's `allowed_sources` beside the `management` binding. *Covered*: core items meet
    the core threshold with the exceptions under question 7, tier items the tier bar; a
    family left out refuses. *Orchestration*: no member waits. Configure a probe, wait and
    read; reset and confirm; read counters twice and subtract: each is a sequence for
    `testoperations`.
