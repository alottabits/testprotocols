# Proposal: own state per object

| Field | Value |
| --- | --- |
| Date | 2026-12-18 |
| Use case | `own-state-per-object` — maintainer-originated: a test reads, and can change, the state of every object a device holds, switched off or not, before 0.14.0 |
| Round | 3 |
| Status | `accepted` |

## Summary

A device can hold an object in its configuration and not use it: a neighbour shut down, a rule
disabled, a pool switched off. The contract has no rule for that. Two records carry such a state;
some two dozen do not, and the reference drivers then read the object as in use, leave it out, or
raise, sometimes differently on two families of one operating system. Where the contract does
speak of state, it often makes one member answer for another object: a write refused because a
service is off, a read that promises what happens to the objects under a switch. And a handful of
fields hold a setting and a finding in one value, so that a test cannot tell what it switched off
from what failed.

This proposal settles the three with one core, which P1 writes into `docs/archetypes/README.md`:

> 1. **Every object has its own state**, read and written through its own member, and typed by
>    the states the reviewed families' documents show: true/false, an enum, or two fields.
> 2. **A member concerns only its own object.** Its read and its write do not look at, depend on,
>    promise anything about, or change any other object.
> 3. **Administrative and operational state never share a field.**

What follows from it, and what the items apply:

- A read reports an object whatever its own state. The record has a field for the state wherever
  at least two reviewed families document the form; a single-family form stays plugin-local.
- Another object's state plays no part in a member. No write is refused because a service, a
  process, an interface or a device-wide switch is off, and no member says what a change does to
  other objects. Whether an object takes effect depends on other settings of the device, which
  differ per family: knowing them is the test design's part, and the operational reads show the
  result.
- A setting someone configured and a finding of the device are separate fields. Released values
  that mix them are deprecated for the period.
- A new member for a state that no record reads meets the existing bar (the core threshold, or a
  tier). A write of a state that a record's field reads follows the field (rule (b)): every
  family implements it, and refuses per value the value it cannot hold. The proposal adds eight
  members: the NTP client pair (P15), `PortLink.set_port_enabled` (P16), the two
  `FirstHopSecurity` reads (P18) and `PacketFilter.set_rule_enabled` (P11), each by the bar;
  `FirewallZones.set_zone_enabled` (P11) and `WifiBss.set_access_point_enabled` (P18), each the
  write of a field below the bar. `FirewallZones.set_forwarding` gains an `enabled` keyword
  (P11).

| Item | Kind and subject | Released in 0.13.0 | Mechanism |
| --- | --- | --- | --- |
| P1 | rule: "Own state" and "Kinds of state" added; "No side effects", "Read and write reach", "Ambiguous object", "Undo" amended; questions 8 and 12; the driver sweep | — (rules) | extend |
| P2 | model `StaticRoute`, capability `StaticRoutes`: the entry's own state on every set | `StaticRoutes`; `enabled` is new in 0.14.0 | defaulted field |
| P3 | capability `RoutedInterfaces`: the interface's own state, and the service's own | `RoutedInterfaces`; `enabled` is new in 0.14.0 | defaulted field |
| P4 | capability `SiteToSiteVpn`: the overlay's own state; `VpnRole.DISABLED`; every source's prefix is a local subnet | `SiteToSiteVpn`, `SiteToSiteVpnConfig`, `VpnRole`, `VpnHub` | defaulted field, extend, deprecate |
| P5 | model `VlanConfig`, capability `ApplianceVlans`: the VLAN's own state | `ApplianceVlans`, `VlanConfig` | defaulted field |
| P6 | capability `Bgp`: the neighbour's own state, two fields | `Bgp`, `BgpNeighbor` | defaulted field |
| P7 | capability `Ospf`: an interface's and an area's own state | `Ospf`, `OspfConfig`, `OspfInterfaceSettings` | defaulted field |
| P8 | capability `GatewayRedundancy`: the group's own state; `INIT` operational only | `GatewayRedundancy`, `RedundancyGroup` | defaulted field |
| P9 | capabilities `ReachabilityProbe`, `FlowExport`: a probe's and an export's own state | none (new in 0.14.0) | extend (unreleased protocols, edited in place) |
| P10 | capabilities `AccessLists`, `SwitchAcl`: a rule's own state; the end of a list computed from the rules that are on | `SwitchAcl`, `SwitchAclRule` | defaulted field |
| P11 | the firewall capabilities: a rule's, a zone's and a pair's own state, each written by a member | `L3Firewall`, `Firewall`, `FirewallZones` and their records | defaulted field, extend |
| P12 | capability `NatRules`: a NAT entry's own state | `ApplianceNat`, `PortForwardRule`, `OneToOneNatRule` | defaulted field |
| P13 | capabilities `TrafficShaping`, `SwitchQos`: a rule's own state | `TrafficShaping`, `ShapingRule`, `SwitchQos`, `QosRule` | defaulted field |
| P14 | capability `InterfaceDhcp`: a server or relay held switched off; the service switch states itself only | `InterfaceDhcp`, `InterfaceDhcpConfig`, `DhcpMode`, `VlanConfig` | defaulted field |
| P15 | capability `NtpConfig` and four models: management servers held switched off; the NTP client's own switch | `SyslogServer`, `NtpConfig`, `RadiusServerConfig` | defaulted field, extend |
| P16 | capability `PortLink` and the port records: a port's own setting, apart from link | `PortStatus`, `LinkState`, `PoeStatus`, `PortAdminState` | defaulted field, extend, deprecate |
| P17 | models `UplinkStatus`, `WanConnectionState`: a WAN uplink's own setting; `wan_admin` composed on the SD-WAN appliance | `UplinkStatus`, `WanLinkAdmin`, `SdwanApplianceDevice` | defaulted field, extend |
| P18 | Wi-Fi and CPE gateway switches checked against the core; the serving point's switch written; the ACS client switch typed as request and result | `WifiBss`, `WifiMesh`, `FirstHopSecurity` | defaulted field, extend |

**Reach.** Every capability the four reference archetypes compose. Each item grades the reviewed
families of every archetype its capability reaches.

**Evidence level.** A reference driver is a claim; a vendor document is evidence. Each count in an
item says how many of its families are cited from the family's own documents, how many from
another release of the same operating system, and how many from the reference driver alone. A
count that rests on driver citations is marked, with the fallback its placement carries or the
device check that settles it.

**Dependency.** This change lands after the static-route base-fields change
(`docs/proposals/2026-12-17-static-route-base-fields.md`) and the reversible-writes change
(`docs/proposals/2026-12-11-reversible-writes.md`), whose unreleased sentences it edits, and
before 0.14.0.

Vendor and tool names appear only in Neutrality evidence. "Router families" are the eight
reviewed families of the managed router; the switch, appliance and gateway families are those of
their archetypes' designs.

## Rules for every state field

These hold for each field P2 to P18 add, and restate what `StaticRoute.enabled` already says.

**(a) One meaning.** The field states the object's own setting as the device holds it. `False`
(or the enum's off member) means the device holds the object in its configuration, switched off
by the object's own setting. It is not whether the object is in effect.

**(b) A family without the form.** The read reports the value every object has there (`True`),
and a write of another value is refused per value (`NotSupportedError`) before anything is sent.

**(c) Not part of the key.** State never identifies an object. An object held switched off
occupies its key and its place in an ordered list; a write that names the key writes the state
it gives.

**(d) The default.** A new field on a released record defaults to the "on" value, so every
released construction keeps compiling; so does the new `enabled` keyword of the released
`FirewallZones.set_forwarding` (P11). A released, hand-built write that names an object the
device holds switched off therefore now states "on" for it. This departs from the reasoning of
the reversible-writes proposal on defaults that change a released hand-built write; the
departure, its alternatives and its argument are in "Open points for the maintainer", point 1.

**(e) A statement kept and not applied.** On a family whose configuration can keep a statement
without applying it, an object so held reads as its own state off and the write flips it; a
setting so held inside an object reads as not set. The reason the two differ: on such a family
the device itself treats a statement kept and not applied as absent from its active
configuration, so "not set" is the device's meaning, not a driver's interpretation. The
mechanism itself has no contract surface.

**(f) An inner entry held switched off, with no field.** Where an entry inside an object has a
switch of its own on fewer than two reviewed families, the record holds the entry as a plain
value with no state field (an address row of an interface, an advertisement object of a
subnet). An entry so held switched off is one the record cannot state: the read raises naming
it ("Ambiguous object"), and a write that would change it is refused per value. It is never
reported with the value of an entry in use.

**(g) Keyword-only.** Every new state field is keyword-only (`field(kw_only=True)`), whatever the
layout of its record, so no positional construction changes and no two booleans can be
swapped.

## Items

### P1 — rule: "Own state" and "Kinds of state"; "No side effects" amended

**Item**: `P1`, driver-facing rules in `docs/archetypes/README.md` (two added, four amended), three
edits to the questions of `docs/proposals/README.md`, and the sweep of the reference drivers that
applies them.

**Need**: the contract has no rule for an object the device holds in a state other than "in use".
Three things follow, each found by reading every capability of the four reference archetypes against
its reviewed families.

*An object's own state has no place on most records.* 2 records of the routed capabilities carry an
administrative state (`RoutedInterface.enabled`, `StaticRoute.enabled`); some 24 others do not,
although at least two reviewed families document a switched-off form for each (P2 to P18). Without
the field a driver has three choices, and the reference drivers use all three: read the object as
if it were in use, leave it out, or raise. Two general rules disagree on which is right: "Read and
write reach" says "the read leaves it out", "Ambiguous object" says "otherwise the read raises".
Drivers of one operating system have gone both ways for the same statement.

*A member's result depends on another object's state.* Sentence 3 of "No side effects" refuses a
write "whose prerequisite is not met". Six capabilities apply it to another object's state: an
interface under its service, a sub-interface under its physical interface, a DHCP server under the
device-wide DHCP service, a zone under the zone firewall, a login order under the AAA model, a 1:1
translation rule under its uplink's switch and the interface marks. For
the reviewed families whose documents settle the point, the device accepts and holds such a write
in most cases (Neutrality evidence): preparing a configuration and then switching it on is an
ordinary sequence, and the contract forbids it. The same thinking wrote promises about other
objects into members ("both are readable"), and then exceptions for the family that does not keep
them. What another object's state does to this one differs per family; a contract sentence about
it is true on some families and false on others.

*One field holds a setting and a finding.* `LinkState.DISABLED` is a configured state inside an
observed one; an uplink someone switched off and an uplink that failed read as the same word;
`NtpSyncStatus.DISABLED` is "NTP is off, or no server is configured". A test that switches
something off cannot tell its own action from a fault.

*How a test is misled today.* A test reads the BGP neighbours of a device on which one is shut
down: on 12 of 18 reviewed families the record says nothing of it. It writes the list back, and
the neighbour comes up. A test reads an access list that holds a switched-off rule: on 2 router
families the read leaves the rule out and reports the binding as open, and writing the read back
opens a binding the device had closed.

**Proposed design**: the following in "Driver-facing rules" of `docs/archetypes/README.md`. The
count in that section's first sentence rises from fifteen to seventeen.

Added, after "No side effects":

- **Own state.** Every object a capability manages has its own state, read and written through
  its own member, and typed by the states the reviewed families' documents show: a `bool` for two
  states, an `Enum` for more that exclude each other, two fields for two independent settings,
  and, for objects that have no record of their own and are listed by identifier, a list of the
  identifiers held switched off beside the list of all (the rung-3 form). A read reports an
  object whatever its own state. A member concerns only its own object: its read and its write do
  not look at, depend on, promise anything about, or change any other object, whatever that
  object's state (the interface a route leaves by, the service an interface belongs to, the
  process a neighbour belongs to, a device-wide switch, the list a rule sits in). Whether an
  object takes effect depends on other settings of the device, which differ per family; the
  contract states an object's own state and nothing about its effect. A family that cannot hold a
  state reads the value every object has there and refuses a write of another per value
  (`NotSupportedError`) before anything is sent. Where a family keeps a statement in its
  configuration without applying it, an object so held reads as its own state off, and a setting
  so held inside an object reads as not set: the device itself treats a statement kept and not
  applied as absent from its active configuration. An entry inside an object that the record
  holds as a plain value, because fewer than two reviewed families document its switch, is one
  the record cannot state while it is held switched off: the read raises naming it ("Ambiguous
  object"), and a write that would change it is refused per value.
- **Kinds of state.** An administrative state is a setting someone configured: the device holds it
  until it is changed, and a member writes it. An operational state is what the device finds: it
  changes by itself, and no member writes it. A field, and an enum, holds one kind. Where a family
  gives one word for both (a port shown as disabled, with no link state beside it), the
  operational field reports the operational value that word implies (a port switched off has no
  link: `DOWN`), and the administrative field is filled from the configuration.

Amended:

- **No side effects**, sentence 3, today: "A write whose prerequisite is not met is refused before
  it starts, naming the setting and the member that writes it. The driver never sets the
  prerequisite itself." It becomes: "A write is sent whatever the state of a setting it depends on.
  The driver never sets that setting itself. Where the device refuses the write, the call raises a
  rejection error." The paragraph's sentences on the refusal ("The refusal of sentence 3 is a
  per-value refusal…", "Where the family has no cited form for the setting's own write, the
  dependent write is refused…", "A write that would send nothing… is not refused for an unmet
  prerequisite…") are removed with it. Sentences 1 and 2 stay. One sentence is added to sentence
  1: "It binds what the driver sends: what the device itself does to another object when this
  one changes is that family's behaviour, and is not refused." The released example it cites
  (`AaaClient.add_server` refusing an entry that does not match the login accounting switch) is a
  refusal of a value the object's own record cannot hold beside another on that family, not of a
  prerequisite, and stays.
- **Read and write reach**, the paragraph on a parameter the record has no field for: one sentence
  added. "An object's own state is never such a parameter where its record has a field for it
  ("Own state"); where the record has none, because fewer than two reviewed families document the
  form, this paragraph applies as before."
- **Ambiguous object**: one sentence added. "An object's own state is not the ambiguous part where
  its record has a field for it."
- **Undo**: one sentence added after "state the loss on the member only where the device itself
  imposes it, or where nothing is hidden": "The loss meant is one inside the member's own object:
  what a family's device does to other objects when this one changes is not stated on the member
  ("Own state")."

In `docs/proposals/README.md`:

- Question 8, today: "a setting it depends on has its own read and write, and the write refuses
  while that prerequisite is not met". It becomes: "a setting it depends on has its own read and
  write, and the write is sent whatever that setting's state".
- Question 12, "Partial reads": "disabled" leaves the list of reasons a read may leave objects
  out, and one sentence is added: "An object is not left out for its own state where at least two
  reviewed families document the form: its record has a field for it."
- Question 12, one check added, **Kinds of state**: "No field and no enum holds both a setting the
  caller writes and a finding of the device. A value that says someone switched the object off
  sits in the object's configuration record; a status enum has no such value."

*Whom the rules bind.* Every capability the four reference archetypes compose, released members
included. A released member's meaning changes only through the rung its item names (P2 to P18):
a defaulted field changes no released signature; a released enum value or sentence that mixes the
two kinds of state is deprecated for the period.

*The sweep.* Applying "No side effects" sentence 1 as amended, and "Own state", to every write
member of the reference drivers found the following, which are corrected with this proposal
whatever the fate of its other items. Counts are reference families.

| What the write does today | Families |
| --- | --- |
| A read appends an allow-any rule over a switched-off rule it skipped; writing the read back opens a closed binding and removes the rule | 2 router |
| A write of an interface sends the enabling form unconditionally: writing the read back switches a shut interface on | 1 routing switch |
| Writing the read back on an overlay that is switched off removes the hub entries the device holds for it | 1 router |
| A write that turns an advertisement on beside a held switched-off policy adds a second policy | 1 router |
| A write of a server list switches the service it belongs to on | 1 switch |
| A write of an export switches the device-wide service it belongs to on | 1 router |
| A write of `enabled=False` is ignored and acknowledged | 1 routing switch |
| A rewrite of a rule list creates a switched-off rule as in use | 3 (switch, router, appliance) |

**Mechanism**: extend

`extend` — rules, which no lower rung holds. The removed and reworded passages of
"No side effects" are in `docs/archetypes/README.md` since the reversible-writes change and bind
no released version; the contract sentences that apply them are unreleased (P3, P11, P12, P14, P15).

**Placement**: **promote** to `testprotocols` (`docs/archetypes/README.md`,
`docs/proposals/README.md`).

**Affected**: "Driver-facing rules" (two rules added, four amended); proposal questions 8 and 12;
the reviewer's reading of both. Every reference driver of the four archetypes is read against
"Own state" in P2 to P18. No `testoperations` operation changes: none refuses over a
prerequisite, and none combines an object's state with another's. A consumer's driver that
refuses a write over another object's state keeps working and is no longer required to; one that
leaves a switched-off object out of a read is corrected when it adopts the record's new field.

**Neutrality evidence**: the rule states no device behaviour of its own; each item grades its
reviewed families. Two facts carry the amendment of sentence 3, from the items' evidence.

| Write sent while the setting it depends on is off | What the documents show |
| --- | --- |
| An interface's own state under a service that is down | Nokia SR OS: accepts and holds; the interface's state is independent of the service's (services guide, an older release of the same operating system) |
| A unit's own state under a disabled physical interface | Juniper Junos: accepts and holds |
| A DHCP pool with the DHCP service off | Cisco IOS XE: holds pools while the service is off (inferred from the command reference); Huawei VRP: enabling is "the prerequisite" (inferred: refuses); H3C Comware, Arista EOS: not established |
| Zones before the zone firewall is on | Ekinops OneOS6: accepts; the documented order is to configure, then activate; Cisco IOS XE, prplOS: not established |
| NTP servers with NTP off | Nokia SR OS: accepts and holds ("configured but not used") |
| Login orders with the AAA model off | Cisco IOS XE: not available until the model is on (inferred: refuses) |

A configuration statement kept and not applied: Juniper Junos `deactivate` (the `inactive:` tag;
"They remain in the configuration, but are not activated when you issue a commit command", CLI
user guide, "Deactivating and Reactivating Statements and Identifiers in a Junos Configuration"),
on both reviewed families of that operating system. No other reviewed family documents such a
mechanism.

Out of this item: any statement of what a family's device does to other objects when a state
changes; a field that combines an object's state with another's; a rule on how a driver carries
out a write.

Question 8 (every write verifiable): the rule adds no member.

### P2 — model `StaticRoute`, protocol `StaticRoutes`: the entry's own state on every set

**Item**: `P2` — model (`StaticRoute`, in `testprotocols.models.sdwan_appliance`) and capability
protocol (`StaticRoutes`, the docstrings of `add_static_route` and `list_static_routes`).

**Need**: `StaticRoute.enabled` exists (unreleased;
`docs/proposals/2026-12-17-static-route-base-fields.md` P2), but three parts of its text make
the read depend on objects other than the entry, and one set of families does not report it
yet.

*The interim on two sets.* Of the 6 routing-switch families that implement `StaticRoutes`, 2 hold
an entry switched off; of the 5 SD-WAN appliance families, 2 do. On those 4 the list read raises
over a switched-off entry, a write of `enabled=False` is refused, and on 2 of them the removal of
such an entry is refused too (the uniform minimum of the accepted P2). A test on those families
can neither read its static routes while one is switched off nor switch one off for a failover
step.

*A block above the route.* `StaticRoute`, unreleased: "A block above the route switched off is
no property of the entry: the read raises over the entries below it, naming the block, and a
write of such an entry's key is refused per value." Its counterparts in `static_routes.py`,
unreleased: `add_static_route`, "so is a write of a key whose entry takes its tag or its state
from a setting held above the route, naming that setting"; `list_static_routes`, "as does every
driver over an entry that takes its tag or its state from a setting held above the route". The
block (a routing instance, a service, the static-route block itself) is another object. Today 1
router family and the 1 routing-switch family of the same operating system raise over every
entry below such a block and refuse a new entry under it; 2 router families whose instance can
be switched off report the entries' own state, which the sentence forbids. Under the core of
this proposal (P1) the block's state plays no part in the entry's read or write.

*Two switches on one record.* `StaticRoute`, unreleased: "Where a family can switch off both the
route and a next hop's own statement, a record whose route and own statement are both switched
off is one the read cannot state." On 1 router family and 1 routing-switch family (one operating
system) the read raises over such a record: a raise for want of a value the record holds.

*What was checked.* `StaticRoute.enabled` is the right carrier and stays; no other member reads
or writes an entry's state. `RoutingRead` shows installation, not configuration.
`RoutedInterfaces.list_interface_services` reads a service's own state; it is no part of a
route's.

**Proposed design**: no new field. The record keeps its layout:

```python
@dataclass(kw_only=True)
class StaticRoute:
    destination_cidr: str
    gateway: str | None
    interface: str | None
    vrf: str | None = None
    name: str | None = None
    probe: str | None = None
    distance: int | None = None
    tag: int | None = None
    enabled: bool = True  # the entry's own administrative state; False = held switched off
```

*Meaning.* `enabled` is the entry's own administrative state, as configured. `False`: the device
holds the entry in its configuration switched off by a setting of the entry itself. `True`
otherwise, also on a family whose entry has no such setting. The key is unchanged:
`(vrf, destination_cidr, gateway, interface)`; state is never part of it.

*Every set.* Every family that holds the setting reads and writes it, the routing-switch and
SD-WAN appliance families included: the interim raise and the interim refusals end for
`enabled` (the tag keeps its interim, outside this item). A family without the setting reads
`True` and refuses `False` per value (`NotSupportedError`) before anything is sent, as today.
A family whose form is not established reads `True` and refuses `False` per value until it is.

*Another object's state plays no part.* A routing instance, a service or a block of the
configuration held switched off is not read for the entry: the entry reports its own state below
it, and a write of an entry below it is sent as any other. What the device then does with the
entry is that family's behaviour.

*The route and a next hop's own statement, both switched off.* The decision: a record reads
`False` where the route's statement or the next hop's own statement is switched off, either or
both. Both are statements of the entry the record describes, not of another object: the contract
holds no route object apart from its records, and a setting held per route is every record's
own (rule (a) of the accepted P2, as for `name`, `distance` and `tag`). `False` keeps its one
meaning, "held switched off by a setting of the entry itself". Which of the two statements holds
it is that operating system's own detail and stays plugin-local. A write that would change what
a sibling record of the route reads is refused per value, naming the siblings: the sentence
`add_static_route` already carries for a per-route setting.

*A statement kept but not applied.* On the one reviewed operating system whose configuration can
keep a statement without applying it (P1): the route or the next-hop statement held so reads
`enabled=False`, and the write flips it; a setting inside the entry held so (a tag, a
preference) reads as not set (`tag=None`; no distance held). Nothing of the mechanism enters the
contract.

*Docstring sentences.*

- `StaticRoute`, the `enabled` paragraph. Changed: "``enabled`` is the entry's administrative
  state." becomes "``enabled`` is the entry's own administrative state." Removed (unreleased): "A
  block above the route switched off is no property of the entry: the read raises over the
  entries below it, naming the block, and a write of such an entry's key is refused per value."
  Replaced (unreleased): "Where a family can switch off both the route and a next hop's own
  statement, a record whose route and own statement are both switched off is one the read
  cannot state." becomes "Where a family can switch off both the route and a next hop's own
  statement, a record reads ``False`` where either is switched off." Kept: the sentences on
  installation, on the per-value refusal, on a per-route state, and on the look-alike settings
  ("A setting that keeps the entry when its interface goes down, …").
- `StaticRoutes.add_static_route`, changed (unreleased): "so is a write of a key whose entry
  takes its tag or its state from a setting held above the route, naming that setting" becomes
  "so is a write of a key whose entry takes its tag from a setting held above the route, naming
  that setting".
- `StaticRoutes.list_static_routes`, changed (unreleased): "A numeric route tag and the entry's
  administrative state are reported (``StaticRoute.tag``, ``enabled``). A driver that does not
  yet state one of them raises over an entry that holds it, as does every driver over an entry
  that takes its tag or its state from a setting held above the route, the error naming that
  setting." becomes "A numeric route tag and the entry's own administrative state are reported
  (``StaticRoute.tag``, ``enabled``). A driver that does not yet state the tag raises over an
  entry that holds one, as does every driver over an entry that takes its tag from a setting
  held above the route, the error naming that setting."

No sentence names the objects an entry may sit under.

Choices of the author:

- A record whose route statement or own next-hop statement is switched off reads `False`. The
  alternatives: a second field for the next hop's own statement, held on 1 operating system only
  and so plugin-local by the threshold; or the raise kept, a raise for want of a value the
  record holds.
- On the 1 appliance family whose API states no default for the field, a response without
  `enabled` makes the read raise until the default is established. The alternative, reading
  `True` by inference: a value the driver did not read.

**Mechanism**: defaulted field

`defaulted field` — the field of the accepted P2, rung 3, unchanged in type and
default; its unreleased docstring sentences and those of the two members are unreleased and
edited in place. No lower rung fits: the change is to what the field states, and *driver-only*
cannot remove a contract sentence that obliges the drivers to raise. No higher rung is needed:
`StaticRoutes` gains no member.

**Placement**: **promote** — `testprotocols.models.sdwan_appliance` (`StaticRoute`),
`testprotocols.static_routes` (two docstrings); a dated delta in
`docs/architecture/static-routes-protocol-design.md`; the dated update of the 2026-12-17
`GAPS.md` entry for `StaticRoute.tag` and `enabled` (its `enabled` half is done; its tag half
stands). This item supersedes, for `enabled`, rule (b) of the accepted P2 ("Settings held above
the route") and its device check 7; the tag half of rule (b) stands.

*Core threshold* (every trigger family and 5 of 8 router families): the switched-off entry is
held on 4 of 8 router families and on 0 of 3 trigger families, below it. The placement is the
one the accepted P2 recorded (note N3 of its review): a defaulted field read on every family,
`False` a documented per-value refusal where the family cannot hold it.

**Affected**: `StaticRoute`, `StaticRoutes.add_static_route`, `StaticRoutes.list_static_routes`;
composed by the managed router (8 families), the managed switch (7, of which 6 implement the
capability) and the SD-WAN appliance (5).

Reference drivers, by set:

| Set | Change | Families |
| --- | --- | --- |
| router (8) | the raise over entries below a switched-off block and the refusal of a new entry under it go; a record with both statements off reads `False`; a setting inside the entry kept but not applied reads as not set | 1 |
| router | none: they read the entry's own state and do not read the instance above it, which becomes the stated behaviour | 2 |
| router | none: they report the state already, or hold no form | 5 |
| routing switch (6) | raise → report and write; the removal refusal over a switched-off entry goes on 1 | 2 |
| routing switch | none: no form | 4 |
| SD-WAN appliance (5) | raise → report and write; the removal refusal over a switched-off entry goes on 1 | 2 |
| SD-WAN appliance | none: no form on 2, read `True` and `False` refused until established on 1 | 3 |

Released results that change (`list_static_routes` is released): on 2 routing-switch and 2
appliance families, and on 1 router family under a switched-off block, the read returns entries
it raised over. No read that returned an entry returns it otherwise; no released read leaves
anything out that it reported.

On 1 appliance family the API's default for the field is not stated (Neutrality evidence): where
a response holds no `enabled`, the read raises naming the entry, until the default is
established. The read of 1 router family whose reference prints no default for its next-hop
setting keeps the interim of the accepted P2's device check 5. Neither is a raise for want of a
state field.

`testoperations`: no operation reads `StaticRoute`. The local subnets of `SiteToSiteVpn` take
static routes as a source; that sentence is P4's. Consumers: nothing to change.

**Neutrality evidence**: the entry's own form, per family. "—" means the family's entry holds no
switch. "Not the entry's" lists a switch held above the route; under this item it plays no part.

| Family (set) | The entry's own form | Level | Not the entry's | Source | Evidence |
| --- | --- | --- | --- | --- | --- |
| IOS-XE (router) | — (complete `ip route` syntax; `permanent` and `track` are other settings) | — | — | IP Routing: Protocol-Independent Command Reference [IOS XE 17], `ip route` | page-cited |
| Comware 7 (router) | — (`no-install` holds the route back from the FIB: another setting) | — | — | 02-Static routing commands, `ip route-static` | page-cited |
| VRP (router) | — (`permanent` only) | — | — | Command Reference (Issue 15) §10.1.4 | page-cited |
| OneOS6 (router) | — (`permanent`, `track` only) | — | — | Data Book Ed. 17.1, `ip route`; YANG module `oneos-staticroute` (no state leaf) | page-cited |
| Junos OS (router) | `deactivate` / `activate` of the route or of a `qualified-next-hop` statement: "marked with the inactive: tag. They remain in the configuration, but are not activated" | route; one next hop | `deactivate` of `static`, `routing-options` or a routing instance | CLI User Guide, "Deactivating and Reactivating Statements and Identifiers"; CLI Reference, `static (Routing Options)` | page-cited |
| SR OS (router) | `admin-state {enable \| disable}` on each `next-hop`, `interface`, `indirect` and `blackhole` entry: "Administrative state of the static route operation" | one next hop | `configure service vprn <s> admin-state`, "Administrative state of the service", default `disable` | MD-CLI Command Reference 24.10.R1 | page-cited |
| FortiOS (router) | `set status {enable \| disable}`, "Enable/disable this static route.", default `enable` | one entry | — | FortiOS 7.2.0 CLI Reference, `config router static` | page-cited |
| RouterOS (router) | `disabled=yes`: "the entry is inactive but kept in the configuration; such entries are flagged with X" | one entry | `/ip vrf` `disabled`: "The VRF is disabled. Its routing table is removed" | RouterOS Manual 7.26, CLI Reference and IP Routing; "vrf \| RouterOS Manual" | page-cited |
| Arista EOS (routing switch) | — | — | — | EOS User Manual 4.37.0F, IPv4 | page-cited |
| Aruba AOS-CX (routing switch) | — | — | — | AOS-CX 10.15 `ip route` reference; REST API 10.15, `Static_Route` | page-cited |
| Catalyst 9300 IOS-XE (routing switch) | — | — | — | as IOS-XE | same operating system |
| FortiSwitch (routing switch) | `set status {enable \| disable}`, "Enable this setting for the route to be added to the routing table.", default `enable` | one entry | — | FortiSwitchOS 7.6.7 CLI Reference, `config router static` | page-cited |
| Junos OS on EX (routing switch) | as Junos OS | as Junos OS | as Junos OS | as Junos OS | same operating system |
| Meraki MS (routing switch) | — (complete PUT body of a switch static route) | — | — | Dashboard API v1 (OpenAPI specification 1.77.0) | page-cited |
| FortiGate (appliance) | as FortiOS, `status` | one entry | — | FortiOS 7.2.0 CLI Reference | same operating system |
| Meraki MX (appliance) | `enabled`, "Whether the route is enabled or not"; default not stated | one route object | — | Dashboard API v1 (OpenAPI specification 1.77.0), `/networks/{networkId}/appliance/staticRoutes` | page-cited |
| Catalyst SD-WAN (appliance) | not established (the cited section shows no switch; absence not established) | — | — | Configuration Groups guide (20.15 and later), Service VPN, "Route" | not established |
| Prisma SD-WAN (appliance) | — | — | — | the published API schema, static routes (v2.3) | driver-cited |
| VeloCloud (appliance) | — (`advertise`, `preferred` are other settings) | — | — | Orchestrator API 6.1.0 | driver-cited |

On every family with the form, the entry stays in the configuration and a setting of the entry
takes it out of use: one meaning. On the one operating system with two levels, both are
statements of the entry; its parent blocks are configuration above the route.

Corpus impact: 8 of 19 reviewed families document the form (6 page-cited, 2 same operating
system); 10 hold none (8 page-cited, 2 driver-cited); 1 not established. Router set 4 of 8, 0 of
3 trigger families: core threshold not met; the field is read on every family and `False` is a
documented per-value refusal on the 11 without the form.

`Out of this item:` the tag (its interim on the routing-switch and appliance families and a tag
held above the route stay as accepted); the look-alike settings, which keep raising; which of
two statements holds an entry off on the one operating system with two levels (1 operating
system, 2 families: plugin-local). The item states nothing about a routing instance, a service
or a block above the route, nor about the entry's outgoing interface or its probe.

`Question 8 (every write verifiable):` `add_static_route` writes `enabled`; `list_static_routes`
reads it back.

### P3 — capability protocol `RoutedInterfaces`: the interface's own state, and the service's own

**Item**: `P3` — capability protocol (`RoutedInterfaces`; models `RoutedInterface` and
`InterfaceService`, in `testprotocols.models.switch_routing`).

**Need**: `RoutedInterface.enabled` and `InterfaceService.enabled` exist (both unreleased;
`docs/proposals/2026-12-11-reversible-writes.md` P3), but the text around them ties an interface's
read and write to other objects, and no sentence says what `False` means.

*Writes refused over another object's state.* `RoutedInterfaces.set_interface`, unreleased:
"``enabled=True`` is refused per value while the interface's service is down, naming the service
and ``set_interface_service_enabled``"; and "the sub-interface write is refused per value while
the physical interface is disabled, naming that record". Each refuses a write of the interface's
own setting because another object is off. Today 2 router families refuse the first and 1 the
second.

*A service's state spread over its interfaces.* `InterfaceService`, unreleased: "``enabled`` is
its administrative state, which the interfaces it holds share."
`set_interface_service_enabled`, unreleased: "Write the administrative state of the service
*service*, and so of its interfaces." and "Switching a service off while its interfaces are
enabled is allowed: both are readable." Each promises what the device does to other objects.

*An interface's state folded into another's.* `RoutedInterface` defines no value of `enabled`
("``enabled`` is the interface's administrative state."). Of the 8 router families, 7 read a
sub-interface's or logical unit's own setting; 1 folds the physical interface's switch-off into
every unit's `enabled=False`, leaves out a unit its configuration keeps without applying, and
reads a switch-off statement kept without being applied as off. Of the 7 routing-switch
families, 1 refuses the capability, 1 reads the state, 4 read a switched-off interface as on (1
of them writes it on with every write, `set(get())` included, and 1 raises over a unit its
configuration keeps without applying), and 1 has no such setting and accepts a write of `False`
without sending it.

*One setting, two members.* `set_interface`, unreleased: "The administrative state of the
overlay's tunnel is ``SiteToSiteVpn``'s (``set_vpn_config``): a family whose tunnel carries one
administrative leaf for both refuses per value an ``enabled`` that differs from the overlay's
state on that interface." On 5 router families the overlay is switched off on its tunnel
interface, which `list_interfaces` also reports. Which member owns that one setting has to be
said once, the same way in both protocols (P4).

*What was checked.* `SwitchPorts.set_port` owns a routed port's state on a switch (the same
device object; the existing sentence stays). `PortStatus` and `LinkState.DISABLED` are read-only
and operational. No member reads a sub-interface's own setting apart from `RoutedInterface`.

**Proposed design**: no field changes. The records keep their layout:

```python
@dataclass
class RoutedInterface:
    name: str
    mode: InterfaceMode
    ip_address: str
    subnet: str
    vlan_id: int | None = None
    enabled: bool = True  # the interface's own administrative state; False = held switched off
    mtu: int | None = None
    secondary_addresses: tuple[str, ...] = ()


@dataclass(frozen=True)
class InterfaceService:
    name: str
    enabled: bool  # the service's own administrative state
    interfaces: tuple[str, ...]
```

*Meaning.* `RoutedInterface.enabled` is the interface's own administrative state, as configured,
on every family. `False`: the device holds the interface switched off by a setting of the
interface itself. `True` otherwise, also where the interface has no such setting. A
sub-interface or logical unit reads its own setting, never the physical interface's; the
physical interface, where the family lists it, reads its own on its own record. It is not
whether the interface is up. `InterfaceService.enabled` is the service's own administrative
state; it says nothing about its interfaces' records. The key of either record is unchanged
(`name`); state is never part of it.

*Writes.* `set_interface` writes the interface's own setting and nothing else: no refusal while a
service, a physical interface or any other object is off, and no write to any of them. What the
device then does with the interface is that family's behaviour. `set_interface_service_enabled`
writes the service's own setting and nothing else. A family without the setting reads `True` and
refuses `False` per value before anything is sent (the existing "absent (an SVI on an
API-managed switch)" sentence).

*The overlay's tunnel interface* (decided here and in P4, the same way). On a family whose
overlay is switched off on its tunnel interface, that setting is the overlay's own, owned by
`SiteToSiteVpn` (`SiteToSiteVpnConfig.enabled`, written by `set_vpn_config`). The tunnel's
`RoutedInterface` record reports it as its `enabled`, and `set_interface` refuses per value an
`enabled` that differs from what the device holds, naming `set_vpn_config`. One setting, one
writer, two reads of the same value: the pattern of a routed port and `SwitchPorts.set_port`.
The reason for this owner rather than `RoutedInterfaces` is in P4 (*Choices of the author*).

*A statement kept but not applied.* On the one reviewed operating system whose configuration can
keep a statement without applying it (P1): an interface or a logical unit held so is listed and
reads `enabled=False`, and the write flips it; a switch-off statement held so reads as not set
(`enabled=True`); an address held so reads as not set, the device itself treating it as absent
from its active configuration (rule (e)). A unit is never left out for it.

*An address row with a state of its own* (rule (f)). On 1 router family each address row of an
interface has its own switch. The record holds an address as a plain value (`ip_address`,
`secondary_addresses`) with no state field, so a row held switched off is one it cannot state:
`get_interface` and `list_interfaces` raise over the interface that holds it, naming the row
("Ambiguous object"), and a `set_interface` that would change the row (remove its address, or
write it again) is refused per value, naming it. An address row in use is listed as held. The
row's switch has no field (1 family).

Choices of the author:

- The tunnel interface's setting is owned by `SiteToSiteVpn` (P4, where the alternative and its
  cost are stated).

*Docstring sentences.*

- `RoutedInterface`, changed (unreleased): "``enabled`` is the interface's administrative state."
  becomes "``enabled`` is the interface's own administrative state. ``False`` means the device
  holds the interface switched off by a setting of the interface itself; ``True`` otherwise,
  also where the interface has no such setting. A sub-interface or logical unit reads its own
  setting, never the physical interface's. It is not whether the interface is up. An address the
  device holds in a row switched off by the row's own setting cannot be stated by the record:
  the read raises naming it ("Ambiguous object"), and a write that would change the row is
  refused per value. On a family that keeps a statement in its configuration without applying
  it, a switch-off statement or an address so held reads as not set: the device itself treats
  such a statement as absent from its active configuration." Removed
  (unreleased): "On a family whose routed interfaces sit in a service with an administrative
  state of its own, ``enabled`` is the interface's own state only, and the service's is
  ``RoutedInterfaces.list_interface_services``." Kept: the sentences on the routed port, the
  API-managed SVI and `SwitchPorts.set_port`.
- `RoutedInterfaces.set_interface`, removed (unreleased): "On a family whose routed interfaces sit
  in a service with an administrative state of its own (``list_interface_services``),
  ``enabled=True`` is refused per value while the interface's service is down, naming the
  service and ``set_interface_service_enabled`` (the "No side effects" rule); the interface
  write does not switch the service on." Removed (unreleased): "On a family where a
  sub-interface's write would have to enable the physical interface it sits on, which enables
  the physical interface's other sub-interfaces too, the physical interface's state is written
  by ``set_interface`` on the physical interface's own record; the sub-interface write is
  refused per value while the physical interface is disabled, naming that record."
- `RoutedInterfaces.set_interface`, changed (unreleased): "The administrative state of the
  overlay's tunnel is ``SiteToSiteVpn``'s (``set_vpn_config``): a family whose tunnel carries
  one administrative leaf for both refuses per value an ``enabled`` that differs from the
  overlay's state on that interface." becomes "On a family whose overlay is switched off on its
  tunnel interface, that setting is the overlay's own (``SiteToSiteVpnConfig.enabled``): the
  tunnel's record reports it as its ``enabled``, and a write of an ``enabled`` that differs
  from what the device holds is refused per value, naming ``SiteToSiteVpn.set_vpn_config``."
- `InterfaceService`, changed (unreleased): "``enabled`` is its administrative state, which the
  interfaces it holds share." becomes "``enabled`` is the service's own administrative state."
- `RoutedInterfaces.set_interface_service_enabled`, changed (unreleased): "Write the
  administrative state of the service *service*, and so of its interfaces." becomes "Write the
  own administrative state of the service *service*." Removed (unreleased): "Switching a service
  off while its interfaces are enabled is allowed: both are readable."

**Mechanism**: defaulted field

`defaulted field` — `RoutedInterface.enabled`, the field of the accepted
reversible-writes P3, rung 3, unchanged in type and default. Every other changed text is
unreleased and edited in place: the `RoutedInterface` and `InterfaceService` docstrings, and the
sentences of `set_interface` and `set_interface_service_enabled` (members added by the accepted
reversible-writes P3, `extend`, unchanged in signature). No lower rung fits: *driver-only*
cannot remove contract sentences that oblige drivers to refuse. No higher rung: no member is
added.

**Placement**: **promote** — `testprotocols.models.switch_routing` (`RoutedInterface`,
`InterfaceService`), `testprotocols.routed_interfaces` (`set_interface`,
`set_interface_service_enabled`); the `[Unreleased]` changelog rows that state the removed
sentences are edited in place.

*Core threshold* (every trigger family and 5 of 8 router families): the interface's own switch is
held on 8 of 8 router families and 3 of 3 trigger families. Core.

**Affected**: `RoutedInterface`, `InterfaceService`, `RoutedInterfaces.set_interface`,
`set_interface_service_enabled`; composed by the managed router (8 families) and the managed
switch (7). The tunnel sentence is shared with `SiteToSiteVpn.set_vpn_config` (P4).

Reference drivers, by set:

| Set | Change | Families |
| --- | --- | --- |
| router (8) | stops folding the physical interface's switch-off into its units; lists a unit kept but not applied, with `enabled=False`; reads a switch-off statement kept but not applied as not set; drops the refusal over a disabled physical interface | 1 |
| router | drop the refusal of `enabled=True` while the service is down | 2 |
| router | none for `enabled` (each already reads and writes the own setting); on 1 of them the read raises over an interface holding an address row switched off, naming the row, where it listed the address as held, and a write that would change the row is refused per value | 5 |
| routing switch (7) | read and write the own setting (on 1, the write stops switching the interface on unasked; on 1, the read stops raising over a unit kept but not applied) | 4 |
| routing switch | refuse a write of `False` per value (no such setting; today accepted and not sent) | 1 |
| routing switch | none (1 reads and writes it; 1 refuses the capability) | 2 |

Released results that change (`list_interfaces` and `get_interface` are released; `enabled` is
not): on 1 router family a unit kept but not applied, left out today, is listed; on 1 routing-
switch family the read that raised over such a unit returns it. On 4 routing-switch families a
switched-off interface reads `enabled=False` where it read `True`; on 1 router family a unit
under a switched-off physical interface reads `True` where it read `False` (unreleased field in
both cases). The tunnel interfaces of the 5 router families keep their reading. On 1 router
family the read raises over an interface that holds an address row switched off, where it listed
the address as held; that family's driver is new in 0.14.0 with the managed router, so no
released driver's read newly raises.

`testoperations`: no operation reads `RoutedInterfaces`. Consumers: a test that relied on the
removed refusals switches the service or the physical interface itself; nothing else changes.

**Neutrality evidence**: the interface's own form, per family. "Not the interface's" lists a
switch held on another object; under this item it plays no part in the interface's read or
write.

| Family (set) | The interface's own form | Not the interface's | Source | Evidence |
| --- | --- | --- | --- | --- |
| IOS-XE (router) | `shutdown` / `no shutdown`, "changes its state from administratively down to administratively up"; the overlay's tunnel interface the same | the physical interface under a sub-interface | Cisco 8100 Series Secure Routers Software Configuration Guide, "Basic router configuration" [IOS XE 17]; IP Routing Configuration Guide [IOS XE 17.x], "Configuring Virtual Interfaces" | page-cited |
| Comware 7 (router) | `shutdown` / `undo shutdown` in the Ethernet interface and subinterface views, "Default: An Ethernet interface or subinterface is up."; VLAN, loopback and tunnel interfaces the same | `shutdown all-physical-interfaces`, device-wide | Ethernet Interface Command Reference, `shutdown`, `shutdown all-physical-interfaces`; tunnel interface: Tunneling Command Reference, `shutdown` | page-cited (tunnel: driver-cited) |
| VRP (router) | `shutdown (interface view)`, "disables an interface … By default, interfaces are enabled." | bridge group `shutdown` (a service); Eth-Trunk `shutdown` over its members | Command Reference, Interface Management §6.1.17; bridge group §7.11.23 | page-cited (bridge group: driver-cited) |
| OneOS6 (router) | `shutdown` / `no shutdown`; effect: "When an interface is administratively down, the device acts as if such an IP address is not known in the device" | a service of the family's own | Data Book §3.3.1 (form); Data Book, IP routing chapter (effect) | driver-cited (form); page-cited (effect) |
| Junos OS (router) | `disable` at the physical interface and at the unit, two objects; `deactivate` keeps a statement without applying it | — | CLI Reference, `disable (Interface)`; CLI User Guide, "Deactivating and Reactivating Statements and Identifiers" | page-cited |
| SR OS (router) | `admin-state {enable \| disable}` on `configure router … interface` (no default printed) and on a service's `interface` (default `enable`) | `configure service ies \| vprn … admin-state`, default `disable`: "The administrative state of the service is not reflected in the administrative state of the virtual router interface" | MD-CLI Command Reference 24.10.R1; 7750 SR Services Guide, IES `shutdown` (another release) | page-cited |
| FortiOS (router) | `status {up \| down}`, "Bring the interface up or shut the interface down." | — | FortiOS 7.2.0 CLI Reference, `config system interface` | page-cited |
| RouterOS (router) | `disabled` on each interface menu, "the entry is inactive but kept in the configuration; such entries are flagged with X" | an address row's own `disabled` (flag `X`); `/ip vrf` `disabled` | RouterOS Manual 7.26, CLI Reference; "address \| RouterOS Manual"; "vrf \| RouterOS Manual" | page-cited |
| Arista EOS (routing switch) | `shutdown (Interfaces)` | — | EOS User Manual, command index (the command page not collected) | driver-cited |
| Aruba AOS-CX (routing switch) | `admin` `up \| down`, "The administrative state of the Interface", default by type (`vlan`: `up`) | a diagnostics `admin` that "overrides the user-configured state" | AOS-CX REST API 10.15, `/system/interfaces/{Interface.name}` | page-cited |
| Catalyst 9300 IOS-XE (routing switch) | as IOS-XE | as IOS-XE | as IOS-XE | same operating system |
| FortiSwitch (routing switch) | `status {down \| up}`, "Start or stop the interface", default "up(down for VLANs)" | the physical interface: "If you stop a physical interface, associated virtual interfaces such as VLAN interfaces will also stop" | FortiSwitchOS 7.6.7 CLI Reference, `config system interface` | page-cited |
| Junos OS on EX (routing switch) | as Junos OS | as Junos OS | as Junos OS | same operating system |
| Meraki MS (routing switch) | — (complete PUT body of a layer-3 interface; a routed port's state is its switch port's) | — | Dashboard API v1 (OpenAPI specification 1.77.0), `/devices/{serial}/switch/routing/interfaces/{interfaceId}` | page-cited |
| UniFi (routing switch) | capability refused | — | the family's driver | driver-cited |

Every form with a switch keeps the interface in the configuration and takes it out of use by
the interface's own setting: one meaning. The overlay's tunnel interface, on IOS-XE, Comware 7,
VRP, OneOS6 and Junos OS, carries the overlay's switch (P4).

Corpus impact: 13 of 15 reviewed families document the form (9 page-cited, 2 same operating
system, 2 driver-cited, the effect page-cited on 1 of these); 1 holds none; 1 refuses the
capability. Router set 8 of 8, 3 of 3 trigger families: core threshold met.

`Out of this item:` a field for an address row's own switch (1 family; a row held switched off
makes the read raise and a write that would change it is refused, rule (f)); a device-wide
switch-off of every physical interface (1 family, plugin-local); a diagnostics override of the
configured state (1 family, plugin-local); an instance whose switch-off moves its interfaces
elsewhere (1 family; a question of instance membership, not of state). The item states nothing
about what a service, a physical interface or an instance does to the interfaces in it, and
does not change the `remove_interface` text on objects that name an interface.

`Question 8 (every write verifiable):` `set_interface` writes `enabled`; `get_interface` and
`list_interfaces` read it back. `set_interface_service_enabled` writes a service's state;
`list_interface_services` reads it back. The tunnel interface's setting is written by
`SiteToSiteVpn.set_vpn_config` and read back by `get_vpn_config` and by `get_interface`.

### P4 — capability protocol `SiteToSiteVpn`: the overlay's own state and `VpnRole.DISABLED`

**Item**: `P4` — capability protocol (`SiteToSiteVpn`, released; models `SiteToSiteVpnConfig`,
`VpnRole`, `VpnHub`, `VpnSubnet`, `VpnPeerStatus`, in `testprotocols.models.sdwan_appliance`).

**Need**: the overlay participation has no state of its own in the record, and four reads of
this capability mix its state, or another object's, into other values.

*The overlay's own on/off.* `VpnRole` (released) reads "Role a device plays in the site-to-site
VPN overlay." and does not define `DISABLED`. Of the 13 families that implement `SiteToSiteVpn`
(8 router, 5 SD-WAN appliance; 1 router family refuses the role model), 9 read a device that
holds no overlay participation as `DISABLED`, and 7 read a participation held switched off as
`DISABLED` too (2 of these raise where the overlay's tunnels are in different states). On 5 of
the 7 the role and the hub entries of a switched-off participation are not reported; on 1 a
write of that read back removes the held hub entries, and on 2 a role write is refused to
protect statements no read reports. A test cannot switch the overlay off and on again and check
that the role and the hubs come back, and cannot tell "no overlay" from "overlay switched off".

*One setting, two members.* `set_vpn_config`, unreleased: "The administrative state of the
overlay's tunnel is this write's: on a family where the tunnel is also a routed interface,
``RoutedInterfaces.set_interface`` refuses an ``enabled`` that differs from it." It names the
owner of the setting but gives it no field: the state is written only by choosing a role.

*Local subnets.* `set_vpn_config`, unreleased: "A static route the device holds switched off
(``StaticRoute.enabled`` is ``False``) is not such a prefix: the device does not route it." The
set of local subnets then depends on another object's state: a test that switches a route off
sees its subnet vanish, a write naming the subnet is refused per value, and the advertisement
entry stays on the device, unreported. Of the 3 router families that derive subnets from routes
and interfaces, 1 drops such a prefix today. On 1 family an advertisement object held switched
off reads `advertise=False`, the value for "none held", and a write of `True` adds a second
object beside it.

*The default route.* `VpnHub` (released): "``use_default_route`` points the spoke's default route
into the overlay via this hub." On 3 families (2 router, 1 appliance) a default-route entry held
switched off reads `False`, the value for "no entry".

*Peers.* `VpnPeerStatus.state` (released) is what the device prints for a session. For a
session of a switched-off participation, 4 families read `UNREACHABLE`, 1 reads `UNKNOWN`, and
the others print no word apart from the operational one. Nothing says that the administrative
fact is not a peer state.

*What was checked.* `RoutedInterface.enabled` reads the tunnel interface's setting on 5 router
families but cannot write it, and has nothing on the others. `StaticRoutes.list_static_routes`
does not list the overlay's default route ("The overlay's default route (``SiteToSiteVpn``) is
not listed"), so its state has no other reader. `Bgp` and `Ospf` show the precedent for "no
process": `get_bgp_config()` returns `None` (reversible writes P7).

**Proposed design**:

```python
class VpnRole(StrEnum):
    DISABLED = "disabled"  # deprecated: no participation is None; switched off is enabled=False
    HUB = "hub"
    SPOKE = "spoke"


@dataclass
class VpnHub:
    name: str
    use_default_route: bool = False
    default_route_enabled: bool = field(default=True, kw_only=True)  # the entry's own state


@dataclass
class SiteToSiteVpnConfig:
    role: VpnRole
    enabled: bool = field(default=True, kw_only=True)  # the participation's own state
    hubs: list[VpnHub] = field(default_factory=list[VpnHub])
    subnets: list[VpnSubnet] = field(default_factory=list[VpnSubnet])


class SiteToSiteVpn(Protocol):
    def set_vpn_config(self, config: SiteToSiteVpnConfig | None) -> None: ...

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
    ) -> SiteToSiteVpnConfig | None: ...
```

Both new fields are keyword-only, so every released positional construction
(`SiteToSiteVpnConfig(role, hubs, subnets)`, `VpnHub(name, use_default_route)`) stays valid.

*`SiteToSiteVpnConfig.enabled`.* The overlay participation's own administrative state. `False`:
the device holds the participation (its role and its hub entries) switched off by a setting of
its own; `True` otherwise, also on a family with no such setting. The role and the hubs are read
whatever `enabled` holds, and a write of `enabled` changes neither. Where the family switches
the overlay off on its tunnel interface, the setting is that interface's administrative leaf
and is owned here: `RoutedInterfaces` reports it on the tunnel's record and refuses a write that
differs (P3). Where the overlay rides several tunnel interfaces, `enabled` is their common
state; a device holding them in different states makes the read fail with the no-acknowledgement
error, naming them ("Ambiguous object": the record holds one value), and a write sets every one.
A family without the setting reads `True` and refuses `False` per value before anything is sent.
The record has no key (one per device).

*No participation.* In the current form, `get_vpn_config(form="current")` returns `None` where
the device holds no overlay participation, and `set_vpn_config(None)` removes it. Its reach, as
"Undo" asks of a removal: it takes away the role, the hub entries, and what a write of this
member put inside the participation. It is refused per value while the participation holds
settings that neither this capability's read nor another member's read reports, naming them,
as the removals of the reversible-writes proposal are. A family on which a device always holds
a role refuses `None` per value. Writing back `None` where none is held sends nothing.

*`VpnRole.DISABLED`, the deprecation path.* Rung 5, *deprecate*, by the opt-in selector the
placement ladder prescribes for values coming out (`role` is a field tests read), with
`get_vpn_exclusions` as the precedent. During the period:

| The device holds | `get_vpn_config()`, `form="legacy"` (default) | `form="current"` |
| --- | --- | --- |
| no participation | `role=DISABLED`, `enabled=True`, `hubs=[]`, `subnets=[]` | `None` |
| a participation, switched on | the held role, `enabled=True`, hubs, subnets | the same |
| a participation switched off by its own setting | `role=DISABLED`, `enabled=False`, the held hubs, subnets | the held role, `enabled=False`, the held hubs, subnets |

The legacy form keeps the 0.13.0 reading of `role` on every family. The current form never
returns `DISABLED`. In a write, `role=DISABLED` keeps the 0.13.0 request of the family, which
the driver's docstring states with its source: on a family that holds the overlay's switch it
sends that switch's off form; on the others it removes the participation, as `None` does.
`enabled` does not change what `DISABLED` requests, save that `enabled=False` is refused per
value on a family without the switch. So `set(get())` in the
legacy form sends nothing in every row above. A driver not yet updated returns the legacy form
and refuses `"current"` per value (`NotSupportedError`, naming the migration). At the end of
the period the default moves to `"current"` and `DISABLED` is removed from `VpnRole`; the
selector is removed after a second period.

*Local subnets.* The read lists the prefix of every source the family takes local subnets from,
whatever the source's own state. `VpnSubnet.advertise` is the subnet's own advertisement setting
as configured: `True` where the device holds an advertisement for the subnet (an admitting
entry, a policy, a set flag), `False` where it holds none. It is not whether the prefix is being
advertised now. On 1 family an advertisement object has a switch of its own, and `advertise` is
a plain value with no state field (rule (f)): an advertisement object held switched off is one
the record cannot state, so `get_vpn_config` raises naming it ("Ambiguous object"), and a
`set_vpn_config` that would change it (an `advertise` of either value for that subnet) is
refused per value, naming it. An advertisement kept in the configuration and not applied, on
the family that can keep a statement so, reads as none held (`False`): the device itself treats
it as absent from its active configuration (rule (e)).

*`VpnHub.use_default_route` and `default_route_enabled`.* `use_default_route` is `True` where the
device holds the entry that points the spoke's default route into the overlay via this hub,
whatever that entry's own state. `default_route_enabled` is that entry's own administrative
state: `False` where the device holds it switched off by its own setting, `True` otherwise, also
on a family whose entry has no such setting and whenever `use_default_route` is `False`. A
request with `use_default_route=False` and `default_route_enabled=False` is malformed
(`ValueError`) on every family. A family whose entry cannot be switched off refuses `False` per
value. The hub's key (`name`) is unchanged.

*Peers.* `VpnPeerStatus.state` stays the session's operational state: no member is added to
`VpnPeerState`. That a participation is switched off is `SiteToSiteVpnConfig.enabled`, never a
peer state.

*Docstring sentences.*

- `VpnRole`, added: "Deprecated: ``DISABLED``. A device with no overlay participation is read as
  ``None`` by ``SiteToSiteVpn.get_vpn_config(form="current")``; a participation switched off
  is ``SiteToSiteVpnConfig.enabled`` ``False`` with its role. Removal not before the first
  release 6 months after the release that deprecates it."
- `SiteToSiteVpnConfig`, added after the `hubs` and `subnets` paragraph: "``enabled`` is the
  overlay participation's own administrative state. ``False`` means the device holds the
  participation switched off by a setting of its own; ``True`` otherwise, also on a family with
  no such setting. The role and the hubs are reported whatever ``enabled`` holds. Where the
  family switches the overlay off on its tunnel interface, the setting is that interface's and
  is written only here (``RoutedInterfaces`` reports it on the tunnel's record); where the
  overlay rides several tunnel interfaces held in different states, the read fails with the
  no-acknowledgement error, naming them. A family without the setting refuses ``False`` per
  value."
- `SiteToSiteVpn.set_vpn_config`, changed (unreleased): "The administrative state of the
  overlay's tunnel is this write's: on a family where the tunnel is also a routed interface,
  ``RoutedInterfaces.set_interface`` refuses an ``enabled`` that differs from it." becomes "The
  participation's own administrative state is ``config.enabled``; on a family that switches the
  overlay off on its tunnel interface it is that interface's setting, which
  ``RoutedInterfaces.set_interface`` does not write." Removed (unreleased): "A static route the
  device holds switched off (``StaticRoute.enabled`` is ``False``) is not such a prefix: the
  device does not route it." Added after "never a subset the driver picks, so the set is the
  same on every driver of the family.": "A source's own state plays no part: a static route or
  an interface switched off is a source like any other." Added: "``None`` removes the overlay
  participation (``get_vpn_config``, the current form): the role, the hub entries, and what a
  write of this member put inside the participation. It is refused per value while the
  participation holds settings that neither this capability's read nor another member's read
  reports, naming them. A family on which a device always holds a role refuses it per value."
  Added, for the period, the `DISABLED` write rule above.
- `SiteToSiteVpn.get_vpn_config`: the *form* paragraph on the pattern of `get_vpn_exclusions`,
  the table above in words, and "Deprecated: ``form="legacy"`` as the default; pass
  ``form="current"``."
- `VpnSubnet`, changed (unreleased): "``advertise=False`` is "not advertised" on every family"
  becomes "``advertise`` is the subnet's advertisement setting as configured: ``True`` where the
  device holds an advertisement for the subnet, ``False`` where it holds none, on every family.
  It is not whether the prefix is being advertised now. On a family whose advertisement object
  has a switch of its own, an object held switched off cannot be stated by ``advertise``: the
  read raises naming it ("Ambiguous object"), and a write that would change it is refused per
  value. On a family that keeps a statement in its configuration without applying it, an
  advertisement so held reads as none held: the device itself treats such a statement as absent
  from its active configuration."
- `VpnHub`, changed (released): "``use_default_route`` points the spoke's default route into the
  overlay via this hub." becomes "``use_default_route`` is ``True`` where the device holds the
  entry that points the spoke's default route into the overlay via this hub, whatever that
  entry's own state, which is ``default_route_enabled``." Added: the `default_route_enabled`
  paragraph above, and "With ``use_default_route`` ``False``, ``default_route_enabled`` is
  ``True``: no entry is held, so none is held switched off ("Own state")."
- `VpnPeerStatus`, added after "``state`` is the state the device prints for this session.":
  "It is operational only: that the overlay participation is switched off is
  ``SiteToSiteVpnConfig.enabled``, never a ``state``."

Choices of the author:

- The overlay's switch held on a tunnel interface is owned by `SiteToSiteVpn`, `RoutedInterfaces`
  reporting it. The alternative, `RoutedInterfaces` as owner: the overlay's `enabled` would be
  held on 2 families instead of 7, and a released caller that switched the overlay off with
  `DISABLED` and on with a role would find, after the period, that the role write no longer
  brings it up, with no form to opt into first.
- Several tunnels in different states make the read raise. The alternative, `False` where any
  (or every) tunnel is off: one value standing for objects in different states.
- "No participation" is a `None` record in the current form. The alternative, a `VpnRole.NONE`
  member: an enum sentinel for absence, against question 9 and the precedent of
  `get_bgp_config`.
- The opt-in selector carries only `role` and `None`. The alternative, flipping the reading at
  the release: a released caller that tests `role is DISABLED` to see the overlay off reads the
  held role instead, on 7 families, with nothing reported.
- During the period `enabled` does not change what `role=DISABLED` requests. The alternative,
  refusing `DISABLED` with `enabled=True`: every released construction of `DISABLED` would be
  refused.
- `use_default_route` reads `True` for a held entry switched off at once, without a period, as
  `SiteToSiteVpnConfig.hubs` changed at once in reversible writes P9 (the released text gave the
  case no meaning). The alternative, carrying it under the selector: a write of `False` cannot
  tell a legacy caller ("leave it") from a current one ("remove it"), so a legacy round trip
  would remove a held entry.
- The default-route entry's state is a second field. The alternative, retyping
  `use_default_route` to an enum of three values: a rename-then-reclaim of a released field for
  3 families.
- An advertisement object held switched off makes the read raise (rule (f), the maintainer's
  decision of 2026-12-22). The alternatives: `True`, which reports a held-off object with the
  value of one in use; `False`, one value for "none held" and "held switched off", and a write
  of `True` that adds a second object.

**Mechanism**: deprecate

Per symbol:


- `SiteToSiteVpnConfig.enabled`: `defaulted field` (rung 3). No lower rung fits: no field states
  the participation's state, and `VpnRole` is a released enum whose values a driver cannot
  reinterpret.
- `VpnHub.default_route_enabled`: `defaulted field` (rung 3), for the same reason; no other
  member lists the entry.
- `VpnRole.DISABLED`: `deprecate` — a value coming out, so the opt-in selector on
  `get_vpn_config`; going in, the enum keeps it for the period; then `remove`. A register row in
  `DEPRECATIONS.md` and a *Deprecated* changelog row.
- `SiteToSiteVpn.get_vpn_config`: `deprecate` — the selector *form* (two overloads, the legacy
  one marked); *Breaking for driver authors*: every implementer adds *form* and both overloads,
  or returns the legacy form and refuses `"current"` per value.
- `SiteToSiteVpn.set_vpn_config`: `extend` — the parameter widens to `SiteToSiteVpnConfig |
  None`; *Breaking for driver authors*: implement `None`, or refuse it per value
  (`NotSupportedError("no overlay participation")`).
- `VpnHub.use_default_route`, `VpnSubnet.advertise`: `reuse` — the released fields keep their
  types; their docstrings state the configured setting, effective at once (above).
- `VpnPeerStatus.state`: `reuse` — one sentence; no type changes.
- The subnet sentences and the tunnel sentence of `set_vpn_config`, and the `VpnSubnet`
  paragraph: unreleased; edited in place.

**Placement**: **promote** — `testprotocols.models.sdwan_appliance`,
`testprotocols.site_to_site_vpn`; `DEPRECATIONS.md`; a dated delta in
`docs/architecture/site-to-site-vpn-protocol-design.md` that reverses its 2026-12-17 delta (the
switched-off static route), on the core of this proposal (P1).

*Core threshold* (every trigger family and 5 of 8 router families): the overlay's switch is held
on 6 of 8 router families and 3 of 3 trigger families: core; on 1 of 5 appliance families, 1 not
established. The default-route entry's switch is held on 2 of 8 router families (0 of 3 trigger
families) and 1 of 5 appliance families: below; read on every family, `False` a documented
per-value refusal (the placement of the accepted static-route P2, note N3).

**Affected**: `SiteToSiteVpnConfig`, `VpnRole`, `VpnHub`, `VpnSubnet`, `VpnPeerStatus`,
`SiteToSiteVpn.set_vpn_config`, `get_vpn_config`; composed by the managed router (8 families)
and the SD-WAN appliance (5). `RoutedInterfaces.set_interface` carries the matching tunnel
sentence (P3).

Reference drivers, by set:

| Change | Router (8) | Appliance (5) |
| --- | --- | --- |
| read and write `enabled` | 6 | 1 |
| read `True`, refuse `False` per value | 1 | 3, and 1 until its form is established |
| refuse the role model (unchanged) | 1 | 0 |
| add *form*; the current form returns `None` for no participation; implement `None` with its stated reach (refused per value while the participation holds settings no read reports, naming them), or refuse it | 7 | 5 |
| report the role and hubs of a switched-off participation (today hidden) | 4 | 1 |
| drop a role-write refusal that protected unreported statements | 2 | 0 |
| stop removing held hub entries on a round trip of a switched-off participation | 1 | 0 |
| list a switched-off static route's prefix among the subnets | 1 | 0 |
| raise over an advertisement object held switched off, naming it; refuse per value a write that would change it | 1 | 0 |
| read a default-route entry held switched off as `use_default_route=True`, `default_route_enabled=False`; write the state | 2 | 1 |

Released results that change: on 3 families a hub whose default-route entry is held switched off
reads `use_default_route=True` where it read `False`. On 1 router family the read raises over a
subnet whose advertisement object is held switched off, naming it, where it read
`advertise=False`; that family's driver is new in 0.14.0 with the managed router, so no released
driver's read newly raises. `role` in the legacy form does not change. On 1 router family, the
operating system that keeps a statement without applying it, a statement of the participation
held so reads by P1's position.

`testoperations`: `homing._set_advertise`, `homing.set_subnet_advertised` and
`homing.verify_home` call `get_vpn_config()` (the legacy overload, which type checkers then
report) and rebuild `SiteToSiteVpnConfig(role=…, hubs=…, subnets=…)`. They change: call
`form="current"` and fall back to the legacy form where a driver refuses it ("Operations honour
the period"); read `None` as "no local subnet" (a withdrawal writes nothing; an advertisement is
refused per value, naming the absent participation); rebuild with `dataclasses.replace`, so that
`enabled` passes through. A *Changed* changelog row each. During the period a rebuilt legacy
record is safe (`DISABLED` keeps its request); a current record rebuilt without `enabled` would
switch a switched-off participation on.

Consumers: a test that reads `role is DISABLED` opts into `form="current"` and reads `None` or
`enabled`; a test that rebuilds the record passes `enabled` through; a test that read
`use_default_route` as "in use" reads `default_route_enabled` too, on the 3 families.

**Neutrality evidence**: per family, the participation's own switch, what "no participation"
is, the default-route entry's switch and the advertisement object's switch. "—" means none.

| Family (set) | The participation's own switch | No participation | Default-route entry | Advertisement object | Source | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| IOS-XE (router) | the overlay tunnel interface's `shutdown`; the role and hub lines stay on the shut tunnel | no tunnel with an NHRP network id | — | prefix-list entry; no switch (`seq`, `permit`, `deny`, `ge`, `le`) | Cisco 8100 Series Secure Routers Software Configuration Guide, "Basic router configuration" [IOS XE 17]; IP Routing: Protocol-Independent Command Reference, `ip prefix-list` | page-cited |
| OneOS6 (router) | the overlay tunnel's `shutdown` | no multipoint NHRP tunnel | — | prefix list; no switch | Data Book §3.3.1; Data Book §8.8.1 | driver-cited |
| Comware 7 (router) | the overlay tunnel's `shutdown` | no overlay tunnel | — | subnet part refused | Tunneling Command Reference, `shutdown` | driver-cited |
| VRP (router) | the overlay tunnel's `shutdown`, "disables an interface" | no overlay tunnel | — | subnet part refused | Command Reference, Interface Management §6.1.17 | page-cited |
| Junos OS (router) | the overlay tunnel unit's `disable`, "treated as though it is down or administratively disabled"; ADVPN `partner disable` is a role variant, not the switch | no IKE gateway for the overlay | — | subnet part refused | CLI User Guide, "Deactivating and Reactivating Statements and Identifiers"; CLI Reference, `advpn` | page-cited |
| SR OS (router) | role model refused | — | — | — | the family's driver | driver-cited |
| FortiOS (router) | — (the role is the ADVPN setting of phase 1) | phase 1 without an ADVPN role, or none | static route `set status {enable \| disable}`, "Enable/disable this static route." | subnet part refused | FortiOS 7.2.0 CLI Reference, `config router static`; phase 1: the family's driver | page-cited (route); driver-cited (role) |
| RouterOS (router) | IPsec peer `disabled`, "Whether an item is disabled." | no overlay peer | IPsec policy toward `0.0.0.0/0`, `disabled` | IPsec policy, `disabled`, "Whether the item is disabled." | "peer \| RouterOS Manual"; "policy \| RouterOS Manual" | page-cited |
| Meraki MX (appliance) | not established: `mode` "Can be one of 'none', 'spoke' or 'hub'" is the role; whether `none` keeps the hubs and subnets is not stated | `mode` `none` | `useDefaultRoute`, a flag; no separate switch | `useVpn` per subnet row, a flag | Dashboard API v1 (OpenAPI specification 1.77.0), `/networks/{networkId}/appliance/vpn/siteToSiteVpn` | page-cited; switch not established |
| VeloCloud (appliance) | `vpn.enabled`; the hubs stay held | not a hub and `vpn.enabled` false with no hubs | backhaul designation, a flag | `advertise`, a flag | the published API model (field names unverified) | driver-cited |
| FortiGate (appliance) | — | no overlay tunnel | as FortiOS, `status` | phase-2 selector; switch not established | FortiOS 7.2.0 CLI Reference | same operating system (route); driver-cited (rest) |
| Catalyst SD-WAN (appliance) | — (a site is in a spoke group or a hub) | in no spoke group and not a hub | backhaul list, a flag | OMP advertised network; switch not established | the family's driver | driver-cited |
| Prisma SD-WAN (appliance) | — ("a site is a hub or a spoke") | none: refused | — | scope `GLOBAL`, a setting | the family's driver | driver-cited |

Peers: no cited page of any family states what its peer read prints for a session of a
switched-off participation (not established on every family); the drivers read `UNREACHABLE` on
Comware 7, OneOS6, RouterOS and VRP ("the device publishes no separate down word") and `UNKNOWN`
on FortiOS.

Corpus impact: the participation's own switch, 7 of 13 reviewed families (4 page-cited, 3
driver-cited), 4 without, 1 not established, 1 refusing the role model; router 6 of 8 with 3 of
3 trigger families, core threshold met. The default-route entry's switch, 3 of 13 (2 page-cited,
1 same operating system), core threshold not met. "No participation" is a state a device can
hold on 11 of 13 (1 family refuses it, 1 refuses the role model).

`Out of this item:` a field for an advertisement object's own switch (1 family; an object held
switched off makes the read raise and a write that would change it is refused, rule (f)); the
state of an IKE gateway held but not applied (1 operating system, plugin-local). The item
states nothing about what switching the overlay off does to sessions, learned routes or the
tunnel's source interface, nor about a static route's or interface's state beyond "plays no
part".

`Question 8 (every write verifiable):` `set_vpn_config` writes `enabled`, the role, the hubs with
`use_default_route` and `default_route_enabled`, and the subnets' `advertise`;
`get_vpn_config(form="current")` reads each back, `None` included; during the period the legacy
form reads back a write of `DISABLED`.

### P5 — model `VlanConfig` and capability protocol `ApplianceVlans`: the VLAN's own state

**Item**: `P5` — model (`VlanConfig`, in `testprotocols.models.sdwan_appliance`) and capability
protocol (`ApplianceVlans`, the docstring of `list_vlans`).

**Need**: a LAN VLAN can be held in the configuration switched off, and `VlanConfig` cannot state
it. `VlanConfig` (released) reads "A LAN VLAN and its DHCP configuration." and has no state
field; `ApplianceVlans.list_vlans` (released) reads "Return every configured LAN VLAN." Of the 5
SD-WAN appliance families, 2 hold a VLAN switched off: on 1 the read leaves such a VLAN out,
`get_vlan` raises `KeyError` for a VLAN the device holds, and `set_vlan` of its id is refused; on
the other the read reports it as on, and `set_vlan` leaves its state as found, unreported. A test
cannot switch a LAN segment off and on again for an isolation or failover step, and on those 2
families a read either hides a held VLAN or misstates it.

*What was checked.* `VlanConfig.dhcp_mode` is the VLAN's DHCP setting, another concern (P14).
`VlanConfig.interface` names the parent interface, whose state is that interface's own and plays
no part here. No member of the appliance archetype reads or writes a VLAN's state.
`RoutedInterface.enabled` is the same form for another object, on the router and switch sets
only.

**Proposed design**:

```python
@dataclass
class VlanConfig:
    vlan_id: int
    name: str
    subnet: str
    appliance_ip: str
    dhcp_mode: DhcpMode = DhcpMode.SERVER
    dhcp_lease_seconds: int = 86400
    dns_servers: list[str] = field(default_factory=list[str])
    dhcp_options: list[DhcpOption] = field(default_factory=list[DhcpOption])
    reservations: list[DhcpReservation] = field(default_factory=list[DhcpReservation])
    reserved_ranges: list[ReservedRange] = field(default_factory=list[ReservedRange])
    relay_targets: list[str] = field(default_factory=list[str])
    interface: str | None = None
    enabled: bool = field(default=True, kw_only=True)  # the VLAN's own state; False = held off
```

Keyword-only, after `interface`, so every released positional construction stays valid.

*Meaning.* `enabled` is the VLAN's own administrative state, as configured: the state of the
device object the family holds for the VLAN (its VLAN interface or sub-interface). `False`: the
device holds the VLAN in its configuration switched off by a setting of the VLAN itself. `True`
otherwise, also on a family with no such setting. It is not whether the segment is up. The key
is unchanged (`vlan_id`); state is never part of it.

*Reads.* `list_vlans` reports every VLAN the device holds, a VLAN switched off included, and
`get_vlan` returns it. A VLAN is never left out for its state.

*Writes.* `set_vlan` writes `enabled` with the record: `False` creates the VLAN switched off or
switches a held one off; `True` creates it switched on or switches a held one on. Writing back
what was read sends nothing. A family without the setting refuses `False` per value
(`NotSupportedError`) before anything is sent; a family whose form is not established reads
`True` and refuses `False` per value until it is. `delete_vlan` removes a switched-off VLAN like
any other.

*Not this field.* The VLAN's DHCP state is P14. A switch that holds every VLAN of the network at
once (1 family) and the state of the VLAN's parent interface are other objects and play no part.

Choices of the author:

- The field is keyword-only, after `interface`. The alternative, a positional field: a further
  positional slot on a released record that grows by defaulted fields.
- The family whose form is not established reads `True` and refuses `False`, as `StaticRoute`
  does on the same family. The alternative, refusing the read: `list_vlans` would fail on that
  family for every VLAN.

*Docstring sentences.*

- `VlanConfig`, added after the `interface` paragraph: "``enabled`` is the VLAN's own
  administrative state. ``False`` means the device holds the VLAN in its configuration switched
  off by a setting of the VLAN itself; ``True`` otherwise, also on a family with no such
  setting. It is not whether the segment is up. A family without the setting refuses ``False``
  per value."
- `ApplianceVlans.list_vlans`, added (released member, new sentence): "A VLAN held switched off
  is reported, with ``VlanConfig.enabled`` ``False``; no VLAN is left out for its state."
- `ApplianceVlans.set_vlan`: no sentence changes; `enabled` is a parameter the record holds.

**Mechanism**: defaulted field

`defaulted field` — rung 3. No lower rung fits: *driver-only* cannot report a state
the record has no field for, and a driver that leaves the VLAN out or reads it as on is the
defect above; *reuse*: no field or member states it. No higher rung: `ApplianceVlans` gains no
member. It breaks no released caller (keyword-only, defaulted to what every existing
construction means) and no released driver: a driver that does not write the state refuses
`False` per value, the migration line of the *Added* row.

**Placement**: **promote** — `testprotocols.models.sdwan_appliance` (`VlanConfig`),
`testprotocols.appliance_vlans` (`list_vlans`).

*Core threshold.* `ApplianceVlans` is composed by the SD-WAN appliance only. The switched-off VLAN
is held on 2 of 5 appliance families: below a majority. The placement is the one the accepted
static-route P2 recorded (note N3 of its review): a defaulted field read on every family, `False`
a documented per-value refusal where the family cannot hold it.

**Affected**: `VlanConfig`, `ApplianceVlans.list_vlans`, `get_vlan`, `set_vlan`; composed by the
SD-WAN appliance (5 families). No router, switch or CPE gateway driver implements the capability.

Reference drivers (SD-WAN appliance, 5):

| Change | Families |
| --- | --- |
| left out → reported, `get_vlan` stops raising `KeyError`, `set_vlan` of its id stops being refused; read and write the state | 1 |
| read as on → read and write the state | 1 |
| read `True`, refuse `False` per value (no such setting) | 2 |
| read `True`, refuse `False` per value until the form is established | 1 |

Released results that change (`list_vlans` and `get_vlan` are released): on 1 family a VLAN
switched off, left out today, is listed, and `get_vlan` returns it instead of raising
`KeyError`. That is the released "every configured LAN VLAN".

`testoperations`: `homing.verify_home` reads `get_vlan`; on that 1 family a switched-off VLAN now
reads `vlan_defined` true where the subnet and the gateway match: it is defined. `home_client`
and `realize` write the caller's `VlanConfig`; a record built without `enabled` states the VLAN
switched on. No code change. Consumers: nothing to change.

**Neutrality evidence**: the VLAN's own form, per family.

| Family | Device object of the VLAN | The VLAN's own form | Not the VLAN's | Source | Evidence |
| --- | --- | --- | --- | --- | --- |
| Catalyst SD-WAN | a service-VPN Ethernet sub-interface | "Shutdown \| Enable or disable the interface." | the DHCP server, a separate configuration object (P14) | Configuration Groups guide (20.15 and later), "Service profile", Ethernet Interface | same product, another release |
| FortiGate | a VLAN interface on a parent | `status {up \| down}`, "Bring the interface up or shut the interface down." | the DHCP server entry's own `status` (P14) | FortiOS 7.2.0 CLI Reference, `config system interface` | same operating system |
| Meraki MX | a network VLAN object | — (complete PUT body of `/appliance/vlans/{vlanId}`: no state) | `vlansEnabled`, "Boolean indicating whether to enable (true) or disable (false) VLANs for the network", for every VLAN at once | Dashboard API v1 (OpenAPI specification 1.77.0) | page-cited |
| Prisma SD-WAN | a site LAN network | — (complete schema `LANNetworkScreenV3N3`) | — | the published API schema | page-cited |
| VeloCloud | a LAN network of the edge's settings | not established (no schema collected) | — | — | not established |

On both families with the form the VLAN's object stays in the configuration and its own setting
takes it out of use: one meaning.

Corpus impact: 2 of 5 reviewed families document the form (1 same product on another release, 1
same operating system); 2 hold none (page-cited); 1 not established. Majority not met; the field
is read on every family and `False` is a documented per-value refusal on the 3 without it.

`Out of this item:` a network-wide switch for every VLAN at once (1 family, plugin-local); the
VLAN's DHCP state (P14). The item states nothing about what a switched-off VLAN does to its DHCP
server, its leases, its subnet in the overlay or the static routes through it.

`Question 8 (every write verifiable):` `set_vlan` writes `enabled`; `get_vlan` and `list_vlans`
read it back.

### P6 — capability protocol `Bgp`: the neighbour's own state

**Item**: `P6` — capability protocol (`Bgp`, released; models `BgpNeighbor`, released, and
`BgpPeerStatus`, `AdminStopBasis`, in `testprotocols.models.sdwan_appliance`).

**Need**: a BGP neighbour has two switches of its own, and the families document them as
independent. The first stops the neighbour's session by configuration and keeps the neighbour
and its settings. The second holds the neighbour not activated for the IPv4 unicast address
family, while its session may run for other families; one family's reference says of it "This
command is not the same as the neighbor shutdown command". `BgpNeighbor` holds `peer_ip` and
`remote_as` only, so `Bgp.get_bgp_config` can state neither.

Of the 18 reviewed families that implement `Bgp` (8 router families, the 5 routing-switch
families that implement it, 5 SD-WAN appliance families), with a neighbour whose session is
stopped by its own setting: 12 list it as an ordinary neighbour, 3 leave it out, 1 raises; 1
cannot hold such a neighbour; on 1 the form is not established. Of the 10 families that hold the
second switch, none reports it: 1 leaves such a neighbour out, and the others list it as an
ordinary neighbour or do not read the activation. A test cannot see that a neighbour is held
stopped, and cannot stop one for a failover step and start it again.

*What was checked.*

- `BgpNeighbor` (`models/sdwan_appliance.py`): "A configured BGP neighbor (minimal —
  timers/auth/multihop grow on evidence)." No field states either switch.
- `BgpConfig.enabled`: "``enabled=False`` is a process held and switched off". That is the
  process, another object; it states nothing about one neighbour.
- `BgpPeerStatus.admin_stopped`: "``True`` where the family reports the session stopped by
  configuration (the neighbour shut down)". It is read only, so no test can stop a neighbour
  through it, and it is `None` where the family publishes nothing. It is filled "from what the
  family publishes for the session (a state word, a flag, the neighbour's shutdown setting)": a
  configured setting in an operational record, which the core of this proposal rules out.
- `BgpWhiteBox.reset_session`: "Hard-reset the BGP session … The session drops and
  re-establishes". A lever: it leaves no state held.
- `Bgp.get_bgp_neighbors`: "Return the operational status of every configured neighbor." The
  session's observed state, not the neighbour's setting.

**Proposed design**:

```python
@dataclass
class BgpNeighbor:
    peer_ip: str
    remote_as: int
    enabled: bool = field(default=True, kw_only=True)  # own session switch; False = held stopped
    ipv4_unicast: bool = field(default=True, kw_only=True)  # False = held not activated
```

Both fields are keyword-only (rule (g)), defaulted, and come last, so every released positional
construction (`BgpNeighbor(peer_ip, remote_as)`) stays valid and the two booleans cannot be
swapped by position. Neither is part of what identifies the neighbour (`peer_ip`).

*Two fields, not an enum.* The families document the two switches as independent, so all four
combinations exist: running and activated, stopped and activated, running and not activated,
stopped and not activated. An enum would give each combination a value of its own. Two fields
type the two switches the documentation shows.

*`enabled`.* The neighbour's own administrative session switch, as configured. `False` means one
thing: the device holds the neighbour in its configuration with its session stopped by the
neighbour's own setting. `True` otherwise. That includes a family whose neighbour has no such
setting, where `True` is a true statement. It does not state whether the session is
established, which is `get_bgp_neighbors`.

*`ipv4_unicast`.* Whether the neighbour is activated for the IPv4 unicast address family as the
device holds it. `False` means one thing: the device holds the neighbour not activated for IPv4
unicast. That is either by the neighbour's own statement, or because the family does not activate
a neighbour that holds none. `True` otherwise, including on a family with no such setting.
IPv4 unicast is the family in which every reference driver reads and writes the record; the
field names it so that its meaning stays one on a device that also runs other address families.

*Not mapped to either field.*

- A stop or an activation held on a peer group or template, or on the process: another object's
  setting. It plays no part in the neighbour's fields, and this item does not change how a
  member of a group is read.
- A graceful-shutdown setting, under which the family documents that the session stays up for a
  time or for good while its routes are made less preferred. That is a setting of its own and
  not `enabled=False`; a neighbour holding one keeps the treatment the contract gives a setting
  the record does not report, as today.
- A session that is down for any other reason: that is operational, and `get_bgp_neighbors`
  reports it.

*The configuration mechanism of the 1 reviewed operating system that can keep a statement
without applying it.* A neighbour statement kept so reads `enabled=False`, and the write flips
it. A statement inside the neighbour kept so is not set.

*Writes.* `set_bgp_config` writes both fields of each neighbour: `False` switches a held
neighbour off, or creates it switched off; `True` switches it on, or creates it on. Writing back
what was read sends nothing for the fields. A family without a switch refuses the value `False`
of that field per value (`NotSupportedError`) before anything is sent, and reads `True`. On the
2 SD-WAN appliance families managed through a controller, both fields state the controller's
setting, as the whole record does there.

*The status field.* `BgpNeighbor.enabled` is the administrative setting: what someone configured,
which the caller writes. `BgpPeerStatus.admin_stopped` stays, as what the device reports for the
session: `True` where the device's operational report for the session says it is stopped by
administration (a state word or a flag of the session's status output), `False` where that
report says it is not, `None` where the family publishes no such report. It is never filled from
a configured setting. Neither field is read from the other. Without the configuration values,
`admin_stopped_basis` would hold `AdminStopBasis.OPERATIONAL` and nothing else, so the field and
the enum go.

*The process.* `BgpConfig.enabled` is unchanged. No sentence of `Bgp`, `BgpConfig` or
`BgpNeighbor` promises or refuses anything about a neighbour over the process's state (checked:
`set_bgp_config`, `get_bgp_config`, the `BgpConfig` docstring), so none changes.

*Docstring sentences.*

- `BgpNeighbor`, after the released first sentence, which stays: "``enabled`` is the
  neighbour's own session switch as configured: ``False`` means the device holds the neighbour
  with its session stopped by its own setting; ``True`` otherwise, also on a family whose
  neighbour has no such setting. ``ipv4_unicast`` is whether the device holds the neighbour
  activated for the IPv4 unicast address family: ``False`` means it holds it not activated, by
  its own statement or because the family does not activate a neighbour that holds none;
  ``True`` otherwise. The two are independent settings. Neither is the session's state
  (``Bgp.get_bgp_neighbors``), and a stop or activation held on a peer group or on the process
  is not the neighbour's. A family without a switch refuses its ``False`` per value. Neither is
  part of what identifies the neighbour."
- `Bgp.get_bgp_config`, added: "Every neighbour the process holds is listed, whatever its own
  state (``BgpNeighbor.enabled``, ``ipv4_unicast``)." Released member; the sentence adds the
  fields' read and narrows nothing.
- `Bgp.get_bgp_neighbors`, added: "Every configured neighbour is listed, whatever its own state
  or the process's." Released member; "every configured neighbor" already says it.
- `BgpPeerStatus`, changed (unreleased): "The driver fills it from what the family publishes for
  the session (a state word, a flag, the neighbour's shutdown setting) and never from the FSM
  state" becomes "The driver fills it from the device's operational report for the session (a
  state word or a flag), never from a configured setting and never from the FSM state". Added:
  "The neighbour's own administrative setting is ``BgpNeighbor.enabled``; neither is read from
  the other."
- `BgpPeerStatus`, removed (unreleased): the paragraph "``admin_stopped_basis`` says where the
  value comes from; … it reads ``admin_stopped`` ``False``, on the configuration basis."
- `AdminStopBasis` and `BgpPeerStatus.admin_stopped_basis`, removed (unreleased).
- `BgpSessionState`: no change. "``BgpPeerStatus.admin_stopped`` says whether the family reports
  the stop" holds as written.

Choices of the author:
- Two booleans, not one enum over the four combinations. The alternative is an enum with one
  value per combination; the cost is a value set that grows with each further switch.
- The field names the address family (`ipv4_unicast`). The alternative is a set of activated
  address families (`frozenset` of an enum); the cost is an enum and a concern, the other
  families' activation, that no other member reads or writes.
- Keyword-only fields, after `remote_as` (rule (g), the maintainer's decision of 2026-12-22). The
  alternative is positional defaulted fields, as the record's layout is; the cost is a pair of
  booleans that is easy to swap.
- `admin_stopped` stays as the device's operational report; `admin_stopped_basis` and
  `AdminStopBasis` go. One alternative removes `admin_stopped` too; the cost is that a stop the
  device reports for a session, held on a group or on the process, has no read. Another keeps the
  basis with one value; the cost is a tag that states nothing.
- Defaults of `True`. A released construction without the fields now states the neighbour on and
  activated, so a released hand-built write switches a held-stopped neighbour on (Affected). One
  alternative is the precedent of `RedundancyGroup`'s three fields in the reversible-writes
  proposal (P4): required keyword-only fields with no default, so every released construction
  raises `TypeError`. The cost is that every construction in drivers, tests and consumers names
  both fields, a break in 0.14.0 with no period. Another alternative is widen then narrow:
  `bool | None = None` for the period, `None` meaning "as held". The cost is a third value for
  six months, which the *Omission* check otherwise rules out.
- A graceful-shutdown setting is not `enabled=False`, as `admin_stopped` already treats it. The
  alternative maps it to `False`; the cost is a `False` for a session the family documents as
  staying up.

**Mechanism**: defaulted field

`defaulted field` for `BgpNeighbor.enabled` and `BgpNeighbor.ipv4_unicast`, and
for the two added sentences of `get_bgp_config` and `get_bgp_neighbors`, which state the fields'
read. Unreleased, edited in place, for the `BgpPeerStatus.admin_stopped` docstring, for
`admin_stopped_basis` and for `AdminStopBasis` (all new in 0.14.0, `CHANGELOG.md`
`[Unreleased]`).

No lower rung fits. *Driver-only*: a driver cannot report a state the record has no field for.
Leaving the neighbour out, or listing it as on, is what the drivers do today. *Reuse*:
`BgpPeerStatus.admin_stopped` cannot be written and is operational; `BgpConfig.enabled` is the
process's. No member is needed: `set_bgp_config` and `get_bgp_config` already carry the
neighbour.

The record is released (0.1.0). A construction without the fields stays valid and states "on,
activated". That is a change for a released caller that writes a neighbour built by hand
(Affected). The reversible-writes proposal (P4) refused such defaults for `RedundancyGroup`
because they would take held settings away with no way back. Here nothing is taken away: a
stopped neighbour keeps its configuration, the read shows the state, and the found record
written back restores it. The author states this as a departure from that reasoning (Choices of
the author).

**Placement**: **promote** (maintainer change) — `testprotocols.models.sdwan_appliance`
(`BgpNeighbor`, `BgpPeerStatus`, `AdminStopBasis`), `testprotocols.bgp`.

*Core threshold* (every trigger family and 5 of 8 router families): `enabled`: 8 of 8 router
families, 3 of 3 trigger families: core. `ipv4_unicast`: 5 of 8 router families, 3 of 3 trigger
families: core. On the families without a switch the field reads `True` and its `False` is a
documented per-value unsupported case.

**Affected**: `BgpNeighbor`, `BgpConfig.neighbors`, `Bgp.set_bgp_config`, `get_bgp_config`,
`get_bgp_neighbors`, `BgpPeerStatus`, `AdminStopBasis`. `Bgp` is composed by the managed router
(8 families), the managed switch (5 of its families implement it) and the SD-WAN appliance (5).
No `testoperations` operation reads `BgpNeighbor`, `BgpPeerStatus` or `AdminStopBasis`
(`packages/testoperations/src`).

Reference drivers, `enabled`:

| Set | Read and write the switch | Read `True`, refuse `False` |
| --- | --- | --- |
| Router (8) | 8: 6 that list a stopped neighbour as on now report it; 2 that leave it out now list it | 0 |
| Routing switch (5) | 5: 4 that list it as on now report it; 1 that raises now lists it | 0 |
| SD-WAN appliance (5) | 3: 2 that list it as on now report it; 1 that leaves it out now lists it and stops resending it on every write | 2: 1 with no form; 1 whose form is not established, until a cited page shows one |

Reference drivers, `ipv4_unicast`: 10 read and write it (router 5, switch 4, appliance 1), and 1
of them stops leaving out a neighbour that is not activated. The other 8 read `True` and refuse
`False` per value: on 1 the family has no such setting; on 7 it is not established.

`admin_stopped`: 8 drivers fill it today. On 2 (1 router, 1 switch) it comes from the session's
operational report and stays. On 6 (3 router, 3 appliance) it comes from a configured setting:
each now reports that setting in `BgpNeighbor.enabled`, and fills `admin_stopped` only from an
operational report, `None` where it publishes none. Every driver stops filling
`admin_stopped_basis`. 1 router family's status read returns no neighbour while the process is
held switched off; it now lists each configured neighbour.

*Read results that change on released members.* `get_bgp_config` (released) now lists a
neighbour held stopped on the 3 families that left it out and the 1 that raised, and lists a
neighbour not activated for IPv4 unicast on the 1 family that left it out. On the 12 families
that listed a stopped neighbour as an ordinary one, it now reads `enabled=False`.

*Released writes.* `set_bgp_config` with a neighbour built without the fields switches a
held-stopped neighbour on, and activates a neighbour held not activated, on every family that
writes the field. Writing back what was read is exact.

*Consumer action.* To keep a neighbour's state, a test reads the record and writes it back with
the changed field (`dataclasses.replace`), rather than building the neighbour by hand. A test
that read `admin_stopped_basis` reads `BgpNeighbor.enabled` for the setting.

*Driver authors.* No member is added. Migration line of the *Added* row: a driver whose family
has no switch reads `True` and refuses `False` per value (`NotSupportedError`); one whose family
has it reads and writes it; none may ignore a field.

*Device checks* (until each is made, the driver acts as stated): the printed form of a stopped
neighbour on the 4 router families whose cited pages do not show it (the driver reads the
documented form); whether the 1 reviewed operating system that keeps statements without applying
them has a per-neighbour stop of its own (a fetch of the page failed; until then its form is the
kept statement); on that system, which address families a neighbour holding no `family`
statement runs (until then `ipv4_unicast` reads `True` for it and `False` is refused); the
neighbour's form on the 1 appliance family where it is not established.

**Neutrality evidence**: "—" means the family has no such switch. Evidence level: page = a cited
page of the vendor's documentation; same OS = a page of the same operating system on another
product or release; driver = cited by the reference driver only, the page not re-read for this
proposal; n.e. = not established.

| Family | Session stop (`enabled`) | IPv4 unicast activation (`ipv4_unicast`) | Source | Level |
| --- | --- | --- | --- | --- |
| IOS-XE | `neighbor {ip \| peer-group} shutdown`, "To disable a neighbor or peer group … To reenable … use the no form"; shown as `Idle (Admin)` | `no neighbor … activate`, "To disable the exchange of an address with a BGP neighbor"; IPv4 on by default; "This command is not the same as the neighbor shutdown command" | IP Routing: BGP Command Reference (M–N), `neighbor shutdown`, `neighbor activate` | page |
| OneOS6 | `shutdown` in neighbour or peer-group mode; `no shutdown` re-enables | `neighbor <ip> activate` under `address-family` | Data Book, §8.11.2.2.7 | page |
| Comware 7 | `peer … ignore`, "to disable BGP session establishment"; default "BGP can establish a session" | `peer … enable` in the IPv4 unicast view; default not enabled ("By default, BGP cannot exchange routing information with a peer") | Command Reference, 07-BGP commands, `peer ignore`, `peer enable` | page |
| VRP | `peer … ignore`, "prevents a BGP device from establishing a session"; shown as `Idle` | `undo peer … enable`; "only the peer in the BGP IPv4 unicast address family view is automatically enabled" | Command Reference (Issue 15) §10.8.119, §10.8.115 | page |
| Junos OS | `deactivate` of the neighbour statement: "Statements or identifiers marked as inactive do not take effect when you issue the commit command"; `disable (Protocols BGP)` sits at `[edit protocols bgp]` only; a per-neighbour stop statement not established | `family inet unicast` per neighbour; the families a neighbour holding none runs: n.e. | CLI User Guide, "Deactivate and Reactivate Statements"; CLI Reference, `disable (Protocols BGP)` | page (stop); n.e. (activation) |
| SR OS | `bgp neighbor … admin-state {enable \| disable}`, default enable; shown as "Idle … (Shutdown)" | n.e. | MD-CLI Command Reference 25.3; Unicast Routing Protocols Guide | page |
| FortiOS | `config neighbor` `shutdown`, "Enable/disable shutdown this neighbor.", default disable | `activate`, "Enable/disable address family IPv4 for this neighbor." | FortiOS 7.2.0 CLI Reference, `config router bgp` | page |
| RouterOS | connection `disabled`, flagged `X`: "the entry is inactive but kept in the configuration" | n.e. | RouterOS Manual 7.26, `routing/bgp/connection`; CLI reference, `disabled` | page |
| Arista EOS (switch) | `neighbor … shutdown`, "disables the specified neighbor … terminates all of its active sessions" | `no neighbor activate`, "configures the address as not active in the configuration mode address family" | EOS User Manual 4.37.0F, Border Gateway Protocol | page |
| Aruba AOS-CX (switch) | `neighbor … shutdown` | REST `activate` per address family | AOS-CX 10.15 IP Routing Guide; AOS-CX REST API (driver) | page (stop); driver (activation) |
| Catalyst 9300 IOS-XE (switch) | as IOS-XE | as IOS-XE | the IOS-XE reference | same OS |
| FortiSwitch (switch) | neighbour `shutdown`, default disable | `activate` | FortiSwitchOS CLI Reference, `router bgp` | driver |
| Junos OS on EX (switch) | as Junos OS | as Junos OS | as Junos OS | same OS |
| Catalyst SD-WAN (appliance) | `neighbor[].shutdown` in the service feature profile, held on the controller | n.e. | Manager API, "Feature Profile: Service" | driver |
| FortiGate (appliance) | as FortiOS | as FortiOS | FortiOS 7.2.0 CLI Reference | same OS |
| Meraki MX (appliance) | — (the neighbour schema lists `receiveLimit`, `allowTransit`, `ebgpHoldTimer`, `ebgpMultihop`, `sourceInterface`, `nextHopIp`, `ttlSecurity`, `authentication` and no enable or shutdown member) | — | Dashboard API v1 (OpenAPI specification) | page |
| Prisma SD-WAN (appliance) | peer `shutdown`, held on the controller; the meaning is the driver's inference | n.e. | the published API schema | driver |
| VeloCloud (appliance) | n.e. | n.e. | — | n.e. |

On every family with the session stop, the neighbour and its settings stay in the configuration
and its session is stopped by the operator's setting: one meaning. On every family with the
activation switch, it governs the exchange of IPv4 unicast routes with the neighbour, apart from
its session: one meaning.

Corpus impact: the session stop is documented on 16 of 18 reviewed families (10 page, 3 same OS,
3 driver), on 8 of 8 router families and 3 of 3 trigger families: core threshold met. The IPv4
unicast activation is documented on 10 of 18 (6 page, 2 same OS, 2 driver), on 5 of 8 router
families and 3 of 3 trigger families: core threshold met.

Out of this item: a stop or activation held on a peer group or template, or on the process, is
another object's setting, and this item states nothing about it. A process-wide stop of every
session apart from the process switch (1 family), and a process-level default that decides
whether new neighbours are activated (2 families), are other objects of the process; the first
stays plugin-local. An advertised network held switched off (2 families, through general
configuration mechanisms) is not in this item: whether either family's reference driver maps
such an entry is not established. Nothing here states what a family's device does to sessions,
routes or other objects when a neighbour is stopped or deactivated.

Question 8 (every write verifiable): `set_bgp_config` writes `BgpNeighbor.enabled` and
`ipv4_unicast`; `get_bgp_config` is their paired read. `get_bgp_neighbors` (`state`,
`admin_stopped`) is the observation of the session, a read only.

### P7 — capability protocol `Ospf`: an interface's and an area's own state

**Item**: `P7` — capability protocol (`Ospf`, released; models `OspfInterfaceSettings` and
`OspfConfig`, released, in `testprotocols.models.switch_routing`).

**Need**: on many families, an interface's OSPF statement can be switched off and kept. The
interface then forms no adjacency and its OSPF settings stay configured; switching it on again
restores them. One family's reference says: "OSPF will not advertise the interface or form
adjacencies over it; however, all of the OSPF interface configuration will be retained".
`OspfInterfaceSettings` holds `interface`, `area`, `cost` and `passive`, so `Ospf.get_ospf_config`
cannot state that.

Of the 14 reviewed families that implement `Ospf` (8 router families and 6 routing-switch
families; a seventh switch family refuses the capability), with an interface statement held
switched off: 7 list it as an ordinary participating interface, 2 leave it out, and 1 of the 7
raises instead when the statement is kept by the general mechanism of its operating system; 5
cannot hold such a statement. A test cannot see that an interface's OSPF is switched off, and
cannot switch it off and on to take an adjacency down and back up.

An area can be held switched off too, on 3 families (2 operating systems). `OspfConfig.areas`
is a `list[str]` and cannot state it. Today 2 of those families raise over such an area, and 1
lists it as an ordinary area.

*What was checked.*

- `OspfInterfaceSettings`: "Per-interface OSPF participation." No field states the statement's
  own switch.
- `OspfInterfaceSettings.passive`: a passive interface forms no adjacency and keeps its network
  advertised. The families document it as another setting, which a statement switched off
  does not imply.
- `OspfConfig.enabled`: "``enabled=False`` is a process held and switched off". That is the
  process, another object.
- `OspfConfig.areas`: `list[str]`, with no room for a state.
- `Ospf.get_ospf_neighbors`: "Return the state of every OSPF neighbour (operational read)." The
  adjacency, not the interface's setting.

**Proposed design**:

```python
@dataclass
class OspfInterfaceSettings:
    interface: str
    area: str
    cost: int | None = None
    passive: bool = False
    enabled: bool = field(default=True, kw_only=True)  # own switch; False = held switched off


@dataclass
class OspfConfig:
    enabled: bool
    router_id: str
    version: OspfVersion = OspfVersion.V2
    areas: list[str] = field(default_factory=list[str])
    interfaces: list[OspfInterfaceSettings] = field(default_factory=list[OspfInterfaceSettings])
    disabled_areas: list[str] = field(  # the areas held switched off, compared as a set
        default_factory=list[str], kw_only=True
    )
```

Both records are plain dataclasses with positional fields. Each new field is keyword-only (rule
(g)), defaulted, and comes last, so no positional construction changes. Neither is part of a key:
an interface statement is still identified by `interface`, an area by its ID.

*`OspfInterfaceSettings.enabled`.* The interface statement's own administrative switch, as
configured. `False` means one thing: the device holds the interface's OSPF statement in its
configuration, switched off by its own setting. `True` otherwise. That includes a family whose
interface statement has no such setting, where `True` is a true statement. Whether adjacencies
form is the neighbour read's.

*`passive` stays a separate field with its own meaning.* `enabled` and `passive` are
independent settings. A passive interface reads `enabled=True` unless its own switch is off, and
a statement switched off keeps the `passive` it holds.

*`OspfConfig.disabled_areas`.* The IDs of the areas in `areas` that the device holds in its
configuration switched off by the area's own setting, in no particular order: the list is
compared as a set, as `SwitchQos.get_rule_ports` compares its ports. An ID is spelled as `areas`
spells it. `[]` means no area is held switched off, also on a family whose area has no such
setting. An area held switched off stays in `areas`. On a write, an ID that is not in
`areas` is a caller error (`ValueError`) before anything is sent. A family whose area has no
such setting, or that derives its areas from its interfaces, refuses a non-empty list per value
(`NotSupportedError`) before anything is sent.

*The area's own switch and the threshold.* The form is documented on 3 reviewed families,
through the general configuration mechanisms of 2 operating systems (Neutrality evidence). The
bar for a state field is at least two reviewed families documenting the form, so the area gets
its state. The area has no record of its own: `areas` is a released `list[str]`. A list of the
areas switched off is a defaulted field on the existing record, rung 3. A record per area would
retype a released field. The cost is in Choices of the author.

*Not mapped.*

- An interface statement or area that is not in use because the process is switched off, or
  the interface is down: another object's state, which plays no part in these fields.
- An adjacency that is down: operational, read through `get_ospf_neighbors`.
- A statement that removes the interface from OSPF (on the families with no switch, the only
  "off" form): a removal. The read then has no such statement to report.

*The configuration mechanism of the 1 reviewed operating system that can keep a statement
without applying it.* An interface statement or area kept so reads switched off
(`enabled=False`, or the ID in `disabled_areas`), and the write flips it. A switch-off statement
kept so is not set: the interface reads `enabled=True`. A statement covering every interface of
an area is another statement, and plays no part in the read of a named interface.

*Writes.* `set_ospf_config` writes both fields. `False`, or an ID listed, switches the held
object off, or creates it switched off; `True`, or an ID not listed, switches it on. Writing back
what was read sends nothing for them. On a family without the switch, `enabled=False` is refused
per value and the field reads `True`.

*The process.* `OspfConfig.enabled` is unchanged. No sentence of `Ospf` or `OspfConfig`
promises or refuses anything about an interface statement or an area over the process's state
(checked: `set_ospf_config`, `get_ospf_config`, the `OspfConfig` docstring).

*Docstring sentences.*

- `OspfInterfaceSettings`, after the released first sentence, which stays: "``enabled`` is the
  interface statement's own switch as configured: ``False`` means the device holds the
  statement switched off by its own setting; ``True`` otherwise, also on a family whose
  statement has no such setting. It is not whether adjacencies form
  (``Ospf.get_ospf_neighbors``), and it is independent of ``passive``. A family without the
  switch refuses ``False`` per value. It is not part of what identifies the statement."
- `OspfConfig`, added: "*disabled_areas* lists the areas in *areas* that the device holds
  switched off by the area's own setting, in no particular order (compared as a set); ``[]``
  means none, also on a family whose areas have no such setting. An area held switched off
  stays in *areas*. On a write, an ID not in *areas* is a caller error (``ValueError``); a family
  whose areas have no such setting, or that derives its areas from its interfaces, refuses a
  non-empty list per value."
- `Ospf.get_ospf_config`, added: "Every interface statement and every area the process holds is
  reported, whatever its own state." Released member; the sentence adds the fields' read.
- `Ospf.set_ospf_config`, changed (unreleased): "a device that derives areas from its interfaces
  reports an area for every area an interface names" becomes "a device that derives areas from
  its interfaces reports an area for every area an interface names, whatever the interface
  statement's own state".

Choices of the author:
- The area's state is a list of the areas held switched off on `OspfConfig`. One alternative is
  a record per area replacing `areas`. That is a retype of a released field read and written by
  every OSPF driver of 14 families and every reader, on the opt-in selector or rename-then-reclaim
  path, for a form 3 families hold. The other alternative is to keep the area's state
  plugin-local. The cost is that on those 3 families the read keeps raising over, or misreading,
  an area held switched off.
- `OspfInterfaceSettings.enabled` and `OspfConfig.disabled_areas` are keyword-only (rule (g), the
  maintainer's decision of 2026-12-22). The alternative is positional defaulted fields, as the
  records' layout is; the cost is a boolean after `passive` that is easy to swap with it.
- A default of `True`. A released construction without the field now states the statement on,
  so a released hand-built write switches a held-off interface statement on (Affected). The
  alternatives, with their costs, are those of the same choice in P6: required keyword-only
  fields, or widen then narrow. The departure from the reasoning of the reversible-writes
  proposal (P4) is the one P6 states: nothing held is taken away, and the found record written
  back restores it.

**Mechanism**: defaulted field

`defaulted field` for `OspfInterfaceSettings.enabled` and
`OspfConfig.disabled_areas`, and for the added sentence of `get_ospf_config`, which states their
read. Unreleased, edited in place, for the changed sentence of `set_ospf_config` (the area
derivation sentence is new in 0.14.0; `ospf.py` of 0.13.0 does not carry it).

No lower rung fits. *Driver-only*: a driver cannot report a state the record has no field for;
leaving the object out, raising, or listing it as on is what the drivers do today. *Reuse*:
`passive` is another setting; `OspfConfig.enabled` is the process's; `get_ospf_neighbors` is
operational. No member is needed: `set_ospf_config` and `get_ospf_config` already carry the
interface statements and the areas. The released-write departure is argued in P6, Mechanism.

**Placement**: **promote** (maintainer change) — `testprotocols.models.switch_routing`
(`OspfInterfaceSettings`, `OspfConfig`), `testprotocols.ospf`.

*Core threshold* (every trigger family and 5 of 8 router families): the interface statement's
switch is held on 5 of 8 router families and 1 of 3 trigger families. The area's switch is held
on 2 of 8 and 0 of 3. Both are below the threshold. They are placed as `StaticRoute.enabled` was
(the static-route base fields proposal, P2): read on every family, with the value that states
"switched off" a documented per-value unsupported case where the family cannot hold it. A
defaulted field of a core record cannot be a tier.

**Affected**: `OspfInterfaceSettings`, `OspfConfig`, `Ospf.set_ospf_config`, `get_ospf_config`.
`Ospf` is composed by the managed router (8 families) and the managed switch (7, of which 6
implement it). No `testoperations` operation reads them (`packages/testoperations/src`).

Reference drivers, `OspfInterfaceSettings.enabled`:

| Set | Read and write the switch | Read `True`, refuse `False` |
| --- | --- | --- |
| Router (8) | 5: 3 that list a held-off statement as on now report it; 2 that leave it out now list it | 3 (2 of them trigger families) |
| Routing switch (6) | 4: 4 that list it as on now report it, 1 of which also stops raising over a statement kept by its operating system's general mechanism | 2 |

Reference drivers, `OspfConfig.disabled_areas`: 3 read and write it (2 router, 1 switch): 2 that
raise over an area held switched off now report it, and 1 that lists it as an ordinary area now
reports it. The other 11 read `[]` and refuse a non-empty list per value.

*Read results that change on released members.* `get_ospf_config` (released) now lists an
interface statement held switched off on the 2 families that left it out, and on the 1 that
raised for one of its two forms. On the 7 that listed it as an ordinary interface, it now reads
`enabled=False`. An area held switched off is now read on the 2 families that raised over it.

*Released writes.* `set_ospf_config` with an interface statement built without `enabled`
switches a held-off statement on, on the 9 families that write the field. A record built without
`disabled_areas` switches a held-off area on, on the 3 families that write it. Writing back what
was read is exact.

*Consumer action.* To keep a statement's or an area's state, a test reads the record and writes
it back with the changed field.

*Driver authors.* No member is added. Migration line of the *Added* row: a driver whose family
has no switch reads `True` (or `[]`) and refuses the other value per value; one whose family has
it reads and writes it; none may ignore a field.

*Device checks* (until each is made, the driver acts as stated): the printed form of a switched-off
interface statement on the families whose cited pages state the setting but not how it prints
(the driver reads the documented form); the field of the REST interface of 1 switch family that
carries the switch (the driver reads the field its sources name, with an `unverified:` mark);
the interface and area switches on the 1 router family whose form is the general property of
every entry (the driver reads the documented property).

**Neutrality evidence**: "—" means the family has no such switch. Evidence levels as in P6.

| Family | Interface statement's switch (`enabled`) | Area's switch (`disabled_areas`) | Source | Level |
| --- | --- | --- | --- | --- |
| IOS-XE | `ip ospf shutdown`: "OSPF will not advertise the interface or form adjacencies over it; however, all of the OSPF interface configuration will be retained" | — | IP Routing Configuration Guide 17.x, OSPF Graceful Shutdown | page |
| VRP | — (§10.4 holds `ospf enable` and its `undo` form, a removal, and `silent-interface`, the passive setting; no per-interface shutdown) | — | Command Reference (Issue 15) §10.4 | page |
| OneOS6 | — (the OSPF chapter's shutdown and disable forms are the process's, MD5's, BFD's and MTU's) | — | Data Book, §8.12 | page |
| Comware 7 | — (`undo ospf area` "to disable OSPF on an interface" is a removal; the shutdown forms are the process's) | — | Command Reference, 04-OSPF commands | page |
| Junos OS | `disable` at `[… protocols ospf area <id> interface <name>]`, "Disable OSPF, an OSPF interface, or an OSPF virtual link"; also `deactivate` of the interface statement | `deactivate` of the area statement | CLI Reference, `disable (OSPF)`; CLI User Guide, "Deactivate and Reactivate Statements" | page; page (general mechanism) for the area |
| SR OS | `ospf area … interface … admin-state {enable \| disable}`, default enable | — (none found) | MD-CLI Command Reference 25.3 | page |
| FortiOS | `config ospf-interface` `set status {disable \| enable}`, "Enable/disable status.", default enable; membership comes from `config network` | — (the area table holds `substitute-status` only) | FortiOS 7.2.7 CLI Reference, `config router ospf` | page |
| RouterOS | interface-template `disabled`: "the entry is inactive but kept in the configuration; such entries are flagged with X in listings" | area `disabled`, the same general property | RouterOS Manual 7.26, OSPF; CLI reference, `disabled` | page (general property) |
| Arista EOS (switch) | `ip ospf disabled`, "disables OSPFv2 activity on a VLAN interface"; "The switch can disable OSPFv2 operations without disrupting the OSPFv2 configuration" | — | EOS User Manual 4.37.0F, OSPFv2, "Disabling OSPFv2" | page |
| Aruba AOS-CX (switch) | `ip ospf shutdown`: "Disables OSPF on the interface. The interface state changes to Down. It does not remove the interface from the OSPF area." | — | AOS-CX 10.15 IP Routing Guide | page |
| Catalyst 9300 IOS-XE (switch) | as IOS-XE | — | the IOS-XE reference | same OS |
| FortiSwitch (switch) | — (the OSPF interface fields are authentication, BFD, cost, timers, MD5, MTU, name, network type, priority, retransmit, transmit delay and TTL) | — | the vendor's published provider schema, `router ospf interface` | page |
| Junos OS on EX (switch) | as Junos OS | as Junos OS | as Junos OS | same OS |
| Meraki MS (switch) | — (an interface's `area` "Can be either 'disabled' or the identifier of an existing OSPF area. Defaults to 'disabled'": "disabled" runs no OSPF and keeps no area) | — | Dashboard API v1 (OpenAPI specification) | page |

On every family with the interface switch, the statement and its settings stay in the
configuration and the interface takes no part in OSPF by the operator's setting: one meaning,
apart from `passive` on every family that has both. The 1 family whose switch sits on a
parameter entry while membership comes from network statements holds the same meaning for that
entry.

Corpus impact: the interface statement's switch is documented on 9 of 14 reviewed families (7
page, 2 same OS), on 5 of 8 router families and 1 of 3 trigger families: core threshold not met.
The field is read on 14 of 14, and `False` is a documented per-value refusal on 5. The area's
switch is documented on 3 of 14 (2 page through the general mechanism of their operating system,
1 same OS), 2 of 8 router families and 0 of 3 trigger families: core threshold not met. That is
at least two families, so the state is a field. The field is read on 14 of 14, and a non-empty
list is a documented per-value refusal on 11.

Out of this item: a device-wide switch for IPv4 routing that OSPF requires (1 family) stays
plugin-local. The process's own read of the router ID it runs with is not in this item. Nothing
here states what a family's device does to adjacencies, routes or other objects when an
interface statement or an area is switched off, or what the process's state does to them.

Question 8 (every write verifiable): `set_ospf_config` writes `OspfInterfaceSettings.enabled`
and `OspfConfig.disabled_areas`; `get_ospf_config` is their paired read. `get_ospf_neighbors` is
the observation of the adjacencies, a read only.

### P8 — capability protocol `GatewayRedundancy`: the group's own state

**Item**: `P8` — capability protocol (`GatewayRedundancy`, released; models `RedundancyGroup`,
released, and `RedundancyState`, `RedundancyGroupStatus`, new in 0.14.0, in
`testprotocols.models.switch_routing`).

**Need**: on many families a redundancy group can be switched off and kept. The group stays in
its initial state, no longer takes part, and keeps its virtual address, priority and
preemption, which apply again when it is switched on. One family's reference says: "the VRRP
group stays in Initialize state, and its configurations remain unchanged. You can change the
configuration of the VRRP group, and your changes take effect when you enable the VRRP group
again". `RedundancyGroup` has no field for it.

Of the 14 reviewed families that implement `GatewayRedundancy` (8 router families and 6
routing-switch families; a seventh switch family refuses the capability), with a group held
switched off: 3 leave it out of `list_groups`, 3 raise, and 3 list it as a running group; 4
cannot hold such a group; on 1 the form is not established. A test cannot see that a group is
switched off, and cannot switch a group off and on.

The status record mixes the two kinds of state. `RedundancyState.INIT` is "any state before
active or standby (starting, interface down)". Drivers fill it from the device's word for a
group switched off, for one whose link or interface is down, and for one that is starting. On 1
family the driver folds a configuration flag into it.

*What was checked.*

- `RedundancyGroup`: "A first-hop-redundancy group — virtual IP + role on an interface." No
  field states the group's own switch.
- `GatewayRedundancy.list_groups`: "Return every redundancy group." It names no exception for a
  group switched off, and the drivers split between leaving one out and raising.
- `RedundancyGroupStatus.state`: "this member's state in the group now", read only. Its `INIT`
  cannot be written, and it does not tell a group switched off from one whose link is down.
- `GatewayRedundancy.get_group_status`: "No member forces a failover: a test forces one with the
  existing writes, ``set_group`` with the roles changed, or the group's interface set
  administratively down." No member switches the group itself.

**Proposed design**:

```python
@dataclass
class RedundancyGroup:
    group_id: int
    virtual_ip: str
    role: RedundancyRole
    interface: str
    secondary_virtual_ips: tuple[str, ...] = field(kw_only=True)
    priority: int | None = field(kw_only=True)
    preempt: bool | None = field(kw_only=True)
    enabled: bool = field(default=True, kw_only=True)  # the group's own switch; False = held off
```

The record's newer fields are keyword-only (`field(kw_only=True)`), so `enabled` is too. It comes
last and is the record's only keyword-only field with a default. The key stays
`(interface, group_id)`.

*Meaning.* `enabled` is the group's own administrative switch, as configured. `False` means one
thing: the device holds the group in its configuration, switched off by the group's own setting.
`True` otherwise. That includes a family whose group has no such setting, where `True` is a true
statement. It does not state whether the group is active, standby or neither, which is
`get_group_status`.

*Not mapped to it.*

- A group in its initial state because its link or its interface is down, or because a tracked
  object went down. On 2 families a tracked object can put a group into its initial state: that
  follows the tracked object's operational state and is not the group's switch.
- A virtual address held switched off on its own (1 family): another object, with its own form.
- A group whose interface is switched off: another object's state, which plays no part in the
  group's field.

*The configuration mechanism of the 1 reviewed operating system that can keep a statement
without applying it.* A group statement kept so reads `enabled=False`, and the write flips it.

*Writes.* `set_group` writes `enabled`: `False` switches a held group off, or creates it switched
off; `True` switches it on, or creates it on. Writing back what was read sends nothing for it. A
family without the switch refuses `False` per value (`NotSupportedError`) before anything is sent,
and reads `True`. On the 1 family whose cited page gives the switch for non-owner groups only,
`False` on a group that owns its address is refused per value until a page shows the form. On the
1 family whose REST interface gives no default for the switch on creation, every write sends it.
The 4 families that refuse the key of a group held switched off today stop refusing it.

*The status, under "administrative and operational state never share a field".* `INIT` is
operational: the device reports this member neither active nor standby. It says nothing about
why. The group's own administrative state is `RedundancyGroup.enabled`, and no value of
`RedundancyState` states it. A driver fills `INIT` from the device's status report only, never
from a configured setting.

- A group held switched off whose status the device reports in its initial state reads `INIT`.
- A group held switched off that the device's status report does not list reads `INIT` too: the
  group is held, so `KeyError` ("the group is absent") would be false, and the device runs no such
  group.

`get_group_status` raises `KeyError` only for a group the device does not hold.

*Released meaning.* `RedundancyState`, `RedundancyGroupStatus` and `get_group_status` are not in
0.13.0. The 0.13.0 `GatewayRedundancy` has `list_groups`, `get_group` and `set_group` only, and
`CHANGELOG.md` lists the enum and the record under `[Unreleased]`, *Added*. So the change of
`INIT`'s text changes no released meaning: it is unreleased, edited in place, and no deprecation
mechanism applies. The enum keeps its values.

*Docstring sentences.*

- `RedundancyGroup`, a new paragraph after *preempt*: "*enabled* is the group's own switch as
  configured: ``False`` means the device holds the group switched off by its own setting;
  ``True`` otherwise, also on a family whose group has no such setting. It is not the group's
  state in the redundancy protocol (``GatewayRedundancy.get_group_status``). A family without
  the switch refuses ``False`` per value. It is not part of the key." The last paragraph's "The
  three fields after *interface* are required and keyword-only, with no default" stays true and
  is unchanged.
- `RedundancyState.INIT`, the comment changed (unreleased): "any state before active or standby
  (starting, interface down)" becomes "neither active nor standby, as the device reports it".
- `RedundancyState`, added (unreleased): "``INIT``: the device reports this member neither active
  nor standby, starting or not taking part, and says nothing of why. It is filled from the
  device's status report only, never from a setting; the group's own administrative state is
  ``RedundancyGroup.enabled``."
- `GatewayRedundancy.list_groups`, added: "A group held switched off is listed, with
  ``enabled=False``." Released member; "every redundancy group" already says it.
- `GatewayRedundancy.get_group_status`, added (unreleased): "A group held switched off is not
  absent: its state is read, ``INIT`` where the device reports it neither active nor standby or
  lists no such running group."
- `GatewayRedundancy.get_group_status`, changed (unreleased): "No member forces a failover: a test
  forces one with the existing writes, ``set_group`` with the roles changed, or the group's
  interface set administratively down." becomes "No member forces a failover; a test uses the
  writes of the contract, and which of them makes a family's device fail over is that family's
  behaviour." The removed half promised a device's behaviour for another object, the interface.

Choices of the author:
- A group held switched off that the device's status report does not list reads `INIT`. One
  alternative is `UNKNOWN`; the cost is that, on those families, a test that switched a group
  off cannot read that the group stopped taking part. Another is `KeyError`; the cost is that
  "absent" is stated for a group the device holds.
- `INIT` keeps its name and value, with the operational meaning only, and no value is split off
  for "switched off". The alternative is a value per cause; the cost is an administrative fact
  inside an operational enum, the mix this item ends.
- The failover sentence of `get_group_status` loses its promise about the interface. The
  alternative is to keep it; the cost is a sentence that states a device's behaviour for another
  object.

**Mechanism**: defaulted field

`defaulted field` for `RedundancyGroup.enabled`, keyword-only, and for the added
sentence of `list_groups`, which states its read. Unreleased, edited in place, for the
`RedundancyState.INIT` comment and the `RedundancyState` docstring, and for both sentences of
`get_group_status`.

No lower rung fits. *Driver-only*: a driver cannot report a state the record has no field for;
leaving a group out, raising, or listing it as running is what the drivers do today. *Reuse*:
`RedundancyGroupStatus.state` is operational and read only, and the interface's own switch is
another object. No member is needed: `set_group` and `get_group` already carry the group.

No released caller's write changes meaning. The released construction of `RedundancyGroup`
already raises `TypeError` in 0.14.0, because the three keyword-only fields of the
reversible-writes proposal (P4) have no default. So every construction of the record is new in
0.14.0, and states `enabled`, by default `True`.

**Placement**: **promote** (maintainer change) — `testprotocols.models.switch_routing`
(`RedundancyGroup`, `RedundancyState`), `testprotocols.gateway_redundancy`.

*Core threshold* (every trigger family and 5 of 8 router families): the switch is held on 5 of
8 router families and 0 of 3 trigger families: below the threshold. It is placed as
`StaticRoute.enabled` was (the static-route base fields proposal, P2): read on every family, `True`
a fixed value where the group has no switch, `False` a documented per-value unsupported case.

**Affected**: `RedundancyGroup`, `RedundancyState`, `GatewayRedundancy.list_groups`, `get_group`,
`set_group`, `get_group_status`. `GatewayRedundancy` is composed by the managed router (8
families) and the managed switch (7, of which 6 implement it). No `testoperations` operation
reads them (`packages/testoperations/src`).

Reference drivers:

| Set | Read and write the switch | Read `True`, refuse `False` |
| --- | --- | --- |
| Router (8) | 5: 2 that leave a held-off group out now list it; 1 that raises now lists it; 2 that list it as running now report it | 3 (all 3 trigger families) |
| Routing switch (6) | 4: 1 that leaves it out now lists it; 2 that raise now list it; 1 that lists it as running now reports it | 2: 1 with no form; 1 whose form is not established, until a cited page shows one |

Status: the drivers that fill `INIT` keep filling it from the device's status report; the 1
router family's driver that folds the group's configuration flag into `INIT` reads its status
from the device's running flags only.

*Read results that change on a released member.* `list_groups` (released) now lists a group held
switched off on the 3 families that left it out and the 3 that raised. On the 3 that listed it as
running, it now reads `enabled=False`.

*Consumer action.* None beyond the 0.14.0 construction of `RedundancyGroup`, which already names
its keyword-only fields. A test that switches a group off writes the read record back with
`enabled=False`.

*Driver authors.* No member is added. Migration line of the *Added* row: a driver whose family
has no switch reads `True` and refuses `False` per value; one whose family has it reads and
writes it; none may ignore the field.

*Device checks* (until each is made, the driver acts as stated): the default of the switch on
creation through the REST interface of 1 switch family (every write sends the state); whether 1
switch family keeps the pair's members while its switch is off (a pair whose answer names its
members reads `enabled=False`; one that names none reads as no group, as today); the printed form
and status word of a group switched off on 2 router families (the driver reads the documented
form); the switch for a group that owns its address on 1 router family (refused per value
there).

**Neutrality evidence**: "—" means the family has no administrative switch for the group.
Evidence levels as in P6.

| Family (protocol) | The group's own switch | Source | Level |
| --- | --- | --- | --- |
| IOS-XE (HSRP) | — (the command index lists no `standby … shutdown`); a conditional "HSRP Group Shutdown", "configure an HSRP group to become disabled (its state changed to Init) instead of having its priority decremented when a tracked object goes down", follows the tracked object (not mapped) | First Hop Redundancy Protocols Command Reference; FHRP Configuration Guide, HSRP | page |
| Comware 7 (VRRP) | `vrrp vrid … shutdown`, "to disable an IPv4 VRRP group", default enabled; "the VRRP group stays in Initialize state, and its configurations remain unchanged"; `display vrrp verbose` prints "Admin Status" apart from "State" | Command Reference, 07-VRRP commands | page |
| VRP (VRRP) | — (the `vrrp vrid` commands of §20.6 are authentication, preemption, priority, timer, track, version and virtual address) | Command Reference (Issue 15) §20.6 | page |
| OneOS6 (VRRP) | — (the VRRP chapter's forms are preemption, authentication and debug) | Data Book, §8.16 | page |
| Junos OS (VRRP) | `deactivate` of the group statement; a per-group `disable` statement not established | CLI User Guide, "Deactivate and Reactivate Statements" | page (general mechanism) |
| SR OS (VRRP) | `interface … ipv4 vrrp … admin-state`: "Non-owner virtual router instances can be administratively disabled … When disabled, no VRRP advertisement messages are generated"; for an owner instance not established | MD-CLI Command Reference 25.3 | page |
| FortiOS (VRRP) | `config vrrp` `status`, default enable | FortiOS 7.2.0 CLI Reference, `config system interface` | driver |
| RouterOS (VRRP) | the VRRP interface's `disabled`: "the entry is inactive but kept in the configuration; such entries are flagged with X in listings"; the address entry on it has its own `disabled` (not mapped) | RouterOS Manual 7.26, CLI reference, `disabled` | page (general property) |
| Arista EOS (VARP, switch) | n.e. | — | n.e. |
| Aruba AOS-CX (VRRP, switch) | REST `admin_enable`, "Set this value to `true`, to activate the VR instance."; `preempt_disable` is set only "when … `admin_enable` [is] `false`" | AOS-CX 10.15 REST API, VRRP | page |
| Catalyst 9300 IOS-XE (HSRP, switch) | as IOS-XE | the IOS-XE references | same OS |
| FortiSwitch (VRRP, switch) | `config vrrp` `status`, default enable | FortiSwitchOS CLI Reference | driver |
| Junos OS on EX (VRRP, switch) | as Junos OS | as Junos OS | same OS |
| Meraki MS (warm spare, switch) | `enabled`, "Enable or disable warm spare for a switch" | Dashboard API v1 (OpenAPI specification) | driver |

On every family with the switch, the group stays in the configuration and stops taking part by
the operator's setting: one meaning.

Corpus impact: the group's own switch is documented on 9 of 14 reviewed families (5 page, 1
same OS, 3 driver), on 5 of 8 router families and 0 of 3 trigger families: core threshold not
met. The field is read on 14 of 14, and `False` is a documented per-value refusal on 5.

Out of this item: a virtual address held switched off on its own (1 family) stays plugin-local;
that family's read keeps raising over it. A tracked object that puts a group into its initial
state (2 families, same operating system) is operational and has no member. A statement above
the group kept without being applied, on the 1 operating system with that mechanism, is another
object. Nothing here states what a family's device does to the group when its interface is
switched off, or to other objects when the group is.

Question 8 (every write verifiable): `set_group` writes `RedundancyGroup.enabled`; `get_group`
and `list_groups` are its paired reads. `get_group_status` is the observation of the group's
state, a read only.

### P9 — capability protocols `ReachabilityProbe`, `FlowExport`: the object's own state

**Item**: `P9` — capability protocols (`ReachabilityProbe` and `FlowExport`, both new in 0.14.0;
models `ProbeConfig`, `ProbeVerdict`, `ProbeState` and `FlowExportConfig`, new in 0.14.0, in
`testprotocols.models.router`).

Neither capability is released. `CHANGELOG.md` lists both protocols and their models under
`[Unreleased]`, *Added*, and `reachability_probe.py` and `flow_export.py` do not exist at the
tag `v0.13.0`. Every change in this item is to unreleased text.

**Need**:

*The probe.* On every reviewed router family, a probe can be held in the configuration and not
run: an operation with no schedule, a test instance not started, a test or monitor whose own
switch is off. The device keeps it, and a write starts it again. The capability does not let a
probe be anything but running. The module says "a probe the device keeps running"; `set_probe`
says "leaves it running until it is removed"; `ProbeConfig` says "A probe the device keeps
running". Yet `list_probes` says "Return every probe the device holds". Of the 8 router families,
with a probe held and not running: 5 list it as if it ran, and 3 leave it out (`KeyError` on
`get_probe`, its name refused by `set_probe`). The verdict misleads too. `ProbeVerdict.PENDING`
is "the probe is held and has produced no result yet", and 2 families read it for a probe that
will never produce one. A test cannot hold a probe off and start it again, so it cannot take a
bound route's probe out of use other than by removing it, which `remove_probe` refuses while a
route follows the probe.

*The export.* On 2 of the 7 router families that implement `FlowExport`, the export to a
collector can be switched off by the collector's own setting and kept. Both read it as `None`,
the value `get_flow_export` gives "when none is configured". A test that switched an export off
cannot tell it from one removed.

*What was checked.*

- `ProbeConfig` (`name`, `target`, `source`, `interval_s`, `timeout_ms`, `vrf`): no field
  states whether the probe runs.
- `ProbeState.verdict` / `ProbeVerdict`: results, read only. `PENDING`'s "yet" states a result
  that is coming, which is false for a probe that does not run. `None` already means "the family
  publishes no verdict of its own".
- `ReachabilityProbe.remove_probe`: a removal, not a held state.
- `FlowExportConfig` (`collector_address`, `collector_port`, `protocol`, `interfaces`, `source`,
  `sampling_rate`): no field states the export's own switch.
- `FlowExport.get_flow_export`: "Return the configured export; ``None`` when none is
  configured." A held, switched-off export is configured.

**Proposed design**:

```python
@dataclass(frozen=True)
class ProbeConfig:
    name: str
    target: str
    source: str | None = None
    interval_s: int = 60
    timeout_ms: int | None = None
    vrf: str | None = None
    enabled: bool = field(default=True, kw_only=True)  # True = held scheduled to run


class ProbeVerdict(StrEnum):
    REACHABLE = "reachable"
    UNREACHABLE = "unreachable"  # the probe ran and found the target unreachable
    NOT_REACHED = "not_reached"  # the family's word covers unreachable and no result
    NO_RESULT = "no_result"  # the device reports no current result for the probe
    UNKNOWN = "unknown"  # a word the driver does not recognise


@dataclass(frozen=True)
class FlowExportConfig:
    collector_address: str
    collector_port: int
    protocol: FlowExportProtocol
    interfaces: tuple[str, ...]
    source: str | None = None
    sampling_rate: int | None = None
    enabled: bool = field(default=True, kw_only=True)  # the export's own switch
```

Both records are frozen dataclasses with positional fields. Each new field is keyword-only (rule
(g)), defaulted, and comes last. Neither is part of a key: a probe is still identified by
`name`, and the export is one per device.

*The probe's setting apart from what the device finds.*

- `ProbeConfig.enabled` is administrative, the caller's choice, read from the configuration
  alone. `True`: the device holds the probe scheduled to run, starting now. `False` means one
  thing: the device holds the probe in its configuration and not scheduled to run (no schedule,
  or its own switch off).
- What the device finds is operational and read only. Whether the probe is running now, and
  what it found, belong to `ProbeState`, never to `enabled`.

The families document a start time or trigger, a lifetime, a single run and an age-out beside
the switch. These are settings of their own: the record does not report them, and `set_probe`
never sets them. A probe whose schedule holds a start time or a trigger other than "now" is one
the boolean cannot state: it is neither held starting now nor held not scheduled. `get_probe`
and `list_probes` raise naming it ("Ambiguous object"), and `set_probe` of that name is
refused per value, naming it. The reading is by configuration: it holds before the start time
has passed and after, and before the trigger has fired and after; nothing in the field depends
on the time or on an event. A probe held scheduled to run, starting now, reads `True` whatever
lifetime, single run or age-out it holds beside, and those settings keep the treatment the
contract gives a setting the record does not report, as today. The schedule settings are a
proposal of their own before this release (Out of scope), after which such a probe is reported
and the raise goes.

*The verdict of a probe that is not running* ("Values carry their meaning"). It produces no
result, and no result is coming. `PENDING` cannot say that without a second meaning, so it is
renamed `NO_RESULT`, with one meaning: the device reports no current result for the probe. The
same value covers a probe that has not produced its first result and one that does not run;
whether one can come is the probe's setting (`ProbeConfig.enabled`), not the verdict.

- `NOT_REACHED` keeps its role for a family whose word covers "unreachable" and "no result".
- `UNREACHABLE` is never read for a probe that may not have run, as today.
- A driver never derives the verdict from `enabled`.
- On a family whose status output prints nothing for a probe that does not run, the verdict is
  `NO_RESULT`: the device reports no result for it.

*`FlowExportConfig.enabled`.* The export's own switch, as configured: the switch of the record's
collector, or target. `False` means one thing: the device holds the export to that collector in
its configuration, switched off by the collector's own setting. `True` otherwise. That includes a
family whose export has no such setting, where `True` is a true statement. A held-off export
reads as its record with `enabled=False`, never `None`. `None` keeps one meaning: no export is
configured.

*The configuration mechanism of the 1 reviewed operating system that can keep a statement
without applying it* (it refuses `FlowExport`). A probe statement kept so reads `enabled=False`,
and the write flips it.

*Writes.*

- `set_probe` writes `enabled`: `False` holds the probe not scheduled to run, or creates it so;
  `True` schedules it to run, starting now, in the form `set_probe` writes today. Writing back
  what was read sends nothing for it. A write to a probe whose schedule holds a start time or a
  trigger other than "now" is refused per value (`NotSupportedError`), naming the probe.
- `set_flow_export` writes `FlowExportConfig.enabled` the same way.
- A family without the switch refuses `False` per value (`NotSupportedError`) before anything is
  sent, and reads `True`.
- `set_probe` with `enabled=False` is not refused while a static route follows the probe; only
  the removal is (`remove_probe`).

*Device-wide services.* A device-wide probe client or flow service is another object. It plays
no part in a probe's or an export's read or write: a driver neither reads it to decide either
record's fields nor writes it. A member of their own is a new member and needs the core
threshold. The probe client is documented on 2 of 8 router families and 0 of 3 trigger families.
The flow service is documented on 2 of 7 and 0 of 3. Both fall below the threshold and stay
plugin-local, each with a `GAPS.md` pointer whose trigger is a cited page on a trigger family, or
a consumer that needs the switch.

*Docstring sentences* (all unreleased; each is edited in place).

- `reachability_probe.py`, module: "Reachability probe template — a probe the device keeps
  running, and its verdict." becomes "Reachability probe template — a probe the device holds,
  scheduled to run or not, and its verdict." "In scope: an ICMP-echo probe the device configures
  and keeps running until it is removed" becomes "In scope: an ICMP-echo probe the device
  configures and holds until it is removed, scheduled to run or not".
- `set_probe`: "The member creates or replaces the probe ``probe.name`` and leaves it running
  until it is removed." becomes "The member creates or replaces the probe ``probe.name`` and
  schedules it to run, or holds it not scheduled, as ``probe.enabled`` says, until it is removed.
  It sets no start time or trigger, lifetime, single run or age-out. A family that cannot hold a
  probe not scheduled refuses ``enabled=False`` per value. A write to a held probe whose schedule
  holds a start time or a trigger other than "now" is refused per value
  (``NotSupportedError``), naming the probe. The write is not refused while a static route
  follows the probe."
- `list_probes`, added: "A probe held not scheduled to run is listed, with ``enabled=False``. A
  probe whose schedule holds a start time or a trigger other than "now" cannot be stated by
  ``enabled``: the read raises naming it (``get_probe`` likewise), whether or not the time has
  passed or the trigger has fired."
- `ProbeConfig`: "A probe the device keeps running, as ``ReachabilityProbe`` writes and reads it."
  becomes "A probe the device holds, as ``ReachabilityProbe`` writes and reads it." Added:
  "*enabled* is the caller's choice, read from the configuration: ``True`` means the device
  holds the probe scheduled to run, starting now; ``False`` means it holds the probe not
  scheduled to run (no schedule, or its own switch off). A probe whose schedule holds a start
  time or a trigger other than "now" cannot be stated by it: ``get_probe`` and ``list_probes``
  raise naming it, and ``set_probe`` of that name is refused per value. A lifetime, a single run
  and an age-out are settings of their own, which this record does not report and
  ``ReachabilityProbe.set_probe`` never sets. Whether the device is running the probe now, and
  what it found, are read through ``ReachabilityProbe.get_probe_state``. It is not part of the
  key."
- `ProbeVerdict`, `ProbeState` and `get_probe_state`: every "``PENDING``: the probe is held and
  has produced no result yet" and "``PENDING`` means the probe is held and has produced no result
  yet" becomes "``NO_RESULT``: the device reports no current result for the probe, whether it has
  not produced its first one or does not run (``ProbeConfig.enabled``)". "``ProbeVerdict.PENDING``
  while the probe has produced no result yet" becomes "``ProbeVerdict.NO_RESULT`` while the
  device reports no result". In the rule for a word covering two results, "``PENDING`` where that
  value shows none" becomes "``NO_RESULT`` where that value shows none". `NOT_REACHED`'s "and 'the
  probe has produced no result yet'" becomes "and 'no result'".
- `StaticRoute.probe` (`models/sdwan_appliance.py`): "``ProbeVerdict.PENDING``" becomes
  "``ProbeVerdict.NO_RESULT``". No other word changes; this item does not touch what that
  docstring says about the route.
- `FlowExport.get_flow_export`, added: "An export held switched off is configured: it reads as
  its record with ``enabled=False``, never ``None``."
- `FlowExport.set_flow_export`, added: "``enabled=False`` writes the export held switched off;
  a family whose export has no such switch refuses it per value."
- `FlowExportConfig`, added: "*enabled* is the export's own switch as configured, that of the
  record's collector: ``False`` means the device holds the export to it switched off by its own
  setting; ``True`` otherwise, also on a family whose export has no such setting. A device-wide
  flow service is not the export's."

Choices of the author:
- `PENDING` is renamed `NO_RESULT`, with the meaning "no current result". One alternative keeps
  the name `PENDING` with that meaning; the cost is a name that says a result is coming. Another
  keeps `PENDING` for a running probe and adds `NOT_RUNNING`; the cost is a value no reviewed
  family's cited output is shown to print apart from "no result", and a third value for the
  words that cover both.
- The probe's operational run state (running now or not) gets no field. The alternative is a
  `ProbeState` field with an enum; the cost is a field no reviewed family's cited page shows a
  read for.
- `ProbeConfig.enabled` is a boolean, `True` "held scheduled to run, starting now", and a probe
  whose schedule holds a start time or a trigger other than "now" makes the read raise and the
  write refuse (the maintainer's decision of 2026-12-22). The alternative is a tag or an enum
  member of its own for "held with a deferred start"; the cost is a value added now that the
  proposal on the schedule settings, due before this release, would replace. The schedule
  settings themselves are that proposal (Out of scope).
- The export's field is the collector's own switch, and the device-wide flow service is another
  object. The alternative puts the device-wide switch on the record; the cost is a field that
  also stops collectors the record does not report.

**Mechanism**: extend

The two protocols and their records are new in 0.14.0: unreleased; edited in place, for every
symbol of this item: `ProbeConfig.enabled`,
`ProbeVerdict.NO_RESULT` (formerly `PENDING`), `FlowExportConfig.enabled`, and the sentences of
`reachability_probe.py`, `ReachabilityProbe.set_probe`, `list_probes`, `get_probe_state`,
`ProbeConfig`, `ProbeVerdict`, `ProbeState`, `StaticRoute.probe`, `FlowExport.set_flow_export`,
`get_flow_export` and `FlowExportConfig`. No rung of the ladder applies to unreleased text.
Measured as if released, the two fields would be `defaulted field` (rung 3): a driver cannot
report a state the record has no field for, and no member is needed, because `set_probe` and
`get_probe`, `set_flow_export` and `get_flow_export` already carry the object.

**Placement**: **promote** (maintainer change) — `testprotocols.models.router` (`ProbeConfig`,
`ProbeVerdict`, `ProbeState`, `FlowExportConfig`), `testprotocols.reachability_probe`,
`testprotocols.flow_export`, `testprotocols.models.sdwan_appliance` (`StaticRoute.probe`). The
device-wide probe client and flow service stay plugin-local, with the triggers above.

*Core threshold* (every trigger family and 5 of 8 router families). The probe's switch is held
on 8 of 8 router families and 3 of 3 trigger families: core. The export's switch is held on 2 of
the 7 router families that implement `FlowExport` and 0 of 3 trigger families: below. It is
placed as `StaticRoute.enabled` was (the static-route base fields proposal, P2): read on every
family, `False` a documented per-value unsupported case.

**Affected**: `ReachabilityProbe` and `FlowExport` are composed by the managed router only (8
families; 1 refuses `FlowExport`). No `testoperations` operation reads `ProbeConfig`,
`ProbeVerdict` or `FlowExportConfig` (`packages/testoperations/src`). No released member, field,
value or sentence changes, so no consumer of 0.13.0 is affected.

Reference drivers:

| Symbol | Read and write the switch | Read `True`, refuse `False` |
| --- | --- | --- |
| `ProbeConfig.enabled` | 8: 5 that list a probe held not running as if it ran now report it; 3 that leave it out now list it | 0 |
| `FlowExportConfig.enabled` | 2: both read a held-off export as `None` today and now read its record | 5: 3 with no form; 2 whose form is not established, until a cited page shows one |
| `ProbeVerdict.NO_RESULT` | 2 that read `PENDING` for a probe that does not run now read `NO_RESULT`; 2 that read `NOT_REACHED` keep it | — |

*Driver changes that follow from "another object plays no part".*

- 1 router family's flow-export driver stops switching its device-wide flow service on with an
  export write. It also stops reading a switched-off service as the remains of its own
  interrupted write (`None`). An interrupted write is the state "the steps applied before the
  rejection" that `set_flow_export` already states.
- 1 router family's driver stops refusing a new export while its device-wide flow service is
  switched off.

*A pending start.* On the 4 router families whose cited forms hold a start time or a trigger
other than "now", a probe held so makes `get_probe` and `list_probes` raise naming it, and
`set_probe` of that name is refused per value, naming it; the drivers that read such a probe as
running or as not scheduled change. The raise holds by configuration, before and after the
time passes or the trigger fires. A lifetime, a single run or an age-out held beside a schedule
changes nothing in the field.

*Device checks* (until each is made, the driver acts as stated):

- The schedule forms on the 1 router family whose probe command reference could not be read;
  the driver reads and writes its sourced form.
- The switch of a probe entry on the 1 family whose probe page names no such property; the
  driver reads the general property of every entry, with an `unverified:` mark.
- The verdict word of a probe that does not run, on each family. A word the driver does not
  recognise reads `UNKNOWN`.
- The collector's switch and its print on the 2 export families; the driver reads the documented
  form, and on 1 of them the general property of every entry, with an `unverified:` mark.

**Neutrality evidence**: evidence levels as in P6.

*The probe* (8 router families).

| Family | Held scheduled to run, starting now (`True`) / not scheduled (`False`) | Other schedule settings (not mapped; a start time or a trigger other than "now" makes the read raise and the write refuse) | Source | Level |
| --- | --- | --- | --- | --- |
| IOS-XE | `ip sla schedule <n> … life forever start-time now` / no `ip sla schedule` | a start time (the read raises, the write is refused), a finite `life` | the driver's sourced IP SLA configuration; the IP SLA command reference could not be read (two fetches failed, 2026-12-18) | driver |
| OneOS6 | `rtr schedule <n> … start-time now` / no `rtr schedule` ("A scheduled session can be canceled with … `no rtr schedule <entry-number>`") | `start-time pending`, "waiting to be triggered via an event" (the default; the read raises, the write is refused); `life` ("default 3600 seconds"); `ageout`, after which "the probe will be deleted automatically" | Data Book, chapter "Response Time Reporter", `rtr schedule` | page |
| Comware 7 | `nqa schedule … start-time now lifetime forever` / no schedule ("Use undo nqa schedule to stop the operation"; default "No schedule is configured for an NQA operation") | a start time (the read raises, the write is refused), a finite `lifetime` | Command Reference, 02-NQA commands, `nqa schedule` | page |
| VRP | `start now` / no `start`, or `undo start`: "The undo start command stops a running NQA test instance" | `start at [ yyyy/mm/dd ] hh:mm:ss …` and `start delay { seconds second \| hh:mm:ss } …` (the read raises, the write is refused); an end time; "By default, the test instance stops automatically after test packets are sent"; `stop` | Command Reference (Issue 15) §23.7.95, §23.7.96; Configuration Guide of the same set, NQA test-instance configuration (the deferred forms) | page |
| Junos OS | the RPM test active / `deactivate` of the test statement: "Statements or identifiers marked as inactive do not take effect when you issue the commit command"; an RPM-specific switch not established | — | CLI User Guide, "Deactivate and Reactivate Statements" | page (general mechanism) |
| SR OS | SAA test `admin-state enable` with `continuous` / `admin-state disable`, the default | `continuous` off: one run ("Modifying this element toggles the admin-state of the parent element automatically") | MD-CLI Command Reference 25.3, `saa test` | page |
| FortiOS | `config system link-monitor` `status enable` / `status disable`, default enable | — | FortiOS 7.2.0 CLI Reference, `config system link-monitor` | driver |
| RouterOS | Netwatch entry `disabled=no` / `disabled=yes`: "the entry is inactive but kept in the configuration; such entries are flagged with X in listings"; the Netwatch page names no such property | — | RouterOS Manual 7.26, CLI reference, `disabled` | page (general property) |

The device-wide probe client: Comware 7 `undo nqa agent enable`, "disable the NQA client and stop
all operations being performed", default "The NQA client is enabled" (02-NQA commands,
`nqa agent enable`; page). Junos OS: `deactivate` of `services rpm` (the general mechanism;
page). SR OS: `configure saa` is a context with no `admin-state` (MD-CLI Command Reference 25.3;
page). VRP, OneOS6, IOS-XE, FortiOS and RouterOS: none found.

*The export* (7 router families; Junos OS refuses the capability).

| Family | The export's own switch (`enabled`) | Device-wide flow service (another object) | Source | Level |
| --- | --- | --- | --- | --- |
| SR OS | `cflowd collector … admin-state`, "Administrative state of the cflowd collector", default enable | `configure cflowd admin-state`, default enable; "Cflowd must be enabled on a global level. If cflowd is disabled, any traffic sampling instances are also disabled" | MD-CLI Command Reference 25.3, `cflowd`; Router Configuration Guide | page |
| RouterOS | the target's `disabled`, the general property: "the entry is inactive but kept in the configuration" | `/ip/traffic-flow` `enabled`, "Enable the service in /ip/traffic-flow" | RouterOS Manual 7.26, "Traffic Flow"; CLI reference, `disabled` | page (general property) for the target; page for the service |
| FortiOS | — (`config system netflow` holds `active-flow-timeout`, `collector-ip`, `collector-port`, `inactive-flow-timeout`, `interface`, `interface-select-method`, `source-ip`, `template-tx-*`; no status) | — | FortiOS 7.2.6 CLI Reference, `config system netflow` | page |
| Comware 7 | — (`undo ip netstream` on an interface is a removal; `enable` exists only in the aggregation view, another object) | — | Command Reference, 19-NetStream commands | page |
| VRP | — (`enable` is "the aggregation function in the aggregation view", another object) | — | Command Reference (Issue 15) §23.12.13 | page |
| IOS-XE | n.e. | n.e. | — | n.e. |
| OneOS6 | n.e. | n.e. | — | n.e. |

On every family with the probe's switch, the probe stays in the configuration and the operator's
setting keeps it from running: one meaning. On both families with the export's switch, the
export to that collector stays in the configuration and the collector's own setting stops it:
one meaning.

Corpus impact:

- The probe's switch is documented on 8 of 8 router families (4 page, 2 page through a general
  mechanism or property, 2 driver), and on 3 of 3 trigger families: core threshold met.
- The export's switch is documented on 2 of 7 (1 page, 1 page through a general property), and on
  0 of 3 trigger families: core threshold not met. The field is read on 7 of 7, and `False` is a
  documented per-value refusal on 5.
- The device-wide probe client (2 of 8, 0 of 3) and flow service (2 of 7, 0 of 3) fall below the
  core threshold for a new member: keep local.

Out of this item: the device-wide probe client and flow service stay plugin-local (2 families
each), with the triggers above. Removing an interface from the export (the only "off" form on 3
families) is a removal, not a held state. The probe's operational run state has no field (Choices
of the author). The schedule settings (a start time or trigger, a lifetime, a single run, an
age-out) have no field and are not written: a proposal of its own before this release (Out of
scope); until then a probe whose start time or trigger is other than "now" makes the read raise.
Nothing here states what a family's device does to a route that follows a probe, or to a track
that watches it, when the probe is held not running; `StaticRoute.probe` keeps its own
sentences.

Question 8 (every write verifiable): `set_probe` writes `ProbeConfig.enabled`; `get_probe` and
`list_probes` are its paired reads, and `get_probe_state` is the observation of the probe's
result, a read only. `set_flow_export` writes `FlowExportConfig.enabled`; `get_flow_export` is
its paired read.

### P10 — capability protocols `AccessLists` and `SwitchAcl`: a rule's own state

**Item**: `P10` — capability protocol (`AccessLists`, unreleased; `SwitchAcl`, released and
deprecated) and model (`SwitchAclRule`, released).

**Need**: an access list is ordered and the first matching rule decides. On some families a rule
can be switched off and kept in its place: it matches nothing, and traffic falls to the next rule.
`SwitchAclRule` has no field for that, so no read can report such a rule truthfully, and no write
can keep it. A test cannot see that a rule is off, cannot switch a rule off for one step and back,
and cannot write back what it read without changing the device.

Today, of the 8 router families, 3 hold a switch on a rule: 1 leaves a switched-off rule of its own
list out of the read and appends an allow-any rule after the rules (and raises over a list another
hand wrote), 2 raise naming the rule. Of the 7 switch families that implement the capability, 3
hold the switch, and all 3 read a switched-off rule as in use; on 2 of them writing the read back
creates the rule in use. On 2 router families the read appends the allow-any rule over an entry
that does not match (a switched-off rule on 1, an entry without an action on the other) while the
list is still closed; writing that read back writes an explicit allow-any rule and opens a binding
the device had closed.

*What was checked.*

- `SwitchAclRule` (`models/switch.py`): `action`, the match fields, `comment`, the port forms. No
  state.
- `AccessLists.get_acl` names one off case only: "a closing element that is not an active
  deny-all". A switched-off rule in the middle of the list is not named, so drivers reach for the
  allow-any rule, which the docstring reserves for a binding that "lets unmatched traffic
  through". A closed binding then reads as open.
- `AccessLists.set_acl`: "Writing that read back gives the same read and the same traffic
  treatment". It does not hold once the allow-any rule stands for a rule that is off.
- `AccessLists.set_bound_list` is refused "while the slot holds … state the read cannot state":
  a binding's own state, not a rule's.
- `SwitchAcl.get_acl`: "Return the ordered ACL for *binding* / *direction*." Nothing on state.
- `docs/archetypes/README.md`, "Read and write reach": a parameter the record has no field for is
  neutral or meaning-changing. Under P1 an object's own state is no longer such a parameter where
  its record has a field ("Own state").

**Proposed design**: one field on the record, and the sentences of `AccessLists` that compute the
open or closed end of a list, restated so that only the rules that are on decide it.

```python
@dataclass
class SwitchAclRule:
    action: RuleAction
    protocol: RuleProtocol = RuleProtocol.ANY
    src_mac: str | None = None
    dst_mac: str | None = None
    vlan: int | None = None
    src_cidr: str = "any"
    dst_cidr: str = "any"
    src_port: str | None = "any"
    dst_port: str | None = "any"
    comment: str = ""
    src_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    dst_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    enabled: bool = field(default=True, kw_only=True)  # the rule's own administrative state
```

*Meaning.* `enabled` is the rule's administrative state as configured. `False`: the device holds
the rule in its list switched off; it keeps its place and matches nothing. `True` otherwise, on
every family. On a family whose rules have no switch, `True` is a true statement. The field states
configuration, not effect: a rule that is on in a list bound nowhere, or in a binding held off,
reads `True`.

*Not mapped to it.* An entry tied to a time range (it matches only within its window), and an
entry the device marks as not in use for a reason of its own, are not `enabled=False`. The first
is a setting the record has no field for, of the meaning-changing kind ("Read and write reach":
it narrows what the rule matches): `get_acl` gives no way to see an entry left out, so the read
raises over it, naming it ("Ambiguous object"), and `set_acl` of the binding is refused per value
while its list holds one. The second is an operational finding of one family (Out of this item).

*Reads.* Every rule the list holds is reported in its place in the order with its state; a rule
that is off is never left out. The driver's own closing element is stripped while it is on; held
off, it is reported in its place as the deny-all rule it is, with `enabled=False`.

*Writes.* A whole-list write writes each listed rule's state as given, at its place. The state is
part of the rule's record, not of its key or of its position. Writing back what was read keeps an
off rule off, in its place. A family whose rules have no switch refuses `enabled=False` per value
(`NotSupportedError`) before anything is sent; the driver's own closing element is always written
on.

*The open or closed end.* Whether the binding lets unmatched traffic through is decided by the
rules that are on, the binding and the device: a rule that is off neither opens nor closes it, and
no allow-any rule is ever appended over it.

*Docstring sentences.*

- `SwitchAclRule`, a new paragraph after the port paragraphs: "``enabled`` is the rule's own
  administrative state. ``False`` means the device holds the rule in its list switched off: it
  keeps its place and matches nothing. ``True`` otherwise, also on a family whose rules have no
  such switch. A read reports every rule with its state, a rule that is off in its place; a
  write of a list writes each rule's state as given (``AccessLists.set_acl``, and the deprecated
  ``SwitchAcl.set_acl``). A family whose rules have no switch refuses ``False`` per value. The
  state is not part of the rule's key, nor of its place in the order. It is not whether the rule
  takes effect."
- `testprotocols.access_lists`, module docstring (unreleased; edited in place): "and the read
  strips that element" becomes "and the read strips that element while it is on". After "A
  binding left open to unmatched traffic reads back with a trailing allow-any rule, so a read of
  the written rules does not match them." is added: "A rule held switched off keeps its place and
  is reported there with its state; it neither opens nor closes the binding."
- `AccessLists.get_acl` (unreleased; edited in place). Today: "The driver's closing element is not
  returned. When the binding holds rules but lets unmatched traffic through anywhere — an address
  family left unbound, a missing or empty list, a closing element that is not an active deny-all,
  or a device default that passes unmatched traffic — the rules are followed by an allow-any rule,
  so a read after a write does not match the rules written. A binding with no filter reads back
  empty." It becomes: "Every rule the list holds is returned in its place in the order, with its
  own state (``SwitchAclRule.enabled``); a rule that is off is returned, never left out. The
  driver's closing element is not returned while it is on; held off, it is returned in its place
  as the deny-all rule it is, with ``enabled=False``. When the binding holds rules but lets
  unmatched traffic through anywhere — an address family left unbound, a missing or empty list, a
  list that no deny-all rule that is on closes where the device does not discard what reaches the
  end of a list, or a device default that passes unmatched traffic — the rules are followed by an
  allow-any rule, so a read after a write does not match the rules written. Only the rules that
  are on count for this: a rule that is off neither opens nor closes the binding, and no allow-any
  rule is appended because of it. An entry tied to a time range holds a setting the record has no
  field for, of the meaning-changing kind (``docs/archetypes/README.md``, "Read and write reach"):
  the read raises over it, naming it ("Ambiguous object"). A binding with no filter reads back
  empty."
- `AccessLists.set_acl` (unreleased; edited in place). Today: "An open binding, one that lets
  unmatched traffic through, reads back as its rules followed by an allow-any rule. Writing that
  read back gives the same read and the same traffic treatment, the open end written as an
  explicit allow-any rule (the driver's closing deny-all then follows it and matches nothing)." It
  becomes: "Each rule is written with its own state (``SwitchAclRule.enabled``) at its place in
  the order; the state is part of the rule's record, not of its key or its place. A family whose
  rules have no such switch refuses ``enabled=False`` per value (``NotSupportedError``) before
  anything is sent. The driver's closing element is always written on. An open binding, one that
  lets unmatched traffic through, reads back as its rules followed by an allow-any rule. Writing
  that read back gives the same read and the same traffic treatment, the open end written as an
  explicit allow-any rule (the driver's closing deny-all then follows it and matches nothing); a
  rule that is off is written back off, in its place, and opens nothing. While the list bound to
  *binding* in *direction* holds an entry tied to a time range, the member is refused per value,
  naming the entry."
- `SwitchAcl`: no sentence changes. Its read and write carry the field through the record.

No released sentence is removed. The clause "a closing element that is not an active deny-all"
is unreleased.

Choices of the author:

- The field is keyword-only. Alternative: positional after `comment`, as `NatRule.enabled` is;
  cost: a later positional field could not follow it without a default.
- The driver's own closing element, held off, is reported as a deny-all rule with
  `enabled=False`. Alternative: never reported; cost: an object left out for its own state,
  against "Own state"; a write-back then writes no off rule and the read changes.
- An entry tied to a time range makes the read raise. Alternative: leave it out and append the
  allow-any rule, as 3 drivers do today; cost: the allow-any rule then means "the read cannot
  state an entry" as well as "the binding is open", and a write-back opens a closed binding.
  Second alternative: leave it out silently; cost: a read that looks complete and is not
  (question 12, "Partial reads").
- An entry held without an action (1 router family, whose documents call it inactive) is not
  `enabled=False` and makes the read raise. Alternative: report it `enabled=False`; cost: it
  claims one switch restores the rule, while the action is gone. Second alternative:
  `action: RuleAction | None`; cost: a retype of a released field, with its period.

**Mechanism**: defaulted field

Per symbol:


- `SwitchAclRule.enabled`: `defaulted field` (rung 3). No lower rung fits. *Driver-only*: a
  driver cannot report a state the record has no field for, and leaving the rule out is what
  "Own state" ends. *Reuse*: no field or member states it (Need). No member is added: both
  capabilities read and write whole lists, which carry the field.
- `AccessLists` module docstring, `get_acl`, `set_acl`: unreleased; edited in place.
- `SwitchAcl.get_acl`, `set_acl`: no change of text (`reuse` of the released pair, which carries
  the record).

It breaks no released caller: the field is keyword-only with a default that every existing
construction means. The obligation on a driver whose family has no switch, to refuse `False` per
value, is the migration line of the *Added* row, as for `StaticRoute.enabled`.

**Placement**: **promote** to `testprotocols` (`testprotocols.models.switch`,
`testprotocols.access_lists`).

*Core threshold* (every trigger family and 5 of 8 router families): the switch is held on 3 of 8
router families and on 0 of 3 trigger families: below the threshold. The field is still read
truthfully on every family, `True` being a fixed value where no switch exists, which is what
question 12 ("One meaning") asks of a field that makes an existing read unambiguous. `False` is a
documented per-value unsupported case on the families without the switch; none becomes a tier.

**Affected**: `SwitchAclRule`, read and written by `AccessLists` (composed by the managed router,
8 families) and by the deprecated `SwitchAcl` (composed by the managed switch, 9 families, of
which 2 refuse the capability whole).

Router drivers (8):

- 3 read and write the state: 1 stops leaving out its own switched-off rules and appending the
  allow-any rule over them, reports its own closing element held off as an off deny-all rule,
  and writes the state by its keep-and-skip mechanism instead of deleting the rule on a rebuild; 2
  report a switched-off rule instead of raising, and write the state instead of creating every
  rule in use.
- 5 read `True` and refuse `False` per value, a documented unsupported case. Of these, 1 stops
  appending the allow-any rule over an entry held without an action and raises over it instead.
- 3 whose entries can be tied to a time range raise over such an entry instead of appending the
  allow-any rule, and refuse `set_acl` per value while the list holds one.
- On the 1 operating system that can switch off a whole list or the statement that binds it,
  `get_acl` raises over a binding whose list or binding statement is held off, naming it, for a
  list the driver wrote as for one another hand wrote (today the first reads as an open binding).

Switch drivers (7 of 9): 3 read and write the state instead of reading a switched-off rule as in
use (2 of them stop creating it in use on a write-back); 4 read `True` and refuse `False` per value
(on 2 of them the absence of a switch is not established). 1 whose entries can be tied to a time
range raises over such an entry instead of reading it as always in use. 1 (the operating system
above) raises over a list or binding statement held off instead of reading its rules as in use.
The 2 that refuse the capability are unchanged.

`testoperations`: no operation reads `get_acl`, `get_bound_list` or `SwitchAclRule.enabled`.

Consumers: no construction changes. Results that change on a released member: on 3 switch
families `SwitchAcl.get_acl` reports a rule that read as in use with `enabled=False`, and writing
that read back keeps it off where 2 of them switched it on; on 1 switch family `SwitchAcl.get_acl`
raises over a time-ranged entry it reported as always in use, and on 1 over a list or binding
statement held off. `AccessLists` is unreleased.

**Neutrality evidence**: the rule's own switch. Evidence level: *page* (a cited page of the
family's own documentation), *same OS* (a page of the same operating system for another release
or platform), *driver* (cited by the reference driver only).

Router families:

| Family | Rule's own switch | Source | Level |
| --- | --- | --- | --- |
| IOS-XE | — (no keyword on an entry; `time-range` per entry, not mapped) | IOS command reference, `access-list` syntax | same OS |
| VRP | — (`time-range` per rule, not mapped: "the ACL using an active time range is inactive") | Command Reference, Security Commands, `rule (advanced ACL view)` | page |
| OneOS6 | — (`permit` / `deny` / `no …` with `sequence`) | Data Book 6.18, §6.6 IPv4 access lists | page |
| Junos OS | `deactivate` / `activate` of a term: kept, marked `inactive:`, "completely ignored and is not applied at all" | CLI Reference, `deactivate`; CLI User Guide, "Deactivating and Reactivating Statements and Identifiers in a Junos Configuration" | page |
| SR OS | — (no `admin-state` on an `ip-filter` entry; an entry with no `action` is "incomplete and inactive (an entry is not downloaded to the line card)", not mapped) | MD-CLI Command Reference 25.3; Router Configuration Guide, filter policies | page |
| Comware 7 | — (`time-range` per rule, not mapped) | 02-ACL commands, `rule`; Time range commands | page |
| FortiOS | policy `status {enable \| disable}`: "Enable or disable this policy.", default `enable`; local-in policy `status` likewise | FortiOS 7.6.6 CLI Reference, `config firewall policy`, `config firewall local-in-policy` | same OS |
| RouterOS | `disabled=yes` on a filter rule; kept and flagged `X`; `enable` reverses; the read-only `invalid` flag is not mapped | RouterOS Manual, "Scripting" (`disabled`), "Filter", "Simple queue" | page |

Switch families:

| Family | Rule's own switch | Source | Level |
| --- | --- | --- | --- |
| Junos OS on EX | as Junos OS | as Junos OS | same OS |
| FortiSwitch | policy `status {active \| inactive}`: "Make the ingress ACL policy active or inactive.", default `active` | FortiSwitchOS 7.6.7 CLI Reference, `config switch` | page |
| Omada | `status` on an ACL entry | Omada Open API reference 6.2.0 | driver |
| Catalyst 9200L | — (as IOS-XE; `time-range` per entry, not mapped) | the IOS-XE reference above | same OS |
| Meraki MS | — (rule fields `comment, policy, ipVersion, protocol, srcCidr, srcPort, dstCidr, dstPort, vlan`) | Dashboard API v1, "Update Network Switch Access Control Lists" | page |
| Arista EOS | not established | — | — |
| Aruba AOS-CX | not established | — | — |
| Aruba Instant On, UniFi | capability refused whole | — | — |

On every family with the switch, the rule stays in its list and in its place, and one command
restores it: one meaning. On Junos OS the switch is the operating system's general mechanism for
keeping a configuration statement without applying it.

6 of 15 reviewed families that implement a rule read document the form (router 3 of 8, 0 of 3
trigger families; switch 3 of 7); core threshold not met. A field, not a new member: `False` is a
per-value unsupported case on the other 9, on 2 of which the absence is not established.

Out of this item: a switch on a whole list (1 operating system, 2 families; and 1 router family's
management filter state) and a switch on the statement that binds a list (1 operating system, 2
families; and 1 router family whose binding is a jump rule with its own switch, on which the
binding pair is refused whole) stay plugin-local: below the core threshold, keep-local until a
trigger family documents the form or a test needs it; until then the read raises over them,
naming them. The operational "not in use" flag of 1 router family stays a raise. The item states
nothing about what a switched-off list or binding does to the traffic a rule would match.

Question 8 (every write verifiable): no write is added; `enabled` is written by
`AccessLists.set_acl` and `SwitchAcl.set_acl` and read by their `get_acl`.

### P11 — capability protocols of the firewalls: a rule's, a zone's and a pair's own state

**Item**: `P11` — capability protocols (`L3Firewall`, `L7Firewall`, `Firewall` with the inherited
`PacketFilter` members, `FirewallZones`: released; `HostFilter`: unreleased) and models (`L3Rule`,
`L7Rule`, `FirewallRule`, `PortMapping`, `Zone`, `ZonePolicy`: released; `HostBlock`: unreleased).

**Need**: on several families a firewall rule, a zone or a zone pair can be switched off and kept.
Five records hold the objects these capabilities read; two of them (`PortMapping`, `HostBlock`)
carry `enabled`, the others carry nothing. A test cannot see that a rule, a zone or a pair is off,
and a whole-list write cannot keep one off. Separately, three unreleased sentences of
`FirewallZones` refuse a zone write because another object, the device-wide zone firewall switch,
is off; P1 ("Own state") ends such refusals.

Today, per record:

- `L3Rule`: of the 5 SD-WAN appliance families, 2 hold a switch on a rule; both leave a
  switched-off rule out of the read and count it for placement, so a whole-list write is refused
  wherever it would remove it, and the caller cannot see why.
- `L7Rule`: 1 of 5 holds a switch (it leaves the rule out, as above).
- `FirewallRule`: of the 5 CPE gateway families, 4 hold a switch on a packet-filter rule; all 4
  read a switched-off rule as in use, in its place, and 2 of them write every new rule on.
- `Zone`: of the 13 families that implement zones (8 router, 5 CPE gateway), 2 hold a switch on a
  zone; both read a switched-off zone as in use.
- `ZonePolicy`: 5 families hold a switch on a pair (one of them in both sets): 3 raise over a pair
  held off, 1 leaves it out and switches it on when the pair is next written, 1 reads it as in use.

*What was checked.*

- `L3Rule`, `L7Rule` (`models/sdwan_appliance.py`), `FirewallRule`, `Zone`, `ZonePolicy`
  (`models/firewall.py`): no state field.
- `L3Firewall.set_outbound_rules`: "The write replaces and removes only what its read reports; an
  unreported entry is left alone, and a write that would have to remove it is refused per value".
  An off rule is an unreported entry today; under "Own state" it is reported.
- `PacketFilter.list_rules`: "Return all rules currently installed in *chain*, in evaluation
  order." `add_rule`: "*position* is 1-based". No sentence on a rule that is off.
- `PortMapping.enabled` with `Firewall.set_port_mapping_enabled` ("Enable or disable an existing
  port mapping without removing it.") and `HostBlock.enabled`: the form exists on these records;
  every CPE gateway family reads and writes the mapping's state, 4 of 5 the block's.
- `FirewallZones.add_zone`, `set_zone_defaults`, `set_forwarding`: "On a family that has a
  device-wide zone firewall switch, it is refused per value while the switch is off, naming
  ``set_zone_firewall_enabled``; it does not switch it on."
- `FirewallZones.remove_forwarding`: refused over "state the read cannot state (a pair switched
  off, say)".
- `testoperations.segmentation.find_matching_deny`: "Used to confirm an applied blocking rule is
  present in a read of the effective policy". It reads `L3Rule` lists.

**Proposed design**: `enabled` on each record where at least two reviewed families document the
form; a member, or a keyword of the existing write, that writes each new field the capability's
writes do not already carry; the three refusals over the zone firewall switch removed.

| Record | Families with the form | Field | Written by |
| --- | --- | --- | --- |
| `L3Rule` | 2 of 5 appliance | added | the three list writes of `L3Firewall` |
| `L7Rule` | 1 of 5 appliance | none: below the bar, the record stays as it is | — |
| `FirewallRule` | 4 of 5 CPE gateway | added | `add_rule`; `PacketFilter.set_rule_enabled`, new |
| `PortMapping` | 5 of 5 CPE gateway | exists | `set_port_mapping_enabled` |
| `Zone` | 2 of 13 (1 router, 1 CPE gateway) | added | `FirewallZones.set_zone_enabled`, new |
| `ZonePolicy` | 5 of 13 (4 of 8 router, 2 of 5 CPE gateway; one family is in both) | added | `FirewallZones.set_forwarding`, a new `enabled` keyword |
| `HostBlock` | 4 of 5 CPE gateway | exists; sentences added | `block_host` |

```python
# L3Rule, after traffic_logging
enabled: bool = field(default=True, kw_only=True)  # the rule's own administrative state
# FirewallRule, after dst_ports
enabled: bool = field(default=True, kw_only=True)
# Zone, after mss_clamping
enabled: bool = field(default=True, kw_only=True)
# ZonePolicy, after action
enabled: bool = field(default=True, kw_only=True)

# PacketFilter (testprotocols.packet_filter), new
def set_rule_enabled(self, chain: Chain, name: str, enabled: bool) -> None: ...

# FirewallZones (testprotocols.firewall_zones), new
def set_zone_enabled(self, name: str, enabled: bool) -> None: ...

# FirewallZones.set_forwarding, a changed signature (a new keyword-only parameter)
def set_forwarding(self, src_zone: str, dst_zone: str, action: DefaultAction | str,
                   *, enabled: bool = True) -> None: ...
```

*Meaning, for each.* `False`: the device holds the object in its configuration switched off. A
rule keeps its place in the evaluation order and matches nothing; a zone or a pair is kept with
everything it holds. `True` otherwise, on every family; on a family whose object has no switch it
is a true statement. The field states configuration, not effect. It is not part of the object's
key: a rule's name in its chain (`FirewallRule`), a zone's name, a pair's `(src_zone, dst_zone)`;
`L3Rule` has no key, and its state is not part of its position.

*Writes.*

- `L3Rule`: the three whole-list writes of `L3Firewall` write each rule's state as given, at its
  place. A rule that is off is reported, so a request that leaves it out removes it, as for any
  reported rule. A family whose rules have no switch refuses `enabled=False` per value
  (`NotSupportedError`) before anything is sent.
- `FirewallRule`: `add_rule` writes the state as given, so a rule can be created switched off.
  `set_rule_enabled(chain, name, enabled)` switches a held rule on or off in place, as
  `Firewall.set_port_mapping_enabled` does for a mapping: the rule keeps its place in the
  evaluation order and its other values. A family whose rules have no switch refuses
  `enabled=False` per value on both members, and `set_rule_enabled(…, True)` there sends
  nothing. Where a family changes a rule's state only by removing the rule and adding it again,
  "Read and write reach" applies: the driver carries the other values and the place across, and
  states the window in its `lossy:` line with the source (as P12 does for a NAT entry).
- `Zone`: `set_zone_enabled(name, enabled)` writes the zone's own switch and nothing else; the
  zone keeps its members and defaults. `add_zone` creates a zone that is on; every other write of
  this capability keeps a held zone's state ("Read and write reach"). A family whose zones have
  no switch refuses `enabled=False` per value, and `True` there sends nothing. The deprecated
  `create_zone`, which takes a `Zone`, delegates `enabled=False` to `set_zone_enabled` right
  after `add_zone` and before any interface or network is added, so the zone is never held on
  with members.
- `ZonePolicy`: `set_forwarding(src_zone, dst_zone, action, enabled=…)` writes the pair's own
  switch with its action: `False` creates the pair switched off or switches a held pair off,
  `True` (the default, rule (d)) creates it on or switches a held pair on. A family whose pairs
  have no switch refuses `enabled=False` per value. On a family that holds one switch for both
  directions of a pair, the pair is one device object: a write of `enabled` to one direction
  writes that one switch, and both directions read it.
- `HostBlock`: `block_host` writes the state as given; a family whose blocks have no switch refuses
  `enabled=False` per value.

*Docstring sentences.*

- `L3Rule`, a new paragraph after the logging paragraphs: "``enabled`` is the rule's own
  administrative state. ``False`` means the device holds the rule in its list switched off: it
  keeps its place and matches nothing. ``True`` otherwise, also on a family whose rules have no
  such switch. A read reports every rule in its place with its state; a write of a list writes
  each rule's state as given, and a family whose rules have no switch refuses ``False`` per value.
  The state is not part of the rule's place in the order. It is not whether the rule takes
  effect."
- `FirewallRule`, a new paragraph at the end: "``enabled`` is the rule's own administrative state.
  ``False`` means the device holds the rule in its chain switched off: it keeps its place in the
  evaluation order and matches nothing. ``True`` otherwise, also on a family whose rules have no
  such switch. ``add_rule`` writes it, and ``PacketFilter.set_rule_enabled`` switches a held
  rule; a family whose rules have no switch refuses ``False`` per value. It is not part of the
  rule's key, its name in the chain."
- `PacketFilter.add_rule`, after "``None`` appends at the end.": "*position* counts every rule
  ``list_rules`` reports, a rule that is off included." The sentence "every other *chain*
  parameter here is the same, except ``get_rule_counter_values``, which takes the bare enum"
  names ``set_rule_enabled`` beside ``get_rule_counter_values``.
- `PacketFilter.list_rules`, after "Return all rules currently installed in *chain*, in
  evaluation order.": "Each rule is returned with its own state (``FirewallRule.enabled``); a rule
  held switched off is returned in its place."
- `PacketFilter.set_rule_enabled`, new: "Switch the rule *name* in *chain* on or off in place,
  without removing it: it keeps its place in the evaluation order and its other values. Paired
  read: ``get_rule(chain, name).enabled``. Raises ``KeyError`` if no rule with that name exists
  in *chain*. A family whose rules have no switch refuses ``False`` per value
  (``NotSupportedError``) before anything is sent; ``True`` there sends nothing. Where the family
  changes a rule's state only by removing the rule and adding it again, the driver carries the
  rule's other values and its place across and states the window in its ``lossy:`` line. A write
  rejected at any step raises naming the step; the driver puts nothing back. The state is then
  the as-found rule where the family commits atomically, otherwise the steps applied before the
  rejection."
- `Zone`, a new paragraph at the end: "``enabled`` is the zone's own administrative state.
  ``False`` means the device holds the zone switched off, with its members and defaults; ``True``
  otherwise, also on a family whose zones have no such switch. ``list_zones`` and ``get_zone``
  report it; ``FirewallZones.set_zone_enabled`` writes it. ``add_zone`` creates a zone that is
  on, and every other write keeps the zone's state. It is not the device-wide zone firewall
  switch (``FirewallZones.get_zone_firewall_enabled``)."
- `ZonePolicy`, a new paragraph at the end: "``enabled`` is the pair's own administrative state.
  ``False`` means the device holds the pair's policy switched off; ``True`` otherwise, also on a
  family whose pairs have no such switch. ``list_forwarding`` reports it;
  ``FirewallZones.set_forwarding`` writes it with the pair's action. On a family that holds one
  switch for both directions of a pair, both directions read the same value."
- `FirewallZones.set_zone_enabled`, new: "Switch the zone *name* on or off, keeping its members
  and defaults; the member writes the zone's own switch only. Paired read:
  ``get_zone(name).enabled``. Raises ``KeyError`` if no zone with that name exists. A family whose
  zones have no switch refuses ``False`` per value (``NotSupportedError``) before anything is
  sent; ``True`` there sends nothing. A write rejected at any step raises naming the step; the
  driver puts nothing back. The state is then the as-found zone where the family commits
  atomically, otherwise the steps applied before the rejection."
- `FirewallZones.set_forwarding`, added: "*enabled* is the pair's own switch
  (``ZonePolicy.enabled``): ``False`` writes the pair held switched off, ``True`` writes it on.
  A family whose pairs have no switch refuses ``False`` per value. On a family that holds one
  switch for both directions of a pair, the write sets that one switch, which both directions
  read."
- `FirewallZones.create_zone` (deprecated), the delegation sentence gains, right after
  "``add_zone`` with the zone's three default actions": "then ``set_zone_enabled(zone.name,
  False)`` where the zone's ``enabled`` is ``False``, before any interface or network is added,
  so the zone is never on with members".
- `FirewallZones.add_zone`, `set_zone_defaults`, `set_forwarding`, removed in each (unreleased;
  edited in place): "On a family that has a device-wide zone firewall switch, it is refused per
  value while the switch is off, naming ``set_zone_firewall_enabled``; it does not switch it on."
- `FirewallZones.set_zone_firewall_enabled` (unreleased; edited in place). Removed: "Switching it
  off while zones are held is allowed: both are readable." and "``add_zone``,
  ``set_zone_defaults`` and ``set_forwarding`` do not switch it on: on a family that has the
  switch, each is refused per value while it is off, naming this member." Added in their place:
  "It writes the switch alone; no other member of this capability reads it or depends on it
  (``docs/archetypes/README.md``, "Own state")." Removed from the profile paragraph: "the zone
  writes' prerequisite refusal then names a device-side step, not this member: a profile holding
  the zone pairs, activated for both address families outside the contract."
- `FirewallZones.remove_forwarding` (unreleased; edited in place): "or state the read cannot state
  (a pair switched off, say)" becomes "or state the read cannot state".
- `HostBlock` (unreleased; edited in place), added: "``enabled`` is the block's own administrative
  state: ``False`` means the device holds the block switched off; ``True`` otherwise.
  ``block_host`` writes it; a family whose blocks have no such switch reads ``True`` and refuses
  ``False`` per value."
- `testoperations.segmentation.find_matching_deny`, added: "A rule whose ``enabled`` is ``False``
  is not a match: it is held and matches nothing."

`L7Rule` and `PortMapping` do not change. The sentences removed are all unreleased; no released
sentence is removed.

Choices of the author:

- The fields are keyword-only. Alternative: positional at the end, as `PortMapping.enabled` and
  `HostBlock.enabled` are; cost: a later positional field could not follow without a default.
- `PacketFilter.set_rule_enabled` takes the bare `Chain`, as `get_rule_counter_values` does: a
  new member carries no deprecated `str` form. Alternative: `Chain | str`, as the released members;
  cost: a form deprecated from its first release.
- The pair's switch is a keyword of `set_forwarding`, defaulted to `True` (rule (d)), not a
  member of its own. Alternative: `set_forwarding_enabled(src_zone, dst_zone, enabled)`; cost: a
  second writer of the pair's record, and a pair that cannot be created switched off in one
  write. Another alternative: `enabled: bool | None = None`, `None` keeping a held pair's state;
  cost: a missing value with a meaning of its own ("Omission").
- A pair that a family holds as several device rules, each with its own switch, reads
  `enabled=False` only where all are off and `True` only where all are on, and the read raises
  where they differ ("Ambiguous object"). Alternative: a third value; cost: an enum for one
  family's realisation.

**Mechanism**: extend

Per symbol:


- `L3Rule.enabled`, `FirewallRule.enabled`, `Zone.enabled`, `ZonePolicy.enabled`: `defaulted
  field` (rung 3). No lower rung fits: a driver cannot report a state the record has no field for,
  and no field or member states it.
- `PacketFilter.set_rule_enabled`: `extend` (a new member on a released capability). No lower
  rung fits: `add_rule` writes a rule's state only when it creates the rule, and no member
  changes a held rule. *Breaking for driver authors*: every implementer of `PacketFilter` adds
  the member, or the one-line stub raising `NotSupportedError`. The CPE gateway families
  implement it; the client, infrastructure and WAN device types, and the older CPE archetype
  through `Firewall`, whose families this proposal has not reviewed, add the stub until their
  families are reviewed.
- `FirewallZones.set_zone_enabled`: `extend`, for the same reason: no member writes a held
  zone's state. *Breaking for driver authors*: every implementer of `FirewallZones` adds the
  member or the stub; the managed router and CPE gateway families implement it, the older CPE
  archetype adds the stub.
- `FirewallZones.set_forwarding`, the *enabled* keyword: `extend` (a changed signature of a
  released member, on the precedent of `AaaClient.add_server(protocol=)`). A structural protocol
  is met only by an implementer that accepts the keyword; the migration line is "accept
  `enabled`; refuse `False` per value where the family's pairs have no switch". A released
  caller that does not pass it writes the pair on (rule (d)).
- The sentences of `PacketFilter.add_rule`, `list_rules` and `FirewallZones.create_zone`: part of
  the defaulted field; they state how the new field is counted, read, refused and delegated, and
  change no released meaning (`add_rule` counted such a rule already on every family that holds
  one).
- `FirewallZones` sentences on the zone firewall switch and on `remove_forwarding`; `HostBlock`:
  unreleased; edited in place.
- `L7Rule`, `PortMapping`: no change (`reuse`).
- `find_matching_deny`: its signature and its result on every family stay as they are (the rules
  it now skips were left out of the read before); a *Changed* entry.

No released caller's construction breaks: every field is keyword-only with the default every
existing construction means. The obligation on a driver whose family has no switch, to refuse
`False` per value, is the migration line of each *Added* row.

**Placement**: **promote** to `testprotocols` (`testprotocols.models.sdwan_appliance`,
`testprotocols.models.firewall`, `testprotocols.models.cpe_gateway`,
`testprotocols.packet_filter`, `testprotocols.firewall_zones`) and `testoperations`
(`testoperations.segmentation`).

*Core threshold.* `L3Rule`: 2 of 5 appliance families, below. `FirewallRule`: 4 of 5 CPE gateway
families and both trigger families, at or above. `Zone`: 1 of 8 router (0 of 3 trigger) and 1 of 5
CPE gateway (1 of 2 trigger), below. `ZonePolicy`: 4 of 8 router (1 of 3 trigger) and 2 of 5 CPE
gateway (1 of 2 trigger), below. Each field is still read truthfully on every family, `True`
being a fixed value where no switch exists, and `False` is a per-value unsupported case there;
none becomes a tier. The writes: `set_rule_enabled` writes a field that meets the core threshold
on the CPE gateway set (4 of 5, both trigger families). `set_zone_enabled` and the *enabled*
keyword of `set_forwarding` are the paired writes of the `Zone` and `ZonePolicy` fields ("Read
and write reach": a paired read and write reach the same parameters), placed as the fields are:
every family implements them, and `False` is a documented per-value refusal where the family
has no switch (rule (b)); no tier.

**Affected**: `L3Rule` (`L3Firewall`, SD-WAN appliance, 5 families), `FirewallRule` and
`PacketFilter` / `Firewall` (CPE gateway, 5; also the client, infrastructure and WAN device
types and the older CPE archetype, outside the reference corpus), `Zone` and `ZonePolicy`
(`FirewallZones`: managed router 8, CPE gateway 5; also the older CPE archetype), `HostBlock`
(`HostFilter`, CPE gateway 5). *Breaking for driver authors*: `PacketFilter` implementers add
`set_rule_enabled` or the stub; `FirewallZones` implementers add `set_zone_enabled` or the stub,
and accept `enabled` on `set_forwarding`.

- Appliance drivers (5): 2 report a switched-off rule in its place and write the state, instead of
  leaving it out and counting it for placement; 1 refuses `False` per value (no switch); 2 refuse
  it per value until the form is established.
- CPE gateway drivers, rules (5): 4 read the state instead of reading a switched-off rule as in
  use, `add_rule` writes it (2 of them stop writing every rule on), and `set_rule_enabled`
  switches a held rule; 1 holds no packet-filter rule of this kind, reads `True` and refuses
  `False` per value on both members.
- Zones and pairs (13): a zone held off reads `enabled=False` on 2 families instead of in use,
  and `set_zone_enabled` writes it there; the other 11 refuse `False` per value. A pair held off
  is reported on 5 instead of raising (3), being left out (1) or read in use (1), and
  `set_forwarding` writes its state there; the other 8 refuse `enabled=False` per value. 1 router
  family's `set_forwarding` writes the state it is given where it switched a held-off pair on
  unasked; on the family whose pair is several device rules, a pair whose rules differ in state
  raises, and a write sets every rule of the pair. The 2 router drivers that refuse zone writes
  while the device-wide switch is off stop refusing and send the write; a device's refusal is a
  rejection error (the 1 CPE gateway family with the switch refuses the zone writes whole,
  unchanged).
- Host blocks (5): no driver change; 1 already refuses `enabled=False` per value.

`testoperations`: `segmentation.find_matching_deny` reads `L3Rule` lists and skips a rule that is
off; `build_deny_rule` builds a rule that is on, unchanged. No other operation reads these members.

Consumers: no construction changes. Results that change on released members: on 2 appliance
families `get_outbound_rules`, `get_inbound_rules` and `get_vpn_rules` list rules they left out,
with `enabled=False`, and a whole-list write that omits such a rule removes it where it was
refused; on 4 CPE gateway families `list_rules` and `get_rule` report a rule that read as in use
with `enabled=False`; `list_zones` and `list_forwarding` report zones and pairs held off with
`enabled=False` where they were read as in use, left out or raised over. Released write whose
effect changes (rule (d)): `set_forwarding` called without `enabled` on a pair held switched off
writes it on; a test that keeps a pair's state passes the `enabled` it read. On the 1 family
that holds one switch for both directions of a pair, that default also switches on the other
direction held off: `set_forwarding(B, A, action)` without `enabled` switches the pair (A, B)
on too, and `list_forwarding` then reports both directions changed, as the released docstring
states for the action written to the other direction.

**Neutrality evidence**: evidence levels as in P10 (*page*, *same OS*, *driver*); *source* marks
the project's own published source code, fetched.

`L3Rule` and `L7Rule`, SD-WAN appliance families:

| Family | Rule's own switch | Source | Level |
| --- | --- | --- | --- |
| Catalyst SD-WAN | not established | — | — |
| FortiGate | policy `status {enable \| disable}`: "Enable or disable this policy.", default `enable` (L3); application-control list entries (L7): not established | FortiOS 7.6.6 CLI Reference, `config firewall policy` | same OS |
| Meraki MX | — (rule fields `policy, protocol, srcCidr, destCidr, comment, srcPort, destPort, syslogEnabled`) | Dashboard API v1, "Update Network Appliance Firewall L3 Firewall Rules" | page |
| Prisma SD-WAN | security rule `enabled` (L3 and L7) | Prisma SD-WAN API, Security Policy V2 rules | driver |
| VeloCloud | not established | — | — |

`FirewallRule`, `PortMapping`, `HostBlock`, CPE gateway families:

| Family | Packet-filter rule | Port mapping | Host block | Source | Level |
| --- | --- | --- | --- | --- | --- |
| prplOS | `Firewall.Chain.{i}.Rule.{i}.Enable`, "Enables or disables this Rule entry.", default `false` | `NAT.PortMapping.{i}.Enable` | block `Enable` | prplOS firewall data-model definition (`Firewall.Chain.{i}.Rule.{i}`); block: driver | page; mapping, block: driver |
| OpenWrt | `config rule` option `enabled`, default `1`; firewall4 "is disabled, ignoring section" | redirect `enabled`, same skip | the block's rule `enabled` | firewall4 `fw4.uc` (OpenWrt project) | source |
| RDK-B | `InternetAccess.AccessPolicy.{i}.Enable`; the firewall generator skips a policy whose value is `0` | `NAT.PortMapping.{i}.Enable` | `AccessPolicy.Enable` | TR-181 USGv2 data model (RDK-B); `utopia_firewall.c` | page |
| FRITZ!OS | — (filter profiles, no packet-filter rule of this kind) | IGD `NewEnabled` | — ("no stored inactive block") | driver | driver |
| RouterOS | filter rule `disabled=yes`, flagged `X` | NAT rule `disabled` | kid-control profile `disabled` | RouterOS Manual, "Scripting", "Filter", "Simple queue"; block: driver | page; block: driver |

`Zone` and `ZonePolicy`, router and CPE gateway families:

| Family | Zone's own switch | Pair's own switch | Source | Level |
| --- | --- | --- | --- | --- |
| IOS-XE | not established | not established | — | — |
| VRP | — | interzone `firewall enable`: "By default, the firewall function is disabled in an interzone." (one switch for both directions) | Command Reference, Security Commands, §21.8.51 | page |
| OneOS6 | not established | not established | — | — |
| Junos OS | `deactivate` of the zone | `deactivate` of the security policy | CLI Reference, `deactivate`; CLI User Guide, "Deactivating and Reactivating Statements…" | page |
| SR OS | not established | not established | — | — |
| Comware 7 | not established | not established (`security-policy disable` is another feature) | — | — |
| FortiOS | not established | zone-pair policy `status {enable \| disable}` | FortiOS 7.6.6 CLI Reference, `config firewall policy` | same OS |
| RouterOS (router and CPE gateway) | not established | each filter rule of the pair `disabled=yes` | RouterOS Manual, "Scripting", "Filter" | page |
| prplOS | — (its chains and levels are not zones) | not established | — | — |
| OpenWrt | `config zone` option `enabled`: "is disabled, ignoring section" | `config forwarding` option `enabled`, same | firewall4 `fw4.uc` (OpenWrt project) | source |
| RDK-B, FRITZ!OS | not established | not established | — | — |

On every family with the form, the object stays in the configuration with what it holds and one
setting brings it back: one meaning. On Junos OS the switch is the operating system's general
mechanism for keeping a statement without applying it.

Counts: `L3Rule` 2 of 5 (1 same OS, 1 driver); `L7Rule` 1 of 5 (driver); `FirewallRule` 4 of 5
(both trigger families; 3 page, 1 source); `PortMapping` 5 of 5; `HostBlock` 4 of 5;
`Zone` 2 of 13; `ZonePolicy` 5 of 13 (in 6 cells: 4 of 8 router, 2 of 5 CPE gateway). Core
threshold met for `FirewallRule`, whose switch `set_rule_enabled` writes. `set_zone_enabled` and
the *enabled* keyword of `set_forwarding` write the `Zone` and `ZonePolicy` fields on the 2 and 5
families with the form, and are a documented per-value refusal of `False` on the other 11 and 8.

Out of this item: a rule's four-valued status, which mixes the switch with two error findings, on
1 CPE gateway family; the chain switch and the active level of that family, and the levels of 1
more (multi-valued, not switches); a device-wide connection-tracking setting of 1 family; a
schedule on a policy or a block (a setting of its own, "Read and write reach"); the switch of the
L7 rule on 1 appliance family: all plugin-local, with these counts. The item states nothing about
what a switched-off zone, pair or device-wide switch does to the traffic of other objects, nor
about what the interfaces of a switched-off zone fall back to.

Question 8 (every write verifiable): `L3Rule.enabled` is written by the three
`L3Firewall.set_*_rules` and read by the matching `get_*_rules`; `FirewallRule.enabled` by
`add_rule` and `set_rule_enabled`, read by `list_rules` and `get_rule`; `HostBlock.enabled` by
`block_host`, read by `get_host_block`; `Zone.enabled` by `set_zone_enabled`, read by
`list_zones` and `get_zone`; `ZonePolicy.enabled` by `set_forwarding`, read by
`list_forwarding`.

### P12 — capability protocol `NatRules` (released as `ApplianceNat`): a NAT entry's own state

**Item**: `P12` — capability protocol (`NatRules`, unreleased under that name; its 1:1, 1:Many and
port-forwarding lists released on `ApplianceNat`) and models (`PortForwardRule`,
`OneToOneNatRule`, `OneToManyNatRule`: released; `OutboundNatRule`: unreleased).

**Need**: on several families a NAT entry (a port forward, a 1:1 mapping, an outbound source-NAT
rule) can be switched off and kept. None of the four records has a field for it. A test cannot see
that an entry is off, cannot switch one off for a step and back, and is refused for a reason the
read does not show: an entry held off still occupies its key, so a request of that key is refused.

Today, of the 8 router families, 4 hold a switch on an entry: 3 leave a switched-off entry out of
the read and refuse a request of its key, 1 leaves its switched-off outbound rules out and reads a
switched-off forward or 1:1 mapping as in use. Of the 5 SD-WAN appliance families, 2 hold the
switch: 1 behaves as that router family (it is the same operating system), 1 leaves every
switched-off entry out. Writing back a read that shows a switched-off entry as in use sends an
update that leaves it off while it reads on.

Separately, two unreleased sentences refuse a rule write because of another object: the 1:1 rule
write while the rule's uplink has its 1:1 switch off, and the three inbound rule writes and the
outbound one while an interface lacks a NAT mark. P1 ("Own state"; "No side effects" as amended)
ends both.

*What was checked.*

- `PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule` (`models/sdwan_appliance.py`),
  `OutboundNatRule` (`models/router.py`): no state field. Their keys: `(protocol, public ports,
  uplink)`, `(public_ip, uplink)`, `(public_ip, uplink)` with each forward's `(protocol, public
  ports)`, and `uplink`.
- `NatRules.set_port_forwarding_rules` and the other list writes: "an unreported entry is left
  alone, and a write that would have to remove it is refused per value". A switched-off entry is
  an unreported entry today.
- The precedents in the same capability: `OneToOneUplinkState.enabled` with
  `set_one_to_one_uplink_enabled`, and `set_uplink_translation(uplink, enabled)`; on the host tier
  `NatRule.enabled` with `Nat.set_nat_rule_enabled`. Each is a state of its own object.
- `NatRules.get_translations`: "Return every active translation the device reports at the time
  of the call. An operational read". It shows what the device translates, not what is configured.

**Proposed design**:

```python
# PortForwardRule, after local_ports
enabled: bool = field(default=True, kw_only=True)  # the entry's own administrative state
# OneToOneNatRule, after allowed_inbound
enabled: bool = field(default=True, kw_only=True)
# OutboundNatRule (frozen), after translated_address
enabled: bool = field(default=True, kw_only=True)
```

`OneToManyNatRule` gets no field: each of its forwards is a `PortForwardRule` and carries its own
`enabled`. No reviewed family documents a switch on a 1:Many mapping held as an object of its own
(Neutrality evidence).

| Record | Released in 0.13.0 | Families with the form |
| --- | --- | --- |
| `PortForwardRule` (also each forward of a 1:Many mapping) | yes (`ApplianceNat`) | 6 of 13 |
| `OneToOneNatRule` | yes (`ApplianceNat`) | 6 of 13 |
| `OneToManyNatRule` | yes (`ApplianceNat`) | 0 of 13 (the mapping itself) |
| `OutboundNatRule` | no | 6 of 13 |

*Meaning.* `False`: the device holds the entry switched off by the entry's own setting. `True` otherwise, on every family; on a family whose entries have no
switch it is a true statement. The field is configuration. An entry that is on but that the
device does not apply (it reports a dependency as missing, say) reads `True`: that is a finding of
the device, read through `get_translations`, which lists only what the device translates.

*Key.* The state is not part of any key. An entry held off occupies its key: the read reports it,
and a request of the same key is paired with it and writes the state the request gives, so
`enabled=True` switches it on in place. Where the device holds two entries of one key (one on, one
off, say), the existing rule applies: the read reports both and every write of the list is refused
per value.

*Writes.* Each list write writes each entry's state as given. A request that omits an entry held
off removes it, as for any reported entry. A family whose entries have no switch refuses
`enabled=False` per value (`NotSupportedError`) before anything is sent. Where a family changes
an entry's state only by removing the entry and adding it again, "Read and write reach" applies:
the driver carries the other values across, and states the window in its `lossy:` line with the
source. Writing back what was read sends nothing.

*Docstring sentences.*

- `PortForwardRule`, a new paragraph after the key paragraph: "``enabled`` is the entry's own
  administrative state. ``False`` means the device holds the entry switched off by
  the entry's own setting. ``True`` otherwise, also on a family whose entries have no
  such switch. It is not part of the key: an entry held off occupies its key, and a request of
  that key writes the state the request gives. A family whose entries have no switch refuses
  ``False`` per value. A forward of ``OneToManyNatRule.port_forwards`` states its own. It is not
  whether the device translates by the entry (``NatRules.get_translations``)."
- `OneToOneNatRule` and `OutboundNatRule`: the same paragraph, without the sentence on forwards.
- `OneToManyNatRule`, added: "The mapping has no state of its own in this record: each forward
  states its own (``PortForwardRule.enabled``)."
- `NatRules` class docstring, added: "Each list reports every entry the device holds, with its own
  state (``enabled``); an entry held off is never left out. The state is not part of an entry's
  key."
- `NatRules.set_one_to_one_rules` (unreleased; edited in place). Removed: "The write is refused
  per value (``NotSupportedError``), before any write, while a rule's uplink reads
  ``enabled=False`` in ``get_one_to_one_uplink_states``, naming the uplink and
  ``set_one_to_one_uplink_enabled``; a rule whose ``uplink`` is ``None`` or the deprecated
  ``"any"`` (both mean any uplink) needs every uplink the device holds enabled." Kept: "The
  per-uplink 1:1 switch is a setting of its own, ``set_one_to_one_uplink_enabled``; this member
  never sets it."
- `NatRules.set_one_to_one_rules`, `set_one_to_many_rules`, `set_port_forwarding_rules`,
  `set_outbound_rules` (unreleased; edited in place). Removed in each: the sentence that begins
  "Where the family holds NAT marks, the write is refused per value (``NotSupportedError``),
  before any write, while the rule's uplink does not hold the ``OUTSIDE`` mark", to its end
  (with, in the first three, its clause on a rule whose ``uplink`` is ``None`` or ``"any"``).
  Kept: "A mark the rule needs is a setting of its own, ``set_nat_interface_marks``; this member
  never sets it." and, in the first three, "Which interfaces the device needs marked for a static
  translation is a device check."
- `NatRules.set_one_to_one_uplink_enabled` (unreleased; edited in place). Today: "Switching an
  uplink off while rules that need it are held is allowed: the switch is readable, the rule stays
  listed, and its translation does not apply there." It becomes: "Switching an uplink off is
  allowed whatever rules are held; it changes no rule."
- `NatRules.set_nat_interface_marks` (unreleased; edited in place). Today: "Removing a mark while
  rules that need it are held is allowed: the marks are readable, the rule stays listed, and its
  translation does not apply there." It becomes: "Removing a mark is allowed whatever rules are
  held; it changes no rule."

No released sentence is removed.

Choices of the author:

- The fields are keyword-only. Alternative: positional at the end; cost: a later positional field
  could not follow without a default.
- `OneToManyNatRule` has no field; its forwards carry the state. Alternative: a field on the
  mapping too; cost: on the 5 families with the form the mapping exists only through its
  forwards, so the driver would derive it from them, and a mapping whose forwards differ would
  need a third value or a raise.
- The NAT-mark refusals go with the 1:1 switch refusal. Alternative: keep them, since a mark is a
  role, not an on/off state; cost: a rule write then depends on another object's setting, which
  "No side effects", as P1 amends it, no longer allows.

**Mechanism**: defaulted field

Per symbol:


- `PortForwardRule.enabled`, `OneToOneNatRule.enabled`: `defaulted field` (rung 3). No lower rung
  fits: a driver cannot report a state the record has no field for, and leaving the entry out is
  what "Own state" ends. No member is added: the list writes carry the field.
- `OutboundNatRule.enabled`: `defaulted field` on an unreleased record.
- `OneToManyNatRule`: the added sentence states where its forwards' state is; no released meaning
  changes (`reuse`).
- `NatRules` class docstring: part of the defaulted fields.
- The refusals over the 1:1 switch and the NAT marks, and the two "allowed" sentences: unreleased;
  edited in place.

No released caller breaks: the fields are keyword-only with the default every existing
construction means. The obligation on a driver whose family has no switch, to refuse `False` per
value, is the migration line of each *Added* row.

**Placement**: **promote** to `testprotocols` (`testprotocols.models.sdwan_appliance`,
`testprotocols.models.router`, `testprotocols.nat_rules`).

*Core threshold* (every trigger family and 5 of 8 router families): the switch is held on 4 of 8
router families and on 0 of 3 trigger families: below the threshold. Each field is read truthfully
on every family, `True` being a fixed value where no switch exists, and `False` is a per-value
unsupported case there; none becomes a tier.

**Affected**: the four records and `NatRules`, composed by the managed router (8 families) and,
as `appliance_nat`, by the SD-WAN appliance (5).

Router drivers (8):

- 4 read and write the state. 3 report a switched-off entry instead of leaving it out, and pair a
  request with it by key instead of refusing the key; on 1 of them the keep-and-skip mechanism of
  the operating system writes the state, and an entry held twice (one on, one off) is reported
  twice and keeps every write of its list refused. 1 reads the state of its forwards and 1:1
  mappings instead of reading them in use, and reports its switched-off outbound rules.
- 3 read `True` and refuse `False` per value (no switch); 1 refuses it per value until the form
  is established.
- 1 whose device reports an enabled mapping as not taking effect reports it with its own state
  (today it leaves out every mapping printed with a status word other than the one for a
  mapping in effect).
- The drivers that refuse a rule write over the 1:1 switch or the NAT marks stop refusing and send
  the write; a device's refusal is a rejection error.

Appliance drivers (5): 2 read and write the state (1 as the router family of its operating
system; 1 reports instead of leaving out, and writes the state instead of creating every entry
on); 1 refuses `False` per value; 2 refuse it per value until the form is established.

`testoperations`: no operation reads these lists; `testoperations.pairs` reads the ports of
`PortForwardRule`, unchanged.

Consumers: no construction changes. Results that change on released members (`ApplianceNat`, on
the appliance set): on 1 family a forward or 1:1 mapping that read as in use reads
`enabled=False`; on 1 family entries that were left out are listed with `enabled=False`, and a
list write that omits such an entry removes it, where it was left alone, and a request of its key
writes it, where it was refused.

**Neutrality evidence**: evidence levels as in P10 (*page*, *same OS*, *driver*).

| Family | Entry's own switch | Records | Source | Level |
| --- | --- | --- | --- | --- |
| IOS-XE | — (`ip nat inside source static` has no such keyword) | — | IOS command reference, `ip nat inside source static` | same OS |
| VRP | — on `nat server`; `undo nat static enable` is the per-interface switch (`OneToOneUplinkState`) | — | Command Reference, IP Service Commands, `nat server`, `nat static enable` | page |
| OneOS6 | — (`[no] ip nat static <inside> {<global> \| self}`) | — | Data Book 6.18, §6.7 NAT | page |
| Junos OS | `deactivate` / `activate` of a rule (also of a pool or a rule set: other objects) | forward, 1:1, outbound | CLI Reference, `deactivate`; CLI User Guide, "Deactivating and Reactivating Statements…" | page |
| SR OS | not established | — | — | — |
| Comware 7 | `[ disable ]` on `nat server` ("Disables the NAT server mapping. If you do not specify this keyword, the mapping is enabled."), on `nat static inbound` / `outbound`, on `nat outbound` | forward, 1:1, outbound | NAT commands, `nat server`, `nat static`, `nat outbound` | page |
| FortiOS | VIP `status`: "Enable/disable VIP.", default `enable`; central SNAT `status`: "Enable/disable the active status of this policy.", default `enable` | forward, 1:1 (VIP); outbound (central SNAT) | FortiOS 7.6.6 CLI Reference, `config firewall vip`, `config firewall central-snat-map` | same OS |
| RouterOS | `disabled=yes` on a `dstnat` / `srcnat` rule, flagged `X`; the `I` (invalid) flag is a finding, not mapped | forward, 1:1, outbound | RouterOS Manual, "Scripting" (`disabled`), "NAT" | page |
| Catalyst SD-WAN | not established | — | — | — |
| FortiGate | as FortiOS | as FortiOS | as FortiOS | same OS |
| Meraki MX | — on a port-forwarding rule (fields `name, lanIp, uplink, publicPort, localPort, allowedIps, protocol`); 1:1 and 1:Many: not established | — | Dashboard API v1, "Update Network Appliance Firewall Port Forwarding Rules" | page |
| Prisma SD-WAN | NAT policy rule `enabled` | forward, 1:1, outbound | Prisma SD-WAN API, NAT policy rules | driver |
| VeloCloud | not established | — | — | — |

On every family with the switch, the entry stays in the configuration with its values, and one
setting brings it back: one meaning. On Junos OS the switch is the operating system's general
mechanism for keeping a statement without applying it. On the 5 families with the form that
implement 1:Many, the mapping exists only through its forwards (one device entry per forward);
Meraki MX holds the mapping as an object, with no switch established.

*The device finding beside it.* Comware 7 prints, per mapping, `Config status: Inactive`: "The
configuration is not taking effect", with "Reasons for inactive status: The following items don't
exist or aren't effective: ACL." (NAT commands, `display nat`; page). RouterOS flags a rule `I`
(invalid); its manual states it for service ports ("When connection tracking is not active, all
service ports are shown as invalid, with the I flag", "NAT"); for a NAT rule it is driver-cited.
Neither is the administrative switch, and the record holds no finding.

Counts: forward, 1:1 and outbound 6 of 13 each (router 4 of 8, 0 of 3 trigger families; appliance
2 of 5); the 1:Many mapping itself 0 of 13. Core threshold not met; no new member is proposed.

Out of this item: a per-entry operational field for "on, but not taking effect" (documented on 1
family at page level, 1 more driver-cited) stays plugin-local; the contract reports what the
device translates through `get_translations` only. A pool or a rule set switched off on 1
operating system, and a device-wide NAT mode on 1 operating system (2 families), are other
objects with no member; plugin-local. The item states nothing about what a switched-off uplink
switch, mark, pool or mode does to an entry's translation.

Question 8 (every write verifiable): no member is added; each `enabled` is written by the list's
`set_*_rules` and read by its `get_*_rules`.

### P13 — capability protocols `TrafficShaping` and `SwitchQos`: a shaping rule's own state

**Item**: `P13` — capability protocols (`TrafficShaping`, `SwitchQos`: released; the port scope of
`SwitchQos`, `set_rules(rules, ports)` and `get_rule_ports`, unreleased) and models (`ShapingRule`,
`QosRule`: released).

**Need**: a shaping or QoS rule list is ordered. On some families a rule can be switched off and
kept in its place: it matches nothing, and traffic falls to the next rule. Neither record has a
field for it. A test cannot see that a rule is off, is refused a request of the rule's key for a
reason the read does not show, and cannot switch a rule off for a step and back.

Today, of the 8 router families, 3 hold a switch on a rule: 2 leave a switched-off rule out (one
refuses a request of its key, one re-sends it switched off on a rewrite), 1 raises. Of the 5
SD-WAN appliance families, 2 hold it: 1 leaves the rule out and counts it for placement, 1 leaves
it out (it is the same operating system as a router family above). Of the 7 switch families that
implement `SwitchQos`, 3 hold it: 2 leave the rule out (1 of them refuses a request of its key),
1 reads it as in use and creates it in use when the read is written back.

A policy held but bound to no interface is a different thing: every rule in it is on, and it is
the binding that is missing. It is not a state of the rule. It is its own object.

- `TrafficShaping`: the rules are read device-wide (`get_shaping_rules` takes no uplink); the
  policy or filter that carries them is bound per uplink. No member reads that binding. It is
  written as a side part of the two writes: "The policy or filter the driver binds to the uplink
  belongs to the shaping rules and the limit together" (`set_uplink_bandwidth`,
  `set_shaping_rules`). 5 of 8 router families hold the policy as an object of its own that an
  uplink binds; on the 3 others and on the 5 appliance families it is not established that a held
  policy can be bound to no uplink.
- `SwitchQos`: the binding is the rules' port scope, written by `set_rules(rules, ports)` and read
  by `get_rule_ports`, both unreleased. The value set cannot state rules that are held and bound to
  no port: `get_rule_ports` reads "``[]`` when no rules are held", and `set_rules` makes "An empty
  port list with a non-empty rule list" a `ValueError`. 2 of 7 switch families can hold rules
  bound to no port; today 1 leaves such rules out of `get_rules` and 1 raises.

*What was checked.*

- `ShapingRule` (`models/sdwan_appliance.py`), `QosRule` (`models/switch.py`): no state field.
  Keys: the rule's match, and the rule's selection; "Its position is its place in the evaluation
  order and not part of its key".
- `TrafficShaping.set_shaping_rules`, `SwitchQos.set_rules`: "Requested entries are paired with
  held ones by the key … never by position or by a label". A switched-off rule holds its key while
  unreported.
- `TrafficShaping.get_shaping_rules`: "Return the shaping rules in evaluation order."
  `SwitchQos.get_rules`: "Return the QoS classification rules." Nothing on state.
- `TrafficShaping.get_class_counters`, `get_uplink_limits`: per uplink; neither says whether a
  policy is bound.

**Proposed design**: one field on each rule record; the port scope of `SwitchQos` widened to state
rules bound to no port; no binding read for `TrafficShaping` (Placement).

```python
# ShapingRule, after priority_level
enabled: bool = field(default=True, kw_only=True)  # the rule's own administrative state
# QosRule, after classifier
enabled: bool = field(default=True, kw_only=True)
```

*Meaning.* `False`: the device holds the rule in its list switched off; it keeps its place and
matches nothing. `True` otherwise, on every family; on a family whose rules have no switch it is a
true statement. The field is configuration, not effect: a rule that is on in a policy bound to no
uplink or port reads `True`.

*Key and writes.* The state is not part of the key, nor of the position. A whole-list write writes
each rule's state as given: a request paired by key with a held rule that is off writes the state
the request gives, so `enabled=True` switches it on in place, and writing back what was read keeps
it off. A family whose rules have no switch refuses `enabled=False` per value (`NotSupportedError`)
before anything is sent. A rule held off is reported, so a request that omits it removes it, as for
any reported rule.

*The `SwitchQos` port scope.* `[]` from `get_rule_ports` means one thing: the rules are bound to no
port, whether rules are held or not. `set_rules` with a non-empty rule list and `[]` writes the
rules bound to no port on a family that can hold them so, and is refused per value
(`NotSupportedError`) elsewhere, before any write. `set_rules(get_rules(), get_rule_ports())`
stays a call the member accepts.

*Docstring sentences.*

- `ShapingRule`, a new paragraph after the key paragraph: "``enabled`` is the rule's own
  administrative state. ``False`` means the device holds the rule in its list switched off: it
  keeps its place and matches nothing. ``True`` otherwise, also on a family whose rules have no
  such switch. A read reports every rule in its place with its state; a write writes each rule's
  state as given, and a family whose rules have no switch refuses ``False`` per value. The state
  is not part of the key, nor of the position. It is not whether the rule shapes traffic on an
  uplink."
- `QosRule`: the same paragraph, "on a port" for "on an uplink".
- `TrafficShaping.get_shaping_rules`, after "Return the shaping rules in evaluation order.": "Each
  rule is returned with its own state (``ShapingRule.enabled``); a rule held switched off is
  returned in its place."
- `SwitchQos.get_rules`, after "Return the QoS classification rules.": "Each rule is returned with
  its own state (``QosRule.enabled``); a rule held switched off is returned in its place."
- `SwitchQos.set_rules` (unreleased; edited in place). Today: "An empty port list with a non-empty
  rule list is a ``ValueError``, and a port the switch does not have a ``KeyError``, both before
  any write." It becomes: "A port the switch does not have is a ``KeyError``, before any write. An
  empty port list with a non-empty rule list holds the rules bound to no port; a family that
  cannot hold rules so refuses it per value (``NotSupportedError``), before any write."
- `SwitchQos.get_rule_ports` (unreleased; edited in place). Today: "``PortScope.ALL`` (every port
  of this switch), or the ports in the family's order (compared as a set), or ``[]`` when no rules
  are held: the rules take effect on no port." It becomes: "``PortScope.ALL`` (every port of this
  switch), or the ports in the family's order (compared as a set), or ``[]``: the rules are bound
  to no port, whether or not rules are held."

No released sentence is removed. The `ValueError` and the "no rules are held" reading of `[]` are
unreleased.

Choices of the author:

- The fields are keyword-only. Alternative: positional; cost: a later positional field could not
  follow without a default.
- `get_rule_ports` reads `[]` for rules held and bound to no port. Alternative: a value of its own
  (`PortScope.NONE`); cost: two values for "no port", which differ only in whether rules are held,
  a fact `get_rules` already shows.
- A rule a family realises as two device objects, each with its own switch, reads `False` only
  where both are off and `True` only where both are on, and the read raises where they differ
  ("Ambiguous object"); a write sets both. Alternative: two fields; cost: a second field for one
  family's realisation of one rule.

**Mechanism**: defaulted field

Per symbol:


- `ShapingRule.enabled`, `QosRule.enabled`: `defaulted field` (rung 3). No lower rung fits: a
  driver cannot report a state the record has no field for, and leaving the rule out is what "Own
  state" ends. No member is added: the whole-list writes carry the field.
- The added sentences of `get_shaping_rules` and `get_rules`: part of the defaulted field; they
  state how the field is read and withdraw nothing.
- `SwitchQos.set_rules` and `get_rule_ports`, the port scope: unreleased; edited in place.

No released caller breaks: the fields are keyword-only with the default every existing
construction means. The obligation on a driver whose family has no switch, to refuse `False` per
value, is the migration line of each *Added* row.

**Placement**: **promote** to `testprotocols` (`testprotocols.models.sdwan_appliance`,
`testprotocols.models.switch`, `testprotocols.traffic_shaping`, `testprotocols.switch_qos`).

*Core threshold.* `ShapingRule`: the switch is held on 3 of 8 router families (0 of 3 trigger
families) and 2 of 5 appliance families: below. `QosRule`: 3 of 7 switch families. Each field is
read truthfully on every family, `True` being a fixed value where no switch exists; `False` is a
per-value unsupported case there; none becomes a tier.

*A binding read for `TrafficShaping`* (per uplink: which policy is bound, or none) stays **keep
local**. A policy object an uplink binds is held on 5 of 8 router families (driver-cited), on 2 of
the 3 trigger families, and not established on the third; on the appliance families it is not
established. Trigger: the form documented on the third trigger family (the core threshold, with 5
of 8), or a test that needs it.

**Affected**: `ShapingRule` (`TrafficShaping`, composed by the managed router, 8 families, and the
SD-WAN appliance, 5), `QosRule` and the port scope (`SwitchQos`, managed switch, 9 families, of
which 2 refuse the capability whole).

- Router drivers (8): 3 read and write the state. 2 report a switched-off rule instead of leaving
  it out (1 already writes the state back; 1 stops refusing a request of its key). 1 reports it
  instead of raising; it realises a rule as a mark rule and a queue, each with its own switch,
  and raises only where the two differ; its operational "invalid" flag keeps the read raising
  (Out of this item). 5 read `True` and refuse `False` per value (on all 5 the absence of a switch
  is not established; the per-value refusal stands until a page shows a form).
- Appliance drivers (5): 2 report instead of leaving out and write the state (1 drops its
  placement count for an off rule); 1 refuses `False` per value (no per-rule switch); 2 refuse it
  per value until the form is established.
- Switch drivers (7 of 9): 3 read and write the state (2 report instead of leaving out, 1 of them
  stops refusing a request of its key; 1 reads the state instead of reading the rule as in use, and
  stops creating it in use); 4 refuse `False` per value until a form is established. Port scope: 2
  report rules bound to no port with `[]` (1 instead of leaving them out, 1 instead of raising)
  and accept `[]` with rules; the other 5 refuse `[]` with rules per value.
- On a router family whose policy is bound to no uplink, the rules read with their own state, as
  today on the 1 family that reports them; no driver raises over the binding.

`testoperations`: no operation reads `get_shaping_rules`, `get_rules` or `get_rule_ports`;
`testoperations.pairs` reads the keys of both records, unchanged.

Consumers: no construction changes. Results that change on released members: on 2 appliance
families `get_shaping_rules` lists rules it left out, with `enabled=False`; on 2 switch families
`SwitchQos.get_rules` lists rules it left out, and on 1 reports a rule that read as in use with
`enabled=False`; a whole-list write that omits such a rule removes it, and a request of its key
writes it, where it was refused.

**Neutrality evidence**: evidence levels as in P10 (*page*, *same OS*, *driver*).

`ShapingRule`, router and appliance families:

| Family | Rule's own switch | Policy bound per uplink | Source | Level |
| --- | --- | --- | --- | --- |
| IOS-XE | not established | `service-policy` on the interface | driver | driver |
| VRP | not established | traffic policy applied to the interface | driver | driver |
| OneOS6 | not established | not established | — | — |
| Junos OS | `deactivate` / `activate` of a filter term: "Statements or identifiers marked as inactive do not take effect when you issue the commit command." | `filter input` / `output` under the unit | CLI Reference, `deactivate`; binding: driver | page; driver |
| SR OS | not established | filter bound to the interface | driver | driver |
| Comware 7 | not established | `qos apply policy` | driver | driver |
| FortiOS | shaping policy `status`: "Enable/disable this traffic shaping policy.", default `enable` | not established | FortiOS 7.6.6 CLI Reference, `config firewall shaping-policy` | same OS |
| RouterOS | `disabled` on the mangle rule and on the queue; flags "X disabled" and "I invalid … not in use" (the second not mapped) | not established | RouterOS Manual, "Scripting", "tree", "Simple queue" | page |
| Catalyst SD-WAN | not established | not established | — | — |
| FortiGate | as FortiOS | not established | as FortiOS | same OS |
| Meraki MX | — per rule; a group switch `defaultRulesEnabled`, "Whether default traffic shaping rules are enabled (true) or disabled (false)" (not mapped) | not established | Dashboard API v1, "Update Network Appliance Traffic Shaping Rules" | page |
| Prisma SD-WAN | priority policy rule `enabled` | not established | Prisma SD-WAN API, priority policy rules | driver |
| VeloCloud | not established | not established | — | — |

`QosRule` and the port scope, switch families:

| Family | Rule's own switch | Rules bound to no port | Source | Level |
| --- | --- | --- | --- | --- |
| Junos OS on EX | `deactivate` of a term (as Junos OS) | a filter bound to no interface | as Junos OS; scope: driver | same OS; driver |
| FortiSwitch | QoS policy `status inactive`; the same field is documented for ACL policies ("Make the ingress ACL policy active or inactive.") | `ingress-interface-all disable` with an empty `ingress-interface` | driver; FortiSwitchOS 7.6.7 CLI Reference, `config switch` | driver; page (ACL policy) |
| Omada | QoS rule `status` | not established | Omada Open API reference 6.2.0 | driver |
| Meraki MS, Arista EOS, Aruba AOS-CX, Catalyst 9200L | not established | not established | — | — |
| Aruba Instant On, UniFi | capability refused whole | — | — | — |

On every family with the switch, the rule stays in its list and in its place, and one setting
brings it back: one meaning. On Junos OS the switch is the operating system's general mechanism
for keeping a statement without applying it.

Counts: `ShapingRule` 5 of 13 (router 3 of 8, 0 of 3 trigger families; appliance 2 of 5);
`QosRule` 3 of 7 (1 same OS, 2 driver); rules bound to no port 2 of 7 (driver); a policy bound per
uplink 5 of 8 router (driver), 2 of 3 trigger families, the third not established. Core
threshold not met for any; no new member is proposed.

Out of this item: a group switch over default rules the read does not report (1 appliance family);
an operational "invalid" flag (1 router family, whose read keeps raising over it); the binding
statement of a policy held off by the keep-and-skip mechanism of 1 operating system (on the
switch `get_rule_ports` raises over it, naming it; on the router no read looks at it); a
schedule on a policy (a setting of its own, "Read and write reach"): plugin-local, with these
counts. The item does not change how `set_shaping_rules` and
`set_uplink_bandwidth` create and remove the binding, states nothing about what an unbound policy
or a switched-off rule does to traffic, and nothing about the class counters of a rule that is off.

Question 8 (every write verifiable): no member is added. `ShapingRule.enabled` is written by
`set_shaping_rules` and read by `get_shaping_rules`; `QosRule.enabled` by `set_rules`, read by
`get_rules`; the port scope `[]` with rules by `set_rules`, read by `get_rule_ports`.

### P14 — capability protocol `InterfaceDhcp`: a DHCP server or relay held switched off

**Item**: `P14` — capability protocol (`InterfaceDhcp`, released; its two service-switch members
unreleased) and model (`InterfaceDhcpConfig`, `VlanConfig`, `DhcpMode`, released).

**Need**: on most families an interface's DHCP server or relay can be switched off and kept: the
pool, its bounds, options and reservations stay in the configuration, and one switch puts them
back in use. The record cannot state it. `set_interface_dhcp` (unreleased text) says
"``DhcpMode.DISABLED`` removes the interface's server and relay configuration […] and is what the
read reports for an interface that holds none", and `InterfaceDhcpConfig` holds no other field
for it. A test cannot switch a server off for a failover step and back on, and cannot tell a
server held off from one that is absent.

*Today's reads of a server or relay held switched off* (20 families implement `InterfaceDhcp`):

| Set | Reads it with its own state | Reads `DISABLED` (as absent) | Reads it as on | Raises | Cannot hold it | Not established |
| --- | --- | --- | --- | --- | --- | --- |
| router families (8) | 0 | 1 (held settings left out) | 2 (1 by inference) | 4 | 1 | 0 |
| routing-switch families (7) | 0 | 2 (1 leaves the settings out; on 1 it is the family's mode for none) | 1 (by inference) | 0 | 1 | 3 (1 refuses the capability) |
| CPE gateway families (5) | 0 | 5 (with the held settings; 1 also leaves out a held-off relay) | 0 | 0 | 0 | 0 |
| SD-WAN appliance families (5), `VlanConfig` | 0 | 4 (3 a server, 1 a relay) | 0 | 0 | 0 | 1 |

*What was checked.* `DhcpMode` has three members and no member sentence; `DISABLED` is the
default of `InterfaceDhcpConfig.mode` and, by the sentence above, means "holds none" on a read
and "remove" on a write. Reading a held server as `DISABLED` states something false by that
sentence; raising blocks the whole read for a state the device holds on purpose; reading it as
on states a server that does not serve. `get_dhcp_service_enabled` reads a device-wide switch,
another object: it says nothing about one interface's server. `VlanConfig.dhcp_mode` is in the
same position on the appliance (its docstring says nothing about `DISABLED`). The contract
states an object's administrative state as `enabled: bool = True` on `RoutedInterface`,
`SwitchPort` and `StaticRoute`.

The members `get_dhcp_service_enabled` and `set_dhcp_service_enabled` (unreleased) and
`set_interface_dhcp` hold sentences that refuse a write because another object is off, or
promise what the device does to other objects. Under the core of this proposal they go.

**Proposed design**:
```python
# InterfaceDhcpConfig (testprotocols.models.switch_routing), a new last field
enabled: bool = field(default=True, kw_only=True)  # the server's or relay's own state

# VlanConfig (testprotocols.models.sdwan_appliance), a new last field
dhcp_enabled: bool = field(default=True, kw_only=True)  # the DHCP server's or relay's own state
```
Both records are `@dataclass` with positional fields; the new field is keyword-only, so no
positional construction changes. The key is unchanged (*interface*; *vlan_id*): state is never
part of the key.

*Meaning.* `enabled` (`dhcp_enabled`) is the administrative state of the server or relay that
*mode* (`dhcp_mode`) names. `False`: the device holds that server or relay in its configuration
switched off, with the settings the record reports. `True` otherwise, also on a family whose
server or relay has no such switch. `DhcpMode.DISABLED` keeps one meaning: the interface (the
VLAN) holds no DHCP server or relay; it reads with `enabled=True`, the default, which describes
nothing. Whether the server answers clients (its interface is down, a device-wide switch is off)
is not this field.

*Writes.* `enabled=False` with `SERVER` or `RELAY` creates the server or relay switched off, or sends a held
one's own switch-off form; `True` sends its switch-on form. Writing back what was read
sends nothing for the field. A family whose server or relay has no such switch refuses `False`
per value (`NotSupportedError`), before anything is sent; a family whose DHCP handling is one
mode field (server, relay or none) with no switch beside it is such a family. `DISABLED` still
removes; `DISABLED` with `enabled=False` is invalid input (`ValueError`, before any I/O): there is
nothing held to be off.

*Docstring sentences.*

- `InterfaceDhcpConfig`, a new paragraph after the relay paragraph: "``enabled`` is the
  administrative state of the server or relay *mode* names. ``False`` means the device holds it in
  its configuration switched off, with the settings the record reports; ``True`` otherwise, also
  on a family whose server or relay has no such switch. ``DhcpMode.DISABLED`` means the interface
  holds no server or relay, and reads ``enabled=True``; ``DISABLED`` with ``enabled=False`` is
  invalid input, ``ValueError`` before any I/O. A family that cannot switch a server or relay off
  refuses ``False`` per value."
- `VlanConfig`, a new paragraph after the relay paragraph: "``dhcp_enabled`` is the administrative
  state of the DHCP server or relay *dhcp_mode* names, as ``InterfaceDhcpConfig.enabled`` states
  it for an interface; it is not the VLAN's own state."
- `DhcpMode`, replacing "How the appliance handles DHCP on a VLAN.": "How a VLAN or an interface
  handles DHCP: the kind of DHCP object it holds. ``SERVER`` and ``RELAY`` name a held server or
  relay, switched on or off (``InterfaceDhcpConfig.enabled``, ``VlanConfig.dhcp_enabled``).
  ``DISABLED``: it holds neither; on a write, the held server and relay are removed."
- `set_interface_dhcp`, the paragraph on `DISABLED` gains, after its first sentence: "A server or
  relay held switched off reads with its mode, its settings and ``enabled=False``
  (``InterfaceDhcpConfig``); ``enabled`` on a write sends its own
  switch-off or switch-on form."
- `set_interface_dhcp`, **removed** (unreleased): "The driver does not switch the device-wide DHCP
  service on: a server or relay write while ``get_dhcp_service_enabled`` reports it off is refused
  per value, naming ``set_dhcp_service_enabled``." and "On a family with a DHCP switch per
  routing instance, a write for an interface in a routing instance other than the one the switch
  members read is refused per value, naming the instance." Under "Own state" the instance's
  switch plays no part in the write, whether a member reads it or not.
- `set_dhcp_service_enabled`, **removed** (all unreleased): "Switching it off while interfaces
  hold a configuration is allowed: both are readable."; "On a family whose switch-off form also
  deletes the device's DHCP configuration, a write of ``False`` is refused per value while the
  device holds any, naming what is held; ``set_interface_dhcp`` with ``DhcpMode.DISABLED`` removes
  the per-interface part."; "``set_interface_dhcp`` does not switch the service on: while it is
  off, a server or relay write is refused per value, naming this member."
- `set_dhcp_service_enabled`, the new docstring:
  "Write the device-wide DHCP service switch.

  Raises ``NotSupportedError`` where the family has no such switch, and, on a family whose cited
  pages show no read of it, for both members (a fourth case beside the three
  ``get_dhcp_service_enabled`` states: the switch shown, its read not). The switch-off form is
  sent only where the family's cited pages show it; until then a write of ``False`` is refused per
  value on that family. The member writes the switch only.

  A write rejected at any step raises naming the step; the driver puts nothing back. The state is
  then the as-found switch where the family commits atomically, otherwise the steps applied before
  the rejection."
- `get_dhcp_service_enabled`: unchanged but for one added sentence at the end of its first
  paragraph: "It reads the switch only."

Choices of the author:
- A field, not a new `DhcpMode` member (`HELD_OFF`): the member would lose which kind is held off
  and would sit beside `DISABLED`'s released write meaning (remove).
- `dhcp_enabled` on `VlanConfig`, not `enabled`: the record holds two objects, the VLAN and its
  DHCP server or relay, and `enabled` is left for the VLAN's own state; the cost is a name that
  differs from `InterfaceDhcpConfig.enabled`, in line with the record's `dhcp_` prefix.
- `DISABLED` with `enabled=False` is a `ValueError`; the alternative (accepted and ignored) gives
  the value no meaning.
- The released reads of a held server or relay change at once, without an opt-in selector
  (*Released reads change at once*, below). The alternative, `mode` and `dhcp_mode` under a
  selector as P4 carries `role`: a legacy form that would have to choose one of three old
  behaviours to keep.

**Mechanism**: defaulted field

Per symbol:

- `InterfaceDhcpConfig.enabled`: `defaulted field`. A driver alone cannot state the state (no
  field holds it), and the member gains nothing else; existing drivers compile and fill the
  default, which every existing construction means.
- `VlanConfig.dhcp_enabled`: `defaulted field`, for the same reasons.
- `DhcpMode`: the member sentences are added to a released enum that stated no member meaning;
  they state the meaning the unreleased `set_interface_dhcp` sentence gives, so no released
  sentence changes.
- `set_interface_dhcp`, `get_dhcp_service_enabled`, `set_dhcp_service_enabled` sentences:
  unreleased; edited in place.

No lower rung fits: the state is per server or relay, which the record describes, so a field
of the record is the lowest place; no member is added.

*Released reads change at once.* On the families that read a held server or relay as
`DISABLED`, `get_interface_dhcp` and `ApplianceVlans.get_vlan` / `list_vlans` (released) now
read it as `SERVER` or `RELAY` with `enabled=False` (`dhcp_enabled=False`), with no opt-in
selector. P4 takes the selector for `VpnRole.DISABLED`; this item does not, for three reasons.
The return type is unchanged: `mode` and `dhcp_mode` keep `DhcpMode`, and no value leaves the
enum, while in P4 the role `DISABLED` is retired and the current form returns `None`, which only
a selector can introduce. `DhcpMode.DISABLED` keeps the one meaning it has, "holds none" (the
value's name, and the sentence of `set_interface_dhcp` that the read "reports for an interface
that holds none"); reading a held server as `DISABLED` was false by that meaning, so the change
corrects a misreading and changes no meaning. And the reviewed drivers showed three different
old behaviours for the case (read as `DISABLED`, read as on, raise): an opt-in default could
not name one "old reading" to keep. *Consumer action*: a test that took `mode is
DhcpMode.DISABLED` for "does not serve" now reads a server held switched off as `SERVER` (or
`RELAY`) with `enabled=False`; it tests `enabled` too.

**Placement**: **promote** — `testprotocols.models.switch_routing` (`InterfaceDhcpConfig`),
`testprotocols.models.sdwan_appliance` (`VlanConfig`, `DhcpMode`),
`testprotocols.interface_dhcp` (the sentences).

*Bar for a state field.* `InterfaceDhcpConfig.enabled`: 14 of the 20 families that implement the
member document the form (11 page-cited or same operating system, 3 driver-cited); 3 have none
(on 1 of them DHCP handling is one mode field with no switch beside it); 3 not established.
`VlanConfig.dhcp_enabled`: 3 of 5 appliance families (1 same operating system, 2 driver-cited):
the bar is met. The 2 driver-cited forms are device checks; where a check finds no switch, that
family reads `True` and refuses `False` per value (rule (b)), as the families without the form
do.

**Affected**: `InterfaceDhcp` (composed by the managed router, the managed switch and the CPE
gateway), `InterfaceDhcpConfig`, `ApplianceVlans` through `VlanConfig`, `DhcpMode`. Released in
0.13.0: `InterfaceDhcp` with `set_interface_dhcp`, `get_interface_dhcp`, `get_dhcp_leases`;
`InterfaceDhcpConfig` with `mode` defaulting to `DISABLED`; `VlanConfig` with `dhcp_mode`;
`DhcpMode`. Unreleased: `get_dhcp_service_enabled`, `set_dhcp_service_enabled`, and every
sentence this item removes. *Released reads whose result changes*: `get_interface_dhcp` on the
router and switch families that read a held server or relay as `DISABLED`, and
`ApplianceVlans.get_vlan` / `list_vlans` on 3 appliance families, now read `SERVER` or `RELAY`
with `enabled=False` (`dhcp_enabled=False`), at once (*Released reads change at once*, above).

Reference drivers:

| Set | Change |
| --- | --- |
| router families (8) | 4 raise → report with `enabled=False`; 1 reads the switch it skipped; 1 reads the interface binding it does not read today; 1 reports held lines it reads as `DISABLED`; 1 reads `True` and refuses `False` per value; 3 drop the pre-check of the device-wide switch |
| routing-switch families (7) | 1 reports what it reads as `DISABLED`; 1 reads the off form it misses; 1 has no such switch (its DHCP handling is a mode): it keeps `DISABLED`, reads `True` and refuses `False`; 1 reads `True` and refuses `False`; 3 unchanged; 3 drop the pre-check of the device-wide switch; 1 drops the refusal of a write for an interface in another routing instance |
| CPE gateway families (5) | 5 read `SERVER` or `RELAY` with `enabled=False` instead of `DISABLED`; their `DISABLED` write removes, and `enabled=False` switches off (today 2 of them delete options and reservations in the `DISABLED` write and keep the rest) |
| SD-WAN appliance families (5) | 3 read the server or relay with `dhcp_enabled=False` instead of `DISABLED`; 1 has no such switch (its DHCP handling is a mode): it keeps `DISABLED`, reads `True` and refuses `False`; 1 unchanged |

`testoperations`: no operation reads `InterfaceDhcpConfig`, `DhcpMode` or the DHCP fields of
`VlanConfig` (`homing` reads `VlanConfig.subnet` and `appliance_ip` only); none changes.

Consumers: no construction changes meaning (the default is the state every existing record
means). *Read results that change*: a server or relay held switched off was read as `DISABLED`
on 12 reference drivers, as on by 3, and made the read raise on 4; it now reads with its mode and
`enabled=False`. A test that took `mode is DhcpMode.DISABLED` for "does not serve" reads
`enabled` too. A server or relay write no longer refuses while the device-wide switch is off, nor
for an interface in a routing instance whose switch no member reads; a switch-off is no longer
refused on the family whose switch-off deletes the device's DHCP configuration. The CPE gateway
archetype is unreleased, so its 5 changed reads are not released behaviour.

**Neutrality evidence**: the own switch of an interface's DHCP server or relay. "—" means the
family has none in the cited pages; "n.e." not established.

| Family | Set | How the family holds the server or relay switched off | Source | Level |
| --- | --- | --- | --- | --- |
| IOS-XE | router | — (no per-pool off form; the device-wide `no service dhcp` is another object) | IP Addressing Services Command Reference, `service dhcp` | page |
| VRP | router | the interface pool is in use only with `dhcp select interface` ("By default, the DHCP server function using the interface address pool is disabled on an interface"); held `dhcp server …` lines without it are the server switched off | Command Reference V300R019, IP Service Commands §9.3.32 | page |
| OneOS6 | router | `disable` in the pool: "the DHCP server cannot allocate leases from the pool"; `no disable` | Data Book Ed. 17.1 §6.8.2.2.3 (p. 1150) | page |
| Junos OS | router | the configuration mechanism `deactivate` / `activate` on the pool or the server group: the statement is kept and not applied at commit; it reads as the object's own state off | CLI User Guide, "Deactivate and Reactivate Statements and Identifiers" | same OS |
| SR OS | router | server instance `admin-state {enable \| disable}` (default disable); relay `ipv4 dhcp admin-state` on the interface | MD-CLI Command Reference 24.10.R1 | page |
| Comware 7 | router | `undo dhcp select { relay \| server }` "to disable the DHCP server or DHCP relay agent on an interface. The interface will discard incoming DHCP packets"; how the printed configuration shows it: n.e. | Command Reference, 03-DHCP commands, `dhcp select` | page (form) |
| FortiOS | router | `config system dhcp server`, `set status {enable \| disable}` per server entry: "Enable/disable this DHCP configuration.", default `enable` | FortiOS 7.2.0 CLI Reference, `config system dhcp server` | page |
| RouterOS | router, CPE | `/ip dhcp-server` flag `X` "The DHCP server is disabled"; relay `disabled` ("New relays are created disabled") | RouterOS Manual 7.26, DHCP | page |
| Arista EOS | routing-switch | per subnet: n.e. (the `dhcp server` mode `disabled` is device-wide) | EOS User Manual, DHCP server | n.e. |
| Aruba AOS-CX | routing-switch | per pool: n.e. (a per-VRF server `enable`) | AOS-CX REST 10.15 (cited by the driver) | n.e. |
| Catalyst 9300 (IOS-XE) | routing-switch | — (as IOS-XE) | as IOS-XE | page |
| FortiSwitch | routing-switch | `config system dhcp server`, `status {enable \| disable}`: "Enable or disable this DHCP configuration", default `enable` | FortiSwitch 7.6.7 CLI Reference, `config system` | page |
| Junos OS on EX | routing-switch | as Junos OS | as Junos OS | same OS |
| Meraki MS | routing-switch | — (`dhcpMode` is one field, server, relay or `dhcpDisabled`; no switch beside it) | Dashboard API, "Update a layer 3 interface DHCP configuration" (cited by the driver) | driver-cited |
| UniFi | routing-switch | n.e. (no DHCP-server endpoint; the capability is refused) | UniFi Network Integration API 9.4.19 | n.e. |
| FRITZ!OS | CPE | `SetDHCPServerEnable(NewDHCPServerEnable)`; `GetInfo` reports `NewDHCPServerEnable` beside the range | TR-064 LANHostConfigManagement | page |
| OpenWrt | CPE | `config dhcp '<name>'`, `option ignore '1'`; the section stays | OpenWrt UCI `dhcp` (cited by the driver) | driver-cited |
| prplOS | CPE | TR-181 `Device.DHCPv4.Server.Pool.{i}.Enable` | tr181-dhcpv4 data model (cited by the driver) | driver-cited |
| RDK-B | CPE | TR-181 `Device.DHCPv4.Server.Pool.{i}.Enable` | CcspPandM TR-181 (cited by the driver) | driver-cited |
| FortiGate | appliance | `config system dhcp server`, `status` | as FortiOS | same operating system |
| Meraki MX | appliance | — (`dhcpHandling` is one field, "Run a DHCP server", "Relay DHCP to another server" or "Do not respond to DHCP requests"; no switch beside it) | Dashboard API (cited by the driver) | driver-cited |
| VeloCloud | appliance | `dhcp.enabled: false`; relay `dhcpRelay.enabled` | Orchestrator API (cited by the driver) | driver-cited |
| Prisma SD-WAN | appliance | relay `dhcp_relay.enabled`; a server off form: n.e. | Prisma SD-WAN API (cited by the driver) | driver-cited |
| Catalyst SD-WAN | appliance | n.e. | — | n.e. |

On every family with the form, the server or relay stays in the configuration with its settings
and the operator's own setting takes it out of use: one meaning. The removed sentences concerned
other objects: on VRP `undo dhcp enable` deletes "all DHCP-related configurations of the device"
(§9.3.19); on IOS-XE `no service dhcp` keeps the pools ("If they have been disabled, the no service
dhcp command will appear in the configuration file", IP Addressing: DHCP Configuration Guide). What
a switch-off does to other objects is each family's behaviour.

*Corpus impact*: 14 of 20 reviewed families that implement `InterfaceDhcp` document the form (11
page-cited or same operating system, 3 driver-cited); 3 have none (on 1 of them DHCP handling is
one mode field with no switch beside it); 3 not established. 3 of 5 appliance families document
it (1 same operating system, 2 driver-cited); on 1 more, DHCP handling is one mode field. The
state-field bar (two families) is met on both records; the field is read truthfully on every
family, `True` being a fixed value on the 6 interface families and the 2 appliance families
without an established form.

Out of this item: the own switch of a reservation (4 families) and of a DHCP option (2 families),
a candidate for an item of its own; the switch of a reserved range (1 family) and a lease lock on a
global pool (1 family, another object) stay plugin-local. The item states nothing about whether a
server serves while its interface, a device-wide switch or a routing instance is off.

Question 8 (every write verifiable): `set_interface_dhcp` (`enabled`) is read back by
`get_interface_dhcp(interface).enabled`; `ApplianceVlans.set_vlan` (`dhcp_enabled`) by
`get_vlan(vlan_id).dhcp_enabled`; `set_dhcp_service_enabled` by `get_dhcp_service_enabled`,
unchanged.

### P15 — capability protocol `NtpConfig` and four models: management servers held switched off

**Item**: `P15` — model (`SyslogServer`, `NtpServer`, `AaaServerConfig` released, the last as
`RadiusServerConfig`; `SnmpCommunity`, `NtpSyncStatus` unreleased) and capability protocol
(`NtpConfig` and `AaaClient` released, the latter as `RadiusClient`; `SyslogConfig` released, its
sentences here unreleased; `OperatorLogin` unreleased).

**Need**: a syslog destination, an NTP server, an AAA server and an SNMP community can each be
switched off and kept on several families: the entry stays in the configuration, and one switch
puts it back in use. None of the four records can state it. The NTP client itself has a switch
on most families, and no member reads or writes it: the only trace is a status value that folds
it together with "no server configured".

*Today's reads of an entry held switched off* (reference drivers):

| Entry | Left out | Read as on | Raises | Contract text |
| --- | --- | --- | --- | --- |
| syslog destination | 8 (router 2, switch 2, CPE 2, appliance 2) | 0 | 0 | left out by `get_syslog_servers` (below) |
| NTP server | 3 | 0 | 0 | `get_ntp_servers`: "Return the configured NTP servers." |
| AAA server | 0 | 1 (by inference) | 2 | `list_servers`: "Return all registered servers" |
| SNMP community | 2 | 1 (by inference) | 0 | `get_communities`: "Return each community" |

*The NTP client switched off.* Of the 12 families whose reference driver reads a client switch or
its effect: 8 list the servers, 4 leave every server out while the client is off; 1 driver
refuses a server write while the client is off, and 1 switches the client on with every non-empty
server write and off with an empty one. `get_sync_state` reads `NtpSyncStatus.DISABLED`, whose
docstring (unreleased) says: "``DISABLED``: NTP is off, or no server is configured." A test cannot
switch the client off and on, and cannot tell a client switched off from one with no server.

*What was checked.* `SyslogConfig.get_syslog_servers` (unreleased text) says: "A destination the
device holds that receives no messages is not reported: an empty *roles* list on a
:class:`~testprotocols.models.SyslogServer` means every message of the roles the family can map,
never none." It leaves a switched-off destination out on purpose; `set_syslog_servers` (unreleased)
then leaves it alone ("a held destination that receives no messages is left alone"). A read that
leaves out an object for being switched off is what the core of this proposal rules out.
`AaaServerConfig.acct_port` (`None` "when accounting is disabled on the server") states one part
of a server, its accounting, not the server's own state. `ManagementServices` reads a management
service's state, not an entry's. `OperatorLogin` (unreleased) refuses three writes while another
object is off, one write over another object's setting, and one write over what it may do to
other objects:

- `set_login_order`: "The write does not switch the AAA model on: on a family with the switch it
  is refused per value while the switch is off, naming ``set_aaa_model_enabled``."
- `set_command_authorization`: "On a family with the AAA model switch the write does not switch it
  on: it is refused per value while the switch is off, naming ``set_aaa_model_enabled``."
- `set_accounting`: "On a family with the AAA model switch the write does not switch it on: it is
  refused per value while the switch is off, naming ``set_aaa_model_enabled``."
- `set_login_order`: "On a family with remote-login lines, an order is refused per value while a
  line does not authenticate by the login order, naming the lines and
  ``set_remote_login_auth``; the write does not switch the lines."
- `set_aaa_model_enabled`: "Switching it off while orders are held is allowed where the family's
  cited pages show the form and its effect; where they show the form but document switching back
  as unsupported, or do not state what it does to the held orders, a write of ``False`` is
  refused per value." The clause on the effect, and "or do not state what it does to the held
  orders", refuse over other objects; the clause on switching back does not (below).

**Proposed design**:
```python
# SyslogServer (testprotocols.models.syslog), a new last field
enabled: bool = field(default=True, kw_only=True)  # the destination's own state
# NtpServer (testprotocols.models.switch), a new last field
enabled: bool = field(default=True, kw_only=True)  # the server entry's own state
# AaaServerConfig (testprotocols.models.radius), a new last field, after secret
enabled: bool = field(default=True, kw_only=True)  # the registered server's own state
# SnmpCommunity (testprotocols.models.router, frozen), a new last field
enabled: bool = field(default=True, kw_only=True)  # the community's own state

# AaaClient, changed signatures (a new keyword-only parameter each)
def add_server(self, name: str, address: str, secret: str | Secret, port: int | None = None,
               acct_port: int | None = None, protocol: AaaProtocol = AaaProtocol.RADIUS,
               *, enabled: bool = True) -> None: ...
def update_server(self, name: str, *, address: str | None = None,
                  secret: str | Secret | None = None, port: int | None = None,
                  acct_port: int | None = None, protocol: AaaProtocol | None = None,
                  enabled: bool | None = None) -> None: ...

# NtpConfig, new
def get_ntp_enabled(self) -> bool | None: ...
def set_ntp_enabled(self, enabled: bool) -> None: ...

# NtpSyncStatus: DISABLED = "disabled" becomes
NOT_RUNNING = "not_running"  # synchronisation does not run: client off, or no server held
```
The key of each record is unchanged (*host* and *port*; *host*; *name*; *name*): state is never
part of a key.

*Meaning of each field.* `enabled` is the entry's administrative state. `False`: the device holds
the entry in its configuration switched off; `True` otherwise, also on a family whose entry has no
such switch. A family without the switch reads `True` and refuses `False` per value
(`NotSupportedError`), before anything is sent. Writing back what was read sends nothing for the
field. A switched-off entry is written, replaced and removed by its key like any other.

*Per record.*

- `SyslogServer`: whether the destination receives messages while switched on is *roles*. On a
  family that holds a fixed set of destination slots, a slot switched off that holds a host is a
  destination with `enabled=False`; a slot that holds no host is no destination.
- `NtpServer`: the entry's own switch, whether the client is on or off; the client is
  `get_ntp_enabled`.
- `AaaServerConfig`: the registered server's own switch; `acct_port` keeps its meaning (the
  server's accounting part). `add_server(..., enabled=False)` registers the server switched off;
  `update_server(name, enabled=…)` switches it, `None` changing nothing, as for the other
  parameters of `update_server`. An order of `OperatorLogin` may name a server held switched off:
  it is registered.
- `SnmpCommunity`: the community's own switch; `set_communities` writes it with the list.

*The NTP client switch.* `get_ntp_enabled` reads the switch of the device's NTP client: `True`,
`False`, or `None` where the family has no such switch. Three cases, as for
`InterfaceDhcp.get_dhcp_service_enabled`: where the family holds the switch, the read returns its
state; where the family's cited pages establish that it has none, the read returns `None` and
`set_ntp_enabled` refuses; where the cited pages neither show the switch nor establish its
absence, both members raise `NotSupportedError`. `set_ntp_enabled` writes the switch only. A server
write no longer switches the client, and is no longer refused while the client is off.

*`NtpSyncStatus`.* The status keeps operational values only. `DISABLED` is renamed in place to
`NOT_RUNNING`, an operational value: synchronisation does not run. The administrative half, the
switch, moves to `get_ntp_enabled`; "no server held" is read from `get_ntp_servers`.

*Docstring sentences.*

- `SyslogServer`, a new last paragraph: "``enabled`` is the destination's administrative state.
  ``False`` means the device holds the destination in its configuration switched off; ``True``
  otherwise, also on a family whose destination has no such switch. A family that cannot switch a
  destination off refuses ``False`` per value. A destination slot switched off that holds a host
  is a destination with ``enabled=False``; a slot that holds no host is none."
- `SyslogConfig.get_syslog_servers`, **replaced** (unreleased): "A destination the device holds
  that receives no messages is not reported: an empty *roles* list on a
  :class:`~testprotocols.models.SyslogServer` means every message of the roles the family can map,
  never none." becomes: "Every destination the device holds is reported, one switched off with
  ``enabled=False``. An empty *roles* list means every message of the roles the family can map,
  never none: a destination the device holds that no rule of the family selects any message for
  cannot be stated by the record and is not reported."
- `SyslogConfig.set_syslog_servers`, **replaced** (unreleased): "a held destination that receives
  no messages is left alone." becomes: "a held destination that no rule of the family selects any
  message for is left alone."
- `NtpServer`, a new last paragraph: "``enabled`` is the server entry's administrative state, as
  ``SyslogServer.enabled`` states it for a destination. The NTP client's own switch is
  ``NtpConfig.get_ntp_enabled``."
- `NtpConfig.get_ntp_servers`, **replaced** (released): "Return the configured NTP servers."
  becomes: "Return every NTP server the device holds, one switched off with ``enabled=False``."
  The released meaning is kept: a switched-off server is configured.
- `NtpConfig.get_ntp_enabled`, new: "Return whether the device's NTP client is switched on.
  ``True``, ``False``, or ``None`` where the family has no such switch. Three cases: where the
  family holds the switch, the read returns its state; where the family's cited pages establish
  that it has no such switch, the read returns ``None`` and the write refuses; where the cited
  pages neither show the switch nor establish its absence, both members raise
  ``NotSupportedError``."
- `NtpConfig.set_ntp_enabled`, new: "Write the switch of the device's NTP client; the member
  writes the switch only. Raises ``NotSupportedError`` where the family has no such switch, and
  where the cited pages neither show the switch nor establish its absence
  (``get_ntp_enabled``). A write rejected at any step raises naming the step; the driver puts
  nothing back. The state is then the as-found switch where the family commits atomically,
  otherwise the steps applied before the rejection."
- `NtpSyncStatus`, the sentence "``DISABLED``: NTP is off, or no server is configured. It never
  means "configured but none reachable yet"." becomes: "``NOT_RUNNING``: synchronisation does not
  run on the device: its NTP client is switched off, or it holds no server. Which of the two is
  read from ``NtpConfig.get_ntp_enabled`` and ``get_ntp_servers``. It never means "running, but
  following none yet" (``UNSYNCHRONISED``)."
- `AaaServerConfig`, a new last paragraph: "``enabled`` is the registered server's administrative
  state, as ``SyslogServer.enabled`` states it for a destination; ``acct_port`` is its accounting
  part only."
- `AaaClient.add_server`, a new paragraph: "*enabled* ``False`` registers the server switched off;
  a family that cannot switch a server off refuses it per value." `update_server`: "*enabled*
  switches the server on or off; ``None`` changes nothing."
- `SnmpCommunity`, a new last sentence: "``enabled`` is the community's administrative state, as
  ``SyslogServer.enabled`` states it for a destination."
- `OperatorLogin`: the three sentences on the AAA model switch quoted under *Need* are **removed**
  (unreleased), and so is the sentence of `set_login_order` on the remote-login lines; the
  member's "the write does not switch the lines" stays as "The write does not switch the
  remote-login lines." (unreleased).
- `OperatorLogin.set_aaa_model_enabled`, changed (unreleased): "Switching it off while orders are
  held is allowed where the family's cited pages show the form and its effect; where they show
  the form but document switching back as unsupported, or do not state what it does to the held
  orders, a write of ``False`` is refused per value." becomes "Switching it off is allowed
  whatever orders are held, where the family's cited pages show the form. Where they document
  switching back on as unsupported, a write of ``False`` is refused per value: switching back is
  this member's own undo ("Undo"), not another object's state." What the switch does to the held
  orders is the family's behaviour, and is not stated on the member.

Choices of the author:
- `get_ntp_enabled` returns `bool | None` with the three cases of the existing device-wide switch
  members (`get_dhcp_service_enabled`, `get_aaa_model_enabled`); the alternative, `bool` with
  `True` on a family without a switch (the rule of the state fields), reads "switched on" on a
  family that has no switch and whose client runs whenever a server is held.
- The status member is renamed to `NOT_RUNNING`; the alternative, keeping the word `DISABLED` with
  the narrowed sentence, keeps a word that reads as the switch the new member reads.
- The syslog destination that no rule selects any message for stays out of the read, with its
  reason stated: the record cannot state "no roles". The alternative, raising over it, makes the
  whole list unreadable on a family that holds such an action by default.
- `update_server(enabled=None)` means "no change", as every other parameter of that member; the
  alternative, a required parameter, breaks every released caller of `update_server`.

**Mechanism**: extend

Per symbol:

- `SyslogServer.enabled`, `NtpServer.enabled`, `AaaServerConfig.enabled`: `defaulted field` on
  released records; no field states the state and a driver alone cannot.
- `SnmpCommunity.enabled`: `defaulted field` (the record is unreleased: before 0.14.0 an in-place
  edit).
- `AaaClient.add_server`, `update_server` (*enabled*): `extend`. A structural protocol is met only
  by an implementer that accepts the new keyword, so every implementer adds it; the migration line
  is "accept `enabled`; refuse `False` per value where the family has no switch". No lower rung
  fits: the record is written through these two members only.
- `NtpConfig.get_ntp_enabled`, `set_ntp_enabled`: `extend`. The switch is device-wide, so a field
  of `NtpServer` would give one setting as many writers as there are servers; no released member
  reads or writes it.
- `NtpConfig.get_ntp_servers` sentence: a released sentence restated with no change of meaning.
- `NtpSyncStatus.DISABLED` → `NOT_RUNNING`, and its sentence: unreleased; edited in place. No
  deprecation path is needed: the enum is not in 0.13.0.
- `SyslogConfig` sentences, `OperatorLogin` sentences (the three AAA model refusals, the
  remote-login-lines refusal of `set_login_order`, the effect-based refusal of
  `set_aaa_model_enabled(False)`): unreleased; edited in place.

**Placement**: **promote** — `testprotocols.models.syslog`, `testprotocols.models.switch`,
`testprotocols.models.radius`, `testprotocols.models.router`, `testprotocols.aaa_client`,
`testprotocols.ntp_config`, `testprotocols.syslog_config`, `testprotocols.operator_login`.

*Bar for a state field* (two reviewed families document the form):

| Record | Families with the form | Page-cited or same OS | Driver-cited | Bar |
| --- | --- | --- | --- | --- |
| `SyslogServer` | 7 | 1 | 6 | met on the drivers' citations; a family where a device check finds no switch reads `True` and refuses `False` per value (rule (b)) |
| `NtpServer` | 2 | 2 | 0 | met |
| `AaaServerConfig` | 2 (3 across the router and switch sets) | 2 | 0 | met |
| `SnmpCommunity` | 3 of 8 router families | 1 | 2 | met on the drivers' citations; a family where a device check finds no switch reads `True` and refuses `False` per value (rule (b)) |

*Core threshold for the NTP pair.* 14 of the 18 families that implement `NtpConfig` hold a client
switch (8 page-cited or same OS, 6 driver-cited): router families 6 of 8, switch families 4 of the
6 that implement the capability, CPE gateway families 4 of the 4 that implement it. The majority
passes on every set. The trigger-family half: on the CPE gateway set both trigger families hold it
(driver-cited); on the router set 1 of the 3 trigger families holds it (page-cited), and for the
other 2 the cited pages neither show a switch nor establish its absence. The switch set names no
trigger families. The pair is core on the CPE gateway set; on the router set it is a documented
per-method unsupported case on the 2 trigger families where the switch is not established (both
members raise, the third case above), with a `GAPS.md` entry, until a page or the device check
(Device checks) shows the form.

**Affected**: `SyslogConfig` (composed by the SD-WAN appliance, the managed switch, the managed
router, the CPE gateway, the traffic controller and the QoE client), `NtpConfig` (managed router,
managed switch, CPE gateway), `AaaClient` (managed router, managed switch, and every archetype
composing `RadiusClient`), `SnmpAgent` and `OperatorLogin` (managed router). *Breaking for driver
authors*: `AaaClient` implementers accept `enabled` on both members; `NtpConfig` implementers add
the two members, or the stubs raising `NotSupportedError`; `NtpSyncStatus.NOT_RUNNING` replaces
`DISABLED` in every driver that emits it.

Reference drivers:

| Change | Router | Switch | CPE | Appliance |
| --- | --- | --- | --- | --- |
| syslog destination left out → reported with `enabled=False` | 2 | 2 | 2 | 2 |
| NTP server left out → reported | 2 | 0 | 1 | — |
| every server left out while the client is off → reported | 1 | 1 | 2 | — |
| NTP client pair implemented (read and write) | 6 | 4 | 4 | — |
| NTP client pair: a documented per-method unsupported case | 2 | 2 | 0 | — |
| `DISABLED` → `NOT_RUNNING` (a rename) | every driver that emits it | as router | as router | — |
| AAA server raise or misread → reported | 2 | 1 | — | — |
| SNMP community left out or misread → reported | 3 | — | — | — |
| a server write no longer refused, or no longer switching the client | 0 | 1 | 1 | — |
| an order naming a switched-off server no longer refused | 1 | — | — | — |
| pre-check of the AAA model switch dropped | 1 | — | — | — |
| refusal of an order while a remote-login line does not use the login order dropped | 2 | — | — | — |
| refusal of `set_aaa_model_enabled(False)` rests on the documented unsupported way back alone (the effect clause goes) | 1 | — | — | — |

`testoperations`: no operation reads these records or members; none changes.

Consumers: a construction without the fields means what it meant. *Read results that change*:
`get_syslog_servers` lists switched-off destinations it left out (released member, the leaving
out unreleased); `get_ntp_servers` lists switched-off servers, and on 4 families every server
while the client is off (released member); `list_servers` returns servers it raised over or read
as on; `get_communities` lists communities it left out. A test that wrote `get_ntp_servers()` back
on a family that left servers out now writes them back too, which is what the device holds.

**Neutrality evidence**: "—" means the family has none in the cited pages; "n.e." not
established. The configuration mechanism of Junos OS (`deactivate` / `activate`: the statement is
kept, marked `inactive:`, and not applied at commit; CLI User Guide, "Deactivate and Reactivate
Statements and Identifiers") reads as the object's own state off on every entry below.

*Syslog destination* (`SyslogConfig` reaches the router, switch, CPE and appliance lists):

| Family | Form | Source | Level |
| --- | --- | --- | --- |
| FortiOS (router; FortiGate, appliance) | `config log syslogd[N] setting`, `status`; four slots, each its own switch | FortiOS 7.2.0 CLI Reference (cited by the drivers) | driver-cited |
| FortiSwitchOS (switch) | slot `status {enable \| disable}` | FortiSwitch CLI Reference (cited by the driver) | driver-cited |
| Junos OS (router; on EX, switch) | the mechanism on `system syslog host …` | as above | same OS |
| prplOS (CPE) | TR-181 `Device.Syslog.Action.{i}.Enable` (with `LogRemote.Enable`) | tr181-syslog data model (cited by the driver) | driver-cited |
| RDK-B (CPE) | `X_CISCO_COM_Diagnostics.Syslog.RemoteLog.Enable` | CcspPandM (cited by the driver) | driver-cited |
| Prisma SD-WAN (appliance) | syslog server `enabled` | Prisma SD-WAN API (cited by the driver) | driver-cited |
| Omada (switch) | site `remoteLog.enable` (one destination) | Omada Open API 6.2.0, `RemoteLogSettingVO` (cited by the driver) | driver-cited |
| RouterOS (router, CPE) | — for the destination (the logging action); a logging rule has `disabled`, the rule's own state | RouterOS Manual, System Logging (cited by the driver) | driver-cited |
| IOS-XE, Catalyst 9200 (IOS-XE), Arista EOS, Aruba AOS-CX, Comware 7, VRP, OneOS6, SR OS, Meraki MS, Meraki MX, Catalyst SD-WAN, VeloCloud, OpenWrt | n.e. per destination (device-wide logging switches exist on some: another object) | the drivers' sources | n.e. |
| FRITZ!OS, Aruba Instant On, UniFi | the capability is refused | the drivers' sources | — |

*NTP server entry*: RouterOS, flag `X` "The entry is disabled." (RouterOS Manual 7.26, "servers",
fetched); Junos OS, the mechanism on `system ntp server …` (same OS); every other family: n.e.

*AAA server*: RouterOS `/radius`, flag `X` "The entry is disabled and is not used." (RouterOS
Manual, RADIUS; page); Junos OS and Junos OS on EX, the mechanism on `radius-server` and
`tacplus-server` (same OS). Not mapped to it: FortiOS and FortiSwitchOS `accounting-server`
`status`, the accounting part (`acct_port`); SR OS `remote-servers radius admin-state`
"Administrative state of the authentication server" (MD-CLI Command Reference 24.10.R1), a switch
per protocol over every server of it, another object. Every other family: n.e.

*SNMP community* (router list): FortiOS `config system snmp community`, `status`: "enable (a
disabled community admits no one)" (FortiOS 7.2 CLI Reference, quoted by the driver); RouterOS
`/snmp community` `disabled` (the general disable command; cited by the driver); Junos OS, the
mechanism on `snmp community …` (same OS); IOS-XE, VRP, SR OS: a switch of the whole agent (`no
snmp-server`; `snmp-agent`; `management-interface snmp admin-state`), another object; Comware 7,
OneOS6: n.e.

*NTP client switch*:

| Family | Set | Form | Source | Level |
| --- | --- | --- | --- | --- |
| IOS-XE | router (trigger) | n.e. | — | n.e. |
| VRP | router (trigger) | `ntp-service enable` / `undo ntp-service enable`, enabled by default | Command Reference V300R019 §5.4.13 (p. 654) | page |
| OneOS6 | router (trigger) | n.e. | — | n.e. |
| Junos OS | router | the mechanism on `system ntp`; what the clock does then: n.e. | as above | same OS |
| SR OS | router | `configure system time ntp admin-state` (default disable); `show system ntp` "Admin Status" | MD-CLI Command Reference 24.10.R1 | page |
| Comware 7 | router | `ntp-service enable`; "with initial configuration, the NTP service is disabled" | Command Reference, NTP commands | page |
| FortiOS | router | `config system ntp`, `set ntpsync {enable \| disable}` | FortiOS 7.2.0 CLI Reference (cited by the driver) | driver-cited |
| RouterOS | router, CPE | `/system ntp client` `enabled`: "Enable the NTP client. When disabled, `status` is `stopped`. Default: no." | RouterOS Manual 7.26, "client" (fetched) | page |
| FortiSwitchOS | switch | `ntpsync {enable \| disable}`: "Enable or disable whether the system time is synchronized with the NTP server.", default `enable` | FortiSwitch 7.6.7 CLI Reference, `config system` | page |
| Aruba AOS-CX | switch | System `ntp_config.enable`, "Enables NTP" | AOS-CX REST 10.15 (cited by the driver) | driver-cited |
| Omada | switch | site `ntpEnable` | Omada Open API 6.2.0, `SiteEntity` (cited by the driver) | driver-cited |
| Junos OS on EX | switch | as Junos OS | as above | same OS |
| Arista EOS, Catalyst 9200 (IOS-XE) | switch | n.e. | — | n.e. |
| prplOS | CPE (trigger) | TR-181 `Device.Time.Enable`; `Time.Status` | tr181-time data model (cited by the driver) | driver-cited |
| OpenWrt | CPE (trigger) | `system.ntp`, `option enabled` | OpenWrt UCI `system` (cited by the driver) | driver-cited |
| RDK-B | CPE | TR-181 `Device.Time.Enable` | CcspPandM (cited by the driver) | driver-cited |
| FRITZ!OS, Meraki MS, Aruba Instant On, UniFi | — | the capability's members are refused | the drivers' sources | — |

The removed `OperatorLogin` sentences concerned another object: on IOS-XE "AAA features are not
available until you enable AAA globally using the aaa new-model command" (Cisco AAA configuration
guide); what a write does there while the model is off is the family's behaviour. The refusal of
an order while a remote-login line does not authenticate by the login order is dropped by the
IOS-XE and Comware 7 drivers; how a line authenticates is the line's own setting
(`set_remote_login_auth`). The refusal of `set_aaa_model_enabled(False)` stays on IOS-XE only,
on the ground its driver cites: switching back from the AAA model is documented as not
supported; the second ground it cited, that the effect on the held orders is not stated, goes.

*Corpus impact*: syslog destination 7 families (1 same OS, 6 driver-cited); NTP server 2 (1 page,
1 same OS); AAA server 2 (both page or same OS); SNMP community 3 of 8 router families (1 same OS,
2 driver-cited): the state-field bar is met on each record. The NTP client pair: 14 of 18 families
(8 page-cited or same OS, 6 driver-cited); core on the CPE gateway set; on the router set the
trigger half is 1 of 3, and the other 2 are a documented per-method unsupported case until a page
or a device check shows the form. `OperatorLogin`: 2 router drivers drop the remote-login-lines
refusal; 1 keeps the refusal of `set_aaa_model_enabled(False)` on the documented way back alone.

Out of this item: a switch per AAA protocol over every server of it (1 router family) and a
device-wide logging switch (1 router family page-cited, 1 not established) stay plugin-local. The
item states nothing about whether a server is used while the client, the agent, a protocol switch
or the AAA model is off.

Question 8 (every write verifiable): `set_syslog_servers` (`enabled`) is read back by
`get_syslog_servers`; `set_ntp_servers` by `get_ntp_servers`; `add_server` and `update_server`
(`enabled`) by `list_servers` and `get_server`; `set_communities` by `get_communities`;
`set_ntp_enabled` by `get_ntp_enabled`.

### P16 — capability protocol `PortLink` and port records: a port's own setting, apart from link

**Item**: `P16` — capability protocol (`PortLink`, unreleased; `PortStatus`, `PortPoe`,
`SwitchPorts`, released) and model (`PortStatusEntry`, `LinkState`, `PortAdminState`,
`PoePortStatus`, `PoeStatus`, `StpPortState`, `SwitchPort`, released).

**Need**: every family switches a physical port off by a setting of its own and keeps it. The
contract reads and writes that setting only on the switch set (`SwitchPort.enabled`) and on a
port the router lists as a routed interface (`RoutedInterface.enabled`). On the router and CPE
gateway sets a port that is no routed interface (a port in layer-2 mode, a gateway's LAN or WAN
port) has no write, and its only administrative read is a value of the observed link enum:
`LinkState` ("Observed per-port link state.") holds `UP`, `DOWN` and `DISABLED`, the last with no
sentence. Of the 22 families that implement `PortStatus`, 20 reference drivers report
`DISABLED` for a port switched off, giving it precedence over the carrier (router families 8 of
8, switch families 7 of 9, CPE gateway families 5 of 5); 1 reads such a port as `DOWN`; on 1 it
is not established. An administrative value sits in an observed field, so a test cannot read
both whether a port is switched off and whether it has link, and cannot switch a router or
gateway port off for a failover step.

The same holds for PoE: `PortPoe.set_enabled` ("Enable or disable PoE on *port*.") has no
paired read, and its state is folded into `PoeStatus` ("Observed Power-over-Ethernet delivery
state for a port."), whose `DISABLED` and `OFF` have no sentence: of the 9 switch families, 8
reference drivers report `DISABLED` for a port whose PoE is switched off (4 from a device word,
4 from the switch they read), and map other device words to `OFF`.

*What was checked.* `SwitchPort.enabled` is the switch set's read and write; its docstring does
not define it. `RoutedInterface.enabled` reaches a port only where `RoutedInterfaces` lists it,
and "A port the device holds in layer-2 (switching) mode is no routed interface". `PortLink`
(router set only, unreleased) writes a port's speed, duplex and negotiation, keyed by "a port
name as ``PortStatus`` lists it". `PortAdminState` ("Administrative enable/disable state of a
port.") is exported and no member or record uses it. `LinkAdminState` and
`IpInterface.is_link_admin_up` cover a host interface, which already reads its administrative
state apart from its carrier. `StpPortState.DISABLED` is an observed spanning-tree value (below).

**Proposed design**:
```python
# PortStatusEntry (testprotocols.models.switch), a new last field
admin_enabled: bool | None = field(default=None, kw_only=True)  # the port's own setting

# PortLink (testprotocols.port_link), new
def set_port_enabled(self, port: str, enabled: bool) -> None: ...

# PoePortStatus (testprotocols.models.switch), a new last field
admin_enabled: bool | None = field(default=None, kw_only=True)  # the port's PoE switch

# CpeGatewayDevice (testprotocols.devices.cpe_gateway), a new composed capability
port_link: PortLink
```
Both records are `@dataclass` with positional fields; the new fields are keyword-only. The keys
are unchanged (*name*; *port*).

*`admin_enabled` on `PortStatusEntry`.* The port's administrative state as the device holds it:
`False` when the port is switched off by its own setting, `True` otherwise, also on a family
whose port has no such setting; `None` only where the family holds the setting and publishes no
read of it, so the driver cannot tell. `None` never counts as on or off. On the switch set it is
the setting `SwitchPort.enabled` writes; on a family whose routed interface on a physical port is
the port itself, the setting `RoutedInterface.enabled` writes: one device setting, read by two
members.

*`set_port_enabled`.* Switches the port named as `PortStatus` lists it off (`False`) or on
(`True`), and nothing else; raises `KeyError` for a port `PortStatus` does not list. Paired read:
`PortStatus.get_port_status(port).admin_enabled`. Refused per value (`NotSupportedError`, before
anything is sent): `False` on a family whose port has no such setting; any value on a family whose
read gives `None`; any value for a port whose setting `RoutedInterfaces` reads and writes as a
listed routed interface's `enabled`, naming the interface and `RoutedInterfaces.set_interface`,
so the setting keeps one writer.

*`LinkState`.* After `admin_enabled` lands, `link_state` is the port's link as the device finds
it. `DISABLED` is deprecated: an updated driver reports the link (`DOWN` where the family prints
one status column for a port switched off, the printed link where it prints both) with
`admin_enabled=False`. During the period a driver may still report `DISABLED` with its released
reading (switched off, whatever the carrier), and fills `admin_enabled=False` beside it.

*PoE.* `PoePortStatus.admin_enabled` is the port's PoE switch, the setting `PortPoe.set_enabled`
writes, with the meanings of `PortStatusEntry.admin_enabled`. `PoeStatus.DISABLED` is deprecated
the same way: an updated driver reports `OFF` with `admin_enabled=False`.

*`PortAdminState`* is deprecated with no successor: the contract states an administrative state
as a `bool` everywhere it holds one.

*`StpPortState.DISABLED`* is left as it is. Established: 7 switch reference drivers and 1 CPE
gateway reference driver map a device word for a port that takes no part in spanning tree to it.
Not established: for any family, whether the device prints that word for a port switched off, a
port without link, or both. It is an observed value either way; no change is proposed until the
families' pages show what it covers.

*Docstring sentences.*

- `PortStatusEntry`, a new paragraph: "*admin_enabled* is the port's administrative state:
  ``False`` when the port is switched off by its own setting, ``True`` otherwise, also on a family
  whose port has no such setting; ``None`` where the family publishes no read of the setting.
  *link_state* is the port's link as the device finds it. On an archetype that composes
  ``SwitchPorts`` the setting is the one ``SwitchPort.enabled`` writes; on a family whose routed
  interface on a physical port is the port itself, the one ``RoutedInterface.enabled`` writes."
- `PortStatusEntry`, "Observed per-port link state and counters (read-only)." becomes "Per-port
  state and counters, as the device reports them (read-only)."
- `LinkState`: "Observed per-port link state." becomes: "The port's link as the device finds it.
  ``UP``: the link is up. ``DOWN``: it is not, a port switched off included
  (``PortStatusEntry.admin_enabled``). Deprecated: ``DISABLED`` (the port switched off, whatever
  its link); an updated driver reports the link, ``DOWN`` where the family prints no link for a
  port switched off, with ``admin_enabled=False``. A reader that tested ``link_state is
  DISABLED`` tests ``admin_enabled is False``. Removal not before the first release 6 months
  after the release that deprecates it."
- `PortLink`, the module docstring "the configured speed, duplex and negotiation of a physical
  port" becomes "the configured speed, duplex and negotiation of a physical port, and its
  administrative state"; the protocol gains `set_port_enabled` with the text above.
- `SwitchPort`, a new paragraph: "``enabled`` is the port's administrative state: ``False`` when
  the port is switched off by its own setting; ``True`` otherwise. ``PortStatusEntry.admin_enabled``
  reads the same setting."
- `PoePortStatus`, a new paragraph: "*admin_enabled* is the port's PoE switch, the setting
  ``PortPoe.set_enabled`` writes, with the meanings of ``PortStatusEntry.admin_enabled``."
- `PoeStatus`: "Observed Power-over-Ethernet delivery state for a port." gains: "``OFF``: the port
  delivers no power and is neither searching nor at fault, its PoE switched off included
  (``PoePortStatus.admin_enabled``). Deprecated: ``DISABLED`` (PoE switched off); an updated
  driver reports ``OFF`` with ``admin_enabled=False``. Removal not before the first release 6
  months after the release that deprecates it."
- `PortPoe.set_enabled` gains: "Paired read: ``get_status(port).admin_enabled``."
- `PortAdminState`: "Deprecated, with no successor: an administrative state is a ``bool``
  (``SwitchPort.enabled``, ``PortStatusEntry.admin_enabled``). Removal not before the first
  release 6 months after the release that deprecates it." `LinkAdminState`, its sentence "Not
  :class:`~testprotocols.models.PortAdminState`: a switch port is ``enabled`` or ``disabled`` […]"
  becomes "A switch port's administrative state is ``SwitchPort.enabled``; a host interface is set
  ``up`` or ``down``, and the released words are those."

Choices of the author:
- The read is a field of the status record every archetype composing `PortStatus` already reads,
  not a `get_port_enabled` member on `PortLink`: one migration from `LinkState.DISABLED` on all
  three sets. The cost is a second read of one setting on the switch set (beside
  `SwitchPort.enabled`), which the docstring states.
- `admin_enabled: bool | None` with `None` as the default: a plugin driver not yet updated reads
  "cannot tell", not "on". The alternative, `bool = True`, makes such a driver report every port
  switched on.
- `admin_enabled`, not `enabled`, on the two status records: the name says the field is the
  setting inside an observed record; configuration records keep `enabled`.
- The write extends `PortLink`, which owns the settings of a physical port, and `PortLink` is
  composed on the CPE gateway. Alternatives: a new capability for the one member (rung 6, a
  capability for one concern `PortLink` already holds), or a write on `PortStatus` (the switch set
  composes it too, where `SwitchPorts.set_port` already writes the setting: two writers).
- A port that is a listed routed interface keeps `RoutedInterfaces.set_interface` as its one
  writer; the alternative, two writers of one setting, is the overlap question 11 rules out.

**Mechanism**: deprecate

Per symbol:

- `PortStatusEntry.admin_enabled`: `defaulted field`. No field or member reads a router or gateway
  port's setting today; a driver alone cannot report it.
- `PortLink.set_port_enabled`: `extend` (the protocol is unreleased: before 0.14.0 an in-place
  addition). No lower rung fits: no member writes the setting of a port that is no routed
  interface, and a field of `PortLinkConfig` would make every speed write also write the
  administrative state.
- `CpeGatewayDevice.port_link`: `reuse` of `PortLink` as extended. On the CPE gateway set
  `set_port_link` and `get_port_link` are a documented per-method unsupported case on each family
  until its pages show the link setting.
- `LinkState.DISABLED`: `deprecate`, the treatment the contract gave `UplinkState.STANDBY`: the
  member is deprecated on the row of the field that carries it (`PortStatusEntry.link_state`,
  kind `field`); the truth arrives in a new field beside it, so no opt-in selector and no flipped
  default are needed; at removal the member goes. It lands only after `admin_enabled`: without it
  a router or gateway port has no administrative read.
- `PoePortStatus.admin_enabled`: `defaulted field`. `PoeStatus.DISABLED`: `deprecate`, as
  `LinkState.DISABLED`. The `OFF` sentence states a released member that had none.
- `PortAdminState`: `deprecate`, with no successor (the `@deprecated` marker, as the contract
  marks `VPNPeerStatus`), then `remove`.
- `SwitchPort`, `LinkAdminState`, `PortPoe.set_enabled` sentences: released text restated or
  added, with no change of meaning.

**Placement**: **promote** — `testprotocols.models.switch`, `testprotocols.port_link`,
`testprotocols.port_poe`, `testprotocols.devices.cpe_gateway`; `DEPRECATIONS.md` rows for
`LinkState.DISABLED`, `PoeStatus.DISABLED`, `PortAdminState`.

*Bar and core threshold.* The read field: 20 of 22 families publish the port's setting (router 8
of 8, switch 7 of 9, CPE gateway 5 of 5). The write: on the router set every trigger family and 8
of 8 hold it (6 page-cited, 2 driver-cited): core. On the CPE gateway set 4 of 5 hold a stored
switch (all driver-cited); of the 2 trigger families 1 holds it (driver-cited) and for the other
the stored form is not established: on that family the write is a documented per-method
unsupported case until a page or the device check (Device checks) shows the stored form. The
PoE field: 8 of 9 switch families (driver-cited).

**Affected**: `PortStatus` (composed by the managed router, the managed switch and the CPE
gateway), `PortLink` (managed router; now the CPE gateway), `PortPoe`, `SwitchPorts` (managed
switch), `PortStatusEntry`, `PoePortStatus`, `LinkState`, `PoeStatus`, `PortAdminState`,
`LinkAdminState`. *Breaking for driver authors*: `PortLink` implementers add `set_port_enabled`
or the stub raising `NotSupportedError`; CPE gateway drivers compose `port_link`.

| Set | Change |
| --- | --- |
| router families (8) | fill `admin_enabled` from the bit each already reads to emit `DISABLED`; implement `set_port_enabled` (8) |
| switch families (9) | fill `admin_enabled` (7; 1 reads `None` until the setting's read is established; 1 refuses the capability); `PoePortStatus.admin_enabled` (8) |
| CPE gateway families (5) | fill `admin_enabled` (5); compose `PortLink`: `set_port_enabled` (4; 1 a documented unsupported case), `set_port_link` and `get_port_link` as each family's pages show them |

After the period, every emitting driver reports `DOWN` (or the printed link) where it reported
`DISABLED` (20 drivers), and `OFF` where it reported `PoeStatus.DISABLED` (8).

`testoperations`: no operation reads `PortStatusEntry`, `LinkState`, `PoePortStatus` or
`PoeStatus`; none changes.

Consumers: nothing changes while the period runs for a driver that keeps the released values. A
test that tested `link_state is LinkState.DISABLED` or `status is PoeStatus.DISABLED` tests
`admin_enabled is False`; with an updated driver it must. *Read results that change*: an updated
driver reports a port switched off as `DOWN` (or its printed link) and a port whose PoE is
switched off as `OFF`.

**Neutrality evidence**: the setting that switches a physical port off. "n.e." not established.

| Family | Set | Form | Status display: setting and link apart? | Source | Level |
| --- | --- | --- | --- | --- | --- |
| IOS-XE | router (trigger) | `shutdown` | one column: "administratively down" | Interface and Hardware Component Command Reference, `show interfaces` | page |
| VRP | router (trigger) | `shutdown` | current state | Command Reference V300R019 §6.1.5 (p. 807) | page |
| OneOS6 | router (trigger) | `shutdown`; "When an interface is administratively down, the device acts as if such an IP address is not known in the device" | the wording: n.e. | Data Book §8.17 | page |
| Junos OS | router | `disable`: "Disable a physical or a logical interface, effectively unconfiguring it." | apart: "Administratively down" beside "Physical link is Down" | CLI Reference, `disable (Interface)` (fetched); `show interfaces extensive` | page |
| SR OS | router | `port … admin-state disable` | apart: "Admin State", "Link", "Port State" | Clear, Monitor, Show and Tools Command Reference, `show port` | page |
| Comware 7 | router | `shutdown` | one: "Current state: Administratively DOWN" | Command Reference, 02-Ethernet interface commands | page |
| FortiOS | router | `config system interface`, `set status {up \| down}` | n.e. | FortiOS 7.2.0 CLI Reference (cited by the driver) | driver-cited |
| RouterOS | router, CPE | `/interface disable` (flag `X`) | apart: `disabled` beside the monitor's `status` | RouterOS Manual, Console (cited by the driver) | driver-cited |
| Arista EOS | switch | `shutdown` | one: "disabled" | EOS User Manual, "Ethernet Ports" | page |
| Aruba AOS-CX | switch | `admin` up or down | apart: `admin_state`, `link_state` | AOS-CX REST 10.15 (cited by the driver) | driver-cited |
| Catalyst 9200 (IOS-XE) | switch | `shutdown` | as IOS-XE | as IOS-XE | page |
| FortiSwitchOS | switch | `switch physical-port`, `status` | n.e. | FortiSwitch CLI Reference (cited by the driver) | driver-cited |
| Junos OS on EX | switch | as Junos OS | as Junos OS | as Junos OS | page |
| Meraki MS | switch | port `enabled` | one field, words `Connected`, `Disconnected`, `Disabled` | Dashboard API (cited by the driver) | driver-cited |
| Omada | switch | port `disable` | `linkStatus` apart | Omada Open API 6.2.0, `OswPortStatusVO` (cited by the driver) | driver-cited |
| UniFi | switch | n.e. | `UP` and `DOWN` only | UniFi Network Integration API 9.4.19 | n.e. |
| Aruba Instant On | switch | n.e. (no published plane) | — | Management and Configuration Guide | n.e. |
| prplOS | CPE (trigger) | TR-181 `Device.Ethernet.Interface.{i}.Enable` | apart: `Status` | tr181-ethernet data model (cited by the driver) | driver-cited |
| OpenWrt | CPE (trigger) | the read: the kernel's administrative flag, ubus `up`, beside `carrier`; a stored per-port switch: n.e. | apart | ubus `network.device` (cited by the driver) | driver-cited (read); n.e. (stored write) |
| RDK-B | CPE | as prplOS | apart | CcspPandM (cited by the driver) | driver-cited |
| FRITZ!OS | CPE | `LANEthernetInterfaceConfig` `NewEnable` | apart: `NewStatus` | TR-064 LANEthernetInterfaceConfig (cited by the driver) | driver-cited |

The configuration mechanism of Junos OS (`deactivate`: the statement is kept and not applied at
commit) held on a port's configuration is a setting block of the port, which exists without it:
the `disable` inside reads as not set, and the status display reports the port as the device runs
it. The read field reports what each family's status display shows, so it is truthful whatever
the configuration holds.

*PoE* (switch list): per-port PoE switch on Arista EOS, Aruba AOS-CX, FortiSwitchOS and Junos OS on
EX, each printing its own word `disabled` for it; on Catalyst 9200 (`power inline never`), Meraki
MS (`poeEnabled`), Omada and UniFi (a port PoE flag), the driver reads the flag; Aruba Instant
On: n.e. Device words mapped to `OFF` today: `denied` and `power_down` (Aruba AOS-CX), `OFF`
(Junos OS on EX), `Off` (FortiSwitchOS), `DOWN` (UniFi). All driver-cited.

*Spanning tree*: Arista EOS, Aruba AOS-CX, Catalyst 9200, FortiSwitchOS, Junos OS on EX, Meraki
MS and Omada (switch) and RouterOS (CPE, bridge) map a device word "disabled" or "DIS" to
`StpPortState.DISABLED`; no collected page states for any of them whether the word covers a port
switched off.

*Corpus impact*: the port's setting is held on 20 of 22 families (9 page-cited, 11 driver-cited),
read today through `LinkState.DISABLED` by 20 reference drivers; the write meets the core
threshold on the router set (3 of 3 trigger families, 8 of 8) and the majority on the CPE gateway
set (4 of 5; trigger half 1 of 2, the other a documented per-method unsupported case until its
stored form is shown). PoE switch: 8 of 9 switch families (driver-cited).

Out of this item: a device-wide switch over every physical port (1 family) and an aggregate whose
switch-off downs its members (2 families) are other objects and stay plugin-local; the meaning of
`StpPortState.DISABLED` waits for the families' pages. The item states nothing about what a port
switched off does to the objects on it.

Question 8 (every write verifiable): `PortLink.set_port_enabled` is read back by
`PortStatus.get_port_status(port).admin_enabled`; `PortPoe.set_enabled` by
`PortPoe.get_status(port).admin_enabled`; `SwitchPorts.set_port` (`enabled`) by `get_port`,
unchanged.

### P17 — models `UplinkStatus`, `WanConnectionState`: a WAN uplink's own setting

**Item**: `P17` — model (`UplinkStatus`, released; `WanConnectionState`, unreleased) and
capability protocol (`WanLinkAdmin`, released, newly composed by the SD-WAN appliance).

**Need**: a WAN uplink of an appliance, and a gateway's WAN connection, can be switched off by a
setting of its own and kept. No read reports that setting:

- *Appliance.* `UplinkStatus.state` "says only whether the uplink is usable", and `DOWN` and
  `NOT_CONNECTED` "keep their meanings". An uplink switched off is reported (never left out) with
  an operational word on 5 of 5 reference drivers, so a failover test that switches an uplink off
  cannot assert "switched off, not failed". Nothing on the archetype writes the setting today:
  it composes no `WanLinkAdmin`, on the recorded ground that "no reviewed managed-appliance API
  publishes an admin-down operation for its own uplink" (`SPLITS.md`, 2026-06-12, and the
  archetype's docstring: "an API-managed appliance cannot admin-down its own uplink"). Every
  reviewed appliance family now shows the setting in its published sources (Neutrality
  evidence).
- *CPE gateway.* `WanLinkAdmin.bring_wan_down` writes the setting; its paired read is named as
  `WanSession.get_wan_state`, whose `WanConnectionState.status` is the session's state
  (`WanStatus`, the connection-status set plus `UNKNOWN`). After the write, 4 of 5 reference
  drivers read `DISCONNECTED`, which a lost session reads too; 1 family has no such setting and
  refuses both members. The write's own setting has no read.

*What was checked.* `UplinkStatus.carrying_traffic` is the role, `state_basis` what the state
reflects: neither is the setting. `UplinkState` has no member for it, and one would put an
administrative value into an observed enum, which the core of this proposal rules out (P16 retires
`LinkState.DISABLED` for that reason). `LinkStatus` (the host-substrate twin's `Router` read) is
a host substrate whose administrative read is `IpInterface.is_link_admin_up`; it is not touched.
`WanStatus` is unreleased (not in 0.13.0), as is `WanConnectionState`.

**Proposed design**:
```python
# UplinkStatus (testprotocols.models.sdwan_appliance), a new last field
admin_enabled: bool | None = field(default=None, kw_only=True)  # the uplink's own setting

# WanConnectionState (testprotocols.models.cpe_gateway, frozen), a new last field
admin_enabled: bool | None = field(default=None, kw_only=True)  # the connection's own setting

# SdwanApplianceDevice (testprotocols.devices.sdwan), a newly composed capability
wan_admin: WanLinkAdmin
```
The keys are unchanged (the uplink name; the connection's name): state is never part of a key.

*Meaning.* `admin_enabled` is the uplink's (the connection's) administrative state: `False` when
it is switched off by its own setting, the one `WanLinkAdmin.bring_wan_down` writes; `True`
otherwise, also on a family whose uplink has no such setting; `None` where the family holds the
setting and publishes no read of it, or the driver's sources do not establish one, so the driver
cannot tell. `None` never counts as on or off. `state` and `status` stay operational: an uplink
switched off reads the state the family prints for it, and `admin_enabled=False` beside it.

*Writes.* On the appliance `bring_wan_down(uplink)` switches the uplink's setting off and
`bring_wan_up(uplink)` on; a family whose uplink has no such setting refuses both
(`NotSupportedError`) before anything is sent, as a gateway family without one does today. The
setting is all they write: a second form a family holds for the same interface (below) is
another object.

*Docstring sentences.*

- `UplinkStatus`, a new paragraph: "*admin_enabled* is the uplink's administrative state:
  ``False`` when the uplink is switched off by its own setting (``WanLinkAdmin.bring_wan_down``);
  ``True`` otherwise, also on a family whose uplink has no such setting; ``None`` where the driver
  cannot tell. *state* stays the uplink's usability: an uplink switched off reads the state the
  family prints for it."
- `UplinkState`, a new sentence after "``DOWN`` and ``NOT_CONNECTED`` keep their meanings.": "No
  member names an uplink's own setting; it is ``UplinkStatus.admin_enabled``."
- `WanConnectionState`, a new paragraph: "*admin_enabled* is the connection's administrative
  state, the setting ``WanLinkAdmin.bring_wan_down`` writes, with the meanings of
  ``UplinkStatus.admin_enabled``. *status* stays the session's state."
- `WanLinkAdmin`, module docstring, **replaced** (released in its older form): "An API-managed
  appliance generally cannot — its management plane exposes no such operation, and link
  impairment for appliance tests is the traffic-controller's job" becomes "An SD-WAN appliance
  composes it where its management plane holds a setting that switches an uplink off (the uplink
  name, ``UplinkStatus.admin_enabled`` as the paired read); link impairment stays the traffic
  controller's job".
- `bring_wan_down`, `bring_wan_up`: "The state is confirmed by ``WanSession.get_wan_state`` on the
  gateway and ``Router.get_wan_interface_status`` on the twin." becomes "The setting is read back
  by ``WanSession.get_wan_state(uplink).admin_enabled`` on the gateway,
  ``WanUplinks.get_uplink(uplink).admin_enabled`` on the appliance, and
  ``Router.get_wan_interface_status`` on the twin."
- `SdwanApplianceDevice`: "Forced link-down (``wan_admin``) is likewise absent: an API-managed
  appliance cannot admin-down its own uplink, so ``routing`` here is the read-only surface and link
  administration stays on the twin." becomes "``wan_admin`` switches an uplink's own setting off
  and on where the family holds one; ``routing`` stays the read-only surface."

Choices of the author:
- A field on each status record, not a read member: the record every caller of the uplink reads
  carries it, and `bring_wan_down` already names that read. The alternative, a
  `get_uplink_enabled` member, adds a member for one value.
- `None` as the default and as "cannot tell", as `PortStatusEntry.admin_enabled` (P16).
- The appliance write is `WanLinkAdmin`, composed as released, not a new member of `WanUplinks`:
  the lever exists with the uplink name as its key; a new member would give one setting two
  protocols.

**Mechanism**: extend

Per symbol:

- `UplinkStatus.admin_enabled`: `defaulted field`. No field reads the setting; a driver alone
  cannot report it; the enum stays operational.
- `WanConnectionState.admin_enabled`: `defaulted field` (the record is unreleased: before 0.14.0
  an in-place edit).
- `SdwanApplianceDevice.wan_admin`: `extend`. `WanLinkAdmin` is composed as released, but the
  released archetype gains a capability attribute, so every SD-WAN appliance driver gains two
  members to implement. *Breaking for driver authors*, migration line: "compose `wan_admin`:
  implement `bring_wan_down` and `bring_wan_up`, or add the two stubs raising
  `NotSupportedError`". No lower rung fits: no member of the archetype writes the uplink's
  setting, and a field cannot write. It reverses the recorded decision of `SPLITS.md`
  2026-06-12 on new evidence: every reviewed appliance family's published sources show the
  setting (Neutrality evidence); the `SPLITS.md` entry is amended with the reversal and its
  date.
- `WanLinkAdmin` and `SdwanApplianceDevice` sentences: released descriptive text corrected; the
  members' behaviour on the twin and the gateway does not change.

**Placement**: **promote** — the two fields to `testprotocols.models.sdwan_appliance` and
`testprotocols.models.cpe_gateway`; `wan_admin` to `testprotocols.devices.sdwan`
(`SdwanApplianceDevice`).

*The count, exactly.* SD-WAN appliance families with an uplink switch: 5 of 5. On 4 the setting
and its meaning are on a page or on the same operating system's page (3 page, 1 same OS); on 1
the field is on the family's published API document and its meaning is inferred from its name
and the interface it sits on. The appliance design names no trigger families; the write meets
the core threshold as a majority of the set (5 of 5, 4 with the meaning shown), and the read
field meets the two-family bar on pages. The meaning on the fifth family is a device check
(Device checks); until it is made, that family's driver acts on the field as stated, and if the
check finds the field is not the uplink's own setting, the family reads `admin_enabled=None`
and refuses both members per value (a documented per-method unsupported case). CPE gateway
connection: 3 of 5 hold a stored switch (driver-cited; 1 of them is cited by its driver from the
family's console page); 1 holds a runtime-only lever whose stored form is not established; 1 has
none (page-cited). Field bar met on the drivers' citations; the trigger half is 1 of 2.

**Affected**: `UplinkStatus` (read by `WanUplinks.get_uplinks`, `get_uplink`),
`WanConnectionState` (read by `WanSession.get_wan_state`, composed by the CPE gateway as part of
`WanConnection` and by the managed router), `WanLinkAdmin`, `SdwanApplianceDevice`. *Breaking for
driver authors*: every SD-WAN appliance driver composes `wan_admin` (two members, or the two
stubs). The archetype's gate changes with it: the test of the released device types
(`packages/testprotocols/tests/test_device_types.py`) asserts today that `SdwanApplianceDevice`
composes no `wan_admin`; it asserts the attribute instead.

| Set | Change |
| --- | --- |
| SD-WAN appliance families (5) | fill `admin_enabled` from the setting (5; 1 needs one more read of the uplink settings); compose `wan_admin` and implement both members (5) |
| CPE gateway families (5) | fill `admin_enabled`: 3 from the flag they write, 1 `None` (runtime-only lever), 1 `True` (no setting) |
| router families (8) | `WanConnectionState.admin_enabled` reads `None` until a driver's sources show a setting of the session's own; the interface's setting is `RoutedInterface.enabled` |

`testoperations`: `sdwan.carrying_uplinks` reads `UplinkStatus.carrying_traffic` only; no
operation reads `UplinkStatus.state`, `admin_enabled`, `WanConnectionState` or `WanLinkAdmin`.
None changes.

Consumers: a construction without the field means "cannot tell". No released read result
changes: `state` keeps the value each driver reports today. A test that read `DOWN` after
switching an uplink off reads `admin_enabled is False` beside it. The appliance archetype gains
`wan_admin`; a plugin appliance driver adds it (or both stubs).

**Neutrality evidence**: "—" means the family has no such setting in the cited sources; "n.e."
not established.

| Family | Set | Form | Status beside it | Source | Level |
| --- | --- | --- | --- | --- | --- |
| Meraki MX | appliance | `PUT /devices/{serial}/appliance/uplinks/settings`, `enabled`: "Enable or disable the interface." A second form, `/devices/{serial}/managementInterface` `wanEnabled` ("Valid values are 'enabled', 'disabled', and 'not configured'"), is another object; how the two relate: n.e. | statuses `active`, `connecting`, `failed`, `not connected`, `ready`; which one a switched-off uplink shows: n.e. | Dashboard API (OpenAPI), `updateDeviceApplianceUplinksSettings`, `getOrganizationApplianceUplinkStatuses` | page |
| FortiGate | appliance | `config system interface`, `status {up \| down}`, "Bring the interface up or shut the interface down.", on the WAN interface | SLA monitor `status` | FortiOS 7.2.0 CLI Reference, `config system interface` (as in P3) | same OS |
| Catalyst SD-WAN | appliance | the Ethernet interface of a transport profile, `shutdown` | `up` / `down` | SD-WAN Manager API 20.12, OpenAPI document, transport-profile Ethernet interface | page |
| Prisma SD-WAN | appliance | element interface `admin_up`, on the interface bound to a site WAN circuit; the document states no meaning, inferred from the name | WAN interface `operational` | Prisma SD-WAN API, element interfaces | page (field); meaning inferred |
| VeloCloud | appliance | routed interface `disabled`; "Interface Enabled" is "activated by default"; "When deactivated, the Interface is not available for any communication" | `DISCONNECTED`, `DOWN`, `DEAD` | Orchestrator API 6.1.0, routed interface; Administration Guide 5.2, interface settings | page |
| prplOS | CPE (trigger) | TR-181 `Device.IP.Interface.{i}.Enable`, persistent | `DISCONNECTED` after the write | tr181-ip data model (cited by the driver) | driver-cited |
| OpenWrt | CPE (trigger) | `ifdown <name>`, runtime only: "a reboot brings the interface up again"; a stored form: n.e. | `DISCONNECTED` | OpenWrt "Network configuration" (cited by the driver) | n.e. (stored) |
| RDK-B | CPE | TR-181 `Device.IP.Interface.{i}.Enable` | `DISCONNECTED` | CcspPandM (cited by the driver) | driver-cited |
| RouterOS | CPE | `/interface disable` of the PPPoE client, else the WAN port or its VLAN; stored, survives a reboot | `DISCONNECTED` | RouterOS Manual, Console (cited by the driver) | driver-cited |
| FRITZ!OS | CPE | — "Default connection cannot be disabled." | — | TR-064 WANDSLLinkConfig, `SetEnable` | page |

The appliance design's fifth-family review (2026-06-12) recorded that VeloCloud publishes no
operational link-down operation; the stored interface setting above is what this item maps, and
the review's finding on an operational lever stands.

The forms differ in persistence (runtime-only on one gateway family) and in what else they take
down (on one gateway family the switch sits on the interface below the session, which takes every
object on that interface down with it): each family's behaviour, stated by its driver. On every
family with a stored form, the operator's own setting takes the uplink out of use and is kept.

*Corpus impact*: appliance uplink switch 5 of 5 (3 page, 1 same OS, 1 field on the API document
with its meaning inferred): the field meets the two-family bar on pages and the write meets the
core threshold; 5 appliance drivers fill `admin_enabled` from the setting and implement
`wan_admin`. CPE connection switch 3 of 5 (driver-cited); the field bar is met on the drivers'
citations.

Out of this item: the second appliance form on the management interface (1 family) and a
connection's persistence (runtime-only on 1 family) stay plugin-local, stated by the driver. The
item states nothing about what switching an uplink off does to traffic steering, overlays or the
plane's own connection.

Question 8 (every write verifiable): `WanLinkAdmin.bring_wan_down` and `bring_wan_up` are read
back by `WanUplinks.get_uplink(uplink).admin_enabled` on the appliance and
`WanSession.get_wan_state(uplink).admin_enabled` on the gateway.

### P18 — Wi-Fi and CPE gateway switches: six members checked against the core

**Item**: `P18` — capability protocol (`FirstHopSecurity`, `WifiMesh`, `WifiBss`, released;
`AutoPortMapping`, `Tr069Client.get_acs`/`set_acs`, unreleased) and model (`WifiMeshStatus`,
`WifiBssConfig`, released; `AcsConfig`, unreleased).

**Need**: these capabilities already chose the shape of the core: a `bool` per object and a
paired write. Each member is checked against it below on the CPE gateway families (5) and, for
`FirstHopSecurity`, the switch families (9).

| Member | Own state | Read | Write | Meets the core |
| --- | --- | --- | --- | --- |
| `WifiBss` BSS | the BSS's switch | `get_bss_config(name).enabled`, `list_bss` | `set_enabled` | no on 2: the BSS has two switches of its own, and the read reads one |
| `WifiBss` captive portal | the portal's switch | `get_bss_config(name).captive_portal.enabled` | `set_captive_portal` | yes (4 families hold no portal and read it off) |
| `WifiRadio` | the radio's switch | `get_enabled(band)` | `set_enabled` | yes (on 1 family the radio and the BSS share one switch) |
| `WifiMesh` | the participation switch | `get_mesh_status().enabled` | `set_enabled` | no on 2 (an operational fact in the field); on 1 the read raises |
| `Tr069Client` ACS client | the client's switch | `get_acs().enabled` | `set_acs` | no on 1 (the switch has no published read; the driver reads the URL) |
| `Tr069Client` periodic inform | its own switch | `get_acs().periodic_inform_enabled` | `set_acs` | yes |
| `AutoPortMapping` | the protocol's switch | `get_enabled(protocol)` | `set_enabled` | no on 2 (a switch above every protocol folded into the read) |
| `WifiOnboarding` WPS | the BSS's WPS switch | `get_wps_enabled` | `set_wps_enabled` | yes (on 1 family the read uses a session word) |
| `DnsForwarder` rebind protection | its switch | `get_rebind_protection` | `set_rebind_protection` | yes |
| `DnsForwarder` upstream | an upstream entry's switch | `get_upstreams` | `set_upstreams` | no on 1 (a switched-off entry is left out) |
| `FirstHopSecurity` | DHCP snooping, Dynamic ARP Inspection | none | `set_dhcp_snooping`, `set_dai` | no: no read member |

*What was checked, where a member does not meet the core.*

- `WifiBss.set_enabled`: "Enable or disable the BSS without deleting it." `WifiBssConfig.enabled`
  has no sentence. On 2 families a BSS is two objects with a switch each (the network name and
  the access point serving it); both reference drivers read and write the first only, so a BSS
  whose access point is switched off reads `enabled=True`.
- `WifiMesh.set_enabled`: "Enable or disable this device's participation in the mesh." On 2
  families with no published switch the driver fills `WifiMeshStatus.enabled` with whether the
  device is meshed now, an operational fact; on 1 family with a switch the read raises.
- `AcsConfig.enabled: bool`: on 1 family the switch is write-only (no action returns it); the
  driver reads `enabled` from whether a URL is held, so a URL held with the client switched off
  reads `True`.
- `AutoPortMapping.get_enabled`: "Return whether *protocol* is enabled". On 2 families a device
  switch sits above every protocol; the driver reads the protocol on only when both are on, so a
  protocol switched on under a device switch that is off reads `False`.
- `DnsForwarder.get_upstreams`: "Return the configured upstreams". On 1 family a configured
  upstream switched off is left out.
- `FirstHopSecurity`: `set_dhcp_snooping` ("Enable/disable DHCP snooping globally or per-VLAN")
  and `set_dai` have no read; a test that switches snooping off cannot read it back.

**Proposed design**:
```python
# WifiBssConfig (testprotocols.models.wifi), a new last field
access_point_enabled: bool = field(default=True, kw_only=True)  # the serving point's own switch

# WifiMeshStatus (testprotocols.models.wifi), a new last field
meshed: bool | None = field(default=None, kw_only=True)  # operational: meshed now

# WifiBss (testprotocols.wifi_bss), new
def set_access_point_enabled(self, name: str, enabled: bool) -> None: ...

# testprotocols.models.tr069, new: the ACS client switch, request and result
class AcsClientSwitch(StrEnum):  # the request enum
    ON = "on"
    OFF = "off"
    AS_HELD = "as_held"  # keep the switch as held; nothing is sent for it

class AcsClientSwitchKind(StrEnum):  # the result enum
    ON = "on"
    OFF = "off"
    UNKNOWN = "unknown"  # the family publishes the switch's write and no read of it

# AcsConfig (testprotocols.models.tr069, frozen), a changed type
enabled: AcsClientSwitchKind

# Tr069Client.set_acs, a changed signature (a new keyword-only parameter)
def set_acs(self, config: AcsConfig, *, enabled: AcsClientSwitch) -> None: ...

# FirstHopSecurity, new
def get_dhcp_snooping(self, scope: FhsScope, vlan: int | None = None) -> bool: ...
def get_dai(self, scope: FhsScope, vlan: int | None = None) -> bool: ...
```
No key changes: a BSS keyed by *name*, a protocol by itself, a scope and VLAN by themselves.

*`WifiBssConfig.access_point_enabled`.* On a family whose BSS holds a second switch of its own,
for the point that serves the network name, it reads that switch: `False` when it is switched
off; `True` otherwise, also on a family with one switch per BSS. `enabled` stays the switch
`WifiBss.set_enabled` writes. `WifiBss.set_access_point_enabled(name, enabled)` writes the second
switch and nothing else, the paired write of the field: the network name keeps its own switch
and settings. A family with one switch per BSS refuses `False` per value (`NotSupportedError`)
before anything is sent, and `True` there sends nothing (rule (b)). Raises `KeyError` if no BSS
with that name exists.

*`WifiMeshStatus.enabled`* is the switch `WifiMesh.set_enabled` writes: `True` on a family with
no such switch, where `set_enabled(False)` is refused per value (`NotSupportedError`). *meshed*
is whether the device is part of a mesh now, as the device reports it; `None` where the family
does not report it.

*The ACS client switch* is typed as a request and a result, as `RemoteLoginAuth` and
`RemoteLoginAuthKind` type a line's mode. On a read `AcsConfig.enabled` is
`AcsClientSwitchKind`: `ON` or `OFF` as held; `UNKNOWN` only where the family publishes the
switch's write and no read of it, so the driver cannot tell. `UNKNOWN` never counts as on or
off. On a write `set_acs` takes the switch as the keyword-only *enabled*, an
`AcsClientSwitch`: `ON` and `OFF` write it, `AS_HELD` keeps it as held and sends nothing for it.
The write neither reads nor sends `config.enabled`, whichever value it holds; the other fields
of *config* are written as today. A
test that writes back what it read maps `ON` to `ON`, `OFF` to `OFF` and `UNKNOWN` to
`AS_HELD`.

*`AutoPortMapping.get_enabled`* reads the protocol's own switch only; a device switch above
every protocol is another object and does not enter the read or the write.

*`get_dhcp_snooping`, `get_dai`*: the setting `set_dhcp_snooping` and `set_dai` write, for the
same *scope* and *vlan*: `True` when it is switched on, `False` otherwise. `PER_VLAN` with
`vlan=None` is a caller error, raised before any per-value refusal, as on the writes. A family
whose plane publishes no read raises `NotSupportedError`, as a family without the write does
today. Per VLAN, the read is that VLAN's own setting: a global setting that is off plays no part
in it.

*Docstring sentences.*

- `WifiBssConfig`, a new paragraph: "``enabled`` is the BSS's administrative state, the switch
  ``WifiBss.set_enabled`` writes. On a family whose BSS holds a second switch of its own, for the
  point that serves the network name, ``access_point_enabled`` reads it; ``True`` on a family
  without one. Neither field states the radio's switch (``WifiRadio.get_enabled``)."
- `WifiMeshStatus`, a new paragraph: "``enabled`` is the participation switch
  ``WifiMesh.set_enabled`` writes; ``True`` on a family with no such switch. ``meshed`` is
  whether the device is part of a mesh now, as the device reports it; ``None`` where the family
  does not."
- `WifiMesh.set_enabled` gains: "A family with no such switch refuses ``False`` per value. Paired
  read: ``get_mesh_status().enabled``."
- `WifiBss.set_access_point_enabled`, new: "Switch the access point that serves the network
  name *name* on or off, keeping the BSS's other settings and its own switch
  (``set_enabled``). Paired read: ``get_bss_config(name).access_point_enabled``. Raises
  ``KeyError`` if no BSS with that name exists. A family with one switch per BSS refuses
  ``False`` per value (``NotSupportedError``) before anything is sent; ``True`` there sends
  nothing."
- `AcsConfig`, a new paragraph: "``enabled`` is the ACS client's switch, as read
  (``AcsClientSwitchKind``): ``UNKNOWN`` only where the family publishes the switch's write and
  no read of it. ``Tr069Client.set_acs`` does not write it; it writes the switch its *enabled*
  names."
- `AcsClientSwitch`, new: "The ACS client switch to write: the request enum. ``AS_HELD`` keeps the
  switch as held; nothing is sent for it." `AcsClientSwitchKind`, new: "The ACS client switch,
  as read: the result enum. ``UNKNOWN``: the family publishes the switch's write and no read of
  it."
- `Tr069Client.set_acs`, added (unreleased; edited in place): "*enabled* is the client's switch:
  ``ON`` or ``OFF`` writes it, ``AS_HELD`` sends nothing for it. ``config.enabled`` is not read
  on a write, whichever value it holds; it is not written. Paired read: ``get_acs().enabled``;
  where it reads ``UNKNOWN`` the client is confirmed by ``is_tr069_connected``."
- `AutoPortMapping.get_enabled`: "Return whether *protocol* is enabled; raises
  ``NotSupportedError`` for a protocol the family publishes no toggle for." becomes "Return
  whether *protocol*'s own switch is on; raises ``NotSupportedError`` for a protocol the family
  publishes no toggle for. A device switch above every protocol is not part of the read."
- `FirstHopSecurity.get_dhcp_snooping`, new: "Return whether DHCP snooping is switched on at
  *scope* (and *vlan*); paired read of ``set_dhcp_snooping``. ``FhsScope.PER_VLAN`` with
  ``vlan=None`` is a caller error. A family that publishes no read raises
  ``NotSupportedError``." `get_dai`, new: the same sentences, for Dynamic ARP Inspection and
  ``set_dai``.
- `set_dhcp_snooping`, `set_dai` gain: "Paired read: ``get_dhcp_snooping``" (``get_dai``).

Choices of the author:
- A second BSS field, not `enabled` read as "both switches on": with the AND, a write of `True`
  through `set_enabled` (which writes one switch) can read back `False`.
- `meshed` as a new field, not `enabled: bool | None` with `None` where no switch exists: the
  type change breaks every released reader of `enabled`, and the operational fact would still
  have no field.
- Two enums for the ACS client switch, a request and a result, not `bool | None`: `None` would
  carry two meanings (cannot tell on a read, keep as held on a write), which "Omission" rules
  out; the pair follows `RemoteLoginAuth` and `RemoteLoginAuthKind`. Not refusing `get_acs` on
  the family whose switch is write-only: the refusal loses every other field of the read.
- `set_acs` takes the switch as a keyword of its own, with no default, and does not write
  `config.enabled`. Alternative: a request record without the field, holding the other seven;
  cost: a second record repeating the first. Another alternative: a default of `AS_HELD`; cost:
  a caller that leaves it out keeps the switch without saying so.
- The binding source of Dynamic ARP Inspection (`set_dai`'s fourth parameter) gets no read here;
  reading it would make `get_dai` return a record, for a setting several families do not hold.

**Mechanism**: extend

Per symbol:

- `WifiBssConfig.access_point_enabled`: `defaulted field` on a released record; `enabled` alone
  cannot state two switches.
- `WifiMeshStatus.meshed`: `defaulted field`. `WifiMeshStatus.enabled`: the sentence states the
  meaning `set_enabled` already gives it; no released meaning changes, the two drivers that
  filled it otherwise are fixed.
- `WifiBss.set_access_point_enabled`: `extend` (a new member on a released capability). No lower
  rung fits: `set_enabled` writes the network name's switch, and no member writes the serving
  point's. *Breaking for driver authors*: every implementer of `WifiBss` adds the member or the
  stub raising `NotSupportedError`; migration line: "add `set_access_point_enabled`; refuse
  `False` per value where the family holds one switch per BSS". The CPE gateway families
  implement it; the older CPE archetype adds the stub.
- `AcsConfig.enabled` type, `AcsClientSwitch`, `AcsClientSwitchKind`, the *enabled* keyword of
  `set_acs`: unreleased (not in 0.13.0); edited in place, with the two enums new.
- `AutoPortMapping.get_enabled` sentence: unreleased; edited in place.
- `FirstHopSecurity.get_dhcp_snooping`, `get_dai`: `extend` (new members on a released
  capability; every implementer adds them or the stubs raising `NotSupportedError`). No lower rung
  fits: the setting has no read anywhere in the contract.

**Placement**: **promote** — `testprotocols.models.wifi`, `testprotocols.models.tr069`,
`testprotocols.wifi_mesh`, `testprotocols.auto_port_mapping`, `testprotocols.first_hop_security`.

*Bars.* `access_point_enabled`: 2 CPE gateway families (source) — field bar met; its write
`set_access_point_enabled` is the field's paired write ("Read and write reach"), placed as the
field is: implemented on every family, `False` a documented per-value refusal on the 3 with one
switch per BSS (rule (b)); no tier.
`meshed`: an operational field, filled where the family reports it (3 of 4 implementing
families). `FirstHopSecurity` reads: 7 of 9 switch families hold the setting their write sends
and their plane returns it (driver-cited); the switch designs name no trigger families, and the
design target is among the 7: a majority. The read forms are driver-cited; each is a device
check (Device checks), and a family where the check finds no read of the setting raises
`NotSupportedError` from both members, a documented per-method unsupported case.

**Affected**: `WifiBss`, `WifiMesh` (CPE gateway; `WifiBss` also the older CPE archetype),
`Tr069Client` (CPE gateway, CPE), `AutoPortMapping`, `DnsForwarder` (CPE gateway),
`FirstHopSecurity` (managed switch). *Breaking for driver authors*: `WifiBss` implementers add
`set_access_point_enabled` or the stub; `FirstHopSecurity` implementers add the two reads or the
stubs; `Tr069Client` implementers (unreleased) accept *enabled* on `set_acs` and fill
`AcsConfig.enabled` with the result enum.

| Set | Change |
| --- | --- |
| CPE gateway families (5) | `access_point_enabled` read and `set_access_point_enabled` implemented on 2, `False` refused per value on 3; `WifiMeshStatus.enabled` reads `True` and `set_enabled(False)` is refused on 2 (today the meshed state, a raise and a refusal), `meshed` filled on 3, the read implemented on 1 that raises; `AcsConfig.enabled` reads `ON` or `OFF` on 4 and `UNKNOWN` on 1, and `set_acs` takes *enabled* on 5; `get_enabled` reads the protocol's switch on 2 |
| switch families (9) | `get_dhcp_snooping`, `get_dai` on 7; 2 refuse them, as they refuse every member |

`testoperations`: `wifi_client` reads `get_bss_config(...).ssid` only; no operation reads
`WifiMeshStatus`, `AcsConfig`, `AutoPortMapping` or `FirstHopSecurity`. None changes.

Consumers: *read results that change* (released): on 2 families `WifiMeshStatus.enabled` reads
`True` (the switch's fixed value) where it read whether the device is meshed; a test that used it
for "meshed" reads `meshed`. On 2 families `WifiBssConfig.enabled` is unchanged and a switched-off
serving point now shows in `access_point_enabled`. The other changes are to unreleased reads
and to the unreleased `set_acs`.

**Neutrality evidence**: "n.e." not established; *source* marks the project's own published
source code, fetched (as in P11).

| Member | Family | Form | Source | Level |
| --- | --- | --- | --- | --- |
| BSS | prplOS | `WiFi.SSID.{i}.Enable`, "Enables or disables the SSID entry", and `WiFi.AccessPoint.{i}.Enable`, "Enables or disables this access point", two objects, each `%persistent bool Enable` | pwhm data model, `wld_ssid.odl`, `wld_accesspoint.odl` (fetched 2026-12-22) | source |
| BSS | RDK-B | `SSID.{i}.Enable` and `AccessPoint.{i}.Enable`, two objects, each writable | OneWifi data model, `config/TR181-WiFi-USGv2.XML` (fetched 2026-12-22) | source |
| BSS | OpenWrt | `wifi-iface`, `option disabled`; one switch | OpenWrt UCI `wireless` (cited by the driver) | driver-cited |
| BSS | RouterOS | `/interface/wifi` `disabled`; one switch | RouterOS Manual, WiFi (cited by the driver) | driver-cited |
| BSS | FRITZ!OS | `WLANConfiguration` `SetEnable` / `GetInfo` `NewEnable`; one switch | TR-064 WLANConfiguration §2.1, §2.2 (cited by the driver) | driver-cited |
| mesh | prplOS | `Device.WiFi.DataElements.Network.Enable`, "Global network wide enable" | prplMesh `controller.odl.in` (cited by the driver) | driver-cited |
| mesh | RouterOS | `/interface/wifi/capsman` `enabled` | RouterOS Manual, WiFi (cited by the driver) | driver-cited |
| mesh | FRITZ!OS | none published: a read-only topology (`X_AVM-DE_GetMeshListPath`) | TR-064 Hosts (cited by the driver) | driver-cited |
| mesh | RDK-B | none: "No network enable is published" | unified-wifi-mesh `tr_181.h` (cited by the driver) | driver-cited |
| ACS client | FRITZ!OS | `X_SetTR069Enable(NewTR069Enabled)`; `GetInfo` returns `NewURL`, `NewUsername`, `NewPeriodicInformEnable`, … and no `TR069Enabled`; whether the UPnP generic `QueryStateVariable` returns `TR069Enabled`: n.e. (device check) | "TR-064 Support – ManagementServer", Table 1 and Table 9 | page |
| ACS client | OpenWrt | `cwmp.cpe.enable` | icwmp UCI (cited by the driver) | driver-cited |
| ACS client | prplOS, RDK-B | `ManagementServer.EnableCWMP` | tr069-manager; CcspPandM (cited by the drivers) | driver-cited |
| ACS client | RouterOS | `/tr069-client enabled` | RouterOS Manual, TR-069 (cited by the driver) | driver-cited |
| port mapping | prplOS, RDK-B | `UPnP.Device.Enable` above `UPnP.Device.UPnPIGD` | tr181-upnp; CcspPandM (cited by the drivers) | driver-cited |
| port mapping | OpenWrt | `enable_upnp`, `enable_natpmp` | miniupnpd UCI (cited by the driver) | driver-cited |
| port mapping | RouterOS | `/ip upnp enabled` | RouterOS Manual, UPnP (cited by the driver) | driver-cited |
| port mapping | FRITZ!OS | UPnP `Enable` | TR-064 UPnP `GetInfo` (cited by the driver) | driver-cited |
| DNS upstream | prplOS | `DNS.Relay.Forwarding.{i}.Enable` | tr181-dns_relay (cited by the driver) | driver-cited |
| DNS upstream | other 4 | n.e. | — | n.e. |
| snooping, DAI | Arista EOS, Aruba AOS-CX, Catalyst 9200, FortiSwitchOS, Junos OS on EX, Meraki MS, Omada | each driver writes a stored setting (`ip dhcp snooping`, `dhcp-snooping`, a VLAN `dhcp-snooping` field, `forwarding-options dhcp-security`, an API object, …) that the same plane returns | the drivers' sources | driver-cited |
| snooping, DAI | Aruba Instant On, UniFi | no published plane | the drivers' sources | — |

The configuration mechanism of Junos OS (`deactivate`) on `dhcp-security` is held on a setting
inside a VLAN: it reads as not set. What the feature does when not set is not established on the
collected pages (off is the usual reading); until a page or a device check establishes it, the
driver raises `NotSupportedError` for that one state, naming it.

*Corpus impact*: second BSS switch 2 of 5 CPE gateway families (both source), read and written;
mesh switch 2 of 4 implementing families (2 publish none); ACS switch 5 of 5, its read 4 of 5 (1
page-cited write-only); device switch above the mapping protocols 2 of 5; DNS upstream entry
switch 1 of 5; snooping and DAI reads 7 of 9 switch families, driver-cited — the new reads meet a
majority, with no trigger families named on the switch set.

Out of this item: a device switch above every mapping protocol (2 families), kept local with the
trigger "a second trigger family holds it"; a
DNS upstream's own switch (1 family), the radio switch the BSS shares (1 family) and a WPS read
from a session word (1 family) stay plugin-local. The item states nothing about whether a BSS
serves while its radio is off, nor whether a protocol maps while a device switch is off.

Question 8 (every write verifiable): `FirstHopSecurity.set_dhcp_snooping` is read back by
`get_dhcp_snooping`, `set_dai` by `get_dai`; `WifiMesh.set_enabled` by
`get_mesh_status().enabled`; `WifiBss.set_access_point_enabled` by
`get_bss_config(name).access_point_enabled`; `Tr069Client.set_acs` by `get_acs` (`enabled` reads
`UNKNOWN` where no read is published; the client is then confirmed by `is_tr069_connected`);
`AutoPortMapping.set_enabled` by `get_enabled`, unchanged.

## Out of scope

- **Any statement of effect.** No member says whether an object takes effect, or what a change
  of one object's state does to another. No field combines an object's state with another's.
- **A combining operation in `testoperations`.** The chain from an object to the settings it
  depends on differs per family; a helper that walks it belongs in the consumer's plugin.
- **Single-family forms.** Each item names, by count, the forms one reviewed family or one
  operating system documents: they stay plugin-local, with the usual trigger (a second family, or
  a second consumer).
- **States of objects the contract has no member for**, below the bar for a new member: a peer
  group or template, an OSPF area's own record, a device-wide probe or flow service, connection
  tracking, a firewall chain or level, a translation mechanism switch, a routing instance's own
  switch, an address row, a list's or a binding's own switch, a per-protocol AAA switch, a device
  logging switch. Each is a `GAPS.md` entry with its count.
- **How a driver carries out a write.** Replacing an object and sending a difference are both
  valid; the contract states the outcome only.
- **A guard for the test session's own management access.** A state change that cuts it is the
  test design's concern.
- **Findings of the device that no field holds today** (a rule the device marks inactive because
  something it refers to is missing): below the bar; plugin-local.
- **A probe's schedule settings** (P9): a start time or trigger, a lifetime, a single run and an
  age-out. `ProbeConfig.enabled` reads whether the probe is held scheduled to run, starting now;
  the settings beside it are not reported and `set_probe` never sets them, and a probe whose
  start time or trigger is other than "now" makes the read raise. A proposal of its own before
  this release, after which such a probe is reported and the raise goes. Its `GAPS.md` pointer
  names the raise as a stopgap: if that proposal misses this release, the raise ships as
  released behaviour, and the pointer tracks the follow-up.
- **A syslog destination that no rule selects any message for** (P15): `get_syslog_servers`
  still leaves it out, and the caller cannot see it. A candidate for the follow-up on partial
  reads, after 0.14.0.

## Release and migration

- **All in 0.14.0**, already a MINOR release.
- **Deprecations**, each a row in `packages/testprotocols/DEPRECATIONS.md`, for the period:
  `VpnRole.DISABLED` (P4, with the opt-in selector on `get_vpn_config`); `LinkState.DISABLED`
  (P16, after `PortStatusEntry.admin_enabled` exists); `PoeStatus.DISABLED` (P16);
  `PortAdminState` (P16, no successor).
- **Released reads whose result changes**, effective at once, each stated in its item's Affected:
  an object a read left out is now reported with its state (syslog destinations, NAT entries,
  shaping rules, appliance rules and VLANs, redundancy groups, BGP neighbours, OSPF interface
  statements, DHCP pools); an object that read as in use now reads as switched off (the same
  records, on the families that misread it); `SiteToSiteVpnConfig.subnets` lists the prefix of a
  source that is switched off. *Consumer action*: a test that counted or iterated such a list
  now meets entries with `enabled=False`; filter on the field where only objects in use are
  meant.
- **A held DHCP server or relay that read as `DISABLED`** (P14): `get_interface_dhcp` and the
  VLAN reads of the appliance now read it as `SERVER` or `RELAY` with `enabled=False`
  (`dhcp_enabled=False`), at once, without a selector; P14 argues why the selector P4 takes is
  not needed here. *Warning*: a test that used `mode is DhcpMode.DISABLED` for "does not serve"
  no longer sees a server held switched off that way; it tests `enabled` (`dhcp_enabled`) too.
- **Released writes whose effect changes**: under rule (d), a hand-built record without the new
  field states "on", and `FirewallZones.set_forwarding` called without `enabled` writes the pair
  on (P11). *Consumer action*: build a write from the read (`dataclasses.replace`), or state the
  field.
- **New state fields are keyword-only** (rule (g)), `BgpNeighbor`'s two and
  `OspfInterfaceSettings`' one included: no positional construction changes.
- **Breaking for driver authors**, each a *Breaking for driver authors* row with its migration
  line: the new members `PacketFilter.set_rule_enabled`, `FirewallZones.set_zone_enabled`
  (P11), `PortLink.set_port_enabled` (P16), the NTP client pair (P15), the two
  `FirstHopSecurity` reads and `WifiBss.set_access_point_enabled` (P18): implement, or add the
  stub raising `NotSupportedError`; the *enabled* keyword of `FirewallZones.set_forwarding` (P11)
  and of `AaaClient.add_server` and `update_server` (P15): accept it; `wan_admin` on
  `SdwanApplianceDevice` (P17): compose it, with `bring_wan_down` and `bring_wan_up` implemented
  or both stubbed.
- **Unreleased text edited in place**, no migration: the prerequisite refusals of six
  capabilities; the sentences that promise what happens to other objects; the raise over a block
  above a static route; the sentence that left a switched-off route's prefix out of the local
  subnets; the mixed status values of records new in 0.14.0.
- **`testoperations`**: the operations that rebuild `SiteToSiteVpnConfig` copy the record and
  change one field (P4); the operation that finds a matching deny rule skips a rule that is off
  (P11). Both *Changed*, neither breaking.
- **Reference drivers.** Every reference driver of the four archetypes implements every item its
  capability reaches before the `feat!:` PR merges, and the corrections of P1's sweep with it. The
  staging the static-route fields used (the trigger archetype in full, the others a uniform
  minimum with passes of their own after the release) is not taken. The implementations keep the
  plugin driver shape, acknowledge every call, require a published positive acknowledgement, and
  read no state back after a write (`docs/archetypes/README.md`, "The reference corpus").
- **`GAPS.md`**: one entry per state left without a member (Out of scope), with its count.

## Reviewer questions

0. **Neutrality.** Vendor and tool names appear only in Neutrality evidence; the use case is a
   neutral id; counts are per family set.
1. **Recorded decisions.** The proposal reopens, each on the evidence in its item's Need:
   sentence 3 of "No side effects" and the sentences of the reversible-writes change that apply
   it (P1; P3, P11, P12, P14, P15); the clause of "Read and write reach" and of question 12,
   "Partial reads", that lets a read leave a disabled object out (P1); the syslog "left out"
   sentences (P15); rule (b) of the static-route base-fields proposal, for `enabled` (P2); the
   maintainer's decision of 2026-12-17 that a switched-off static route is not a local subnet
   (P4); the recorded split that keeps `WanLinkAdmin` off the SD-WAN appliance (P17); the
   reasoning of the reversible-writes proposal on defaults (rule (d)). The new evidence common to
   all: the reading of every capability of the four archetypes against its reviewed families'
   documents, which found the same object read three ways.
2. **Vendor and tool neutrality.** Each item grades every reviewed family of every archetype its
   capability reaches, with the evidence level per row.
3. **Placement ladder.** Rung 3 for every state field. Rung 5 `extend` for: the NTP client pair
   (P15), `PortLink.set_port_enabled` (P16), the two `FirstHopSecurity` reads and
   `WifiBss.set_access_point_enabled` (P18), `PacketFilter.set_rule_enabled`,
   `FirewallZones.set_zone_enabled` and the *enabled* keyword of `FirewallZones.set_forwarding`
   (P11), `wan_admin` composed on `SdwanApplianceDevice` (P17), and `set_vpn_config(None)` (P4).
   Rung 5 `deprecate` for four released values (Release and migration). No rung 6.
4. **Correct home.** `testprotocols` for every item; two `testoperations` operations change
   without a change of signature.
5. **Overlap with capability protocols.** One device setting reached by two members is given one
   owner: the overlay tunnel's state (P3, P4) and a port that is also a routed interface (P16).
6. **Overlap with operations.** None added.
7. **One consumer, and why now.** Maintainer-originated before 0.14.0: a field is cheapest to
   type before its record is released, and the reads it corrects are wrong today. Each item
   states its corpus-impact count; a field below the core threshold is placed as
   `StaticRoute.enabled` was (read on every family, the other value a per-value refusal).
8. **Every write verifiable.** Each field is written through its record's existing write, or
   through a member or keyword this proposal adds for it (P11, P17, P18), and read through its
   existing read. Each added write has its paired read in the same item; no state field is left
   read-only.
9. **Precise types.** `bool` for two states; two `bool` fields where the families document two
   independent settings (P4, P6, P18); `bool | None` only where `None` already means "the family
   publishes no such setting" or "does not report it" (P15, P16, P17, P18); two new enums, the
   request and result types of the ACS client switch (P18), where a read can be "cannot tell"
   and a write "as held".
10. **Proportionality.** One rule and one field name for some two dozen records; eight members
    added, two keywords added to writes, one capability composed on an archetype; no runtime code
    in `testprotocols`. Records below the two-family bar are left as they are.
11. **Method grain.** No member gains a concern another member writes. "Own state" removes the
    one coupling the contract had written in: a write that waited on another member's state.
12. **Unambiguous members.** Each field has one meaning (rule (a)); `DhcpMode.DISABLED`,
    `RedundancyState.INIT`, `ProbeVerdict` and `NtpSyncStatus` each lose a second meaning; the new
    check "Kinds of state" is applied to every status enum the four archetypes reach. An inner
    entry held switched off with no field of its own raises rather than reading as in use (rule
    (f)); the ACS client switch is typed apart as request and result (P18).

## Open points for the maintainer

1. **The default of a new state field on a released record** (rule (d)). Three ways: default to
   "on" and state the departure (taken here); a required field, which breaks every released
   construction of some two dozen records; widen then narrow, where "not stated" means "as held"
   for the period, which gives a missing value a meaning of its own (question 12, "Omission").

The first review raised no condition on point 1; it named the departure argued under question 1,
"Recorded decisions". Points 2 to 7 of round 1 are settled (Settled by the maintainer,
2026-12-22) and removed.

## Settled by the maintainer

On 2026-12-18, in this order: the three points of the core, in the wording of the Summary; a
member's read and write ignore every other object, with no raise over another object's state; a
member states only what it reads and writes, and promises about other objects leave the public
text; consequences of a state change are the test design's concern, a cut management session
included; a single-family form is plugin-local, and no general rule is written for it; no
effective-state field, no combining operation, no rule on how a write is carried out, no
per-member list of dependencies; a configuration statement kept and not applied needs no
provision of its own (rule (e)); a derived read keeps a source that is switched off, which
reverses the decision of 2026-12-17; a state field where at least two reviewed families document
the form, a new member by the existing bar; every state field enters with this proposal, not
after the release.

On 2026-12-22, from the reference-driver work on 15 families: a write states the form it sends,
not what the device then holds (three sentences corrected: the DHCP switch, the overlay role
`DISABLED`, the NAT entry's meaning), and what the device then holds is what the read reports; a
family whose DHCP handling is one mode field, with server, relay and none as its values, has no
switch for the server (P14).

On 2026-12-22, on the conditions of the first review: no state field stays read-only, so a
zone-pair write gains an `enabled` keyword, a named zone gains a switch member and a Wi-Fi
serving access point gains a switch beside the network's (C1); a rule in a packet-filter chain
gains a member that switches it in place (N5); the refusals over the remote-login lines, over the
unstated effect of switching the AAA model off, and over a routing instance's unread DHCP switch
go, and the refusal of switching the AAA model off where switching back is documented as
unsupported stays as the member's own undo (C2); an inner entry held switched off with no field
of its own makes the read raise and a write that would change it is refused (C3);
`set_vpn_config(None)` states its reach and is refused while the participation holds settings no
read reports (C4); a probe's `enabled` means held scheduled to run, and its schedule settings are
a later proposal (C5); the DHCP reads change at once, argued in P14 (C6); `wan_admin` is composed
on the SD-WAN appliance (C7); the ACS client switch is typed as a request and a result (C8);
every reference driver implements every item before the `feat:` PR merges (C9); every new state
field is keyword-only (N4).

On 2026-12-22, on the condition of the second review: a probe whose schedule holds a start time
or a trigger other than "now" is one `ProbeConfig.enabled` cannot state, so `get_probe` and
`list_probes` raise naming it and `set_probe` of that name is refused per value, read by
configuration whether or not the time has passed, and the schedule settings become a proposal of
their own before this release, which replaces the "later proposal" of round 2 (C1).

## Choices made by the author

Each item ends its Proposed design with a line "Choices of the author:", giving the alternative
and its cost. The ones that shape the contract most: two fields for a BGP neighbour, not an enum
(P6); a list of switched-off areas on `OspfConfig` (P7); `ProbeVerdict.PENDING` renamed
`NO_RESULT` (P9); the end of an access list computed from the rules that are on, and a read that
raises over an entry tied to a time range (P10); a pair's switch as a keyword of
`set_forwarding`, defaulted to on (P11); the overlay tunnel's setting owned by `SiteToSiteVpn`,
and "no participation" read as `None` (P4); a port's setting read on `PortStatusEntry` and
written through `PortLink` (P16); `admin_enabled` on status records, `enabled` on configuration
records (P16, P17); the ACS client switch as a keyword of `set_acs` of its own, not written from
the record (P18).

## Device checks

Not conditions of the proposal; each settles a cell an item marks "not established" or cites from
a driver only, and each item states what the driver does until the check is made.

| Check | Item |
| --- | --- |
| The default of a static-route entry's own state on the one router family whose reference does not print it | P2 |
| The default of the route's `enabled` attribute on one appliance family's API | P2 |
| Whether one appliance family's VLAN read still returns the VLANs while its network-wide VLAN setting is off | P5 |
| Whether a management-access filter held switched off passes management traffic, on one router family | P10 |
| Whether shutting a port down stops power to the attached device, per switch family | P16 |
| The meaning of the uplink field on the one appliance family whose API document gives the field without a meaning | P17 |
| The NTP client's switch on the two router trigger families where it is not established | P15 |
| What a port's own setting reads where its whole configuration is kept and not applied | P16 |
| The stored form of a port's own setting on the one CPE gateway trigger family where it is not established | P16 |
| The DHCP server or relay switch on the two appliance families cited from the driver only | P14 |
| The syslog destination and SNMP community switches on the families cited from the driver only | P15 |
| The read of DHCP snooping and Dynamic ARP Inspection on the switch families cited from the driver only | P18 |
| Whether the one CPE gateway family that publishes the ACS client switch's write and no read returns the switch through the protocol's generic state-variable query; where it does, the driver reads it and `UNKNOWN` goes unused there | P18 |

## Round 2 — response to conditions

Every item above is revised in place.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P11, P18) | No state field stays read-only. `FirewallZones.set_forwarding` gains a keyword-only `enabled: bool = True` (rule (d)); `FirewallZones.set_zone_enabled(name, enabled)` writes a zone's switch; `WifiBss.set_access_point_enabled(name, enabled)` writes the serving access point's switch beside the network's. Each follows rule (b) on a family without the form, is placed as its field is, and is `extend` with its stub cost and migration line. The sentences that no member writes these states, and the "Out of this item" lines that kept the writes local, are removed. The two gateway families with two switches per BSS are now cited from the projects' own data-model sources (level *source*). | P11 Proposed design, *Writes*, docstrings, Choices, Mechanism, Placement, Affected, *Corpus impact*, question 8; P18 Proposed design, docstrings, Mechanism, *Bars*, Affected, Neutrality evidence, *Corpus impact*, Out of this item, question 8; Summary; Release and migration; questions 3, 8, 10 |
| C2 (P14, P15) | Removed: the refusal of `set_login_order` over the remote-login lines' modes; the refusal of `set_aaa_model_enabled(False)` where the pages "do not state what it does to the held orders"; the refusal of `set_interface_dhcp` over a routing instance whose switch no member reads. Kept: the refusal of `set_aaa_model_enabled(False)` where the cited pages document switching back as unsupported, stated as the member's own undo, not another object's state. Open points 5 and 7 are settled. | P14 docstrings, Choices, Affected; P15 *Need*, docstrings, Mechanism, Affected, Neutrality evidence, *Corpus impact*, Out of this item; Open points |
| C3 (P1, P3, P4) | An inner entry held switched off that the record holds as a plain value, with no state field (an address row with a switch of its own, an advertisement object held off), makes the read raise naming it ("Ambiguous object"), and a write that would change it is refused per value. Rule (e) keeps "not set" and adds its reason: the device itself treats a statement kept and not applied as absent from its active configuration. Both are stated in the `RoutedInterface` and `VpnSubnet` docstring texts. Open point 6 is settled; no read reports such an entry as in use. | Rules (e), (f); P1 *Own state*; P3 address row, docstrings, Affected; P4 *Local subnets*, docstrings, Choices, Affected; Open points |
| C4 (P4) | `set_vpn_config(None)` states its reach under "Undo": the role, the hub entries and what the write put inside the participation. It is refused per value while the participation holds settings no read reports, naming them. The sentence that left the rest of the participation to the driver's docstring is removed. | P4 *No participation*, docstrings, Affected |
| C5 (P9) | `ProbeConfig.enabled=True` means the device holds the probe scheduled to run. A start time or trigger, a lifetime, a single run and an age-out are settings of their own, not reported and never set by `set_probe`; whether the probe runs now is operational; a probe whose start is pending reads `False`. The evidence table and its notes are corrected; the schedule settings are a later proposal. Superseded in round 3 (C1): such a probe now makes the read raise, and the schedule settings are a proposal before this release. | P9 Proposed design, docstrings, Choices, Affected, Neutrality evidence, Out of this item; Out of scope |
| C6 (P14) | The at-once change of the DHCP reads is kept and argued: the return type is unchanged; `DhcpMode.DISABLED` keeps its one meaning, "holds none", and reading a held server as `DISABLED` was false by it; unlike P4, no value is retired and no read returns `None`; the reviewed drivers showed three old behaviours, so no single old reading could be kept. Listed under P14's Affected and "Released reads whose result changes", with the warning for a test that used `mode is DhcpMode.DISABLED` for "does not serve". | P14 *Released reads change at once*, Choices, Affected; Release and migration |
| C7 (P17) | Promoted: `wan_admin` is composed on the released `SdwanApplianceDevice`, as `extend`, with its *Breaking for driver authors* row, the two-stub migration line and the archetype gate's change. All 5 appliance families hold the switch: on 4 the setting and its meaning are on a page or the same operating system's page, on 1 the field is on the API document and its meaning is inferred (a device check). The conditional placement, the plugin-staged fallback and the confirmation request are removed. | P17 *Need*, Choices, Mechanism, Placement, Affected, Neutrality evidence, *Corpus impact*; Open points; Device checks |
| C8 (P18) | The ACS client switch is typed as a request enum `AcsClientSwitch` (`ON`, `OFF`, `AS_HELD`) and a result enum `AcsClientSwitchKind` (`ON`, `OFF`, `UNKNOWN`), as `RemoteLoginAuth` and `RemoteLoginAuthKind`. `AcsConfig.enabled` holds the result; `set_acs` takes the request as a keyword-only *enabled* and does not write `config.enabled`. Unreleased; edited in place. Device check: whether the one family that publishes the write and no read returns the switch through the protocol's generic state-variable query. | P18 Proposed design, docstrings, Choices, Mechanism, Affected, Neutrality evidence, question 8; question 9; Device checks |
| C9 (all items) | Every reference driver implements every item its capability reaches before the `feat:` PR merges, in the plugin driver shape, acknowledging every call, with no read-back after a write. The staging alternative of open point 3 is not taken. | Release and migration, *Reference drivers*; Open points |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P9) | The probe row of the one router family cites its Data Book by chapter and command ("Response Time Reporter", `rtr schedule`), without the section number. | P9 Neutrality evidence |
| N2 (P17) | The twin is named by its role, "the host-substrate twin", with no tool name. | P17 *What was checked* |
| N3 (P1, P7, P16) | "Own state" names the list of identifiers held switched off as the rung-3 form for objects with no record of their own; "Kinds of state" says the operational field reports the operational value the family's one word implies, as P16 maps it. | P1 |
| N4 (P6, P7) | Every new state field is keyword-only, `BgpNeighbor`'s two and `OspfInterfaceSettings`' one included (rule (g)). Open point 2 is settled. | Rules; P6, P7 Proposed design and Choices; Release and migration; Open points |
| N5 (P11) | `PacketFilter.set_rule_enabled(chain, name, enabled)` switches a rule in place, modelled on `set_port_mapping_enabled`; `extend`; the client, infrastructure and WAN device types and the older CPE archetype add the stub until their families are reviewed. The remove-and-add advice and the counter caveat are removed. | P11 |
| N6 (P14, P17) | The router family's DHCP server status row is page-cited; the appliance family of the same operating system is same OS; P17's uplink row of that family cites P3's interface page (same OS). The counts change: 11 page or same OS and 3 driver-cited of 14; on the appliance, 1 same OS and 2 driver-cited of 3. | P14 Neutrality evidence, *Bar*, *Corpus impact*; P17 Neutrality evidence |
| N7 (P15) | A syslog destination that no rule selects any message for is recorded as a follow-up on partial reads. | Out of scope |
| N8 (P15, P16, P18) | Every "to be confirmed by the reviewer" is replaced by the item's fallback (rule (b) or a documented per-method unsupported case) and a device check. | P14, P15, P16, P18 placement paragraphs and *Corpus impact*; Device checks; Open points |
| N9 (P4) | The `VpnHub` docstring text states that `default_route_enabled=True` with `use_default_route=False` means no entry is held, so none is held switched off. | P4 docstrings |
| N10 (P7) | `disabled_areas` is compared as a set, as `SwitchQos.get_rule_ports` compares its ports. | P7 Proposed design and docstrings |

## Round 3 — response to conditions

P9, P11 and P18 are revised in place.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P9) | The first form the review offers. A probe whose schedule holds a start time or a trigger other than "now" is one the boolean cannot state: `get_probe` and `list_probes` raise naming it ("Ambiguous object", rule (f)), and `set_probe` of that name is refused per value, naming it. The reading is by configuration and holds after the start time has passed or the trigger has fired. "Pending until reached: `False`" and every reading that depends on the time or an event are removed; the evidence rows that read `False` for a pending start now say the read raises. The schedule settings are a proposal of their own before this release, after which such a probe is reported and the raise goes. | P9 *The probe's setting*, *Writes*, docstrings (`ProbeConfig`, `set_probe`, `list_probes`), Choices, *A pending start*, Neutrality evidence (column and 3 rows), Out of this item; Out of scope; Settled by the maintainer |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P11) | The *Affected* consumer line names the effect of the `set_forwarding` default on the 1 family that holds one switch for both directions: a write without `enabled` switches the other direction held off on too, and `list_forwarding` reports both directions changed. | P11 Affected, Consumers |
| N2 (P11) | The deprecated `create_zone` calls `set_zone_enabled(zone.name, False)` right after `add_zone`, before any interface or network is added, so the zone is never on with members. | P11 *Writes*, docstrings |
| N3 (P18) | `set_acs` states that the record's `enabled` is not read on a write, whichever value it holds. | P18 *The ACS client switch*, docstrings |

## Outcome

Decided by the maintainer on 2026-12-22, after the round-3 review, which accepted every item with
no condition. Every item is accepted; each row names what binds the `feat!:` PR.

| Item | Decision | Date | Binds the `feat!:` PR |
| --- | --- | --- | --- |
| P1 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P2 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P3 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P4 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P5 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P6 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P7 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P8 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P9 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P10 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P11 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P12 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P13 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P14 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P15 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P16 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P17 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |
| P18 | accepted | 2026-12-22 | every reference driver its capability reaches implemented before merge (Release and migration, *Reference drivers*); the device checks the item and "Device checks" state for it; the third review's notes N1–N4, folded in this revision |

## Design delta (2026-12-25)

The maintainer's decisions of 2026-12-23 and 2026-12-24, taken while the reference drivers were
built, and carried by the `feat!:` PR of this proposal (PR #132). No signature, model or
placement changes. The text of the items above stands as the record of what was accepted and is
not edited; where it differs from a section below, the section holds.

| Item | Decision | Date |
| --- | --- | --- |
| P4, `set_vpn_config(None)` | reach changed, section (a) | 2026-12-23 |
| P4, `VpnRole.DISABLED` in a write | sentence corrected, section (b) | 2026-12-23 |
| P9, a start delay | reading narrowed, section (c) | 2026-12-23 |
| P10, the closing element | read changed, section (d) | 2026-12-24 |

### (a) `set_vpn_config(None)` takes its entries whole (P4)

**What was accepted.** The removal "is refused per value while the participation holds settings
that neither this capability's read nor another member's read reports, naming them" (P4, *No
participation*; condition C4 of the first review).

**What holds.** `None` removes the role, the hub entries, and what a write of this member put
inside the participation. A removed entry goes whole, the settings no read reports included; a
setting outside those entries stays as held. The refusal on a family whose device always holds a
role stays. Writing back `None` where none is held sends nothing, as accepted.

**Why.** The caller asks for the participation to go. A setting inside an entry has no meaning
once the entry is gone, and the refusal left a caller no member to clear it with, so a
participation holding one such setting could not be removed at all.

**Against "Undo".** Writing back the configuration read before the removal restores the role, the
hubs and the subnets' flags, not a removed entry's unreported settings. That loss is accepted for
this member and lies inside the member's own object. "Removing a reported object removes it whole,
its neutral parameters included" ("Read and write reach") already says so for an entry left out
of a list. The refusal of a removal over unreported settings binds the removals P2 to P14 of
`docs/proposals/2026-12-11-reversible-writes.md` add or change ("No side effects"); this member
is none of them, and the rule now names it as outside.

### (b) `VpnRole.DISABLED` in a write is not said to act as `None` (P4)

P4 says that on a family without the overlay's switch `DISABLED` "removes the participation, as
`None` does". The words "as `None` does" are dropped. `DISABLED` keeps the 0.13.0 request of the
family, which need not be the request `None` sends.

### (c) A delay after the probe or the device starts is not a start time (P9)

The third round makes `get_probe` and `list_probes` raise for a probe whose schedule holds a start
time or a trigger other than "now". A delay counted from the moment the probe is added or
switched on, or from the start of the device, is neither: the probe is held to run from now on.
Such a probe is reported, its delay is not, and a write keeps the delay as held. A delay the
schedule holds as its start, in place of "now", is a start time, and the raise stands. The delay
is one more schedule setting no read reports; `packages/testprotocols/GAPS.md` (2026-12-22) lists
it for the schedule-settings proposal.

### (d) The closing element is returned where it is the only rule (P10)

P10 strips the driver's closing element from the read while it is on. It is now returned where the
lists the binding holds have no other rule. A binding that denies everything read as `[]`, the
reading of a binding with no filter, and writing that read back removed the filter ("Undo",
"Values carry their meaning").

### (e) The counts of the P1 sweep

Tracing every reference family gives other counts for two rows of the sweep's table. All are
corrected in the drivers.

| What the write did | Counted in P1 | Found |
| --- | --- | --- |
| A write of `enabled=False` is ignored and acknowledged | 1 | 5 |
| A rewrite of a rule list creates a switched-off rule as in use | 3 | 9 (4 switch, 4 router, 1 appliance) |

## Design delta (2026-12-28)

- **P6, `BgpNeighbor.enabled` and `ipv4_unicast`, and with them the same fields of `BgpNeighborRange`.** Each states the
  setting that applies to the neighbour: its own, else that of its peer group or template, else the device's default. The
  text above excluded a stop or an activation held on a group ("another object's setting"). *Why:* a neighbour whose
  group holds the exchange switched off then read as switched on, and nothing said otherwise; and drivers of several
  families read the group's value already, so the field had two meanings. Both fields stay settings: `ipv4_unicast`
  `True` says that the exchange is switched on, also with no route to exchange or the session down. The switch of the
  whole process stays `BgpConfig.enabled`. A write that changes a value writes the neighbour's own setting, never its
  group. A neighbour the request states ends with the values stated for it, also where the same request changes its
  group through a range: it then gets its own setting, or is refused per value. The fields are new in the coming
  release, so no released member changes. The group itself becomes visible through a proposal of its own (`GAPS.md`,
  2026-12-28). *Accepted by the maintainer on 2026-12-28.* The sentence on a neighbour the request states was added
  later that day, during the review of PR #155; the maintainer's merge of that PR covers it.
  *Replaced on 2026-12-29* for these two fields: each states the entry's own setting again, and the group's stands on
  the group (`docs/proposals/2026-12-28-bgp-peer-groups.md`).

---

<!-- reviewer: reviewing-change-proposals sha: f9ccc1408581756c04ab7db806cc0a35fab0e42e kind: proposal -->
## Review response (testprotocols review team, 2026-12-22)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Sound core. The "Own state" text contradicts the read-only state fields P11 and P18 add (C1), and three refusals of the kind sentence 3 ends are kept (C2). |
| P2 | accept | yes | `StaticRoute.enabled` stays the carrier; reverses the accepted P2 rule (b) explicitly; below the core threshold, placed per the accepted N3. |
| P3 | accept with conditions | yes | Core met (8/8, 3/3 trigger). A held-off address row is read as held, while rule (e) reads the same situation as not set (C3). |
| P4 | accept with conditions | yes | Selector path matches the `get_vpn_exclusions` precedent. Advertisement object held off (C3) and the reach of the new `None` removal (C4) are open. |
| P5 | accept | yes | Defaulted keyword-only field, 2/5, the accepted static-route placement. |
| P6 | accept | yes | Two independent settings, two fields; core met for both; removes the unreleased `AdminStopBasis`. |
| P7 | accept | yes | Below threshold, placed as `StaticRoute.enabled`; `disabled_areas` avoids retyping the released `areas`. |
| P8 | accept | yes | `INIT` made operational only; `enabled` keyword-only on a record whose 0.14.0 construction is new anyway. |
| P9 | accept with conditions | yes | `enabled=True` is defined as "no end of its own", but a held probe with a lifetime or start time also reads `True` (C5). |
| P10 | accept | yes | The open or closed end is computed from rules that are on; a time-ranged entry raises rather than being hidden. |
| P11 | accept with conditions | yes | `Zone.enabled` and `ZonePolicy.enabled` have no writer, against "Own state" and "Read and write reach" (C1). |
| P12 | accept | yes | Fields keyword-only; the window of re-creating an entry goes in a `lossy:` line; refusals over marks and the 1:1 switch removed. |
| P13 | accept | yes | Fields keyword-only; `[]` port scope given one meaning. |
| P14 | accept with conditions | yes | Released `DhcpMode.DISABLED` reads flip at once, unlike P4's `VpnRole.DISABLED` (C6); a routing-instance refusal is kept (C2). |
| P15 | accept with conditions | yes | Fields and the NTP pair are sound. Two refusals of the kind P1 ends stay as open points (C2). |
| P16 | accept | yes | Admin read split from link; `LinkState.DISABLED` / `PoeStatus.DISABLED` deprecated on the `UplinkState.STANDBY` precedent; one writer per setting. |
| P17 | accept with conditions | yes | Reopening the 2026-06-12 split is argued on evidence I verified. The placement is left undecided, and adding to a released archetype is filed as `reuse` (C7). |
| P18 | accept with conditions | yes | `access_point_enabled` has no writer (C1); `AcsConfig.enabled = None` means "cannot tell" on a read and "keep" on a write (C8). |

All items that reach the core threshold also carry C9 (reference drivers before the `feat:` PR).

### 0. Neutrality
Met. The PR adds one file under `docs/proposals/` and nothing else, which matches `KIND=proposal`. Vendor and tool names appear only inside Neutrality evidence (tables and the paragraphs that follow them), except one "Linux" in P17's *Need* (N2). There are no organisation, site, host, person or ticket identifiers. The only address-like text is "§192.0.2.4" in P9's OneOS6 row. That is an RFC 5737 documentation address, so it is no violation, but it cannot be a section number (N1). The document contains no instruction to the reviewer about the verdict. Its several "to be confirmed by the reviewer" cells are treated below as open evidence, not as instructions.

### 1. Recorded decisions
Every reopening is named and argued: "No side effects" sentence 3 and the reversible-writes sentences that apply it (P1), the "disabled" clause of "Partial reads", rule (b) of the accepted static-route P2 (P2), the 2026-12-17 site-to-site delta on a switched-off route (P4), the syslog "left out" sentences (P15), and the reversible-writes reasoning on defaults (rule (d), open point 1).

P17 reopens `SPLITS.md` 2026-06-12 ("no reviewed managed-appliance API publishes an admin-down operation for its own uplink") on new evidence. I verified that evidence: the Meraki Dashboard API `updateDeviceApplianceUplinksSettings` takes `wan1.enabled` and `wan2.enabled`, "Enable or disable the interface." (developer.cisco.com, fetched 2026-12-22). The reopening is legitimate.

No silent reopening was found. One recorded rule is breached without amendment: "Read and write reach" says "A paired read and write reach the same parameters", and P11 and P18 add state fields that the paired writes do not reach (C1).

### 2. Vendor and tool neutrality
Each item grades the recorded reviewed-family lists of the archetypes its capability reaches: the managed router 8, the managed switch 7 to 9 per capability, the SD-WAN appliance 5 and the CPE gateway 5. No improvised list is used. Evidence levels are stated per row, which makes the driver-cited counts visible.

I checked two decisive cells:
- **FortiOS 7.2.0 `config system dhcp server`** has `status`, "Enable/disable this DHCP configuration.", default `enable`. This raises P14's FortiOS (router) and FortiGate (appliance) rows from driver-cited to page or same OS (N6).
- **The Catalyst SD-WAN transport-interface shutdown (P17).** My fetch of the configuration-group guide returned 404, so this cell stays driver-cited (C7).

### 3. Placement ladder walked
- **Rung 3.** Every state field is a defaulted field, and each item shows why driver-only fails: a driver cannot report a state the record has no field for, and the contract sentences that oblige a raise or a refusal can only be removed in the contract.
- **Rung 5 `extend`.** The NTP pair, `PortLink.set_port_enabled`, the two `FirstHopSecurity` reads, `set_vpn_config(None)`, and the new `enabled` keyword on `AaaClient.add_server` / `update_server`. The last follows the recorded precedent of `import_configuration(replace=)` and `add_server(protocol=)`.
- **Rung 5 `deprecate`.** `VpnRole.DISABLED` uses the opt-in selector, which is the ladder's path for a value coming out and matches `get_vpn_exclusions` exactly. `LinkState.DISABLED` and `PoeStatus.DISABLED` follow the `UplinkState.STANDBY` field-row precedent. `PortAdminState` is deprecated with no successor.
- **No rung 6.**

Two mismatches are conditions:
- P17 names `reuse` for composing `wan_admin` on the released `SdwanApplianceDevice`. That breaks every appliance driver structurally, so it is `extend`-class with a *Breaking for driver authors* row (C7).
- P14 flips released `DhcpMode.DISABLED` reads with no deprecation path (C6).

### 4. Correct home
Every item belongs in `testprotocols`. Two `testoperations` operations change, with no change of signature:
- `homing`, with the selector fallback that "Operations honour the period" requires (P4).
- `segmentation.find_matching_deny` (P11).

There are no forwarders and no logic in `testprotocols`.

### 5. Overlap with capability protocols
One setting reached by two members is given one writer:
- the overlay tunnel's state, written by `SiteToSiteVpn` and reported by `RoutedInterfaces` (P3, P4);
- a port that is also a routed interface, written by `RoutedInterfaces` while `set_port_enabled` refuses (P16);
- `SwitchPort.enabled` beside `PortStatusEntry.admin_enabled`, which reads the same setting, and the docstring says so.

`BgpPeerStatus.admin_stopped` (operational) and `BgpNeighbor.enabled` (configured) are separated, and neither is read from the other. No unseen sibling was found.

### 6. Overlap with operations
None added. The `homing` rebuild moves to `dataclasses.replace`, so `enabled` passes through.

### 7. One consumer, and why now
This is maintainer-originated, before 0.14.0. For the new members the substitute is the archetype core (ratified list, matrix, corpus); for the fields it is the neutrality evidence across the reviewed lists.

Corpus impact, per the reference corpus (commit 42bf80c). I spot-checked that the four archetype matrices reach the capabilities the items name; the counts below are the proposal's.

**At or above the core threshold:**

| Item | What | Count |
| --- | --- | --- |
| P3 | interface switch | router 8/8, trigger 3/3 |
| P4 | overlay switch | router 6/8, trigger 3/3 |
| P6 | session stop | 8/8, 3/3 |
| P6 | IPv4 unicast activation | 5/8, 3/3 |
| P9 | probe switch | 8/8, 3/3 |
| P11 | `FirewallRule` | CPE 4/5, both triggers |
| P15 | NTP pair, CPE gateway | 4/4, both triggers |
| P16 | `set_port_enabled`, router | 8/8, 3/3 |

**Below the threshold.** These are placed as `StaticRoute.enabled` was: read on every family, the other value a documented per-value refusal. That is the placement the accepted static-route P2 recorded (its N3), so I accept it as the substitute:
- P2, P5, P7, P8, the P9 export, P10, the P11 zones and pairs, P12 and P13.
- The NTP pair on the router set (trigger 1/3), which is a documented per-method unsupported case with a `GAPS.md` entry. The evidence bar allows that.

**Majorities resting on driver citations:**
- P16 on the CPE set (OpenWrt's stored form not established), which falls back to a per-method unsupported case.
- P18 `FirstHopSecurity` reads, 7/9, all driver-cited; the switch set names no trigger families.

Both are acceptable as stated, with their fallbacks (N8).

**P17 appliance write.** 3/5 is needed. Meraki MX is verified at page level. FortiGate is same-OS, by P3's page-cited FortiOS `config system interface` `status {up | down}`. Catalyst SD-WAN is driver-cited only. The decision therefore hangs on one citation, and the item does not decide (C7).

### 8. Every write verifiable
| Write | Paired read |
| --- | --- |
| `add_static_route` | `list_static_routes` |
| `set_interface`, `set_interface_service_enabled` | `get_interface` / `list_interfaces`, `list_interface_services` |
| `set_vpn_config` (`enabled`, `default_route_enabled`, `None`) | `get_vpn_config(form="current")` |
| `set_vlan` | `get_vlan` / `list_vlans` |
| `set_bgp_config` | `get_bgp_config` |
| `set_ospf_config` | `get_ospf_config` |
| `set_group` | `get_group` / `list_groups` |
| `set_probe` | `get_probe` / `list_probes` |
| `set_flow_export` | `get_flow_export` |
| `AccessLists` / `SwitchAcl.set_acl` | `get_acl` |
| `L3Firewall.set_*_rules` | `get_*_rules` |
| `add_rule` | `list_rules` / `get_rule` |
| `block_host` | `get_host_block` |
| `NatRules.set_*_rules` | `get_*_rules` |
| `set_shaping_rules` | `get_shaping_rules` |
| `SwitchQos.set_rules` | `get_rules` / `get_rule_ports` |
| `set_interface_dhcp` | `get_interface_dhcp` |
| `set_dhcp_service_enabled` | `get_dhcp_service_enabled` |
| `add_server` / `update_server` | `list_servers` / `get_server` |
| `set_syslog_servers` | `get_syslog_servers` |
| `set_ntp_servers` | `get_ntp_servers` |
| `set_ntp_enabled` | `get_ntp_enabled` |
| `set_communities` | `get_communities` |
| `PortLink.set_port_enabled` | `get_port_status(port).admin_enabled` |
| `PortPoe.set_enabled` | `get_status(port).admin_enabled` |
| `bring_wan_down` / `bring_wan_up` | `get_uplink(...).admin_enabled` / `get_wan_state(...).admin_enabled` |
| `WifiMesh.set_enabled` | `get_mesh_status().enabled` |
| `set_dhcp_snooping` / `set_dai` | `get_dhcp_snooping` / `get_dai` |

All are met. Every member text promises the acknowledgement and the form sent, not the device's resulting state: the 2026-12-22 corrections in "Settled by the maintainer" remove the three sentences that did. Failure outcomes are stated for `set_ntp_enabled`, `set_dhcp_service_enabled` and the NAT re-create path (`lossy:`).

One exception is `set_vpn_config(None)`, a new removal. It leaves to the driver's docstring what else the family removes, which "Undo" allows only where the device imposes the loss or nothing is hidden (C4).

### 9. Precise types
Met:
- `bool` for each switch, two `bool` fields where the families document independent settings, and `bool | None` only where `None` is "cannot tell" or "no such switch" (`admin_enabled`, `get_ntp_enabled`, `meshed`).
- No new enum. Renames on unreleased enums (`NO_RESULT`, `NOT_RUNNING`).
- No `Any`, `object`, `dict` or bare `tuple`.
- `disabled_areas: list[str]` follows the released `areas: list[str]` (N10).

### 10. Proportionality
`yes` for every item. The `@deprecated(..., category=None)` overload is the recorded C2 marker. The `ValueError` combinations (`VpnHub`, `DhcpMode.DISABLED` with `enabled=False`, `disabled_areas` not in `areas`) are driver-side caller errors stated in docstrings (C5 of the contract model), not runtime code in `testprotocols`. No open vocabulary is enumerated.

The heavier forms were weighed and rejected with their costs:
- a retype of `use_default_route` to an enum;
- a record per OSPF area;
- `PacketFilter.set_rule_enabled` (N5).

### 11. Method grain
**Orthogonal.** No added or changed member writes a concern another member writes. The three shared settings have one writer each (Q5), and "Own state" removes the only coupling the contract had written in.

**Atomic.** The only window is the re-create path of P12, given its `lossy:` line. Toggling a `FirewallRule` through `remove_rule` and `add_rule` is a sequence the test designer chooses, not a member's window: no finding (N5).

**Orchestration.** None added.

**Covered.** Families without a form read the fixed value and refuse the other per value. That is no finding.

### 12. Unambiguous members
`DhcpMode.DISABLED`, `RedundancyState.INIT`, `ProbeVerdict` and `NtpSyncStatus` each lose a second meaning. On `NOT_RUNNING` and `INIT`, the cause is read through the new administrative read: one operational meaning each, no finding.

| Check | Result |
| --- | --- |
| Keys | Unchanged, and state is never part of one. |
| Omission | A held-off entry is reported, so omitting it removes it, as for any entry. |
| One device list | Overlay tunnel, routed port and NAT marks are handled with one writer and per-value refusals. |
| Partial reads | A time-ranged ACL entry raises rather than being hidden. |
| Values with two meanings | Found in three places, below. |

The three places a value covers two situations:
- **P3 / P4, held-off settings (C3).** A RouterOS address row held off is listed as an ordinary held address (P3), and a RouterOS advertisement object held off reads `advertise=True` (P4). Under rule (e), the same situation on Junos OS (a setting kept and not applied) reads as not set. So `secondary_addresses` and `advertise` mean "held and in use" on one operating system and "held, maybe off" on another. That is a driver interpretation, which "One meaning" rules out also when one family shows the concept. The proposal itself lists the P4 case as open point 6, with both readings "defensible".
- **P9 `ProbeConfig.enabled=True` (C5).** It is defined as "set to run from the write on, with no end of its own". A held probe with a finite lifetime, a pending start, a single run or an age-out also reads `True`. OneOS6's defaults are `start-time pending` and `life` 3600 s. The value then states a schedule the device does not hold, and `set(get())` "sends nothing", so `True` is never made true.
- **P18 `AcsConfig.enabled = None` (C8).** It is "cannot tell" on a read and "keep as held" on a write. That is one value for a result and a request whose meanings differ, and a missing value given its own meaning ("Omission"). `RemoteLoginAuth.AS_HELD` is an explicit member, not `None`, so it is not a precedent for this.

### Conditions
- C1 (P1, P11, P18): "Own state" says every object's state is "read and written through its own member", but `Zone.enabled`, `ZonePolicy.enabled` and `WifiBssConfig.access_point_enabled` are read with no member writing them. `list_zones` / `list_forwarding` then report a parameter that `add_zone`, `set_zone_defaults` and `set_forwarding` do not reach, against "Read and write reach" ("A paired read and write reach the same parameters"). Fix one of two ways:
  1. State in P1's "Own state" text the read-only case: a state below the bar for a new member is reported, every write of the capability keeps it, and no member writes it. Add the matching exception sentence to "Read and write reach".
  2. Add the writes.
- C2 (P1, P14, P15): After P1 amends sentence 3 ("A write is sent whatever the state of a setting it depends on"), the following refusals contradict the amended rule and "Own state":
  - `set_login_order`'s refusal while a remote-login line does not use the login order;
  - the effect-based refusal of `set_aaa_model_enabled(False)`;
  - `set_interface_dhcp`'s refusal for an interface in a routing instance whose switch no member reads. Under "Own state" the instance's switch plays no part, read or not.

  Open points 5 and 7 leave these to the maintainer. As merged, the rule and the contract would disagree. Either remove them in P14 and P15, or record in P1's rule text the exception that keeps them and why.
- C3 (P3, P4): Choose one reading for a setting the device holds but does not use, for both rule (e) and the single-family switches: P3's address row with its own switch, and P4's advertisement object held off. State it in the `RoutedInterface` and `VpnSubnet` docstrings. The reading must not report a held-off setting with the value of one in use unless the caller can tell. Either apply "Read and write reach" / "Ambiguous object" (the read raises naming it, and a write that would change it is refused per value), or give it a field or tag under question 12 "One meaning", which question 7 does not bar. This settles open point 6.
- C4 (P4): `set_vpn_config(None)` is a new removal. State its reach under "Undo": it takes away the role, the hub entries and what the write put inside the participation. It is refused per value while the participation holds settings that neither this capability's read nor another member's read reports, naming them, as the reversible-writes removals are. Remove "what else of the participation the family removes is stated in the driver's docstring".
- C5 (P9): In `ProbeConfig` and `list_probes` / `get_probe`, state how a held probe with a start time, a finite lifetime, a single run or an age-out is read. One fix is to treat it as a meaning-changing setting for `enabled`: the read raises naming it ("Ambiguous object") and `set_probe` of that name is refused per value. The other is to narrow `True`'s sentence and state what the write sends for a held schedule. It may not read `True` under a definition that says "with no end of its own".
- C6 (P14): Released reads change value: `ApplianceVlans.get_vlan` / `list_vlans` on 3 appliance families, and `InterfaceDhcp.get_interface_dhcp` on the router and switch families that read a held-off server or relay as `DISABLED`. They now read `SERVER` / `RELAY` with `enabled=False` (`dhcp_enabled=False`). P4 rejects exactly this flip for `VpnRole.DISABLED` and takes the opt-in selector. Either carry `dhcp_mode` / `mode` under a selector the same way, or argue in P14 why the at-once flip is acceptable here. In both cases, list the change under *Affected* and under "Released reads whose result changes" in Release and migration.
- C7 (P17): Decide the placement. "promote if the bar below is met, otherwise keep local" is not a placement, and the reviewer does not confirm counts. Meraki MX is page-level (verified) and FortiGate is same OS (P3's FortiOS row). Cite the Catalyst SD-WAN transport-interface shutdown at page level and promote, or take the plugin-staged fallback with its trigger. If promoted: composing `wan_admin` on the released `SdwanApplianceDevice` breaks every appliance driver structurally. The Mechanism must say so (not `reuse`), with a *Breaking for driver authors* row and the two-stub migration line, and the archetype gate change named in Affected.
- C8 (P18): `AcsConfig.enabled = None` may not mean both "cannot tell" (read) and "keep as held" (write). Either accept `None` on a write only on a family that publishes no read of the switch, where it round-trips the read, and refuse it per value elsewhere, stated in the docstring; or give the request its own form.
- C9 (P3, P4, P6, P9, P11, P15, P16, P18, and every item's field read): Every reference driver implements each item its capability reaches before the `feat:` PR merges, as Release and migration states. Open point 3's staging alternative is not taken for items at or above the core threshold. The implementations keep the plugin driver shape, acknowledge every call, require a published positive acknowledgement, and read no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

### Notes
- N1 (P9): The OneOS6 probe row cites "Data Book, §192.0.2.4". That is a documentation address, not a section number; restore the section.
- N2 (P17): "Linux" appears in *Need* ("the Linux twin's `Router` read"). Say "the host-substrate twin" to keep tool names inside Neutrality evidence.
- N3 (P1, P7, P16): "Own state" lists `bool`, `Enum` and two fields. P7 adds a fourth form, a list of the IDs held off. Name it, or say the list is the rung-3 form for an object with no record of its own. "Kinds of state" says the operational field "reports what the device gives"; P16 maps a one-column "disabled" to `DOWN`. Align the wording.
- N4 (P6, P7, open point 2): The positional `bool` pairs on `BgpNeighbor` and `OspfInterfaceSettings` are easy to swap. Keyword-only, as every other item uses, is the safer single rule. This is the maintainer's call.
- N5 (P11): `FirewallRule`'s switch meets the core threshold on the CPE gateway (4/5, both trigger families). The cost argued against `PacketFilter.set_rule_enabled` is the ordinary `extend` stub. Consider the member, or record it in `GAPS.md` with its count as the trigger.
- N6 (P14, P17): FortiOS 7.2.0 `config system dhcp server` `status` is page-citable (verified), so P14's FortiOS (router) and FortiGate (appliance) rows can move from driver-cited to page or same OS. P17's FortiGate uplink row can cite P3's FortiOS `config system interface` page (same OS).
- N7 (P15): `get_syslog_servers` still leaves out a destination that no rule selects any message for, and the caller cannot see it. The item narrows a sentence an earlier round accepted rather than widening it. This is a candidate for the follow-up on partial reads.
- N8 (P15, P16, P18): Several cells ask the reviewer to confirm counts. Each of these items already carries its fallback (a per-method unsupported case, a `GAPS.md` entry), so the placements stand. Drop the "to be confirmed by the reviewer" wording, or replace it with the device check.
- N9 (P4): `default_route_enabled=True` also stands for "no entry held" (with `use_default_route=False`). That is consistent with rule (b), but one sentence in the `VpnHub` docstring saying so would help readers.
- N10 (P7): `disabled_areas` is "in no particular order". Say it is compared as a set, as `get_rule_ports` does for its ports.

---

<!-- reviewer: reviewing-change-proposals sha: a3fe8c15d75fb5d0e45fbe5fa337f280d3507dc6 kind: proposal -->
## Review response (testprotocols review team, 2026-12-22)

Not a status refresh: the delta adds `PacketFilter.set_rule_enabled`, a new protocol member taken from prior note N5 rather than from a prior condition, and the answer to C5 raises a new condition. This review counts as a round (round 2 of 3, as the document's header says).

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | C1 and C2 met. "Own state" now names the rung-3 list form, adds rule (f) for inner entries with no field, and drops the read-only case. "Kinds of state" is aligned with P16. |
| P2 | accept | yes | Carried from f9ccc14. |
| P3 | accept | yes | C3 met: an address row held switched off makes the read raise and the write refuse, per rule (f). |
| P4 | accept | yes | C3 and C4 met: an advertisement object held off raises; `set_vpn_config(None)` states its reach under "Undo" and refuses over unreported settings. |
| P5 | accept | yes | Carried from f9ccc14. |
| P6 | accept | yes | Both fields are now keyword-only (rule (g)); nothing else changed. |
| P7 | accept | yes | Keyword-only fields; `disabled_areas` is compared as a set. |
| P8 | accept | yes | Carried from f9ccc14. |
| P9 | accept with conditions | yes | C5 is answered, but a pending start now reads `False` until the start time or trigger arrives and then `True`, so an administrative field changes by itself on an unchanged configuration (C1). |
| P10 | accept | yes | Carried from f9ccc14. |
| P11 | accept | yes | C1 met with `set_zone_enabled` and the `enabled` keyword on `set_forwarding`. Escalated for the new `PacketFilter.set_rule_enabled`: core met on the CPE gateway (4/5, both triggers), with no finding. |
| P12 | accept | yes | Carried from f9ccc14. |
| P13 | accept | yes | Carried from f9ccc14. |
| P14 | accept | yes | C2 met (the routing-instance refusal is removed). C6 met: the at-once change is argued and listed under Affected and in Release and migration. |
| P15 | accept | yes | C2 met: the remote-login-lines refusal and the effect clause are removed; the "no way back" refusal is restated as the member's own undo. |
| P16 | accept | yes | Only the wording of the fallbacks changed (prior N8). |
| P17 | accept | yes | C7 met: promoted as `extend`, with the *Breaking for driver authors* row, the two-stub migration line, the archetype gate change and the `SPLITS.md` amendment. |
| P18 | accept | yes | C1 met with `set_access_point_enabled`. C8 met with the `AcsClientSwitch` / `AcsClientSwitchKind` request/result pair. |

C9 is met for every item (see Prior conditions).

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-18-own-state-per-object.md:176` ("Own state", no read-only case); `:2779` (`set_zone_enabled`); the `set_forwarding` *enabled* keyword in P11's *Writes* and docstrings (`:2725`–`:2790`); `:4644` (`set_access_point_enabled`) |
| C2 | met | `:3537` (routing-instance refusal removed); `:3873`, `:3877` (remote-login-lines refusal removed; the effect clause of `set_aaa_model_enabled(False)` removed, the documented "no way back" kept as the member's own undo) |
| C3 | met | `:117` (rule (f)); `:612` (P3 address row); P4 *Local subnets* and the `VpnSubnet` docstring text (raise naming the object; write refused per value; "kept and not applied" reads `False` by rule (e), whose reason is now given) |
| C4 | met | `:855` (reach stated; refused per value while unreported settings are held; the driver-docstring sentence is removed) |
| C5 | met; the reading chosen raises the new C1 | `:2116`–`:2130`, `:2279` |
| C6 | met | `:3594` (*Released reads change at once*, argued); P14 Affected; `:4840` |
| C7 | met | `:4428` (Mechanism `extend`, *Breaking for driver authors*, migration line, `SPLITS.md` amended); `:4444` (count); P17 Affected names the gate test |
| C8 | met | `:4612` and the P18 docstrings (request enum with `AS_HELD`, result enum with `UNKNOWN`, `set_acs(..., *, enabled)` with no default) |
| C9 | met | `:4866` |

### 0. Neutrality
Met. The PR still adds only the one proposal file. The changed hunks keep vendor and tool names inside Neutrality evidence (the tables and the paragraphs after them). The "Linux" in P17 is now "the host-substrate twin". The round-1 review is appended verbatim at the end, as the README asks, and is the only remaining place where the documentation address appears. The document contains no instruction to the reviewer; the "to be confirmed by the reviewer" cells are gone.

### 1. Recorded decisions
P17's reversal of `SPLITS.md` 2026-06-12 is now explicit, and the entry will be amended with the reversal and its date. The new VeloCloud cell (a stored routed-interface `disabled` setting) is reconciled with the appliance design's fifth-family review: that review found no *operational* link-down lever, and its finding stands. `set_forwarding`'s default of `True` extends rule (d) to a released write. It is listed under "Released writes whose effect changes", and the rule itself remains open point 1 for the maintainer. No silent reopening.

### 2. Vendor and tool neutrality
The recorded lists are used unchanged. New evidence in the delta:
- P11: the packet-filter rule switch on 4 of 5 CPE gateway families (3 page, 1 project source).
- P18: the two-switch BSS on 2 families, now at *source* level.
- P17: the appliance uplink switch on 5 of 5 (3 page, 1 same OS, 1 field with an inferred meaning).

I tried to fetch the VeloCloud page again, and the documentation host redirected off-site, so I did not re-verify it. The P17 majority does not depend on it. Meraki MX was verified at page level in round 1, FortiGate is same OS through P3's FortiOS `config system interface` page, and either of the two newly page-cited cells (Catalyst SD-WAN, VeloCloud) makes 3 of 5.

### 3. Placement ladder walked
These are new rung-5 `extend` members on released capabilities:
- `PacketFilter.set_rule_enabled`
- `FirewallZones.set_zone_enabled`
- `WifiBss.set_access_point_enabled`

Each has a *Breaking for driver authors* row and a stub line. No lower rung fits: `add_rule` and `add_zone` set the state only when they create the object, and `set_enabled` writes the other BSS switch. The `enabled` keyword on the released `set_forwarding` is `extend` by the `add_server(protocol=)` precedent. `wan_admin` on `SdwanApplianceDevice` is correctly `extend`, no longer `reuse`.

The ACS enums and the `set_acs` keyword are unreleased (absent from the release log) and are edited in place. `set_rule_enabled` takes the bare `Chain`, as `get_rule_counter_values` does, so a new member carries no deprecated form. No rung 6.

### 4. Correct home
`testprotocols` for every member and enum. There are no new operations.

### 5. Overlap with capability protocols
`set_rule_enabled` mirrors the released `Firewall.set_port_mapping_enabled`, which pairs with `add_port_mapping` in the same way. `set_access_point_enabled` writes a switch that `WifiBss.set_enabled` does not reach. `set_zone_enabled` and the `set_forwarding` keyword are the only writers of their fields. No unseen sibling was found.

### 6. Overlap with operations
None.

### 7. One consumer, and why now
**Escalated item: `set_rule_enabled`.**
- The `FirewallRule` switch is held on 4 of 5 CPE gateway families, including both trigger families (prplOS page, OpenWrt project source). That meets the core threshold.
- The fifth family has no packet-filter rule of this kind. It reads `True` and refuses `False` on both members.
- The client, infrastructure and WAN device types and the older CPE archetype stub the member until their families are reviewed. That is stated.

**Placement of the other new writes.**
- `set_zone_enabled` (2 of 13) and the `set_forwarding` keyword (5 of 13) are below the threshold. They are placed as their fields are: implemented on every family, with `False` refused per value where no switch exists.
- That is the "Read and write reach" pairing C1 asked for. It is not a new concern, so no tier is needed.
- The same holds for `set_access_point_enabled` (2 of 5).

**P17.** The write now meets the majority on the appliance set. The fifth family's meaning is a device check, with a stated fallback: `None`, and both members refused.

C9 binds every new member.

### 8. Every write verifiable
| Write | Paired read |
| --- | --- |
| `PacketFilter.set_rule_enabled` | `get_rule(chain, name).enabled` / `list_rules` |
| `FirewallZones.set_zone_enabled` | `get_zone(name).enabled` / `list_zones` |
| `FirewallZones.set_forwarding(..., enabled=)` | `list_forwarding` |
| `WifiBss.set_access_point_enabled` | `get_bss_config(name).access_point_enabled` |
| `Tr069Client.set_acs(..., enabled=)` | `get_acs().enabled`; where it reads `UNKNOWN`, the named observation `is_tr069_connected` |
| `bring_wan_down` / `bring_wan_up` on the appliance | `get_uplink(...).admin_enabled` |

All met. Each new text promises the acknowledgement, not the resulting state. `set_rule_enabled` and `set_zone_enabled` state their failure outcome. For `set_rule_enabled`, a family that toggles only by removing and re-adding the rule gives a `lossy:` line with its source. None of the four families with the switch needs that path.

### 9. Precise types
Met:
- `bool` for each switch.
- The bare `Chain` on the new member.
- `AcsClientSwitch` is a request enum with no cannot-tell member. `AcsClientSwitchKind` is a result enum with `UNKNOWN`. The two enums differ because their members differ.
- `set_acs`'s *enabled* has no default.

### 10. Proportionality
`yes`. The ACS enums cover a closed set the contract defines (on, off, as held / cannot tell), and they follow `RemoteLoginAuth` / `RemoteLoginAuthKind`. A type checker now catches a caller that leaves the switch unstated, or that passes a read's "cannot tell" as a write. The cost is two small enums in an unreleased module. There is no runtime code in `testprotocols`.

### 11. Method grain
**Escalated item: `set_rule_enabled`.**
- **Orthogonal.** `add_rule` sets the state only when it creates a rule. Only `set_rule_enabled` changes a held rule's state. That is the released `PortMapping` pair, so no finding.
- **Atomic.** All four families with the switch toggle in place, and the re-create path is covered by its `lossy:` line. No finding.

**Other new members.** `set_zone_enabled` and `set_access_point_enabled` each write one switch no other member writes. `set_forwarding` writes the pair's action and switch, and no other member writes either one, so it stays whole. No finding (see N2 on the deprecated `create_zone` delegation).

### 12. Unambiguous members
**`ProbeConfig.enabled`, pending start (C1).** On the families whose schedule holds a start time or a trigger, the item reads a probe "pending until reached" as `False`, and the same probe reads `True` once the time passes or the trigger fires (`:2124`, `:2279`, and the IOS-XE and Comware 7 rows at `:2301`, `:2303`). Nothing in the configuration changes, and no member writes anything. The field is administrative ("the caller's choice"), and P1's "Kinds of state" says an administrative state is held "until it is changed". The field therefore carries an operational fact, which P1 rules out.

A read of `False` also covers two situations: no schedule, and a schedule that will start by itself. A test asserting `enabled is False` after holding a probe off is right on one and wrong on the other. This is the first fix round-1 C5 offered and the rule (f) pattern the delta already uses for other inner settings the record cannot state.

**Other new members.**
- **Keys.** `(chain, name)`, the zone name, `(src_zone, dst_zone)` and the BSS name, each as in the capability's other members.
- **`AcsConfig.enabled`.** No value with two meanings: `UNKNOWN` never counts as on or off, and `AS_HELD` is an explicit request member.
- **`set_forwarding(..., enabled=True)` default.** It is the written value under rule (d), not a choice between quantities, so no finding beyond open point 1 (see N1 for the one-switch family).

### Conditions
- C1 (P9): `ProbeConfig.enabled` may not change by itself while the configuration does not. A probe whose schedule holds a start time or trigger other than "now" is one the boolean cannot state. Apply rule (f) / "Ambiguous object" to it:
  - `get_probe` and `list_probes` raise naming it.
  - `set_probe` of that name is refused per value, naming it.
  - Say so in the `ProbeConfig`, `set_probe` and `list_probes` texts, in the evidence table's column, and under *A pending start*.

  Alternatively, read the setting by configuration only, with a tag or enum member of its own for "held with a deferred start", so that `False` keeps one meaning. Either way, remove "pending until reached: `False`" and any reading that depends on whether the time has passed or the trigger has fired.

### Notes
- N1 (P11): VRP holds one interzone switch for both directions. There, `set_forwarding(B, A, action)` called without `enabled` switches on the pair (A, B) held off as well, and `list_forwarding` then reports both directions changed. The docstring says both directions read the one switch. Consider also naming the effect of the default in the *Affected* consumer line, as the released docstring does for the action written to the other direction.
- N2 (P11): The deprecated `create_zone` delegates `enabled=False` to `set_zone_enabled` "after `add_zone`". Make that call before the members are added, so the zone is never on with members.
- N3 (P18): `AcsConfig.enabled` stays a required field, which `set_acs` does not send. A hand-built write must still fill it with a result value. One sentence in `set_acs` saying the value is not read on a write, whichever it is, would spare readers the question.

---

<!-- reviewer: reviewing-change-proposals sha: 64c737a9b545feb98f3edcb71f4bcc6b06a95a46 kind: proposal -->
## Review response (testprotocols review team, 2026-12-22)

This is round 3 of 3, as the document's header says. It is a full review of the document at `64c737a`. Most of this round's work is the answer to the second review's one condition (C1, P9) and its three notes. Items the delta did not touch were checked again against the questions, and the findings of the earlier rounds still hold.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | "Own state", "Kinds of state" and the four amendments are consistent with every item; rules (a)–(g) are applied throughout. |
| P2 | accept | yes | `StaticRoute.enabled` keeps its role; rule (b) of the static-route proposal is reversed explicitly; below the threshold, placed per that proposal's N3. |
| P3 | accept | yes | Core met (router 8/8, trigger 3/3). An address row held off raises under rule (f). |
| P4 | accept | yes | Opt-in selector for `VpnRole.DISABLED`. A held-off advertisement object raises. `set_vpn_config(None)` states its reach. |
| P5 | accept | yes | Defaulted keyword-only field; below the threshold, read on every family. |
| P6 | accept | yes | Two independent settings in two keyword-only fields; core met for both. |
| P7 | accept | yes | Keyword-only fields; `disabled_areas` is compared as a set. |
| P8 | accept | yes | `INIT` becomes operational only; `enabled` is keyword-only. |
| P9 | accept | yes | Prior C1 met: a deferred start makes the read raise and the write refuse, by configuration, not by time. |
| P10 | accept | yes | The list's end is computed from rules that are on; a time-ranged entry raises. |
| P11 | accept | yes | Prior N1 and N2 applied. `set_rule_enabled`, `set_zone_enabled` and the `set_forwarding` keyword each have their paired read. |
| P12 | accept | yes | Keyword-only fields; the re-create window has a `lossy:` line. |
| P13 | accept | yes | Keyword-only fields; `[]` port scope has one meaning. |
| P14 | accept | yes | The at-once change of the DHCP reads is argued and listed with its consumer warning. |
| P15 | accept | yes | The refusals over other objects are gone; the "no way back" refusal stays as the member's own undo. |
| P16 | accept | yes | Admin setting split from link; `LinkState.DISABLED` and `PoeStatus.DISABLED` follow the deprecation precedent. |
| P17 | accept | yes | `wan_admin` is composed on the appliance as `extend`, with the breaking row and the `SPLITS.md` reversal. |
| P18 | accept | yes | Prior N3 applied: `set_acs` neither reads nor sends `config.enabled`. The request and result enums are split. |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 (P9) | met | `docs/proposals/2026-12-18-own-state-per-object.md:2123`–`:2134` (deferred start: read raises, write refused, by configuration); `:2161`–`:2164` (*Writes*); `:2186`–`:2208` (`set_probe`, `list_probes`, `ProbeConfig` texts); `:2238`–`:2243` (Choices); `:2293`–`:2298` (*A pending start*); `:2315`–`:2319` (evidence column and rows); `:4844`–`:4848` (Out of scope); `:4999`–`:5003` (Settled) |

"Pending until reached: `False`" is gone, and so is every reading that depends on the time or an event. `False` now has one meaning: no schedule, or the probe's own switch off. The "Ambiguous object" form is the first fix the second review offered.

### 0. Neutrality
Met. The PR adds one file under `docs/proposals/` and nothing else, which matches `KIND=proposal`. In the revised P9, P11 and P18 text, vendor and tool names stay inside Neutrality evidence, the evidence tables, and the *Consumers* and *Device checks* lines, which refer to families only by count. The document has no organisation, site, host, person or ticket identifiers, and it contains no instruction to the reviewer about the verdict. The two earlier reviews are appended verbatim, as the README asks.

### 1. Recorded decisions
Every reopening is named and argued in "Reviewer questions" 1:
- "No side effects" sentence 3 and the reversible-writes sentences that apply it;
- the "disabled" clause of "Partial reads";
- static-route rule (b);
- the 2026-12-17 local-subnet decision;
- the 2026-06-12 `SPLITS.md` entry on `WanLinkAdmin`;
- the reversible-writes reasoning on defaults (rule (d), open point 1).

The round-3 change adds no reopening. The probe raise applies the existing "Ambiguous object" rule, and the schedule settings are left to a later proposal. No silent reopening.

### 2. Vendor and tool neutrality
The recorded reviewed-family lists are used unchanged: managed router 8, managed switch per capability, SD-WAN appliance 5, CPE gateway 5. Every row states its evidence level.

For the revised P9 probe table, the OneOS6 row now cites the Data Book by chapter and command, and the Comware 7 row cites `nqa schedule`.

I tried to check the VRP row against the NQA `start` command reference, but the documentation host redirected to its portal, so the cell is unverified (N1). The decision does not depend on it: the raise is stated in the member texts for every family, not per row.

### 3. Placement ladder walked
- **Rung 3** for every state field. Driver-only fails because a driver cannot report a state its record has no field for.
- **Rung 5 `extend`** for the NTP pair, `PortLink.set_port_enabled`, the two `FirstHopSecurity` reads, `WifiBss.set_access_point_enabled`, `PacketFilter.set_rule_enabled`, `FirewallZones.set_zone_enabled`, the `set_forwarding` *enabled* keyword, the `AaaClient` keywords, `wan_admin` on `SdwanApplianceDevice`, and `set_vpn_config(None)`. Each has a *Breaking for driver authors* row and a stub or migration line.
- **Rung 5 `deprecate`** for `VpnRole.DISABLED` (opt-in selector), `LinkState.DISABLED`, `PoeStatus.DISABLED` and `PortAdminState`.
- **Unreleased text** (`ReachabilityProbe` and `FlowExport` are absent at `v0.13.0` per the release log; the ACS enums) is edited in place.
- No rung 6. I found no cheaper rung that an item missed.

### 4. Correct home
`testprotocols` for every member, field and enum. Two `testoperations` operations change without a new signature: the `homing` rebuild through `dataclasses.replace` with the selector fallback, and `find_matching_deny` skipping a rule that is off. There are no forwarders, and no logic enters `testprotocols`.

### 5. Overlap with capability protocols
Each shared setting has one writer:
- the overlay tunnel (written by `SiteToSiteVpn`, reported by `RoutedInterfaces`);
- a routed port (written by `RoutedInterfaces`; `set_port_enabled` refuses);
- `SwitchPort.enabled` beside `PortStatusEntry.admin_enabled`, which reads the same setting.

`set_rule_enabled` mirrors the released `Firewall.set_port_mapping_enabled`. `set_access_point_enabled` reaches a switch `WifiBss.set_enabled` does not. No unseen sibling was found.

### 6. Overlap with operations
None added. No operation reads `ProbeConfig`, `ProbeVerdict` or `FlowExportConfig`.

### 7. One consumer, and why now
This is maintainer-originated, before 0.14.0. For the new members the accepted substitute is the archetype core (ratified list, matrix, corpus); for the fields it is the neutrality evidence across the reviewed lists. Fields below the threshold are placed as `StaticRoute.enabled` was: read on every family, with the other value a documented per-value refusal.

Corpus impact, per the reference corpus (commit 42bf80c). `ReachabilityProbe` is reached by the managed-router archetype only, as P9's *Affected* states. The probe switch is held on 8/8 router families and 3/3 trigger families, which is core. The round-3 change narrows what the 3 families with a deferred-start form read; it adds no member and changes no count. The other counts are unchanged from round 2:
- `set_rule_enabled`: CPE 4/5, both triggers.
- `wan_admin` on the appliance: 5/5.
- Router: interface 8/8, overlay 6/8, BGP session stop 8/8, `set_port_enabled` 8/8.

The commitment that every reference driver implements every item before the `feat:` PR merges stands under Release and migration (prior C9). It covers the drivers that now raise over a deferred start. The implementations keep the plugin driver shape, acknowledge every call, require a published positive acknowledgement, and read no state back after a write.

### 8. Every write verifiable
| Write | Paired read |
| --- | --- |
| `set_probe` (`enabled`; refused over a deferred start) | `get_probe` / `list_probes`; `get_probe_state` is the observation of the result |
| `set_flow_export` | `get_flow_export` |
| `PacketFilter.set_rule_enabled` | `get_rule(chain, name).enabled` / `list_rules` |
| `FirewallZones.set_zone_enabled` | `get_zone(name).enabled` / `list_zones` |
| `set_forwarding(..., enabled=)` | `list_forwarding` |
| `WifiBss.set_access_point_enabled` | `get_bss_config(name).access_point_enabled` |
| `Tr069Client.set_acs(..., enabled=)` | `get_acs().enabled`; where it reads `UNKNOWN`, `is_tr069_connected` |
| `bring_wan_down` / `bring_wan_up` | `get_uplink(...).admin_enabled` / `get_wan_state(...).admin_enabled` |
| every other field's record write (P2–P8, P10, P12–P16) | its record's read, as in round 1 |

All are met. Each member text promises the acknowledgement and the form sent, not the resulting state. Failure outcomes are stated for the multi-step writes (`set_rule_enabled`, `set_zone_enabled`, `set_ntp_enabled`, `set_dhcp_service_enabled`, and the NAT re-create path with its `lossy:` line).

### 9. Precise types
Met:
- `bool` for every switch.
- Two `bool` fields where the families hold two independent settings.
- `bool | None` only where `None` is "no such switch" or "cannot tell".
- `AcsClientSwitch` (request, with no cannot-tell member) is apart from `AcsClientSwitchKind` (result, with `UNKNOWN`).
- `NO_RESULT` replaces the unreleased `PENDING`.

There is no `Any`, `object`, `dict` or bare `tuple`. The round-3 change adds no type.

### 10. Proportionality
`yes` for every item. Each new enum is a closed set the contract defines, with no `OTHER`. There is no runtime code in `testprotocols`: the `ValueError` combinations are driver-side caller errors stated in docstrings (contract model C5), and the deprecations use the recorded marker (C2). On P9, the raise was chosen over a tag for "held with a deferred start" because the follow-up schedule proposal would replace such a tag. That is the lighter form, and it is argued with its cost.

### 11. Method grain
- **Orthogonal.** No added or changed member writes a concern another member writes. `set_rule_enabled` and `set_zone_enabled` each write one switch. `set_forwarding` writes a pair's action and switch, and no other member writes either one. `set_probe` sets no schedule setting, and the item leaves those settings unwritten rather than half-written.
- **Atomic.** The only windows (NAT re-create, a remove-and-add toggle of a rule) carry `lossy:` lines. The deprecated `create_zone` now switches the zone off before any member is added, so it opens no window.
- **Covered.** A family without a form reads the fixed value and refuses the other per value.
- **Orchestration.** None added.

### 12. Unambiguous members
`ProbeConfig.enabled` now means one thing on every family:
- `True`: held scheduled to run, starting now.
- `False`: held with no schedule, or with its own switch off.
- A deferred start: the read raises.

The value no longer changes by itself while the configuration stays the same. `NO_RESULT` has one meaning ("the device reports no current result"), and whether a result can come is read from `enabled`, not from the verdict.

| Check | Result |
| --- | --- |
| Keys | Unchanged; state is never part of a key: `(chain, name)`, the zone name, `(src_zone, dst_zone)`, the BSS name, the probe name. |
| Omission | A held-off entry is reported, so omitting it from a complete-list write removes it, as for any entry. |
| Partial reads | A deferred-start probe, a time-ranged ACL entry and a held-off inner entry with no field each make the read raise rather than being hidden. |
| One device list | VRP's one interzone switch is one device object, and both directions read it. The effect of the `set_forwarding` default there is now named under *Consumers* (prior N1). |
| Values with two meanings | None found. `UNKNOWN` never counts as on or off; `AS_HELD` is an explicit request member, and `config.enabled` is not read on a write. |

### Conditions
None.

### Notes
- N1 (P9): The VRP probe row lists `start now` and an end time but no deferred start, and *A pending start* counts 3 router families with one. VRP's NQA `start` command is commonly documented with `at` and `delay` forms beside `now`. I could not fetch the command reference to confirm this (the host redirected). If those forms exist, VRP is a fourth family whose driver must raise: add them to the row's third column and make the count 4, or add a device check. The member texts already bind every family, so the placement does not change.
- N2 (P9): Line 2127 cites rule (f) for the deferred-start raise, but rule (f) is about an inner entry with no state field. The case here is a setting of the probe that the record cannot state, which is "Ambiguous object" itself. Cite "Ambiguous object" alone, or widen rule (f)'s first sentence.
- N3 (P9): The raise is a stopgap until "a proposal of its own before this release". If that proposal misses 0.14.0, the raise ships as released behaviour. The `GAPS.md` pointer for the schedule settings should name this so the follow-up is tracked.
- N4 (all items): This was the last round the README allows. Before merge, the document needs its **Outcome** section, with a decision and a date per item (`docs/proposals/README.md`, "Rounds" and "Merge"), and the header's Status updated to match.
