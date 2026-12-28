"""A released driver builds a released record with released values: no warning, every value
stored as given. A new driver fills only the typed form of a text field: no warning either."""

from __future__ import annotations

import dataclasses
import typing
import warnings
from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from testprotocols.models import (
    AppFlow,
    ApplicationCategory,
    ApplicationMatch,
    CategoryMatch,
    Connection,
    DhcpOption,
    DhcpOptionType,
    DscpMatch,
    EventLogEntry,
    FirewallRule,
    FlowMatch,
    HostMatch,
    InterfaceMode,
    IpRangeMatch,
    L3Rule,
    L7MatchType,
    L7Rule,
    LinkHealthReport,
    LinkStatus,
    MeasurementSpec,
    NatInboundAllow,
    NatRule,
    OspfConfig,
    PortForwardRule,
    PortMapping,
    PortMatch,
    PortRange,
    PortStatusEntry,
    QosClassifier,
    QosRule,
    RedundancyGroup,
    RedundancyRole,
    RoutedInterface,
    RuleAction,
    RuleProtocol,
    SecurityAction,
    SecurityEvent,
    ShapingRule,
    StaticRoute,
    SwitchAclRule,
    Telemetry,
    ThreatCategory,
    TrafficMatch,
    TrafficSpec,
    WifiAcl,
    WifiBssConfig,
    WifiCaptiveConfig,
    WifiChannelUtilization,
    WifiMeshLink,
    WifiMeshNode,
    WifiMeshStatus,
    WifiNeighbor,
    WifiRadioStats,
    WifiStation,
)
from testprotocols.models.sdwan_appliance import (
    UplinkSelectionSettings,
    VpnPeerState,
    VpnPeerStatus,
)

# The origin/main FirewallRule fields only, with the port as released text.
RELEASED_FIREWALL_RULE_KWARGS: dict[str, object] = {
    "name": "allow-high",
    "action": "allow",
    "protocol": "tcp",
    "src_cidr": "192.0.2.0/24",
    "dst_cidr": "198.51.100.0/24",
    "dst_port": "1000-2000",
    "application": None,
    "application_category": None,
    "log": True,
}

RELEASED_NAT_RULE_KWARGS: dict[str, object] = {
    "name": "fwd",
    "mode": "dnat",
    "interface": "wan0",
    "protocol": "tcp",
    "src_cidr": "",
    "dst_cidr": "",
    "dst_port": "8080",
    "translated_src": "",
    "translated_dst": "192.0.2.10",
    "translated_port": "80",
    "enabled": True,
}

RELEASED_L3_RULE_KWARGS: dict[str, object] = {
    "action": RuleAction.DENY,
    "protocol": RuleProtocol.UDP,
    "src_cidr": "any",
    "src_port": "any",
    "dst_cidr": "198.51.100.0/24",
    "dst_port": "53,123",
    "comment": "c",
    "syslog_enabled": False,
}

RELEASED_SECURITY_EVENT_KWARGS: dict[str, object] = {
    "ts": "2026-01-02T03:04:05Z",
    "src_ip": "192.0.2.1",
    "dst_ip": "198.51.100.1",
    "protocol": RuleProtocol.TCP,
    "action": SecurityAction.BLOCKED,
    "category": ThreatCategory.MALWARE,
    "description": "d",
}

RELEASED_QOS_RULE_KWARGS: dict[str, object] = {
    "name": "voice",
    "match": "vlan 10",
    "dscp": 46,
    "cos": 5,
}

RELEASED_APP_FLOW_KWARGS: dict[str, object] = {
    "application": "app",
    "category": "gaming",
    "src_ip": "192.0.2.1",
    "dst_ip": "198.51.100.1",
    "wan_interface": "wan1",
    "bytes_sent": 1,
    "bytes_received": 2,
}

RELEASED_UPLINK_SELECTION_SETTINGS_KWARGS: dict[str, object] = {
    "default_uplink": "wan1",
    "load_balancing_enabled": True,
    "active_active_vpn": False,
}

RELEASED_VPN_PEER_STATUS_KWARGS: dict[str, object] = {
    "name": "hub-a",
    "state": VpnPeerState.REACHABLE,
    "uplink": "wan1",
}


def _build[T](factory: Callable[..., T], kwargs: dict[str, object]) -> T:
    """*factory* called with *kwargs*, failing on any warning."""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return factory(**kwargs)


def _stored_as_given(record: object, kwargs: dict[str, object]) -> None:
    for name, value in kwargs.items():
        held = getattr(record, name)
        assert held == value, name
        assert type(held) is type(value), name


