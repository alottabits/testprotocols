# Design: WAN-edge `Bgp` capability

| Field   | Value                                                              |
| ------- | ------------------------------------------------------------------ |
| Status  | Implemented                                                        |
| Author  | rjvisser                                                           |
| Date    | 2026-06-12                                                         |
| Related | `packages/testprotocols/GAPS.md` (2026-06-12 BGP entry — resolved by this; the last SD-WAN-round gap), `docs/architecture/sdwan-appliance-protocol-design.md`, `router.py` (read-only), `static_routes.py` (sibling-capability precedent), `models/wan_edge.py::RouteEntry` |

## Purpose

Add the BGP capability missing from the WAN-edge contract: configuration
(local AS + neighbors + advertised networks) and operational reads (neighbor
session state, learned prefixes). Driving evidence: operator acceptance
scope requires BGP peering between the WAN edge and a LAN-side router,
asserting advertised routes on the peer and learned routes on the edge.

This resolves the final GAPS.md entry from the 2026-06-12 SD-WAN seeding
round. Placement follows the `StaticRoutes` precedent: a **sibling
capability** (`bgp: Bgp`) on both WAN-edge archetypes — `Router` stays
read-only-RIB, and dynamic-routing config does not ride on it.

## Conventions

Normalized `StrEnum` vocabularies, dataclass models in
`models/sdwan_appliance.py`, `runtime_checkable` Protocols, and parametrized
conformance tests. The grow-on-evidence rule applies to vendor taxonomies,
not to standardized protocol states. `mypy --strict` clean.

## Models (`models/sdwan_appliance.py`)

```python
class BgpSessionState(StrEnum):
    """BGP FSM state of a neighbor session.

    The RFC 4271 state vocabulary — protocol-standard, not vendor-specific,
    so the full set is seeded (the grow-on-evidence rule applies to vendor
    taxonomies, not to standardized protocol states). ``UNKNOWN`` absorbs
    vendor representations that do not map to an FSM state.
    """

    IDLE = "idle"
    CONNECT = "connect"
    ACTIVE = "active"
    OPEN_SENT = "open_sent"
    OPEN_CONFIRM = "open_confirm"
    ESTABLISHED = "established"
    UNKNOWN = "unknown"


@dataclass
class BgpNeighbor:
    """A configured BGP neighbor (minimal — timers/auth/multihop grow on
    evidence)."""

    peer_ip: str
    remote_as: int


@dataclass
class BgpConfig:
    """Complete BGP configuration — read and replaced whole.

    ``enabled`` / ``as_number`` / ``neighbors`` are semantically coupled,
    and most reviewed management planes expose BGP as one object, so the
    surface is whole-config replace (idempotent), not per-neighbor CRUD.
    ``advertised_networks`` lists CIDRs announced to peers; products that
    auto-advertise their overlay subnets and offer no per-network control
    raise unsupported-capability when it is non-empty.
    """

    enabled: bool
    as_number: int
    neighbors: list[BgpNeighbor] = field(default_factory=list)
    advertised_networks: list[str] = field(default_factory=list)


@dataclass
class BgpPeerStatus:
    """Observed status of one BGP neighbor session (read-only).

    ``prefixes_received`` is ``None`` when the product does not report a
    count.
    """

    peer_ip: str
    remote_as: int          # int | None from 0.14.0: the 2027-01-01 delta below
    state: BgpSessionState
    prefixes_received: int | None = None
```

## Protocol (`bgp.py`)

*The shape of 0.13.0; from 0.14.0 no process is `None` and the router IDs have members of their own: the 2026-12-13 delta below.*

```python
@runtime_checkable
class Bgp(Protocol):
    """Abstract contract for a WAN edge's BGP configuration and state."""

    def set_bgp_config(self, config: BgpConfig) -> None:
        """Replace the BGP configuration with *config* (idempotent)."""

    def get_bgp_config(self) -> BgpConfig:
        """Return the stored BGP configuration (the paired read of the write)."""

    def get_bgp_neighbors(self) -> list[BgpPeerStatus]:
        """Return the operational status of every configured neighbor.

        Operational read — products without a published BGP state read
        raise unsupported-capability rather than approximating.
        """

    def get_learned_routes(self) -> list[RouteEntry]:
        """Return BGP-learned prefixes (operational read; same convention).

        Reuses ``wan_edge.RouteEntry``; ``gateway`` carries the peer
        next-hop and ``interface`` may be empty when not reported.
        """
```

