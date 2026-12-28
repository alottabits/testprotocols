"""CPE gateway records and vocabularies: the WAN connection, the DNS forwarder, the bridge,
the host table, host filtering, automatic port mapping and the USP agent (design §6).

Every record is frozen; every closed set is a ``StrEnum`` whose values are the lower-case
form of the member names, except ``Weekday``, an ``IntEnum`` with ISO numbering, and
``WanKeep`` and ``WanUnreported``, each a plain ``Enum`` that stands beside a name. A field
typed ``X | None`` states what its absence means in the record's docstring. Vendor neutrality
is part of the contract: no product name appears in this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time
from enum import Enum, IntEnum, StrEnum

from testprotocols.models.firewall import PortMappingProtocol
from testprotocols.models.l2_common import StpMode, StpPortState
from testprotocols.models.networking import Secret

# --- The WAN connection -----------------------------------------------------------------


class WanMode(StrEnum):
    """How the WAN connection is to obtain its address: the request enum. IPoE on a tagged
    uplink is ``DHCP`` or ``STATIC`` with the ``vlan`` part set.

    ``AS_HELD`` keeps the addressing method the connection holds, whatever it is, with that
    method's own parts; nothing is sent for them. It is a choice of the caller, not a
    cannot-tell member."""

    DHCP = "dhcp"
    STATIC = "static"
    PPPOE = "pppoe"
    AS_HELD = "as_held"  # keep the method the connection holds; nothing is sent for it


class WanModeKind(StrEnum):
    """How the WAN connection obtains its address, as read: the result enum.

    ``UNKNOWN``: the device does not state how the connection obtains its address (a family
    that publishes an IP connection without its addressing method), or states a word this
    contract has no member for. A driver reports it and never picks ``DHCP`` or ``STATIC`` in
    its place (``docs/archetypes/README.md``, "Nothing picked", "Unrecognised word"). Until each
    has a member of its own, ``UNKNOWN`` also stands for two states a device does report: IPv4
    switched off, and IPv4 carried over IPv6 (DS-Lite)."""

    DHCP = "dhcp"
    STATIC = "static"
    PPPOE = "pppoe"
    UNKNOWN = "unknown"  # not stated, or no member for what is stated


class WanIpv6Mode(StrEnum):
    """How the connection is to obtain its IPv6 address and prefix: the request enum.

    ``DISABLED`` switches off the IPv6 part the connection holds and keeps it; to have no IPv6
    part, the connection's *ipv6* is ``None``. ``AS_HELD`` keeps the IPv6 part the connection
    holds, whatever it is; nothing is sent for the method."""

    DISABLED = "disabled"  # switch the held part off, and keep it
    DHCPV6_PD = "dhcpv6_pd"
    SLAAC = "slaac"
    STATIC = "static"
    AS_HELD = "as_held"  # keep the IPv6 part the connection holds


class WanIpv6ModeKind(StrEnum):
    """How the connection obtains its IPv6 address and prefix, as read: the result enum.

    ``UNKNOWN``: the device does not state the method, or does not state whether IPv6 is
    configured at all, or states a word this contract has no member for. An IPv6 address in use
    does not say how it was obtained, and a word that names only the link the method runs over
    does not either: a driver reports ``UNKNOWN`` and never picks a method. Until each has a
    member of its own, ``UNKNOWN`` also stands for two states a device does report: IPv6 in a
    tunnel, and a DHCPv6 address without a prefix.

    ``DISABLED``: the connection holds an IPv6 part that is switched off. A connection with no
    IPv6 part has *ipv6* ``None``. Both are IPv6 off for traffic: a test that asserts "off"
    accepts both. ``DISABLED`` does not name the method the part has: a test that writes a
    method over it cannot restore the earlier one through the contract."""

    DISABLED = "disabled"  # a part is held, switched off
    DHCPV6_PD = "dhcpv6_pd"
    SLAAC = "slaac"
    STATIC = "static"
    UNKNOWN = "unknown"  # not stated, or no member for what is stated


class WanKeep(Enum):
    """What a write says for a part it leaves alone: the tag, the PPPoE service name and the
    interface beneath the connection.

    A plain ``Enum``, not a ``StrEnum``: it never compares equal to a name. ``AS_HELD`` keeps
    the part as the device holds it, whatever that is; nothing is sent for it. Where nothing is
    held, as for a connection the device does not hold, it is a ``KeyError``."""

    AS_HELD = "as_held"  # keep the part as the device holds it


class WanUnreported(Enum):
    """What a read says for a part the family does not publish, or whose place on the device is
    not established: the tag, the PPPoE service name and the interface beneath the connection.

    A plain ``Enum``, for the reason of ``WanKeep``. It never means "none": an untagged
    connection, a session that takes any service and a connection over no interface read
    ``None``. A write that carries it is malformed (``ValueError``)."""

    NOT_REPORTED = "not_reported"  # the device does not state the part


class WanStatus(StrEnum):
    """The connection's status, the TR-181 connection-status set plus ``UNKNOWN``; a family
    with its own words maps them onto this set.

    ``UNKNOWN``: the device printed a status this contract has no member for; a driver maps a
    word it does not recognise to ``UNKNOWN``: it never raises for it and never reports it as
    another status. A reply carrying no status at all still raises.
    """

    UNCONFIGURED = "unconfigured"
    CONNECTING = "connecting"
    AUTHENTICATING = "authenticating"
    CONNECTED = "connected"
    DISCONNECTING = "disconnecting"
    DISCONNECTED = "disconnected"
    UNKNOWN = "unknown"


class ProvisioningMode(StrEnum):
    """Which address families the connection is provisioned for."""

    IPV4 = "ipv4"
    IPV6 = "ipv6"
    DUAL_STACK = "dual_stack"


@dataclass(frozen=True)
class PppoeCredentials:
    """The PPPoE session's credentials as a write takes them. *password* is a ``Secret`` in the
    form ``CLEAR`` or ``DEVICE_STORED``. A family with no input form for stored text refuses
    ``DEVICE_STORED`` per value (``NotSupportedError``); ``UNREADABLE`` is malformed
    (``ValueError``). A caller who does not have the password keeps the held credentials with
    ``WanMode.AS_HELD``. *password* is left out of ``repr``. *service_name* is ``None`` when the
    session accepts any access concentrator's service; ``WanKeep.AS_HELD`` keeps the held
    one."""

    username: str
    password: Secret = field(repr=False)
    service_name: str | WanKeep | None = None


@dataclass(frozen=True)
class HeldPppoeCredentials:
    """The PPPoE session's credentials as the reads return them. *password* is a ``Secret`` in
    the form the family gives it (``CLEAR``, ``DEVICE_STORED`` or ``UNREADABLE``), and is left
    out of ``repr``. *service_name* is ``None`` when the session accepts any access
    concentrator's service, and ``WanUnreported.NOT_REPORTED`` where the family does not publish
    it. ``testoperations.wan_connection.restore_request`` gives the credentials that write them
    back."""

    username: str
    password: Secret = field(repr=False)
    service_name: str | WanUnreported | None = field(kw_only=True)  # always stated


@dataclass(frozen=True)
class StaticAddressing:
    """The static assignment: *address*, *prefix_length* and *gateway* are required;
    *dns_servers* are the resolvers the connection supplies in place of a lease's, empty when
    the forwarder's own upstreams are to serve."""

    address: str
    prefix_length: int
    gateway: str
    dns_servers: tuple[str, ...] = ()