def test_released_records_build_as_released() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        rule = FirewallRule(**RELEASED_FIREWALL_RULE_KWARGS)  # type: ignore[arg-type]  # the keyword values are `object`
    assert rule.dst_port == "1000-2000"
    assert rule.dst_ports is None
    _stored_as_given(rule, RELEASED_FIREWALL_RULE_KWARGS)

    nat = _build(NatRule, RELEASED_NAT_RULE_KWARGS)
    _stored_as_given(nat, RELEASED_NAT_RULE_KWARGS)
    assert nat.dst_ports is None
    assert nat.translated_ports is None

    l3 = _build(L3Rule, RELEASED_L3_RULE_KWARGS)
    _stored_as_given(l3, RELEASED_L3_RULE_KWARGS)
    assert l3.src_ports is None
    assert l3.dst_ports is None

    event = _build(SecurityEvent, RELEASED_SECURITY_EVENT_KWARGS)
    _stored_as_given(event, RELEASED_SECURITY_EVENT_KWARGS)
    assert event.timestamp is None

    qos = _build(QosRule, RELEASED_QOS_RULE_KWARGS)
    _stored_as_given(qos, RELEASED_QOS_RULE_KWARGS)
    assert qos.classifier is None

    flow = _build(AppFlow, RELEASED_APP_FLOW_KWARGS)
    _stored_as_given(flow, RELEASED_APP_FLOW_KWARGS)

    settings = _build(UplinkSelectionSettings, RELEASED_UPLINK_SELECTION_SETTINGS_KWARGS)
    _stored_as_given(settings, RELEASED_UPLINK_SELECTION_SETTINGS_KWARGS)

    peer = _build(VpnPeerStatus, RELEASED_VPN_PEER_STATUS_KWARGS)
    _stored_as_given(peer, RELEASED_VPN_PEER_STATUS_KWARGS)
    assert (peer.remote_device, peer.remote_transport) == (None, None)


def test_released_records_keep_released_positions() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        rule = FirewallRule("r", "deny", "udp", "any", "any", "53")
        event = SecurityEvent(
            "", "192.0.2.1", "198.51.100.1", RuleProtocol.ICMP, SecurityAction.DETECTED,
            ThreatCategory.SCAN,
        )  # fmt: skip
        qos = QosRule("q", "")
        peer = VpnPeerStatus("hub-a", VpnPeerState.REACHABLE, "wan1")
    assert rule.dst_port == "53"
    assert event.ts == ""
    assert event.category is ThreatCategory.SCAN
    assert qos.match == ""
    assert (peer.name, peer.state, peer.uplink) == ("hub-a", VpnPeerState.REACHABLE, "wan1")
    assert (peer.remote_device, peer.remote_transport) == (None, None)


def test_routed_interface_keeps_released_positions() -> None:
    # The fields P6 and P12 add come after the released ones: a released positional
    # construction binds the same values, and the new fields take their defaults.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        iface = RoutedInterface(
            "vlan10", InterfaceMode.SVI, "192.0.2.1", "192.0.2.0/24", 10, False, 1500
        )
    assert (iface.vlan_id, iface.enabled, iface.mtu) == (10, False, 1500)
    assert iface.secondary_addresses == ()


def test_static_route_released_construction_fails_loudly() -> None:
    # Reversible writes P2, a stated departure: the record is keyword-only and ``next_hop`` is
    # ``gateway``, so every released way of building it raises rather than change its meaning.
    # The static-route base fields (proposal 2026-12-17) add ``tag`` and ``enabled`` as
    # keyword-only defaults after ``distance``; the released forms below still raise.
    with pytest.raises(TypeError):
        StaticRoute("r1", "198.51.100.0/24", "192.0.2.254")  # type: ignore[misc]  # released positional form
    with pytest.raises(TypeError):
        StaticRoute(name="r1", destination_cidr="198.51.100.0/24", next_hop="192.0.2.254")  # type: ignore[call-arg]  # released field name


def test_redundancy_group_released_construction_fails_loudly() -> None:
    # Reversible writes P4, a stated departure: the three fields are required and keyword-only,
    # so the released four-value construction raises rather than take held settings away.
    with pytest.raises(TypeError):
        RedundancyGroup(1, "192.0.2.1", RedundancyRole.PRIMARY, "vlan10")  # type: ignore[call-arg]  # released form
    with pytest.raises(TypeError):
        RedundancyGroup(  # type: ignore[call-arg]  # released form
            group_id=1, virtual_ip="192.0.2.1", role=RedundancyRole.SPARE, interface=""
        )