**Config/read split at method granularity:** the configuration write and its
paired read are universal (5/5 — even the family without operational reads has
a config GET); only the two *operational* reads carry the
unsupported-capability convention (4/5).

Module docstring scope — In scope: BGP process config (whole-replace),
neighbor session status, learned-prefix read. Out of scope: RIB reads
(`router.get_routing_table`), static routes (`static_routes`), route
maps/filters and per-neighbor policy (grow on evidence), other dynamic
protocols (OSPF — no driving test).

## Archetypes (`devices/sdwan.py`)

`bgp: Bgp` added to **both** `SdwanRouterDevice` and `SdwanApplianceDevice`,
directly after `static_routes` in each. Both device-type gate tests
extended. Conformance entry in `tests/test_wan_edge_templates.py` (shared
WAN-edge surface, beside `Router`/`WanLinkAdmin`/`StaticRoutes`).

## Cross-vendor concept check (public API references)

| Intent | Meraki MX | Catalyst SD-WAN | FortiGate | Prisma SD-WAN | Arista (VeloCloud) |
|---|---|---|---|---|---|
| BGP config (write + paired read) | `appliance/vpn/bgp` GET/PUT (enabled, asNumber, neighbors) | BGP feature template / Service-profile BGP parcel | `router/bgp` singleton + neighbor table | element `bgppeers` CRUD | `deviceSettings` `device_settings_bgp` (neighbors/networks/filters) |
| neighbor session status | **✗** (no published read) | `/device/bgp/neighbors` | routing monitor (BGP neighbors) | `bgppeers/status` | `monitoring/getEnterpriseBgpPeerStatus` |
| learned prefixes | **✗** | `/device/bgp/routes` | `monitor/router/ipv4` (type=bgp) | `bgppeers/{id}/reachableprefixes` | enterprise route table (BGP-learned entries) |

Config 5/5; operational reads 4/5 — handled per method by the
unsupported-capability convention, consistent with the design doc's v2
posture (the one family's learned-route verification stays a manual
dashboard step). Endpoint names stay in docs; only normalized intent enters
the package.

## Error handling

Unsupported-capability per the framework convention on the operational
reads and on `advertised_networks` where a product cannot comply. No new
error types; no KeyError semantics needed (whole-config replace).

## Deltas

**2026-12-07 — the administrative stop and the cannot-tell `UNKNOWN`.** The
unambiguous-members proposal (`docs/proposals/2026-12-05-unambiguous-members.md`, P7 and P8;
its `feat:` PR) changes the models above, which stand as first written. P8: the sentence
"``UNKNOWN`` absorbs vendor representations that do not map to an FSM state" is replaced.
A word the family prints that names no FSM state maps to the FSM state the family documents
the session to be in, and an administratively stopped session is `IDLE` (RFC 4271 has no
administrative state; a stopped session stays in Idle). `UNKNOWN` is the cannot-tell member
only: the driver cannot tell which FSM state applies, because the device printed a word the
driver's mapping does not hold, or a word for which the family documents no FSM state (a
session being cleared or removed), or says it cannot tell. The enum gains no member: it
holds the states, not their causes. `BgpPeerStatus` carries three defaulted fields the
record above lacks, in this order after `prefixes_received`: `uptime_seconds: int | None =
None`, the up time the family prints for the session (`None` while it is not established and
where the family prints none), and `uptime_start: UptimeStart | None = None`, what started that clock,
set exactly when `uptime_seconds` is set (both from
`docs/proposals/2026-12-04-managed-router-scope.md`, P4); and `admin_stopped: bool | None =
None`, `True` where the family reports the session stopped by configuration, `False` where
it reports that it is not, `None` where the family does not publish it, filled from what the
family publishes for the session and never from the FSM state. A test that needs "shut, not
failing" requires `state is IDLE` and `admin_stopped is True`. Where each family publishes
the stop is a device check of the proposal, and until it is recorded the field reads `None`.
P7: `BgpConfig` is no longer "read and replaced whole": `set_bgp_config` is written under
"Read and write reach" (`docs/archetypes/README.md`), so the reported fields are written, a
neighbour in the record is created or updated in place, one absent is removed only if the
read reports it, and unreported parameters keep their values.