@dataclass(frozen=True)
class WanVlan:
    """The tag the uplink carries; *priority* is ``None`` when no priority is set."""

    vlan_id: int
    priority: int | None = None


@dataclass(frozen=True)
class WanIpv6:
    """The connection's IPv6 part as a write takes it. *requested_prefix_length* is ``None``
    unless the mode is ``DHCPV6_PD`` and a length is requested; *static_address* is required
    under ``STATIC`` and ``None`` otherwise. Under ``AS_HELD`` and ``DISABLED`` both are
    ``None``."""

    mode: WanIpv6Mode
    requested_prefix_length: int | None = None
    static_address: str | None = None


@dataclass(frozen=True)
class HeldWanIpv6:
    """The connection's IPv6 part as the reads return it. *requested_prefix_length* is ``None``
    unless the mode is ``DHCPV6_PD`` and a length is requested. *static_address* is ``None``
    unless the mode is ``STATIC``, and also under ``STATIC`` where the device states no
    address."""

    mode: WanIpv6ModeKind
    requested_prefix_length: int | None = None
    static_address: str | None = None


@dataclass(frozen=True)
class WanConnectionConfig:
    """One WAN connection as a write takes it: its *name* (the uplink name ``wan_admin`` takes
    too), its *mode* and the mode-specific parts. A part that does not apply to the mode is
    ``None``, and under ``WanMode.AS_HELD`` both ``pppoe`` and ``static`` are; a configuration
    whose parts contradict its mode is rejected before any write. *vlan* ``None`` is an untagged
    uplink, and ``WanKeep.AS_HELD`` keeps the tag as held. *ipv6* ``None`` is no IPv6 part.
    *lower_interface* is the interface the connection is to run over, by the device's own name:
    beneath the tag of *vlan*, and beneath the PPPoE client. Every request states it: a name,
    ``None`` for a connection over no interface, or ``WanKeep.AS_HELD``."""

    name: str
    mode: WanMode
    pppoe: PppoeCredentials | None = None
    static: StaticAddressing | None = None
    vlan: WanVlan | WanKeep | None = None
    ipv6: WanIpv6 | None = None
    lower_interface: str | WanKeep | None = field(kw_only=True)  # always stated


