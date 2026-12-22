"""Tests for the device-archetype registry.

The registry maps inventory ``device_type`` strings to ``@runtime_checkable``
Protocol classes. Each archetype Protocol declares the aggregate of capability
attributes a conforming driver must provide. These tests verify both the
inventory-string -> Protocol binding and the per-archetype capability set
(via ``__protocol_attrs__``).
"""

from __future__ import annotations

import typing

import pytest
from _helpers import protocol_attrs
from testprotocols.devices import DeviceTypeSpec, all_device_types, get_device_type
from testprotocols.devices.base import BaseDeviceProtocol
from testprotocols.devices.client import (
    LanClientDevice,
    QoeClientDevice,
    QoeMeasurementClientDevice,
    WlanClientDevice,
)
from testprotocols.devices.cpe_gateway import CpeGatewayDevice
from testprotocols.devices.infra import AcsDevice, ProvisionerDevice, TftpDevice
from testprotocols.devices.router import ManagedRouterDevice
from testprotocols.devices.sdwan import SdwanApplianceDevice, SdwanRouterDevice
from testprotocols.devices.switch import L2Switch, L3Switch, L3SwitchRouted
from testprotocols.devices.traffic import (
    IperfTrafficGeneratorDevice,
    TrafficControllerDevice,
)
from testprotocols.devices.voice import SipPhoneDevice, SipServerDevice
from testprotocols.devices.wan import WanServerDevice
from testprotocols.wan_link_admin import WanLinkAdmin

# The superseded class is read through the registry: a direct import is deprecated.
_linux_cpe = get_device_type("linux_cpe")
assert _linux_cpe is not None
CpeDevice: type = _linux_cpe.protocol

_ALL_ARCHETYPES = (
    AcsDevice,
    CpeDevice,
    CpeGatewayDevice,
    IperfTrafficGeneratorDevice,
    L2Switch,
    L3Switch,
    L3SwitchRouted,
    LanClientDevice,
    ManagedRouterDevice,
    ProvisionerDevice,
    QoeClientDevice,
    QoeMeasurementClientDevice,
    SdwanApplianceDevice,
    SdwanRouterDevice,
    SipPhoneDevice,
    SipServerDevice,
    TftpDevice,
    TrafficControllerDevice,
    WanServerDevice,
    WlanClientDevice,
)

# ---------------------------------------------------------------------------
# Registry plumbing
# ---------------------------------------------------------------------------


def test_get_unknown_returns_none() -> None:
    assert get_device_type("nonexistent") is None


def test_all_device_types_registered() -> None:
    expected = {
        "linux_lan_client",
        "linux_wlan_client",
        "linux_qoe_client",
        "linux_qoe_measurement_client",
        "linux_cpe",
        "cpe_gateway",
        "linux_acs",
        "linux_provisioner",
        "linux_tftp",
        "linux_sdwan_router",
        "sdwan_appliance",
        "linux_traffic_controller",
        "iperf_traffic_generator",
        "linux_sip_phone",
        "linux_sip_server",
        "linux_wan_server",
        "managed_switch_l2",
        "managed_switch_l3",
        "managed_switch_l3_routed",
        "managed_router",
    }
    assert expected == set(all_device_types().keys())


# ---------------------------------------------------------------------------
# Per-archetype: inventory string -> Protocol class binding
# ---------------------------------------------------------------------------


def test_sdwan_router_registered() -> None:
    spec = get_device_type("linux_sdwan_router")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is SdwanRouterDevice


def test_sdwan_appliance_registered() -> None:
    spec = get_device_type("sdwan_appliance")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is SdwanApplianceDevice


def test_cpe_gateway_registered() -> None:
    spec = get_device_type("cpe_gateway")
    assert spec is not None
    assert spec.protocol is CpeGatewayDevice


def test_cpe_registered() -> None:
    spec = get_device_type("linux_cpe")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is CpeDevice


def test_lan_client_registered() -> None:
    spec = get_device_type("linux_lan_client")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is LanClientDevice


def test_wlan_client_registered() -> None:
    spec = get_device_type("linux_wlan_client")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is WlanClientDevice


def test_qoe_client_registered() -> None:
    spec = get_device_type("linux_qoe_client")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is QoeClientDevice


def test_acs_registered() -> None:
    spec = get_device_type("linux_acs")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is AcsDevice


def test_provisioner_registered() -> None:
    spec = get_device_type("linux_provisioner")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is ProvisionerDevice


