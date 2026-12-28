"""Tests for the SD-WAN appliance data models + their normalized vocabularies.

The value vocabularies are ``StrEnum``s: members *are* strings (clean JSON/REST
serialization), construction validates an incoming value (runtime safety at the
vendor-ingest boundary), and they give static checking at driver/test call sites.
"""

from __future__ import annotations

from dataclasses import fields
from enum import StrEnum

import pytest
from _helpers import assert_str_value
from testprotocols.models.sdwan_appliance import (
    ApplicationCategory,
    BgpConfig,
    BgpNeighbor,
    BgpPeerStatus,
    BgpSessionState,
    ContentCategory,
    DhcpLease,
    DhcpMode,
    DhcpOption,
    DhcpOptionType,
    FlowMatch,
    IntrusionConfig,
    IntrusionMode,
    IntrusionSensitivity,
    L3Rule,
    L7MatchType,
    L7Rule,
    MalwareMode,
    ReservedRange,
    RuleAction,
    RuleProtocol,
    SecurityAction,
    SecurityEvent,
    ShapingPriority,
    ShapingRule,
    SiteToSiteVpnConfig,
    StaticRoute,
    SteeringScope,
    SyslogRole,
    SyslogServer,
    ThreatCategory,
    UplinkSelectionRule,
    UplinkState,
    UplinkStatus,
    VlanConfig,
    VpnHub,
    VpnPeerState,
    VpnPeerStatus,
    VpnRole,
    VpnSubnet,
)


def test_normalized_vocabularies_are_strenums() -> None:
    assert issubclass(RuleAction, StrEnum)
    assert issubclass(RuleProtocol, StrEnum)


def test_members_are_strings_for_clean_serialization() -> None:
    assert_str_value(RuleAction.ALLOW, "allow")
    assert isinstance(RuleAction.DENY, str)
    assert_str_value(RuleProtocol.ICMP6, "icmp6")


def test_construction_validates_at_the_boundary() -> None:
    # a driver narrows a vendor value with RuleAction(value); a bad value raises
    assert RuleAction("deny") is RuleAction.DENY
    with pytest.raises(ValueError):
        RuleAction("permit")


def test_rule_protocol_vocabulary() -> None:
    assert {p.value for p in RuleProtocol} == {"tcp", "udp", "icmp", "icmp6", "any"}


def test_l3rule_uses_the_normalized_vocabulary() -> None:
    rule = L3Rule(action=RuleAction.DENY, protocol=RuleProtocol.TCP, dst_cidr="1.1.1.1/32")
    assert rule.action == "deny"
    assert rule.protocol == "tcp"
    assert L3Rule(action=RuleAction.ALLOW).protocol is RuleProtocol.ANY


def test_content_category_is_a_normalized_strenum_taxonomy() -> None:
    assert issubclass(ContentCategory, StrEnum)
    assert_str_value(ContentCategory.GAMBLING, "gambling")
    assert_str_value(ContentCategory.SPORTS, "sports")
    # a fuller standard set is seeded (not just the evidenced two)
    assert len(ContentCategory) >= 20
    with pytest.raises(ValueError):
        ContentCategory("not_a_category")


def test_application_category_is_a_normalized_strenum_taxonomy() -> None:
    assert issubclass(ApplicationCategory, StrEnum)
    assert_str_value(ApplicationCategory.VIDEO_STREAMING, "video_streaming")
    # evidence-driven member: L7 block-by-app-category acceptance test (sports)
    assert_str_value(ApplicationCategory.SPORTS, "sports")
    assert len(ApplicationCategory) >= 15
    with pytest.raises(ValueError):
        ApplicationCategory("not_a_category")


def test_l7_match_type_and_rule() -> None:
    assert issubclass(L7MatchType, StrEnum)
    rule = L7Rule(
        action=RuleAction.DENY,
        match_type=L7MatchType.APPLICATION_CATEGORY,
        value=ApplicationCategory.SOCIAL_NETWORKING,
    )
    assert rule.action == "deny"
    assert rule.match_type == "application_category"
    assert rule.value == "social_networking"