@dataclass(frozen=True)
class HeldWanConnection:
    """One WAN connection as the reads return it. *pppoe* is filled exactly when *mode* is
    ``PPPOE``, *static* exactly when it is ``STATIC``. *vlan* ``None`` is an untagged uplink.
    *ipv6* ``None``: the connection has no IPv6 part; one it holds switched off reads
    ``WanIpv6ModeKind.DISABLED``. Both are IPv6 off for traffic.
    *lower_interface* is the interface the connection runs over, by the device's own name:
    beneath the tag of *vlan*, and beneath the PPPoE client; ``None`` is a connection over no
    interface. A tag or an interface the device does not state is
    ``WanUnreported.NOT_REPORTED``, never ``None``.
    ``testoperations.wan_connection.restore_request`` gives the request that writes it back."""

    name: str
    mode: WanModeKind
    pppoe: HeldPppoeCredentials | None = None
    static: StaticAddressing | None = None
    vlan: WanVlan | WanUnreported | None = None
    ipv6: HeldWanIpv6 | None = None
    lower_interface: str | WanUnreported | None = field(kw_only=True)  # always stated


@dataclass(frozen=True)
class WanConnectionState:
    """The observed state of a WAN session, always filled by a read: a gateway's connection or
    a router's PPP-negotiated interface (``WanSession.get_wan_state``).

    *status* is the family's printed status mapped onto ``WanStatus``. An address is ``None``
    only while its address family is not provisioned or *status* is anything but
    ``CONNECTED``, and *dns_servers* is then empty: while it is ``CONNECTED`` the address of
    each provisioned family is filled, on a router from the interface's own address read
    where the session read prints none. *dns_servers* are the resolvers the session supplies
    (a lease's or ``StaticAddressing.dns_servers``), not the forwarder's configured upstreams,
    and empty where the family prints none. *lease_remaining_s* is ``None`` where the family
    publishes no lease time; *provisioning_mode* follows the addresses filled, ``None`` only
    while neither family of addresses is up; *uptime_s* is ``None`` where the family prints
    no session uptime.

    *admin_enabled* is the connection's administrative state, the setting
    ``WanLinkAdmin.bring_wan_down`` writes, with the meanings of
    ``UplinkStatus.admin_enabled``. *status* stays the session's state.
    """

    status: WanStatus
    ipv4_address: str | None
    ipv4_gateway: str | None
    dns_servers: tuple[str, ...]
    lease_remaining_s: int | None
    ipv6_address: str | None
    delegated_prefix: str | None
    provisioning_mode: ProvisioningMode | None
    uptime_s: int | None
    admin_enabled: bool | None = field(default=None, kw_only=True)  # the connection's own setting


# --- The DNS forwarder --------------------------------------------------------------------


@dataclass(frozen=True)
class DnsUpstream:
    """One configured upstream of the forwarder. *domain* names the suffix the upstream
    serves; ``None`` is the default upstream for every name."""

    address: str
    port: int = 53
    domain: str | None = None


@dataclass(frozen=True)
class DnsHostOverride:
    """One name the forwarder answers itself with *address*. *name* and *address* together identify
    the override: one name with two addresses is two overrides.

    ``enabled`` is the override's own administrative state: ``False`` means the device holds the
    override switched off; ``True`` otherwise. *match_subdomains* is ``True`` where the override
    also answers every name below *name*, at any depth, unless another entry of the device answers
    that name; it is ``False`` where the override answers *name* alone. A family that has no form
    for a value of either field refuses it per value and never reads it.
    """

    name: str
    address: str
    enabled: bool = field(default=True, kw_only=True)  # the override's own state
    match_subdomains: bool = field(default=False, kw_only=True)  # names below it too


