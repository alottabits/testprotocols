# Proposal: unambiguous members

| Field | Value |
| --- | --- |
| Date | 2026-12-05 |
| Use case | `pre-release-sweep` — give each released member whose meaning differs by device group one meaning, before 0.14.0 |
| Round | 2 |
| Status | `accepted with conditions` |

## Summary

A cross-archetype sweep of the contracts against the reference drivers (2026-12-05, before the
0.14.0 release) looked for members that hold a different meaning on different device groups,
where a test passes on one group and is silently wrong on another. This proposal carries the six
findings that change members released in 0.13.0 (P1 to P6), three items that bring released
members under the public rules the sweep produced (P7 to P9), and one that gives the result-only
state enums new in 0.14.0 their cannot-tell member before the release (P10). Round 2 adds P11,
the overlay metrics read per session, which the maintainer decided to fix here on the review of
round 1. The maintainer has decided every item (2026-12-06, three walk-throughs); what is left
is the device checks at the end. The other findings on records new in 0.14.0
were handled in the managed-router scope work (PR #115) and are not repeated here.

The items apply the maintainer's rules of 2026-12-05:

> one meaning per member — split it, or the group that does not fit refuses; a value carries
> its meaning (no `None` / `0` / `""` / bool with two meanings; an unrecognised device word
> reads as an unknown member, never raised, never mapped to a real state); ask for what the
> caller can choose, tag what the device fixes; identity is the device's own key with every
> part that makes it unique; nothing invented, derived or summed by a driver.

They are public, merged in PR #116, as question 12, "Unambiguous members", of
`docs/proposals/README.md`, with its four checks (One meaning, Values carry their meaning, Ask
or tag, Identity) and its three checks of an operation (Cannot-tell values, The caller's choice,
No mixed figures); the driver-facing rules "Read and write reach", "Unrecognised word" and
"Nothing derived" of `docs/archetypes/README.md`; and "The cannot-tell member" of
`docs/architecture/precise-types-design.md`. Question 12 makes a defect in a released member
a note and its correction a rung-5 change; this proposal is that correction, and each item
names the check it rests on.

| Item | Member | Released in 0.13.0 | Question 12 check | Mechanism |
| --- | --- | --- | --- | --- |
| P1 | `TrafficShaping` uplink bandwidth: a limit, and a new declared-capacity pair | `set_uplink_bandwidth`, `get_uplink_bandwidth` | One meaning | extend |
| P2 | `UplinkState` / `UplinkStatus`: usability only, the role and the basis beside it | both | Values carry their meaning; Ask or tag | deprecate |
| P3 | the uplink name, one identity in every member; `UplinkStatus.transport`; `Router.get_link_health(uplink)` | every member named | Identity | deprecate |
| P4 | `UplinkSelectionSettings` and the default uplink: values that carry their meaning | the record, `get_default_uplink`, `set_default_uplink` | Values carry their meaning | deprecate |
| P5 | `SwitchQos.set_rules`: a required port scope; `set_trust_mode` sets trust only | `set_rules`, `set_trust_mode` | Ask or tag; One meaning | extend |
| P6 | VPN peer identity: one name per site, one record per session, the device's complete key; `testoperations.homing` per record | `VpnPeerStatus`, `VpnHub`, `HomeDetails` | Identity; Cannot-tell values | deprecate |
| P7 | released paired reads and writes under "Read and write reach" | the pairs listed in the item | One meaning (the rule) | extend |
| P8 | `BgpSessionState`: non-FSM words and the administrative stop; the cannot-tell `UNKNOWN` of released result enums; `StpMode` recorded for a split | `BgpSessionState`, `BgpPeerStatus`, `VpnPeerState`, `UplinkState`, `StpMode` | Values carry their meaning | extend |
| P9 | `RouteOrigin`: a member for every printed origin; `UNKNOWN` = the origin is not known | `RouteOrigin`, `RouteEntry.origin` | Values carry their meaning | extend |
| P10 | `UNKNOWN` on the result-only state enums new in 0.14.0 | none (all new in 0.14.0) | Values carry their meaning | extend |
| P11 | `SiteToSiteVpn.get_vpn_session_metrics`: overlay metrics per session, on the peer record's key; `get_vpn_path_metrics` deprecated | `get_vpn_path_metrics` | Identity; One meaning | extend |

Release status is read from the tag `v0.13.0`. Several members these items touch are new
since then (`get_uplink_limits`, `BandwidthLimit`, `SwitchQos.get_trust_mode`,
`SiteToSiteVpnWhiteBox.reset_tunnel`, the uptime fields of `VpnPeerStatus`, the NAT
`UplinkTranslation` and `OutboundNatRule` records, the enums of P10, `BridgeConfig`); they
change here without a deprecation.
Vendor and tool names appear only in Neutrality evidence. A "device group" below is a set of
reviewed families that express the member the same way.

## Items

### P1 — capability protocol `TrafficShaping`: uplink limit and declared capacity

**Item**: `P1`, capability protocol (`TrafficShaping`, released) and model.

**Need**: `set_uplink_bandwidth` holds two meanings. On one group it writes a limit the device
enforces: a shaper or policer caps the uplink's traffic. On the other it writes the link's
declared capacity: the figure the device schedules or steers against, which caps nothing. A
third case writes the uplink direction as a limit and the downlink direction as a reference
figure that limits nothing. The read inherits the fold: a link whose capacity the device
measures itself reads as `BandwidthLimit(0, 0)`, which the contract defines as "unlimited".
No existing member carries the declared capacity: `set_global_client_bandwidth` is per client,
and `ShapingRule.bandwidth_limit_kbps` is per class, both limits.

*How a test is misled today.* "Set 10 Mbit/s on the uplink, run iperf, assert at most 10
Mbit/s" passes on the enforcing group and fails on the declaring group, with no refusal. A
capture-and-restore through `set(get())` switches an automatically measured link to a manual
setting.

**Proposed design**:
```python
@dataclass(frozen=True)
class UplinkCapacity:
    """The capacity the operator declared for an uplink, per direction: the figure the device
    schedules or steers against; it limits no traffic. A value given is positive (a driver
    refuses another); None in a direction = the operator declared nothing for it."""

    down_kbps: int | None
    up_kbps: int | None

# TrafficShaping, signatures of the released pair unchanged
def set_uplink_bandwidth(self, uplink: str, down_kbps: int, up_kbps: int) -> None: ...
def get_uplink_limits(self) -> dict[str, BandwidthLimit]: ...

# TrafficShaping, new
def set_uplink_declared_capacity(self, uplink: str, capacity: UplinkCapacity) -> None: ...
def get_uplink_declared_capacities(self) -> dict[str, UplinkCapacity]: ...
```
`set_uplink_bandwidth` and `get_uplink_limits` keep one meaning: a limit the device enforces
on the uplink's traffic. A family whose uplink setting is only a declared capacity refuses
both members whole (`NotSupportedError`). A family that enforces a limit in one direction and
not in the other refuses per value a non-zero limit in the direction it cannot enforce
(`docs/archetypes/README.md`, "Per-value refusal"); `0` stays "no limit in that direction".
`get_uplink_bandwidth`, deprecated since this cycle, follows `get_uplink_limits`.

The names say what the pair holds: a capacity the operator entered. `None` in a direction has
one meaning, in the write and in the read: the operator declared nothing for that direction.
`set_uplink_declared_capacity` declares the capacity of *uplink*; a record with both
directions `None` removes the declaration, which leaves the link in the family's automatic
mode. `get_uplink_declared_capacities` lists every uplink and always returns a record: a link
whose capacity the device measures itself reads both directions `None`. What the device uses
where nothing is declared is not this pair's business. A family that can only declare both
directions together refuses per value a record with one direction `None` (and so, for now, every
family: see below); a family with no automatic mode refuses per value the record with both
`None`. A write rejected at any step
raises naming the step, and the driver puts nothing back; the state is then the as-found
declaration where the family commits atomically, otherwise the steps applied before the
rejection (the sentence of the released sibling writes). Whether a family's declared capacity
also caps traffic is a device fact: a family whose declaration is shown to cap traffic
implements the limit pair on that setting, and a family with two separate settings implements
both pairs. One device setting has one writer. The family whose declaration is not yet shown
either way (Neutrality evidence, "unverified") implements the declared-capacity pair and
refuses the limit pair until the device check is made (Device checks, 1). A record with one
direction declared and the other `None` is refused per value by every family until a device
shows the family accepts it (Device checks, 2); the driver then follows the device. A family
whose enforced limit is also its load-balancing weight states in a `lossy:` line that
`set_uplink_bandwidth` also moves the uplink's share of load-balanced traffic.

**Mechanism**: extend
Two new members on the protocol that owns uplink bandwidth. A defaulted field on
`BandwidthLimit` would give that record the two meanings this item separates, and a flag
parameter on `set_uplink_bandwidth` would keep one member with two effects. No new capability:
`TrafficShaping` owns the concern, and the SD-WAN appliance has families on both sides. The
managed router has none on the declared side: no managed-router family has a declared form the
pair can write (the mixed family's downlink reference figure is one direction alone, device
check 2). The pair is therefore recorded in the managed-router design as a documented
per-method unsupported case on all eight families, which keeps it below that archetype's core
threshold without a capability of its own: a rung-6 capability for one archetype's concern
would split `TrafficShaping`, which owns it.

**Placement**: promote (maintainer change) — `testprotocols.traffic_shaping`;
`UplinkCapacity` in `testprotocols.models.sdwan_appliance`, beside `BandwidthLimit`; a
`SPLITS.md` entry (one member's two meanings become two pairs, as the outbound NAT split); a
dated delta in the managed-router design recording the declared-capacity pair as a per-method
unsupported case on all eight families, revisited if device check 2 opens the mixed family's
downlink figure.

**Affected**: `TrafficShaping`, composed by `SdwanApplianceDevice` (released) and
`ManagedRouterDevice` (unreleased). *Breaking for driver authors*: every driver adds the new
pair, or the stub `raise NotSupportedError("declared uplink capacity")` in each. The drivers of the
controller-managed appliances whose setting is a declared capacity move it to the new pair and
refuse the limit pair; one router driver refuses a non-zero downlink limit per value; the
read of one appliance driver stops reporting a measured link as unlimited. Counts, from the
reference corpus: on the SD-WAN appliance the limit pair narrows from 5 of 5 families to 2 of
5, or 3 if device check 1 shows the unverified family's declaration caps traffic; the declared
pair is implementable on 2 of 5 confirmed, plus the unverified one. On the managed router all
8 families keep the limit pair (one with a per-value downlink refusal), and the declared pair
is implementable on 0 of 8. Released in 0.13.0:
`set_uplink_bandwidth` and `get_uplink_bandwidth` (the tuple read); `get_uplink_limits` and
`BandwidthLimit` are new in 0.14.0.

**Neutrality evidence**: an enforced limit: Meraki MX `limitUp` / `limitDown`; IOS-XE, Junos OS,
VRP, Comware 7, SR OS and RouterOS a shaper or policer on the WAN interface; FortiOS and
FortiGate `inbandwidth` / `outbandwidth`. A declared capacity: VeloCloud `bwMeasurement:
USER_DEFINED` with `upstreamMbps`, the figure its path selection uses;
Prisma SD-WAN `bw_config_mode: manual` with `link_bw_down` / `link_bw_up`, and an automatic
mode that measures the link. Mixed: OneOS6 `bandwidth-in` is the figure the input policy is
computed against and does not limit downstream traffic. Unverified: Catalyst SD-WAN
`bandwidthUpstream` / `bandwidthDownstream` on the transport interface, documented as a
reference value; it implements the declared-capacity pair and refuses the limit pair, and
whether the value caps traffic is device check 1. Whether VeloCloud and Prisma SD-WAN accept
one direction declared alone, and whether OneOS6's `bandwidth-in` can stand as a downlink-only
declaration, is device check 2. The limit that is also a load-balancing weight: Meraki MX
(load balancing spreads internet traffic "proportional to the WAN 1 and WAN 2 bandwidths", MX
"SD-WAN and Traffic Shaping").

**Migration**: old shape — `set_uplink_bandwidth` writes "a limit" that a declaring family
filled with its declared capacity; new shape — the limit pair is enforced limits only, the
capacity pair carries the declaration. The signatures are unchanged, so the narrowing is
effective at once, as the narrowing of `0` in this cycle. Migration line: a driver whose
setting is a declared capacity implements `set_uplink_declared_capacity` /
`get_uplink_declared_capacities` on it and raises `NotSupportedError` from the limit pair;
every other driver adds the stub. A test that used the limit pair for a declaring family moves
to the capacity pair.

**Verification**: `get_uplink_limits` is the paired read of `set_uplink_bandwidth`, and
`get_uplink_declared_capacities` of `set_uplink_declared_capacity`. A limit is observed by a
throughput measurement through the uplink; a declared capacity by the read alone, since it caps
nothing.

### P2 — model `UplinkState` and `UplinkStatus`: usability, role and basis

**Item**: `P2`, model (`UplinkState`, `UplinkStatus`, released, read-only).

**Need**: `UplinkState.UP` means "carrying traffic" on one group, "the health check passes"
on another, "the interface is up" on a third and "the control plane reports the interface
up" on a fourth. `STANDBY` is a role, not a state, and only the groups that publish a role
can report it. `DEGRADED` holds "forwarding but impaired" and "still connecting", which a test
must tell apart. A word the driver does not map raises today, and the whole `get_uplinks`
fails with it, so the test sees no uplink at all; `WanStatus` gained `UNKNOWN` for the same
case in this cycle.

*How a test is misled today.* "Both uplinks are `UP`" fails in failover mode on a family that
reports the backup as `STANDBY`, and passes on a family that reports health-check liveness.
"After wan1 is pulled, wan2 becomes `UP`" is a transition on the first and a no-op on the
second.

**Proposed design**:
```python
class UplinkState(StrEnum):
    UP = "up"                        # usable: the uplink can forward, whatever its role
    DEGRADED = "degraded"            # forwarding, but impaired; nothing else
    CONNECTING = "connecting"        # new: coming up, not yet forwarding
    DOWN = "down"
    STANDBY = "standby"              # deprecated: UP with carrying_traffic=False
    NOT_CONNECTED = "not_connected"
    UNKNOWN = "unknown"              # usability unknown, an unrecognised word included

class UplinkStateBasis(StrEnum):
    HEALTH_CHECK = "health_check"              # an active probe of the path (a health or SLA check)
    INTERFACE = "interface"                    # the WAN interface's operational flag
    CONTROL_CONNECTION = "control_connection"  # the uplink's control session to its controller
    COMPOSITE = "composite"                    # mixed from inputs the family does not separate
    UNSTATED = "unstated"                      # the family does not state what its status reflects

@dataclass
class UplinkStatus:                  # released fields unchanged; two defaulted fields added
    name: str
    state: UplinkState
    ip: str = ""
    gateway: str = ""
    public_ip: str = ""
    primary_dns: str = ""
    carrying_traffic: bool | None = None                       # None = the family publishes no role
    state_basis: UplinkStateBasis = UplinkStateBasis.UNSTATED  # what state reflects
```
`state` says only whether the uplink is usable. `UP`: it can forward, whether or not it
carries traffic now. `DEGRADED`: it forwards but is impaired, and nothing else. `CONNECTING`:
it is coming up and does not forward yet. `DOWN` and `NOT_CONNECTED` keep their meanings.
`UNKNOWN`: the driver cannot say whether the uplink is usable, because the product says it
cannot determine it or because the product printed a word the driver does not map; an
unrecognised word reads `UNKNOWN` and never fails the list (`docs/archetypes/README.md`,
"Unrecognised word"; `UNKNOWN` is a cannot-tell member, never an `OTHER`).
`carrying_traffic` is the role: `True` where the family reports the uplink as carrying
traffic; `False` where the family reports it as not carrying traffic, with no reason implied
(held in reserve, failed, disconnected or still coming up alike; `state` says which); `None`
where the family publishes no role. On a role-publishing family every uplink therefore has a
value: a failed, disconnected or coming-up uplink reads `False` beside its `state`.
`state_basis` is set with `state` and says what the state reflects; a driver never derives the
state from another basis. The basis is per record: where the family's usual basis has no value
for an uplink (no health check measures it), the driver reports the basis it does read for
that uplink (the interface flag, `INTERFACE`), or `UNKNOWN` with the usual basis where it reads
none.
`CONTROL_CONNECTION` is the state of the uplink's control session to its controller, not a
check of the data path; `COMPOSITE` is strictly a status the family mixes from inputs it does
not separate. The field defaults to the enum value `UNSTATED`, as the result tags of this
cycle do (`CpuCoverage.UNSTATED`, `ProbeSpan.UNSTATED`): a driver not yet updated leaves it,
which is true of it.

**Mechanism**: deprecate
`STANDBY` is a member with one released meaning that the new shape moves to a field; it stays
declared for the period. The two fields are defaulted (rung 3), and `CONNECTING` is an added
member, but the narrowed meanings of `UP`, `DEGRADED` and `UNKNOWN` change what released
drivers report, which a defaulted field does not cover.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`; the
design of the SD-WAN appliance gets a dated delta for its `UplinkState` list.

**Affected**: `UplinkStatus` through `WanUplinks.get_uplinks` / `get_uplink` on
`SdwanApplianceDevice` (released); `LinkStatus.state` and `LinkHealthReport.state`, which
take `UplinkState | str`, read the narrowed meanings too. Every appliance driver changes its
state mapping and fills the basis; the drivers that publish a role fill `carrying_traffic`;
drivers that test `is UplinkState.UP` internally follow. Released in 0.13.0: `UplinkState`
and `UplinkStatus`; `UplinkStateBasis`, `CONNECTING` and the two fields are new.

**Neutrality evidence**: a role word: Meraki MX `active` (carrying traffic) and `ready`
(connected, held in reserve), with `connecting` for a link coming up and `not connected`,
`failed`; VeloCloud link `state` `STABLE`, `UNSTABLE` (forwarding but impaired), `STANDBY`,
`DEAD`, `DISCONNECTED`, and `QUIET` and `INITIAL`, which the drivers refuse today. A health
check: FortiGate SD-WAN health-check member `status` (`up` / `down`); a member no health check
measures reads its interface's link status with `state_basis=INTERFACE`. The driver's value of
`carrying_traffic` for the words that are neither carrying traffic nor held in reserve: Meraki
MX `failed`, `not connected` and `connecting`, and VeloCloud `DEAD` and `DISCONNECTED`, read
`False` (with `DOWN`, `NOT_CONNECTED` and `CONNECTING` as `state`). The interface flag: Prisma
SD-WAN element WAN interface `operational`. The control connection: Catalyst SD-WAN WAN
interface `operation-state` from the control-plane monitor. Basis proposed: FortiGate
`HEALTH_CHECK`; Prisma SD-WAN `INTERFACE`; Catalyst SD-WAN `CONTROL_CONNECTION`; Meraki MX and
VeloCloud `COMPOSITE`. Role published: Meraki MX, VeloCloud; none: FortiGate, Prisma SD-WAN,
Catalyst SD-WAN.

**Migration**: old shape — `UP` and `DEGRADED` each held several meanings, `STANDBY` a role, an
unmapped word raised; new shape — usability only, the role in `carrying_traffic`, the basis in
`state_basis`. `STANDBY` is deprecated: during the period a driver may still report it, with its
released meaning (usable, held in reserve) and `carrying_traffic=False` beside it; an updated
driver reports `UP` with `carrying_traffic=False`; at removal the member goes. A reader that
tested `STANDBY` tests `state is UplinkState.UP and carrying_traffic is False`
(`carrying_traffic is False` alone also matches an uplink that is down). The narrowed meanings
of `UP`, `DEGRADED` and `UNKNOWN` are effective at once (*Breaking for driver authors*): a
driver maps a coming-up word to `CONNECTING` and an unmapped word to `UNKNOWN`. The deprecation
of the member is recorded on the row of each field that carries the enum, kind `field`
(maintainer decision of 2026-12-06). Three released fields are typed with it and can carry
`STANDBY`: `UplinkStatus.state` (row: `STANDBY` → `UP` with `carrying_traffic=False`);
`LinkStatus.state`, whose docstring accepts every member; and `LinkHealthReport.state`, whose
docstring names four members but whose type, `UplinkState | str`, admits `STANDBY` and the word
`"standby"` (one row each: `STANDBY` → `UP`; these records carry no role, which a reader takes
from `UplinkStatus.carrying_traffic` where the device composes `WanUplinks`). The 0.13.0 rows
narrowing the two `Router` fields from `UplinkState | str` to `UplinkState` stand unchanged:
they record another deprecation and are not doubled.

### P3 — rule: the uplink name; model `UplinkStatus.transport`; `Router.get_link_health(uplink)`

**Item**: `P3`, model (`UplinkStatus`, released) and capability protocol (a docstring rule on
every member that takes or returns an uplink; `Router.get_link_health`, released, its
parameter renamed).

**Need**: the contract defines no uplink name beyond the example `"wan1"`, and the groups key
different members by different things: the WAN interface name in the status read, a link
label in the overlay path metrics, an object id in the peer read, a transport label (shared by
several interfaces) in the steering rules, the default uplink, the shaping and the NAT.
`Router`, which the SD-WAN appliance and its Linux twin compose as `routing`, takes a
`wan_label` in `get_link_health` and keys `get_wan_path_metrics` by "WAN interface names",
neither bound to the status read's name. A join
of one member's uplink with another's never matches, and a write keyed by a shared label acts
on every interface carrying it.

*How a test is misled today.* `get_vpn_path_metrics` reads an uplink missing from its result
as "no tunnel rode it"; on a family that keys it by link label, every name from `get_uplinks`
is missing, so a test concludes that no overlay is up. A steering rule written with one
uplink reads back with another that shares its label, and steers over both.

**Proposed design**: one sentence in `testprotocols.wan_uplinks`, cited by every member below:
the uplink name is the name `get_uplinks()` reports for the uplink, the device's own key for
the WAN interface, and every member that takes or returns an uplink uses that name. Where a
family keys a member's device data by a label, a colour or an object id, the driver
translates between that key and the uplink name. Where the translation is not one-to-one, a
write is refused per value (`NotSupportedError` naming the uplink and the label), and a read
raises `NotSupportedError` naming the label rather than reporting an uplink it cannot name, so
that a test tells an untranslatable label from a device failure. And one defaulted
field on `UplinkStatus`, after the fields of P2:
```python
transport: str | None = None   # the family's transport label or colour; None = it has none
```
and the parameter of `Router.get_link_health` renamed, by deprecation:
```python
# Router, during the period
def get_link_health(
    self, uplink: str | None = None, *, wan_label: str | None = None
) -> LinkHealthReport: ...

# Router, at removal
def get_link_health(self, uplink: str) -> LinkHealthReport: ...
```
`transport` is readable, never a key: two uplinks may share it. Under this rule a label is what
`transport` carries, so a parameter named for a label goes: `uplink` takes the uplink name.
During the period the released keyword `wan_label` keeps working: a driver reads whichever of
the two is given, raises `ValueError` when both or neither is given, and warns
(`DeprecationWarning`) when `wan_label` is used. A positional caller is unaffected: the first
parameter keeps its position. The protocol states the period behaviour in the member's
docstring; each implementing driver raises the `DeprecationWarning`, attributed to the caller's
line (`stacklevel=2` from the member); nothing in `testprotocols` warns (rule C1 of
`docs/architecture/precise-types-design.md`; maintainer decision of 2026-12-06). A consumer that
runs with warnings as errors sees the warning only on the deprecated call form: it migrates the
call before it upgrades, or filters this `DeprecationWarning` for the period (`filterwarnings`);
the migrated call never warns. The members the rule binds: `WanUplinks.get_uplinks` /
`get_uplink` (`UplinkStatus.name`); `TrafficShaping` `set_uplink_bandwidth`,
`get_uplink_limits`, `get_uplink_bandwidth`, `get_class_counters` and P1's pair;
`SiteToSiteVpn.get_vpn_path_metrics` (the keys and `PathMetrics.link_name`) and
`get_vpn_session_metrics` (P11, `VpnSessionMetrics.uplink`); `VpnPeerStatus.uplink` (P6);
`UplinkSelectionRule.preferred_uplink`, `UplinkSelectionSettings.default_uplink`,
`SdwanPolicyManager.get_default_uplink` / `set_default_uplink` (P4);
`NatRules.get_uplink_translation` / `set_uplink_translation` (`UplinkTranslation.uplink`),
`OutboundNatRule.uplink`, and the `uplink` of `PortForwardRule`, `OneToOneNatRule` and
`OneToManyNatRule`; `Router.get_wan_path_metrics` (its keys) and `Router.get_link_health` (its
`uplink`).

**Mechanism**: deprecate
The parameter rename of `Router.get_link_health` is a released parameter renamed with a
deprecation period (rung 5): its keyword is part of the released signature, so it cannot change
in place. The repository documents no shape for a parameter rename; the item applies the
documented shape nearest to it, "Shape 4p" of the precise-types design (the old parameter stays
declared and documented as deprecated, passing both raises `ValueError`, no parameter changes
position) with the rule for a model field rename (both names declared for the period). The rest
changes no signature: `transport` is a defaulted field on a read-only record (rung 3), and the
identity rule is a narrowing of released docstrings that breaks the drivers of the label-keyed
group at once (rung 5, recorded under *Breaking for driver authors*).

**Placement**: promote (maintainer change) — `testprotocols.wan_uplinks` (the rule),
`testprotocols.models.sdwan_appliance` (the field), `testprotocols.router` (the rename), with a
cross-reference in each bound member's docstring; a row in `DEPRECATIONS.md`.

**Affected**: `SdwanApplianceDevice` (released) and `ManagedRouterDevice` (unreleased), through
the members listed; `Router`, composed as `routing` by `SdwanApplianceDevice` and the Linux
`SdwanRouterDevice` twin (both released). *Breaking for driver authors*: every `Router`
implementer adds the keyword-only `wan_label` beside the renamed `uplink`. The drivers of the
label-keyed appliance group change: the overlay path metrics of one, the peer read and the
steering of another, every uplink-keyed member of a third (whose status read is already being
re-keyed to interface names). Released in 0.13.0: every member listed except
`get_class_counters`, the NAT uplink-translation pair and `OutboundNatRule`, which are new in
0.14.0; `Router.get_link_health` and `get_wan_path_metrics` included.

**Neutrality evidence**: consistent today: Meraki MX (the uplink `interface` everywhere) and
FortiGate (the member `interface`; the peer read's phase-1 `interface`). VeloCloud: the status
read and the shaping use the edge `interface`; the overlay path metrics key by `linkName`, a
user label. Prisma SD-WAN: the status read uses the site WAN interface `name`; the peer read
gives the element interface's object id; steering writes the circuit label, a category shared
by every WAN interface carrying it. Catalyst SD-WAN: every member uses the tunnel colour, a
transport label several interfaces can share; the colour is what `transport` carries there,
and the circuit label on Prisma SD-WAN.

**Migration**: old shape — "the uplink" undefined, each member keyed as the family's data is
keyed; new shape — one key, the status read's name; labels readable as `transport`. Effective
at once for the drivers it narrows (*Breaking for driver authors*, the signatures unchanged):
a driver translates each label-keyed member through its uplink list and refuses a value it
cannot translate one-to-one. A test that compared a member's uplink with a label compares it
with `get_uplinks()` names, and reads a label from `transport`. *Deprecated*: the `wan_label`
keyword of `Router.get_link_health`, replaced by `uplink`; register row kind `parameter`,
earliest removal six months after 0.14.0. A caller passing `wan_label=` by keyword passes
`uplink=`; a positional caller changes nothing. A driver implements the period signature above;
at removal `uplink` becomes required and `wan_label` goes.

**Verification**: read-only, `get_link_health` included; the rule makes the reads joinable,
and a write's paired read names the uplink the write took.

### P4 — model `UplinkSelectionSettings`, and `SdwanPolicyManager` default uplink

**Item**: `P4`, model (`UplinkSelectionSettings`, released, frozen) and capability protocol
(`SdwanPolicyManager.get_default_uplink` / `set_default_uplink`, released).

**Need**: the record's three fields are required values with no way to say "the device holds no
such setting", so drivers fill them by invention. `default_uplink` with no default configured
reads as `""` on one family, as the first link on another (a name it makes up because it uses
every link), and as the lowest-cost or lowest-priority member on two others, each inferred.
`load_balancing_enabled` reads a different quantity on each family: a network flag for internet
traffic; more than one member at the lowest priority, overlay included; any path rule allowing
more than one path; an overlay multipath limit above one; and a constant `True`.
`active_active_vpn` is a constant `True` on the families that have no such setting.

*How a test is misled today.* The record documents itself as a restore target. On the family
that names its first link as the default, a capture-and-restore writes a default that did not
exist, so `set(get())` changes the device. A test asserting `load_balancing_enabled` after
`set_default_uplink` checks a different quantity on each family.

**Proposed design**:
```python
@dataclass(frozen=True)
class UplinkSelectionSettings:
    default_uplink: str             # "" = no single default (announced); str | None at removal
    load_balancing_enabled: bool | None
    active_active_vpn: bool | None

def get_default_uplink(self) -> str: ...                  # "" = no single default (announced)
def set_default_uplink(self, uplink: str | None) -> None: ...
```
After the period `default_uplink` and `get_default_uplink` are `str | None`. Both name the
uplink the family designates as primary. It carries all default-routed traffic that no
uplink-selection rule steers elsewhere only while `load_balancing_enabled` is not `True`; with
load balancing on, default-routed traffic is shared and the primary keeps its designation.
`None` (until then `""`) means the family holds no primary; a driver never names one by
position or by inference from a cost or priority. The released sentence "carries all
default-routed traffic" is replaced in both members' docstrings by this one; the names are
kept (maintainer decision of 2026-12-06). `load_balancing_enabled`
has one definition: default-routed internet traffic is shared across more than one uplink.
`None` where the family publishes no such setting; a quantity of the overlay alone (a
multipath limit) is not reported here. `active_active_vpn` is the setting
`set_active_active_vpn` writes; `None` where the family has no such setting (its tunnels are
concurrent, or not, by design), never a constant. `set_default_uplink(None)` removes the
primary; a family that always holds one refuses `None` per value. The uplink names follow P3.

**Mechanism**: deprecate
Retypes of released values. `default_uplink` and the return of
`get_default_uplink` are values coming out: the `""` placeholder is announced and the type
narrows at removal ("Shape 6: announced only"). The two booleans have no placeholder to
announce: they widen in place, names kept, to `bool | None` at once under the no-period
exception (`docs/architecture/precise-types-design.md`): a reviewed family reports no value for
each, and a twin field would leave the released `bool` required and still unfillable. The
`set_default_uplink` parameter is a value going in, and its widening is the first step of
"widen, then narrow"; nothing narrows later.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`,
`testprotocols.sdwan_policy_manager`; a row in `DEPRECATIONS.md`; a dated entry adding the two
booleans to the instances of the no-period exception in
`docs/architecture/precise-types-design.md`.

**Affected**: `SdwanPolicyManager`, composed by `SdwanApplianceDevice` and the Linux
`SdwanRouterDevice` twin (both released). Every settings reader changes; the drivers that
invent a default or a constant change substantively; a driver adds `None` handling to
`set_default_uplink` or refuses it per value. Readers of the two booleans see `bool | None`.
Released in 0.13.0: the record and both members.

**Neutrality evidence**: Meraki MX the network flag `loadBalancingEnabled` for internet traffic
and a configured primary uplink; with load balancing enabled, internet traffic is spread across
both uplinks in proportion to their bandwidths, and the primary carries all of it only while
load balancing is disabled (MX "SD-WAN and Traffic Shaping"). FortiGate the member `priority`,
the default being the lowest-priority member, and load sharing among members of equal priority,
overlay members included. Prisma SD-WAN path policies allowing more than one active path, and a
circuit cost from which the default was inferred. Catalyst SD-WAN the overlay ECMP limit, an
overlay quantity, and no name read for the default when none is configured. VeloCloud uses every
link, with no default uplink and no load-balancing setting. Tunnels always concurrent: Prisma
SD-WAN, VeloCloud, Catalyst SD-WAN.

**Migration**: old shape — three required values, filled by invention where the device has no
setting; new shape — `default_uplink` the designated primary, `""` then `None` for "no
primary", the two
booleans `None` for "no such setting", `set_default_uplink` accepting `None`. *Deprecated*:
`default_uplink` and the `get_default_uplink` return (`""`: no single default), narrowing to
`str | None`, earliest removal six months after 0.14.0. *Breaking for driver authors*:
`load_balancing_enabled`, `active_active_vpn` (`bool | None`, a driver fills `None` where the
family has no such setting) and `set_default_uplink(uplink: str | None)` (a driver accepts
`None` or refuses it per value). *Consumer action*: a reader handles `None` in the two
booleans; a restore passes `settings.default_uplink or None` to `set_default_uplink` until
removal.

**Verification**: `get_default_uplink` and `get_uplink_selection_settings` are the paired reads
of `set_default_uplink`; `get_uplink_selection_settings` of `set_active_active_vpn`.

### P5 — capability protocol `SwitchQos`: a required rule scope, and trust mode alone

**Item**: `P5`, capability protocol (`SwitchQos`, released).

**Need**: the classification rules take effect in four different places: switch-wide; on
every switch of a shared network object; only on the ports whose trust mode is DSCP, the driver
having tied the rules to the trust mode; and nowhere until a binding the contract does not
write names them. `get_rules` confirms the write on all four. On the trust-coupled group,
`set_trust_mode` also detaches the rules from the port, a second effect its paired read does
not show.

*How a test is misled today.* "Set a rule marking DSCP 46, send traffic, capture" marks on the
switch-wide group, only on DSCP-trust ports on the trust-coupled group, and nothing on the
binding group; `get_rules` reads the rule back on all of them.

**Proposed design**:
```python
class PortScope(StrEnum):
    ALL = "all"                       # every port of this switch

# during the period: None = not given (deprecated; acts as PortScope.ALL)
def set_rules(self, rules: list[QosRule], ports: PortScope | list[str] | None = None) -> None: ...
# at removal: ports required
def set_rules(self, rules: list[QosRule], ports: PortScope | list[str]) -> None: ...

def get_rules(self) -> list[QosRule]: ...                  # unchanged
def get_rule_ports(self) -> PortScope | list[str]: ...     # new: the scope the rules apply on
def set_trust_mode(self, port: str, mode: QosTrustMode) -> None: ...   # signature unchanged
```
The caller is asked for what the caller can choose: where the rules take effect. The released
call without a scope never had one meaning across families, so `ports` becomes required. The
switch holds one rule list and one port set. `set_rules` replaces the list and the scope
together: `PortScope.ALL` is every port of this switch, otherwise the rules take effect on the
ports named and on no other. An empty port list with a non-empty rule list is a `ValueError`,
and a port the switch does not have a `KeyError`, both before any write. `set_rules([], ...)` is
accepted with any scope, `[]` included: with no rules there is nothing to take effect.
`get_rule_ports` returns the scope the rules take effect on: `PortScope.ALL`, or the ports in
the family's order (compared as a set), or `[]` when no rules are held (the rules take effect on
no port). Every value it returns has one meaning, and `set_rules(get_rules(), get_rule_ports())`
always sends a call the member accepts. During the deprecation period a call without `ports` is
accepted: the driver warns (`DeprecationWarning`, attributed to the caller's line,
`stacklevel=2` from the member) and acts as `PortScope.ALL`. The protocol states the period
behaviour in the member's docstring; nothing in `testprotocols` warns (rule C1; maintainer
decision of 2026-12-06). A consumer that runs with warnings as errors sees the warning only on
the deprecated call form: it migrates the call before it upgrades, or filters this
`DeprecationWarning` for the period (`filterwarnings`); the migrated call never warns. A family
that attaches the rules switch-wide only refuses a port list per value. A family that cannot
make the rules take effect refuses the member. A family whose rules live in a shared object
(several switches) follows "Shared-object scope" (`docs/archetypes/README.md`): it accepts
`PortScope.ALL`, which does take effect on every port of this switch, states the network-wide
reach in a `lossy:` line, and refuses a port list per value where it cannot narrow the rules to
ports (maintainer decision of 2026-12-06). Where the family's documented mechanism makes the
replace of the rules and the scope atomic (one commit of a candidate configuration; a
configuration session), the driver uses it; only a window the family cannot avoid is stated, in
a `lossy:` line that cites its source. `set_trust_mode` changes only the trust mode of the port;
the rules' attachment does not follow it. The failure-outcome sentence of the released
`set_rules` stays and covers the scope.

