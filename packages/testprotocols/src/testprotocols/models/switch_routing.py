"""Data models for the vendor-neutral L3 (distribution) switch capabilities.

Composed by ``devices.switch.L3Switch`` (a strict superset of ``L2Switch``).
Reuses ``DhcpMode`` / ``DhcpOption`` / ``DhcpReservation`` from
``models/sdwan_appliance.py`` and ``RouteEntry`` / ``RouteOrigin`` from
``models/wan_edge.py``. Scope is the **default VRF** — multi-VRF is deferred
(GAPS.md). Vendor neutrality is part of the contract: no product name, vendor id,
or ``native`` bucket appears here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from testprotocols.models.sdwan_appliance import (
    DhcpMode,
    DhcpOption,
    DhcpReservation,
    ReservedRange,
    UptimeStart,
)
from testprotocols.models.wan_edge import RouteOrigin  # re-export

__all__ = [
    "DhcpMode",
    "InterfaceDhcpConfig",
    "InterfaceMode",
    "OspfConfig",
    "OspfInterfaceSettings",
    "OspfNeighborState",
    "OspfNeighborStatus",
    "OspfVersion",
    "RedundancyGroup",
    "RedundancyGroupStatus",
    "RedundancyRole",
    "RedundancyState",
    "ReservedRange",
    "RouteOrigin",
    "RoutedInterface",
    "UptimeStart",
]


class InterfaceMode(StrEnum):
    """L3 interface kind."""

    SVI = "svi"
    ROUTED = "routed"
    LOOPBACK = "loopback"


class OspfVersion(StrEnum):
    """Seeded standardized OSPF versions. ``OspfNetworkType`` / ``OspfAreaType``
    grow on evidence (open taxonomy)."""

    V2 = "v2"
    V3 = "v3"


class RedundancyRole(StrEnum):
    """First-hop-redundancy role. ``ACTIVE_ACTIVE`` is a recorded candidate
    (all-active gateways) — added on a driving test, not seeded."""

    PRIMARY = "primary"
    SPARE = "spare"


@dataclass
class RoutedInterface:
    """An L3 interface — SVI, routed port, or loopback.

    ``ip_address`` is the interface IP (the SVI IP for an SVI); ``""`` with ``subnet=""``
    means the interface holds no primary address, on a read and on a write alike
    (``RoutedInterfaces.set_interface``). Announced: both fields become ``str | None``, ``None``
    no primary address, on the deprecation path of the other empty-string fields; ``""`` means
    none until then. ``subnet`` is the network
    that address lies in, as a prefix (``192.0.2.0/24``; ``192.0.2.1/32`` for a host
    address). A read reports it in the standard spelling in every family
    (``docs/archetypes/README.md``, "Reads back"); a write (``set_interface``) accepts any
    valid spelling of the network, ``192.0.2.0/255.255.255.0`` included. A mask alone
    (``255.255.255.0``), a prefix with host bits set, and an ``ip_address`` that does not
    lie in ``subnet`` are caller errors in every family (``ValueError`` before any device
    I/O). A family or interface kind that holds only IPv4 here refuses an IPv6 ``subnet``
    per value. Reuses the
    appliance DHCP vocabulary via ``InterfaceDhcpConfig``; this record carries only the
    L3 addressing identity, the administrative state and the MTU.

    ``enabled`` is the interface's administrative state. ``set_interface`` writes it
    where the interface carries its own administrative leaf (every router interface; an
    SVI on a CLI-managed switch). Where the interface's administrative state is its
    port's (a routed port on an L3 switch) or absent (an SVI on an API-managed switch),
    ``set_interface`` refuses per value an ``enabled`` that differs from what the device
    holds, and ``SwitchPorts.set_port`` is the lever. On a family whose routed interfaces
    sit in a service with an administrative state of its own, ``enabled`` is the interface's
    own state only, and the service's is ``RoutedInterfaces.list_interface_services``.
    ``mtu`` is the configured IP MTU in bytes, ``None`` when the device default applies.
    See SPLITS.md.

    ``secondary_addresses`` are the interface's further addresses, each
    ``"address/prefix-length"``; ``ip_address`` and ``subnet`` stay the primary. A write
    (``RoutedInterfaces.set_interface``) replaces the set; the read reports it in no
    particular order. A family or interface kind that cannot hold one refuses a non-empty
    tuple per value. On a family whose addresses are equal rows with no primary flag, the
    driver's existing rule for the primary decides.
    """

    name: str
    mode: InterfaceMode
    ip_address: str
    subnet: str
    vlan_id: int | None = None
    enabled: bool = True
    mtu: int | None = None
    secondary_addresses: tuple[str, ...] = ()


@dataclass(frozen=True)
class InterfaceService:
    """A service that holds routed interfaces, as RoutedInterfaces reads it.

    ``name`` is the device's own key of the service. ``enabled`` is its administrative state,
    which the interfaces it holds share. ``interfaces`` are the routed interfaces it holds, as
    ``RoutedInterfaces.list_interfaces`` names them.
    """

    name: str
    enabled: bool
    interfaces: tuple[str, ...]


@dataclass
class InterfaceDhcpConfig:
    """Per-interface DHCP server/relay config (reuses appliance DHCP sub-models).

    ``reserved_ranges`` are :class:`ReservedRange` records excluded from the
    dynamic pool, each carrying its optional label. ``pool_start`` and
    ``pool_end`` are the first and last dynamic address; ``None`` means the
    whole pool subnet (*network* when given, otherwise the interface's)
    minus the reserved ranges. Both bounds lie inside that subnet: a bound
    outside it is invalid input, ``ValueError`` before any write (with
    *network* given, before any I/O). Every reserved range must lie inside
    the bounds: a configuration whose range lies wholly or partly outside
    them is rejected by the driver before any write (with ``None`` bounds
    nothing is outside). A family with no pool-bounds setting
    raises ``NotSupportedError`` before any write when either bound is not
    ``None``; it never ignores a bound.

    In server mode *network* (a CIDR) is the pool's subnet and *gateway* the default
    gateway the server hands out; they are ``None`` in the other modes. When both are given
    the driver writes them as the pool and does not check them against the interface's
    address; a family that serves only the interface's own subnet refuses another *network*
    per value. When they are absent the driver derives the pool from the interface's address.
    Both or neither: one given without the other is invalid input, ``ValueError`` before any
    I/O.

    In relay mode *relay_targets* holds the relay server addresses, at least one:
    ``DhcpMode.RELAY`` with an empty list is a caller error, ``ValueError`` before any
    write (``docs/archetypes/README.md``, "Caller error").

    Deprecated: a server-mode config without *network* and *gateway*, the pool derived from
    the interface's address; the two fields become required in server mode. Removal not
    before the first release 6 months after the release that deprecates it.
    """

    interface: str
    mode: DhcpMode = DhcpMode.DISABLED
    lease_seconds: int = 86400
    dns_servers: list[str] = field(default_factory=list[str])
    options: list[DhcpOption] = field(default_factory=list[DhcpOption])
    reservations: list[DhcpReservation] = field(default_factory=list[DhcpReservation])
    reserved_ranges: list[ReservedRange] = field(default_factory=list[ReservedRange])
    relay_targets: list[str] = field(default_factory=list[str])
    pool_start: str | None = None
    pool_end: str | None = None
    network: str | None = None
    gateway: str | None = None


@dataclass
class OspfInterfaceSettings:
    """Per-interface OSPF participation."""

    interface: str
    area: str
    cost: int | None = None
    passive: bool = False


@dataclass
class OspfConfig:
    """OSPF configuration, read and written as one record.

    ``Ospf.set_ospf_config`` writes the fields ``get_ospf_config`` reports
    (``docs/archetypes/README.md``, "Read and write reach").

    A family that does not write ``OspfVersion.V3`` refuses it per value
    (``docs/archetypes/README.md``, "Per-value refusal").

    Deprecated: ``""`` as "no router ID" in *router_id*; the field becomes ``str | None``,
    with ``None`` meaning the device chooses or publishes none. Until then ``""`` means
    that; a device that chooses a router ID reports it on a read. Removal not before the
    first release 6 months after the release that deprecates it.
    """

    enabled: bool
    router_id: str
    version: OspfVersion = OspfVersion.V2
    areas: list[str] = field(default_factory=list[str])
    interfaces: list[OspfInterfaceSettings] = field(default_factory=list[OspfInterfaceSettings])


class OspfNeighborState(StrEnum):
    """State of an OSPF neighbour.

    The RFC 2328 neighbour states, seeded whole: a protocol-standard vocabulary, not a
    vendor taxonomy. ``UNKNOWN`` is a printed state that maps to none of these.
    """

    DOWN = "down"
    ATTEMPT = "attempt"
    INIT = "init"
    TWO_WAY = "two_way"
    EXSTART = "exstart"
    EXCHANGE = "exchange"
    LOADING = "loading"
    FULL = "full"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class OspfNeighborStatus:
    """Observed state of one OSPF neighbour (read-only).

    *state* is the neighbour state alone, without a designated-router role.
    *uptime_seconds* is ``None`` while the adjacency is not established, and where the
    family prints no such time. Otherwise it is the up time the family prints for the
    neighbour, and *uptime_start* says what started its clock. *uptime_start* is set exactly
    when *uptime_seconds* is set and is ``None`` together with it; a driver never fills
    *uptime_seconds* without it, never derives the time, and reports
    ``UptimeStart.ESTABLISHED`` only where the family's documentation states that start. A
    comparison of two reads of the same neighbour for "was it lost in between" holds for
    ``ESTABLISHED`` and ``EARLIER``; for ``UNSTATED`` it rests on the family restarting that
    clock on a loss, which the documentation does not state. *address* and *interface* are
    each ``None`` where the family does not print them.
    """

    router_id: str
    address: str | None  # the neighbour's interface address
    interface: str | None  # the local interface the adjacency is on
    state: OspfNeighborState
    uptime_seconds: int | None  # seconds on the clock uptime_start names
    uptime_start: UptimeStart | None = None


@dataclass
class RedundancyGroup:
    """A first-hop-redundancy group — virtual IP + role on an interface.

    Behaviour is asserted via virtual-IP + role, not raw VRRP/HSRP internals.

    ``""`` in *virtual_ip* or *interface* is "none": on a read, a group that prints no
    virtual address (or no interface), or a pair whose standby member holds none; on a write
    (``GatewayRedundancy.set_group``), a group holding none where the family can hold one,
    refused per value elsewhere (``docs/archetypes/README.md``, "Per-value refusal").

    Deprecated: ``""`` as "none" in *virtual_ip* and *interface*; the fields become
    ``str | None``, with ``None`` meaning none: on a write (``GatewayRedundancy.set_group``),
    ``None`` writes a group holding none where the family can hold one, and is refused per
    value elsewhere. Removal not before the first release 6 months after the release that
    deprecates it.
    """

    group_id: int
    virtual_ip: str
    role: RedundancyRole
    interface: str


class RedundancyState(StrEnum):
    """This member's state in a redundancy group, as ``GatewayRedundancy.get_group_status``
    reads it.

    ``UNKNOWN``: the driver cannot tell which state applies: the device printed a word the
    driver's mapping does not hold, or says it cannot tell (``docs/archetypes/README.md``,
    "Unrecognised word").
    """

    ACTIVE = "active"  # this member answers for the virtual address
    STANDBY = "standby"  # it backs the active member up
    INIT = "init"  # any state before active or standby (starting, interface down)
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class RedundancyGroupStatus:
    """Observed state of one redundancy group (read-only).

    *state* is this member's state in the group now; ``RedundancyGroup.role`` is the
    configured side. *active_address* is the interface address of the member that is active
    now: this member's own when it is the active one, ``None`` where the family does not
    print it.
    """

    state: RedundancyState
    active_address: str | None  # the address of the member that is active now