def test_tftp_registered() -> None:
    spec = get_device_type("linux_tftp")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is TftpDevice


def test_traffic_controller_registered() -> None:
    spec = get_device_type("linux_traffic_controller")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is TrafficControllerDevice


def test_iperf_traffic_generator_registered() -> None:
    spec = get_device_type("iperf_traffic_generator")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is IperfTrafficGeneratorDevice


def test_sip_phone_device_registered() -> None:
    spec = get_device_type("linux_sip_phone")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is SipPhoneDevice


def test_sip_server_device_registered() -> None:
    spec = get_device_type("linux_sip_server")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is SipServerDevice


def test_wan_server_registered() -> None:
    spec = get_device_type("linux_wan_server")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is WanServerDevice


# ---------------------------------------------------------------------------
# Per-archetype: aggregate capability checks via __protocol_attrs__
# ---------------------------------------------------------------------------


def test_sdwan_router_aggregates_expected_capabilities() -> None:
    """SdwanRouterDevice declares attributes for every aggregated capability.

    Note: netem is intentionally not on this archetype — traffic impairment
    is the TrafficControllerDevice's job (separate device on the WAN path),
    not the SDWAN router's own. See packages/testprotocols/SPLITS.md.
    """
    expected = {
        "routing",
        "wan_admin",
        "static_routes",
        "bgp",
        "sdwan_policy",
        "ip_interface",
        "pcap",
        "nat",
        "conntrack",
    }
    actual = protocol_attrs(SdwanRouterDevice)
    assert expected <= actual, f"missing: {expected - actual}"
    assert "netem" not in actual, "netem should not be on SdwanRouterDevice"


def test_sdwan_appliance_aggregates_expected_capabilities() -> None:
    """The managed-appliance archetype composes the appliance capability set —
    and deliberately excludes the Linux-host substrate capabilities, which stay
    on SdwanRouterDevice (the digital twin). See SPLITS.md."""
    expected = {
        "routing",
        "static_routes",
        "bgp",
        "sdwan_policy",
        "traffic_shaping",
        "l3_firewall",
        "l7_firewall",
        "content_filtering",
        "appliance_nat",
        "security",
        "uplinks",
        "lan",
        "syslog",
        "vpn",
        "info",
        "ownership",
        "wan_admin",
    }
    actual = protocol_attrs(SdwanApplianceDevice)
    assert expected <= actual, f"missing: {expected - actual}"
    for scalar in ("model", "manages_network"):
        assert scalar not in actual, f"device-level scalar {scalar} must be gone"
    # wan_admin switches an uplink's own setting off and on: every reviewed appliance family
    # holds the setting (the own-state proposal, P17), so the archetype composes WanLinkAdmin;
    # the 2026-06-12 move in SPLITS.md is reversed for the appliance (its 2026-12-22 note).
    assert typing.get_type_hints(SdwanApplianceDevice)["wan_admin"] is WanLinkAdmin
    # device_management is Linux-host-shaped (ps/memory/board-logs/file-content)
    # and intentionally NOT on the managed-appliance archetype — see GAPS.md.
    for twin_ism in (
        "conntrack",
        "pcap",
        "ip_interface",
        "nat",
        "device_management",
    ):
        assert twin_ism not in actual, f"{twin_ism} must not be on the appliance archetype"


def test_cpe_aggregates_expected_capabilities() -> None:
    expected = {
        "tr069_client",
        "device_management",
        "device_lifecycle",
        "hw_console",
        "wifi_radio",
        "wifi_bss",
        "wifi_stations",
        "wifi_rf",
        "wifi_transitions",
        "wifi_onboarding",
        "ip_interface",
        "ip_routing",
        "firewall",
        "nat",
        "conntrack",
        "firewall_zones",
        "ntp_client",
    }
    actual = protocol_attrs(CpeDevice)
    assert expected <= actual, f"missing: {expected - actual}"


def test_lan_client_aggregates_expected_capabilities() -> None:
    expected = {
        "ip_interface",
        "ip_routing",
        "dhcp_client",
        "http_client",
        "http_server",
        "dns_client",
        "iperf_client",
        "iperf_server",
        "pcap",
        "upnp_client",
        "multicast_client",
        "ntp_client",
        "nmap_scanner",
        "file_transfer",
        "packet_filter",
        "arp_client",
        "vlan_client",
    }
    actual = protocol_attrs(LanClientDevice)
    assert expected <= actual, f"missing: {expected - actual}"