def test_telemetry_built_as_released_reports_no_boot_time() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        positional = Telemetry(12.5, 3.0, 40.0)
        unreported = Telemetry(None)
    assert (positional.uptime_seconds, positional.cpu_load_percent) == (12.5, 3.0)
    assert positional.mem_used_percent == 40.0
    assert positional.boot_time is None
    assert unreported.boot_time is None


def test_telemetry_boot_time_is_the_last_field() -> None:
    when = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    telemetry = Telemetry(None, boot_time=when)
    assert (telemetry.uptime_seconds, telemetry.boot_time) == (None, when)
    names = [f.name for f in dataclasses.fields(Telemetry)]
    assert names == ["uptime_seconds", "cpu_load_percent", "mem_used_percent", "boot_time"]
    assert typing.get_type_hints(Telemetry)["boot_time"] == datetime | None


def test_released_defaults_carry_the_released_text() -> None:
    # A released caller that relies on the defaults sends a released driver exactly the text
    # it sent before: "any" for the L3Rule ports, "" for the NatRule ports.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        nat = NatRule(name="n", mode="snat", interface="wan0")
        l3 = L3Rule(action=RuleAction.ALLOW)
    assert (nat.dst_port, nat.translated_port, nat.dst_ports, nat.translated_ports) == (
        "",
        "",
        None,
        None,
    )
    assert (l3.src_port, l3.dst_port, l3.src_ports, l3.dst_ports) == ("any", "any", None, None)
    for held in (nat.dst_port, nat.translated_port, l3.src_port, l3.dst_port):
        assert type(held) is str


def test_typed_only_records_build() -> None:
    ports = (PortRange(1000, 2000),)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        rule = FirewallRule(
            name="r",
            action="allow",
            protocol="tcp",
            src_cidr="any",
            dst_cidr="any",
            dst_port=None,
            dst_ports=ports,
        )
        nat = NatRule(name="n", mode="dnat", interface="wan0", dst_ports=ports, translated_ports=())
        l3 = L3Rule(action=RuleAction.ALLOW, src_ports=(), dst_ports=ports)
        when = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
        event = SecurityEvent(
            ts=None,
            src_ip="192.0.2.1",
            dst_ip="198.51.100.1",
            protocol=RuleProtocol.TCP,
            action=SecurityAction.BLOCKED,
            category=ThreatCategory.MALWARE,
            timestamp=when,
        )
        classifier = QosClassifier(vlan=10)
        qos = QosRule(name="q", match=None, classifier=classifier)
    assert (rule.dst_port, rule.dst_ports) == (None, ports)
    # The text fields a typed-only producer leaves out keep their released default text.
    assert (nat.dst_port, nat.translated_port) == ("", "")
    assert (nat.dst_ports, nat.translated_ports) == (ports, ())
    assert (l3.src_port, l3.dst_port, l3.src_ports, l3.dst_ports) == ("any", "any", (), ports)
    assert (event.ts, event.timestamp) == (None, when)
    assert (qos.match, qos.classifier) == (None, classifier)


def test_records_do_not_convert_on_assignment() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        rule = FirewallRule(**RELEASED_FIREWALL_RULE_KWARGS)  # type: ignore[arg-type]  # the keyword values are `object`
        rule.dst_port = "443"
        rule.protocol = "udp"
    assert rule.dst_port == "443"
    assert rule.dst_ports is None
    assert type(rule.protocol) is str


_STATION: dict[str, object] = {
    "mac": "02:00:00:00:00:01",
    "bss_name": "main",
    "band": "5GHz",
    "ip_address": None,
    "associated_since": 0.0,
    "rssi_dbm": -50,
    "snr_db": None,
    "tx_rate_mbps": 1.0,
    "rx_rate_mbps": 1.0,
    "tx_bytes": 0,
    "rx_bytes": 0,
    "tx_packets": 0,
    "rx_packets": 0,
    "tx_retries": 0,
}

_BSS: dict[str, object] = {
    "name": "main",
    "band": "2.4GHz",
    "ssid": "s",
    "bssid": "02:00:00:00:00:02",
    "enabled": True,
    "broadcast_enabled": True,
    "security_mode": "WPA2-PSK",
    "radius_server_name": None,
    "mfp": "optional",
    "vlan_id": None,
    "max_clients": None,
    "dtim_period": 1,
    "captive_portal": WifiCaptiveConfig(enabled=False, redirect_url=None),
}