**2026-12-07 — the basis of the administrative stop.** The addendum to the unambiguous-members
proposal (`docs/proposals/2026-12-07-unambiguous-members-addendum.md`, P13; the same `feat:` PR)
changes `BgpPeerStatus` as the delta before this one left it, which stands as written.
`admin_stopped` alone read three facts: the device's operational report for the session, the
neighbour's shutdown setting on the device, or the shutdown setting a controller holds. The new
defaulted field `admin_stopped_basis: AdminStopBasis | None = None`, after `admin_stopped`, names
which (`OPERATIONAL`, `DEVICE_CONFIGURATION`, `CONTROLLER_CONFIGURATION`); it is set exactly when
`admin_stopped` is set and `None` together with it, as `uptime_start` is with `uptime_seconds`. A
configuration basis states the setting, not that the device has applied it: a test that needs
the session stopped on the device requires `state is IDLE` beside it. A configured shutdown under
which the family documents that the session stays up (a soft graceful shutdown) is not an
administrative stop: it reads `admin_stopped` `False`, on the configuration basis. Every driver
that fills `admin_stopped` fills the basis; from the reference corpus the operational basis is
on 1 family, the device configuration on 4 (on 2 of them the neighbour's shutdown setting in the
configuration read is a device check, and `admin_stopped` and its basis read `None` there until
it is recorded) and the controller configuration on 2, and the others read `None`.

**2026-12-13 — no process is `None`; `enabled=False` held and switched off; the router IDs.**
The reversible-writes proposal (`docs/proposals/2026-12-11-reversible-writes.md`, P7; its
`feat!:` PR) changes the models and the protocol above, which stand as first written.
`get_bgp_config()` returns `BgpConfig | None`: `None` where the device holds no process, on
every family that implements it; `set_bgp_config(None)` removes the process and sends nothing
where none is held. That return is a stated departure, the maintainer's decision of 2026-12-11
(`docs/architecture/precise-types-design.md`): the opt-in selector's legacy form could not tell
"absent" from "switched off". `enabled=False` means one thing on every family: the process is
held and switched off; a family that cannot hold a switched-off process refuses it per value,
naming `set_bgp_config(None)` as the removal. The removal is refused per value while the
process holds a setting no read reports, naming it. Four members are added: `get_bgp_router_id`
(the router ID BGP runs with), `get_configured_bgp_router_id` and
`set_configured_bgp_router_id` (the router ID configured for BGP, `None` none configured), and
`get_device_router_id` (the router ID configured device-wide); a family whose cited pages do
not show the setting or the output refuses the member. On the SD-WAN appliance and switch
families that compose `Bgp`, `get_device_router_id` is refused this cycle on all but 1 switch
family, whose one router ID setting it reads; the configured BGP router ID pair is implemented
on the 5 switch families and, on the 5 appliance families, the read on 4 of 5, the write on 3
of 5, the pair refused on 1 (on the fourth the read reports a cited field and the write refuses
every change, the page showing the field but not its effect) (`GAPS.md`, 2026-12-13).

The shared families were graded before the `feat!:` PR, as the proposal requires: what
`enabled=False` does on each, whether an off form is on a page of the family's own operating
system, and what `None` sends. The proposal's record ("Record — shared families graded for
`enabled=False`", 2026-12-12) holds the result by family set. For `Bgp`:

| Set | Families | Hold a switched-off process | Refuse `enabled=False` (of which accepted only with AS 0) | `None` by the form sent today | by a newly cited form | by the never-configured state | `None` refused |
| --- | --- | --- | --- | --- | --- | --- | --- |
| switch | 5 | 3 | 2 (1) | 2 | 2 | 1 | 0 |
| SD-WAN appliance | 5 | 1 | 4 (1) | 0 | 1 | 2 | 2 |

On the switch set, 4 decisions agree with the driver's present form and 1 follows the
documentation where the driver differs; on the appliance set, 2 agree, 2 follow the
documentation where the driver differs, and 1 rests on an absence established over the
family's full reference. Every held off state carries a device check (the page does not print
how the read shows it, or does not say that the configuration is kept, or is of another release
of the family's operating system). On 2 appliance families a write that changes the AS of a held
process is refused per value: on 1 the AS is a setting shared beyond the managed object, on 1
the documentation prints a remove-then-configure procedure for an AS change (a device check may
relax it).

