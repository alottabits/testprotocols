"""Data models for the vendor-neutral L2 (access) switch capabilities.

Field value-vocabularies are normalized ``StrEnum`` types owned here; records are
plain ``@dataclass``es composing them. Shared STP/FDB vocab lives in
``models/l2_common.py``; rule action/protocol enums are reused from
``models/sdwan_appliance.py``. Vendor neutrality is part of the contract — no
product name, vendor id, or ``native`` bucket appears in this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from testprotocols.models.l2_common import StpGuard
from testprotocols.models.ports import PortRange
from testprotocols.models.sdwan_appliance import RuleAction, RuleProtocol


class PortMode(StrEnum):
    """Switchport framing mode.

    ``ACCESS`` and ``TRUNK`` are universal — all managed-switch drivers must support them.
    ``ROUTED`` models a routed / "no-switchport" physical port and is only meaningful on
    an L3 switch; an L2-only driver raises unsupported-capability if asked to set it.
    """

    ACCESS = "access"
    TRUNK = "trunk"
    ROUTED = "routed"  # routed / no-switchport port; L3Switch only


class PortAdminState(StrEnum):
    """Administrative enable/disable state of a port."""

    ENABLED = "enabled"
    DISABLED = "disabled"


class LinkState(StrEnum):
    """Observed per-port link state."""

    UP = "up"
    DOWN = "down"
    DISABLED = "disabled"


class Duplex(StrEnum):
    """Port duplex mode (full, half, or auto-negotiated)."""

    FULL = "full"
    HALF = "half"
    AUTO = "auto"


class AggregationMode(StrEnum):
    """Link-aggregation negotiation mode (LACP or static)."""

    LACP = "lacp"
    STATIC = "static"


class PoeStatus(StrEnum):
    """Observed Power-over-Ethernet delivery state for a port."""

    DELIVERING = "delivering"
    DISABLED = "disabled"
    FAULT = "fault"
    SEARCHING = "searching"
    OFF = "off"


class PoePriority(StrEnum):
    """PoE port priority used when total power budget is constrained."""

    CRITICAL = "critical"
    HIGH = "high"
    LOW = "low"


class AccessPolicyType(StrEnum):
    """Port-level admission-control policy (open, MAC-based, or 802.1X)."""

    OPEN = "open"
    MAC_ALLOW_LIST = "mac_allow_list"
    STICKY_MAC = "sticky_mac"
    DOT1X = "dot1x"


class AclDirection(StrEnum):
    """Direction in which a port ACL is applied."""

    INGRESS = "ingress"
    EGRESS = "egress"


class ManagementService(StrEnum):
    """A device's own management service an ACL can be bound to.

    The contract's own neutral set, not a device's vocabulary: a service only
    one vendor offers cannot be expressed, by design. SCP and SFTP ride on SSH;
    a web interface is HTTP and HTTPS.
    """

    SSH = "ssh"
    TELNET = "telnet"
    HTTP = "http"
    HTTPS = "https"
    NETCONF = "netconf"
    RESTCONF = "restconf"
    SNMP = "snmp"


@dataclass(frozen=True)
class InterfaceBinding:
    """A port or a routed (L3) interface, by name.

    The name is not empty and is none of the binding forms' reserved spellings
    (``vlan:…``, ``management``, ``management:…``), so it never reads back as
    another binding; a driver refuses such a name, before any device I/O.
    """

    name: str


@dataclass(frozen=True)
class VlanBinding:
    """A VLAN; ``vlan_id`` is 1 to 4094 (a driver refuses another id, before any device I/O)."""

    vlan_id: int


@dataclass(frozen=True)
class ManagementBinding:
    """Traffic to the device's own management services; ``service`` ``None`` = all of them.

    With ``service`` ``None`` each rule's ``protocol`` and ``dst_port`` select
    the service it filters. A device that filters several services through one
    shared slot (one filter for SSH and Telnet, say) refuses a single-service
    binding rather than filter the other services as a side effect.
    """

    service: ManagementService | None = None


AclBinding = InterfaceBinding | VlanBinding | ManagementBinding
"""Where an ACL is bound: an interface, a VLAN, or the device's own services."""


