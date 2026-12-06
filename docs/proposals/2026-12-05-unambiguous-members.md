# Proposal: unambiguous members

| Field | Value |
| --- | --- |
| Date | 2026-12-05 |
| Use case | `pre-release-sweep` — give each released member whose meaning differs by device group one meaning, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

A cross-archetype sweep of the contracts against the reference drivers (2026-12-05, before
the 0.14.0 release) looked for members that hold a different meaning on different device
groups, where a test passes on one group and is silently wrong on another. This proposal
carries the six findings that change members released in 0.13.0 (P1 to P6), and two items
that bring released members under the public rules the sweep produced (P7, P8). The
maintainer has decided P1 to P6; P7 and P8 leave their choices open where noted. The findings
on records new in 0.14.0 were handled in the managed-router scope work (PR #115) and are not
repeated here.

The items apply the maintainer's rules of 2026-12-05:

> one meaning per member — split it, or the group that does not fit refuses; a value carries
> its meaning (no `None` / `0` / `""` / bool with two meanings; an unrecognised device word
> reads as an unknown member, never raised, never mapped to a real state); ask for what the
> caller can choose, tag what the device fixes; identity is the device's own key with every
> part that makes it unique; nothing invented, derived or summed by a driver.

They are public as question 12, "Unambiguous members", of `docs/proposals/README.md`, with its
four checks (One meaning, Values carry their meaning, Ask or tag, Identity), the driver-facing
rules "Read and write reach", "Unrecognised word" and "Nothing derived" of
`docs/archetypes/README.md`, and "The cannot-tell member" of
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
| P6 | VPN peer identity: one name per site, one record per peer and local uplink | `VpnPeerStatus`, `VpnHub`, `get_vpn_path_metrics` | Identity | driver-only |
| P7 | released paired reads and writes under "Read and write reach" | the pairs listed in the item | One meaning (the rule) | driver-only |
| P8 | the `UNKNOWN` members of released result enums, `BgpSessionState.UNKNOWN` first | `BgpSessionState`, `VpnPeerState`, `UplinkState`, `StpMode`, `RouteOrigin` | Values carry their meaning | driver-only |

Release status is read from the tag `v0.13.0`. Several members these items touch are new
since then (`get_uplink_limits`, `BandwidthLimit`, `SwitchQos.get_trust_mode`,
`SiteToSiteVpnWhiteBox.reset_tunnel`, the uptime fields of `VpnPeerStatus`, the NAT
`UplinkTranslation` and `OutboundNatRule` records); they change here without a deprecation.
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
directions together refuses per value a record with one direction `None`; a family with no
automatic mode refuses per value the record with both `None`. A write rejected at any step
raises naming the step, and the driver puts nothing back; the state is then the as-found
declaration where the family commits atomically, otherwise the steps applied before the
rejection (the sentence of the released sibling writes). Whether a family's declared capacity
also caps traffic is a device fact: a family whose declaration is shown to cap traffic
implements the limit pair on that setting, and a family with two separate settings implements
both pairs. One device setting has one writer.

**Mechanism**: extend
Two new members on the protocol that owns uplink bandwidth. A defaulted field on
`BandwidthLimit` would give that record the two meanings this item separates, and a flag
parameter on `set_uplink_bandwidth` would keep one member with two effects. No new capability:
`TrafficShaping` owns the concern, and every archetype that composes it has families on both
sides.

**Placement**: promote (maintainer change) — `testprotocols.traffic_shaping`;
`UplinkCapacity` in `testprotocols.models.sdwan_appliance`, beside `BandwidthLimit`; a
`SPLITS.md` entry (one member's two meanings become two pairs, as the outbound NAT split).

**Affected**: `TrafficShaping`, composed by `SdwanApplianceDevice` (released) and
`ManagedRouterDevice` (unreleased). *Breaking for driver authors*: every driver adds the new
pair, or the stub `raise NotSupportedError("declared uplink capacity")` in each. The drivers of the
controller-managed appliances whose setting is a declared capacity move it to the new pair and
refuse the limit pair; one router driver refuses a non-zero downlink limit per value; the
read of one appliance driver stops reporting a measured link as unlimited. Released in 0.13.0:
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
reference value; whether it caps traffic is the open device check below.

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
`carrying_traffic` is the role:
`True` where the family reports the uplink as carrying traffic, `False` where it reports it
held in reserve, `None` where the family publishes no role. `state_basis` is set with `state`
and says what the state reflects; a driver never derives the state from another basis.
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
measures has no state. The interface flag: Prisma SD-WAN element WAN interface `operational`.
The control connection: Catalyst SD-WAN WAN interface `operation-state` from the control-plane
monitor. Basis proposed: FortiGate `HEALTH_CHECK`; Prisma SD-WAN `INTERFACE`; Catalyst SD-WAN
`CONTROL_CONNECTION`; Meraki MX and VeloCloud `COMPOSITE`. Role published: Meraki MX,
VeloCloud; none: FortiGate, Prisma SD-WAN, Catalyst SD-WAN.

**Migration**: old shape — `UP` and `DEGRADED` each held several meanings, `STANDBY` a role,
an unmapped word raised; new shape — usability only, the role in `carrying_traffic`, the basis
in `state_basis`. `STANDBY` is deprecated: during the period a driver may still report it, with
its released meaning (usable, held in reserve) and `carrying_traffic=False` beside it; an
updated driver reports `UP` with `carrying_traffic=False`; at removal the member goes. A
reader that tested `STANDBY` tests `carrying_traffic is False`. The narrowed meanings of `UP`,
`DEGRADED` and `UNKNOWN` are effective at once (*Breaking for driver authors*): a driver maps a
coming-up word to `CONNECTING` and an unmapped word to `UNKNOWN`. Register row on the field
that carries the member (`UplinkStatus.state`, `STANDBY` → `UP` with `carrying_traffic`), kind
`field`.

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
raises naming the label rather than reporting an uplink it cannot name. And one defaulted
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
`transport` is readable, never a key: two uplinks may share it. Under this rule a label is
what `transport` carries, so a parameter named for a label goes: `uplink` takes the uplink
name. During the period the released keyword `wan_label` keeps working: a driver reads
whichever of the two is given, raises `ValueError` when both or neither is given, and warns
(`DeprecationWarning`) when `wan_label` is used. A positional caller is unaffected: the first
parameter keeps its position. `testprotocols` itself carries no run-time code (rule C1 of
`docs/architecture/precise-types-design.md`): the warning is the driver's, stated in the
member's docstring. The members the rule binds:
`WanUplinks.get_uplinks` / `get_uplink` (`UplinkStatus.name`); `TrafficShaping`
`set_uplink_bandwidth`, `get_uplink_limits`, `get_uplink_bandwidth`, `get_class_counters` and
P1's pair; `SiteToSiteVpn.get_vpn_path_metrics` (the keys and `PathMetrics.link_name`);
`VpnPeerStatus.uplink` (P6); `UplinkSelectionRule.preferred_uplink`,
`UplinkSelectionSettings.default_uplink`, `SdwanPolicyManager.get_default_uplink` /
`set_default_uplink` (P4); `NatRules.get_uplink_translation` / `set_uplink_translation`
(`UplinkTranslation.uplink`), `OutboundNatRule.uplink`, and the `uplink` of `PortForwardRule`,
`OneToOneNatRule` and `OneToManyNatRule`; `Router.get_wan_path_metrics` (its keys) and
`Router.get_link_health` (its `uplink`).

**Mechanism**: deprecate
The parameter rename of `Router.get_link_health` is a released parameter renamed with a
deprecation period (rung 5): its keyword is part of the released signature, so it cannot change
in place. The repository documents no shape for a parameter rename; the item applies the
documented shape nearest to it, "Shape 4p" of the precise-types design (the old parameter stays
declared and documented as deprecated, passing both raises `ValueError`, no parameter changes
position) with the rule for a model field rename (both names declared for the period). The rest
needs no rung above 3: `transport` is a defaulted field on a read-only record, and the identity
rule changes no signature (a docstring rule the drivers apply, rung 1) while narrowing what the
drivers of the label-keyed group may do.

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
After the period `default_uplink` and `get_default_uplink` are `str | None`. `None` (until
then `""`) means the device holds no single default and uses every uplink; a driver never
names a default by position or by inference from a cost or priority. `load_balancing_enabled`
has one definition: default-routed internet traffic is shared across more than one uplink.
`None` where the family publishes no such setting; a quantity of the overlay alone (a
multipath limit) is not reported here. `active_active_vpn` is the setting
`set_active_active_vpn` writes; `None` where the family has no such setting (its tunnels are
concurrent, or not, by design), never a constant. `set_default_uplink(None)` removes the single
default, so every uplink is used; a family that always holds one default refuses `None` per
value. The uplink names follow P3.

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
`testprotocols.sdwan_policy_manager`; a row in `DEPRECATIONS.md`.

**Affected**: `SdwanPolicyManager`, composed by `SdwanApplianceDevice` and the Linux
`SdwanRouterDevice` twin (both released). Every settings reader changes; the drivers that
invent a default or a constant change substantively; a driver adds `None` handling to
`set_default_uplink` or refuses it per value. Readers of the two booleans see `bool | None`.
Released in 0.13.0: the record and both members.

**Neutrality evidence**: Meraki MX the network flag `loadBalancingEnabled` for internet traffic
and a configured primary uplink. FortiGate the member `priority`, the default being the
lowest-priority member, and load sharing among members of equal priority, overlay members
included. Prisma SD-WAN path policies allowing more than one active path, and a circuit cost
from which the default was inferred. Catalyst SD-WAN the overlay ECMP limit, an overlay
quantity, and no name read for the default when none is configured. VeloCloud uses every link,
with no default uplink and no load-balancing setting. Tunnels always concurrent: Prisma SD-WAN,
VeloCloud, Catalyst SD-WAN.

**Migration**: old shape — three required values, filled by invention where the device has no
setting; new shape — `default_uplink` `""` then `None` for "no single default", the two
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
and a port the switch does not have a `KeyError`, both before any write. `set_rules([], ...)`
is accepted with any scope, `[]` included: with no rules there is nothing to take effect.
`get_rule_ports` returns the scope the rules take effect on: `PortScope.ALL`, or the ports in
the family's order (compared as a set), or `[]` when no rules are held (the rules take effect
on no port). Every value it returns has one meaning, and `set_rules(get_rules(),
get_rule_ports())` always sends a call the member accepts. During the deprecation period a call
without `ports` is accepted: the driver warns (`DeprecationWarning`) and acts as
`PortScope.ALL`; `testprotocols` itself carries no run-time code (rule C1), so the warning is
the driver's, stated in the member's docstring. A family that
attaches the rules switch-wide only refuses a port list per value. A family that cannot make
the rules take effect refuses the member. A family whose rules live in a shared object (several
switches) refuses unless it narrows them to this switch. `set_trust_mode` changes only the trust
mode of the port; the rules' attachment does not follow it. The failure-outcome sentence of the
released `set_rules` stays and covers the scope.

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
refuses the member; the shared-object drivers narrow or refuse. Released in 0.13.0:
`set_rules`, `get_rules`, `set_trust_mode`; `get_trust_mode` (kept) and the sentence on the
family's convention (replaced) are new in 0.14.0.

**Neutrality evidence**: switch-wide: Aruba CX `policy_in_cfg` on the system; FortiSwitch
`ingress-interface-all`. A shared network object: Meraki MS (the network's QoS rules apply to
every switch of the network); Omada narrows its rules to one switch by `deviceList`. Tied to the
trust mode by the drivers: Arista EOS and Catalyst (access switch), whose drivers attach the
policy only to ports trusting DSCP. Nowhere until bound: Junos EX, whose filter marks nothing
until an interface binding names it.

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

### P6 — rule: VPN peer identity and multiplicity

**Item**: `P6`, model (`VpnPeerStatus`, `VpnHub`, released) and capability protocol
(`SiteToSiteVpn.get_vpn_peers`, `get_vpn_path_metrics`, released;
`SiteToSiteVpnWhiteBox.reset_tunnel`): a docstring rule, no signature change.

**Need**: a hub and a peer are named by different keys on the same family (a network id for
the hub and a network name for the peer; a site id for the hub and a system address for the
peer), so the peer a spoke was told to reach is never found by name. One family returns one
record per VPN link, repeating a site with mixed states; another folds several sessions into
one record, reachable if any is up.

*How a test is misled today.* "After `set_vpn_config(SPOKE, hubs=[H])` the peer H is
`REACHABLE`" never finds H on a family with different keys (loud). "Every peer
`REACHABLE`" passes on the folding family with one of two transports down (silent). Taking the
first record of a site on the repeating family reads an arbitrary link.

**Proposed design**: the records keep their fields; their docstrings and the members' state
the rule.
```python
@dataclass
class VpnPeerStatus:
    name: str                          # the name VpnHub.name takes for the same site
    state: VpnPeerState                # of the tunnels to that peer over this local uplink
    uplink: str = ""                   # the local uplink (P3); "" not reported (announced)
    uptime_seconds: int | None = None
    uptime_start: UptimeStart | None = None
```
`VpnPeerStatus.name` is the name `VpnHub.name` takes for the same site: one namespace per
family. A driver that cannot map the peer's identifier to that name refuses `get_vpn_peers`
(`NotSupportedError`) rather than report a name no hub write can take. `get_vpn_peers` returns
one record per peer and local uplink, `(name, uplink)` unique: nothing folded across uplinks,
nothing repeated. Where the family does not report the local uplink, the record's `uplink` is
not reported and there is one record per peer. `get_vpn_path_metrics(peer=...)` and
`reset_tunnel(peer)` take that name and act on the peer as a whole: the metrics are of every
tunnel to that peer, per local uplink; the reset tears down the key-exchange association with
the peer over every local uplink. `uplink` follows P3, and the narrowing of its `""` to
`str | None`, already announced in this cycle, stands. The uptime fields are per record, so a
reset is confirmed on each `(name, uplink)` record.

**Mechanism**: driver-only
No signature or field changes: the records and members keep their shapes, and the rule is
stated in their docstrings. It narrows what the drivers of the families above may report, which
is recorded as a narrowing effective at once.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`,
`testprotocols.site_to_site_vpn`; the design of the site-to-site VPN gets a dated delta for
the peer name.

**Affected**: `SiteToSiteVpn` on `SdwanApplianceDevice` (released) and `ManagedRouterDevice`
(unreleased). The appliance drivers that name hub and peer by different keys map them to one
name; those that repeat or fold records report one per peer and uplink; one router driver
states that its hub and peer names are both the peer's tunnel address, one namespace. Released
in 0.13.0: `VpnPeerStatus` (`name`, `state`, `uplink`), `VpnHub`, `get_vpn_peers`,
`get_vpn_path_metrics`; `reset_tunnel` and the uptime fields are new in 0.14.0.

**Neutrality evidence**: different keys: Meraki MX names a hub by `hubId` (a network id) and a
peer by `networkName`; Catalyst SD-WAN a hub by `site-id` and a peer by `system-ip`. One
namespace already: IOS-XE, the peer's NBMA address for both. Per
link, repeated: Prisma SD-WAN returns one record per VPN link, the same site id repeated. Folded:
Catalyst SD-WAN folds the BFD sessions to a peer into one record.

**Migration**: old shape — "the peer's testbed-level site name", unbound to the hub's name,
with multiplicity unstated; new shape — the hub's name, one record per `(name, uplink)`.
*Breaking for driver authors*, effective at once, the signatures unchanged: a driver maps its
peer identifier to the name its hub write takes, or refuses the read; it reports one record per
peer and local uplink. A test that de-duplicated peers by name, or picked the first record,
selects by `(name, uplink)`.

**Verification**: read-only, apart from `reset_tunnel`, a lever confirmed by the `uptime_seconds`
of each `(name, uplink)` record of the peer restarting, or by a capture of the new key exchange.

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

**Mechanism**: driver-only
No signature or field changes: each write's docstring cites the rule and loses its contrary
sentence. It narrows what released drivers may do, recorded as a narrowing effective at once,
as P6.

**Placement**: promote (maintainer change) — the modules of the members listed.

**Affected**: the archetypes listed in Item, through the members in the table. The drivers of
families that recreate an object rather than update it, or that hold parameters the records
do not report, carry the other values across or refuse, and state in a `lossy:` line which
unreported parameters they treat as neutral. How many reference drivers change per pair is
counted from the reference corpus at the `feat:` PR.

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

### P8 — model: the cannot-tell `UNKNOWN` of released result enums

**Item**: `P8`, model (`BgpSessionState`, `VpnPeerState`, `UplinkState`, `StpMode`,
`RouteOrigin`, released).

**Need**: "The cannot-tell member" (`docs/architecture/precise-types-design.md`) gives
`UNKNOWN` one meaning: the driver cannot tell which of the enum's values applies. It is never
the name for a state the device reports and the enum lacks, which would make it an `OTHER`.
The released `BgpSessionState` docstring says "`UNKNOWN` absorbs vendor representations that do
not map to an FSM state": that reads as an `OTHER`, a home for real states (a session stopped
administratively, a session being cleared or removed) beside the cannot-tell case.

*How a test is misled today.* "The session is not established and not failing, so it is shut"
cannot be asserted: an administratively stopped session reads `IDLE` on one family and
`UNKNOWN` on another, and `UNKNOWN` also means "an unmapped word".

**Proposed design**: the docstrings, no member added or removed.

- `BgpSessionState.UNKNOWN`: "the driver cannot tell which FSM state applies: the device
  printed a state word the driver's mapping does not hold, or says it cannot tell"
  (`docs/archetypes/README.md`, "Unrecognised word"). The released sentence goes. What a
  family's non-FSM words become is an open point below.
- `VpnPeerState.UNKNOWN`: no released sentence; it gains the same meaning ("the driver cannot
  tell whether the peer is reachable"). Conforms in use.
- `UplinkState.UNKNOWN`: conforms (the precedent the design names); P2 states it.
- `StpMode.UNKNOWN`: conforms ("a mode the driver cannot classify").
- `RouteOrigin.UNKNOWN`: does not conform. It is "the back-compat default for callers that do
  not classify the route", the default of `RouteEntry.origin`, and by silence also where the
  driver cannot classify. Both are "the origin is not known" and could stand as one meaning;
  but an origin a family prints that the enum does not name (the admission rule asks for two
  vendors in two archetype sets) has no member and lands in `UNKNOWN`, an `OTHER`. An open
  point below.

The enums new in 0.14.0 (`WanStatus`, `NtpSyncStatus`, `UplinkTranslationState`,
`OspfNeighborState`, `RedundancyState`, `DslLineStatus`) were reviewed under question 12 with
their own items; `RedundancyState.UNKNOWN` and `DslLineStatus.UNKNOWN` carry no sentence yet
and get the cannot-tell sentence in this proposal's `feat:` PR. A released state enum without
an `UNKNOWN` member keeps failing the read on a word the driver does not recognise: that reply
is unusable ("Unrecognised word", maintainer decision of 2026-12-06).

**Mechanism**: driver-only
Docstring changes on released enums; no member is added or removed. They narrow what a driver
may report under `UNKNOWN`, recorded as a narrowing effective at once.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`,
`testprotocols.models.l2_common`, `testprotocols.models.wan_edge`.

**Affected**: `Bgp` on the SD-WAN appliance, the routed L3 switch and the managed router;
`SiteToSiteVpn`; `SpanningTree`; `RoutingRead` and `Router`. In the reference corpus, seven
router drivers already report an unmapped BGP state word as `UNKNOWN`, two reduce an
administrative suffix to `IDLE`, and one appliance driver reports two documented non-FSM
words as `UNKNOWN`; that driver changes with the open point's outcome.

**Neutrality evidence**: RFC 4271 defines six FSM states and no administrative state; a
stopped session stays in Idle (section 8.2.2). Families print the administrative stop as a
suffix or a separate word beside the FSM state, and controller-managed families print
lifecycle words (clearing, removed) that name no FSM state.

**Migration**: old shape — `UNKNOWN` held unmapped words and non-FSM states; new shape — the
cannot-tell meaning only. *Breaking for driver authors*, effective at once: a driver reports
a non-FSM word as the open point decides, and an unmapped word as `UNKNOWN`. A test that
treated `UNKNOWN` as "shut" asserts the state the open point gives it.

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
- any `testoperations` operation: a reader or wait over the new fields is for a separate review.

## Release and migration

- **All in 0.14.0**, already a MINOR release.
- *Breaking for driver authors*: P1 (`set_uplink_declared_capacity`,
  `get_uplink_declared_capacities`, stub `raise NotSupportedError("declared uplink capacity")`;
  the limit pair narrowed to enforced limits); P2 (the narrowed `UP`, `DEGRADED`, `UNKNOWN`); P3
  (the identity rule; `Router.get_link_health(uplink, *, wan_label)`); P4 (the two booleans,
  `set_default_uplink(uplink: str | None)`); P5 (the `ports` parameter, `get_rule_ports`, the
  trust decoupling); P6 (the identity and multiplicity rule); P7 (the reach rule on the pairs
  listed); P8 (the cannot-tell `UNKNOWN`). Each carries its migration line as written in the
  item.
- *Added*: `UplinkCapacity` (P1); `UplinkStateBasis`, `UplinkState.CONNECTING`,
  `UplinkStatus.carrying_traffic`, `UplinkStatus.state_basis` (P2); `UplinkStatus.transport`
  (P3); `PortScope` (P5).
- *Deprecated*, each with a `DEPRECATIONS.md` row, earliest removal six months after 0.14.0:
  `UplinkState.STANDBY` (P2, on the row of `UplinkStatus.state`); `""` as "no single default"
  in `UplinkSelectionSettings.default_uplink` and the `SdwanPolicyManager.get_default_uplink`
  return (P4, announced); the `wan_label` keyword of `Router.get_link_health`, replaced by
  `uplink` (P3, kind `parameter`); a call of `SwitchQos.set_rules` without `ports`, narrowing
  to a required parameter (P5, kind `parameter`).
- *Consumer action*: P4 (the booleans read `bool | None`); P2 (a reader of `STANDBY` moves to
  `carrying_traffic`); P3 (a keyword caller of `get_link_health` passes `uplink=`); P5 (a caller
  of `set_rules` passes `ports`).
- `GAPS.md`: a new entry for the measured-capacity read (see "Out of scope"), landing with the
  `feat:` PR.
- Unreleased rows amended in place, never doubled: `get_uplink_limits`, `BandwidthLimit` (P1);
  `get_trust_mode` and the `set_rules` attachment sentence (P5); `reset_tunnel` and the
  `VpnPeerStatus` uptime fields (P6).
- The `feat:` PR also carries the cannot-tell sentence of `RedundancyState.UNKNOWN` and
  `DslLineStatus.UNKNOWN` (P8), and one sentence in the `DeviceHealthWhiteBox` class docstring:
  through `DeviceManagement`, a host that hides the load-average figure refuses
  `read_load_average` (maintainer decision of 2026-12-06), replacing "a host always has the
  figure".
- `SPLITS.md`: one entry for P1. Dated deltas in the designs of the SD-WAN appliance (P2,
  P4), the L2 switch (P5), the site-to-site VPN (P6) and the managed router (P1).
- Reference corpus, before the `feat:` PR merges: every appliance and router driver implements
  or refuses P1's pair with its cited source; every appliance driver P2 to P4 and P6; every
  switch driver P5; every reference driver P7 and P8 on the members it implements; the open
  device checks below are recorded per family as checks, not guessed.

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
   the driver's, stated in the members' docstrings; that reading is an open point below. P7
   applies "Whom the rule binds" of "Read and write reach" to the released pairs; P8 replaces
   the released `BgpSessionState` sentence, which "The cannot-tell member" no longer allows.
2. **Vendor and tool neutrality.** Each item grades the families of its domain's reviewed list:
   the SD-WAN appliance families (P1 to P4, P6), the managed-router families (P1, P6) and the
   switch families (P5), and names which family falls in which group. P7 and P8 change no
   shape and name no family; their effect on the reference drivers is counted.
3. **Placement ladder.** Rung 1: P6, P7, P8 (and P3's rule). Rung 3: P3's field. Rung 5: P1 and P5
   (`extend`; P5's parameter becomes required by deprecation), P2, P3 (the `wan_label` rename)
   and P4 (`deprecate`). No rung 6: every concern has an owning protocol. Each
   item says why no lower rung fits.
4. **Correct home.** All in `testprotocols`; nothing is plugin-local, because the divergence is
   in the contract's meaning, which every consumer reads.
5. **Overlap with capability protocols.** P1's capacity pair beside the limit pair, the
   per-client limit and the per-class limit (checked, none declares a capacity); P5's scope
   beside `set_trust_mode`, whose overlap is removed; P3 binds `Router`'s WAN-link members, so
   a device composing `Router` and `WanUplinks` names an uplink one way in both.
6. **Overlap with operations.** None exists for these members, and none is proposed.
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
   `set_trust_mode` / `get_trust_mode` (P5). `reset_tunnel` is a lever confirmed per
   `(name, uplink)` record (P6). P2 and P3 change reads only. `set_uplink_declared_capacity` and
   `set_rules` carry the failure-outcome sentence of the sibling writes; a family that attaches
   the rules to ports in a second device step states that step's window as a `lossy:` line. The
   values of `get_rules` and `get_rule_ports` are always a valid write of `set_rules`. P7 names
   the paired read of each write it binds, and under it `set(get())` sends no write; P8 changes
   reads only.
9. **Precise types.** Closed sets are enums (`UplinkStateBasis`, `PortScope`, the `UplinkState`
   additions); `transport` is `str`, an open value (user labels on one family); absence is `X |
   None`, with the announced `""` of P4 the only placeholder, and that only for the period.
   `UplinkCapacity` is a frozen dataclass whose `None` in a direction has one meaning (nothing
   declared), with no outer `None` on the pair. `PortScope` replaces a string `"all"`, because
   the precise-types rule admits no `Literal`.
10. **Proportionality.** Eight items with one origin (the sweep and the rules it produced)
    and one deadline (0.14.0); P7 and P8 are docstring changes only. No
    enum gains `OTHER` or a raw-word companion: an unmapped uplink word reads `UNKNOWN`, as
    `WanStatus` does. One enum has one member (`PortScope`), the price of typing the scope
    precisely. No transition code in `testprotocols`: the deprecations are stated (C1 to C6).
    The measured-capacity read is left out until its evidence is in.
11. **Method grain.** *Atomic*: `set_rules` replaces the list and the scope; a family that
    takes two steps states the window. *Orthogonal*: P5 ends the one overlap the sweep found,
    the trust write moving the rules; P1 keeps one writer per device setting where a family's
    capacity also caps. *Covered*: each split member is refused by the group it does not fit,
    and the refusals are named per item. *Orchestration*: no member waits and none prescribes a
    call order.
12. **Unambiguous members.** The proposal is the rung-5 correction question 12 asks for in
    released members. *One meaning*: P1, P5, and P7 (a write reaches what its read reports).
    *Values carry their meaning*: P2, P4 and P8 (`UNKNOWN` as the cannot-tell member, never an
    `OTHER`; `UNSTATED` as the tag that is not stated). *Ask or tag*: P5 asks for the scope; P2
    tags the basis. *Identity*: P3 (the uplink is the interface the device names, a label is
    `transport`) and P6 (one peer name per site, `(name, uplink)` unique).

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

## Open points for the maintainer

1. **P1, the capacity check.** Whether the declared capacity of the family marked unverified
   in P1 caps traffic is a device check. Until it is made, that family implements the
   declared-capacity pair and refuses the limit pair. Where one device setting proves to be
   both a capacity and a cap, the family implements the limit pair on it and refuses the
   declared-capacity pair, so that one setting has one writer.
2. **P1, one direction alone.** Whether either reviewed family with a declared capacity accepts
   one direction declared and the other not is unverified; the driver follows the device, and
   refuses a one-direction record per value until the device shows it is accepted.
3. **P2, the `STANDBY` register row.** The deprecation of an enum member is recorded on the
   row of the field that carries it (`UplinkStatus.state`, kind `field`): the parity check
   reads an enum named in a row as the replacement type, not as its subject.
4. **P3 and P5, where the warning lives.** The decided deprecations warn at run time, and rule
   C1 keeps run-time code out of `testprotocols`. Proposed reading: the protocol states the
   period behaviour in the member's docstring and the implementing driver raises the
   `DeprecationWarning`; type checkers do not report the deprecated keyword or the missing
   argument.
5. **P6, several sessions per pair.** Where a family holds several sessions for one peer and
   local uplink (one per remote transport), the record's state is the family's state for the
   pair where it prints one; where it prints only per-session states that disagree, the record
   reads `VpnPeerState.UNKNOWN`, never a state derived from some of them. This is the
   cannot-tell use: the device reports no state for the pair.
6. **P8, the non-FSM words of `BgpSessionState`.** What a family's word that names no FSM state
   becomes (an administratively stopped session; a session being cleared or removed). Options:
   (a) the FSM state the family documents the session to be in (a stopped session is `IDLE`);
   a lifecycle word with no documented FSM state reads `UNKNOWN`, as the driver cannot tell; the
   administrative cause is not reported, and the driver says so in a `lossy:` line. (b) As (a),
   plus a defaulted tag on `BgpPeerStatus` saying the session is stopped administratively
   (`bool | None`, `None` = the family does not publish it), so that a test can tell a shut
   session from a failing one. (c) A non-FSM member (`ADMIN_DOWN`) in the enum, which leaves the
   RFC vocabulary. Recommended: (a) now, with (b) as the extension when a test needs to tell
   the two apart (a `GAPS.md` pointer); (c) is not recommended, as the enum would hold a cause
   beside the states.
7. **P8, `RouteOrigin.UNKNOWN`.** An origin a family prints that the enum does not name lands
   in `UNKNOWN`, an `OTHER`. Options: (a) admit a member for every origin a reviewed family
   prints, so the set is closed over the reviewed families, and keep `UNKNOWN` for a word the
   driver does not recognise and for a producer that does not classify (one meaning: the
   origin is not known); (b) keep the two-vendor admission rule and accept that a one-vendor
   origin reads `UNKNOWN`, stated as such; (c) retype `RouteEntry.origin` to
   `RouteOrigin | None`, `None` for a producer that does not classify (a rung-5 deprecation),
   with (a) or (b) for the printed origins. Recommended: (a), which needs no retype and gives
   `UNKNOWN` the cannot-tell meaning only.

