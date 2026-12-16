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
