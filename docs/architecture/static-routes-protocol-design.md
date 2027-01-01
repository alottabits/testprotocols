# Design: WAN-edge `StaticRoutes` capability

| Field   | Value                                                              |
| ------- | ------------------------------------------------------------------ |
| Status  | Implemented                                                        |
| Author  | rjvisser                                                           |
| Date    | 2026-06-12                                                         |
| Related | `packages/testprotocols/GAPS.md` (2026-06-12 static-route entry — resolved by this), `docs/architecture/sdwan-appliance-protocol-design.md`, `router.py` (read-only RIB surface), `models/wan_edge.py::RouteEntry`, `devices/sdwan.py` |

## Purpose

Add the static-route **write** surface missing from the WAN-edge contract.
Driving evidence: operator acceptance scope requires configuring a static
route on the appliance toward a downstream LAN router via the management API
and verifying traffic follows it. `Router` is deliberately read-only (since
the 2026-06-12 `WanLinkAdmin` split), so this lands as a **sibling
capability** composed on both WAN-edge archetypes.

This resolves the GAPS.md entry of 2026-06-12 ("Router static-route
configuration", priority high). The entry's trigger — a driver/testbed
implementing a static-routing acceptance case — has fired.

## Conventions

Dataclass models in `models/sdwan_appliance.py`, `runtime_checkable`
Protocols, parametrized conformance tests, grow-on-evidence for vendor
taxonomies, `mypy --strict` clean.

## Model (`models/sdwan_appliance.py`)

*The shape of 0.13.0; from 0.14.0 one record per next hop, removed by its key: the 2026-12-13 delta below.*

```python
@dataclass
class StaticRoute:
    """A testbed-owned static route.

    ``name`` is the per-entry CRUD handle (``remove_static_route(name)``).
    Products whose API keys routes by sequence number or opaque id carry the
    name in their description/comment field or a driver-side mapping — a
    driver concern, not a contract one. ``next_hop`` is a next-hop IP
    address; interface-bound next hops, metrics/administrative distance, and
    per-route advertise flags grow on evidence.
    """

    name: str
    destination_cidr: str
    next_hop: str
```

Decisions recorded:

- **New minimal dataclass, not `RouteEntry`.** The read model
  (`wan_edge.RouteEntry`: destination/gateway/interface/metric) has no
  `name` and carries operational fields that are wrong as write inputs.
  Reads of the operational table stay `Router.get_routing_table() ->
  list[RouteEntry]`.
- **Per-entry CRUD, not list-replace** — all five reviewed appliance
  families store static routes as individual objects.

## Protocol (`static_routes.py`)

*The shape of 0.13.0; from 0.14.0 one record per next hop, removed by its key: the 2026-12-13 delta below.*

```python
@runtime_checkable
class StaticRoutes(Protocol):
    """Abstract contract for a WAN edge's testbed-managed static routes."""

    def add_static_route(self, route: StaticRoute) -> None:
        """Create the route, or update it in place if *route.name* exists.

        Idempotent by name — repeating a call converges to the same state.
        """

    def remove_static_route(self, name: str) -> None:
        """Remove the route named *name*.

        Raises KeyError if no route with that name exists.
        """

    def list_static_routes(self) -> list[StaticRoute]:
        """Return the configured static routes (config view, not the RIB)."""
```

**Deviation from the GAPS sketch, deliberate:** the sketch said "reads stay
on `get_routing_table`", but that is the *operational* RIB (no names).
Per-entry CRUD needs a configuration-view read for a test's round-trip
verification; `list_static_routes` provides it and is trivially available on
all five reviewed families. No overlap with `Router` (operational vs config
view).

Module docstring carries In scope (testbed-managed static-route CRUD +
configuration-view read) / Out of scope (RIB reads → `router`; dynamic
routing — BGP — deferred in `GAPS.md`; policy-based routing →
`sdwan_policy_manager`).

## Archetypes (`devices/sdwan.py`)

`static_routes: StaticRoutes` added to **both** `SdwanRouterDevice` (after
`wan_admin`) and `SdwanApplianceDevice` (after `routing`). Both device-type
gate tests extended. Conformance entry lands in
`tests/test_wan_edge_templates.py` beside `Router`/`WanLinkAdmin` (shared
WAN-edge surface).

## Cross-vendor concept check (public API references — 5/5)

| Intent | Meraki MX | Catalyst SD-WAN | FortiGate | Prisma SD-WAN | Arista (VeloCloud) |
|---|---|---|---|---|---|
| per-entry static-route CRUD | `staticRoutes` CRUD (name, subnet, gatewayIp) | service-VPN parcel IPv4 static-route tables (config-group push) | `router/static` (seq-num mkey; name via comment/driver map) | element `staticroutes` CRUD | `deviceSettings` `static[]` of `device_settings_static_route` (destination, cidrPrefix, gateway, description, advertise — Orchestrator API 6.4 guide, schema verified) |

Driver-mechanics caveats (not contract concerns): Catalyst writes are
template/parcel pushes; sequence-/id-keyed stores carry the name in
comment/description or a driver map. Endpoint names stay in docs; only
normalized intent enters the package.

## Error handling

`KeyError` on `remove_static_route` of an unknown name (mirrors
`get_vlan` / `get_uplink`). Unsupported-capability per the framework
convention where a product cannot comply (none expected across the five
reviewed families). No new error types.

**2026-12-04 — the route name.** `StaticRoute.name` is a free name where the family
holds one (a name, description or comment field). A family with no such field accepts only
the destination prefix as the name and refuses another name per value; the "driver-side
mapping" of the passages above no longer applies (the harmonisation proposal's Design
delta (2026-12-04) (f), the maintainer's decision). The rule holds for every archetype that
composes `StaticRoutes`: the SD-WAN appliance, the L3 switch tier and the managed router. It
concerns one of the five reviewed appliance families and one family of the L3-switch tier
(`docs/architecture/l3-switch-protocol-design.md`, `static_routes`, 2026-12-04); every
managed-router family holds a name. On a family with no such field a second
`add_static_route` for the same prefix updates that route in place (the member is keyed by
name). The record above stands as written.

**2026-12-05 — the route is its name within its instance.** With `StaticRoute.vrf`
(`docs/proposals/2026-12-04-managed-router-scope.md`, P7), a route is identified by its name
within its routing instance: `add_static_route` updates in place only a route of that name in
`route.vrf`, `remove_static_route(name, vrf=None)` removes the route of that name in that
instance, and `list_static_routes` lists every instance, `(vrf, name)` unique. On a family
whose route name is the destination prefix, the name is the prefix within the instance (the
maintainer's decision, recorded in the proposal's Design delta (2026-12-05)). The passages
above, which key a route by name alone, stand as written for the main table.

**2026-12-07 — the static routes the device holds.** The unambiguous-members proposal
(`docs/proposals/2026-12-05-unambiguous-members.md`, P7; its `feat:` PR) brings the pair
under "Read and write reach" (`docs/archetypes/README.md`): `StaticRoutes` is the contract
for the static routes the device holds, and every static route the record describes is
listed and managed, whoever created it. "testbed-managed" and "A testbed-owned static route"
above no longer hold; a driver that lists or removes only the routes it created, or those
carrying its own name pattern, lists and manages them all. The record above stands as
written.

**2026-12-09 — malformed destinations and next hops, an empty name field, two routes under one
name.** The `feat:` PR of the unambiguous-members proposals (PR #122) adds these sentences,
which no proposal item records, by the maintainer's decisions of 2026-12-08 and, for a route
with several next hops, of 2026-12-10; the record above and its deltas stand as written.
`add_static_route`: a destination with host bits set is malformed (`ValueError`) and is never
written as the network it lies in (`docs/archetypes/README.md`, "Reads back"), where the docstring said such a
destination may read back network-normalised; a next hop of another address family than the
destination is malformed too. `StaticRoute.name`: where the family holds a name, description or
comment field and a held route's field is empty, the read reports the route's destination prefix
as its name, and a write of that name leaves the field empty. `list_static_routes`: where the
device holds two routes that would share one `(vrf, name)`, the read raises naming it
("Ambiguous object"); `add_static_route` of that name raises the same way, `remove_static_route`
of that name is sent and removes every route held under it, and routes of other names are
unaffected. A route the device holds with several next hops, or with a next hop that is not an
address, is such a case in every family: `StaticRoute.next_hop` states one address, so the read
raises naming the route, and the route can still be removed by its name (`GAPS.md`, 2026-12-09).

**2026-12-13 — one record per next hop; the name a label.** The reversible-writes proposal
(`docs/proposals/2026-12-11-reversible-writes.md`, P2; its `feat!:` PR) supersedes "the name is
the handle" of the model and protocol above and the name rules of the 2026-12-04, 2026-12-05 and
2026-12-09 deltas; the passages stand as written for the record of 0.13.0. A `StaticRoute` is one
entry: one destination and one next hop, an address (`gateway`), an interface (`interface`) or
both, at least one given. The record is keyword-only; `next_hop` is renamed `gateway`;
`interface` and `distance` are added (`distance` the administrative distance configured on the
entry, in the family's own scale, `None` none configured); `name` is a label, `None` where the
entry holds none, and the prefix-as-name rule goes. An entry is identified by `(vrf,
destination_cidr, gateway, interface)`: on a family that holds one entry per next hop it is that
entry's key, on a family whose route object holds a list of next hops it is the next hop's key
within the route. The raises for two routes under one `(vrf, name)` and for several next hops go:
every next hop the device holds is one record; an entry the record cannot state (a discard or
blackhole entry, a next hop learned from DHCP, a next hop in another routing instance) still
raises, naming it (`GAPS.md`, 2026-12-09). `add_static_route` creates the entry or updates
its `name`, `probe` and `distance` in place; changing a next hop is a removal and an add.
`remove_static_route` gains the key form (`destination_cidr`, `gateway`, `interface`, `vrf`); the
name form is deprecated (`DEPRECATIONS.md`), selects the entry whose label is *name*, and refuses
per value where two or more answer and where `list_static_routes` would raise over the entry
that answers (the maintainer's decision of 2026-12-15). The record breaks in 0.14.0 with no deprecation period, a
stated departure, the maintainer's decision of 2026-12-11
(`docs/architecture/precise-types-design.md`): two identities for one route cannot coexist, and a
re-add by name would silently add a path. Counts, from the reference corpus: on the managed router
several next hops are statable on 8 of 8 router families, the distance on 8 of 8 and the interface
next hop on 6 of 8 (on the other 2 such an entry is still refused on read until a page shows its
form, `GAPS.md`, 2026-12-09); on the SD-WAN appliance and switch families the new identity and the
key form are implemented in full, `distance` and the interface next hop where cited or carried by
the driver's parse, and the rest is listed for their archetype's pass (`GAPS.md`, 2026-12-13).

**2026-12-17 — the route tag and the administrative state.** The static-route base fields
proposal (`docs/proposals/2026-12-17-static-route-base-fields.md`, P1 and P2; its `feat:` PR)
adds two defaulted fields after `distance`, keyword-only; the record of the 2026-12-13 delta
stands as written beside them. `tag: int | None = None` is the numeric route tag configured for
the next hop, the value routing policy and redistribution match on, `1` to `4294967295`, not
part of the key: `None` means the entry carries none, never that the tag was not read; a read
never reports `0` (a family whose form states `0` for no tag reads `None`); `0` or a value
outside the range is malformed (`ValueError`) on every family, the check each driver's, not the
record's; a write of `None` removes a held tag. `enabled: bool = True` is the entry's
administrative state: `False` means the device holds the entry in its configuration switched
off, `True` otherwise, also on a family whose entry has no such setting. It is not whether the
route is installed (`RoutingRead`); an entry whose next hop or interface is down, or which a
probe withdrew, reads `True`, and a setting that keeps the entry when its interface goes down,
one that holds it back from the forwarding table, or a passive or active option is a setting of
its own that keeps raising. The rules for both fields restate those in force for a record per
next hop: (a) where a family holds the setting per route, every record of the route reads it, a
write that would make the records of one route differ is refused per value naming the
siblings, and a record where the family holds the setting at both levels raises; (b) a setting
held above the route (a default tag, a parent block switched off) is no property of the entry:
the read raises over the affected entries naming it, and a write of an affected key is refused
per value; (c) where a family changes a field of a held entry only by removing the entry and
adding it again, the driver carries the entry's other values across and states the window in
its `lossy:` line, the failure outcome the one `add_static_route` states; (d) the other settings
of the 2026-12-15 `GAPS.md` entry keep raising, and so does a tag that is not one number. A
driver that does not implement a field refuses a non-default value per value
(`NotSupportedError`) and keeps raising over an entry that holds the setting. Counts, from the
reference corpus: the tag is held on 6 of 8 router families (all 3 trigger families), the
switched-off state on 4 of 8 (no trigger family); the switch and appliance families take the
uniform minimum for 0.14.0 and implement the fields in their own passes (`GAPS.md`,
2026-12-17). The proposal's device checks stay open, each with its interim behaviour, except
two answered on 1 router family on 2026-12-17 (the proposal's note of that date): there a tag
of `0` is rejected as invalid input, so the lower bound is `1` (device check 1; the upper bound
still open), and a removal form without the tag removes an entry that holds one (device check
3, observed only on a discard route, which the record cannot state; on every route kind the
driver writes it was not observed, a device check of its own is open for those kinds, and
until it is made the driver keeps the interim and sends the removal with the held tag, by the
maintainer's decision of 2026-12-17); on the other families of
each check (device check 3 concerns 3 router families, not 2, by the proposal's note of the same
date), and on the routing-switch family of the same operating system, which may cite the
outcome with a check of its own, they stay open.
Three readings are deliberate. On the 1 router family that holds defaults for its static routes
above the route, a preference held there is reported as the `distance` of each next hop that
holds none of its own, the effective-value form, while a tag held there, or a switched-off
block, makes the read raise: the first is the reading that family's driver already has, the
second the conservative form of rule (b) until its effective value is reported. On the 2 router
families that hold a tag per route and per next hop, a route-level tag held alone is read as
each record's `tag`, while a held per-route preference always raises (`StaticRoute.distance`):
`distance` is defined as the setting configured on the entry, and there the driver would have
to choose between two rankings that both take part in route selection; `tag` is defined as
what applies to the next hop, and where one level alone holds a tag there is nothing to choose,
the unclear case raising until device check 2. A defaulted field whose non-default value falls
below the core threshold is placed as "read on every family, the value a documented per-value
refusal where the family cannot hold it", not as a tier, since a field of a core record cannot
be a tier and the default is a true statement on the families without the setting (`enabled`:
read on 8 of 8, `False` on 4).

**2026-12-20 — the entry's own state on every set.** The own-state proposal
(`docs/proposals/2026-12-18-own-state-per-object.md`, P2; its `feat!:` PR, PR #132) supersedes,
for `enabled`, rule (b) of the delta of 2026-12-17 (a setting held above the route); the tag half
of that rule stands as written. `enabled` is the entry's own administrative state, and no other
object's state plays a part in it: a routing instance, a service or a block of the configuration
held switched off is another object. The read reports the entry's own state below such an object,
and a write of an entry below it is sent as any other; what the device then does with the entry is
that family's behaviour. The raise over the entries below a switched-off block, and the refusal of
a new entry under it, go (1 router family and the 1 routing-switch family of its operating system);
2 router families whose instance can be switched off already reported the entry's own state, which
is now the stated behaviour. A record reads `False` where the route's statement or the next hop's
own statement is switched off, either or both, where the delta of 2026-12-17 had the read raise
where a family holds the state at both levels; which statement holds the entry off stays that
operating system's own detail. A statement kept in the configuration without being applied reads
`False`, and a setting inside the entry held so (a tag, a preference) reads as not set. The interim
of the delta of 2026-12-17 ends for `enabled` on the other two sets: of the 6 routing-switch
families that implement the capability, 2 hold the form and now report and write it, the removal
refusal over a switched-off entry going on 1; of the 5 appliance families, 2 do the same (the
removal refusal on 1), 1 reads `True` and refuses `False` per value until a page shows its form,
and the other 2 appliance and the other 4 routing-switch families hold no form, read `True` and
refuse `False` per value. The tag keeps its interim. The raises of the delta of 2026-12-17
that report nothing false stay: over an entry that prints no state, on the 1 router family whose
reference states no default, until the default is established, and over the routes of a static block
under applied configuration groups. One more is stated here: of the appliance families that
report and write the field, on the 1 whose interface states no default for it, over a response
without it, until the default is established. `add_static_route` and `list_static_routes` name the first two in their
docstrings. Device check 7 of the earlier proposal is superseded for `enabled` and stands for the
tag only. A route held
switched off is a local subnet of `SiteToSiteVpn` (the delta of 2026-12-20 in that design).

**2026-12-25 — one unusual setting no longer hides the table.** The driver-rules proposal
(`docs/proposals/2026-12-24-driver-rules.md`, P2, P4, P5 and P7; its `feat:` PR) replaces these
statements above, which stand as first written. The read reports an entry that holds a setting
the record has no field for, with the fields the record has, and the driver's docstring names
the setting (the decision of 2026-12-15, "keeps raising", and rule (d) of 2026-12-17). The raise
stays where a reported field would be false: a second ranking beside the distance, a health
check the record cannot name, a tag held above the route, a second or typed tag, and the two
interim raises of 2026-12-17. A write of a field the family holds per route is sent and changes
the sibling entries, which the read shows (rule (a) refused it). `remove_static_route` takes the
entry whole and is sent also over an entry the read raises over; a held entry that cannot be
read and may be the one named raises the no-acknowledgement error, never `KeyError`. A write of
a key whose entry the read raises over raises that same error, where the rules above say
"refused per value". The settings an entry can hold and no field states stay listed in `GAPS.md`
(2026-12-15) as input for new fields.

**2026-12-26 — a route that discards traffic.** The router-and-switch-records proposal
(`docs/proposals/2026-12-25-router-and-switch-records.md`, P8; its `feat:` PR) lets the record
state a discard route, which the deltas above keep among the entries the read raises over.
`discard=True` is an entry with `gateway` and `interface` both `None`, and `discard_notice` says
whether the device tells the sender: `SENT`, `SILENT`, or `UNSTATED` where neither the
configuration nor the documentation shows it. The key is unchanged: no other entry has both
parts `None`. The notice is a non-key field; on 1 operating system one setting of the null
interface decides it for every discard route, so a change reaches them all and the driver states
that reach. 19 reference drivers implement the capability, and 15 of them hold such a route: 8 of 8
router families, 5 of the 6 routing-switch families that implement it (the seventh refuses the
capability whole), and 2 of 5 appliance families. 7 establish the notice (1 of them for IPv4 routes
only) and 8 read and take `UNSTATED` only until a page or a device settles it; the other 4 refuse
`discard=True` per value. A next hop learned from DHCP and a next hop in
another routing instance keep raising.

**2026-12-27 — the routes of every instance; the followed probe by its whole key; a learned next
hop and one in another instance.** The probes-and-routes-shown proposal
(`docs/proposals/2026-12-27-probes-and-routes-shown.md`, P2 to P5; its `feat:` PR) and the
every-rule-shown proposal (`docs/proposals/2026-12-27-every-rule-shown.md`, P1) replace these
statements above, which stand as first written: that `None` is the main table (it is the instance
the driver works in by default, which its docstring names), that the key has four parts, and that
a next hop learned from DHCP and a next hop in another instance keep raising. The key is *vrf*,
*destination_cidr*, *gateway*, *interface*, *gateway_learned* and *gateway_vrf*. Counts are of
the 20 reference drivers that implement the capability, from the proposals.

`list_vrfs` lists the instances the device holds. `list_static_routes` reports the routes of
every instance; this is new on 3 of the 5 appliance families, and on 2 of them the list can raise
where it did not. `gateway_learned`: 9 of the 20 hold a next hop learned by DHCP or PPP (5
router, 2 switch and 2 appliance families), and the others refuse `True`. `gateway_vrf`: 8 hold a
next hop in another instance (5 router, 2 switch and 1 appliance), and the others refuse every
value but `GatewayVrf.SAME_AS_ROUTE`. *probe_owner* is filled on 3 router families and *probe_id*
on 2; neither is part of the route's key. On 3 router families a tracking object stands between
the route and the probe: the driver uses the one that follows the probe and creates one where
there is none (`docs/archetypes/README.md`, "No side effects", 4, the stated exception).

**2027-01-01 — what keeps a tracking object.** The router-state-as-found proposal
(`docs/proposals/2027-01-01-router-state-as-found.md`, P12, row 5; its `feat!:` PR): a tracking
object the driver created goes with its probe (`ReachabilityProbe.remove_probe`) unless a static
route names it. Another line that names it no longer keeps it: what the device then does is its
reaction ("Undo", `docs/archetypes/README.md`).
