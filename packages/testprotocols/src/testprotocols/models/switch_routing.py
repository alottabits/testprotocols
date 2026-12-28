"""Data models for the vendor-neutral L3 (distribution) switch capabilities.

Composed by ``devices.switch.L3Switch`` (a strict superset of ``L2Switch``).
Reuses ``DhcpMode`` / ``DhcpOption`` / ``DhcpReservation`` from
``models/sdwan_appliance.py`` and ``RouteEntry`` / ``RouteOrigin`` from
``models/wan_edge.py``. ``RoutedInterface`` does not name a VRF (GAPS.md); an
OSPF process is selected by one (``ospf.Ospf``). Vendor neutrality is part of
the contract: no product name, vendor id, or ``native`` bucket appears here.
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
    "OspfAddressFamily",
    "OspfConfig",
    "OspfInterfaceSettings",
    "OspfNeighborState",
    "OspfNeighborStatus",
    "OspfProcess",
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


class OspfAddressFamily(StrEnum):
    """The address family an OSPF process carries: the four for which RFC 5838 assigns OSPFv3
    instance IDs.

    ``NONE``: the process holds no address family. ``UNSTATED``: the device does not say which one,
    for example because it tells the family by an instance ID that RFC 5838 leaves unassigned.
    """

    IPV4_UNICAST = "ipv4_unicast"
    IPV6_UNICAST = "ipv6_unicast"
    IPV4_MULTICAST = "ipv4_multicast"
    IPV6_MULTICAST = "ipv6_multicast"
    NONE = "none"  # the process holds no address family
    UNSTATED = "unstated"  # the device does not say which one


@dataclass(frozen=True, kw_only=True)
class OspfProcess:
    """One OSPF process the device holds, or the part of one that serves one instance and address
    family.

    The members of ``Ospf`` select by ``(vrf, version)``. ``vrf`` is the routing instance it serves,
    ``None`` the main table. ``address_family`` says whose routes it carries: always
    ``IPV4_UNICAST`` for OSPFv2. It is reported and is no argument (``Ospf``, class docstring).
    ``device_id`` is the ID or name the device gives the process, as the device writes it: a label
    for messages and reports. ``None`` means that the family gives its processes none.
    """

    vrf: str | None  # the routing instance; None = the main table
    version: OspfVersion
    address_family: OspfAddressFamily
    device_id: str | None  # a label, never an argument; None = the family gives none


class RedundancyRole(StrEnum):
    """First-hop-redundancy role. ``ACTIVE_ACTIVE`` is a recorded candidate
    (all-active gateways) — added on a driving test, not seeded."""

    PRIMARY = "primary"
    SPARE = "spare"


@dataclass
class RoutedInterface:
    """An L3 interface — SVI, routed port, or loopback.

    ``ip_address`` is the interface IP (the SVI IP for an SVI). ``subnet`` is the network
    that address lies in, as a prefix (``192.0.2.0/24``; ``192.0.2.1/32`` for a host
    address). A read reports it in the standard spelling in every family
    (``docs/archetypes/README.md``, "Reads back"); a write (``set_interface``) accepts any
    valid spelling of the network, ``192.0.2.0/255.255.255.0`` included. A mask alone
    (``255.255.255.0``), a prefix with host bits set, and an ``ip_address`` that does not
    lie in ``subnet`` are caller errors in every family (``ValueError`` before any device
    I/O). A family or interface kind that holds only IPv4 here refuses an IPv6 ``subnet``
    per value. Reuses the appliance DHCP vocabulary via ``InterfaceDhcpConfig``; this record
    carries only the L3 addressing identity, the administrative state and the MTU.

    ``""`` with ``subnet=""`` means the interface holds no primary address, on a read and on a
    write alike (``RoutedInterfaces.set_interface``). Announced: both fields become
    ``str | None``, ``None`` no primary address, on the deprecation path of the other
    empty-string fields; ``""`` means none until then.

    ``enabled`` is the interface's own administrative state. ``False`` means the device holds the
    interface switched off by a setting of the interface itself; ``True`` otherwise, also where the
    interface has no such setting. A sub-interface or logical unit reads its own setting, never the
    physical interface's. It is not whether the interface is up. An address the device holds in a
    row switched off by the row's own setting cannot be stated by the record: the read raises naming
    it ("Ambiguous object"), and a write that would change the row raises the same error. On a
    family that keeps a statement in its configuration without applying it, a switch-off statement
    or an address so held reads as not set: the device itself treats such a statement as absent from
    its active configuration. ``set_interface`` writes it where the interface carries its own
    administrative leaf (every router interface; an SVI on a CLI-managed switch). Where the
    interface's administrative state is its port's (a routed port on an L3 switch),
    ``set_interface`` writes it too: ``SwitchPorts.get_port`` reports the new state as well, and the
    driver's docstring states the shared place. Where it is absent (an SVI on an API-managed
    switch), ``set_interface`` refuses ``False`` per value. ``mtu`` is the configured IP MTU in
    bytes, ``None`` when the device default applies. See SPLITS.md.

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
    enabled: bool = True  # the interface's own administrative state; False = held switched off
    mtu: int | None = None
    secondary_addresses: tuple[str, ...] = ()


