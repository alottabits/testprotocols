"""testoperations reads a record's text field and its typed twin the same way, whichever form
the driver filled: text only (a released driver), typed only (a new driver) or both."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from testoperations.pairs import (
    firewall_rule_dst_ports,
    flow_match_dst_ports,
    flow_match_src_ports,
    l3_rule_dst_cidrs,
    l3_rule_dst_ports,
    l3_rule_src_cidrs,
    l3_rule_src_ports,
    l7_rule_match,
    nat_rule_dst_ports,
    nat_rule_translated_ports,
    port_forward_rule_local_ports,
    port_forward_rule_public_ports,
    qos_rule_classifier,
    security_event_timestamp,
    shaping_rule_match,
    switch_acl_rule_dst_ports,
    switch_acl_rule_src_ports,
)
from testprotocols.models import (
    ApplicationCategory,
    CategoryMatch,
    DscpMatch,
    FirewallRule,
    FlowMatch,
    HostMatch,
    L3Rule,
    L7MatchType,
    L7Rule,
    LimitBurst,
    NatRule,
    PortForwardRule,
    PortRange,
    QosClassifier,
    QosRule,
    RuleAction,
    RuleProtocol,
    SecurityAction,
    SecurityEvent,
    ShapingRule,
    SwitchAclRule,
    ThreatCategory,
)

_PORTS = (PortRange.single(22), PortRange(80, 90))
_TEXT = "22,80-90"


def _rule(dst_port: str | None, dst_ports: tuple[PortRange, ...] | None) -> FirewallRule:
    return FirewallRule(
        name="r",
        action="allow",
        protocol="tcp",
        src_cidr="any",
        dst_cidr="any",
        dst_port=dst_port,
        dst_ports=dst_ports,
    )


def _nat(**ports: object) -> NatRule:
    return NatRule(name="n", mode="dnat", interface="wan0", **ports)  # type: ignore[arg-type]  # the keyword values are `object`


def _l3(**ports: object) -> L3Rule:
    return L3Rule(action=RuleAction.DENY, **ports)  # type: ignore[arg-type]  # the keyword values are `object`


def _event(ts: str | None, timestamp: datetime | None) -> SecurityEvent:
    return SecurityEvent(
        ts=ts,
        src_ip="192.0.2.1",
        dst_ip="198.51.100.1",
        protocol=RuleProtocol.TCP,
        action=SecurityAction.BLOCKED,
        category=ThreatCategory.MALWARE,
        timestamp=timestamp,
    )


def _qos(match: str | None, classifier: QosClassifier | None) -> QosRule:
    return QosRule(name="q", match=match, classifier=classifier)


def _same_either_form[R](
    read: Callable[[R], object],
    text_only: R,
    typed_only: R,
    both: R,
    expected: object,
) -> None:
    assert read(text_only) == expected
    assert read(typed_only) == expected
    assert read(both) == expected


def test_reads_accept_either_form() -> None:
    _same_either_form(
        firewall_rule_dst_ports,
        _rule(_TEXT, None),
        _rule(None, _PORTS),
        _rule(_TEXT, _PORTS),
        _PORTS,
    )
    _same_either_form(
        nat_rule_dst_ports,
        _nat(dst_port=_TEXT),
        _nat(dst_ports=_PORTS),
        _nat(dst_port=_TEXT, dst_ports=_PORTS),
        _PORTS,
    )
    _same_either_form(
        nat_rule_translated_ports,
        _nat(translated_port="8080"),
        _nat(translated_ports=(PortRange.single(8080),)),
        _nat(translated_port="8080", translated_ports=(PortRange.single(8080),)),
        (PortRange.single(8080),),
    )
    _same_either_form(
        l3_rule_src_ports,
        _l3(src_port=_TEXT),
        _l3(src_ports=_PORTS),
        _l3(src_port=_TEXT, src_ports=_PORTS),
        _PORTS,
    )
    _same_either_form(
        l3_rule_dst_ports,
        _l3(dst_port=_TEXT),
        _l3(dst_ports=_PORTS),
        _l3(dst_port=_TEXT, dst_ports=_PORTS),
        _PORTS,
    )
    when = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    _same_either_form(
        security_event_timestamp,
        _event("2026-01-02T03:04:05Z", None),
        _event(None, when),
        _event("2026-01-02T03:04:05+00:00", when),
        when,
    )
    classifier = QosClassifier(
        vlan=10, protocol=RuleProtocol.UDP, dst_ports=(PortRange(5060, 5061),)
    )
    _same_either_form(
        qos_rule_classifier,
        _qos("vlan=10,protocol=udp,dstPortRange=5060-5061", None),
        _qos(None, classifier),
        _qos("vlan=10,protocol=udp,dstPortRange=5060-5061", classifier),
        classifier,
    )


def test_the_any_spelling_and_the_empty_tuple_agree() -> None:
    assert firewall_rule_dst_ports(_rule("any", None)) == ()
    assert firewall_rule_dst_ports(_rule(None, ())) == ()
    assert l3_rule_dst_ports(_l3(dst_port="any")) == ()
    assert nat_rule_dst_ports(_nat(dst_port="")) == ()
    assert nat_rule_dst_ports(_nat(dst_port="any")) == ()


def test_released_defaults_read_as_the_released_default() -> None:
    # L3Rule's released default text is "any": every port, the empty tuple.
    assert l3_rule_src_ports(_l3()) == ()
    assert l3_rule_dst_ports(_l3()) == ()
    # NatRule's released default text is "": no port, the empty tuple.
    assert nat_rule_dst_ports(_nat()) == ()
    assert nat_rule_translated_ports(_nat()) == ()


def test_the_typed_form_wins_over_a_default_text() -> None:
    # A typed-only producer leaves the text at its released default; the typed form is read.
    assert l3_rule_dst_ports(_l3(dst_ports=_PORTS)) == _PORTS
    assert nat_rule_dst_ports(_nat(dst_ports=_PORTS)) == _PORTS


def test_text_set_to_none_reads_the_released_default() -> None:
    # A producer may pass None for a defaulted text field and leave the typed form unfilled.
    assert l3_rule_src_ports(_l3(src_port=None)) == ()
    assert l3_rule_dst_ports(_l3(dst_port=None)) == ()
    assert nat_rule_dst_ports(_nat(dst_port=None)) == ()
    assert nat_rule_translated_ports(_nat(translated_port=None)) == ()


def test_neither_filled_on_a_released_required_field_raises() -> None:
    with pytest.raises(ValueError, match=r"FirewallRule\.dst_port"):
        firewall_rule_dst_ports(_rule(None, None))


def test_an_absent_value_is_a_filled_value() -> None:
    # The typed twin of ``ts`` and of ``match`` holds ``None`` as a value (no time reported;
    # every frame), so a record whose two fields are ``None`` reads as that value.
    assert security_event_timestamp(_event(None, None)) is None
    assert security_event_timestamp(_event("", None)) is None
    assert qos_rule_classifier(_qos(None, None)) is None
    assert qos_rule_classifier(_qos("", None)) is None


def test_free_qos_text_has_no_classifier() -> None:
    assert qos_rule_classifier(_qos("vlan 10", None)) is None


def test_malformed_text_raises() -> None:
    with pytest.raises(ValueError, match="port"):
        firewall_rule_dst_ports(_rule("http", None))
    with pytest.raises(ValueError, match="timestamp"):
        security_event_timestamp(_event("yesterday", None))


@pytest.mark.parametrize(
    "text",
    [
        "2026-10-04T12:30:05Z",
        "2026-10-04T12:30:05+00:00",
        "2026-10-04T12:30:05.250000+00:00",
        "2026-10-04T12:30:05",
        "2026-10-04T14:30:05+02:00",
        "2026-10-04 12:30:05",
    ],
)
def test_released_timestamp_spellings_parse(text: str) -> None:
    assert security_event_timestamp(_event(text, None)) == datetime.fromisoformat(text)


def test_a_naive_timestamp_text_stays_naive() -> None:
    when = security_event_timestamp(_event("2026-10-04T12:30:05", None))
    assert when is not None
    assert when.tzinfo is None


def test_the_pair_readers_are_public_api() -> None:
    """``testoperations.pairs`` is public: every reader and parser is exported, states its
    read rule and its removal with the text fields."""
    import testoperations.pairs as pairs

    readers = {
        "firewall_rule_dst_ports",
        "nat_rule_dst_ports",
        "nat_rule_translated_ports",
        "l3_rule_src_ports",
        "l3_rule_dst_ports",
        "security_event_timestamp",
        "qos_rule_classifier",
        "switch_acl_rule_src_ports",
        "switch_acl_rule_dst_ports",
        "flow_match_src_ports",
        "flow_match_dst_ports",
        "port_forward_rule_public_ports",
        "port_forward_rule_local_ports",
        "shaping_rule_match",
        "l7_rule_match",
        "l3_rule_traffic_logging",  # addendum P11
        "l3_rule_src_cidrs",  # filter and NAT rules, P7
        "l3_rule_dst_cidrs",
    }
    parsers = {
        "parse_port_ranges",
        "parse_nat_port_ranges",
        "parse_timestamp",
        "parse_qos_classifier",
        "parse_traffic_match",
        "parse_acl_binding",
    }
    assert set(pairs.__all__) == readers | parsers
    for name in pairs.__all__:
        doc = getattr(pairs, name).__doc__ or ""
        assert "Removed in the release that removes" in doc, name
    for name in readers:
        assert "Read rule:" in (getattr(pairs, name).__doc__ or ""), name


def test_managed_router_pairs_accept_either_form() -> None:
    ports = (PortRange.single(22), PortRange(80, 90))
    _same_either_form(
        switch_acl_rule_dst_ports,
        SwitchAclRule(RuleAction.ALLOW, dst_port="22,80-90"),
        SwitchAclRule(RuleAction.ALLOW, dst_ports=ports),
        SwitchAclRule(RuleAction.ALLOW, dst_port="22,80-90", dst_ports=ports),
        ports,
    )
    _same_either_form(
        flow_match_src_ports,
        FlowMatch(src_port="22,80-90"),
        FlowMatch(src_ports=ports),
        FlowMatch(src_port="22,80-90", src_ports=ports),
        ports,
    )
    one = (PortRange.single(2222),)
    _same_either_form(
        port_forward_rule_public_ports,
        PortForwardRule("f", RuleProtocol.TCP, "2222", "192.0.2.10", "22"),
        PortForwardRule("f", RuleProtocol.TCP, None, "192.0.2.10", None, public_ports=one),
        PortForwardRule("f", RuleProtocol.TCP, "2222", "192.0.2.10", "22", public_ports=one),
        one,
    )
    host = HostMatch("example.com")
    _same_either_form(
        shaping_rule_match,
        ShapingRule("s", L7MatchType.HOST, "example.com"),
        ShapingRule("s", None, None, match=host),
        ShapingRule("s", L7MatchType.HOST, "example.com", match=host),
        host,
    )
    category = CategoryMatch(ApplicationCategory.PEER_TO_PEER)
    _same_either_form(
        l7_rule_match,
        L7Rule(RuleAction.DENY, L7MatchType.APPLICATION_CATEGORY, "peer_to_peer"),
        L7Rule(RuleAction.DENY, None, None, match=category),
        L7Rule(RuleAction.DENY, L7MatchType.APPLICATION_CATEGORY, "peer_to_peer", match=category),
        category,
    )


def test_a_released_default_reads_as_its_meaning() -> None:
    assert switch_acl_rule_src_ports(SwitchAclRule(RuleAction.ALLOW)) == ()  # "any"
    assert flow_match_dst_ports(FlowMatch(dst_port=None)) == ()  # None reads as "any"


def test_a_required_pair_with_neither_form_names_the_field() -> None:
    with pytest.raises(ValueError, match=r"PortForwardRule\.public_port"):
        port_forward_rule_public_ports(
            PortForwardRule("f", RuleProtocol.TCP, None, "192.0.2.10", None)
        )
    with pytest.raises(ValueError, match=r"ShapingRule\.match_type"):
        shaping_rule_match(ShapingRule("s", None, None))
    with pytest.raises(ValueError, match=r"L7Rule\.match_type"):
        l7_rule_match(L7Rule(RuleAction.DENY, L7MatchType.HOST, None))


def test_the_addresses_of_an_l3_rule_accept_either_form() -> None:
    pair = ("192.0.2.0/25", "198.51.100.0/24")
    text = "192.0.2.0/25, 198.51.100.0/24"
    _same_either_form(
        l3_rule_src_cidrs,
        _l3(src_cidr=text),
        _l3(src_cidrs=pair),
        _l3(src_cidr=text, src_cidrs=pair),
        pair,
    )
    _same_either_form(
        l3_rule_dst_cidrs,
        _l3(dst_cidr=text),
        _l3(dst_cidrs=pair),
        _l3(dst_cidr=text, dst_cidrs=pair),
        pair,
    )
    for rule in (_l3(), _l3(src_cidr=None, dst_cidr=None), _l3(src_cidrs=(), dst_cidrs=())):
        assert l3_rule_src_cidrs(rule) == l3_rule_dst_cidrs(rule) == ()
    # Where the tuple is filled it counts, whatever the text says.
    assert l3_rule_src_cidrs(_l3(src_cidr="203.0.113.0/24", src_cidrs=())) == ()


def test_a_match_is_none_only_where_every_condition_is_a_word() -> None:
    words = ("protocol=47",)
    assert shaping_rule_match(ShapingRule("s", None, None, unreported_matches=words)) is None
    assert l7_rule_match(L7Rule(RuleAction.DENY, None, None, unreported_matches=words)) is None
    dscp = DscpMatch(frozenset({46}))
    rule = ShapingRule("s", None, None, match=dscp, unreported_matches=words)
    assert shaping_rule_match(rule) == dscp
    # Half a released pair stays an error, and so does no match without a word.
    half = ShapingRule("s", L7MatchType.HOST, None, unreported_matches=words)
    with pytest.raises(ValueError, match=r"ShapingRule\.match_type"):
        shaping_rule_match(half)
    with pytest.raises(ValueError, match=r"L7Rule\.match_type"):
        l7_rule_match(L7Rule(RuleAction.DENY, None, None))


def test_the_burst_of_a_limit_is_no_part_of_the_match() -> None:
    host = HostMatch("video.example.com")
    bare = ShapingRule("s", None, None, bandwidth_limit_kbps=10_000, match=host)
    burst = LimitBurst(committed_bytes=5_000_000)
    held = ShapingRule("s", None, None, bandwidth_limit_kbps=10_000, match=host, limit_burst=burst)
    assert held != bare
    assert shaping_rule_match(held) == shaping_rule_match(bare) == host


def test_a_forward_reads_each_port_on_its_own() -> None:
    rule = PortForwardRule(
        "f", RuleProtocol.TCP, None, "192.0.2.10", "22", public_ports=(PortRange.single(2222),)
    )
    assert port_forward_rule_public_ports(rule) == (PortRange.single(2222),)
    assert port_forward_rule_local_ports(rule) == (PortRange.single(22),)
    with pytest.raises(ValueError, match=r"PortForwardRule\.local_port"):
        port_forward_rule_local_ports(
            PortForwardRule("f", RuleProtocol.TCP, "2222", "192.0.2.10", None)
        )


# addendum P11: L3Rule.syslog_enabled and its typed successor traffic_logging


def test_l3_rule_traffic_logging_reads_the_typed_form_first() -> None:
    from testoperations.pairs import l3_rule_traffic_logging
    from testprotocols.models import TrafficLogging

    deny = RuleAction.DENY
    for level in TrafficLogging:
        assert l3_rule_traffic_logging(L3Rule(deny, traffic_logging=level)) is level
        # the typed form wins over the released flag, whichever value the flag has
        both = L3Rule(deny, syslog_enabled=True, traffic_logging=level)
        assert l3_rule_traffic_logging(both) is level
    assert l3_rule_traffic_logging(L3Rule(deny)) is TrafficLogging.OFF  # released default False
    assert l3_rule_traffic_logging(L3Rule(deny, syslog_enabled=False)) is TrafficLogging.OFF
    # the released True also covered security-only logging: never read as ALL
    assert l3_rule_traffic_logging(L3Rule(deny, syslog_enabled=True)) is None
