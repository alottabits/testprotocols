"""Data models for the vendor-neutral L2 (access) switch capabilities.

Field value-vocabularies are normalized ``StrEnum`` types owned here; records are
plain ``@dataclass``es composing them. Shared STP/FDB vocab lives in
``models/l2_common.py``; rule action/protocol enums are reused from
``models/sdwan_appliance.py``. Vendor neutrality is part of the contract — no
product name, vendor id, or ``native`` bucket appears in this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from testprotocols._compat import deprecated
from testprotocols.models.l2_common import StpGuard
from testprotocols.models.ports import PortRange
from testprotocols.models.sdwan_appliance import RuleAction, RuleProtocol


class PortMode(StrEnum):
    """Switchport framing mode.

    ``ACCESS`` and ``TRUNK`` are universal — all managed-switch drivers must support them,
    save the per-value refusal below over a port held routed.
    ``ROUTED`` models a routed / "no-switchport" physical port and is only meaningful on
    an L3 switch; an L2-only driver raises unsupported-capability if asked to set it.
    A layer-3 family that cannot return a routed port to a layer-2 mode through the
    contract refuses ``ROUTED`` per value (``NotSupportedError``) over a port held in
    layer-2 mode; a port the device already holds routed reads ``ROUTED``, and
    ``ACCESS`` or ``TRUNK`` over it is refused per value.
    """

    ACCESS = "access"
    TRUNK = "trunk"
    ROUTED = "routed"  # routed / no-switchport port; L3Switch only


@deprecated(
    "Deprecated, with no successor: an administrative state is a ``bool`` "
    "(``SwitchPort.enabled``, ``PortStatusEntry.admin_enabled``). Removal not before the "
    "first release 6 months after the release that deprecates it.",
    category=None,
)
class PortAdminState(StrEnum):
    """Administrative enable/disable state of a port.

    Deprecated, with no successor: an administrative state is a ``bool``
    (``SwitchPort.enabled``, ``PortStatusEntry.admin_enabled``). Removal not before the first
    release 6 months after the release that deprecates it.
    """

    ENABLED = "enabled"
    DISABLED = "disabled"


class LinkState(StrEnum):
    """The port's link as the device finds it.

    ``UP``: the link is up. ``DOWN``: it is not, a port switched off included
    (``PortStatusEntry.admin_enabled``).

    Deprecated: ``DISABLED`` (the port switched off, whatever its link); an updated driver
    reports the link, ``DOWN`` where the family prints no link for a port switched off, with
    ``admin_enabled=False``. A reader that tested ``link_state is DISABLED`` tests
    ``admin_enabled is False``. Removal not before the first release 6 months after the release
    that deprecates it.
    """

    UP = "up"
    DOWN = "down"
    DISABLED = "disabled"  # deprecated: the link with admin_enabled=False


class Duplex(StrEnum):
    """Port duplex mode (full, half, or auto-negotiated)."""

    FULL = "full"
    HALF = "half"
    AUTO = "auto"


class AggregationMode(StrEnum):
    """Link-aggregation negotiation mode.

    ``STATIC``: the group does not negotiate. ``LACP`` and ``PAGP``: it negotiates with that
    protocol, whether this side starts the negotiation or only answers. A write of ``PAGP`` keeps
    the side the group holds; for a group that holds none, the driver's docstring states which side
    it writes. A write of ``LACP`` keeps the held side of the negotiation, as ``PAGP`` does. A
    family without the protocol refuses the value.
    """

    LACP = "lacp"
    STATIC = "static"
    PAGP = "pagp"


class PoeStatus(StrEnum):
    """Observed Power-over-Ethernet delivery state for a port.

    ``OFF``: the port delivers no power and is neither searching nor at fault, its PoE
    switched off included (``PoePortStatus.admin_enabled``).

    Deprecated: ``DISABLED`` (PoE switched off); an updated driver reports ``OFF`` with
    ``admin_enabled=False``. Removal not before the first release 6 months after the release
    that deprecates it.
    """

    DELIVERING = "delivering"
    DISABLED = "disabled"  # deprecated: OFF with admin_enabled=False
    FAULT = "fault"
    SEARCHING = "searching"
    OFF = "off"


class PoePriority(StrEnum):
    """PoE port priority used when total power budget is constrained."""

    CRITICAL = "critical"
    HIGH = "high"
    LOW = "low"


class AccessPolicyType(StrEnum):
    """Port-level admission-control policy.

    ``OPEN``: no admission control by address or by authentication. ``MAC_ALLOW_LIST`` and
    ``STICKY_MAC``: the port admits listed or learned MAC addresses, and no server is asked.
    ``DOT1X``: 802.1X only. ``MAC_AUTH``: an AAA server decides on the client's MAC address, and
    802.1X is not used. ``DOT1X_OR_MAC_AUTH``: either method admits the client; which is tried first
    is not stated. ``BLOCKED``: the policy admits nobody, while the port itself stays switched on
    (``SwitchPort.enabled`` is another setting).
    """

    OPEN = "open"
    MAC_ALLOW_LIST = "mac_allow_list"
    STICKY_MAC = "sticky_mac"
    DOT1X = "dot1x"
    MAC_AUTH = "mac_auth"
    DOT1X_OR_MAC_AUTH = "dot1x_or_mac_auth"
    BLOCKED = "blocked"


class AclDirection(StrEnum):
    """Direction in which a port ACL is applied."""

    INGRESS = "ingress"
    EGRESS = "egress"


class ManagementService(StrEnum):
    """A device's own management service an ACL can be bound to.

    The contract's own neutral set, not a device's vocabulary: a service only
    one vendor offers cannot be expressed, by design. SCP and SFTP ride on SSH;
    a web interface is HTTP and HTTPS. FTP and TFTP are file services a device
    may accept; a family with no filter slot for one refuses that
    ``ManagementBinding`` per value, as for any service.
    """

    SSH = "ssh"
    TELNET = "telnet"
    HTTP = "http"
    HTTPS = "https"
    NETCONF = "netconf"
    RESTCONF = "restconf"
    SNMP = "snmp"
    FTP = "ftp"
    TFTP = "tftp"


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
    the service it filters. For ``set_acl``, a device that filters several services
    through one shared slot (one filter for SSH and Telnet, say) refuses a
    single-service binding rather than filter the other services as a side effect.
    ``get_bound_list`` and ``set_bound_list`` take a single-service binding on a
    shared slot: any one service of the slot names it.

    *line* names one line, line range or line class of remote logins, in the words of
    ``RemoteLoginLine.line``. ``None``: all of them. A read with ``None`` where the lines hold
    different lists, or some hold one and others none, raises, naming the lines; a write with
    ``None`` writes every line. So a caller that does not know of lines gets no wrong answer. A
    *line* without a *service* is the one list that guards those lines, whatever service comes in on
    them. A *line* the device does not hold raises ``KeyError``. A *service* that is not served by
    those lines, beside a *line*, is refused per value. So is every *line* on a family that binds
    its lists for the whole device.
    """

    service: ManagementService | None = None
    line: str | None = field(default=None, kw_only=True)  # remote-login lines; None = all of them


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


