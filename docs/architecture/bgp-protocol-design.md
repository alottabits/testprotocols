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
    remote_as: int
    state: BgpSessionState
    prefixes_received: int | None = None
```

## Protocol (`bgp.py`)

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