Some families hold BGP as an object that always exists (a singleton with only a read and a
write). For those, the maintainer ruled on 2026-12-12, and the rules bind every `Bgp` and `Ospf`
family whose object cannot be created or deleted:

- (a) where the never-configured state is on a page, it is the `None` state: the read returns
  `None` exactly for it, and `set_bgp_config(None)` writes it;
- (b) where it is on no page, `None` is refused per value, the read never returns `None`, and
  the driver's docstring states the gap with the page or device check that closes it;
- (c) the read returns `None` only when the record's fields are empty, no scalar outside the
  record is held at a value other than its documented default, and no table outside the record
  holds an entry; otherwise it returns a record, and `None` is refused per value naming the
  field or table; scalars with no documented default are listed in the driver's `lossy:` note;
- (d) a setting the documentation says is shared beyond the managed object (a value that holds
  for a whole organization) is read, never written, and a write that would change it is refused
  per value naming the effect;
- (e) where the off state cannot hold a field (the switch is that field itself), `enabled=False`
  is accepted only with the field at its off value and refused per value otherwise, and a state
  read that way is written back unchanged.

`set(get())` over a held state equal to the request compares first and sends nothing, also on a
family that refuses the value per value.

**2026-12-20 — the neighbour's own state.** The own-state proposal
(`docs/proposals/2026-12-18-own-state-per-object.md`, P6; its `feat!:` PR, PR #132) adds two
fields to the released `BgpNeighbor`, keyword-only and last (rule (g) of the proposal, the
maintainer's decision of 2026-12-22, so that the two booleans cannot be swapped by position), both
defaulting to the on value: `enabled`, the neighbour's own administrative stop (`False`: the neighbour is
held in the configuration and shut down), and `ipv4_unicast`, whether it is activated for the IPv4
unicast address family (`False`: held not activated, by its own statement or because the family
activates no neighbour that holds none); the two are independent settings, neither is the
session's state (`get_bgp_neighbors`), and neither is part of what identifies the neighbour.
`get_bgp_config` lists every neighbour the process holds, whatever its own state, where some
families left a stopped neighbour out or listed it as on. `enabled` is read and written on all 8
router families (6 that listed a stopped neighbour as on now report it, 2 that left it out now list
it), all 5 switch families that implement `Bgp` (4 that listed it as on report it, 1 that raised
lists it) and 3 of the 5 appliance families (2 report it, 1 that left it out lists it and stops
resending it on every write); the other 2 appliance families read `True` and refuse `False` per
value (1 has no form, 1 until its form is established). `ipv4_unicast` is held on 5 of the 8
router families, which read and write it; the others read `True` and refuse `False`. A stop or
activation held on a peer group or a template counted as another object's setting; this changed on
2026-12-28 (below). `BgpPeerStatus.admin_stopped` stays the operational report of the session and is never
filled from the configured setting, which is `BgpNeighbor.enabled`; the field `admin_stopped_basis`
and the enum `AdminStopBasis` of the delta of 2026-12-07 are not shipped, since the two kinds of
state no longer share a field and the basis has nothing left to name. A neighbour held stopped keeps its
configuration, and the found record written back restores it; a hand-built record without the
fields states the on value (rule (d) of the proposal).

**2026-12-25 — a removal is sent; a shared router ID and a shared network list.** The
driver-rules proposal (`docs/proposals/2026-12-24-driver-rules.md`, P2 and P5; its `feat:` PR)
replaces two statements above, which stand as first written. `set_bgp_config(None)` takes the
process whole, settings no read reports included: the refusal "while the process holds a setting
no read reports" (2026-12-13) is withdrawn, and the removal is refused only where the family
cannot remove the process or where the result would not read back. Where BGP and OSPF read one
router ID setting, `set_configured_bgp_router_id` is sent whether or not the other protocol's
process is held; both reads report the new value, and the driver's docstring states the shared
place. So is a write of `BgpConfig.advertised_networks` whose list the overlay's advertisement
also reads. Two of the rules of 2026-12-12 for an object that always exists are replaced (P1).
Rule (c): `None` is judged on the record's fields alone, and a scalar or a table outside the
record plays no part, neither in the read nor as a refusal of the write. Rule (d): a setting
shared beyond the managed object is written like any other field, the driver stating its reach,
so the AS number that 1 appliance family shares is written too; `set_bgp_config(None)` leaves
it. Rules (a), (b) and (e) stand. Kept: a configured router ID on a family that holds it inside
a process that does not exist.

**2026-12-26 — one process per call, the listing, one writer for the device's router ID.** The
routing-processes proposal (`docs/proposals/2026-12-25-routing-processes.md`, P2 to P5; its
`feat:` PR) replaces three things above, which stand as first written: that the members speak
of the device's one process, that `None` means the device holds no BGP process, and that a
router ID both protocols read is written through either.

Every member takes the keyword `vrf`, `None` the main table, in the vocabulary of
`RouteEntry.vrf`. `list_bgp_processes` lists each process the device holds, one entry
(`BgpProcess`) per instance and process; `None` from `get_bgp_config` means that the selected
instance holds none. 15 of the 18 families that implement `Bgp` document an instance scope: 8 a
process per instance, 7 one process for all, with a section, or the neighbours, of each
instance in it. 12 of 18 take a non-`None` `vrf`; the others refuse it per value. On the 8 with
a process per instance each is written and removed alone, the main table's too. One refusal
remains: where the device holds one AS number for all its processes, a number other than theirs
is refused per value, with the way out. Where a family's documentation gives the command a
wider reach, its driver states it (the proposal's delta of 2026-12-27).

On the 7 with one process, the main table's process is the process itself. Its removal, and a
new AS number the family can only write by removing it, are refused while a section is held; a
section is refused while no process is held, and with an AS number other than the process's
(`docs/archetypes/README.md`, "Shared-object scope", the exception for one routing process that
serves several instances).

`set_device_router_id` is the one writer of the router ID configured outside any protocol,
beside its read; both take `vrf`. 6 of the 18 families hold the setting (5 router families, 1
switch family) and 5 can write it; the other 12 refuse both members. On the 2 whose protocols
hold no router ID of their own, the configured BGP router ID reads `None` and refuses a value.
`BgpWhiteBox.reset_session` takes `vrf` and never resets the same address in another instance.

**2026-12-27 — the rules that decide what is advertised, and neighbours accepted from a range.**
The lan-and-routing-records proposal (`docs/proposals/2026-12-27-lan-and-routing-records.md`, P4
and P5; its `feat:` PR) adds two fields to `BgpConfig`. `advertisement_rules` holds every rule
beside the single networks of `advertised_networks` that decides what the process advertises, in
the device's order, a redistribution included; it is read, not written: a write takes `None`,
which makes no statement, or the held value. A single network that a rule accepts without a condition
stands in `advertised_networks` only where the acceptance announces it by itself; on a family that
announces by a statement of its own it is a rule (the proposal's "Design delta"). All 18 families that implement `Bgp` report it, and
a redistribution no longer makes the read raise on the 4 where it did. `neighbor_ranges` holds
the ranges from which the process accepts neighbours that are not configured one by one: 13 of
the 18 hold them (8 router, 4 switch and 1 appliance family), and the others read `()` and refuse
one per value. A range has a switch of its own for IPv4 unicast routes,
`BgpNeighborRange.ipv4_unicast` (the proposal's "Design delta (2026-12-27)"): 12 of the 13 hold the
setting, most of them in the peer group of the range, and the other reads `True` and refuses `False`.
The session of such a neighbour is in no read (`GAPS.md`, 2026-12-27).

**2026-12-28 — `enabled` and `ipv4_unicast` state the setting that applies.** On `BgpNeighbor` and
`BgpNeighborRange` alike each states the entry's own setting, else that of its peer group or
template, else the device's default (the own-state proposal's "Design delta (2026-12-28)"). Both are
settings: `ipv4_unicast` `True` says that the exchange is switched on, also with no route to
exchange or the session down. A write that changes a value writes the neighbour's own setting and
never its group. A neighbour the request states ends with the values stated for it, also where the
same request changes its group through a range. The group itself, and which group a neighbour is in, are in no read yet
(`GAPS.md`, 2026-12-28).

`vrf` `None` is the instance the driver works in by default
(`docs/proposals/2026-12-27-every-rule-shown.md`, P1), in place of "the main table" above; "main
table" stays for the process that serves every instance on the 7 families with one process. Two
appliance families that refused a *vrf* now take the names `list_bgp_processes` gives, so 14 of
the 18 take one.

On 1 of the 7 families with one process a redistribution names its instance, as a neighbour does.
There a section is the neighbours and the redistributions of the instance: one with a
redistribution only is listed and reads without neighbours, its last neighbour can be removed
while a redistribution stays, and `None` removes both.

**2026-12-29 — peer groups, and each level by itself.** The bgp-peer-groups proposal
(`docs/proposals/2026-12-28-bgp-peer-groups.md`, P1 to P3; its `feat!:` PR). It replaces the note of
2026-12-28 above: `enabled` and `ipv4_unicast` no longer state the setting that applies. In the note
of 2026-12-20 it replaces the default: both fields default to `None`, and a hand-built record
without them states nothing. `BgpNeighbor`, `BgpNeighborRange` and the new `BgpPeerGroup` each state
what they hold themselves, `None` where they hold none, and `BgpConfig.ipv4_unicast_default` states
what the process holds. `BgpNeighbor.remote_as` follows the same rule. No field states what applies
in the end: the reviewed families decide it by different rules, in part undocumented, and a test has
every part it needs, with the session in `get_bgp_neighbors`. Where a family does not show whose
value it prints, `BgpNeighbor.maybe_inherited` names the setting.

The groups can be written: `BgpConfig.peer_groups` states the whole set, and
`BgpNeighbor.groups` moves a neighbour. A group is not removed while something that stays is in it.
14 of the 18 families hold groups; the four without (all SD-WAN appliance families) read `()` and
refuse one per value. Three of the 14 use groups for address ranges or VLAN interfaces only. Eight
families hold the default of the process, and 13 hold ranges. Three have no neighbour without a
group: there the driver's own group takes a new neighbour for which the request names none, a stated
exception (`docs/archetypes/README.md`, "Nothing picked").

`groups` and `follows` are sets, since no reviewed family documents a meaning of their order. If the
device check on the one family that allows several templates finds an effect, a dated delta here
replaces this for that family: more than one template that holds a setting is then refused per value.

The 18 families that implement `Bgp` are those of three archetypes: the eight of the managed router
(`managed-router-protocol-design.md` §1), the five of the managed switch
(`l3-switch-protocol-design.md`) and the five of the SD-WAN appliance
(`sdwan-appliance-protocol-design.md`).

**2027-01-01 — a neighbour the device does not report.** The router-state-as-found proposal
(`docs/proposals/2027-01-01-router-state-as-found.md`, P6; its `feat!:` PR) replaces the field
above, which stands as first written. `get_bgp_neighbors` lists every configured neighbour, and a
device's report can leave one out. Its entry has `state` `UNKNOWN`, and `remote_as` and
`admin_stopped` are `None`. `remote_as` is the number as the report gives it, never the configured
one (`BgpNeighbor.remote_as`). On the eight router families, 1 documents that a disabled neighbour
leaves the report, 2 list one that is shut down, and all print an AS column; whether a neighbour
without IPv4 unicast is listed was not found on any. The five routing-switch and five appliance
families report through a neighbour list too, and the change only widens what their read may give.
The retype is an instance of the no-period exception (`precise-types-design.md`, the note of this
date).

**2027-01-02 — the password and the description of a neighbour and of a group.** The router-settings
proposal (`docs/proposals/2027-01-02-router-settings.md`, P2; its `feat:` PR) adds *password* and
*description* to `BgpNeighbor` and `BgpPeerGroup`, and `PASSWORD` and `DESCRIPTION` to `BgpSetting`;
the records above and their deltas stand as first written, and where they say otherwise this delta
replaces them. "Timers, auth, multihop" left out of the neighbour is now timers and multihop. Each
field states what the neighbour or the group holds itself. *password* is the TCP MD5 secret (RFC
2385) as a `Secret`. Of the 18 families that implement `Bgp`, 12 hold a password on the neighbour
and on a group (2 of them only from a later release), 5 on the neighbour only and 1 on the group
only; 16 hold a description on the neighbour.

`UNREADABLE` in *password* asks for the password as held, a stated exception to "Secrets"
(`docs/archetypes/README.md`): the record is part of a whole-configuration write, and one unreadable
password would else stop every change of it. Two held states have no form in the record, and the
read raises over them: a statement that the neighbour has no password although its group has one (1
family), and a password held switched off (2 families, concluded from their two fields). A password
on the process or on a range of neighbours, a key chain and TCP-AO have no field (`GAPS.md`,
2027-01-02), nor have the communities sent, next-hop-self and the stored received routes (the same
date).
