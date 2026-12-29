"""WAN edge device data models for links, routes, SLA, flows, VPN, and shaping."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from testprotocols._compat import deprecated
from testprotocols.models.sdwan_appliance import UplinkState


@dataclass
class PathMetrics:
    """Holds measured path quality metrics for a WAN link.

    *link_name* repeats the uplink name (``testprotocols.wan_uplinks``) the record is keyed by.
    """

    latency_ms: float
    jitter_ms: float
    loss_percent: float
    link_name: str
    mos: float | None = None


@dataclass
class LinkStatus:
    """Holds the current operational state and IP address of a WAN link.

    *state* is an :class:`~testprotocols.models.UplinkState`; every member is
    accepted (``up``, ``down`` and ``degraded`` are the common ones). A plain
    ``str`` naming one is accepted and stored as given. ``ip_address`` is ``""`` when the
    link has none.

    Deprecated: the plain ``str`` form of *state*; the field narrows to
    :class:`~testprotocols.models.UplinkState`. Deprecated: ``""`` as "no address" in
    *ip_address*; the field becomes ``str | None``, and ``""`` means none until then.
    Removal not before the first release 6 months after the release that deprecates each.

    Deprecated: ``UplinkState.STANDBY`` in *state*. The record carries no role: the role is read
    from ``UplinkStatus.carrying_traffic`` where the device composes ``WanUplinks``. During the
    period a driver may still report ``STANDBY``, with its released meaning (usable, held in
    reserve); an updated driver reports ``UP``. Removal not before the first release 6 months
    after the release that deprecates it.
    """

    name: str
    state: UplinkState | str
    ip_address: str


class RouteOrigin(StrEnum):
    """How a route was learned.

    The set is closed over the reviewed families: a member is admitted for every origin a
    reviewed family prints, named for the protocol or the route kind, never for a vendor's
    word, and never for the source the forwarding table took the route from. ``CONNECTED`` and
    ``LOCAL`` are route kinds (a route to an attached subnet; a route to an address the device
    holds). ``AGGREGATE`` is a route the device itself originates as the summary of more
    specific routes it holds, whatever protocol then advertises it; a driver maps the printed
    origin its cited reference describes that way. A driver maps each origin its family prints
    to its member, with the cited word.

    ``UNKNOWN`` means the origin is not known: the producer does not classify the route, or the
    driver does not recognise the printed word (``docs/archetypes/README.md``, "Unrecognised
    word"). It is never the name for an origin a reviewed family prints: that origin is a
    member of its own. A word the driver's family documents and the enum does not yet name is
    the gap the admission rule closes: it is read ``UNKNOWN`` only until its member lands, listed
    with the driver as a check.
    """

    UNKNOWN = "unknown"
    STATIC = "static"
    CONNECTED = "connected"
    OSPF = "ospf"
    BGP = "bgp"
    LOCAL = "local"
    ISIS = "isis"
    RIP = "rip"
    AGGREGATE = "aggregate"
    EIGRP = "eigrp"  # learned by EIGRP (RFC 7868)
    KERNEL = "kernel"  # held by the operating system's kernel outside the routing processes
    SUBSCRIBER = "subscriber"  # installed for an access session the device terminates
    DHCP = "dhcp"  # installed from a DHCP lease the device holds
    PPP = "ppp"  # installed by a PPP session (its peer or its default route)
    VPN = "vpn"  # installed by a VPN tunnel's negotiation
    CELLULAR = "cellular"  # installed by a cellular modem's data session
    OMP = "omp"  # learned by OMP, an SD-WAN overlay's route distribution protocol
    NHRP = "nhrp"  # installed by NHRP resolution (RFC 2332)
    ODR = "odr"  # learned by on-demand routing from a stub neighbour's discovery protocol
    LISP = "lisp"  # installed by the Locator/ID Separation Protocol (RFC 9300)


@dataclass(frozen=True)
class Telemetry:
    """A device's resource telemetry: uptime, CPU load, memory use and boot time.

    *uptime_seconds* is the time since the device started, or ``None`` when the device
    reports no uptime (a cloud-managed appliance's management API may not; see
    ``GAPS.md``, 2026-06-11, "appliance health / online capability", whose recorded shape
    for an uptime read is ``float | None``). It is required: a driver states ``None``
    rather than leaving it out. *cpu_load_percent* and *mem_used_percent* are ``None``
    when the device does not report them. Each value given is finite and not negative.

    *boot_time* is the time the device last booted, timezone-aware, where the plane
    publishes one, else ``None``; *uptime_seconds* stays the duration where the plane
    publishes one. A driver fills whichever the plane gives, and never computes one from the
    other with its own clock.

    Returned by ``Router.read_telemetry``.
    """

    uptime_seconds: float | None
    cpu_load_percent: float | None = None
    mem_used_percent: float | None = None
    boot_time: datetime | None = None


@dataclass
class RouteEntry:
    """A single routing-table entry: destination, gateway, interface, metric, origin, VRF.

    ``origin`` is default-backed so the WAN-edge ``Router.get_routing_table`` and
    ``Bgp.get_learned_routes`` producers stay source-compatible; the switch ``RoutingRead``
    populates it. ``vrf`` names the routing instance the entry belongs to; ``None`` is the instance
    the driver works in by default, which its docstring names; it has no other name here
    (``docs/archetypes/README.md``, "One meaning of ``vrf``"). ``RoutingRead.get_routing_table``
    returns every table's entries, each tagged, where the device keeps several;
    ``Bgp.get_learned_routes`` returns the entries of the instance the caller names. See SPLITS.md
    and GAPS.md (``Vrf``).

    Deprecated: ``""`` as "not reported" in *gateway* and *interface*, and ``0`` as "no
    numeric metric" in *metric*; the fields narrow to ``str | None`` and ``int | None``,
    with ``None`` meaning not reported. Until then ``""`` means not reported, and a ``0``
    metric is a metric of 0 or no numeric metric. Removal not before the first release 6
    months after the release that deprecates it.
    """

    destination: str
    gateway: str
    interface: str
    metric: int
    origin: RouteOrigin = RouteOrigin.UNKNOWN
    vrf: str | None = None


class PathMeasure(StrEnum):  # request and result
    """A figure by which a device compares paths (``BestPathFallback.criteria``)."""

    LATENCY = "latency"
    JITTER = "jitter"
    LOSS = "loss"


@dataclass(frozen=True)
class BestPathFallback:
    """How the device picks a path where no path meets the policy.

    *criteria* names the measures in the order the device applies them. It holds at least one, and
    none twice: anything else is a caller error (``ValueError``). A tolerance widens "best": each
    path whose figure lies within it of the best figure counts as equally good. With a latency
    tolerance of 10 and a best path at 110 ms, every path up to 120 ms is as good. Latency and
    jitter tolerances are in milliseconds, 0 or more. The loss tolerance is in percentage points, 0
    to 100: with ``1`` and a best path at 2 %, a path at 3 % is as good. ``None`` means that the
    policy states no such tolerance.
    """

    criteria: tuple[PathMeasure, ...]  # in the order they are applied; one to three, none twice
    latency_tolerance_ms: float | None = None  # milliseconds; None: no such tolerance
    jitter_tolerance_ms: float | None = None  # milliseconds; None: no such tolerance
    loss_tolerance_percent: float | None = None  # percentage points; None: no such tolerance


@dataclass(frozen=True)
class ProbeLimit:
    """A limit on one figure of one probe.

    *maximum* is in the unit of the field that holds the limit: milliseconds from 0 for latency and
    jitter, a percentage from 0 to 100 for loss and for the two failure rates. *probe* is the
    probe's name, as the device lists it, and never the device's internal number. It is the same
    name ``ProbeConfig`` has where the device class also manages its probes. An empty name is a
    caller error. What the figure covers follows from the probe: the latency of an echo probe is a
    round trip.
    """

    maximum: float  # in the unit of the field that holds it
    probe: str  # the name of the probe that measures the figure


@dataclass(frozen=True, kw_only=True)
class ProbeThresholds:
    """Limits on what separate probes measure (``SLAPolicy.probe_thresholds``).

    ``None``: no such limit in a form the field can state (``SLAPolicy``). Each limit names its own
    probe, and two limits may name different ones. *max_dns_failure_percent* is the share of name
    lookups that fail, *max_connection_failure_percent* the share of connections that cannot be set
    up.
    """

    max_latency_ms: ProbeLimit | None = None
    max_jitter_ms: ProbeLimit | None = None
    max_loss_percent: ProbeLimit | None = None
    max_dns_failure_percent: ProbeLimit | None = None
    max_connection_failure_percent: ProbeLimit | None = None


@dataclass(frozen=True, kw_only=True)
class UtilizationThresholds:
    """Limits on how busy the device and its circuits are.

    Each is a percentage from 0 to 100: the circuit, the concurrent flows, the processor, the memory
    and the disk. Above a limit the device raises an incident. No limit here moves traffic, and a
    rule that uses the policy does not fail over on it. ``None``: no such limit in a form the field
    can state (``SLAPolicy``).
    """

    max_circuit_percent: float | None = None
    max_flows_percent: float | None = None
    max_cpu_percent: float | None = None
    max_memory_percent: float | None = None
    max_disk_percent: float | None = None


@dataclass
class SLAPolicy:
    """Holds the thresholds and the further conditions of an SLA policy.

    *name* is the key, one policy per name (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key"): ``SdwanPolicyManager.configure_sla_policy``
    creates the policy ``policy.name`` or updates it in place, and
    ``UplinkSelectionRule.performance_class`` pairs by this key.

    ``None`` in a threshold means that the policy states no such threshold: the device does not
    judge a path by that measure for this policy. ``0`` is a threshold like any other and never
    means "none". Latency and jitter are in milliseconds, 0 or more. Loss is a percentage from 0 to
    100, so ``1`` is one percent. *min_mos* is a minimum, where the other three are maxima: a path
    whose voice-quality score (Mean Opinion Score, MOS) is below it does not meet the policy. The
    score runs from 1 to 5, 5 the best.

    *use_remote_status*: ``True`` means that the device also judges a path by the SLA status the
    other end reports. ``False`` means that it does not. It is a setting, not the status itself.

    *probe_thresholds*: limits on what a separate probe measures, beside the device's own
    measurement of the path. *best_path_fallback*: how the device picks a path where none meets the
    policy. It takes effect for a rule whose *when_no_path_meets* is ``UnmetPolicyAction.BEST_PATH``
    (``UplinkSelectionRule``). *utilization_thresholds*: limits above which the device raises an
    incident. They steer no traffic. ``None`` in any of the three, or in one limit of
    *probe_thresholds* or *utilization_thresholds*, means that the policy holds no such condition in
    a form the field can state. Where it holds one in another form, *unreported_conditions* has a
    word for it. So "none held" is ``None`` with no word for that condition. *use_remote_status* has
    no other form: ``False`` always means "not held".

    *unreported_conditions* names each condition of the policy that no field states, or that its
    field cannot state in full, in the device's own words and with its value
    (``app_round_trip=100``, not ``app_round_trip``). The words are sorted, so two reads of one
    policy are equal. The empty tuple means that the fields are the whole policy. The words are a
    signal for the reader and no input ("Device text is a signal", ``docs/archetypes/README.md``).
    They are no part of the key, and they are not *unreported_matches* of the rule records: they say
    how the device judges or picks a path, not which traffic is meant. How the device measures a
    path is no condition: the driver's docstring names such a setting.

    A figure outside its limits, or one that is not a finite number, is a caller error
    (``ValueError``). So is an empty ``ProbeThresholds()`` or ``UtilizationThresholds()``: a request
    without such a limit gives ``None``.
    """

    name: str
    max_latency_ms: float | None = None  # milliseconds; None: no such threshold
    max_jitter_ms: float | None = None  # milliseconds; None: no such threshold
    max_loss_percent: float | None = None  # 0 to 100; None: no such threshold
    min_mos: float | None = field(default=None, kw_only=True)  # 1 to 5, a minimum; None: none
    use_remote_status: bool = field(default=False, kw_only=True)
    probe_thresholds: ProbeThresholds | None = field(default=None, kw_only=True)
    best_path_fallback: BestPathFallback | None = field(default=None, kw_only=True)
    utilization_thresholds: UtilizationThresholds | None = field(default=None, kw_only=True)
    unreported_conditions: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


@dataclass
class LinkHealthReport:
    """Holds a summary of link health including state, routing, metrics, and SLA compliance.

    *state* is an :class:`~testprotocols.models.UplinkState`: ``up``, ``down``,
    ``degraded``, or ``unknown`` when the product has no health data for the
    link. A plain ``str`` naming one is accepted and stored as given.

    Deprecated: the plain ``str`` form of *state*; the field narrows to
    :class:`~testprotocols.models.UplinkState`. Removal not before the first release 6
    months after the release that deprecates it.

    Deprecated: ``0.0`` as "no sample" in *loss_percent*, and a derived flag in
    *route_installed* and *sla_compliant* where the plane publishes no such flag or verdict;
    the fields become ``float | None`` and ``bool | None``, with ``None`` meaning no sample,
    or no flag or verdict published. Until then ``0.0`` is a measured loss of 0 or no sample,
    and a family that publishes no such flag or verdict fills the value it derives from the
    uplink's up state (which families do so is a stated gap in the SD-WAN appliance design's
    verification record). Removal not before the first release 6 months after the release
    that deprecates it.

    Deprecated: ``UplinkState.STANDBY`` in *state*. The record carries no role: the role is read
    from ``UplinkStatus.carrying_traffic`` where the device composes ``WanUplinks``. During the
    period a driver may still report ``STANDBY``, with its released meaning (usable, held in
    reserve); an updated driver reports ``UP``. Removal not before the first release 6 months
    after the release that deprecates it.
    """

    state: UplinkState | str
    route_installed: bool
    avg_rtt_ms: float | None
    jitter_ms: float | None
    loss_percent: float
    sla_compliant: bool
    mos: float | None = None


@dataclass
class AppFlow:
    """Holds per-application flow data observed on a WAN interface.

    *category* is the product's own word, stored as given; the common ones are the
    values of :class:`~testprotocols.models.ApplicationCategory`.
    """

    application: str
    category: str
    src_ip: str
    dst_ip: str
    wan_interface: str
    bytes_sent: int
    bytes_received: int


@deprecated(
    "Deprecated, with no successor. Removal not before the first release 6 months after "
    "the release that deprecates it.",
    category=None,
)
@dataclass
class VPNPeerStatus:
    """Holds the reachability and uplink state of a VPN peer.

    No capability returns it. The site-to-site VPN capability reports
    ``testprotocols.models.VpnPeerStatus``.

    Deprecated, with no successor. Removal not before the first release 6 months after the
    release that deprecates it.
    """

    peer_id: str
    peer_name: str
    reachability: str
    uplink: str


@deprecated(
    "Deprecated, with no successor. Removal not before the first release 6 months after "
    "the release that deprecates it.",
    category=None,
)
@dataclass
class TrafficShapingRule:
    """Holds a traffic shaping rule.

    Includes match criteria and optional DSCP, bandwidth, or priority.

    No capability takes or returns it. Traffic shaping uses
    ``testprotocols.models.ShapingRule``.

    Deprecated, with no successor. Removal not before the first release 6 months after the
    release that deprecates it.
    """

    name: str
    match: Mapping[str, object]  # object: deprecated form kept until removal
    dscp_tag: int | None = None
    bandwidth_limit_kbps: int | None = None
    priority: str | None = None
