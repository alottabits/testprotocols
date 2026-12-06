"""Managed router archetype — the universal core and its optional tiers.

A closed network product that forwards at layer 3, runs traditional routing,
and publishes on its own management plane the operations that define the
class. Optional facets are tier protocols, each a strict superset of the core,
so a driver satisfies any combination of them. Three have landed:
``CellularRouterDevice`` (a cellular data link),
``DslRouterDevice`` (an xDSL line),
and ``PppRouterDevice`` (a PPP or PPPoE session). They are not registered: a
test pins against a tier with ``isinstance``. The other facets (WAN edge,
integrated switching, voice, security bundles) land on consumer evidence; see
docs/architecture/managed-router-protocol-design.md (§4, §12).

The kernel's load average is the white-box extension ``DeviceHealthWhiteBox``,
not a tier: too few reviewed families publish it. A driver whose family
publishes it carries the extension on its ``health`` object, and a test checks
``isinstance(device.health, DeviceHealthWhiteBox)`` before it reads.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.aaa_client import AaaClient
from testprotocols.access_lists import AccessLists
from testprotocols.bgp import Bgp
from testprotocols.cellular_wan import CellularWan
from testprotocols.config_ownership import ConfigOwnership
from testprotocols.control_plane_protection import ControlPlaneProtection
from testprotocols.device_health import DeviceHealth
from testprotocols.device_info import DeviceInfo
from testprotocols.device_lifecycle import DeviceLifecycle
from testprotocols.devices import register_device_type
from testprotocols.devices.base import BaseDeviceProtocol
from testprotocols.dhcp_client import DhcpClient
from testprotocols.discovery import Discovery
from testprotocols.dsl_wan import DslWan
from testprotocols.firewall_zones import FirewallZones
from testprotocols.flow_export import FlowExport
from testprotocols.gateway_redundancy import GatewayRedundancy
from testprotocols.interface_dhcp import InterfaceDhcp
from testprotocols.link_aggregation import LinkAggregation
from testprotocols.management_services import ManagementServices
from testprotocols.nat_rules import NatRules
from testprotocols.network_probe import NetworkProbe
from testprotocols.ntp_config import NtpConfig
from testprotocols.operator_login import OperatorLogin
from testprotocols.ospf import Ospf
from testprotocols.pcap_capture import PcapCapture
from testprotocols.port_link import PortLink
from testprotocols.port_status import PortStatus
from testprotocols.reachability_probe import ReachabilityProbe
from testprotocols.routed_interfaces import RoutedInterfaces
from testprotocols.routing_read import RoutingRead
from testprotocols.site_to_site_vpn import SiteToSiteVpn
from testprotocols.snmp_agent import SnmpAgent
from testprotocols.static_routes import StaticRoutes
from testprotocols.syslog_config import SyslogConfig
from testprotocols.traffic_shaping import TrafficShaping
from testprotocols.wan_session import WanSession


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
    probes: ReachabilityProbe
    """Configured reachability probes and their results; a static route may follow one."""
    flow_export: FlowExport
    """The export of flow records to one collector."""
    port_link: PortLink
    """The configured speed, duplex and negotiation of the physical ports."""
    control_plane: ControlPlaneProtection
    """The counters of the device's control-plane protection, read only."""
    management_services: ManagementServices
    """Which management services the device accepts, read only."""
    snmp_agent: SnmpAgent
    """The SNMP communities of the device's own agent."""


register_device_type("managed_router", ManagedRouterDevice)


@runtime_checkable
class CellularRouterDevice(ManagedRouterDevice, Protocol):
    """Adds the cellular facet: the state of a cellular data link (registration,
    operator, technology, signal, access-point name, session), read only.
    Evidence: seven of eight reviewed families; the eighth family's driver does
    not satisfy the tier. Not registered: a test pins against it with
    ``isinstance``."""

    cellular_wan: CellularWan
    """The read of the cellular data links."""


@runtime_checkable
class DslRouterDevice(ManagedRouterDevice, Protocol):
    """Adds the xDSL facet: whether a line is synchronised, its trained standard,
    rates and noise margins, read only. Not registered: a test pins against it
    with ``isinstance``."""

    dsl_wan: DslWan
    """The read of the xDSL lines."""


@runtime_checkable
class PppRouterDevice(ManagedRouterDevice, Protocol):
    """Adds the PPP facet: the read and the reset of a PPP or PPPoE session on
    the PPP-negotiated interface. No session configuration on the router.
    Evidence: a session read on six of eight reviewed families, a reset on
    five; a family with no documented reset refuses ``reset_session``. Not
    registered: a test pins against it with ``isinstance``."""

    wan_session: WanSession
    """The read and the reset of the PPP sessions, by the interface ``RoutedInterfaces`` lists."""
