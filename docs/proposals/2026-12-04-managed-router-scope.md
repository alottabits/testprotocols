# Proposal: managed-router scope completion

| Field | Value |
| --- | --- |
| Date | 2026-12-04 |
| Use case | `—` (maintainer-originated; the consumer is the approved managed-router request) — serve the needs of that request that the managed-router archetype leaves unserved, before the archetype's first release |
| Round | 2 |
| Status | `accepted with conditions` |

## Summary

The managed-router archetype first ships in 0.14.0. Several needs in its approved request
are unserved on `main`. Some were deferred "until a test needs it", although the request
asks for them. Some were mapped onto members that do not deliver them. This proposal closes
them before the first release, when an addition to the archetype's own capabilities costs no
released driver anything.

The items follow the maintainer's principles of 2026-12-04; no docstring cites this list.

- The approved request is the demand. A need in it waits for no further "first consumer".
  It is private: an item cites it by intent id, as `docs/archetypes/README.md` ("A private
  request") prescribes, and never in its words.
- Small members: a member holds only what a test of the need sets or asserts on, with one
  meaning stated in its own docstring. **This proposal adds no cross-cutting rule.**
- Simple records: plain fields, `X | None` for absence, an enum for a closed set, no
  text/typed pairs, no field that no reviewed family can fill. One exception, by maintainer
  decision 9: `CellularState.nr_standalone` (P18), which no reviewed read fills today.
- A family that lacks a feature refuses the member. A value it cannot hold is refused per
  value (`docs/archetypes/README.md`, "Per-value refusal"), never dropped. A read never
  invents: a field the family does not publish is `None`.

The intents of the approved managed-router request that each item closes:

| Item | Intent | Item | Intent | Item | Intent | Item | Intent |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | I21 | P6 | I20 | P11 | I18 | P16 | I14 |
| P2 | I21 | P7 | I7 | P12 | I25 | P17 | I17 |
| P3 | I8 | P8 | I9 | P13 | I24 | P18 | I22, I23 |
| P4 | I8 | P9 | I12 | P14 | I3 | P19 | none (see P19) |
| P5 | I10, I11 | P10 | I26 | P15 | I15 | P20 | I2 |

P1 to P11 add to existing capabilities, P12 to P17 are new core capabilities of
`ManagedRouterDevice`, P18 to P20 are optional access tiers. Where an addition lands on a
capability a released archetype also composes, **Affected** states the cost.

Evidence is the vendors' published documentation for the eight ratified families of the
managed-router design (`docs/architecture/managed-router-protocol-design.md`, section 1),
graded per family: *documented*, *partly* (the feature is documented, but a read, a field or
an action the shape uses was not found) or *not supported*. The *trigger families* are the
three the design names. New records are frozen dataclasses in a new module
`testprotocols.models.router`, except those placed beside the record they extend; each new
protocol is `@runtime_checkable` and has a module named after it. A read-only item has no
**Verification** paragraph: there is nothing to confirm.

## Items

### P1 — capability protocol `NatRules`: outbound source NAT

**Item**: `P1`, capability protocol (`NatRules`, released as `ApplianceNat`) and model.

**Need**: `NatRules` has no rule for the outbound direction: inside hosts that share one
address of an uplink, with ports rewritten. Its three lists each describe an inbound
mapping. The zone `masquerade` flag of `FirewallZones` gives the outcome on one router
family only.

**Proposed design**:
```python
@dataclass(frozen=True)
class OutboundNatRule:
    uplink: str                             # the WAN interface traffic leaves through; the key
    source_cidrs: tuple[str, ...] = ()      # inside sources translated; () = every inside source
    translated_address: str | None = None   # None = the uplink's own address; else one address

def set_outbound_rules(self, rules: list[OutboundNatRule]) -> None: ...
def get_outbound_rules(self) -> list[OutboundNatRule]: ...
```
One rule per uplink, keyed by `uplink`; `set_outbound_rules` replaces the set, with an
unordered read and the failure-outcome sentence of the three sibling lists. Port overload
always; `translated_address` is a pool of one; no `"any"` uplink. The rule's inside is every
routed interface other than `uplink`. Traffic from a source outside a non-empty
`source_cidrs` is not translated by the rule; what the device then does with it is its own
policy, and a family that drops it states that in its driver. How a family expresses the
source limit (an access list the driver creates, a field of the rule) is the driver's
concern. A family refuses per value a non-empty `source_cidrs` it cannot narrow to, or a
`None` address where it cannot use the uplink's own; a family with no source NAT on its
plane refuses both members. Outbound translation has one writer per device, and both members
say so in their own text, `set_outbound_rules` and `FirewallZones.set_zone_defaults`: on a
device whose `NatRules` writes outbound rules, `set_zone_defaults` refuses `masquerade=True`
per value. The flag's signature is unchanged; the CPE and CPE gateway archetypes keep it,
and the one router driver that used it moves here.

**Mechanism**: extend
A defaulted inside-source field on `OneToManyNatRule` would give that record two meanings.

**Placement**: promote (maintainer change) — `testprotocols.nat_rules`, core. Documented on
7 of 8 families, all three trigger families among them.

**Affected**: `ManagedRouterDevice` (unreleased) and `SdwanApplianceDevice` (released).
*Breaking for driver authors*: a released appliance driver adds the two members, or the stub
`raise NotSupportedError("outbound NAT rules")` in each. `FirewallZones` (released): one
docstring sentence on `set_zone_defaults`, no signature change; no CPE or CPE gateway driver
changes.

**Neutrality evidence**: IOS-XE `ip nat inside source list <acl> {pool | interface} overload` (the
source limit is an ACL reference); VRP and Comware 7 `nat outbound` on the outside interface, read
by `display nat outbound`; Junos OS `security nat source` rule-sets; FortiOS the `nat` and
`ippool` fields of a forwarding policy, or the central source-NAT table; RouterOS the `srcnat`
chain with `masquerade` or `src-nat`; OneOS6 `ip nat inside overload [user-list <acl>]` on the WAN
interface (unmatched traffic is then dropped). Partly: SR OS, carrier NAT with an outside pool
only, never an interface address.

**Verification**: `get_outbound_rules` is the paired read. The effect on traffic is shown by
a capture on the uplink, or by P2.

*Amended 2026-12-05*: P1 is now two member pairs, the rule list above and a per-uplink
translation pair; see Design delta (2026-12-05).

### P2 — capability protocol `NatRules`: translation table read

**Item**: `P2`, capability protocol (`NatRules`) and model.

**Need**: A test reads the translations the device holds now, and finds in them the entry of
one inside host. `NatRules` reads configuration only.

**Proposed design**:
```python
@dataclass(frozen=True)
class NatTranslation:
    protocol: RuleProtocol | None        # None = an address-only entry
    inside_address: str                  # the host on the inside, as it sends
    inside_port: int | None
    translated_address: str              # what the outside sees for it
    translated_port: int | None
    destination_address: str | None      # the remote end; None where the entry has none
    destination_port: int | None

def get_translations(self) -> list[NatTranslation]: ...
```
An operational read: every active translation the device reports at the time of the call,
dynamic and static alike. A configured static mapping that the family's table lists with no
flow is reported too, its ports and destination `None`. `inside_address` is always the host
on the inside and `translated_address` what the outside sees for it, whichever side opened
the flow. An entry of a protocol outside `RuleProtocol` is not reported, so `protocol=None`
has one meaning. `RuleProtocol.ANY` is never reported; a port is `None` for a protocol
without ports. No clear member: the clear is all-sessions on several families and disturbs
other traffic. A family that publishes no table refuses the member.

**Mechanism**: extend
The design placed this as a white-box raw dump (section 7). A test cannot assert on an
opaque payload across families, so a typed read is proposed instead.

**Placement**: promote (maintainer change) — `testprotocols.nat_rules`, core. Documented on
7 of 8, partly on 1.

**Affected**: as P1. *Breaking for driver authors*: a released appliance driver adds the
member or the stub `raise NotSupportedError("NAT translation read")`.

**Neutrality evidence**: IOS-XE `show ip nat translations` (protocol, inside global and local,
outside local and global); VRP `display nat session all verbose`; Comware 7 `display nat session
verbose`; SR OS `tools dump nat sessions` (inside, outside and foreign address and port); OneOS6
`show ip nat sessions`; Junos OS and FortiOS have no separate table and read the session table
filtered to NAT (`show security flow session nat`, `diagnose sys session list`). Partly: RouterOS,
connection-tracking rows with original and reply tuples.

### P3 — capability protocol `Ospf`: neighbour state read

**Item**: `P3`, capability protocol (`Ospf`, released) and model.

**Need**: A test reads the state of each OSPF neighbour. `Bgp` has `get_bgp_neighbors`;
`Ospf` has the configuration pair only, and a route's origin in `RoutingRead` cannot tell
"no adjacency" from "an adjacency with no routes".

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
    uptime_seconds: int | None           # seconds since the adjacency was last established

def get_ospf_neighbors(self) -> list[OspfNeighborStatus]: ...
```
A family that prints the state with a designated-router role reports the state alone.
`uptime_seconds` is the time since the adjacency was last established (it reached `FULL`, or
`TWO_WAY` where that is its final state): `None` while it is not established, and where the
family prints no such time. `address` and `interface` are each `None` where the family does
not print them. A family with no neighbour read refuses the member.

**Mechanism**: extend
A new mandatory member, in the form of `Bgp.get_bgp_neighbors` and `BgpSessionState`.

**Placement**: promote (maintainer change) — `testprotocols.ospf`,
`testprotocols.models.switch_routing`, core. Documented on 7 of 8, partly on 1: a trigger
family, whose first recorded device output is a condition of the `feat:` PR.

**Affected**: `ManagedRouterDevice` (unreleased) and `L3Switch` (released). *Breaking for
driver authors*: a released switch driver adds the member or the stub `raise
NotSupportedError("OSPF neighbour read")`.

**Neutrality evidence**: IOS-XE `show ip ospf neighbor` (uptime in the `detail` form); VRP
`display ospf peer` (state, "Neighbor is up for"); Junos OS `show ospf neighbor [detail]`; SR OS
`show router ospf neighbor [detail]`; Comware 7 `display ospf peer [verbose]`; FortiOS `get router
info ospf neighbor` (no uptime); RouterOS `/routing/ospf/neighbor` (no interface). Partly: OneOS6,
a trigger family: `show ip ospf neighbor [detail]` is documented, its output fields are not
printed in the reference.

*Amended 2026-12-05*: `OspfNeighborStatus` carries `uptime_start` beside `uptime_seconds`,
what started the clock; see Design delta (2026-12-05).

### P4 — model `BgpPeerStatus.uptime_seconds`

**Item**: `P4`, model (`BgpPeerStatus`, released, read-only).

**Need**: `BgpWhiteBox.reset_session` cannot be confirmed: a session that returns fast reads
`ESTABLISHED` before and after (`GAPS.md`, 2026-10-06).

**Proposed design**: one defaulted field after `prefixes_received`:
```python
uptime_seconds: int | None = None   # seconds since the session was last established
```
The time since the session last reached `ESTABLISHED`: `None` while it is not established,
and where the family prints no such time. A family whose column also runs while the session
is down is reported only for an established session. No transition counter (see "Out of
scope").

**Mechanism**: defaulted field
A read-only record: released drivers compile unchanged.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`.
Published on 8 of 8 families.

**Affected**: every archetype that composes `Bgp` (the router, the SD-WAN appliance and
twin, `L3SwitchRouted`). No driver must change.

**Neutrality evidence**: IOS-XE, FortiOS and OneOS6 print "up for" per neighbour; VRP "Up for";
Junos OS `Last Up/Dwn`; SR OS, Comware 7 an `Up/Down` column; RouterOS the session's `uptime`. A
count of resets or flaps is printed on six of them, under differing definitions, and on neither
Comware 7 nor RouterOS.

**Verification**: a read-only field. It is the observation that confirms the `reset_session`
lever: the uptime has restarted.

*Amended 2026-12-05*: `BgpPeerStatus` carries `uptime_start` beside `uptime_seconds`, what
started the clock; see Design delta (2026-12-05).

### P5 — capability protocol `NetworkProbe`: ping size, source, instance and don't-fragment

**Item**: `P5`, capability protocol (`NetworkProbe.icmp_can_reach`, released).

**Need**: A test pings from the router with a chosen packet length and source address, from
inside a routing instance, with fragmentation forbidden. The member takes none of these.

**Proposed design**:
```python
def icmp_can_reach(
    self, host: str, count: int = 1, timeout: int = 5, *,
    size: int | None = None,        # the IP packet length in bytes, header included
    source: str | None = None,      # a source address the device holds
    vrf: str | None = None,         # the routing instance; None = the default table
    dont_fragment: bool = False,
) -> bool: ...
```
`size` has one meaning, the length of the IP packet; a driver converts it to the form its
plane takes, and marks the conversion `inferred:` where the vendor does not state the
plane's size semantics. A family whose reference states the size two ways refuses `size`
until its meaning is verified on a device; for the trigger family whose size is inferred,
that device check is a condition of the `feat:` PR. `source` is a source address the device
holds, in address form only; it never selects the egress interface, and a test that wants an
interface as the source passes that interface's address from
`RoutedInterfaces.get_interface`. `vrf` is the routing instance the echo is sent in, in the
vocabulary of `RouteEntry.vrf`. `None` leaves each to the family's default. A family refuses
per value what it cannot set: a `size` it cannot convert exactly, a non-`None` `vrf` where
it has no instance option, `dont_fragment=True` where it has no such option.

**Mechanism**: extend
Defaulted keyword-only inputs on a released member; existing calls are unchanged. A new
member with a result record would break `isinstance` for every released driver.

**Placement**: promote (maintainer change) — `testprotocols.network_probe`. Documented on 6
of 8 families, partly on 2; the routing-instance option on 7 of 8.

**Affected**: `ManagedRouterDevice`, and four released archetypes (LAN client, measurement
client, WAN server, CPE). *Breaking for driver authors*: a released driver still passes
`isinstance`, but a call that passes a new keyword to it raises `TypeError`. Migration: add
the four keywords and, where they are not implemented, raise `NotSupportedError` for a
non-default value. `testoperations.waiting.await_reachability` passes none of the four.

**Neutrality evidence**: IOS-XE `ping … size <n> df-bit source <address | interface>` (size is the
whole datagram, inferred from the vendor's own trace); VRP and Comware 7 `ping -s <payload> -a
<source> -f`; Junos OS `ping size <payload> do-not-fragment source`; SR OS `ping size …
source-address … do-not-fragment` (the size is stated two ways in the reference); OneOS6 `ping
<target> [<source-address>] -f size <IP bytes>` (source is an address only). Partly: FortiOS,
options set as session state before `execute ping`, size is the payload (inferred); RouterOS,
`size` is the IP packet (inferred), API names inferred. A routing-instance option is documented on
every family but FortiOS.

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

**Affected**: `ManagedRouterDevice` and `L3Switch` (released). A released driver compiles
unchanged. *Migration*: a driver that does not yet implement the field must refuse a
non-empty value per value (`NotSupportedError`); none may ignore it.

**Neutrality evidence**: IOS-XE `ip address <a> <m> secondary`; Junos OS several equal `address`
statements with `primary` / `preferred` markers; SR OS secondary addresses with an `Address Type`
in the detail read; Comware 7 `ip address … sub` (`display ip interface` prints `Primary` or
`Sub`); FortiOS `config secondaryip`; RouterOS one equal row per address. Partly: VRP (`… sub`)
and OneOS6 (`… secondary`), read from the configuration only.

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
`add_static_route` with a *name* held in another instance is refused (`ValueError`): remove
it first. On a family whose static-route name is the destination prefix, one prefix cannot
exist in two instances: the second `add_static_route` is refused, and the driver records
that in a `lossy:` line, so a test with overlapping prefixes skips there. A family that
numbers its instances reports instance 0 as `None`. P12 adds a second defaulted field,
`probe`, after this one.

*Amended 2026-12-05*: a static route is identified by its name within its instance, and
`remove_static_route` gains `vrf`; see Design delta (2026-12-05).

**Mechanism**: defaulted field
The field `GAPS.md` (2026-06-14, `Vrf`) pre-designed, on this one record only.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`.
Documented on 8 of 8.

**Affected**: every archetype that composes `StaticRoutes` (the router, the appliance and
twin, `L3Switch`). A released driver compiles unchanged. *Migration*: a driver that does not
yet implement the field must refuse a non-`None` value per value (`NotSupportedError`); none
may ignore it, or the route lands in the default table.

**Neutrality evidence**: IOS-XE `ip route vrf <v> …`; VRP and Comware 7 `ip route-static
vpn-instance <v> …`; Junos OS `routing-instances <n> routing-options static`; SR OS static routes
under a routed service; FortiOS `config router static` with `set vrf <0-63>` (the instance is a
number, carried as text); RouterOS `/ip route` with `routing-table=<vrf>`; OneOS6 `ip route [vrf
<name>] …`.

**Verification**: `list_static_routes` is the paired read; `RoutingRead` shows the route
installed in the instance.

### P8 — capability protocol `GatewayRedundancy`: group status read

**Item**: `P8`, capability protocol (`GatewayRedundancy`, released) and model.

**Need**: A test of a redundancy group reads which member holds the virtual address now.
`RedundancyGroup.role` is the configured side.

**Proposed design**:
```python
class RedundancyState(StrEnum):
    ACTIVE = "active"        # this member answers for the virtual address
    STANDBY = "standby"      # it backs the active member up
    INIT = "init"            # any state before active or standby (starting, interface down)
    UNKNOWN = "unknown"

@dataclass(frozen=True)
class RedundancyGroupStatus:
    state: RedundancyState
    active_address: str | None    # the address of the member that is active now

def get_group_status(self, group_id: int) -> RedundancyGroupStatus: ...
```
Keyed as `get_group`; `KeyError` if the group is absent. `active_address` is the interface
address of the active member: this member's own when it is the active one, and `None` where
the family does not print it. The priority and preemption in use are not fields:
`RedundancyGroup` sets neither, so no test asserts on them. No forced-failover member: a
test forces a failover with existing writes (`set_group` with the roles changed, or the
group's interface set administratively down). A state field on `RedundancyGroup` was
rejected: that record is the argument of `set_group`, and the field would need a rule that a
write ignores it.

**Mechanism**: extend
A new mandatory member with its own read record, as `BgpConfig` beside `BgpPeerStatus`.

**Placement**: promote (maintainer change) — `testprotocols.gateway_redundancy`,
`testprotocols.models.switch_routing`, core. Documented on 6 of 8, partly on 2.

**Affected**: `ManagedRouterDevice` and `L3Switch` (released). *Breaking for driver
authors*: a released switch driver adds the member or the stub `raise
NotSupportedError("redundancy group status")`.

**Neutrality evidence**: IOS-XE `show standby`, `show vrrp brief`, `show vrrp detail` (three state
vocabularies); VRP `display vrrp` (Master, Backup or Initialize, master IP, running priority,
preempt); Junos OS `show vrrp detail`; SR OS `show router vrrp instance`; Comware 7 `display vrrp
verbose`; OneOS6 `show vrrp interface <if>`. Partly: FortiOS `get router info vrrp` and RouterOS
`/interface vrrp` print state, priority and preemption but no current master. A forced switchover
is documented as a command on none.

### P9 — capability protocol `TrafficShaping`: per-class counters

**Item**: `P9`, capability protocol (`TrafficShaping`, released) and model.

**Need**: A test under load reads, per shaping class, how much traffic the class matched and
how much it dropped. Every `TrafficShaping` read returns configuration.

**Proposed design**:
```python
@dataclass(frozen=True)
class ClassCounters:
    class_name: str                 # ShapingRule.name, as get_shaping_rules reports it
    direction: AclDirection         # INGRESS or EGRESS on the uplink
    matched_packets: int | None; matched_bytes: int | None
    dropped_packets: int | None; dropped_bytes: int | None

def get_class_counters(self, uplink: str) -> list[ClassCounters]: ...
```
One record per class and direction the family counts; the family's default class is not
reported. *matched* counts the traffic classified into the class, dropped traffic included;
*dropped* is everything the class discarded, by queue or by policer. A counter the family
does not publish is `None`; a record that is mostly `None` is accepted, and a test that
needs the missing counter skips there. `AclDirection` is reused for its two values; its name
is the access list's, and the field's docstring cross-references the type. A family that
counts per queue reports the queue's counters under the class the queue serves, and its
driver states that. No clear member: a test reads twice and subtracts. A family with no
per-class counter refuses the member.

*Amended 2026-12-05*: `ClassCounters` names a shared queue and says where drops happened
(`queue`, `limiter_dropped_*`, `queue_dropped_*`); see Design delta (2026-12-05).

**Mechanism**: extend
The design placed this as a white-box raw dump; a typed read, for the reason under P2.

**Placement**: promote (maintainer change) — `testprotocols.traffic_shaping`, core.
Documented on 5 of 8, all three trigger families among them; partly on 3.

**Affected**: `ManagedRouterDevice` and `SdwanApplianceDevice` (released). *Breaking for
driver authors*: a released appliance driver adds the member or the stub `raise
NotSupportedError("per-class counters")`; the appliance families are expected to refuse.

**Neutrality evidence**: IOS-XE `show policy-map interface` (per direction and class: packets,
bytes, queue drops in packets, policer counts); VRP `display traffic policy statistics interface …
verbose classifier-base` (matched, passed, dropped; needs `statistic enable` on the policy); Junos
OS `show interfaces queue` (per egress queue); RouterOS `queue tree print stats` (drops in
packets); OneOS6 `show policy-interface [input | output]`. Partly: SR OS (per queue, no match
counter); Comware 7 (`Matched` only, drops where the class polices); FortiOS (per class id, egress
only, no match counter).

### P10 — WhiteBox extension `SiteToSiteVpnWhiteBox.reset_tunnel`, and `VpnPeerStatus.uptime_seconds`

**Item**: `P10`, WhiteBox extension (of `SiteToSiteVpn`, released) and model.

**Need**: A test tears down the tunnel to one peer and sees it re-form. The peer read
exists; no reset does, and a tunnel that returns fast reads `REACHABLE` before and after.

**Proposed design**:
```python
class SiteToSiteVpnWhiteBox(SiteToSiteVpn, Protocol):
    def reset_tunnel(self, peer: str) -> None: ...
```
and one defaulted field on `VpnPeerStatus`, after `uplink`:
```python
uptime_seconds: int | None = None   # seconds since the tunnel was last established
```
`reset_tunnel` tears down the tunnel to *peer* (its name as `get_vpn_peers` reports it); it
re-establishes on its own. `KeyError` if *peer* is not a known peer. A family that can only
reset every peer at once refuses the member. What a reset tears down (the key exchange, the
data associations, or both) is the family's, and is named in the driver. `uptime_seconds` is
the time since the association that `reset_tunnel` tears down was established, so the read
confirms the lever. It is `None` where the family prints no time for that association (none
at all, a remaining lifetime or a time of day only, or a time for another association): a
driver never computes an uptime. The name is not the design's `clear_security_associations`:
on three families the peer object is not a security association.

**Mechanism**: white-box
A lever no cloud-managed appliance publishes, as `BgpWhiteBox.reset_session`. The uptime
is a defaulted field (rung 3).

**Placement**: promote (maintainer change) — `testprotocols.site_to_site_vpn`, `LEVELS.md`.
A per-peer reset is documented on 7 of 8; a time since establishment on 4 of 8, and on 3 of
the 7 with a reset; the reference drivers settle on how many of those the printed time is
that of the association the reset tears down.

**Affected**: no driver must change. Router drivers with a per-peer reset satisfy the
extension; appliance drivers satisfy the base alone.

**Neutrality evidence**: IOS-XE `clear crypto sa peer <ip>` (the read prints remaining key
lifetime, not uptime); VRP `reset ipsec sa remote`, then `reset ike sa` ("Holding time"); Junos OS
`clear security ike security-associations <peer>` (remaining lifetime); SR OS `clear ipsec tunnel
<name>` (an absolute "Established" time); Comware 7 `reset ipsec sa remote <ip>` (remaining
duration); FortiOS `diagnose vpn ike gateway clear name <name>` ("created: n s ago"); OneOS6
`clear crypto sa remote <address>` ("Life/Active Time"). Partly: RouterOS, whose clears act on all
peers; its `active-peers` read prints `uptime`.

**Verification**: `reset_tunnel` is a lever. It is confirmed by the peer's `uptime_seconds`
restarting in `get_vpn_peers` where the family publishes one, and otherwise by a capture
(`PcapCapture`) of the new key exchange with the peer on the uplink.

*Amended 2026-12-05*: `VpnPeerStatus` carries `uptime_start` beside `uptime_seconds`, and the
uptime is defined by the association, not the lever; `reset_tunnel` tears down that
association; see Design delta (2026-12-05).

### P11 — capability protocol `OperatorLogin`: docstring sentences on authorisation and accounting

**Item**: `P11`, capability protocol (`OperatorLogin`, unreleased). No member, no parameter.

**Need**: Under central authorisation the level an operator holds is the server's answer;
the router is told where to ask, which the member does. The contract does not say which
operators the order covers, and the reference drivers differ: some write it for the top
privilege level only. The same holds for accounting.

**Proposed design**: one sentence in the docstring of `set_command_authorization`:

> The order applies to operators of every privilege level the family authorises
> separately; the member sets where commands are authorised, never which level, class or
> profile an operator holds.

The same first clause in `set_accounting`: the servers account the commands of every
privilege level the family accounts separately. And one in each paired read: where the
device holds different orders for different levels, written by other means, the read reports
that of the top privilege level. A level parameter was rejected: a number means something on
about half the families and is a class, profile or group on the others.

**Mechanism**: driver-only
A docstring amendment of an unreleased protocol, with no signature change: no driver pays
for it. The reference drivers that cover one level align to the sentences.

**Placement**: promote (maintainer change) — `testprotocols.operator_login`.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: numeric levels with per-level command authorisation on IOS-XE, VRP and
OneOS6 (partly: the per-level form is not printed in full); level roles with per-line command
authorisation on Comware 7; login classes on Junos OS; named profiles on SR OS and FortiOS; policy
groups on RouterOS. FortiOS and RouterOS document no per-command authorisation.

**Verification**: `get_command_authorization` is the paired read; the effect is observed by
logging in from the test host as operators of different levels.

### P12 — capability protocol `ReachabilityProbe`, and model `StaticRoute.probe`

**Item**: `P12`, capability protocol (new), core; and model (`StaticRoute`, released).

**Need**: A test configures a probe that the router keeps running, reads its verdict, and
ties a static route to it. `NetworkProbe` is one-shot, and `StaticRoute` names no probe.

**Proposed design**:
```python
@dataclass(frozen=True)
class ProbeConfig:
    name: str
    target: str                    # an IP address; ICMP echo only
    source: str | None = None      # a source address the device holds
    interval_s: int = 60
    timeout_ms: int | None = None
    vrf: str | None = None         # the routing instance; None = the default table

@dataclass(frozen=True)
class ProbeState:
    reachable: bool | None         # the plane's own current verdict; None = no result yet
    rtt_ms: float | None; loss_percent: float | None

class ReachabilityProbe(Protocol):
    def set_probe(self, probe: ProbeConfig) -> None: ...
    def get_probe(self, name: str) -> ProbeConfig: ...
    def list_probes(self) -> list[ProbeConfig]: ...
    def remove_probe(self, name: str) -> None: ...
    def get_probe_state(self, name: str) -> ProbeState: ...
```
and one defaulted field on `StaticRoute`, after `vrf` (P7):
```python
probe: str | None = None   # the name of a ReachabilityProbe probe the route follows
```
`set_probe` creates or replaces the probe `probe.name` and leaves it running until removed;
the other three keyed members raise `KeyError` for an unknown name. `set_probe` takes
several device steps on some families and carries the failure-outcome sentence of the
sibling writes: a write rejected at any step raises naming the step, and the driver puts
nothing back; the state is then the as-found probe where the family commits atomically,
otherwise the steps applied before the rejection. A family that replaces a probe by
delete-and-re-create records, in a `lossy:` line with its source, the window in which a
route bound to the probe is withdrawn. `remove_probe` refuses, with a `ValueError` naming
the route, while a static route follows the probe; it then removes nothing. `list_probes`
reports ICMP-echo probes only. `source` is a source address the device holds, in address
form only; a family that also needs an egress interface derives it from its route to
*target*. A field left `None` on a write reads back as the value the device holds, which may
be the family's default. A family that numbers its probes keeps the name in the probe's free
label, and the driver allocates the number. A value the family cannot hold (a per-probe
timeout, an instance) is refused per value. `reachable` is the plane's own current verdict
for the probe. The number of lost echoes before it flips is the family's and is not set by
this member; a test waits for the verdict, which is a `testoperations` concern. `rtt_ms` and
`loss_percent` are the figures the family prints for the probe (the latest echo or a mean; a
round or a window), as the driver states; each is `None` where the family publishes none. No
time of the last change: some families print a time, some an elapsed duration. The state
does not reuse `PathMetrics`, as the design note proposed: its `jitter_ms` and `link_name`
are required, and an echo probe has neither. `StaticRoute.probe` names a probe of this
capability. The route is withdrawn while that probe is unreachable, and installed otherwise;
the effect is read through `RoutingRead`. The probe must exist: the field does not create
it. While the probe's `reachable` is `None` (no result yet), whether the route is installed
is the family's; each driver records it in a `lossy:` line with its source, and a test waits
for a verdict before it asserts on the route. A family that cannot bind a route to a named
probe refuses a non-`None` value per value. This is the one binding proposed: the general
track object, which lets other features follow a probe, stays out of scope.

**Mechanism**: new capability
No protocol owns a configured probe; the design rules it a sea-level capability (section
7). The field on `StaticRoute` is a defaulted field (rung 3), the path of P7.

**Placement**: promote (maintainer change) — `testprotocols.reachability_probe`;
`ManagedRouterDevice.probes`, core; `testprotocols.models.sdwan_appliance` for the field.
The probe is documented on 8 of 8, with the state read partly on one trigger family. A
static route bound to a probe is documented on 5 of 8, all three trigger families among
them, and expressible on a sixth.

**Affected**: the protocol: `ManagedRouterDevice` only; unreleased. The field: every
archetype that composes `StaticRoutes`, as P7. A released driver compiles unchanged.
*Migration*: a driver that does not yet implement the field must refuse a non-`None` `probe`
per value (`NotSupportedError`); none may ignore it.

**Neutrality evidence**: IOS-XE `ip sla <n>` with `icmp-echo` and a schedule (numbered, with a
free `tag`; state and last change print on a tracked object); VRP `nqa test-instance <admin>
<name>`, `display nqa results`; Junos OS `services rpm probe <owner> test <name>` (no per-probe
timeout); SR OS a named, continuous test, `show saa`; Comware 7 `nqa entry <admin> <tag>` (state
on a track entry); FortiOS `config system link-monitor` with route updates disabled (a source
interface is required); RouterOS `/tool/netwatch` (`status`, `since`); OneOS6 `rtr session <id>`
with a schedule (numbered, with a free `tag`; no loss ratio; a scheduled probe cannot be edited).
The verdict rule differs: one lost echo, a whole round, a number of consecutive failures or a loss
percentage. The route binding: a track object on IOS-XE, VRP, Comware 7 and OneOS6; a tracking
route on Junos OS; the monitor's route list on FortiOS (expressible). Not on SR OS (the route's
own check, with no named probe) or RouterOS.

**Verification**: `get_probe` and `list_probes` are the paired reads of `set_probe` and
`remove_probe`; `list_static_routes` is that of the field. `get_probe_state` is operational.

*Amended 2026-12-05*: `ProbeState.reachable` is replaced by `verdict: ProbeVerdict | None`;
see Design delta (2026-12-05).

### P13 — capability protocol `FlowExport`

**Item**: `P13`, capability protocol (new), core.

**Need**: A test configures the export of flow records to a collector.

**Proposed design**:
```python
class FlowExportProtocol(StrEnum):
    NETFLOW_V5 = "netflow_v5"; NETFLOW_V9 = "netflow_v9"; IPFIX = "ipfix"

@dataclass(frozen=True)
class FlowExportConfig:
    collector_address: str
    collector_port: int                  # required: the class has no single standard port
    protocol: FlowExportProtocol
    interfaces: tuple[str, ...]          # interfaces whose received traffic is exported
    source: str | None = None            # the source address of export packets
    sampling_rate: int | None = None     # one packet in N; 1 = every packet

class FlowExport(Protocol):
    def set_flow_export(self, config: FlowExportConfig | None) -> None: ...
    def get_flow_export(self) -> FlowExportConfig | None: ...
```
One collector. `set_flow_export(None)` removes the export, and the read is `None` when none
is configured. `set_flow_export` takes several device steps on some families and carries the
failure-outcome sentence of the sibling writes: a write rejected at any step raises naming
the step, and the driver puts nothing back; the state is then the as-found export where the
family commits atomically, otherwise the steps applied before the rejection. `interfaces`
are the interfaces whose received (ingress) traffic is exported. `source` is a source
address the device holds, in address form only; a family that cannot set it in that form
refuses a non-`None` value. A field left `None` on a write reads back as the value the
device holds, which may be the family's default. A family that exports one protocol only
refuses the others per value, as it does a sampling rate it cannot set and a subset of
interfaces where it exports for all. The protocol is a field, where the design note called
it a driver detail: the test decodes what it captures, and the families export different
versions. Under each member a record carries at least source and destination address and
port, protocol, input interface, packets and bytes. sFlow is not a member: it sends packet
samples, not flow records, and stays the design's driver note. No flow-cache read.

**Mechanism**: new capability
No protocol owns flow export. `SyslogConfig` is the neighbouring shape, not a home.

**Placement**: promote (maintainer change) — `testprotocols.flow_export`;
`ManagedRouterDevice.flow_export`, core. Documented on 6 of 8, partly on 2.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: IOS-XE record, exporter, monitor and sampler objects, bound per interface
and direction; VRP one global export configuration (versions 5, 9, 10), enabled per interface and
direction; SR OS a collector with version and template set, per-interface sampling; Comware 7 one
global collector, version 5 or 9; FortiOS `config system netflow`, one collector, no sampling rate
and no version selector (the version is inferred); RouterOS `/ip traffic-flow` with targets
(versions 1, 5, 9, IPFIX) and a global interface list. Partly: Junos OS (the recipe differs per
platform line); OneOS6 (version 9 only, no sampling). The export source is an address on Junos OS,
SR OS and FortiOS and an interface on Comware 7 and OneOS6.

**Verification**: `get_flow_export` is the paired read. The export itself is asserted by a
capture toward the collector address; the harness needs no collector.

### P14 — capability protocol `PortLink`

**Item**: `P14`, capability protocol (new), core.

**Need**: A test sets the speed, duplex and negotiation of a physical port and reads the
result on `PortStatus`. Nothing writes the setting.

**Proposed design**:
```python
@dataclass(frozen=True)
class PortLinkConfig:
    auto_negotiate: bool
    speed_mbps: int | None = None    # None = not restricted
    duplex: Duplex | None = None     # FULL or HALF only (AUTO is refused); None = not restricted

class PortLink(Protocol):
    def set_port_link(self, port: str, config: PortLinkConfig) -> None: ...
    def get_port_link(self, port: str) -> PortLinkConfig: ...
```
*port* is a port name as `PortStatus` lists it; `KeyError` if absent. With
`auto_negotiate=True`, both values `None` negotiates freely and a set value is the only one
advertised. `auto_negotiate=False` forces the port to the speed and duplex given; both are
then required (`ValueError`). `Duplex.AUTO` is not a value of this record (`ValueError`).
`get_port_link` returns the configured setting; the negotiated result stays on `PortStatus`.
A port left at its default reads `auto_negotiate=True` with both values `None`. A speed the
port cannot run, or a combination the family cannot express, is refused per value.

**Mechanism**: new capability
No composed protocol owns a port's link settings. Two defaulted fields on `RoutedInterface`
(rung 3) fit the wrong object: where an address sits on a logical unit, speed belongs to
the physical port beneath several units. A member on `PortStatus` breaks released drivers.

**Placement**: promote (maintainer change) — `testprotocols.port_link`;
`ManagedRouterDevice.port_link`, core. Documented on 6 of 8, partly on 2.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: VRP forced `speed` / `duplex` under `undo negotiation auto`, advertised
`auto speed` / `auto duplex`; Junos OS `speed`, `link-mode`, `gigether-options
(no-)auto-negotiation`; SR OS port speed, duplex and auto-negotiate, with configured and
operational values in `show port`; Comware 7 `speed`, `duplex`; RouterOS `auto-negotiation=no
speed=<link mode>` and an `advertise` list; OneOS6 `speed`, `duplex`. Partly: IOS-XE (`speed`,
`duplex`, `[no] negotiation auto`; the read sample is from a neighbouring release); FortiOS (one
combined `set speed auto | 10full | …`).

**Verification**: `get_port_link` is the paired read; `PortStatus` on both ends of the link
shows the negotiated outcome.

### P15 — capability protocol `ControlPlaneProtection`

**Item**: `P15`, capability protocol (new), core. Read only.

**Need**: A test reads the device's own control-plane counters while traffic is aimed at the
device. No member reads them.

**Proposed design**:
```python
@dataclass(frozen=True)
class ControlPlaneClassCounters:
    class_name: str                # the family's own class, protocol or policer name
    passed_packets: int | None
    dropped_packets: int | None

class ControlPlaneProtection(Protocol):
    def get_control_plane_counters(self) -> list[ControlPlaneClassCounters]: ...
```
`class_name` is the device's own word, an open value: the classes are fixed packet types on
some families and user-defined on others. A counter the family does not publish is `None`; a
family with no control-plane counter refuses the member. A device with no control-plane
policy provisioned returns `[]`; a family with two counting mechanisms states in its driver
which one it reads. **No write**: the families protect the control plane by five different
mechanisms with no shared shape, and the limit is provisioned on the test bed.

**Mechanism**: new capability
No protocol owns it. `AccessLists` with a `ManagementBinding` filters traffic to the device
and has no rate and no counter. A member on the unreleased `DeviceHealth` (rung 5) would
reach the CPE gateway, which composes it and has no such counters.

**Placement**: promote (maintainer change) — `testprotocols.control_plane_protection`;
`ManagedRouterDevice.control_plane`, core. Counters are documented on 6 of 8, all three
trigger families among them.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: IOS-XE a QoS policy on `control-plane`, `show policy-map control-plane`;
VRP `display cpu-defend statistics` (packet type, pass, drop); Junos OS a loopback filter with
policers, and per-protocol `show ddos-protection protocols statistics` (platform-dependent); SR OS
the control-processor filter (dropped, forwarded per entry); Comware 7 `display qos policy
control-plane` (green and red packets per class); OneOS6 `show ddos-protection cpu-policer
statistics`. Partly: FortiOS (a local-in filter and anomaly thresholds, no drop counter per
class); RouterOS (firewall `input` rules with rate matchers, packets per rule).

### P16 — capability protocol `ManagementServices`

**Item**: `P16`, capability protocol (new), core. Read only.

**Need**: A test of the device's posture reads, per management service, whether the device
accepts it. No member reads that.

**Proposed design**:
```python
class ManagementService(StrEnum):    # the existing unreleased enum; FTP and TFTP are new
    SSH = "ssh"; TELNET = "telnet"; HTTP = "http"; HTTPS = "https"
    NETCONF = "netconf"; RESTCONF = "restconf"; SNMP = "snmp"
    FTP = "ftp"; TFTP = "tftp"

@dataclass(frozen=True)
class ManagementServiceState:
    service: ManagementService
    enabled: bool | None              # None = the family publishes no state for the service

class ManagementServices(Protocol):
    def list_services(self) -> list[ManagementServiceState]: ...
```
Every service the family has is listed. `enabled` is `True` when the device accepts the
service on at least one interface or line, an access filter aside; it is `None` where the
family has the service but publishes no state for it. A service the family lacks is omitted.
No write in this release. Test-bed initialisation is expected to need one, to set which
services are active; the families show no common shape for it, so that write starts as a
local definition in a consumer's plug-in when the need arrives, and is promoted when a
second family shows a common shape. This is not the `ManagementAccess` bundle the design
declined: one concern, a service on or off.

**Mechanism**: new capability
No protocol owns a service's enabled state. `AccessLists` filters a service; it does not say
whether one runs. A member on the unreleased `DeviceHealth` (rung 5) would reach the CPE
gateway, which composes it.

The design recorded posture as "verified from the test host" (section 6, placement table;
row M41), a rung-2 reuse of `NetworkProbe.tcp_can_connect` / `udp_can_reach` or
`NmapScanner` toward each service port. That scan does not serve the posture intent (I14)
alone, for three reasons. It sees only what is reachable from that host's side through the
management filters: a service that is enabled but filtered, or enabled on another interface
or in another routing instance, reads as closed. A UDP service that answers nothing to an
unauthenticated request cannot be told from a closed port. And the intent is about the
device's configured state, which a scan only infers. The scan stays the complementary check
of what a host can actually reach; this read says what the device is configured to accept.

**Placement**: promote (maintainer change) — `testprotocols.management_services`;
`ManagedRouterDevice.management_services`, core. Documented on 2 of 8, partly on 6: every
family documents per-service state, and most have no single read of all services.

**Affected**: `ManagedRouterDevice` only; unreleased. `ManagementService` is also the key of
`ManagementBinding`; a family with no filter slot for `FTP` or `TFTP` refuses that binding
per value, as for any service today.

**Neutrality evidence**: Junos OS `system services` statements, present or absent; SR OS `show
system security management` (no web or TFTP service). Partly: IOS-XE (per-service configuration
lines; remote login is a per-line transport value); VRP (one status read per service; NETCONF not
found); Comware 7 (per-service reads, none for Telnet); FortiOS (services are allowed per
interface, with no global switch); RouterOS (`/ip service print` with a disabled flag; SNMP
apart); OneOS6 (per-service reads; none lists all).

### P17 — capability protocol `SnmpAgent`

**Item**: `P17`, capability protocol (new), core.

**Need**: A test configures the device's SNMP communities and the sources that may use each.
No member writes them.

**Proposed design**:
```python
class SnmpAccess(StrEnum):
    READ_ONLY = "read_only"; READ_WRITE = "read_write"

@dataclass(frozen=True)
class SnmpCommunity:
    name: str | None                          # the community string; None on every read
    access: SnmpAccess
    allowed_sources: tuple[str, ...] = ()     # CIDRs that may use it; () = any source

class SnmpAgent(Protocol):
    def set_communities(self, communities: list[SnmpCommunity]) -> None: ...
    def get_communities(self) -> list[SnmpCommunity]: ...
```
`set_communities` replaces the list; `name` is required on a write (`ValueError` for
`None`). The community string is a secret, and reads never return it: `get_communities`
reports the `access` and `allowed_sources` of each community, in no particular order, with
`name=None` on every family. A test verifies a community by using it (`SnmpClient`), not by
reading it back. A family whose communities carry no access level reports `READ_ONLY` and
refuses `READ_WRITE` per value. An access level, a source list or a number of communities
the family cannot hold is refused per value. Communities only in 0.14.0: version 3 users
follow later, as one piece with a version 3 form of `SnmpClient`.

**The source restriction lives on the community.** The design carried it on the `management`
binding of `AccessLists` and rejected a per-service prefix list. The evidence reopens that:
on most families the restriction attaches to the community, and three router reference
drivers refuse that binding for SNMP for this reason; they keep refusing it. A family with
both filters keeps both, and neither member writes the other's object.

**Mechanism**: new capability
No protocol owns the agent's configuration; `SnmpClient` is the test-side reader.

**Placement**: promote (maintainer change) — `testprotocols.snmp_agent`;
`ManagedRouterDevice.snmp_agent`, core. Documented on 8 of 8.

**Affected**: `ManagedRouterDevice` only; unreleased.

**Neutrality evidence**: IOS-XE `snmp-server community <string> [ro | rw] [<acl>]`, `show snmp
community`; VRP `snmp-agent community` with an ACL (the community reads back as cipher text only);
Junos OS `snmp community` with `clients` and `authorization`; SR OS a community with an access
level and a source access list (the string is an encrypted leaf); Comware 7 `snmp-agent community
{read | write} … acl`; FortiOS `system snmp community` with `hosts` (no read-only or read-write
field); RouterOS `/snmp community` with `address` and read and write access; OneOS6 `snmp
set-read-community` / `set-write-community` with an ACL.

**Verification**: `get_communities` is the paired read of the access levels and sources. The
string and the source restriction are asserted from the test hosts with `SnmpClient`, which
speaks version 2c.

### P18 — capability protocol `CellularWan`, on the tier `CellularRouterDevice`

**Item**: `P18`, capability protocol (new) and archetype tier (optional). Read only.

**Need**: A test reads the state of a cellular link: registration, operator, technology,
signal, access-point name, session. No member reads it.

**Proposed design**:
```python
class CellularTechnology(StrEnum):
    GSM = "gsm"; UMTS = "umts"; LTE = "lte"; NR = "nr"   # one member per generation

@dataclass(frozen=True)
class CellularState:
    registered: bool | None
    operator: str | None           # the network's name
    plmn: str | None               # the network's MCC and MNC digits
    technology: CellularTechnology | None
    nr_standalone: bool | None     # True = 5G standalone; False = non-standalone; else None
    rssi_dbm: float | None; rsrp_dbm: float | None; rsrq_db: float | None
    sinr_db: float | None          # what some families label SNR
    apn: str | None                # of the profile the session uses
    ip_address: str | None; session_up: bool | None

class CellularWan(Protocol):
    def get_cellular_state(self, interface: str) -> CellularState: ...

class CellularRouterDevice(ManagedRouterDevice, Protocol):
    cellular_wan: CellularWan
```
*interface* is the cellular data interface as the family names it, the one
`RoutedInterfaces` lists; the driver finds its modem. `KeyError` if absent. Every field is
`None` where the family, or the technology in use, reports none: `operator` where it prints
digits only, `plmn` where it prints a name only. `technology` is that of the data session.
`NR` is any 5G connection, standalone or not. `nr_standalone` is `True` for 5G standalone
and `False` for 5G non-standalone (an LTE anchor with NR data); it is `None` where the
technology is not `NR`, and where the family does not publish the mode in a read. A
configured mode setting is not a read of the mode: the driver does not derive the field from
it. No write: disabling the interface is `RoutedInterfaces.set_interface`. The tier is not
registered: a test pins against it with `isinstance`, as the CPE gateway tiers.

**Mechanism**: new capability
No protocol carries a cellular link.

**Placement**: promote (maintainer change) — `testprotocols.cellular_wan`,
`testprotocols.devices.router`; optional tier. Documented on 7 of 8, which meets the tier
bar (`docs/archetypes/README.md`, "The evidence bar"); the eighth family's driver does not
satisfy the tier.

**Affected**: none; new.

**Neutrality evidence**: IOS-XE `show cellular <unit> network | radio | profile | connection`
(platform-scoped); VRP `display cellular <n> all` (modem and SIM status, operator, RSSI, RSRP,
RSRQ, SINR, APN, session status); Junos OS `show modem wireless network` (platform-scoped);
Comware 7 `display cellular <n>`; FortiOS the modem status API reply (model-limited); RouterOS
`/interface lte monitor` (`status`, `current-operator`, `data-class`, signal figures); OneOS6
`show cellular-radio network | context | profiles`. Not supported: SR OS, on the reviewed product
lines. On 5G: OneOS6 prints the technology as `NR5G` with no mode in the read (the mode is a
setting: `5g-mode { auto | sa | nsa }`); IOS-XE, VRP, Comware 7 and RouterOS document 5G hardware,
but their printed read samples are LTE and show no 5G value; Junos OS and FortiOS document 3G and
LTE only. No reviewed family's documented read prints the standalone / non-standalone distinction
today, so `nr_standalone` is `None` until a driver has a read that shows it.

### P19 — capability protocol `DslWan`, on the tier `DslRouterDevice`

**Item**: `P19`, capability protocol (new) and archetype tier (optional). Read only.

**Need**: A test reads whether an xDSL line is synchronised, and at what rate. No member
reads it.

**Proposed design**:
```python
class DslLineStatus(StrEnum):
    UP = "up"; TRAINING = "training"; DOWN = "down"; UNKNOWN = "unknown"

@dataclass(frozen=True)
class DslLineState:
    state: DslLineStatus                # UP = synchronised, carrying data
    mode: str | None                    # the trained standard, in the family's own word
    downstream_kbps: int | None; upstream_kbps: int | None
    snr_margin_down_db: float | None; snr_margin_up_db: float | None

class DslWan(Protocol):
    def get_dsl_state(self, line: str) -> DslLineState: ...

class DslRouterDevice(ManagedRouterDevice, Protocol):
    dsl_wan: DslWan
```
*line* is the family's own name for the line (an interface on most, a controller on one);
`KeyError` if absent. `mode` is an open value. Every optional field is `None` where the
family does not print it, and the rates are `None` unless the line is up. Not registered, as
P18. DSL fields on `PortStatusEntry` were rejected: on that released record they would be
meaningless for every Ethernet port.

**Mechanism**: new capability
No protocol carries a DSL line.

**Placement**: promote (maintainer change) — `testprotocols.dsl_wan`,
`testprotocols.devices.router`; optional tier. Documented on 2 of 8 and partly on 4. A
line-state read with rates is printed on 5 of 8, two of them for ADSL only; for VDSL2 on the
three trigger families only. That meets the tier bar by count and by no margin, so the
reference drivers settle it: the tier lands with the `feat:` PR only if they implement
`get_dsl_state` on at least five of the eight families, each cell with its source. Otherwise
it stays `tier-staged` with its `GAPS.md` pointer, and the release text says so. The tier
closes no intent of the request: it stands on the evidence bar (a majority of the ratified
list), not on the demand.

**Affected**: none; new.

**Neutrality evidence**: IOS-XE `show controller vdsl` (modem status, trained mode, noise margin,
speed; platform-scoped; the line is a controller, not an interface); VRP `display dsl interface`
(training status, mode, rates, SNR margin). Partly: Junos OS (an ADSL status block in the
interface read; VDSL2 fields not found); Comware 7 (`display dsl status interface atm`; ADSL and
SHDSL modules only); FortiOS (the mode write on DSL models; the status read is listed with no
vendor-printed output); OneOS6 (`show vdsl`, `show adsl`; the training-state spelling is not
printed). Not supported: SR OS. Not found: RouterOS.

### P20 — capability protocol `WanSession`, split from `WanConnection`, on the tier `PppRouterDevice`

**Item**: `P20`, capability protocol (split of the unreleased `WanConnection`) and archetype
extension (optional tier).

**Need**: A router that dials PPP or PPPoE upstream has a session state to read and a
session to reset. The design planned a new `PppSession`. Since then the CPE gateway's
`WanConnection` landed, unreleased, with exactly that read and that lever.

**Proposed design**:
```python
class WanSession(Protocol):
    def get_wan_state(self, name: str) -> WanConnectionState: ...
    def reset_session(self, name: str) -> None: ...

class WanConnection(WanSession, Protocol):    # the gateway keeps composing this
    def set_wan_connection(self, config: WanConnectionConfig) -> None: ...
    def get_wan_connection(self, name: str) -> WanConnectionConfig: ...
    def list_wan_connections(self) -> list[WanConnectionConfig]: ...

class PppRouterDevice(ManagedRouterDevice, Protocol):
    wan_session: WanSession
```
The two members move to `WanSession` with their signatures and records unchanged, and
`WanConnection` inherits them, so the gateway and its drivers change nothing. Their
docstrings, and that of `WanConnectionState`, name gateway capabilities and modes today and
are reworded to serve both archetypes; the record and `WanStatus` stay in
`testprotocols.models.cpe_gateway`. On a router, *name* is the PPP-negotiated interface as
`RoutedInterfaces` lists it, and a printed status is mapped onto `WanStatus`. Where the
session read prints no address, the driver fills `ipv4_address` from the interface's own
address read, so the record's rule holds on a router too: an address is `None` only while
the status is not `CONNECTED`, and `provisioning_mode` follows the addresses filled. The
resolver list is empty and `uptime_s` is `None` where the family prints neither. A family
with no documented session reset refuses `reset_session`; that includes one trigger family,
whose reference is read again before the `feat:` PR. No session configuration on the router.
Not registered, as P18.

**Mechanism**: extend
A split of an existing, unreleased protocol (rung 5): free now, a deprecation after 0.14.0.
Composing `WanConnection` whole would encode its `DHCP` and `STATIC` modes a second time
beside `RoutedInterfaces` and `DhcpClient`; a separate `PppSession` would be a second
`reset_session` and status vocabulary in one release.

**Placement**: promote (maintainer change) — `testprotocols.wan_session`,
`testprotocols.wan_connection`, `testprotocols.devices.router`; optional tier; a `SPLITS.md`
entry. A session state read is documented on 6 of 8, a reset on 5; the reset is not
documented on one trigger family.

**Affected**: `CpeGatewayDevice` (unreleased): no driver change; its unreleased changelog
row is amended and its design gets a dated delta.

**Neutrality evidence**: IOS-XE `show pppoe session` (session id, state; no reset command found);
Junos OS `show pppoe interfaces` (state, session id, uptime), `request pppoe disconnect` /
`connect`; Comware 7 `display pppoe-client session summary`, `reset pppoe-client` (no address or
uptime in the session read); RouterOS `/interface pppoe-client monitor` (`status`, `uptime`,
addresses; no redial command printed). Partly: VRP (session summary and `reset pppoe-client`; no
uptime); SR OS (a client only inside the virtual residential gateway); FortiOS (PPPoE as an
interface mode, `execute interface pppoe-reconnect`; no session read); OneOS6 (`show pppoe
interface status`, `clear interface dialer <n>`; no negotiated-address or uptime read found).

**Verification**: `reset_session` is a lever, confirmed as today by `get_wan_state` showing
the status leave `CONNECTED` and return.

*Amended 2026-12-05*: `WanStatus` gains `UNKNOWN`, the status `get_wan_state` reports for a
printed word the driver does not recognise, and `reset_session` is the family's documented
session reset only; see Design delta (2026-12-05).

## Out of scope

- the general track object, by which a feature other than the static route of P12 follows a
  probe, and the time a probe's state last changed (P12);
- a BGP transition or flap counter (P4): the families that print one count different things,
  so one field would hold several meanings;
- a write of a service's enabled state (P16): the families show no common shape, so it
  starts as a local definition in a consumer's plug-in and is promoted when a second family
  shows one;
- SNMP version 3 users (P17): they follow later, as one piece with a version 3 form of
  `SnmpClient`, which speaks version 2c only today;
- a write of a control-plane limit (P15); a clear of the NAT table or of any counter;
- an OSPF reset (P3); sFlow and a flow-cache read (P13); password, banner, timeout and
  stored-secret posture (P16); the IPv6 form of any item above;
- cellular and DSL writes (P18, P19), and PPP session configuration on a router (P20);
- any `testoperations` operation: the waits and sequences are for a separate review.

Each gets, or keeps, a `GAPS.md` pointer naming this proposal.

## Maintainer decisions (2026-12-04)

1. **P1**: outbound NAT lives on `NatRules`, shared with the SD-WAN appliance.
2. **P2**: the translations read is included.
3. **P9**: sparse records are accepted; `None` is "not published", and tests skip there.
4. **P15**: a counters-only read is accepted; limits are test-bed provisioning.
5. **P16**: the read-only list is accepted; the activation write starts local (see P16).
6. **P17**: communities only in 0.14.0; version 3 users follow with a v3 `SnmpClient`.
7. **P20**: the `WanSession` split is accepted.
8. **P14**: the combinations of `auto_negotiate` with the two values stand as drafted.
9. **P18**: generation-level technology; standalone or not as its own field. P19's
   `DslLineStatus` and its open-valued `mode` stand as drafted.

## Release and migration

- **All in 0.14.0**, already a MINOR release, before the archetype's first release. No
  deprecation and no register row: nothing released is renamed or retyped.
- *Breaking for driver authors*: P1 and P2 (`NatRules`), P3 (`Ospf`), P5
  (`NetworkProbe.icmp_can_reach`), P8 (`GatewayRedundancy`), P9 (`TrafficShaping`), each
  with its stub as the migration line. They reach released drivers of the SD-WAN appliance
  (P1, P2, P9), the L3 switch (P3, P8) and the host and CPE archetypes (P5).
- *Added*: P4, P6, P7 and P12's `StaticRoute.probe` (defaulted fields), P10 (the white-box
  extension and the field), P12 to P17 (new protocols and records), P18 to P20 (the tier
  protocols and capabilities).
- *Migration* for the three defaulted fields a write carries (P6, P7, `StaticRoute.probe`):
  a driver not yet updated must refuse a non-default value per value (`NotSupportedError`)
  rather than ignore it. The read-only fields of P4 and P10 need nothing: a driver fills
  them or leaves `None`.
- *Changed* (docstring only): `FirewallZones.set_zone_defaults` refuses `masquerade=True` on
  a device whose `NatRules` writes outbound rules (P1).
- Unreleased rows amended in place, never doubled: `ManagedRouterDevice` (six new core
  attributes: `probes`, `flow_export`, `port_link`, `control_plane`, `management_services`,
  `snmp_agent`), `ManagementService` (two members), `WanConnection` (extends `WanSession`),
  `OperatorLogin` (P11's sentence).
- `GAPS.md` entries closed, each naming its item: 2026-09-28 `ReachabilityProbe` (P12),
  `FlowExport` (P13), interface speed / duplex / auto-negotiation writes (P14), first-hop
  redundancy operational state (P8), `PppSession` with 2026-09-29 `PppRouterDevice` (P20);
  2026-10-06 `BgpPeerStatus` (P4); 2026-12-04 outbound source NAT (P1), OSPF neighbour-state
  read (P3), on-box ping (P5), secondary addresses (P6), per-class shaping counters, NAT
  translation read, tunnel reset (P9, P2, P10).
- `GAPS.md` entries narrowed to what is left out: 2026-09-28 SNMP-agent configuration (P17;
  version 3 users with a version 3 `SnmpClient`, and the interface operational-state half,
  stay), control-plane protection (P15;
  the write), management-plane posture (P16; secrets and defaults),
  `CellularRouterDevice` and `CellularWan` (P18; writes), 2026-09-29 `DslRouterDevice` and
  2026-09-28 `DslWan` (P19; writes). 2026-06-14 `Vrf` stays open and names P5, P7 and P12.
- A new `GAPS.md` entry, 2026-12-04, management-service activation write (P16): held as a
  local definition in a consumer's plug-in until a second family shows a common shape.
- `LEVELS.md` records `SiteToSiteVpnWhiteBox`; the NAT white-box, `TrafficShapingWhiteBox`
  and `GatewayRedundancyWhiteBox` candidates are withdrawn, naming P2, P9 and P8.
- The managed-router design document gets dated deltas, not a rewrite: section 6 (NAT,
  reachability, flow telemetry, the placement table, the SNMP source restriction), section 7
  (the candidates above), section 12 (rows M12, M15, M16, M19, M39 to M41, M43 to M45, M47,
  M50 and M51 move from `tier-staged` to `core` or `tier — <name>`; M45 names `WanSession`).
  The CPE gateway design gets one for P20.
- Reference corpus, before the `feat:` PR merges: the eight router drivers implement or
  refuse every member of P1 to P17, each with its cited source, and the tier members of P18
  to P20 on the families that have them; the five appliance drivers P1, P2, P7, P9 and
  `StaticRoute.probe` (and fill or leave `None` P4 and P10); the seven L3 switch columns P3,
  P6, P7, P8 and `StaticRoute.probe`. The host drivers P5 reaches are outside the corpus.
  `conformance` runs the corpus pinned to the `feat:` branch. Each implementation keeps the
  plugin driver shape and acknowledges every call: it checks the device's immediate
  response, raises on a rejection, requires a published positive acknowledgement and reads
  no state back after a write (`docs/archetypes/README.md`, "The reference corpus"). A
  refusal carries the cited source of the absence. This binds the `feat:` PR (review
  condition C7), as do the device checks of P3 and P5 and the `lossy:` lines of P7 and P12.
- P19 lands with the `feat:` PR only if the router reference drivers implement
  `DslWan.get_dsl_state` on at least five of the eight families, each cell with its source
  (review condition C6). Otherwise `DslRouterDevice` and `DslWan` stay `tier-staged`, their
  `GAPS.md` pointers of 2026-09-29 and 2026-09-28 stay as they are, and the changelog entry
  of the release names the tier as not shipped.

## Reviewer questions

0. **Neutrality.** Vendor names appear only in Neutrality evidence; the request is cited by
   intent id (the Summary table) and never quoted.
1. **Recorded decisions.** The proposal amends the managed-router design, and each item says
   where: deferred rows become core; two white-box raw reads become typed reads (P2, P9);
   `clear_security_associations` becomes `reset_tunnel` (P10); the forced-failover candidate
   is withdrawn (P8); no `PathMetrics` reuse (P12); the export protocol is a field (P13);
   the SNMP source restriction moves to the community (P17); `PppSession` becomes
   `WanSession`, and the session configuration of row M45 is dropped on the router (P20); a
   static route may follow a probe (P12). Tiers follow the evidence bar as amended on
   2026-10-19.
2. **Vendor and tool neutrality.** Each item grades all eight families of the design's
   ratified list and marks the partly documented and unsupported ones.
3. **Placement ladder.** Rung 1: P11. Rung 3: P4, P6, P7, and the field of P12. Rung 4: P10.
   Rung 5: P1, P2, P3, P5, P8, P9, P20. Rung 6: P12 to P19. Each item above rung 2 says why
   no lower fits; P16 walks rung 2 against the design's test-host scan.
4. **Correct home.** All in `testprotocols`; waits and sequences go to `testoperations`.
5. **Overlap with capability protocols.** Checked per item, and stated there: the zone
   `masquerade` flag (P1), `NetworkProbe` and `PathMetrics` (P12), `PortStatus` and
   `RoutedInterface` (P14), `AccessLists` (P15 to P17), `WanConnection` (P20).
6. **Overlap with operations.** None exists for these members, and none is proposed.
7. **One consumer, and why now.** The consumer is the approved request; the ratified family
   list, the evidence here and the reference corpus substitute for a second. Corpus impact:
   every core item is documented on a majority of the eight, and on all three trigger
   families with these exceptions, each partly documented there: P3 on one (the output
   fields), P5 on one (the size semantics are inferred), P6 on two (read from the
   configuration only), P11 on one (the per-level form), P12 on one (the state read), P13 on
   one (one version, no sampling), P14 on one (the read sample), P16 on all three (no single
   services read). P3 and P5 carry a device check as a condition of the `feat:` PR. The
   tiers: 7 of 8 (P18); 2 documented and 4 partly, a read with rates on 5 (P19); 6 for the
   read and 5 for the reset, which one trigger family does not document (P20). Why now:
   after 0.14.0 every addition to a router capability is a breaking row for released router
   drivers, and the `WanConnection` split is a deprecation.
8. **Every write verifiable.** Each write has its paired read: `set_outbound_rules` /
   `get_outbound_rules`; `set_probe`, `remove_probe` / `get_probe`, `list_probes`;
   `set_flow_export` / `get_flow_export`; `set_port_link` / `get_port_link`;
   `set_communities` / `get_communities` (access and sources; the string is a secret no read
   returns, verified by use); the fields of P6, P7 and P12 through the released reads. Two
   levers name their observation: `reset_tunnel` (the uptime of the association it tears
   down, or a capture of the new key exchange) and `reset_session` (the status). The list
   replaces, `set_probe` and `set_flow_export` carry the siblings' failure-outcome sentence.
   An optional field left `None` on a write reads back as the value the device holds (P12,
   P13).
9. **Precise types.** No `Any`, `object`, `dict` or bare tuple record. Closed sets are
   enums; `str` holds open values only (names, addresses, `class_name`, `mode`, `operator`,
   `plmn`). Each `source` is an address, never an interface. Absence is `X | None`.
10. **Proportionality.** Twenty items in one document because they have one origin (one
    request), one deadline (the archetype's first release) and one argument (free now,
    breaking later). Each item is small: nine protocols of one to five members, no
    transition code, no text/typed pair. Three enums have an `UNKNOWN` member
    (`OspfNeighborState`, `RedundancyState`, `DslLineStatus`) for a printed state outside
    the set, as `BgpSessionState` has; none has `OTHER` or a raw-word companion.
    `CellularTechnology` and `FlowExportProtocol` hold standard values only. Where the
    evidence or a test did not carry a field or a member, it was dropped (P4, P8, P12, P13,
    P16, P17).
11. **Method grain.** *Atomic*: the list replaces (P1, P17), and `set_probe` on a family
    that cannot edit a running probe, take several device steps on some families; the window
    is the siblings', stated per family as a `lossy:` line. `add_static_route` never moves a
    route across instances (P7). *Orthogonal*: two overlaps are named and kept apart: P1
    beside the zone `masquerade` flag, which `set_zone_defaults` refuses where `NatRules`
    writes outbound rules, and P17's `allowed_sources` beside the `management` binding.
    *Covered*: see question 7; a family left out refuses. *Orchestration*: no member waits
    and none prescribes a call order: `remove_probe` refuses while a route follows the
    probe.

## Round 2 — response to conditions

Every item above is revised in place. The maintainer agreed the resolutions on 2026-12-04.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | On a device whose `NatRules` writes outbound rules, `FirewallZones.set_zone_defaults` refuses `masquerade=True` per value; the sentence goes into both members. `FirewallZones` is in Affected (docstring only; the CPE and CPE gateway archetypes keep the flag). | P1 Proposed design, Affected; "Release and migration" |
| C2 (P10) | The first form: `VpnPeerStatus.uptime_seconds` is the time since the association that `reset_tunnel` tears down was established, and `None` where the family prints no time for that association. | P10 Proposed design, Placement |
| C3 (P12, P13) | `set_probe` and `set_flow_export` carry the failure-outcome sentence of the sibling writes. A family that replaces a probe by delete-and-re-create records the window in a `lossy:` line with its source; that line binds the `feat:` PR. | P12 and P13 Proposed design |
| C4 (P12) | `remove_probe` refuses with a `ValueError` naming the route while a static route follows the probe, and removes nothing. The call-order sentence is deleted. | P12 Proposed design |
| C5 (P16) | The item stays. Its Mechanism walks rung 2 against the design's recorded test-host scan and states why the scan does not serve the posture intent alone; the scan stays the complementary check. The Summary table gives that intent as I14, the id used here. | P16 Mechanism |
| C6 (P19) | Accepted as written: the tier lands with the `feat:` PR only on five of eight implementing reference drivers, each cell sourced; otherwise it stays `tier-staged` with its `GAPS.md` pointer and the release text says so. | P19 Placement; "Release and migration" |
| C7 (P1–P10, P12–P20) | Carried to the `feat:` PR (see Outcome): only its reference implementations can discharge it. The commitment is stated. | "Release and migration" |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P5) | A test that wants a source interface passes that interface's address from `RoutedInterfaces.get_interface`. | P5 Proposed design |
| N2 (P6) | Not applied. The sentence would prescribe how a driver computes a change (by difference), and no evidence shows that every family can write a set of addresses that way. The member keeps "replaces the set". | — |
| N3 (P7) | A family whose static-route name is the destination prefix refuses the same prefix in a second instance and records that in a `lossy:` line. | P7 Proposed design |
| N4 (P9) | The `direction` docstring cross-references `AclDirection`. | P9 Proposed design |
| N5 (P14) | The field comment names the two allowed values. | P14 Proposed design |
| N6 (P11) | The Mechanism text says what the item is: a docstring amendment of an unreleased protocol, with no signature change. The rung stays `driver-only`, the ladder's value for a change no signature carries. | P11 Mechanism |
| N7 (P18) | `nr_standalone` stays (maintainer decision 9); the Summary's principle names it as the one exception. | Summary |
| N8 (P19) | The item says that the tier stands on the evidence bar, not on the request. | P19 Placement; Summary table |
| N9 (P12) | While `ProbeState.reachable` is `None`, whether a bound route is installed is the family's; each driver records it in a `lossy:` line with its source, and a test waits for a verdict before it asserts on the route. | P12 Proposed design |

## Outcome

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-04 | C7 |
| P2 | accepted with conditions | 2026-12-04 | C7 |
| P3 | accepted with conditions | 2026-12-04 | C7; the item's device check. Waived in part, 2026-12-06: see Design delta (2026-12-05), "Maintainer waiver (2026-12-06), PR #115". |
| P4 | accepted with conditions | 2026-12-04 | C7 |
| P5 | accepted with conditions | 2026-12-04 | C7; the item's device check. Waived in part, 2026-12-06: see Design delta (2026-12-05), "Maintainer waiver (2026-12-06), PR #115". |
| P6 | accepted with conditions | 2026-12-04 | C7. Waived in part, 2026-12-06: see Design delta (2026-12-05), "Maintainer waiver (2026-12-06), PR #115". |
| P7 | accepted with conditions | 2026-12-04 | C7. Waived in part, 2026-12-06: see Design delta (2026-12-05), "Maintainer waiver (2026-12-06), PR #115". |
| P8 | accepted with conditions | 2026-12-04 | C7. Waived in part, 2026-12-06: see Design delta (2026-12-05), "Maintainer waiver (2026-12-06), PR #115". |
| P9 | accepted with conditions | 2026-12-04 | C7 |
| P10 | accepted with conditions | 2026-12-04 | C7 |
| P11 | accepted | 2026-12-04 | none |
| P12 | accepted with conditions | 2026-12-04 | C3 (the `lossy:` line), C7 |
| P13 | accepted with conditions | 2026-12-04 | C7. Waived in part, 2026-12-06: see Design delta (2026-12-05), "Maintainer waiver (2026-12-06), PR #115". |
| P14 | accepted with conditions | 2026-12-04 | C7 |
| P15 | accepted with conditions | 2026-12-04 | C7 |
| P16 | accepted with conditions | 2026-12-04 | C7 |
| P17 | accepted with conditions | 2026-12-04 | C7 |
| P18 | accepted with conditions | 2026-12-04 | C7 |
| P19 | accepted with conditions | 2026-12-04 | C6, C7 |
| P20 | accepted with conditions | 2026-12-04 | C7 |

*Amended 2026-12-05*: P1 was reshaped at the implementation PR (two member pairs); its
Outcome is recorded in Design delta (2026-12-05).

*Amended 2026-12-05*: P3 and P4 were reshaped at the implementation PR (a start indicator
beside the uptime); their Outcome is recorded in Design delta (2026-12-05).

*Amended 2026-12-05*: P7 was reshaped at the implementation PR (a route identified by its
name within its instance; `remove_static_route(name, vrf=None)`); its Outcome is recorded in
Design delta (2026-12-05).

*Amended 2026-12-05*: P9 was reshaped at the implementation PR (`ClassCounters` names a
shared queue and says where drops happened); its Outcome is recorded in Design delta
(2026-12-05).

*Amended 2026-12-05*: P10 was reshaped at the implementation PR (the uptime defined by the
association, with a start indicator; the reset tears down that association); its Outcome is
recorded in Design delta (2026-12-05).

*Amended 2026-12-05*: P12 was reshaped at the implementation PR (`ProbeState.verdict` over
`ProbeVerdict`); its Outcome is recorded in Design delta (2026-12-05).

*Amended 2026-12-05*: P20 was reshaped at the implementation PR (`WanStatus.UNKNOWN` for an
unrecognised status word; `reset_session` a documented session reset only); its Outcome is
recorded in Design delta (2026-12-05).

C1, C2, C4 and C5 are answered in this document, as is the sentence C3 asks for. C6, C7
and the `lossy:` line of C3 are carried to the `feat:` PR, which cites this document's path
(`docs/proposals/2026-12-04-managed-router-scope.md`) and the item ids P1–P20. The code
reviewer checks each implemented item against them: every router reference driver
implements each core member of P1 to P17 or refuses it with `NotSupportedError` and the
cited source of the absence; the tier members of P18 to P20 follow on the families that have
them; the appliance and L3-switch reference drivers do the same for the members that reach
them; and each implementation acknowledges the call (`docs/archetypes/README.md`, "The
reference corpus").

---

## Review response (testprotocols review team, 2026-12-04)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | sound `extend`; the router's second writer of outbound translation (`FirewallZones` masquerade) is left unrefused in the contract (C1); corpus (C7) |
| P2 | accept with conditions | yes | typed read replaces the white-box raw dump, argued; corpus (C7) |
| P3 | accept with conditions | yes | `Bgp.get_bgp_neighbors` form, RFC 2328 set + `UNKNOWN` as `BgpSessionState`; own device-check condition carried; corpus (C7) |
| P4 | accept with conditions | yes | rung 3 read-only field, confirms the `reset_session` lever; corpus (C7) |
| P5 | accept with conditions | yes | defaulted keyword-only inputs, the `import_configuration(replace=)` precedent; own device-check condition carried; corpus (C7) |
| P6 | accept with conditions | yes | rung 3, the `mtu` path; paired reads exist; corpus (C7) |
| P7 | accept with conditions | yes | the `Vrf` pre-designed field, on one record; corpus (C7) |
| P8 | accept with conditions | yes | separate status record, argued against a state field on the write record; corpus (C7) |
| P9 | accept with conditions | yes | typed counters; core bar met (5 of 8, every trigger family); corpus (C7) |
| P10 | accept with conditions | yes | white-box lever as `BgpWhiteBox`; the confirming uptime may belong to an association the reset does not tear down (C2); corpus (C7) |
| P11 | accept | yes | docstring sentences on an unreleased protocol; no signature change |
| P12 | accept with conditions | yes | new capability earned; `set_probe` failure outcome missing (C3); a call order prescribed for route and probe removal (C4); corpus (C7) |
| P13 | accept with conditions | yes | new capability earned; `set_flow_export` failure outcome missing (C3); corpus (C7) |
| P14 | accept with conditions | yes | new capability, rung 3 on `RoutedInterface` rightly rejected; corpus (C7) |
| P15 | accept with conditions | yes | counters-only read, `DeviceHealth` rejected for the CPE gateway's sake; corpus (C7) |
| P16 | accept with conditions | yes | the design's recorded test-host route for posture is not answered (C5); corpus (C7) |
| P17 | accept with conditions | yes | reopens the SNMP source-restriction decision with new evidence, argued; corpus (C7) |
| P18 | accept with conditions | heavier than needed | tier bar met (7 of 8); `nr_standalone` has no filling family (N7); corpus (C7) |
| P19 | accept with conditions | yes | tier bar met only at the edge; the count rests on partly documented cells (C6); corpus (C7) |
| P20 | accept with conditions | yes | split of an unreleased protocol, rung 5 free now; corpus (C7) |

### 0. Neutrality

Met. Every vendor and product name sits inside a **Neutrality evidence** paragraph (checked line by line). No organisation, site, host, address, person or ticket appears. The private request is cited by intent id only (I2 to I26), never quoted. `NETFLOW_V5` / `NETFLOW_V9` and "sFlow" are protocol names, not vendor names. The diff adds exactly one file under `docs/proposals/`, as `KIND=proposal` expects.

### 1. Recorded decisions

The proposal reopens several decisions of `docs/architecture/managed-router-protocol-design.md` and names each one under its item and in "Reviewer questions" 1. Each is argued:

- **Deferrals turned core.** The deferred rows are M19 (SNMP agent), M39 to M41 (speed/duplex writes, control-plane protection, management-plane posture), M47 (FHRP state), and `ReachabilityProbe` / `FlowExport` (§6). They were deferred for want of a consumer. The proposal names the approved request's intents as that consumer, which matches each deferral's trigger.
- **White-box raw reads made typed (P2, P9).** Argued: a test cannot assert across families on an opaque payload.
- **Probe result record (P12).** The design said `ReachabilityProbe` reuses `PathMetrics` (§6 "Reachability"). This is reversed with a stated reason: `jitter_ms` and `link_name` are required fields, and an echo probe has neither.
- **SNMP source restriction (P17).** The design put it on the `management` binding and rejected a per-service prefix list (§6 "Management-access filtering"). The new evidence is that all eight families attach a source list to the community, and that the router reference drivers refuse the SNMP binding. This is an explicit reopening.
- **`PppSession` replaced by a `WanSession` split (P20).** Argued: it avoids a second `reset_session` and a second status vocabulary.
- **One reason not answered (P16).** The design gave a reason for deferring management-plane posture (M41): "posture is a checklist, verified from the test host" (§6 placement table). P16 does not answer that reason; see question 3 and C5. Because the proposal does declare the deferral reopened, I am treating this as an unwalked ladder rung (a condition), not a silent reopening (a decline).

`GAPS.md` 2026-12-04 (outbound source NAT) asked the proposal to "decide one home" between `NatRules` and the zone `masquerade` flag. P1 decides it in prose, but not in the contract; see question 11 and C1.

### 2. Vendor and tool neutrality

The reviewed-family list is the design's eight families, ratified when the charter merged (#62, recorded in the design's review record). Every item grades all eight as documented, partly documented or not supported. I re-counted each item's denominators against its evidence paragraph, and they agree:

- P10: SR OS prints an absolute establishment time, which the item's own rule maps to `None`, so the uptime count is 4 of 8.
- P20: 6 of 8 for the read, 5 of 8 for the reset.

I tried to verify the P19 cells against published documentation with `WebFetch`, but the Junos OS ADSL reference no longer resolves (301, then 404). That cell stays unverified here, which is why C6 asks the reference drivers to settle the count.

### 3. Placement ladder walked

The rungs are named per item and match the designs:

- Rung 3 (defaulted field): P4, P6, P7, and P12's `StaticRoute.probe`.
- Rung 4 (white-box): P10.
- Rung 5 `extend`: P1, P2, P3, P5, P8, P9.
  - P5 adds defaulted keyword-only inputs to a released member. That is an `extend`, as `import_configuration(replace=)` and `AaaClient.add_server(protocol=)` were recorded in the design's placement table.
- Rung 5 split of an unreleased protocol: P20.
- Rung 6 (new capability): P12 to P19.

Checks of the cheaper rungs:

- **P1.** A defaulted inside-source field on `OneToManyNatRule` was rejected because it would give that record two meanings. Correct.
- **P14.** Fields on `RoutedInterface` were rejected because speed belongs to the physical port beneath several logical units. A member on `PortStatus` would break released drivers. Correct.
- **P15 and P16.** A member on `DeviceHealth` would reach the CPE gateway, which composes it. Correct.
- **P11.** The named Mechanism is "driver-only", but the item changes protocol docstrings (N6).
- **P16.** A cheaper rung was not tested. The design records that posture is verified from the test host: `NetworkProbe.tcp_can_connect` / `udp_can_reach` or `NmapScanner` toward each service port, a rung-2 reuse. Some reasons that path may fail: SNMP and TFTP are UDP and answer nothing without a valid request; reachability depends on the interface tested; the read excludes access filters, which a probe from the test host cannot separate. None of these is stated. Condition C5.

No other item missed a cheaper rung that I could find in `PUBLIC_MAIN` or the index.

### 4. Correct home

All items are contracts in `testprotocols`. No logic, waits or sequences are proposed. The waits are left to `testoperations` in a later review, as "Out of scope" says.

### 5. Overlap with capability protocols

Overlaps the document saw and settled:

- the zone `masquerade` flag (P1);
- `NetworkProbe` and `PathMetrics` (P12);
- `PortStatus` and `RoutedInterface` (P14);
- `AccessLists` with `ManagementBinding` (P15 to P17);
- `WanConnection` (P20);
- `RedundancyGroup.role` versus the observed state (P8).

Further checks of my own:

- `PortStatusEntry` carries the observed `speed_mbps` / `duplex`, read only. P14 keeps the write separate. No overlap.
- `PppoeCredentials.password` (required on a write, `None` on every read) is the precedent for P17's `SnmpCommunity.name`. The two are consistent.

No overlap was left unseen.

### 6. Overlap with operations

None. `testoperations.waiting.await_reachability` (and its helpers) calls `icmp_can_reach(target_ip)` positionally and passes none of P5's keywords. That matches the item's claim. No consumer reconstructs any of the proposed records.

### 7. One consumer, and why now

**Substitute accepted.** For core items P1 to P17, the substitute is the ratified eight-family list, the sourced evidence in each item, and the reference corpus, per `docs/archetypes/README.md` "The evidence bar". For tiers P18 to P20, it is matrix evidence on a majority of the ratified list.

**Core threshold** (every trigger family plus 5 of 8): met by every core item, counting partly documented cells as implementable with per-value refusals.

- P16 is the weakest case: 2 documented and 6 partly. The "partly" is the absence of a single read, which a driver composes from per-service reads, so it does not block.
- P3 and P5 already carry their own device-check conditions for the `feat:` PR; those stand.

**Tiers:**

- P18: 7 of 8.
- P20: 6 of 8 for the read, 5 for the reset.
- P19 rests on exactly 5 of 8 line-state reads. Two of them are ADSL only, and one prints no training-state spelling. That is at the bar with no margin (C6).
- P19 also cites no intent of the request. That is acceptable for a tier, whose bar is evidence rather than demand, but say so (N8).

**Why now:** before 0.14.0, additions to the router's own capabilities cost no released router driver anything. The released archetypes that pay are named per item with their stubs (appliance: P1, P2, P9; L3 switch: P3, P8; host and CPE archetypes: P5).

**Corpus impact** (reference corpus, commit beb8aab):

- The managed-router reference set reaches every capability P1 to P12 touch, across eight families. P13 to P20 are new.
- The SD-WAN appliance reference set reaches `NatRules`, `TrafficShaping`, `StaticRoutes`, `Bgp` and `SiteToSiteVpn` across five families. The proposal expects most to refuse P1, P2 and P9.
- The managed-switch reference set reaches `Ospf`, `GatewayRedundancy`, `RoutedInterfaces` and `StaticRoutes`.

On the router, each core member's count meets the threshold as graded above. The companion implementations must keep the driver shape and the acknowledgement rules. That is C7.

### 8. Every write verifiable

| Member | Paired read or confirming observation | Judgement |
| --- | --- | --- |
| `NatRules.set_outbound_rules` | `get_outbound_rules`; failure outcome of the sibling lists | met |
| `RoutedInterfaces.set_interface` (P6 field) | `get_interface` / `list_interfaces`; failure outcome already stated | met |
| `StaticRoutes.add_static_route` (P7, P12 fields) | `list_static_routes`; `RoutingRead` for the effect | met |
| `ReachabilityProbe.set_probe` / `remove_probe` | `get_probe` / `list_probes` | met with conditions (C3) |
| `FlowExport.set_flow_export` | `get_flow_export`; capture toward the collector | met with conditions (C3) |
| `PortLink.set_port_link` | `get_port_link`; `PortStatus` at both ends | met |
| `SnmpAgent.set_communities` | `get_communities` (access, sources); the string confirmed by use with `SnmpClient` | met: the `PppoeCredentials.password` precedent |
| `OperatorLogin` (P11 sentences) | the released paired reads | met |
| lever `SiteToSiteVpnWhiteBox.reset_tunnel` | `VpnPeerStatus.uptime_seconds` restarting, else a capture | met with conditions (C2) |
| lever `WanSession.reset_session` | `get_wan_state` leaving and returning to `CONNECTED` | met |

Notes on the table:

- **`set_probe` (P12)** takes several steps on at least one trigger family, where a scheduled probe cannot be edited and is deleted and re-created. On families that number their probes, it also allocates a number and writes a label. **`set_flow_export` (P13)** takes several steps on the trigger family that builds record, exporter, monitor and per-interface binding objects. Neither member's text states the failure outcome. The sentence the item does carry ("A field left `None`…") is about defaults, not failure.
- **`reset_tunnel` (P10):** the reset tears down "the family's" choice of key exchange and/or data associations, while `uptime_seconds` belongs to an association "the driver names". Nothing makes the two the same association. On a family where they differ, the named observation would not show the lever's effect.
- No member promises the resulting state or asks for a read-back.

### 9. Precise types

No `Any`, `object`, `dict` or bare-tuple record. Closed sets are enums: `OspfNeighborState`, `RedundancyState`, `FlowExportProtocol`, `SnmpAccess`, `CellularTechnology`, `DslLineStatus`, and the two new `ManagementService` members. Open values are `str` with the vocabulary named: `class_name`, `mode`, `operator`, `plmn`. Absence is `X | None`, with its meaning stated.

Two imprecisions, both notes:

- **P14:** `PortLinkConfig.duplex: Duplex | None` admits `Duplex.AUTO`, which the text refuses at run time (`ValueError`), so a type checker does not catch it (N5).
- **P9:** `ClassCounters.direction` reuses `AclDirection`, named for access lists (N4).

### 10. Proportionality

**Typing rules C1 to C6.** No item adds runtime code to `testprotocols` (C1, C5). Every new record is a plain frozen dataclass. There is no text/typed twin (C3), and no released `str` is retyped (C4).

**Enums with `UNKNOWN`.** Three enums carry an `UNKNOWN` member. Each is over a set the contract defines (the RFC 2328 states, active/standby/init, up/training/down), with `BgpSessionState` as the precedent. None has `OTHER` or a raw-word companion, so they are proportionate. `FlowExportProtocol` and `CellularTechnology` enumerate standards, not vendor words.

**What a type checker gains:**

- P3, P8, P9, P15: a driver returning a free word for a state or a counter.
- P5, P14, P17: a caller passing an out-of-set value.
- P2, P12, P13, P16 to P20: a missing member.

**Costs:** no deprecation period, because nothing released is retyped. Stubs fall on the released appliance, switch, host and CPE drivers, as listed.

**Heavier than needed:** only P18's `nr_standalone`. No reviewed family's documented read fills it, which contradicts the Summary's principle "no field that no reviewed family can fill" (N7). That is a note.

### 11. Method grain

- **Atomic.**
  - P1 and P17 replace lists with the siblings' failure-outcome sentence, and their windows are recorded per family as `lossy:` lines. No finding.
  - P6 does not say that a secondary address present before and after a `set_interface` stays bound during it (N2).
  - P12's delete-and-re-create on a family that cannot edit a scheduled probe leaves a window in which a bound static route is withdrawn. "Reviewer questions" 11 promises a `lossy:` line for it; C3 binds that to the `feat:` PR.
- **Orthogonal.**
  - **P1, outbound translation.** `ManagedRouterDevice` composes both `NatRules` and `FirewallZones`, so two members write outbound translation on one archetype: `set_outbound_rules` and the `masquerade` keyword of `FirewallZones.set_zone_defaults`. The item assigns the concern to `NatRules` on routers ("a router family writes outbound translation through this member only"). But it leaves the `FirewallZones` text unchanged, so the contract still lets a router driver implement `masquerade=True`. The split must be in the members' text (C1).
  - **P17.** `allowed_sources` beside the `management` binding writes two different objects, and the item says neither writes the other's. No finding.
  - **P14.** The write is separate from the `PortStatus` read. No finding.
- **Covered.** Families that lack a member refuse it, per item. P19's coverage is at the bar (C6).
- **Orchestration.** No member waits. The probe verdict wait is left to `testoperations`.
  - **P12 prescribes a call order:** "a test removes the route before the probe". The contract prescribes no call order. Instead, `remove_probe`'s text must state what it does to a probe a static route follows, per family: refuse it, or remove it and withdraw the route (C4).

### Conditions

- **C1 (P1):** State in the contract that on a device whose `NatRules` writes outbound rules, `FirewallZones.set_zone_defaults` refuses `masquerade=True` per value. Put the sentence in `set_zone_defaults` (or `ZoneConfig.masquerade`) and in `set_outbound_rules`. Add `FirewallZones` to **Affected** (a docstring sentence, no signature change; the CPE and CPE gateway archetypes keep the flag). This settles the `GAPS.md` 2026-12-04 "one home" note in the contract rather than in prose.
- **C2 (P10):** Tie the confirming observation to the lever. Do one of the following in the `reset_tunnel` and `VpnPeerStatus.uptime_seconds` text:
  - state that `uptime_seconds` is the time of the association `reset_tunnel` tears down, `None` where the family prints no time for that association; or
  - state that `reset_tunnel` tears down at least the association whose uptime the family reports.
- **C3 (P12, P13):** Give `ReachabilityProbe.set_probe` and `FlowExport.set_flow_export` the failure-outcome sentence of the sibling writes: a write rejected at any step raises naming the step, and the driver puts nothing back; the state is then the as-found probe or export where the family commits atomically, otherwise the steps applied before the rejection. Each family that replaces a probe by delete-and-re-create records, in a `lossy:` line with its source, the window in which a route bound to the probe is withdrawn.
- **C4 (P12):** Replace "a test removes the route before the probe" with what `remove_probe` does when a static route follows the probe. Either it refuses (`ValueError` naming the route) or it removes the probe and the route is withdrawn. If the families differ, make it a per-family `lossy:` line. Do not prescribe a call order.
- **C5 (P16):** Walk the ladder against the design's recorded placement of posture: "verified from the test host" (M41, §6 placement table). State why `NetworkProbe` / `NmapScanner` from a test host does not serve I15 (for example: UDP services that answer nothing without a valid request; per-interface reachability; filters the read excludes). If it does serve the intent, drop the item and keep the deferral.
- **C6 (P19):** The tier lands with the `feat:` PR only if the router reference drivers implement `DslWan.get_dsl_state` on at least five of the eight families, each cell with its source. Otherwise it stays `tier-staged` with its `GAPS.md` 2026-09-29 pointer, and the release text says so. The count is 5 of 8, with two ADSL-only and one lacking a printed state spelling, and it could not be verified here.
- **C7 (P1–P10, P12–P20):** Before the `feat:` PR merges, every router reference driver implements each core member of P1 to P17, or refuses it with `NotSupportedError` and the cited source of the absence. The tier members of P18 to P20 follow the same rule on the families that have them. The appliance and L3-switch reference drivers do the same for the members the item reaches, as "Release and migration" lists. Each implementation keeps the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus"). P3's and P5's own device checks stand as written.

### Notes

- **N1 (P5):** The intent and `GAPS.md` 2026-12-04 ask for a source *interface*; the member takes a source address only. Say in the docstring that a test wanting an interface passes that interface's address from `RoutedInterfaces.get_interface`.
- **N2 (P6):** Consider stating that `set_interface` keeps a secondary address bound while it is present both before and after the write: change by difference, never remove-all-then-add.
- **N3 (P7):** On a family whose static-route name is the destination prefix, the same prefix cannot exist in two instances (the second `add_static_route` is refused). Record that as a per-family loss so a segmentation test with overlapping prefixes knows to skip there.
- **N4 (P9):** `AclDirection` is reused for shaping-counter direction. That is acceptable, but a one-line docstring cross-reference would help a reader looking for the type.
- **N5 (P14):** `Duplex.AUTO` is refused at run time. A comment on the field naming the two allowed values is enough. A narrower enum would be heavier than it is worth.
- **N6 (P11):** The Mechanism reads "driver-only", but the item amends protocol docstrings. "Docstring amendment of an unreleased protocol, no signature change" describes it more exactly. There is still no cost to any driver.
- **N7 (P18):** `nr_standalone` contradicts the Summary's "no field that no reviewed family can fill"; maintainer decision 9 records the choice. Either add the exception to the Summary bullet, or drop the field until a family's read prints the mode and keep a `GAPS.md` pointer.
- **N8 (P19):** The intent table gives P19 no intent. Say plainly that the tier stands on the evidence bar (a majority of the ratified list), not on the request.
- **N9 (P12):** State what a bound route does while `ProbeState.reachable` is `None` (no result yet). Families differ on a track's initial state.

## Design delta (2026-12-05)

A reshape at the implementation PR (#115), recorded per `docs/proposals/README.md` ("After
the review"). It changes the signatures and models of P1, P3, P4, P7, P9, P10, P12 and P20
only; no other item changes, and the sections above stand as records and are not edited, except the
dated pointers to this section under P1, P3, P4, P7, P9, P10, P12 and P20 and under Outcome,
and the waiver notes in the Outcome table's last column (2026-12-06).
Records only, no signature or model change: the implementation PR also adds caller-error
(`ValueError`) and `KeyError` sentences to members of P12 and P13, under the driver-facing
rules of `docs/archetypes/README.md`.
Adopted 2026-12-05 (maintainer decision): the driver-facing rule "Read and write reach"
(`docs/archetypes/README.md`), a paired read and write reach the same parameters. It binds
the members the release that adds it adds and the members not yet released; a released
member is brought under it by the released-members proposal announced in PR #115, and until
then keeps the behaviour its docstring states.

| Item | Change | Outcome | Date |
| --- | --- | --- | --- |
| P1 | Outbound source NAT is two member pairs with one meaning each. `set_outbound_rules` / `get_outbound_rules` over `OutboundNatRule` keep their signatures and serve a device whose outbound source translation is a table of rules: the list is the rules the member manages, the rules that carry the driver's name mark (a name the driver gives every rule it creates, stated by the driver); a rule without the mark is neither listed nor changed, whoever created it, and a rule with the mark is the member's, whoever created it (the exception for a mark the driver writes in `docs/archetypes/README.md`, "Read and write reach"; maintainer decision 2026-12-05); the empty list means it holds no rule, not that nothing is translated. New: `get_uplink_translation() -> list[UplinkTranslation]` and `set_uplink_translation(uplink: str, enabled: bool) -> None` over the new frozen record `UplinkTranslation(uplink: str, state: UplinkTranslationState | None)` and the new enum `UplinkTranslationState` (`OWN_ADDRESS`, `UNTRANSLATED`, `OTHER`, and `UNKNOWN` for a translation word the driver does not recognise, never raised and never mapped, maintainer decision 2026-12-06) in `testprotocols.models.router`, for a device whose outbound source translation is a setting of each uplink: every uplink the device holds is listed with its state, a default the device holds included, `None` meaning only that the device does not publish the state of that uplink; `enabled=True` sets `OWN_ADDRESS` and `enabled=False` `UNTRANSLATED`, a write changes that uplink only, and an uplink whose state is `OTHER`, `UNKNOWN` or `None` is refused per value (`NotSupportedError`) before any write, naming the state. A device of the other kind refuses a pair whole with `NotSupportedError`. | accepted (reshaped at the implementation PR) | 2026-12-05 |
| P3 | A start indicator beside the uptime. `OspfNeighborStatus` gains `uptime_start: UptimeStart \| None = None`, directly after `uptime_seconds` (unchanged), over the new enum `UptimeStart` (`ESTABLISHED = "established"`, `EARLIER = "earlier"`, `UNSTATED = "unstated"`) in `testprotocols.models.sdwan_appliance`, re-exported by `testprotocols.models.switch_routing` and `testprotocols.models`. `uptime_seconds` is the up time the family prints for the neighbour; `uptime_start` says what started its clock: `ESTABLISHED`, the adjacency last reached `FULL` (`TWO_WAY` where that is its final state); `EARLIER`, an earlier stage of the same adjacency, never shorter and restarting on every loss; `UNSTATED`, the family's documentation does not say. `uptime_start` is set exactly when `uptime_seconds` is set; a driver never fills one without the other, never derives the time, and reports `ESTABLISHED` only where the family's documentation states that start. The earlier rule that a time from another start leaves the field `None` is withdrawn. | accepted (reshaped at the implementation PR) | 2026-12-05 |
| P4 | The same start indicator on `BgpPeerStatus`: `uptime_start: UptimeStart \| None = None`, directly after `uptime_seconds` (unchanged); `ESTABLISHED`, the session last reached `ESTABLISHED`; `EARLIER`, an earlier stage of the same session (the transport connection it runs on), never shorter and restarting on every loss; `UNSTATED` as for P3. The same set-together, no-derivation and `ESTABLISHED`-only-where-documented rules; the rule that a time for another span leaves the field `None` is withdrawn. | accepted (reshaped at the implementation PR) | 2026-12-05 |
| P7 | A static route is identified by its name within its routing instance. `add_static_route(route)` creates the route, or updates it in place if a route named `route.name` exists in `route.vrf` (`None` = the main table); a route of the same name in another instance is a different route and is not touched. `StaticRoutes.remove_static_route(name: str, vrf: str \| None = None) -> None` (released member, new defaulted parameter): removes the route of that name in that instance; `vrf=None` is the main table, whose own name the family refuses per value; a `vrf` the device does not hold raises `KeyError`; a name not held in that instance raises `KeyError` as before; routes of that name in other instances are not touched. `list_static_routes` lists every instance, each route with its `vrf`, `(vrf, name)` unique. Withdrawn: `name` as the one handle across instances, the `ValueError` for a name held in another instance, and, on a family whose route name is the destination prefix, the per-value refusal of a prefix held in another instance: there the name is the prefix within the instance. | accepted (reshaped at the implementation PR) | 2026-12-05 |
| P9 | The class counters name a shared queue and say where drops happened. `ClassCounters` keeps its fields, order and names and gains, appended and defaulted to `None`: `queue: str \| None` (the queue the record's queue-level counters belong to where the family counts per queue; two records naming the same queue share those counters, and such a queue may also count traffic the device's own classifiers put there; `None`: every counter in the record is the class's own), `limiter_dropped_packets` / `limiter_dropped_bytes: int \| None` (discarded by the class's own rate limiter, always the class's own) `queue_dropped_packets` / `queue_dropped_bytes: int \| None` (discarded in the queue: tail, early and rate-limit drops of the queue; the class's own where `queue` is `None`, shared otherwise) and `queue_matched_packets` / `queue_matched_bytes: int \| None` (the traffic the queue received, shared likewise). `dropped_*` is the family's printed total for the class itself, set only where the family prints one; a driver never adds parts to make it (`None` on a family that counts per queue). `matched_*` is strictly the class's own classified traffic, `None` where the family prints none for the class itself, as on a family that counts per queue. `get_class_counters`: a family that counts per queue says so through `queue`, replacing "its driver states that"; a test that needs exact per-class figures requires `queue` to be `None` or uses `matched_*` and the limiter fields. | accepted (reshaped at the implementation PR) | 2026-12-05 |
| P10 | The uptime is defined by the association, and carries the same start indicator. `VpnPeerStatus` gains `uptime_start: UptimeStart \| None = None`, directly after `uptime_seconds` (unchanged in name, type, position and default). `uptime_seconds` is the up time the family prints for the association with the peer that a tunnel reset tears down (the key-exchange association), whether or not the family offers `reset_tunnel`; where it does, the read confirms it. `ESTABLISHED` where the family's documentation states the printed time belongs to that association and starts at its establishment; `UNSTATED` where the family prints a peer up time without stating which association it belongs to or what starts it; `EARLIER` is not used on this record. A time known to belong to another association (one replaced at every rekey), a remaining lifetime or a time of day leaves both `None`. The same set-together rule as P3 and P4; `UptimeStart`'s docstring gains one sentence for this record. `reset_tunnel` has one meaning: it tears down the key-exchange association with the peer, and with it everything negotiated under it, so the tunnel is re-established from the key exchange; a family that can only clear the data associations of a peer refuses the member (`NotSupportedError`, nothing sent). The sentence that what a reset tears down is the family's is withdrawn, so the read confirms the lever on every family that offers it: `uptime_seconds` restarts where the family prints it. | accepted (reshaped at the implementation PR) | 2026-12-05 |
| P12 | The probe verdict says what it means. `ProbeState.reachable: bool \| None` is replaced, in the same first position, by `verdict: ProbeVerdict \| None` over the new enum `ProbeVerdict` (`REACHABLE = "reachable"`, `UNREACHABLE = "unreachable"`, `PENDING = "pending"`, the probe held and no result yet) in `testprotocols.models.router`, re-exported by `testprotocols.models`. `None` has one meaning: the family publishes no verdict of its own for this probe; the driver never derives one (not from loss, a threshold or any other field). `rtt_ms` and `loss_percent` are unchanged; a family that prints figures but no verdict returns them with `verdict=None`, so a test that needs a verdict fails at once instead of waiting. `StaticRoute.probe`'s sentence on the time before a result reads `ProbeVerdict.PENDING`. `UNREACHABLE` means the probe ran and found the target unreachable: a family whose own verdict word covers both ("down" before the first result) reports `UNREACHABLE` only where a second documented value of the same read shows a result exists, `PENDING` where that value shows none, and the new member `NOT_REACHED = "not_reached"` (after `UNREACHABLE`) where it cannot tell the two apart; never `None`, which keeps its one meaning, as the family does publish a verdict. A test that needs "the probe ran and failed" requires `UNREACHABLE`. New last field `figures_span: ProbeSpan \| None = None` over the new enum `ProbeSpan` (`LATEST_ECHO`, `LAST_ROUND`, `CURRENT_ROUND`, `WINDOW`, `UNSTATED`), re-exported: set exactly when at least one figure is set; both figures of one read cover the same span, and where a family prints them over different spans the driver reports the one whose span it can state and leaves the other `None`. | accepted (reshaped at the implementation PR) | 2026-12-05 |
| P20 | `WanStatus` (in `testprotocols.models.cpe_gateway`, unreleased) gains `UNKNOWN = "unknown"`, its last member: the device printed a status this contract has no member for. `get_wan_state`, on every archetype, reports a printed status word the driver does not recognise as `WanStatus.UNKNOWN`: the driver never raises for it and never reports it as another status; a reply that carries no status at all raises. The rule that an unmappable status raises, scoped to routers, is withdrawn. A session that is up while its interface holds no address yet still reads `CONNECTING` on a router. `WanStatus`'s docstring names the set as the TR-181 connection-status set plus `UNKNOWN`. | accepted (reshaped at the implementation PR) | 2026-12-05 |
| P20 | `reset_session` has one meaning, on a gateway as on a router: the family's documented session reset. A family whose only way to make the session redial is an administrative down and up refuses the member (`NotSupportedError`, nothing sent); that lever is, on a gateway, `wan_admin` (`WanLinkAdmin`: down, then up), and on a router the interface's administrative state (`RoutedInterface.enabled`, written by `RoutedInterfaces.set_interface`). The administrative toggle is a different lever with a different failure state, and the router already has one writer for it, so `WanLinkAdmin` stays off the router (`SPLITS.md` 2026-09-28). Signature unchanged. | accepted (reshaped at the implementation PR) | 2026-12-05 |

**Why.** One member read two ways across device kinds in the reference drivers: the rules
the driver manages on a device with a rule table, and the translation state of each uplink
on a device where translation is a setting of the uplink. The maintainer chose one meaning
per member and a whole-member refusal over a portable ambiguous member (2026-12-05): an
ambiguous implementation that passes is harder to catch than an unambiguous one that fails
loudly, and the test design knows which kind of device it targets. The uplink's state is a
three-way value (maintainer decision 2026-12-05): a true/false value could state neither a
pool-translated uplink nor one whose state the device does not publish, so one driver raised
and another would have had to raise or hide an uplink.

**P1 *Affected*, as now read.** `ManagedRouterDevice` (unreleased) and
`SdwanApplianceDevice` (released). *Breaking for driver authors*: a released appliance
driver adds the four members, implementing the pair that fits its device and the stub
`raise NotSupportedError("outbound NAT rules")` in each member of the other pair, or the
stub in all four. `FirewallZones` (released): unchanged from P1, one docstring sentence on
`set_zone_defaults`, no signature change; no CPE or CPE gateway driver changes.

**What stands.** P1's Need, Mechanism, Placement, Neutrality evidence and Verification
(`get_outbound_rules` is the paired read of `set_outbound_rules`; `get_uplink_translation`
is the paired read of `set_uplink_translation`), the one-writer sentence and C1. The
one-writer sentence is widened to both pairs on 2026-12-06 (managed-router design §6,
"2026-12-06 — one writer covers both pairs").

**Why (P3, P4).** Devices print the up time of an OSPF neighbour or a BGP peer for different
spans: some from the established state, some from an earlier stage, some without saying. The
maintainer chose a value that carries its meaning over a strict single meaning (a device
that prints another span reads `None`) or a loose one (any printed span) (2026-12-05).

**P3 and P4 *Affected*, as now read.** P3: as P3 states; `OspfNeighborStatus` is unreleased,
so the field is part of the new record. P4: every archetype that composes `Bgp`, as P4
states; `uptime_start` is defaulted and `uptime_seconds` is unreleased, so no driver must
change. A test that compares two reads for "was it lost in between" holds for `ESTABLISHED`
and `EARLIER`; for `UNSTATED` it rests on the family restarting the clock on a loss, which
the documentation does not state.

**What stands (P3, P4).** The Need, Mechanism, Placement, Neutrality evidence and
Verification of both items; `uptime_seconds` keeps its name, type, position and default, and
is `None` while the adjacency or session is not established and where the family prints no
up time.

**Why (P7).** Devices key a static route by its instance and its prefix; a name is a label.
Uniqueness of the name across the whole device was a constraint of this contract only, and on
a family whose route name is the prefix it refused the same prefix in a second instance, which
is what instances are for. The maintainer chose to be specific: a route is identified by its
name and its instance (2026-12-05).

**P7 *Affected*, as now read.** `remove_static_route` is a released member: every
`StaticRoutes` driver adds the defaulted `vrf` parameter (CHANGELOG, *Breaking for driver
authors*); a caller of the released form is unaffected and removes from the main table. A
driver that refused a name or prefix held in another instance accepts it as another route.

**What stands (P7).** The Need, Mechanism, Placement, Neutrality evidence and Verification;
`StaticRoute`'s fields, their order and defaults; the instance must exist and is not created;
a family that cannot write a route into an instance refuses a non-`None` `vrf` per value.

**Why (P9).** Rules that share a queue read one counter, and the record gave no sign of it,
so a test asserting on one class read every class's traffic in that queue. One driver summed
the rule's own limiter drops with the shared queue drops into `dropped_*`, a figure that was
neither the class's nor the queue's. The maintainer chose to name the queue and keep each drop
where it happened (2026-12-05). `matched_*` then still had two meanings, the class's own on one
family and the queue's on another, so the queue's figure became `queue_matched_*` and
`matched_*` the class's own only (2026-12-05).

**P9 *Affected*, as now read.** `ClassCounters` is unreleased; `get_class_counters` is a new
member. A driver of a family that counts per queue fills `queue`, `queue_matched_*` and
`queue_dropped_*` and leaves `matched_*` and `dropped_*` `None`; a driver whose class polices fills `limiter_dropped_*`; no driver
sums parts into `dropped_*`.

**What stands (P9).** The Need, Mechanism, Placement, Neutrality evidence and Verification;
the signature of `get_class_counters`, the existing fields of `ClassCounters` in their order,
`direction` reusing `AclDirection`, no clear member, and the whole-member refusal.

**Why (P10).** As accepted, the uptime was defined by the lever: the time since the
association `reset_tunnel` tears down was established. A family without the lever then had no
definition for the field, and a family whose printed time states no start had none either. The
maintainer chose one meaning per member and a value that carries its meaning: the field is
defined by the association, and `uptime_start` says whether the documentation states its start
(2026-12-05). The reset then had to tear down that same association, or the read would not
confirm it: the maintainer gave `reset_tunnel` one meaning, the key-exchange association, and
a family that can only clear data associations refuses it (2026-12-05).

**P10 *Affected*, as now read.** As P10 states: `uptime_start` is defaulted and
`uptime_seconds` is unreleased, so no driver must change for the field; a driver that fills
`uptime_seconds` fills `uptime_start` with it. `SiteToSiteVpnWhiteBox` is unreleased: a driver
whose per-peer reset clears only the data associations refuses `reset_tunnel`.

**What stands (P10).** The Need, Mechanism, Placement, Neutrality evidence and Verification;
`reset_tunnel(peer)`'s signature, the per-peer and `KeyError` sentences; `uptime_seconds` keeps its name, type, position and
default, and a driver never computes an uptime.

**Why (P12).** `None` had to carry both "no result yet" and "no verdict published", so a
family that prints a probe's figures but no verdict of its own could not report them: it
refused the whole read, or a test would wait on a `None` that never changes. With a pending
member, `None` keeps one meaning and the figures stay readable (2026-12-05). The figures
covered four different spans across families, so a threshold assertion after an impairment
was timing-dependent per family; and two families reported a probe as unreachable before it
had run (2026-12-05).

**P12 *Affected*, as now read.** `ProbeState` is unreleased: a driver fills `verdict` from the
family's own verdict, `PENDING` before the first result, and `None` with the figures where the
family publishes no verdict, and `NOT_REACHED` where the family's word cannot tell a probe
that has not run from an unreachable target; it fills `figures_span` beside any figure it reports.

**What stands (P12).** The Need, Mechanism, Placement, Neutrality evidence and Verification;
`ProbeConfig`, the members of `ReachabilityProbe`, `rtt_ms` and `loss_percent`, and the record
not reusing `PathMetrics`.

**Why (P20).** A status word the driver did not recognise raised on a router and was not
addressed on a gateway, so one read had two behaviours, and a raise hid the device's state
from the test. The maintainer chose a value that carries its meaning: the word is reported as
`UNKNOWN`, never guessed as another status, and a reply that carries no status is the one case
that fails loudly (2026-12-05).

**P20 *Affected*, as now read.** As P20 states; `WanStatus` is unreleased, so the member is
part of the new enum. A driver that raised for an unrecognised word reports `UNKNOWN`
instead. A router driver whose `reset_session` takes the interface administratively down and up
refuses the member instead.

**Why (P20, the session reset).** On one router family the session could be made to redial
only by taking the interface administratively down and up. That is a different lever with a
different failure state (an interface left down when the second step is rejected, not a
session left down); folding it into `reset_session` would give the member two meanings. The
maintainer kept one meaning per member and a wrong call that fails loudly, and pointed to the
lever each archetype already has; on a router the interface's administrative state keeps its
one writer, `RoutedInterfaces.set_interface` (2026-12-05).

**What stands (P20).** The Need, Mechanism, Placement, Neutrality evidence and
Verification; `WanSession`'s split from `WanConnection`, both signatures and
`WanConnectionState`.

**Maintainer waiver (2026-12-06), PR #115.** The maintainer relaxes these bindings of the
Outcome for this `feat:` PR; every other binding stands. Each waived refusal stays a refusal
(`NotSupportedError`) until the evidence named arrives, and lifting it is a driver change, not a
contract change.

| Item | Binding | Waiver |
| --- | --- | --- |
| P3 | The item's device check: the first recorded device output of the family whose OSPF neighbour read is partly documented | Waived; that family refuses `Ospf.get_ospf_neighbors` until an output is recorded. |
| P5 | The item's device check of the `size` conversion | Waived; the conversion stays an `inferred:` line. |
| P13 | C7's cited absence for a refusal that rests on a document not reached: `FlowExport.set_flow_export` and `get_flow_export` on one router family | Waived; both stay refused pending the document. |
| P3 | The same, on one L3-switch column: the OSPF neighbour read | Waived; it stays refused pending the document. |
| P8 | The same, on that column: `GatewayRedundancy.get_group_status` | Waived; it stays refused pending the document. |
| P7 | The same, on that column: a non-`None` `StaticRoute.vrf` | Waived; it stays refused per value pending the document. |
| P6 | The same, on that column: a non-empty `RoutedInterface.secondary_addresses` | Waived; it stays refused per value pending the document. |