class DiscoveryProtocol(StrEnum):
    """Link-layer discovery. Only the open IEEE 802.1AB standard is a member;
    a vendor's proprietary discovery normalizes onto the same LLDP-shaped read."""

    LLDP = "lldp"


class StormControlType(StrEnum):
    """Traffic category that storm-control rate limiting is applied to."""

    BROADCAST = "broadcast"
    MULTICAST = "multicast"
    UNKNOWN_UNICAST = "unknown_unicast"


class StormControlUnit(StrEnum):
    """The unit of a storm-control threshold: percent of line rate, or packets per second."""

    PERCENT = "percent"
    PPS = "pps"


class QosTrustMode(StrEnum):
    """Which QoS marking field the port trusts for inbound classification."""

    DSCP = "dscp"
    COS = "cos"
    UNTRUSTED = "untrusted"


class FhsTrustState(StrEnum):
    """First-hop-security trust level assigned to a port."""

    TRUSTED = "trusted"
    UNTRUSTED = "untrusted"


class FhsScope(StrEnum):
    """Scope at which a first-hop-security feature (e.g. DHCP snooping) operates."""

    GLOBAL = "global"
    PER_VLAN = "per_vlan"


class BindingSource(StrEnum):
    """How a first-hop-security binding-table entry was learned."""

    DYNAMIC_SNOOPING = "dynamic_snooping"
    STATIC = "static"


@dataclass
class SwitchPort:
    """A switchport — the first-class object of a switch.

    A family that cannot isolate a port refuses ``isolated=True`` per value, and a family
    with no voice VLAN on a port refuses a ``voice_vlan`` the same way
    (``docs/archetypes/README.md``, "Per-value refusal").
    """

    name: str
    mode: PortMode
    enabled: bool = True
    native_vlan: int | None = None
    allowed_vlans: list[int] = field(default_factory=list[int])
    description: str = ""
    voice_vlan: int | None = None
    isolated: bool = False


@dataclass
class VlanDef:
    """A VLAN id/name registry entry."""

    vlan_id: int
    name: str = ""


@dataclass
class StpPortConfig:
    """Per-port spanning-tree configuration."""

    port: str
    guard: StpGuard = StpGuard.NONE
    edge: bool = False
    path_cost: int | None = None
    priority: int | None = None


@dataclass
class LinkAggregationGroup:
    """A link-aggregation group (LAG) by member ports + mode.

    *name* is the group's description, a free name: a write addresses the group that
    carries it, else creates one, the driver choosing its number where the plane numbers
    groups; where a family's groups carry no description, *name* is the group's identifier.
    A name in the family's identifier form (a group number, an aggregate interface's name)
    is also accepted where the family has one; the reference drivers differ in how such a
    name is resolved (``docs/proposals/2026-12-02-harmonisation.md``, "Design delta
    (2026-12-03)", (d)), so a test that must hold across families passes a free name and
    meets the two exceptions below.

    Two exceptions. A family whose plane holds no description for a group, and whose
    identifier the caller chooses, refuses a name outside its identifier form per value
    (``docs/archetypes/README.md``, "Per-value refusal"). Where the plane assigns the group
    id itself and holds no name for a group, a free name is neither refused nor kept: the
    group is created under the assigned id, and the driver states the loss of the name.
    """

    name: str
    member_ports: list[str]
    mode: AggregationMode = AggregationMode.LACP


@dataclass
class PoePortStatus:
    """Observed PoE state for a port."""

    port: str
    status: PoeStatus
    draw_watts: float | None = None
    priority: PoePriority | None = None