@dataclass(frozen=True)
class InterfaceService:
    """A service that holds routed interfaces, as RoutedInterfaces reads it.

    ``name`` is the device's own key of the service. ``enabled`` is the service's own
    administrative state. ``interfaces`` are the routed interfaces it holds, as
    ``RoutedInterfaces.list_interfaces`` names them.
    """

    name: str
    enabled: bool  # the service's own administrative state
    interfaces: tuple[str, ...]


@dataclass
class InterfaceDhcpConfig:
    """Per-interface DHCP server/relay config (reuses appliance DHCP sub-models).

    ``reserved_ranges`` are :class:`ReservedRange` records excluded from the dynamic pool, each
    carrying its optional label. A range the device holds that excludes addresses of the interface's
    pool is reported in ``reserved_ranges`` wherever the family keeps it (in the pool, or as a
    global excluded range inside the pool's subnet); it is written only when the caller lists it,
    and removed by a write that leaves it out or by ``DhcpMode.DISABLED``. ``pool_start`` and
    ``pool_end`` are the first and last dynamic address; ``None`` means the widest range the
    device's own form holds in the pool subnet (*network* when given, otherwise the interface's),
    minus the reserved ranges. Whether that range includes the gateways' own addresses is the
    family's, and the driver's docstring states it. A test that needs exact bounds gives them. Both
    bounds lie inside that subnet: a bound outside it is invalid input, ``ValueError`` before any
    write (with *network* given, before any I/O). Every reserved range must lie inside the bounds: a
    configuration whose range lies wholly or partly outside them is rejected by the driver before
    any write (with ``None`` bounds nothing is outside). A family with no pool-bounds setting raises
    ``NotSupportedError`` before any write when either bound is not ``None``; it never ignores a
    bound.

    In server mode *network* (a CIDR) is the pool's subnet and *gateways* the default gateways the
    server hands out, in order, the first preferred; ``[]`` beside a *network* means that it hands
    out none. In the other modes *network* is ``None`` and *gateways* is ``[]``. A family whose pool
    holds fewer gateways than given refuses the list per value.

    On a family whose server hands out an address of its own where its pool names no gateway, the
    read reports that address. ``[]`` is written there in the form that turns this off, and refused
    per value where the family has no such form.

    With a *network* the driver writes it and *gateways* as the pool and does not check them against
    the interface's address; a family that serves only the interface's own subnet refuses another
    *network* per value. Without a *network* the driver derives the pool from the interface's
    address: the interface's subnet, and the interface's own address as the gateway. ``gateways=[]``
    does not mean "none" there. Gateways without a *network* are invalid input, ``ValueError``
    before any I/O.

    *dns_servers* is ordered, the first preferred. *relay_targets* and *reserved_ranges* are sets:
    their order has no meaning.

    In relay mode *relay_targets* holds the relay server addresses, at least one:
    ``DhcpMode.RELAY`` with an empty list is a caller error, ``ValueError`` before any
    write (``docs/archetypes/README.md``, "Caller error").

    ``enabled`` is the administrative state of the server or relay *mode* names. ``False``
    means the device holds it in its configuration switched off, with the settings the record
    reports; ``True`` otherwise, also on a family whose server or relay has no such switch.
    ``DhcpMode.DISABLED`` means the interface holds no server or relay, and reads
    ``enabled=True``; ``DISABLED`` with ``enabled=False`` is invalid input, ``ValueError``
    before any I/O. A family that cannot switch a server or relay off refuses ``False`` per
    value.

    Deprecated: a server-mode config without a *network*, the pool derived from the interface's
    address; *network* becomes required in server mode. Removal not before the first release 6
    months after the release that deprecates it.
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
    gateways: list[str] = field(default_factory=list[str])  # in order, the first preferred
    enabled: bool = field(default=True, kw_only=True)  # the server's or relay's own state


@dataclass
class OspfInterfaceSettings:
    """Per-interface OSPF participation.

    ``enabled`` is the interface statement's own switch as configured: ``False`` means the
    device holds the statement switched off by its own setting; ``True`` otherwise, also on a
    family whose statement has no such setting. It is not whether adjacencies form
    (``Ospf.get_ospf_neighbors``), and it is independent of ``passive``. A family without the
    switch refuses ``False`` per value. It is not part of what identifies the statement.

    A statement is identified by *interface* and *area* within the configuration, the area compared
    by value. The same pair twice in one request is a caller error (``ValueError``). One interface
    in two areas is two statements; a family that holds an interface in one area only refuses the
    second per value.

    Area IDs are compared by value: ``0`` and ``0.0.0.0`` are one area, and a read gives the dotted
    form.
    """

    interface: str
    area: str
    cost: int | None = None
    passive: bool = False
    enabled: bool = field(default=True, kw_only=True)  # own switch; False = held switched off


@dataclass
class OspfConfig:
    """OSPF configuration, read and written as one record.

    ``Ospf.set_ospf_config`` writes the fields ``get_ospf_config`` reports
    (``docs/archetypes/README.md``, "Read and write reach").

    A family that does not write ``OspfVersion.V3`` refuses it per value
    (``docs/archetypes/README.md``, "Per-value refusal").

    ``enabled=False`` is a process held and switched off. ``Ospf.get_ospf_config`` reads
    ``None`` where the device holds no process of the instance and version selected, and
    ``Ospf.set_ospf_config(None, version=...)`` removes one. The instance is an argument of
    both, not a field.

    *router_id* is the configured router ID only, that process's own, on every family: ``""``
    where none is configured. A driver never reports the ID the device chose in it; the ID the
    process runs with is read through ``Ospf.get_ospf_router_id``. The configured router ID is
    the setting of the OSPF context: on a family whose OSPF instance falls back to a
    device-wide router ID, the field reports the instance's own setting only, and the
    device-wide one is read through ``get_device_router_id`` (``Bgp``), so ``set(get())`` on an
    instance that holds none writes none. On a family whose OSPF holds no router ID of its own,
    the field reads none configured (``""`` until the announced retype) and any other value is
    refused per value, naming ``Bgp.set_device_router_id``.

    Area IDs are compared by value: ``0`` and ``0.0.0.0`` are one area, and a read gives the dotted
    form. *areas* is a set.

    *disabled_areas* lists the areas in *areas* that the device holds switched off by the
    area's own setting, in no particular order (compared as a set); ``[]`` means none, also on a
    family whose areas have no such setting. An area held switched off stays in *areas*. On a
    write, an ID not in *areas* is a caller error (``ValueError``); a family whose areas have no
    such setting, or that derives its areas from its interfaces, refuses a non-empty list per
    value.

    Deprecated: ``""`` as "no router ID" in *router_id*; the field becomes ``str | None``,
    with ``None`` meaning none configured. Until then ``""`` means that. Removal not before
    the first release 6 months after the release that deprecates it.
    """

    enabled: bool
    router_id: str
    version: OspfVersion = OspfVersion.V2
    areas: list[str] = field(default_factory=list[str])
    interfaces: list[OspfInterfaceSettings] = field(default_factory=list[OspfInterfaceSettings])
    disabled_areas: list[str] = field(  # the areas held switched off, compared as a set
        default_factory=list[str], kw_only=True
    )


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

    *secondary_virtual_ips* are the group's virtual addresses beyond *virtual_ip*, which stays
    the primary one where the family names one; the read reports them in no particular order.
    A write replaces the set. A family whose group holds one virtual address reads ``()`` and
    refuses a non-empty set per value. ``()`` means the group holds no further address, never
    "not read" (a family whose cited pages do not show the form: below).

    An IPv6 address in *virtual_ip* or *secondary_virtual_ips* is malformed (``ValueError``) in
    every family.

    *priority* is the group's configured priority number in the family's own scale, as the
    driver's docstring states it with its source. On a read, ``None`` means no priority is
    configured on the group, and the family's default applies. On a family that has no priority
    setting, nothing is configured because nothing can be, so its ``None`` states the same
    thing. On a write:

    - a number is written as given. It agrees with *role* on the family's scale (above the
      family's default for ``PRIMARY``, at or below it for ``SPARE``), or is refused per value
      (``NotSupportedError``, naming the number and the role): the role is read from the number
      on every family, so a disagreeing pair could not read back. A family with no priority
      setting refuses a number per value;
    - ``None`` asks for no number of the caller's. Where the family's default agrees with
      *role*, the group then holds no number (a held one is removed), so a found group with
      none reads back with none. Where it does not (``PRIMARY`` over a default that reads
      ``SPARE``), the driver keeps a held number that agrees with the role and otherwise writes
      the number it maps the role to, which its docstring states: the read then reports that
      number, a normalisation the member states, and the released behaviour of a write that
      gives only a role.

    So ``set(get())`` is exact, and a test that needs a given number passes it.

    *preempt* is whether the group is configured to preempt a lower-priority active member. On
    a read, ``None`` means no preemption is configured on the group, and the family's default
    applies, which the driver's docstring states with its source; on a family that has no
    preemption setting, its ``None`` states the same thing. ``None`` means the same for
    ``priority`` and ``preempt``. On a write, a value is written as given; ``None`` removes a
    configured value, so that the family's default applies, where the cited pages show the
    removal form (otherwise a ``None`` over a configured value is refused per value). A family
    that cannot configure a value equal to its default (on such a family that value is only
    ever the absence of the setting, as off is where no preempt line is held) refuses that
    value per value, naming ``None`` as the way to ask for the default: a written value always
    reads back as written. A family with no preemption setting refuses a value per value.

    *enabled* is the group's own switch as configured: ``False`` means the device holds the group
    switched off by its own setting; ``True`` otherwise, also on a family whose group has no such
    setting. It is not the group's state in the redundancy protocol
    (``GatewayRedundancy.get_group_status``). A family without the switch refuses ``False`` per
    value. It is not part of the key.

    A family whose cited pages do not show a new field's form (a further virtual address, a
    priority, a preemption setting): no released read newly raises for it, save in the one case
    below, and it does not report ``None`` or ``()`` for a value it does not read. Its driver
    parses the value from the output its read already fetches and reports it, with an
    ``unverified:`` mark on the driver's line where no cited page shows the field. Where no
    output the read fetches carries the value, the read raises the no-acknowledgement error
    naming the group and the field. Its write refuses a value per value until the page shows
    the form.

    The three fields after *interface* are required and keyword-only, with no default: a
    construction that does not name them raises ``TypeError``. A test changes a group by reading
    it and writing it back with the changed field.
    """

    group_id: int
    virtual_ip: str
    role: RedundancyRole
    interface: str
    secondary_virtual_ips: tuple[str, ...] = field(kw_only=True)  # further addresses; () = none
    priority: int | None = field(kw_only=True)  # configured number, family's scale; None = none
    preempt: bool | None = field(kw_only=True)  # configured preemption; None = none configured
    enabled: bool = field(default=True, kw_only=True)  # the group's own switch; False = held off


class RedundancyState(StrEnum):
    """This member's state in a redundancy group, as ``GatewayRedundancy.get_group_status``
    reads it.

    ``UNKNOWN``: the driver cannot tell which state applies: the device printed a word the
    driver's mapping does not hold, or says it cannot tell (``docs/archetypes/README.md``,
    "Unrecognised word").

    ``INIT``: the device reports this member neither active nor standby, starting or not taking
    part, and says nothing of why. It is filled from the device's status report only, never from
    a setting; the group's own administrative state is ``RedundancyGroup.enabled``.
    """

    ACTIVE = "active"  # this member answers for the virtual address
    STANDBY = "standby"  # it backs the active member up
    INIT = "init"  # neither active nor standby, as the device reports it
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class RedundancyGroupStatus:
    """Observed state of one redundancy group (read-only).

    *state* is this member's state in the group now; ``RedundancyGroup.role`` is the
    configured side. *active_address* is the interface address of the member that is active
    now: this member's own when it is the active one, ``None`` where the family does not
    print it.

    The priority and preemption in use are not read here: the configured ones are
    ``RedundancyGroup.priority`` and ``RedundancyGroup.preempt``.
    """

    state: RedundancyState
    active_address: str | None  # the address of the member that is active now