def test_shaping_rule_uses_normalized_vocabulary() -> None:
    assert issubclass(ShapingPriority, StrEnum)
    rule = ShapingRule(
        name="cap-video",
        match_type=L7MatchType.APPLICATION_CATEGORY,
        value=ApplicationCategory.VIDEO_STREAMING,
        bandwidth_limit_kbps=5000,
        dscp_tag=34,
        priority=ShapingPriority.LOW,
    )
    assert rule.priority == "low"
    default = ShapingRule(name="x", match_type=L7MatchType.HOST, value="1.2.3.4")
    assert default.priority is None
    assert default.priority_level is None


def test_uplink_state_and_status() -> None:
    assert issubclass(UplinkState, StrEnum)
    assert {s.value for s in UplinkState} == {
        "up",
        "degraded",
        "connecting",
        "down",
        "standby",
        "not_connected",
        "unknown",
    }
    up = UplinkStatus(name="wan1", state=UplinkState.UP, ip="203.0.113.5")
    assert up.state == "up"


def test_syslog_role_and_server() -> None:
    assert issubclass(SyslogRole, StrEnum)
    srv = SyslogServer(host="10.0.0.1", roles=[SyslogRole.EVENT_LOG, SyslogRole.SECURITY])
    assert srv.port == 514
    assert SyslogRole.FLOWS in {r for r in SyslogRole}


def test_threat_prevention_vocabularies() -> None:
    vocabularies = (
        IntrusionMode,
        IntrusionSensitivity,
        MalwareMode,
        SecurityAction,
        ThreatCategory,
    )
    for enum_cls in vocabularies:
        assert issubclass(enum_cls, StrEnum)
    assert {m.value for m in IntrusionMode} == {"disabled", "detection", "prevention"}
    assert {s.value for s in IntrusionSensitivity} == {"low", "medium", "high"}
    cfg = IntrusionConfig(mode=IntrusionMode.PREVENTION, sensitivity=IntrusionSensitivity.HIGH)
    assert cfg.mode == "prevention"
    evt = SecurityEvent(
        ts="2026-06-11T10:00:00Z",
        src_ip="10.0.0.5",
        dst_ip="198.51.100.4",
        protocol=RuleProtocol.TCP,
        action=SecurityAction.BLOCKED,
        category=ThreatCategory.MALWARE,
    )
    assert evt.action == "blocked"
    assert evt.category == "malware"


def test_vlan_and_dhcp_models() -> None:
    assert issubclass(DhcpMode, StrEnum)
    assert issubclass(DhcpOptionType, StrEnum)
    vlan = VlanConfig(
        vlan_id=100,
        name="data",
        subnet="10.0.100.0/24",
        appliance_ip="10.0.100.1",
        dhcp_options=[DhcpOption(code=42, type=DhcpOptionType.IP, value="10.0.100.2")],
    )
    assert vlan.dhcp_mode is DhcpMode.SERVER  # default
    assert vlan.dhcp_lease_seconds == 86400
    lease = DhcpLease(mac="00:11:22:33:44:55", ip="10.0.100.50", hostname="host1", vlan_id=100)
    assert lease.ip == "10.0.100.50"


def test_vlan_config_relay_targets_and_interface() -> None:
    vlan = VlanConfig(vlan_id=100, name="data", subnet="10.0.100.0/24", appliance_ip="10.0.100.1")
    assert vlan.relay_targets == []
    assert vlan.interface is None
    other = VlanConfig(vlan_id=101, name="v", subnet="10.0.101.0/24", appliance_ip="10.0.101.1")
    assert other.relay_targets is not vlan.relay_targets  # a fresh list per record
    relayed = VlanConfig(
        vlan_id=102,
        name="relayed",
        subnet="10.0.102.0/24",
        appliance_ip="10.0.102.1",
        dhcp_mode=DhcpMode.RELAY,
        relay_targets=["192.0.2.10", "192.0.2.11"],
        interface="lan2",
    )
    assert relayed.relay_targets == ["192.0.2.10", "192.0.2.11"]
    assert relayed.interface == "lan2"
    names = [f.name for f in fields(VlanConfig)]
    # the two new fields follow every released field, so released positional calls hold; the two
    # keyword-only state fields come after them (own state per object, P5, P14)
    assert names[-5:] == ["relay_targets", "interface", "enabled", "dhcp_enabled", "vrf"]
    assert names[:-5] == [
        "vlan_id",
        "name",
        "subnet",
        "appliance_ip",
        "dhcp_mode",
        "dhcp_lease_seconds",
        "dns_servers",
        "dhcp_options",
        "reservations",
        "reserved_ranges",
    ]