def test_wlan_client_aggregates_expected_capabilities() -> None:
    expected = {
        "wifi_client",
        "ip_interface",
        "ip_routing",
        "dhcp_client",
        "http_client",
        "iperf_client",
        "iperf_server",
        "pcap",
        "upnp_client",
        "multicast_client",
        "ntp_client",
        "nmap_scanner",
        "file_transfer",
    }
    actual = protocol_attrs(WlanClientDevice)
    assert expected <= actual, f"missing: {expected - actual}"


def test_qoe_client_aggregates_expected_capabilities() -> None:
    expected = {"qoe_browser", "ip_interface", "dhcp_client", "syslog"}
    actual = protocol_attrs(QoeClientDevice)
    assert expected <= actual, f"missing: {expected - actual}"


def test_qoe_measurement_client_aggregates_expected_capabilities() -> None:
    expected = {
        "qoe_browser",
        "ip_interface",
        "dhcp_client",
        "iperf_client",
        "iperf_server",
        "network_probe",
        "responder",
        "pcap",
        "http_client",
        "syslog",
        "attachment",
        "pipe",
    }
    actual = protocol_attrs(QoeMeasurementClientDevice)
    assert expected <= actual, f"missing: {expected - actual}"
    for scalar in (
        "test_ip",
        "attachment_segment",
        "attachment_subnet",
        "mgmt_ip",
        "pipe_switch",
        "pipe_port",
    ):
        assert scalar not in actual, f"device-level scalar {scalar} must be gone"


def test_qoe_measurement_client_is_a_qoe_client() -> None:
    """Strict-superset invariant: the measurement client subsumes QoeClientDevice."""
    assert protocol_attrs(QoeClientDevice) <= protocol_attrs(QoeMeasurementClientDevice)


def test_acs_aggregates_expected_capabilities() -> None:
    expected = {
        "tr069_server",
        "pcap",
        "file_transfer",
        "packet_filter",
    }
    actual = protocol_attrs(AcsDevice)
    assert expected <= actual, f"missing: {expected - actual}"


def test_provisioner_aggregates_expected_capabilities() -> None:
    expected = {"dhcp_server", "pcap", "file_transfer", "packet_filter"}
    actual = protocol_attrs(ProvisionerDevice)
    assert expected <= actual, f"missing: {expected - actual}"


def test_tftp_aggregates_expected_capabilities() -> None:
    expected = {"tftp_server"}
    actual = protocol_attrs(TftpDevice)
    assert expected <= actual, f"missing: {expected - actual}"


def test_traffic_controller_aggregates_expected_capabilities() -> None:
    expected = {"netem", "ip_interface", "pcap", "syslog"}
    actual = protocol_attrs(TrafficControllerDevice)
    assert expected <= actual, f"missing: {expected - actual}"


def test_iperf_traffic_generator_aggregates_expected_capabilities() -> None:
    expected = {"iperf_generator", "ip_interface"}
    actual = protocol_attrs(IperfTrafficGeneratorDevice)
    assert expected <= actual, f"missing: {expected - actual}"


def test_sip_phone_device_aggregates_expected_capabilities() -> None:
    expected = {"sip_phone", "ip_interface", "dhcp_client"}
    actual = protocol_attrs(SipPhoneDevice)
    assert expected <= actual, f"missing: {expected - actual}"
    for scalar in ("number", "aors"):
        assert scalar not in actual, f"device-level scalar {scalar} must be gone"


def test_sip_server_device_aggregates_expected_capabilities() -> None:
    expected = {"sip_server", "pcap", "file_transfer"}
    actual = protocol_attrs(SipServerDevice)
    assert expected <= actual, f"missing: {expected - actual}"
    assert "aor_domain" not in actual, "device-level scalar aor_domain must be gone"


def test_wan_server_aggregates_expected_capabilities() -> None:
    expected = {
        "ip_interface",
        "ip_routing",
        "dhcp_client",
        "http_client",
        "http_server",
        "dns_client",
        "iperf_client",
        "iperf_server",
        "pcap",
        "ntp_client",
        "nmap_scanner",
        "file_transfer",
        "snmp_client",
        "packet_filter",
        "nat",
        "conntrack",
    }
    actual = protocol_attrs(WanServerDevice)
    assert expected <= actual, f"missing: {expected - actual}"