class PortScope(StrEnum):
    """Where the QoS classification rules take effect, when not a list of ports
    (``SwitchQos.set_rules``, ``SwitchQos.get_rule_ports``).

    ``ALL`` is every port of this switch.
    """

    ALL = "all"


class FhsTrustState(StrEnum):
    """First-hop-security trust level assigned to a port."""

    TRUSTED = "trusted"
    UNTRUSTED = "untrusted"


class FhsScope(StrEnum):
    """Scope at which a first-hop-security feature (e.g. DHCP snooping) operates."""

    GLOBAL = "global"
    PER_VLAN = "per_vlan"


class BindingSource(StrEnum):
    """How a first-hop-security binding-table entry was learned.

    ``UNKNOWN`` is for reads only: the entry is in the table, and the device does not say how it
    came in, or says it in a word the driver does not recognise. As a request it is a
    ``ValueError``, before anything is sent.
    """

    DYNAMIC_SNOOPING = "dynamic_snooping"
    STATIC = "static"
    UNKNOWN = "unknown"  # read only: the device does not say, or in a word the driver does not know


@dataclass
class SwitchPort:
    """A switchport — the first-class object of a switch.

    A family that cannot isolate a port refuses ``isolated=True`` per value, and a family
    with no voice VLAN on a port refuses a ``voice_vlan`` the same way
    (``docs/archetypes/README.md``, "Per-value refusal").

    On some families *description* is the text ``RoutedInterface.description`` reports for a routed
    port, and a write through either changes both (``docs/archetypes/README.md``, "Shared-object
    scope").

    ``enabled`` is the port's administrative state: ``False`` when the port is switched off by
    its own setting; ``True`` otherwise. ``PortStatusEntry.admin_enabled`` reads the same
    setting.

    On a trunk, ``allowed_vlans`` is the set of VLANs the port carries, and ``[]`` means every VLAN.
    ``allows_no_vlan=True`` means that the trunk's list is held empty and the port carries no VLAN
    of the list; ``allowed_vlans`` is then ``[]``. ``allows_no_vlan=True`` with a non-empty
    ``allowed_vlans``, or on a port whose mode is not ``PortMode.TRUNK``, is malformed
    (``ValueError``). A port that is no trunk reads ``False``. A family that cannot hold a trunk
    with an empty list refuses ``True`` per value. The driver's docstring states whether the
    untagged native VLAN still passes on a trunk with an empty list.
    """

    name: str
    mode: PortMode
    enabled: bool = True
    native_vlan: int | None = None
    allowed_vlans: list[int] = field(default_factory=list[int])
    description: str = ""
    voice_vlan: int | None = None
    isolated: bool = False
    allows_no_vlan: bool = field(default=False, kw_only=True)  # a trunk whose list is held empty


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

    *group_id* is the device's own identifier of the group, as the family writes it (a group
    number, or the aggregate interface's name); the read fills it on every record. A group is
    identified by *group_id* (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key").

    During the period *name* keeps its released reading, the group's selector, as each family's
    released driver read it: the family's group identifier, or the group's description where
    that driver selected by description; the driver's docstring states which, with its source,
    and the read fills *name* the same way. On a write, a given *group_id* selects the group: it
    is updated in place, or created under that identifier where the family lets the caller
    choose identifiers; where the plane assigns them, an identifier no group holds is refused
    per value. Beside a given *group_id*, *name* is written by its reading: where it is the
    identifier, a *name* other than *group_id* is refused per value; where it is the
    description, it is written as the description. *group_id* ``None`` is the released form:
    *name* selects, the one group it names is updated, two answering is refused per value, and
    otherwise a group is created, under *name* where *name* is the identifier and the caller
    chooses identifiers, under the identifier the plane assigns where the plane assigns them,
    and refused per value asking for *group_id* where *name* is a description and the caller
    chooses identifiers (a driver never chooses a number).

    After the period *name* is the group's description only (``""`` where the group holds
    none), *group_id* selects, and ``None`` creates a group only where the plane assigns
    identifiers and is refused per value elsewhere. After the period of *name*'s released
    reading, a family whose groups hold no description reads *name* ``""`` and refuses a
    non-empty one per value (``docs/archetypes/README.md``, "Reads back").

    Deprecated: *name* as the group's selector; *group_id* selects; at removal *name* is the
    group's description only. Deprecated: *group_id* ``None`` on a write as "the group *name*
    selects"; pass a named *group_id*; at removal ``None`` only creates a group where the plane
    assigns identifiers. Removal not before the first release 6 months after the release that
    deprecates it.

    On some families *name* is the text ``RoutedInterface.description`` reports for the aggregate,
    and a write through either changes both (``docs/archetypes/README.md``, "Shared-object scope").

    *mode* ``None`` means that the group has no member port and the family holds the mode on the
    ports. A driver never returns ``None`` because it could not read the mode: that read raises.

    A family that holds the mode on the ports gives *mode* to each listed port. With no port listed
    there is none to give it to: any *mode* the family has is accepted, the group is written without
    a port, and it reads back ``None``. ``None`` with a member port is a ``ValueError``. A family
    that holds the mode on the group refuses ``None`` per value.
    """

    name: str  # the period: the released selector; after it: the description
    member_ports: list[str]
    mode: AggregationMode | None = AggregationMode.LACP  # None: no port, the ports hold the mode
    group_id: str | None = field(default=None, kw_only=True)  # the device's identifier


@dataclass
class PoePortStatus:
    """Observed PoE state for a port.

    *admin_enabled* is the port's PoE switch, the setting ``PortPoe.set_enabled`` writes, with
    the meanings of ``PortStatusEntry.admin_enabled``.

    Deprecated: ``PoeStatus.DISABLED`` in *status*; an updated driver reports ``OFF`` with
    ``admin_enabled=False``. Removal not before the first release 6 months after the release
    that deprecates it.
    """

    port: str
    status: PoeStatus
    draw_watts: float | None = None
    priority: PoePriority | None = None
    admin_enabled: bool | None = field(default=None, kw_only=True)  # the port's PoE switch


@dataclass
class AccessPolicy:
    """Per-port access policy (802.1X / MAB / MAC limits).

    ``max_macs`` is the number of MAC addresses the port admits. ``None`` means no limit: a write of
    ``None`` removes a held one, and is refused per value where no form to remove it is documented.
    """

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

    The ports have two forms each: ``src_ports`` and ``dst_ports``, tuples of
    :class:`PortRange` (the empty tuple is any port), and ``src_port`` and ``dst_port``, the
    released texts (``"any"``, a port, a range such as ``"8000-8100"``, or a comma list). A
    driver fills either form or both; a text keeps its released default ``"any"``, or is
    ``None`` where only the typed form is filled. Read the ports with
    ``testoperations.pairs.switch_acl_rule_src_ports`` and ``switch_acl_rule_dst_ports``; a
    rule built for a write member (``AccessLists.set_acl``, and the deprecated
    ``SwitchAcl.set_acl``) fills both forms.

    Deprecated: *src_port* and *dst_port*, the released text forms; use *src_ports* and
    *dst_ports*. Removal not before the first release 6 months after the release that
    deprecates it.

    Deprecated: ``"any"`` as "unconstrained" in *src_cidr* and *dst_cidr*; the fields
    narrow to ``str | None``, with ``None`` meaning any address, and ``"any"`` means any
    address until then. Removal not before the first release 6 months after the release
    that deprecates it.

    *action* is ``RuleAction``: an interface's unreachables setting is outside the record, as on the
    firewall rules. Deprecated: ``RuleAction.DENY`` in its released meaning in *action* (the rule
    blocks, whether or not it is set to answer); ``DENY`` for a discard, ``REJECT`` for a rule set
    to answer, as ``RuleAction`` states the period. Removal not before the first release 6 months
    after the release that deprecates it.

    ``enabled`` is the rule's own administrative state. ``False`` means the device holds the
    rule in its list switched off: it keeps its place and matches nothing. ``True`` otherwise,
    also on a family whose rules have no such switch. A read reports every rule with its state,
    a rule that is off in its place; a write of a list writes each rule's state as given
    (``AccessLists.set_acl``, and the deprecated ``SwitchAcl.set_acl``). A family whose rules
    have no switch refuses ``False`` per value. The state is not part of the rule's key, nor of
    its place in the order. It is not whether the rule takes effect.

    *unreported_matches* names each match condition that no field of the record states, in the
    device's own words, with its value (``dscp=46``, not ``dscp``). The words are sorted, so two
    reads of one rule are equal. The empty tuple means that the reported fields are the whole match.
    A protocol that ``RuleProtocol`` has no member for reads ``RuleProtocol.ANY``, with the protocol
    in this field. When a later release gives a condition a field of its own, its word also stays
    here for the deprecation period, 6 months, beside the new field. Where the member says so, a
    rule also names here another rule, of this list or another, that decides part of its traffic. On
    a write, a rule equal to a held one keeps that rule and its conditions; a rule that names a
    condition no held rule carries is refused per value (``NotSupportedError``), since the record
    cannot say what the condition is; a rule given without the held rule's conditions is another
    rule, written as asked, without them (``docs/archetypes/README.md``, "Read and write reach").

    One kind of word is no match condition. A held rule whose action lets traffic pass in a way
    ``RuleAction`` has no member for, a faster path for instance, reads ``RuleAction.ALLOW`` and
    names that action in *unreported_matches*. It is written like any rule with a word: sent back
    equal it is kept, left out it is removed.

    ``beyond_binding`` says how far the rule reaches. ``True`` means that the device holds the rule
    once, in a table that all interfaces share, and that it filters other bindings too: a write
    through one binding that changes or removes it does so for all of them
    (``AccessLists.set_acl``). ``False`` means that the rule belongs to the binding it was read
    through, or to a list bound to it as a whole. A family that binds lists reads ``False`` for
    every rule and refuses ``True`` per value. Which bindings share a bound list is read with
    ``get_bound_list``. The field says nothing about who made the rule.

    ``replies_only=True`` means that the rule matches only packets of a connection the device
    already let in, and of connections related to it, as the device's own connection tracking knows
    them. A match on TCP flags is not this: it is a word in *unreported_matches*. A read reports it
    on every rule that carries exactly this match, whoever made the rule. A family without such a
    match refuses ``True`` per value, and so does one that tracks connections by itself and needs no
    rule for it.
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
    enabled: bool = field(default=True, kw_only=True)  # the rule's own administrative state
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none
    beyond_binding: bool = field(default=False, kw_only=True)  # the rule filters other bindings too
    replies_only: bool = field(default=False, kw_only=True)  # admitted connections only


class RuleSource(StrEnum):
    """Where a rule that ``AccessLists.get_rule_table`` returns belongs.

    ``BINDING``: the list of the binding asked for, and to no other. ``SHARED``: that list too, but
    the rule filters other bindings as well (``SwitchAclRule.beyond_binding``). ``OTHER_BINDING``:
    lists of other bindings only, their closing elements included. ``ZONE_PAIR``: it names an
    interface on each side, whether or not ``FirewallZones.list_forwarding`` reports it.
    ``ZONE_DEFAULT``: it holds a zone's default action. ``CLOSING``: the closing element the driver
    wrote behind the list of the binding asked for.
    """

    BINDING = "binding"
    SHARED = "shared"
    OTHER_BINDING = "other_binding"
    ZONE_PAIR = "zone_pair"
    ZONE_DEFAULT = "zone_default"
    CLOSING = "closing"


class RuleInterfaceKind(StrEnum):
    """What kind of object a ``RuleInterface`` names.

    ``ZONE`` is a zone object of the device. A family that holds its zones as interface lists reads
    ``INTERFACE_LIST`` for them. ``UNSTATED`` is the cannot-tell member: the rule gives the name
    only, and what else the device holds does not settle which kind of object it is. For such a rule
    the driver looks the name up among the device's interfaces, interface lists and zones; a name
    found as more than one of these, or as none, reads ``UNSTATED``.
    """

    INTERFACE = "interface"
    INTERFACE_LIST = "interface_list"
    ZONE = "zone"
    UNSTATED = "unstated"


@dataclass(frozen=True)
class RuleInterface:
    """What a rule names where it names interfaces: one object of the device, by *name*, in the
    device's own words, and *kind*. On some families an interface and an interface list can have the
    same name, so the name alone does not say which one the rule means."""

    name: str
    kind: RuleInterfaceKind


@dataclass(frozen=True, kw_only=True)
class TableRule:
    """One rule of the device's rule table (``AccessLists.get_rule_table``).

    *rule* states what the rule matches and does, with its own state (``SwitchAclRule.enabled``). A
    rule of the binding's own list is equal to the one ``get_acl`` returns. ``rule.beyond_binding``
    is ``True`` for ``RuleSource.SHARED`` only.

    *ingress* and *egress* hold what the rule names on each side, interfaces, interface lists or
    zones, each with its kind (``RuleInterface``), sorted by name and then by the kind's value. The
    empty tuple means that it names none there: every interface. Several entries on one side are
    alternatives: the rule can match traffic on any of them. Where a rule requires an interface and
    an interface list on one side together, the field holds the interface, and the interface list is
    a word in ``rule.unreported_matches``. So is every condition on an interface that these fields
    cannot state, such as a negated one: beside a negated interface the interface list is the entry.
    """

    rule: SwitchAclRule
    source: RuleSource
    ingress: tuple[RuleInterface, ...]
    egress: tuple[RuleInterface, ...]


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
    """Per-port state and counters, as the device reports them (read-only).

    *admin_enabled* is the port's administrative state: ``False`` when the port is switched
    off by its own setting, ``True`` otherwise, also on a family whose port has no such
    setting; ``None`` where the family publishes no read of the setting. *link_state* is the
    port's link as the device finds it. On an archetype that composes ``SwitchPorts`` the
    setting is the one ``SwitchPort.enabled`` writes; on a family whose routed interface on a
    physical port is the port itself, the one ``RoutedInterface.enabled`` writes.

    Deprecated: ``LinkState.DISABLED`` in *link_state*; an updated driver reports the link
    with ``admin_enabled=False``. Removal not before the first release 6 months after the
    release that deprecates it.

    Deprecated: ``0`` as "no counter of that kind" in *rx_errors*, *tx_errors*,
    *rx_discards* and *tx_discards*; the fields become ``int | None`` with the default
    ``None``, meaning the family publishes no counter of that kind. Until then such a family
    fills ``0``. Removal not before the first release 6 months after the release that
    deprecates it.
    """

    name: str
    link_state: LinkState
    speed_mbps: int | None = None
    duplex: Duplex = Duplex.AUTO
    rx_errors: int = 0
    tx_errors: int = 0
    rx_discards: int = 0
    tx_discards: int = 0
    admin_enabled: bool | None = field(default=None, kw_only=True)  # the port's own setting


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

    The selected traffic has two forms: ``classifier``, a :class:`QosClassifier` (VLAN,
    protocol, source and destination port), or ``None`` for every frame or for a selection
    a classifier cannot express; and ``match``, the released text, a vendor-neutral
    classifier expression (``""`` for every frame). The released contract gave the text no
    grammar: free text is legal. The neutral spelling of a classifier is a comma list of
    ``key=value`` terms: ``vlan``, ``protocol``, ``srcPort`` / ``srcPortRange`` and
    ``dstPort`` / ``dstPortRange`` (a port or an ``a-b`` range). A driver fills either form
    or both; ``match`` stays required, ``None`` where only ``classifier`` is filled. Read the
    selection with ``testoperations.pairs.qos_rule_classifier``; a rule built for a write
    member (``SwitchQos.set_rules``) fills both forms.

    Deprecated: ``match``, the released text form; use ``classifier``. At removal, ``match``
    goes and ``classifier`` becomes required. Removal not before the first release 6 months
    after the release that deprecates it.

    The driver maps the selection to its product's QoS classifier; ``dscp`` and
    ``cos`` are the resulting mark values. A ``cos`` the family cannot mark is refused
    per value (``docs/archetypes/README.md``, "Per-value refusal").

    Its key is its selection and *unreported_matches*, the words compared as a set. The selection is
    what ``testoperations.pairs.qos_rule_classifier`` reads; where that reads ``None`` (every frame,
    or a selection a classifier cannot express), the ``match`` text is a key part as well (``None``
    read as ``""``), so an every-frame rule and an inexpressible selection are two keys. Where a
    field has a text and a typed form, the key compares the value the ``testoperations.pairs``
    reader gives, never the raw fields (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key"). Its position is its place in the evaluation
    order and not part of its key, so a write pairs requested entries with held ones by the key
    ("Matched by key"). *name* is a label: no member addresses a rule by it, and two rules may share
    it.

    ``enabled`` is the rule's own administrative state. ``False`` means the device holds the
    rule in its list switched off: it keeps its place and matches nothing. ``True`` otherwise,
    also on a family whose rules have no such switch. A read reports every rule in its place with
    its state; a write writes each rule's state as given, and a family whose rules have no switch
    refuses ``False`` per value. The state is not part of the key, nor of the position. It is not
    whether the rule shapes traffic on a port.

    Where the plane stores no rule name, the read reports *name* ``""``, and a write refuses a
    non-empty *name* per value.

    *unreported_matches* names each match condition that no field of the record states, in the
    device's own words, with its value (``dscp=46``, not ``dscp``). The words are sorted, so two
    reads of one rule are equal. The empty tuple means that the reported fields are the whole match.
    A protocol that ``RuleProtocol`` has no member for reads ``RuleProtocol.ANY``, with the protocol
    in this field. When a later release gives a condition a field of its own, its word also stays
    here for the deprecation period, 6 months, beside the new field. Where the member says so, a
    rule also names here another rule, of this list or another, that decides part of its traffic. On
    a write, a rule equal to a held one keeps that rule and its conditions; a rule that names a
    condition no held rule carries is refused per value (``NotSupportedError``), since the record
    cannot say what the condition is; a rule given without the held rule's conditions is another
    rule, written as asked, without them (``docs/archetypes/README.md``, "Read and write reach").
    """

    name: str
    match: str | None
    dscp: int | None = None
    cos: int | None = None
    classifier: QosClassifier | None = field(default=None, kw_only=True)
    enabled: bool = field(default=True, kw_only=True)  # the rule's own administrative state
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


