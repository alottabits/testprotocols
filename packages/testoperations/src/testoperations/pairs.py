"""Read a record field that has a released text form and a typed form.

During a deprecation period a ``testprotocols`` record keeps a released field that holds a
grammar as text (ports, the addresses of an ``L3Rule``, a timestamp, a QoS classifier, a
traffic match) next to its typed successor, and a driver fills either, or both, describing the
same value. The record holds no code for the
pair, so a test reads it here and gets one answer whichever form the driver filled.

The read rule, for every reader: the typed field when it is filled, else the text field
parsed, else what the released default meant; where the released field was required and the
typed field cannot hold ``None`` as a value, neither form filled raises ``ValueError``
naming the record and field. A typed field that holds ``None`` as a value
(``SecurityEvent.timestamp``: no time reported; ``QosRule.classifier``: every frame) reads
as that ``None``.

An unrestricted side, the typed ``()``, has one released port text per record: ``"any"`` in
``FirewallRule.dst_port`` and in the ``L3Rule``, ``SwitchAclRule`` and ``FlowMatch`` ports,
whose released default it is; ``""``, the released default, or ``"any"`` in the ``NatRule``
ports. In the ``PortForwardRule`` ports ``""`` is no port given. A writer
renders an unrestricted side as ``any``, or in the plane's own spelling where the plane
spells it otherwise. The ``L3Rule`` addresses read the same way: ``()``, the text ``"any"`` and
the text ``None`` are any address.

The parsers also read a released text that has a typed successor outside a record pair: the
``SwitchAcl`` binding text, which ``AccessLists`` holds as an ``AclBinding``.

Each reader and parser here is removed in the release that removes the text fields it
reads (see ``packages/testprotocols/DEPRECATIONS.md``); from then on a
test reads the typed field directly.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime
from typing import assert_never

from testprotocols.models import (
    AclBinding,
    ApplicationCategory,
    ApplicationMatch,
    CategoryMatch,
    FirewallRule,
    FlowMatch,
    HostMatch,
    InterfaceBinding,
    IpRangeMatch,
    L3Rule,
    L7MatchType,
    L7Rule,
    ManagementBinding,
    ManagementService,
    NatRule,
    PortForwardRule,
    PortMatch,
    PortRange,
    QosClassifier,
    QosRule,
    RuleProtocol,
    SecurityEvent,
    ShapingRule,
    SwitchAclRule,
    TrafficLogging,
    TrafficMatch,
    VlanBinding,
)

__all__ = [
    "firewall_rule_dst_ports",
    "flow_match_dst_ports",
    "flow_match_src_ports",
    "l3_rule_dst_cidrs",
    "l3_rule_dst_ports",
    "l3_rule_src_cidrs",
    "l3_rule_src_ports",
    "l3_rule_traffic_logging",
    "l7_rule_match",
    "nat_rule_dst_ports",
    "nat_rule_translated_ports",
    "parse_acl_binding",
    "parse_nat_port_ranges",
    "parse_port_ranges",
    "parse_qos_classifier",
    "parse_timestamp",
    "parse_traffic_match",
    "port_forward_rule_local_ports",
    "port_forward_rule_public_ports",
    "qos_rule_classifier",
    "security_event_timestamp",
    "shaping_rule_match",
    "switch_acl_rule_dst_ports",
    "switch_acl_rule_src_ports",
]

_MAX_PORT = 65535

# --- ports -------------------------------------------------------------------------------


def _port_number(text: str) -> int:
    if not (text.isascii() and text.isdigit()):
        raise ValueError(f"{text!r} is not a port number")
    number = int(text)
    if not 1 <= number <= _MAX_PORT:
        raise ValueError(f"port {number} is outside 1-{_MAX_PORT}")
    return number


def _port_range(first: int, last: int) -> PortRange:
    if first > last:
        raise ValueError(f"port range {first}-{last}: first is above last")
    return PortRange(first, last)


def parse_port_ranges(text: str) -> tuple[PortRange, ...]:
    """Parse the released port text (``FirewallRule.dst_port``, ``L3Rule`` ports) into ranges.

    ``"any"`` gives ``()`` (any port); otherwise a comma list of ``"80"`` or ``"80-90"``
    items (blanks around items are ignored). Anything else, including the empty text,
    raises ``ValueError``.

    Removed in the release that removes the text fields.
    """
    if text == "any":
        return ()
    ranges: list[PortRange] = []
    for item in text.split(","):
        first, dash, last = item.strip().partition("-")
        try:
            low = _port_number(first)
            ranges.append(_port_range(low, _port_number(last) if dash else low))
        except ValueError as bad:
            raise ValueError(f"malformed port spec {text!r}: {bad}") from None
    return tuple(ranges)


def parse_nat_port_ranges(text: str) -> tuple[PortRange, ...]:
    """Parse a released ``NatRule`` port text: ``""`` (no port) gives ``()``; otherwise as
    :func:`parse_port_ranges` (``"any"`` gives ``()`` too).

    Removed in the release that removes the text fields.
    """
    return () if text == "" else parse_port_ranges(text)


def _ports_of(
    typed: tuple[PortRange, ...] | None,
    text: str | None,
    *,
    unset: str | None,
    record: str,
    field: str,
    parse: Callable[[str], tuple[PortRange, ...]] = parse_port_ranges,
) -> tuple[PortRange, ...]:
    """The typed form when filled, else the text parsed, else *unset* parsed (the released
    default's text); *unset* ``None`` (the released field was required) raises."""
    if typed is not None:
        return typed
    if text is not None:
        return parse(text)
    if unset is None:
        raise ValueError(
            f"{record}.{field}: neither the ports nor their released text form is filled"
        )
    return parse(unset)


def firewall_rule_dst_ports(rule: FirewallRule) -> tuple[PortRange, ...]:
    """*rule*'s destination ports (``()`` is any port).

    Read rule: ``dst_ports`` when filled, else ``dst_port`` parsed with
    :func:`parse_port_ranges`; the released ``dst_port`` was required, so a rule with
    neither form filled raises ``ValueError``. Malformed text raises ``ValueError``.

    Removed in the release that removes ``FirewallRule.dst_port``.
    """
    return _ports_of(
        rule.dst_ports, rule.dst_port, unset=None, record="FirewallRule", field="dst_port"
    )


def nat_rule_dst_ports(rule: NatRule) -> tuple[PortRange, ...]:
    """*rule*'s matched destination ports (``()`` is no port restriction).

    Read rule: ``dst_ports`` when filled, else ``dst_port`` parsed with
    :func:`parse_nat_port_ranges`, else (text ``None``) the released default ``""``, no
    port. Malformed text raises ``ValueError``.

    Removed in the release that removes ``NatRule.dst_port``.
    """
    return _ports_of(
        rule.dst_ports,
        rule.dst_port,
        unset="",
        record="NatRule",
        field="dst_port",
        parse=parse_nat_port_ranges,
    )


def nat_rule_translated_ports(rule: NatRule) -> tuple[PortRange, ...]:
    """*rule*'s translated ports (``()`` is no port).

    Read rule: ``translated_ports`` when filled, else ``translated_port`` parsed with
    :func:`parse_nat_port_ranges`, else (text ``None``) the released default ``""``, no
    port. Malformed text raises ``ValueError``.

    Removed in the release that removes ``NatRule.translated_port``.
    """
    return _ports_of(
        rule.translated_ports,
        rule.translated_port,
        unset="",
        record="NatRule",
        field="translated_port",
        parse=parse_nat_port_ranges,
    )


def _cidrs_of(typed: tuple[str, ...] | None, text: str | None) -> tuple[str, ...]:
    """The typed prefixes when filled, else the released text split at its commas."""
    if typed is not None:
        return typed
    if text is None or text == "any":
        return ()
    return tuple(part.strip() for part in text.split(","))


def l3_rule_src_cidrs(rule: L3Rule) -> tuple[str, ...]:
    """*rule*'s source prefixes (``()`` is any address).

    Read rule: ``src_cidrs`` when filled, else ``src_cidr`` split at its commas (``"any"`` and
    ``None`` are any address). The prefixes are returned as spelled.

    Removed in the release that removes ``L3Rule.src_cidr``.
    """
    return _cidrs_of(rule.src_cidrs, rule.src_cidr)


def l3_rule_dst_cidrs(rule: L3Rule) -> tuple[str, ...]:
    """*rule*'s destination prefixes (``()`` is any address).

    Read rule: ``dst_cidrs`` when filled, else ``dst_cidr`` split at its commas (``"any"`` and
    ``None`` are any address). The prefixes are returned as spelled.

    Removed in the release that removes ``L3Rule.dst_cidr``.
    """
    return _cidrs_of(rule.dst_cidrs, rule.dst_cidr)


def l3_rule_src_ports(rule: L3Rule) -> tuple[PortRange, ...]:
    """*rule*'s source ports (``()`` is any port).

    Read rule: ``src_ports`` when filled, else ``src_port`` parsed with
    :func:`parse_port_ranges`, else (text ``None``) the released default ``"any"``.
    Malformed text raises ``ValueError``.

    Removed in the release that removes ``L3Rule.src_port``.
    """
    return _ports_of(rule.src_ports, rule.src_port, unset="any", record="L3Rule", field="src_port")


def l3_rule_dst_ports(rule: L3Rule) -> tuple[PortRange, ...]:
    """*rule*'s destination ports (``()`` is any port).

    Read rule: ``dst_ports`` when filled, else ``dst_port`` parsed with
    :func:`parse_port_ranges`, else (text ``None``) the released default ``"any"``.
    Malformed text raises ``ValueError``.

    Removed in the release that removes ``L3Rule.dst_port``.
    """
    return _ports_of(rule.dst_ports, rule.dst_port, unset="any", record="L3Rule", field="dst_port")


def l3_rule_traffic_logging(rule: L3Rule) -> TrafficLogging | None:
    """*rule*'s logging level.

    Read rule: ``traffic_logging`` when filled; else ``TrafficLogging.OFF`` where
    ``syslog_enabled`` is ``False``; else ``None``, which means "the record states only that the
    rule logs": the released ``True`` also covered security-only logging, so the reader never
    reads it as ``ALL``.

    Removed in the release that removes ``L3Rule.syslog_enabled``.
    """
    if rule.traffic_logging is not None:
        return rule.traffic_logging
    if not rule.syslog_enabled:
        return TrafficLogging.OFF
    return None


def switch_acl_rule_src_ports(rule: SwitchAclRule) -> tuple[PortRange, ...]:
    """*rule*'s source ports (``()`` is any port).

    Read rule: ``src_ports`` when filled, else ``src_port`` parsed with
    :func:`parse_port_ranges`, else (text ``None``) the released default ``"any"``.
    Malformed text raises ``ValueError``.

    Removed in the release that removes ``SwitchAclRule.src_port``.
    """
    return _ports_of(
        rule.src_ports, rule.src_port, unset="any", record="SwitchAclRule", field="src_port"
    )


def switch_acl_rule_dst_ports(rule: SwitchAclRule) -> tuple[PortRange, ...]:
    """*rule*'s destination ports (``()`` is any port).

    Read rule: ``dst_ports`` when filled, else ``dst_port`` parsed with
    :func:`parse_port_ranges`, else (text ``None``) the released default ``"any"``.
    Malformed text raises ``ValueError``.

    Removed in the release that removes ``SwitchAclRule.dst_port``.
    """
    return _ports_of(
        rule.dst_ports, rule.dst_port, unset="any", record="SwitchAclRule", field="dst_port"
    )


def flow_match_src_ports(match: FlowMatch) -> tuple[PortRange, ...]:
    """*match*'s source ports (``()`` is any port).

    Read rule: ``src_ports`` when filled, else ``src_port`` parsed with
    :func:`parse_port_ranges`, else (text ``None``) the released default ``"any"``.
    Malformed text raises ``ValueError``.

    Removed in the release that removes ``FlowMatch.src_port``.
    """
    return _ports_of(
        match.src_ports, match.src_port, unset="any", record="FlowMatch", field="src_port"
    )


def flow_match_dst_ports(match: FlowMatch) -> tuple[PortRange, ...]:
    """*match*'s destination ports (``()`` is any port).

    Read rule: ``dst_ports`` when filled, else ``dst_port`` parsed with
    :func:`parse_port_ranges`, else (text ``None``) the released default ``"any"``.
    Malformed text raises ``ValueError``.

    Removed in the release that removes ``FlowMatch.dst_port``.
    """
    return _ports_of(
        match.dst_ports, match.dst_port, unset="any", record="FlowMatch", field="dst_port"
    )


def port_forward_rule_public_ports(rule: PortForwardRule) -> tuple[PortRange, ...]:
    """*rule*'s public ports (``()``: no port given).

    Read rule: ``public_ports`` when filled, else ``public_port`` parsed with
    :func:`parse_nat_port_ranges` (``""`` is no port); the released ``public_port`` was
    required, so a rule with neither form filled raises ``ValueError``. Each port of the
    rule is read on its own. Malformed text raises ``ValueError``.

    Removed in the release that removes ``PortForwardRule.public_port``.
    """
    return _ports_of(
        rule.public_ports,
        rule.public_port,
        unset=None,
        record="PortForwardRule",
        field="public_port",
        parse=parse_nat_port_ranges,
    )


def port_forward_rule_local_ports(rule: PortForwardRule) -> tuple[PortRange, ...]:
    """*rule*'s local ports (``()``: no port given).

    Read rule: ``local_ports`` when filled, else ``local_port`` parsed with
    :func:`parse_nat_port_ranges` (``""`` is no port); the released ``local_port`` was
    required, so a rule with neither form filled raises ``ValueError``. Each port of the
    rule is read on its own. Malformed text raises ``ValueError``.

    Removed in the release that removes ``PortForwardRule.local_port``.
    """
    return _ports_of(
        rule.local_ports,
        rule.local_port,
        unset=None,
        record="PortForwardRule",
        field="local_port",
        parse=parse_nat_port_ranges,
    )


# --- timestamp ---------------------------------------------------------------------------


def parse_timestamp(text: str) -> datetime | None:
    """Parse a released ISO-8601 timestamp text (``SecurityEvent.ts``) with
    ``datetime.fromisoformat``; ``""`` (no time) gives ``None``. A timezone-naive text stays
    naive. Text that is not ISO-8601 raises ``ValueError``.

    Removed in the release that removes the text fields.
    """
    if text == "":
        return None
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        raise ValueError(f"malformed ISO-8601 timestamp {text!r}") from None


def security_event_timestamp(event: SecurityEvent) -> datetime | None:
    """When *event* happened, or ``None`` when the product reports no time.

    Read rule: ``timestamp`` when filled, else ``ts`` parsed with :func:`parse_timestamp`
    (``""`` is no time), else ``None``: the typed field holds ``None`` as a value (no time
    reported), so an event with neither form filled reads as ``None``. Malformed text raises
    ``ValueError``.

    Removed in the release that removes ``SecurityEvent.ts``.
    """
    if event.timestamp is not None:
        return event.timestamp
    if event.ts is not None:
        return parse_timestamp(event.ts)
    return None


# --- QoS classifier ----------------------------------------------------------------------

# The keys of the released ``QosRule.match`` text, as the released producers write them.
_QOS_KEYS = ("vlan", "protocol", "srcPort", "srcPortRange", "dstPort", "dstPortRange")
_MAX_VLAN = 4094


def _qos_port(value: str) -> PortRange:
    first, dash, last = value.partition("-")
    low = _port_number(first)
    return _port_range(low, _port_number(last) if dash else low)


def _qos_vlan(value: str) -> int:
    if not (value.isascii() and value.isdigit()) or not 1 <= int(value) <= _MAX_VLAN:
        raise ValueError(f"{value!r} is not a VLAN id")
    return int(value)


def parse_qos_classifier(text: str) -> QosClassifier | None:
    """The classifier the released ``QosRule.match`` text spells, or ``None``.

    The released contract gave the text no grammar. Text that is a comma list of
    ``key=value`` terms over the keys the released producers write (a VLAN, a protocol in
    any letter case, source and destination ports, a port or an ``a-b`` range) gives a
    classifier. Anything else (free text such as ``"vlan 10"``, another key, a value that is
    not a VLAN, protocol or port) has no classifier: ``None``. The empty text is ``None`` as
    well (every frame). A repeated key, or both the port and the range key of one
    direction, raises ``ValueError``.

    Removed in the release that removes the text fields.
    """
    body = text.strip()
    if body == "":
        return None
    terms: list[tuple[str, str]] = []
    for term in body.split(","):
        key, equals, value = term.strip().partition("=")
        if not equals or key not in _QOS_KEYS:
            return None
        terms.append((key, value.strip()))
    seen: dict[str, str] = {}
    for key, value in terms:
        group = key.removesuffix("Range")
        if group in seen:
            raise ValueError(f"QosRule.match {text!r}: the term {group!r} is given twice")
        seen[group] = value
    try:
        vlan = _qos_vlan(seen["vlan"]) if "vlan" in seen else None
        protocol = RuleProtocol(seen["protocol"].lower()) if "protocol" in seen else None
        src = (_qos_port(seen["srcPort"]),) if "srcPort" in seen else ()
        dst = (_qos_port(seen["dstPort"]),) if "dstPort" in seen else ()
    except ValueError:
        return None
    return QosClassifier(vlan=vlan, protocol=protocol, src_ports=src, dst_ports=dst)


def qos_rule_classifier(rule: QosRule) -> QosClassifier | None:
    """The traffic *rule* selects, or ``None`` for every frame.

    Read rule: ``classifier`` when filled, else ``match`` parsed with
    :func:`parse_qos_classifier` (text that spells no classifier reads as ``None``, and
    ``match`` keeps the text as given), else ``None``: the typed field holds ``None`` as a
    value (every frame), so a rule with neither form filled reads as ``None``.

    Removed in the release that removes ``QosRule.match``.
    """
    if rule.classifier is not None:
        return rule.classifier
    if rule.match is not None:
        return parse_qos_classifier(rule.match)
    return None


# --- traffic match -----------------------------------------------------------------------

_EVERY_PORT = PortRange(1, _MAX_PORT)


def parse_traffic_match(match_type: L7MatchType, value: str) -> TrafficMatch:
    """The :data:`TrafficMatch` the released ``(match_type, value)`` pair spells.

    *value* is an application name, an ``ApplicationCategory`` value, a host, the released
    port text (``"any"`` is every port, ``PortRange(1, 65535)``) or an address range, by
    *match_type*. An empty value, an unknown category or a port text that names no port
    raises ``ValueError``.

    Removed in the release that removes the text fields.
    """
    if value == "":
        raise ValueError(f"match {match_type!s} without a value names no match")
    kind = L7MatchType(match_type)
    match kind:
        case L7MatchType.APPLICATION:
            return ApplicationMatch(value)
        case L7MatchType.APPLICATION_CATEGORY:
            return CategoryMatch(ApplicationCategory(value))
        case L7MatchType.HOST:
            return HostMatch(value)
        case L7MatchType.PORT:
            return PortMatch(parse_port_ranges(value) or (_EVERY_PORT,))
        case L7MatchType.IP_RANGE:
            return IpRangeMatch(value)
        case _:
            assert_never(kind)


def _match_of(
    record: str, match: TrafficMatch | None, match_type: L7MatchType | None, value: str | None
) -> TrafficMatch:
    """The typed match when filled, else the released pair parsed; a pair with either
    member ``None`` is not filled, and neither form filled raises."""
    if match is not None:
        return match
    if match_type is not None and value is not None:
        return parse_traffic_match(match_type, value)
    raise ValueError(
        f"{record}.match_type: neither the match nor its released pair (match_type and value)"
        " is filled"
    )


def shaping_rule_match(rule: ShapingRule) -> TrafficMatch | None:
    """What *rule* selects; ``None`` where all its conditions are in ``unreported_matches``.

    Read rule: ``match`` when filled, else the released pair parsed with
    :func:`parse_traffic_match`; the released pair was required, so a rule with neither
    form filled (a pair with either member ``None`` is not filled) raises ``ValueError``,
    save where ``unreported_matches`` holds the rule's conditions and ``match_type`` is
    ``None``: that rule reads ``None``.
    Text that names no match raises ``ValueError``.

    Removed in the release that removes ``ShapingRule.match_type`` and ``value``.
    """
    if rule.unreported_matches and rule.match is None and rule.match_type is None:
        return None
    return _match_of("ShapingRule", rule.match, rule.match_type, rule.value)


def l7_rule_match(rule: L7Rule) -> TrafficMatch | None:
    """What *rule* selects; ``None`` where all its conditions are in ``unreported_matches``.

    Read rule: ``match`` when filled, else the released pair parsed with
    :func:`parse_traffic_match`; the released pair was required, so a rule with neither
    form filled (a pair with either member ``None`` is not filled) raises ``ValueError``,
    save where ``unreported_matches`` holds the rule's conditions and ``match_type`` is
    ``None``: that rule reads ``None``.
    Text that names no match raises ``ValueError``.

    Removed in the release that removes ``L7Rule.match_type`` and ``value``.
    """
    if rule.unreported_matches and rule.match is None and rule.match_type is None:
        return None
    return _match_of("L7Rule", rule.match, rule.match_type, rule.value)


# --- ACL binding -------------------------------------------------------------------------

_VLAN_FORM = re.compile(r"vlan:([1-9][0-9]{0,3})")


def parse_acl_binding(text: str) -> AclBinding:
    """The binding the released ``SwitchAcl`` binding text names.

    ``vlan:<id>`` (decimal, no sign or leading zero, 1-4094) is a ``VlanBinding``;
    ``management`` a ``ManagementBinding`` for every service and ``management:<service>``
    one for a ``ManagementService``; any other non-empty text an ``InterfaceBinding``.
    Anything else raises ``ValueError`` naming the text.

    Removed in the release that removes ``SwitchAcl``.
    """
    if text.startswith("vlan:"):
        form = _VLAN_FORM.fullmatch(text)
        if form is None or int(form.group(1)) > _MAX_VLAN:
            raise ValueError(f"ACL binding {text!r}: a VLAN id is 1-4094, decimal")
        return VlanBinding(int(form.group(1)))
    if text == "management":
        return ManagementBinding()
    if text.startswith("management:"):
        try:
            return ManagementBinding(ManagementService(text.removeprefix("management:")))
        except ValueError:
            raise ValueError(f"ACL binding {text!r}: not a ManagementService") from None
    if text == "":
        raise ValueError("ACL binding '': an interface name is not empty")
    return InterfaceBinding(text)
