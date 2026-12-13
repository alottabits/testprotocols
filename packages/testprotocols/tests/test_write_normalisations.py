"""A write's member states what the device changes on it (design question 8, write outcome).

A driver reads nothing back after a write, so a normalisation all or most families make is
a sentence in the member's docstring; a family's own normalisation is a design §8 line.
"""

from __future__ import annotations

import importlib
import inspect

import pytest

STATED: list[tuple[str, str, str, str]] = [
    ("bgp", "Bgp", "set_bgp_config", "neighbours and the advertised networks in no particular"),
    ("ospf", "Ospf", "set_ospf_config", "areas and interfaces in no particular order"),
    (
        "ospf",
        "Ospf",
        "set_ospf_config",
        "a device that renders area IDs dotted reports ``0`` as ``0.0.0.0``",
    ),
    ("ospf", "Ospf", "set_ospf_config", "derives areas from its interfaces"),
    ("link_aggregation", "LinkAggregation", "set_group", "member ports in no particular order"),
    ("ntp_config", "NtpConfig", "set_ntp_servers", "servers in no particular order"),
    ("syslog_config", "SyslogConfig", "set_syslog_servers", "holds no per-destination roles"),
    ("firewall_zones", "FirewallZones", "create_zone", "interfaces in no particular order"),
    ("interface_dhcp", "InterfaceDhcp", "set_interface_dhcp", "empty ``comment``"),
    ("nat_rules", "NatRules", "set_one_to_one_rules", "mappings in no particular order"),
    ("nat_rules", "NatRules", "set_one_to_many_rules", "port forwards, in no particular order"),
    ("nat_rules", "NatRules", "set_port_forwarding_rules", "rules in no particular order"),
    ("nat_rules", "NatRules", "set_outbound_rules", "rules in no particular order"),
    (
        "routed_interfaces",
        "RoutedInterfaces",
        "set_interface",
        "a device that does not print its default MTU reports it as ``None``",
    ),
    (
        "routed_interfaces",
        "RoutedInterfaces",
        "set_interface",
        "secondary addresses in no particular order",
    ),
    ("site_to_site_vpn", "SiteToSiteVpn", "set_vpn_config", "no hubs for any role but"),
    ("device_lifecycle", "DeviceLifecycle", "import_configuration", "not *archive* alone"),
    ("snmp_agent", "SnmpAgent", "set_communities", "in no particular order"),
]


@pytest.mark.parametrize(("module", "cls", "member", "phrase"), STATED)
def test_a_shared_normalisation_is_stated_on_its_member(
    module: str, cls: str, member: str, phrase: str
) -> None:
    owner = getattr(importlib.import_module(f"testprotocols.{module}"), cls)
    doc = " ".join((inspect.getdoc(getattr(owner, member)) or "").split())
    assert phrase in doc


# Reversible writes P7: a removed process reads ``None``, and the record carries the configured
# router ID only, so these two normalisations are no longer stated.
GONE: list[tuple[str, str, str, str]] = [
    ("bgp", "Bgp", "set_bgp_config", "``enabled=False``, AS 0 and no neighbours or networks"),
    ("ospf", "Ospf", "set_ospf_config", "a device that chooses a router ID reports it"),
]


@pytest.mark.parametrize(("module", "cls", "member", "phrase"), GONE)
def test_a_withdrawn_normalisation_is_not_stated(
    module: str, cls: str, member: str, phrase: str
) -> None:
    owner = getattr(importlib.import_module(f"testprotocols.{module}"), cls)
    doc = " ".join((inspect.getdoc(getattr(owner, member)) or "").split())
    assert phrase not in doc
    assert "the process is held and switched off" in doc