def test_vpn_vocabularies_are_normalized_strenums() -> None:
    assert issubclass(VpnRole, StrEnum)
    assert issubclass(VpnPeerState, StrEnum)
    # members are strings; construction validates at the vendor-ingest boundary
    assert_str_value(VpnRole.SPOKE, "spoke")
    assert VpnRole("hub") is VpnRole.HUB
    assert_str_value(VpnPeerState.REACHABLE, "reachable")
    with pytest.raises(ValueError):
        VpnRole("mesh")  # not seeded — grows on evidence
    with pytest.raises(ValueError):
        VpnPeerState("degraded")


def test_site_to_site_vpn_config_models() -> None:
    hub = VpnHub(name="hub-1")
    assert hub.use_default_route is False
    subnet = VpnSubnet(subnet="192.168.10.0/24")
    assert subnet.advertise is True
    config = SiteToSiteVpnConfig(role=VpnRole.SPOKE, hubs=[hub], subnets=[subnet])
    assert config.role is VpnRole.SPOKE
    assert config.hubs[0].name == "hub-1"
    # role-only construction: hubs/subnets default to empty, instances independent
    a = SiteToSiteVpnConfig(role=VpnRole.DISABLED)
    b = SiteToSiteVpnConfig(role=VpnRole.HUB)
    a.hubs.append(hub)
    assert b.hubs == []


def test_vpn_peer_status_model() -> None:
    peer = VpnPeerStatus(name="hub-1", state=VpnPeerState.REACHABLE)
    assert peer.uplink == ""
    assert peer.state == "reachable"  # StrEnum: serializes as the plain string


def test_steering_scope_and_flow_match() -> None:
    assert issubclass(SteeringScope, StrEnum)
    assert SteeringScope("internet") is SteeringScope.INTERNET
    assert_str_value(SteeringScope.OVERLAY, "overlay")
    with pytest.raises(ValueError):
        SteeringScope("any")  # deliberately not seeded — intent must be explicit
    m = FlowMatch()
    assert (m.protocol, m.src_cidr, m.src_port, m.dst_cidr, m.dst_port) == (
        RuleProtocol.ANY,
        "any",
        "any",
        "any",
        "any",
    )


def test_uplink_selection_rule_defaults() -> None:
    rule = UplinkSelectionRule(
        name="steer-dns",
        scope=SteeringScope.INTERNET,
        match=FlowMatch(dst_cidr="198.51.100.4/32"),
        preferred_uplink="wan2",
    )
    assert rule.performance_class is None
    assert rule.match.dst_cidr == "198.51.100.4/32"
    assert rule.scope == "internet"  # StrEnum: serializes as the plain string


def test_static_route_model() -> None:
    route = StaticRoute(
        name="to-lan", destination_cidr="203.0.113.0/24", gateway="192.0.2.2", interface=None
    )
    assert (route.name, route.destination_cidr, route.gateway, route.interface) == (
        "to-lan",
        "203.0.113.0/24",
        "192.0.2.2",
        None,
    )


def test_static_route_base_fields() -> None:
    # Proposal 2026-12-17 (static-route base fields), P1 and P2: two defaulted, keyword-only
    # fields after ``distance``.
    assert [f.name for f in fields(StaticRoute)][8:11] == ["distance", "tag", "enabled"]
    by_name = {f.name: f for f in fields(StaticRoute)}
    assert (by_name["tag"].type, by_name["tag"].default) == ("int | None", None)
    assert (by_name["enabled"].type, by_name["enabled"].default) == ("bool", True)
    assert by_name["tag"].kw_only and by_name["enabled"].kw_only
    plain = StaticRoute(destination_cidr="203.0.113.0/24", gateway="192.0.2.2", interface=None)
    assert (plain.tag, plain.enabled) == (None, True)
    assert plain == StaticRoute(
        destination_cidr="203.0.113.0/24",
        gateway="192.0.2.2",
        interface=None,
        tag=None,
        enabled=True,
    )
    held = StaticRoute(
        destination_cidr="203.0.113.0/24",
        gateway="192.0.2.2",
        interface=None,
        tag=100,
        enabled=False,
    )
    assert (held.tag, held.enabled) == (100, False)
    assert held != plain
    # the range is each driver's check, not the record's: the record holds what it is given
    assert (
        StaticRoute(destination_cidr="203.0.113.0/24", gateway=None, interface="wan1", tag=0).tag
        == 0
    )
    with pytest.raises(TypeError):
        StaticRoute("203.0.113.0/24", "192.0.2.2", None, tag=100)  # type: ignore[misc]  # keyword-only record


