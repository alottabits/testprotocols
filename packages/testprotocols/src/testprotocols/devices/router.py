"""Managed router archetype — the universal core.

A closed network product that forwards at layer 3, runs traditional routing,
and publishes on its own management plane the operations that define the
class. Optional facets (WAN edge, integrated switching, access WAN, voice,
security bundles) are tier protocols that land on consumer evidence; see
docs/architecture/managed-router-protocol-design.md (§4, §12).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.aaa_client import AaaClient
from testprotocols.access_lists import AccessLists
from testprotocols.bgp import Bgp
from testprotocols.config_ownership import ConfigOwnership
from testprotocols.device_health import DeviceHealth
from testprotocols.device_info import DeviceInfo
from testprotocols.device_lifecycle import DeviceLifecycle
from testprotocols.devices import register_device_type
from testprotocols.devices.base import BaseDeviceProtocol
from testprotocols.dhcp_client import DhcpClient
from testprotocols.discovery import Discovery
from testprotocols.firewall_zones import FirewallZones
from testprotocols.gateway_redundancy import GatewayRedundancy
from testprotocols.interface_dhcp import InterfaceDhcp
from testprotocols.link_aggregation import LinkAggregation
from testprotocols.nat_rules import NatRules
from testprotocols.network_probe import NetworkProbe
from testprotocols.ntp_config import NtpConfig
from testprotocols.operator_login import OperatorLogin
from testprotocols.ospf import Ospf
from testprotocols.pcap_capture import PcapCapture
from testprotocols.port_status import PortStatus
from testprotocols.routed_interfaces import RoutedInterfaces
from testprotocols.routing_read import RoutingRead
from testprotocols.site_to_site_vpn import SiteToSiteVpn
from testprotocols.static_routes import StaticRoutes
from testprotocols.syslog_config import SyslogConfig
from testprotocols.traffic_shaping import TrafficShaping


@runtime_checkable
class ManagedRouterDevice(BaseDeviceProtocol, Protocol):
    """Managed router — universal core. Vendor-neutral; satisfiable by any
    router whose driver publishes the members below. The reviewed families
    and their evidence are in docs/architecture/managed-router-protocol-design.md
    (§2, §10); management mode and transport are driver concerns."""

    interfaces: RoutedInterfaces
    """Admin state, addressing and MTU of the device's own L3 interfaces."""
    routing_read: RoutingRead
    static_routes: StaticRoutes
    ospf: Ospf
    bgp: Bgp
    nat: NatRules
    acl: AccessLists
    """Interface-bound filtering, and a ``ManagementBinding`` for traffic to
    the device's own services."""
    firewall_zones: FirewallZones
    traffic_shaping: TrafficShaping
    vpn: SiteToSiteVpn
    interface_dhcp: InterfaceDhcp
    dhcp_client: DhcpClient
    fhrp: GatewayRedundancy
    """First-hop redundancy configuration (VRRP-shaped)."""
    network_probe: NetworkProbe
    pcap: PcapCapture
    """Capture at the device vantage; the traffic controller stays the wire
    vantage of record."""
    ntp: NtpConfig
    syslog: SyslogConfig
    discovery: Discovery
    info: DeviceInfo
    ownership: ConfigOwnership
    port_status: PortStatus
    link_aggregation: LinkAggregation
    device_lifecycle: DeviceLifecycle
    health: DeviceHealth
    aaa: AaaClient
    operator_login: OperatorLogin


register_device_type("managed_router", ManagedRouterDevice)