_MESH_LINK: dict[str, object] = {
    "band": "6GHz",
    "channel": 37,
    "rssi_dbm": -60,
    "capacity_mbps": 1.0,
}

# One case per closed-vocabulary field: the record, its released kwargs with the field as
# the released plain string.
_C4_CASES: list[tuple[Callable[..., object], dict[str, object]]] = [
    (FirewallRule, RELEASED_FIREWALL_RULE_KWARGS),  # action, protocol
    (NatRule, RELEASED_NAT_RULE_KWARGS),  # mode, protocol
    (
        PortMapping,
        {
            "name": "m",
            "external_port": 80,
            "protocol": "tcp-udp",
            "internal_host": "192.0.2.10",
            "internal_port": 8080,
        },
    ),
    (
        Connection,
        {
            "protocol": "tcp",
            "src_ip": "192.0.2.1",
            "dst_ip": "198.51.100.1",
            "src_port": 1,
            "dst_port": 2,
            "state": "ESTABLISHED",
            "timeout_seconds": 1,
            "bytes_orig": 0,
            "bytes_reply": 0,
            "packets_orig": 0,
            "packets_reply": 0,
        },
    ),
    (LinkStatus, {"name": "wan1", "state": "degraded", "ip_address": ""}),
    (
        LinkHealthReport,
        {
            "state": "up",
            "route_installed": True,
            "avg_rtt_ms": None,
            "jitter_ms": None,
            "loss_percent": 0.0,
            "sla_compliant": True,
        },
    ),
    (TrafficSpec, {"destination": "192.0.2.1", "bandwidth_mbps": 1.0, "protocol": "tcp"}),
    (MeasurementSpec, {"tool": "http_client", "completion": "load"}),
    (WifiBssConfig, _BSS),  # band, security_mode, mfp
    (WifiStation, _STATION),
    (WifiAcl, {"bss_name": "main", "mode": "allow"}),
    (
        WifiNeighbor,
        {
            "bssid": "02:00:00:00:00:03",
            "ssid": "",
            "band": "5GHz",
            "channel": 36,
            "rssi_dbm": -70,
            "security_mode": "WPA2-PSK",
            "last_seen": 0.0,
        },
    ),
    (
        WifiChannelUtilization,
        {"band": "2.4GHz", "busy_pct": 1, "tx_pct": None, "rx_pct": None, "interference_pct": None},
    ),
    (
        WifiRadioStats,
        {
            "band": "6GHz",
            "tx_bytes": 0,
            "rx_bytes": 0,
            "tx_packets": 0,
            "rx_packets": 0,
            "tx_retries": 0,
            "tx_failed": 0,
        },
    ),
    (WifiMeshLink, _MESH_LINK),
    (
        WifiMeshStatus,
        {
            "role": "agent",
            "enabled": True,
            "parent_mac": None,
            "hop_count": 1,
            "backhaul_link": None,
        },
    ),
    (
        WifiMeshNode,
        {"mac": "02:00:00:00:00:04", "role": "controller", "parent_mac": None, "hop_count": 0},
    ),
]


@pytest.mark.parametrize(
    ("factory", "kwargs"), _C4_CASES, ids=[getattr(f, "__name__", "") for f, _ in _C4_CASES]
)
def test_closed_vocabularies_store_the_released_string(
    factory: Callable[..., object], kwargs: dict[str, object]
) -> None:
    record = _build(factory, kwargs)
    _stored_as_given(record, kwargs)


def test_zone_keeps_its_released_defaults_and_stores_a_word_as_given() -> None:
    import typing

    from testprotocols.firewall_zones import FirewallZones
    from testprotocols.models import DefaultAction, Zone, ZonePolicy

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        zone = Zone("lan")
        policy = ZonePolicy("lan", "wan", "accept")
        typed = Zone("wan", default_input=DefaultAction.REJECT)
    assert (zone.default_input, zone.default_forward, zone.default_output) == (
        "drop",
        "drop",
        "accept",
    )
    assert type(zone.default_input) is str and type(policy.action) is str
    assert typed.default_input is DefaultAction.REJECT
    assert typing.get_type_hints(Zone)["default_input"] == DefaultAction | str
    assert typing.get_type_hints(ZonePolicy)["action"] == DefaultAction | str
    assert typing.get_type_hints(FirewallZones.set_forwarding)["action"] == DefaultAction | str