# ---------------------------------------------------------------------------
# Firewall composition matrix
# ---------------------------------------------------------------------------


def test_acs_firewall_facets() -> None:
    """ACS aggregates packet_filter only — no NAT / port-forwarding / conntrack / zones."""
    attrs = protocol_attrs(AcsDevice)
    assert "packet_filter" in attrs
    for absent in ("nat", "port_forwarding", "conntrack", "firewall_zones"):
        assert absent not in attrs, f"AcsDevice unexpectedly aggregates {absent}"


def test_provisioner_firewall_facets() -> None:
    """Provisioner aggregates packet_filter."""
    attrs = protocol_attrs(ProvisionerDevice)
    assert "packet_filter" in attrs


def test_lan_client_firewall_facets() -> None:
    """LanClientDevice aggregates packet_filter only."""
    attrs = protocol_attrs(LanClientDevice)
    assert "packet_filter" in attrs
    for absent in ("nat", "port_forwarding", "conntrack", "firewall_zones"):
        assert absent not in attrs, f"LanClientDevice unexpectedly aggregates {absent}"


def test_wan_server_firewall_facets() -> None:
    """WanServerDevice aggregates packet_filter, nat, conntrack — no port-forwarding / zones."""
    attrs = protocol_attrs(WanServerDevice)
    for present in ("packet_filter", "nat", "conntrack"):
        assert present in attrs
    for absent in ("port_forwarding", "firewall_zones"):
        assert absent not in attrs, f"WanServerDevice unexpectedly aggregates {absent}"


def test_cpe_full_firewall_surface() -> None:
    """CpeDevice aggregates the complete firewall surface."""
    attrs = protocol_attrs(CpeDevice)
    for present in ("firewall", "nat", "conntrack", "firewall_zones"):
        assert present in attrs
    # PortForwarding is no longer a separate attribute — it's bundled into firewall.
    assert "port_forwarding" not in attrs
    # PacketFilter is also not a separate attribute on CPE — the firewall attribute
    # satisfies PacketFilter via Liskov substitution.
    assert "packet_filter" not in attrs


def test_devices_without_firewall() -> None:
    """These archetypes must not pull in any of the firewall capabilities."""
    firewall_attrs = (
        "packet_filter",
        "firewall",
        "nat",
        "port_forwarding",
        "conntrack",
        "firewall_zones",
    )
    for archetype in (
        TftpDevice,
        WlanClientDevice,
        QoeClientDevice,
        SipPhoneDevice,
        SipServerDevice,
        TrafficControllerDevice,
        IperfTrafficGeneratorDevice,
    ):
        attrs = protocol_attrs(archetype)
        for absent in firewall_attrs:
            assert absent not in attrs, f"{archetype.__name__} unexpectedly aggregates {absent}"


# ---------------------------------------------------------------------------
# Universal base — every archetype inherits identity (device_name + device_type)
# from BaseDeviceProtocol so consumers (operations, step defs) can read identity
# without reaching into framework-specific base classes.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("archetype", _ALL_ARCHETYPES, ids=lambda a: a.__name__)
def test_archetype_inherits_base_device_protocol(archetype: type) -> None:
    """Every archetype declares BaseDeviceProtocol in its MRO.

    ``issubclass`` is unsupported on Protocols with non-method members
    (Python 3.12 raises ``TypeError`` from ``typing.__subclasscheck__``);
    ``__mro__`` membership is the declarative-inheritance contract we
    actually want to enforce: each archetype must list BaseDeviceProtocol
    as a base, not merely satisfy it structurally.
    """
    assert BaseDeviceProtocol in archetype.__mro__, (
        f"{archetype.__name__} must declare BaseDeviceProtocol as a base "
        f"(carries device_name + device_type)"
    )


@pytest.mark.parametrize("archetype", _ALL_ARCHETYPES, ids=lambda a: a.__name__)
def test_archetype_carries_universal_identity(archetype: type) -> None:
    """Every archetype's protocol-attrs include device_name and device_type."""
    attrs = protocol_attrs(archetype)
    assert {"device_name", "device_type"} <= attrs, (
        f"{archetype.__name__} missing universal-identity attrs: "
        f"{ {'device_name', 'device_type'} - attrs }"
    )


# ---------------------------------------------------------------------------
# L2Switch archetype
# ---------------------------------------------------------------------------


def test_l2_switch_registered() -> None:
    spec = get_device_type("managed_switch_l2")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is L2Switch


