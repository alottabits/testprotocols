"""Firewall-domain data models.

Shared across the ``packet_filter``, ``firewall``, ``nat``,
``conntrack``, ``firewall_zones``, and ``sdwan_policy_manager`` templates, with the records of the
policy routes (``site_to_site_vpn``) and of an appliance's rule table (``l3_firewall``).
Transport-agnostic: drivers translate these structures into iptables /
nftables / pf / TR-069 / vendor CLI as appropriate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from testprotocols.models.ports import PortRange
from testprotocols.models.sdwan_appliance import (
    FlowMatch,
    L3Rule,
    L7Rule,
    RuleProtocol,
    UrlPattern,
)
from testprotocols.models.switch import RuleInterface


class DefaultAction(StrEnum):
    """What a zone or zone pair does with traffic no rule decides."""

    ACCEPT = "accept"
    DROP = "drop"
    REJECT = "reject"


class Chain(StrEnum):
    """A packet-filter chain: the path a packet takes through the device."""

    INPUT = "INPUT"
    OUTPUT = "OUTPUT"
    FORWARD = "FORWARD"


class FirewallRuleAction(StrEnum):
    """What a packet-filter rule does with a matching packet."""

    ALLOW = "allow"
    DENY = "deny"
    REJECT = "reject"
    LOG = "log"
    ALERT = "alert"
    """Raise an alert for a matching packet. A released implementer reports this value."""


class NatMode(StrEnum):
    """The translation a NAT rule performs."""

    SNAT = "snat"
    DNAT = "dnat"
    ONE_TO_ONE = "1to1"


class PortMappingProtocol(StrEnum):
    """The transport a port mapping forwards."""

    TCP = "tcp"
    UDP = "udp"
    TCP_UDP = "tcp-udp"


@dataclass(frozen=True)
class RuleCounters:
    """What a rule has matched since it was added.

    *packets* and *bytes* are non-negative ints. Returned by
    ``PacketFilter.get_rule_counter_values`` and
    ``Nat.get_nat_rule_counter_values``.
    """

    packets: int
    bytes: int


@dataclass
class FirewallRule:
    """Holds a stateless or stateful packet-filter rule with match criteria and action.

    Used by the ``packet_filter`` and ``firewall`` templates (per-chain
    rule lists). The IPv4 / IPv6 split is not a contract dimension
    — each rule's address family is inferred from its CIDR fields.

    *action* is a :class:`FirewallRuleAction` (``allow``, ``deny``, ``reject``,
    ``log``) and *protocol* a :class:`~testprotocols.models.RuleProtocol`
    (``tcp``, ``udp``, ``icmp``, ``any``; also ``icmp6``). A plain ``str`` naming
    one is accepted and stored as given (a member compares equal to its text).

    Deprecated: the plain ``str`` form of *action* and *protocol*; each field narrows to
    its enum. Removal not before the first release 6 months after the release that
    deprecates it.

    The destination ports have two forms: *dst_ports*, a tuple of
    :class:`~testprotocols.models.PortRange` (the empty tuple is any port), and *dst_port*,
    the released text (a port number, a range like ``"1024-65535"``, a comma list, or
    ``"any"``). A driver fills either form or both; *dst_port* stays required, ``None`` where
    only *dst_ports* is filled. Read the ports with
    ``testoperations.pairs.firewall_rule_dst_ports``; a rule built for a write member
    (``PacketFilter.add_rule``) fills both forms.

    Deprecated: *dst_port*, the released text form; use *dst_ports*. At removal, *dst_port*
    goes and *dst_ports* becomes required. Removal not before the first release 6 months
    after the release that deprecates it.

    *application* / *application_category* are L7 classifiers used by
    SD-WAN policy; they are ignored by simple packet-filter drivers.

    ``enabled`` is the rule's own administrative state. ``False`` means the device holds the rule
    in its chain switched off: it keeps its place in the evaluation order and matches nothing.
    ``True`` otherwise, also on a family whose rules have no such switch. ``add_rule`` writes it,
    and ``PacketFilter.set_rule_enabled`` switches a held rule; a family whose rules have no
    switch refuses ``False`` per value. It is not part of the rule's key, its name in the chain.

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
    action: FirewallRuleAction | str
    protocol: RuleProtocol | str
    src_cidr: str
    dst_cidr: str
    dst_port: str | None
    application: str | None = None
    application_category: str | None = None
    log: bool = True
    dst_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    enabled: bool = field(default=True, kw_only=True)
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