@dataclass
class AccessPolicy:
    """Per-port access policy (802.1X / MAB / MAC limits)."""

    port: str
    policy_type: AccessPolicyType
    allowed_macs: list[str] = field(default_factory=list[str])
    max_macs: int | None = None
    sticky: bool = False


@dataclass
class StormControlConfig:
    """Per-port storm-control thresholds, keyed by traffic type.

    *unit* is the :class:`StormControlUnit` every threshold is in; ``None`` means "as the
    driver reads it": the driver reports the product's own unit, and a writer that leaves
    it ``None`` gets the driver's default. A driver that cannot honour the requested unit
    raises ``ValueError``.
    """

    port: str
    thresholds: dict[StormControlType, float] = field(default_factory=dict[StormControlType, float])
    unit: StormControlUnit | None = None


@dataclass
class SwitchAclRule:
    """One ordered switch ACL rule — unified L2 + L3/L4 match.

    Reuses ``RuleAction`` / ``RuleProtocol``; the L2 fields (``src_mac`` /
    ``dst_mac`` / ``vlan``) and the IP 5-tuple are all optional, so the same
    record serves both the L2 archetype and the L3 superset.

    The ports have two forms each. ``src_ports`` and ``dst_ports`` are tuples of
    :class:`PortRange`, the empty tuple meaning any port. ``src_port`` and
    ``dst_port`` are the released text forms (``"any"``, a port, a range such as
    ``"8000-8100"``, or a comma list). A driver fills either field of a
    pair, or both; when both are filled they describe the same ports. The text fields
    keep their released default ``"any"``; a driver that fills only the typed form may
    pass ``None`` for the text, which reads as that default. At removal, the text fields
    go and the typed fields default to ``()``, the typed form of the released default, so
    a rule that never sets them keeps its meaning.

    Deprecated: *src_port* and *dst_port*, the released text forms; use *src_ports* and
    *dst_ports*. Removal not before the first release 6 months after the release that
    deprecates it.

    A rule also flows into a driver (``AccessLists.set_acl``, and the deprecated
    ``SwitchAcl.set_acl``). A caller building one for a write member fills both forms
    until removal: a driver not yet updated reads only the text. A driver implementing a
    write member reads the typed form when it is filled, else the text. A caller that
    fills only the typed form leaves the text at its released default ``"any"``, and a
    driver not yet updated acts on that: any port.

    Deprecated: ``"any"`` as "unconstrained" in *src_cidr* and *dst_cidr*; the fields
    narrow to ``str | None``, with ``None`` meaning any address, and ``"any"`` means any
    address until then. Removal not before the first release 6 months after the release
    that deprecates it.
    """

    action: RuleAction
    protocol: RuleProtocol = RuleProtocol.ANY
    src_mac: str | None = None
    dst_mac: str | None = None
    vlan: int | None = None
    src_cidr: str = "any"
    dst_cidr: str = "any"
    src_port: str | None = "any"
    dst_port: str | None = "any"
    comment: str = ""
    src_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    dst_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)


@dataclass
class LldpNeighbor:
    """A discovered link-layer neighbour (read-only)."""

    local_port: str
    remote_system: str
    remote_port: str
    protocol: DiscoveryProtocol = DiscoveryProtocol.LLDP
    mgmt_address: str | None = None


@dataclass
class PortStatusEntry:
    """Observed per-port link state and counters (read-only).

    Deprecated: ``0`` as "no counter of that kind" in *rx_errors*, *tx_errors*,
    *rx_discards* and *tx_discards*; the fields become ``int | None`` with the default
    ``None``, meaning the family publishes no counter of that kind. Until then a family with
    no such counter fills ``0``, which a reader cannot tell from a count of 0. Removal not
    before the first release 6 months after the release that deprecates it.
    """

    name: str
    link_state: LinkState
    speed_mbps: int | None = None
    duplex: Duplex = Duplex.AUTO
    rx_errors: int = 0
    tx_errors: int = 0
    rx_discards: int = 0
    tx_discards: int = 0