@dataclass(frozen=True)
class PortQosRule:
    """A QoS rule as it applies to one port. ``managed`` is ``True`` where the rule is an entry of
    the list ``SwitchQos.set_rules`` manages, and ``False`` where it is in another list. The record
    is read only; no member takes it.
    """

    rule: QosRule
    managed: bool  # True = an entry of the list SwitchQos.set_rules manages


@dataclass
class FhsBinding:
    """A first-hop-security binding-table entry (DHCP snooping / DAI).

    A driver always sets *source* and never relies on the default. Static entries do not expire.
    """

    mac: str
    ip: str
    vlan: int
    port: str
    source: BindingSource = BindingSource.DYNAMIC_SNOOPING


@dataclass
class NtpServer:
    """An NTP server destination. A family that cannot mark a preferred server refuses
    ``prefer=True`` per value (``docs/archetypes/README.md``, "Per-value refusal"); it is
    never dropped.

    *vrf* is the routing instance the server is reached in, by the rules of ``SyslogServer.vrf``. A
    server is identified by *host* (an address by value, a name without regard to case) and *vrf*
    together (``docs/archetypes/README.md``, "Matched by key"). The same two twice in a request is a
    caller error (``ValueError``), naming them, whatever *prefer* says; another *prefer* on a held
    server edits that entry. A second instance of one host is refused per value on a family that
    identifies a server by its host alone.

    *source* and *source_interface* are the source the server entry itself names for its requests:
    an address of the device, or the interface whose address they carry. It is not the interface
    they leave by. ``None`` in both: the entry names none. The device then chooses, or a source it
    holds for all servers, for an instance or for several services decides; no member reads that
    one, and the driver's docstring names it (``lossy:``). A family that has no source on the entry
    reads ``None`` and refuses a value per value. Both together are refused on a family that holds
    one of them, and a form it does not have is refused per value, naming the other. A read gives
    the form the device holds and derives neither from the other. Another source on a held server
    edits that entry. Whether the source is in use (its interface down or without an address) is not
    reported.

    *source_interface* is the interface's name as ``RoutedInterfaces`` lists it, on a read and in a
    request, also where the device spells it otherwise in this entry. A name that list does not hold
    reads as the device prints it.

    An unspecified address (``0.0.0.0``, ``::``) that the device shows where no source is set reads
    ``None``. In a request it is a ``ValueError``, and so is an empty or blank *source_interface*.

    ``enabled`` is the server entry's administrative state, as ``SyslogServer.enabled`` states
    it for a destination. The NTP client's own switch is ``NtpConfig.get_ntp_enabled``."""

    host: str
    prefer: bool = False
    enabled: bool = field(default=True, kw_only=True)  # the server entry's own state
    vrf: str | None = field(default=None, kw_only=True)  # the instance; None = the default one
    source: str | None = field(default=None, kw_only=True)  # an address of the device
    source_interface: str | None = field(default=None, kw_only=True)  # None = the entry names none