# --- The bridge ---------------------------------------------------------------------------


class BridgeMemberKind(StrEnum):
    """What kind of interface a bridge member is."""

    PORT = "port"
    WIRELESS_NETWORK = "wireless_network"


@dataclass(frozen=True)
class BridgeMember:
    """One bridge member by *name* and *kind*, the member's key (``L2Bridge.add_member``,
    ``remove_member``).

    A ``BridgeMember`` of kind ``WIRELESS_NETWORK`` is named by the ``WifiBss`` name
    (``WifiBss.create_bss(name)``); one of kind ``PORT`` by the port's name as the family names it.
    """

    name: str
    kind: BridgeMemberKind


@dataclass(frozen=True)
class BridgeConfig:
    """One bridge. *stp_mode* on a write (``L2Bridge.create_bridge``): ``StpMode.OFF``
    disables spanning tree on the bridge, ``None`` leaves the family's default as the device
    sets it, and ``StpMode.UNKNOWN`` is a caller error (``ValueError``), raised before any
    write; on a read it is the cannot-tell member, and ``None`` keeps "not reported". The
    record carries no membership and no address: ``add_member`` and ``remove_member`` own
    membership, ``interface_dhcp`` owns the address on the bridge."""

    name: str
    stp_mode: StpMode | None = None


@dataclass(frozen=True)
class BridgeMemberState:
    """One member's observed state; *stp_state* and *link_up* are each ``None`` where the
    family publishes no such state."""

    member: BridgeMember
    stp_state: StpPortState | None
    link_up: bool | None


# --- The host table -----------------------------------------------------------------------


class HostAttachment(StrEnum):
    """How a host attaches to the gateway, as ``LanHost.attachment`` reads it.

    A medium a reviewed family documents is a member of its own; ``USB``, ``XPON`` and
    ``THREAD`` are members by the maintainer's decision of 2026-12-09, each the medium of a
    layer-1 interface table of the standard device data model that a host's interface reference
    can name (``docs/architecture/cpe-gateway-protocol-design.md``, the 2026-12-09 delta); no
    other table of that model is admitted by it. Each is named for the medium where the word
    fixes one, so two standards on one medium share it (both powerline standards are
    ``POWERLINE``), and otherwise for the standard: ``HPNA`` and ``G_HN`` each run over more
    than one kind of home wiring and the word does not say which. ``UNKNOWN``: a word the driver
    does not recognise, and nothing else (``docs/archetypes/README.md``, "Unrecognised word").
    ``OTHER``: the gateway states, in a word the driver recognises, that the host is on a medium
    outside the list it can name, a closed remaining case (``docs/proposals/README.md``,
    question 12, *Values carry their meaning*); it is never used for a device word the enum
    lacks, which gets its own member by a later proposal or a maintainer's decision; until then
    the driver's mapping does not hold the word, so it reads ``UNKNOWN``, listed with the driver
    as a check (as ``RouteOrigin`` states it). ``None`` on ``LanHost.attachment`` has one
    meaning, at the grain of the host: the gateway does not state how this host attaches.
    """

    ETHERNET = "ethernet"
    WIFI = "wifi"
    POWERLINE = "powerline"  # over the mains wiring (HomePlug, UPA)
    MOCA = "moca"  # over coaxial cable (MoCA)
    HPNA = "hpna"  # by HomePNA (ITU-T G.9954); phone or coaxial wiring, which is not stated
    G_HN = "g_hn"  # by ITU-T G.hn over home wiring; which wiring is not stated
    USB = "usb"  # over a USB link
    XPON = "xpon"  # over a passive optical network interface
    THREAD = "thread"  # by Thread, over IEEE 802.15.4 radio
    OTHER = "other"  # the gateway states a medium outside the list it can name
    UNKNOWN = "unknown"  # a word the driver does not recognise, and nothing else