@dataclass(frozen=True)
class QosClassifier:
    """What a QoS rule selects: a VLAN, a protocol and source and destination ports.

    Every field that is left out places no restriction: ``vlan`` and ``protocol``
    are ``None``, the port tuples are empty (any port). A rule selects the traffic
    that satisfies all of the fields it sets. ``vlan`` is ``1`` to ``4094``;
    ``protocol`` is a :class:`~testprotocols.models.RuleProtocol`; the ports are tuples
    of :class:`~testprotocols.models.PortRange`. A classifier of a :class:`QosRule`
    holds at most one source and one destination range, as the released text could
    spell only that.
    """

    vlan: int | None = None
    protocol: RuleProtocol | None = None
    src_ports: tuple[PortRange, ...] = ()
    dst_ports: tuple[PortRange, ...] = ()


@dataclass
class QosRule:
    """A QoS classification rule (classifier -> DSCP/CoS marking).

    The selected traffic has two forms. ``classifier`` is a :class:`QosClassifier`
    (VLAN, protocol, source and destination port), or ``None`` for every frame or for
    a selection a classifier cannot express. ``match`` is the released text form, a
    vendor-neutral classifier expression (``""`` for every frame). The
    released contract gave the text no grammar: free text is legal. The neutral
    spelling of a classifier is a comma list of ``key=value`` terms: ``vlan``,
    ``protocol``, ``srcPort`` / ``srcPortRange`` and ``dstPort`` / ``dstPortRange`` (a
    port or an ``a-b`` range). A driver fills either field, or both; when both are
    filled they describe the same traffic. ``match`` stays required, and a driver that
    fills only ``classifier`` passes ``match=None``. ``classifier=None`` is itself a value
    ("every frame"), so a rule with both fields ``None`` is read as every frame, not as
    an unfilled pair.

    Deprecated: ``match``, the released text form; use ``classifier``. At removal, ``match``
    goes and ``classifier`` becomes required. Removal not before the first release 6 months
    after the release that deprecates it.

    A rule also flows into a driver (``SwitchQos.set_rules``). A caller building one for
    a write member fills both forms until removal: a driver not yet updated reads only
    ``match``. A driver implementing a write member reads ``classifier`` when it is
    filled, else ``match``.

    The driver maps the selection to its product's QoS classifier; ``dscp`` and
    ``cos`` are the resulting mark values. A ``cos`` the family cannot mark is refused
    per value (``docs/archetypes/README.md``, "Per-value refusal"). Where the plane
    stores no rule name, a written *name* is dropped, the driver states the loss, and
    the read names each rule by its position.
    """

    name: str
    match: str | None
    dscp: int | None = None
    cos: int | None = None
    classifier: QosClassifier | None = field(default=None, kw_only=True)


@dataclass
class FhsBinding:
    """A first-hop-security binding-table entry (DHCP snooping / DAI).

    Note: a driver returning static bindings MUST set ``source=BindingSource.STATIC``
    explicitly — static entries are immune to ageing and differ operationally from
    snooped ones, so do not rely on the default for static tables.
    """

    mac: str
    ip: str
    vlan: int
    port: str
    source: BindingSource = BindingSource.DYNAMIC_SNOOPING


@dataclass
class NtpServer:
    """An NTP server destination."""

    host: str
    prefer: bool = False


class NtpSyncStatus(StrEnum):
    """Whether the device's clock follows an NTP server."""

    SYNCHRONISED = "synchronised"
    UNSYNCHRONISED = "unsynchronised"
    DISABLED = "disabled"


@dataclass(frozen=True)
class NtpSyncState:
    """The clock's synchronisation state beside the server list. *server* is the peer the
    clock follows, ``None`` while it follows none; *offset_ms* and *last_sync* are ``None``
    where the family publishes no such figure."""

    status: NtpSyncStatus
    server: str | None
    offset_ms: float | None
    last_sync: datetime | None