class NtpSyncStatus(StrEnum):
    """Whether the device's clock follows an NTP server; one meaning per member.

    ``SYNCHRONISED``: the clock follows a server (``NtpSyncState.server`` names it where the
    family publishes which). ``UNSYNCHRONISED``: NTP is on and at least one server is
    configured, and the clock follows none (none reachable yet, none selected, or the device
    says it runs on its local clock). ``NOT_RUNNING``: synchronisation does not run on the
    device: its NTP client is switched off, or it holds no server. Which of the two is read from
    ``NtpConfig.get_ntp_enabled`` and ``get_ntp_servers``. It never means "running, but following
    none yet" (``UNSYNCHRONISED``). ``UNKNOWN``: the device printed a status
    word the driver does not recognise; it is reported, never raised and never mapped to
    another member.
    """

    SYNCHRONISED = "synchronised"  # the clock follows a server
    UNSYNCHRONISED = "unsynchronised"  # on and configured, following none
    NOT_RUNNING = "not_running"  # synchronisation does not run: client off, or no server held
    UNKNOWN = "unknown"  # a status word the driver does not recognise


@dataclass(frozen=True)
class NtpSyncState:
    """The clock's synchronisation state beside the server list. *status* is an
    ``NtpSyncStatus``. *server* is the server the clock follows, set only when *status* is
    ``SYNCHRONISED``, and ``None`` under ``SYNCHRONISED`` where the family does not publish
    which server it follows; under every other status it is ``None``. *offset_ms* is the
    clock's offset from that server, ``None`` where the family publishes no such figure.

    Where the list holds *server* in several instances, this read does not say which one the clock
    follows."""

    status: NtpSyncStatus
    server: str | None
    offset_ms: float | None
