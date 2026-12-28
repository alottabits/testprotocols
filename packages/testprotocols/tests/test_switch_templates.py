"""Protocol-shape conformance for the L2 switch capability protocols.

Each entry is the authoritative contract: the Protocol must be
``@runtime_checkable`` and declare at least ``expected_methods`` in
``__protocol_attrs__``. Mirrors ``test_sdwan_appliance_templates.py``.
"""

from __future__ import annotations

import importlib
from typing import get_type_hints

import pytest
from _helpers import protocol_attrs

PROTOCOLS = [
    (
        "SwitchPorts",
        "testprotocols.switch_ports",
        {"list_ports", "get_port", "set_port"},
    ),
    ("SwitchVlans", "testprotocols.switch_vlans", {"list_vlans", "create_vlan", "delete_vlan"}),
    (
        "SpanningTree",
        "testprotocols.spanning_tree",
        {
            "set_mode",
            "get_mode",
            "set_bridge_priority",
            "set_port_config",
            "get_port_config",
            "get_port_state",
        },
    ),
    (
        "LinkAggregation",
        "testprotocols.link_aggregation",
        {"list_groups", "set_group", "remove_group"},
    ),
    ("PortPoe", "testprotocols.port_poe", {"set_enabled", "set_priority", "get_status"}),
    ("PortSecurity", "testprotocols.port_security", {"set_access_policy", "get_access_policy"}),
    (
        "FirstHopSecurity",
        "testprotocols.first_hop_security",
        {
            "set_dhcp_snooping",
            "set_dhcp_snooping_trust",
            "get_dhcp_bindings",
            "set_dai",
            "set_arp_trust",
        },
    ),
    ("StormControl", "testprotocols.storm_control", {"set_config", "get_config"}),
    (
        "AccessLists",
        "testprotocols.access_lists",
        {"set_acl", "get_acl", "get_rule_table", "get_bound_list", "set_bound_list"},
    ),
    ("Discovery", "testprotocols.discovery", {"get_neighbors"}),
    ("MacTable", "testprotocols.mac_table", {"get_mac_table"}),
    ("PortStatus", "testprotocols.port_status", {"list_port_status", "get_port_status"}),
    (
        "SwitchQos",
        "testprotocols.switch_qos",
        {
            "set_trust_mode",
            "get_trust_mode",
            "set_dscp_cos_map",
            "get_dscp_cos_map",
            "set_rules",
            "get_rules",
            "get_rule_ports",
        },
    ),
    (
        "NtpConfig",
        "testprotocols.ntp_config",
        {
            "set_ntp_servers",
            "get_ntp_servers",
            "get_sync_state",
            "get_ntp_enabled",
            "set_ntp_enabled",
        },
    ),
    (
        "RoutedInterfaces",
        "testprotocols.routed_interfaces",
        {"list_interfaces", "get_interface", "set_interface"},
    ),
    ("RoutingRead", "testprotocols.routing_read", {"get_routing_table"}),
    (
        "Ospf",
        "testprotocols.ospf",
        {"set_ospf_config", "get_ospf_config", "get_ospf_neighbors"},
    ),
    (
        "InterfaceDhcp",
        "testprotocols.interface_dhcp",
        {"set_interface_dhcp", "get_interface_dhcp", "get_dhcp_leases"},
    ),
    (
        "GatewayRedundancy",
        "testprotocols.gateway_redundancy",
        {"list_groups", "get_group", "set_group"},
    ),
]


@pytest.mark.parametrize(("class_name", "module", "expected_methods"), PROTOCOLS)
def test_is_runtime_checkable(class_name: str, module: str, expected_methods: set[str]) -> None:
    cls = getattr(importlib.import_module(module), class_name)
    assert getattr(cls, "_is_runtime_protocol", False), (
        f"{class_name} is not a @runtime_checkable Protocol"
    )


@pytest.mark.parametrize(("class_name", "module", "expected_methods"), PROTOCOLS)
def test_protocol_shape(class_name: str, module: str, expected_methods: set[str]) -> None:
    cls = getattr(importlib.import_module(module), class_name)
    actual = protocol_attrs(cls)
    assert expected_methods <= actual, f"{class_name} missing: {expected_methods - actual}"


def _fake_with(members: frozenset[str]) -> object:
    """An instance whose attributes are exactly *members* (each a no-op callable)."""

    def member(self: object, *args: object, **kwargs: object) -> None:
        return None

    return type("Fake", (), dict.fromkeys(members, member))()


def test_switch_qos_paired_reads() -> None:
    """``get_trust_mode`` and ``get_dscp_cos_map`` are mandatory: a released-shape
    ``SwitchQos`` (missing either read) is not an instance of the protocol."""
    from testprotocols.models.switch import QosTrustMode
    from testprotocols.switch_qos import SwitchQos

    members = protocol_attrs(SwitchQos)
    assert isinstance(_fake_with(members), SwitchQos)
    for missing in ("get_trust_mode", "get_dscp_cos_map"):
        assert missing in members
        assert not isinstance(_fake_with(members - {missing}), SwitchQos), missing
    released = members - {"get_trust_mode", "get_dscp_cos_map"}
    assert not isinstance(_fake_with(released), SwitchQos)
    trust = get_type_hints(SwitchQos.get_trust_mode)
    assert (trust["port"], trust["return"]) == (str, QosTrustMode)
    assert get_type_hints(SwitchQos.get_dscp_cos_map)["return"] == dict[int, int]