**Mechanism**: extend
A new parameter and a new read on the protocol that owns the rules (rung 5): a new parameter is
a change to the released member every implementer must make. The parameter becomes required by
deprecation. The repository documents no shape for "a parameter becomes required"; the item
applies the documented rule for values going in, "widen, then narrow": for the period the
parameter accepts "not given" (`None`, its default, deprecated, read as `PortScope.ALL`), and
at removal it narrows to `PortScope | list[str]` with no default. The deprecation is stated in
the docstring and a `DEPRECATIONS.md` row of kind `parameter`, as for the released
`IpRouting.ping(json_output=True)`. Without the parameter the member would need a second
meaning per group; a defaulted
field on `QosRule` would give each rule a scope the device does not hold per rule; a new
capability would split one concern.

**Placement**: promote (maintainer change) — `testprotocols.switch_qos`; `PortScope` in
`testprotocols.models.switch`; a row in `DEPRECATIONS.md`. The design of the L2 switch gets a
dated delta for `switch_qos`.

**Affected**: `SwitchQos`, composed by `L2Switch` (released) and through it the L3 switch
archetypes. *Breaking for driver authors*: every switch driver adds the parameter, with the
period's handling of a call without it, and the read; the stub refuses a port list per value
and raises `NotSupportedError` from `get_rule_ports`. The trust-coupled
drivers stop tying the rules to the trust mode; the binding-group driver binds the rules or
refuses the member; the shared-object drivers accept `PortScope.ALL` with their `lossy:` line
and refuse a port list they cannot narrow. Counts, from the reference corpus: 11 of 14 switch
reference drivers implement `set_rules` today, and all 11 keep it. Released in 0.13.0:
`set_rules`, `get_rules`, `set_trust_mode`; `get_trust_mode` (kept) and the sentence on the
family's convention (replaced) are new in 0.14.0.

**Neutrality evidence**: switch-wide: Aruba CX `policy_in_cfg` on the system; FortiSwitch
`ingress-interface-all`. A shared network object: Meraki MS (the network's QoS rules apply to
every switch of the network); Omada narrows its rules to one switch by `deviceList`. Tied to the
trust mode by the drivers: Arista EOS and Catalyst (access switch), whose drivers attach the
policy only to ports trusting DSCP. Nowhere until bound: Junos EX, whose filter marks nothing
until an interface binding names it. Atomic replace available: Junos EX (one commit of the
candidate configuration), Arista EOS (a configuration session).

