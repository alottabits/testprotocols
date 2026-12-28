# Deprecation register

Every deprecated item of the released contracts, in `testprotocols` and in
`testoperations` — adjacent to `GAPS.md` (capabilities signalled but deferred),
`SPLITS.md` (granularity changes) and `LEVELS.md` (white-box extensions). A
removal, rename or retype is preceded by a deprecation period, which lasts until
the first release 6 months after the release that deprecates it
(`CONTRIBUTING.md`, "Versioning" and "Releases"; `docs/proposals/README.md`,
"The placement ladder", rung 5).

Format: one table row per deprecated item, under its package.

```
| item | replacement | kind | deprecated in | earliest removal |
| <module:Symbol, member, parameter or field> | <successor, or "none" with what to use instead; for a text/typed pair or an `E | str` annotation, the removal step> | member / class / alias / attribute / parameter / field | <version> | <version + 6 months> |
```

- **Adding a row.** The change that deprecates an item adds its row, beside its
  *Deprecated* changelog entry; the CHANGELOG *Deprecated* sections list exactly
  these rows. On an unreleased branch "deprecated in" reads `next release` and
  "earliest removal" `next release + 6 months`; the release that ships a row
  fills in its version and date.
- **Removing a row.** The change that removes the item (or narrows it as its
  replacement says) at or after the earliest removal removes its row, in the
  removal release.
- **Alias rows.** A renamed class kept as a plain alias (`Old = New`) has kind
  `alias`: no `@deprecated` marker; at removal the alias line goes. When the
  alias form applies and what it gives up:
  `docs/architecture/precise-types-design.md`, "The contract model" (the
  alias exception to C2). The parity check requires three things of such a
  row: the item is module-qualified (`module:Name`) at a public path of the
  alias; the first code span of the replacement is the alias's target; and
  the alias's docstring (the string on the line after it) is the deprecation
  sentence naming that target, "Deprecated: use `<target>`. Removal not
  before the first release 6 months after the release that deprecates it."
- **Release checklist.** Before tagging a release, every row whose earliest
  removal has passed is removed (the item goes, or narrows as its replacement
  says) or carried forward.

The rows 0.13.0 added (earliest removal 2027-04-15) are held to the removal release of the
rows 0.14.0 adds, the first release 6 months after 0.14.0, and are not removed before it,
so a consumer pinned below 0.13.0 migrates once
(`docs/proposals/2026-12-02-harmonisation.md`, "Release and migration"). An earliest
removal date is not a promise to remove on it.

The design records behind the current rows are in
`docs/architecture/precise-types-design.md` ("Deprecations").

---

**testprotocols**