def test_bgp_session_state_is_the_rfc_fsm_vocabulary() -> None:
    assert issubclass(BgpSessionState, StrEnum)
    assert {s.value for s in BgpSessionState} == {
        "idle",
        "connect",
        "active",
        "open_sent",
        "open_confirm",
        "established",
        "unknown",
    }
    assert BgpSessionState("established") is BgpSessionState.ESTABLISHED
    with pytest.raises(ValueError):
        BgpSessionState("flapping")


def test_bgp_config_models() -> None:
    neighbor = BgpNeighbor(peer_ip="192.168.10.20", remote_as=65010)
    config = BgpConfig(enabled=True, as_number=65000, neighbors=[neighbor])
    assert config.advertised_networks == []
    assert config.neighbors[0].remote_as == 65010
    # default factories: instances independent
    a = BgpConfig(enabled=False, as_number=1)
    b = BgpConfig(enabled=False, as_number=2)
    a.neighbors.append(neighbor)
    assert b.neighbors == []


def test_bgp_peer_status_model() -> None:
    peer = BgpPeerStatus(
        peer_ip="192.168.10.20", remote_as=65010, state=BgpSessionState.ESTABLISHED
    )
    assert peer.prefixes_received is None
    assert peer.state == "established"


def test_reserved_range_record_carries_an_optional_comment() -> None:
    from testprotocols.models import ReservedRange as exported

    assert exported is ReservedRange  # exported from the models package
    plain = ReservedRange(start="10.0.100.200", end="10.0.100.250")
    assert plain.comment == ""
    labelled = ReservedRange(start="10.0.100.250", end="10.0.100.250", comment="static host")
    assert labelled.comment == "static host"
    assert plain == ReservedRange("10.0.100.200", "10.0.100.250")  # value equality
    assert plain != labelled


def test_vlan_config_reserved_ranges_are_reserved_range_records() -> None:
    vlan = VlanConfig(vlan_id=100, name="data", subnet="10.0.100.0/24", appliance_ip="10.0.100.1")
    assert vlan.reserved_ranges == []
    vlan = VlanConfig(
        vlan_id=100,
        name="data",
        subnet="10.0.100.0/24",
        appliance_ip="10.0.100.1",
        reserved_ranges=[ReservedRange("10.0.100.200", "10.0.100.250", comment="printers")],
    )
    assert vlan.reserved_ranges[0].comment == "printers"
    # the field is typed on the record, not on bare address pairs
    assert {f.name: f.type for f in fields(VlanConfig)}["reserved_ranges"] == "list[ReservedRange]"


def _doc(record: type) -> str:
    return " ".join((record.__doc__ or "").split())


def test_syslog_server_states_what_an_empty_role_list_means() -> None:
    doc = _doc(SyslogServer)
    assert (
        "An empty *roles* list means the destination receives every message of the roles the "
        "family can map" in doc
    )
    assert "refuses, per value, a role it cannot map" in doc
    assert "at least ``SyslogRole.EVENT_LOG``, never an empty list." in doc


def test_one_to_one_nat_rule_states_what_the_inbound_allowance_means() -> None:
    from testprotocols.models.sdwan_appliance import OneToOneNatRule

    doc = _doc(OneToOneNatRule)
    assert "An empty *allowed_inbound* states no inbound allowance of the rule's own" in doc
    assert (
        "A family that cannot hold an allowance refuses a non-empty list per value "
        '(``docs/archetypes/README.md``, "Per-value refusal"); it is never dropped.' in doc
    )
    # addendum P11: the widest allowance is no longer substituted
    assert "A family whose plane requires an allowance on every rule refuses an empty list per" in (
        doc
    )
    assert "widest" not in doc


def test_static_route_states_the_name_of_a_family_with_no_name_field() -> None:
    doc = _doc(StaticRoute)
    assert (
        "A family with no such field reads ``None`` and refuses a non-``None`` name per value"
        in doc
    )
    assert "accepts only the destination prefix as the name" not in doc
    assert "driver-side mapping" not in doc