**Migration**: old shape — the rules apply where the family's convention puts them, and the
trust write may move them; new shape — the caller names the scope, the read shows it, and the
trust write changes trust only. Effective at once for drivers (*Breaking for driver authors*):
migration line as the stub above, and the trust-coupled drivers decouple. *Deprecated*: a call
of `set_rules` without `ports` (the parameter's default `None`), narrowing to a required
`PortScope | list[str]`; register row kind `parameter`, earliest removal six months after
0.14.0. Callers: during the period a call without `ports` keeps working, warned, with every
port of the switch; a caller adds `ports=PortScope.ALL` or the ports it means.

**Verification**: `get_rules` and `get_rule_ports` are the paired reads of `set_rules`, and
their values are always a valid write of it;
`get_trust_mode` of `set_trust_mode`. The marking is observed by a capture on a port inside
and one outside the scope.

### P6 — rule: VPN peer identity and the session key; `testoperations.homing`

**Item**: `P6`, model (`VpnPeerStatus`, `VpnHub`, released), capability protocol
(`SiteToSiteVpn.get_vpn_peers`, released; `SiteToSiteVpnWhiteBox.reset_tunnel`) and operation
(`testoperations.homing.verify_home` and its record `HomeDetails`, released).

**Need**: a hub and a peer are named by different keys on the same family (a network id for
the hub and a network name for the peer; a site id for the hub and a system address for the
peer), so the peer a spoke was told to reach is never found by name. One family returns one
record per VPN link, repeating a site with mixed states; another folds several sessions into
one record, reachable if any is up. The session is the device's object, and on the families
that build one per pair of transports its key has more parts than the peer and the local
uplink: the peer's transport, and, where the peer name is a site that holds more than one
device, the remote device. A shorter key is incomplete there (question 12, Identity), so either
two records share it or the driver folds them.

`verify_home` builds `HomeDetails.peer_states` as a mapping from peer name to state. Under any
key with more than one part the mapping collides: a peer with several records keeps the state
of whichever record came last.

*How a test is misled today.* "After `set_vpn_config(SPOKE, hubs=[H])` the peer H is
`REACHABLE`" never finds H on a family with different keys (loud). "Every peer
`REACHABLE`" passes on the folding family with one of two transports down (silent). Taking the
first record of a site on the repeating family reads an arbitrary link, and so does
`HomeDetails.peer_states[H]`.

**Proposed design**:
```python
@dataclass
class VpnPeerStatus:                   # released fields unchanged; one defaulted field added
    name: str                          # the name VpnHub.name takes for the same site
    state: VpnPeerState                # of this session, as the device prints it
    uplink: str = ""                   # the local uplink (P3); "" not reported (announced)
    uptime_seconds: int | None = None
    uptime_start: UptimeStart | None = None
    remote_device: str | None = None     # new: the device's own identifier for the far-end
                                         # device; None = the record names no remote device
    remote_transport: str | None = None  # new: the peer's transport the session runs to;
                                         # None = the record names no remote transport
```
`VpnPeerStatus.name` is the name `VpnHub.name` takes for the same site: one namespace per
family. A driver that cannot map the peer's identifier to that name refuses `get_vpn_peers`
(`NotSupportedError`) rather than report a name no hub write can take.

The record's key is the device's own key for the session, complete: `(name, uplink,
remote_device, remote_transport)` is unique (maintainer decisions of 2026-12-06). A family that
builds one session per pair of local uplink and remote transport, or per remote device of a
site, reports one record per session, each with the state the device prints for that session:
nothing folded, nothing repeated, and no record whose state stands for several sessions.
`remote_transport` is the peer's transport the session runs to, as the device names it; it is
not an uplink of this device, so it is not named `uplink`. `remote_device` is the device's own
identifier for the far-end device (a system address), filled where the peer name is a site that
may hold more than one device. Each `None` has one meaning, true in every case below: the record
names no remote transport, or no remote device. Where the family does not report the local
uplink, the record's `uplink` is not reported and there is one record per peer (and remote part,
where reported). A family that holds sessions per remote transport but cannot name the remote
transport in its read reports one record per `(name, uplink)` with the state the device itself
prints for that pair, or refuses `get_vpn_peers` where the device prints only per-session
states: a driver never derives a pair's state from its sessions' states
(`docs/archetypes/README.md`, "Nothing derived"). Disagreeing sessions are never reported as
`VpnPeerState.UNKNOWN`, which keeps its cannot-tell meaning (P8).

`reset_tunnel(peer)`, `VpnHub` and the `get_vpn_config` / `set_vpn_config` pair are
unchanged: the peer name stays the handle. The reset tears down the key-exchange association
with the peer over every session, and is confirmed on each record of the peer (its uptime
fields are per record). The metrics read takes the same key in P11, which deprecates
`get_vpn_path_metrics`. `uplink` follows P3, and the narrowing of its `""`
to `str | None`, already announced in this cycle, stands.

*`testoperations.homing`.* `HomeDetails` gains the records as read, and the released mapping is
kept through the period:
```python
@dataclass(frozen=True)
class HomeDetails:
    defined_subnet: str | None
    defined_gateway: str | None
    peer_states: Mapping[str, VpnPeerState]   # deprecated: by peer name; see below
    peers: tuple[VpnPeerStatus, ...] = ()     # new: every record get_vpn_peers returned, as read
```
`verify_home` fills `peers` with every record, in the order read, unchanged. `peers_reachable`
keeps its released meaning: every record reads `VpnPeerState.REACHABLE`, and an empty list (no
overlay) reads `False`. `peer_states` is deprecated: during the period it holds, for each peer
name, the state its records share; a name whose records differ is left out of the mapping, and
the docstring says so, so that the mapping never states a state no record has (maintainer
decision of 2026-12-06). The released `details` dict of `HomeVerification` (deprecated in
0.13.0, kept readable by `testoperations._released.ReleasedMapping`) is built from `peer_states`
as before, so its keys are unchanged. Reading a field never warns (`_released`); the deprecation
is stated in the docstring and the register. At removal `peer_states` goes and `peers` stays.

Question 12's checks of an operation, applied to `verify_home`:
- *Cannot-tell values.* The docstring names the value the verdict acts on,
  `VpnPeerState.REACHABLE`. A record that reads `VpnPeerState.UNKNOWN` never counts as
  reachable and never as unreachable: it makes `peers_reachable` `False`, which says "not every
  record reads reachable", never "a peer is unreachable". A caller that asserts unreachability
  reads the records' `state` for `UNREACHABLE`.
- *The caller's choice.* The members it composes (`get_vlan`, `get_vpn_config`,
  `get_vpn_peers`) take no choice the capability makes the caller name; the operation makes
  none and selects no subset of the records.