def test_released_managed_appliance_records_build_as_released() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        acl = SwitchAclRule(RuleAction.ALLOW, RuleProtocol.TCP, dst_port="443")
        flow = FlowMatch(RuleProtocol.UDP, dst_port="5060-5061")
        forward = PortForwardRule("ssh", RuleProtocol.TCP, "2222", "192.0.2.10", "22")
        shaping = ShapingRule("web", L7MatchType.HOST, "example.com")
        l7 = L7Rule(RuleAction.DENY, L7MatchType.APPLICATION_CATEGORY, "peer_to_peer")
        option = DhcpOption(66, DhcpOptionType.TEXT, "tftp.example.com")
        allow = NatInboundAllow(RuleProtocol.TCP, "80,443")
    assert (acl.src_port, acl.dst_port, acl.src_ports, acl.dst_ports) == ("any", "443", None, None)
    assert (flow.dst_port, flow.dst_ports) == ("5060-5061", None)
    assert (forward.public_port, forward.local_port) == ("2222", "22")
    assert (forward.public_ports, forward.local_ports) == (None, None)
    assert (shaping.match_type, shaping.value, shaping.match) == (
        L7MatchType.HOST,
        "example.com",
        None,
    )
    assert (l7.match_type, l7.value, l7.match) == (
        L7MatchType.APPLICATION_CATEGORY,
        "peer_to_peer",
        None,
    )
    assert (option.type, option.value) == (DhcpOptionType.TEXT, "tftp.example.com")
    assert allow.ports == "80,443" and not hasattr(allow, "port_ranges")
    for held in (
        acl.src_port,
        acl.dst_port,
        flow.src_port,
        flow.dst_port,
        forward.public_port,
        forward.local_port,
        shaping.value,
        l7.value,
        allow.ports,
    ):
        assert type(held) is str


def test_typed_only_managed_appliance_records_build() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        forward = PortForwardRule(
            "ssh",
            RuleProtocol.TCP,
            None,
            "192.0.2.10",
            None,
            public_ports=(PortRange.single(2222),),
            local_ports=(PortRange.single(22),),
        )
        shaping = ShapingRule("web", None, None, match=HostMatch("example.com"))
        l7 = L7Rule(
            RuleAction.DENY, None, None, match=CategoryMatch(ApplicationCategory.PEER_TO_PEER)
        )
        acl = SwitchAclRule(RuleAction.ALLOW, dst_ports=(PortRange.single(443),))
        bare = (PortMatch(()), ApplicationMatch(""), IpRangeMatch(""))  # stated, not checked
    assert forward.public_port is None and shaping.value is None and l7.match_type is None
    assert acl.dst_port == "any"  # the released default stays; a reader takes the typed form first
    assert bare[0].ports == ()
    assert typing.get_args(TrafficMatch) == (
        ApplicationMatch,
        CategoryMatch,
        HostMatch,
        PortMatch,
        IpRangeMatch,
        DscpMatch,
    )


# The fields whose absence sentinel 0.14.0 announces (proposal P2): each keeps its released
# annotation and default until the removal release; nothing lets a driver return `None`.
_ANNOUNCED_SENTINEL_FIELDS: list[tuple[type, str, object, object]] = [
    (LinkHealthReport, "loss_percent", float, dataclasses.MISSING),
    (LinkHealthReport, "route_installed", bool, dataclasses.MISSING),
    (LinkHealthReport, "sla_compliant", bool, dataclasses.MISSING),
    (RedundancyGroup, "virtual_ip", str, dataclasses.MISSING),
    (RedundancyGroup, "interface", str, dataclasses.MISSING),
    (PortStatusEntry, "rx_errors", int, 0),
    (PortStatusEntry, "tx_errors", int, 0),
    (PortStatusEntry, "rx_discards", int, 0),
    (PortStatusEntry, "tx_discards", int, 0),
    (OspfConfig, "router_id", str, dataclasses.MISSING),
    (EventLogEntry, "hostname", str, dataclasses.MISSING),
]


@pytest.mark.parametrize(
    ("record", "name", "annotation", "default"),
    _ANNOUNCED_SENTINEL_FIELDS,
    ids=[f"{r.__name__}.{n}" for r, n, _, _ in _ANNOUNCED_SENTINEL_FIELDS],
)
def test_announced_sentinel_fields_keep_their_released_shape(
    record: type, name: str, annotation: object, default: object
) -> None:
    assert typing.get_type_hints(record)[name] == annotation
    held = {f.name: f for f in dataclasses.fields(record)}[name]
    assert held.default == default
    assert held.default_factory is dataclasses.MISSING
