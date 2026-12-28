"""Every multi-step state write states its failure outcome (design question 8, write outcome)."""

from __future__ import annotations

import importlib
import inspect

import pytest

SENTENCE = (
    "A write rejected at any step raises naming the step; the driver puts nothing back. "
    "The state is then the as-found "
)
TAIL = " where the family commits atomically, otherwise the steps applied before the rejection."
# ``set_vpn_exclusions`` ends the sentence with what the rejection covers (main, PR #93).
TAILS: dict[tuple[str, str], str] = {
    ("SiteToSiteVpn", "set_vpn_exclusions"): TAIL[:-1]
    + ", the vendor rule kinds outside this contract included.",
    # ``SwitchQos.set_rules`` keeps the released sentence and extends it to the scope (P5).
    ("SwitchQos", "set_rules"): TAIL[:-1] + "; the sentence covers the scope.",
}

MEMBERS: list[tuple[str, str, str]] = [
    ("access_lists", "AccessLists", "set_acl"),
    ("access_lists", "AccessLists", "set_bound_list"),
    ("nat_rules", "NatRules", "set_one_to_one_rules"),
    ("nat_rules", "NatRules", "set_one_to_many_rules"),
    ("nat_rules", "NatRules", "set_port_forwarding_rules"),
    ("nat_rules", "NatRules", "set_outbound_rules"),
    ("nat_rules", "NatRules", "set_uplink_translation"),
    ("nat_rules", "NatRules", "set_nat_interface_marks"),
    ("nat_rules", "NatRules", "set_one_to_one_uplink_enabled"),
    ("traffic_shaping", "TrafficShaping", "set_shaping_rules"),
    ("traffic_shaping", "TrafficShaping", "set_uplink_bandwidth"),
    ("traffic_shaping", "TrafficShaping", "set_uplink_declared_capacity"),
    ("traffic_shaping", "TrafficShaping", "set_global_client_bandwidth"),
    ("site_to_site_vpn", "SiteToSiteVpn", "set_vpn_config"),
    ("site_to_site_vpn", "SiteToSiteVpn", "set_vpn_exclusions"),
    ("firewall_zones", "FirewallZones", "create_zone"),
    ("firewall_zones", "FirewallZones", "add_zone"),
    ("firewall_zones", "FirewallZones", "add_zone_interface"),
    ("firewall_zones", "FirewallZones", "set_zone_defaults"),
    ("firewall_zones", "FirewallZones", "set_forwarding"),
    ("ntp_config", "NtpConfig", "set_ntp_servers"),
    ("syslog_config", "SyslogConfig", "set_syslog_servers"),
    ("operator_login", "OperatorLogin", "set_login_order"),
    ("operator_login", "OperatorLogin", "set_command_authorization"),
    ("operator_login", "OperatorLogin", "set_accounting"),
    ("operator_login", "OperatorLogin", "set_aaa_model_enabled"),
    ("operator_login", "OperatorLogin", "set_remote_login_auth"),
    ("aaa_client", "AaaClient", "add_server"),
    ("aaa_client", "AaaClient", "update_server"),
    ("aaa_client", "AaaClient", "set_server_order"),
    ("bgp", "Bgp", "set_bgp_config"),
    ("bgp", "Bgp", "set_configured_bgp_router_id"),
    ("bgp", "Bgp", "set_device_router_id"),
    ("ospf", "Ospf", "set_ospf_config"),
    ("interface_dhcp", "InterfaceDhcp", "set_interface_dhcp"),
    ("interface_dhcp", "InterfaceDhcp", "set_dhcp_service_enabled"),
    ("gateway_redundancy", "GatewayRedundancy", "set_group"),
    ("gateway_redundancy", "GatewayRedundancy", "remove_group"),
    ("firewall_zones", "FirewallZones", "remove_forwarding"),
    ("firewall_zones", "FirewallZones", "set_zone_firewall_enabled"),
    ("link_aggregation", "LinkAggregation", "set_group"),
    ("routed_interfaces", "RoutedInterfaces", "set_interface"),
    ("routed_interfaces", "RoutedInterfaces", "remove_interface"),
    ("routed_interfaces", "RoutedInterfaces", "set_interface_service_enabled"),
    ("static_routes", "StaticRoutes", "add_static_route"),
    ("reachability_probe", "ReachabilityProbe", "set_probe"),
    ("flow_export", "FlowExport", "set_flow_export"),
    ("port_link", "PortLink", "set_port_link"),
    ("port_security", "PortSecurity", "set_access_policy"),
    ("port_link", "PortLink", "set_port_enabled"),
    ("snmp_agent", "SnmpAgent", "set_communities"),
    ("ntp_config", "NtpConfig", "set_ntp_enabled"),
    ("device_lifecycle", "DeviceLifecycle", "activate_image"),
    ("device_lifecycle", "DeviceLifecycle", "rollback_image"),
    ("device_lifecycle", "DeviceLifecycle", "remove_image"),
    ("sdwan_policy_manager", "SdwanPolicyManager", "apply_policy"),
    # main's own statements, kept in step
    ("l3_firewall", "L3Firewall", "set_outbound_rules"),
    ("l3_firewall", "L3Firewall", "set_inbound_rules"),
    ("l3_firewall", "L3Firewall", "set_vpn_rules"),
    ("switch_qos", "SwitchQos", "set_rules"),
    ("content_filtering", "ContentFiltering", "set_url_rules"),
    # addendum P10
    ("content_filtering", "ContentFiltering", "set_url_patterns"),
    # own state, round 2 (P11)
    ("packet_filter", "PacketFilter", "set_rule_enabled"),
    ("firewall_zones", "FirewallZones", "set_zone_enabled"),
]


def _doc(module: str, cls: str, member: str) -> str:
    owner = getattr(importlib.import_module(f"testprotocols.{module}"), cls)
    return " ".join((inspect.getdoc(getattr(owner, member)) or "").split())


@pytest.mark.parametrize(("module", "cls", "member"), MEMBERS)
def test_a_multi_step_write_states_its_failure_outcome(module: str, cls: str, member: str) -> None:
    doc = _doc(module, cls, member)
    assert SENTENCE in doc
    tail = doc.split(SENTENCE, 1)[1]
    end = TAILS.get((cls, member), TAIL)
    assert end in tail and tail.split(end, 1)[0].strip()
    assert "rejected or not verified" not in doc


@pytest.mark.parametrize(
    ("module", "cls", "member"),
    [
        ("device_lifecycle", "DeviceLifecycle", "reset"),
        ("device_lifecycle", "DeviceLifecycle", "factory_reset"),
        ("device_lifecycle", "DeviceLifecycle", "import_configuration"),
    ],
)
def test_a_device_wide_operation_does_not_claim_as_found(
    module: str, cls: str, member: str
) -> None:
    assert SENTENCE not in _doc(module, cls, member)