def test_l3_switch_registered() -> None:
    spec = get_device_type("managed_switch_l3")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is L3Switch


def test_l3_switch_routed_registered() -> None:
    spec = get_device_type("managed_switch_l3_routed")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is L3SwitchRouted


def test_l3_switch_is_strict_superset_of_l2() -> None:
    # Protocol inheritance: every L3 attribute set includes the full L2 set.
    l2_attrs = protocol_attrs(L2Switch)
    l3_attrs = protocol_attrs(L3Switch)
    assert l2_attrs <= l3_attrs, f"L3Switch missing L2 attrs: {l2_attrs - l3_attrs}"
    expected_l3 = {
        "routed_interfaces",
        "static_routes",
        "routing_read",
        "ospf",
        "interface_dhcp",
        "gateway_redundancy",
    }
    assert expected_l3 <= l3_attrs, f"missing: {expected_l3 - l3_attrs}"
    assert "bgp" not in l3_attrs, "bgp belongs only on L3SwitchRouted"


def test_l3_switch_routed_adds_bgp() -> None:
    attrs = protocol_attrs(L3SwitchRouted)
    assert "bgp" in attrs
    assert protocol_attrs(L3Switch) <= attrs  # still a superset of L3Switch


def test_l2_switch_aggregates_expected_capabilities() -> None:
    expected = {
        "switch_ports",
        "switch_vlans",
        "spanning_tree",
        "link_aggregation",
        "port_poe",
        "port_security",
        "radius",
        "first_hop_security",
        "storm_control",
        "switch_acl",
        "discovery",
        "mac_table",
        "port_status",
        "switch_qos",
        "syslog",
        "ntp",
        "placement",
        "info",
    }
    actual = protocol_attrs(L2Switch)
    assert expected <= actual, f"missing: {expected - actual}"
    assert "placement_ports" not in actual, "device-level scalar placement_ports must be gone"
    # host-substrate levers stay on the Linux twins, never on a managed switch
    for host_lever in (
        "conntrack",
        "pcap",
        "ip_interface",
        "nat",
        "packet_filter",
        "firewall_zones",
        "wan_admin",
    ):
        assert host_lever not in actual, f"{host_lever} must not be on L2Switch"


def test_l3_switch_excludes_host_substrate_levers() -> None:
    """L3Switch must not carry any host-substrate levers.

    Routed-interface config is switch-native (``routed_interfaces``), not the
    Linux-host-shaped ``ip_interface``; firewall / NAT / conntrack belong on the
    CPE/router archetypes; wan_admin is a WAN-edge lever; a switch has no WAN uplink.
    """
    actual = protocol_attrs(L3Switch)
    for host_lever in (
        "conntrack",
        "pcap",
        "ip_interface",
        "nat",
        "packet_filter",
        "firewall_zones",
        "wan_admin",
    ):
        assert host_lever not in actual, f"{host_lever} must not be on L3Switch"


def test_l3_switch_routed_excludes_host_substrate_levers() -> None:
    """L3SwitchRouted (the BGP-capable variant) likewise excludes host-substrate levers."""
    actual = protocol_attrs(L3SwitchRouted)
    for host_lever in (
        "conntrack",
        "pcap",
        "ip_interface",
        "nat",
        "packet_filter",
        "firewall_zones",
        "wan_admin",
    ):
        assert host_lever not in actual, f"{host_lever} must not be on L3SwitchRouted"


def test_managed_router_registered() -> None:
    spec = get_device_type("managed_router")
    assert isinstance(spec, DeviceTypeSpec)
    assert spec.protocol is ManagedRouterDevice


def test_managed_router_aggregates_expected_capabilities() -> None:
    expected = {
        "device_name",
        "device_type",
        "interfaces",
        "routing_read",
        "static_routes",
        "ospf",
        "bgp",
        "nat",
        "acl",
        "firewall_zones",
        "traffic_shaping",
        "vpn",
        "interface_dhcp",
        "dhcp_client",
        "fhrp",
        "network_probe",
        "pcap",
        "ntp",
        "syslog",
        "discovery",
        "info",
        "ownership",
        "port_status",
        "link_aggregation",
        "device_lifecycle",
        "health",
        "aaa",
        "operator_login",
        "probes",
        "flow_export",
        "port_link",
        "control_plane",
        "management_services",
        "snmp_agent",
    }
    assert protocol_attrs(ManagedRouterDevice) == expected