@dataclass
class NatRule:
    """A NAT translation rule.

    Three modes are supported via the *mode* discriminator, a :class:`NatMode`.
    *protocol* is a :class:`~testprotocols.models.RuleProtocol`. For each, a plain
    ``str`` naming a member is accepted and stored as given.

    Deprecated: the plain ``str`` form of *mode* and *protocol*; each field narrows to its
    enum. Removal not before the first release 6 months after the release that deprecates
    it.

    - ``"snat"`` — source-NAT (rewrite source on egress). Requires
      *translated_src* (or empty string to fall back to the egress
      interface address). *translated_dst* and *translated_port* must
      be empty.
    - ``"dnat"`` — destination-NAT / port-forward primitive (rewrite
      destination on ingress). Requires *translated_dst*; *translated_port*
      is optional. *translated_src* must be empty.
    - ``"1to1"`` — bidirectional one-to-one NAT (static mapping between
      an outside and inside address). Requires *translated_dst* (the
      inside address). Port fields must be empty.

    The ports have two forms each: *dst_ports* (the match) and *translated_ports* (the
    rewrite), tuples of :class:`~testprotocols.models.PortRange` (the empty tuple is no
    port; any port, for the match), and *dst_port* and *translated_port*, the released texts
    (``""`` for no port, also ``"any"``, a port number, a range, or a comma list). A driver
    fills either form or both; a text keeps its released default ``""``, or is ``None`` where
    only the typed form is filled. Read the ports with
    ``testoperations.pairs.nat_rule_dst_ports`` and ``nat_rule_translated_ports``; a rule
    built for a write member (``Nat.add_nat_rule``) fills both forms.

    Deprecated: *dst_port* and *translated_port*, the released text forms; use *dst_ports*
    and *translated_ports*. Removal not before the first release 6 months after the release
    that deprecates it.

    Deprecated: ``""`` as "absent" in *src_cidr*, *dst_cidr*, *translated_src* and
    *translated_dst*; the fields become ``str | None``, with ``None`` meaning absent, and
    ``""`` means absent until then. Removal not before the first release 6 months after the
    release that deprecates it.

    Match criteria default to ``""`` meaning "any". *interface* is the
    egress interface for snat / 1to1, the ingress interface for dnat;
    drivers may also accept a logical name resolved via ``IpInterface``.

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
    mode: NatMode | str
    interface: str
    protocol: RuleProtocol | str = "any"
    src_cidr: str = ""
    dst_cidr: str = ""
    dst_port: str | None = ""
    translated_src: str = ""
    translated_dst: str = ""
    translated_port: str | None = ""
    enabled: bool = True
    dst_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    translated_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


@dataclass
class PortMapping:
    """A named external-port → internal-host:port mapping.

    Higher-level than ``NatRule``: drivers may lower a ``PortMapping`` to
    a DNAT primitive, a TR-069 ``Device.NAT.PortMapping`` object, a
    UPnP-IGD / PCP entry, or a vendor port-forward CLI — tests never
    need to know which.

    *protocol* is a :class:`PortMappingProtocol` (``tcp``, ``udp``,
    ``tcp-udp``). A plain ``str`` naming one is accepted and stored as given.

    Deprecated: the plain ``str`` form of *protocol*; the field narrows to
    :class:`PortMappingProtocol`. Removal not before the first release 6 months after the
    release that deprecates it.

    *external_interface* of ``None`` means "all external interfaces".
    *src_cidr* may restrict the mapping to a specific source range
    (firewall hardening); the default ``"0.0.0.0/0"`` accepts any source.

    *unreported_matches* names each match condition that no field of the record states, in the
    device's own words, with its value (``dscp=46``, not ``dscp``). The words are sorted, so two
    reads of one rule are equal. The empty tuple means that the reported fields are the whole match.
    When a later release gives a condition a field of its own, its word also stays here for the
    deprecation period, 6 months, beside the new field. Where the member says so, a rule also names
    here another rule, of this list or another, that decides part of its traffic.

    ``PortMappingProtocol`` has no ``ANY``, so the read raises over a mapping of a protocol it has
    no member for, naming the mapping. ``Firewall.add_port_mapping`` refuses a non-empty
    *unreported_matches* per value.
    """

    name: str
    external_port: int
    protocol: PortMappingProtocol | str
    internal_host: str
    internal_port: int
    external_interface: str | None = None
    src_cidr: str = "0.0.0.0/0"
    description: str = ""
    enabled: bool = True
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


@dataclass
class Connection:
    """A single tracked connection / flow as observed by the conntrack template.

    Direction is original → reply. *bytes_orig* / *packets_orig* count
    the original direction; *bytes_reply* / *packets_reply* count the
    reverse path.

    *protocol* is a :class:`~testprotocols.models.RuleProtocol`, never ``ANY``: a
    flow has one transport. A plain ``str`` naming a member is accepted and stored as
    given. *state* is the device's own word and is stored as given. It is protocol-specific,
    for example:

    - TCP: ``SYN_SENT``, ``SYN_RECV``, ``ESTABLISHED``, ``FIN_WAIT``,
      ``CLOSE_WAIT``, ``LAST_ACK``, ``TIME_WAIT``, ``CLOSE``, ``LISTEN``.
    - UDP / ICMP / other: ``UNREPLIED``, ``ASSURED``, or a driver-specific
      state.

    *translated_src* / *translated_dst* are populated (non-None) when NAT
    is altering this flow. *src_port* / *dst_port* are ``None`` for ICMP.

    Deprecated: the plain ``str`` form of *protocol*; the field narrows to
    :class:`~testprotocols.models.RuleProtocol`. Removal not before the first release 6
    months after the release that deprecates it.
    """

    protocol: RuleProtocol | str
    src_ip: str
    dst_ip: str
    src_port: int | None
    dst_port: int | None
    state: str
    timeout_seconds: int
    bytes_orig: int
    bytes_reply: int
    packets_orig: int
    packets_reply: int
    translated_src: str | None = None
    translated_dst: str | None = None
    mark: int | None = None
    zone: str | None = None


@dataclass
class ConntrackStats:
    """Conntrack table-level aggregate counters.

    *count* and *max* are the only universally available values; the
    remaining fields are populated where the driver can report them.
    ``None`` means "driver does not expose this counter", not zero.
    """

    count: int
    max: int
    inserted: int | None = None
    deleted: int | None = None
    drops: int | None = None
    early_drops: int | None = None
    invalid: int | None = None
    search_restarts: int | None = None


@dataclass
class Zone:
    """A named firewall zone — a group of interfaces and / or networks
    sharing default-input / default-forward / default-output policy.

    Models the OpenWrt-style zone model (also maps to firewalld zones,
    pfSense interface groups, etc.). Empty *interfaces* and *networks*
    lists are valid (zone exists but is not yet bound).

    *default_input* / *default_forward* / *default_output* are a
    :class:`DefaultAction` (``accept``, ``drop``, ``reject``) and govern traffic that
    doesn't match any explicit rule. A plain ``str`` naming one is accepted and stored as
    given (a member compares equal to its text); the defaults stay the released
    ``"drop"``, ``"drop"`` and ``"accept"``. *masquerade* enables auto-SNAT on
    egress traffic from this zone; *mss_clamping* enables PMTU clamping
    (helpful on PPPoE WAN zones).

    Deprecated: the plain ``str`` form of *default_input*, *default_forward* and
    *default_output*; each field narrows to :class:`DefaultAction`. Removal not before the
    first release 6 months after the release that deprecates it.

    ``enabled`` is the zone's own administrative state. ``False`` means the device holds the zone
    switched off, with its members and defaults; ``True`` otherwise, also on a family whose zones
    have no such switch. ``list_zones`` and ``get_zone`` report it;
    ``FirewallZones.set_zone_enabled`` writes it. ``add_zone`` creates a zone that is on, and
    every other write keeps the zone's state. It is not the device-wide zone firewall switch
    (``FirewallZones.get_zone_firewall_enabled``).
    """

    name: str
    interfaces: list[str] = field(default_factory=list[str])
    networks: list[str] = field(default_factory=list[str])
    default_input: DefaultAction | str = "drop"
    default_forward: DefaultAction | str = "drop"
    default_output: DefaultAction | str = "accept"
    masquerade: bool = False
    mss_clamping: bool = False
    enabled: bool = field(default=True, kw_only=True)


@dataclass
class ZonePolicy:
    """Default forwarding action between two zones.

    Models the per-zone-pair forwarding link in OpenWrt-style firewalls.
    More specific traffic between the same pair is still controlled by
    ``FirewallRule`` records (in ``packet_filter`` or ``firewall``);
    this is the fall-through.

    *action* is a :class:`DefaultAction`; a plain ``str`` naming one is stored as given.
    ``DefaultAction.ACCEPT`` covers every protocol (``FirewallZones.set_forwarding``).

    Deprecated: the plain ``str`` form of *action*; the field narrows to
    :class:`DefaultAction`. Removal not before the first release 6 months after the release
    that deprecates it.

    ``enabled`` is the pair's own administrative state. ``False`` means the device holds the
    pair's policy switched off; ``True`` otherwise, also on a family whose pairs have no such
    switch. ``list_forwarding`` reports it; ``FirewallZones.set_forwarding`` writes it with the
    pair's action. On a family that holds one switch for both directions of a pair, both
    directions read the same value.
    """

    src_zone: str
    dst_zone: str
    action: DefaultAction | str
    enabled: bool = field(default=True, kw_only=True)


@dataclass(frozen=True, kw_only=True)
class InterfaceGroup:
    """A named group of interfaces that firewall rules can refer to
    (``FirewallZones.list_interface_groups``, read-only).

    *is_zone* says whether ``FirewallZones.list_zones`` returns it. *interfaces* are its members,
    sorted; ``None``: the device works them out itself (a built-in group, or one that takes in or
    leaves out other groups), and the driver's docstring says how to see them.
    """

    name: str
    interfaces: tuple[str, ...] | None  # sorted; None = the device works them out itself
    is_zone: bool  # list_zones returns it


# --- Policy routes ---


class PolicyRouteAction(StrEnum):
    """What a policy route does with a flow (``PolicyRoute.action``)."""

    NEXT_HOP = "next_hop"
    INTERFACE = "interface"  # a tunnel interface included
    TUNNEL = "tunnel"  # a tunnel or label-switched path that is no interface
    TABLE = "table"  # looked up in another routing table or instance
    DROP = "drop"
    EXEMPT = "exempt"  # not policy routed: the ordinary routing decides
    UNKNOWN = "unknown"  # the driver does not recognise the action


class PolicyRouteTraffic(StrEnum):
    """Whose traffic a policy route acts on (``PolicyRoute.traffic``)."""

    RECEIVED = "received"  # traffic that arrives on an interface
    OWN = "own"  # traffic the device itself sends
    UNSTATED = "unstated"  # the family does not say which


@dataclass(frozen=True, kw_only=True)
class PolicyRoute:
    """One entry by which the device forwards a flow otherwise than its routing table or its tunnels
    would (``SiteToSiteVpn.get_policy_routes``, read-only).

    *match* is what the entry matches; ``None`` where it has conditions and no ``FlowMatch`` field
    states any. *unreported_matches* names each condition no field states, also one on the routing
    table (an action taken only where no route is found). *action* is the kind of what the entry
    does with the flow, *target* the rest in the device's own words: the address, the interface, the
    table; ``()`` where the action names none. Where an entry holds several actions, *action* is the
    first the device tries and *target* names what they lead to in that order, one element each. An
    entry that matches and has no forwarding action is ``EXEMPT``. With ``UNKNOWN``, *target* holds
    the device's words for the action, as one element.

    *traffic* says whose traffic the entry acts on. *interfaces* are those the traffic arrives on,
    sorted by name and then by the kind's value; ``()`` means every interface. With ``OWN`` it is
    always ``()``, and says nothing.

    *enabled* is the entry's own administrative state. *is_exclusion* marks an entry that
    ``SiteToSiteVpn.get_vpn_exclusions`` returns.
    """

    match: FlowMatch | None  # None = conditions are held and no field of the match states any
    action: PolicyRouteAction
    target: tuple[str, ...]  # the device's own words; () = the action names none
    traffic: PolicyRouteTraffic
    interfaces: tuple[RuleInterface, ...]  # () = every interface; with OWN always ()
    enabled: bool  # the entry's own state; False = held off
    is_exclusion: bool  # get_vpn_exclusions returns it
    unreported_matches: tuple[str, ...]  # () = none


# --- The rule table of an appliance ---


class PolicyListName(StrEnum):
    """A rule list of this contract, by the read that returns it (``PolicyTableRule.lists``)."""

    OUTBOUND = "outbound"  # L3Firewall.get_outbound_rules
    INBOUND = "inbound"  # L3Firewall.get_inbound_rules
    VPN = "vpn"  # L3Firewall.get_vpn_rules
    APPLICATION = "application"  # L7Firewall.get_rules
    URL = "url"  # ContentFiltering.get_url_patterns


@dataclass(frozen=True, kw_only=True)
class PolicyTableRule:
    """One rule of an appliance's rule table (``L3Firewall.get_rule_table``, read-only).

    *lists* names every list whose read returns the rule, one or several; ``()`` means that none
    does. *rule* is equal to the one that read returns; where *lists* is empty it is an ``L7Rule``
    if the rule matches an application, else an ``L3Rule``. *ingress* and *egress* hold the
    interfaces, interface lists or zones the rule names on each side, each with its kind
    (``RuleInterface``, as in ``TableRule``), sorted by name and then by the kind's value; ``()``
    means that it names none: every one. *enabled* is the rule's own state; where *rule* has that
    field, the two agree. *unreported_matches* names the conditions that neither *rule* nor another
    field here states, for a record without such a field (``UrlPattern``); it is ``()`` where *rule*
    names them itself.

    *is_default* marks what the device holds as the answer for traffic no other rule matched: a rule
    of a default set, or a policy's default action. It stands behind every rule it is the answer
    for: behind the whole table, behind the other policy sets of a stack (the rules of the default
    set in their own order), or behind the rules of its own pair of zones. What the device does
    without any setting is stated in the driver's docstring.

    *policy* is the device's name of the policy or policy set that holds the rule; ``None`` where
    the family has neither.
    """

    rule: L3Rule | L7Rule | UrlPattern
    lists: tuple[PolicyListName, ...]  # () = no list read returns the rule
    ingress: tuple[RuleInterface, ...]  # () = the rule names none: every one
    egress: tuple[RuleInterface, ...]  # () = the rule names none: every one
    enabled: bool  # the rule's own state; False = held off
    is_default: bool  # the answer for traffic no other rule matched
    unreported_matches: tuple[str, ...]  # what neither rule nor another field states; () = none
    policy: str | None  # the policy or policy set that holds the rule; None = the family has none
