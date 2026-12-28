# Proposal: static-route base fields

| Field | Value |
| --- | --- |
| Date | 2026-12-17 |
| Use case | `static-route-base-fields` — maintainer-originated: reading and restoring static routes on routers whose configuration carries route tags or switched-off entries, before 0.14.0 |
| Round | 2 |
| Status | `accepted with conditions` |

## Summary

From 0.14.0 a static route is one record per next hop
(`docs/proposals/2026-12-11-reversible-writes.md`, P2). An entry that holds a setting the record
cannot state makes `StaticRoutes.list_static_routes` raise naming it, and a write of that entry's
key is refused per value (`packages/testprotocols/GAPS.md`, "2026-12-15 — `StaticRoute`: the
settings an entry holds that the record cannot state"). Two of those settings are common and have
one meaning wherever they are held: the numeric route tag, and the entry switched off while kept
in the configuration. On a router that holds either, a test can neither read the static routes
nor restore them.

That `GAPS.md` entry names its own trigger: "for the base fields, a proposal of its own before
0.14.0". This is that proposal. It has two items, both defaulted fields of `StaticRoute`.

| Item | Kind and subject | Released in 0.13.0 | Mechanism |
| --- | --- | --- | --- |
| P1 | model `StaticRoute`: `tag: int \| None = None`, the numeric route tag | `StaticRoute` (the record of 0.13.0 breaks in 0.14.0, reversible writes P2) | defaulted field |
| P2 | model `StaticRoute`: `enabled: bool = True`, the entry's administrative state | as P1 | defaulted field |

**Dependency.** This change lands after the change of the reversible-writes proposal, whose P2
gives the record, its key and the rules the two fields follow, and before 0.14.0.

**Reference-driver scope for 0.14.0** (the maintainer's decision of 2026-12-17). The 8 router
families implement both fields in full. The routing-switch and SD-WAN appliance families take the
uniform minimum (they refuse a value they do not write, and keep raising over a held tag or a
switched-off entry) and implement the fields in their own passes after 0.14.0 ("Reference-driver
scope").

Vendor and tool names appear only in Neutrality evidence. "Router families" are the eight
reviewed families of the managed router (`docs/architecture/managed-router-protocol-design.md`,
"Reviewed-family list"); the switch and appliance families are those of their archetypes' designs.
Of the 7 routing-switch families, 6 implement `StaticRoutes` and 1 refuses the capability whole;
switch counts below are over the 6. Counts are from the reference corpus, whose drivers cite their
sources; the evidence level is the one the reversible-writes proposal states ("Evidence level").

## Rules for both fields

These apply to `tag` and to `enabled`. They restate rules already in force for the fields a
record per next hop holds; none is new.

**(a) Scope, where a route has several next hops.** The record is one per next hop, so each field
states what applies to that next hop. On a family that holds the setting per next hop, it is that
next hop's own setting. On a family that holds it per route, every record of the route reads the
same value, and a write that would make the records of one route differ is refused per value
(`NotSupportedError`), naming the siblings: the sentence `add_static_route` already carries for a
name and a distance. It follows that on such a family the setting of a route with several next
hops is changed by removing and re-adding its entries, as for a name. A family that can hold the
setting at both levels at once keeps raising over a record where both are held: the record has
one value and the driver does not pick.

**(b) Settings held above the route.** Some families can hold a setting above the route that
applies to every static route below it: a default tag, or a parent block switched off. Such a
setting is no property of the entry. The list read raises over the affected entries naming the
parent setting ("Ambiguous object", `docs/archetypes/README.md`; the 2026-12-15 `GAPS.md` rule),
and a write of an affected key is refused per value. A driver of such a family reads the parents:
with the fields in the record, `tag=None` and `enabled=True` are statements, and nothing may read
as "no tag" or "enabled" because a parent was not looked at. Reporting the effective value on
each record instead is the later, additive way to lift this raise; it is a driver change, and the
contract does not change for it. A switch-off held on a single next-hop statement is that
record's `enabled=False`. A switched-off statement of any other kind inside the entry (one
setting of the route switched off, say) raises.

**(c) An update on a family that can only replace the line.** Where a family changes a field of
a held entry by removing the entry and adding it again, the driver carries the entry's other
values across ("Read and write reach") and states the window in its `lossy:` line with the
source, as those drivers already do for a name or a distance. The failure outcome is the one
`add_static_route` states: a write rejected at a step raises naming the step, and the state is
then the steps applied before the rejection.

**(d) Everything else stays out.** The other settings the 2026-12-15 entry lists keep raising: a
second ranking or a weight beside the distance, a route kept when its interface or next hop goes
down, a liveness binding, a backup next hop, and the settings particular to one product (a
white-box method after 0.14.0). So does a tag that is not one number: a second tag on the entry,
a tag with a type qualifier, a list of string labels.

**A driver that does not implement a field** refuses a non-default value per value
(`NotSupportedError`, nothing sent) and keeps raising over an entry that holds the setting. No
driver ignores either field: `None` never means "not read", and `True` never means "not looked
at".

## Items

### P1 — model `StaticRoute`: the numeric route tag

**Item**: `P1`, model (`StaticRoute`, in `testprotocols.models.sdwan_appliance`).

**Need**: a static route can carry a numeric tag, the value routing policy and redistribution
match on. The record has no field for it, so today a held tag makes `list_static_routes` raise
naming the entry, `add_static_route` refuses the entry's key and `remove_static_route` refuses
its removal. The tag is held on 6 of 8 router families, 4 of 6 switch families and 0 of 5
appliance families (on 1 of the 5 the next hop's schema is on no cited page, so that is not
established there, and its read raises over any field its sources do not name). A test on such a
router cannot list its static routes, add a tagged route for a redistribution test, or put back
what it removed.

*What was checked.* `StaticRoute.name` is a label and `distance` a ranking; neither states a
value that policy matches on. `RoutingRead` reports the routing table, and `RouteEntry` holds no
tag. No other capability writes static routes. The 2026-12-15 `GAPS.md` entry records the raise
as the 0.14.0 state and this field as what lifts it.

**Proposed design**:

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
    tag: int | None = None  # the numeric route tag; None = the entry carries none
    enabled: bool = True  # P2
```

*Meaning.* `tag` is the numeric route tag configured for the next hop: the number routing policy
and redistribution match on. It has that one meaning on every family that holds it (Neutrality
evidence). It is not a label, not a ranking and not part of the entry's key: the key stays
`(vrf, destination_cidr, gateway, interface)`.

*Values.* `1` to `4294967295`. `None` means the entry carries no tag: none is configured, or the
family's entry holds no such setting. It never means that the tag was not read. A read never
returns `0`: where a family's form states `0` as its "no tag" default, a held `0` reads `None`.

*Writes.*

| `route.tag` | Outcome | When |
| --- | --- | --- |
| `0`, a negative value, a value above `4294967295` | `ValueError` | a caller error on every family, the families that hold no tag included, before anything is sent |
| `None` | removes a held tag; sends nothing where none is held | — |
| `1` to `4294967295`, on a family that holds no tag | `NotSupportedError` | per value, before anything is sent |
| `1` to `4294967295`, on a family that holds one | sets it, at creation or on the held entry | under rules (a) and (c) |

The record holds no check of its own; each driver raises, as for the record's other caller
errors. `add_static_route` names `tag` among the non-key fields it updates in place.

*Scope.* Rule (a). Of the 10 router and switch families that hold the tag, 7 hold it per next
hop only (4 router, 3 switch), 2 hold it at both levels (2 router) and 1 reads it per route only
(1 switch). On the 2 with both levels: a tag held on the next hop alone is that record's `tag`; a
tag held on the route alone is the `tag` of every record of the route; a record where both are
held raises. A write sets the level the entry holds; on an entry holding none it sets the next
hop's own tag where the next hop's form has one, otherwise the route's, under the sibling
refusal. Whether a route-level tag applies to a next hop whose form can carry its own and holds
none is a device check; until it is made, the read raises over such a record.

*Parents.* Rule (b). 1 of 8 router families can hold a default tag for every static route of an
instance; its driver does not read that statement today. From this change it reads it and raises
over the affected entries.

*Docstring sentences.*

- `StaticRoute`, a new paragraph after `distance`: "``tag`` is the numeric route tag configured
  for this next hop, the value routing policy and redistribution match on, ``1`` to
  ``4294967295``. ``None`` means the entry carries none: none is configured, or the family's
  entry holds no tag; it never means that the tag was not read. A read never reports ``0``: a
  family whose form states ``0`` for no tag reads ``None``. ``0`` or a value outside the range
  is malformed (``ValueError``) on every family. A write of ``None`` removes a held tag. A family
  whose entry holds no tag refuses any other value per value. It is not part of the key. Where a
  family holds the tag per route, every record of the route reads it; where a family can hold
  one per route and one per next hop, a record holding both is one the read cannot state."
- `add_static_route`: "(``name``, ``probe``, ``distance``)" becomes "(``name``, ``probe``,
  ``distance``, ``tag``, ``enabled``)"; "(a name, a distance)" becomes "(a name, a distance, a
  tag, the administrative state)".
- `list_static_routes`: the examples "(a route tag, or the entry switched off while kept in the
  configuration, say)" become "(a second ranking beside the distance, or a liveness check bound
  to the route, say)". Added: "A numeric route tag and the entry's administrative state are
  reported (``StaticRoute.tag``, ``enabled``). A driver that does not yet state one of them
  raises over an entry that holds it, as does every driver over an entry that takes its tag or
  its state from a setting held above the route, the error naming that setting."
- `remove_static_route`: no sentence changes. Its refusal "while the entry holds a setting the
  record does not report" no longer applies to a tag the record reports.

**Mechanism**: defaulted field

Rung 3. No lower rung fits. *Driver-only*: a driver cannot report a tag the record has no field
for, and leaving the tag out or carrying it across unreported is what the 2026-12-15 decision
ended. *Reuse*: no field or member states it (Need). No higher rung is needed: `StaticRoutes`
owns the concern and gains no member; a white-box method is for a setting particular to one
product, and this one is held on 6 of 8.

It breaks no released caller: the record is keyword-only and the field has a default, so every
0.14.0 construction stays valid and builds a record that states "no tag". It breaks no released
driver: no released driver implements the 0.14.0 record, which P2 of reversible writes broke
with no period, so every driver of the record is written for 0.14.0. What the proposal asks of a
driver that does not write tags is the sentence under "Rules for both fields": refuse a
non-`None` tag per value, and keep raising over a held one. The second half is the 0.14.0 rule
already. The first half is an obligation: a driver that ignored the field would accept a value
it cannot make read back. By the precedent of `StaticRoute.vrf` and `probe`, it is the migration
line of the *Added* row, not a row under *Breaking for driver authors*: no protocol member is
added and nothing a driver must define changes ("Release and migration").

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`
(`StaticRoute`), the three docstrings of `testprotocols.static_routes`; a dated delta in
`docs/architecture/static-routes-protocol-design.md`; a manifest row and the `GAPS.md` changes
("Release and migration").

*Core threshold* (every trigger family and 5 of 8 router families): the tag is held on 6 of 8
and on 3 of 3 trigger families. Core.

**Affected**: `StaticRoute`, the record of `StaticRoutes`, composed by the managed router (8
families), the SD-WAN appliance (5) and the managed switch (7, of which 6 implement it).
`testoperations` holds no operation over static routes. Consumers: none changes; on the router
set, a list read that raised over a tagged entry now returns it.

Router drivers (8, full): 6 read and write the tag; 2 read `None` and refuse a tag per value, a
documented unsupported case (their cited tables hold no such field). Of the 6:

- 4 hold the tag on the entry's one line and change it by removing the line and adding it again
  (rule (c)); the other 2 set and delete it in place under one commit.
- The range: 4 state `1` to `4294967295` (2 of them with `0` as the stated default, so `0`
  cannot be written; 1 through its data model, its manual stating no range); 2 state none.
- 2 carry the tag in the removal form (Device checks 3).
- 2 hold it at two levels; 1 can hold a default above the route.

Switch and appliance drivers: the uniform minimum ("Reference-driver scope").

**Neutrality evidence**: the router list, then the shared families. "—" means the family holds
no numeric route tag.

| Family | Form and level | Range, default | Meaning as its documentation states it | Source |
| --- | --- | --- | --- | --- |
| IOS-XE | `[tag tag]` on the `ip route` line, one line per next hop; the `no ip route` syntax carries it too | none stated | "Tag value that can be used as a 'match' value for controlling redistribution via route maps" | IP Routing: Protocol-Independent Command Reference [IOS XE 17], `ip route` |
| Comware 7 | `[tag t]` on the `ip route-static` line; the `undo` form carries no tag | "1 to 4294967295. The default is 0" | "Tags of routes are used for route control in routing policies" | 02-Static routing commands, `ip route-static` |
| VRP | `[preference p \| tag t]*` on the `ip route-static` line; the `undo` form takes the same words | "1 to 4294967295. The default value is 0" | used to "classify static routes to implement different routing policies" | Command Reference (Issue 15) §10.1.4 |
| OneOS6 | `[tag <tag>]` on the `ip route` line | none in the manual; `uint32`, `<1-4294967295>`, no default in the family's YANG module for static routes, read from a device of the operating system | "Tag value" | Data Book Ed. 17.1, `ip route` (pp. 1328–1329); YANG module `oneos-staticroute` |
| Junos OS | `tag` under `route <prefix>` and `tag` under `qualified-next-hop`: two levels; also `tag2` and a `type` qualifier (not mapped); `defaults` under `static` can hold a tag for every route | none stated, no default stated | "Adds metadata to static routes to identify and control them with routing policy and during redistribution" | CLI Reference, `static (Routing Options)`, `qualified-next-hop (Static Routes)` |
| SR OS | `tag` on the route and `tag` on each `next-hop`, `interface`, `indirect` and `blackhole` entry: two levels; also `backup-tag` (not mapped) | "1 to 4294967295", no default printed | "Static route tag" | MD-CLI Command Reference 24.10.R1 |
| FortiOS | — (`config router static` has no tag field) | — | — | FortiOS 7.2.0 CLI Reference, `config router static` |
| RouterOS | — (`/ip/route` has no route-tag property) | — | — | RouterOS Manual 7.26, IP Routing |
| Arista EOS (switch) | `[tag t]` on the `ip route` line; the removal form carries no tag | "0 to 4294967295"; "The default tag value on static routes is 0" | "Route maps use tags to filter routes" | EOS User Manual 4.37.0F (the same operating system on another release) |
| Aruba AOS-CX (switch) | `tag` on each `Static_Nexthop` | 1 to 4294967295, no default | "Route tag to be used to filter routes and apply administrative policies, such as redistribution with route maps" | AOS-CX REST API 10.15, `Static_Nexthop` |
| Catalyst 9300 IOS-XE (switch) | as IOS-XE | none stated | as IOS-XE | the IOS-XE reference above (the same operating system on another platform) |
| Junos OS on EX (switch) | as Junos OS; its driver lists no route with a `qualified-next-hop`, so it reads the route level only | none stated | as Junos OS | as Junos OS |
| FortiSwitch (switch) | — | — | — | FortiSwitchOS 7.6.7 CLI Reference, `config router static` |
| Meraki MS (switch) | — | — | — | Dashboard API v1 (OpenAPI specification 1.77.0) |
| Catalyst SD-WAN (appliance) | not established: the next hop's schema is on no cited page | — | — | — |
| FortiGate (appliance) | — | — | — | FortiOS 7.2.0 CLI Reference |
| Meraki MX (appliance) | — | — | — | Dashboard API v1 (OpenAPI specification 1.77.0) |
| Prisma SD-WAN (appliance) | `tags`, a list of strings on the route object: labels, not a numeric tag (not mapped; keeps raising) | — | — | the published API schema, `StaticRouteV2N3` |
| VeloCloud (appliance) | — | — | — | the published API schema |

Every family that holds a numeric tag describes it as the value policy matches on. Wherever a
range is stated its upper bound is 4294967295; `0` is the "no tag" default on Comware 7, VRP and
Arista EOS and outside the range on Aruba AOS-CX, SR OS and OneOS6, so `None` for "no tag" and a
range from `1` hold on all of them.

### P2 — model `StaticRoute`: the entry's administrative state

**Item**: `P2`, model (`StaticRoute`, in `testprotocols.models.sdwan_appliance`).

**Need**: on some families an entry can be switched off and kept in the configuration: it is
held, and the device does not use it. The record cannot state that, so today such an entry makes
`list_static_routes` raise, and its key can be neither written nor removed. The state is held on
4 of 8 router families, 2 of 6 switch families and 2 of 5 appliance families (on 1 more
appliance family it is not established, as in P1). Reporting such an entry without the state
would state a route the device does not use; leaving it out would hide what the device holds. A
test cannot switch a route off for a failover step and back on, which those families do in place
with no window.

*What was checked.* `StaticRoute.probe` states a withdrawal the device decides, not the
operator. `RoutingRead` shows whether a route is installed, not why. The contract already states
an object's administrative state as `enabled: bool = True` on `RoutedInterface`, `SwitchPort`,
`NatRule`, `PortMapping` and `HostBlock`.

**Proposed design**: `enabled: bool = True`, after `tag` (the record under P1).

*Meaning.* `enabled` is the entry's administrative state as configured. `False` means exactly
one thing: the device holds the entry in its configuration switched off by its own setting.
`True` otherwise, on every family. On a family whose entry has no such setting, `True` is a true
statement: an entry that is held is in effect as far as its configuration goes. The field states
configuration; whether the route is installed is read through `RoutingRead`.

*Not mapped to it.* These are other things, and none reads as `enabled=False`:

- an entry that is not in use because its next hop or its interface is down: operational state,
  read through `RoutingRead`; the entry reads `enabled=True`;
- an entry withdrawn by a probe: `StaticRoute.probe`;
- a setting that keeps the entry when its interface goes down, one that holds the entry back
  from the forwarding table, or a passive or active option: settings of their own, which stay
  outside the record and keep raising where held (rule (d)).

*Writes.* `enabled=False` creates the entry switched off, or switches a held entry off;
`enabled=True` creates it in effect, or switches a held entry on. A family that cannot switch an
entry off refuses `False` per value (`NotSupportedError`), before anything is sent. Writing back
what was read sends nothing. On the 4 router families that hold the state, the switch is one
in-place change, so rule (c) does not arise for it. A switched-off entry is removed by its key
like any other.

*Scope.* Rule (a). On 2 of the 4 router families the setting is on the entry of one next hop. On
1 it is on an entry that may hold several next hops (Device checks 6): every record of the entry
reads the same value, and a write that would make them differ is refused. On 1 the switch is the
family's general mechanism for any configuration statement: held on the route it is every
record's `enabled=False`, held on a next-hop statement of its own it is that record's, and a
record whose route and whose own statement are both switched off raises, as for the tag. On that
family a next hop that is a member of a list is switched off only with its route.

*Parents.* Rule (b). On that last family the same mechanism can switch off a block above the
route. The read raises over the entries below it naming the block, and over an entry holding a
switched-off statement of another kind.

*Docstring sentences.*

- `StaticRoute`, a new paragraph after `tag`: "``enabled`` is the entry's administrative state.
  ``False`` means the device holds the entry in its configuration switched off; ``True``
  otherwise, also on a family whose entry has no such setting. It is not whether the route is
  installed (``RoutingRead``): an entry whose next hop or interface is down, or which a probe
  withdrew, reads ``True``. A family that cannot switch an entry off refuses ``False`` per
  value. Where a family holds the state per route, every record of the route reads it."
- `add_static_route` and `list_static_routes`: as written in P1.

**Mechanism**: defaulted field

Rung 3, for the reasons of P1: a driver alone cannot report the state, no field or member states
it, and `StaticRoutes` gains no member. The form is the one the contract uses for an
administrative state everywhere else, so no enum and no new member are needed. It breaks no
released caller (keyword-only, defaulted to the state every existing construction means) and no
released driver (as P1). The obligation on a driver that does not write the state: refuse
`enabled=False` per value, and keep raising over an entry held switched off. It is the migration
line of the *Added* row.

**Placement**: promote (maintainer change) — as P1.

*Core threshold.* The switched-off state is held on 4 of 8 router families and on 0 of 3 trigger
families: below the threshold. The field is still read truthfully on 8 of 8, `True` being a
fixed value on the 4 without the setting, which is what question 12 ("One meaning") asks of a
field that makes an existing read unambiguous. The value `False` is a documented per-value
unsupported case on the 4 that cannot hold it; none becomes a tier.

**Affected**: as P1. Router drivers (8, full): 4 read and write the state; 4 read `True` and
refuse `False` per value, a documented unsupported case (their command references hold no
switch for an entry). Of the 4: the default of the state is stated on 3 and not on 1 (Device
checks 5). The removal refusals those 4 drivers hold today for a switched-off entry are lifted.
Consumers: none changes; on those 4 families a list read that raised over a switched-off entry
now returns it.

*One new raise.* On the 1 of the 4 whose reference prints no default for the state, the read
raises, until device check 5 is made, over every entry that prints no state, and a write of such
an entry's key is refused per value. That family's reference driver reports such an entry today.
The raise is visible to a test: on that family the list read fails while the device holds an
entry that prints no state. No released consumer meets it, since the family's driver of the
member is new in 0.14.0, but a test written against `main` does. An entry the driver wrote prints
its state, since every write sends it. Device check 5 lifts the raise, and so does a cited page
of the family's documentation that states the default of this setting (Device checks 5).

**Neutrality evidence**: "—" means the family has no switch for an entry.

| Family | Form | Default | Level | Not mapped | Source |
| --- | --- | --- | --- | --- | --- |
| IOS-XE | — | — | — | `permanent` | IP Routing: Protocol-Independent Command Reference [IOS XE 17], `ip route` |
| Comware 7 | — | — | — | `permanent`; `no-install` ("Disables static route deployment to the FIB") | 02-Static routing commands |
| VRP | — | — | — | `permanent` | Command Reference (Issue 15) §10.1.4 |
| OneOS6 | — | — | — | `permanent` | Data Book Ed. 17.1, `ip route` (pp. 1328–1329) |
| Junos OS | `deactivate` / `activate` of a statement; the statement is kept, marked `inactive:`, and ignored at commit | active | the route, a `qualified-next-hop` statement, a statement above the route (`static`, `routing-options`, the instance), or any other statement below it | `no-install`; `active` / `passive` | CLI User Guide, "Deactivate and Reactivate Statements" |
| SR OS | `admin-state {enable \| disable}` on each `next-hop`, `interface`, `indirect` and `blackhole` entry; none on the route | not printed ("Options enable, disable") | one next hop | — | MD-CLI Command Reference 24.10.R1 |
| FortiOS | `set status {enable \| disable}`, "Enable/disable this static route" | `enable` | one entry, one next hop | `link-monitor-exempt` | FortiOS 7.2.0 CLI Reference, `config router static` |
| RouterOS | `disabled=yes`; the entry is kept and flagged `X`; `enable` and `disable` toggle it | `no` | one entry | the read-only `inactive` flag | RouterOS Manual 7.26, IP Routing |
| FortiSwitch (switch) | `set status {enable \| disable}` | `enable` | one entry | — | FortiSwitchOS 7.6.7 CLI Reference, `config router static` |
| Junos OS on EX (switch) | as Junos OS | active | as Junos OS | — | as Junos OS |
| Arista EOS, Aruba AOS-CX, Catalyst 9300 IOS-XE, Meraki MS (switch) | — | — | — | — | the sources of P1 |
| FortiGate (appliance) | `status {enable \| disable}` | `enable` | one entry | — | FortiOS 7.2.0 CLI Reference |
| Meraki MX (appliance) | `enabled`, a boolean: "Whether the route is enabled or not" | not stated | one route object, one record | — | Dashboard API v1 (OpenAPI specification 1.77.0) |
| Catalyst SD-WAN (appliance) | not established | — | — | — | — |
| Prisma SD-WAN, VeloCloud (appliance) | — | — | — | — | the sources of P1 |

On every family with the switch, the entry stays in the configuration and the operator's own
setting takes it out of use: one meaning.

## Reference-driver scope

*Router families (8).* Both fields in full, with the rules above, before the `feat:` PR merges.

*Switch families (6) and appliance families (5): the uniform minimum for 0.14.0.* A write of a
non-`None` tag or of `enabled=False` is refused per value, also on the families that hold the
setting (4 and 2 of the switch set; 2 appliance families for the state). A held tag or a
switched-off entry keeps raising on the read, and its key keeps being refused, as today. On the
1 switch family that can hold a default tag above the route and does not read it today, the
driver reads it and raises (rule (b)): that is part of the minimum, since `tag=None` is a
statement from this change on. Each set implements the fields in its own pass after 0.14.0; the
`GAPS.md` entry below records it.

This is how question 7's corpus condition is read here: every reference driver implements the
record with both fields; on the shared families the implementation is the refusal and the raise,
which report nothing false.

## Release and migration

- **Before 0.14.0**, in a `feat:` PR citing P1 and P2, after the reversible-writes change.
- **Consumer impact.** A construction without the fields states "no tag, enabled", and no call
  an existing caller makes changes its meaning. On the router set, `list_static_routes` returns
  entries it raised over; `add_static_route` and `remove_static_route` accept keys they refused.
  There is one new raise: on the 1 router family whose reference prints no default for the
  administrative state, `list_static_routes` raises over every entry that prints no state, and
  a write of such a key is refused, until device check 5 is made or a cited page states the
  default (P2, *Affected*). That family's driver of the member is new in 0.14.0, so no released
  consumer meets it; a test written against `main` on that family does.
- **Changelog rows due at implementation**, under `[Unreleased]`, `testprotocols`:
  - *Added*: **fields** `testprotocols.models:StaticRoute.tag` (`int | None = None`) and
    `enabled` (`bool = True`), keyword-only, after `distance`, with the meanings above.
    Migration: a driver that does not implement a field refuses a non-default value per value
    (`NotSupportedError`) and keeps raising over an entry that holds the setting; none may
    ignore it.
  - *Changed*: **docstrings** `testprotocols.static_routes:StaticRoutes.add_static_route` and
    `list_static_routes`: the non-key fields; a held tag or a switched-off entry is reported
    where the driver states it, and a setting held above the route raises. The row states the
    one new raise: on the 1 router family whose reference prints no default for the
    administrative state, the read raises over an entry that prints no state, until the default
    is established (device check 5).
  - No *Breaking for driver authors* row, no *Deprecated* row, no *Consumer action* row, no
    `DEPRECATIONS.md` row.
- **Manifest** (`docs/architecture/managed-router-protocol-design.md`, "12. Landing manifest").
  Record-field additions have rows there (the two defaulted fields of `InterfaceDhcpConfig`; the
  `StaticRoute` row of reversible writes P2). Two rows are due, with the next free ids, written
  by the `feat:` PR:

  | Change | Symbol | Mechanism | Placement | Breaking |
  | --- | --- | --- | --- | --- |
  | new field | `testprotocols.models:StaticRoute.tag` (`int \| None = None`) | defaulted field | core (6 of 8 router families; 3 of 3 trigger families) | no |
  | new field | `testprotocols.models:StaticRoute.enabled` (`bool = True`) | defaulted field | read on 8 of 8; `False` a documented per-value unsupported case (4 of 8 router families; 0 of 3 trigger families) | no |

- **`GAPS.md`**, written by the `feat:` PR.
  - The 2026-12-15 entry gets a dated update: the base fields are done for the router set by
    this proposal; "a numeric route tag" and "an entry switched off" leave its router list, and
    stay in its switch and appliance lists with a pointer to the entry below. Its design note is
    met with one difference: the administrative state is `enabled: bool = True`, not an optional
    field, since "enabled" is a true statement on a family without the setting. The update
    also records the one new raise: on the 1 router family whose reference prints no default
    for the administrative state, the list read raises over every entry that prints no state and
    a write of its key is refused, until device check 5 of this proposal is made or a cited page
    of the family's documentation states the default; then an entry at the default reads the
    value the default gives.
  - A new entry:

    > **2026-12-17 — `StaticRoute.tag` and `enabled`: the switch and appliance families
    > [priority: medium]**
    >
    > **Signal:** the two base fields are implemented in full on the 8 router families. On the 6
    > routing-switch families that implement `StaticRoutes` and the 5 appliance families, a
    > write of a tag or of `enabled=False` is refused per value, and a held numeric tag (4
    > switch families) or switched-off entry (2 switch, 2 appliance families) makes
    > `list_static_routes` raise naming the entry and the setting, as before the fields existed.
    > On the 2 router families that hold no numeric tag and the 4 that hold no switch for an
    > entry, the refusal is a documented unsupported case and stays.
    > **Trigger to act:** the switch pass and the appliance pass after 0.14.0, or a test on a
    > switch or appliance that holds a tagged or switched-off route.
    > **Out of scope right now because:** the refusal and the raise report nothing false, and
    > the passes need facts no cited page gives yet (an update of a held next-hop object's tag
    > on 1 switch family; the default of the state on 1 appliance family; the next hop's schema
    > on 1 appliance family).
    > **Design notes (when picked up):** no contract change: each driver implements the fields
    > under the rules of the proposal. String labels on a route (1 appliance family) are not
    > the numeric tag and go to that family's white-box extension. Reporting the effective
    > value of a setting held above the route is a driver change on the families that have one.
    > **Cross-references:** `models/sdwan_appliance.py` (`StaticRoute`), `static_routes.py`;
    > the 2026-12-15 `StaticRoute` entry (this file);
    > `docs/proposals/2026-12-17-static-route-base-fields.md`.

- **Design document.** A dated delta in `docs/architecture/static-routes-protocol-design.md`,
  after the 2026-12-13 delta. No `SPLITS.md` or `LEVELS.md` entry: no member moves and no
  extension is added. Beside the two fields and their rules, the delta says three things, one
  sentence each (notes N1 to N3 of the round-1 review):
  - On the 1 router family that holds defaults for its static routes above the route, a
    preference held there is reported as the `distance` of each next hop that holds none of its
    own, the effective-value form, while a tag held there, or a switched-off block, makes the
    read raise: the difference is deliberate, the first being the reading that family's driver
    already has and the second the conservative form of rule (b) until its effective value is
    reported.
  - On the 2 router families that hold a tag per route and per next hop, a route-level tag held
    alone is read as each record's `tag`, while a held per-route preference always raises
    (`StaticRoute.distance`): `distance` is defined as the setting configured on the entry, and
    there the driver would have to choose between two rankings that both take part in route
    selection; `tag` is defined as what applies to the next hop, and where one level alone holds
    a tag there is nothing to choose, the unclear case raising until device check 2.
  - A defaulted field whose non-default value falls below the core threshold is placed as "read
    on every family, the value a documented per-value refusal where the family cannot hold it",
    not as a tier, since a field of a core record cannot be a tier and the default is a true
    statement on the families without the setting (`enabled`: read on 8 of 8, `False` on 4).
- **Tests in this repository**, in the `feat:` PR:
  - `test_sdwan_appliance_models.py`: the field order of `StaticRoute` ends `distance`, `tag`,
    `enabled`; the defaults are `None` and `True`; a record built without them equals one built
    with the defaults; a record built with `tag=100, enabled=False` holds them; both are
    keyword-only.
  - `test_released_records.py`: the 0.13.0 positional construction still fails loudly.
  - Docstring pins, beside the pins of reversible writes P2: the `tag` and `enabled` paragraphs
    of `StaticRoute` (the range, "never reports ``0``", "not part of the key", "``True``
    otherwise"); the non-key field list of `add_static_route`; the new sentences of
    `list_static_routes`, and that its old example "(a route tag, or the entry switched off"
    is gone.
  - Both outcomes per field are tested where they occur, in the reference drivers: a held tag
    read and written, `0` and an out-of-range value as `ValueError`, a tag refused on a family
    without one; a switched-off entry read, switched on and removed, `False` refused on a family
    without the switch; the sibling refusal; the parent raise.

## Reviewer questions

0. **Neutrality.** Vendor and tool names appear only in the two Neutrality evidence blocks; the
   use case is a neutral id; counts are per family set; the example values are in the
   documentation ranges.
1. **Recorded decisions.** It carries out the 2026-12-15 `GAPS.md` entry's design note and
   reopens nothing. It follows reversible writes P2 for the record, the key and the sibling
   refusal, and "Read and write reach", "Reads back" and "Ambiguous object" as written. One
   stated difference from the design note: `enabled` is a `bool` with default `True`, the
   contract's form for an administrative state. `testprotocols` gains no check and no runtime
   code (rule C1 of the precise-types design).
2. **Vendor and tool neutrality.** Each item grades the 8 router families and the shared switch
   and appliance families.
3. **Placement ladder.** Rung 3 for both, with the reason no lower rung fits and why no member
   is needed.
4. **Correct home.** `testprotocols`: a field of a contract record. No `testoperations` change.
5. **Overlap with capability protocols.** None: no member, no sibling. `RoutedInterface.enabled`
   is the same form for another object.
6. **Overlap with operations.** None; no operation covers static routes.
7. **One consumer, and why now.** Maintainer-originated. The substitute for a second consumer is
   the neutrality evidence across the reviewed lists. Now, because 0.14.0 is the first release
   of the record per next hop, and without the fields its list read fails on any router that
   holds a tagged or switched-off route. Corpus impact: `tag` 6 of 8 router families and 3 of 3
   trigger families, core; `enabled=False` 4 of 8 and 0 of 3, a documented per-value unsupported
   case, the field read on 8 of 8. Shared families: "Reference-driver scope".
8. **Every write verifiable.** `list_static_routes` is the paired read of both fields. The
   normalisation is stated: a `0` the device holds for "no tag" reads `None`, and `0` is never
   written. The multi-step case (rule (c)) has the failure outcome `add_static_route` states.
9. **Precise types.** `int | None` and `bool`; an absent tag is `None`, not `0`. The tag is an
   open number, not a closed set.
10. **Proportionality.** Two fields, three docstrings, no enum, no member, no check in
    `testprotocols`. A tri-state for the administrative state was not taken: no family reports a
    third state for the setting, and the look-alikes are other settings.
11. **Method grain.** No member is added. *Atomic*: the tag update has a window on the 4 router
    families that replace the line, stated in a `lossy:` line; whether their forms replace a
    held line in place, which would avoid it, is Device checks 4. The state switch is one
    in-place change on all 4 families that hold it. *Orthogonal*: no other member writes either
    setting. *Covered*: the core threshold paragraphs. *Orchestration*: none.
12. **Unambiguous members.** *One meaning*: each field has one, and what looks alike is named
    and kept out. *Values carry their meaning*: `None` is "no tag", never "not read" and never
    `0`; `False` is "held switched off" and nothing else; `True` is "not switched off".
    *Identity*: neither is part of the key. *Omission*: not a list write. *Partial reads*: no
    entry is left out; what the record cannot state raises naming the entry and the setting,
    parents included. *One device list*: `StaticRoutes` is the only writer.

## Device checks

Each is made on the family's documentation or a device and recorded per family with its source
by the reference driver; until it is made, the driver acts as stated.

1. **P1**: on the 2 router families whose cited page states no range, whether a tag of `0` is
   accepted and whether the device then holds a tag or none, and the upper bound. Until then a
   held `0` makes the read raise over the entry there, and a value in range is sent as given.
2. **P1**: on the 2 router families that hold a tag per route and per next hop, whether the
   route's tag applies to a next hop that can carry its own and holds none. Until then the read
   raises over such a record and the write onto it is refused.
3. **P1**: on the 2 router families whose removal form carries the tag, whether a removal form
   without the tag matches an entry that holds one. Until then the driver sends the removal with
   the held tag, as it does today with the held line.
4. **P1**: on the 4 router families that change a tag by removing the line and adding it again,
   whether entering the line of a held key with another tag replaces it in place. Until then the
   driver removes and adds, with the window in its `lossy:` line.
5. **P2**: on the 1 router family whose reference prints no default for the state, the default,
   and whether an entry at its default prints the setting. Until then the read raises over an
   entry that prints no state, and every write sends the state explicitly.
   That raise is new on that family (P2, *Affected*). A cited page of the family's
   documentation that states the default of this setting lifts it equally. A look for one on
   2026-12-17 did not settle it: the vendor's command reference for its classic command line
   gives a general default for its switch-off command, not specific enough to a static route's
   next hop to rely on, and the page of its model-driven reference could not be read.
6. **P2**: on the 1 router family whose entry may hold several next hops (device check 2 of the
   reversible-writes proposal), the effect of the switch on such an entry. Until then every
   record of the entry reads the entry's value, and a write that would make them differ is
   refused.
7. **P1, P2**: on the 1 router family with settings above the route, which parent statements can
   give a route a tag or switch it off. Until then the read raises while any statement of the
   parent blocks is held that the driver does not know to be neutral.
8. **For the passes after 0.14.0**: the same checks on the switch families that share a form
   with a router family (1, 3, 4 and 7); the update of a held next-hop object's tag on 1 switch
   family; the default of the state on 1 appliance family; whether 1 appliance family's next hop
   holds a tag or a state at all.

## Settled by the maintainer

Decisions of 2026-12-15 and 2026-12-17, stated above as design:

1. The base fields are the numeric route tag and the administrative state, as defaulted fields,
   before 0.14.0; everything else the 2026-12-15 entry lists stays out.
2. `tag: int | None = None`, `1` to `4294967295`; `0` is never read and never written; `None`
   removes; not part of the key.
3. `enabled: bool = True`; `False` only for an entry held switched off; operational inactivity,
   a probe's withdrawal and the settings that look alike are not mapped.
4. One value per record; per-route families read the same value on every record and refuse a
   write that would make them differ; an entry holding both levels raises.
5. A setting held above the route raises naming it; reporting the effective value is the later,
   driver-only way to lift that.
6. The 8 router families in full for 0.14.0; the switch and appliance families at the uniform
   minimum, with their own passes after it.

## Choices made by the author

Each is stated as design above; listed so that a reviewer can weigh it.

- On the 2 router families with a tag at two levels, a route-level tag held alone is read as
  each record's `tag`, and a write sets the level the entry holds (P1, *Scope*). The
  alternative is the rule of `distance`: the per-next-hop setting is the field and a held
  route-level one always raises.
- The same "both raises" rule is applied to the state on the family whose switch works at any
  level (P2, *Scope*).
- `enabled` is placed against the core threshold as a field read on 8 of 8 whose value `False`
  is a documented per-value unsupported case (P2, *Core threshold*). The alternative is to call
  the item below the threshold and keep it out, which would leave the raise.
- The driver obligation is a migration line of the *Added* row, by the precedent of
  `StaticRoute.vrf` and `probe`, not a *Breaking for driver authors* row.
- The uniform minimum includes reading a default tag held above the route on the 1 switch
  family that has one (Reference-driver scope). The alternative is a `lossy:` line until the
  switch pass, which would let `tag=None` be read there for a route that has a tag.
- Until device checks 1 and 5 are made, the driver raises (a held `0`; an entry that prints no
  state) where it could read `None` and `True` by inference.
- The range check is each driver's, not the record's.
- Two manifest rows, since the placements differ.

## Out of scope

- The other settings of the 2026-12-15 entry (rule (d)); the product-specific ones go to a
  white-box method after 0.14.0.
- A second tag, a tag's type qualifier and a backup tag on the 2 router families that hold them:
  they keep raising.
- String labels on a route (1 appliance family).
- The effective value of a setting held above the route (rule (b)).
- The switch and appliance implementations (the `GAPS.md` entry above).

## Round 2 — response to conditions

The review of round 1 (2026-12-17) accepted both items with conditions C1 to C3 and notes N1 to
N3. Each is answered in this revision, in place; the author took the first option of C2. The
revision adds no design.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1, P2) | The `GAPS.md` entry text reads "the 2 router families that hold no numeric tag and the 4 that hold no switch for an entry", as P1 *Affected* counts them. | "Release and migration", `GAPS.md`, the new entry's *Signal* |
| C2 (P2) | The first option: the new raise is stated. On the 1 router family whose reference prints no default for the state, the list read raises over every entry that prints no state, and a write of its key is refused, where that family's reference driver reports such an entry today. Device check 5 is the way out; a cited page of the family's documentation that states the default lifts it equally. "Consumer impact" no longer reads "none". | P2 *Affected* (*One new raise*); "Release and migration", *Consumer impact*, the *Changed* changelog row and the dated `GAPS.md` update; Device checks 5 |
| C3 (P1, P2) | Acknowledged: it binds the `feat:` PR. Before that PR merges, the 8 managed-router reference drivers implement both fields under rules (a) to (c) with the device checks' interim behaviour, and every switch and appliance reference driver that implements `StaticRoutes` implements the uniform minimum, the 1 switch family's read of a default tag held above the route included, each in the plugin driver shape and acknowledging every call. Nothing further in this file. | "Reference-driver scope"; Outcome |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P1, P2) | The design delta says that on the family with defaults above the route `distance` takes the parent's value while `tag` and `enabled` raise, and that the difference is deliberate. | "Release and migration", *Design document* |
| N2 (P1) | The design delta gives the reason `tag` and `distance` differ on the 2 families with two levels. | "Release and migration", *Design document* |
| N3 (P2) | The design delta states the placement of a defaulted field whose non-default value is below the core threshold. | "Release and migration", *Design document* |

## Outcome

Decided by the maintainer on 2026-12-17, after the round-1 review. Both items are accepted with
the conditions their rows bind on the `feat:` PR.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-17 | C3 (the reference drivers: 8 router families in full, the switch and appliance families at the uniform minimum, in the plugin driver shape, acknowledging every call); C1 (the `GAPS.md` entry with the corrected count); the manifest row; the design delta's sentences for N1 and N2; device checks 1 to 4 and 7 |
| P2 | accepted with conditions | 2026-12-17 | C3 (as P1); C2 (the new raise stated in the *Changed* changelog row and the dated `GAPS.md` update); the manifest row; the design delta's sentences for N1 and N3; device checks 5 to 7 |

---

## Review response (testprotocols review team, 2026-12-17)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | A sound rung-3 field at the core threshold (6 of 8 router families, 3 of 3 trigger families). The `GAPS.md` text it drafts miscounts the families without a tag (C1). Corpus condition (C3). |
| P2 | accept with conditions | yes | A sound rung-3 field in the contract's existing administrative-state form, read truthfully on 8 of 8. The interim raise on one router family is a new consumer-visible raise that the release text calls "none" (C2). Corpus condition (C3). |

Reference corpus: `main` at commit 66acbf9595692078b8035bd0e8f8d25306b5e0d0. The diff is one added file under `docs/proposals/`, which matches `KIND=proposal`. The contract surface is unchanged, as a proposal's should be.

### 0. Neutrality
Met. Vendor and product names appear only in the two Neutrality evidence tables and the closing paragraph of each. The use case is a neutral id (`static-route-base-fields`, maintainer-originated). No organisation, site, host, address, person or ticket identifier appears.

### 1. Recorded decisions
Met for both items. The proposal carries out the trigger of the 2026-12-15 `GAPS.md` entry ("for the base fields, a proposal of its own before 0.14.0"). It follows the record per next hop, the key `(vrf, destination_cidr, gateway, interface)` and the sibling refusal from reversible writes P2, which are already on `main` (`StaticRoute`, `StaticRoutes.add_static_route`). It departs from the entry's design note in one place: that note asked for "each an optional field … `None` where the family holds no such setting", and P2 uses `enabled: bool = True` instead. The departure is stated and argued (`True` is a true statement where an entry has no switch), it matches the contract's form on `RoutedInterface`, `SwitchPort`, `NatRule`, `PortMapping` and `HostBlock`, and the `feat:` PR records it in a dated update of the entry. It reopens nothing ratified: a design note in a `GAPS.md` entry is not a decision of `docs/architecture/`.

### 2. Vendor and tool neutrality
The managed-router design records the reviewed list ("Reviewed-family list": 8 families, 3 trigger families), and the proposal uses it. It also grades the 6 switch families that implement `StaticRoutes` and the 5 appliance families from their own designs. I checked the counts against the reference corpus and they hold:
- the tag: 6 of 8 router families (all 3 trigger families), 4 of 6 switch families, 0 of 5 appliance families (1 not established);
- the switched-off state: 4 of 8 router families (no trigger family), 2 of 6 switch families, 2 of 5 appliance families.

The per-level breakdown in P1 *Scope* (7 per next hop, 2 at both levels, 1 per route only) also matches.

### 3. Placement ladder walked
Met for both items: rung 3, a defaulted field. Rung 1 fails, because the record has no field, so a driver can only raise or report an incomplete entry, and the 2026-12-15 decision ended the second option. Rung 2 fails too: no member reports either fact. `RouteEntry` holds no tag, `RoutingRead` shows installation rather than configuration, and `StaticRoute.probe` is a device-decided withdrawal. Rung 4 is for product-specific settings, and the tag is held on 6 of 8. The record is keyword-only and the defaults state what every existing construction means, so no released caller or driver breaks. The driver obligation (refuse per value, keep raising) belongs in the migration line of the *Added* row, as `vrf` and `probe` did.

### 4. Correct home
`testprotocols`, as fields of a contract record. No logic enters, and no `testoperations` change is proposed or needed.

### 5. Overlap with capability protocols
None. No other capability writes static routes. `RoutedInterface.enabled` uses the same form for another object and does not overlap.

### 6. Overlap with operations
None. No `testoperations` operation covers static routes (index).

### 7. One consumer, and why now
- **Substitute accepted:** neutrality evidence across the reviewed lists (capability-protocol record field).
- **Why now:** 0.14.0 is the first release of the record per next hop. Without the fields, the list read raises on any router holding a tagged or switched-off entry, so a test can neither read nor restore its static routes.
- **Corpus impact, P1:** `managed_router`, 6 of 8 families and every trigger family, so core.
- **Corpus impact, P2:** below the threshold for the value `False` (4 of 8, 0 of 3 trigger families). A defaulted field cannot be a tier, though. The field is read truthfully on 8 of 8, and `False` is a per-value refusal on the other 4, which is how the record already treats `vrf`, `probe` and `name` on families without them. I accept that placement.
- **Shared families:** the uniform minimum (per-value refusal, the existing raise, and the one switch family's parent tag read) follows the precedent of reversible writes P2, whose switch and appliance work was also listed for each archetype's pass. A `GAPS.md` entry records it. It reports nothing false.

### 8. Every write verifiable
Met with conditions (C2). `add_static_route` writes both fields, and `list_static_routes` is the paired read and returns both. The normalisation is stated: a device `0` that means "no tag" reads `None`, and `0` is never written. The multi-step case (rule (c): the 4 single-line router families change a tag by removing the line and adding it again) states the failure outcome `add_static_route` already gives, plus a `lossy:` line with its source. That matches how those drivers already update a name or a distance. The state switch is one in-place change on every router family that holds it. `remove_static_route` gains no text; its existing refusal no longer catches a held tag or state that the record now reports.

For device check 5, I could not verify the default of the per-next-hop `admin-state` on the family whose reference prints none: Nokia's published reference was unreachable from the runner (HTTP 404, then connection refused). The proposal's interim raise is the safe behaviour while the default is unknown. Its consumer impact is unstated, though (C2).

### 9. Precise types
Met. `tag: int | None`, with the range `1` to `4294967295` in the docstring. The tag is an open number, so an enum would be wrong. `enabled: bool`. No `Any`, `object`, free-form closed set or empty-string sentinel. An absent tag is `None`, with its meaning stated.

### 10. Proportionality
`yes` for both items: proportionate, with no enum, no member, and no check or runtime code in `testprotocols` (C1, C5; the range check is each driver's). The proposal considered a tri-state administrative state and rejected it, rightly: no reviewed family reports a third configured state, and the look-alikes (`permanent`, `no-install`, `active`/`passive`, RouterOS's `inactive` flag) are other settings that keep raising.

### 11. Method grain
- **Atomic:** neither item adds a member. The tag update on the 4 single-line families has a window, recorded in a `lossy:` line. Device check 4 asks whether re-entering the line replaces it in place; until then the existing remove-and-add practice stands, so no condition. The state switch has no window.
- **Orthogonal:** no other member of the composing archetypes writes either setting.
- **Covered:** see question 7.
- **Orchestration:** none.

No finding.

### 12. Unambiguous members
- **(a) Nothing values.** `tag=None` means the entry carries no tag: none is configured, or the family's entry has no tag field. That is the same single meaning `name` and `distance` already state, and "not read" is excluded. A family's `0` default maps to `None`, and a held `0` on a family with no stated range raises until device check 1. `enabled=True` means "not switched off by its own setting", including on families without the switch. `False` means only "held switched off". Operational down, a probe's withdrawal and the look-alike settings are named and excluded. No two-situation value.
- **(b) Enums.** None.
- **(c) Defaults.** Both defaults state the device's neutral case. Neither is a choice between quantities.
- **(d) Identity.** The key is unchanged, and neither field joins it.
- **(e) Forms.** Per-route versus per-next-hop holding is handled by rule (a): one value per record, the sibling refusal, and a raise where both levels are held. The difference is in where the setting is held, not what it means, so it needs no second member. Settings held above the route raise naming the parent (rule (b)).
- **(f) Omission.** Not a list write.
- **(g) Partial reads.** No entry is left out. What the record cannot state raises naming the entry and the setting, parents included.
- **(h) One device list.** `StaticRoutes` is the only writer.

No finding.

### Conditions
- C1 (P1, P2): Correct the new `GAPS.md` entry the `feat:` PR will write ("Release and migration", *Signal*). It says "the 4 router families that hold no numeric tag", but the tag is held on 6 of 8 router families, so 2 hold none (P1 *Affected* says 2). Keep "the 4 that hold no switch for an entry".
- C2 (P2): Device check 5 makes the read raise over any entry on that router family that prints no state. Today that family's reference driver reports such an entry. The proposal still says the release has no consumer impact ("Consumer impact. None for an existing caller"; P2 *Affected*: a list read that raised "now returns it"). Choose one fix:
  - State the new raise in P2 *Affected*, in "Release and migration" (*Consumer impact* and the *Changed* changelog row), and in the dated `GAPS.md` update, with device check 5 as the way out.
  - Or make device check 5 before the `feat:` PR merges and drop the interim raise.
- C3 (P1, P2): Before the `feat:` PR merges, every managed-router reference driver (8 of 8) implements both fields under rules (a)–(c), with the device checks' interim behaviour as stated. Every switch and appliance reference driver that implements `StaticRoutes` implements the uniform minimum, including the one switch family's read of a default tag held above the route. Each implementation has the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

### Notes
- N1 (P1, P2): Rule (b) says its rules restate ones "already in force" and that reporting the effective value of a parent setting is a later driver change. On the router family with a static `defaults` block, though, the reference corpus already reports a preference held in that block as the `distance` of each next hop that holds none of its own, which is the effective-value form. The proposal makes a `tag` held in the same block raise. Both are allowed by rule (b) as written. The dated delta in `static-routes-protocol-design.md` should say that on that family `distance` takes the parent's value while `tag` and `enabled` raise, so the difference is not read as an accident.
- N2 (P1): The author's first choice reads a route-level tag held alone as every record's `tag`, while a held route-level preference always raises (`StaticRoute.distance`). I accept the choice. It reads only what applies, and the unclear case (a qualified next hop holding none under a route tag) raises until device check 2. The design delta should give the reason the two fields differ on those 2 families.
- N3 (P2): Placing a defaulted field below the core threshold as "read on 8 of 8, `False` a per-value refusal" rather than as a tier is worth one sentence in the design delta. It is the first time the argument is made explicitly for a record field, and later proposals will cite it.

*Note (2026-12-17), to device check 5 above:* its "until then" sentence also states the refusal
that P2 *Affected* (*One new raise*) and the dated `GAPS.md` update state, so that the check is
complete where a driver author reads it (note N1 of the status refresh comment of 2026-12-17 on
PR #126). It reads: "Until then the read raises over an entry that prints no state, a write of
such an entry's key is refused per value, and every write sends the state explicitly." No
design changes.

*Note (2026-12-17), to P1 Affected, its Neutrality evidence and device check 3 above:* a
re-read of the reference corpus's sources corrects two statements; the accepted text stands as
written. The range: on the 1 router family that P1 *Affected* counts "through its data model,
its manual stating no range" (the row of the Neutrality evidence whose range cell reads "none in
the manual"), the family's manual does state the range, `1` to `4294967295`; the data model
agrees. The count is unchanged: 4 router families state the range, 2 state none, and device
check 1 still concerns those 2. The removal form: the documented removal form carries the tag on
1 more router family, so on 3 router families, not 2 (P1 *Affected*, "2 carry the tag in the
removal form"; device check 3, "the 2 router families"). That family's driver already removes
with the held line whole, so its behaviour does not change; device check 3 is open there.

*Note (2026-12-17), to device checks 1 and 3 above:* a device check made on 2026-12-17 answers
device check 1 on 1 of the 2 router families it concerns and device check 3 on 1 of the 3 (the
note above), the same family for both. Device check 1: the device rejects a tag of `0` as invalid
input and accepts and prints an in-range tag as written, so on that family the lower bound is
`1`, a held `0` cannot exist, and the interim raise over a held `0` has nothing to raise over;
the upper bound was not observed and stays open there. Device check 3: a removal form without
the tag removes an entry that holds one, observed on one route kind only, an IPv4 route to the
null interface in the global table: a discard route, which the record cannot state. On every
route kind the driver writes, whether a removal without the tag removes an entry that holds
one was not observed; a device check of its own is open for those kinds. Until it is made, by
the maintainer's decision of 2026-12-17 on condition C1 of the review of PR #128, the driver
keeps the interim of device check 3 on those kinds and sends the removal with the held tag
(the family's command reference gives the tag as an option of the removal form).
On the other families of each check the check stays open, with the interim behaviour stated
above. The 1 routing-switch family
of the same operating system may cite these outcomes under the same-operating-system rule, with
a device check of its own left open for the pass after 0.14.0 (device check 8). No design
changes.
