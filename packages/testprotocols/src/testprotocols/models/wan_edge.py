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


@dataclass
class SLAPolicy:
    """Holds SLA thresholds for latency, jitter, packet loss and the voice-quality score.

    *name* is the key, one policy per name (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key"): ``SdwanPolicyManager.configure_sla_policy``
    creates the policy ``policy.name`` or updates it in place, and
    ``UplinkSelectionRule.performance_class`` pairs by this key.

    ``None`` in a threshold means that the policy states no such threshold: the device does not
    judge a path by that measure for this policy. ``0`` is a threshold like any other and never
    means "none". Latency and jitter are in milliseconds, 0 or more. Loss is a percentage from 0
    to 100, so ``1`` is one percent. *min_mos* is a minimum, where the other three are maxima: a
    path whose voice-quality score (Mean Opinion Score, MOS) is below it does not meet the
    policy. The score runs from 1 to 5, 5 the best. A figure outside these limits, or one that is
    not a finite number, is a caller error (``ValueError``).

    *unreported_conditions* names each condition by which the device judges or chooses a path
    under this policy and that no field states, in the device's own words, with its value where it
    has one (``remote``, ``hard_limit_app_metrics.max_rtt=100``). The words are sorted, so two
    reads of one policy are equal. The empty tuple means that the thresholds are the whole
    policy. ``None`` for all four thresholds and ``()`` is a policy without any condition; with a
    word it is not. It is not *unreported_matches* of the rule records: it says when a path is
    good enough, not which traffic is meant, and it is no part of the key. How the device
    measures a path is no condition: the driver's docstring names such a setting.
    """

    name: str
    max_latency_ms: float | None = None  # milliseconds; None: no such threshold
    max_jitter_ms: float | None = None  # milliseconds; None: no such threshold
    max_loss_percent: float | None = None  # 0 to 100; None: no such threshold
    min_mos: float | None = field(default=None, kw_only=True)  # 1 to 5, a minimum; None: none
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
