"""CPE gateway records and vocabularies: the WAN connection, the DNS forwarder, the bridge,
the host table, host filtering, automatic port mapping and the USP agent (design §6).

Every record is frozen; every closed set is a ``StrEnum`` whose values are the lower-case
form of the member names, except ``Weekday``, an ``IntEnum`` with ISO numbering. A field
typed ``X | None`` states what its absence means in the record's docstring. Vendor neutrality
is part of the contract: no product name appears in this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time
from enum import IntEnum, StrEnum

from testprotocols.models.firewall import PortMappingProtocol
from testprotocols.models.l2_common import StpMode, StpPortState

# --- The WAN connection -----------------------------------------------------------------


class WanMode(StrEnum):
    """How the WAN connection obtains its address: a lease, a static assignment or a PPPoE
    session. IPoE on a tagged uplink is ``DHCP`` or ``STATIC`` with the ``vlan`` part set.

    ``UNKNOWN``: the device does not state how the connection obtains its address (a family
    that publishes an IP connection without its addressing method), or states a word this
    contract has no member for. A driver reports it and never picks ``DHCP`` or ``STATIC`` in
    its place (``docs/archetypes/README.md``, "Nothing picked", "Unrecognised word"). It is a
    read value: a write may carry it only for a connection that reads ``UNKNOWN``, where it
    leaves the addressing method as the device holds it, so ``set(get())`` sends nothing for
    it; on any other connection it is a caller error (``ValueError``)."""

    DHCP = "dhcp"
    STATIC = "static"
    PPPOE = "pppoe"
    UNKNOWN = "unknown"


class WanIpv6Mode(StrEnum):
    """How the connection obtains its IPv6 address and prefix, or ``DISABLED``."""

    DISABLED = "disabled"
    DHCPV6_PD = "dhcpv6_pd"
    SLAAC = "slaac"
    STATIC = "static"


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
    """The PPPoE session's credentials. *password* is required on a write and ``None`` on
    every read: no family returns a stored secret, and the written value is confirmed by the
    session reaching ``WanStatus.CONNECTED``. *password* is left out of ``repr``.
    *service_name* is ``None`` when the session accepts any access concentrator's service."""

    username: str
    password: str | None = field(repr=False)
    service_name: str | None = None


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
    """The connection's IPv6 part. *requested_prefix_length* is ``None`` unless the mode
    delegates a prefix and a length is requested; *static_address* is ``None`` unless the mode
    is ``STATIC``."""

    mode: WanIpv6Mode
    requested_prefix_length: int | None = None
    static_address: str | None = None


@dataclass(frozen=True)
class WanConnectionConfig:
    """One WAN connection: its *name* (the uplink name ``wan_admin`` takes too), its *mode* and the
    mode-specific parts. A part that does not apply to the mode is ``None``; a configuration
    whose parts contradict its mode is rejected before any write."""

    name: str
    mode: WanMode
    pppoe: PppoeCredentials | None = None
    static: StaticAddressing | None = None
    vlan: WanVlan | None = None
    ipv6: WanIpv6 | None = None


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
    """One name the forwarder answers itself with *address*."""

    name: str
    address: str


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
    *ipv4_address* and *hostname* are ``None`` where the host has none the gateway knows;
    *interface* is ``None`` where the family publishes no interface.

    *attachment* is ``None`` where the gateway does not state how this host attaches (a family
    that publishes the medium for some hosts and leaves it empty for this one reads ``None`` for
    this one; a family that publishes no medium reads ``None`` for every host),
    ``HostAttachment.UNKNOWN`` for a medium word the driver does not recognise, and
    ``HostAttachment.OTHER`` where the gateway states that the host is on a medium outside its
    own list; the three never overlap.
    """

    mac: str
    ipv4_address: str | None
    ipv6_addresses: tuple[str, ...]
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
    """The days and the daily window a block applies on; an *end* before *start* runs past
    midnight."""

    days: frozenset[Weekday]
    start: time
    end: time


@dataclass(frozen=True)
class HostBlock:
    """A per-host block of traffic through the gateway. *mac* is the canonical lowercase
    colon-separated form; *schedule* is ``None`` for a block that applies at all times.

    ``enabled`` is the block's own administrative state: ``False`` means the device holds the
    block switched off; ``True`` otherwise. ``block_host`` writes it; a family whose blocks have
    no such switch reads ``True`` and refuses ``False`` per value."""

    mac: str
    schedule: WeeklySchedule | None = None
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
    """The controller the USP agent connects to. *path* is the WebSocket resource path and
    ``None`` on the other transports, which have none."""

    endpoint_id: str
    transport: UspTransport
    host: str
    port: int
    path: str | None
    tls: bool


@dataclass(frozen=True)
class UspAgentState:
    """The agent's own *endpoint_id*. No reviewed family publishes the agent's connection
    state, so the record carries none."""

    endpoint_id: str