- *No mixed figures.* `peers_reachable` combines one field of one member with one meaning (each
  session's reachability) into "every record reachable", the released verdict; it combines no
  figures of different meanings, and `peers` keeps each record as read.

**Mechanism**: deprecate
The protocol side is two defaulted fields (`remote_transport`, `remote_device`, rung 3) and the
identity rule, a narrowing of released docstrings that breaks the drivers of the repeating and
folding families at once (rung 5, recorded under *Breaking for driver authors*). The
operation's released field `HomeDetails.peer_states` cannot hold records keyed in four parts,
so it is deprecated beside the defaulted `peers` (rung 5). A new member keyed by the four parts
would leave `get_vpn_peers` with two meanings; a new operation would leave the released one
silently wrong.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`,
`testprotocols.site_to_site_vpn`, `testoperations.homing`; a row in `DEPRECATIONS.md` for
`HomeDetails.peer_states`; the design of the site-to-site VPN gets a dated delta for the peer
name and the session key.

**Affected**: `SiteToSiteVpn` on `SdwanApplianceDevice` (released) and `ManagedRouterDevice`
(unreleased); `testoperations.homing` and its callers. The appliance drivers that name hub and
peer by different keys map them to one name; those that repeat or fold records report one per
session with `remote_transport` and `remote_device`, or one per `(name, uplink)` with the
device's own pair state, or refuse (a reference-driver check: Device checks, 3); one router
driver states that its hub and peer names are both the peer's tunnel address, one namespace.
Released in 0.13.0: `VpnPeerStatus` (`name`, `state`, `uplink`), `VpnHub`, `get_vpn_peers`,
`verify_home`, `HomeVerification`, `HomeDetails`; `reset_tunnel` and the uptime fields are new
in 0.14.0.

**Neutrality evidence**: different keys: Meraki MX names a hub by `hubId` (a network id) and a
peer by `networkName`; Catalyst SD-WAN a hub by `site-id` and a peer by `system-ip`. One
namespace already: IOS-XE, the peer's NBMA address for both. Per
link, repeated: Prisma SD-WAN returns one record per VPN link, the same site id repeated. Folded:
Catalyst SD-WAN folds the BFD sessions to a peer into one record. The remote part of the key:
Catalyst SD-WAN keys a BFD session by the local colour and the remote system address and
colour, and its site id is shared by every edge device of a site while the system IP
identifies the device (Cisco SD-WAN Design Guide), so the remote system address is
`remote_device` and the remote colour `remote_transport`; Prisma SD-WAN's VPN link names the
remote site's WAN interface; a family that builds
one tunnel per peer and local interface (IOS-XE, the managed-router families) has no remote
part.

**Migration**: old shape — "the peer's testbed-level site name", unbound to the hub's name,
with multiplicity unstated, and `HomeDetails.peer_states` by name; new shape — the hub's name,
one record per session keyed `(name, uplink, remote_device, remote_transport)`, and
`HomeDetails.peers`.
*Breaking for driver authors*, effective at once: a driver maps its peer identifier to the name
its hub write takes, or refuses the read; it reports one record per session, filling
`remote_device` and `remote_transport` where its key has those parts. *Deprecated*:
`HomeDetails.peer_states`
(kind `field`, earliest removal six months after 0.14.0); a reader moves to `peers`. A test that
de-duplicated peers by name, or picked the first record, selects by the complete key.

**Verification**: read-only, apart from `reset_tunnel`, a lever confirmed by the `uptime_seconds`
of each record of the peer restarting, or by a capture of the new key exchange.

### P7 — rule: released paired reads and writes under "Read and write reach"

**Item**: `P7`, capability protocol (docstrings of released write members of the capabilities
the four reference archetypes compose: the SD-WAN appliance, the L2 and L3 switches, the
managed router and the CPE gateway): a docstring rule, no signature change.

**Need**: "Read and write reach" (`docs/archetypes/README.md`) binds the members 0.14.0 adds and
the members not yet released; a released member keeps the behaviour its docstring states
until this proposal brings it under the rule ("Whom the rule binds"). Several released
docstrings state or permit what the rule forbids: a write that resets parameters its read
does not report ("create or replace"; a configuration "replaced whole"), a replace that
removes objects its read does not report (a rule list replaced "wholesale"), and ownership by
the creator ("testbed-owned").

*How a test is misled today.* A test reads a routed interface, changes its address and writes
the record back; on a family that can only recreate the interface, the write also resets a
parameter the record does not hold, which no read shows. A test that writes back the rule list
it read (`set(get())`) removes the rules the read left out because they carry a condition the
record cannot state.

**Proposed design**: each pair below gets the rule by name in its write's docstring
(`docs/archetypes/README.md`, "Read and write reach"), and the contrary sentence is removed. The
pairs were swept from the released members (tag `v0.13.0`) of every capability the four
archetypes compose; the deprecated `SwitchAcl` is left out (its successor `AccessLists` is new
in 0.14.0 and already bound).

| Pair (released) | Released docstring | Change | Breaking for driver authors |
| --- | --- | --- | --- |
| `ApplianceVlans.set_vlan` / `get_vlan`; `GatewayRedundancy.set_group` / `get_group`; `InterfaceDhcp.set_interface_dhcp` / `get_interface_dhcp`; `LinkAggregation.set_group` / `list_groups`; `RoutedInterfaces.set_interface` / `get_interface`; `SwitchPorts.set_port` / `get_port` | "Create or replace" the object: permits a recreate that resets what the record does not hold | "Create the object, or update in place the parameters the record holds"; every other parameter keeps its value; a family that can only recreate carries the other values across or refuses | yes, a narrowing effective at once |
| `PortSecurity.set_access_policy` / `get_access_policy`; `StormControl.set_config` / `get_config`; `SpanningTree.set_port_config` / `get_port_config` | "Apply" the record: says nothing of the parameters it does not hold | as above | yes, for a driver that resets them |
| `Bgp.set_bgp_config` / `get_bgp_config` (`BgpConfig`, "read and replaced whole"); `Ospf.set_ospf_config` / `get_ospf_config`; `SiteToSiteVpn.set_vpn_config` / `get_vpn_config` ("replaces the previous state whole") | a configuration replaced whole: permits resetting a neighbour's, area's or hub's unreported parameters, and removing objects the read leaves out | the reported fields are written; an object in the record is created or updated in place, one absent is removed only if the read reports it; unreported parameters keep their values | yes |
| `L3Firewall.set_outbound_rules`, `set_inbound_rules`, `set_vpn_rules` ("wholesale"); `L7Firewall.set_rules`; `NatRules.set_one_to_one_rules`, `set_one_to_many_rules`, `set_port_forwarding_rules` (released on `ApplianceNat`); `TrafficShaping.set_shaping_rules`; `SdwanPolicyManager.set_uplink_selection`; `ContentFiltering.set_blocked_categories`, `set_url_rules`; `NtpConfig.set_ntp_servers` (each with its `get_`) | a list replaced whole: permits removing entries its read does not report (a category outside `ContentCategory`, a rule with a condition the record cannot state) | replaces and removes only what its read reports; an unreported entry is left alone, and a write that would have to remove it is refused per value | yes |
| `SyslogConfig.set_syslog_servers` / `get_syslog_servers` | released "replace the list"; this cycle added that the write "also removes a held destination that receives no messages (the one `get_syslog_servers` does not report)" | the added sentence is withdrawn: such a destination is left alone, as above | yes (the sentence is unreleased; the member is released) |
| `StaticRoutes` / `StaticRoute` (class docstrings: "testbed-managed static routes", "A testbed-owned static route") | ownership by creator | "the static routes the device holds": every static route the record describes is listed and managed, whoever created it | yes, for a driver that lists or removes only its own routes |
| `SwitchQos.set_rules` / `get_rules` | the attachment sentence of this cycle | brought under the rule by P5 | (P5) |

The pairs that already conform, one line each:

- `FirewallZones`: `set_zone_defaults` changes only the fields passed; the zone membership
  members add or remove one member; `set_forwarding` writes one pair's action.
- `Firewall` (the CPE gateway): port mappings are added, enabled and removed one by one;
  `set_dmz_host` writes one value its read reports.
- `SdwanPolicyManager.set_default_uplink` and `set_active_active_vpn` leave the rest
  untouched; `get_sla_policies` reports policies whoever created them.
- `SiteToSiteVpn.set_vpn_exclusions` leaves the exclusion kinds outside the contract unchanged.
- `TrafficShaping.set_uplink_bandwidth` and `set_global_client_bandwidth` write one
  direction's limit each.
- `SwitchQos.set_dscp_cos_map`: its read reports every key, so the replace stays in reach;
  `set_trust_mode` writes one port's mode (P5 decouples it).
- `SwitchVlans.create_vlan`, `ThreatPrevention.set_intrusion` and `set_malware`, `PortPoe`,
  `SpanningTree.set_mode` and `set_bridge_priority`, and the per-setting members of
  `WifiRadio`, `WifiBss`, `WifiTransitions`, `WifiOnboarding` and `WifiMesh`: each writes one
  value; the object members (`create_bss`, `delete_bss`, the ACL entries) act on one object.
- the removals (`ApplianceVlans.delete_vlan`, `SwitchVlans.delete_vlan`,
  `LinkAggregation.remove_group`, `FirewallZones.delete_zone`,
  `StaticRoutes.remove_static_route`, `Firewall.remove_port_mapping`, `WifiBss.delete_bss`,
  `SdwanPolicyManager.remove_policy`, `remove_sla_policy`) remove one reported object whole.

A write with no paired read (`FirstHopSecurity`'s four writes, several single-setting writes)
is a question 8 matter, outside this rule.

**Mechanism**: extend
A rung-5 change to released protocols, though no signature or field changes: each write's
docstring cites the rule and loses its contrary sentence, which narrows what every released
implementer of the pair may do, effective at once and recorded under *Breaking for driver
authors*, as the Migration says. It is recorded as `extend`, the rung-5 mechanism for a change
every implementer makes in the release that carries it; nothing is deprecated, since the
narrowing has no old form a caller could keep.

**Placement**: promote (maintainer change) — the modules of the members listed.

**Affected**: the archetypes listed in Item, through the members in the table. The drivers of
families that recreate an object rather than update it, or that hold parameters the records
do not report, carry the other values across or refuse, and state in a `lossy:` line which
unreported parameters they treat as neutral. How many reference drivers change per pair needs
each driver's write read against the rule; the `feat:` PR states the count per row of the table,
with the families that stop satisfying a pair, in its body. In `testoperations.homing`,
`set_subnet_advertised` and the private helper behind `home_client` read and write
`get_vpn_config` / `set_vpn_config`; their behaviour holds under the rule (a subnet absent from
the record that the read reports is still removed), and their docstrings, which rest on
"replaced whole (the `SiteToSiteVpn` contract)", are updated in the `feat:` PR.

**Neutrality evidence**: the rule is family-neutral and changes no shape; which families
recreate rather than update, and which hold parameters a record does not report, is recorded
per driver in its `lossy:` lines under the rule, with the cited source.

**Migration**: old shape — "create or replace", "replaced whole", "wholesale", "testbed-owned";
new shape — the write reaches what its read reports, nothing else. *Breaking for driver
authors*, effective at once, the signatures unchanged: a driver updates in place, carries
unreported values across or refuses per value, leaves unreported objects alone, and manages
objects whoever created them. A test that relied on a write clearing what the read does not
show clears it by a member that reports it, or not at all.

**Verification**: each write's paired read is named in the table; `set(get())` sends no write.

### P8 — model `BgpPeerStatus.admin_stopped`; the cannot-tell `UNKNOWN` of released result enums

**Item**: `P8`, model (`BgpSessionState`, `BgpPeerStatus`, `VpnPeerState`, `UplinkState`,
`StpMode`, released).

**Need**: "The cannot-tell member" (`docs/architecture/precise-types-design.md`) gives
`UNKNOWN` one meaning: the driver cannot tell which of the enum's values applies. It is never
the name for a state the device reports and the enum lacks, which would make it an `OTHER`.
The released `BgpSessionState` docstring says "`UNKNOWN` absorbs vendor representations that do
not map to an FSM state": that reads as an `OTHER`, a home for a real state (a session stopped
administratively, which RFC 4271 places in Idle) beside the cannot-tell case. Lifecycle words
for which the family documents no FSM state (a session being cleared or removed) are the
cannot-tell case and stay under `UNKNOWN`.

*How a test is misled today.* "The session is not established and not failing, so it is shut"
cannot be asserted: an administratively stopped session reads `IDLE` on one family and
`UNKNOWN` on another, and `UNKNOWN` also means "an unmapped word".

**Proposed design**:
```python
class BgpSessionState(StrEnum):        # members unchanged (the six RFC 4271 states, UNKNOWN)
    ...

@dataclass
class BgpPeerStatus:                   # released fields unchanged; one defaulted field added
    peer_ip: str
    remote_as: int
    state: BgpSessionState
    prefixes_received: int | None = None
    uptime_seconds: int | None = None
    uptime_start: UptimeStart | None = None
    admin_stopped: bool | None = None  # new: None = the family does not publish it
```
- `BgpSessionState`: a word the family prints that names no FSM state maps to the FSM state
  the family documents the session to be in; an administratively stopped session is `IDLE`
  (RFC 4271 has no administrative state; a stopped session stays in Idle). `UNKNOWN`: "the
  driver cannot tell which FSM state applies: the device printed a word the driver's mapping
  does not hold, or a word for which the family documents no FSM state (a session being
  cleared or removed), or says it cannot tell" (`docs/archetypes/README.md`, "Unrecognised
  word"). The released sentence goes. No `ADMIN_DOWN` member: the enum holds the states, not
  their causes (maintainer decision of 2026-12-06).
- `BgpPeerStatus.admin_stopped`: `True` where the family reports the session stopped by
  configuration (the neighbour shut down), `False` where it reports that it is not, `None`
  where the family does not publish it. The driver fills it from what the family publishes for
  the session (a state word, a flag, the neighbour's shutdown setting) and never from the FSM
  state ("Nothing derived"). A test that needs "shut, not failing" requires `state is IDLE` and
  `admin_stopped is True`.
- `VpnPeerState.UNKNOWN`: no released sentence; it gains the same meaning ("the driver cannot
  tell whether the peer is reachable"). Conforms in use; P6 keeps it off disagreeing sessions.
- `UplinkState.UNKNOWN`: conforms (the precedent the design names); P2 states it.
- `StpMode.UNKNOWN`: does not conform, and is not changed here (maintainer decision of
  2026-12-06). `StpMode` is both the request enum (`SpanningTree.set_mode(mode: StpMode)`) and
  the result enum (`get_mode`), which rule 2 of "The cannot-tell member" excludes: the request
  and the result are two enums. Its `UNKNOWN`, "a mode the driver cannot classify", may also
  absorb real vendor modes the enum has no member for, which rule 1 excludes. The `feat:` PR
  adds a `GAPS.md` entry naming the fix, a split into a request enum and a result enum (a
  rung-5 change), with a check of which modes the reviewed switch families report; and one
  sentence on `SpanningTree.set_mode`: `StpMode.UNKNOWN` is a caller error (`ValueError`),
  raised before any write. `BridgeConfig.stp_mode` (`L2Bridge`, new in 0.14.0) is the same
  enum on a write (`create_bridge`) and a read (`list_bridges`, `get_bridge`): on the write
  `StpMode.UNKNOWN` is the same caller error, raised before any write; on the read it is the
  cannot-tell member, and `None` keeps "not reported". The `GAPS.md` entry names this field
  too.
- `RouteOrigin.UNKNOWN`: does not conform; P9.

The enums new in 0.14.0 that carry `UNKNOWN` (`WanStatus`, `NtpSyncStatus`,
`UplinkTranslationState`, `OspfNeighborState`, `RedundancyState`, `DslLineStatus`) were
reviewed under question 12 with their own items; `RedundancyState.UNKNOWN` and
`DslLineStatus.UNKNOWN` carry no sentence yet and get the cannot-tell sentence in this
proposal's `feat:` PR. The result-only enums new in 0.14.0 without it are P10. A state enum
without an `UNKNOWN` member fails the read on a word the driver does not recognise: that reply
is unusable ("Unrecognised word", the clause of 2026-12-06).

**Mechanism**: extend
One defaulted field on a released read-only record (rung 3) beside a rung-5 change: the
docstrings of the released enums narrow what a driver may report under `UNKNOWN` and how it
maps an administrative word, effective at once for every BGP driver and recorded under
*Breaking for driver authors*; that narrowing is the item's rung, recorded as `extend`. No
member is added or removed: an `ADMIN_DOWN` member would put a cause beside the states.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`,
`testprotocols.spanning_tree` (the `set_mode` sentence), `testprotocols.models.cpe_gateway`
(the `BridgeConfig` sentence); a `GAPS.md` entry for the `StpMode` split, with the `feat:` PR;
the BGP design gets a dated delta.

**Affected**: `Bgp` on the SD-WAN appliance, the routed L3 switch and the managed router;
`SiteToSiteVpn`; `SpanningTree`. Every BGP driver adds the field (left `None` where the family
does not publish the stop). In the reference corpus, seven router drivers already report an
unmapped BGP state word as `UNKNOWN`, two reduce an administrative suffix to `IDLE` and now fill
`admin_stopped` from it, and one appliance driver already maps its administrative word to `IDLE`
and reports two lifecycle words with no documented FSM state as `UNKNOWN`, which stands; it
fills `admin_stopped` from its word set. Released in 0.13.0: `BgpSessionState`,
`BgpPeerStatus` (`peer_ip`, `remote_as`, `state`, `prefixes_received`), `VpnPeerState`,
`UplinkState`, `StpMode`; the uptime fields of `BgpPeerStatus` and `StpMode.OFF` are new in
0.14.0.

**Neutrality evidence**: RFC 4271 defines six FSM states and no administrative state; a
stopped session stays in Idle (section 8.2.2). Where the administrative stop is printed, per
reviewed family: IOS-XE (and the Catalyst access switch), `Idle (Admin)` in the state column of
the neighbour summary; VeloCloud, the peer state word `IDLEADMIN` beside `IDLE` and
`IDLEPRFXCT` (idle after a prefix limit, not administrative), with the lifecycle words
`CLEARING` and `REMOVED`, for which no FSM state is documented. For Junos OS, VRP, SR OS,
Comware 7, FortiOS and FortiGate, OneOS6, RouterOS, Arista EOS, Aruba CX, Juniper EX, Prisma
SD-WAN and Catalyst SD-WAN the reference drivers record no administrative word yet; where each
publishes the stop is device check 4, and until it is recorded the field reads `None`.

**Migration**: old shape — `UNKNOWN` held unmapped words and non-FSM states, and the
administrative stop was `IDLE` or `UNKNOWN` by family; new shape — a non-FSM word maps to its
documented FSM state, `UNKNOWN` is cannot-tell only, and the stop is `admin_stopped`. *Breaking
for driver authors*, effective at once: a driver maps an administrative word to `IDLE` and
fills `admin_stopped` where its family publishes it. A test that treated `UNKNOWN` as "shut"
asserts `admin_stopped is True`.

**Verification**: read-only.

### P9 — model `RouteOrigin`: a member for every printed origin

**Item**: `P9`, model (`RouteOrigin`, released; `RouteEntry.origin`).

**Need**: `RouteOrigin.UNKNOWN` is "the back-compat default for callers that do not classify
the route", and by the admission rule ("families of at least two vendors, in at least two
archetype sets") also where a family prints an origin the enum does not name: the per-family
lines of the managed-router and L3-switch designs read EIGRP, kernel, subscriber, DHCP, PPP and
VPN routes as `UNKNOWN`. That is an `OTHER` beside the cannot-tell case ("The cannot-tell
member", rule 1).

*How a test is misled today.* "No route reads `UNKNOWN`" fails on a family that prints a
documented origin with no member; "the default route is learned by DHCP" cannot be asserted
at all.

**Proposed design**: the admission rule in the docstring is replaced: a member is admitted for
every origin a reviewed family prints, named for the protocol or the route kind, never for a
vendor's word. `UNKNOWN` means the origin is not known: the producer does not classify the
route, or the driver does not recognise the printed word (maintainer decision of 2026-12-06).
`RouteEntry.origin` keeps its default `UNKNOWN`. The members to add, from the printed origins
the designs record as reading `UNKNOWN` today:
```python
class RouteOrigin(StrEnum):            # released and 0.14.0 members unchanged
    ...
    EIGRP = "eigrp"            # learned by EIGRP (RFC 7868)
    KERNEL = "kernel"          # held by the operating system's kernel outside the routing processes
    SUBSCRIBER = "subscriber"  # installed for an access session the device terminates
    DHCP = "dhcp"              # installed from a DHCP lease the device holds
    PPP = "ppp"                # installed by a PPP session (its peer or its default route)
    VPN = "vpn"                # installed by a VPN tunnel's negotiation
    CELLULAR = "cellular"      # installed by a cellular modem's data session
```
Each driver maps its family's printed origins with the cited word; the `feat:` PR's sweep of
each reviewed family's printed origin list completes the set (Device checks, 5), and a printed
origin it finds with no member gets one under the same rule. Until device check 5 shows whether
the two subscriber words name the same route kind, each of the two drivers maps its word to
`SUBSCRIBER` only where its cited documentation states that the route is installed for an
access session the device terminates; otherwise the word reads `UNKNOWN`, listed with the
driver as a check. If the enum grows out of hand, the field becomes plain text later (the
maintainer's recorded fallback): a retype by deprecation, not part of this proposal. Proposed
trigger, a prompt to reconsider and not an automatic switch (maintainer decision of
2026-12-06): when more than ten members are admitted on one reviewed family's evidence alone
(five of the seven above are), or an origin can be named only by a vendor's word, the next
proposal that adds an origin argues why the enum stays.

**Mechanism**: extend
Added members on a released result enum (an addition the contract surface check reports) and
a narrowed meaning of `UNKNOWN`. A consumer that matches the enum exhaustively adds the cases;
a driver maps the newly named origins, effective at once. A retype to `str` would give up the
closed set for a vocabulary the reviewed families keep small.

**Placement**: promote (maintainer change) — `testprotocols.models.wan_edge`; the designs of
the L3 switch and the managed router get dated deltas superseding their "read as UNKNOWN"
lines.

**Affected**: `RoutingRead` (L3 switch, managed router), `Router.get_routing_table` and
`Bgp.get_learned_routes` (`RouteEntry.origin`). The drivers whose family prints one of the
origins map it. Released in 0.13.0: `RouteOrigin` with `UNKNOWN`, `STATIC`, `CONNECTED`,
`OSPF`, `BGP`, `LOCAL`; `ISIS`, `RIP` and `AGGREGATE` are new in 0.14.0.

**Neutrality evidence**: EIGRP: IOS-XE (informational RFC 7868, one family of the reviewed
set; the protocol itself stays outside the neutral contract, only its routes are named).
Kernel: FortiOS. Subscriber: Junos OS `Access`, VRP `UNR` (user network routes); whether the
two mean the same kind is part of device check 5. DHCP, VPN and modem routes: RouterOS. PPP and
IPsec routes: OneOS6 (IPsec read as `VPN`). Cellular: the RouterOS modem route. Question 10:
the set names protocols and route kinds, which the reviewed families extend rarely and do not
coin per release; it stays small and closed over the reviewed set.

**Migration**: old shape — printed origins with no member read `UNKNOWN`; new shape — each has
a member, and `UNKNOWN` is "not known" only. *Consumer action*: an exhaustive match adds the
cases. *Breaking for driver authors*: a driver maps the origins its family prints.

**Verification**: read-only.

### P10 — model: `UNKNOWN` on the result-only state enums new in 0.14.0

**Item**: `P10`, model (`ProbeVerdict`, `WpsSessionState`, `CellularTechnology`,
`HostAttachment`, all new in 0.14.0, unreleased).

**Need**: "Unrecognised word" makes a word the driver does not recognise fail the read where
the enum has no `UNKNOWN` member (the clause of 2026-12-06). For a result enum that a driver
fills from the device's words, that fails the whole read on one new word. Released, adding the
member would be an addition every exhaustive consumer meets; unreleased, it costs nothing.

**Proposed design**: each enum gains `UNKNOWN = "unknown"`, a word the driver does not
recognise, and nothing else (maintainer decision of 2026-12-06). The four are result-only: no
member or operation takes any of them as a parameter (verified on main: each types one field of
a read's record, `ProbeState.verdict`, `WpsState.session`, `CellularState.technology`,
`LanHost.attachment`), so rule 2 of "The cannot-tell member" admits the member.
- `ProbeVerdict`: `NOT_REACHED` (the family's word covers "ran and unreachable" and "no result
  yet") and `PENDING` (held, no result yet) keep their exact meanings. `StaticRoute.probe`'s
  sentence on an unstated installation adds `UNKNOWN` beside `PENDING` and `None`.
- `WpsSessionState`: `IDLE`, `ACTIVE`, `SUCCESS`, `FAILED`, `TIMEOUT` keep theirs.
- `CellularTechnology`: `None` on the field keeps "the family, or the technology in use,
  reports none"; an unrecognised technology word reads `UNKNOWN`.
- `HostAttachment`: `None` on the field narrows to one meaning, "the family does not publish
  how the host attaches"; an unrecognised medium word reads `UNKNOWN`; a medium a reviewed
  family documents beyond Ethernet and Wi-Fi is a member of its own (rule 1), not `None`
  (device check 6).

**Mechanism**: extend
An added member on each of four model enums. They are unreleased, so no deprecation and no
consumer action; the rung is named for the change, not for its cost.

**Placement**: promote (maintainer change) — `testprotocols.models.router`,
`testprotocols.models.wifi`, `testprotocols.models.cpe_gateway`; the unreleased CHANGELOG rows
of the four enums are amended in place.

**Affected**: `ReachabilityProbe` and `StaticRoute.probe` (managed router),
`WifiOnboarding.get_wps_state`, `CellularWan` and `HostTable`. Every driver that maps a word to
one of them reads an unmapped word as `UNKNOWN` instead of failing.

**Neutrality evidence**: the change names no family; the mappings and their cited words are the
drivers'.

**Migration**: none: unreleased.

**Verification**: read-only.

### P11 — capability protocol `SiteToSiteVpn`: overlay metrics per session

**Item**: `P11`, capability protocol (`SiteToSiteVpn.get_vpn_path_metrics`, released; a new
member `get_vpn_session_metrics`) and model (`VpnSessionMetrics`, new).

**Need**: `get_vpn_path_metrics` is keyed by local uplink and "aggregated over every overlay
peer, or over the single peer named by *peer*". On the families whose sessions run per remote
transport or per remote device, that key is the incomplete key P6 corrects, and the aggregate
is one the driver makes: in the reference corpus the drivers of 8 of the 13 families that
implement the read average or otherwise combine per-session or per-peer figures into the
per-uplink one, which "Nothing derived" forbids. The read cannot be joined to the peer records
P6 keys completely. The review of round 1 noted the defect (N6); the maintainer decided to fix
it in this proposal.

*How a test is misled today.* "The path to H over wan1 has loss below 1 %" passes on a family
whose figure for wan1 is the mean of a lossless session and a lossy one, and fails on a family
that reports the device's own per-uplink figure, for the same network.

**Proposed design**:
```python
# SiteToSiteVpn, new
def get_vpn_session_metrics(self, timespan_s: int) -> list[VpnSessionMetrics]: ...

@dataclass(frozen=True)
class VpnSessionMetrics:
    """Overlay path quality of one session, as the device measures it over the window. A
    record with no remote part may cover the sessions of its (name, uplink) pair, where the
    device publishes one figure for the pair."""

    name: str                      # the peer, as VpnPeerStatus.name
    uplink: str | None             # the local uplink (P3); None = the family does not report it
    remote_device: str | None      # as VpnPeerStatus.remote_device
    remote_transport: str | None   # as VpnPeerStatus.remote_transport
    latency_ms: float | None       # None = the family does not publish this figure
    jitter_ms: float | None
    loss_percent: float | None
    mos: float | None
    figures_span: VpnMetricsSpan   # what the figures cover

class VpnMetricsSpan(StrEnum):
    REQUESTED_WINDOW = "requested_window"  # the figures cover the window the caller asked (timespan_s)
    DEVICE_WINDOW = "device_window"        # the figures cover a window the device fixes, not the one asked
    CURRENT = "current"                    # a current value; no window
    UNSTATED = "unstated"                  # the family does not state what the figures cover

# SiteToSiteVpn, released, deprecated
def get_vpn_path_metrics(
    self, timespan_s: int, peer: str | None = None
) -> dict[str, PathMetrics]: ...
```
The record has the key of the peer record, `(name, uplink, remote_device, remote_transport)`,
so the two reads join; each key part has the meaning P6 gives it, and the key is unique in the
list. One record per session the device holds a measurement for in the window; nothing is
aggregated across sessions, peers or uplinks, and a session with no measurement in the window
is absent (presence is evidence the session carried measured traffic, as in the released read).
A family whose device publishes one figure for a peer and local uplink that covers several
sessions reports one record per `(name, uplink)` with the device's own figure for the pair and
the remote parts `None`, as P6 does for the peer record (maintainer decision of 2026-12-06); the
record's docstring says that a record with no remote part may cover that pair's sessions. A
driver never combines per-session figures itself, and the key stays unique.
Each figure is the one the device publishes for the session over the window, `None` where the
family does not publish that figure; a driver never computes one from others ("Nothing
derived"). There is no `peer` filter: the caller selects by any key part. `timespan_s` keeps its
released meaning: the caller owns the freshness trade. What the figures cover is fixed by the
device, so it is a tag on the result ("Ask or tag"; maintainer decision of 2026-12-06):
`figures_span`, named as `ProbeState.figures_span` is. `VpnMetricsSpan` is a result enum only
(rule 2 of "The cannot-tell member"), and `UNSTATED` is its cannot-tell member. A probe the
driver runs for the window reads `REQUESTED_WINDOW`. A test that compares figures across
families requires the same span on both. `CURRENT` is kept for a family not yet seen on the
session read: of the reviewed families, only the two that publish a per-uplink health-check
figure publish a current value, on the deprecated per-uplink read (see Neutrality evidence).
An empty list means that no session had a measurement in the window, a device in no overlay
included; a test that needs "no overlay" reads `get_vpn_peers`. A family that publishes no
per-session figure
refuses the member (`NotSupportedError`). During the period `VpnPeerStatus.uplink` reads `""`
where the new record reads `None`; a test that joins the two treats them alike.

The record follows the repository's conventions for a record new in this release (rule C5 of
`docs/architecture/precise-types-design.md`): a plain frozen dataclass with precise
annotations, no `__post_init__`, constraints stated in the docstring. Its fields carry no
default: it is constructed by drivers only, each of which states every field, and a default
would let a driver leave a key part unset by omission. The key parts come first, then the
figures in the order of the released `PathMetrics`, then their tag.

`get_vpn_path_metrics` is deprecated, earliest removal six months after 0.14.0. During the
period it is implemented only where the device itself publishes a figure per local uplink
(the figure the family's own overlay steering evaluates); a driver that would have to average
or otherwise combine sessions refuses it at once (`NotSupportedError`). Its period docstring
replaces "aggregated over every overlay peer, or over the single peer named by *peer*" and "a
windowed aggregate" with: the figure is the device's own per-uplink figure; *peer* is refused
per value (`NotSupportedError`) where that figure is not a figure for the named peer; where the
device publishes a current value rather than a figure over *timespan_s*, the driver says so in
the docstring's `lossy:` line, or refuses the read.

**Mechanism**: extend
A new member on the protocol that owns the overlay (rung 5, breaking for every implementer,
with the stub as its migration line) and the deprecation of the released member it replaces
(rung 5, `deprecate`); `extend` is named as the change every implementer makes in this release.
A defaulted key field on `PathMetrics` would leave a `dict` keyed by uplink, which cannot hold
two sessions on one uplink; a `peer` parameter cannot select a remote device or transport; a
new capability would split the overlay's reads.

**Placement**: promote (maintainer change) — `testprotocols.site_to_site_vpn`;
`VpnSessionMetrics` and `VpnMetricsSpan` in `testprotocols.models.sdwan_appliance`, beside
`VpnPeerStatus`; a row in
`DEPRECATIONS.md` (kind `member`); a dated delta in the site-to-site VPN design.

**Affected**: `SiteToSiteVpn` on `SdwanApplianceDevice` (released) and `ManagedRouterDevice`
(unreleased). *Breaking for driver authors*: every driver adds the member, or the stub
`raise NotSupportedError("VPN session metrics")`; the drivers that combine sessions refuse
`get_vpn_path_metrics` at once. Counts, from the reference corpus: of the 13 families that carry
the read (5 SD-WAN appliance, 8 managed router), 2 refuse it today; 3 publish a per-uplink
figure and keep the deprecated read for the period; 8 combine figures and refuse it at once.
The session read is reachable on 9 of the 13 (4 appliance, 5 router): the families whose device
publishes, or whose driver runs, a measurement per session; the other 4 refuse it. No
`testoperations` operation calls either member. Released in 0.13.0: `get_vpn_path_metrics`,
`PathMetrics`.

**Neutrality evidence**: a per-session figure: Meraki MX (the organisation VPN statistics, per
peer and per `senderUplink` / `receiverUplink` pair, "getOrganizationApplianceVpnStats"),
VeloCloud (per peer path), Catalyst SD-WAN (application-route statistics by local colour, remote
system address and remote colour), Prisma SD-WAN (the link-quality series per WAN interface
filtered by remote site); IOS-XE, VRP, Comware 7, Junos OS and OneOS6 (a probe the driver runs
per peer and tunnel). A per-uplink figure the device publishes: FortiGate and FortiOS (the
SD-WAN health-check member's latency, jitter and loss), Prisma SD-WAN (the link-quality series
per WAN interface). Neither: SR OS and RouterOS (no overlay path figure). The span, per family
of the session read: `REQUESTED_WINDOW` for Meraki MX (`timespan`), VeloCloud (`interval`),
Prisma SD-WAN (the one-minute datapoints of the window asked) and the five probe families (a
probe the driver runs for the window); `DEVICE_WINDOW` for Catalyst SD-WAN (the BFD probes'
polling window). FortiGate and FortiOS publish a current value (`CURRENT`), on the deprecated
per-uplink read only.

**Migration**: old shape — per local uplink, aggregated over peers; new shape — per session,
on the peer record's key. *Deprecated*: `get_vpn_path_metrics` (kind `member`); a caller moves
to `get_vpn_session_metrics` and selects by key. *Breaking for driver authors*: the new member
or its stub; a driver that combines sessions refuses the deprecated read. *Consumer action*: a
test of the deprecated read on a family whose driver now refuses it moves to the session read.

**Verification**: read-only.

## Out of scope

- the probe figures' span and verdict, the per-queue class counters, the CPU load's scope and
  window, and `NtpSyncStatus`: the sweep's findings on members new in 0.14.0, handled in the
  managed-router scope work (PR #115);
- `WanStatus`: already carries `UNKNOWN`, and its further members wait for an evidence sweep of
  the printed status words;
- a read of the capacity the device measured for an uplink (wanted beside P1's declared pair,
  as `get_uplink_measured_capacities() -> dict[str, UplinkCapacity]`, `None` in a direction
  where the device holds no measurement for it, refused by a family that never measures; read
  only). It is a named gap, pending evidence: where the reviewed families publish the
  measured figure could not be confirmed from their documentation. A `GAPS.md` entry naming
  this proposal lands with the `feat:` PR;
- any `testoperations` operation other than `verify_home` (P6): a reader or wait over the new
  fields is for a separate review;
- a retype of `RouteEntry.origin` to text, the maintainer's fallback should `RouteOrigin` grow
  out of hand (P9);
- the "Shared-object scope" rule itself (`docs/archetypes/README.md`): the maintainer schedules
  a separate review of it against question 12, across every member it touches. P5 follows the
  rule as it stands;
- the split of `StpMode` into a request enum and a result enum: a `GAPS.md` entry with the
  `feat:` PR (P8);
- the breakdown of P11's session read on the probe families: there the read configures or
  starts a probe, waits for the window and reads the result, an orchestration kept whole as the
  released read already is. The breakdown (the `ReachabilityProbe` members, combined by a
  `testoperations` operation that owns the wait and the cleanup) is a later item; a `GAPS.md`
  pointer lands with the `feat:` PR;
- a name for a rung-5 narrowing in `docs/proposals/README.md` (P7 records one as `extend`):
  a separate `docs:` change.

## Release and migration

- **All in 0.14.0**, already a MINOR release.
- *Breaking for driver authors*: P1 (`set_uplink_declared_capacity`,
  `get_uplink_declared_capacities`, stub `raise NotSupportedError("declared uplink capacity")`;
  the limit pair narrowed to enforced limits); P2 (the narrowed `UP`, `DEGRADED`, `UNKNOWN`); P3
  (the identity rule; `Router.get_link_health(uplink, *, wan_label)`); P4 (the two booleans,
  `set_default_uplink(uplink: str | None)`); P5 (the `ports` parameter, `get_rule_ports`, the
  trust decoupling; a shared-object family's `lossy:` line; the atomic replace where the family
  has one); P6 (the session key, `remote_device`, `remote_transport`); P7 (the reach rule on the
  pairs listed); P8 (`admin_stopped`, the non-FSM words, the cannot-tell `UNKNOWN`); P9 (the
  origins a family prints); P11 (`get_vpn_session_metrics`, stub `raise
  NotSupportedError("VPN session metrics")`; a driver that combines sessions refuses
  `get_vpn_path_metrics` at once). Each carries its migration line as written in the item.
- *Added*: `UplinkCapacity` (P1); `UplinkStateBasis`, `UplinkState.CONNECTING`,
  `UplinkStatus.carrying_traffic`, `UplinkStatus.state_basis` (P2); `UplinkStatus.transport`
  (P3); `PortScope` (P5); `VpnPeerStatus.remote_device`, `VpnPeerStatus.remote_transport`,
  `testoperations.homing.HomeDetails.peers` (P6); `BgpPeerStatus.admin_stopped` (P8);
  `RouteOrigin.EIGRP`, `KERNEL`, `SUBSCRIBER`, `DHCP`, `PPP`, `VPN`, `CELLULAR` (P9);
  `UNKNOWN` on `ProbeVerdict`, `WpsSessionState`, `CellularTechnology`, `HostAttachment` (P10,
  unreleased enums); `SiteToSiteVpn.get_vpn_session_metrics`, `VpnSessionMetrics`,
  `VpnMetricsSpan` (P11).
- *Changed*: the docstrings of `BgpSessionState`, `VpnPeerState`, `RouteOrigin` (P8, P9), of
  the write members P7 lists, of `UplinkSelectionSettings.default_uplink` and
  `SdwanPolicyManager.get_default_uplink` (P4, the designated primary), of
  `SpanningTree.set_mode` and `BridgeConfig` (P8, `StpMode.UNKNOWN` a caller error on a write).
- *Deprecated*, each with a `DEPRECATIONS.md` row, earliest removal six months after 0.14.0:
  `UplinkState.STANDBY` (P2, one row each on `UplinkStatus.state`, `LinkStatus.state` and
  `LinkHealthReport.state`, kind `field`); `""` as "no primary"
  in `UplinkSelectionSettings.default_uplink` and the `SdwanPolicyManager.get_default_uplink`
  return (P4, announced); the `wan_label` keyword of `Router.get_link_health`, replaced by
  `uplink` (P3, kind `parameter`); a call of `SwitchQos.set_rules` without `ports`, narrowing
  to a required parameter (P5, kind `parameter`);
  `testoperations.homing.HomeDetails.peer_states` (P6, kind `field`);
  `SiteToSiteVpn.get_vpn_path_metrics` (P11, kind `member`).
- *Consumer action*: P4 (the booleans read `bool | None`; `default_uplink` is the designated
  primary, carrying all default-routed traffic only while `load_balancing_enabled` is not
  `True`); P2 (a reader of `STANDBY` tests `state is UplinkState.UP and carrying_traffic is
  False`); P3 (a keyword caller of `get_link_health` passes `uplink=`); P5 (a caller
  of `set_rules` passes `ports`); P6 (a reader of `peer_states` moves to `peers`, and a test
  selects a peer's records by the complete key); P8 (a test that read `UNKNOWN` as "shut" reads
  `admin_stopped`); P9 (an exhaustive match of `RouteOrigin` adds the cases); P11 (a reader of
  `get_vpn_path_metrics` moves to `get_vpn_session_metrics`). A consumer that runs with warnings
  as errors migrates the P3 and P5 calls before it upgrades, or filters their
  `DeprecationWarning` for the period.
- `GAPS.md`: a new entry for the measured-capacity read (see "Out of scope"), one for the
  `StpMode` request/result split, naming `BridgeConfig.stp_mode` too (P8), and a pointer for
  the breakdown of the probe families' session read (P11), all landing with the `feat:` PR.
- Unreleased rows amended in place, never doubled: `get_uplink_limits`, `BandwidthLimit` (P1);
  `get_trust_mode` and the `set_rules` attachment sentence (P5); `reset_tunnel` and the
  `VpnPeerStatus` uptime fields (P6); `ProbeVerdict`, `WpsSessionState`, `CellularTechnology`,
  `HostAttachment` and the `StaticRoute.probe` sentence (P10, unreleased: no consumer action).
- The `feat:` PR also carries the cannot-tell sentence of `RedundancyState.UNKNOWN` and
  `DslLineStatus.UNKNOWN` (P8), and one sentence in the `DeviceHealthWhiteBox` class docstring:
  through `DeviceManagement`, a host that hides the load-average figure refuses
  `read_load_average` (maintainer decision of 2026-12-06), replacing "a host always has the
  figure"; the `testoperations.homing` docstrings that rest on "replaced whole (the
  `SiteToSiteVpn` contract)" (P7); the counts of reference drivers that change per P7 row, in
  its body; a dated entry for the two P4 booleans among the no-period exception's instances in
  `docs/architecture/precise-types-design.md`.
- `SPLITS.md`: one entry for P1. Dated deltas in the designs of the SD-WAN appliance (P2,
  P4), the L2 switch (P5), the site-to-site VPN (P6, P11), BGP (P8), the L3 switch (P9) and the
  managed router (P1, the declared pair unsupported on all eight families; P9).
- Reference corpus, before the `feat:` PR merges: every appliance and router driver implements
  or refuses P1's pair with its cited source; every appliance driver P2 to P4 and P6; every
  switch driver P5; every reference driver P7 to P11 on the members it implements; the device
  checks below are recorded per family as checks, not guessed.

## Reviewer questions

0. **Neutrality.** Vendor and tool names appear only in Neutrality evidence. The use case is a
   neutral sweep id; no consumer is named.
1. **Recorded decisions.** The items amend: the SD-WAN appliance design's `UplinkState` list
   (P2); the site-to-site VPN design's "peer site name (normalized; plugin maps)" (P6), now
   bound to the hub's name; the harmonisation proposal's P8 `get_trust_mode`, kept, and the
   attachment sentence of this cycle, replaced (P5); the managed-router scope proposal's P10,
   whose `reset_tunnel` now acts on the peer over every uplink (P6). The narrowings of `0` in
   `set_uplink_bandwidth` and of `WanStatus` in this cycle are the precedent for a narrowing
   effective at once (P1, P2). New evidence for each reopening is the item's Need. Rule C1 (no
   run-time code in `testprotocols`) is kept: the two deprecation warnings of P3 and P5 are
   raised by each implementing driver, attributed to the caller's line, and stated in the
   members' docstrings (maintainer decision of 2026-12-06). P7 applies "Whom the rule binds" of
   "Read and write reach" to the released pairs; P8 replaces the released `BgpSessionState`
   sentence, which "The cannot-tell member" no longer allows; P9 replaces the two-vendor
   admission rule of `RouteOrigin` and supersedes the "read as UNKNOWN" origin lines of the L3
   switch and managed-router designs; P11 deprecates `get_vpn_path_metrics`, whose per-uplink
   aggregate the review of round 1 found (N6). "Shared-object scope" is not reopened: P5
   follows it, and its review against question 12 is scheduled separately (Out of scope).
2. **Vendor and tool neutrality.** Each item grades the families of its domain's reviewed list:
   the SD-WAN appliance families (P1 to P4, P6), the managed-router families (P1, P6) and the
   switch families (P5), and names which family falls in which group; P8 and P9 grade the
   BGP and routing families of the three routed archetypes; P11 the appliance and router
   families. P7 and P10 name no family; P7's effect on the reference drivers is counted in the
   `feat:` PR.
3. **Placement ladder.** Rung 3, beside a higher rung in the same item: P3's `transport`, P6's
   `remote_device`, `remote_transport` and `HomeDetails.peers`, P8's `admin_stopped`. Rung 5:
   P1, P5, P7, P8, P9, P10 and P11 (`extend`; P5's parameter becomes required by deprecation;
   P7 and P8 narrow released docstrings at once; P10's enums are unreleased; P11 also deprecates
   `get_vpn_path_metrics`), P2, P3 (the `wan_label` rename and the identity rule), P4 and P6
   (the identity rule and `HomeDetails.peer_states`) (`deprecate`). No item is rung 1: each
   narrowing breaks drivers at once. No rung 6: every
   concern has an owning protocol. Each item says why no lower rung fits.
4. **Correct home.** All in `testprotocols`, apart from P6's `testoperations.homing` change,
   which follows the record the operation reads; nothing is plugin-local, because the
   divergence is in the contract's meaning, which every consumer reads.
5. **Overlap with capability protocols.** P1's capacity pair beside the limit pair, the
   per-client limit and the per-class limit (checked, none declares a capacity); P5's scope
   beside `set_trust_mode`, whose overlap is removed; P3 binds `Router`'s WAN-link members, so
   a device composing `Router` and `WanUplinks` names an uplink one way in both; P11's session
   read replaces the per-uplink read and joins `get_vpn_peers` on one key.
6. **Overlap with operations.** One: `testoperations.homing.verify_home` reads `get_vpn_peers`
   and keyed its details by name, which P6 changes to the records as read, with question 12's
   three operation checks applied in the item. `set_subnet_advertised` and the helper behind
   `home_client` in the same module read and write `get_vpn_config` / `set_vpn_config`, a P7
   pair: their behaviour holds under the rule, and their docstrings, which rest on "replaced
   whole", are updated in the `feat:` PR. No operation calls `get_vpn_path_metrics`. None is
   proposed.
7. **One consumer, and why now.** The evidence is the divergence itself: the reference drivers
   of each domain's reviewed families, as named in each item's Neutrality evidence, read one
   member in several ways, and a test written against one group is silently wrong on another.
   Why now: every member here is released, so each change costs a deprecation of six months or
   a breaking row; 0.14.0 is already a MINOR release with breaking rows on these same protocols
   (`TrafficShaping`, `SwitchQos`, `SiteToSiteVpn`, the `VpnPeerStatus` uplink), and the
   members of this cycle that the items touch (`get_uplink_limits`, `BandwidthLimit`,
   `get_trust_mode`, `reset_tunnel`) change free before the release and would each need a
   deprecation after it. The corpus drivers these items touch are being revised for 0.14.0
   anyway.
8. **Every write verifiable.** `set_uplink_bandwidth` / `get_uplink_limits`;
   `set_uplink_declared_capacity` / `get_uplink_declared_capacities` (P1); `set_default_uplink` /
   `get_default_uplink` and `get_uplink_selection_settings`, `set_active_active_vpn` /
   `get_uplink_selection_settings` (P4); `set_rules` / `get_rules` and `get_rule_ports`,
   `set_trust_mode` / `get_trust_mode` (P5). `reset_tunnel` is a lever confirmed on each
   record of the peer (P6). P2 and P3 change reads only. `set_uplink_declared_capacity` and
   `set_rules` carry the failure-outcome sentence of the sibling writes; a family that attaches
   the rules to ports in a second device step states that step's window as a `lossy:` line. The
   values of `get_rules` and `get_rule_ports` are always a valid write of `set_rules`. P7 names
   the paired read of each write it binds, and under it `set(get())` sends no write; P8 to P11
   change reads only.
9. **Precise types.** Closed sets are enums (`UplinkStateBasis`, `PortScope`, the `UplinkState`
   additions); `transport` is `str`, an open value (user labels on one family); absence is `X |
   None`, with the announced `""` of P4 the only placeholder, and that only for the period.
   `remote_device` and `remote_transport` are `str | None`, open values (the device's own
   identifier and transport name), each `None` with one meaning (the record names none);
   `admin_stopped` is `bool | None`, `None` = not published. `VpnSessionMetrics` is a plain
   frozen dataclass with no defaults (C5), its figures `float | None`, `None` = not published,
   and its `figures_span` a closed result enum, `VpnMetricsSpan`.
   `UplinkCapacity` is a frozen dataclass whose `None` in a direction has one meaning (nothing
   declared), with no outer `None` on the pair. `PortScope` replaces a string `"all"`, because
   the precise-types rule admits no `Literal`.
10. **Proportionality.** Eleven items with one origin (the sweep and the rules it produced)
    and one deadline (0.14.0); P7 is docstring changes only. No enum gains `OTHER` or a
    raw-word companion: an unmapped word reads `UNKNOWN` (P2, P8 to P10), as `WanStatus` does.
    `RouteOrigin` grows by seven members (P9): the set names protocols and route kinds, a small
    vocabulary the reviewed families extend rarely, not an open vendor taxonomy; should it grow
    out of hand, the field becomes text (the maintainer's fallback; its trigger, in P9, prompts
    the next proposal that adds an origin to argue why the enum stays). `VpnMetricsSpan` (P11)
    is a tag of four members, one of them the cannot-tell `UNSTATED`, not an `OTHER`.
    `BgpSessionState` gains no
    cause member; the stop is a field (P8). One enum has one member (`PortScope`), the price of
    typing the scope precisely. No transition code in `testprotocols`: the deprecations are
    stated (C1 to C6).
    The measured-capacity read is left out until its evidence is in.
11. **Method grain.** *Atomic*: `set_rules` replaces the list and the scope; where the family
    documents an atomic replace (one commit of a candidate configuration, a configuration
    session) the driver uses it, and only a window the family cannot avoid is a `lossy:` line
    with its source. *Orthogonal*: P5 ends the one overlap the sweep found,
    the trust write moving the rules; P1 keeps one writer per device setting where a family's
    capacity also caps. *Covered*: each split member is refused by the group it does not fit,
    and the refusals are named per item. *Orchestration*: no member waits and none prescribes a
    call order.
12. **Unambiguous members.** The proposal is the rung-5 correction question 12 asks for in
    released members. Per item:
    - P1, *One meaning*: a limit pair and a declared pair; `None` in `UplinkCapacity` is
      "nothing declared", `0` in `BandwidthLimit` "no limit".
    - P2, *Values carry their meaning*: `state` is usability; `carrying_traffic` `False` is
      "reported as not carrying traffic", with no reason implied; `UNKNOWN` cannot-tell.
      *Ask or tag*: the basis is a tag.
    - P3, *Identity*: the uplink is the interface the device names; a label is `transport`.
    - P4, *Values carry their meaning*: `default_uplink` is the designated primary, its
      traffic share stated against `load_balancing_enabled`; `None` is "no primary".
    - P5, *Ask or tag*: the scope is a required request parameter; a shared-object family
      states its reach under "Shared-object scope".
    - P6, *Identity*: `(name, uplink, remote_device, remote_transport)`, each `None` "the record
      names none"; the operation checks pass for `verify_home`.
    - P7, *One meaning*: a write reaches what its read reports.
    - P8, *Values carry their meaning*: `UNKNOWN` is cannot-tell; the stop is a tag of its own.
      `StpMode` breaks rule 2 and is recorded for a split (`GAPS.md`).
    - P9 and P10, *Values carry their meaning*: a member per printed value; `UNKNOWN`
      cannot-tell.
    - P11, *Identity*: the peer record's key; *One meaning*: a figure per session, nothing
      combined; *Ask or tag*: the caller asks the window (`timespan_s`), and `figures_span`
      tags what the device's figures cover.

## Maintainer decisions (2026-12-06)

1. **P1**: the pair is named for what the operator entered (`set_uplink_declared_capacity`,
   `get_uplink_declared_capacities`); `UplinkCapacity` has `int | None` per direction, `None`
   = nothing declared for that direction, and no outer `None`. A measured-capacity read is
   wanted and waits for evidence (Out of scope).
2. **P2**: `UplinkStateBasis` gains `CONTROL_CONNECTION`; `COMPOSITE` is strictly a mixed
   status; `state_basis` defaults to `UNSTATED`.
3. **P3**: the identity rule binds `Router.get_wan_path_metrics` and `Router.get_link_health`;
   `wan_label` is renamed `uplink` by deprecation.
4. **P4**: the two booleans widen in place to `bool | None` under the no-period exception.
5. **P5**: `PortScope.ALL`; `ports` becomes required by deprecation; `get_rule_ports` returns
   `[]` with no rules held, and `set_rules([], ...)` is accepted with any scope.

Second walk-through, the same day:

6. **P1, the unverified family**: it implements the declared-capacity pair and refuses the
   limit pair; whether its declaration caps traffic is a device check, and the rule for a
   setting shown to cap (it moves to the limit pair; one writer per setting) stays.
7. **P1, one direction alone**: a one-direction record is refused per value until a device
   shows the family accepts it; a device check for both declaring families.
8. **P2, the `STANDBY` register row**: recorded on the row of each field that carries the enum,
   kind `field` (three fields: P2's Migration).
9. **P3 and P5, the deprecation warning**: the protocol states the period behaviour in the
   docstring; each implementing driver raises the `DeprecationWarning`, attributed to the
   caller's line; nothing in `testprotocols` warns (C1).
10. **P6, the peer key**: the device's own key, complete, `(name, uplink, remote_transport)`;
    `VpnPeerStatus.remote_transport: str | None = None`; one record per session, nothing folded,
    no `UNKNOWN` for disagreeing sessions; the peer name stays the handle of the metrics
    (superseded by 19 and 20), the reset, `VpnHub` and the configuration pair.
    `testoperations.homing` follows the records.
11. **P8, BGP's non-FSM words**: mapped to the FSM state the family documents (a stopped session
    is `IDLE`), `UNKNOWN` where none is documented; `BgpPeerStatus.admin_stopped: bool | None =
    None`; no `ADMIN_DOWN`.
12. **P9, `RouteOrigin`**: a member for every origin a reviewed family prints, neutrally named;
    the two-vendor rule goes; `UNKNOWN` = the origin is not known. Fallback: if the enum grows
    out of hand, the field becomes plain text later.
13. **P10**: the result-only state enums new in 0.14.0 gain `UNKNOWN` before the release.
14. **P6, `HomeDetails.peer_states` during the period**: a peer name whose records differ is
    left out of the mapping; no state is derived for it and it is not mapped to `UNKNOWN`. The
    released `details` dict follows.
15. **P9, the names**: `SUBSCRIBER` and `CELLULAR` are accepted as proposed, and `EIGRP` is
    admitted under its protocol's own name though one vendor's families print it. **P8**: the
    administrative stop is evidenced for two families; for the others `admin_stopped` reads
    `None` until the device check is made.

Third walk-through (2026-12-06), on the review of round 1:

16. **C4 (P5)**: follow "Shared-object scope". The refusal sentence goes; a shared-object
    family accepts `PortScope.ALL`, states the network-wide reach in a `lossy:` line, and
    refuses a port list per value where it cannot narrow to ports. The maintainer schedules a
    separate review of that rule against question 12, across every member it touches.
17. **C2 (P2)**: `carrying_traffic` `False` = "the family reports the uplink as not carrying
    traffic", no reason implied; `None` = no role published; the `STANDBY` migration is
    `state is UplinkState.UP and carrying_traffic is False`.
18. **C3 (P4)**: `default_uplink` / `get_default_uplink` = the uplink the family designates as
    primary, carrying all default-routed traffic only while `load_balancing_enabled` is not
    `True`; `None` (until then `""`) = no primary. The released sentence is replaced in both
    docstrings; the names are kept.
19. **C6 (P6)**: a fourth key part, `VpnPeerStatus.remote_device: str | None = None`; the key is
    `(name, uplink, remote_device, remote_transport)`.
20. **C6, further (P11)**: the metrics read is fixed in this proposal:
    `get_vpn_session_metrics(timespan_s)` returning `VpnSessionMetrics` per session on the peer
    record's key, nothing aggregated, no `peer` filter; `get_vpn_path_metrics` is deprecated and,
    for the period, implemented only where the device publishes a per-uplink figure.
21. **C9 (P8)**: no split now. `StpMode` is recorded as both request and result enum; the
    `feat:` PR adds a `GAPS.md` entry for the split and the `set_mode` caller-error sentence.
22. **C1, C5, C7, C8**: folded as the reviewer states them. The drivers' deprecation warnings
    stay (N4), with the warnings-as-errors consumer addressed.
23. **P11, what the figures cover**: a tag on the record, `VpnSessionMetrics.figures_span:
    VpnMetricsSpan` (`REQUESTED_WINDOW`, `DEVICE_WINDOW`, `CURRENT`, `UNSTATED`), a result
    enum only; a test comparing figures across families requires the same span.
24. **P9, the fallback trigger**: accepted as a prompt to reconsider, not an automatic switch:
    past the trigger, the next proposal that adds an origin argues why the enum stays.

The `DeviceHealthWhiteBox` class-docstring sentence stays listed for the `feat:` PR (Release
and migration).

## Open points for the maintainer

None. What remains unverified is a device check, listed below.

## Device checks

Each is made on a device or in the family's documentation by the reference driver, recorded per
family with its source, and not guessed; until it is made, the driver acts as stated.

1. **P1**: whether the declared capacity of the family marked unverified caps traffic. Until
   then it implements the declared-capacity pair and refuses the limit pair.
2. **P1**: whether each of the two declaring families accepts one direction declared and the
   other not, and whether the managed-router family with a downlink reference figure can
   declare that direction alone. Until then each refuses a one-direction record per value, and
   the declared pair stays unsupported on the managed router.
3. **P6**: for each family that builds a session per pair of transports, whether its read names
   the remote transport (one record per session) or, failing that, prints a state for the pair
   (one record per `(name, uplink)`); otherwise the driver refuses `get_vpn_peers`. And for each
   family whose peer name is a site, whether a site with more than one device yields one record
   per remote device, its identifier in `remote_device`.
4. **P8**: where each BGP family the item lists without a recorded word publishes the
   administrative stop. Until then `admin_stopped` reads `None`.
5. **P9**: each reviewed routing family's printed origin list, mapped to the members, with
   whether the two subscriber words mean the same route kind; an origin found with no member
   gets one under the rule.
6. **P10**: whether a reviewed CPE family documents a host medium beyond Ethernet and Wi-Fi,
   which then gets a member of its own.
7. **P11**: for each family, whether its device publishes a per-session figure, a per-pair
   figure, a per-uplink figure, or neither, and which `VpnMetricsSpan` its figures carry; the
   count and the span mapping above are from the reference drivers' current sources. On the
   family that publishes per sender and receiver uplink (see Neutrality evidence), the sender
   uplink is the local uplink (`uplink`) and `remote_transport` is filled from the receiver
   uplink; the check confirms the direction from the family's documentation.

## Round 2 — response to conditions

Every item above is revised in place. The maintainer decided the resolutions on 2026-12-06
(third walk-through, "Maintainer decisions" 16 to 22). P5 was declined in round 1 on C4 alone;
C4 and C5 are resolved in it.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | The Mechanism no longer claims both sides on every archetype; the counts are stated (limit pair 5 → 2 of 5 appliance families, 3 if device check 1 passes; declared pair 2 of 5 plus the unverified one, 0 of 8 managed-router families). The declared pair is recorded in the managed-router design as a per-method unsupported case on all eight families; the mixed family's downlink reference figure joins device check 2. | P1 Mechanism, Placement, Affected, Neutrality evidence; Device checks 2 |
| C2 (P2) | `carrying_traffic` `False` = "the family reports the uplink as not carrying traffic", no reason implied; `None` = no role published. The `STANDBY` migration is `state is UplinkState.UP and carrying_traffic is False`. The listed words of the two role-publishing families read `False`. | P2 Proposed design, Neutrality evidence, Migration |
| C3 (P4) | Option (a): `default_uplink` / `get_default_uplink` is the uplink the family designates as primary, carrying all default-routed traffic only while `load_balancing_enabled` is not `True`; `None` = no primary. The released sentence is replaced in both docstrings; the names are kept. | P4 Proposed design, Migration |
| C4 (P5) | The refusal sentence is dropped. Under "Shared-object scope" a shared-object family accepts `PortScope.ALL`, states the network-wide reach in a `lossy:` line, and refuses a port list per value where it cannot narrow. A separate review of that rule against question 12 is scheduled (Out of scope). | P5 Proposed design, Affected; Out of scope |
| C5 (P5) | Where the family documents an atomic replace (one commit of a candidate configuration; a configuration session) the driver uses it; only an unavoidable window is a `lossy:` line, citing its source. | P5 Proposed design, Neutrality evidence; Reviewer question 11 |
| C6 (P6) | `VpnPeerStatus.remote_device: str | None = None`; the key is `(name, uplink, remote_device, remote_transport)`; the multi-device site joins device check 3. The per-uplink metrics read is fixed in a new item, P11. | P6; P11; Device checks 3 |
| C7 (P6) | Each `None` reads "the record names no remote transport" / "no remote device", true in both cases the item describes. | P6 Proposed design |
| C8 (P7, P8) | Both Mechanism lines name the rung-5 narrowing, recorded as `extend`; P3 and P6 no longer call their identity rules rung 1 (N5). | P7, P8 Mechanism; P3, P6 Mechanism; Reviewer question 3 |
| C9 (P8) | "`StpMode.UNKNOWN`: conforms" is struck. `StpMode` is recorded as request and result enum (rule 2), whose `UNKNOWN` may absorb real modes (rule 1); the `feat:` PR adds a `GAPS.md` entry for the split, and the `set_mode` caller-error sentence. `BridgeConfig.stp_mode` (unreleased) is covered the same way. | P8 Proposed design, Placement; Release and migration |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P1) | A family whose limit is also its load-balancing weight states in a `lossy:` line that the limit write moves the share. | P1 Proposed design, Neutrality evidence |
| N2 (P2) | A member no health check measures reads its interface's link status with `state_basis=INTERFACE`; the basis is per record. | P2 Proposed design, Neutrality evidence |
| N3 (P3) | A read raises `NotSupportedError` naming the label. | P3 Proposed design |
| N4 (P3, P5) | The maintainer keeps the drivers' warnings. The members' docstrings and the release text say what a consumer running warnings as errors does: migrate the call before upgrading, or filter the warning for the period; the migrated call never warns. | P3, P5 Proposed design; Release and migration |
| N5 (P3, P6) | The text names the identity rules as rung-5 narrowings. | P3, P6 Mechanism |
| N6 (P6) | Answered by P11. | P11 |
| N7 (P7) | The `testoperations.homing` docstrings are updated in the `feat:` PR; Reviewer question 6 is corrected. | P7 Affected; Reviewer question 6; Release and migration |
| N8 (P7) | Not stated here: a count of the drivers that change per pair needs each driver's write read against the rule, which is the `feat:` PR's per-driver work. The `feat:` PR body states the count per row, with the families that stop satisfying a pair. | P7 Affected; Release and migration |
| N9 (P8) | The Need now names only the administrative stop as a real state; the clearing and removed words are the cannot-tell case. | P8 Need |
| N10 (P9) | A trigger (more than ten members admitted on one family's evidence alone, or an origin nameable only by a vendor's word), accepted by the maintainer as a prompt for the next proposal adding an origin to argue why the enum stays; the second subscriber word reads `SUBSCRIBER` only where its cited documentation says so, else `UNKNOWN` with a check. | P9 Proposed design |
| N11 (P4) | A dated entry adds the two booleans to the no-period exception's instances. | P4 Placement; Release and migration |


## Round 2 review — response to conditions

The review of round 2 (2026-12-06) approved with conditions: P1 to P10 accepted, P11 accepted
with conditions C1 to C3. Each is answered in this revision; the maintainer chose the first
option of C1 (2026-12-06).

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P11) | A device figure for a `(name, uplink)` pair covering several sessions is one record with the remote parts `None`, the record's docstring saying so; a driver never combines per-session figures; the key stays unique. | P11 Proposed design |
| C2 (P11) | `[]` means no session had a measurement in the window, a device in no overlay included; "no overlay" is read from `get_vpn_peers`. | P11 Proposed design |
| C3 (P11) | The period docstring of `get_vpn_path_metrics`: the device's own per-uplink figure; `peer` refused per value where the figure is not for that peer; a current value stated in the `lossy:` line, or the read refused. | P11 Proposed design |
| N1 (P11) | The evidence line names the sender and receiver uplink fields; device check 7 says the sender is the local uplink and `remote_transport` comes from the receiver. | P11 Neutrality evidence; Device checks 7 |
| N2 (P11) | `CURRENT` is kept for a family not yet seen on the session read; the two families that publish a per-uplink health-check figure publish a current value on the deprecated read (see Neutrality evidence). | P11 Proposed design |
| N3 (P11) | The probe families' read stays an orchestration kept whole; its breakdown is a later item, with a `GAPS.md` pointer. | Out of scope; Release and migration |
| N4 (P7) | A name for a rung-5 narrowing is a separate `docs:` change. | Out of scope |

## Outcome

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted | 2026-12-06 | the item's device checks 1 and 2 |
| P2 | accepted | 2026-12-06 | none |
| P3 | accepted | 2026-12-06 | none |
| P4 | accepted | 2026-12-06 | none |
| P5 | accepted | 2026-12-06 | none |
| P6 | accepted | 2026-12-06 | the item's device check 3 |
| P7 | accepted | 2026-12-06 | the count of changing reference drivers per row, in its body |
| P8 | accepted | 2026-12-06 | the item's device check 4; the `StpMode` `GAPS.md` entry |
| P9 | accepted | 2026-12-06 | the item's device check 5 |
| P10 | accepted | 2026-12-06 | the item's device check 6 |
| P11 | accepted with conditions | 2026-12-06 | C1 to C3 of round 2, answered in this revision; the item's device check 7; the `GAPS.md` pointer for the probe families' read |

---

## Review response (testprotocols review team, 2026-12-06)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | sound one-meaning split; the Mechanism's "families on both sides" claim does not hold for `ManagedRouterDevice`, and the narrowing's family counts are not stated (C1) |
| P2 | accept with conditions | yes | `carrying_traffic` has no value for an unusable uplink on a role-publishing family, so `False` or `None` takes a second meaning (C2) |
| P3 | accept | yes | identity rule, `transport` and the `wan_label` rename are sound; findings are notes |
| P4 | accept with conditions | yes | a named `default_uplink` means two things depending on the separate load-balancing flag (C3, verified against Meraki's documentation) |
| P5 | decline | yes | the shared-object refusal silently reopens the recorded "Shared-object scope" rule (C4); the scope window also needs fixing (C5) |
| P6 | accept with conditions | yes | the session key is incomplete where a site holds more than one device (C6); `remote_transport=None` has two situations (C7) |
| P7 | accept with conditions | yes | a breaking docstring narrowing named `driver-only`, rung 1 (C8) |
| P8 | accept with conditions | yes | `StpMode.UNKNOWN` is recorded as conforming but breaks rule 2 of "The cannot-tell member" (C9); the Mechanism line understates the narrowing (C8) |
| P9 | accept | yes | members named for protocols and route kinds, argued under Q10; notes only |
| P10 | accept | yes | four unreleased result-only enums gain the cannot-tell member; rule 2 checked |

### 0. Neutrality

No organisation, customer, site, host, address, person or ticket identifiers. Vendor and family names appear only inside the Neutrality evidence blocks. Outside them the document uses three other names, all of them terms of the public contract itself, not vendor identification: "the Linux twin" (`SdwanRouterDevice`, whose docstring in `devices/sdwan.py` uses those words), "iperf" in P1's misled-test example (the contract has `IperfClient`), and EIGRP (a protocol, RFC 7868). Earlier merged proposals use the same terms the same way. The use-case id `pre-release-sweep` is neutral. The diff is one added file under `docs/proposals/`, as `KIND=proposal` expects. **Met.** No item in the document asks the reviewer for a verdict.

### 1. Recorded decisions

The document lists what it amends (its Reviewer question 1): the SD-WAN appliance design's `UplinkState` list (P2), the site-to-site VPN design's peer name (P6), the harmonisation proposal's `get_trust_mode` and this cycle's attachment sentence (P5), the managed-router scope proposal's `reset_tunnel` (P6), the released `BgpSessionState` sentence (P8) and `RouteOrigin`'s admission rule (P9). For P7, "Whom the rule binds" in `docs/archetypes/README.md` names a released-members proposal as the way released pairs come under "Read and write reach", and this is that proposal. Those reopenings are argued.

One is not. **P5** says "A family whose rules live in a shared object (several switches) refuses unless it narrows them to this switch." The driver-facing rule "Shared-object scope" (`docs/archetypes/README.md`; harmonisation proposal, rule iii) says the opposite: on a controller-managed plane, a write applies to the object the family shares, the driver states the scope, "and the write is never graded unsupported for that reason". P5's Need, Mechanism and decisions do not mention the rule, and the document's Reviewer question 1 does not list it. Nor does question 12 require the refusal. `PortScope.ALL` is "every port of this switch", and a network-wide rule does take effect on every port of this switch. The reach beyond it is exactly what the rule lets the driver state. This is a silent reopening, so **P5 is `decline`** (C4).

P3 and P5 have each driver raise a `DeprecationWarning`. That keeps the letter of C1, since nothing in `testprotocols` warns, and it is a recorded maintainer decision; see N4.

### 2. Vendor and tool neutrality

Each item grades the reviewed-family list its domain's design records. P1, P2, P3, P4 and P6 use the five SD-WAN appliance families. P1 and P6 also use the eight managed-router families. P5 uses the switch families. P8 and P9 use the routed families of the archetypes that compose `Bgp` and `RoutingRead`. No list is improvised. P7 and P10 change no shape, and their effect is per driver.

For P1, the evidence itself shows a gap. No managed-router family has a declared form that P1 lets it write. OneOS6's `bandwidth-in` is a downlink-only reference figure. P1 refuses a one-direction record on every family, and device check 2 covers only the two SD-WAN declaring families. See C1.

### 3. Placement ladder walked

- **P1** `extend`: right rung. A defaulted field on `BandwidthLimit` would carry two meanings, and a flag parameter would keep one member with two effects. But its stated reason for not using rung 6, "every archetype that composes it has families on both sides", is not shown for `ManagedRouterDevice`. See C1.
- **P2** `deprecate`: right. `STANDBY` is deprecated, two defaulted fields are added, and the narrowed meanings take effect at once.
- **P3** `deprecate`: right. A released keyword is renamed with Shape 4p plus both names for the period, recorded as breaking for every `Router` implementer. No `testoperations` operation calls `get_link_health`, so no fallback is needed.
- **P4** `deprecate`: right. Shape 6 for the `""` placeholder, the no-period exception for the two booleans (both conditions argued), and widening of the input. No `testoperations` operation reads these members.
- **P5** `extend`, with a parameter made required by deprecation: right. No `testoperations` operation calls `SwitchQos.set_rules`.
- **P6** `deprecate` (`HomeDetails.peer_states`): right, and `verify_home` is covered.
- **P7** is named `driver-only`, which is rung 1, "no contract change, no cost". Yet P7 rewrites the contract text of about thirty released write members and records itself as *Breaking for driver authors*. The named Mechanism does not match the design, so this is **not met** (C8). P8's Mechanism line, `defaulted field`, likewise leaves out its narrowing of `UNKNOWN` and the administrative words, which also breaks drivers at once. P3 and P6 name the correct highest rung on their Mechanism lines, but their text still calls the identity rules "rung 1" (N5).
- **P9** and **P10** `extend`: right.

### 4. Correct home

Everything is in `testprotocols` except P6's `testoperations.homing` change, which is logic over the record and belongs there. Nothing is a forwarder. **Met.**

### 5. Overlap with capability protocols

- P1 checked `set_global_client_bandwidth` and `ShapingRule.bandwidth_limit_kbps`, and neither declares a capacity.
- P5 removes the overlap between `set_trust_mode` and the rules' attachment.
- P3 binds `Router`'s two WAN-link members to the `WanUplinks` name.

No unseen overlap.

### 6. Overlap with operations

P6 handles `verify_home` correctly. The document's claim that "no other operation reads these members" misses some of P7's pairs. `testoperations.homing.set_subnet_advertised` and the private helper behind `home_client` read and write `get_vpn_config` / `set_vpn_config`. Their docstrings rest on "replaced whole (the `SiteToSiteVpn` contract)", the sentence P7 removes. Their behaviour survives P7 (an absent subnet the read reports is still removed), but those docstrings become wrong (N7).

### 7. One consumer, and why now

The substitute accepted is neutrality evidence across each domain's reviewed list. That evidence is the divergence itself, the same member read several ways. 0.14.0 is the last release in which the cycle's own members (`get_uplink_limits`, `BandwidthLimit`, `get_trust_mode`, `reset_tunnel`) can change without a deprecation.

**Corpus impact** (reference corpus, commit 1008aa9):

- **P1, `TrafficShaping`:**
  - SD-WAN appliance: all 5 reference families implement `set_uplink_bandwidth` / `get_uplink_limits` today. After P1 the limit pair stays on 2 of 5, or 3 if device check 1 shows the unverified family caps traffic. The declared pair is implementable on 2 of 5 confirmed, plus the unverified one.
  - Managed router: all 8 families keep the limit pair, one with a per-value downlink refusal. The declared pair is implementable on **0 of 8**, which is below that archetype's core threshold (every trigger family plus a majority of eight).
  - The document states none of these counts (C1).
- **P5, `SwitchQos.set_rules`:** 11 of 14 switch reference drivers implement it today. The shared-object refusal would take 2 of them away. The trust-coupled and bind-on-demand drivers change but keep the member.
- **P2, P3, P4, P6:** every member reaches all 5 SD-WAN appliance reference families, and `get_vpn_peers` reaches all 8 managed-router families too. How many of them refuse after P6 is device check 3.
- **P7:** the counts are deferred to the `feat:` PR (N8).

Every reference driver changed for these items must keep the plugin driver shape and acknowledge every call: check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read nothing back after a write. The document's "Reference corpus, before the `feat:` PR merges" line covers this.

### 8. Every write verifiable

| Member | Paired read or confirming observation | Finding |
| --- | --- | --- |
| `set_uplink_bandwidth` | `get_uplink_limits`, plus a throughput measurement | met |
| `set_uplink_declared_capacity` | `get_uplink_declared_capacities` (the read alone; it caps nothing) | met; has the failure-outcome sentence |
| `set_default_uplink(None)` | `get_default_uplink` (`""` for the period) and `get_uplink_selection_settings` | met |
| `set_active_active_vpn` | `get_uplink_selection_settings` | met |
| `set_rules(rules, ports)` | `get_rules` and `get_rule_ports`, whose values are always a valid write; marking confirmed by a capture inside and outside the scope | met; the failure-outcome sentence covers the scope |
| `set_trust_mode` | `get_trust_mode` | met |
| `reset_tunnel` (lever) | each of the peer's records' `uptime_seconds` restarting, otherwise a capture of the new key exchange | met |
| P7's write members | the paired read is named per row; `set(get())` sends no write | met |

No member promises the resulting state, and none asks the driver to read back. P2, P3, P8, P9 and P10 change reads only.

### 9. Precise types

- Closed sets are enums: `UplinkStateBasis`, `PortScope`, the `UplinkState` additions and the `RouteOrigin` members.
- Open values are `str`: `transport` and `remote_transport` are device labels.
- Absence is `X | None` with the meaning stated. P4's `""` is the only placeholder, it is announced under Shape 6, and it narrows at removal.
- `UplinkCapacity` is a plain frozen dataclass with no `__post_init__` (C5 of the contract model). `HomeDetails.peers` is a tuple of records.
- Nothing imprecise is added. **Met.**

### 10. Proportionality

Each item, by rule of the contract model (`precise-types-design.md`):

- **P1:** two members and one record. A type checker cannot catch a driver writing a capacity through the limit member; the gain is that a test asks for the quantity it means. `yes`.
- **P2:** `UplinkStateBasis` names what the state reflects. `COMPOSITE` is a fact (a status mixed from inputs the family does not separate), not an `OTHER`, and `UNSTATED` is the tag spelling of the cannot-tell member. `yes`.
- **P5:** a one-member `PortScope` is the price of the rule "never a `Literal`". `yes`.
- **P8:** a field rather than an `ADMIN_DOWN` member keeps the FSM enum closed over RFC 4271. `yes`.
- **P9:** seven members over route kinds and protocols, argued against the open-vocabulary test. Accepted as closed over the reviewed set, with the maintainer's recorded fallback to text. `yes` (N10).
- **P10:** a cannot-tell member, which is not an `OTHER`. `yes`.

No runtime code enters `testprotocols` (C1, C5); the transitions are stated and `testoperations` owns `HomeDetails` (C6).

### 11. Method grain

- **P1:** orthogonal. "One device setting has one writer" keeps a family whose declaration caps traffic from writing it through both pairs. Meraki's limit is also its load-balancing weight; see N1.
- **P5:**
  - *Atomic* is not met. The item lets any family that attaches the rules in a second device step state the window as a `lossy:` line. At least two of P5's own families have a documented mechanism that avoids the window: one commit of a candidate configuration (Junos EX) and a configuration session (Arista EOS). The calibration makes an avoidable window a condition (C5).
  - *Orthogonal* is met. The trust write no longer moves the rules.
- **P4:** `set_default_uplink(None)` on a priority family equalises priorities. That is the single default being removed, and no other member writes it. No finding.
- **P6:** no new write.
- **P7:** a write that would have to remove an unreported entry refuses per value and does not disturb it. Met.

No member waits, and none prescribes a call order.

### 12. Unambiguous members

Per added or changed member, for checks (a) to (e):

- **P1:** one meaning per pair. `None` in `UplinkCapacity` means "nothing declared", and `0` in `BandwidthLimit` means "no limit". There is no defaulted choice, and the key is the P3 uplink name. No finding.
- **P2** (a): `carrying_traffic` covers two situations: `True` means reported carrying traffic, `False` means reported held in reserve, and `None` means the family publishes no role. On the two role-publishing families, a failed, disconnected or coming-up uplink (`failed`, `not connected`, `connecting`; `DEAD`, `DISCONNECTED`) is neither carrying traffic nor held in reserve. A driver must then report `False`, a false "held in reserve", or `None`, a false "the family publishes no role". The migration line "a reader that tested `STANDBY` tests `carrying_traffic is False`" then matches failed links too (C2).
- **P2** (b): `UNKNOWN`, with the "Unrecognised word" sentence, is present.
- **P3** (d): the uplink is the interface the device names, and a label is the attribute `transport`. That matches the Identity check exactly. No finding.
- **P4** (e): load sharing is held in two forms, a separate flag beside a configured primary (Meraki MX) or equal priority with no single primary (FortiGate). The item defines `default_uplink`'s `None` as "no single default and uses every uplink", and keeps the released sentence that the default uplink "carries all default-routed traffic that no uplink-selection rule steers elsewhere". Meraki's documentation states that with load balancing enabled, internet traffic is spread across both uplinks in proportion to their bandwidths, and that the primary uplink carries all traffic only when load balancing is disabled (MX "SD-WAN and Traffic Shaping", checked 2026-12-06). So the same device behaviour reads `"wan1"` on one family and `None` on the other, and a named `default_uplink` means "carries all default-routed traffic" or "primary for VPN and management traffic" depending on `load_balancing_enabled` (C3).
- **P5:** `ports` is a required choice, with no cannot-tell member on the request side. `get_rule_ports` returns `[]` only when no rules are held. No Q12 finding beyond the reopening in question 1.
- **P6** (d): the key `(name, uplink, remote_transport)` is incomplete on one of the item's own families. On Catalyst SD-WAN the hub name is the `site-id`, and "the site ID must be the same for all WAN Edge devices that reside at the same site", while the system IP "uniquely identifies the device" (Cisco SD-WAN Design Guide, checked 2026-12-06). The item's evidence keys a session by the local colour and the remote system address and colour. Once the remote system address is mapped to the site name, two remote edges at one site with the same colour produce two sessions with one key. The driver must then fold them, which the item forbids, or repeat the key (C6).
- **P6** (a): `remote_transport=None` is defined as "the family's key for the session has no remote part". The item also sends a family that does hold sessions per remote transport, but cannot name it, to one record per `(name, uplink)` with `remote_transport` `None`. There, the stated meaning is false (C7).
- **P6 operation checks:** `verify_home` passes all three. `UNKNOWN` never counts as reachable or as unreachable, the operation makes no choice for the caller, and it mixes no figures. During the period a name missing from `peer_states` can mean "no record" or "the records disagree", but `peers` in the same record tells them apart. Since the field is deprecated, this is no finding.
- **P8:** `admin_stopped` is `None` only when "not published", and it is filled from a published word, flag or setting, never from the FSM state. But the item also records "`StpMode.UNKNOWN`: conforms". `StpMode` is the enum the caller passes to `SpanningTree.set_mode(mode: StpMode)`, and the enum `get_mode` returns with `UNKNOWN`. Rule 2 of "The cannot-tell member" says such a member belongs to result enums only, and the request and the result are two enums. The statement is wrong, and the proposal is the record that claims to have swept the released result enums (C9).
- **P9:** each added member is named for a protocol or route kind, and `UNKNOWN` narrows to "not known". `SUBSCRIBER` rests on device check 5 (N10).
- **P10:** each enum types one field of a read's record and is passed by no member, so rule 2 admits the member. `None` and `UNKNOWN` each have one meaning. No finding.

### Conditions

- **C1 (P1):** Correct the Mechanism's claim that "every archetype that composes it has families on both sides". By the item's own evidence, no `ManagedRouterDevice` family has a route to the declared pair. State the counts:
  - the limit pair narrows from 5 to 2 of 5 SD-WAN appliance families, or 3 if device check 1 shows the unverified family caps traffic;
  - the declared pair is 2 of 5 confirmed plus one unverified on the appliance, and 0 of 8 on the managed router.

  Then record the declared pair in the managed-router design as a documented per-method unsupported case on all eight families, or argue a rung-6 placement for it. Either add OneOS6's downlink reference figure to device check 2 or say why it has no route.
- **C2 (P2):** Give `carrying_traffic` one meaning for an uplink that is not usable on a role-publishing family. For example, define `False` as "the family reports it not carrying traffic" and write the `STANDBY` migration as `state is UplinkState.UP and carrying_traffic is False`. Alternatively, state that `None` covers it, with the docstring saying so. Name the driver's value for `failed`, `not connected` and `connecting` (Meraki MX) and for `DEAD` and `DISCONNECTED` (VeloCloud).
- **C3 (P4):** Give `default_uplink` / `get_default_uplink` one meaning that holds where load sharing is a flag beside a configured primary. Either:
  - (a) the uplink the family designates as primary, with the docstring saying it carries all default-routed traffic only while `load_balancing_enabled` is not `True`, and `None` meaning "the family holds no primary"; or
  - (b) refuse or tag the combination.

  Whichever is chosen, replace the released sentence "carries all default-routed traffic" in both members' docstrings.
- **C4 (P5, the reason for the decline):** Drop "A family whose rules live in a shared object (several switches) refuses unless it narrows them to this switch". Under "Shared-object scope", such a family accepts `PortScope.ALL`, states the network-wide reach in a `lossy:` line, and refuses a port list per value where it cannot narrow. Otherwise, argue the reopening explicitly in Reviewer question 1 with its evidence, and amend that rule's text in `docs/archetypes/README.md` in the same change. Either way resolves the decline.
- **C5 (P5):** Where a family's documented mechanism makes the rules-and-scope replace atomic (one commit of a candidate configuration; a configuration session), the driver uses it. Only a window the family cannot avoid becomes a `lossy:` line, and that line cites its source. Revise the item and its question-11 answer accordingly.
- **C6 (P6):** Make the session key complete where the peer name is a site and the device keys a session by the remote device. Either `remote_transport` carries the remote endpoint as the device names it (the remote system address with its colour), or the record gains a remote-device part. State that in the item, and add the multi-device site to device check 3.
- **C7 (P6):** Restate `remote_transport=None` with one meaning true for both cases the item describes, for example "the record is per peer and local uplink: it names no remote transport". Do not say "the family's key has no remote part".
- **C8 (P7, P8):** Name the actual rung on each Mechanism line. For P7, a rung-5 change to released protocols: a narrowing of the released write docstrings, effective at once and recorded under *Breaking for driver authors*, as the item's Migration already says. It is not `driver-only`. For P8, the narrowing of `UNKNOWN` and the administrative words beside the defaulted field.
- **C9 (P8):** Strike "`StpMode.UNKNOWN`: conforms". Record that `StpMode` is both the request and the result enum, which breaks rule 2 of "The cannot-tell member". Either add the rung-5 split into a request enum and a result enum as an item, or add a `GAPS.md` entry naming it, landing with the `feat:` PR.

### Notes

- **N1 (P1):** On Meraki MX, the uplink limits are also the load-balancing weights ("proportional to the WAN 1 and WAN 2 bandwidths", MX "SD-WAN and Traffic Shaping"). The driver's `lossy:` line should say that `set_uplink_bandwidth` also moves the load-balancing share.
- **N2 (P2):** State what the FortiGate driver reports for an SD-WAN member that no health check measures. That is the interface flag with `state_basis=INTERFACE`, or `UNKNOWN` with `HEALTH_CHECK`. The item says only that the member "has no state".
- **N3 (P3):** "a read raises naming the label" names no error. Say which one, so a test can tell an untranslatable label from a device failure.
- **N4 (P3, P5):** The third finding behind C1 (consumers running with warnings as errors fail at run time on upgrade) applies to a driver's warning too. Consider "a driver may warn" over "each implementing driver raises".
- **N5 (P3, P6):** The text calls the identity rules "rung 1", while each records them as narrowings that break drivers. The Mechanism lines (`deprecate`) are right; align the text with them.
- **N6 (P6):** `get_vpn_path_metrics` stays keyed by local uplink and "aggregated over every overlay peer". On the families whose sessions run per remote transport, that is the same incomplete key, and with it a driver-made aggregate. The defect is in a released member and is left unchanged here; a later rung-5 item can correct it.
- **N7 (P7):** In the `feat:` PR, update the `testoperations.homing` docstrings that rest on "replaced whole (the `SiteToSiteVpn` contract)". Also correct Reviewer question 6, which says no other operation reads these members.
- **N8 (P7):** The narrowing's reference-driver counts are deferred to the `feat:` PR. Stating them here would let the reader see which families stop satisfying each pair.
- **N9 (P8):** The Need lists "a session being cleared or removed" among the real states the released `UNKNOWN` wrongly holds, yet the design keeps those words under `UNKNOWN`, defensibly, as "no FSM state documented". Align the Need with the design.
- **N10 (P9):** The fallback "if the enum grows out of hand" has no concrete trigger. Consider naming one. Also say what the driver does with the second subscriber word until device check 5 shows whether it is the same route kind.
- **N11 (P4):** The precise-types design lists the instances of the no-period exception. Add the two booleans there with a dated entry.

---

## Review response (testprotocols review team, 2026-12-06)

Re-review of round 2, scoped to the delta since eb2e098 and the conditions of the round-1 review. P11 is a new item (a new protocol member and model), so it gets a full review.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | C1 met: Mechanism corrected, counts stated, declared pair recorded as unsupported on all eight managed-router families, mixed family in device check 2 |
| P2 | accept | yes | C2 met: `carrying_traffic` `False` has one meaning, no reason implied; the `STANDBY` migration tests `state` too |
| P3 | accept | yes | delta answers notes only (named error, warnings-as-errors, rung text); no new finding |
| P4 | accept | yes | C3 met, option (a): `default_uplink` is the designated primary, its traffic share stated against `load_balancing_enabled` |
| P5 | accept | yes | C4 met: follows "Shared-object scope", so no reopening; C5 met: atomic replace used where the family documents one |
| P6 | accept | yes | C6 met (`remote_device`, four-part key, device check 3); C7 met (each `None` is "the record names none") |
| P7 | accept | yes | C8 met: Mechanism names the rung-5 narrowing |
| P8 | accept | yes | C8 and C9 met; the added `set_mode` caller-error sentence is sound |
| P9 | accept | yes | delta answers N10 only; no new finding |
| P10 | accept | yes | carried from eb2e098 |
| P11 | accept with conditions | yes | sound per-session read on the peer record's key; the empty list has two meanings (C2), a pair-level figure is unaddressed (C1), and the deprecated read's period text leaves `peer` and the window ambiguous (C3) |

### 0. Neutrality

The delta adds vendor and family names only inside Neutrality evidence blocks: P1, P2, P4, P5, P6 and P11. Outside them it says "the mixed family" (P1), "the two subscriber words" (P9) and uses generic uplink names (`wan1`, P11). Vendor names appear only in the appended round-1 review response, which is the review team's own text. The PR body asks for no verdict. The diff is still one added file under `docs/proposals/`. **Met.**

### 1. Recorded decisions

P5 now follows "Shared-object scope" (`docs/archetypes/README.md`). A shared-object family accepts `PortScope.ALL`, states the reach in a `lossy:` line, and refuses a port list it cannot narrow. A separate review of the rule is listed under Out of scope. The silent reopening is gone, so the decline is lifted.

P11 deprecates `get_vpn_path_metrics`, a released member. That change is listed in the document's Reviewer question 1 and argued from the round-1 N6 finding, so it is not a silent reopening. The `StpMode` split is recorded for a `GAPS.md` entry, not made (P8), which is what C9 allowed.

### 2. Vendor and tool neutrality

P11 grades both recorded lists: the five SD-WAN appliance families and the eight managed-router families. Every one of the thirteen is placed: per-session figure, per-uplink figure, or neither. No list is improvised.

One evidence line is weaker than the vendor's documentation. The item gives Meraki MX as "per peer and receiving uplink". The Dashboard API's organisation VPN statistics publish latency, loss, jitter and MOS per `senderUplink` and `receiverUplink` pair (checked 2026-12-06). So the remote transport can be named on that family (N1).

### 3. Placement ladder walked

- **P1, P3, P6, P7, P8:** C1, N5 and C8 are folded in. Every Mechanism line names the highest rung the item actually uses.
- **P7** is recorded as `extend` with no member added. The document says why, and the round-1 condition asked only for the rung (N4).
- **P11** `extend`, plus the deprecation of `get_vpn_path_metrics`: right rung. The item rejects the cheaper alternatives with reasons:
  - a defaulted key field on `PathMetrics` cannot work, because a `dict` keyed by uplink cannot hold two sessions on one uplink;
  - a `peer` parameter cannot select a remote device or transport;
  - a new capability would split the overlay's reads.

  No `testoperations` operation calls either member (checked in `PUBLIC_MAIN`), so no period fallback is needed.

### 4. Correct home

P11 is a contract read in `testprotocols.site_to_site_vpn`, with its model beside `VpnPeerStatus`. **Met.**

### 5. Overlap with capability protocols

- `VpnMetricsSpan` does not duplicate `ProbeSpan`. `ProbeSpan` names probe rounds (latest echo, last round, a window of rounds). `VpnMetricsSpan` names how the figures relate to the window the caller asked for. Those are different facts.
- `Router.get_wan_path_metrics` stays the underlay read, as recorded in `SPLITS.md` (2026-08-10).

No unseen overlap.

### 6. Overlap with operations

Reviewer question 6 now lists `set_subnet_advertised` and the helper behind `home_client`, which answers round-1 N7. No operation reads either metrics member. **Met.**

### 7. One consumer, and why now

The substitute accepted for P11 is neutrality evidence across both reviewed lists: the released read is combined by the driver on most families.

**Corpus impact** (reference corpus, commit 1008aa9):

- 11 of the 13 families implement `get_vpn_path_metrics` today (all 5 on the appliance, 6 of 8 on the managed router), and 2 refuse it. This matches the item.
- The session read is reachable on 4 of 5 appliance families and 5 of 8 managed-router families. On the managed router that includes all three trigger families and is a majority of eight, which meets that archetype's core threshold.
- The document's line "every reference driver P7 to P11 on the members it implements" covers the companion work.

That work keeps the plugin driver shape and acknowledges every call: check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read nothing back after a write.

### 8. Every write verifiable

The delta adds no write. P11 is a read. P5's atomic-replace text keeps the failure-outcome sentence and adds no read-back. P8's `set_mode` sentence raises `ValueError` before any write. **Met.**

### 9. Precise types

`VpnSessionMetrics` is precisely typed:

- the key parts are `str` or `str | None`;
- the figures are `float | None`, with `None` meaning "not published";
- `figures_span` is a closed result enum.

`remote_device` is `str | None` with one stated meaning. **Met.**

### 10. Proportionality

- **P11:** after the change, a type checker catches a driver that returns a per-uplink `dict` where the caller expects session records. The span tag is a closed set the contract defines, with `UNSTATED` as its cannot-tell member and no `OTHER`.
  - C5: a plain frozen dataclass with no `__post_init__`.
  - C1: no runtime code.
  - The cost is one member, one record, one four-member enum and a deprecation period.
  - `yes`. One member, `CURRENT`, has no family on the session read according to the item's own evidence (N2).
- **P9's trigger:** a prompt for the next proposal, not runtime code. `yes`.

### 11. Method grain

- **P5:** C5 is folded in. *Atomic* is now met.
- **P11:** no write, so *Orthogonal* and *Covered* do not apply.
  - *Orchestration:* on the five probe families, the read configures or starts a probe, waits for the window, and reads the result. The released read does the same, and the item keeps it whole (N3).

### 12. Unambiguous members

Escalated for P11. For P1 to P9, only the delta's changes are checked.

- **P2, P4, P6:** each value now has one meaning (C2, C3, C7 met).
  - P2's basis "per record" sentence gives a member no health check measures one value and one basis.
  - P6's `remote_device` fills the missing key part on the family whose peer name is a site.
- **P8:** `StpMode.UNKNOWN` on `set_mode` and on the `BridgeConfig` write is a caller error raised before any write, so the request side cannot carry the cannot-tell member until the split. No finding.
- **P9:** the second subscriber word reads `SUBSCRIBER` only on its cited documentation, otherwise `UNKNOWN`. No finding.
- **P11** (a): **the empty list has two meanings.** The item says "an empty list means the device participates in no overlay". It also says a session with no measurement in the window is absent. An overlay device whose sessions carried no measured traffic in the window therefore also returns `[]`, which reads as "no overlay" (C2).
- **P11** (a): `uplink` `None` means "not reported", and a figure `None` means "not published". One meaning each. During the period the peer record's `""` is stated to read as the session record's `None`. No finding.
- **P11** (b): `VpnMetricsSpan` is a result enum only, with `UNSTATED`. No finding.
- **P11** (c): `timespan_s` is required and has no default. No finding.
- **P11** (d): **a figure covering several sessions is unaddressed.** The key matches the peer record's key, and the docstring promises "one session". P6, however, explicitly lets a family that holds sessions per remote transport, but cannot name it, report one record per `(name, uplink)` with the device's own pair state. P11 has no matching sentence for a family whose device publishes one figure per `(name, uplink)` over several sessions. A driver can either report it with the remote parts `None`, which makes the record's "one session" false, or refuse. Both are plausible, so the same device reads two ways (C1).
- **P11, the deprecated read during the period:** the released docstring says "aggregated over every overlay peer, or over the single peer named by *peer*" and "a windowed aggregate". The period keeps the read only where the device publishes its own per-uplink figure: the health-check figure on FortiGate and FortiOS, which the item itself calls a current value. Two consequences:
  - With `peer` given, that figure is a figure for the named peer only where the health check happens to probe that peer.
  - The figure does not cover `timespan_s`.

  This is P11's own misled-test example, kept alive on the families that keep the read (C3).

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:131-160`, `:1536-1538` |
| C2 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:246-250`, `:283-286`, `:296-299` |
| C3 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:456-465`, `:504-505`, `:1278` |
| C4 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:565-569`, `:1248-1250`, `:1340-1341` |
| C5 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:569-572`, `:609-610` |
| C6 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:661-662`, `:670-679`, `:1542-1544` |
| C7 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:662-664`, `:678-679` |
| C8 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:840-846`, `:947-952` |
| C9 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:924-936`, `:1251-1252` |

### Conditions

- **C1 (P11):** State what a family does when its device publishes one figure for a peer and local uplink that covers several sessions, the way P6 states it for the peer record. Either:
  - it reports one record per `(name, uplink)` with the device's own figure for the pair and the remote parts `None`, and the `VpnSessionMetrics` docstring says a record with no remote part may cover that pair's sessions; or
  - it refuses the member.

  The driver never combines per-session figures itself. Revise the record's docstring ("one session") to match.
- **C2 (P11):** Give the empty list one meaning. For example: `[]` means no session had a measurement in the window, which includes a device in no overlay, and a test that needs "no overlay" reads `get_vpn_peers`. Do not say `[]` means "participates in no overlay".
- **C3 (P11):** State the period docstring of `get_vpn_path_metrics` for the families that keep it:
  - the figure is the device's own per-uplink figure;
  - `peer` is refused per value (`NotSupportedError`) where that figure is not a figure for the named peer;
  - where the device publishes a current value rather than a figure over `timespan_s`, the docstring says so, or the read is refused.

  Replace "aggregated over every overlay peer" in that docstring.

### Notes

- **N1 (P11):** Meraki MX's organisation VPN statistics publish each figure per `senderUplink` and `receiverUplink` (Dashboard API v1, "getOrganizationApplianceVpnStats"), not per receiving uplink alone. Correct the evidence line, and say in device check 7 which of the two is the local uplink and that `remote_transport` is filled from the other.
- **N2 (P11):** `VpnMetricsSpan.CURRENT` has no family on the session read in the item's evidence. The evidence places FortiGate and FortiOS on the deprecated read, which carries no tag. Name a family, or note that the member is kept for a family not yet seen.
- **N3 (P11):** On the five probe families, the read configures or starts a probe, waits for the window, and reads the result. That is an orchestration kept whole. The breakdown would be the probe members of `ReachabilityProbe` combined by a `testoperations` operation that owns the wait and the cleanup. The released read already works this way, so a later item can take it up.
- **N4 (P7):** `extend` in the README's ladder means "add a member". P7 adds none and records a docstring narrowing under that name, with the document saying why. Consider giving a rung-5 narrowing its own name in `docs/proposals/README.md`, so that future items do not stretch `extend`.

---

## Review response (testprotocols review team, 2026-12-06)

Not a status refresh: the push folds back C1 to C3 of the approve-with-conditions review on 9f19abf, but its new text names two vendors outside Neutrality evidence (question 0). That is a new blocking condition, so this review counts as a round.

Apart from that, all three prior conditions are met and the delta adds no design. Once C1 below is fixed, the design decisions of the review on 9f19abf stand: P1 to P10 `accept`, P11 `accept` with its conditions discharged. The Outcome table already records exactly those decisions.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P2 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P3 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P4 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P5 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P6 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P7 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P8 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P9 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P10 | decline | yes | neutrality (C1); design: carried from 9f19abf, accept |
| P11 | decline | yes | neutrality (C1); design: prior C1 to C3 met, no new design finding, so accept once C1 is fixed |

### 0. Neutrality

**Not met.** `docs/proposals/README.md` ("The neutrality rule"; field list, "Neutrality evidence") puts vendor and tool names "here and nowhere else". The delta names two vendors in contributor text outside any Neutrality evidence block:

- `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:1176-1178`, P11 **Proposed design**: "of the reviewed families, only FortiGate and FortiOS publish a current value".
- `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:1627`, the N2 row of "Round 2 review — response to conditions": "FortiGate and FortiOS publish a current value on the deprecated read".

The rule makes this a blocking condition (C1). The same fact is already stated, correctly placed, in P11's Neutrality evidence at `:1236-1237`, so removing the names loses nothing.

Everything else in the delta is in order:
- the new Meraki MX operation name and field names sit inside P11's Neutrality evidence (`:1225-1226`);
- "Out of scope", "Release and migration" and the Outcome name no vendor;
- the vendor names in the appended round-2 review response (`:1826` on) are the review team's own text;
- the PR body asks for no verdict.

Device check 7 (`:1578`) and the N1 response row (`:1626`) quote one family's API field names. These are not vendor names, but they identify the vendor (N1).

### 1. Recorded decisions

The delta reopens no recorded decision. The C3 answer narrows the period docstring of the released `get_vpn_path_metrics` (`:1194-1199`), which the prior review asked for and which the document argues under its deprecation. The two new "Out of scope" entries (`:1269-1275`) defer work and decide nothing.

### 2. Vendor and tool neutrality

The P11 evidence now gives Meraki MX per `senderUplink` / `receiverUplink` pair (`:1225-1226`), which matches the vendor's documentation as checked on 2026-12-06 (prior N1). Device check 7 (`:1575-1580`) adds a "per-pair figure" category and leaves the sender/receiver direction to the check. That is the right place for an unverified direction. The thirteen-family grading is otherwise unchanged. Carried from 9f19abf.

### 3. Placement ladder walked

No member, signature or placement changed in the delta. Carried from 9f19abf.

### 4. Correct home

Carried from 9f19abf.

### 5. Overlap with capability protocols

Carried from 9f19abf.

### 6. Overlap with operations

Carried from 9f19abf. The new `GAPS.md` pointer (`:1322-1324`) names a later `testoperations` operation for the probe families' read. It is a pointer only, not an operation added here.

### 7. One consumer, and why now

Carried from 9f19abf. Corpus impact is unchanged: the delta changes no member a reference driver implements, and only adds the per-pair case to the session read's text.

### 8. Every write verifiable

The delta adds no write. Carried from 9f19abf.

### 9. Precise types

The delta changes no type. `VpnSessionMetrics` keeps its fields (`:1131-1151`). Carried from 9f19abf.

### 10. Proportionality

The delta adds no runtime code and no enum member. `VpnMetricsSpan.CURRENT` is now stated as kept for a family not yet seen on the session read (`:1176-1178`), which answers prior N2. Once C1 has removed the vendor names from that sentence, it stays a proportionate `yes`.

### 11. Method grain

The orchestration on the probe families stays whole, recorded as a later item with a `GAPS.md` pointer (`:1269-1273`, `:1322-1324`). That answers prior N3. No finding.

### 12. Unambiguous members

Only the delta's P11 changes are checked.

- **(a), (d) per-pair figure** (`:1133-1135`, `:1163-1167`): a record whose remote parts are `None` stands for its `(name, uplink)` pair, one session or several, as the device publishes the figure. This is the same reading P6 gives the peer record (`:681-683`), so the two reads join on one key and no value means two things. The driver never combines figures, and the key stays unique. No finding.
- **(a) empty list** (`:1178-1180`): `[]` now has one meaning, "no session had a measurement in the window", with "no overlay" read from `get_vpn_peers`. No finding.
- **Deprecated read during the period** (`:1194-1199`):
  - the figure is the device's own per-uplink figure;
  - `peer` is refused per value where that figure is not a figure for that peer;
  - a current value is stated in the driver's `lossy:` line, or the read is refused.

  A test is no longer told "aggregate over peers" or "over the window" where neither holds. No finding.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:1133-1135`, `:1163-1167` |
| C2 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:1178-1180` |
| C3 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:1194-1199` |

### Conditions

- **C1 (P1 to P11, neutrality):** Remove the vendor names from text outside Neutrality evidence:
  - At `:1176-1178`, write for example "of the reviewed families, only the two that publish a per-uplink health-check figure publish a current value, on the deprecated per-uplink read (see Neutrality evidence)".
  - At `:1627`, say the same without the names.

  No design change is needed. Once this is fixed, the decisions above revert to those of the review on 9f19abf, which the Outcome table already records.

### Notes

- **N1 (P11):** Device check 7 (`:1578`) and the N1 response row (`:1626`) quote one family's field names (`senderUplink`, `receiverUplink`) outside Neutrality evidence. They are not vendor names, but they identify the vendor. Consider "the family that publishes per sender and receiver uplink (see Neutrality evidence)" in both places, to match the document's practice elsewhere ("the mixed family", "the two subscriber words").
- **N2:** The header Status (`:9`) and the Outcome (`:1631-1645`) record decisions that this review does not yet confirm. Both are right once C1 is fixed. No change is needed if C1 is the only edit.

---

## Review response (testprotocols review team, 2026-12-06)

This is an incremental re-review of the push after the request-changes review on e0bf533. The delta (13 changed lines, one file) answers that review's only condition, C1 on neutrality. It adds no member, signature, placement or recorded decision, so no item escalates.

C1 is met, so the decisions of the review on 9f19abf are back in force: P1 to P10 `accept`, and P11 `accept` because its round-2 conditions C1 to C3 were discharged on e0bf533. The Outcome table already records these decisions.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P2 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P3 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P4 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P5 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P6 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P7 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P8 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P9 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P10 | accept | yes | neutrality fixed (prior C1 met); design carried from 9f19abf |
| P11 | accept | yes | neutrality fixed (prior C1 met); round-2 C1 to C3 met on e0bf533; the delta's wording adds no design |

### 0. Neutrality

**Met.** The two vendor names the prior review found outside Neutrality evidence are gone:

- P11 **Proposed design** (`pr-head/docs/proposals/2026-12-05-unambiguous-members.md:1177-1178`) now reads "only the two that publish a per-uplink health-check figure publish a current value, on the deprecated per-uplink read (see Neutrality evidence)".
- The N2 row of "Round 2 review — response to conditions" (`:1628`) says the same, without names.

The new wording matches the evidence (`:1230-1232`). The evidence lists three per-uplink publishers. Two of them publish a health-check figure and one publishes a link-quality series. "Health-check" therefore picks out the same two families as "Affected" (`:1218-1219`). No fact is lost or changed.

The delta also removes the one family's field names from device check 7 (`:1578`) and from the N1 row (`:1627`). Neither now identifies a vendor. A search of the head document finds vendor names only in Neutrality evidence blocks (P1 to P11) and in the review team's appended responses (`:1650` on). The PR body asks for no verdict.

### 1. Recorded decisions

The delta is wording only. It reopens no recorded decision. Carried from e0bf533.

### 2. Vendor and tool neutrality

The thirteen-family grading and the P11 evidence are unchanged. Device check 7 (`:1575-1581`) still leaves the sender/receiver direction to the check, now without naming the fields. Carried from e0bf533.

### 3. Placement ladder walked

No member, signature or placement changed. Carried from 9f19abf.

### 4. Correct home

Carried from 9f19abf.

### 5. Overlap with capability protocols

Carried from 9f19abf.

### 6. Overlap with operations

Carried from 9f19abf.

### 7. One consumer, and why now

Carried from 9f19abf. Corpus impact is unchanged: the delta changes no member that a reference driver implements.

### 8. Every write verifiable

The delta adds no write. Carried from 9f19abf.

### 9. Precise types

The delta changes no type. Carried from 9f19abf.

### 10. Proportionality

The delta adds no member, enum value or runtime code. The `VpnMetricsSpan.CURRENT` sentence keeps the meaning e0bf533 judged proportionate, now without vendor names: `yes`.

### 11. Method grain

No change. Carried from e0bf533.

### 12. Unambiguous members

The delta changes no member, field or value. The rewritten `CURRENT` sentence (`:1176-1178`) still says the member is kept for a family not yet seen on the session read. It gives no value a second meaning. No finding.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-05-unambiguous-members.md:1177-1178`, `:1628` |

### Conditions

None.

### Notes

- **N1 (P11):** The rewrapped lines are uneven: `:1178` runs past the document's line width, and `:1580` breaks after "uplink; the check". The rendered text is unaffected. Reflow them on any later edit.
- **N2:** The appended record ends with the response to the round-2 review. The review on e0bf533, and this one, are not yet below it. Append both, as the earlier responses are, so the record shows why the neutrality wording changed.

## Design delta (2026-12-07)

P2, `UplinkStatus.carrying_traffic`. The accepted text says that on a role-publishing family
every uplink has a value, and that `None` is "the family publishes no role"; it gives no value
for an uplink whose status word the driver does not recognise, where the state reads `UNKNOWN`
and neither `False` nor `None` as written is true of the role. The implementation reads `None`
there, and the field's `None` sentence is widened to "`None` where no role is known: the
family publishes none, or the driver does not recognise the uplink's status word (the `state`
beside it reads `UNKNOWN`)"; the field comment reads "None = no role known". The accepted
sentence "On a role-publishing family every uplink therefore has a value" gains "save one whose
word the driver does not recognise", and the list that follows it is its own sentence: "A
failed, disconnected or coming-up uplink reads `False` beside its `state`." The maintainer's
decision of 2026-12-06; no signature, default or member changes.

P8, `BridgeConfig`. "Release and migration" lists the record's docstring under *Changed*, for
the sentence that makes `StpMode.UNKNOWN` a caller error on a write. `BridgeConfig` is new in
0.14.0, so the sentence is recorded on the record's unreleased *Added* changelog row, amended
in place as the repository requires for an unreleased row, and no *Changed* entry is made:
it would describe a shape no release carried. The docstring sentence is as the item gives it;
no signature, default or member changes.