@dataclass(frozen=True)
class LanHost:
    """One host the gateway knows. *mac* is the canonical lowercase colon-separated form.

    *ipv4_addresses* and *ipv6_addresses* are every address the gateway knows for the host, each
    once, in no meaningful order: compare them as sets. An empty tuple means the gateway knows none
    for this host. *ipv6_addresses* is ``None`` where the family publishes no IPv6 address of any
    host. *hostname* is ``None`` where the host has none the gateway knows; *interface* is ``None``
    where the family publishes no interface.

    *attachment* is ``None`` where the gateway does not state how this host attaches (a family
    that publishes the medium for some hosts and leaves it empty for this one reads ``None`` for
    this one; a family that publishes no medium reads ``None`` for every host),
    ``HostAttachment.UNKNOWN`` for a medium word the driver does not recognise, and
    ``HostAttachment.OTHER`` where the gateway states that the host is on a medium outside its
    own list; the three never overlap.
    """

    mac: str
    ipv4_addresses: tuple[str, ...]  # empty = the gateway knows none
    ipv6_addresses: tuple[str, ...] | None  # None = the family publishes none for any host
    hostname: str | None
    attachment: HostAttachment | None
    interface: str | None
    active: bool


# --- Host filtering -----------------------------------------------------------------------


class Weekday(IntEnum):
    """A day of the week, ISO numbered (Monday is 1, Sunday is 7)."""

    MONDAY = 1
    TUESDAY = 2
    WEDNESDAY = 3
    THURSDAY = 4
    FRIDAY = 5
    SATURDAY = 6
    SUNDAY = 7


@dataclass(frozen=True)
class WeeklySchedule:
    """The days and the daily window a block applies on. *days* are the days the window starts on.
    An *end* before *start* runs past midnight, and an *end* equal to *start* is 24 hours. The
    record holds no check: a driver given empty *days* raises ``ValueError``.
    """

    days: frozenset[Weekday]
    start: time
    end: time


@dataclass(frozen=True)
class HostBlock:
    """A per-host block of traffic through the gateway. *mac* is the canonical lowercase
    colon-separated form. *schedules* are the weekly windows the block applies in; the empty set is
    a block that applies at all times.

    *schedules* states the times at which the host is blocked, whatever entries the device holds
    them in. A read reports them in one form: times that overlap or adjoin are one run; a run of at
    most 24 hours is one window, and a longer one is split every 24 hours from its start; windows
    with the same start and end are one ``WeeklySchedule`` with all their days; and windows that
    cover the whole week read as the empty set. A write accepts any set of windows and compares the
    times, not the windows.

    ``enabled`` is the block's own administrative state: ``False`` means the device holds the
    block switched off; ``True`` otherwise. ``block_host`` writes it; a family whose blocks have
    no such switch reads ``True`` and refuses ``False`` per value."""

    mac: str
    schedules: frozenset[WeeklySchedule] = frozenset()  # empty = at all times
    enabled: bool = True


# --- Automatic port mapping ---------------------------------------------------------------


class AutoMappingProtocol(StrEnum):
    """A protocol by which a LAN host requests its own port mapping."""

    UPNP_IGD = "upnp_igd"
    PCP = "pcp"
    NAT_PMP = "nat_pmp"


@dataclass(frozen=True)
class AutoPortMappingEntry:
    """One mapping a LAN host requested. *origin* is ``None`` where the family does not say
    which protocol created the mapping; *lease_remaining_s* is ``None`` for a mapping without
    a lease or where the family publishes none; *description* is ``None`` where the host gave
    none."""

    external_port: int
    protocol: PortMappingProtocol
    internal_host: str
    internal_port: int
    origin: AutoMappingProtocol | None
    lease_remaining_s: int | None
    description: str | None


# --- The USP agent ------------------------------------------------------------------------


class UspTransport(StrEnum):
    """The message transport between the USP agent and its controller."""

    WEBSOCKET = "websocket"
    MQTT = "mqtt"
    STOMP = "stomp"


@dataclass(frozen=True)
class UspController:
    """One controller of the USP agent. *endpoint_id* is the controller's endpoint identifier and
    the key, compared as written. *path* is the WebSocket resource path and ``None`` on the other
    transports, which have none.

    ``enabled`` is the controller's own administrative state: ``False`` means the device holds the
    controller switched off; ``True`` otherwise. A family whose controllers have no such switch
    reads ``True`` and refuses ``False`` per value.

    The credentials the agent uses with the controller, and the rights the controller has on the
    device, are not reported; the driver's docstring names those the family holds.
    """

    endpoint_id: str  # the key
    transport: UspTransport
    host: str
    port: int
    path: str | None
    tls: bool
    enabled: bool = field(default=True, kw_only=True)  # the controller's own state


@dataclass(frozen=True)
class UspAgentState:
    """The agent's own *endpoint_id*. No reviewed family publishes the agent's connection
    state, so the record carries none."""

    endpoint_id: str
