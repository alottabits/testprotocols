# pyright: reportUnnecessaryTypeIgnoreComment=true
"""Each use below must be reported as deprecated; an unused ignore fails the type check.

Type-checked only, never imported by pytest. Every line uses one deprecated member or
class and carries ``# type: ignore[deprecated]``. Without the member's ``@deprecated``
marker the ignore is unused: mypy reports it (``warn_unused_ignores``) and pyright
reports it too (the file-level ``reportUnnecessaryTypeIgnoreComment`` above). Pyright
honours ``# type: ignore``, so the one comment serves both checkers.

A class is used through its module, not imported by name: in a multi-line import mypy
reports a deprecated name on the statement's first line and pyright on the name's own
line, so no single comment would serve both.
"""

from testoperations.segmentation import SpokeCandidate
from testprotocols import models, switch_acl
from testprotocols.arp_client import ArpClient
from testprotocols.content_filtering import ContentFiltering
from testprotocols.device_lifecycle import DeviceLifecycle
from testprotocols.device_management import DeviceManagement
from testprotocols.dns_client import DnsClient
from testprotocols.iperf_client import IperfClient
from testprotocols.iperf_server import IperfServer
from testprotocols.nat import Nat
from testprotocols.netem_controller import NetemController
from testprotocols.nmap_scanner import NmapScanner
from testprotocols.ntp_client import NtpClient
from testprotocols.packet_filter import PacketFilter
from testprotocols.pcap_capture import PcapCapture
from testprotocols.router import Router
from testprotocols.sdwan_policy_manager import SdwanPolicyManager
from testprotocols.sip_server import SipServer
from testprotocols.site_to_site_vpn import SiteToSiteVpn
from testprotocols.snmp_client import SnmpClient
from testprotocols.traffic_shaping import TrafficShaping
from testprotocols.wifi_client import WifiClient
from testprotocols.wifi_radio import WifiRadio


def uses(
    arp: ArpClient,
    content: ContentFiltering,
    device: DeviceManagement,
    lifecycle: DeviceLifecycle,
    dns: DnsClient,
    iperf_client: IperfClient,
    iperf_server: IperfServer,
    nat: Nat,
    netem: NetemController,
    nmap: NmapScanner,
    ntp: NtpClient,
    packet_filter: PacketFilter,
    pcap: PcapCapture,
    router: Router,
    policy: SdwanPolicyManager,
    sip: SipServer,
    vpn: SiteToSiteVpn,
    snmp: SnmpClient,
    shaping: TrafficShaping,
    wifi: WifiClient,
    radio: WifiRadio,
) -> list[object]:
    return [
        models.TrafficShapingRule,  # type: ignore[deprecated]  # the use under check
        models.VPNPeerStatus,  # type: ignore[deprecated]  # the use under check
        switch_acl.SwitchAcl,  # type: ignore[deprecated]  # the use under check
        arp.get_arp_table,  # type: ignore[deprecated]  # the use under check
        content.get_url_rules,  # type: ignore[deprecated]  # the use under check
        content.set_url_rules,  # type: ignore[deprecated]  # the use under check
        content.read_url_rules,  # type: ignore[deprecated]  # the use under check
        device.get_memory_utilization,  # type: ignore[deprecated]  # the use under check
        device.get_running_processes,  # type: ignore[deprecated]  # the use under check
        device.read_event_logs,  # type: ignore[deprecated]  # the use under check
        lifecycle.verify_cpe_is_booting,  # type: ignore[deprecated]  # the use under check
        dns.dns_lookup,  # type: ignore[deprecated]  # the use under check
        iperf_client.start_traffic_sender,  # type: ignore[deprecated]  # the use under check
        iperf_server.start_traffic_receiver,  # type: ignore[deprecated]  # the use under check
        nat.get_nat_rule_counters,  # type: ignore[deprecated]  # the use under check
        netem.inject_transient,  # type: ignore[deprecated]  # the use under check
        nmap.nmap,  # type: ignore[deprecated]  # the use under check
        ntp.get_date,  # type: ignore[deprecated]  # the use under check
        ntp.set_date,  # type: ignore[deprecated]  # the use under check
        packet_filter.get_rule_counters,  # type: ignore[deprecated]  # the use under check
        pcap.start_tcpdump,  # type: ignore[deprecated]  # the use under check
        pcap.stop_tcpdump,  # type: ignore[deprecated]  # the use under check
        pcap.tshark_read_pcap,  # type: ignore[deprecated]  # the use under check
        router.get_telemetry,  # type: ignore[deprecated]  # the use under check
        router.get_active_wan_interface,  # type: ignore[deprecated]  # the use under check
        policy.apply_policy,  # type: ignore[deprecated]  # the use under check
        policy.remove_policy,  # type: ignore[deprecated]  # the use under check
        sip.get_rtpengine_stats,  # type: ignore[deprecated]  # the use under check
        sip.get_mwi_status,  # type: ignore[deprecated]  # the use under check
        sip.get_offline_messages,  # type: ignore[deprecated]  # the use under check
        vpn.get_vpn_path_metrics,  # type: ignore[deprecated]  # the use under check
        vpn.get_vpn_exclusions(),  # type: ignore[deprecated]  # the legacy overload, by default
        vpn.get_vpn_exclusions(form="legacy"),  # type: ignore[deprecated]  # the legacy overload
        vpn.get_vpn_exclusions(form="current"),  # not deprecated: no ignore, so none reported
        vpn.get_vpn_config(),  # type: ignore[deprecated]  # the legacy overload, by default
        vpn.get_vpn_config(form="legacy"),  # type: ignore[deprecated]  # the legacy overload
        vpn.get_vpn_config(form="current"),  # not deprecated: no ignore, so none reported
        snmp.execute_snmp_command,  # type: ignore[deprecated]  # the use under check
        shaping.get_uplink_bandwidth,  # type: ignore[deprecated]  # the use under check
        shaping.get_global_client_bandwidth,  # type: ignore[deprecated]  # the use under check
        wifi.iwlist_supported_channels,  # type: ignore[deprecated]  # the use under check
        radio.get_mode,  # type: ignore[deprecated]  # the use under check
        SpokeCandidate("s", mx_model="m", hub="h", subnet="n"),  # type: ignore[deprecated]  # the released keyword
        SpokeCandidate("s", model="m", hub="h", subnet="n"),  # not deprecated: no ignore
    ]
