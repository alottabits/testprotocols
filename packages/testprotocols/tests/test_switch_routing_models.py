"""Tests for the L3 switch routing models."""

from __future__ import annotations

import pytest
from _helpers import assert_str_value


def test_route_origin_and_backcompat() -> None:
    from testprotocols.models.wan_edge import RouteEntry, RouteOrigin

    assert_str_value(RouteOrigin.OSPF, "ospf")
    # back-compat: the existing 4-arg constructor still works, origin defaults
    e = RouteEntry(destination="10.0.0.0/24", gateway="10.0.0.1", interface="vlan10", metric=1)
    assert e.origin == RouteOrigin.UNKNOWN
    # and origin can be set explicitly
    e2 = RouteEntry(
        destination="0.0.0.0/0",
        gateway="1.1.1.1",
        interface="vlan1",
        metric=1,
        origin=RouteOrigin.STATIC,
    )
    assert e2.origin == "static"


def test_route_origin_names_isis_rip_and_aggregate() -> None:
    from testprotocols.models.wan_edge import RouteOrigin

    assert_str_value(RouteOrigin.ISIS, "isis")
    assert_str_value(RouteOrigin.RIP, "rip")
    assert_str_value(RouteOrigin.AGGREGATE, "aggregate")
    # the released members keep their values
    assert [m.value for m in RouteOrigin][:6] == [
        "unknown",
        "static",
        "connected",
        "ospf",
        "bgp",
        "local",
    ]


def test_switch_routing_enums() -> None:
    from testprotocols.models.switch_routing import (
        InterfaceMode,
        OspfVersion,
        RedundancyRole,
        RouteOrigin,  # re-exported for convenience
    )

    assert_str_value(InterfaceMode.SVI, "svi")
    assert_str_value(OspfVersion.V2, "v2")
    assert_str_value(RedundancyRole.PRIMARY, "primary")
    assert_str_value(RedundancyRole.ACTIVE_ACTIVE, "active_active")
    assert_str_value(RouteOrigin.BGP, "bgp")


def test_switch_routing_records() -> None:
    from testprotocols.models.switch_routing import (
        InterfaceDhcpConfig,
        InterfaceMode,
        OspfConfig,
        OspfInterfaceSettings,
        RedundancyGroup,
        RedundancyKind,
        RedundancyRole,
        RoutedInterface,
    )

    ri = RoutedInterface(
        name="vlan10",
        mode=InterfaceMode.SVI,
        ip_address="10.0.10.1",
        subnet="10.0.10.0/24",
        vlan_id=10,
    )
    assert ri.vlan_id == 10
    d = InterfaceDhcpConfig(interface="vlan10")
    assert d.mode == "disabled" and d.relay_targets == []
    o = OspfConfig(enabled=True, router_id="1.1.1.1")
    assert o.version == "v2" and o.interfaces == []
    oi = OspfInterfaceSettings(interface="vlan10", area="0.0.0.0")
    assert oi.passive is False
    g = RedundancyGroup(
        group_id=1,
        virtual_ip="192.0.2.254",
        role=RedundancyRole.PRIMARY,
        interface="vlan10",
        secondary_virtual_ips=(),
        priority=None,
        preempt=None,
        kind=RedundancyKind.VRRP,
    )
    assert g.virtual_ip == "192.0.2.254"


def test_interface_dhcp_config_reserved_ranges_are_reserved_range_records() -> None:
    from dataclasses import fields

    from testprotocols.models import ReservedRange
    from testprotocols.models.switch_routing import InterfaceDhcpConfig

    d = InterfaceDhcpConfig(
        interface="vlan10",
        reserved_ranges=[ReservedRange("10.0.10.200", "10.0.10.250", comment="printers")],
    )
    assert d.reserved_ranges[0].comment == "printers"
    assert {f.name: f.type for f in fields(InterfaceDhcpConfig)}["reserved_ranges"] == (
        "list[ReservedRange]"
    )


def test_routed_interface_admin_state_and_mtu_default() -> None:
    from testprotocols.models.switch_routing import InterfaceMode, RoutedInterface

    iface = RoutedInterface("lo0", InterfaceMode.LOOPBACK, "192.0.2.1", "192.0.2.1/32")
    assert iface.enabled is True
    assert iface.mtu is None


def test_routed_interface_positional_construction_unchanged() -> None:
    from testprotocols.models.switch_routing import InterfaceMode, RoutedInterface

    iface = RoutedInterface("vlan10", InterfaceMode.SVI, "192.0.2.1", "192.0.2.0/24", 10)
    assert iface.vlan_id == 10
    assert iface.enabled is True


def test_routed_interface_disabled_with_mtu() -> None:
    from testprotocols.models.switch_routing import InterfaceMode, RoutedInterface

    iface = RoutedInterface(
        "ge0", InterfaceMode.ROUTED, "192.0.2.1", "192.0.2.0/30", enabled=False, mtu=1500
    )
    assert (iface.enabled, iface.mtu) == (False, 1500)


def test_route_entry_vrf_defaults_to_the_global_table() -> None:
    from testprotocols.models.wan_edge import RouteEntry, RouteOrigin

    entry = RouteEntry("0.0.0.0/0", "192.0.2.254", "ge0", 1)
    assert entry.vrf is None
    assert entry.origin is RouteOrigin.UNKNOWN


def test_route_entry_positional_origin_unchanged_and_vrf_tagged() -> None:
    from testprotocols.models.wan_edge import RouteEntry, RouteOrigin

    entry = RouteEntry("198.51.100.0/24", "192.0.2.254", "ge1", 20, RouteOrigin.STATIC, "blue")
    assert (entry.origin, entry.vrf) == (RouteOrigin.STATIC, "blue")


def test_interface_dhcp_config_pool_bounds_default_to_the_whole_subnet() -> None:
    from dataclasses import fields

    from testprotocols.models.switch_routing import InterfaceDhcpConfig

    names = [f.name for f in fields(InterfaceDhcpConfig)]
    assert names[-6:] == [
        "relay_targets",
        "pool_start",
        "pool_end",
        "network",
        "gateways",
        "enabled",
    ]
    d = InterfaceDhcpConfig("vlan10")
    assert d.pool_start is None
    assert d.pool_end is None


@pytest.mark.parametrize("word", ["access", "other"])
def test_route_origin_has_no_other_member_and_no_vendor_word_member(word: str) -> None:
    from testprotocols.models.wan_edge import RouteOrigin

    # A member is named for the protocol or the route kind, never for a vendor's word ("access"),
    # and the enum has no OTHER member ("other"): an unrecognised word reads UNKNOWN.
    values = {m.value for m in RouteOrigin}
    assert "subscriber" in values  # positive control
    assert RouteOrigin("subscriber") is RouteOrigin.SUBSCRIBER
    assert word not in values
    assert word.upper() not in RouteOrigin.__members__
    with pytest.raises(ValueError):
        RouteOrigin(word)