| item | replacement | kind | deprecated in | earliest removal |
| --- | --- | --- | --- | --- |
| `testprotocols.packet_filter:PacketFilter.get_rule_counters` (so also `Firewall`) | `get_rule_counter_values` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.nat:Nat.get_nat_rule_counters` | `get_nat_rule_counter_values` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.router:Router.get_telemetry` | `read_telemetry` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.sdwan_policy_manager:SdwanPolicyManager.apply_policy` | none: the typed steering and SLA members (`configure_sla_policy`, `set_uplink_selection`, `set_default_uplink`, `set_active_active_vpn`) | member | 0.13.0 | 2027-04-15 |
| `testprotocols.wifi_client:WifiClient.iwlist_supported_channels` | `supported_channels` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.wifi_radio:WifiRadio.get_mode` | `get_modes` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.sip_server:SipServer.get_rtpengine_stats` | `read_rtp_relay_stats` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.sip_server:SipServer.get_mwi_status` | `read_mwi_status` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.sip_server:SipServer.get_offline_messages` | `read_offline_messages` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.content_filtering:ContentFiltering.get_url_rules` | `read_url_rules` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.device_management:DeviceManagement.get_memory_utilization` | `read_memory_utilization` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.device_management:DeviceManagement.get_running_processes` (with `ps_options`) | `read_running_processes`; a `ps_options` other than `"-A"` has no successor | member | 0.13.0 | 2027-04-15 |
| `testprotocols.device_management:DeviceManagement.read_event_logs` | `read_log_entries` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.dns_client:DnsClient.dns_lookup` (with `opts`) | `resolve`; `opts` has no successor | member | 0.13.0 | 2027-04-15 |
| `testprotocols.iperf_client:IperfClient.start_traffic_sender` | `start_sender_session` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.iperf_server:IperfServer.start_traffic_receiver` | `start_receiver_session` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.nmap_scanner:NmapScanner.nmap` (with `opts`) | `scan_ports`; `fast` replaces `opts="-F"`, any other `opts` has no successor | member | 0.13.0 | 2027-04-15 |
| `testprotocols.arp_client:ArpClient.get_arp_table` | `read_arp_table` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.ntp_client:NtpClient.get_date` | `read_date` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.ntp_client:NtpClient.set_date` | `set_date_time` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.netem_controller:NetemController.inject_transient` | `inject_event` | member | 0.13.0 | 2027-04-15 |
| `testprotocols.snmp_client:SnmpClient.execute_snmp_command` | `snmp_get`, `snmp_walk`, `snmp_set` or `snmp_bulk_get`; any other command has no successor | member | 0.13.0 | 2027-04-15 |
| `testprotocols.models:HTTPResult.code` (a plain attribute: docstring only, no marker) | `status` (`int \| None`) | attribute | 0.13.0 | 2027-04-15 |
| `testprotocols.models:HTTPResult.beautified_text` (a plain attribute: docstring only, no marker) | `body` | attribute | 0.13.0 | 2027-04-15 |
| `testprotocols.models:VPNPeerStatus` | none (no successor) | class | 0.13.0 | 2027-04-15 |
| `testprotocols.models:TrafficShapingRule` | none (`ShapingRule` where a capability needs one) | class | 0.13.0 | 2027-04-15 |
| `testprotocols.ip_routing:IpRouting.ping(json_output=True)` | `ping_stats`; at removal `ping` returns `bool` | parameter | 0.13.0 | 2027-04-15 |
| `IpRouting.ping` and `traceroute` `options` | none | parameter | 0.13.0 | 2027-04-15 |
| `testprotocols.http_client:HttpClient.curl` and `http_get` `options` | keyword-only `no_proxy`, `insecure`, `follow_redirects` | parameter | 0.13.0 | 2027-04-15 |
| `PacketFilter` `chain` (every member; `get_rule_counter_values` is excepted, it takes the bare `Chain`) and `set_default_policy(policy)`: `Chain \| str`, `DefaultAction \| str` | `Chain`, `DefaultAction` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `Nat.list_nat_rules(mode)`: `NatMode \| str \| None` | `NatMode \| None` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `Conntrack` `protocol` (`list_connections`, `count_connections`, `get_connection`, `drop_connection`): `RuleProtocol \| str` | `RuleProtocol` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| Wi-Fi `band` (`WifiBss.create_bss`, every `WifiRadio` and `WifiRf` member, `WifiRadioWhiteBox.inject_radar_event`, `WifiMesh.set_backhaul_band`, annotated `WifiBand \| str \| None`; `WifiRadio.get_modes` is excepted, it takes the bare `WifiBand`): `WifiBand \| str` | `WifiBand` (narrows to the enum; `WifiMesh.set_backhaul_band` narrows to `WifiBand \| None`, the `None` releasing the band constraint stays) | parameter | 0.13.0 | 2027-04-15 |
| `WifiBss.create_bss(security_mode, mfp)` and `set_security(mode, mfp)`: `WifiSecurityMode \| str`, `MfpMode \| str` | `WifiSecurityMode`, `MfpMode` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `WifiBss.set_acl_mode(mode)`: `WifiAclMode \| str` | `WifiAclMode` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `WifiRadio.set_mode(mode)`: `WifiPhyMode \| str` | `WifiPhyMode` (narrows to the enum; a compound mode names no member) | parameter | 0.13.0 | 2027-04-15 |
| `WifiClient.set_wlan_scan_channel(channel)`: `int \| str` | `int` | parameter | 0.13.0 | 2027-04-15 |
| `SipPhone.wait_for_state(state)`: `PhoneState \| str` | `PhoneState` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `HttpClient.curl(protocol)`: `HttpScheme \| str` | `HttpScheme` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `IpInterface.set_link_state(state)`: `LinkAdminState \| str` | `LinkAdminState` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `UpnpClient.create_upnp_rule(protocol)` and `delete_upnp_rule(protocol)`: `PortMappingProtocol \| str` | `PortMappingProtocol` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `QoeBrowser.measure_productivity(scenario, wait_until)`: `QoeScenario \| str`, `PageCompletion \| str` | `QoeScenario`, `PageCompletion` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `HttpServer.start_http_service` / `stop_http_service(port)` and `start_http_service(ip_version)`: `str` | `int`, `IpFamily` (announced narrowing) | parameter | 0.13.0 | 2027-04-15 |
| `UpnpClient` `int_port`, `ext_port` and `VlanClient` `vlan_id`: `str` | `int` (announced narrowing) | parameter | 0.13.0 | 2027-04-15 |
| `IpRouting.traceroute(version)`: `str` (`""` or `"6"`) | `IpFamily \| None` (announced narrowing) | parameter | 0.13.0 | 2027-04-15 |
| `IpInterface.is_link_up(pattern)` | `is_link_admin_up` for the administrative state; at removal `pattern` goes | parameter | 0.13.0 | 2027-04-15 |
| `NetemController.set_impairment_profile` / `set_interface_profile(profile)` as a `dict` | `ImpairmentProfile` (narrows to it) | parameter | 0.13.0 | 2027-04-15 |
| `MulticastClient.send_mldv2_report` records as plain tuples | `GroupRecord` (narrows to `Sequence[GroupRecord]`) | parameter | 0.13.0 | 2027-04-15 |
| `HeldPrefixes.hold(address)`: `str` | `IPv4Interface \| IPv6Interface` (announced narrowing) | parameter | 0.13.0 | 2027-04-15 |
| `PacketFilter.get_default_policy` return `str` | `DefaultAction` (announced narrowing) | member | 0.13.0 | 2027-04-15 |
| `WifiRadio.list_radios` and `get_bandwidth` returns (`list[str]`, `int`) | `list[WifiBand]`, `ChannelWidth` (announced) | member | 0.13.0 | 2027-04-15 |
| `RadiusServer.get_status` return `str` | `ServiceStatus` (announced narrowing) | member | 0.13.0 | 2027-04-15 |
| `SipServer.verify_sip_message(since)`: `Any` | `datetime \| None` (announced narrowing) | parameter | 0.13.0 | 2027-04-15 |
| `HwConsole.get_console` and `get_interactive_consoles` returns `Any`, `dict[str, Any]` | `Console`, `Mapping[str, Console]` (announced narrowing; a console lacking a `Console` member stops conforming then) | member | 0.13.0 | 2027-04-15 |
| `FirewallRule.dst_port` (port text, required) | `dst_ports`; at removal the text field goes and `dst_ports` becomes required | field | 0.13.0 | 2027-04-15 |
| `NatRule.dst_port` and `translated_port` (port text, released default `""`) | `dst_ports`, `translated_ports`; at removal the text fields go and the typed fields default to `()` (the typed form of the released default `""`) | field | 0.13.0 | 2027-04-15 |
| `L3Rule.src_port` and `dst_port` (port text, released default `"any"`) | `src_ports`, `dst_ports`; at removal the text fields go and the typed fields default to `()` (the typed form of the released default `"any"`) | field | 0.13.0 | 2027-04-15 |
| `SecurityEvent.ts` (ISO-8601 text, required) | `timestamp`; at removal `ts` goes and `timestamp` becomes required (`None`: no time reported) | field | 0.13.0 | 2027-04-15 |
| `QosRule.match` (classifier text, required) | `classifier`; at removal `match` goes and `classifier` becomes required (`None`: every frame) | field | 0.13.0 | 2027-04-15 |
| `FirewallRule.action` / `protocol`: `FirewallRuleAction \| str`, `RuleProtocol \| str` | the enums (narrows from `E \| str` to `E`) | field | 0.13.0 | 2027-04-15 |
| `NatRule.mode` / `protocol`: `NatMode \| str`, `RuleProtocol \| str` | the enums (narrows from `E \| str` to `E`) | field | 0.13.0 | 2027-04-15 |
| `PortMapping.protocol`, `Connection.protocol`: `PortMappingProtocol \| str`, `RuleProtocol \| str` | the enums (narrows from `E \| str` to `E`) | field | 0.13.0 | 2027-04-15 |
| `LinkStatus.state`, `LinkHealthReport.state`: `UplinkState \| str` | `UplinkState` (narrows from `E \| str` to `E`) | field | 0.13.0 | 2027-04-15 |
| Wi-Fi fields: `band` of `WifiBssConfig`, `WifiStation`, `WifiNeighbor`, `WifiChannelUtilization`, `WifiRadioStats`, `WifiMeshLink`; `WifiBssConfig.security_mode` / `mfp`; `WifiAcl.mode`; `role` of `WifiMeshStatus`, `WifiMeshNode` | `WifiBand`, `WifiSecurityMode`, `MfpMode`, `WifiAclMode`, `MeshRole` (narrows from `E \| str` to `E`; `mfp` from `MfpMode \| str \| None` to `MfpMode \| None`, `None` staying) | field | 0.13.0 | 2027-04-15 |
| `MeasurementSpec.tool` / `completion`, `TrafficSpec.protocol` | `QoeTool`, `QoeCompletion \| PageCompletion`, `TransportProtocol` (narrows from `E \| str` to `E`) | field | 0.13.0 | 2027-04-15 |
| `NatRule.src_cidr`, `dst_cidr`, `translated_src`, `translated_dst` (`""`: absent) | `str \| None`, `None` absent (announced) | field | 0.13.0 | 2027-04-15 |
| `UplinkStatus.ip`, `gateway`, `public_ip`, `primary_dns` and `NetworkAttachment.segment` (`""`) | `str \| None`, `None` not reported (announced) | field | 0.13.0 | 2027-04-15 |
| `LinkStatus.ip_address` (`""`: no address) | `str \| None` (announced) | field | 0.13.0 | 2027-04-15 |
| `L3Rule.src_cidr`, `dst_cidr` (address texts; annotation widened to `str \| None`, the released default `"any"` kept) | `src_cidrs`, `dst_cidrs`, which default to `()` (any address) at removal | field | next release | next release + 6 months |
| `RoutedInterface.ip_address` (`""`: no primary address) | `str \| None`, `None` no primary address (announced) | field | next release | next release + 6 months |
| `RoutedInterface.subnet` (`""`: no primary address) | `str \| None`, `None` no primary address (announced) | field | next release | next release + 6 months |
| `testprotocols.appliance_nat:ApplianceNat` | `NatRules` (the same class) | alias | next release | next release + 6 months |
| `testprotocols.appliance_uplinks:ApplianceUplinks` | `WanUplinks` (the same class) | alias | next release | next release + 6 months |
| `testprotocols.radius_client:RadiusClient` | `AaaClient` (the same class) | alias | next release | next release + 6 months |
| `testprotocols.models:RadiusServerConfig` | `AaaServerConfig` (the same class) | alias | next release | next release + 6 months |
| `testprotocols.device_lifecycle:DeviceLifecycle.verify_cpe_is_booting` | `verify_booting` | member | next release | next release + 6 months |
| `testprotocols.device_management:DeviceManagement.get_load_avg` | `read_load_average().one_minute` | member | next release | next release + 6 months |
| `testprotocols.pcap_capture:PcapCapture.start_tcpdump` | `start_capture` (a `CaptureFilter`; a BPF expression has no successor) | member | next release | next release + 6 months |
| `testprotocols.pcap_capture:PcapCapture.stop_tcpdump` | `stop_capture` | member | next release | next release + 6 months |
| `testprotocols.pcap_capture:PcapCapture.tshark_read_pcap` | `read_capture` (`display_filter`, `fields`; other decoder arguments have no successor) | member | next release | next release + 6 months |
| `testprotocols.traffic_shaping:TrafficShaping.get_uplink_bandwidth` | `get_uplink_limits` | member | next release | next release + 6 months |
| `testprotocols.traffic_shaping:TrafficShaping.get_global_client_bandwidth` | `get_global_client_limit` | member | next release | next release + 6 months |
| `testprotocols.firewall_zones:FirewallZones.create_zone` | `add_zone` with the zone's three default actions, then `add_zone_interface` and `add_zone_network` for its members and `set_zone_defaults` for masquerade and MSS clamping | member | next release | next release + 6 months |
| `testprotocols.switch_acl:SwitchAcl` | `AccessLists`; the binding is an `AclBinding` (`testoperations.pairs.parse_acl_binding` reads the released text) | class | next release | next release + 6 months |
| `testprotocols.devices.switch:L2Switch.switch_acl` (a plain attribute: docstring only, no marker) | `AccessLists`; at removal the attribute narrows from `SwitchAcl` to `AccessLists` (announced) | attribute | next release | next release + 6 months |
| `Zone.default_input`, `default_forward`, `default_output` and `ZonePolicy.action`: `DefaultAction \| str` | `DefaultAction` (narrows from `E \| str` to `E`) | field | next release | next release + 6 months |
| `FirewallZones.set_zone_defaults(input_action, forward_action, output_action)` and `set_forwarding(action)`: `DefaultAction \| str` | `DefaultAction` (narrows to the enum; `None` in `set_zone_defaults` still leaves the field unchanged) | parameter | next release | next release + 6 months |
| `SwitchAclRule.src_port` and `dst_port` (port text, released default `"any"`) | `src_ports`, `dst_ports`; at removal the text fields go and the typed fields default to `()` (the typed form of the released default `"any"`) | field | next release | next release + 6 months |
| `FlowMatch.src_port` and `dst_port` (port text, released default `"any"`) | `src_ports`, `dst_ports`; at removal the text fields go and the typed fields default to `()` (the typed form of the released default `"any"`) | field | next release | next release + 6 months |
| `PortForwardRule.public_port` and `local_port` (port text, required) | `public_ports`, `local_ports`; at removal the text fields go and the typed fields become required | field | next release | next release + 6 months |
| `ShapingRule.match_type` and `value` (the released match pair, required) | `match`; at removal the pair goes and `match` becomes required | field | next release | next release + 6 months |
| `L7Rule.match_type` and `value` (the released match pair, required) | `match`; at removal the pair goes and `match` becomes required | field | next release | next release + 6 months |
| `RouteEntry.gateway`, `interface` (`""`: not reported) and `metric` (`0`: no numeric metric) | `str \| None`, `str \| None`, `int \| None`; `None` not reported (announced) | field | next release | next release + 6 months |
| `DhcpLeaseObservation.subnet_mask`, `gateway`, `server` (`""`) and `lease_time_s` (`0`: not received) | `str \| None`, `int \| None`; `None` not received (announced) | field | next release | next release + 6 months |
| `SwitchAclRule.src_cidr`, `dst_cidr` and `FlowMatch.src_cidr`, `dst_cidr` (`"any"`) | `str \| None`, `None` any address (announced) | field | next release | next release + 6 months |
| `NatInboundAllow.allowed_remote_cidrs` and `PortForwardRule.allowed_remote_cidrs` (`["any"]`) | an empty list, any remote address (announced) | field | next release | next release + 6 months |
| `PortForwardRule.uplink`, `OneToOneNatRule.uplink` and `OneToManyNatRule.uplink` (`"any"`) | `str \| None`, `None` any uplink (announced) | field | next release | next release + 6 months |
| `DhcpLease.hostname` (`""`) and `vlan_id` (`0`: not reported) | `str \| None`, `int \| None`; `None` not reported (announced) | field | next release | next release + 6 months |
| `VpnPeerStatus.uplink` (`""`: not reported) | `str \| None`, `None` not reported (announced) | field | next release | next release + 6 months |
| `InterfaceDhcpConfig.network` absent in server mode (the pool derived from the interface's address) | the given `network`; at removal it is required in server mode | field | next release | next release + 6 months |
| `testprotocols.devices.cpe:CpeDevice` (registry key `linux_cpe`) | `testprotocols.devices.cpe_gateway:CpeGatewayDevice`, registry key `cpe_gateway` | class | next release | next release + 6 months |
| `LinkHealthReport.loss_percent` (`0.0`: no sample), `route_installed` and `sla_compliant` (derived from the uplink's up state where the plane publishes no such flag or verdict) | `float \| None`, `bool \| None`; `None` no sample, or no flag or verdict published (announced) | field | next release | next release + 6 months |
| `RedundancyGroup.virtual_ip` and `interface` (`""`: none) | `str \| None`; on a read `None` no virtual address or interface, or a pair whose standby member holds none; on a write (`GatewayRedundancy.set_group`) a group holding none where the family can hold one, refused per value elsewhere (announced) | field | next release | next release + 6 months |
| `PortStatusEntry.rx_errors`, `tx_errors`, `rx_discards` and `tx_discards` (`0`: no counter of that kind) | `int \| None`, default `None`; `None` no counter of that kind (announced) | field | next release | next release + 6 months |
| `OspfConfig.router_id` (`""`: none configured) | `str \| None`, `None` none configured (announced) | field | next release | next release + 6 months |
| `EventLogEntry.hostname` (`""`: the log line carries no host) | `str \| None`, `None` the log line carries no host; never the device's own name (announced) | field | next release | next release + 6 months |
| `UplinkStatus.state`: `UplinkState.STANDBY` | `UplinkState.UP` with `carrying_traffic=False` | field | next release | next release + 6 months |
| `LinkStatus.state`: `UplinkState.STANDBY` | `UplinkState.UP`; the role is read from `UplinkStatus.carrying_traffic` where the device composes `WanUplinks` | field | next release | next release + 6 months |
| `LinkHealthReport.state`: `UplinkState.STANDBY` | `UplinkState.UP`; the role is read from `UplinkStatus.carrying_traffic` where the device composes `WanUplinks` | field | next release | next release + 6 months |
| `testprotocols.router:Router.get_link_health(wan_label)` | `uplink`; at removal `uplink` becomes required and `wan_label` goes | parameter | next release | next release + 6 months |
| `UplinkSelectionSettings.default_uplink` (`""`: no primary) | `str \| None`, `None` no primary (announced) | field | next release | next release + 6 months |
| `SdwanPolicyManager.get_default_uplink` return `str` (`""`: no primary) | `str \| None` (announced narrowing) | member | next release | next release + 6 months |
| `testprotocols.switch_qos:SwitchQos.set_rules` without `ports` (the default `None`) | `ports` required, `PortScope \| list[str]` (narrows; at removal the default goes) | parameter | next release | next release + 6 months |
| `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_path_metrics` | `get_vpn_session_metrics` (at the family's grain, on the peer record's key; the caller selects by key) | member | next release | next release + 6 months |
| `testprotocols.models.sdwan_appliance:VpnSubnet.advertise` default `True` | `advertise` passed; at removal the field is required | field | next release | next release + 6 months |
| `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions(rules)` with `FlowMatch` entries | `VpnExclusion` (narrows to `Sequence[VpnExclusion]`) | parameter | next release | next release + 6 months |
| `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_exclusions(form="legacy")` as the default | `form="current"`; the default flips at the end of the period, and the selector's own row is added then, for its removal after a second period | parameter | next release | next release + 6 months |
| `testprotocols.models.sdwan_appliance:SiteToSiteVpnConfig.role`: `VpnRole.DISABLED` | `None` from `SiteToSiteVpn.get_vpn_config(form="current")` for no participation; `SiteToSiteVpnConfig.enabled` `False` with the held role for a participation switched off | value | next release | next release + 6 months |
| `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_config(form="legacy")` as the default | `form="current"`; the default flips at the end of the period, and the selector's own row is added then, for its removal after a second period | parameter | next release | next release + 6 months |
| `testprotocols.ospf:Ospf.get_ospf_config` without `version` | `version`, an `OspfVersion`; at removal `version` becomes required | parameter | next release | next release + 6 months |
| `testprotocols.router:Router.get_active_wan_interface` | `WanUplinks.get_uplinks` and `UplinkStatus.carrying_traffic`, read through `testoperations.sdwan.carrying_uplinks`; the removal also waits on a role read for the Linux SD-WAN router twin (Out of scope) | member | next release | next release + 6 months |
| `testprotocols.sdwan_policy_manager:SdwanPolicyManager.remove_policy` | none, as for `apply_policy`: a rule is removed by writing `set_uplink_selection` without it, an SLA policy by `remove_sla_policy` | member | next release | next release + 6 months |
| `testprotocols.wan_link_admin:WanLinkAdmin.bring_wan_down(label)`, `bring_wan_up(label)` | `uplink`; at removal `uplink` becomes required and `label` goes | parameter | next release | next release + 6 months |
| `testprotocols.gateway_redundancy:GatewayRedundancy.get_group` without `interface` | `interface`, the group's interface or `None` for a group that holds none; at removal `interface` becomes required | parameter | next release | next release + 6 months |
| `testprotocols.gateway_redundancy:GatewayRedundancy.get_group` without `kind` | `kind`, a `RedundancyKind`; at removal `kind` becomes required, together with `interface` | parameter | next release | next release + 6 months |
| `testprotocols.link_aggregation:LinkAggregation.remove_group(name)` | `group_id=`; at removal `name` goes and `group_id` is keyword-only (`remove_group(*, group_id)`), so the first position never changes its meaning | parameter | next release | next release + 6 months |
| `testprotocols.static_routes:StaticRoutes.remove_static_route(name)` | the key form (`destination_cidr`, `gateway`, `interface`, `gateway_learned`, `gateway_vrf`, `vrf`); at removal the member takes the key alone, keyword-only (`remove_static_route(*, destination_cidr, gateway, interface, gateway_learned, gateway_vrf, vrf)`), so a positional call fails loudly | parameter | next release | next release + 6 months |
| `testprotocols.models.switch:LinkAggregationGroup.name` as the group's selector | `group_id` selects; at removal `name` is the group's description only | field | next release | next release + 6 months |
| `testprotocols.models.switch:LinkAggregationGroup.group_id` `None` on a write as "the group `name` selects" | a named `group_id`; at removal `None` only creates a group where the plane assigns identifiers | field | next release | next release + 6 months |
| `testprotocols.sip_server:SipServer.remove_endpoint(endpoint)` as an address of record | `remove_registration`; at removal `endpoint` names a user only | parameter | next release | next release + 6 months |
| `testprotocols.models.sdwan_appliance:L3Rule.syslog_enabled` | `traffic_logging`; read through `testoperations.pairs.l3_rule_traffic_logging` | field | next release | next release + 6 months |
| `testprotocols.models.sdwan_appliance:L3Rule.action`: `RuleAction.DENY` in its released meaning | `DENY` for a discard, `REJECT` for a rule set to answer | field | next release | next release + 6 months |
| `testprotocols.models.sdwan_appliance:L7Rule.action`: `RuleAction.DENY` in its released meaning | as `L3Rule.action` | field | next release | next release + 6 months |
| `testprotocols.models.switch:SwitchAclRule.action`: `RuleAction.DENY` in its released meaning | as `L3Rule.action` | field | next release | next release + 6 months |
| `testprotocols.models.sdwan_appliance:MalwareConfig.mode`: `MalwareMode.ENABLED` in its released meaning | `ENABLED` for blocking, `DETECTION` for detect-only | field | next release | next release + 6 months |
| `testprotocols.threat_prevention:ThreatPrevention.set_malware(mode)` with `ENABLED` in its released meaning | as `MalwareConfig.mode` | parameter | next release | next release + 6 months |
| `testprotocols.content_filtering:ContentFiltering.set_url_rules` | `set_url_patterns` | member | next release | next release + 6 months |
| `testprotocols.content_filtering:ContentFiltering.read_url_rules` | `get_url_patterns` | member | next release | next release + 6 months |
| `testprotocols.models.switch:PortStatusEntry.link_state`: `LinkState.DISABLED` | `LinkState.DOWN`, or the printed link, with `PortStatusEntry.admin_enabled` `False`; a test of `link_state is LinkState.DISABLED` tests `admin_enabled is False` | field | next release | next release + 6 months |
| `testprotocols.models.switch:PoePortStatus.status`: `PoeStatus.DISABLED` | `PoeStatus.OFF` with `PoePortStatus.admin_enabled` `False`; a test of `status is PoeStatus.DISABLED` tests `admin_enabled is False` | field | next release | next release + 6 months |
| `testprotocols.models:PortAdminState` | none (no successor): an administrative state is a `bool` (`SwitchPort.enabled`, `PortStatusEntry.admin_enabled`) | class | next release | next release + 6 months |

**testoperations**

| item | replacement | kind | deprecated in | earliest removal |
| --- | --- | --- | --- | --- |
| `testoperations.segmentation:build_deny_rule(scope, proto)` as a plain `str` | `DenyScope`, `RuleProtocol` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `testoperations.netem_controller:apply_preset(preset_name)` as a plain `str` | `NetemPreset` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `testoperations.throughput:NonCompletion(which_side, what)` as a plain `str` | `NonCompletionSide`, `NonCompletionKind` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| `testoperations.iperf_generator:saturate_link(protocol)` as a plain `str` | `TransportProtocol` (narrows to the enum) | parameter | 0.13.0 | 2027-04-15 |
| reading `IperfSession`, `HomeVerification` or `FlowPair` as the released dict (indexing, `get`, `in`, `len`, `keys`, `items`, `values`, iteration, `==` a dict, `as_dict()`) | the record's fields; the mapping access is removed | member | 0.13.0 | 2027-04-15 |
| `testoperations.pcap_capture:tcpdump(filters)` as a BPF `str` | `capture_filter` (`CaptureFilter`); at removal `filters` goes | parameter | next release | next release + 6 months |
| `testoperations.pcap_capture:read_tcpdump(opts)` as decoder arguments | `display_filter`, `fields`; at removal `opts` goes | parameter | next release | next release + 6 months |
| `testoperations.homing:HomeDetails.peer_states` | `peers` (every record `get_vpn_peers` returned, as read); at removal `peer_states` goes | field | next release | next release + 6 months |
| `testoperations.sdwan:measure_failover_convergence(router)` | pass `impaired_wan=`, `uplinks=` and `deadline_ms=` by keyword and drop `router`; that call is unchanged at the removal of `Router.get_active_wan_interface`, when the released form goes | parameter | next release | next release + 6 months |
| `testoperations.segmentation:build_deny_rule(syslog_enabled)`, and the call with neither logging keyword | `traffic_logging`; at removal `traffic_logging` becomes required | parameter | next release | next release + 6 months |
| `testoperations.segmentation:build_deny_rule`, `find_matching_deny` called without `action` | `action` passed; required at removal | parameter | next release | next release + 6 months |
| `testoperations.segmentation:SpokeCandidate.mx_model` (the field and its constructor keyword: docstring and type-checker marker, no run-time warning) | `model`, the same position; at removal `model` is the field and `mx_model` goes | field | next release | next release + 6 months |
| `testoperations.segmentation:select_roles(source_mx_model=)` as a keyword | `source_model`, the same position; at removal the keyword goes | parameter | next release | next release + 6 months |
