# Changelog

All notable changes to `testprotocols` and `testoperations` are recorded
here, in [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) layout.
The two packages release in lockstep, so one section per version lists
both. Entries are written by the PR that makes the change, under
`[Unreleased]`, in the format CONTRIBUTING.md states (kind, merged symbol
path, one-line behaviour, proposal path and item, PR number, *proposed as*
where reshaped). A release PR renames `[Unreleased]` to the version and
adds a fresh empty `[Unreleased]` above it.

Sections 0.9.0 to 0.12.1 were reconstructed after the fact from the
release commits and PR pages. Versions before 0.9.0 are recorded only in
their tags and PR history.

## [Unreleased]

### testprotocols

#### Breaking for driver authors

- **protocol members** `testprotocols.device_info:DeviceInfo.manufacturer`, `serial_number`,
  `software_version`, `oui`, `hardware_version` — new mandatory read-only properties beside
  `model`; `manufacturer`, `serial_number`, `oui` and `hardware_version` are `str | None`,
  `None` where the family publishes no such field, and no member raises for an unpublished
  field (a family whose management plane the driver cannot reach raises
  `NotSupportedError` from every member, `model` included). `oui` is the vendor-assigned
  identifier, six upper-case hexadecimal digits with no separators, from a published OUI
  field or the first three octets of the base (chassis, burned-in) MAC the family prints,
  else `None`, never an address an operator or hypervisor can set; the docstring states the
  source order. Migration: implement the five properties, returning `None` where the family
  publishes no field. Design `docs/architecture/cpe-gateway-protocol-design.md` M18;
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P1; PRs #101, #112.
- **protocol members** `testprotocols.device_lifecycle:DeviceLifecycle.upgrade_firmware`,
  `export_configuration`, `import_configuration`, `verify_booting` — new mandatory members: the
  firmware upgrade from an `ImageSource`, the configuration archive out and in, and the renamed
  boot check. Migration: implement them, raising `NotSupportedError` from the ones the device
  lacks; keep `verify_cpe_is_booting` delegating to `verify_booting` until its removal.
  no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M19, M20; PR #101.
- **protocol members** `testprotocols.tr069_client:Tr069Client.set_acs`, `get_acs` — new mandatory
  members: the CPE's own ACS configuration as an `AcsConfig`, each password a `Secret` in the form
  the device gives it. `set_acs(config, *, enabled: AcsClientSwitch)` takes the ACS client's switch
  as a keyword-only request with no default: `ON` or `OFF` writes it, `AS_HELD` sends nothing for
  it, and `config.enabled` is neither written nor read on a write, whichever value it holds;
  `get_acs().enabled` reads the switch as an `AcsClientSwitchKind`, `UNKNOWN` only where the family
  publishes the switch's write and no read of it (the client is then confirmed by
  `is_tr069_connected`). Migration: implement both. no proposal; design
  `docs/architecture/cpe-gateway-protocol-design.md` M22; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P18; Proposal
  `docs/proposals/2026-12-25-home-gateway-records.md` P4; PRs #101, #132, #142.
- **protocol member** `testprotocols.ntp_config:NtpConfig.get_sync_state` — new mandatory
  member: the clock's synchronisation state as an `NtpSyncState`; a status word the driver
  does not recognise is `NtpSyncStatus.UNKNOWN`, never raised, and a reply with no status
  raises. Migration: implement it,
  raising `NotSupportedError` where the device publishes no synchronisation state. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M23;
  PRs #101, #115.
- **protocol members** `testprotocols.wifi_onboarding:WifiOnboarding.cancel_wps`,
  `get_wps_state` — new mandatory members: close the open WPS window, read the session state as
  a `WpsState`. Migration: implement both, raising `NotSupportedError` where the device
  publishes only the push-button start. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M24; PR #101.
- **protocol members** `testprotocols.device_management:DeviceManagement.read_cpu_load`,
  `get_seconds_uptime`, `is_online`, `read_memory_utilization`, `read_running_processes`,
  `read_log_entries`, `read_load_average`, `testprotocols.device_health:DeviceHealth.read_cpu_load`,
  `testprotocols.models.device_management:CpuLoad.percent`, `percent_scope`, `load_average_1m` —
  `read_cpu_load(scope: CpuScope)` is a new mandatory member returning
  the processor-usage percentage as a `CpuLoad` for the scope the caller asks (`CONTROL_PLANE`
  or `ALL_CPUS`, refused per value where the family publishes no percentage for it; `ANY`, the
  family's percentage tagged with what it covers, refused only where the family publishes none;
  maintainer decision 2026-12-05). On `DeviceManagement` only,
  `read_load_average() -> LoadAverage` is a new mandatory member: the host protocol extends the
  new white-box extension `DeviceHealthWhiteBox`, the kernel's load average, a read of its own
  because it has no scope; `DeviceHealth` does not carry it, so a `DeviceHealth`-only driver
  is not asked for it, and a host that hides the figure refuses it (maintainer decisions
  2026-12-06). `CpuLoad`, unreleased, is the
  percentage only: `percent: float` and `percent_scope: CpuCoverage` required, no
  `load_average_1m`. The
  other five are unchanged in name, signature and meaning and are now declared by the new
  read-only base `testprotocols.device_health:DeviceHealth`, which `DeviceManagement` extends,
  so a conformance check sees them through the base (the base's docstrings for
  `get_seconds_uptime`, `read_memory_utilization` and `read_running_processes` add that a
  closed product may raise `NotSupportedError`; a host driver is unaffected). Migration: implement
  `read_cpu_load` (refused per value for a scope whose percentage the host does not publish),
  and on `DeviceManagement` `read_load_average` (the host's load averages); nothing changes for
  the five; `get_load_avg` is deprecated (*Deprecated*).
  no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M14, M15; PRs #101, #115.
- **protocol members** `testprotocols.device_lifecycle:DeviceLifecycle.list_images`,
  `stage_image`, `activate_image`, `rollback_image` — new mandatory members: the staged image
  lifecycle beside `upgrade_firmware`; `stage_image(image: ImageSource) -> str` takes the same
  image source as `upgrade_firmware`; `list_images() -> list[SoftwareImage]` is the read that
  shows the image writes' effect; with no activation pending, what `rollback_image` does is
  per family, as each archetype design records (§8). Migration: implement them, raising
  `NotSupportedError` from all of them, `commit_image` included, where the family upgrades in one
  action; a family that publishes them realises `upgrade_firmware` as `stage_image`,
  `activate_image` and `reset` (without the `reset` where its activation restarts the device). A
  family that publishes no SHA-256 check of a stored image refuses a given `checksum_sha256` per
  value (`NotSupportedError`) before any I/O, and `upgrade_firmware` treats the checksum as
  `stage_image` does; `upgrade_firmware` is one of the device-wide operations that never undo. Their
  docstrings state the way back after `upgrade_firmware` (`activate_image` with the previously
  running image, then `reset`; where the activation restarts the device, `rollback_image` or
  `activate_image` with *restart*; on a family with no previous image, staging the previous version
  again; on a bank family, the other bank until the next staging) and after `factory_reset`
  (`import_configuration` of an archive `export_configuration` returned before), and that
  `activate_image` and `rollback_image` also save every pending configuration change on a family
  that saves the running configuration when it sets the boot image, in a `lossy:` line. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P11; design
  `docs/architecture/managed-router-protocol-design.md` M26, M73; PRs #66, #124. The restart and the
  commit: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P11; PR #162.
- **protocol member** `testprotocols.device_lifecycle:DeviceLifecycle.import_configuration(archive, replace=True)` —
  new keyword `replace`: `True` makes the device's configuration the archive, `False` merges
  the archive into the held configuration. The member returns at the acknowledgement of its
  activation step, as `reset` does, and the caller's `wait_for_boot` follows on a family that
  restarts. Migration: accept the keyword, raising `NotSupportedError` for `replace=False`
  where the family's import only replaces.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M26, M65; PR #66.
- **protocol members** `testprotocols.radius_client:RadiusClient.add_server`, `update_server`,
  `list_servers` and `get_server` — `RadiusClient` is now an alias of
  `testprotocols.aaa_client:AaaClient`, whose `add_server` and `update_server` take
  `protocol: AaaProtocol` (`RADIUS` by default), whose `add_server` `port` defaults to `None`
  (the protocol's default port), and whose `list_servers` / `get_server` return
  `AaaServerConfig` (the same class as `RadiusServerConfig`). A *protocol* change in
  `update_server` (a protocol other than the held one) without `port` sets the new protocol's
  default port, not the held one; an entry changed to TACACS+ drops its accounting port, and
  an `acct_port` given for an entry that is TACACS+ after the call raises `ValueError`
  (before any I/O in `add_server`, before any write in `update_server`). Migration: accept
  `protocol` and refuse one the device lacks; change `add_server`'s `port` to
  `int | None = None` and resolve `None` to the protocol's default port
  (`AaaProtocol.default_port`: 1812 for RADIUS, 49 for TACACS+), and return the resolved port
  from `list_servers` and `get_server`; in `update_server`, write the new protocol's default
  port on a protocol change without `port` and no accounting port on a change to TACACS+;
  refuse an `acct_port` for an entry that is TACACS+ after the call. A driver whose family
  rewrites the entry on an update (on a protocol change; on some families on any change)
  carries the held secret into the rewritten entry, or, where the family cannot, refuses per
  value (`NotSupportedError`, before any write) an update given without `secret`. A driver
  that writes the new entry before removing the held one on a protocol change may, after a
  rejected change, hold the name in both forms until it is removed or rewritten:
  `list_servers` lists it twice, `get_server` returns the first entry `list_servers` lists
  for it, and `remove_server` removes both. A driver
  that keeps the released `port: int = 1812` registers a TACACS+ server on the RADIUS port.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M33–M35, M95; PR #66.
- **protocol members** `testprotocols.pcap_capture:PcapCapture.start_capture(interface, output_file="pkt_capture.pcap", capture_filter: CaptureFilter | None = None) -> str`,
  `stop_capture(process_id)` and
  `read_capture(fname, *, display_filter=None, fields=(), timeout=30, rm_pcap=False) -> str` —
  new mandatory members, the new names of `start_tcpdump`, `stop_tcpdump` and
  `tshark_read_pcap`; the new members take no tool filter or argument string. `start_capture` also
  takes the keyword-only *duration_s*. Migration: implement them (lower the `CaptureFilter` to the
  device's own capture filter and refuse a field it cannot express) and keep the old names,
  delegating, until their removal. no proposal; design
  `docs/architecture/managed-router-protocol-design.md` M37; PR #66. *duration_s*: Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P9; PR #162.
- **fields** `testprotocols.models:Zone.default_input`, `default_forward`, `default_output` and `ZonePolicy.action` — now `DefaultAction | str` (the member or its released word, stored as given); the defaults stay `"drop"`, `"drop"` and `"accept"`. A reader sees `DefaultAction | str`. Migration: compare with the members, or the words.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M88; PR #66.
- **fields** `testprotocols.models:SwitchAclRule.src_port` and `dst_port` — now `str | None`;
  the default stays the released `"any"`, and `None` passed explicitly reads as `"any"`. A
  reader sees `str | None`. Read a pair as: the typed form when filled, else the text, else
  (text `None`) `"any"`. Write: a caller building rules for `AccessLists.set_acl` (and the
  deprecated `SwitchAcl.set_acl`) fills both forms until removal, because a driver not yet
  updated reads only the text; a driver implementing the member reads the typed form when
  filled, else the text. A caller that fills only the typed form leaves the text at `"any"`,
  and a driver not yet updated acts on that: any port.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M82; PR #66.
- **fields** `testprotocols.models:FlowMatch.src_port` and `dst_port` — now `str | None`; the
  default stays the released `"any"`, and `None` passed explicitly reads as `"any"`. A reader
  sees `str | None`. Read a pair as: the typed form when filled, else the text, else (text
  `None`) `"any"`. Write: a caller building matches for `SiteToSiteVpn.set_vpn_exclusions` (and
  `SdwanPolicyManager.set_uplink_selection`, through `UplinkSelectionRule.match`) fills both
  forms until removal, because a driver not yet updated reads only the text; a driver
  implementing the member reads the typed form when filled, else the text. A caller that
  fills only the typed form leaves the text at `"any"`, and a driver not yet updated acts on
  that: any port.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M82; PR #66.
- **fields** `testprotocols.models:PortForwardRule.public_port` and `local_port` — now
  `str | None`, still required and in their released positions; `None` when the producer
  fills only `public_ports` / `local_ports`. A reader sees `str | None`. Each port is read
  on its own: its typed form when filled, else its own text parsed, else `ValueError`
  naming the record and field. Write: a caller building rules for
  `NatRules.set_port_forwarding_rules` or
  `set_one_to_many_rules` fills both forms until removal, because a driver not yet updated
  reads only the text; a driver implementing the member reads the typed form when filled,
  else the text.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M82; PR #66.
- **fields** `testprotocols.models:ShapingRule.match_type` and `value` — now
  `L7MatchType | None` and `str | None`, still required and in their released positions;
  `None` when the producer fills only `match`. A reader sees `… | None`. Read the match as:
  `match` when filled, else the pair, else `ValueError` naming the record and field; a pair
  with either member `None` counts as not filled. Write: a
  caller building rules for `TrafficShaping.set_shaping_rules` fills both forms until
  removal, because a driver not yet updated reads only the pair; a driver implementing the
  member reads `match` when filled, else the pair.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M82; PR #66.
- **fields** `testprotocols.models:L7Rule.match_type` and `value` — now `L7MatchType | None`
  and `str | None`, still required and in their released positions; `None` when the producer
  fills only `match`. A reader sees `… | None`. Read the match as: `match` when filled, else
  the pair, else `ValueError` naming the record and field; a pair with either member `None`
  counts as not filled. Write: a caller building rules for
  `L7Firewall.set_rules` fills both forms until removal, because a driver not yet updated
  reads only the pair; a driver implementing the member reads `match` when filled, else the
  pair.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M82; PR #66.
- **protocol members** `testprotocols.traffic_shaping:TrafficShaping.get_uplink_limits() -> dict[str, BandwidthLimit]`
  and `get_global_client_limit() -> BandwidthLimit` — new mandatory members, the
  record-returning names of the tuple readers. `get_uplink_limits` lists every uplink and reads
  enforced limits only; an uplink without a limit reads `BandwidthLimit(0, 0)` (unlimited), which
  is "no limit", never a measured or declared link, and a family whose uplink setting is only a
  declared capacity refuses it. Migration: implement them, and keep
  `get_uplink_bandwidth` / `get_global_client_bandwidth`, returning the limits' fields as the
  released tuples, until their removal.
  Design `docs/architecture/managed-router-protocol-design.md` M76;
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P1; PRs #66, #122.
- **protocol member** `testprotocols.device_lifecycle:DeviceLifecycle.factory_reset(method)` —
  the reset now erases the configuration and keeps the software images (released: the scope
  was unstated). This narrows what a driver may do, effective at once: a reset that also
  erases the images, or keeps any of the startup or running configuration, no longer
  conforms. The signature is unchanged, and `method` keeps its released meaning (the channel).
  Migration: a driver whose reset erases more, or keeps configuration, changes to the
  configuration erase.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M80; PR #66.
- **parameters** `testprotocols.traffic_shaping:TrafficShaping.set_uplink_bandwidth(down_kbps, up_kbps)`
  and `set_global_client_bandwidth(down_kbps, up_kbps)` — `0` now means no limit in that
  direction, as in `BandwidthLimit` (released: the meaning of `0` was unstated). This narrows
  what a driver may do, effective at once: a driver that writes a zero rate, which blocks that
  direction on some devices, no longer conforms. The signatures are unchanged. Migration: a
  driver removes the shaper or policer of a direction set to `0`.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M78; PR #66.
- **protocol member** `testprotocols.firewall_zones:FirewallZones.add_zone(name, *, default_input: DefaultAction, default_forward: DefaultAction, default_output: DefaultAction)`
  — new mandatory member: creates the zone with its three default actions and no interfaces
  or networks; membership is `add_zone_interface` / `add_zone_network`, masquerade and MSS
  clamping stay `set_zone_defaults`'. A family whose zones cannot hold a default-action value
  refuses it per value. Migration: implement it (raise `NotSupportedError` where the device
  has no zones), and keep `create_zone`, delegating to it, until its removal.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` §6 Method grain,
  M53; PR #66.
- **field** `testprotocols.models:ProcessInfo.cpu_time` — now `timedelta | None` (released:
  `timedelta`), still required and in its released position; `None` where the family prints no
  CPU time for the process, never `0` as a stand-in; `pid` stays `int`. A reader now sees
  `timedelta | None`. A type change of a released field with no deprecation period, under the
  no-period exception (`docs/architecture/precise-types-design.md`): a family that prints a
  process list without a CPU time could not return the list at all. Migration: readers check
  for `None`; a driver that fills the field keeps conforming.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P10; PR #112.
- **parameter** `testprotocols.spanning_tree:SpanningTree.set_mode(mode)` — accepts the new
  `StpMode.OFF` (spanning tree disabled), which disables spanning tree where the plane can;
  it is refused per value where the plane has no off form, and by a family whose `get_mode`
  cannot report `StpMode.OFF`. `get_mode` reads `StpMode.OFF` where the plane shows spanning
  tree off (released: `UNKNOWN`). Migration: refuse `StpMode.OFF` per value
  (`NotSupportedError`) until the driver supports it.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P6; PR #112.
- **protocol members** `testprotocols.switch_qos:SwitchQos.get_trust_mode`, `get_dscp_cos_map`
  — new mandatory members, the paired reads of `set_trust_mode` and `set_dscp_cos_map`:
  `get_trust_mode(port) -> QosTrustMode`, and `get_dscp_cos_map() -> dict[int, int]`, the
  whole table, one entry per DSCP value 0 to 63, defaults included. `set_dscp_cos_map`
  replaces: a DSCP value absent from the mapping returns to the device default, and a family
  whose unmapped value is not the device default says so with a `lossy:` line naming it. A
  later retype of the map changes both members together. Migration: implement both; the
  minimum conforming implementation, where the family publishes no such read, is a stub
  raising `NotSupportedError`.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P8; PR #112.
- **fields** `testprotocols.models:NtpSyncState.last_sync`, `WpsState.remaining_s`,
  `AutoPortMappingEntry.remaining_lease_s`, `AutoPortMappingEntry.lease_remaining_s` — three
  fields of records this release adds, changed on `main` before the release: `last_sync` and
  `remaining_s` are removed, and `remaining_lease_s` is renamed `lease_remaining_s`, the name
  `WanConnectionState` uses. No released version carries the earlier shape, so a consumer of
  a released version has nothing to do. Migration, only for a driver written against `main`
  since PR #101: build `NtpSyncState` and `WpsState` without the removed field, and fill
  `lease_remaining_s`. no proposal (the maintainer's decision before the release: no
  reference driver fills either removed field; `last_sync` is re-added as a defaulted field
  when a consumer needs it, `GAPS.md` 2026-12-04, and `remaining_s` is added when a family
  publishes it; the seconds left in a lease carry one name); PR #113. *Temporary row: the
  release PR removes it.*
- **protocol members** `testprotocols.devices.router:ManagedRouterDevice.probes`,
  `flow_export`, `port_link`, `control_plane`, `management_services`, `snmp_agent` and
  `testprotocols.wan_connection:WanConnection.get_wan_state`, `reset_session` and the base
  `WanSession` — members of two protocols this release adds, changed on `main` before the
  release: the managed router gains six core attributes (`ReachabilityProbe`, `FlowExport`,
  `PortLink`, `ControlPlaneProtection`, `ManagementServices`, `SnmpAgent`), and the two
  `WanConnection` members move, signatures unchanged, to the new base
  `testprotocols.wan_session:WanSession`, which `WanConnection` extends, so `WanConnection`
  still has them. No released version carries the earlier shape, so a consumer of a released
  version has nothing to do. Migration, only for a driver written against `main` since PR #66
  or #101: a `ManagedRouterDevice` driver adds the six attributes, each a capability that
  implements its members or refuses them with `NotSupportedError`; a `WanConnection` driver
  needs nothing, as it satisfies `WanSession` as it stands.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P12–P17, P20; PR #115.
  *Temporary row: the release PR removes it.*
- **protocol members** `testprotocols.nat_rules:NatRules.set_outbound_rules`, `get_outbound_rules`,
  `get_uplink_translation`, `set_uplink_translation` — new mandatory members: outbound source NAT,
  two pairs with one meaning each. For a device whose outbound source translation is a table of
  rules, the list is every outbound source-NAT rule the device holds, whoever made it, in evaluation
  order (the empty list: no rule translates outbound traffic), replaced whole: a held rule the list
  leaves out is removed. An `OutboundNatRule` is identified by its uplink (`None`: every uplink),
  its source and destination prefixes and its `unreported_matches`; it translates (ports always
  rewritten, the translated address a pool of one, `None` the uplink's own) or leaves the traffic
  untranslated (`leaves_untranslated`; an exemption held as a line of a translation rule's list
  reads as a rule of its own, and one with no later rule is refused per value, save one the device
  already holds so). Where one table also holds the rules of other members, the rules are written
  behind the source side of the 1:1 and 1:many mappings and ahead of every zone's masquerade rule.
  For a device whose outbound source translation is a setting of each uplink, one
  `UplinkTranslation` per uplink (every uplink the device holds listed with its
  `UplinkTranslationState`, a default the device holds included, `None` where the device does not
  publish it), set one uplink at a time, an uplink whose state is `OTHER`, `UNKNOWN` (a translation
  word the driver does not recognise) or `None` refused per value before any write. A device of the
  other kind refuses a pair whole with `NotSupportedError`. On a device where
  `FirewallZones.set_zone_defaults` also writes outbound translation, both members are sent, each of
  the two its own setting (`get_zone_defaults` reports the zone's *masquerade*, and
  `get_outbound_rules` leaves it out). `set_outbound_rules` never sets the NAT interface marks, and
  is not refused over them: a mark is a setting of its own (`set_nat_interface_marks`), and the
  device's reply decides. Migration: implement the pair that fits the device and the stub `raise
  NotSupportedError("outbound NAT rules")` in each member of the other, or the stub in all four;
  list every outbound rule, the name mark no longer limiting the list, pair by the key, read a rule
  without an uplink as `None` and an exemption as `leaves_untranslated=True`, or refuse them per
  value; set the marks with `set_nat_interface_marks` where the translation is to apply. Proposal
  `docs/proposals/2026-12-04-managed-router-scope.md` P1,
  `docs/proposals/2026-12-11-reversible-writes.md` P14,
  `docs/proposals/2026-12-18-own-state-per-object.md` P12,
  `docs/proposals/2026-12-24-driver-rules.md` P5; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P5; PRs #115, #124, #132, #141, #145. An
  exemption held alone: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P12; PR #162.
- **protocol member** `testprotocols.nat_rules:NatRules.get_translations` — new mandatory
  member: the active translations the device holds, dynamic and static, as `NatTranslation`
  records, `inside_address` always the inside host. Migration: implement it, or the stub
  `raise NotSupportedError("NAT translation read")`.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P2; PR #115.
- **protocol member** `testprotocols.ospf:Ospf.get_ospf_neighbors` — new mandatory member: the
  state of every OSPF neighbour as `OspfNeighborStatus` records, the state alone without a
  designated-router role, of the one process that `vrf` and `version` select (`version`
  required). Migration: implement it, or the stub `raise NotSupportedError("OSPF neighbour
  read")`. Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P3; Proposal
  `docs/proposals/2026-12-25-routing-processes.md` P3; PRs #115, #143.
- **protocol member** `testprotocols.network_probe:NetworkProbe.icmp_can_reach(size, source, vrf, dont_fragment)`
  — four defaulted keyword-only inputs: the IP packet length, header included; a source
  address the device holds; the routing instance, in the vocabulary of `RouteEntry.vrf`
  (`None` the driver's default instance, which has no other name; one the device does not hold
  raises `KeyError`);
  and don't-fragment. A released driver still passes `isinstance`, but a call passing a new
  keyword to it raises `TypeError`. Migration: add the four keywords, and raise
  `NotSupportedError` for a non-default value not implemented.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P5; PR #115.
- **protocol member** `testprotocols.static_routes:StaticRoutes.remove_static_route(vrf)` — a
  defaulted parameter `vrf: str | None = None` after `name`: a static route is identified
  within its routing instance, and the member removes only in that instance (`None` the driver's
  default instance; a `vrf` the device does not hold raises `KeyError`), leaving entries in other
  instances untouched; `vrf` is part of the entry's key in the key form, and the name form it also
  serves is deprecated (the
  `StaticRoutes.remove_static_route` and `StaticRoute` rows). `add_static_route` updates in
  place only an entry of that key in `route.vrf`. A caller of the released form is unaffected and
  removes from the default instance. A released driver still passes `isinstance`, but a call
  passing `vrf` to it raises `TypeError`. Migration: add the parameter, and raise
  `NotSupportedError` for a non-`None` value not implemented.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P7, `docs/proposals/2026-12-11-reversible-writes.md` P2; PRs #115, #124.
- **protocol member** `testprotocols.gateway_redundancy:GatewayRedundancy.get_group_status(group_id, interface)` —
  new mandatory member: the observed state of one redundancy group as a
  `RedundancyGroupStatus`, keyed as `get_group` by the full key `(interface, group_id)`, both
  required (`interface` `None` for a group that holds no interface; `KeyError` if absent): this
  member's `RedundancyState` and the interface address of the member active now. A group held
  switched off is not absent: its state is read, `INIT` where the device reports it neither
  active nor standby or lists no such running group; `KeyError` only for a group the device does
  not hold. No member forces a failover; a test uses the writes of the contract, and which of
  them makes a family's device fail over is that family's behaviour. Migration: implement it, or
  the stub `raise NotSupportedError("redundancy group status")`.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P8;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7;
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P8; PRs #115, #122, #132.
- **protocol member** `testprotocols.traffic_shaping:TrafficShaping.get_class_counters` — new
  mandatory member: per shaping class and direction on an uplink, the matched and dropped
  packets and bytes as `ClassCounters` records, `None` for a counter the family does not
  publish; a family that counts per queue names the shared queue in `queue`. Migration: implement it, or the stub
  `raise NotSupportedError("per-class counters")`.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P9; PR #115.
- **protocol members** `testprotocols.traffic_shaping:TrafficShaping.set_uplink_declared_capacity`,
  `get_uplink_declared_capacities` — new mandatory members: the capacity the operator declared
  for an uplink, per direction, as an `UplinkCapacity` (the figure the device schedules or
  steers against), `set_uplink_declared_capacity(uplink, capacity: UplinkCapacity)`; the read
  returns `dict[str, DeclaredCapacity]`, each record the `capacity` with its `enforcement` tag
  (`CapacityEnforcement`: whether the device also caps the uplink's traffic to it, the
  family's documented behaviour per uplink, `UNSTATED` where no source states it), and
  `set(get())` writes `capacity`. A setting that is a declaration stays on this pair whether
  or not the device also enforces it, and a write to an uplink the read tags `ENFORCED` also
  caps its traffic. `None` in a direction, in the write and in the read: the operator declared
  nothing for it; a record with both directions `None` removes the declaration and leaves the
  link in the family's automatic mode; the read lists every uplink, a link the device measures
  itself reading both directions `None`. A record with one direction `None` is refused per
  value until a device shows the family accepts it. A value given is positive: zero or a
  negative value is a caller error (`ValueError`), raised before any device I/O. An `uplink` the
  device does not hold raises `KeyError`, from the driver's own read before any write.
  Migration: a driver whose setting is a declared capacity implements the pair on it, with the
  tag its family's source supports; every other driver adds the stub
  `raise NotSupportedError("declared uplink capacity")` in each.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P1;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P12; PR #122.
- **protocol members** `testprotocols.traffic_shaping:TrafficShaping.set_uplink_bandwidth`,
  `get_uplink_limits`, `get_uplink_bandwidth` — the limit pair is enforced limits only. Old
  shape: `set_uplink_bandwidth` writes "a limit" that a declaring family filled with its
  declared capacity. New shape: the limit pair is enforced limits only, the capacity pair
  carries the declaration; a family whose uplink setting is only a declared capacity refuses
  both members whole (`NotSupportedError`), a family that enforces a limit in one direction
  only refuses per value a non-zero limit in the other (`0` stays "no limit in that
  direction"), and `get_uplink_bandwidth` follows `get_uplink_limits`. The signatures are
  unchanged, so the narrowing is effective at once. Migration: a driver whose setting is a
  declared capacity implements `set_uplink_declared_capacity` /
  `get_uplink_declared_capacities` on it and raises `NotSupportedError` from the limit pair;
  every other driver adds the stub. A test that used the limit pair for a declaring family
  moves to the capacity pair.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P1; PR #122.
- **enum** `testprotocols.models:UplinkState` — the state says only whether the uplink is
  usable, and three released members narrow, effective at once: `UP` is "it can forward, whether
  or not it carries traffic now"; `DEGRADED` is "it forwards but is impaired", and nothing else;
  `UNKNOWN` is "the driver cannot say whether the uplink is usable", because the product says it
  cannot determine it or printed a word the driver does not map. Old shape: `UP` and `DEGRADED`
  each held several meanings, `STANDBY` a role, an unmapped word raised and failed the list; new
  shape: usability only, the role in `UplinkStatus.carrying_traffic`, the basis in
  `UplinkStatus.state_basis`. `LinkStatus.state` and `LinkHealthReport.state` read the narrowed
  meanings too. Migration: a driver maps a coming-up word to `CONNECTING` and an unmapped word to
  `UNKNOWN`, fills `state_basis`, and fills `carrying_traffic` where the family publishes a role.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P2; PR #122.
- **protocol member** `testprotocols.router:Router.get_link_health(uplink, *, wan_label)` —
  the parameter is renamed `uplink`, by deprecation, and takes the uplink name: the period
  signature is `get_link_health(self, uplink: str | None = None, *, wan_label: str | None =
  None)`. The released keyword `wan_label` keeps working for the period: a driver reads
  whichever of the two is given, raises `ValueError` when both or neither is given, and warns
  (`DeprecationWarning`, `stacklevel=2` from the member, so the warning names the caller's line)
  when `wan_label` is used; nothing in `testprotocols` warns. A positional caller is unaffected.
  Migration: every `Router` implementer adds the keyword-only `wan_label` beside the renamed
  `uplink` and implements the period behaviour; at removal `uplink` becomes required and
  `wan_label` goes.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P3; PR #122.
- **protocol members** `testprotocols.wan_uplinks:WanUplinks.get_uplinks`, `get_uplink` and every
  member that takes or returns an uplink — one uplink name, effective at once: the name
  `get_uplinks()` reports for the uplink, the device's own key for the uplink, which is the
  interface's name where the interface carries one uplink and the uplink's own key where it carries
  several (the rule in the `testprotocols.wan_uplinks` module docstring, cited by each member).
  Bound: `TrafficShaping.set_uplink_bandwidth`, `get_uplink_limits`, `get_uplink_bandwidth`,
  `get_class_counters`, `set_uplink_declared_capacity`, `get_uplink_declared_capacities`;
  `SiteToSiteVpn.get_vpn_path_metrics` (its keys and `PathMetrics.link_name`) and
  `get_vpn_session_metrics` (`VpnSessionMetrics.uplink`); `VpnPeerStatus.uplink`;
  `UplinkSelectionRule.preferred_uplink`, `UplinkSelectionSettings.default_uplink`,
  `SdwanPolicyManager.get_default_uplink`, `set_default_uplink`; `NatRules.get_uplink_translation`,
  `set_uplink_translation` (`UplinkTranslation.uplink`), `OutboundNatRule.uplink`, and the `uplink`
  of `PortForwardRule`, `OneToOneNatRule` and `OneToManyNatRule`; `Router.get_wan_path_metrics`
  (its keys, which were "WAN interface names") and `Router.get_link_health` (its `uplink`).
  `get_class_counters`, the NAT uplink-translation pair, `OutboundNatRule` and the
  declared-capacity pair are new in this release and carry the rule from their first release. Old
  shape: "the uplink" undefined, each member keyed as the family's data is keyed (a link label, an
  object id, a transport label several interfaces share); new shape: one key, the status read's
  name, a label readable as `UplinkStatus.transport`. Where the translation is not one-to-one, a
  write is refused per value (`NotSupportedError` naming the uplink and the label) and a read fails
  with the no-acknowledgement error naming the label ("Ambiguous object"). On `TrafficShaping`, an
  uplink the device does not hold raises `KeyError`: from the driver's own read before any write on
  `set_uplink_bandwidth` and `set_uplink_declared_capacity`, and on `get_class_counters` (released
  `set_uplink_bandwidth`: the case unstated). The signatures are unchanged. Migration: a driver
  translates each label-keyed member through its uplink list, refuses a value it cannot translate
  one-to-one, and raises `KeyError` for an uplink the device does not hold on the three
  `TrafficShaping` members. Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P3;
  Proposal `docs/proposals/2026-12-15-wan-mode-split.md` P5; PRs #122, #142.
- **fields** `testprotocols.models.sdwan_appliance:UplinkSelectionSettings.load_balancing_enabled`,
  `active_active_vpn` — now `bool | None` (released: `bool`), still required and in their
  released positions. `load_balancing_enabled` has one definition: default-routed internet
  traffic is shared across more than one uplink; a quantity of the overlay alone (a multipath
  limit) is not reported here. `active_active_vpn` is the setting `set_active_active_vpn`
  writes, never a constant. A type change of released fields with no deprecation period, under
  the no-period exception (`docs/architecture/precise-types-design.md`): a reviewed family
  reports no value for each, and a twin field would leave the released `bool` required and
  still unfillable. Migration: a driver fills `None` where the family has no such setting.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P4; PR #122.
- **protocol member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_default_uplink(uplink: str | None)`
  — the parameter widens to `str | None` (released: `str`), effective at once:
  `set_default_uplink(None)` removes the primary; a family that always holds one refuses `None`
  per value. The first step of "widen, then narrow" for a value going in; nothing narrows
  later. Migration: a driver accepts `None` or refuses it per value.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P4; PR #122.
- **protocol members** `testprotocols.switch_qos:SwitchQos.set_rules(rules, ports)`,
  `get_rule_ports` — the rules' scope is a request parameter, with its paired read.
  `set_rules(rules, ports: PortScope | list[str] | None = None)` replaces the rule list and the
  scope together: `PortScope.ALL` is every port of this switch, a port list the ports named and
  no other; a port the switch does not have is a `KeyError`, before any write; an empty port
  list with a non-empty rule list holds the rules bound to no port, and a family that cannot
  hold rules so refuses it per value (`NotSupportedError`), before any write; `set_rules([], ...)`
  is accepted with any scope, which is not held: `get_rule_ports` then reads `[]` whatever scope
  was passed, the one stated exception to "Reads back". `get_rule_ports() -> PortScope |
  list[str]` returns the scope, `[]` when the rules are bound to no port, whether or not rules
  are held, and `set_rules(get_rules(), get_rule_ports())` always sends a call the member
  accepts.
  Old shape: the rules applied where the family's convention put them (switch-wide, on every
  switch of a shared network object, on the ports trusting DSCP, or nowhere until a binding
  named them), and `get_rules` read them back on all four; new shape: the caller names the scope
  and the read shows it. During the period a call without `ports` is accepted: the driver warns
  (`DeprecationWarning`, `stacklevel=2` from the member, so the warning names the caller's line)
  and acts as `PortScope.ALL`; nothing in `testprotocols` warns. A family that attaches the
  rules switch-wide only refuses a port list per value; a family whose rules live in a shared
  object follows "Shared-object scope": it accepts `PortScope.ALL`, states the network-wide
  reach in a `lossy:` line and refuses per value a port list it cannot narrow; where the family
  documents an atomic replace of the rules and the scope (one commit of a candidate
  configuration; a configuration session), the driver uses it, and only a window it cannot avoid
  is a `lossy:` line citing its source. The released failure-outcome sentence stays and covers
  the scope. Migration: every switch driver adds the parameter, with the period's handling of a
  call without it, and the read; the stub refuses a port list per value and raises
  `NotSupportedError` from `get_rule_ports`. A driver whose rules mark nothing until a binding
  names them binds the rules or refuses the member; a family that can hold rules bound to no
  port accepts the empty port list with rules, and the other refuses it per value.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P5; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P13; PRs #122, #132.
- **protocol member** `testprotocols.switch_qos:SwitchQos.set_trust_mode` — sets the port's
  trust mode only, effective at once: the rules' attachment does not follow it. Old shape: where
  a driver tied the rules to the trust mode, the trust write also attached or detached the rules
  on the port, a second effect `get_trust_mode` did not show; new shape: trust only, the rules'
  ports set by `set_rules` and read by `get_rule_ports`. The signature is unchanged. Migration:
  the trust-coupled drivers stop tying the rules to the trust mode.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P5; PR #122.
- **protocol member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_peers` — every
  tunnel the device holds, one record per session, whatever the far end is, effective at once.
  `VpnPeerStatus.kind` says what the far end is and which namespace `name` is in: on a
  `VpnPeerKind.SITE` record `name` is the name `VpnHub.name` takes for the same site, one
  namespace per family; a `GATEWAY` record names an endpoint that is not a site of the overlay
  by the device's own name; a tunnel whose far end the driver cannot place reads `UNKNOWN`,
  never left out ("Ambiguous object"). The record's key is the device's own key for the
  session, complete: `(kind, name, uplink, remote_device, remote_transport,
  tunnel_address)` is unique; nothing folded, nothing repeated. A driver refuses the read
  (`NotSupportedError`) where it cannot name a peer at all; where it cannot state the key, the read
  fails with the no-acknowledgement error, naming the peer ("Ambiguous object"): on a unit holding
  an IPv4 and an IPv6 session to one peer over one uplink where the device's tunnel identifier does
  not include the address family and the two do not differ in the tunnel address. A family that
  cannot name the remote transport of its sessions reports one record per `(name, uplink,
  tunnel_address)` with the state the device itself prints for those, or refuses the read where the
  device prints only per-session states; a driver never derives that state from the states of the
  sessions, and disagreeing sessions are never reported as `VpnPeerState.UNKNOWN`. Old shape: "the
  peer's testbed-level site name", unbound to the hub's name, with multiplicity unstated; new shape:
  the hub's name on a site record, one record per session keyed `(kind, name, uplink, remote_device,
  remote_transport, tunnel_address)`. The signature is unchanged. Migration: a driver maps its peer
  identifier to the name its hub write takes on a site record, reports a tunnel to an endpoint
  outside the overlay with kind `GATEWAY` and one it cannot place with kind `UNKNOWN`; it reports
  one record per session, filling `remote_device` and `remote_transport` where its key has those
  parts.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P6;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P1; PR #122.
  *tunnel_address*: Proposal `docs/proposals/2027-01-02-router-settings.md` P5; PR #164.
- **protocol members** `testprotocols.appliance_vlans:ApplianceVlans.set_vlan`,
  `testprotocols.gateway_redundancy:GatewayRedundancy.set_group`,
  `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp`,
  `testprotocols.link_aggregation:LinkAggregation.set_group`,
  `testprotocols.routed_interfaces:RoutedInterfaces.set_interface`,
  `testprotocols.switch_ports:SwitchPorts.set_port` — brought under "Read and write reach"
  (`docs/archetypes/README.md`), effective at once, each with its paired read (`get_vlan`,
  `get_group`, `get_interface_dhcp`, `list_groups`, `get_interface`, `get_port`). Old shape:
  "Create or replace" the object, which permitted a recreate that resets what the record does
  not hold; new shape: "Create the object, or update in place the parameters the record
  holds"; every other parameter keeps its value; a family that can only recreate carries the
  other values across or refuses. The signatures are unchanged. Migration: a driver updates in
  place, carries unreported values across or refuses per value, and manages objects whoever
  created them; it states in a `lossy:` line which settings it knows it does not report.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P7,
  `docs/proposals/2026-12-24-driver-rules.md` P4; PRs #122, #141.
- **protocol members** `testprotocols.port_security:PortSecurity.set_access_policy`,
  `testprotocols.storm_control:StormControl.set_config`,
  `testprotocols.spanning_tree:SpanningTree.set_port_config` — brought under "Read and write
  reach" (`docs/archetypes/README.md`), effective at once, each with its paired read
  (`get_access_policy`, `get_config`, `get_port_config`). Old shape: "Apply" the record, silent
  on the parameters it does not hold; new shape: the "Apply" line gains "Create the object, or
  update in place the parameters the record holds"; every other parameter keeps its value; a
  family that can only recreate carries the other values across or refuses. Breaking for a
  driver that resets the parameters the record does not hold. The signatures are unchanged.
  Migration: a driver updates in place, carries unreported values across or refuses per value,
  and manages objects whoever created them; it states in a `lossy:` line which settings it
  knows it does not report. Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P7,
  `docs/proposals/2026-12-24-driver-rules.md` P4; PRs #122, #141.
- **protocol members** `testprotocols.bgp:Bgp.set_bgp_config`,
  `testprotocols.ospf:Ospf.set_ospf_config`,
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config` — brought under "Read and
  write reach" (`docs/archetypes/README.md`), effective at once, each with its paired read
  (`get_bgp_config`, `get_ospf_config`, `get_vpn_config`). Old shape: a configuration replaced
  whole ("read and replaced whole" in `BgpConfig`, `SiteToSiteVpnConfig` and the
  `site_to_site_vpn` module, "replaces the previous state whole", "whole-replace" in the `bgp`
  module), which permitted resetting a neighbour's, area's or hub's unreported parameters and
  removing objects the read leaves out; new shape: the reported fields are written; an object
  in the record is created or updated in place, one absent is removed only if the read reports
  it; unreported parameters keep their values. The signatures are unchanged. Migration: a
  driver updates in place, carries unreported values across or refuses per value, and manages
  objects whoever created them; it states in a `lossy:` line which settings it knows it does
  not report. Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P7,
  `docs/proposals/2026-12-24-driver-rules.md` P4; PRs #122, #141.
- **protocol members** `testprotocols.l3_firewall:L3Firewall.set_outbound_rules`,
  `set_inbound_rules`, `set_vpn_rules`, `testprotocols.l7_firewall:L7Firewall.set_rules`,
  `testprotocols.nat_rules:NatRules.set_one_to_one_rules`, `set_one_to_many_rules`,
  `set_port_forwarding_rules` (released on `ApplianceNat`),
  `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_uplink_selection`,
  `testprotocols.content_filtering:ContentFiltering.set_blocked_categories`, `set_url_rules`,
  `testprotocols.ntp_config:NtpConfig.set_ntp_servers` — brought under "Read and write reach"
  (`docs/archetypes/README.md`), effective at once, each with its `get_` read. Old shape: a list
  replaced whole ("wholesale" in the outbound and inbound L3 writes), which permitted removing
  entries the read does not report (a category outside `ContentCategory`, a rule with a
  condition the record cannot state); new shape: the write replaces and removes what its read
  reports, a reported entry the list leaves out whole; where the read raises over an entry, a
  non-empty list raises the same error and the empty list is sent and removes it; an entry of
  another function of the same device list, and one the driver's docstring leaves out by design,
  is left as held. The signatures are unchanged. Migration: a driver updates in place, carries
  unreported values across or refuses per value, and manages objects whoever created them; it
  states in a `lossy:` line which settings it knows it does not report. Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P7,
  `docs/proposals/2026-12-24-driver-rules.md` P3, P4; PRs #122, #141.
- **protocol member** `testprotocols.syslog_config:SyslogConfig.set_syslog_servers` — brought
  under "Read and write reach" (`docs/archetypes/README.md`), effective at once, with its
  paired read `get_syslog_servers`. Old shape: released "replace the list", and the sentence
  this release added (PR #113) that the write "also removes a held destination that receives
  no messages (the one `get_syslog_servers` does not report)"; new shape: the write replaces
  and removes what its read reports, a reported entry the list leaves out whole; where the
  read raises over an entry, a non-empty list raises the same error and the empty list is sent; an
  entry the driver's docstring leaves out by design is left as held. The added sentence is
  withdrawn;
  the member is released, the sentence is not. The signature is unchanged. Migration: a driver
  updates in place, carries unreported values across or refuses per value, and manages objects
  whoever created them; it states in a `lossy:` line which settings it knows it does not report.
  Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P7,
  `docs/proposals/2026-12-18-own-state-per-object.md` P15,
  `docs/proposals/2026-12-24-driver-rules.md` P3; PRs #122, #132, #141.
- **capability protocol and model** `testprotocols.static_routes:StaticRoutes`,
  `testprotocols.models:StaticRoute` — "the static routes the device holds": every static
  route the record describes is listed and managed, whoever created it ("Read and write
  reach", `docs/archetypes/README.md`), effective at once. Old shape: "testbed-managed static
  routes", "A testbed-owned static route" (ownership by creator); new shape: the routes the
  device holds, whoever created them. Breaking for a driver that lists or removes only its own
  routes. The signatures and fields are unchanged by this change; the record and the removal
  change in this release with one record per next hop (their own rows). Migration: a driver
  updates in place, carries unreported values across or refuses per value, and manages objects
  whoever created them; it states in a `lossy:` line which settings it knows it does not
  report. Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P7,
  `docs/proposals/2026-12-11-reversible-writes.md` P2,
  `docs/proposals/2026-12-24-driver-rules.md` P4; PRs #122, #124, #141.
- **enum and model** `testprotocols.models:BgpSessionState`, `BgpPeerStatus` — `UNKNOWN`
  narrows to the cannot-tell member, effective at once: the driver cannot tell which FSM state
  applies, because the device printed a word the driver's mapping does not hold, or a word for
  which the family documents no FSM state (a session being cleared or removed), or says it
  cannot tell. A word the family prints that names no FSM state maps to the FSM state the
  family documents the session to be in: an administratively stopped session is `IDLE`
  (RFC 4271 has no administrative state), and the new `BgpPeerStatus.admin_stopped` says whether
  the family reports the stop, filled from the device's operational report for the session and
  never from a configured setting or the FSM state. No member is added or removed: the enum holds
  the states, not their causes. Old shape: `UNKNOWN` held unmapped words and non-FSM states, and
  the administrative stop was `IDLE` or `UNKNOWN` by family; new shape: a non-FSM word maps to its
  documented FSM state, `UNKNOWN` is cannot-tell only, and the stop is `admin_stopped`. The
  released fields are unchanged. Migration: a driver maps an administrative word to `IDLE` and
  fills `admin_stopped` where its family's operational report for the session publishes it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P8;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P13;
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P6; PRs #122, #132.
- **enum** `testprotocols.models:RouteOrigin` — a member for every origin a reviewed family
  prints, effective at once: eleven are added (`EIGRP`, `KERNEL`, `SUBSCRIBER`, `DHCP`, `PPP`,
  `VPN`, `CELLULAR`, and `OMP`, `NHRP`, `ODR`, `LISP` by addendum P9; see *Added*), each named for the protocol or the route kind, never for a
  vendor's word, and `UNKNOWN` narrows to "the origin is not known": the producer does not
  classify the route, or the driver does not recognise the printed word. Old shape: a printed
  origin with no member read `UNKNOWN`, released as "the back-compat default for callers that
  do not classify the route"; new shape: each printed origin has a member, and `UNKNOWN` is
  "not known" only; a word the driver's family documents and the enum does not yet name reads
  `UNKNOWN` only until its member lands, listed with the driver as a check.
  `RouteEntry.origin` keeps its default `UNKNOWN`. Migration: a driver maps the origins its
  family prints.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P9;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P9; PR #122.
- **protocol member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_session_metrics` —
  new member, declared on every implementer and optional (a family without an admitted figure
  refuses it, `NotSupportedError`, citing the source of the absence),
  `get_vpn_session_metrics(timespan_s: int) -> list[VpnSessionMetrics]`: overlay path quality
  at the family's grain, on the peer record's key but *tunnel_address*, `(kind, name, uplink,
  remote_device, remote_transport)`, each part the figures are not attributed to `None`, "not
  resolved" (a figure per local uplink: `kind` and `name` `None`; per tunnel on a family whose
  metrics name no local uplink: `uplink` `None`; per pair of local uplink and remote site: the
  remote parts `None`). One grain per family, the key unique in the list; a family that publishes
  several grains reports the one whose resolved parts include the others', or refuses the member
  naming the grains ("Nothing picked"). The read joins `get_vpn_peers` by the join the
  `site_to_site_vpn` module docstring states. A figure is admitted where its recorded source
  names its statistic ("Named statistic") and the side that measures it, else it is `None`; a
  driver never computes one from others. No `peer` filter: the caller selects by any key part.
  `[]` means nothing had a measurement in the window; a family that publishes an overlay
  figure at any of these grains implements the member, one that publishes none refuses it.
  Migration: every `SiteToSiteVpn` implementer adds the member, or the stub
  `raise NotSupportedError("VPN session metrics")`; a driver that builds the record fills
  `kind` and states every field (C5), and `name` widens to `str | None`.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P11;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P2; PR #122.
- **protocol member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_path_metrics` —
  deprecated, and for the period implemented only where the device itself publishes a figure
  per local uplink, effective at once. Old shape: per local uplink, "aggregated over every
  overlay peer, or over the single peer named by *peer*", a windowed aggregate a driver could
  make; new shape: the device's own per-uplink figure; *peer* refused per value
  (`NotSupportedError`) where that figure is not a figure for the named peer; a current value
  rather than a figure over `timespan_s` stated in the driver's `lossy:` line, or the read
  refused. The signature is unchanged. Migration: a driver that combines sessions refuses it at
  once (`NotSupportedError`).
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P11; PR #122.
- **protocol member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config` — the
  subnet list states the advertisement of local subnets, effective at once: a driver reports
  every local subnet it can advertise, refuses an omitted reported subnet and an unreported
  requested one, applies the prefix-list sentences and, on a router family, the BGP sentence.
  Old shape: an omitted subnet's fate was the driver's, and some drivers reported their prefix
  list's entries; new shape: every local subnet the family can advertise is reported with its
  flag, the write sets the flags and never creates or removes a subnet, an omission or an
  unreported subnet is refused per value (`NotSupportedError`) before any write, and on a
  prefix-list family the flag is the list's evaluation of the exact prefix. The signature is
  unchanged. Migration: report the local subnets with their flags, refuse the two cases per
  value, and write a flag by the one admitting entry for the exact prefix on a prefix-list
  family; where that list is the one `BgpConfig.advertised_networks` writes, send the flag
  change all the same and state the shared place. Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P3,
  `docs/proposals/2026-12-24-driver-rules.md` P5; PRs #122, #141.
- **protocol members** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions`,
  `get_vpn_exclusions` — retyped by the ladder's two forms: `set_vpn_exclusions(rules:
  Sequence[FlowMatch | VpnExclusion])` and `get_vpn_exclusions(form: Literal["legacy", "current"] =
  "legacy")`, declared by two overloads, the legacy one (`form: Literal["legacy"] = "legacy"`,
  returning `list[FlowMatch]`) marked `deprecated(..., category=None)`, the current one (`form:
  Literal["current"]`) returning `list[VpnExclusion]`. Every implementer accepts `VpnExclusion`
  entries and adds the `form` parameter, declaring both overloads and marking its own legacy
  overload with the same marker (a single legacy signature does not satisfy the protocol). Each
  exclusion states its exit: an uplink name, an `UplinkClass` or `ExclusionExit.DEVICE_CHOICE`; a
  family refuses per value each form it does not hold, and a request holding two entries of one key
  (`(match, unreported_matches)`) is a caller error (`ValueError`); a write that
  would replace an exclusion whose exit the record does not state raises the no-acknowledgement
  error the read raises over it; a `FlowMatch` entry,
  the exclusion with that match and no further condition, keeps that exclusion's exit where the
  device holds it, and one it does not hold is created with the device's own selection where the
  family can leave the exit to it, else refused per value. The current-form read raises on an exit
  the driver cannot state ("Ambiguous object"). Old shape: the exit was the driver's pick; new
  shape: each exclusion names its exit, names its class of uplinks, or asks for the device's choice.
  The list is in evaluation order, and a reorder is sent; a family that does not evaluate its
  exclusions in list order refuses two overlapping ones with different exits. A condition the match
  does not state is named in `VpnExclusion.unreported_matches`; the legacy form raises over such an
  exclusion. Migration: implement both forms; report the conditions, and a LAN interface only where
  others are left out; send a reorder, or refuse the overlap where the family has no list order; a
  driver not yet updated returns the legacy form and refuses `"current"` per value
  (`NotSupportedError`, naming the migration: implement the current form). Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P4,
  `docs/proposals/2026-12-24-driver-rules.md` P7; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P4; PRs #122, #141, #145.
- **protocol members** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_uplink_selection`,
  `set_uplink_selection` — on the families whose exclusions are rules of the steering list,
  the driver leaves out the marked exclusions and adds the refusal. Migration: apply the
  exclusion members' mark in both members.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P4; PR #122.
- **model and protocol members** `testprotocols.models.sdwan_appliance:UplinkState`,
  `UplinkStatus`, `testprotocols.wan_uplinks:WanUplinks.get_uplinks`, `get_uplink`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_default_uplink`,
  `set_default_uplink` — the uplink reads come under "Ambiguous object" and the undesignated
  default gets its write, effective at once: a driver reads disagreeing indicators as
  `UNKNOWN`, reports an uplink whose state is ambiguous instead of failing the read, raises
  naming an uplink ambiguous in another field, never leaves an ambiguous uplink out, and
  implements `set_default_uplink(None)` as a no-op where its family holds no designation.
  The signatures are unchanged. Migration: map disagreeing indicators to `UNKNOWN` with the
  basis they share, raise the no-acknowledgement error naming the uplink by the device's own
  identifier for any other ambiguity, and on a family without a designation read `""`, accept `None` and
  refuse a name per value.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P5; PR #122.
- **protocol member** `testprotocols.router:Router.get_active_wan_interface` — deprecated, with
  its period behaviour on every family, effective at once: one uplink carrying traffic, its
  name; none, `None`; several, `NotSupportedError` naming them; never a pick by position or
  table order ("Nothing picked"). "Carrying traffic" is the role the family reports
  (`UplinkStatus.carrying_traffic`), never inferred from an operational or health state; a
  family that publishes no role refuses the member; `flow_dst` is answered only where the
  device itself reports the path for a destination, and refused per value otherwise. On the
  Linux SD-WAN router twin the driver applies it from the role its own source reports, which
  it states, and refuses where it has none. The signature is unchanged. Migration: drop the
  pick by position, table order or operational state; raise `NotSupportedError` naming the
  carrying uplinks where there are several.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P6; PR #122.
- **protocol member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.remove_policy` —
  deprecated, with its period sentence, effective at once: it removes the SD-WAN policy object
  of the kind `apply_policy` writes whose name is *name*, where exactly one is held, and refuses
  per value (`NotSupportedError`, naming *name*), nothing sent, where none of that kind or
  several answer; who created the object plays no part; on a family whose policy object is a
  kind another member of this capability writes (an uplink-selection rule, an SLA policy) the
  member is refused whole. The signature is unchanged. Migration: name the object kind
  `apply_policy` writes in the driver's docstring, per family, with its source, and apply the
  period sentence.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P8; PR #122.
- **protocol members** `testprotocols.wan_link_admin:WanLinkAdmin.bring_wan_down(uplink, *, label)`,
  `bring_wan_up(uplink, *, label)` — the parameter is renamed `uplink`, by deprecation, and
  takes the uplink name (the name `get_uplinks()` reports on a WAN edge that composes
  `WanUplinks`; a key of `Router.get_wan_interface_status()` on the Linux twin; the
  connection's name, `WanConnectionConfig.name`, on a gateway): the period signature is
  `bring_wan_down(self, uplink: str | None = None, *, label: str | None = None)`, and the same
  for `bring_wan_up`. The released keyword `label` keeps working for the period: a driver reads
  whichever of the two is given, raises `ValueError` when both or neither is given, and warns
  (`DeprecationWarning`, attributed to the caller's line) when `label` is used; nothing in
  `testprotocols` warns. A positional caller is unaffected. Migration: every `WanLinkAdmin`
  implementer adds the keyword-only `label` beside the renamed `uplink` and implements the
  period behaviour; at removal `uplink` becomes required and `label` goes.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P8; PR #122.
- **protocol members** `testprotocols.gateway_redundancy:GatewayRedundancy.get_group(interface)`,
  `set_group` — re-keyed by `(interface, group_id)`, and by `kind` and `family` too (the
  `RedundancyGroup.kind` row): a group id is scoped to its interface, so
  the same id on another interface is another group. `get_group` gains the trailing parameter
  `interface: str | None = ...`; `None` states "the group holds no interface" (a pair of
  appliances), never "omitted". During the period *interface* may be omitted: the protocol
  declares the default `...` and holds no sentinel object, and each implementer detects the
  omission with a private sentinel default of its own; omitted, the member is the released form,
  selecting by the other parts of the key (*Deprecated*, `get_group` without `kind`), returns the
  one group that holds the id, raises `KeyError` where none
  does and refuses per value (`NotSupportedError`, naming the interfaces) where groups on two
  interfaces do, and the driver warns (`DeprecationWarning`, attributed to the caller's line);
  nothing in
  `testprotocols` warns. `set_group(group)` writes the group of that key and leaves a group of that
  id on another interface alone, effective at once.
  Migration: every implementer of `get_group` adds the parameter and implements the period
  behaviour; `set_group` matches by the full key.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **protocol member** `testprotocols.link_aggregation:LinkAggregation.remove_group(name, *, group_id)`,
  `LinkAggregation.set_group`, `testprotocols.models:LinkAggregationGroup.group_id` — the
  aggregation group is keyed by the device's own identifier, `group_id`, which the read fills
  on every record. The period signature is `remove_group(self, name: str | None = None, *,
  group_id: str | None = None)`: of the released positional `name` and the keyword
  `group_id` exactly one is given (`ValueError` otherwise), and the driver warns
  (`DeprecationWarning`, attributed to the caller's line) when `name` is used; nothing in
  `testprotocols` warns. A given `group_id` selects the group on `set_group`; `group_id`
  `None` is the released form, `name` selecting. Every `LinkAggregation` implementer fills
  `group_id` and states its reading of `name` (the family's group identifier, or the group's
  description where its released driver selected by description), with its source, and a driver
  never chooses a number. During the period, where `name` is the family's identifier of the
  group, its key, the call removes every group held under it (the removal by key,
  `docs/archetypes/README.md`); where `name` is the description or other text that is not the
  key and two or more groups answer it, the call is refused per value, naming the groups,
  nothing removed ("Nothing picked"); the released member, "Remove the group *name*", left the
  case unstated. At removal the member is `remove_group(*, group_id: str)`, so the released
  first position never changes its meaning. Migration: add the keyword `group_id`, fill the
  field, state the reading of `name` and implement the period behaviour, removing every group
  held under a `name` that is the key and refusing a description two groups answer.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **protocol members** `testprotocols.sip_server:SipServer.remove_registration`,
  `remove_endpoint` — a user account and a device registration are removed by two members.
  `remove_registration(aor)` is a new mandatory member: it removes every contact registered for
  the address of record *aor* (written `user@domain`, without the `sip:` scheme, the domain as
  `aor_domain` gives it), the account left in place, and raises `KeyError` where none
  answers; a family that holds no administrative removal of an inbound registration refuses it
  (`NotSupportedError`, citing its source): implemented on the proxy/registrar family, refused
  with its source on the PBX family, the confirming read `get_online_users` on both.
  `remove_endpoint(endpoint)` removes the user account *endpoint* (`KeyError` where none
  answers); during the period it keeps its released reading, a user or a device: where only a
  registration answers it removes the registration and the driver warns (`DeprecationWarning`,
  attributed to the caller's line), on a family that refuses `remove_registration` it is
  refused per value instead, and where both a user and a registration answer it is refused per
  value, naming both. The signature of `remove_endpoint` is unchanged. Migration: every
  `SipServer` implementer adds `remove_registration`, or the stub
  `raise NotSupportedError("registration removal")` with its source, and implements the period
  behaviour of `remove_endpoint`.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **protocol member** `testprotocols.ip_routing:IpRouting.delete_route` — keeps its key,
  *destination*, and comes under the removal by key (`docs/archetypes/README.md`), effective at
  once: `KeyError` where the host holds no static route to *destination*; where the host holds
  two or more, the call is sent and removes every route held under the key, so one call can
  remove several routes. Old shape: "the static route to *destination*", the case of two routes
  to one destination unstated, a driver removing one or both. The signature is unchanged.
  Migration: remove every static route the host holds to *destination*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **protocol members** `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_uplink_selection`,
  `testprotocols.switch_qos:SwitchQos.set_rules`,
  `testprotocols.nat_rules:NatRules.set_one_to_one_rules`, `set_one_to_many_rules`,
  `set_port_forwarding_rules`, `testprotocols.appliance_vlans:ApplianceVlans.set_vlan`,
  `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp` — each list record's key is stated
  and the writes come under "Matched by key", effective at once: requested entries are paired with
  held ones by the key, never by position or by a label; where the device holds two entries of one
  key the read reports both, a write whose list leaves that key out is sent and removes both (the
  empty list included), and a write whose list keeps the key is refused per value
  (`NotSupportedError`, naming them), `set(get())` included, except what a cut-off write of the same
  function left (two entries of one key, or one object the record cannot state), which the next
  write completes; a request holding two entries of one key is a caller error
  (`ValueError`, naming the key), and nothing is sent; where the family's device keys an entry
  by its name, a request holding two entries of one name is refused per value, nothing sent. The
  keys: a shaping rule's match, a steering rule's `(scope, match)`, a QoS rule's selection (with the
  `match` text where the classifier reads `None`), `(protocol, public ports, uplink)` for a port
  forward, `(public_ip, uplink)` for a 1:1 and a 1:Many mapping, each nested forward by the parent's
  key and its own `(protocol, public ports)`, a DHCP reservation's `mac` within its VLAN or
  interface scope; text/typed pairs are compared through their `testoperations.pairs` readers. A
  nested forward's `uplink` other than the parent's or `"any"` is a caller error (`ValueError`,
  before any read). Where the plane stores no rule name, the read reports `name` `""` and a write
  refuses a non-empty name per value. The signatures are unchanged. Migration: drop the merge, the
  first-match pick and the refusal of a same-named request where the family holds the name as a
  label; refuse a duplicate key of the request, and a held one only where the list keeps it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7,
  `docs/proposals/2026-12-24-driver-rules.md` P3; PRs #122, #141.
- **protocol members** `testprotocols.appliance_vlans:ApplianceVlans`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.configure_sla_policy`,
  `remove_sla_policy` — the released selectors' docstrings narrowed, effective at once: a VLAN id
  is unique on the device, where a device holds the id on two parent interfaces, `get_vlan` and
  `list_vlans` fail with the no-acknowledgement error, naming the id and the interfaces
  ("Ambiguous object"), `set_vlan` of that id raises the same error, nothing sent, and
  `delete_vlan` is sent and removes every VLAN held under the id, so one call can remove several
  device objects; an SLA policy's `name` is the key, one policy per name, `configure_sla_policy`
  creating the policy or updating it in place and `remove_sla_policy` raising `KeyError` where
  none answers. Old shape of `delete_vlan`: the removal of "the LAN VLAN identified by
  *vlan_id*", the case of an id on two parent interfaces unstated. The signatures are unchanged.
  Migration: raise the error in the reads and in `set_vlan`, and remove every VLAN held under the
  id in `delete_vlan`. Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7,
  `docs/proposals/2026-12-24-driver-rules.md` P7; PRs #122, #141.
- **protocol members** `testprotocols.l2_bridge:L2Bridge.remove_member(bridge, member)`,
  `testprotocols.dns_forwarder:DnsForwarder.remove_host_override(override)` — within the
  release, each takes the whole record its `add_` member takes (`BridgeMember`,
  `DnsHostOverride`), where it took a name: `remove_member` removes the member with that name
  and kind, `remove_host_override` the override with that name and address (`KeyError` where
  none). No released version carries the earlier shape, so a consumer of a released version has
  nothing to do. Migration: take the record and match by its key, name and kind, or name and
  address; `DnsHostOverride.enabled` and `match_subdomains` are no part of it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7;
  Proposal `docs/proposals/2026-12-25-home-gateway-records.md` P3; PRs #122, #142.
  *Temporary row: the release PR removes it.*
- **models and protocol members** `testprotocols.models:RuleAction`, `MalwareMode`,
  `L3Rule`, `ShapingRule`, `ReservedRange`, `DhcpReservation`, `OneToOneNatRule`,
  `testprotocols.first_hop_security:FirstHopSecurity.set_dhcp_snooping`, `set_dai`,
  `testprotocols.threat_prevention:ThreatPrevention.set_malware` — a write sets only what its
  read reports back ("Reads back"), effective at once: a DHCP range label a family holds none
  of, or an empty one its plane requires, is refused per value, and the same for a reservation
  name; a rule name the plane does not store, a bandwidth limit the family cannot express, an
  empty inbound allowance on a family that requires one and `GLOBAL` snooping or inspection
  on a plane with no switch-wide form are refused per value, where a driver supplied, dropped,
  rounded or applied them per VLAN; a family whose logging is set per list writes a request
  whose rules agree as the list's setting and refuses one whose rules differ. The shaping
  priority: a read sets `priority_level` where the family has more than three levels; the rest
  of the priority rule is the `ShapingRule.priority` entry below. On a family that holds more
  than one logging level, a rule with `traffic_logging` `None` and `syslog_enabled=True` is
  refused per value; a family without the security-only setting refuses `SECURITY_EVENTS`. On a
  family with both forms an updated driver writes `RuleAction.DENY` as the discard and
  `MalwareMode.ENABLED` as blocking, never a pick; after the period `DENY` and `ENABLED` have
  the narrowed meanings only. A family that sets the malware mode per protocol raises on a read
  where the protocols differ and writes every protocol it scans. An unrecognised logging or
  action word makes the read raise, naming the rule. Migration: apply the refusals and the
  priority rule, fill `traffic_logging` and `syslog_enabled` on a read, report `REJECT` and
  `DETECTION` where the family's form is that, and refuse them per value until the device check
  is recorded.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **protocol members** `testprotocols.content_filtering:ContentFiltering.get_url_patterns`,
  `set_url_patterns` — two members added to a released protocol, composed by
  `SdwanApplianceDevice`. Migration: implement both, or stubs raising `NotSupportedError`; a
  driver reports the `WebAction` members its family holds and refuses the others per value,
  fills `match` per pattern or tags the list's `match_kind`, and raises the
  no-acknowledgement error, naming the entry, where the read would leave an entry out.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P10,
  `docs/proposals/2026-12-24-driver-rules.md` P4, P7; PRs #122, #141.
- **protocol members** `testprotocols.content_filtering:ContentFiltering.set_url_rules`,
  `read_url_rules`, `get_url_rules` — the period behaviour, effective at once: the released URL
  members act on the `ALLOW` and `BLOCK` patterns only and leave other actions alone;
  `set_url_rules` writes allowed patterns before blocked ones on an ordered family, writes them
  as the exemption narrowed to the category filter on the family whose allow entry defers to it,
  and on a family where the strictest action applies refuses per value (naming the two patterns)
  a request whose blocked pattern can match a URL an allowed pattern matches, or that the driver
  cannot show disjoint; `read_url_rules` and `get_url_rules` raise the no-acknowledgement error
  where one text is held with two matches, as `set_url_rules` of a non-empty list does.
  Migration: apply the period behaviour in the three members. Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P10; PR #122.
- **member** `testprotocols.l3_firewall:L3Firewall.get_outbound_rules`, `set_outbound_rules`,
  `testprotocols.l7_firewall:L7Firewall.get_rules`, `set_rules` — on a family whose URL rules
  sit in the firewall list, the driver leaves out the marked URL rules and adds the refusals.
  Migration: apply the URL members' mark in the four members.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P10; PR #122.
- **behaviour** driver-facing rules, the address, prefix, host-name and MAC fields —
  `docs/archetypes/README.md`, "Driver-facing rules" and "Reads back", effective at once: every
  driver checks an address, a prefix, a host name and a MAC address in every field, from the
  call's arguments alone and before any request to the device. Leading or trailing blanks (a
  *blank* is any character `str.strip()` removes), a control character (Unicode category Cc and
  U+2028, U+2029, wherever it stands), a prefix with host bits set where a network is meant
  (`192.0.2.5/24`; a field that is an interface's own address with its length keeps them), an
  IPv6 zone after `%` that is empty or holds a character other than letters, digits, dots,
  underscores and hyphens, a host name that is not one or more labels separated by single dots
  (a label 1 to 63 letters, digits, hyphens and underscores, neither starting nor ending with a
  hyphen; the name at most 253 characters, no trailing dot), and any other malformed text are a
  caller error (`ValueError`) in every family, never written as given (a prefix is never written
  as the network it lies in). A value the device holds with such blanks is device text, not a
  caller error. A well-formed zone on a field or family that cannot carry one is refused per
  value. The section said a value a driver does not check is written as given, these fields
  included. Migration: check the four kinds of field before any request and raise `ValueError`
  for malformed text. no proposal; PR #122.
- **behaviour** the driver-facing rule `Reads back`, one standard spelling —
  `docs/archetypes/README.md`, effective at once: an address or a prefix has one standard
  spelling, the one Python's `ipaddress` module prints (an IPv4 address in dotted decimal, an
  IPv6 address in lower case with its longest run of zero groups compressed, RFC 5952, a prefix
  as an address and its length), and a MAC address six lower-case hexadecimal octets separated
  by colons. A read reports every address, prefix and MAC address in that spelling, whatever
  the device prints. A write accepts any valid spelling (where the field is a prefix, an address
  without a length is the full-length prefix and an IPv4 prefix with a dotted mask,
  `192.0.2.0/255.255.255.0`, the prefix of that length; a MAC address with hyphens, dotted groups
  or upper case), compares it with the held value by value and writes the standard one. Host
  names are compared without regard to case and read as the device holds them; an IPv6 zone is
  compared as written and read as the device holds it.
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions` compares `src_cidr` and
  `dst_cidr` by value, whatever the spelling, where it compared them as written. Migration:
  report addresses, prefixes and MAC addresses in the standard spelling, and compare by value
  on a write. no proposal; PR #122.
- **behaviour** driver-facing rules, the address family — `docs/archetypes/README.md`,
  "Driver-facing rules", effective at once: an IPv6 address where the protocol itself carries
  only IPv4 (a DHCPv4 pool's DNS servers, its gateway, its range) is a caller error
  (`ValueError`), since no family could accept it; a well-formed address of an address family
  that this family's form cannot take, and another family's can, is refused per value (the
  section stated no rule for the address family). Migration: raise `ValueError` for the first
  and `NotSupportedError` for the second, before any write. no proposal; PR #122.
- **behaviour** driver-facing rules, the characters of a text argument —
  `docs/archetypes/README.md`, "Driver-facing rules", effective at once: a control character in
  any text a caller passes (a name, a description, a comment, a secret) is a caller error in
  every family, raised from the call's arguments alone and before any request to the device,
  except in a field whose docstring says it carries several lines and in a member that hands
  the caller's text to the device as its own input rather than as a value inside a command the
  driver builds (`testprotocols.hw_console:Console.execute_command` and `sendline`, on the
  console `HwConsole.get_console` returns). Every other character (a quote, a backslash, a
  space, `?`, `#`, `;`, `/`) is the caller's to choose: the driver writes the value so that the
  device holds exactly it, reading back as the same text and taking the same commands as a
  plain value, or refuses it per value (`NotSupportedError`) naming the
  value, before any write, where the family's plane has no form that carries the character. A
  driver never writes a changed or shortened value, and no character of a value ends or alters
  the command it stands in; a field whose docstring gives its text a narrower form is checked
  against that form first (the section stated no rule for the characters of other text).
  Migration: raise `ValueError` for a control character; write every
  other character exactly, or refuse it per value. no proposal; PR #122.
- **behaviour** driver-facing rules, an object the read cannot state —
  `docs/archetypes/README.md`, "Driver-facing rules" and "Ambiguous object", effective at once:
  text the device holds that the object's own write would refuse (a host name with blanks around
  it, a prefix with host bits where a network is meant) is neither reported as held nor stripped
  or normalised: the read that would have to report that object (its keyed read, and a list read
  that includes it) fails with the no-acknowledgement error, naming the object and the field, and
  so does a write that would keep or change it; the keyed reads and the writes of every other
  object are unaffected, and a read-only operational record reports malformed device text as
  given, a well-formed address still in the standard spelling. For an "Ambiguous object" that the
  record cannot state, the read that raises is its own keyed read and a list read that includes
  it, with the no-acknowledgement error naming the object, in every family. Either object can
  still be removed by a write that only removes it and names it by its key (its `remove_…` or
  `delete_…` member, or the clear its member defines). A whole-list write that would drop the
  object only by leaving it out is not such a removal: a non-empty list fails the same way, and
  nothing is sent, since the driver cannot tell whether the caller meant to keep the object; the
  empty list is sent and removes it. Where two or more held objects answer to the key itself, a
  removal by key removes every one of them, so one call can remove several device objects;
  nothing is picked, since the caller asked for the key to be gone. This applies to the key
  alone: a removal by a name that is not the key (a description, a label) that two held objects
  answer to stays under "Nothing picked", and "Nothing picked" keeps refusing every other
  selector two held objects answer to. A removal by key that removes some of the objects and not
  all raises naming the step ("Write outcome"), the driver putting nothing back (the section did
  not state which read fails, nor the removal). Migration: raise the no-acknowledgement error on
  such an object's reads, and on a write that would keep or change it; and send its keyed
  removal, removing every object held under the key. Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P2, P3, P7; PRs #122, #124, #141.
- **behaviour** the driver-facing rule `Matched by key`, a list with no stated key —
  `docs/archetypes/README.md`, effective at once: where the contract states no key and the device
  keys the entries by a field of its own, the driver pairs by that family's key, an address
  compared by value, and two requested entries that collide under it are refused per value,
  naming them, nothing sent; where the device can hold the same value twice (a list whose order
  is its meaning), the request is sent as given (the rule stated no key for such a list).
  Migration: refuse entries that collide under the family's key per value before any request.
  Proposal `docs/proposals/2026-12-24-driver-rules.md` P1; PRs #122, #141.
- **behaviour** driver-facing rules, error text — `docs/archetypes/README.md`, "Error text",
  effective at once: a caller error names the field by its path in the request
  (`servers[0].host`), need not show the value and never passes on a library's own message; a
  per-value refusal names the value it refuses; a device-side error names the object by its key
  and the field and may quote the line the device holds or the reply the device gave. An error
  may show a value the caller passed or the device returned, a secret among them; what a test
  run keeps of its errors, its logs and its read results is the concern of the test execution
  (the section did not state what an error names). Migration: word the errors so.
  no proposal; PR #122. As first written (PR #122) the rule also said that a device-side error
  never quotes a whole line the device holds and that no error holds a secret (a password, a
  key, a community string, a shared secret, the userinfo part of a URL); both clauses were
  withdrawn before the release, and the present wording given, by
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P1 and P10 (the notes of 2026-12-16
  to items P1 and P10, and to item 4 of the maintainer's decisions of 2026-12-14); PR #124.
- **field** `testprotocols.models:RoutedInterface.subnet` — the network the interface address lies
  in, as a prefix (`192.0.2.0/24`; `192.0.2.1/32` for a host address), read in the standard
  spelling in every family ("Reads back"); a write (`RoutedInterfaces.set_interface`) accepts any
  valid spelling of the network, `192.0.2.0/255.255.255.0` included. A mask alone
  (`255.255.255.0`), a prefix with host bits set, and an `ip_address` that does not lie in
  `subnet` are caller errors in every family (`ValueError` before any device I/O); a family or
  interface kind that holds only IPv4 there refuses an IPv6 `subnet` per value (released: the form
  not stated). Migration: read and write the field as a prefix, and raise `ValueError` for a mask
  alone; see *Consumer action*. The change takes effect in this release without a deprecation
  period, a departure from the rule on released defaults and deprecation periods
  (`docs/proposals/README.md`, the placement ladder) that the maintainer decided for these two
  fields, `RoutedInterface.subnet` and `ShapingRule.priority`, since two forms could not coexist
  with one meaning, recorded outside the no-period exception
  (`docs/architecture/precise-types-design.md`, "The no-period exception", the paragraph of
  2026-12-10). no proposal; design `docs/architecture/l3-switch-protocol-design.md`
  (2026-12-09 delta); PR #122.
- **field** `testprotocols.models:ShapingRule.priority` — now `ShapingPriority | None`, default
  `None` (released: `ShapingPriority`, default `ShapingPriority.NORMAL`). `priority` is the
  neutral level and `priority_level` the device's own value; a rule states at least one of them,
  and both `None` is malformed (`ValueError`) in every family. On a read a family whose levels are
  the three neutral ones reports `priority`, with `priority_level` `None`; a family with more
  levels than the three neutral ones reports `priority_level`, and `priority` the neutral level
  the family documents for that value or `None` where it documents none ("Nothing derived"), where
  the addendum's text made that read raise. A rule the device holds with no priority reads
  `ShapingPriority.NORMAL` with `priority_level` `None`: the device's default scheduling is
  `NORMAL` by definition, not a derived value; a write of `NORMAL` to such a family or rule sends
  no priority command, and a family whose rules hold no priority reads `NORMAL` and refuses every
  other level, and any `priority_level`, per value. On a write a given `priority_level` is written
  as given, with `priority` `None` or the neutral level the family documents for it, and is
  refused per value where `priority` is another level, where the value is outside the family's
  scale or where the family has no numbered scale; with `priority_level` `None`, `priority` is
  written (`NORMAL` to a rule or family that holds no priority sends nothing), refused per value
  where the family documents no single value for that level ("Nothing picked"). `NORMAL` written
  to a rule that holds a priority, on a family where "no priority" is the device's default
  scheduling, removes it, so the rule reads back `NORMAL`; where the rule with a limit holds
  `NORMAL` as a level of its own, `NORMAL` is written as that level, and a family that documents
  no value for it there refuses it per value. Migration: accept `priority` `None`, raise `ValueError` where both are `None`, read
  `None` where no neutral level is documented, read `NORMAL` for a rule that holds no priority and
  send no priority command for a write of `NORMAL` to it; see *Consumer action*. The change takes
  effect in this release without a deprecation period, a departure from the rule on released
  defaults and deprecation periods (`docs/proposals/README.md`, the placement ladder) that the
  maintainer decided for these two fields, `RoutedInterface.subnet` and `ShapingRule.priority`,
  since two forms could not coexist with one meaning, recorded outside the no-period exception
  (`docs/architecture/precise-types-design.md`, "The no-period exception", the paragraph of
  2026-12-10). design `docs/architecture/sdwan-appliance-protocol-design.md`
  (2026-12-09 delta), Proposal `docs/proposals/2026-12-11-reversible-writes.md` P12; PRs #122, #124.
- **enums, models and protocol members** `testprotocols.models:WanMode`, `WanMode.UNKNOWN`,
  `WanModeKind`, `WanKeep`, `WanUnreported`, `WanConnectionConfig.vlan`, `HeldWanConnection`,
  `testprotocols.wan_connection:WanConnection.set_wan_connection`, `get_wan_connection`,
  `list_wan_connections` — the addressing mode is a request enum and a result enum: `WanMode` loses
  `UNKNOWN` and gains `AS_HELD` (keep the method the connection holds), `WanModeKind` holds
  `UNKNOWN` (the device does not state the method, or states a word with no member). The two reads
  return `HeldWanConnection`; the write keeps `WanConnectionConfig`. A tag, a service name or an
  interface beneath that the family does not publish reads `WanUnreported.NOT_REPORTED`, never
  `None`, and a write keeps one with `WanKeep.AS_HELD`. A mode other than `AS_HELD` on a connection
  that reads `UNKNOWN` is refused per value. No released version carries the earlier shape, so a
  consumer of a released version has nothing to do. Migration: read into `HeldWanConnection`,
  accept `AS_HELD` on every held connection, compare the request with the held record part by part;
  report a tag, a service name or an interface beneath that the family does not publish as
  `WanUnreported.NOT_REPORTED`, and take only `WanKeep.AS_HELD` for it. Proposal
  `docs/proposals/2026-12-15-wan-mode-split.md` P1; PRs #122, #142. *Temporary row: the release PR
  removes it.*
- **enums and models** `testprotocols.models:WanIpv6Mode`, `WanIpv6ModeKind`, `WanIpv6`,
  `HeldWanIpv6` — the IPv6 mode split in the same way: `WanIpv6Mode` gains `AS_HELD`, and
  `WanIpv6ModeKind` holds `UNKNOWN`. `ipv6=None` is "no IPv6 part", `DISABLED` "a part held and
  switched off", in both records. No released version carries the earlier shape, so a consumer of a
  released version has nothing to do. Migration: report `WanIpv6ModeKind.UNKNOWN` where the device
  does not state the method, where the driver raised or named one; report a part that is held
  switched off as `WanIpv6ModeKind.DISABLED`, where the driver raised or gave `None`, and `None`
  only where there is no part; on a write remove the part for `None`, switch it off for `DISABLED`,
  and refuse the one of the two that the family cannot hold. Proposal
  `docs/proposals/2026-12-15-wan-mode-split.md` P2; PR #142. *Temporary row: the release PR removes
  it.*
- **models** `testprotocols.models:PppoeCredentials.password`, `PppoeCredentials.service_name`,
  `HeldPppoeCredentials` — the PPPoE password is a `Secret`, required in both records, and a read
  gives it in the form the family has (`CLEAR`, `DEVICE_STORED`, `UNREADABLE`), where it read
  `None`; the reads return `HeldPppoeCredentials`, whose `service_name` is always stated. No
  released version carries the earlier shape, so a consumer of a released version has nothing to
  do. Migration: pass `Secret(SecretForm.CLEAR, text)`; fill the password from the read,
  `UNREADABLE` where the read gives no form a write can take; return `HeldPppoeCredentials` from
  the reads, with `service_name` stated. Proposal `docs/proposals/2026-12-15-wan-mode-split.md` P3;
  PR #142. *Temporary row: the release PR removes it.*
- **protocol member** `testprotocols.wan_connection:WanConnection.remove_wan_connection` — new
  mandatory member: `remove_wan_connection(name: str) -> None` takes a connection away whole;
  `set_wan_connection` creates a connection under an unknown name where the family can, and raises
  `KeyError` otherwise. No released version carries the earlier shape, so a consumer of a released
  version has nothing to do. Migration: every implementer of `WanConnection` adds the member; a
  family that cannot create a connection adds the stub `def remove_wan_connection(self, name: str)
  -> None: raise NotSupportedError("remove_wan_connection: this family creates no WAN
  connection")`, with its framework's own error. Proposal
  `docs/proposals/2026-12-15-wan-mode-split.md` P4; PR #142. *Temporary row: the release PR removes
  it.*
- **fields** `testprotocols.models:WanConnectionConfig.lower_interface`,
  `HeldWanConnection.lower_interface` — the interface beneath the connection, by the device's own
  name; keyword-only, with no default, in both records; `None` is a connection over no interface.
  No released version carries the earlier shape, so a consumer of a released version has nothing to
  do. Migration: state `HeldWanConnection.lower_interface` in every read: the name, `None` where
  the connection runs over no interface, `NOT_REPORTED` where the family does not state it; write a
  name or `None`, or refuse it; for a new connection take the interface from the request, and raise
  `KeyError` for `AS_HELD`; every request you build states `lower_interface`, `AS_HELD` where
  nothing should move. Proposal `docs/proposals/2026-12-15-wan-mode-split.md` P6; PR #142.
  *Temporary row: the release PR removes it.*
- **fields and protocol members** `testprotocols.models:HostBlock.schedule`, `HostBlock.schedules`,
  `LanHost.ipv4_address`, `LanHost.ipv4_addresses`, `LanHost.ipv6_addresses`, `AcsConfig.password`,
  `AcsConfig.connection_request_password`, `DnsHostOverride.enabled`,
  `DnsHostOverride.match_subdomains`, `UspController.enabled`, `WpsMethod.UNSTATED`,
  `testprotocols.usp_agent:UspAgent.get_controller`, `UspAgent.list_controllers`,
  `UspAgent.remove_controller` — records and members of the CPE gateway this release adds, changed
  on `main` before the release. `HostBlock(mac, schedule)` becomes `HostBlock(mac, schedules)`, a
  frozenset of `WeeklySchedule`; `LanHost.ipv4_address: str | None` becomes `ipv4_addresses:
  tuple[str, ...]`, and `ipv6_addresses` admits `None`; both `AcsConfig` passwords go from `str |
  None` to `Secret | None`; the *Added* rows state the rest. No released version carries
  the earlier shape, so a consumer of a released version has nothing to do. Migration, only for a
  driver written against `main`: `HostFilter` joins the entries of a host, reports the times in the
  one form and removes every entry; `UspAgent` implements `remove_controller` and
  `list_controllers` in place of `get_controller`, stops deleting other controllers and stops
  choosing a setting the record has no field for; `DnsForwarder` fills both new fields on a read
  and refuses per value what the family cannot hold; `Tr069Client` tags both passwords, refuses
  `UNREADABLE` and stops taking `None` as "leave as held"; `HostTable` returns every address, and
  `None` for IPv6 where the family publishes none; `WifiOnboarding` returns `UNSTATED` for a
  session whose method the device does not state. Proposal
  `docs/proposals/2026-12-25-home-gateway-records.md` P1, P2, P3, P4, P5, P6; PR #142. *Temporary
  row: the release PR removes it.*
- **fields** `testprotocols.models:WifiStation.associated_since`, `WifiStation.tx_bytes`,
  `WifiStation.rx_bytes`, `WifiStation.tx_packets`, `WifiStation.rx_packets`,
  `WifiStation.tx_retries` — released fields widened to `float | None` and `int | None`, with no
  deprecation period (`docs/architecture/precise-types-design.md`, "The no-period exception"):
  `None` means that the driver cannot give the figure for a station, and `0` or the time of the
  read never stands in for it. They stay required, in their released positions. Migration: a driver
  without a value returns `None` instead of a constant; one that fills every field still conforms.
  Proposal `docs/proposals/2026-12-25-wifi-not-reported.md` P1; PR #142.
- **fields** `testprotocols.models:WifiBssConfig.mfp`, `WifiBssConfig.dtim_period`,
  `WifiBssConfig.captive_portal` — released fields widened by `None`, "the device does not report
  the setting for a BSS", with no deprecation period (the same exception); still required, in their
  released positions. No member of `WifiBss` takes `None` for them, and `mfp` narrows to `MfpMode |
  None` when its text form goes. Migration: a driver without a value returns `None` instead of a
  usual value or one worked out from `security_mode`; one that fills every field still conforms.
  Proposal `docs/proposals/2026-12-25-wifi-not-reported.md` P2; PR #142.
- **enum members** `testprotocols.models:HostAttachment.USB`, `XPON`, `THREAD` — members of the
  enum new in this release: a host over a USB link, over a passive optical network interface,
  and by Thread over IEEE 802.15.4 radio. They are added by the maintainer's decision of
  2026-12-09, outside the addendum's P9, whose text admits neither USB nor IEEE 802.15.4 radio;
  the source is the standard device data model, whose layer-1 interface tables for USB, xPON and
  Thread a host's layer-1 interface reference can name (the design's 2026-12-09 delta; the
  addendum's Design delta (2026-12-09) points to it). No released version carries the earlier
  shape, so a consumer of a released version has nothing to do. Migration: a driver whose family
  states one of these media reports its member. no proposal; design
  `docs/architecture/cpe-gateway-protocol-design.md` (2026-12-09 delta); PR #122. *Temporary
  row: the release PR removes it.*
- **protocol member** `testprotocols.static_routes:StaticRoutes.add_static_route` — a
  destination with host bits set is malformed (`ValueError`) and never written as the network it
  lies in ("Reads back"), where the docstring said it may read back network-normalised; a next
  hop of another address family than the destination (an IPv6 next hop for an IPv4
  destination, or the reverse) is malformed too (`ValueError`). Migration: raise `ValueError`
  for both. no proposal; design `docs/architecture/static-routes-protocol-design.md`
  (2026-12-09 delta); PR #122.
- **protocol member** `testprotocols.static_routes:StaticRoutes.list_static_routes` — the read
  reports every entry the device holds, one record per next hop; where the device holds two entries
  of one key (`vrf`, `destination_cidr`, `gateway`, `interface`, `gateway_learned`, `gateway_vrf`)
  (a family whose own key is a
  number it assigns), the read raises naming them ("Ambiguous object"), and a removal by the key
  removes every one (the docstring stated `(vrf, name)` unique in the list, and not what a
  device holding two reads). An entry the record cannot state still raises naming it: an entry bound
  to a deleted probe
  whose name can no longer be read, and an entry of which a reported field would be false (a
  second ranking beside the distance, a health check the record cannot name, or a second tag or
  one with a type qualifier), the error naming the entry and the setting, a write of its key
  raising the same error; any other setting the record has no field for is no obstacle: the
  entry is reported and the driver's docstring names the setting; a route with several next
  hops, or with an interface as its next hop, is stated as one record per next hop where the
  family's pages show the form; a distance or interface next hop that no output the read fetches
  carries makes the read raise naming the entry and the field, never `None` for a value not
  read; a route the device installs itself, with no configured entry behind it, is not listed;
  on a family whose entry holds a preference per route and one per next hop, a held per-route
  preference makes the read raise naming the route, and a write onto that route raises the same
  error. Migration: raise for two entries of one key and for an entry the record cannot state,
  and report every other entry. design `docs/architecture/static-routes-protocol-design.md`
  (2026-12-09 and 2026-12-25 deltas); Proposal `docs/proposals/2026-12-11-reversible-writes.md`
  P2, `docs/proposals/2026-12-24-driver-rules.md` P4,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P8,
  `docs/proposals/2026-12-25-probe-schedule.md` P1; PRs #122, #124, #141, #144.
- **field** `testprotocols.models:StaticRoute.name` — where the family holds a name,
  description or comment field and a held entry's field is empty, the read reports `None`, and
  a write of `None` leaves the field empty (the docstring did not state the read of an empty
  field). Migration: read and write an empty field so.
  design `docs/architecture/static-routes-protocol-design.md` (2026-12-09 delta);
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P2; PRs #122, #124.
- **model** `testprotocols.models:DhcpOption` — *code* is 1 to 254 (a DHCPv4 option code is one
  byte; 0 is padding and 255 ends the options): another code is a caller error (`ValueError`
  before any device I/O), and a code in the range that the family's server sets itself or cannot
  serve is refused per value. An option is identified by *code* within its list: the same code
  twice in one request is a caller error (`ValueError`), naming the code. Where the
  carrying record has the field, the subnet mask (1), the default gateway (3), the DNS servers
  (6) and the lease time (51) are written through it, and such a code in the list is a caller
  error (`ValueError` before any device I/O); a read reports what the device holds under such a
  code through the field and never in the list as well, and fails where the device holds both
  and they differ ("Ambiguous object"). A code the record has no field for is an option like any
  other (released: the code range, the key and the field-owned codes not stated). Migration:
  apply the range, the key and the field-owned codes. no proposal; design
  `docs/architecture/managed-router-protocol-design.md` (2026-12-09 delta); PR #122.
- **protocol member** `testprotocols.switch_vlans:SwitchVlans.delete_vlan` — the removal takes
  the VLAN whole, settings no read reports included, and a port, a routed interface or a binding
  that still names it does not block it: the device answers for what it then does, and a
  rejection is reported as one (released: only the refusal where VLANs are implicit stated).
  Migration: send the delete, without a check of who names the VLAN. design
  `docs/architecture/l2-switch-protocol-design.md` (2026-12-25 delta); Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P2; PR #141.
- **protocol member** `testprotocols.access_lists:AccessLists.set_acl` — a member of the protocol
  new in this release: where another binding also names the list, the driver gives *binding* a list
  of its own, under a free name; where the family cannot, it writes the shared list and its
  docstring states who else uses it ("Shared-object scope"), save for a list a `ManagementBinding`
  also uses, which is refused per value and written through that binding; the deprecated `SwitchAcl`
  keeps its released behaviour for its period (the docstring did not state a shared list). No
  released version carries the earlier shape, so a consumer of a released version has nothing to do.
  Two members are added to the protocol, `get_bound_list` and `set_bound_list`, and `set_acl` with
  an empty list unbinds whatever list the binding holds: a list without the driver's name mark stays
  on the device, and `set_bound_list` with the name read before is the way back; a slot found
  holding a shared list is restored with `set_bound_list(binding, direction, family, found_name)`. A
  binding open to unmatched traffic reads as its rules followed by an allow rule for each part left
  open (one address family, or one management service; allow-any only where everything is open), and
  writing that read back sends nothing and leaves the open part as held (a missing or empty list
  counts as open only where the family documents, or a device shows, that the traffic passes, else
  the read raises); only the rules that are on count for that end, and a rule held switched off
  keeps its place and is read and written with its state (`SwitchAclRule.enabled`). A family with
  one rule table lists every rule that applies to the interface and marks a rule that reaches other
  bindings with `beyond_binding=True`; `set_acl` replaces both kinds, so a shared rule the list
  leaves out is removed for every binding, one equal to a held rule is kept with the interfaces it
  names, and one that equals none is written without an interface. The name mark plays no part
  there. A rule between two interfaces and a zone's default belong to `FirewallZones` and stay as
  held; a block of either list goes ahead of an allow of the other, save that an allow rule with
  `replies_only` stands ahead of a pair, or a rule of another binding, that blocks, and an order
  that cannot give this is refused per value, while the lists of two bindings are never refused and
  the first match decides. The driver adds no rule for replies: the caller writes one with
  `replies_only=True`. A held rule whose action lets traffic pass in a way `RuleAction` has no
  member for reads `ALLOW` with that action as a word in `unreported_matches`, and is never left
  out. The driver's closing element is also returned where an allow rule of the list that is on
  comes after it. It denies IPv6 neighbour discovery as well: a driver that let it through stops
  doing so. Migration: write a list of the binding's own where the family can, else the shared list;
  implement the two new members, or stub each as `raise NotSupportedError("<what the family
  lacks>")` where the filter is a block of rules or policies of the binding's own; send an empty
  `set_acl` whoever bound the list, and delete only a list that carries the mark; on a family with
  one rule table state in a `lossy:` line how far a shared rule reaches. Design
  `docs/architecture/managed-router-protocol-design.md` (2026-12-09 delta); Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P13; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P10; Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P6; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P1 (reshaped by its Design delta of
  2026-12-27), P2; PRs #122, #124, #132, #141, #145; *proposed as* a write that never changes, moves
  or removes a rule with `beyond_binding=True`, and is refused for a list that leaves one out.
  Writing back, and a missing or empty list: Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P12; PR #162. *Temporary row: the release PR
  removes it.*
- **protocol members** `testprotocols.access_lists:AccessLists.get_bound_list`, `set_bound_list` —
  `AccessLists` is unreleased: its unreleased *Added* row is amended in place, and no released
  symbol changes. Both are new mandatory members, and the caller names the slot:
  `get_bound_list(binding, direction, family)` and `set_bound_list(binding, direction, family,
  list_name)`, one call names exactly one slot of the device (the binding, a management binding with
  its `service` or its *line*, the direction and the address family). `family` `None` means that on
  this family the slot is not divided by address family; `ManagementBinding(service=X)` names the
  slot that filters service X, and where several services share that slot any one of them names it
  (the read through either returns the same list, and the write through one changes the filter of
  every service sharing the slot); `ManagementBinding()` names the slot only where one filter covers
  every management service, and is refused per value where the family holds several management
  slots; a family given where the slot is not divided by address family, or `None` where it is, is
  refused per value too, the message saying how the family divides its slots. This differs from
  `set_acl`, which refuses a single-service binding on a shared slot because its rules select a
  service by protocol and port, while this pair binds a whole existing list and writes no rule. The
  read returns the name of the list that slot holds, whoever bound it, `None` where it holds none;
  the write makes that slot hold the list named, or none, leaves every other slot untouched, and
  sends nothing for the found name written back. Where the slot holds more than one list, the read
  raises naming them and `set_bound_list` of a name raises the same error, nothing sent, while
  `None` unbinds the slot, which is the way out. On a family whose file-transfer service over SSH
  has a filter slot of its own, the SSH binding names the SSH slot alone, and a list bound to the
  file-transfer slot is not reported (`GAPS.md`, 2026-12-15). Migration: implement them, or stub
  each as `raise NotSupportedError("<what the family lacks>")` where the filter is a block of rules
  or policies of the binding's own. Proposal `docs/proposals/2026-12-11-reversible-writes.md` P13
  (reshaped by the two notes of 2026-12-15 to item P13: the pair names its slot, and any one service
  of a shared management slot names it), `docs/proposals/2026-12-24-driver-rules.md` P6; PRs #124,
  #141; *proposed as* `testprotocols.access_lists:AccessLists.get_bound_list(binding, direction)` /
  `set_bound_list(binding, direction, list_name)`, the pair without *family*. *line*: Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P4; PR #162.
- **protocol member** `testprotocols.access_lists:AccessLists.get_rule_table(binding: AclBinding,
  direction: AclDirection) -> list[TableRule]` — a new mandatory member; `AccessLists` is
  unreleased, so no released symbol changes. On a family that holds the rules of all interfaces in
  one table it returns every rule of that table that can match the traffic of the binding, whoever
  made it, in the order the device evaluates them, the rules that are off and the closing elements
  included, each with the list or function it belongs to. The rules of another stage are not
  returned: the driver's docstring names each stage outside the table that can decide the traffic
  first, and for which binding. It has no write. Migration: implement it on a family
  with one rule table; a family that binds a list to each interface stubs it as `raise
  NotSupportedError("one rule table")`. Proposal `docs/proposals/2026-12-25-filter-and-nat-rules.md`
  P1 (its Design delta of 2026-12-27); PR #145.
- **protocol member** `testprotocols.firewall:Firewall.add_port_mapping` — a new name on an
  external port and protocol that a held mapping already owns is refused per value, naming the
  held mapping, and nothing is sent: the held mapping is never overwritten and no second mapping
  is written on its port ("Per-value refusal") (released: not stated). Migration: refuse such a
  mapping before any write. no proposal; design
  `docs/architecture/cpe-gateway-protocol-design.md` (2026-12-09 delta); PR #122.
- **model** `testprotocols.models:OneToManyNatRule` — a rule with no forwards is written where
  the family holds the rule as an object of its own; where the rule exists on the device only
  through its forwards, a rule with none cannot read back and is refused per value ("Reads
  back") (released: not stated). Migration: refuse such a rule there. no proposal; design
  `docs/architecture/sdwan-appliance-protocol-design.md` (2026-12-09 delta); PR #122.
- **protocol members** `testprotocols.wifi_bss:WifiBss.create_bss`, `set_security` — a
  *passphrase* given with a PSK, SAE or mixed-PSK mode is 8 to 63 printable ASCII characters
  (IEEE 802.11), and with `WPA2_PSK` alone may instead be exactly 64 hexadecimal digits, the raw
  key; any other text is a caller error in every family (`ValueError` before any device I/O),
  never sent, truncated or padded, and the error names the parameter. With any other mode
  *passphrase* is not used and not checked (released: the format not stated). Migration: check
  the passphrase so before any I/O. no proposal; design
  `docs/architecture/cpe-gateway-protocol-design.md` (2026-12-09 delta); PR #122. As first
  written (PR #122) the error also never held the passphrase; that clause was withdrawn before
  the release with the rule that no error holds a secret ("Error text"), by
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P1 and P10 (the note of 2026-12-16
  to items P1 and P10); PR #124.
- **protocol members** `testprotocols.aaa_client:AaaClient.add_server`, `update_server` —
  *address* is an IP address or a host name ("Reads back"), and malformed text is a
  `ValueError`; a family whose device form takes only an IP address refuses a host name per
  value (`NotSupportedError`) before any write; `update_server` takes *address* as
  `add_server` does (released: the address form not stated). Migration: check *address* and
  refuse a host name where the family takes only an IP address.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` (2026-12-09 delta);
  PR #122.
- **models** `testprotocols.models:NtpServer`, `SyslogServer` — each states its key ("Matched by
  key"): an NTP server is identified by *host* and *vrf* together, and a syslog destination by
  *host*, *port*, *transport* and *vrf* together, the host an address compared by value or a name
  compared without regard to case. One NTP *host* and *vrf* twice in a request is a caller error
  (`ValueError`), whatever *prefer* says, and another *prefer* on a held server edits that entry;
  one host on two ports, over two transports or in two routing
  instances is two syslog destinations, a family that identifies one by less refuses the second
  per value, the same four twice in a request is a caller error whatever the other fields say,
  and another value of a field outside the key on a held destination edits that entry (released:
  no key stated). Migration: pair and refuse by that key. Design
  `docs/architecture/l2-switch-protocol-design.md` (2026-12-09 delta), no proposal item id;
  Proposal `docs/proposals/2026-12-25-syslog-transport.md` P1; PRs #122, #151.
- **protocol members** `testprotocols.operator_login:OperatorLogin.get_login_order`,
  `get_command_authorization`, `get_accounting`, `set_command_authorization`, `set_accounting`,
  `get_aaa_model_enabled`, `set_aaa_model_enabled`, `get_remote_login_auth`,
  `set_remote_login_auth` — `OperatorLogin` is unreleased: its unreleased *Added* row is amended
  in place, and no released symbol changes. The two order reads return `list[LoginSource] |
  None` (`None` for "nothing configured"); the four per-level members take a required
  keyword-only `level: int | None`, and the two accounting members a required keyword-only
  `scope: AccountingScope` beside it (a scope for which the cited pages do not show whether the
  family accounts it is refused, read and write); the four members `get_aaa_model_enabled`,
  `set_aaa_model_enabled`, `get_remote_login_auth` and `set_remote_login_auth` are new mandatory
  members. Migration: implement them, or stub each as `raise NotSupportedError("<what the family
  lacks>")`, the AAA model read returning `None` where the family has no such switch. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P8,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P9, P10; PRs #124, #144.
- **parameters** `testprotocols.aaa_client:AaaClient.add_server`, `update_server` — *secret* is
  `str | Secret` (a plain `str` stays the clear secret); an `UNREADABLE` secret is malformed
  (`ValueError`), and a family with no input form for stored text refuses `DEVICE_STORED` per
  value (`NotSupportedError`). Migration: accept `Secret` too, and fill
  `AaaServerConfig.secret` from the read in `list_servers` and `get_server`.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P10; PR #124.
- **protocol members** `testprotocols.aaa_client:AaaClient.get_server_order`, `set_server_order`
  — new mandatory members, `get_server_order(protocol)` and `set_server_order(protocol, names)`:
  the order in which the device tries its held servers of one protocol, where the family holds
  one order for it (`[]` where it holds such an order and no server of the protocol; `None`
  where it holds servers of the protocol but no order of its own across them;
  `NotSupportedError` where it has no client for the protocol or its cited pages do not show
  whether an order exists, the message saying which; a family whose one list serves every
  service and holds one protocol only answers that protocol and refuses the other).
  `set_server_order` takes every held server of the protocol once, by its name or as a `ServerById`,
  refuses per value a held server of it left out and one held under the other protocol, and a server
  given twice is `ValueError`. Migration: implement both, or stub each as `raise
  NotSupportedError("AAA server order")`. Proposal `docs/proposals/2026-12-11-reversible-writes.md`
  P10 (reshaped by the note of 2026-12-15 to item P10: the order is per protocol); PR #124;
  *proposed as* `testprotocols.aaa_client:AaaClient.get_server_order()` / `set_server_order(names)`.
  `ServerById`: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P3; PR #162.
- **model** `testprotocols.models:StaticRoute` (`destination_cidr`, `next_hop` renamed
  `gateway`, `interface`, `vrf`, `name`, `probe`, `distance`) — one record per next hop,
  effective at once with no deprecation period (a stated departure, the maintainer's decision
  of 2026-12-11: two identities for one route cannot coexist, and a re-add by name would
  silently add a path). The record is keyword-only (`@dataclass(kw_only=True)`), its fields in order `destination_cidr`,
  `gateway` and `interface` (both `str | None`, required: the next-hop address and the exit
  interface, at least one given, both `None` malformed unless
  `discard` is `True`), then `vrf`, `name`, `probe` and `distance` (`int | None`, the administrative distance in the family's own scale, `None` none
  configured), each defaulting to `None`. `next_hop` is renamed `gateway`, so a positional
  construction and one naming `next_hop` raise `TypeError`. An entry is identified by
  `(vrf, destination_cidr, gateway, interface)`; the name is a label, not a key (`None` the
  entry holds none). Old shape: `StaticRoute(name, destination_cidr, next_hop)`, the name the
  handle, one route per name; new shape:
  ```python
  # Before (0.13.0)
  routes.add_static_route(StaticRoute("office", "192.0.2.0/24", "198.51.100.1"))
  routes.add_static_route(StaticRoute("office", "192.0.2.0/24", "198.51.100.2"))  # moved the route
  routes.remove_static_route("office")
  for r in routes.list_static_routes():
      print(r.name, r.next_hop)
  # After (0.14.0)
  office = StaticRoute(
      destination_cidr="192.0.2.0/24", gateway="198.51.100.1", interface=None, name="office"
  )
  routes.add_static_route(office)
  # moving the route is a removal and an add:
  routes.remove_static_route(
      destination_cidr="192.0.2.0/24", gateway="198.51.100.1", interface=None, vrf=None
  )
  routes.add_static_route(dataclasses.replace(office, gateway="198.51.100.2"))
  for r in routes.list_static_routes():
      print(r.name, r.gateway, r.interface, r.distance)
  ```
  Migration: a driver reads and writes one record per next hop, reports `interface` and
  `distance` where its cited pages show them or its parse carries them (with `unverified:`),
  implements the key form of `remove_static_route`, and keeps the name form for the period with
  its `DeprecationWarning`; see *Consumer action*.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P2,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P8; PRs #124, #144.
- **protocol member** `testprotocols.static_routes:StaticRoutes.remove_static_route` — the key
  form: `remove_static_route(name: str | None = None, vrf: str | None = None, *,
  destination_cidr: str | None = None, gateway: str | None = ..., interface: str | None = ...,
  gateway_learned: bool = False, gateway_vrf: str | GatewayVrf | None = GatewayVrf.SAME_AS_ROUTE)`.
  With `destination_cidr`, `gateway` and `interface` given (`None` meaning the entry names none)
  and `vrf` given or `None`, it removes the entry of that key (`KeyError` where none answers;
  every entry where two or more answer; on a family whose route object holds a list of next
  hops, the last next hop removes the object; the removal takes the entry whole, settings no
  read reports included, and is sent also where `list_static_routes` raises over the entry;
  where a held entry cannot be read and may be the one named, the no-acknowledgement error
  naming it, never `KeyError`). The default `...` keeps the name form callable; omitting
  `gateway` or `interface` in the key form is a `ValueError`, and exactly one of `name` and
  `destination_cidr` is given. The name form selects the entry labelled `name` in `vrf`, refused
  per value (naming the entries, nothing removed) where two or more answer; the driver warns
  (`DeprecationWarning`) when it is used. At removal the member is `remove_static_route(*,
  destination_cidr, gateway, interface, gateway_learned, gateway_vrf, vrf)`. A released driver still
  passes `isinstance`, but
  a key-form call to it raises `TypeError`. Migration: implement the key form and the period
  behaviour of the name form, with its warning. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P2,
  `docs/proposals/2026-12-24-driver-rules.md` P2, P7; PRs #124, #141.
- **protocol members** `testprotocols.routed_interfaces:RoutedInterfaces.remove_interface`,
  `list_interface_services`, `set_interface_service_enabled` — new mandatory members:
  `remove_interface(name: str) -> None` removes the interface *name* (`KeyError` where none is held;
  a physical port refused per value, naming it, not removed through the contract; where the family
  builds an aggregate interface through `LinkAggregation`, a refusal here names
  `LinkAggregation.remove_group`, and a family may also remove it here; the removal takes the
  interface whole, settings no read reports included, and an OSPF area, a DHCP server or another
  object that only names it does not block it); `list_interface_services() -> list[InterfaceService]
  | None` reads the services that hold routed interfaces (`None` where the family holds its routed
  interfaces in no service with a state of its own); `set_interface_service_enabled(service: str,
  enabled: bool) -> None` writes the own state of a service. Migration: implement them, or stub
  `remove_interface` as `raise NotSupportedError("interface removal")` and the other two as `raise
  NotSupportedError("interface service state")`. A released driver without them no longer passes
  `isinstance`. Proposal `docs/proposals/2026-12-11-reversible-writes.md` P3,
  `docs/proposals/2026-12-18-own-state-per-object.md` P3,
  `docs/proposals/2026-12-24-driver-rules.md` P2; PRs #124, #132, #141.
- **protocol member** `testprotocols.routed_interfaces:RoutedInterfaces.set_interface` — a write
  of `ip_address=""` and `subnet=""` together removes the held primary address (the released
  text was silent and the drivers treated `""` as "not given"; a stated departure, the
  maintainer's decision of 2026-12-11, effective at once); one of the two empty and the other
  not is `ValueError`; a removal the family's cited pages do not show is refused per value
  (`NotSupportedError`) while an address is held. The write sends the interface's own setting
  and nothing else: it does not switch a service on, and it is not refused while the service or
  the physical interface the interface sits on is switched off. A port held in layer-2 mode is no routed interface: a
  write naming it is refused per value, and nothing is sent; where the archetype composes
  `SwitchPorts`, a routed port is asked for with `SwitchPorts.set_port` and `PortMode.ROUTED`,
  where the family writes that mode; a family that cannot return a routed port to a layer-2
  mode through the contract refuses that mode per value, and `ACCESS` or `TRUNK` over a port the
  device holds routed.
  Migration: send `""` as removal, and refuse as stated.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P3, `docs/proposals/2026-12-18-own-state-per-object.md` P3; PRs #124, #132.
- **model** `testprotocols.models:RedundancyGroup` (`secondary_virtual_ips`, `priority`,
  `preempt`) — three required keyword-only fields after the four released ones, with no default,
  effective at once with no deprecation period (a stated departure, the maintainer's decision
  of 2026-12-11: a hand-built record with defaults would take further virtual addresses, a
  configured preemption and a held priority away, silently). A construction that does not name
  them raises `TypeError`. Migration: a driver builds the record from its read and fills the
  three fields (`()` and `None` only where it states that the family holds none); see
  *Consumer action*.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P4; PR #124.
- **protocol member** `testprotocols.gateway_redundancy:GatewayRedundancy.remove_group` — new
  mandatory member `remove_group(group_id: int, interface: str | None, *, kind: RedundancyKind,
  family: IpFamily) -> None`: removes the group of that full key (`interface` `None` for a group
  that holds none;
  `KeyError` where none answers; the removal takes the group whole, settings no read reports
  included; a family whose cited pages show no group-removal form refuses the member, and its
  `set_group` then refuses to create a group, both lifting together with a cited page or a
  device check showing the removal form). Migration: implement it, or stub it as `raise
  NotSupportedError("redundancy group removal")` and refuse the creating `set_group`. A
  released driver without it no longer passes `isinstance`. The `GatewayRedundancy` docstring
  no longer says that a group holding several addresses reads back with its first; the others
  are in `secondary_virtual_ips`, and a driver that dropped further virtual addresses or a held
  priority reports them. Proposal `docs/proposals/2026-12-11-reversible-writes.md` P4,
  `docs/proposals/2026-12-24-driver-rules.md` P2; PRs #124, #127, #141.
- **protocol member** `testprotocols.gateway_redundancy:GatewayRedundancy.set_group` — on a
  family that refuses `remove_group`, a write that would create a group is refused
  (`NotSupportedError`, naming the group; nothing is sent), where it created the group; a write
  onto a group the device already holds is not refused for this. "Undo"
  (`docs/archetypes/README.md`) refuses the write before it starts rather than state the loss,
  so no group is created that no member removes (the maintainer's decision of 2026-12-17);
  effective at once, the signature unchanged. Migration: a driver whose `remove_group` refuses
  checks, from its own read, whether the device holds the group `(group.interface,
  group.group_id)` before any write, and refuses the write where it does not.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P4; PR #127.
- **protocol members** `testprotocols.firewall_zones:FirewallZones.remove_forwarding`,
  `get_zone_firewall_enabled`, `set_zone_firewall_enabled` — new mandatory members:
  `remove_forwarding(src_zone: str, dst_zone: str) -> None` removes the policy a zone pair holds
  (`KeyError` where either zone is unknown or the pair holds no policy; a pair absent from
  `list_forwarding` holds none and the device's default for traffic between zones with no policy
  applies; on a family that holds a pair as one object for both directions, refused per value
  naming the other direction while it holds an action its absence does not give, and otherwise
  both directions leave the read); `get_zone_firewall_enabled() -> bool | None` reads the
  device-wide zone firewall switch (its state where the family holds the switch; `None`, the
  write refusing, where the family's cited pages establish that it has no such switch; where the
  cited pages neither show the switch nor establish its absence, both members raise
  `NotSupportedError`; on a family whose switch is an activation of a named profile per address
  family it raises naming the profiles where they differ or more than one held profile holds the
  zone pairs, and so does a write of `True` in the second case);
  `set_zone_firewall_enabled(enabled: bool) -> None` writes it. Migration: implement them, or
  stub `remove_forwarding` as `raise NotSupportedError("zone pair removal")`, the read as
  returning `None` and the write as `raise NotSupportedError("zone firewall switch")` where the
  family's cited pages establish that it has no switch, and both members as `raise
  NotSupportedError("zone firewall switch")` where they neither show the switch nor establish
  its absence. A released driver without them no longer passes `isinstance`. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P5; PR #124.
- **protocol members** `testprotocols.firewall_zones:FirewallZones.set_forwarding`, `delete_zone`,
  `add_zone`, `set_zone_defaults` — `add_zone`, `set_zone_defaults` and `set_forwarding` no longer
  switch the zone firewall on, and none is refused over it: the device-wide switch is written by
  `set_zone_firewall_enabled` alone, and no other member of the capability reads it or depends on
  it; a `DROP` that the family holds as "no pair" is refused per value naming `remove_forwarding`;
  on a family that holds a pair as one object for both directions, `set_forwarding` on a pair that
  holds no policy also writes the other direction's action and `list_forwarding` lists both
  directions; on a family with one rule table `set_forwarding` writes a pair that blocks behind an
  access-list allow rule with `replies_only` and ahead of every other access-list rule that allows
  and every pair that accepts, and a pair that accepts behind every access-list rule and every pair
  that blocks, where a rule that is off or that cannot match the pair's traffic does not count, and
  `add_zone` and `set_zone_defaults` write a zone's default behind all of these;
  `delete_zone` takes the zone whole, settings no read reports included, and a pair that names the
  zone does not block it; `set_zone_defaults` writes *masquerade* also where `NatRules` reaches the
  same translation. Migration: as *Consumer action* states. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P5; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P11; Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P2, P5; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P1; PRs #124, #132, #141, #145.
- **protocol members** `testprotocols.interface_dhcp:InterfaceDhcp.get_dhcp_service_enabled`,
  `set_dhcp_service_enabled` — new mandatory members:
  `get_dhcp_service_enabled() -> bool | None` reads the device-wide DHCP service switch (its
  state where the family holds the switch; `None`, the write refusing, where the family's cited
  pages establish that it has no such switch; where the cited pages neither show the switch nor
  establish its absence, both members raise `NotSupportedError`);
  `set_dhcp_service_enabled(enabled: bool) -> None` writes it (`NotSupportedError` where the
  family has none; the member writes the switch only, and `get_dhcp_service_enabled` reads the
  switch only). Migration: implement
  them, or stub the read as returning `None` and the write as
  `raise NotSupportedError("DHCP service switch")` where the family's cited pages establish that
  it has no switch, and both members as `raise NotSupportedError("DHCP service switch")` where
  they neither show the switch nor establish its absence. A released driver without them no longer
  passes `isinstance`.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P6, `docs/proposals/2026-12-18-own-state-per-object.md` P14; PRs #124, #132.
- **protocol member** `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp` — the
  write sends the server's or relay's own setting and nothing else: it does not switch the
  device-wide DHCP service on, and is not refused while that service is off, nor for an
  interface in a routing instance whose DHCP switch no member reads (the instance's switch plays
  no part in the write); a server or relay held switched off reads with its mode, its settings
  and `enabled=False`, and `enabled` on a write sends its own switch-off or switch-on form; the
  driver adds no range of its own (the gateway excluded on pool creation goes) and reports every
  held range that excludes addresses of the pool in `reserved_ranges`, wherever the family keeps
  it; `DhcpMode.DISABLED` is stated to remove the interface's server and relay configuration,
  its reported reserved ranges included (on a family that keeps a reported range as a global
  excluded range, in several steps, a rejected one named). Migration: as *Consumer action*
  states. Proposal `docs/proposals/2026-12-11-reversible-writes.md` P6,
  `docs/proposals/2026-12-18-own-state-per-object.md` P14,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P6 (with condition C1 of the review of
  0b93e71: the pool texts); PRs #124, #132, #144.
- **field** `testprotocols.models:BgpNeighbor.remote_as` — `int` to `int | PeerAs | None`: the AS
  number the neighbour holds itself. `None`: it holds none, and its group's applies; `PeerAs`: it
  states only that it is internal or external. Released drivers reported the group's number there.
  Effective at once with no deprecation period (a stated departure, the maintainer's decision of
  2026-12-29: the two meanings cannot stand in one field). Migration: a driver reports the
  neighbour's own number, names it in `maybe_inherited` where the device does not show whose it is,
  and accepts `None` where the neighbour's group gives the number; see *Consumer action*. Proposal
  `docs/proposals/2026-12-28-bgp-peer-groups.md` P2; PR #160.
- **model** `testprotocols.models:BgpNeighbor` — a new neighbour built without `ipv4_unicast`, as
  every released construction is (`BgpNeighbor(ip, as)`), asks for no exchange of IPv4 unicast
  routes. Released drivers switched it on for a new neighbour. `None` states nothing, and over a held
  activation the write is refused per value where the family has no form that takes it away.
  Migration: send an activation only where `ipv4_unicast=True` is stated. The departure is stated in
  `docs/architecture/precise-types-design.md` (2026-12-29). Proposal
  `docs/proposals/2026-12-28-bgp-peer-groups.md` P2; PR #160.
- **fields** `testprotocols.models:BgpNeighborRange.group`, `BgpNeighborRange.accepted_as`,
  `BgpNeighborRange.enabled`, `BgpNeighborRange.ipv4_unicast` — the record is unreleased, so no
  released symbol changes: `group` becomes `groups`, a tuple of `PeerGroupKey`; `accepted_as` also
  takes `PeerAs`; `enabled` and `ipv4_unicast` become `bool | None`, default `None` (was: `True`).
  Each states what the range holds itself. Migration: report the group's settings on
  `BgpConfig.peer_groups`, and `None` where the range holds none. Proposal
  `docs/proposals/2026-12-28-bgp-peer-groups.md` P3; PR #160; *proposed as* a caller error for
  `accepted_as=()`.
- **return types** `testprotocols.bgp:Bgp.get_bgp_config`,
  `testprotocols.ospf:Ospf.get_ospf_config` — `get_bgp_config() -> BgpConfig | None` and
  `get_ospf_config() -> OspfConfig | None`: `None` where the device holds no process of the
  instance (and, for OSPF, the version) selected (on a family whose process is an object that
  always exists and whose never-configured state is on no cited page, the read never returns
  `None`, a gap the family's driver states; on a family whose only BGP off state carries AS 0, a
  record with AS 0 that holds neighbours or networks reads switched off), where the released
  reads returned `BgpConfig(enabled=False, as_number=0)` and a disabled `OspfConfig` for it.
  Effective at once with no deprecation period (a stated departure, the maintainer's decision of
  2026-12-11: the opt-in selector's legacy form cannot tell "absent" from "switched off", so a
  caller that writes its legacy read back keeps creating a switched-off process). Old shape:
  `BgpConfig(False, 0)` for no process, `enabled=False` removing the process on most families;
  new shape:
  ```python
  # Before (0.13.0)
  cfg = device.bgp.get_bgp_config()
  if not cfg.enabled:          # no process, or a switched-off one
      ...
  device.bgp.set_bgp_config(BgpConfig(enabled=False, as_number=0))  # "remove" on most families
  # After (0.14.0)
  cfg = device.bgp.get_bgp_config()
  if cfg is None:              # no process
      ...
  elif not cfg.enabled:        # a process held and switched off
      ...
  device.bgp.set_bgp_config(None)   # removes the process
  ```
  Migration: a driver returns `None` for no process; see *Consumer action*.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P7; Proposal
  `docs/proposals/2026-12-25-routing-processes.md` P1, P2; PRs #124, #143.
- **protocol members and models** `testprotocols.bgp:Bgp.set_bgp_config`,
  `testprotocols.ospf:Ospf.set_ospf_config`, `testprotocols.models:BgpConfig`,
  `OspfConfig.router_id` — the write parameters widen to `BgpConfig | None` and `OspfConfig |
  None`, which every implementer takes: `None` removes the process selected by `vrf` (and, for
  OSPF, by `version`, which is required with `None`; where no such process is held it sends
  nothing; the removal takes the process whole, settings no read reports included; refused per
  value on a family whose process is an object that always exists and whose never-configured state
  is on no cited page, and on a family on which no operation removes the BGP process; a driver
  that removed the process on `enabled=False` in 0.13.0 and earlier sends that same form on
  `None`). `enabled=False` means one thing on every family, effective at once (the released text
  did not state it): the process is held and switched off, created switched off on a device with
  no process; a family that cannot hold a switched-off process refuses it per value
  (`NotSupportedError`), naming the removal; on a family whose only BGP off state carries AS 0,
  `enabled=False` is accepted only with AS 0 and refused per value with any other AS. A setting
  the family's documentation says is shared beyond the managed object is written like any other
  field, the driver's docstring stating its reach, and `None` leaves it; a write equal to the held
  state sends nothing, also where the family refuses its value per value. `OspfConfig.router_id`
  is the configured router ID only, the OSPF context's own, `""` where none is configured: a
  driver no longer reports the ID the device chose in it, nor the device-wide one, on any family
  (`Bgp.get_device_router_id`). Migration: return `None` for no process, remove it on `None`,
  refuse `enabled=False` where no switched-off process can be held, write a shared setting and
  state its reach, report the configured OSPF router ID only. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P7,
  `docs/proposals/2026-12-24-driver-rules.md` P1, P2,
  `docs/proposals/2026-12-25-routing-processes.md` P1, P2, P5; PRs #124, #141, #143.
- **protocol members** `testprotocols.ospf:Ospf.get_ospf_router_id`,
  `testprotocols.bgp:Bgp.get_bgp_router_id`, `get_configured_bgp_router_id`,
  `set_configured_bgp_router_id`, `get_device_router_id` — new mandatory members:
  `get_ospf_router_id(*, vrf=None, version) -> str | None` and `get_bgp_router_id(*, vrf=None) ->
  str | None` read the router ID the selected process runs with, configured or chosen by the
  device (`None` where no such process runs); `get_configured_bgp_router_id(*, vrf=None) -> str |
  None` and `set_configured_bgp_router_id(router_id: str | None, *, vrf=None) -> None` read and
  write the router ID configured for BGP (`None` none configured, and on a write the removal; on a
  family where it is a setting of the BGP process, a value refused per value while no BGP process
  holds it, naming `set_bgp_config`; on a family whose BGP holds no router ID of its own, the read
  `None` and a value refused per value, naming `set_device_router_id`); `get_device_router_id(*,
  vrf=None) -> str | None` reads the router ID configured outside any one protocol (`None` none
  configured). Migration: implement them, or stub the running-ID reads as `raise
  NotSupportedError("running router ID")`, the configured pair as `raise
  NotSupportedError("configured BGP router ID")` and the device-wide read as `raise
  NotSupportedError("device router ID")`. A released driver without them no longer passes
  `isinstance`. Proposal `docs/proposals/2026-12-11-reversible-writes.md` P7,
  `docs/proposals/2026-12-24-driver-rules.md` P5,
  `docs/proposals/2026-12-25-routing-processes.md` P1 to P3, P5; PRs #124, #141, #143.
- **model and member** `testprotocols.models:SiteToSiteVpnConfig.hubs`,
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_config` — `hubs` lists the hubs the
  device holds entries for, under any role (released: "only meaningful for `VpnRole.SPOKE`"), so
  a hub-role read reports the held entries on the families that hold them, where it reported
  `[]`. Effective at once with no deprecation period: the released text gave `hubs` no meaning
  outside the spoke role. Old shape: `hubs=[]` for every role but `VpnRole.SPOKE`; new shape:
  the held entries, `[]` where the family holds none. No signature changes.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P9; PR #124.
- **protocol member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config` — hubs under a
  non-spoke role are refused per value (`NotSupportedError`, naming the role) rather than dropped,
  except under `VpnRole.HUB` on a family whose hub-role form for an entry for another hub is cited;
  an empty hub list is accepted under every role that then reads back, otherwise refused per value,
  naming the role; a write of `advertise=False` on a family whose advertisement is an ordered prefix
  list is refused per value, naming the entry, where a later held entry would decide the subnet's
  prefix, since the write that turns it back on could not be undone. Migration: refuse the hubs
  under a non-spoke role where the family holds none, refuse an empty hub list under a role that
  needs a hub entry to read back, name the entry in the `advertise=False` refusal. No signature
  changes. Proposal `docs/proposals/2026-12-11-reversible-writes.md` P9; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P10; PRs #124, #145.
- **models and protocol members** `testprotocols.models:ShapingRule`,
  `testprotocols.traffic_shaping:TrafficShaping.set_uplink_bandwidth`, `set_shaping_rules` — a
  write of `ShapingPriority.NORMAL` to a rule that holds a priority removes it where "no
  priority" is the device's default scheduling (else it is written as the family's `NORMAL`
  level, or refused per value where the family documents none); a limit of `0` takes away what
  the limit write put on the uplink for that direction, and the shaping policy or filter bound
  to the uplink is removed when neither the rules nor a limit hold anything that needs it
  (after a limit of `0` or after `set_shaping_rules([])`), in two steps where it is sent, the
  direction's rates and then the unbind; where the family's pages show no unbind form the
  binding stays, stated in a `lossy:` line. Migration: remove a held priority on `NORMAL`, and
  the uplink's binding once neither the rules nor a limit need it. No signature changes.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P12; PR #124.
- **protocol member** `testprotocols.device_lifecycle:DeviceLifecycle.remove_image` — new
  mandatory member: `remove_image(image_id: str) -> None` deletes the staged image *image_id*
  from the device's storage, after which it is absent from `list_images`; `KeyError` where no
  image of that id is held; the image the device runs and the image set to boot next are refused
  per value (`NotSupportedError`, naming the image) on every family, before any write; a family
  that holds its images in banks refuses the member and states that staging replaces the other
  bank's image. Migration: implement it, or stub it as
  `raise NotSupportedError("image removal")`. A released driver without it no longer passes
  `isinstance`.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P11; PR #124.
- **protocol members** `testprotocols.nat_rules:NatRules.get_nat_interface_marks`,
  `set_nat_interface_marks`, `get_one_to_one_uplink_states`, `set_one_to_one_uplink_enabled` —
  new mandatory members: the NAT interface marks and the per-uplink 1:1 switch, each a setting of
  its own. `get_nat_interface_marks() -> list[NatInterfaceMark] | None` returns every routed
  interface that holds a mark (`[]` none, `None` a family whose NAT rules apply without marks);
  `set_nat_interface_marks(marks)` replaces the held marks within the read's reach, a held mark
  not listed removed, two entries of one interface `ValueError`, an interface the device does not
  hold `KeyError` before any write. `get_one_to_one_uplink_states() -> list[OneToOneUplinkState] |
  None` returns one entry for every uplink the device holds (`None` a family with no such
  switch); `set_one_to_one_uplink_enabled(uplink, enabled)` switches one uplink and no other
  changes. A family whose cited pages do not show the setting refuses both members of the pair;
  neither read returns `None` for "not read". Migration: implement them, or stub the first pair as
  `raise NotSupportedError("NAT interface marks")` and the second as
  `raise NotSupportedError("1:1 NAT uplinks")`; a driver that set the marks or the 1:1 switch
  from a rule write stops and refuses while they are missing. A released driver without them no
  longer passes `isinstance`.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P14; PR #124.
- **protocol members** `testprotocols.nat_rules:NatRules.set_one_to_one_rules`,
  `set_one_to_many_rules`, `set_port_forwarding_rules` (released on `ApplianceNat`) — narrowed,
  effective at once: `set_one_to_one_rules` no longer switches 1:1 translation on, and the
  three writes no longer set a NAT mark; none is refused over the per-uplink 1:1 switch
  (`get_one_to_one_uplink_states`) or over a NAT mark (`get_nat_interface_marks`): each is a
  setting of its own, written by `set_one_to_one_uplink_enabled` and `set_nat_interface_marks`
  alone, and the device's reply to the rule decides. `set_one_to_one_uplink_enabled(uplink,
  False)` and the removal of a mark are allowed whatever rules are held, and change no rule.
  Migration: as *Consumer action* states.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P14; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P12; PRs #124, #132.
- **protocol members** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_config`,
  `set_vpn_config` — `get_vpn_config` takes the opt-in selector *form* (`Literal["legacy",
  "current"] = "legacy"`) and returns `SiteToSiteVpnConfig | None`, declared by two overloads,
  the legacy one marked `deprecated(..., category=None)`; `set_vpn_config` takes
  `SiteToSiteVpnConfig | None`. Migration: `get_vpn_config`, add *form* and both overloads, or
  return the legacy form and refuse `"current"` per value (`NotSupportedError`, naming the
  migration); `set_vpn_config`, implement `None`, or `raise NotSupportedError("no overlay
  participation")`. `None` removes the overlay participation: the role, the hub entries, and
  what a write of this member put inside the participation, a removed entry whole, the settings
  no read reports included (the proposal's Design delta of 2026-12-25, (a)). Writing back `None`
  where none is held sends nothing. A released driver keeps working through the legacy form.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4; PR #132.
- **enum member** `testprotocols.models:ProbeVerdict.PENDING` — renamed `ProbeVerdict.NO_RESULT`
  (value `"no_result"`): the device reports no current result for the probe, whether it has not
  produced its first one or does not run. `ProbeVerdict.PENDING` was never released. Migration:
  a driver of `ReachabilityProbe` reads `NO_RESULT` where it read `PENDING`, and never derives
  the verdict from `ProbeConfig.enabled`.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P9; PR #132.
- **parameters** `testprotocols.aaa_client:AaaClient.add_server`, `update_server` — each takes
  `enabled`: `add_server(..., *, enabled: bool = True)` registers the server switched off with
  `enabled=False`, `update_server(name, ..., enabled: bool | None = None)` switches it, `None`
  changing nothing. A structural protocol is met only by an implementer that accepts the new
  keyword. Migration: accept `enabled` on both members; refuse `False` per value
  (`NotSupportedError`) before anything is sent where the family has no switch on a server.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P15; PR #132.
- **protocol members** `testprotocols.ntp_config:NtpConfig.get_ntp_enabled`, `set_ntp_enabled` —
  new mandatory members: the switch of the device's NTP client, `bool | None` (`None` where the
  family's cited pages establish that it has none, the write refusing), written by itself: a
  server write no longer switches the client and is no longer refused while it is off.
  Migration: implement them, or stub both as `raise NotSupportedError("NTP client switch")`
  where the cited pages neither show the switch nor establish its absence; a driver that
  switched the client on with a server write stops doing so. A released driver without them no
  longer passes `isinstance`.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P15; PR #132.
- **enum member** `testprotocols.models.switch:NtpSyncStatus.DISABLED` — renamed
  `NtpSyncStatus.NOT_RUNNING` (value `"not_running"`): synchronisation does not run, the client
  is switched off or no server is held; the switch is read from `NtpConfig.get_ntp_enabled` and
  the servers from `get_ntp_servers`. `NtpSyncStatus.DISABLED` was never released. Migration: a
  driver of `NtpConfig` reads `NOT_RUNNING` where it read `DISABLED`.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P15; PR #132.
- **protocol member** `testprotocols.port_link:PortLink.set_port_enabled` — a new mandatory
  member of a protocol this release adds: switches the port named as `PortStatus` lists it off
  (`False`) or on (`True`), and nothing else (`KeyError` for a port `PortStatus` does not
  list); paired read `PortStatus.get_port_status(port).admin_enabled`. No released version
  carries `PortLink`, so a consumer of a released version has nothing to do. Migration, for a
  driver written against `main`: implement it, or stub it as `raise NotSupportedError("port
  administrative state")` where the family's port has no such setting or its read is not
  established; where `RoutedInterfaces` or `SwitchPorts` reaches the same setting, send the
  write and state the shared place. Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P16,
  `docs/proposals/2026-12-24-driver-rules.md` P5; PRs #132, #141.
- **protocol member** `testprotocols.devices.cpe_gateway:CpeGatewayDevice.port_link` — a new
  capability of an archetype this release adds, composing `PortLink` (`set_port_link`,
  `get_port_link`, `set_port_enabled`). No released version carries `CpeGatewayDevice`, so a
  consumer of a released version has nothing to do. Migration, for a driver written against
  `main`: compose `port_link`, each member implemented or stubbed as
  `raise NotSupportedError` where the family's pages do not show the setting.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P16; PR #132.
- **protocol members** `testprotocols.first_hop_security:FirstHopSecurity.get_dhcp_snooping`,
  `get_dai` — new mandatory members on a released capability: `get_dhcp_snooping(scope, vlan=None)`
  and `get_dai(scope, vlan=None)` return `True` when the setting `set_dhcp_snooping` or `set_dai`
  writes is switched on at that scope and VLAN, `False` otherwise; per VLAN the read is that
  VLAN's own setting, a global setting that is off playing no part in it; `PER_VLAN` with
  `vlan=None` is a caller error (`ValueError`), raised before any per-value refusal. The two
  writes name them as their paired reads. Migration: implement both, or stub them as
  `raise NotSupportedError("DHCP snooping read")` and
  `raise NotSupportedError("Dynamic ARP Inspection read")` where the family's plane publishes no
  read of the setting.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P18; PR #132.
- **protocol member** `testprotocols.devices.sdwan:SdwanApplianceDevice.wan_admin` — a new
  capability of a released archetype, composing `WanLinkAdmin` (`bring_wan_down`,
  `bring_wan_up`): each switches an uplink's own setting off or on, the uplink named as
  `WanUplinks.get_uplinks()` reports it, read back as `WanUplinks.get_uplink(uplink).admin_enabled`;
  a family whose uplink has no such setting refuses both (`NotSupportedError`) before anything
  is sent. Every reviewed appliance family holds the setting, so the 2026-06-12 move in
  `SPLITS.md` is reversed for the appliance (its 2026-12-22 note); link impairment stays the
  traffic controller's job. The archetype gate asserts the attribute where it asserted its
  absence. A released appliance driver without it no longer passes `isinstance`. Migration:
  compose `wan_admin`: implement `bring_wan_down` and `bring_wan_up`, or add the two stubs
  raising `NotSupportedError`.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P17; PR #132.
- **protocol member** `testprotocols.wifi_bss:WifiBss.set_access_point_enabled` — a new mandatory
  member on a released capability: `set_access_point_enabled(name, enabled)` switches the access
  point that serves the network name *name* on or off, keeping the BSS's other settings and its
  own switch (`set_enabled`), the paired write of `WifiBssConfig.access_point_enabled`; paired
  read `get_bss_config(name).access_point_enabled`; `KeyError` if no BSS with that name exists.
  A family with one switch per BSS refuses `False` per value (`NotSupportedError`) before
  anything is sent, and `True` there sends nothing. A released driver without it no longer
  passes `isinstance`. Migration: add `set_access_point_enabled`; refuse `False` per value where
  the family holds one switch per BSS; the older CPE archetype adds the stub
  `raise NotSupportedError("access point switch")`.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P18; PR #132.
- **protocol member** `testprotocols.packet_filter:PacketFilter.set_rule_enabled` — a new
  mandatory member on a released capability: `set_rule_enabled(chain, name, enabled)` switches
  the rule *name* in *chain* on or off in place, without removing it, and it keeps its place in
  the evaluation order and its other values; paired read `get_rule(chain, name).enabled`;
  `KeyError` if no rule with that name exists in *chain*. *chain* is the bare `Chain`, as for
  `get_rule_counter_values`. A family whose rules have no switch refuses `False` per value
  (`NotSupportedError`) before anything is sent, and `True` there sends nothing; where a family
  changes a rule's state only by removing the rule and adding it again, the driver carries the
  rule's other values and its place across and states the window in its `lossy:` line. Every
  implementer of `PacketFilter`, `Firewall` included, is reached. A released driver without it
  no longer passes `isinstance`. Migration: implement it, or add the stub
  `raise NotSupportedError("rule switch")`; the client, infrastructure and WAN device types and
  the older CPE archetype add the stub until their families are reviewed.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P11; PR #132.
- **protocol member** `testprotocols.firewall_zones:FirewallZones.set_zone_enabled` — a new
  mandatory member on a released capability: `set_zone_enabled(name, enabled)` switches the zone
  *name* on or off, keeping its members and defaults, and writes the zone's own switch only;
  paired read `get_zone(name).enabled`; `KeyError` if no zone with that name exists. A family
  whose zones have no switch refuses `False` per value (`NotSupportedError`) before anything is
  sent, and `True` there sends nothing. The deprecated `create_zone` delegates a `Zone` with
  `enabled=False` to it right after `add_zone`, before any interface or network is added, so
  the zone is never on with members, where it refused that zone per value. A released driver without it no longer
  passes `isinstance`. Migration: implement it, or add the stub
  `raise NotSupportedError("zone switch")`; the older CPE archetype adds the stub.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P11; PR #132.
- **protocol member** `testprotocols.firewall_zones:FirewallZones.set_forwarding(enabled)` — a
  new keyword-only parameter `enabled: bool = True`, the pair's own switch
  (`ZonePolicy.enabled`): `False` writes the pair held switched off (created so, or a held pair
  switched off), `True` writes it on. A family whose pairs have no switch refuses `False` per
  value; on a family that holds one switch for both directions of a pair, the write sets that
  one switch, which both directions read. A released caller that does not pass it writes the
  pair on (see *Consumer action*). A structural protocol is met only by an implementer that
  accepts the new keyword. Migration: accept `enabled`; refuse `False` per value
  (`NotSupportedError`) where the family's pairs have no switch.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P11; PR #132.
- **behaviour** a removal that was refused is sent — the removal takes the object whole,
  settings no read reports included, and is refused only where the family cannot remove the
  object or where the result would not read back; an object elsewhere that only names it does
  not block it. No signature changes. Per capability, the member and its migration (a removal
  that was refused is sent): `testprotocols.static_routes:StaticRoutes.remove_static_route`,
  also over an entry the read raises over; `testprotocols.bgp:Bgp.set_bgp_config` and
  `testprotocols.ospf:Ospf.set_ospf_config` with `None`;
  `testprotocols.routed_interfaces:RoutedInterfaces.remove_interface`, also while an OSPF area
  or a DHCP server names the interface, and `set_interface` with an empty address (refused
  only where a redundancy group is nested in the address, naming
  `GatewayRedundancy.remove_group`);
  `testprotocols.gateway_redundancy:GatewayRedundancy.remove_group`;
  `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp` with `DhcpMode.DISABLED`;
  `testprotocols.firewall_zones:FirewallZones.delete_zone` and `remove_forwarding` (its
  refusal on a family that holds a pair as one object for both directions stays);
  `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules` with the empty list;
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config` with `None`;
  `testprotocols.switch_vlans:SwitchVlans.delete_vlan`, also while a port, a routed interface
  or a binding names the VLAN; `testprotocols.appliance_vlans:ApplianceVlans.delete_vlan`, the
  last LAN VLAN included, a rejection reported as one;
  `testprotocols.reachability_probe:ReachabilityProbe.remove_probe`, also while a static route
  follows the probe. Proposal `docs/proposals/2026-12-24-driver-rules.md` P2; PR #141.
- **behaviour** a whole-list write, and two held entries of one key — a write whose list
  leaves out a key the device holds twice is sent and removes both entries, the empty list
  included; one that keeps the key is refused per value (`NotSupportedError`), naming the
  entries, except where the two have exactly the form a cut-off write of the same function
  leaves: the next write completes those, in favour of the entry asked for, and so it does one
  held object of that form that the record cannot state. Where the read raises over any other
  entry, a non-empty list raises the same no-acknowledgement error and the empty list is sent
  and removes it. An entry of another function of the same device list, and one the driver's
  docstring leaves out by design (an NTP server learnt from DHCP), is left as held. No signature
  changes. Per capability, the member and its
  migration (a clear or a repair that was refused is sent): `testprotocols.nat_rules:NatRules`
  (every list write), `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp` and
  `testprotocols.appliance_vlans:ApplianceVlans.set_vlan` (the DHCP reservations),
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions`,
  `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules`,
  `testprotocols.switch_qos:SwitchQos.set_rules`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_uplink_selection`,
  `testprotocols.content_filtering:ContentFiltering.set_url_patterns`; for the entries the
  read raises over and those left as held, also `ContentFiltering.set_blocked_categories` and
  `set_url_rules`, `testprotocols.l3_firewall:L3Firewall`,
  `testprotocols.l7_firewall:L7Firewall`, `testprotocols.ntp_config:NtpConfig.set_ntp_servers`
  and `testprotocols.syslog_config:SyslogConfig.set_syslog_servers` (on the two server lists
  two held entries of one key still make the read raise, and the empty list is sent). Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P3; Proposal
  `docs/proposals/2026-12-25-syslog-transport.md` P1; PRs #141, #151.
- **behaviour** a read reports every object it can report truthfully — a setting the record
  has no field for is no obstacle: the object is reported, and the driver's docstring names
  the setting; a match condition with no field is named in *unreported_matches* (*Added*); who
  created an object plays no part. A read raises only where a reported field would be false,
  or where two objects differ only in something unreported. No signature changes. Migration,
  per capability: report the entries that were left out and drop the raise over the rest of
  the read: `testprotocols.static_routes:StaticRoutes.list_static_routes` (the raise stays for
  a second ranking, a health check the record cannot name, and a second tag or one with a type
  qualifier); `testprotocols.traffic_shaping:TrafficShaping.get_shaping_rules`, and its rate
  limits, which a burst size no longer makes unreadable;
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_uplink_selection`;
  `testprotocols.l3_firewall:L3Firewall` and `testprotocols.l7_firewall:L7Firewall` (every
  rule read); `testprotocols.nat_rules:NatRules` (every list read);
  `testprotocols.switch_qos:SwitchQos.get_rules`;
  `testprotocols.packet_filter:PacketFilter.list_rules` and `get_rule`;
  `testprotocols.syslog_config:SyslogConfig.get_syslog_servers`;
  `testprotocols.content_filtering:ContentFiltering.get_url_patterns` (raises naming the
  entry, where it refused the whole read) and `get_blocked_categories` (states that it reads
  the categories `ContentCategory` has a word for, and raises where only part of one word's
  categories is blocked). On a write, a rule equal to a held one keeps that rule and its
  conditions, and a rule that names a condition no held rule carries is refused per value.
  Proposal `docs/proposals/2026-12-24-driver-rules.md` P4; Proposal
  `docs/proposals/2026-12-25-syslog-transport.md` P1; PRs #141, #151.
- **behaviour** a setting two functions reach is sent by both, and a setting shared beyond the
  managed object is written — neither function is refused over the other; both reads agree
  afterwards, and the driver's docstring states the shared place. No signature changes.
  Migration, per capability: drop the refusal and state the shared place: an overlay
  advertisement whose list is `BgpConfig.advertised_networks`
  (`testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config`,
  `testprotocols.bgp:Bgp.set_bgp_config`); the login order and the server order
  (`testprotocols.operator_login:OperatorLogin.set_login_order`,
  `testprotocols.aaa_client:AaaClient.set_server_order`); an accounting port while login
  accounting is one switch for every server (`AaaClient.add_server`, `update_server`); the
  administrative state of a port (`testprotocols.port_link:PortLink.set_port_enabled`,
  `testprotocols.switch_ports:SwitchPorts.set_port`,
  `testprotocols.routed_interfaces:RoutedInterfaces.set_interface`) and of an overlay's tunnel
  interface (`set_interface`, `set_vpn_config`); outbound translation
  (`testprotocols.firewall_zones:FirewallZones.set_zone_defaults`,
  `testprotocols.nat_rules:NatRules.set_outbound_rules`, `set_uplink_translation`); a
  static-route field the family holds per route
  (`testprotocols.static_routes:StaticRoutes.add_static_route`). `set_bgp_config` and
  `testprotocols.ospf:Ospf.set_ospf_config` write a setting whose reach goes beyond the managed
  object, where they refused it (a router ID that BGP and OSPF read as one setting has one
  writer instead, `Bgp.set_device_router_id`). A flag that would not read back stays refused.
  Proposal `docs/proposals/2026-12-24-driver-rules.md` P1, P5; PR #141.
- **behaviour** which error — a write that would keep or change an object its read raises over
  raises the same no-acknowledgement error; where a held entry cannot be read and may be the one
  named, the call raises that error and never `KeyError`. Two exceptions: what a cut-off write
  of the same function left is completed, and
  `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp` or
  `testprotocols.appliance_vlans:ApplianceVlans.set_vlan` in server mode is sent over a held
  option that differs from the field that states its code, sets the field and removes the option
  (the read raises). For `set_interface_dhcp` the second exception also covers the pool's own
  fields: over a held range bound, mask, gateways or DNS server list the read raises over, a
  write in server mode is sent and sets the value asked for (migration: send it, do not raise).
  No signature changes. Migration, per capability: raise the no-acknowledgement error where
  `NotSupportedError` or `KeyError` was raised:
  `testprotocols.static_routes:StaticRoutes.add_static_route` and `remove_static_route`,
  `testprotocols.content_filtering:ContentFiltering.get_url_patterns`,
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions` over an exclusion whose exit
  cannot be stated, `testprotocols.reachability_probe:ReachabilityProbe.set_probe` over a probe
  whose schedule `ProbeSchedule` cannot state,
  `testprotocols.routed_interfaces:RoutedInterfaces.set_interface` over an address row the read
  raises over, `testprotocols.appliance_vlans:ApplianceVlans.set_vlan` of an id held on two
  parent interfaces, `testprotocols.access_lists:AccessLists.set_bound_list` of a name over a
  slot that holds several lists or a line the read cannot state,
  `ContentFiltering.read_url_rules`, `get_url_rules` and `set_url_rules` where one text is held
  with two matches, `ContentFiltering.get_url_patterns` and `set_url_patterns` where a list the
  member does not own is evaluated before or among its patterns, the URL and firewall rule
  members where two rules hold one marked name,
  `testprotocols.firewall_zones:FirewallZones.set_zone_firewall_enabled(True)` where several
  held profiles hold the zone pairs. Proposal `docs/proposals/2026-12-24-driver-rules.md` P7,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P6; PRs #141, #144.
- **protocol member** `testprotocols.switch_qos:SwitchQos.get_port_rules` — a new mandatory
  member, `get_port_rules(port) -> list[PortQosRule]`: the rules of every list bound to the port
  or to the whole switch that act on it, in the order the device evaluates them, each with
  whether `set_rules` manages it. A rule or an order it cannot state makes that port's read
  raise the no-acknowledgement error. Migration: implement it, or stub it as `raise
  NotSupportedError("SwitchQos.get_port_rules")` where the family has no read of what applies to
  a port. Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P4; PR #144.
- **protocol member** `testprotocols.switch_qos:SwitchQos.set_rules` — the member manages one
  list and leaves every other list as held. With a non-empty rule list, where a port of the
  requested scope holds another list, and the managed one could take effect there only by
  replacing it, the write is refused per value (`NotSupportedError`), naming the port and that
  list, nothing sent; an empty list, and a scope the managed list already holds, are sent. Old
  shape: the write could displace the other list. The signature is unchanged. Migration: read
  what the ports hold before the first write and refuse, naming the way out, a port list without
  that port, or saying that there is none where the other list is bound to the whole switch.
  Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P4; PR #144.
- **protocol members** `testprotocols.aaa_client:AaaClient.add_server`, `update_server` — a new
  keyword `acct_secret: str | Secret | None = None`, the secret for accounting where it is
  another one than *secret*. `None` writes *secret* for both in `add_server`, and in
  `update_server` changes nothing of its own. A released driver still passes `isinstance`, but a
  call passing `acct_secret` to it raises `TypeError`. Migration: accept it, refuse any value
  but `None` per value where the family holds one secret, treat `UNREADABLE` as malformed
  (`ValueError`), and fill `AaaServerConfig.acct_secret` on a read. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P12; PR #144.
- **enum members** `testprotocols.models:AccessPolicyType.MAC_AUTH`, `DOT1X_OR_MAC_AUTH`,
  `BLOCKED`, `AggregationMode.PAGP` — values
  `testprotocols.port_security:PortSecurity.set_access_policy` and
  `testprotocols.link_aggregation:LinkAggregation.set_group` take. Writing an access policy type
  takes away every form of access control the type does not name, a held combination no member
  names makes the read raise, and an allow list, a limit or *sticky* the family cannot hold
  beside the type is refused per value. Migration: map each value to the device's form on the
  read and the write, and refuse on a write what the family cannot hold. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P1, P3; PR #144.
- **fields** `testprotocols.models:SwitchPort.allows_no_vlan`, `DhcpReservation.enabled`,
  `DhcpOption.enabled` — defaulted, keyword-only fields a write takes. Migration: fill them on a
  read, instead of raising over a trunk with an empty list or an entry held switched off, and
  refuse on a write the value the family cannot hold (`True` for the first, `False` for the
  others); state in the docstring whether the untagged native VLAN still passes on a trunk with
  an empty list. Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P2, P7; PR
  #144.
- **fields** `testprotocols.models:StaticRoute.discard`, `discard_notice` — a route that drops
  its traffic is read and written instead of making `list_static_routes` raise. Migration: fill
  both on a read, `DiscardNotice.UNSTATED` where neither the configuration nor the documentation
  shows whether the sender is told; take on a write exactly the values the read can give, and
  refuse the others per value; refuse `discard=True` where the family has no such route, and,
  where it cannot hold a discard route beside a next hop for one destination (one route object,
  or one entry, per destination), the add of either while the other is held. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P8; PR #144.
- **docstrings** `testprotocols.models:BgpNeighbor`, `OspfInterfaceSettings`, `SnmpCommunity`,
  `OspfConfig` — the key of each list record is stated (*peer_ip*; *interface* and *area*; the
  community string), and one key twice in one request is a caller error (`ValueError`); area IDs
  are compared by value and read in the dotted form. Migration: raise `ValueError` for a
  repeated key, and report `0.0.0.0` for an area the device prints as `0`. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P15; PR #144.
- **fields and members** `testprotocols.models:PortLinkConfig.speed_mbps`,
  `InterfaceDhcpConfig.gateway`, `testprotocols.operator_login:LoginSource`,
  `OperatorLogin.get_accounting`, `set_accounting`, `testprotocols.models:AaaProtocol`,
  `RemoteLoginAuthKind.OWN_ORDER`, `testprotocols.flow_export:FlowExport` — shapes this release
  adds, changed on `main` before the release; no released version carries the earlier shape, so
  a consumer of a released version has nothing to do. Migration, only for code written against
  `main`: `PortLinkConfig(True, speed_mbps=1000)` becomes `PortLinkConfig(True,
  speeds_mbps=frozenset({1000}))`; `gateway="192.0.2.1"` becomes `gateways=["192.0.2.1"]`, and a
  *network* without a gateway, a `ValueError` before, now means that the pool hands out none;
  `get_accounting(level=None)` becomes `get_accounting(scope=AccountingScope.COMMANDS,
  level=None)`, and the write takes `scope` too; `AaaProtocol`, a `StrEnum` before, is a plain
  `Enum`, so `AaaProtocol.RADIUS` used as text becomes
  `AaaProtocol.RADIUS.value`; on a family whose login order names protocols only,
  `set_login_order(["r1", "r2", LOCAL_ACCOUNTS])` becomes `set_server_order(AaaProtocol.RADIUS,
  ["r1", "r2"])` and `set_login_order([AaaProtocol.RADIUS, LOCAL_ACCOUNTS])`; a line that uses a
  login order of its own reads `OWN_ORDER`, not `UNKNOWN`; `sampling_rate is None` read as
  "every packet" becomes `sampling_rate == 1`. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P5, P6, P9, P10, P11, P13; PR #144.
  *Temporary row: the release PR removes it.*
- **type alias and parameters** `testprotocols.operator_login:LoginSource`,
  `OperatorLogin.get_accounting`, `set_accounting` — the entries a driver written against `main`
  reads and takes. Old shape: `LoginSource = str | LocalAccounts`, `get_accounting(...) ->
  list[str]`, `set_accounting(servers: list[str], ...)`. New shape: `LoginSource = str | ServerById
  | LocalAccounts | DevicePassword | AaaProtocol | NoCheck`, `get_accounting(...) ->
  list[AccountingServer]`, `set_accounting(servers: list[AccountingServer], ...)`, with
  `AccountingServer = str | ServerById | AaaProtocol`. No released version carries the old shape.
  Migration, for each order by itself: report each entry in the form the device stores, a whole
  protocol as its `AaaProtocol` and never as the names of its servers; refuse the form the family
  does not store per value (`NotSupportedError`), naming the form it takes; refuse `NO_CHECK` per
  value where the family has no such entry, and in another place than the last where it takes it
  only there; raise `ValueError` for a `LocalAccounts` value, a `DevicePassword` or `NO_CHECK` given
  to `set_accounting`.
  Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P9, P10; PR #144. `ServerById`
  and `DevicePassword`: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P2, P3; PR
  #162. *Temporary row: the release PR removes it.*
- **protocol members** `testprotocols.ospf:Ospf.list_ospf_processes`,
  `testprotocols.bgp:Bgp.list_bgp_processes`, `Bgp.set_device_router_id` — three new mandatory
  members: `list_ospf_processes() -> list[OspfProcess]` and `list_bgp_processes() ->
  list[BgpProcess]` list every process the device holds, of every routing instance, switched
  off or not; `set_device_router_id(router_id: str | None, *, vrf: str | None = None) -> None`
  is the one writer of the router ID configured outside any one protocol, read by
  `get_device_router_id`. Migration: implement them, or the stubs `raise
  NotSupportedError("OSPF process list")`, `raise NotSupportedError("BGP process list")` and
  `raise NotSupportedError("device router ID")`. A driver without them no longer passes
  `isinstance`. Proposal `docs/proposals/2026-12-25-routing-processes.md` P1, P2, P5; PR #143.
- **parameters** `testprotocols.ospf:Ospf.get_ospf_config`, `Ospf.set_ospf_config`,
  `Ospf.get_ospf_router_id`, `Ospf.get_ospf_neighbors`, `testprotocols.bgp:Bgp.get_bgp_config`,
  `Bgp.set_bgp_config`, `Bgp.get_bgp_router_id`, `Bgp.get_configured_bgp_router_id`,
  `Bgp.set_configured_bgp_router_id`, `Bgp.get_device_router_id`, `Bgp.get_bgp_neighbors`,
  `Bgp.get_learned_routes`, `testprotocols.bgp:BgpWhiteBox.reset_session` — thirteen members
  take the routing instance, `*, vrf: str | None = None` (`None` the driver's default instance, in
  the vocabulary of `RouteEntry.vrf`), and the four of `Ospf` the version: `version: OspfVersion |
  None = None` on the configuration pair, `version: OspfVersion`, required, on the two others
  and with `set_ospf_config(None, ...)`. An `isinstance` check looks at member names only, so a
  driver without the arguments passes it until a test names one; a type checker reports it.
  Migration: one signature satisfies the overloads of the configuration pair; a driver that
  does not reach another instance refuses it per value:
  ```python
  def get_ospf_config(
      self, *, vrf: str | None = None, version: OspfVersion | None = None
  ) -> OspfConfig | None:
      if vrf is not None:
          raise NotSupportedError(f"OSPF process of vrf {vrf!r}")
      ...
  def get_bgp_config(self, *, vrf: str | None = None) -> BgpConfig | None:
      if vrf is not None:
          raise NotSupportedError(f"BGP process of vrf {vrf!r}")
      ...
  ```
  Proposal `docs/proposals/2026-12-25-routing-processes.md` P1 to P3, P5; PR #143.
- **behaviour** one process per call — `testprotocols.ospf:Ospf` and `testprotocols.bgp:Bgp`
  read, write and remove the one process their arguments select, effective at once: the old and
  the new behaviour cannot stand behind one call. Writing an OSPFv3 configuration leaves a held
  OSPFv2 process alone; with both held, `get_ospf_config` without `version` reads OSPFv2 on
  every family; neighbours, learned routes and the BGP configuration never include another
  instance's; two held processes of one key make every read of that key raise the
  no-acknowledgement error naming both. On a family with one BGP process for all instances,
  `set_bgp_config(None)` for the main table is refused while the section of an instance is
  held, a section is refused while no process is held, and so are a section's write with
  another AS number, a new `as_number` that could only be written by removing a process that
  holds a section, and a main-table write whose whole neighbour list would have to hold a
  neighbour of a section. On a family with a process of its own for each instance, each is
  written and removed alone, the main table's too; where the device holds one AS number for all
  of them, a number other than theirs is refused per value. A write or a removal of an OSPFv3
  process that could only be sent by removing the part for another address family is refused per
  value. An OSPFv3 process that holds no address family stays on a removal, and an OSPFv3
  configuration for an instance that holds one such process and none for IPv6 unicast adds the
  address family to it; with two such processes it raises the no-acknowledgement error naming
  both. On a family whose protocols hold no router ID of their own,
  `testprotocols.models:OspfConfig.router_id` reads `""` and the configured BGP router ID
  `None`, and a value is refused per value, naming `set_device_router_id`. Migration: as
  *Consumer action* states. Proposal
  `docs/proposals/2026-12-25-routing-processes.md` P1 to P5; PR #143.
- **field** `testprotocols.models:ProbeConfig.interval_s` — `int | None` where it was `int`
  (never released): `None` is a probe that runs once each time it is started. Migration: a
  driver reads its device's form of one run as `None`, and refuses `None` per value where the
  family has none. Proposal `docs/proposals/2026-12-25-probe-schedule.md` P2; PR #143.
- **protocol members** `testprotocols.syslog_config:SyslogConfig.get_syslog_enabled`,
  `set_syslog_enabled` — new mandatory members: syslog's own switch, the one above the destinations
  of *vrf*. Old shape: no such members; new shape: `get_syslog_enabled(self, *, vrf: str | None =
  None) -> bool | None`
  (`None` where the family's cited pages establish that it has none, the write refusing) and
  `set_syslog_enabled(self, enabled: bool, *, vrf: str | None = None) -> None`, which writes the
  switch only and is sent also
  where the switch governs other logging of the device, which the driver's docstring states.
  Migration: implement them, or stub both as `raise NotSupportedError("syslog switch")` where the
  cited pages neither show the switch nor establish its absence. A released driver without them no
  longer passes `isinstance`. Proposal `docs/proposals/2026-12-25-syslog-transport.md` P3; PR #151.
- **fields** `testprotocols.models:SyslogServer.transport`, `SyslogServer.vrf` — the transport and
  the routing instance of a destination, both part of its key. Old shape: `SyslogServer(host,
  port=514, roles=[])`, every destination read alike or left out; new shape: also `transport:
  SyslogTransport = SyslogTransport.UDP` and `vrf: str | None = None`, keyword-only. Migration: fill
  both on every read; pair held and requested destinations by *host*, *port*, *transport* and *vrf*;
  read `SyslogTransport.UNSTATED` where neither the entry nor a document states the transport, take
  it on a write only where the family documents a form that names none, and keep a held destination
  that reads so (where the form lets a field for the transport be left out, the device may fill one
  in: the read reports it, and the driver's docstring states what is known); refuse per value
  (`NotSupportedError`), before anything is sent, a transport or a routing instance the family has
  no form for, and raise `KeyError` for a *vrf* the device does not hold and `ValueError` for an
  empty *vrf* and a port outside 1 to 65535. The family's own name for the main table is refused per
  value on a write, the message pointing to `None`, and read as `None`. A driver that ignores the
  fields still type-checks, and sends an encrypted destination in clear; one that writes UDP in the
  main table only refuses every other value. Proposal
  `docs/proposals/2026-12-25-syslog-transport.md` P1; PR #151; *proposed as*
  `SyslogServer.transport` without `UNSTATED`, a transport nobody states making the read raise.
- **field** `testprotocols.models:SyslogServer.tls_profile` — the device's own name of the object
  that verifies the server of a `TLS` destination. Old shape: no such field; new shape:
  `tls_profile: str | None = None`, keyword-only, `None` where the entry names none. Migration:
  fill it on a read; before anything is sent raise `ValueError` for a name with another transport
  and for an empty name, `KeyError` for an object the device does not hold, and `NotSupportedError`
  for a name the family's TLS form does not take or a missing one it requires; keep a held `TLS`
  entry without a name that is written back so, also where a name is required; a held entry that
  names an object whose role no document establishes makes the read raise. Proposal
  `docs/proposals/2026-12-25-syslog-transport.md` P2; PR #151.
- **behaviour** the syslog destinations are read and written whole —
  `testprotocols.syslog_config:SyslogConfig.get_syslog_servers`, `set_syslog_servers`, effective at
  once: a read cannot both hide and report an entry. Old behaviour: a driver could leave out a
  destination over another transport or in a routing instance, or report it as an ordinary one; new
  behaviour: the read reports every destination with its transport, *vrf* and the port the device
  uses, and raises the no-acknowledgement error naming the entry where one of them, or the TLS
  object, cannot be stated, save a transport that neither the device nor its documents state, which
  reads `SyslogTransport.UNSTATED`. The write keeps the
  severity and message format of a destination it keeps, sends a new one in a syslog format,
  refuses per value a request whose removals would take a destination it keeps, and does not touch
  syslog's own switch. The signatures are unchanged. Migration: as stated, and name in the driver's
  docstring the settings with no field, the values it sends for them and the part of the network it
  manages. Proposal `docs/proposals/2026-12-25-syslog-transport.md` P1, P3; PR #151; *proposed as*
  the empty list sent on every family: one switch family, which has no form that clears its server,
  refuses it over a held one. The facility and the source have fields of their own: Proposal
  `docs/proposals/2027-01-02-router-settings.md` P4; PR #164.
- **fields** `testprotocols.models:SLAPolicy.max_latency_ms`, `max_jitter_ms`, `max_loss_percent` —
  now `float | None`, default `None`: the policy states no such threshold (released: `float`,
  defaults `150.0`, `30.0` and `10.0`). The record is complete on a write
  (`testprotocols.sdwan_policy_manager:SdwanPolicyManager.configure_sla_policy`): a threshold or a
  condition the request does not state is taken away, and `None` is refused per value, naming the
  field, where the family cannot hold a policy without that threshold. A held word of
  `unreported_conditions` that the request leaves out is refused per value, naming the word.
  `get_sla_policies` reports what the device applies, `None` for a threshold the policy does not
  state, stored or not. A family whose classes are fixed refuses that read whole
  (`NotSupportedError`), as it refuses both writes, so a caller of the read handles the error there.
  A figure outside its limits, or one that is no finite number, is a `ValueError`. Migration: a
  driver reads `None` where the device shows the family's form of an absent threshold, never a
  default, and writes that form, never a figure in its place; a reader handles `None` before a
  comparison or a conversion; a caller that omitted a threshold states it, and a caller that updates
  a held policy builds the write from the read. The type changes without a deprecation period under
  the no-period exception, and the default as a recorded maintainer departure
  (`docs/architecture/precise-types-design.md`, "The no-period exception", the note of
  2026-12-28). Proposal `docs/proposals/2026-12-27-sla-policy-thresholds.md` P1; PR #157.
  ```python
  # Before: 150 ms, 30 ms and 10 % without saying so
  sdwan.configure_sla_policy(SLAPolicy("voice"))

  # After (0.14.0): state the three figures to keep them
  sdwan.configure_sla_policy(
      SLAPolicy("voice", max_latency_ms=150.0, max_jitter_ms=30.0, max_loss_percent=10.0)
  )

  # After (0.14.0): an update of a policy that may hold more starts from the read
  found = next(p for p in sdwan.get_sla_policies() if p.name == "voice")
  sdwan.configure_sla_policy(dataclasses.replace(found, max_latency_ms=100.0))
  ```
- **field** `testprotocols.models:UplinkSelectionRule.when_no_path_meets` — new, `None` by default:
  a rule that `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_uplink_selection` writes
  without it holds no such setting afterwards, where a released call kept a held "drop" or "best
  path" without saying so. Migration: a driver whose device has the setting reports it, writes it
  and takes it away for `None`; every other driver refuses a value per value; a caller builds the
  write from the read. The default is a recorded maintainer departure
  (`docs/architecture/precise-types-design.md`, the note *Added 2026-12-28*, item 3).
  Proposal `docs/proposals/2026-12-27-sla-policy-thresholds.md` P2; PR #157.
  ```python
  # After (0.14.0): a rule changed from the read keeps its action
  rules = [dataclasses.replace(r, preferred_uplink="wan2") for r in sdwan.get_uplink_selection()]
  sdwan.set_uplink_selection(rules)
  ```
- **protocol member** `testprotocols.static_routes:StaticRoutes.list_vrfs` — new mandatory member:
  the routing instances the device holds, `None` for the one the driver works in by default.
  Migration: `return [None]` where the device holds no other instance, else implement it or raise
  `NotSupportedError`. Proposal `docs/proposals/2026-12-27-every-rule-shown.md` P1; PR #155.
- **protocol members** `testprotocols.l3_firewall:L3Firewall.set_outbound_rules`,
  `get_outbound_rules`, `set_inbound_rules`, `get_inbound_rules`, `set_vpn_rules`, `get_vpn_rules`,
  `testprotocols.l7_firewall:L7Firewall.set_rules`, `get_rules`,
  `testprotocols.nat_rules:NatRules.set_one_to_one_rules`, `get_one_to_one_rules`,
  `set_one_to_many_rules`, `get_one_to_many_rules`, `set_port_forwarding_rules`,
  `get_port_forwarding_rules`, `set_outbound_rules`, `get_outbound_rules`,
  `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules`, `get_shaping_rules`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_uplink_selection`,
  `get_uplink_selection`, `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions`,
  `get_vpn_exclusions` — new keyword-only argument `vrf: str | None = None`: the instance whose
  rules the call reads or replaces. Migration: take the argument; a family without rules per
  instance refuses every value but `None` (`NotSupportedError`). Proposal
  `docs/proposals/2026-12-27-every-rule-shown.md` P1; PR #155.
- **protocol member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_policy_routes` — new
  mandatory member: every entry that sends a flow around the routing table, as `PolicyRoute`,
  whoever wrote it. Migration: implement it, or raise `NotSupportedError`. Proposal
  `docs/proposals/2026-12-27-every-rule-shown.md` P3; PR #155.
- **protocol member** `testprotocols.l3_firewall:L3Firewall.get_rule_table` — new mandatory member:
  one device rule table in its own order, as `PolicyTableRule`. Migration: implement it, or raise
  `NotSupportedError` where the device has no such table. Proposal
  `docs/proposals/2026-12-27-every-rule-shown.md` P4, P5; PR #155.
- **protocol member** `testprotocols.firewall_zones:FirewallZones.list_interface_groups` — new
  mandatory member: every named interface group a firewall rule can refer to, as `InterfaceGroup`,
  whose *is_zone* says whether `list_zones` returns it. Migration: implement
  it, or raise `NotSupportedError` where the family holds no such group beside its zones. Proposal
  `docs/proposals/2026-12-27-every-rule-shown.md` P7; PR #155.
- **protocol members** `testprotocols.appliance_vlans:ApplianceVlans.get_vlan`, `delete_vlan`,
  `get_dhcp_leases` — new keyword-only `vrf`. On the first two `vlan_id` takes a default of `None`,
  as it has on `get_dhcp_leases`, and new keyword-only `name` selects a network without a VLAN id;
  exactly one of `vlan_id` and `name` is given (`ValueError`). On `get_dhcp_leases` `vrf` is a
  filter: omitted (`...`) it filters nothing, and `None` is the default instance. `delete_vlan` now
  raises `KeyError` where the VLAN is not held in `vrf`; the released text left that to the
  management plane. Migration: take the arguments; key a VLAN by `(vrf, vlan_id)`, a network without
  an id by `(vrf, name)`; tell an omitted `vrf` of `get_dhcp_leases` from `None` by a private
  sentinel; raise where your plane reports the removal of a missing VLAN as a success. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P2, P3 and its "Design delta (2026-12-27)";
  PR #155.
- **model** `testprotocols.models:VlanConfig.vlan_id` — widened from `int` to `int | None`; `None`
  is a LAN network the device holds without a VLAN id. Changed at once ("The no-period exception").
  Migration: report such a network, or refuse `None` per value. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P3; PR #155.
- **model** `testprotocols.models:PortForwardRule.lan_ip` — widened from `str` to `str | None`;
  `None` is the device itself. Changed at once ("The no-period exception"). Migration: report such a
  rule, or refuse `None` per value. Proposal `docs/proposals/2026-12-27-every-rule-shown.md` P2; PR
  #155.
- **protocol member** `testprotocols.static_routes:StaticRoutes.remove_static_route` — new
  keyword-only `gateway_learned` and `gateway_vrf`, both parts of the key, beside the fields of one
  name on `testprotocols.models:StaticRoute`. Migration: take both; refuse per value what the family
  cannot hold. Proposal `docs/proposals/2026-12-27-probes-and-routes-shown.md` P4, P5; PR #155.
- **protocol members** `testprotocols.reachability_probe:ReachabilityProbe.list_probes`,
  `ReachabilityProbe.get_probe`, `remove_probe`, `get_probe_state` (`name`, `owner`, `probe_id`) —
  `list_probes() -> list[ProbeKey]` returns the key of every ICMP-echo probe the device holds,
  whoever made it, where it returned records and left some out; the three others select by `name`
  and `owner`, or by `probe_id`, exactly one of `name` and `probe_id` given. The capability is
  unreleased, so no period applies. Migration: list the keys, move the raise over an unstatable
  probe to `get_probe`, and take the two arguments. Proposal
  `docs/proposals/2026-12-27-probes-and-routes-shown.md` P1; PR #155.
- **field** `testprotocols.models:ProbeConfig.name` — `str | None` where it was `str`: `None` where
  the device holds no name for the probe. Migration: read `None`, never a made-up name. Proposal
  `docs/proposals/2026-12-27-probes-and-routes-shown.md` P1; PR #155.
- **field** `testprotocols.models:RedundancyGroup.kind` — a required keyword-only `RedundancyKind`,
  part of the group's key; a construction without it raises `TypeError` (a further case of the
  departure of 2026-12-11). Migration: fill the kind the device holds, and give an anycast gateway
  the role `RedundancyRole.ACTIVE_ACTIVE` where the driver reported `PRIMARY`. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P1; PR #155.
- **protocol members** `testprotocols.gateway_redundancy:GatewayRedundancy.get_group`,
  `get_group_status`, `remove_group` (`kind`, `family`) — the kind and the address family join the
  key. `get_group` takes `kind` with a protocol default and `family: IpFamily = IpFamily.V4`; the
  two others, new in this release, require both. Migration: take the arguments, refuse per value a
  kind or a family the device or the driver does not cover, and detect an omitted `kind` with a
  private sentinel. Proposal `docs/proposals/2026-12-27-lan-and-routing-records.md` P1; PR #155.
- **protocol members and fields** `testprotocols.aaa_client:AaaClient.list_servers`, `get_server`,
  `update_server`, `remove_server`, `test_server_reachable`, `add_server`, `get_server_order`,
  `set_server_order`, `testprotocols.models:AaaServerConfig.name` — every server the device holds is
  an entry, effective at once under the no-period exception
  (`docs/architecture/precise-types-design.md`). Old shape: `name: str`, the four selecting members
  take `name` alone, and a server without a name, a further server of a named entry and one private to
  a server group were left out or made the read raise; new shape: `name: str | None`, `None` where the
  server has no name of its own, with `server_id`, `held_in`, `vrf` and `group_vrfs` (*Added*); the four
  members take `name: str | None = None` and the keyword-only `server_id: str | None = None`, exactly
  one of them (`ValueError` otherwise); `add_server` takes the keyword-only `vrf: str | None = None`. A
  *name* two held servers carry is refused per value, naming their *server_id*. An order holds a
  server without a name, and each of two of one name, as a `ServerById`. Migration: report every
  server and fill *server_id* on each; select by it; refuse a *vrf* the family's server entry has no
  form for, and a change or a removal of a server with *held_in* where the family documents no such
  write. Proposal `docs/proposals/2026-12-27-servers-channels-bindings.md` P1; PR #155. The order:
  Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P3; PR #162.
- **field and protocol members** `testprotocols.models:NtpServer.vrf`,
  `testprotocols.ntp_config:NtpConfig.get_ntp_servers`, `set_ntp_servers` — an NTP server is identified
  by *host* and *vrf* together, and both members cover every routing instance, effective at once. Old
  behaviour: a server of another instance was left out of the read, or read as one of the main table,
  and kept by the write; new behaviour: it is reported with its *vrf*, and a list that leaves it out
  removes it. The same *host* and *vrf* twice in a request is a `ValueError`. Migration: fill *vrf* on
  every read; pair by *host* and *vrf*; refuse per value a *vrf* the family has no form for, a second
  instance of one host where the family identifies a server by its host alone, and a request whose
  removal would also take a server it keeps. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P2; PR #155.
- **field and protocol member** `testprotocols.models:LinkAggregationGroup.mode`,
  `testprotocols.link_aggregation:LinkAggregation.list_groups` — every group is reported, one without a
  member port included, effective at once under the no-period exception. Old shape: `mode:
  AggregationMode = AggregationMode.LACP`, a group without a port left out or read as `LACP`; new
  shape: `mode: AggregationMode | None = AggregationMode.LACP`, `None` where the group has no port and
  the family holds the mode on the ports. Migration: report such a group, with `None` only there;
  accept any *mode* the family has for a group without a port and create the group; raise `ValueError` for `None` with
  a member port; a family that holds the mode on the group refuses `None` per value. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P3; PR #155.
- **protocol members** `testprotocols.syslog_config:SyslogConfig.get_syslog_servers`,
  `set_syslog_servers`, `get_syslog_enabled`, `set_syslog_enabled` — the destinations and the switch of
  every routing instance or segment. Old behaviour: the destinations of one segment, and one switch
  without an argument; new behaviour: a segment is a *vrf*, the list is the whole list, and the two
  switch members take the keyword-only `vrf: str | None = None`. Migration: report the destinations of
  every segment with its name as *vrf*, remove those the list leaves out, read and write the switch of
  the segment named, and refuse a *vrf* per value where the device holds one switch. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P4; PR #155.
- **enum member, field and protocol members** `testprotocols.models:SyslogRole.NONE`,
  `testprotocols.models:SyslogServer.other_messages`, `SyslogServer.roles`,
  `testprotocols.syslog_config:SyslogConfig.get_syslog_servers`, `set_syslog_servers` — a destination
  that receives other messages than those of a role, or none, is reported and replaced like any other,
  effective at once. Old behaviour: it was left out of the read and kept by the write; new behaviour:
  a role is listed only where the destination receives all of it, *other_messages* names the rest in
  the device's words, and `[SyslogRole.NONE]` says that no role is received in full; *roles* is never
  empty in a read. Migration: fill both; write a word where the family's form can state it, and refuse
  any other per value unless the held destination carries it; raise `ValueError` for `NONE` beside
  another role; a family with no selection per destination refuses `NONE` and any word. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P5; PR #155.
- **enum member and protocol members** `testprotocols.models:BindingSource.UNKNOWN`,
  `testprotocols.models:FhsBinding.source`,
  `testprotocols.first_hop_security:FirstHopSecurity.get_dhcp_bindings`, `set_dai` — an entry whose
  source the device does not give, or gives in a word the driver does not recognise, reads `UNKNOWN`
  (released: `DYNAMIC_SNOOPING`, a guess). Migration: always set *source*; raise `ValueError` for
  `set_dai(binding_source=BindingSource.UNKNOWN)` before anything is sent. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P6; PR #155.
- **behaviour** one key twice in a request — where the contract states the key of a list, a request
  with two entries of one key is a caller error (`ValueError`) on every family, naming the key, and
  nothing is sent. The lists: `testprotocols.models:NtpServer`, `SyslogServer`, `DhcpReservation`,
  `DhcpOption`, `OneToOneNatRule`, `OneToManyNatRule` with its forwards, `PortForwardRule`,
  `QosRule`, `ShapingRule`, `UplinkSelectionRule`, `VpnExclusion` and `UrlPattern`. The keys do not
  change, and *prefer*, *roles* and an exclusion's exit take no part in them. Three refusals stay
  per value (`NotSupportedError`): an entry twice in a list whose key the contract does not state,
  two keys of the contract that the family's device can hold only as one entry, and a list that
  keeps a key the device holds twice. Migration: check the request for a repeated key before every
  other refusal and before any read, and raise `ValueError`; keep `value_not_supported` for the
  three cases above. no proposal: the maintainer's decision of 2026-12-27
  (`docs/proposals/2026-12-24-driver-rules.md`, Design delta of that date); PR #154.
- **field** `testprotocols.models:AaaServerConfig.acct_port` — the RADIUS accounting port the device
  holds for the server, its default included, also while login accounting is off or was never asked
  for; `None` only where the device holds none. Whether operator sessions are accounted is read by
  `testprotocols.operator_login:OperatorLogin.get_accounting`. Migration: report the held port and
  do not derive `None` from the accounting switch. Changed at once: the released `None` stood for two
  situations, accounting off and no port held, and on 1 of the 8 reviewed router families it came
  from a switch for the whole device, so it was silently wrong there; no `testoperations` operation
  reads the field. no proposal: the maintainer's decision of 2026-12-27 (`GAPS.md`, 2026-12-25);
  PR #154.
- **field** `testprotocols.models:AccessPolicy.max_macs` — `None` means no limit: a write of `None`
  removes a held limit, and is refused per value where no form to remove it is documented (released:
  no meaning stated). Migration: send the family's documented form that removes the limit, or refuse
  `None` over a held limit; never leave the limit in place without an error. no proposal: the
  maintainer's decision of 2026-12-27; PR #154.
- **protocol member** `testprotocols.traffic_shaping:TrafficShaping.set_uplink_bandwidth`
  (`down_burst`, `up_burst`) — two new keyword-only arguments, `LimitBurst | None = None`: the
  burst of each direction's limit. `None` asks for the device's own burst and removes one the read
  reported, also where the rate stays the same. A burst for a direction whose rate is `0` is a
  `ValueError`.
  Migration: take both; a family without a burst for a direction refuses any value but `None` there
  (`NotSupportedError`), also where it holds one for the other direction. `get_uplink_limits`
  reports each burst with its rate, and `get_global_client_limit` reads `None` in both. Proposal
  `docs/proposals/2026-12-27-burst-size.md` P2; PR #156.
- **protocol members** `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules`,
  `get_shaping_rules` — a burst held with a rule's limit is reported as `ShapingRule.limit_burst`,
  and the write sets it: `None` removes one the read reported, where some drivers kept it at a
  changed limit. Effective at once, since `None` cannot mean both "keep" and "the device's own"; the
  signatures are unchanged. Migration: fill the field; refuse per value an amount or a rate the
  family does not hold, one it could only hold rounded, and one amount without another that its form
  needs; send a value outside the documented range, since the device decides on it; raise
  `ValueError` for a burst without a limit, a negative amount, a record with every field `None`, and
  a `BurstRate` with a *kbps* or *window_ms* below 1 or a negative *threshold_kbps*; a family
  without a burst refuses any value but `None` (`NotSupportedError`). A burst the record cannot
  state is kept by a write that keeps the rule, does not make the read raise, and is named in a
  `lossy:` line; a burst in the request replaces it. A family whose form requires a burst, and which
  documents none of its own, writes the figure its driver's docstring states, and the read gives it
  as a stated burst. Proposal `docs/proposals/2026-12-27-burst-size.md` P1; PR #156.
- **protocol member** `testprotocols.device_lifecycle:DeviceLifecycle.commit_image()` — new
  mandatory member: keeps the activated image the device runs, on a family that takes it back
  otherwise. `finalize_boot` does not commit. Migration: a family that asks for a commit moves it
  here, out of `finalize_boot` where it stood there; every other family raises `NotSupportedError`.
  Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P11; PR #162.
- **protocol members** `testprotocols.device_lifecycle:DeviceLifecycle.activate_image`,
  `rollback_image` — each takes the keyword-only `restart: bool = False`: `False`, the image takes
  effect at the next reset, as before; `True`, the call restarts the device at once and records the
  baseline `wait_for_boot` compares with. Migration: accept the argument; a family with one of the
  two forms only refuses the other per value (`NotSupportedError`), naming the one it has. A family
  whose only activation restarts the device realises `upgrade_firmware` as `stage_image` and
  `activate_image(..., restart=True)`. Proposal `docs/proposals/2027-01-01-router-state-as-found.md`
  P11; PR #162.
- **protocol member** `testprotocols.operator_login:OperatorLogin.get_login_after_refusal() ->
  AfterRefusal` — new mandatory member: whether a login goes on to the next entry after a server
  refused the operator (`ENDS` or `NEXT_ENTRY`). Migration: return what the family's pages say, and
  raise `NotSupportedError` where they do not. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P2; PR #162.
- **type aliases and protocol members** `testprotocols.operator_login:LoginSource`,
  `testprotocols.operator_login:AccountingServer`,
  `testprotocols.aaa_client:AaaClient.get_server_order`, `set_server_order` — an order can hold a
  `ServerById`, and a login or authorization order the sources `LocalAccounts.ALSO_AFTER_REFUSAL`,
  `LocalAccounts.LOCAL_LOGINS_ONLY` and `DevicePassword.PRIVILEGED`. `ALSO_AFTER_REFUSAL` and
  `PRIVILEGED` belong in a login order only, the first never as its first entry, and
  `LOCAL_LOGINS_ONLY` in a command-authorization order only; anywhere else each is a `ValueError`,
  which a driver raises before anything is sent. `get_server_order` returns
  `list[str | ServerById] | None` (was: `list[str] | None`), and *names* of `set_server_order` is
  `list[str | ServerById]` (was: `list[str]`). Old behaviour: an order with a server without a name, or with one of these sources, made the read raise. New behaviour: it is
  read, and written back. Migration: report a server without a name, and each of two servers that
  carry one name, as `ServerById(server_id)`; accept one on a write, `KeyError` for an identifier
  the device does not hold; refuse a source the family does not have per value. On a family where a
  refusal goes on to the next entry, local accounts behind another entry read `ALSO_AFTER_REFUSAL`,
  and `LOCAL_ACCOUNTS` there is refused per value. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P2, P3; PR #162.
- **field** `testprotocols.models:BgpPeerStatus.remote_as` — `int` becomes `int | None`, at once
  under the no-period exception (`docs/architecture/precise-types-design.md`). Old behaviour: the AS
  number, `0` invented where the report gave none. New behaviour: the number as reported, `None`
  where the report gives none, a configured neighbour it leaves out included. Migration: return
  `None` in place of an invented number. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P6; PR #162.
- **model** `testprotocols.models:MemoryUtilization` — `shared_bytes`, `cache_bytes` and
  `available_bytes` are each `None` by itself where the device does not print the figure
  (`free_bytes` is always a number), at once (`docs/proposals/README.md`, "Change at once"). Old
  behaviour: the three reported together or not at all. New behaviour: each figure the device prints
  is reported, and an estimate of what can be allocated is `available_bytes`, never `free_bytes`.
  Migration: fill the figures the device prints and leave the others `None`. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P10; PR #162.
- **parameter** `testprotocols.pcap_capture:PcapCapture.start_capture(duration_s)` — keyword-only,
  `int | None = None`: the time after which the device ends the capture by itself. Migration: accept
  it; refuse a value per value where the family's capture has no time limit, and `None` where it
  always ends by itself; a value below 1 is a `ValueError`. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P9; PR #162.
- **parameter** `testprotocols.aaa_client:AaaClient.update_server(acct_port)` — takes
  `NO_ACCOUNTING` beside a number and `None`: the server's accounting port is taken away. Migration:
  send the family's removal form, or refuse the value per value where its entry always has an
  accounting port; an entry that holds none is left as it is, and nothing is refused.
  Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P8; PR #162.
- **models** `testprotocols.models:SnmpCommunity`, `ManagementBinding`, `FlowExportConfig`,
  `PortLinkConfig` — a defaulted field more on the first three (`view` and `sources_cover`; `line`;
  `source_interface`), and a port with negotiation off and no speed or duplex on the last.
  Migration: report each where the device holds it, and refuse a value the family cannot hold per
  value; read `auto_negotiate=False` alone in place of raising. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P1, P4, P5, P7; PR #162.
- **docstrings** `testprotocols.static_routes:StaticRoutes.add_static_route`, `remove_static_route`,
  `testprotocols.reachability_probe:ReachabilityProbe.remove_probe`,
  `testprotocols.access_lists:AccessLists.get_acl`, `set_acl`,
  `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp`,
  `testprotocols.port_status:PortStatus.get_port_status` — texts that change what some drivers do.
  Migration: `remove_probe` keeps the driver's tracking object only while a static route names it;
  an open access list written back sends nothing, and a missing or empty list reads as open only
  where the family documents, or a device shows, that the traffic passes, else the read raises,
  and a non-empty list is written over it all the same; a DHCP change that would start or stop
  serving another interface is refused per value;
  `get_port_status` takes a logical interface, or refuses it per value. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P12; PR #162.
- **parameters** `testprotocols.aaa_client:AaaClient.add_server(source, source_interface,
  timeout_ms)`, `testprotocols.aaa_client:AaaClient.update_server(source, source_interface,
  timeout_ms)` — keyword-only, default `None`: the source of the requests and the timeout the
  server's own entry holds. In `add_server` `None` sends none; in `update_server` it changes
  nothing, and `NO_OWN_SETTING` takes the held value away. A *protocol* change carries them into the
  new entry. Migration: accept the arguments; refuse a value the family has no form for per value; 0
  or less is a `ValueError`; carry a held source and timeout where the family enters the whole
  server line again. Proposal `docs/proposals/2027-01-02-router-settings.md` P6; PR #164.
- **fields** `testprotocols.models:AaaServerConfig.source`,
  `testprotocols.models:AaaServerConfig.source_interface`,
  `testprotocols.models:AaaServerConfig.timeout_ms`, `testprotocols.models:NtpServer.source`,
  `testprotocols.models:NtpServer.source_interface`, `testprotocols.models:SyslogServer.source`,
  `testprotocols.models:SyslogServer.source_interface`, `testprotocols.models:SyslogServer.facility`
  — new on records a driver fills and writes. Migration: report what the server's own entry holds,
  naming an interface as `RoutedInterfaces` lists it; refuse a value the family has no form for per
  value; write a request's `None` as "none held" on an NTP server and a syslog destination. A value
  held for the device, an instance, a group or several services reads `None` here, and the driver's
  docstring names it. Proposal `docs/proposals/2027-01-02-router-settings.md` P3, P4, P6; PR #164.
- **protocol members** `testprotocols.syslog_config:SyslogConfig.get_syslog_servers`,
  `set_syslog_servers` — the facility and the source of a destination are fields, so a write no
  longer keeps them unseen on a destination it keeps: it writes what the record states. The read
  raises the no-acknowledgement error over a facility word whose number the family's documentation
  does not settle. Migration: list each word with its number and source; write and take away both.
  Proposal `docs/proposals/2027-01-02-router-settings.md` P4; PR #164.
- **fields** `testprotocols.models:RoutedInterface.vrf`,
  `testprotocols.models:RoutedInterface.description` — with
  `testprotocols.routed_interfaces:RoutedInterfaces.list_interfaces`, `set_interface`,
  `remove_interface`: the read states the routing instance of each interface and its text; a write
  with another *vrf* moves the interface, and one with *description* `None` takes the text away; a
  removal takes the interface out of the instance that lists it. Migration: report both; on a move
  enter again what the device takes away, or refuse the move per value, naming the setting, before
  anything is sent; refuse a value the family has no form for. Proposal
  `docs/proposals/2027-01-02-router-settings.md` P1; PR #164.
- **fields** `testprotocols.models:BgpNeighbor.password`,
  `testprotocols.models:BgpNeighbor.description`, `testprotocols.models:BgpPeerGroup.password`,
  `testprotocols.models:BgpPeerGroup.description`, with the members `PASSWORD` and `DESCRIPTION` of
  `testprotocols.models:BgpSetting` — what the neighbour or the group holds itself. Migration:
  report both, a password the device does not give as `UNREADABLE`, never as `None`; send nothing
  for an `UNREADABLE` password of a held neighbour, and refuse per value a change that needs it
  entered again; raise the no-acknowledgement error over a neighbour that states "no password" below
  a group with one, or holds one switched off; never write a masked text back; refuse a value the
  family has no form for. Proposal `docs/proposals/2027-01-02-router-settings.md` P2; PR #164.
- **fields** `testprotocols.models:VpnHub.tunnel_address`,
  `testprotocols.models:VpnPeerStatus.tunnel_address` — with
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_config`, `set_vpn_config`, `get_vpn_peers`
  and `testprotocols.site_to_site_vpn:SiteToSiteVpnWhiteBox.reset_tunnel`. *name* and
  *tunnel_address* together identify a hub, and the address joins the key of a session, `(kind,
  name, uplink, remote_device, remote_transport, tunnel_address)`. On a family whose hub entry holds
  a tunnel address, `VpnHub.name` and `VpnPeerStatus.name` are the address or host name the hub is
  reached at, effective at once (released: the name of the test bed;
  `docs/architecture/precise-types-design.md`, the note of 2027-01-02). Migration: fill both fields;
  on such a family stop mapping names of the test bed, and refuse a hub without the address per
  value where the line requires it; elsewhere refuse a value per value; `reset_tunnel` resets the
  sessions of every hub that carries the name. Proposal
  `docs/proposals/2027-01-02-router-settings.md` P5; PR #164.

#### Added

- **model and enum** `testprotocols.models:Secret`, `SecretForm` — defined in
  `testprotocols.models.networking`: a secret as a read gives it or a write takes it, a frozen
  record (`form`, `text` left out of `repr`) with the form `CLEAR`, `DEVICE_STORED` or
  `UNREADABLE`; one enum serves the read and the write.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P10; PR #124.
- **field** `testprotocols.models:AaaServerConfig.secret` — the server's shared secret as a
  `Secret`, keyword-only, default `Secret(SecretForm.UNREADABLE)`, left out of `repr`; the
  reads fill it.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P10; PR #124.
- **device archetype** `testprotocols.devices.cpe_gateway:CpeGatewayDevice` — the CPE gateway
  (registered `cpe_gateway`): twenty-seven capability members, eight of them new, over any
  gateway's management plane (`port_link` composes `PortLink`, for a port's administrative
  state); supersedes `CpeDevice` (`linux_cpe`), which stays registered for
  its deprecation period. Design `docs/architecture/cpe-gateway-protocol-design.md` M1;
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P16; PRs #101, #132.
- **tier protocols** `testprotocols.devices.cpe_gateway:CpeGatewayMeshTier`,
  `CpeGatewayUspTier` — each a strict superset of `CpeGatewayDevice` adding one facet
  (`wifi_mesh: WifiMesh`, `usp_agent: UspAgent`); not registered, a test pins against them with
  `isinstance`. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M4, M5; PR #101.
- **capability protocol** `testprotocols.wan_connection:WanConnection` — the gateway's WAN
  connection as one object with a mode (`set_wan_connection`, `remove_wan_connection`,
  `get_wan_connection`, `list_wan_connections`), written from a `WanConnectionConfig` and read as a
  `HeldWanConnection`; extends `WanSession`, which declares `get_wan_state` and `reset_session` (on
  a gateway the reset is the PPPoE session reset and raises on the other modes). Design
  `docs/architecture/cpe-gateway-protocol-design.md` M6; Proposal
  `docs/proposals/2026-12-04-managed-router-scope.md` P20; Proposal
  `docs/proposals/2026-12-15-wan-mode-split.md` P1, P4; PRs #101, #115, #142.
- **capability protocol** `testprotocols.wan_session:WanSession` — the read and the reset of
  an upstream session, on a gateway connection or a router's PPP-negotiated interface:
  `get_wan_state` returns the `WanConnectionState` (a printed status mapped onto `WanStatus`,
  an unrecognised status word reported as `UNKNOWN` and a reply with no status raising;
  on a router `ipv4_address` from the interface's own address read where the session read
  prints none), `reset_session` terminates and redials the session, confirmed by the status
  leaving `CONNECTED` and returning; it is the family's documented session reset only, and a
  family with none, or whose only way to make the session redial is an administrative down
  and up, refuses it (that lever is `wan_admin` on a gateway, `RoutedInterface.enabled`
  through `RoutedInterfaces.set_interface` on a router).
  Split off `WanConnection`, which inherits both members unchanged (`SPLITS.md` 2026-12-04).
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P20; PR #115.
- **capability protocol** `testprotocols.dns_forwarder:DnsForwarder` — the gateway's forwarder:
  configured upstreams (a list replace, compared as a set; distinct from the resolvers the
  connection supplies), host overrides (each with its own state and its reach; an add of a held
  name and address changes it), rebind protection. Design
  `docs/architecture/cpe-gateway-protocol-design.md` M7; Proposal
  `docs/proposals/2026-12-25-home-gateway-records.md` P3; PRs #101, #142.
- **capability protocol** `testprotocols.l2_bridge:L2Bridge` — bridges and their membership of
  ports and wireless networks (`create_bridge` creates the bridge only; `add_member` /
  `remove_member` own membership, `get_members` reads it); realises the membership half of the
  `GAPS.md` 2026-05-02 entry. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M8, M9; PR #101.
- **capability protocol** `testprotocols.host_table:HostTable` — the hosts behind the gateway
  (`list_hosts`, `get_host`), MACs canonical lowercase colon-separated, each host with every
  address the gateway knows. Design `docs/architecture/cpe-gateway-protocol-design.md` M10;
  Proposal `docs/proposals/2026-12-25-home-gateway-records.md` P5; PRs #101, #142.
- **capability protocol** `testprotocols.host_filter:HostFilter` — a per-host block of traffic
  through the gateway, at all times or in a set of weekly windows (`block_host`, `unblock_host`,
  `get_host_block`, `list_host_blocks`); a host's block is one record, whatever entries the device
  holds it in, except where some entries are switched on and others off: the list read then reports
  two, and the keyed read raises; the block has one owner, so a `firewall` driver that shares the
  device resource refuses rule writes on a rule that realises one, or keeps the block out of its
  rule list. Design `docs/architecture/cpe-gateway-protocol-design.md` M11; Proposal
  `docs/proposals/2026-12-25-home-gateway-records.md` P1; PRs #101, #142.
- **capability protocol** `testprotocols.auto_port_mapping:AutoPortMapping` — the protocols by
  which LAN hosts request their own mappings, enabled per protocol, and their one table
  (`set_enabled`, `get_enabled`, `list_mappings`); `get_enabled` reads the protocol's own
  switch only, a device switch above every protocol being another object and no part of the
  read. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M12;
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P18; PRs #101, #132.
- **capability protocol** `testprotocols.admin_credential:AdminCredential` — the local
  administrator credential (`set_password`, a lever confirmed by a new session the test opens;
  `list_accounts`). no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M13; PR #101.
- **capability protocol** `testprotocols.device_health:DeviceHealth` — the read-only health a
  device publishes about itself (`is_online`, `get_seconds_uptime`, `read_cpu_load`,
  `read_memory_utilization`, `read_running_processes`, `read_log_entries`), split off
  `DeviceManagement`, which inherits it (`SPLITS.md` 2026-10-20; `GAPS.md` 2026-06-11 updated).
  no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M14, M16, M17; PR #101.
- **white-box extension** `testprotocols.device_health:DeviceHealthWhiteBox` — the kernel's
  load average (`read_load_average() -> LoadAverage`): not a member of `DeviceHealth` and not
  an archetype attribute; on the managed router and the CPE gateway it is carried only by a
  driver whose family publishes the figure, on its `health` object, and a test checks
  `isinstance(device.health, DeviceHealthWhiteBox)`; a router or gateway driver whose family
  publishes no load average does not carry the extension. The host protocol
  `DeviceManagement` extends it, so every host driver carries it: through `DeviceManagement`, a
  host that hides the load-average figure refuses `read_load_average` (`NotSupportedError`).
  Migration: none; a router or gateway driver without the figure satisfies the base alone.
  no proposal; maintainer decisions 2026-12-06, design
  `docs/architecture/cpe-gateway-protocol-design.md` M14 (delta 2026-12-06); `LEVELS.md`
  2026-12-06; the host sentence is the one the proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` assigns to its `feat:` PR ("Release and
  migration"), no proposal item id; PRs #115, #122.
- **capability protocol** `testprotocols.usp_agent:UspAgent` — the USP agent's controllers, a list
  keyed by endpoint identifier, and its own endpoint identifier (`set_controller`,
  `remove_controller`, `list_controllers`, `get_agent_state`); the `usp` tier. Design
  `docs/architecture/cpe-gateway-protocol-design.md` M35; Proposal
  `docs/proposals/2026-12-25-home-gateway-records.md` P2; PRs #101, #142.
- **models** `testprotocols.models.cpe_gateway:WanMode`, `WanModeKind`, `WanIpv6Mode`,
  `WanIpv6ModeKind`, `WanKeep`, `WanUnreported`, `WanStatus`, `ProvisioningMode`,
  `PppoeCredentials`, `HeldPppoeCredentials`, `StaticAddressing`, `WanVlan`, `WanIpv6`,
  `HeldWanIpv6`, `WanConnectionConfig`, `HeldWanConnection`, `WanConnectionState`, `DnsUpstream`,
  `DnsHostOverride`, `BridgeMemberKind`, `BridgeMember`, `BridgeConfig`, `BridgeMemberState`,
  `HostAttachment`, `LanHost`, `Weekday`, `WeeklySchedule`, `HostBlock`, `AutoMappingProtocol`,
  `AutoPortMappingEntry`, `UspTransport`, `UspController`, `UspAgentState` — the gateway records
  and vocabularies, every record frozen, every closed set a `StrEnum` (`Weekday` an ISO-numbered
  `IntEnum`; `WanKeep` and `WanUnreported` plain `Enum`s, which never equal a name); each `X |
  None` field's absence meaning is in its record's docstring; `UspAgentState` carries the agent's
  endpoint identifier only. The seconds left in a lease are `lease_remaining_s` in both
  `WanConnectionState` and `AutoPortMappingEntry`. `WanConnectionState.admin_enabled` (`bool | None
  = None`, keyword-only, last) is the connection's administrative state, the setting
  `WanLinkAdmin.bring_wan_down` writes: `False` switched off by its own setting, `True` otherwise,
  also on a family whose connection has no such setting, `None` where the driver cannot tell;
  `status` stays the session's state. `BridgeConfig.stp_mode`: on a write `StpMode.OFF` disables
  spanning tree on the bridge, `None` leaves the family's default and `StpMode.UNKNOWN` is a caller
  error (`ValueError`), raised before any write; on a read `StpMode.UNKNOWN` is the cannot-tell
  member and `None` is "not reported". `HostBlock.enabled` is the block's own administrative state
  (`False` the device holds the block switched off, `True` otherwise); `block_host` writes it, and
  a family whose blocks have no such switch reads `True` and refuses `False` per value
  (`NotSupportedError`). `HostBlock.schedules` is the set of weekly windows the block applies in,
  empty for a block at all times. `LanHost.ipv4_addresses` and `ipv6_addresses` are every address
  the gateway knows for the host, `ipv6_addresses` `None` where the family publishes none for any
  host. `DnsHostOverride.enabled` and `match_subdomains` (keyword-only) are the override's own
  state and whether it also answers the names below it. `UspController.enabled` (keyword-only) is
  the controller's own state. The PPPoE password is a `Secret`, left out of `repr`:
  `PppoeCredentials` takes it `CLEAR` or `DEVICE_STORED`, `HeldPppoeCredentials` gives it in the
  form the family has. `lower_interface` (keyword-only, no default) in `WanConnectionConfig` and
  `HeldWanConnection` is the interface beneath the connection, by the device's own name.
  `WanStatus` is the TR-181 connection-status set plus `UNKNOWN`, a printed status this contract
  has no member for: a driver reports a word it does not recognise as `UNKNOWN`, never raises for
  it and never reports it as another status. `HostAttachment` is `ETHERNET`, `WIFI`, `POWERLINE`
  (over the mains wiring), `MOCA` (over coaxial cable), `HPNA` and `G_HN` (each by its home-wiring
  standard, which wiring not stated), `USB`, `XPON` and `THREAD` (see *Breaking for driver
  authors*), `OTHER` (the gateway states, in a word the driver recognises, that the host is on a
  medium outside the list it can name; never a device word the enum lacks) and `UNKNOWN`, a medium
  word the driver does not recognise and nothing else; a medium a reviewed family documents is a
  member of its own, and `USB`, `XPON` and `THREAD` are members by the maintainer's decision of
  2026-12-09, each the medium of a layer-1 interface table of the standard device data model that a
  host's interface reference can name, and `LanHost.attachment` is `None` per host, where the
  gateway does not state how this host attaches (a family that publishes no medium reads `None` for
  every host); the three never overlap. `BridgeMember` is the member's key, `WIRELESS_NETWORK`
  named by the `WifiBss` name, `PORT` by the port's name as the family names it. Design
  `docs/architecture/cpe-gateway-protocol-design.md` M6, M7, M8, M10, M11, M12, M35; Proposal
  `docs/proposals/2026-12-02-harmonisation.md` P6; Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P8, P10; Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7, P9; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P11, P17; Proposal
  `docs/proposals/2026-12-25-home-gateway-records.md` P1, P2, P3, P5; Proposal
  `docs/proposals/2026-12-15-wan-mode-split.md` P1, P2, P3, P6; PRs #101, #112, #113, #115, #122,
  #132, #142.
- **models** `testprotocols.models.device_management:CpuLoad`, `LoadAverage`, `ImageSource` —
  the processor-usage percentage (`percent`; `percent_scope`, a `CpuCoverage`; and
  the defaulted `percent_window_s`, the window in seconds, `None` where the family states
  none), the kernel's load average (`one_minute`; the defaulted `five_minute` and
  `fifteen_minute`, `None` where the family prints only the one-minute figure) and the
  firmware image's
  source (`url`, `checksum_sha256`). `checksum_sha256` is 64 hexadecimal digits in either
  letter case, compared lower-cased; any other text is a caller error, raised before a family's
  per-value refusal of a checksum. Design `docs/architecture/cpe-gateway-protocol-design.md` M14, M19;
  the checksum text is the one the proposal `docs/proposals/2026-12-02-harmonisation.md` assigns
  to its `feat:` PR ("Driver-facing rules and text"), no proposal item id; PRs #101, #112, #115.
- **enums** `testprotocols.models:CpuScope`, `CpuCoverage` — defined in
  `testprotocols.models.device_management`: the processor-usage figure a caller asks
  `DeviceHealth.read_cpu_load` for (`CpuScope`: `CONTROL_PLANE`, `ALL_CPUS`, `ANY`) and what a
  returned figure covers, as `CpuLoad.percent_scope` reports it (`CpuCoverage`:
  `CONTROL_PLANE`, `ALL_CPUS`, `UNSTATED`); two enums, so the type checker catches a value
  valid on one side only (maintainer decision 2026-12-06). no proposal; maintainer decision
  2026-12-05, design `docs/architecture/cpe-gateway-protocol-design.md` M15 (deltas 2026-12-05,
  2026-12-06); PR #115.
- **models** `testprotocols.models.switch:NtpSyncStatus`, `NtpSyncState` — the clock's
  synchronisation state beside `NtpServer`: `status`, `server` and `offset_ms`. One meaning
  per status: `SYNCHRONISED` the clock follows a server (`server` names it, `None` where the
  family does not publish which; `None` under every other status); `UNSYNCHRONISED` NTP on with a server
  configured, following none; `NOT_RUNNING` synchronisation does not run: NTP off or no server
  held, never "running, but following none yet"; `UNKNOWN` a status word the driver does not
  recognise (maintainer decision 2026-12-05).
  Design `docs/architecture/cpe-gateway-protocol-design.md` M23;
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P15; PRs #101, #113, #115, #132.
- **model** `testprotocols.models.tr069:AcsConfig` — the CPE's own ACS configuration, each password
  a `Secret` in the form the device gives it, or `None` where the device holds none, and left out
  of `repr`; a write refuses `UNREADABLE` (`ValueError`), and `None` is no password, never "leave
  as held"; `enabled` is the ACS client's switch as read, an `AcsClientSwitchKind`: `ON` or `OFF`
  as held, `UNKNOWN` only where the family publishes the switch's write and no read of it.
  `Tr069Client.set_acs` does not write it; it writes the switch its keyword *enabled* names. Design
  `docs/architecture/cpe-gateway-protocol-design.md` M22; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P18; Proposal
  `docs/proposals/2026-12-25-home-gateway-records.md` P4; PRs #101, #115, #132, #142.
- **enums** `testprotocols.models.tr069:AcsClientSwitch`, `AcsClientSwitchKind` — the ACS client
  switch typed as a request and a result, as `RemoteLoginAuth` and `RemoteLoginAuthKind` type a
  line's mode: `AcsClientSwitch` (`ON`, `OFF`, `AS_HELD`) is what `Tr069Client.set_acs` writes,
  `AS_HELD` keeping the switch as held with nothing sent for it; `AcsClientSwitchKind` (`ON`,
  `OFF`, `UNKNOWN`) is what `AcsConfig.enabled` reads, `UNKNOWN` only where the family publishes
  the switch's write and no read of it, never counted as on or off. A test that writes back what
  it read maps `ON` to `ON`, `OFF` to `OFF` and `UNKNOWN` to `AS_HELD`. Both are exported from
  `testprotocols.models`.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P18; PR #132.
- **models** `testprotocols.models.wifi:WpsSessionState`, `WpsMethod`, `WpsState` — a BSS's WPS
  session state: `session` and `method`. `WpsSessionState` is `IDLE`, `ACTIVE`, `SUCCESS`,
  `FAILED`, `TIMEOUT` and `UNKNOWN`, a word the driver does not recognise and nothing else.
  `method` is `None` exactly while the session is `IDLE`, and `WpsMethod.UNSTATED` where the device
  reports a session and not its method. Design `docs/architecture/cpe-gateway-protocol-design.md`
  M24; Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P10; Proposal
  `docs/proposals/2026-12-25-home-gateway-records.md` P6; PRs #101, #113, #122, #142.
- **device archetype** `testprotocols.devices.router:ManagedRouterDevice` — the managed-router
  core, registered `managed_router`; its core includes `probes` (`ReachabilityProbe`),
  `flow_export` (`FlowExport`), `port_link` (`PortLink`), `control_plane`
  (`ControlPlaneProtection`), `management_services` (`ManagementServices`) and `snmp_agent`
  (`SnmpAgent`).
  Design `docs/architecture/managed-router-protocol-design.md` M1, M23, M24;
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P12–P17; PRs #66, #115.
- **capability protocols** `testprotocols.nat_rules:NatRules`, `testprotocols.wan_uplinks:WanUplinks`
  and `testprotocols.aaa_client:AaaClient` — the de-branded names of `ApplianceNat`,
  `ApplianceUplinks` and `RadiusClient`, which stay as aliases of them; `AaaClient` registers
  RADIUS and TACACS+ servers.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M4–M6, M33–M35; PR #66.
- **white-box extension** `testprotocols.bgp:BgpWhiteBox` — `reset_session(peer, *, vrf=None)`.
  Design `docs/architecture/managed-router-protocol-design.md` M25, M38; Proposal
  `docs/proposals/2026-12-25-routing-processes.md` P3; PRs #66, #143.
- **fields** `testprotocols.models:RoutedInterface.enabled` (`True`), `mtu` (`None`) and
  `testprotocols.models:RouteEntry.vrf` (`None`, the driver's default instance, which has no other
  name here: a read never reports it by a name). `set_interface` writes `enabled` where the
  interface carries
  its own administrative leaf and where the state is its port's (a routed port on an L3 switch),
  which `SwitchPorts.set_port` or `PortLink.set_port_enabled` reaches too; where it is absent (an
  SVI on an API-managed switch), it refuses `False` per value. `enabled` is the interface's own
  administrative state, as configured: `False` the device holds the interface switched off by a
  setting of the interface itself, `True` otherwise; a sub-interface or logical unit reads its own
  setting, never the physical interface's, and it is not whether the interface is up. The service's
  state is `RoutedInterfaces.list_interface_services`' and says nothing about the interface's
  record. An address the device holds in a row switched off by the row's own setting cannot be
  stated by the record: the read raises naming it ("Ambiguous object"), and a write that would keep
  or change the row raises the same error; on a family that keeps a statement in its configuration
  without applying it, a switch-off statement or an address so held reads as not set. design
  `docs/architecture/managed-router-protocol-design.md` M2, M3, M21, M22, M67; Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P3,
  `docs/proposals/2026-12-18-own-state-per-object.md` P3,
  `docs/proposals/2026-12-24-driver-rules.md` P5, P7; PRs #66, #124, #132, #141.
- **model** `testprotocols.models:SoftwareImage` — an image held on the device, a frozen
  record: `image_id`, `version`, `running`, `next_boot`.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M26; PR #66.
- **enum and model** `testprotocols.models:AaaProtocol` (`RADIUS`, `TACACS_PLUS`; a plain
  `Enum`, so that as a login source it never equals a server name; code that needs the word
  takes `.value`) and `testprotocols.models:AaaServerConfig` (the fields of `RadiusServerConfig`
  plus `protocol`). Design `docs/architecture/managed-router-protocol-design.md` M34; Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P9; PRs #66, #144.
- **model** `testprotocols.models:CaptureFilter` — what a capture keeps: `protocol`, `host` (an
  address), `port` (1 to 65535, stated; a driver refuses another); `None` does not constrain.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M37, M81; PR #66.
- **capability protocol** `testprotocols.access_lists:AccessLists` — ordered access lists bound to
  an `AclBinding` (an interface, a VLAN, or the device's own management services) per direction;
  first match wins, traffic no rule matches is denied, a non-empty list is closed by the driver's
  own deny-all element, an empty list removes the filter (whatever list the binding holds is
  unbound, whoever bound it; the objects carrying the driver's name mark are deleted, whoever
  created them; an object without the mark stays), and a binding open to unmatched traffic reads
  back with a trailing allow rule for each part left open (for a missing or empty list only where
  the family documents, or a device shows, that the traffic passes, else the read raises). Every
  rule the list holds is read in its place with its own state (`SwitchAclRule.enabled`), a rule that
  is off included, and written with the state given, at its place; the driver's closing element is
  written on, and read away only while it is on and the binding's lists hold another rule (alone it
  is returned as the deny-all rule it is); only the rules that are on decide whether the binding
  lets unmatched traffic through, and a rule that is off neither opens nor closes it; a rule tied to
  a time range is returned with the time range named in `SwitchAclRule.unreported_matches`, and a
  write that keeps the rule keeps its time range. On a family with one rule table the list of an
  interface holds every rule that applies to it, a rule that also filters other bindings marked
  `beyond_binding` and written like the others, and `get_rule_table` returns every rule of that
  table that can match a binding's traffic, in the device's order (`TableRule`, `RuleSource`); a
  family that binds lists refuses that member. The closing element denies IPv6 neighbour discovery
  too, and the order between an IPv4 and an IPv6 rule decides no packet, so any is accepted. The
  bound list of one slot (the binding, the direction and the address family, named by the caller) is
  read by `get_bound_list` (the device's own name of the list, whoever bound it; `None` where the
  slot holds none; it raises naming them where the slot holds more than one list) and written by
  `set_bound_list` (an existing list, `KeyError` where the device holds none of that name; `None`
  unbinds whatever list the slot holds and deletes it only where it carries the driver's mark and no
  binding names it; every other slot untouched); a family whose filter is a block of rules of the
  binding's own refuses both. `SwitchAcl` keeps the released `str` binding. design
  `docs/architecture/managed-router-protocol-design.md` M6, M113; Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P13; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P10; Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P6; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P1, P2; PRs #66, #115, #124, #132, #141, #145.
  A missing or empty list: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P12; PR
  #162.
- **models** `testprotocols.models:InterfaceBinding`, `VlanBinding`, `ManagementBinding`,
  `AclBinding` and `ManagementService` — where an access list is bound; `ManagementBinding()`
  filters every management service, `ManagementBinding(service)` one service where the device
  filters it on its own (a device with a shared slot refuses it), and `ManagementBinding(line=...)`
  the remote-login lines named. The constraints (a VLAN id 1 to 4094, a non-reserved interface name)
  are stated; a driver refuses another value. `ManagementService`: `FTP` and `TFTP` added, file
  services a device may accept; a family with no filter slot for one refuses that binding per value.
  Design `docs/architecture/managed-router-protocol-design.md` M6; Proposal
  `docs/proposals/2026-12-04-managed-router-scope.md` P16 (`FTP` and `TFTP` added); PRs #66, #115.
  *line*: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P4; PR #162.
- **capability protocol** `testprotocols.operator_login:OperatorLogin` — login order with local
  fallback, command authorization and accounting over `AaaClient` servers, by name or by
  `ServerById`, whole protocols and the local accounts; a source is a `LoginSource = str |
  ServerById | LocalAccounts | DevicePassword | AaaProtocol | NoCheck`, whose enums are plain
  `Enum`s and never equal a server name: `LOCAL_ACCOUNTS` and two more members of `LocalAccounts`,
  `DevicePassword.PRIVILEGED`, an `AaaProtocol` for every server of the protocol the device holds
  switched on, and `NO_CHECK`, which admits without a check. Each entry is reported in the form the
  device stores; a family whose order names protocols only refuses a server name per value, one
  whose order names servers only refuses an `AaaProtocol`. `[LOCAL_ACCOUNTS]` is the local-only
  order of both order members, and an empty order is invalid (`ValueError` before any device I/O).
  On a family that copies a server's registry entry, a later `AaaClient.update_server` does not
  reach the copy, and the caller re-issues the write; on a family whose command authorization
  follows the login order, `set_command_authorization` accepts only the order the held login order
  implies, with the local accounts as `LOCAL`. The order applies to operators of every privilege
  level the family authorises separately; the member sets where commands are authorised, never which
  level, class or profile an operator holds. Accounting is read and written per `AccountingScope`
  (`SESSIONS` or `COMMANDS`, the required keyword `scope`), over `AccountingServer = str |
  ServerById | AaaProtocol`; with `SESSIONS` `level` is `None`, and `[]` ends the accounting of the
  scope and leaves the other as held. The per-level members take a required keyword-only `level`
  (`int | None`, no default; `None` states every level and is the only value on a family without
  levels), and a read with `level=None` where the levels hold different orders raises naming the
  levels, no longer reporting that of the top privilege level. `None` is the order of "nothing
  configured" where that is a state of its own (`get_login_order` and `get_command_authorization`
  return `list[LoginSource] | None`, and the order writes take `None` to return to it; `[]` stays a
  `ValueError`). Besides `get_login_after_refusal`, which has an entry of its own, four members are
  added: `get_aaa_model_enabled`, `set_aaa_model_enabled` (the
  device-wide AAA model switch: its state where the family holds it; `None`, the write refusing,
  where the family's cited pages establish that it has none; where they neither show the switch nor
  establish its absence, both members raise `NotSupportedError`; the three order writes neither
  switch it on nor are refused over it: the switch is a setting of its own; switching it off is
  allowed whatever orders are held where the cited pages show the form, and refused per value only
  where they document switching back on as unsupported, the member's own undo),
  `get_remote_login_auth`, `set_remote_login_auth` (the mode of each remote-login line, a whole-set
  write keyed by line name; `set_login_order` does not switch the lines, and is not refused while a
  line does not use the login order: how a line authenticates is the line's own setting). The login
  order's server flags and switch are written for the servers it names and taken away from a server
  it leaves out, and where the login order and the server order of a protocol
  (`AaaClient.set_server_order`) are one device list, both writes are sent, both reads agree
  afterwards, and the driver states the shared place. Three types are added in
  `testprotocols.models.router`, exported from `testprotocols.models`: `RemoteLoginAuth`, the
  request enum (`LOGIN_ORDER`, `PASSWORD`, `LOCAL_ACCOUNTS`, `NONE`, `AS_HELD`; `LOCAL_ACCOUNTS` a
  line that itself checks the device's local user table, whatever the login order holds,
  `LOGIN_ORDER` a line that follows the login order), `RemoteLoginAuthKind`, the result enum (the
  same four, `OWN_ORDER`, a line that uses a login order of its own, and `UNKNOWN`), and
  `RemoteLoginLine` (`line`, `auth`), frozen. Design
  `docs/architecture/managed-router-protocol-design.md` M36, M66, M72; Proposal
  `docs/proposals/2026-12-04-managed-router-scope.md` P11,
  `docs/proposals/2026-12-11-reversible-writes.md` P8,
  `docs/proposals/2026-12-18-own-state-per-object.md` P15,
  `docs/proposals/2026-12-24-driver-rules.md` P5,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P9, P10, P11; PRs #66, #115, #124, #132,
  #141, #144. `ServerById`, `DevicePassword` and the two more local members: Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P2, P3; PR #162.
- **fields** `testprotocols.models:SwitchAclRule.src_ports` and `dst_ports`,
  `FlowMatch.src_ports` and `dst_ports`, `PortForwardRule.public_ports` and `local_ports`,
  `ShapingRule.match`, `L7Rule.match` — keyword-only, default `None`: the typed forms of the
  deprecated text fields. The port fields are `tuple[PortRange, ...] | None` (for
  `SwitchAclRule` and `FlowMatch` the empty tuple means any port; for `PortForwardRule` no
  port given); `match` is a `TrafficMatch | None`. A driver fills either form, or both,
  describing the same value. Migration: pass the typed forms; a caller passing a record to a
  write member fills the text form too until removal.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M83; PR #66.
- **models** `testprotocols.models:TrafficMatch` (`ApplicationMatch | CategoryMatch | HostMatch |
  PortMatch | IpRangeMatch | DscpMatch`) and its six records — what an L7 or shaping rule selects:
  an application name, an `ApplicationCategory`, a host, `PortRange` tuples, an address range, or a
  set of DSCP values (`DscpMatch.dscp`, a `frozenset[int]`, for which the released pair `match_type`
  / `value` has no spelling); plain frozen records; the constraints are stated, a driver refuses
  another value. Migration for driver authors: map a class on DSCP values to `DscpMatch`, or refuse
  the kind per value; every `L7Firewall` driver refuses it. design
  `docs/architecture/managed-router-protocol-design.md` M84; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P8; PRs #66, #145.
- **model** `testprotocols.models:BandwidthLimit` — `down_kbps`, `up_kbps`; a limit the device
  enforces only, never a declared or measured capacity (that is `UplinkCapacity`); `0`
  unlimited; not negative (stated); with `down_burst` and `up_burst`, keyword-only
  `LimitBurst | None = None`, the burst of each direction's limit.
  Design `docs/architecture/managed-router-protocol-design.md` M76;
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P1; Proposal
  `docs/proposals/2026-12-27-burst-size.md` P2; PRs #66, #122, #156.
- **fields** `testprotocols.models:InterfaceDhcpConfig.network` (`None`) and `gateways` (empty)
  — the server-mode pool given explicitly: *network* (a CIDR) is the pool's subnet, *gateways*
  the default gateways handed out, in order, the first preferred; an empty list beside a
  *network* means that the pool hands out none. On a family whose server hands out an address of
  its own where its pool names no gateway, the read reports that address, and `[]` is written in
  the form that turns this off, or refused per value where there is none. The driver writes both
  as the pool and does not check them against the interface's address; a family that serves only
  the interface's own subnet refuses another network per value. A list longer than the family's
  pool holds is refused per value. Gateways without a *network* are `ValueError` before any I/O.
  `get_interface_dhcp` returns the network and gateways the device holds. Migration: pass a
  *network* in server mode, and the *gateways* it hands out; a driver writes them when given and
  keeps deriving the pool, with the interface's own address as the gateway, from the interface's
  address while *network* is absent; until a page or a device shows what a pool without a
  gateway hands out on a family, its read raises over such a pool and `[]` is refused per value.
  Design `docs/architecture/managed-router-protocol-design.md` §6 Method grain, M62; Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P6 (with condition C1 of the review of
  0b93e71: what the form without a *network* hands out); PRs #66, #144.
- **field** `testprotocols.models:Telemetry.boot_time` — `datetime | None = None`, after the
  released fields: the time the device last booted, timezone-aware, where the plane publishes
  one, else `None`. `uptime_seconds` stays the duration where the plane publishes one; a driver
  fills whichever the plane gives, and never computes one from the other with its own clock.
  Migration: none; a driver whose plane publishes a boot time fills it.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P3; PR #112.
- **enum members** `testprotocols.models:RouteOrigin.ISIS`, `RIP`, `AGGREGATE` — `"isis"`,
  `"rip"` and `"aggregate"`; `AGGREGATE` is a route the device itself originates as the summary
  of more specific routes it holds, whatever protocol then advertises it. The docstring states
  the vocabulary rule in place of "`ISIS` / `RIP` grow on evidence": a member is admitted for
  every origin a reviewed family prints, named for the protocol or the route kind (`CONNECTED`
  and `LOCAL` are route kinds), never for a vendor's word, and not for the source the
  forwarding table took the route from; the two-vendor rule this row first stated never
  shipped. Migration: see *Breaking for driver authors* (`RouteOrigin`) and *Consumer action*.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P5; Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P9; PRs #112, #122.
- **fields** `testprotocols.models:VlanConfig.relay_targets` (`list[str]`, default empty) and
  `interface` (`str | None = None`), after the released fields — the relay server addresses,
  as in `InterfaceDhcpConfig.relay_targets`, and the parent interface the VLAN is bound to,
  where the plane binds one. On a write `interface=None` is the driver's default LAN
  interface, which the driver states, and an interface the family cannot bind is refused per
  value; on a read it is the bound interface's name, the default one included, and `None`
  only where the plane binds none. Migration: none; a driver whose plane holds a relay or
  binds an interface fills them.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P4; PR #112.
- **enum member** `testprotocols.models:StpMode.OFF` — `"off"`, spanning tree disabled. The
  docstring states the closed vocabulary: the IEEE modes plus `OFF`, with `UNKNOWN` for a mode
  the driver cannot classify. Migration: none for readers beyond *Consumer action*; see
  *Breaking for driver authors* for `SpanningTree.set_mode`.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P6; PR #112.
- **models** `testprotocols.models:OutboundNatRule`, `UplinkTranslation`, `NatTranslation` — defined
  in the new module `testprotocols.models.router`: an outbound source-NAT rule (`uplink`,
  `source_cidrs`, `translated_address`, `destination_cidrs`, `leaves_untranslated`; an `uplink` of
  `None` is every uplink, and the empty tuple every source or destination), the outbound source
  translation of one uplink (`uplink`, `state: UplinkTranslationState | None`, with the enum
  `UplinkTranslationState`: `OWN_ADDRESS`, `UNTRANSLATED`, `OTHER`, `UNKNOWN` for a word the driver
  does not recognise; `None`: the device does not publish it) and one active translation
  (`protocol`, `inside_address`, `inside_port`, `translated_address`, `translated_port`,
  `destination_address`, `destination_port`), all frozen. Proposal
  `docs/proposals/2026-12-04-managed-router-scope.md` P1, P2; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P5; PRs #115, #145.
- **enum and model** `testprotocols.models:OspfNeighborState`, `OspfNeighborStatus` — defined
  in `testprotocols.models.switch_routing`: the RFC 2328 neighbour states seeded whole, plus
  `UNKNOWN` for a printed state that maps to none; one neighbour's `router_id`, `address`,
  `interface`, `state`, `uptime_seconds` and `uptime_start`, frozen. `uptime_seconds` is the
  up time the family prints, `None` while the adjacency is not established and where the
  family prints none; `uptime_start` (`UptimeStart | None = None`) says what started its
  clock and is set exactly when `uptime_seconds` is set.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P3; PR #115.
- **enum** `testprotocols.models:UptimeStart` — defined in `testprotocols.models.sdwan_appliance`
  (re-exported by `testprotocols.models.switch_routing`): what started the clock of an
  `uptime_seconds` value. `ESTABLISHED`, the adjacency last reached `FULL` or the session
  last reached `ESTABLISHED`; `EARLIER`, an earlier stage of the same adjacency or session,
  never shorter and restarting whenever it is lost; `UNSTATED`, the family prints an up time
  whose start its documentation does not state. On `VpnPeerStatus` the clock is that of the
  key-exchange association with the peer, and `EARLIER` is not used.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P3, P4, P10; PR #115.
- **fields** `testprotocols.models:BgpPeerStatus.uptime_seconds` (`int | None = None`, after
  `prefixes_received`) and `uptime_start` (`UptimeStart | None = None`, after
  `uptime_seconds`) — the up time the family prints for the session, `None` while it is not
  established and where the family prints none, and what started that clock, set exactly
  when `uptime_seconds` is set; a driver never derives the time and reports `ESTABLISHED`
  only where the family's documentation states that start. Migration: none.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P4; PR #115.
- **fields** `testprotocols.models:RoutedInterface.secondary_addresses` (`tuple[str, ...] = ()`,
  after `mtu`), `testprotocols.models:StaticRoute.vrf` and `probe` (`str | None = None`, keyword-only;
  `vrf` after `interface`, `probe` after `name`) — the interface's further addresses, each
  `"address/prefix-length"`, written as
  a set and read in no particular order, `ip_address` and `subnet` staying the primary; the
  routing instance a static route is in, in the vocabulary of `RouteEntry.vrf`, `None` the driver's
  default instance (it refuses the family's own name or number for it per value), part of the
  entry's key and `list_static_routes` listing
  every instance; and the name
  of a `ReachabilityProbe` probe the route follows, per next hop, withdrawn while the probe's verdict is
  `UNREACHABLE` or `NOT_REACHED`, the family's while `NO_RESULT`, `UNKNOWN` or `None` (a
  `lossy:` line); a `vrf` or `probe` the device does not hold raises `KeyError` before any
  write. Migration: a driver that does not yet implement the field refuses a non-default value
  per value (`NotSupportedError`); none may ignore it.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P6, P7, P12; Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P10; Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P2; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P9; PRs #115, #122, #124, #132.
- **enum and model** `testprotocols.models:RedundancyState`, `RedundancyGroupStatus` — defined
  in `testprotocols.models.switch_routing`: a member's state in a redundancy group (`ACTIVE`,
  `STANDBY`, `INIT`, `UNKNOWN`, the driver cannot tell which state applies: an unrecognised
  word, or the device says it cannot tell), and one group's observed `state` and
  `active_address`, frozen. `INIT` is operational only: the device reports this member neither
  active nor standby, and says nothing of why; it is filled from the device's status report
  only, never from a setting (the group's own state is `RedundancyGroup.enabled`).
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P8; Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P8; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P8; PRs #115, #122, #132.
- **model** `testprotocols.models:ClassCounters` — defined in `testprotocols.models.router`: one
  shaping class's counters in one direction (`class_name`, `direction`, `matched_packets`,
  `matched_bytes`, `dropped_packets`, `dropped_bytes`, and the defaulted `queue`,
  `limiter_dropped_packets`, `limiter_dropped_bytes`, `queue_dropped_packets`,
  `queue_dropped_bytes`, `queue_matched_packets`, `queue_matched_bytes`), frozen; `direction` reuses `AclDirection` for its two values.
  `queue` names the queue whose counters a record's queue-level figures are, shared by every
  record naming it (`None`: every counter is the class's own); `matched_*` is strictly the
  class's own classified traffic (`None` on a family that counts per queue); `queue_matched_*`
  the traffic the queue received; `limiter_dropped_*` are the class's own rate-limiter drops;
  `queue_dropped_*` the drops in the queue; `dropped_*` the family's printed total for the
  class only, never summed by a driver.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P9; PR #115.
- **white-box extension** `testprotocols.site_to_site_vpn:SiteToSiteVpnWhiteBox` —
  `reset_tunnel(peer)`: tears down the tunnel to *peer* (its name as `get_vpn_peers` reports
  it), which re-establishes on its own; `KeyError` for an unknown peer; a family that can only
  reset every peer at once refuses the member; it tears down the key-exchange association with
  the peer and everything negotiated under it, and a family that can only clear a peer's data
  associations refuses it. The reset acts over every session with the peer and is confirmed on
  each record of the peer. *peer* is the name of a `VpnPeerKind.SITE` record; a name that only
  `GATEWAY` or `UNKNOWN` records carry is refused (`NotSupportedError`, naming the peer),
  nothing sent. Migration: none; a driver without a per-peer reset satisfies the base
  alone.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P10;
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P6;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P1; PRs #115, #122.
- **fields** `testprotocols.models:VpnPeerStatus.uptime_seconds` (`int | None = None`, after
  `uplink`) and `uptime_start` (`UptimeStart | None = None`, after `uptime_seconds`) — the up
  time the family prints for the association with the peer that a tunnel reset tears down
  (the key-exchange association), whether or not the family offers `reset_tunnel` (where it
  does, the read confirms it), and what started that clock: `ESTABLISHED` where the family's
  documentation states the time belongs to that association and starts at its
  establishment, `UNSTATED` where it prints a peer up time without stating either, never
  `EARLIER`; set exactly when `uptime_seconds` is set, both `None` where the family prints no
  time for that association (a time known to belong to another association, a remaining
  lifetime or a time of day included; a driver never computes an uptime). Both are per record
  (one per session). Migration: none.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P10;
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P6; PRs #115, #122.
- **capability protocol** `testprotocols.reachability_probe:ReachabilityProbe` — a probe the
  device holds, with its schedule, and its verdict: `set_probe` creates or replaces a probe and
  schedules it to run, or holds it not scheduled, as `probe.enabled` says, until removed, and
  writes the whole of `probe.schedule`, a setting left at its default written as the default
  (`enabled=False` with a schedule the family cannot hold for a probe not scheduled is refused
  per value, naming the settings, and so is `enabled=False` on a family that cannot hold a
  probe not scheduled; a write to a held probe whose schedule the record cannot state raises
  the no-acknowledgement error, naming the probe; a write of exactly what is held sends nothing
  and starts no new run; the write is not refused while a static route follows the probe, also
  with an age-out), `get_probe` reads it back and `list_probes` returns the keys (`ProbeKey`) of
  every ICMP-echo probe the device holds, whoever made it (a probe held not scheduled reads
  `enabled=False`, one that waits for its start time or its
  trigger with `enabled=True` and its schedule; a start after a delay or at a random moment, an
  end given as a time or as a delay, and any form the driver does not recognise make `get_probe`
  raise naming the probe), `remove_probe` takes the probe whole, also while a static route
  follows it, and `get_probe_state` reads the plane's own current verdict, for a probe that
  runs once that of its latest run; a probe is selected by its name and owner or by the device's own
  id; `KeyError` for an unknown probe, and on `set_probe` for a
  `vrf` the device does not hold. No time of the last change, and no general track object.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P12; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P9; Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P2, P7; Proposal
  `docs/proposals/2026-12-25-probe-schedule.md` P1, P2; Proposal
  `docs/proposals/2026-12-27-probes-and-routes-shown.md` P1; PRs #115, #132, #141, #143, #155.
- **enums and models** `testprotocols.models:ProbeConfig`, `ProbeSchedule`, `ProbeStart`,
  `ProbeStartDate`, `ProbeState`, `ProbeVerdict`, `ProbeSpan` — defined in
  `testprotocols.models.router`: a configured probe (`name`, `None` where the device holds none,
  `target`, `source`, `interval_s`,
  `None` one run each time it is started, `timeout_ms`, `vrf`, `None` the driver's default instance;
  `enabled: bool = True`, keyword-only, the caller's choice, read from the
  configuration: `True` the device holds the probe scheduled, also while it waits for its start
  time or its trigger and after its lifetime has passed, `False` it holds the probe not
  scheduled (no schedule, or its own switch off); `schedule: ProbeSchedule = ProbeSchedule()`,
  keyword-only, last, the schedule the device holds: `start`, a `ProbeStart` (`NOW`, `AT_TIME`,
  `ON_TRIGGER`), `start_time`, `start_date`, a `ProbeStartDate` (`month`, `day`, `year` or
  `None`), `lifetime_s`, `daily`, `age_out_s`, frozen and keyword-only, the default record
  meaning start now, no end, not daily, never deleted; whether the probe runs now is read
  through `get_probe_state`; neither field is part of the key) and its current result
  (`verdict`, a `ProbeVerdict` — `REACHABLE`, `UNREACHABLE` only where the probe ran,
  `NOT_REACHED` where the family's word covers both and the driver cannot tell which,
  `NO_RESULT` where the device reports no current result for the probe, whether it has not
  produced its first one or does not run (`ProbeVerdict.PENDING` was never released and is
  renamed; a driver never derives the verdict from `enabled`), `UNKNOWN` a word the driver does
  not recognise and nothing else — or `None` where the family publishes no verdict of its own,
  never derived; `rtt_ms`; `loss_percent`; `figures_span`, a `ProbeSpan` — `LATEST_ECHO`,
  `LAST_ROUND`, `CURRENT_ROUND`, `WINDOW`, `UNSTATED` — set exactly when a figure is set, both
  figures of one read over the same span), both frozen; the result does not reuse
  `PathMetrics`. Caller errors on a write (`ValueError`, before any request): an empty or blank
  *name* or one with a line break, a *target* or *source* that is not an address, a *source* of
  the other address family or unspecified (`0.0.0.0`, `::`), an empty-string *vrf*, an
  *interval_s* below 1, a negative *timeout_ms*, `AT_TIME` without *start_time*, *start_time*
  or *start_date* with another start, a *start_time* with a time zone or a fraction of a
  second, a date no calendar holds, a *lifetime_s* or *age_out_s* below 1; a well-formed value
  the family cannot hold is refused per value after them. Proposal
  `docs/proposals/2026-12-04-managed-router-scope.md` P12; Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P10; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P9; Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P7; Proposal
  `docs/proposals/2026-12-25-probe-schedule.md` P1, P2; PRs #115, #122, #132, #141, #143;
  *proposed as* `testprotocols.models:ProbeState.reachable`.
- **capability protocol** `testprotocols.flow_export:FlowExport` — the export of flow records
  to one collector: `set_flow_export` configures it (`None` removes it), `get_flow_export` reads
  it back (`None` when none is configured; an export held switched off is configured and reads
  as its record with `enabled=False`, never `None`). `enabled=False` writes the export held
  switched off, and a family whose export has no such switch refuses it per value.
  `set_flow_export(None)` also takes away the collector port and the source, in either form, an
  earlier write set and returns the device-wide record fields to the device's documented default.
  `interfaces` are those whose received (ingress) traffic is exported, an empty tuple an export that
  is held and that no interface feeds (refused per value where the family cannot hold it) and an
  interface the device does not hold `KeyError` before any write; no source in either form, or
  `sampling_rate` `None`, on a write sets the device's default, and the read reports the rate in
  effect, `1` where every packet is counted, and `None` only where the family holds the rate on the
  interface and none feeds the export; a protocol, sampling rate or interface subset the family
  cannot set is refused per value; a rejected step raises naming it, and the driver puts nothing
  back. sFlow is not a member, and there is no flow-cache read. Proposal
  `docs/proposals/2026-12-04-managed-router-scope.md` P13,
  `docs/proposals/2026-12-11-reversible-writes.md` P1; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P9,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P13; PRs #115, #124, #132, #144. The
  source by its interface: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P7; PR
  #162.
- **enum and model** `testprotocols.models:FlowExportProtocol`, `FlowExportConfig` — defined in
  `testprotocols.models.router`: the export format (`NETFLOW_V5`, `NETFLOW_V9`, `IPFIX`), and
  one collector's export (`collector_address`, `collector_port`, `protocol`, `interfaces`,
  `source`, `sampling_rate`, and keyword-only `source_interface`, the interface whose address the
  packets carry; `enabled: bool = True`, keyword-only, the export's own switch as configured, that
  of the record's collector: `False` the device holds the export to it switched off by its own
  setting, `True` otherwise, also on a family whose export has no such setting; a device-wide flow
  service is not the export's), frozen. An empty `interfaces` is an export no interface feeds, never
  every interface (removal is `set_flow_export(None)`); a `collector_port` of 0 is a caller error
  (`ValueError`). Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P13; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P9,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P13; PRs #115, #132, #144.
  `source_interface`: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P7; PR #162.
- **capability protocol** `testprotocols.port_link:PortLink` — the configured speed, duplex and
  negotiation of a physical port, keyed by the port name `PortStatus` lists (`KeyError` if
  absent): `set_port_link` writes it, `get_port_link` reads the configured setting; the
  negotiated result stays on `PortStatus`. A rejected step raises naming it, and the driver puts
  nothing back. `set_port_enabled` switches a port off or on and nothing else, the paired read
  being `PortStatus.get_port_status(port).admin_enabled`; it is refused per value where the port
  has no such setting or the family publishes no read of it, and sent for a port whose setting
  `RoutedInterfaces` or `SwitchPorts` also reaches, the driver stating the shared place.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P14; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P16; Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P5; PRs #115, #132, #141.
- **model** `testprotocols.models:PortLinkConfig` — defined in `testprotocols.models.router`:
  `auto_negotiate`, `speeds_mbps` (`frozenset[int]`, the speeds the port advertises, empty = not
  restricted) and `duplex` (`Duplex.FULL` or `Duplex.HALF`; `Duplex.AUTO` is refused with
  `ValueError`; `None` = not restricted), frozen. `auto_negotiate=False` fixes one speed
  and a duplex, one of the two, or neither (two or more speeds: `ValueError`). A family that can restrict negotiation to one speed only refuses several per
  value. Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P14,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P5; PRs #115, #144. The combinations
  with negotiation off: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P5; PR #162.
- **capability protocol** `testprotocols.control_plane_protection:ControlPlaneProtection` — a
  read of the device's own control-plane counters: `get_control_plane_counters` returns the
  passed and dropped packets per class, the class named in the device's own word; a counter the
  family does not publish is `None`, a device with no control-plane policy returns `[]`, and a
  family with no control-plane counter refuses the member. No write: the limit is provisioned on
  the test bed.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P15; PR #115.
- **model** `testprotocols.models:ControlPlaneClassCounters` — defined in
  `testprotocols.models.router`: `class_name`, `passed_packets` and `dropped_packets` (`None` =
  not published), frozen.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P15; PR #115.
- **capability protocol** `testprotocols.management_services:ManagementServices` — a read of
  which management services the device accepts: `list_services` lists every service the family
  has, `enabled` `True` when the device accepts it on at least one interface or line, an access
  filter aside, `None` where the family publishes no state for it; a service the family lacks is
  omitted. No write.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P16; PR #115.
- **model** `testprotocols.models:ManagementServiceState` — defined in
  `testprotocols.models.router`: `service` (a `ManagementService`) and `enabled`
  (`bool | None`), frozen.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P16; PR #115.
- **capability protocol** `testprotocols.snmp_agent:SnmpAgent` — the device's SNMP communities:
  `set_communities` replaces the list (`name` a `Secret`, `CLEAR` or `DEVICE_STORED` on a write;
  a request holding an `UNREADABLE` community is malformed, `ValueError`; an access level, a
  source list or a number of communities the family cannot hold refused per value; a rejected
  step raises naming it, and the driver puts nothing back), `get_communities` reads each
  community with its `name` as a `Secret` in the form the family gives it (`CLEAR`,
  `DEVICE_STORED` or `UNREADABLE`), in no particular order, so that
  `set_communities(get_communities())` restores the found communities on a family that reads
  them as `CLEAR` or `DEVICE_STORED`. The source restriction lives on the community; version 3
  users are not members.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P17, `docs/proposals/2026-12-11-reversible-writes.md` P10; PRs #115, #124.
- **enum and model** `testprotocols.models:SnmpAccess`, `SnmpCommunity` — defined in
  `testprotocols.models.router`: the access level (`READ_ONLY`, `READ_WRITE`), and one community
  (`name`, a `Secret` left out of `repr`; `access`; `allowed_sources`, CIDRs,
  `()` = the device holds no list for it; `enabled`, keyword-only, default `True`: the community's own
  administrative state; `view` and `sources_cover`, keyword-only: the MIB view it is limited to, and
  which requests the sources cover), frozen. Proposal
  `docs/proposals/2026-12-04-managed-router-scope.md` P17,
  `docs/proposals/2026-12-11-reversible-writes.md` P10,
  `docs/proposals/2026-12-18-own-state-per-object.md` P15; PRs #115, #124, #132. `view` and
  `sources_cover`: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P1; PR #162.
- **capability protocol** `testprotocols.cellular_wan:CellularWan` — the read of a cellular
  data link: `get_cellular_state` takes the cellular data interface `RoutedInterfaces` lists
  (`KeyError` if absent) and returns a `CellularState`. Read only; disabling the interface is
  `RoutedInterfaces.set_interface`.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P18; PR #115.
- **enum and model** `testprotocols.models:CellularTechnology`, `CellularState` — defined in
  `testprotocols.models.router`: the technology of the data session, one member per generation
  (`GSM`, `UMTS`, `LTE`, `NR`, any 5G connection), plus `UNKNOWN`, a technology word the
  driver does not recognise and nothing else, and the link's state (`registered`,
  `operator`, `plmn`, `technology`, `nr_standalone`, `rssi_dbm`, `rsrp_dbm`, `rsrq_db`,
  `sinr_db`, `apn`, `ip_address`, `session_up`), every field `None` where the family or the
  technology in use reports none; `nr_standalone` is never derived from a configured mode
  setting. Frozen.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P18; Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P10; PRs #115, #122.
- **capability protocol** `testprotocols.dsl_wan:DslWan` — the read of an xDSL line:
  `get_dsl_state` takes the family's own name for the line (`KeyError` if absent) and returns a
  `DslLineState`. Read only. The xDSL tier stands on the evidence bar (a majority of the
  ratified family list), not on a numbered intent of the request.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P19; PR #115.
- **enum and model** `testprotocols.models:DslLineStatus`, `DslLineState` — defined in
  `testprotocols.models.router`: the training state (`UP`, synchronised and carrying data;
  `TRAINING`; `DOWN`; `UNKNOWN`, the driver cannot tell which state applies: an unrecognised
  word, or the device says it cannot tell), and the line's state (`state`; `mode`, the trained
  standard in the family's own word, an open value; `downstream_kbps`, `upstream_kbps`,
  `snr_margin_down_db`, `snr_margin_up_db`, the rates `None` unless the line is up). Frozen.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P19; Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P8; PRs #115, #122.
- **tier protocols** `testprotocols.devices.router:CellularRouterDevice`, `DslRouterDevice`,
  `PppRouterDevice` — each a strict superset of `ManagedRouterDevice` adding one facet
  (`cellular_wan: CellularWan`, `dsl_wan: DslWan`, `wan_session: WanSession`); not registered,
  a test pins against them with `isinstance`. `DslRouterDevice`, like `DslWan`, stands on the
  evidence bar, not on a numbered intent of the request.
  Proposal `docs/proposals/2026-12-04-managed-router-scope.md` P18–P20; PR #115.
- **model** `testprotocols.models:UplinkCapacity` — defined in
  `testprotocols.models.sdwan_appliance`, beside `BandwidthLimit`: `down_kbps`, `up_kbps`, each
  `int | None`, no defaults; the capacity the operator declared for an uplink, the figure the
  device schedules or steers against (whether it also caps traffic is
  `DeclaredCapacity.enforcement`); a value given is positive (zero or a negative value is a
  `ValueError`, raised before any device I/O), `None` the operator declared nothing for that
  direction. Frozen.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P1;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P12; PR #122.
- **enum** `testprotocols.models:UplinkStateBasis` — defined in
  `testprotocols.models.sdwan_appliance`: what `UplinkStatus.state` reflects. `HEALTH_CHECK` (an
  active probe of the path), `INTERFACE` (the WAN interface's operational flag),
  `CONTROL_CONNECTION` (the uplink's control session to its controller, not a check of the data
  path), `COMPOSITE` (strictly a status the family mixes from inputs it does not separate) and
  `UNSTATED` (the family does not state what its status reflects).
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P2; PR #122.
- **enum member** `testprotocols.models:UplinkState.CONNECTING` — `"connecting"`: the uplink is
  coming up and does not forward yet. Migration: see *Breaking for driver authors*.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P2; PR #122.
- **fields** `testprotocols.models:UplinkStatus.carrying_traffic`, `state_basis` — after the
  released fields. `carrying_traffic: bool | None = None` is the role: `True` where the family
  reports the uplink as carrying traffic, `False` where it reports it as not carrying traffic,
  with no reason implied (`state` says which), `None` where no role is known: the family
  publishes none, or the driver does not recognise the uplink's status word (the `state`
  beside it reads `UNKNOWN`); `None` never counts as either role, carrying traffic or not.
  `state_basis: UplinkStateBasis = UplinkStateBasis.UNSTATED` is
  set with `state`, per record; a driver never derives the state from another basis.
  Migration: see *Breaking for driver authors*.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P2; PR #122.
- **field** `testprotocols.models:UplinkStatus.transport` — `str | None = None`, after
  `state_basis`: the family's transport label or colour, `None` where it has none. Readable,
  never a key: two uplinks may share it; a member keyed by an uplink takes the uplink name
  (`testprotocols.wan_uplinks`).
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P3; PR #122.
- **enum** `testprotocols.models:PortScope` — defined in `testprotocols.models.switch`: where
  the QoS classification rules take effect when not a list of ports, for `SwitchQos.set_rules`
  and `SwitchQos.get_rule_ports`. One member, `ALL` (`"all"`), every port of this switch.
  Migration: see *Breaking for driver authors*.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P5; PR #122.
- **fields** `testprotocols.models:VpnPeerStatus.remote_device`, `remote_transport` — each
  `str | None = None`, after `uptime_start`, in that order: the device's own identifier for the
  far-end device (a system address), filled where the peer name is a site that may hold more
  than one device, `None` where the record names no remote device; the peer's transport the
  session runs to, as the device names it (not an uplink of this device), `None` where the
  record names no remote transport. With `kind`, `name`, `uplink` and `tunnel_address` they make
  the session's key. Migration: see *Breaking for driver authors*.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P6;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P1; PR #122.
  *tunnel_address*: Proposal `docs/proposals/2027-01-02-router-settings.md` P5; PR #164.
- **enum and field** `testprotocols.models:VpnPeerKind`, `VpnPeerStatus.kind` — defined in
  `testprotocols.models.sdwan_appliance`. `VpnPeerKind`, a result enum, says what the far end of
  a session is and which namespace `VpnPeerStatus.name` is in: `SITE` (`"site"`), a site of the
  overlay, `name` being the name `VpnHub.name` takes for it; `GATEWAY` (`"gateway"`), an
  endpoint that is not a site of the overlay (a gateway the overlay provides, a VPN endpoint
  configured on the device outside the overlay), `name` being the device's own name for it;
  `UNKNOWN` (`"unknown"`), the driver cannot tell whether the far end is a site, `name` being
  the device's own identifier. `VpnPeerStatus.kind: VpnPeerKind = VpnPeerKind.SITE`, after
  `remote_transport`, a key part: the key is `(kind, name, uplink, remote_device,
  remote_transport, tunnel_address)`. The default is true of every driver that maps each peer to its
  hub name or refuses the read. Migration: none for a released constructor; see *Breaking for driver
  authors* and *Consumer action*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P1; PR #122.
- **field** `testprotocols.models:BgpPeerStatus.admin_stopped` — `admin_stopped: bool | None = None`,
  after `uptime_start`: `True` where the family reports the session stopped by configuration
  (the neighbour shut down), `False` where it reports that it is not, `None` where the family does
  not publish it or the report leaves the neighbour out. Filled from the device's operational report
  for the session (a state word or a flag), never from a configured setting and never from the FSM
  state; the neighbour's own administrative setting is `BgpNeighbor.enabled`, and neither is read
  from the other. "Shut, not failing" is `state is IDLE` and `admin_stopped is True`. The field
  `admin_stopped_basis` and the enum `AdminStopBasis` of earlier drafts of this release are not
  shipped. Migration: none. Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P8; Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P13; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P6; PRs #122, #132. A neighbour the report
  leaves out: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P6; PR #162.
- **enum members** `testprotocols.models:RouteOrigin.EIGRP`, `KERNEL`, `SUBSCRIBER`, `DHCP`,
  `PPP`, `VPN`, `CELLULAR`, `OMP`, `NHRP`, `ODR`, `LISP` — after `AGGREGATE`, in that order:
  `"eigrp"`, learned by EIGRP (RFC 7868); `"kernel"`, held by the operating system's kernel
  outside the routing processes; `"subscriber"`, installed for an access session the device
  terminates; `"dhcp"`, installed from a DHCP lease the device holds; `"ppp"`, installed by a
  PPP session (its peer or its default route); `"vpn"`, installed by a VPN tunnel's
  negotiation; `"cellular"`, installed by a cellular modem's data session; `"omp"`, learned by
  OMP, an SD-WAN overlay's route distribution protocol; `"nhrp"`, installed by NHRP resolution
  (RFC 2332); `"odr"`, learned by on-demand routing from a stub neighbour's discovery protocol;
  `"lisp"`, installed by the Locator/ID Separation Protocol (RFC 9300). Migration: see
  *Breaking for driver authors* and *Consumer action*.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P9 (the first seven);
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P9 (the last four);
  PR #122.
- **enum and model** `testprotocols.models:VpnMetricsSpan`, `VpnSessionMetrics` — defined in
  `testprotocols.models.sdwan_appliance`, beside `VpnPeerStatus`. `VpnSessionMetrics` (frozen,
  no defaults): `kind` (`VpnPeerKind | None`), `name` (`str | None`), `uplink`,
  `remote_device`, `remote_transport` (the peer record's key but `tunnel_address`, each part with
  the meaning `VpnPeerStatus` gives it, and `None` with one meaning, "not resolved": the device does
  not attribute the figures to one value of that part; `kind` is `None` exactly when `name` is;
  all records of one read resolve the same parts), then `latency_ms`, `jitter_ms`,
  `loss_percent`, `mos` (each `float | None`, `None` where no figure is admitted: the source
  names no statistic or no measuring side) and `figures_span`, one tag per record: `UNSTATED`
  where the source states a window for some figures and not for others, `DEVICE_WINDOW` where
  it states a device-fixed window for each, the driver's docstring stating each figure's
  window. `VpnMetricsSpan`, a result enum, says what the figures cover:
  `REQUESTED_WINDOW` (the window the caller asked), `DEVICE_WINDOW` (a window the device
  fixes), `CURRENT` (a current value, no window) and `UNSTATED` (its cannot-tell member).
  Migration: see *Breaking for driver authors*.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P11;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P2; PR #122.
- **enum and models** `testprotocols.models:ExclusionExit`, `UplinkClass`, `VpnExclusion` — defined
  in `testprotocols.models.sdwan_appliance`. `ExclusionExit`, a plain `Enum` (request and result) so
  that the exit union stays distinct from `str`, one member `DEVICE_CHOICE` (`"device_choice"`):
  breakout by the device's own selection among the uplinks the family breaks out to the internet by,
  a set the family fixes and the driver states; no cannot-tell member. `UplinkClass` (frozen):
  `transports: frozenset[str]`, non-empty, the uplinks whose `UplinkStatus.transport` reads one of
  the labels, the device choosing among them; the labels are the device's own keys of the exit,
  never resolved to uplink names. `VpnExclusion` (frozen, compares by field, does not hash): `match:
  FlowMatch`, `exit: str | UplinkClass | ExclusionExit`, required, and `unreported_matches:
  tuple[str, ...] = ()`, keyword-only; the key is the match with those words. Migration: see
  *Breaking for driver authors*. Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P4; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P4; PRs #122, #145.
- **parameter** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_exclusions(form)` — the
  opt-in selector of the read: `form="current"` returns `list[VpnExclusion]`, each exclusion
  with its exit; `form="legacy"`, the default during the period, returns `list[FlowMatch]`.
  Migration: see *Breaking for driver authors* and *Deprecated*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P4; PR #122.
- **enum and model** `testprotocols.models:CapacityEnforcement`, `DeclaredCapacity` — defined
  in `testprotocols.models.sdwan_appliance`. `CapacityEnforcement(StrEnum)`, a result tag fixed
  by the device per uplink: `INFORMATIONAL` (the device schedules or steers against the
  declared figure; it caps no traffic), `ENFORCED` (the device also shapes the uplink's traffic
  to it), `UNSTATED` (the family does not state whether it caps traffic; the cannot-tell
  member, never a guess at `INFORMATIONAL`). `DeclaredCapacity(capacity: UplinkCapacity,
  enforcement: CapacityEnforcement)`, frozen, no defaults: the record
  `TrafficShaping.get_uplink_declared_capacities` returns per uplink. Migration: none.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P12; PR #122.
- **parameter** `testprotocols.gateway_redundancy:GatewayRedundancy.get_group(interface)` — the
  group's interface, the missing part of the group's key; `None` for a group that holds no
  interface. Omissible for the period, required at removal. Migration: see *Breaking for driver
  authors* and *Deprecated*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **field** `testprotocols.models:LinkAggregationGroup.group_id` — `str | None`, keyword-only,
  default `None`: the device's own identifier of the group, as the family writes it (a group
  number, or the aggregate interface's name); the group's key. The read fills it on every
  record. Migration: see *Breaking for driver authors* and *Deprecated*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **parameter** `testprotocols.link_aggregation:LinkAggregation.remove_group(group_id)` — the
  keyword that names the group by its identifier; keyword-only, during the period and after it.
  Migration: see *Breaking for driver authors* and *Deprecated*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **protocol member** `testprotocols.sip_server:SipServer.remove_registration(aor)` — removes the
  registration of the device under the address of record *aor*: every contact registered for it,
  the account left in place; one contact of several is not a selector it has; `KeyError` where
  none answers; *aor* written `user@domain`, without the `sip:` scheme, the domain as
  `aor_domain` gives it; confirmed by `get_online_users`. Migration: see *Breaking for driver
  authors*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **enum members** `testprotocols.models:RuleAction.REJECT`, `MalwareMode.DETECTION` —
  `"reject"`: the rule discards the traffic and is itself configured to answer the sender, with
  whichever answer the device's reject sends (the form of the answer not modelled; the meaning
  `FirewallRuleAction.REJECT` has on the packet-filter record); `"detection"`: anti-malware
  detects and logs, does not block. Migration: see *Breaking for driver authors* and *Consumer
  action*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **enum and fields** `testprotocols.models:TrafficLogging`, `L3Rule.traffic_logging`,
  `ShapingRule.priority_level` — `TrafficLogging(StrEnum)`, a request and result enum: `OFF`,
  `SECURITY_EVENTS` (only sessions a security function acted on), `ALL`; no cannot-tell member.
  `L3Rule.traffic_logging: TrafficLogging | None`, keyword-only, default `None`: the typed form
  beside the released `syslog_enabled` (`syslog_enabled` is `traffic_logging is not OFF` on a
  read); after the period it defaults to `TrafficLogging.OFF`, the typed form of the released
  default (rule C3). `ShapingRule.priority_level: int | None`, keyword-only, default `None`: the
  device's own priority value on the family's documented scale, set on a read where the family
  has more levels than the three neutral ones. Migration: see *Breaking for driver authors*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **enums and models** `testprotocols.models:WebAction`, `UrlMatch`, `UrlMatchKind`,
  `UrlPattern`, `UrlPatternList` — defined in `testprotocols.models.sdwan_appliance`.
  `WebAction(StrEnum)`, request and result, the action of one URL pattern: `ALLOW` (the list's
  verdict: not blocked by the URL list or by a category; not logged as an alert), `BLOCK`
  (denied whatever its category's action), `ALERT` (as `ALLOW`, the visit logged), `DEFER` (no
  verdict: the filters after the list decide), `DEFER_LOGGED` (as `DEFER`, the visit logged);
  no cannot-tell member, an unrecognised word makes the read raise. `UrlMatch(StrEnum)`,
  request and result, how one pattern matches: `EXACT_HOST`, `DOMAIN`, `SUBSTRING`, `WILDCARD`.
  `UrlMatchKind(StrEnum)`, a result tag fixed by the family: `PER_PATTERN`, `EXACT_HOST`,
  `DOMAIN`, `SUBSTRING`, `WILDCARD`, `UNSTATED` (the cannot-tell member). `UrlPattern(pattern:
  str, action: WebAction, match: UrlMatch | None = None)`, frozen: `match` the pattern's own,
  `None` the family's fixed one; the key is the text, with the match where it is the caller's
  and the action where one text can sit in two action lists. `UrlPatternList(patterns:
  tuple[UrlPattern, ...], match_kind: UrlMatchKind)`, frozen, the patterns in evaluation order.
  Migration: see *Breaking for driver authors*.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P10; PR #122.
- **protocol members** `testprotocols.content_filtering:ContentFiltering.get_url_patterns() ->
  UrlPatternList`, `set_url_patterns(patterns: Sequence[UrlPattern]) -> None` — an action per
  URL pattern, the match asked per pattern or tagged per family; the write takes the read's
  tuple and states its failure outcome; the read raises, naming the entry, on a unit where it
  would leave an entry out. Migration: see *Breaking for driver authors*. Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P10,
  `docs/proposals/2026-12-24-driver-rules.md` P4, P7; PRs #122, #141.
- **model** `testprotocols.models:InterfaceService` — `InterfaceService(name: str, enabled:
  bool, interfaces: tuple[str, ...])`, frozen, no defaults, defined in
  `testprotocols.models.switch_routing`: a service that holds routed interfaces, as
  `RoutedInterfaces.list_interface_services` reads it; `name` is the device's own key of the
  service, `enabled` the service's own administrative state (it says nothing about its
  interfaces' records), `interfaces` the routed interfaces it holds as
  `list_interfaces` names them. Migration: none.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P3, `docs/proposals/2026-12-18-own-state-per-object.md` P3; PRs #124, #132.
- **fields** `testprotocols.models:RedundancyGroup.secondary_virtual_ips`, `priority`,
  `preempt` — `secondary_virtual_ips: tuple[str, ...]` the group's virtual addresses beyond
  `virtual_ip` (`()` means the group holds no further address, never "not read"); `priority:
  int | None` the configured priority number in the family's own scale (`None` none configured,
  the family's default applies; a number that disagrees with `role` is refused per value);
  `preempt: bool | None` whether the group is configured to preempt (`None` none configured;
  a written value always reads back as written). All three are required and keyword-only. A
  family whose cited pages do not show a field's form parses it from the output its read
  already fetches (`unverified:`), and where no such output carries it the read raises naming
  the group and the field, never `None` or `()` for a value not read.
  Migration: see *Breaking for driver authors*.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P4; PR #124.
- **model and enum** `testprotocols.models:NatInterfaceRole`, `NatInterfaceMark`,
  `OneToOneUplinkState` — defined in `testprotocols.models.router`: `NatInterfaceRole` (`INSIDE`,
  `OUTSIDE`); two frozen records, `NatInterfaceMark(interface, role)` keyed by the routed
  interface name and `OneToOneUplinkState(uplink, enabled)` keyed by the uplink name, as
  `NatRules` reads them.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P14; PR #124.
- **fields** `testprotocols.models:StaticRoute.tag` (`int | None = None`) and `enabled` (`bool =
  True`), keyword-only, after `distance` — the numeric route tag configured for the next hop, the
  value routing policy and redistribution match on, `1` to `4294967295`, not part of the key: `None`
  the entry carries none (none configured, or the family's entry holds no tag), never "not read"; a
  read never reports `0` (a family whose form states `0` for no tag reads `None`); `0` or a value
  outside the range is malformed (`ValueError`) on every family; a write of `None` removes a held
  tag. And the entry's administrative state: `False` the device holds the entry in its configuration
  switched off, `True` otherwise, also on a family whose entry has no such setting; not whether the
  route is installed (`RoutingRead`), so an entry whose next hop or interface is down, or which a
  probe withdrew, reads `True`, and a setting that keeps the entry when its interface goes down,
  holds it back from the forwarding table or makes it passive or active is no `enabled=False`. Where
  a family holds either per route, every record of the route reads it, and a write on one next hop
  is sent and changes its siblings, which the read shows; where it holds the state at two levels at
  once (the route and a next hop's own statement), the record reads `False` where either is switched
  off; a tag held above the route makes the read raise naming it, and a write of an affected key
  raises the same error, while a block above the route switched off plays no part in the entry's own
  state. `enabled` is the entry's own administrative state. Migration: a driver that does not
  implement a field refuses a non-default value per value (`NotSupportedError`) and keeps raising
  over an entry that holds the setting; none may ignore it. Proposal
  `docs/proposals/2026-12-17-static-route-base-fields.md` P1, P2,
  `docs/proposals/2026-12-18-own-state-per-object.md` P2,
  `docs/proposals/2026-12-24-driver-rules.md` P5, P7; PRs #128, #132, #141.
- **fields** `testprotocols.models:SiteToSiteVpnConfig.enabled`, `VpnHub.default_route_enabled`
  — `enabled: bool = True`, keyword-only, placed directly after `role`: the overlay
  participation's own administrative state; `default_route_enabled: bool = True`,
  keyword-only, the state of the entry that points the spoke's default route into the overlay
  via the hub. Both read `True` on a family without the setting, which refuses `False` per
  value; a request with `use_default_route=False` and `default_route_enabled=False` is
  `ValueError`. A released positional construction stays valid. Migration: none.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4; PR #132.
- **fields** `testprotocols.models.sdwan_appliance:BgpNeighbor.enabled`,
  `BgpNeighbor.ipv4_unicast`, `testprotocols.models.switch_routing:OspfInterfaceSettings.enabled`,
  `OspfConfig.disabled_areas` — `enabled: bool | None = None` and
  `ipv4_unicast: bool | None = None`, keyword-only, on `BgpNeighbor`: the session switch and the
  switch of the exchange of IPv4 unicast routes, each as the neighbour holds it itself; `None`, it
  holds none, and what its groups, the process or the device's default gives applies. The two are
  independent, and neither is the session's state nor part of what identifies the neighbour. On a
  write a value becomes the neighbour's own and `None` takes it away; each is refused per value,
  naming the setting, where the family has no form for it.
  `enabled: bool = True`, keyword-only, last on
  `OspfInterfaceSettings`: the interface statement's own switch (`False` held switched off, with
  its settings), independent of `passive`. `disabled_areas: list[str] = []`, keyword-only, last
  on `OspfConfig`: the IDs of the areas in `areas` the device holds switched off by the area's own
  setting, in no particular order and compared as a set (as `SwitchQos.get_rule_ports` compares
  its ports); an area held switched off stays in `areas`, an ID not in `areas` is `ValueError`
  before anything is sent, and a family whose areas have no such setting refuses a non-empty
  list per value. Every new state field is keyword-only (the proposal's rule (g)), so no
  positional construction changes and the two booleans of `BgpNeighbor` cannot be swapped by
  position: a released positional construction stays valid, and the new fields are named.
  Migration: a driver whose
  family has no switch reads `None` on a neighbour, `True` on an interface statement (`[]`), and
  refuses `False` (a non-empty list) per value.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P6, P7 and its "Design delta
  (2026-12-28)"; `docs/proposals/2026-12-28-bgp-peer-groups.md` P2; PRs #132, #155, #159, #160;
  *proposed as* a refusal of `ipv4_unicast=False` on a neighbour in no group where the family stores
  only the "on".
- **fields and models** `testprotocols.models:BgpConfig.peer_groups`,
  `BgpConfig.ipv4_unicast_default`, `BgpNeighbor.groups`, `BgpNeighbor.maybe_inherited`, with
  `testprotocols.models:BgpPeerGroup`, `PeerGroupKey`, `PeerGroupKind`, `PeerAs`, `BgpSetting` — the
  peer groups of a BGP process with the settings each holds itself, the switch the process holds for
  IPv4 unicast routes, the groups a neighbour is in, and the settings of a neighbour that the device
  may have taken from elsewhere. `ipv4_unicast=False` on a neighbour in no group is accepted where
  the family stores only the "on" and the exchange is off without it; `None` reads back. On a write
  `None` in `peer_groups` and `groups` makes no statement; a stated `peer_groups` is the
  whole set (a group is created, changed or removed), and a stated `groups` moves the neighbour. The
  removal of a group that something which stays is still in is refused per value. A released
  construction stays valid. Migration: a driver reports `()` for no groups, and refuses a group per
  value where its family has none. Proposal `docs/proposals/2026-12-28-bgp-peer-groups.md` P1, P2;
  PR #160.
- **fields** `testprotocols.models.sdwan_appliance:VlanConfig.enabled`, `VlanConfig.dhcp_enabled`,
  `testprotocols.models.switch_routing:InterfaceDhcpConfig.enabled` — `bool = True`,
  keyword-only, `enabled` then `dhcp_enabled` after `interface` on `VlanConfig`, `enabled` last
  on `InterfaceDhcpConfig`: the VLAN's own administrative state (`False` the device holds the
  VLAN switched off by a setting of the VLAN itself); and the administrative state of the DHCP
  server or relay the mode names (`False` the device holds it switched off, with the settings
  the record reports). `DhcpMode.DISABLED` keeps one meaning (no server or relay held), reads
  `enabled=True`, and `DISABLED` with `enabled=False` is `ValueError` before any I/O. A released
  positional construction stays valid. Migration: a driver whose family has no switch reads `True` and refuses `False` per value.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P5, P14; PR #132.
- **field** `testprotocols.models.switch_routing:RedundancyGroup.enabled` — `enabled: bool = True`,
  keyword-only, last: the group's own switch as configured (`False` the device holds the group
  switched off by its own setting, `True` otherwise, also on a family whose group has no such
  setting); it is not the group's state in the redundancy protocol and not part of the key
  `(interface, group_id)`. `set_group` writes it; a family without the switch refuses `False` per
  value. `list_groups` lists a group held switched off, with `enabled=False`. Every construction of
  the record names the three keyword-only fields of this release; `enabled` defaults to `True`.
  Migration: a driver whose family has no switch reads `True` and refuses `False` per value.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P8; PR #132.
- **field** `testprotocols.models.switch:SwitchAclRule.enabled` — `enabled: bool = True`,
  keyword-only, last: the rule's own administrative state as configured (`False` the device
  holds the rule in its list switched off: it keeps its place and matches nothing; `True`
  otherwise, also on a family whose rules have no such switch). It is not whether the rule takes
  effect, and not part of the rule's key or of its place in the order. `AccessLists.set_acl`
  (and the deprecated `SwitchAcl.set_acl`) writes each rule's state as given, at its place;
  `AccessLists.get_acl` reports every rule with its state. A released construction stays
  valid. Migration: a driver whose family has no switch on a rule reads `True` and refuses
  `False` per value (`NotSupportedError`) before anything is sent; the driver's own closing
  element is always written on.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P10; PR #132.
- **fields** `testprotocols.models.sdwan_appliance:L3Rule.enabled`,
  `testprotocols.models.firewall:FirewallRule.enabled`, `Zone.enabled`, `ZonePolicy.enabled` —
  `enabled: bool = True`, keyword-only, after `traffic_logging`, `dst_ports`, `mss_clamping`
  and `action` in turn: the object's own administrative state as configured (`False` the device
  holds the rule, zone or pair switched off, with everything it holds: a rule keeps its place
  in the evaluation order and matches nothing; `True` otherwise, also on a family whose objects
  have no such switch). It is not whether the object takes effect, and not part of its key (a
  rule's name in its chain, a zone's name, a pair's source and destination zones) or of a
  rule's place in the order. `L3Firewall.set_outbound_rules`, `set_inbound_rules` and
  `set_vpn_rules` write each rule's state as given, at its place, and a rule that is off is
  reported, so a request that leaves it out removes it; `PacketFilter.add_rule` writes the
  state as given, so a rule can be created switched off, and `PacketFilter.set_rule_enabled`
  switches a held rule in place. `FirewallZones.set_zone_enabled` writes a zone's state and the
  keyword `enabled` of `FirewallZones.set_forwarding` a pair's (see *Breaking for driver
  authors*); `add_zone` creates a zone that is on, and every other write of `FirewallZones` keeps
  the state of a held zone; the deprecated `create_zone` delegates a `Zone` with `enabled=False`
  to `set_zone_enabled`. `L7Rule` has no
  field (1 of 5 appliance families holds a switch on it); `PortMapping.enabled` and
  `HostBlock.enabled` exist. A released construction stays valid. Migration: a driver whose
  family has no such switch reads `True` and refuses `False` per value (`NotSupportedError`)
  before anything is sent, and reads each object held off with `enabled=False` instead of
  leaving it out, reading it in use or raising; a pair a family holds as several device rules
  reads `enabled=False` only where all are off, `True` only where all are on, and raises naming
  them where they differ.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P11; PR #132.
- **fields** `testprotocols.models.sdwan_appliance:PortForwardRule.enabled`, `OneToOneNatRule.enabled`,
  `ShapingRule.enabled`, `testprotocols.models.router:OutboundNatRule.enabled`,
  `testprotocols.models.switch:QosRule.enabled` — `enabled: bool = True`, keyword-only, after
  `local_ports`, `allowed_inbound`, `priority_level`, `translated_address` and `classifier` in
  turn: the entry's or the rule's own administrative state as configured (`False` the device
  holds the NAT entry, or the shaping or QoS rule, switched off, with every value it holds: a
  NAT entry translates nothing, a rule keeps its place in the list and matches nothing; `True`
  otherwise, also on a family whose entries or rules have no such switch). It is not whether the
  device translates by the entry (`NatRules.get_translations`) or shapes by the rule, and not
  part of the key or of a rule's place. An entry held off occupies its key: a request of that
  key writes the state the request gives, so `enabled=True` switches it on in place. The list
  writes of `NatRules`, `TrafficShaping.set_shaping_rules` and `SwitchQos.set_rules` write each
  entry's or rule's state as given, and a request that leaves out an entry or a rule held off
  removes it, as for any reported one. `OneToManyNatRule` has no field: each forward of
  `port_forwards` is a `PortForwardRule` and states its own. `SwitchQos.set_rules` with an empty
  port list and a non-empty rule list holds the rules bound to no port on a family that can,
  and `get_rule_ports` reads `[]` for them. A released construction of the three released
  records stays valid. Migration: a driver whose family has no such switch reads `True` and
  refuses `False` per value (`NotSupportedError`) before anything is sent, and reads each entry
  or rule held off with `enabled=False` instead of leaving it out or reading it in use; a
  family that cannot hold rules bound to no port refuses the empty port list with rules per
  value; a rule a family realises as two device objects reads `enabled=False` only where both
  are off, `True` only where both are on, and raises naming them where they differ.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P12, P13; PR #132.
- **parameter** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_config(form)` — the
  opt-in selector of the read: `form="current"` returns `SiteToSiteVpnConfig | None`, `None`
  where the device holds no overlay participation and never `VpnRole.DISABLED`;
  `form="legacy"`, the default during the period, keeps the 0.13.0 reading of `role`.
  Migration: see *Breaking for driver authors* and *Deprecated*.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4; PR #132.
- **fields** `testprotocols.models:SyslogServer.enabled`, `testprotocols.models.switch:NtpServer.enabled`,
  `testprotocols.models:AaaServerConfig.enabled`, `SnmpCommunity.enabled` — `enabled: bool = True`,
  keyword-only (further keyword-only fields follow it): the entry's own
  administrative state as configured (`False` the device
  holds the destination, the NTP server, the registered AAA server or the SNMP community in its
  configuration switched off, `True` otherwise, also on a family whose entries have no such
  switch). It is not part of a key (*host*, *port*, *transport* and *vrf*; *host* and *vrf*;
  *server_id*; *name*), and a switched-off
  entry is written, replaced and removed by its key like any other. `set_syslog_servers`,
  `set_ntp_servers`, `AaaClient.add_server` and `update_server`, and `set_communities` write it;
  `get_syslog_servers`, `get_ntp_servers`, `list_servers`, `get_server` and `get_communities`
  report it. A released construction of the three released records stays valid. Migration: a
  driver whose family has no such switch reads `True` and refuses `False` per value
  (`NotSupportedError`) before anything is sent, and reads an entry held off with
  `enabled=False` instead of leaving it out or reading it in use.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P15; Proposal
  `docs/proposals/2026-12-25-syslog-transport.md` P1, P2; PRs #132, #151.
- **fields** `testprotocols.models.switch:PortStatusEntry.admin_enabled`,
  `PoePortStatus.admin_enabled`, `testprotocols.models.sdwan_appliance:UplinkStatus.admin_enabled`,
  `testprotocols.models.cpe_gateway:WanConnectionState.admin_enabled` —
  `admin_enabled: bool | None = None`, keyword-only, last: the port's, the port's PoE switch's,
  the uplink's or the connection's own administrative state: `False` when it is switched off
  by its own setting, `True` otherwise, also on a family that has no such setting, `None` where
  the family publishes no read of the setting or the driver cannot tell; `None` never counts
  as on or off. `PortStatusEntry.link_state`, `PoePortStatus.status`, `UplinkStatus.state` and
  `WanConnectionState.status` stay what the device finds: a port, a PoE port, an uplink or a
  connection switched off reads what the family prints for it, with `admin_enabled=False`
  beside it. The keys are unchanged. A released construction of the three released records stays
  valid. Migration: a driver fills the field from the setting its family holds
  (`SwitchPort.enabled`, `RoutedInterface.enabled`, `PortPoe.set_enabled`,
  `WanLinkAdmin.bring_wan_down` write it) and reads `None` where its sources do not establish one.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P16, P17; PR #132.
- **fields** `testprotocols.models.wifi:WifiBssConfig.access_point_enabled`,
  `WifiMeshStatus.meshed` — `access_point_enabled: bool = field(default=True, kw_only=True)` is
  the switch of the access point that serves the network name, where a BSS holds a second switch
  of its own (`False` when it is switched off; `True` otherwise, also on a family with one switch
  per BSS); `enabled` stays the switch `WifiBss.set_enabled` writes, and
  `WifiBss.set_access_point_enabled` writes the second switch. `meshed: bool | None = field(default=None, kw_only=True)` is whether the device
  is part of a mesh now, as the device reports it, `None` where the family does not. Both are
  last and keyword-only; the keys are unchanged. A released construction of the two released
  records stays valid. Migration: a driver fills `access_point_enabled` from the second switch
  where its family holds one, and `meshed` from the report of the mesh it is part of.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P18; PR #132.
- **fields** `testprotocols.models.sdwan_appliance:L3Rule.unreported_matches`,
  `L7Rule.unreported_matches`, `ShapingRule.unreported_matches`,
  `UplinkSelectionRule.unreported_matches`, `PortForwardRule.unreported_matches`,
  `OneToOneNatRule.unreported_matches`, `OneToManyNatRule.unreported_matches`,
  `VpnExclusion.unreported_matches`,
  `testprotocols.models.router:OutboundNatRule.unreported_matches`,
  `testprotocols.models.firewall:FirewallRule.unreported_matches`, `NatRule.unreported_matches`,
  `PortMapping.unreported_matches`, `testprotocols.models.switch:SwitchAclRule.unreported_matches`,
  `QosRule.unreported_matches` — `unreported_matches: tuple[str, ...] = ()`, keyword-only, last
  (before `beyond_binding` and `replies_only` on `SwitchAclRule`): the match conditions of the rule
  the record has no field for, in the device's own words, each with its value (`dscp=46`), sorted; a
  protocol `RuleProtocol` has no member for reads `ANY` with the protocol here (on `PortMapping`,
  which has no `ANY`, the read raises); the empty tuple
  means that the reported fields are the whole match. A rule that carries one matches part of the
  traffic its other fields describe. On a write, a rule equal to a held one keeps that rule and its
  conditions; a rule that names a condition no held rule carries is refused per value; a rule given
  without the held rule's conditions is another rule, written without them. The words are part of
  the key of every rule that has one (`ShapingRule`, `QosRule`, `UplinkSelectionRule`,
  `PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule`, `VpnExclusion`, `OutboundNatRule`),
  compared as a set. When a later release gives a condition a field, its word stays here for the
  deprecation period. `Firewall.add_port_mapping` refuses a mapping with a word per value. A
  released construction stays valid. Migration: a driver fills it on every rule it reports, names
  the value in each word, sorts the words and pairs rules by the key including them; a consumer that
  takes a rule for the whole match reads it first, as
  `testoperations.segmentation:find_matching_deny` does (`### testoperations`, *Changed*). Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P4; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P3, P4; PRs #141, #145.
- **enum members** `testprotocols.models:AccessPolicyType.MAC_AUTH`, `DOT1X_OR_MAC_AUTH`,
  `BLOCKED` — a port that authenticates by MAC address through an AAA server, one that accepts
  802.1X or MAC authentication, and one whose policy admits nobody. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P1; PR #144.
- **field** `testprotocols.models:SwitchPort.allows_no_vlan` — `bool = False`, keyword-only:
  `True` a trunk whose VLAN list is held empty, so that it carries no VLAN of the list;
  `allowed_vlans=[]` alone means every VLAN. `True` beside a VLAN, or on a port that is no
  trunk, is malformed (`ValueError`). Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P2; PR #144.
- **enum member** `testprotocols.models:AggregationMode.PAGP` — a group negotiated with PAgP.
  Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P3; PR #144.
- **model** `testprotocols.models:PortQosRule` — `rule: QosRule` and `managed: bool`, frozen: a
  rule as `SwitchQos.get_port_rules` reports it, and whether it is an entry of the list
  `set_rules` manages. Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P4; PR
  #144.
- **fields** `testprotocols.models:DhcpReservation.enabled`, `DhcpOption.enabled` — `bool =
  True`, keyword-only: the entry's own switch as configured; not part of its key. They reach
  `VlanConfig` and `InterfaceDhcpConfig`. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P7; PR #144.
- **enum and fields** `testprotocols.models:DiscardNotice`, `StaticRoute.discard` (`bool =
  False`), `StaticRoute.discard_notice` (`DiscardNotice | None = None`) — a route that drops its
  traffic, and whether the sender is told (`SENT`, `SILENT`, `UNSTATED`). `gateway` and
  `interface` are then both `None`, and the notice is given exactly when `discard` is `True`
  (`ValueError` otherwise). `UNSTATED` may be written: the driver then touches no setting that
  decides the notice. Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P8; PR
  #144.
- **enums** `testprotocols.operator_login:NoCheck`, `AccountingScope` — with the constant
  `NO_CHECK` and the alias `AccountingServer = str | ServerById | AaaProtocol`, exported from
  `testprotocols`: the login or authorization entry that admits without a check, and what an
  accounting record reports. Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P9,
  P10; PR #144. `ServerById`: Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P3; PR
  #162.
- **field** `testprotocols.models:AaaServerConfig.acct_secret` — `Secret | None = None`,
  keyword-only, left out of `repr`: the accounting secret where it is another one than `secret`;
  `None` means that `secret` serves both. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P12; PR #144.
- **enum and models** `testprotocols.models:OspfAddressFamily`, `OspfProcess`, `BgpProcess` —
  the first two defined in `testprotocols.models.switch_routing`, the third in
  `testprotocols.models.sdwan_appliance`, both records frozen and keyword-only:
  `OspfProcess(vrf, version, address_family, device_id)`, one entry of
  `Ospf.list_ospf_processes`, its `address_family` one of `IPV4_UNICAST`, `IPV6_UNICAST`,
  `IPV4_MULTICAST`, `IPV6_MULTICAST`, `NONE` where the process holds no address family, or
  `UNSTATED` where the device does not say which one;
  `BgpProcess(vrf, device_id)`, one entry of `Bgp.list_bgp_processes`. `device_id` is the
  device's own ID or name, a label and never an argument, `None` where the family gives none.
  Proposal `docs/proposals/2026-12-25-routing-processes.md` P1, P2; PR #143.
- **field** `testprotocols.models:SLAPolicy.min_mos` — `float | None = None`, keyword-only: the
  lowest voice-quality score (Mean Opinion Score, 1 to 5) that meets the policy, a minimum where the
  other three thresholds are maxima; `None`: no such threshold. A family without it refuses a value
  per value, naming the field, and reads `None`. A released construction stays valid. Migration: a
  driver reports and writes it where its device has it, and refuses it otherwise. Proposal
  `docs/proposals/2026-12-27-sla-policy-thresholds.md` P1; PR #157.
- **fields** `testprotocols.models:SLAPolicy.use_remote_status`, `probe_thresholds`,
  `best_path_fallback`, `utilization_thresholds` — four further conditions of a policy, each
  keyword-only: whether the device also judges a path by the SLA status the other end reports
  (`bool = False`); limits on what a separate probe measures; how the device picks a path where none
  meets the policy; and limits on how busy the device is, which raise an incident and steer no
  traffic (the other three `None` by default: no such condition in a form the field can state; a
  word of `unreported_conditions` stands for one held in another form). A family without a condition
  refuses a value per value, naming the field, and reads `None` or `False`. A probe the device does
  not hold is a `KeyError`. A released construction stays valid. Migration: a driver reports and
  writes each one its device has, and refuses the others. Proposal
  `docs/proposals/2026-12-27-sla-policy-thresholds.md` P1; PR #157.
- **enum and models** `testprotocols.models:PathMeasure`, `BestPathFallback`, `ProbeLimit`,
  `ProbeThresholds`, `UtilizationThresholds` — the values of these fields. `PathMeasure` is
  `LATENCY`, `JITTER` or `LOSS`; `BestPathFallback(criteria)` names the measures in the order they
  are applied, with an optional tolerance for each; `ProbeLimit(maximum, probe)` is one limit and
  the name of the probe that measures the figure; the other two are keyword-only groups of optional
  limits, and an empty one is a `ValueError`. All four records are frozen. Proposal
  `docs/proposals/2026-12-27-sla-policy-thresholds.md` P1; PR #157.
- **field** `testprotocols.models:SLAPolicy.unreported_conditions` — `tuple[str, ...] = ()`,
  keyword-only, last: each condition of the policy that no field states, or that its field cannot
  state in full, in the device's own words and with its value, sorted; `()`: none. It is no input
  and no part of the key. On a write the words must be those of the held policy, and the conditions
  then stay; a held word left out, and a word the held policy does not carry, are refused per value,
  naming the word, and `remove_sla_policy` is the way out. A released construction stays valid.
  Migration: a caller that updates a held policy writes the policy it read with the change made; a
  driver that carried such a setting unreported reports it. Proposal
  `docs/proposals/2026-12-27-sla-policy-thresholds.md` P1; PR #157.
- **enum and field** `testprotocols.models:UnmetPolicyAction`,
  `testprotocols.models:UplinkSelectionRule.when_no_path_meets` — `UnmetPolicyAction | None = None`,
  keyword-only, last: what happens to the traffic of a rule where no path meets its SLA policy.
  `DROP`: drop it. `BEST_PATH`: use the path the policy's `best_path_fallback` picks. `None`: the
  rule holds no such setting. A value without a `performance_class` is a `ValueError`. A family
  without the setting refuses a value per value and reads `None`. A released construction stays
  valid. Migration: a driver reports and writes it where its device has it, and refuses it
  otherwise. Proposal `docs/proposals/2026-12-27-sla-policy-thresholds.md` P2; PR #157.
- **field** `testprotocols.models:SwitchAclRule.beyond_binding` — `bool = False`, keyword-only:
  `True` where the device holds the rule once, in a table all interfaces share, and it filters other
  bindings too. `AccessLists.set_acl` writes such a rule like any other of the list: one the list
  leaves out is removed for every binding. A family that binds lists reads `False` and refuses
  `True` per value. Migration: none; a released construction stays valid. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P1 (reshaped by its Design delta of
  2026-12-27); PR #145; *proposed as* a rule that `AccessLists.set_acl` never changes.
- **field** `testprotocols.models:SwitchAclRule.replies_only` — `bool = False`, keyword-only, last:
  `True` where the rule matches only packets of a connection the device already let in, and of
  connections related to it, by the device's own connection tracking. A match on TCP flags stays a
  word in `unreported_matches`. A family without such a match, or one that needs no rule for
  replies, refuses `True` per value. Migration: a driver reports it on every rule that carries
  exactly this match; a consumer that takes a rule for the whole match reads it first. A released
  construction stays valid. Proposal `docs/proposals/2026-12-25-filter-and-nat-rules.md` P1 (its
  Design delta of 2026-12-27); PR #145.
- **models** `testprotocols.models:TableRule` and `RuleSource` — what `AccessLists.get_rule_table`
  returns: `TableRule(rule, source, ingress, egress)`, frozen and keyword-only, *ingress* and
  *egress* the interfaces, lists or zones the rule names on each side, each a `RuleInterface`,
  sorted by name and then by the kind's value, empty for every interface. Several entries on one
  side are alternatives: the rule can match traffic on any of them. Where a rule requires an
  interface and an interface list on one side together, the field holds the interface and
  `rule.unreported_matches` the list. `RuleSource` is `BINDING`, `SHARED`, `OTHER_BINDING`,
  `ZONE_PAIR`, `ZONE_DEFAULT` or `CLOSING`. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P1 (its Design deltas of 2026-12-27 and
  2026-12-28); PR #145.
- **models** `testprotocols.models:RuleInterface` and `RuleInterfaceKind` — what a `TableRule` names
  where it names interfaces: `RuleInterface(name, kind)`, frozen, the device's own name and what
  kind of object it is. `RuleInterfaceKind` is `INTERFACE`, `INTERFACE_LIST`, `ZONE` (a zone object
  of the device; a family that holds its zones as interface lists reads `INTERFACE_LIST`) or
  `UNSTATED`, where the rule gives the name only and the device does not settle the kind. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P1 (its Design delta of 2026-12-27, first
  review of PR #145); PR #145.
- **fields** `testprotocols.models:L3Rule.src_cidrs` and `dst_cidrs` — `tuple[str, ...] | None =
  None`, keyword-only: the typed forms of the deprecated address texts, the empty tuple meaning any
  address. A driver fills both forms; a family that holds one address per side refuses several per
  value; a domain name reads `()` with the condition in `unreported_matches`. Read them with
  `testoperations.pairs.l3_rule_src_cidrs` and `l3_rule_dst_cidrs`. Migration: fill `src_cidrs` and
  `dst_cidrs`; a rule built for a write member fills the text form too until removal. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P7; PR #145.
- **enum and field** `testprotocols.models:LimitScope` (`CLASS`, `CLIENT`) and
  `ShapingRule.limit_scope` — `LimitScope = LimitScope.CLASS`, keyword-only: whether all traffic the
  rule matches shares `bandwidth_limit_kbps` or each client has the limit for itself. Migration:
  fill `limit_scope`; refuse the scope the device does not hold. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P9; PR #145.
- **enum and fields** `testprotocols.models:SyslogTransport` (`UDP`, `TCP`, `TLS`, `BEEP`,
  `UNSTATED`: neither the device nor its documentation says how the messages travel), defined in
  `testprotocols.models.syslog`, and `SyslogServer.transport`, `SyslogServer.vrf`,
  `SyslogServer.tls_profile` — how the messages travel, the routing instance the destination is
  reached in (`None` the driver's default instance) and the device's own name of the object that
  verifies the
  server of a `TLS` destination; keyword-only, after `enabled`, defaults `SyslogTransport.UDP`,
  `None` and `None`. The *port* default stays 514 for every transport. A released construction stays
  valid. Migration: see *Breaking for driver authors* and *Consumer action*. Proposal
  `docs/proposals/2026-12-25-syslog-transport.md` P1, P2; PR #151; *proposed as* `SyslogTransport`
  without `UNSTATED`, a transport nobody states making the read raise.
- **fields** `testprotocols.models:StaticRoute.probe_owner`, `probe_id` — the followed probe by its
  whole key; default `None`. Proposal `docs/proposals/2026-12-27-probes-and-routes-shown.md` P2; PR
  #155.
- **fields and enum** `testprotocols.models:StaticRoute.gateway_learned`, `gateway_vrf`,
  `testprotocols.models:GatewayVrf` — a next hop learned by DHCP or PPP, and the instance a next hop
  is looked up in. Proposal `docs/proposals/2026-12-27-probes-and-routes-shown.md` P4, P5; PR #155.
- **field** `testprotocols.models:ShapingRule.limit_group` — rules with one value share one limit;
  `None`, the default, is a limit of the rule's own. The rules of a group state one limit, one burst
  and one scope; different priorities are refused per value where the object that holds the limit
  also holds the priority. Proposal `docs/proposals/2026-12-27-every-rule-shown.md` P6 and its
  "Design delta (2026-12-27)" (the priorities); Proposal `docs/proposals/2026-12-27-burst-size.md`
  P1; PRs #155, #156.
- **fields and enum** `testprotocols.models:VlanConfig.vrf`, `DhcpLease.vrf`,
  `DhcpLease.network_name`, `testprotocols.models:LeaseVrf` — the instance of a LAN network and of a
  lease, and the network of a lease without a VLAN id. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P2; PR #155.
- **fields and models** `testprotocols.models:BgpConfig.advertisement_rules`, `neighbor_ranges`,
  with `testprotocols.models:AdvertisementRule`, `PrefixRange`, `BgpNeighborRange`, `AsRange` — the
  rules that decide what is advertised, and the neighbours accepted from a range. `None`, the
  default, makes no statement on a write. A range is identified by its `groups` and `prefix`, and its
  `accepted_as`, `enabled` and `ipv4_unicast` state what the range holds itself, `None` where it
  holds none; `accepted_as=()` is a filter that accepts no AS number. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P4, P5 and its two Design deltas;
  `docs/proposals/2026-12-28-bgp-peer-groups.md` P3 and its Design delta; PRs #155, #160;
  *proposed as* a caller error for `accepted_as=()`.
- **models and enums** `testprotocols.models:PolicyRoute`, `PolicyRouteAction`,
  `PolicyRouteTraffic`, `PolicyTableRule`, `PolicyListName`, `InterfaceGroup` — the records of the
  three new reads. Proposal `docs/proposals/2026-12-27-every-rule-shown.md` P3, P4, P5, P7; PR #155.
- **models and enum** `testprotocols.models:ProbeKey`, `EchoCount`, and the fields
  `ProbeConfig.owner`, `probe_id`, `source_interface`, `echo_count` — the device's own key of a
  probe, the interface it sends from and its echoes per run; all four default to `None`. Proposal
  `docs/proposals/2026-12-27-probes-and-routes-shown.md` P1; PR #155.
- **models and enums** `testprotocols.models:RedundancyKind`, `GlbpBalancing`, `GlbpSettings`, and
  the fields `RedundancyGroup.family`, `RedundancyGroup.glbp` — VRRP, HSRP, GLBP, a warm spare or an
  anycast gateway, and the settings only a GLBP group has. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P1; PR #155.
- **enum member** `testprotocols.models:RedundancyRole.ACTIVE_ACTIVE` — the role of every member of
  an anycast gateway, where all forward and none is elected; a caller error (`ValueError`) for a
  group of another kind. Proposal `docs/proposals/2026-12-27-lan-and-routing-records.md` P1 and its
  "Design delta (2026-12-27)"; PR #155.
- **field** `testprotocols.models:OspfConfig.unplaced_interfaces` — `tuple[str, ...] | None = None`:
  the interfaces for which the configuration does not tell whether OSPF runs on them. A finding: a
  read always gives a tuple, `None` on a write makes no statement. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P6; PR #155.
- **models and fields** `testprotocols.models:AaaContainer`, `AaaContainerKind` (`ENTRY`,
  `SERVER_GROUP`), and `testprotocols.models:AaaServerConfig.server_id`, `AaaServerConfig.held_in`,
  `AaaServerConfig.vrf`, `AaaServerConfig.group_vrfs` — the device's own identifier of an AAA server,
  the entry or group it exists only in, its routing instance, and the instances its groups give where
  they decide; keyword-only, defaults `None`, `None`, `None`, `()`. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P1; PR #155.
- **field** `testprotocols.models:NtpServer.vrf` — `str | None = None`, keyword-only: the routing
  instance the server is reached in, part of its key; `None` is the default one. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P2; PR #155.
- **enum member and field** `testprotocols.models:SyslogRole.NONE`,
  `testprotocols.models:SyslogServer.other_messages` — no role in full, and the messages a destination
  receives beside its roles, sorted and in the device's own words (`tuple[str, ...] = ()`,
  keyword-only). Proposal `docs/proposals/2026-12-27-servers-channels-bindings.md` P5; PR #155.
- **enum member** `testprotocols.models:BindingSource.UNKNOWN` — read only: the device does not say how
  the entry came in, or says it in a word the driver does not recognise. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P6; PR #155.
- **models and field** `testprotocols.models:LimitBurst`, `BurstRate`,
  `testprotocols.models:ShapingRule.limit_burst` — what a rate limit lets through above its rate:
  `LimitBurst(committed_bytes, excess_bytes, peak_bytes, rate)`, the amounts in bytes, and
  `BurstRate(kbps, threshold_kbps, window_ms)`, a higher rate for a time; both frozen and
  keyword-only. `limit_burst` is `LimitBurst | None = None`, keyword-only: `None` is "none stated",
  never "no burst". It is not part of the rule's key. Proposal
  `docs/proposals/2026-12-27-burst-size.md` P1; PR #156.
- **enum and fields** `testprotocols.models:SourcesCover`, `SnmpCommunity.view`,
  `SnmpCommunity.sources_cover` — the MIB view a community is limited to (`None`: limited to none),
  and whether its sources decide every request or those of their own address family alone. Both are
  keyword-only and default to `None`. Proposal `docs/proposals/2027-01-01-router-state-as-found.md`
  P1; PR #162.
- **enums** `testprotocols.operator_login:DevicePassword`, `AfterRefusal`,
  `LocalAccounts.ALSO_AFTER_REFUSAL`, `LocalAccounts.LOCAL_LOGINS_ONLY` — the shared password of the
  privileged level as a login source, what follows a server's refusal, and the local accounts asked
  also after a refusal or for local logins only. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P2; PR #162.
- **model** `testprotocols.models:ServerById` — a held AAA server named by its
  `AaaServerConfig.server_id` in an order; a type of its own, never taken for a name. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P3; PR #162.
- **field** `testprotocols.models:ManagementBinding.line` — `str | None = None`, keyword-only: one
  range of remote-login lines, in the words of `RemoteLoginLine.line`; `None` is all of them.
  Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P4; PR #162.
- **field** `testprotocols.models:FlowExportConfig.source_interface` — `str | None = None`,
  keyword-only: the interface the export is sent from, on a family that names one. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P7; PR #162.
- **enum** `testprotocols.aaa_client:NoAccounting` — with the constant `NO_ACCOUNTING`, exported
  from `testprotocols`: the request to take a server's accounting port away. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P8; PR #162.
- **fields** `testprotocols.models:RoutedInterface.vrf`,
  `testprotocols.models:RoutedInterface.description` — each `str | None = None`, keyword-only: the
  routing instance the interface is in (`None` is the default one; no part of the key) and the free
  text the device holds on it (`None`: it holds none). Proposal
  `docs/proposals/2027-01-02-router-settings.md` P1; PR #164.
- **fields** `testprotocols.models:BgpNeighbor.password`,
  `testprotocols.models:BgpPeerGroup.password` (`Secret | None = None`, left out of `repr`),
  `testprotocols.models:BgpNeighbor.description`, `testprotocols.models:BgpPeerGroup.description`
  (`str | None = None`) — keyword-only: the secret of the TCP MD5 signature (RFC 2385) and the free
  text that the neighbour or the group holds itself. Proposal
  `docs/proposals/2027-01-02-router-settings.md` P2; PR #164.
- **enum members** `testprotocols.models:BgpSetting.PASSWORD` (`"password"`),
  `testprotocols.models:BgpSetting.DESCRIPTION` (`"description"`) — a neighbour's *maybe_inherited*
  can name the two new settings. Proposal `docs/proposals/2027-01-02-router-settings.md` P2; PR
  #164.
- **fields** `testprotocols.models:NtpServer.source`,
  `testprotocols.models:NtpServer.source_interface` — each `str | None = None`, keyword-only: the
  address or the interface the server's entry names as the source of its requests. Proposal
  `docs/proposals/2027-01-02-router-settings.md` P3; PR #164.
- **fields** `testprotocols.models:SyslogServer.source`,
  `testprotocols.models:SyslogServer.source_interface` (`str | None = None`),
  `testprotocols.models:SyslogServer.facility` (`int | None = None`) — keyword-only: the source of
  the messages to the destination, and the facility number (RFC 5424, 0 to 23) its entry puts on
  each. Proposal `docs/proposals/2027-01-02-router-settings.md` P4; PR #164.
- **fields** `testprotocols.models:VpnHub.tunnel_address`,
  `testprotocols.models:VpnPeerStatus.tunnel_address` — each `str | None = None`, keyword-only: the
  hub's, or the far end's, own address inside the overlay; part of what identifies a hub, and of a
  session's key. Proposal `docs/proposals/2027-01-02-router-settings.md` P5; PR #164.
- **fields** `testprotocols.models:AaaServerConfig.source`,
  `testprotocols.models:AaaServerConfig.source_interface` (`str | None = None`),
  `testprotocols.models:AaaServerConfig.timeout_ms` (`int | None = None`) — keyword-only: the source
  of the requests to a login server, and how long the device waits for the answer to one, in
  milliseconds. Proposal `docs/proposals/2027-01-02-router-settings.md` P6; PR #164.
- **enum** `testprotocols.aaa_client:NoOwnSetting` — with the constant `NO_OWN_SETTING`, exported
  from `testprotocols`: the request of `update_server` to take a server's own source or timeout
  away. Proposal `docs/proposals/2027-01-02-router-settings.md` P6; PR #164.

#### Changed

- **protocol members** `testprotocols.nat_rules:NatRules.get_one_to_one_rules`,
  `get_one_to_many_rules`, `get_port_forwarding_rules` (released on `ApplianceNat`),
  `testprotocols.traffic_shaping:TrafficShaping.get_shaping_rules`,
  `testprotocols.switch_qos:SwitchQos.get_rules` — released results: each record carries its own
  state (`PortForwardRule.enabled`, `OneToOneNatRule.enabled`, `ShapingRule.enabled`,
  `QosRule.enabled`), and an entry or a rule the device holds switched off is returned in its
  place, with `enabled=False`, where a driver may have left it out or read it in use; a list
  write that leaves such an entry out removes it, where it was left alone, and a request of its
  key writes it, where it was refused. No sentence of the other members changes. Migration: a
  driver reports each entry and rule with its state, and a caller reads `enabled` before it
  takes an entry or a rule for one that applies.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P12, P13; PR #132.
- **protocol members** `testprotocols.l3_firewall:L3Firewall.get_outbound_rules`,
  `get_inbound_rules`, `get_vpn_rules`, `testprotocols.packet_filter:PacketFilter.list_rules`,
  `get_rule`, `testprotocols.firewall_zones:FirewallZones.list_zones`, `list_forwarding` —
  released results: each record carries its own state (`L3Rule.enabled`,
  `FirewallRule.enabled`, `Zone.enabled`, `ZonePolicy.enabled`), and an object the device holds
  switched off is returned in its place, with `enabled=False`, where a driver may have left it
  out, read it in use or raised over it; `PacketFilter.add_rule` counts a rule that is off in
  its `position`, as it counted it on every family that holds one. No sentence of the other
  members changes. Migration: a driver reports each object with its state, and a caller reads
  `enabled` before it takes a rule, a zone or a pair for one that applies.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P11; PR #132.
- **protocol member** `testprotocols.switch_acl:SwitchAcl.get_acl` — released result: the list
  it returns carries each rule's own state in `SwitchAclRule.enabled`, and a rule the device
  holds switched off is returned in its place, with `enabled=False`, where a driver may have
  returned it in use or left it out; no sentence of the member changes. Migration: a driver
  of the deprecated `SwitchAcl` reports each rule with its state, and a caller reads
  `enabled` before it takes a rule for one that matches.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P10; PR #132.
- **protocol members** `testprotocols.bgp:Bgp.get_bgp_config`, `Bgp.get_bgp_neighbors`,
  `testprotocols.ospf:Ospf.get_ospf_config`, `Ospf.set_ospf_config` — `get_bgp_config` lists
  every neighbour the process holds, whatever its own state, with `BgpNeighbor.enabled` and
  `ipv4_unicast`; `get_bgp_neighbors` lists every configured neighbour, whatever its own state or
  the process's; `get_ospf_config` reports every interface statement and every area the process
  holds, whatever its own state, an area held switched off in `areas` and in `disabled_areas`;
  `set_ospf_config` reports an area for every area an interface names, whatever the interface
  statement's own state. A driver that left such a neighbour, statement or area out, raised over
  it, or read it as on, states it. A write sends the fields: `False` switches a held neighbour
  or statement off, or creates it switched off; a hand-built interface statement states "on", so a
  released hand-built write switches a held-off one on (a neighbour: `BgpNeighbor.enabled`, above).
  Text and fields; the
  signatures are unchanged. Migration: as *Consumer action* states.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P6, P7; PR #132.
- **protocol members** `testprotocols.appliance_vlans:ApplianceVlans.list_vlans`,
  `testprotocols.interface_dhcp:InterfaceDhcp.get_interface_dhcp` — `list_vlans` reports a VLAN
  held switched off, with `VlanConfig.enabled` `False`, and leaves none out for its state;
  `get_interface_dhcp` reports a server or relay held switched off with its mode, its settings
  and `enabled=False`, and `DhcpMode.DISABLED` only for an interface that holds none. A driver
  that read such an object as `DISABLED` or as on, or left it out, states it. Released reads
  whose result changes, at once and without an opt-in selector: on the router and switch
  families that read a held server or relay as `DISABLED`, `get_interface_dhcp`, and on 3
  appliance families `ApplianceVlans.get_vlan` / `list_vlans`, now read it as `SERVER` or
  `RELAY` with `enabled=False` (`dhcp_enabled=False`). The return type is unchanged and no value
  leaves `DhcpMode`; `DhcpMode.DISABLED` keeps its one meaning, "holds none", by which reading a
  held server as `DISABLED` was false; and the reviewed drivers showed three old behaviours
  (read as `DISABLED`, read as on, raise), so no single old reading could be kept behind a
  selector. Text only; the signatures are unchanged. Migration: a driver whose family has no
  switch reads `True` and refuses `False` per value.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P5, P14; PR #132.
- **behaviour** driver-facing rules, "Own state" and "Kinds of state" — `docs/archetypes/README.md`,
  "Driver-facing rules" (seventeen rules after this change), gains two rules and amends four. "Own state": every
  object a capability manages has its own state, read and written through its own member; a read
  reports an object whatever its own state; a member concerns only its own object and never looks
  at, depends on or changes another, whatever that object's state; a family that cannot hold a state
  reads the value every object has there and refuses a write of another per value
  (`NotSupportedError`) before anything is sent; a statement a family keeps without applying reads
  as its own state off, and a setting so held inside an object as not set, since the device itself
  treats it as absent from its active configuration; an inner entry the record holds as a plain
  value, with no state field, is one the record cannot state while it is held switched off: the read
  raises naming it ("Ambiguous object"), and a write that would change it raises the same error;
  objects with no record of their own, listed by identifier, carry a list of the identifiers held
  switched off. "Kinds of state": an administrative state is a setting someone configured and a
  member writes it, an operational state is what the device finds and no member writes it, and a
  field and an enum hold one kind; where a family gives one word for both, the operational field
  reports the operational value that word implies. "No side effects" sentence 3 now reads: a write
  is sent whatever the state of a setting it depends on, the driver never sets that setting itself,
  and where the device refuses the write the call raises a rejection error; sentence 1 gains that it
  binds what the driver sends, and the refusal sentences of the paragraph are removed. "Read and
  write reach", "Ambiguous object" and "Undo" gain one sentence each, so that an object's own state
  is never an unreported parameter or the ambiguous part where its record has a field for it, and
  the loss "Undo" means is one inside the member's own object. Question 8 of
  `docs/proposals/README.md` now says the write is sent whatever the dependent setting's state;
  question 12 drops "disabled" from the reasons a read may leave objects out, adds that an object is
  not left out for its own state where at least two reviewed families document the form, and gains
  the check "Kinds of state" (the question now applies eight checks). Text only; no signature
  changes. Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P1; PR #132.
- **field** `testprotocols.models:SnmpCommunity.name` — retyped from `str | None` to `Secret`,
  in the unreleased row for `SnmpCommunity`: the read gives the community string in the form
  the family holds it, no longer `None` on every family. Text and type only; no released
  symbol changes.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P10; PR #124.
- **fields** `testprotocols.models.switch_routing:InterfaceDhcpConfig.pool_start`, `pool_end`
  (`str | None = None`) — the first and last dynamic address; `None` is the widest range the
  device's own form holds in the pool subnet, minus the reserved ranges; whether it includes the
  gateways' own addresses is the family's, which the driver's docstring states, and a test that
  needs exact bounds gives them. Every reserved range must lie inside the bounds; a driver
  rejects a configuration whose range lies outside them before any write, and a family with no
  pool-bounds setting rejects non-`None` bounds the same way (`NotSupportedError` before any
  write); every existing `InterfaceDhcp` driver (the switch and appliance archetypes' too) owes
  that refusal, never a silently ignored bound (`SPLITS.md` 2026-10-20). Design
  `docs/architecture/cpe-gateway-protocol-design.md` M25, M26; Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P6; PRs #101, #144.
- **field** `testprotocols.models.wifi:WifiMeshNode.backhaul_link` (`WifiMeshLink | None = None`)
  — each agent's wireless backhaul link where the family publishes it; `None` where it does not
  or where the backhaul is wired. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M34; PR #101.
- **docstrings** `testprotocols.wan_link_admin:WanLinkAdmin`, `testprotocols.wifi_mesh:WifiMesh`,
  `testprotocols.tr069_client:Tr069Client.force_inform`,
  `testprotocols.wifi_onboarding:WifiOnboarding` — the WAN lever is published by closed
  gateways too, not only by the Linux twin (`SPLITS.md` 2026-10-20); the mesh and onboarding
  modules state the documented unsupported case (`NotSupportedError`) instead of
  `NotImplementedError`; `force_inform` says what it provokes and names no vendor command or
  daemon. Text only, no change to a signature. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M28, M33, M22, M24;
  PR #101.
- **docstrings** `testprotocols.wan_link_admin:WanLinkAdmin`,
  `testprotocols.devices.sdwan:SdwanApplianceDevice`, `testprotocols.models:UplinkState` — an
  SD-WAN appliance composes `WanLinkAdmin` where its management plane holds a setting that
  switches an uplink off, and `bring_wan_down` and `bring_wan_up` name the setting's paired
  read (`WanUplinks.get_uplink(uplink).admin_enabled` on the appliance); the appliance
  archetype composes it as `wan_admin` (see *Breaking for driver authors*). No member names an
  uplink's own setting: it is `UplinkStatus.admin_enabled`. Text only, no change to a
  signature.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P17; PR #132.
- **attributes** `testprotocols.devices.sdwan:SdwanApplianceDevice.appliance_nat` and `uplinks`,
  `testprotocols.devices.switch:L2Switch.radius` — now annotated `NatRules`, `WanUplinks` and
  `AaaClient`, the same classes as the released `ApplianceNat`, `ApplianceUplinks` and
  `RadiusClient` (aliases); no change for a device or a caller.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M4–M6, M35; PR #66.
- **docstring** `testprotocols.models:DhcpOption` — states that the option code fixes an
  `INTEGER` value's width, and that a driver refuses a value its device cannot carry, as for any
  value; text only, no new refusal and no change to a field.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M90; PR #66.
- **parameters** `testprotocols.traffic_shaping:TrafficShaping.set_uplink_bandwidth(down_kbps, up_kbps)`
  — not negative; a driver refuses a negative value before any device I/O. Migration: pass
  non-negative limits.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M79; PR #66.
- **type checking** the `disallow_any_explicit` exemptions in `testprotocols`: the
  deprecated `PcapCapture.start_tcpdump` moves from the compatibility exemptions to the
  deprecation-period ones, which are now 11 (0.13.0: 10), and the compatibility exemptions
  on live members are now 15 (0.13.0: 16; `flash_via_bootloader` stays). Internal; the
  contract is unchanged.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M37; PR #66.
- **docstrings** `testprotocols.firewall_zones:FirewallZones.add_zone_network` and
  `testprotocols.firewall_zones:FirewallZones.remove_zone_network` — state that a family
  whose zones keep only interfaces refuses them (the device has no zone networks to add or
  remove). Text only; the signatures are unchanged.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` §6 Method grain,
  M61; PR #66.
- **docstrings** `testprotocols.routed_interfaces:RoutedInterfaces.set_interface` and
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config` — on a family whose overlay is
  switched off on its tunnel interface, that setting is the overlay's own
  (`SiteToSiteVpnConfig.enabled`): the tunnel's record reports it as its `enabled`, and a write
  of it is sent, `get_vpn_config` then reports the new state too, and the driver states the
  shared place. Text only; the signatures are unchanged. design
  `docs/architecture/managed-router-protocol-design.md` §6 Method grain, M58, M68; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P3, P4,
  `docs/proposals/2026-12-24-driver-rules.md` P5; PRs #66, #132, #141.
- **docstrings** `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules` and
  `set_uplink_bandwidth` — a family that marks a packet once for both a rule's limit and an
  uplink's downlink limit refuses per value a rule limit beside a held downlink limit, and the
  reverse. Text only; the signatures are unchanged.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` §6 Method grain,
  M59; PR #66.
- **docstrings** `testprotocols.aaa_client:AaaClient.add_server` and `update_server` — on a
  family whose login accounting is one switch for every server, an entry is sent whatever that
  switch's state, with or without an accounting port, and the driver states the shared switch.
  Text only; the signatures are unchanged. design
  `docs/architecture/managed-router-protocol-design.md` §6 Method grain, M60; Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P8,
  `docs/proposals/2026-12-24-driver-rules.md` P5; PRs #66, #124, #141.
- **docstrings** `testprotocols.static_routes:StaticRoutes.add_static_route`,
  `remove_static_route` and `list_static_routes` — a family that keeps the overlay's default
  route (`SiteToSiteVpn`) in the static route table leaves it out of the list and reserves its
  name: `add_static_route` of that name raises `ValueError`, `remove_static_route` raises
  `KeyError`. Text only; the signatures are unchanged.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` §6 Method grain,
  M70; PR #66.
- **docstrings** `testprotocols.bgp:Bgp.set_bgp_config`, `testprotocols.ospf:Ospf.set_ospf_config`,
  `testprotocols.gateway_redundancy:GatewayRedundancy.set_group`,
  `testprotocols.link_aggregation:LinkAggregation.set_group`,
  `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp`,
  `testprotocols.routed_interfaces:RoutedInterfaces.set_interface`,
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config` and
  `testprotocols.firewall_zones:FirewallZones.create_zone`, `add_zone_interface`,
  `set_zone_defaults` and `set_forwarding` — each states its failure outcome in the sentence
  the record-shaped writes carry ("A write rejected at any step raises naming the step; the
  driver puts nothing back. The state is then the as-found … where the family commits
  atomically, otherwise the steps applied before the rejection."). Text only; the signatures
  are unchanged.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M91; PR #66.
- **docstrings** `testprotocols.bgp:Bgp.set_bgp_config`,
  `testprotocols.ospf:Ospf.set_ospf_config`,
  `testprotocols.link_aggregation:LinkAggregation.set_group`,
  `testprotocols.ntp_config:NtpConfig.set_ntp_servers`,
  `testprotocols.syslog_config:SyslogConfig.set_syslog_servers`,
  `testprotocols.routed_interfaces:RoutedInterfaces.set_interface`,
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config`,
  `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp` and
  `testprotocols.firewall_zones:FirewallZones.create_zone` — each states what its paired read
  reports after the write where devices normalise it (the order of the listed items, OSPF area
  IDs and areas, syslog roles, a default MTU, a reserved range's comment); a driver reads
  nothing back. A removed BGP or OSPF process reads `None` and `OspfConfig.router_id` carries
  the configured router ID only, so neither a disabled process nor the chosen router ID is
  stated as a normalisation (reversible writes P7); a hub-role device's hubs are read where held
  and a write carrying hubs under a non-spoke role is accepted or refused per value, so hubs
  outside the spoke role are no normalisation either (reversible writes P9).
  `testprotocols.models.switch_routing:InterfaceDhcpConfig` and
  `InterfaceDhcp.get_interface_dhcp` state how the pool bounds compose with the pool: the bounds
  lie inside the pool's subnet (*network* when given, otherwise the interface's), a bound
  outside it is `ValueError` before any write (with *network* given, before any I/O), `None`
  bounds are the widest range the device's own form holds in it, and the read returns the held
  bounds (`SPLITS.md` 2026-12-01). Text only; the signatures are unchanged. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P7, P9,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P6; design
  `docs/architecture/managed-router-protocol-design.md` M92; PRs #66, #124, #144.
- **behaviour** driver-facing rules — `docs/archetypes/README.md` gains the section "Driver-facing
  rules": four rules every driver of a capability follows ("Per-value refusal", "Caller error",
  "Shared-object scope", "Asynchronous read"), which a member docstring cites by name where one
  applies; the stronger forms the proposal words land with its `feat:` PR (the entry below
  on the rule forms). `GAPS.md` opens two
  entries, IPv6 in the released
  address-text fields (the records carry no address-family field and the families differ) and
  `NotSupportedError` and the no-acknowledgement error (named by the contracts, defined by no
  package), and adds a dated update to four entries that stand. Text only; no signature,
  annotation or driver changes. Text the proposal `docs/proposals/2026-12-02-harmonisation.md`
  assigns to its `fix:` PR ("Driver-facing rules and text"), no proposal item id; PR #110.
- **behaviour** the driver-facing rule `Read and write reach` — `docs/archetypes/README.md`,
  "Driver-facing rules", gains a fifth rule: a paired read and write reach the same parameters,
  a write changing only what its read reports and keeping every other parameter of the object;
  an unreported setting is no obstacle (the object is reported, a write that keeps the object
  keeps the setting), a match condition with no field is named on the rule
  (`unreported_matches`), and a removal takes the object whole; `set(get())` sends no write, a
  replace-style write replaces only reported objects, and who created an object plays no part
  unless a member defines ownership by a mark. Interim: the lists and the objects two `GAPS.md`
  entries of 2026-12-26 name are not reported on some families; each read concerned says so in
  its docstring (among them
  `testprotocols.traffic_shaping:TrafficShaping.get_shaping_rules`,
  `testprotocols.appliance_vlans:ApplianceVlans.list_vlans` and
  `testprotocols.static_routes:StaticRoutes.list_static_routes`), and on such a family a test
  does not take the list as complete. `testprotocols.ospf:Ospf.list_ospf_processes` and
  `testprotocols.bgp:Bgp.list_bgp_processes` list every process but those of another device
  context; they raise where the list would be empty and the management interface shows a
  process left out. On the 2 families whose interface does not show a process of another
  virtual device, an empty list does not rule one out. The configuration reads and writes
  answer for the selected instance of the virtual device the driver manages: a process of
  another virtual device or logical system is neither reported nor removed, and where the
  management interface does not show it the driver cannot name it, so neither `None` nor a
  removal that returns rules one out. Each driver states in a `lossy:` line, per member, the
  settings it knows it does not report. The rule binds the members this release adds and the
  unreleased ones, whose drivers follow it; released members are brought under it by the
  released-members proposal announced in PR #115, not by this change. No signature changes. The
  maintainer's decision of 2026-12-05 (recorded in the proposal's Design delta of that date and
  in the body of PR #115), no proposal item id; Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P1; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P1; PRs #115, #141, #145.
- **docstrings** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.remove_policy`,
  `get_application_flows`, `set_default_uplink` and `set_active_active_vpn`,
  `testprotocols.models:UplinkSelectionRule`, `ShapingRule`, `PortForwardRule`,
  `OneToOneNatRule`, `OneToManyNatRule`, `ContentCategory`, `IntrusionMode`, `BgpConfig` and
  `SyslogServer` — each states, citing a driver-facing rule where one applies, what a family
  does where its plane lacks the form: policy rules with no name (`remove_policy` raises
  unsupported-capability; where the plane stores no rule name the read reports `name` `""` and a
  write refuses a non-empty name per value — addendum P7 and P11 replace the 0.14.0 text, a name
  dropped with the loss stated and rules read by position), no per-flow record (an aggregate entry), a primary-uplink preference several
  uplinks share (the others move below, ending their load sharing; stated), no single-tunnel
  form (`False` refused per value), a NAT rule kind bound to no uplink (a named uplink refused
  per value), a performance class, category, intrusion mode or `enabled=False` it cannot
  express (refused per value), a shaping limit (refused per value; addendum P11 removes the
  0.14.0 "or the nearest form with the loss stated"), no port setting for a syslog destination (another port refused per value). Text
  only; the signatures are unchanged.
  Text the proposal `docs/proposals/2026-12-02-harmonisation.md` assigns to its `fix:` PR
  ("Driver-facing rules and text"), no proposal item id;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7, P11; PRs #110, #122.
- **docstrings** `testprotocols.first_hop_security:FirstHopSecurity.set_dhcp_snooping` and
  `set_dai`, `testprotocols.mac_table:MacTable.get_mac_table`,
  `testprotocols.port_security:PortSecurity.set_access_policy`,
  `testprotocols.models:SwitchPort`, `QosRule` and `OspfConfig` — `PER_VLAN` with no VLAN is a
  caller error on a family that has the per-VLAN scope, and `GLOBAL` without a switch-wide form
  is refused per value (addendum P11 replaces the 0.14.0 "every VLAN, stated"); an
  asynchronously computed table is returned complete or raises the no-acknowledgement error; a
  policy type, an isolated port, a voice VLAN, a `cos` or `OspfVersion.V3` the family cannot set
  is refused per value; where the plane stores no rule name the read reports `name` `""` and a
  write refuses a non-empty name per value (addendum P7 and P11 replace the 0.14.0 "dropped with
  the loss stated"). Text only; the signatures are unchanged.
  Text the proposal `docs/proposals/2026-12-02-harmonisation.md` assigns to its `fix:` PR
  ("Driver-facing rules and text"), no proposal item id;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7, P11; PRs #110, #122.
- **docstrings** `testprotocols.router:Router.get_routing_table`,
  `testprotocols.access_lists:AccessLists.set_acl`,
  `testprotocols.syslog_config:SyslogConfig.set_syslog_servers` (and the module),
  `testprotocols.static_routes:StaticRoutes.add_static_route` and
  `testprotocols.device_health:DeviceHealth.read_log_entries` (unreleased) — a plane with no
  routing table returns the routes it publishes and the driver states what it leaves out; a
  binding direction the plane cannot take is refused per value; a family with a fixed number of
  syslog destination slots refuses a longer list per value, and the module names the archetypes
  and host devices that compose `SyslogConfig`; static routes read back in no particular order
  and may read back network-normalised; a log none of whose lines parses reads as an empty
  list, and a family with no event log raises `NotSupportedError`. Text only; the signatures are
  unchanged. Text the proposal `docs/proposals/2026-12-02-harmonisation.md` assigns to its
  `fix:` PR ("Driver-facing rules and text"), no proposal item id; PR #110.
- **docstrings** `testprotocols.routing_read:RoutingRead` — states the three facets a family
  publishes: with a routing table (RIB) the read returns it, learned routes included; with its
  configuration only, the read returns the configuration view and the driver states that
  learned routes are left out (no raise); with neither, the read raises
  unsupported-capability. The released text said the configuration view is universal and that
  a configuration-only product raises unsupported-capability for the learned routes. The
  module and class first lines name the router beside the switch, since the managed router
  composes `RoutingRead` too. Text only; the signatures are unchanged. Text the proposal
  `docs/proposals/2026-12-02-harmonisation.md` assigns to its `fix:` PR ("Driver-facing rules
  and text"), no proposal item id; PR #110.
- **models** `testprotocols.models.syslog:SyslogServer`, `SyslogRole` — defined in the new
  module `testprotocols.models.syslog` (released: `testprotocols.models.sdwan_appliance`), and
  re-exported, unchanged, from `testprotocols.models.sdwan_appliance` and `testprotocols.models`,
  so every released import keeps working; no field changes (`SPLITS.md` 2026-12-03). Migration:
  none.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P9; PR #112.
- **behaviour** `DhcpMode.RELAY` in a `VlanConfig` with no relay targets — now a caller error,
  `ValueError` before any write (released: `NotSupportedError`, every appliance family
  refusing `RELAY` for want of a target). Migration: pass `relay_targets` with `RELAY`; a
  caller that caught `NotSupportedError` for a relay with no targets catches `ValueError`.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P4; PR #112.
- **behaviour** driver-facing rules, what holds for every member —
  `docs/archetypes/README.md`, "Driver-facing rules", states three things as contract: a caller
  error or a refusal is raised before any write to the device; a member a family does not
  support at all is refused and sends nothing; a caller error is a `ValueError` and a per-value
  refusal the unsupported-capability error, text no family could accept being a caller error
  and a value another family accepts and this one cannot express a per-value refusal. A value a
  driver does not check is written as given. The rules "Per-value refusal" and "Caller error"
  say "before any write", as the section first landed. The section also gives a recommended
  order, which is not contract and on which a driver is not graded: a check that depends only
  on the call's arguments before any request, reads included, and, among checks that need the
  same information, a caller error before a per-value refusal. The section no longer admits a
  mapping of a scope a family lacks, and no longer says stronger forms are expected. Migration:
  a driver raises a caller error or a refusal before it writes; the recommended order asks
  nothing of it. Text the proposal `docs/proposals/2026-12-02-harmonisation.md` assigns to its
  `feat:` PR ("Driver-facing rules and text"; Design delta (2026-12-03), amended by Design
  delta (2026-12-04) (f), the maintainer's decision), no proposal item id; PRs #112, #113.
- **field** `testprotocols.models:InterfaceDhcpConfig.relay_targets` — in `DhcpMode.RELAY` at
  least one relay target is required: `RELAY` with an empty list is a caller error,
  `ValueError` before any write (released: not stated; reference families refused it per
  value, raised `ValueError` or wrote a relay with no target). Migration: pass `relay_targets`
  with `RELAY`; a driver raises `ValueError` for an empty list before any write. Text the
  proposal `docs/proposals/2026-12-02-harmonisation.md` assigns to its `feat:` PR (Design delta
  (2026-12-03)), no proposal item id; PR #112.
- **field** `testprotocols.models:LinkAggregationGroup.name` — during the deprecation period of
  its released reading, the group's selector, as each family's released driver read it: the
  family's group identifier, or the group's description where that driver selected by
  description, the driver's docstring stating which with its source, and the read filling it the
  same way; beside a given `group_id` it is written by that reading (a `name` other than
  `group_id` refused per value where it is the identifier), and with `group_id` `None` it selects,
  a group being created under `name` only where `name` is the identifier and the caller chooses
  identifiers, under the assigned identifier where the plane assigns them, and refused per value
  asking for `group_id` where `name` is a description (a driver never chooses a number); after
  the period, the group's description only (`""` where the group holds none), and a family whose
  groups hold no description reads `""` and refuses a non-empty one per value (released: no
  meaning stated). This replaces the 0.14.0 text of the harmonisation proposal's Design delta
  (2026-12-03) (d) ("a free name, kept as the group's description", a free name neither refused
  nor kept where the plane assigns the id, the loss stated). Migration: a driver states its
  reading of `name` with its source and fills `group_id`.
  Text the proposal `docs/proposals/2026-12-02-harmonisation.md` assigns to its `feat:` PR
  (Design delta (2026-12-03) (d)), no proposal item id;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7, P11; PRs #112, #122.
- **field** `testprotocols.models:SyslogServer.roles` — an empty list means the destination
  receives every message of the roles the family can map (all messages on a family with no
  selection per destination), and a family whose mappable roles do not cover every message it
  sends states the loss in its driver; a family that selects messages per role writes
  every role it can map for an empty list, reads those roles back, and refuses, per value, a role it
  cannot map, as does a family that can select per destination in another form; only a family with
  no selection per destination accepts any roles but `SyslogRole.NONE`, sends each destination what
  the device sends, and on a read reports the roles whose messages it sends,
  at least `SyslogRole.EVENT_LOG`, never an empty list (released: no meaning stated); a destination
  switched off is
  reported, with `enabled=False` (`SyslogServer.enabled`). Migration: a driver that wrote no
  destination, or a destination that no rule selects any message for, for an empty list sends
  it every message of the roles it can map, and states the loss where those do not cover every
  message; a driver that selects per role and ignored a role it cannot map refuses it per value; a
  driver that cannot select per destination and read back an empty list reports the roles it
  sends; see *Consumer action*. Text the proposal
  `docs/proposals/2026-12-02-harmonisation.md` records as the maintainer's decision (Design delta
  (2026-12-04) (f)), no proposal item id; the removal of a held destination withdrawn by
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P7, the destination switched off
  reported by `docs/proposals/2026-12-18-own-state-per-object.md` P15; PRs #113, #122, #132.
- **field** `testprotocols.models:OneToOneNatRule.allowed_inbound` — an empty list states no
  inbound allowance of the rule's own, so whether inbound traffic passes is the device's own
  firewall policy, and a test that needs inbound traffic admitted states an allowance; a family
  that cannot hold an allowance refuses a non-empty list per value, never dropping it; a family
  whose plane requires an allowance on every rule refuses an empty list per value (released: no
  meaning stated; addendum P11 replaces the 0.14.0 widest allowance written for an empty list).
  Migration: a driver that dropped a non-empty list refuses it per value; a driver whose plane
  requires an allowance refuses an empty list per value; see *Consumer action*. Text the
  proposal `docs/proposals/2026-12-02-harmonisation.md` records as the maintainer's decision
  (Design delta (2026-12-04) (f)), no proposal item id;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PRs #113, #122.
- **field** `testprotocols.models:StaticRoute.name` — a label, not a key, where the family
  holds one (a name, description or comment field); a family with no such field reads `None` and
  refuses a non-`None` name per value, never dropping it (released: such a product carries the
  name "in their description/comment field or a driver-side mapping"; the rule that such a
  family takes the destination prefix as the name went with one record per next hop).
  Migration: a driver on a family with no such field reads `None` and refuses another name per
  value; a driver that dropped the name, or kept it in a mapping of its own, does the same; see
  *Consumer action*. Text the proposal
  `docs/proposals/2026-12-02-harmonisation.md` records as the maintainer's decision (Design delta
  (2026-12-04) (f)), no proposal item id;
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P2; PRs #113, #124.
- **field** `testprotocols.models:NtpServer.prefer` — a family that cannot mark a preferred
  server refuses `prefer=True` per value, never dropping it (released: no meaning stated).
  Migration: a driver that dropped `prefer=True` refuses it per value; see *Consumer
  action*. Text the proposal
  `docs/proposals/2026-12-02-harmonisation.md` records as the maintainer's decision (Design delta
  (2026-12-04) (f)), no proposal item id; PR #113.
- **docstrings** `testprotocols.first_hop_security:FirstHopSecurity.set_dhcp_snooping` and
  `set_dai`, `testprotocols.syslog_config:SyslogConfig.set_syslog_servers`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_active_active_vpn`,
  `testprotocols.gateway_redundancy:GatewayRedundancy`, `testprotocols.models:PortForwardRule`,
  `OneToOneNatRule`, `OneToManyNatRule`, `UplinkSelectionRule` and `L7Rule` — a switch-wide-only
  product refuses `PER_VLAN` per value (released: it may map `PER_VLAN` to `GLOBAL`), a
  per-VLAN call without its VLAN is a caller error raised before that refusal, and the global
  scope is switch-wide, the VLANs created later included, `GLOBAL` refused per value where the
  plane has no switch-wide form (addendum P11 replaces the 0.14.0 "every VLAN, with the loss
  stated": applying it to every VLAN held now is another setting); a family with a stated maximum number of syslog destinations
  refuses a longer list per value; `set_active_active_vpn` raises where the overlay's tunnels
  are always concurrent or never; a group holding several virtual addresses reads back with its
  first; a NAT rule kind a family binds to exactly one uplink refuses `"any"` per value; a
  steering match or preferred uplink the family cannot express is refused per value; an
  `L7Rule` category match with no counterpart in the family is refused per value. Text only;
  the signatures are unchanged.
  Migration: a driver that mapped `PER_VLAN` to `GLOBAL` on a switch-wide-only product
  refuses `PER_VLAN` per value, after the caller-error check; the other sentences state what
  the reference drivers do, and a driver that differs aligns with the sentence. Text the
  proposal `docs/proposals/2026-12-02-harmonisation.md`
  assigns to its `feat:` PR ("Driver-facing rules and text"; Design delta (2026-12-03)), no
  proposal item id; Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11;
  PRs #112, #122.
- **protocol member** `testprotocols.firewall_zones:FirewallZones.set_zone_defaults` —
  docstring only: on a device whose `NatRules` also writes outbound translation, by
  either pair (`set_outbound_rules` or `set_uplink_translation`), *masquerade* is sent
  like any other field and is the zone's own setting, which `get_outbound_rules` leaves out;
  no signature change. Migration: none. Proposal
  `docs/proposals/2026-12-04-managed-router-scope.md` P1,
  `docs/proposals/2026-12-24-driver-rules.md` P5; PRs #115, #141.
- **docstrings** `testprotocols.models.sdwan_appliance:UplinkSelectionSettings.default_uplink`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_default_uplink` and
  `set_default_uplink` — the designated primary: the uplink the family designates as primary,
  which carries all default-routed traffic that no uplink-selection rule steers elsewhere only
  while `load_balancing_enabled` is not `True`; with load balancing on, default-routed traffic
  is shared and the primary keeps its designation. This replaces the released sentence that the
  default uplink "carries all default-routed traffic"; the names are kept (maintainer decision
  2026-12-06). `""` means the family holds no primary; a driver never names one by position or
  by inference from a cost or priority. `set_default_uplink` "changes only which uplink the
  family designates as primary" (released: "which uplink carries default-routed traffic"). Text
  only; the widening of the `set_default_uplink` parameter is under *Breaking for driver
  authors*. Migration: a driver that named a default by position, cost or priority reads `""`.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P4; PR #122.
- **docstrings** `testprotocols.appliance_vlans:ApplianceVlans`,
  `testprotocols.gateway_redundancy:GatewayRedundancy`,
  `testprotocols.interface_dhcp:InterfaceDhcp`, `testprotocols.link_aggregation:LinkAggregation`,
  `testprotocols.routed_interfaces:RoutedInterfaces`, `testprotocols.switch_ports:SwitchPorts`,
  `testprotocols.port_security:PortSecurity`, `testprotocols.storm_control:StormControl`,
  `testprotocols.spanning_tree:SpanningTree`, `testprotocols.bgp:Bgp`, `testprotocols.ospf:Ospf`,
  `testprotocols.site_to_site_vpn:SiteToSiteVpn`, `testprotocols.l3_firewall:L3Firewall`,
  `testprotocols.l7_firewall:L7Firewall`, `testprotocols.nat_rules:NatRules`,
  `testprotocols.traffic_shaping:TrafficShaping`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager`,
  `testprotocols.content_filtering:ContentFiltering`, `testprotocols.ntp_config:NtpConfig`,
  `testprotocols.syslog_config:SyslogConfig`, `testprotocols.static_routes:StaticRoutes`,
  `testprotocols.models:SiteToSiteVpnConfig`, `BgpConfig`, `OspfConfig`, `StaticRoute` — the
  released paired writes these modules hold, and the module and record docstrings that described
  them, cite "Read and write reach" (`docs/archetypes/README.md`) and lose the sentences
  contrary to it ("Create or replace", "read and replaced whole", "replaces the previous state
  whole", "whole-replace", "whole-config replace", "Whole-config-replace", "replaced as a
  whole" on the L3, L7 and NAT modules, "wholesale", "replaced whole" on the NAT lists, the
  removal of a held syslog destination, "testbed-managed", "testbed-owned"). Text only; the
  signatures are unchanged, and what drivers owe is under *Breaking for driver authors*. A test
  that relied on a write clearing what the read does not show clears it by a member that
  reports it, or not at all.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P7; PR #122.
- **docstrings** `testprotocols.models:BgpSessionState`, `VpnPeerState`, `RouteOrigin`,
  `testprotocols.spanning_tree:SpanningTree.set_mode` —
  the cannot-tell member (`docs/architecture/precise-types-design.md`, "The cannot-tell
  member"). `BgpSessionState` loses "`UNKNOWN` absorbs vendor representations that do not map
  to an FSM state" and states how a non-FSM word maps and what `UNKNOWN` means;
  `VpnPeerState.UNKNOWN`, which had no sentence, is "the driver cannot tell whether the peer is
  reachable"; `RouteOrigin` loses "the back-compat default" and states the admission rule and
  `UNKNOWN` as "the origin is not known". `StpMode.UNKNOWN` is a caller error (`ValueError`)
  on `SpanningTree.set_mode`, raised before any write. `StpMode`'s members are unchanged. Text only; what BGP and routing drivers
  owe is under *Breaking for driver authors*. Migration: a driver that passed
  `StpMode.UNKNOWN` to the device raises `ValueError` before any write.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P8, P9; PR #122.
- **member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config`,
  `SiteToSiteVpnConfig.subnets` — the list states the advertisement of local subnets: an omitted
  reported subnet and a requested subnet the read does not report are refused per value, a subnet
  is withdrawn with `advertise=False`, and on a prefix-list family the flag is the list's
  evaluation of the exact prefix. Migration: list every reported subnet; withdraw with
  `advertise=False`.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P3; PR #122.
- **member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions` — a `FlowMatch` entry
  the device does not hold is refused per value where the family cannot leave its exit to the
  device, and a request holding two entries of one key is a caller error (`ValueError`).
  Migration: pass `VpnExclusion` entries. Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P4;
  PR #122.
- **member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_uplink_selection`,
  `set_uplink_selection` — on a family whose exclusions are rules of the steering list, a rule
  carrying the exclusion members' mark is neither reported nor written, and a request whose
  rules' position relative to a held marked exclusion is not determined by the request is
  refused per value, naming the rule (where what the two lists mean fixes the order, the
  position counts as determined). Migration: read and write exclusions through
  `SiteToSiteVpn`; give each steering rule a position the request determines. Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P4; PR #122.
- **model** `testprotocols.models.sdwan_appliance:UplinkState`, `UplinkStatus` — `UNKNOWN` also
  covers an uplink whose own indicators disagree; an uplink whose state is ambiguous is reported
  with `UNKNOWN`, and one ambiguous in another field makes `get_uplinks` raise naming it.
  Migration: none.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P5; PR #122.
- **member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_default_uplink` — on a
  family that holds no designation, `None` writes nothing and a named uplink is refused per
  value. Migration: pass `None` there.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P5; PR #122.
- **member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.remove_policy` — removes
  only an object of the kind `apply_policy` writes, by its name; where none or several answer,
  or the kind is one another member writes, it is refused, where a driver removed what the name
  matched. Migration: remove a typed rule or policy through its own member.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P8; PR #122.
- **member** `testprotocols.gateway_redundancy:GatewayRedundancy.set_group` — writes the group
  `(group.interface, group.group_id)` and leaves a group of that id on another interface alone,
  where it wrote the group `group.group_id`. Migration: set `interface` to the group's own.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **member** `testprotocols.sip_server:SipServer.remove_endpoint` — during the period, on a
  family that holds no removal of an inbound registration (the PBX), a call whose name answers
  only to a registration is refused per value, where elsewhere it removes the registration and
  warns. Migration: none; `remove_registration` is refused there too.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **member** `testprotocols.ip_routing:IpRouting.delete_route` — on a host that holds two or
  more static routes to *destination*, the call removes every one of them. Migration: a test
  that must keep one of them does not remove the destination on such a host.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **member** `testprotocols.appliance_vlans:ApplianceVlans.delete_vlan` — on a device that holds
  *vlan_id* on two or more parent interfaces, the call removes every VLAN held under the id.
  Migration: a test that must keep one of them does not delete the id on such a device.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **member** `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_uplink_selection`,
  `testprotocols.switch_qos:SwitchQos.set_rules`, the `testprotocols.nat_rules:NatRules` writes,
  `testprotocols.appliance_vlans:ApplianceVlans`, `testprotocols.interface_dhcp:InterfaceDhcp` —
  each list record's key is stated; where the device holds two entries of one key, a list that
  leaves the key out is sent and removes both and one that keeps it is refused per value, and a
  request holding two entries of one key is a caller error (`ValueError`), where some
  drivers merged them or took one. Migration: a test names each entry by its key. Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7,
  `docs/proposals/2026-12-24-driver-rules.md` P3; PRs #122, #141.
- **field** `testprotocols.models.sdwan_appliance:ReservedRange.comment`,
  `DhcpReservation.name` — a family that holds no label or name refuses a non-empty one, and one
  whose plane requires it refuses an empty one, where a driver supplied or dropped it. Migration:
  pass a value the family holds.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **field** `testprotocols.models.sdwan_appliance:L3Rule.syslog_enabled` and `traffic_logging` —
  a family whose logging is set per list writes a request whose rules agree as the list's
  setting and refuses one whose rules differ, where the driver enabled the list's logging when
  any rule asked. Migration: the rules of one list agree.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **field** `testprotocols.models.sdwan_appliance:L3Rule.syslog_enabled` — on a family that holds
  more than one logging level, a rule written with `syslog_enabled=True` and `traffic_logging`
  `None` is refused per value, where a driver picked a level. Migration: pass `traffic_logging`.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **field** `testprotocols.models.sdwan_appliance:ShapingRule.name`, `UplinkSelectionRule.name`,
  `testprotocols.models.switch:QosRule.name` — where the plane stores no rule name, a non-empty
  name is refused and the read reports `""`. Migration: write `name=""` there.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **member** `testprotocols.content_filtering:ContentFiltering.set_url_rules`,
  `read_url_rules`, `get_url_rules` — the released URL members act on the `ALLOW` and `BLOCK`
  patterns only and leave other actions alone; `set_url_rules` writes allowed patterns before
  blocked ones on an ordered family, writes them as the exemption narrowed to the category
  filter on the family whose allow entry defers to it, and on the custom-category family, where
  the strictest action applies, is refused per value (naming the two patterns) where a blocked
  pattern can match a URL an allowed pattern matches or the driver cannot show they are
  disjoint; `read_url_rules` and `get_url_rules` raise the no-acknowledgement error where one
  text is held with two matches, as `set_url_rules` of a non-empty list does. Migration: move
  to the URL pattern pair. Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md`
  P10; PR #122.
- **member** `testprotocols.l3_firewall:L3Firewall.get_outbound_rules`, `set_outbound_rules`,
  `testprotocols.l7_firewall:L7Firewall.get_rules`, `set_rules` — on a family whose URL rules
  sit in the firewall list, a rule carrying the URL members' mark is neither reported nor
  written; a request whose rules' position relative to a held marked URL rule is not
  determined by the request, and every request where the family's rule names cannot carry the
  mark, is refused per value, naming the rule (where what the two lists mean fixes the order,
  the position counts as determined: a rule that blocks goes ahead of one of the other list that
  allows, whatever the order of the calls, and whether the sender gets an answer where one list
  denies and the other rejects is not promised; the order inside one requested list is never
  changed: `docs/proposals/2026-12-24-driver-rules.md`, "Design delta (2026-12-25)", PR #141).
  Migration: read and write URL rules through `ContentFiltering`; give each firewall rule a
  position the request determines. Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P10; PR #122.
- **behaviour** driver-facing rules — `docs/archetypes/README.md`, "Driver-facing rules", gains
  three rules, "Undo", "Secrets" and "No side effects" (the section now names fifteen), and question
  8 of `docs/proposals/README.md` gains the sentence that a write changes nothing its paired read
  does not show. "Undo": each thing a capability manages has its own read, write and way to take it
  away; `set(get())` restores every found state, and a leftover the write put inside its own object
  is taken away with it. "Secrets": a read returns a secret in the form the device gives it
  (`CLEAR`, `DEVICE_STORED` or `UNREADABLE`). "No side effects": a write changes only what its own
  read reports, a setting it depends on is a thing of its own, and a write is sent whatever the
  state of a setting it depends on, the driver never setting that setting itself (amended by the
  own-state proposal: the earlier refusal of a write whose prerequisite is not met is gone). The
  rules bind every write member of the capabilities the managed router composes; no removal is
  refused over settings no read reports (amended by the driver-rules proposal: the refusal that
  proposal's removals stated is gone). The section "The reference corpus" states what establishes
  that a family holds no such switch, for the three device-wide switch reads that state three cases
  (`get_aaa_model_enabled`, `get_zone_firewall_enabled`, `get_dhcp_service_enabled`): only a
  complete command reference, command tree, or complete reference of the feature's whole
  configuration tree, of the family's own operating system, that shows none; a procedure, one cited
  section or the listing of one hierarchy does not, and until one does the read and the write raise
  `NotSupportedError`. The removal by key of an object whose read fails ("A device can hold such
  text all the same", "Ambiguous object") is still sent, while a write that would keep or change
  such an object fails with the no-acknowledgement error. Text only; no signature changes. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P1,
  `docs/proposals/2026-12-18-own-state-per-object.md` P1,
  `docs/proposals/2026-12-24-driver-rules.md` P1, P2; PRs #124, #132, #141.
- **docstrings** `testprotocols.static_routes:StaticRoutes.add_static_route` and
  `list_static_routes` — the non-key fields `add_static_route` updates in place are `name`, `probe`
  (with `probe_owner` and `probe_id`), `distance`, `tag`, `enabled` and `discard_notice`, and a
  write of a field the family holds per route (a tag and the
  administrative state among them) is sent and changes the route's sibling entries, which the read
  shows; a `tag` of `0` or out of range is a `ValueError`, and a tag or `enabled=False` the family's
  entry cannot hold is refused per value. A held tag or a switched-off entry is reported where the
  driver states it (`StaticRoute.tag`, `enabled`); a driver that does not yet state the tag raises
  over an entry that holds one, and every driver raises over an entry that takes its tag from a
  setting held above the route, naming that setting, a write of its key raising the same error; the
  state is the entry's own, and no block above the route plays a part in it. Two new raises. First,
  on the 1 router family whose reference prints no default for the administrative state, the read
  raises over an entry that prints no state, and a write of its key raises the same error, until the
  default is established (device check 5 of the proposal, or a cited page of the family's
  documentation that states the default). Second, on 1 router family and 1 switch family, the read
  raises over the routes of a static block where an applied configuration group holds static-route
  statements, or where the driver cannot tell what an applied group holds (a group applied inside a
  group; an applied name that matches no held group), and a write of an affected key or into that
  block raises the same error; before, such routes were read without the group's statements. The way
  out is group expansion in the reference drivers (after the release), or device check 7 on the
  router family. Both raises are stated in both docstrings. Text only; no signature changes.
  Proposal `docs/proposals/2026-12-17-static-route-base-fields.md` P1, P2,
  `docs/proposals/2026-12-18-own-state-per-object.md` P2,
  `docs/proposals/2026-12-24-driver-rules.md` P5, P7,
  `docs/proposals/2026-12-25-router-and-switch-records.md` P8; PRs #128, #132, #141,
  #144.
- **docstring** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config` — the local
  subnets on a router: a source's own state plays no part, so a static route or an interface
  the device holds switched off is a source like any other, and its prefix is listed. Before
  `enabled` existed such an entry made the static-route read raise, so no read could report it;
  a driver that now reports the entry lists its prefix in `subnets`. The tunnel sentence of the
  same docstring names the participation's own state, `config.enabled`. Text only; no
  signature changes. Maintainer's decision of 2026-12-17 on the implementation of proposal
  `docs/proposals/2026-12-17-static-route-base-fields.md` P2, recorded in the 2026-12-17 delta of
  `docs/architecture/site-to-site-vpn-protocol-design.md`, reversed by proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P4; PRs #128, #132.
- **fields** `testprotocols.models:VpnHub.use_default_route`, `VpnSubnet.advertise` — read the
  configured setting, effective at once with no deprecation period: `use_default_route` is
  `True` where the device holds the default-route entry, whatever that entry's own state
  (`default_route_enabled`); `advertise` is the subnet's advertisement setting as configured,
  `True` where the device holds an advertisement for the subnet, and not whether the prefix is
  being advertised now. Old shape: a held entry switched off read `False`, the value for "none
  held"; new shape: it reads `True`, and with `use_default_route` `False`,
  `default_route_enabled` is `True` (no entry is held). On a family whose advertisement object
  has a switch of its own, an object held switched off cannot be stated by `advertise`: the
  read raises naming it ("Ambiguous object"), and a write that would change it is refused per
  value; that family's driver is new with the managed router, so no released driver's read
  newly raises. An advertisement kept in the configuration and not applied reads as none held.
  Types unchanged.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4; PR #132.
- **docstring** `testprotocols.models:VpnPeerStatus` — `state` is operational only: that the
  overlay participation is switched off is `SiteToSiteVpnConfig.enabled`, never a `state`. Text
  only; no member is added to `VpnPeerState`.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4; PR #132.
- **protocol members** `testprotocols.ntp_config:NtpConfig.get_ntp_servers`,
  `testprotocols.aaa_client:AaaClient.list_servers` — released reads: each reports every server
  the device holds, one switched off with `enabled=False`, where a driver may have left it out
  (an NTP server) or read it in use (an AAA server). The meaning is kept: a switched-off server is
  configured. Migration: a driver reports each entry with its state, and a caller reads `enabled`
  before it takes an entry for one that is in use.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P15; PR #132.
- **protocol member and field** `testprotocols.wifi_mesh:WifiMesh.set_enabled`,
  `testprotocols.models.wifi:WifiMeshStatus.enabled` — released result: `enabled` is the
  participation switch `set_enabled` writes, `True` on a family with no such switch, where
  `set_enabled(False)` is refused per value (`NotSupportedError`); a driver that filled it with
  whether the device is meshed now fills `meshed` with that and `enabled` with the switch. The
  docstrings name the paired read, `get_mesh_status().enabled`. Types unchanged.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P18; PR #132.
- **behaviour** driver-facing rules, one consistent set — `docs/archetypes/README.md`,
  "Driver-facing rules", gains "Terms", "Stated deviations", "Refusal grounds",
  "Which error" and "One rule table" (the place of each access-list rule, zone pair and zone default
  on a family that holds them in one table), and rewords the rules that contradicted each other. A
  write is refused only where, on the named object, it cannot be exact, cannot read back or has no
  way back, or where no documented form or no such object exists; the refusal names the ground and
  the way out. A removal is sent. "Shared-object scope": a setting several objects share is written,
  never refused for its reach; three exceptions stay refused, a slot that holds one object at a
  time, one management service on a shared list, and one routing process that serves several
  instances or address families. "Read and write reach": an object is reported with the fields the
  record has, a rule names its further match conditions, each with its value, in
  *unreported_matches*, and a read raises only where a reported field would be false or two objects
  differ only in something unreported; an object is no longer left out over a further match
  condition. "Matched by key": while two entries of one key are held, a list that leaves the key out
  is sent, and one that keeps it is refused per value. "Undo" restores what the record states.
  "Which error" orders the six cases; a write that would keep or change an object its read raises
  over raises the same no-acknowledgement error. `docs/proposals/README.md`: rung 5 states when a
  released function changes at once; question 11 keeps the refusal of a write that would displace
  another member's object, has a write to a shared value sent, and gains "Granularity"; question 12
  has "Visibility" in place of "Partial reads". Text only; no signature changes. Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P1; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P1, P3; PRs #141, #145.
- **protocol members** `testprotocols.static_routes:StaticRoutes.list_static_routes`,
  `testprotocols.l3_firewall:L3Firewall` and `testprotocols.l7_firewall:L7Firewall` (the rule
  reads), `testprotocols.nat_rules:NatRules` (the list reads, released on `ApplianceNat`),
  `testprotocols.traffic_shaping:TrafficShaping.get_shaping_rules`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_uplink_selection`,
  `testprotocols.switch_qos:SwitchQos.get_rules`,
  `testprotocols.packet_filter:PacketFilter.list_rules` — the rule, route and NAT lists hold
  entries they left out, or raised over; effective at once, since the old and the new list
  cannot both be returned under one name (`docs/proposals/README.md`, "Change at once"). A
  match condition the record has no field for is named in *unreported_matches*. Migration:
  see *Consumer action*. Proposal `docs/proposals/2026-12-24-driver-rules.md` P4; PR #141.
- **protocol members** `testprotocols.l3_firewall:L3Firewall` and
  `testprotocols.l7_firewall:L7Firewall` (the rule writes),
  `testprotocols.nat_rules:NatRules` (the list writes, released on `ApplianceNat`),
  `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_uplink_selection`,
  `testprotocols.switch_qos:SwitchQos.set_rules` — a whole-list write also replaces
  entries another hand created, now that the reads of the entry above report those
  entries; effective at once. An entry the list leaves out goes whole, with the settings
  no read reports. Migration: see *Consumer action*. Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P3, P4; PR #141.
- **enum members** `testprotocols.models:AccessPolicyType.DOT1X`, `OPEN` — `DOT1X` means 802.1X
  only, and `OPEN` no admission control by address or by authentication; effective at once.
  0.13.0 did not say, and some drivers returned `DOT1X` for a port that also accepts MAC
  authentication and `OPEN` for MAC authentication alone; a write of either now switches MAC
  authentication off. Migration: see *Consumer action*. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P1; PR #144.
- **enum member** `testprotocols.models:AggregationMode.STATIC` — a group that does not
  negotiate; a PAgP group, which one driver read as `STATIC`, reads `PAGP`. Migration: see
  *Consumer action*. Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P3; PR
  #144.
- **protocol members** `testprotocols.switch_qos:SwitchQos.get_rules`, `get_rule_ports`,
  `set_rules` — stated to be the one list the capability manages, where the text promised that
  the switch holds one list; `set_rules` refuses to replace another list on a port. Migration:
  see *Consumer action*. Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P4;
  PR #144.
- **protocol member** `testprotocols.gateway_redundancy:GatewayRedundancy.list_groups` — an IPv6
  group is listed with `family` `IpFamily.V6` by a driver that covers those groups; any other driver
  leaves them out, refuses that value, keeps such a group as held and says so. An address of the
  other family than `RedundancyGroup.family` is malformed (`ValueError`). Two families listed IPv6
  groups or addresses as if they were IPv4. Migration: fill *family*, or state that the IPv6 groups
  are left out (`GAPS.md`, 2026-12-26). Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P14; Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P1; PRs #144, #155.
- **docstrings** `testprotocols.device_lifecycle:DeviceLifecycle.reset`,
  `testprotocols.models:BgpConfig`, `VlanConfig`, `testprotocols.ospf:Ospf.set_ospf_config` — on
  a family that boots from a saved configuration a reset loses what was not saved, and the
  driver never saves as part of it; *advertised_networks*, *relay_targets* and *reserved_ranges*
  are sets and *dns_servers* is ordered; the removal of an OSPF process takes several steps, in
  no fixed order. Text only; the signatures are unchanged. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P15; PR #144.
- **docstrings** `testprotocols.models:RouteEntry`, `testprotocols.bgp:Bgp.get_learned_routes`
  — `RoutingRead.get_routing_table` returns every table's entries, each tagged, where the
  device keeps several; `get_learned_routes` returns those of the one instance the caller
  names. Proposal `docs/proposals/2026-12-25-routing-processes.md` P3; PR #143.
- **protocol members** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_exclusions`,
  `set_vpn_exclusions` — released results: the read reports an exclusion that also matches on
  something `FlowMatch` cannot state (an application), in evaluation order, the current form naming
  the condition and the legacy form raising; the write, which replaces what the read reports,
  therefore removes such an exclusion when the list leaves it out, where 0.13.0 left it alone.
  Effective at once. Migration: see *Consumer action*. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P4; PR #145.
- **models** `testprotocols.models:PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule` — a read
  reports `uplink` `"any"` only where the device's own entry names no uplink, never where the
  entries happen to cover every one; an entry that names several uplinks reads as one rule for each.
  On a family whose entries always name an uplink, a write of the default `"any"` is refused per
  value. Effective at once. Migration: a driver reports the uplink the entry names; for a test see
  *Consumer action*. Proposal `docs/proposals/2026-12-25-filter-and-nat-rules.md` P6; PR #145.
- **model** `testprotocols.models:ShapingRule` — `bandwidth_limit_kbps` with the default
  `limit_scope` means that all matched traffic shares the limit, on every family; a family that
  limits each client only refuses it per value, where it wrote a limit per client. `match` and the
  released pair are all `None` on a read where every condition is a word of `unreported_matches`. A
  family that holds every `PortMatch` for IPv4 packets only reads such a rule without a word for the
  address family, so its empty `unreported_matches` does not say that the rule takes no IPv6 packet;
  the driver's docstring does. Effective at once. Migration: see *Consumer action*. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P8, P9; PR #145.
- **protocol members** `testprotocols.firewall_zones:FirewallZones.set_forwarding`,
  `list_forwarding`, `add_zone`, `set_zone_defaults` and model `ZonePolicy` — `DefaultAction.ACCEPT`
  covers every protocol, never a selection; a family that cannot accept every protocol refuses it
  per value, and `list_forwarding` raises over a pair that accepts some protocols only. Replies are
  promised only where the opposite pair accepts too. Effective at once. Migration: write a form that
  accepts every protocol, or refuse `ACCEPT` per value. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P11; PR #145.
- **protocol members** `testprotocols.network_probe:NetworkProbe.icmp_can_reach`, `tcp_can_connect`,
  `udp_can_reach` — a host name the device cannot resolve raises the rejection error, naming the
  host, where `False` covered it. Effective at once. Migration: raise the rejection error on the
  device's message; do not map every failed probe to `False`; a family whose output does not show
  the difference refuses a host name per value. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P12; PR #145.
- **protocol member** `testprotocols.gateway_redundancy:GatewayRedundancy.list_groups` — lists every
  kind, where a group of a second protocol was left out; a protocol no `RedundancyKind` names
  raises. Migration: see *Consumer action*. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P1; PR #155.
- **docstrings** `testprotocols.ospf:Ospf`, `Ospf.list_ospf_processes`, `Ospf.get_ospf_config`,
  `Ospf.set_ospf_config`, `testprotocols.network_probe:NetworkProbe.icmp_can_reach`,
  `testprotocols.static_routes:StaticRoutes`, `testprotocols.bgp:Bgp`,
  `testprotocols.models:OspfProcess`, `BgpProcess`, `ProbeConfig`, `RouteEntry`, `StaticRoute` —
  `vrf` `None` is the instance the driver works in by default, which its docstring names; a process
  only another device can run is not listed; an unplaced interface does not make the read raise;
  where the device holds the instance on each neighbour, a section is the neighbours and the
  redistributions of that instance. Proposal `docs/proposals/2026-12-27-every-rule-shown.md` P1;
  Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P4, P6, P7; PR #155.
- **behaviour** driver-facing rules, three more — `docs/archetypes/README.md`, "Driver-facing rules"
  (now twenty-two rules), gains "One meaning of `vrf`" (the part of the device with its own routes;
  `None` the instance the driver works in by default, which its docstring names), "Which lists cover
  every instance" and "`None` in a request". "Read and write reach" names three more reads without a
  write that repeat rules of other lists, and a whole-list write leaves out by design only what is
  not the caller's configuration. "Reads back" gains one exception (the mode of a port channel
  without a port), and "No side effects" one (the tracking object a route's probe needs).
  `docs/proposals/README.md`, question 12, "Omission": a field whose docstring says that `None`
  makes no statement is no missing entry. Text only; no signature changes. Proposal
  `docs/proposals/2026-12-27-every-rule-shown.md` P1, P3, P4, P7, P9; Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P1; Proposal
  `docs/proposals/2026-12-27-probes-and-routes-shown.md` P2; Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P2 to P5; PR #155.
- **docstrings** `testprotocols.firewall_zones:FirewallZones.set_zone_defaults`,
  `testprotocols.nat_rules:NatRules.set_outbound_rules`, `set_uplink_translation` — the sentence
  that both reads agree after either write is removed, because it was not so: a zone's *masquerade*
  is the zone's own setting, read by `get_zone_defaults` and left out by `get_outbound_rules`. The
  other settings that two functions reach keep both functions, and `GAPS.md` (2026-12-25) states
  the reason for each. Migration: none for a driver; a test reads the zone's *masquerade* from
  `get_zone_defaults`. no proposal: the maintainer's decision of 2026-12-27; PR #154.
- **behaviour** driver-facing rules "Reads back" and "Nothing picked" —
  `docs/archetypes/README.md` states an exception at each: a request with a burst of `None` may read
  back as the figure the device holds, on the families the docstring of
  `testprotocols.models:ShapingRule.limit_burst` describes; and where a family's form requires a
  burst and it documents none of its own, the driver writes the figure its docstring states. Text
  only; no signature changes. Proposal `docs/proposals/2026-12-27-burst-size.md` P1, P2; PR #156.
- **behaviour** driver-facing rules, two more — `docs/archetypes/README.md`, "Driver-facing rules"
  (now twenty-four rules), gains "Device text is a signal" (text in the device's own words that a
  read gives is no input; a write only compares it with what the device holds) and "A condition a
  test needs has a field". "Read and write reach" gains the paragraph "Conditions of an SLA policy":
  a request that leaves out a held word of
  `testprotocols.models:SLAPolicy.unreported_conditions` is refused per value. Text only; no
  signature changes. Proposal `docs/proposals/2026-12-27-sla-policy-thresholds.md` P3; PR #157.
- **behaviour** rule text that was older than the rules it points to —
  `docs/archetypes/README.md` and `docs/proposals/README.md`: the review questions name a shared
  value that is written and stated beside an object that is refused, the removal by key under
  *Identity*, the paired read as what a test uses, and a tier with majority support; "Refusal
  grounds" points to the refusals other named rules ask for; "Stated deviations" says which pull
  request lists them. Text only; no signature changes. Migration: none.
  Proposal `docs/proposals/2026-12-24-driver-rules.md` P1; PR #159.
- **behaviour** driver-facing rules — `docs/archetypes/README.md`: "Acknowledged calls" says what a
  driver does with a message the device prints into a session and with a warning beside an applied
  line; "Undo", on removals, that one sentence of the documentation for the whole command line is a
  cited removal form; "Secrets", that the same clear secret may be sent again; "Shared-object scope"
  gains a fifth exception, a DHCP change after which the server would start or stop serving another
  interface, and says at its first that a held policy of the limit's own kind that states no limit
  is not such an object; "No side effects" gains a second exception, a probe configured for the
  duration of a reachability check. Text only; no signature changes. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P12; PR #162.
- **docstrings** `testprotocols.reachability_probe:ReachabilityProbe.get_probe_state`, `set_probe`,
  `testprotocols.network_probe:NetworkProbe.tcp_can_connect`, `udp_can_reach`,
  `testprotocols.firewall_zones:FirewallZones.remove_forwarding`, `add_zone`,
  `get_zone_firewall_enabled`, `set_zone_firewall_enabled`,
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config`,
  `testprotocols.operator_login:OperatorLogin.set_remote_login_auth`,
  `testprotocols.aaa_client:AaaClient.test_server_reachable`, `add_server`,
  `testprotocols.pcap_capture:PcapCapture.start_capture`,
  `testprotocols.snmp_agent:SnmpAgent.set_communities`,
  `testprotocols.nat_rules:NatRules.set_outbound_rules`, `testprotocols.ospf:Ospf.set_ospf_config`,
  `testprotocols.traffic_shaping:TrafficShaping.get_uplink_limits`, `set_shaping_rules`,
  `set_uplink_bandwidth`, `testprotocols.routed_interfaces:RoutedInterfaces.set_interface` — each
  answers a question its text left open, or stops contradicting another. A reachability check may
  configure an object for its duration, and an address the interface takes at run time, a negotiated
  one included, reads `""`. Text only. Proposal `docs/proposals/2027-01-01-router-state-as-found.md`
  P12; PR #162.
- **docstrings** `testprotocols.models:LinkAggregationGroup`, `AggregationMode`, `CellularState`,
  `InterfaceDhcpConfig`, `RedundancyGroup` — any *mode* the family has is accepted for a group
  without a port; a write of `LACP` keeps the held side of the negotiation; a printed "not
  registered" is `False`; a key the device itself holds twice is refused per value when written
  back; a virtual address the group learns is not configured. Text only. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P12; PR #162.
- **docstrings** `testprotocols.device_lifecycle:DeviceLifecycle.wait_for_boot`, `verify_booting`,
  `factory_reset`, `upgrade_firmware` — the baseline is that of the most recent restart any member
  of the protocol caused, and the members that cause one say that they record it. Text only.
  Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P11; PR #162.
- **behaviour** driver-facing rules — `docs/archetypes/README.md`: "Shared-object scope" says that a
  field which states only what the entry itself holds is no shared setting, so a value is refused
  per value where the device holds it on another object; "Reads back" gains three stated exceptions
  (`SyslogServer.facility`, `AaaServerConfig.timeout_ms`, `RoutedInterface.description`); "Secrets"
  lets a device check stand for a documented input form of stored text, and lets `UNREADABLE` in
  `BgpNeighbor.password` and `BgpPeerGroup.password` ask for the password as held. Text only; no
  signature changes. Proposal `docs/proposals/2027-01-02-router-settings.md` P1, P2, P4, P6; PR
  #164.
- **docstrings** `testprotocols.models:Secret` — `DEVICE_STORED` may also rest on a device check
  that shows that the device takes its printed line back as stored text; `UNREADABLE` is malformed
  on a write except where a field's docstring lets it stand for the secret as held. Text only.
  Proposal `docs/proposals/2027-01-02-router-settings.md` P2; PR #164.
- **docstrings** `testprotocols.models:SwitchPort`, `testprotocols.models:LinkAggregationGroup` — on
  some families *description* of a routed port, and *name* of an aggregate, are the text
  `RoutedInterface.description` reports, and a write through either changes both. Text only.
  Proposal `docs/proposals/2027-01-02-router-settings.md` P1; PR #164.
- **docstrings** `testprotocols.routed_interfaces:RoutedInterfaces` — its lists cover every routing
  instance (released: the default one only). Text only; the reads already listed them. Proposal
  `docs/proposals/2027-01-02-router-settings.md` P1; PR #164.
- **docstrings** `testprotocols.models:VpnSessionMetrics`,
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_session_metrics` — the key is that of the
  peer record but *tunnel_address*, which no metrics record resolves and which plays no part in the
  join of the two reads. Text only. Proposal `docs/proposals/2027-01-02-router-settings.md` P5; PR
  #164.

#### Deprecated

- **parameter** `testprotocols.static_routes:StaticRoutes.remove_static_route(name)` —
  deprecated, the name form. Replacement: the key form (`destination_cidr`, `gateway`, `interface`,
  `gateway_learned`, `gateway_vrf`, `vrf`); at removal the member takes the key alone, keyword-only
  (`remove_static_route(*, destination_cidr, gateway, interface, gateway_learned, gateway_vrf,
  vrf)`), so a positional call
  fails loudly. During the period a driver warns (`DeprecationWarning`) when `name` is used.
  Earliest removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P2;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #124.
- **field** `testprotocols.models:RoutedInterface.ip_address` (`""`: no primary address) —
  deprecated. Replacement: `str | None`, `None` no primary address (announced). Earliest
  removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P3;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #124.
- **field** `testprotocols.models:RoutedInterface.subnet` (`""`: no primary address) —
  deprecated. Replacement: `str | None`, `None` no primary address (announced). Earliest
  removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P3;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #124.
- **class** `testprotocols.devices.cpe:CpeDevice` (registry key `linux_cpe`) — deprecated, kept
  intact and registered for the period. Replacement:
  `testprotocols.devices.cpe_gateway:CpeGatewayDevice`, registry key `cpe_gateway`. Earliest
  removal: the first release 6 months after the release that deprecates it. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M2, M36;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #101.
- **member** `testprotocols.device_lifecycle:DeviceLifecycle.verify_cpe_is_booting` —
  deprecated. Replacement: `verify_booting`. Earliest removal: the first release 6 months after
  the release that deprecates it. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M20, M36; register
  `packages/testprotocols/DEPRECATIONS.md`; PR #101.
- **member** `testprotocols.device_management:DeviceManagement.get_load_avg` — deprecated.
  Replacement: `read_load_average().one_minute`. Earliest removal: the first release 6 months
  after the release that deprecates it. no proposal; maintainer decision 2026-12-06, design
  `docs/architecture/cpe-gateway-protocol-design.md` M15 (delta 2026-12-06); register
  `packages/testprotocols/DEPRECATIONS.md`; PR #115.
- **alias** `testprotocols.appliance_nat:ApplianceNat` — deprecated. Replacement: `NatRules` (the
  same class). Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M4;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **alias** `testprotocols.appliance_uplinks:ApplianceUplinks` — deprecated. Replacement:
  `WanUplinks` (the same class). Earliest removal: the first release 6 months after the release
  that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M5;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **alias** `testprotocols.radius_client:RadiusClient` — deprecated. Replacement: `AaaClient` (the
  same class). Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M35;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **alias** `testprotocols.models:RadiusServerConfig` — deprecated. Replacement: `AaaServerConfig`
  (the same class). Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M35;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **member** `testprotocols.pcap_capture:PcapCapture.start_tcpdump` — deprecated. Replacement:
  `start_capture` (a `CaptureFilter`; a BPF expression has no successor). Earliest removal: the
  first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M37;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **member** `testprotocols.pcap_capture:PcapCapture.stop_tcpdump` — deprecated. Replacement:
  `stop_capture`. Earliest removal: the first release 6 months after the release that
  deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M37;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **member** `testprotocols.pcap_capture:PcapCapture.tshark_read_pcap` — deprecated. Replacement:
  `read_capture` (`display_filter`, `fields`; other decoder arguments have no successor).
  Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M37;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:Zone.default_input`, `default_forward`, `default_output` and `ZonePolicy.action`: `DefaultAction | str` —
  deprecated. Replacement: `DefaultAction` (narrows from `E | str` to `E`). Earliest removal: the first
  release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M89;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **parameter** `testprotocols.firewall_zones:FirewallZones.set_zone_defaults(input_action, forward_action, output_action)` and `set_forwarding(action)`: `DefaultAction | str` —
  deprecated. Replacement: `DefaultAction` (narrows to the enum). Earliest removal: the first
  release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M89;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:SwitchAclRule.src_port` and `dst_port` (port text, released default `"any"`) — deprecated.
  Replacement: `src_ports`, `dst_ports`; at removal the text fields go and the typed fields default to
  `()`, the typed form of the released default `"any"`, so a rule that never sets them keeps its
  meaning. Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M85;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:FlowMatch.src_port` and `dst_port` (port text, released default `"any"`) — deprecated.
  Replacement: `src_ports`, `dst_ports`; at removal the text fields go and the typed fields default to
  `()`, the typed form of the released default `"any"`, so a match that never sets them keeps its
  meaning. Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M85;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:PortForwardRule.public_port` and `local_port` (port text, required) — deprecated.
  Replacement: `public_ports`, `local_ports`; at removal the text fields go and the typed fields
  become required. Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M85;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:ShapingRule.match_type` and `value` (the released match pair, required) — deprecated.
  Replacement: `match`; at removal the pair goes and `match` becomes required. Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M85;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:L7Rule.match_type` and `value` (the released match pair, required) — deprecated.
  Replacement: `match`; at removal the pair goes and `match` becomes required. Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M85;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **member** `testprotocols.traffic_shaping:TrafficShaping.get_uplink_bandwidth` — deprecated.
  Replacement: `get_uplink_limits`. Earliest removal: the first release 6 months after the release
  that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M77;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **member** `testprotocols.traffic_shaping:TrafficShaping.get_global_client_bandwidth` — deprecated.
  Replacement: `get_global_client_limit`. Earliest removal: the first release 6 months after the
  release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M77;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **class** `testprotocols.switch_acl:SwitchAcl` — deprecated. Replacement: `AccessLists`; the
  binding is an `AclBinding` (`testoperations.pairs.parse_acl_binding` reads the released text).
  Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M6;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **attribute** `testprotocols.devices.switch:L2Switch.switch_acl` — deprecated (docstring and this
  entry; a plain attribute carries no marker). Replacement: `AccessLists`; at removal the attribute
  narrows from `SwitchAcl` to `AccessLists` (announced), and a switch driver implements
  `AccessLists` for it. Earliest removal: the first release 6 months after the release that
  deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M6;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:RouteEntry.gateway`, `interface` (`""`: not reported) and `metric` (`0`: no numeric metric) —
  deprecated. Replacement: `str | None`, `str | None`, `int | None`; `None` not reported (announced).
  Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M86;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:DhcpLeaseObservation.subnet_mask`, `gateway`, `server` (`""`) and `lease_time_s` (`0`: not received) —
  deprecated. Replacement: `str | None`, `int | None`; `None` not received (announced).
  Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M86;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:SwitchAclRule.src_cidr`, `dst_cidr` and `testprotocols.models:FlowMatch.src_cidr`, `dst_cidr` (`"any"`) —
  deprecated. Replacement: `str | None`, `None` any address (announced).
  Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M86;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:NatInboundAllow.allowed_remote_cidrs` and `testprotocols.models:PortForwardRule.allowed_remote_cidrs` (`["any"]`) —
  deprecated. Replacement: an empty list, any remote address (announced).
  Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M86;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:PortForwardRule.uplink`, `testprotocols.models:OneToOneNatRule.uplink` and `testprotocols.models:OneToManyNatRule.uplink` (`"any"`) —
  deprecated. Replacement: `str | None`, `None` any uplink (announced).
  Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M86;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:DhcpLease.hostname` (`""`) and `vlan_id` (`0`: not reported) —
  deprecated. Replacement: `str | None`, `int | None`; `None` not reported (announced).
  Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M86;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:VpnPeerStatus.uplink` (`""`: not reported) —
  deprecated. Replacement: `str | None`, `None` not reported (announced).
  Earliest removal: the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M86;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **member** `testprotocols.firewall_zones:FirewallZones.create_zone` — deprecated. Replacement:
  `add_zone` with the zone's three default actions, then `add_zone_interface` and
  `add_zone_network` for its members and `set_zone_defaults` for masquerade and MSS clamping;
  a driver keeps `create_zone` for the period, delegating to them. Earliest removal: the first
  release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` §6 Method grain,
  M54, M55; register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testprotocols.models:InterfaceDhcpConfig.network` absent in server mode (the pool
  derived from the interface's address) — deprecated. Replacement: the given `network`; at
  removal it is required in server mode. Earliest removal: the first release 6 months after the
  release that deprecates it. Design `docs/architecture/managed-router-protocol-design.md` §6
  Method grain, M69; register `packages/testprotocols/DEPRECATIONS.md`; Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P6; PRs #66, #144.
- **field** `testprotocols.models:LinkHealthReport.loss_percent` (`0.0`: no sample), `route_installed` and `sla_compliant` (derived from the uplink's up state where the plane publishes no such flag or verdict) —
  deprecated. Replacement: `float | None`, `bool | None`; `None` no sample, or no flag or
  verdict published (announced). Until then a family that publishes no flag or verdict fills
  the value it derives from the uplink's up state.
  Earliest removal: the first release 6 months after the release that deprecates it; the
  annotations and defaults do not change before it.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P2;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #112.
- **field** `testprotocols.models:RedundancyGroup.virtual_ip` and `interface` (`""`: none) —
  deprecated. Replacement: `str | None`; on a read `None` is a group that prints no virtual
  address or interface, or a pair whose standby member holds none; on a write
  (`GatewayRedundancy.set_group`) `None` writes a group holding none where the family can hold
  one and is refused per value elsewhere (announced). Until then `""` carries both meanings.
  Earliest removal: the first release 6 months after the release that deprecates it; the
  annotations and defaults do not change before it.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P2;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #112.
- **field** `testprotocols.models:PortStatusEntry.rx_errors`, `tx_errors`, `rx_discards` and `tx_discards` (`0`: no counter of that kind) —
  deprecated. Replacement: `int | None`, default `None`; `None` no counter of that kind
  (announced).
  Earliest removal: the first release 6 months after the release that deprecates it; the
  annotations and defaults do not change before it.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P2;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #112.
- **field** `testprotocols.models:OspfConfig.router_id` (`""`: none configured) —
  deprecated. Replacement: `str | None`, `None` none configured (announced).
  Earliest removal: the first release 6 months after the release that deprecates it; the
  annotations and defaults do not change before it.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P2,
  `docs/proposals/2026-12-11-reversible-writes.md` P7;
  register `packages/testprotocols/DEPRECATIONS.md`; PRs #112, #124.
- **field** `testprotocols.models:EventLogEntry.hostname` (`""`: the log line carries no host) —
  deprecated. Replacement: `str | None`, `None` the log line carries no host (announced). The
  field reports the host the entry carries; a driver never substitutes the device's own name.
  Earliest removal: the first release 6 months after the release that deprecates it; the
  annotations and defaults do not change before it.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P2;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #112.
- **field** `testprotocols.models:UplinkStatus.state`: `UplinkState.STANDBY` — deprecated.
  Replacement: `UplinkState.UP` with `carrying_traffic=False`. During the period a driver may
  still report `STANDBY`, with its released meaning (usable, held in reserve) and
  `carrying_traffic=False` beside it; at removal the member goes. Earliest removal: the first
  release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P2;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models:LinkStatus.state`: `UplinkState.STANDBY` — deprecated.
  Replacement: `UplinkState.UP`; the record carries no role, which is read from
  `UplinkStatus.carrying_traffic` where the device composes `WanUplinks`. Earliest removal: the
  first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P2;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models:LinkHealthReport.state`: `UplinkState.STANDBY` — deprecated.
  Replacement: `UplinkState.UP`; the record carries no role, which is read from
  `UplinkStatus.carrying_traffic` where the device composes `WanUplinks`. Earliest removal: the
  first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P2;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testprotocols.router:Router.get_link_health(wan_label)` — deprecated.
  Replacement: `uplink`; at removal `uplink` becomes required and `wan_label` goes. During the
  period a driver reads whichever of the two is given and warns (`DeprecationWarning`) when
  `wan_label` is used. Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P3;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models.sdwan_appliance:UplinkSelectionSettings.default_uplink`
  (`""`: no primary) — deprecated. Replacement: `str | None`, `None` no primary (announced).
  Earliest removal: the first release 6 months after the release that deprecates it; the
  annotation does not change before it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P4;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_default_uplink` return
  `str` (`""`: no primary) — deprecated. Replacement: `str | None` (announced narrowing).
  Earliest removal: the first release 6 months after the release that deprecates it; the
  return annotation does not change before it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P4;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testprotocols.switch_qos:SwitchQos.set_rules` without `ports` (the default
  `None`) — deprecated. Replacement: `ports` required, `PortScope | list[str]`; at removal the
  default goes. During the period a call without `ports` is accepted: the driver warns
  (`DeprecationWarning`) and acts as `PortScope.ALL`. Earliest removal: the first release 6
  months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P5;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_path_metrics` — deprecated.
  Replacement: `get_vpn_session_metrics` (at the family's grain, on the peer record's key; the
  caller selects by key). During the period the member is implemented only where the device itself
  publishes a figure per local uplink; a driver that would have to combine sessions refuses it.
  Earliest removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P11;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models.sdwan_appliance:VpnSubnet.advertise` default `True` —
  deprecated. Replacement: `advertise` passed; at removal the field is required. Every request
  states each subnet's flag, and `advertise=False` is the only withdrawal, so the default is a
  caller's choice made silently. No run-time warning. Earliest removal: the first release 6
  months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P3;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions(rules)` with
  `FlowMatch` entries — deprecated. Replacement: `VpnExclusion` (narrows to
  `Sequence[VpnExclusion]`). During the period a `FlowMatch` entry whose match the device holds
  keeps that exclusion's exit, and one it does not hold is created with the device's own
  selection where the family can leave the exit to it, else refused per value. Earliest
  removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P4;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_exclusions(form="legacy")`
  as the default — deprecated. Replacement: `form="current"`; the default flips at the end of
  the period, and the selector's own row is added then, for its removal after a second period.
  A type checker reports every call that resolves to the legacy overload (`category=None`;
  nothing warns at run time). Earliest removal: the first release 6 months after the release
  that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P4;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **member** `testprotocols.router:Router.get_active_wan_interface` — deprecated. Replacement:
  `WanUplinks.get_uplinks` and `UplinkStatus.carrying_traffic`, read through
  `testoperations.sdwan.carrying_uplinks`; the removal also waits on a role read for the Linux
  SD-WAN router twin (Out of scope). One name cannot say which of several uplinks carry
  traffic. A type checker reports every use (`category=None`; nothing warns at run time).
  Earliest removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P6;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.remove_policy` — deprecated.
  Replacement: none, as for `apply_policy`: a rule is removed by writing `set_uplink_selection`
  without it, an SLA policy by `remove_sla_policy`. No record defines the name the member
  selects by. A type checker reports every use (`category=None`; nothing warns at run time).
  Earliest removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P8;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testprotocols.wan_link_admin:WanLinkAdmin.bring_wan_down(label)`,
  `bring_wan_up(label)` — deprecated. Replacement: `uplink`; at removal `uplink` becomes
  required and `label` goes. During the period a driver reads whichever of the two is given and
  warns (`DeprecationWarning`) when `label` is used. Earliest removal: the first release 6
  months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P8;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testprotocols.gateway_redundancy:GatewayRedundancy.get_group` without
  `interface` — deprecated. Replacement: `interface`, the group's interface or `None` for a
  group that holds none; at removal `interface` becomes required. During the period a driver
  detects the omission with its own sentinel, selects by the other parts of the key and warns
  (`DeprecationWarning`). Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testprotocols.link_aggregation:LinkAggregation.remove_group(name)` —
  deprecated. Replacement: `group_id=`; at removal `name` goes and `group_id` is
  keyword-only (`remove_group(*, group_id)`), so the first position never changes its meaning:
  a positional call fails loudly. During the period a driver warns (`DeprecationWarning`) when
  `name` is used. Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models.switch:LinkAggregationGroup.name` as the group's selector —
  deprecated. Replacement: `group_id` selects; at removal `name` is the group's description
  only (`""` where the group holds none). During the period `name` keeps its released reading,
  which each driver states. No run-time warning. Earliest removal: the first release 6 months
  after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models.switch:LinkAggregationGroup.group_id` `None` on a write as
  "the group `name` selects" — deprecated. Replacement: a named `group_id`; at removal `None`
  only creates a group where the plane assigns identifiers, and is refused per value elsewhere.
  No run-time warning. Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testprotocols.sip_server:SipServer.remove_endpoint(endpoint)` as an address of
  record — deprecated. Replacement: `remove_registration`; at removal `endpoint` names a user
  only. During the period a driver that removes a registration through it warns
  (`DeprecationWarning`). Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models.sdwan_appliance:L3Rule.syslog_enabled` — deprecated.
  Replacement: `traffic_logging`; read through `testoperations.pairs.l3_rule_traffic_logging`.
  After the period `syslog_enabled` goes and `traffic_logging` defaults to `TrafficLogging.OFF`.
  No run-time warning. Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models.sdwan_appliance:L3Rule.action`: `RuleAction.DENY` in its released
  meaning — deprecated. Replacement: `DENY` for a discard, `REJECT` for a rule set to answer.
  During the period a driver not yet updated may still report `DENY` with its released meaning
  (the rule blocks, whether or not it is set to answer); after it `DENY` is a discard only.
  Earliest removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models.sdwan_appliance:L7Rule.action`: `RuleAction.DENY` in its released
  meaning — deprecated. Replacement: as `L3Rule.action`. Earliest removal: the first release 6
  months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models.switch:SwitchAclRule.action`: `RuleAction.DENY` in its released
  meaning — deprecated. Replacement: as `L3Rule.action`. Earliest removal: the first release 6
  months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testprotocols.models.sdwan_appliance:MalwareConfig.mode`: `MalwareMode.ENABLED` in
  its released meaning — deprecated. Replacement: `ENABLED` for blocking, `DETECTION` for
  detect-only. During the period a driver not yet updated may still report `ENABLED` with its
  released meaning (anti-malware is on, whether it blocks or only detects). Earliest removal: the
  first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testprotocols.threat_prevention:ThreatPrevention.set_malware(mode)` with
  `ENABLED` in its released meaning — deprecated. Replacement: as `MalwareConfig.mode`.
  Earliest removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **member** `testprotocols.content_filtering:ContentFiltering.set_url_rules` — deprecated.
  Replacement: `set_url_patterns`. A type checker reports every use (`category=None`; nothing
  warns at run time). Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P10;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **member** `testprotocols.content_filtering:ContentFiltering.read_url_rules` — deprecated.
  Replacement: `get_url_patterns`. A type checker reports every use (`category=None`; nothing
  warns at run time); the already deprecated `get_url_rules` follows it during the period.
  Earliest removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P10;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **value** `testprotocols.models.sdwan_appliance:SiteToSiteVpnConfig.role`: `VpnRole.DISABLED` — deprecated. Replacement:
  `None` from `SiteToSiteVpn.get_vpn_config(form="current")` for a device with no overlay
  participation, and `SiteToSiteVpnConfig.enabled` `False` with the held role for a
  participation switched off. During the period `get_vpn_config()` keeps the 0.13.0 reading of
  `role` and a write of `role=DISABLED` keeps the family's 0.13.0 request. Earliest removal:
  the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #132.
- **parameter** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_config(form="legacy")` as
  the default — deprecated. Replacement: `form="current"`; the default flips at the end of the
  period, and the selector's own row is added then, for its removal after a second period. A
  type checker reports every call that resolves to the legacy overload (`category=None`;
  nothing warns at run time). Earliest removal: the first release 6 months after the release
  that deprecates it.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #132.
- **field** `testprotocols.models.switch:PortStatusEntry.link_state`: `LinkState.DISABLED` — deprecated. Replacement:
  `LinkState.DOWN`, or the printed link where the family prints both, with
  `PortStatusEntry.admin_enabled` `False`; a test of `link_state is LinkState.DISABLED` tests
  `admin_enabled is False`. During the period a driver may still report `DISABLED` with its
  released reading (switched off, whatever the carrier), and fills `admin_enabled=False` beside
  it. Earliest removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P16;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #132.
- **field** `testprotocols.models.switch:PoePortStatus.status`: `PoeStatus.DISABLED` — deprecated. Replacement:
  `PoeStatus.OFF` with `PoePortStatus.admin_enabled` `False`; a test of
  `status is PoeStatus.DISABLED` tests `admin_enabled is False`. During the period a driver may
  still report `DISABLED` with its released reading (PoE switched off). Earliest removal: the
  first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P16;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #132.
- **class** `testprotocols.models:PortAdminState` — deprecated. Replacement: none (no
  successor): an administrative state is a `bool` (`SwitchPort.enabled`,
  `PortStatusEntry.admin_enabled`). A type checker reports every use (`category=None`; nothing
  warns at run time). Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P16;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #132.
- **parameter** `testprotocols.ospf:Ospf.get_ospf_config` without `version` — deprecated.
  Replacement: `version`, an `OspfVersion`; at removal `version` becomes required. During the
  period the call reads the OSPFv2 process of the instance where one is held, otherwise the
  OSPFv3 one, and `OspfConfig.version` says which; a type checker reports it, and a driver
  warns (`DeprecationWarning`). Earliest removal: the first release 6 months after the release
  that deprecates it. Migration:
  ```python
  # during the period: OSPFv2 where held, otherwise OSPFv3
  found = device.ospf.get_ospf_config()
  # the replacement, valid from 0.14.0
  found = device.ospf.get_ospf_config(version=OspfVersion.V2)
  ```
  Proposal `docs/proposals/2026-12-25-routing-processes.md` P1;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #143.
- **field** `testprotocols.models:L3Rule.src_cidr`, `dst_cidr` (address texts; annotation widened to
  `str | None`, the released default `"any"` kept) — deprecated. Replacement: `src_cidrs`,
  `dst_cidrs`, which default to `()` (any address) at removal. It replaces the announcement of
  0.13.0 that the two fields narrow to `str | None`; `None` keeps the announced meaning, any
  address, until the removal. A text may hold several prefixes joined by commas. Earliest removal:
  the first release 6 months after the release that deprecates it. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P7; register
  `packages/testprotocols/DEPRECATIONS.md`; PR #145.
- **parameter** `testprotocols.gateway_redundancy:GatewayRedundancy.get_group` without `kind` —
  deprecated. Replacement: `kind`; it becomes required together with `interface`. During the period
  the driver selects the one group with the other parts of the key and warns (`DeprecationWarning`);
  two kinds are refused per value. Earliest removal: the first release 6 months after the release
  that deprecates it. Proposal `docs/proposals/2026-12-27-lan-and-routing-records.md` P1; register
  `packages/testprotocols/DEPRECATIONS.md`; PR #155.

#### Fixed

- **docstrings** `testprotocols.models:PortMode` — the sentence "``ACCESS`` and ``TRUNK`` are
  universal" now ends "save the per-value refusal below over a port held routed", pointing to
  the layer-3 family's per-value refusal of either mode over a port it holds routed. Text only,
  no change to a signature, an annotation or a behaviour; no proposal (a note of the review of
  PR #124); PR #125.
- **docstrings** `testprotocols.l3_firewall:L3Firewall`, `testprotocols.switch_qos:SwitchQos` and `testprotocols.content_filtering:ContentFiltering` — the five
  list-replacing writes (`set_outbound_rules`, `set_inbound_rules`, `set_vpn_rules`, `set_rules`,
  `set_url_rules`) stated their failure outcome as "a write that fails at any step, rejected or
  not verified, leaves the as-found state"; they now say "a write rejected at any step leaves
  the as-found state", the form design question 8 took when a write's promise became its
  acknowledgement (PRs #88 and #89): a driver reports the device's acceptance or rejection and
  does not read the state back, so "not verified" no longer names a driver outcome. Text
  only, no change to a signature, an annotation or a behaviour; no proposal (a wording
  alignment with the reviewer's questions, not a contract change); PR #90.
- **docstrings** `testprotocols.l3_firewall:L3Firewall`, `testprotocols.switch_qos:SwitchQos` and `testprotocols.content_filtering:ContentFiltering` — the same five
  list-replacing writes stated "A write rejected at any step leaves the as-found state: the
  <object> as it was before the call."; they now say "A write rejected at any step raises naming
  the step; the driver puts nothing back. The state is then the as-found <object> where the
  family commits atomically, otherwise the steps applied before the rejection.", the form that
  follows the review rule that a write promises its acknowledgement and a driver never puts
  anything back on a failure path (PR #91). Text only, no change to a signature, an annotation
  or a behaviour; design `docs/architecture/precise-types-design.md`; no proposal (a wording
  alignment with the reviewer's question 8 after docs PR #91, not a contract change; the
  contract-surface lint reports no change); PR #92.
- **docstrings** `testprotocols.appliance_nat:ApplianceNat`, `testprotocols.l7_firewall:L7Firewall`,
  `testprotocols.l3_firewall:L3Firewall`,
  `testprotocols.switch_acl:SwitchAcl`, `testprotocols.traffic_shaping:TrafficShaping`,
  `testprotocols.site_to_site_vpn:SiteToSiteVpn`, `testprotocols.sdwan_policy_manager:SdwanPolicyManager`,
  `testprotocols.content_filtering:ContentFiltering`, `testprotocols.ntp_config:NtpConfig`,
  `testprotocols.syslog_config:SyslogConfig` and `testprotocols.switch_qos:SwitchQos` — twelve further
  writes that replace a whole list or map (`set_one_to_one_rules`, `set_one_to_many_rules`,
  `set_port_forwarding_rules`, `L7Firewall.set_rules`, `set_acl`, `set_shaping_rules`,
  `set_vpn_exclusions`, `set_uplink_selection`, `set_blocked_categories`, `set_ntp_servers`,
  `set_syslog_servers`, `set_dscp_cos_map`) stated no failure outcome; each now carries the
  sentence the five writes of PR #92 carry ("A write rejected at any step raises naming the step;
  the driver puts nothing back. The state is then the as-found <object> where the family commits
  atomically, otherwise the steps applied before the rejection."), as design question 8 asks of
  every write a reviewed family realises in more than one device step, each wrapped to its
  file's width, as are the two `L3Firewall` sentences that ran past it; `set_vpn_exclusions`
  also says that a successful write leaves vendor rule kinds outside the contract unchanged and
  that a rejection treats them like the rest. Text only, no change to a signature, an
  annotation or a behaviour; no proposal (a wording alignment with the reviewer's question 8,
  noted by the PR #90 and #92 reviews, not a contract change); PR #93.
- **docstrings** `testprotocols.bgp:Bgp`, `testprotocols.sdwan_policy_manager:SdwanPolicyManager`,
  `testprotocols.static_routes:StaticRoutes`, `testprotocols.wifi_bss:WifiBss` and
  `testprotocols.snmp_client:SnmpClient` — the undated "read-back" wording for a
  capability's paired configuration read (`get_bgp_config`, `get_sla_policies`,
  `list_static_routes`, `get_bss_config`, `snmp_get`) now says "paired read" or "configuration-view read", so it cannot be
  taken for the driver read-back after a write that the archetypes README's "Write outcome"
  rule excludes (PR #89); `SdwanPolicyManager.set_active_active_vpn` names its paired read the
  same way. The same words move in `GAPS.md` and in the design records that quote or describe
  these reads: `docs/architecture/static-routes-protocol-design.md`,
  `docs/architecture/bgp-protocol-design.md`, `docs/architecture/sdwan-appliance-protocol-design.md`
  and `docs/architecture/precise-types-design.md` (the management-frame-protection paired read);
  the merged proposals are historical records and are left as they are. `GAPS.md` also gains an
  entry for the two `SwitchQos` writes (`set_trust_mode`, `set_dscp_cos_map`) that have no read
  showing their effect. Text only; no proposal (wording and a gap record, not a contract change);
  PR #93.
- **docstring** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.apply_policy` — the
  deprecated whole-policy write now states its failure outcome in the sentence the other
  record-shaped writes carry ("A write rejected at any step raises naming the step; the
  driver puts nothing back. The state is then the as-found SD-WAN policy where the family
  commits atomically, otherwise the steps applied before the rejection."), the wording round
  the PR #93 review left open. Text only.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` §6 Method grain,
  M71; PR #66.

#### Consumer action

- **fields and enum** `testprotocols.models.sdwan_appliance:BgpNeighbor.enabled`,
  `BgpNeighbor.ipv4_unicast`, `testprotocols.models.switch_routing:OspfInterfaceSettings.enabled`,
  `OspfConfig.disabled_areas`, `testprotocols.models:BgpPeerStatus.admin_stopped_basis`,
  `testprotocols.models:AdminStopBasis` — read the configuration, then write it back with
  `dataclasses.replace` so the fields pass through, since an interface statement
  built without them states "on" and a write switches a held-off one on, and a neighbour built
  without them asks for no setting of its own; read
  `BgpNeighbor.enabled` where `BgpPeerStatus.admin_stopped_basis` was read. The field and the
  enum were never released and are removed.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P6, P7;
  `docs/proposals/2026-12-28-bgp-peer-groups.md` P2; PRs #132, #160.
- **fields** `testprotocols.models:BgpNeighborRange.group`, `BgpNeighborRange.accepted_as`,
  `BgpNeighborRange.enabled`, `BgpNeighborRange.ipv4_unicast` — for users of the unreleased record
  only: name the group in `groups`, and read the settings a range takes from its group on
  `BgpConfig.peer_groups`. Proposal `docs/proposals/2026-12-28-bgp-peer-groups.md` P3; PR #160.
- **field** `testprotocols.models:BgpNeighbor.remote_as` — code that reads the number handles `None` and
  `PeerAs` (a comparison such as `remote_as == 65001` is false for a word, and no type checker flags
  it): the number then stands on the neighbour's group (`BgpConfig.peer_groups`), or in the
  session (`BgpPeerStatus.remote_as`). `BgpNeighbor(ip, as)` no longer switches the exchange of IPv4
  unicast routes on by itself: where the device's default or the process has it off, state
  `ipv4_unicast=True`. Over a held activation the write without it is refused where the family has
  no form that takes it away: build the write from the read (`dataclasses.replace`). Proposal
  `docs/proposals/2026-12-28-bgp-peer-groups.md` P2; PR #160.
- **fields** `testprotocols.models.switch_routing:InterfaceDhcpConfig.enabled`,
  `testprotocols.models.sdwan_appliance:VlanConfig.dhcp_enabled` — read `enabled`
  (`dhcp_enabled`) beside `mode is DhcpMode.DISABLED` (`dhcp_mode`): `DISABLED` is an interface
  that holds no server or relay, `enabled=False` one held switched off; a test that rebuilds the
  record passes `enabled` through (`dataclasses.replace`), since a record built without it
  states "on". *Warning*: a test that used `mode is DhcpMode.DISABLED` (`dhcp_mode`) for "does
  not serve" no longer sees a server held switched off that way, as `get_interface_dhcp` and the
  appliance's VLAN reads now read it as `SERVER` or `RELAY` with `enabled=False`
  (`dhcp_enabled=False`), at once; it tests `enabled` (`dhcp_enabled`) too.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P14; PR #132.
- **model and protocol member** `testprotocols.models:StaticRoute`,
  `testprotocols.static_routes:StaticRoutes.remove_static_route` — build a `StaticRoute` by
  keyword, naming `gateway` and `interface` (`None` included); read `gateway` where `next_hop`
  was read; move a route by a removal and an add, not by re-adding its name; remove an entry by
  its key (`destination_cidr`, `gateway`, `interface`, `vrf`). A consumer that runs with
  warnings as errors migrates a name-form `remove_static_route` call before it upgrades, or
  filters this `DeprecationWarning` for the period.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P2; PR #124.
- **protocol member** `testprotocols.routed_interfaces:RoutedInterfaces.set_interface` — a
  caller that passed `""` to leave the address alone now removes it: pass the held address
  (`set_interface(get_interface(name))` with the changed field) when writing only the state or
  the MTU; a test that relied on the refusal of `enabled=True` while the interface's service is
  down, or of a sub-interface write while its physical interface is disabled, switches the
  service (`set_interface_service_enabled`) or the physical interface itself: the interface
  write neither refuses over them nor switches them on.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P3, `docs/proposals/2026-12-18-own-state-per-object.md` P3; PRs #124, #132.
- **field** `testprotocols.models:AaaServerConfig.secret` — a read `AaaServerConfig` now carries
  the secret, so it no longer equals a hand-built record; compare a read record field by field.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P10; PR #124.
- **docstrings** `testprotocols.wifi_mesh:WifiMesh`, `testprotocols.wifi_onboarding:WifiOnboarding` —
  a caller that caught `NotImplementedError` on the members whose docstrings now state the
  documented unsupported case catches the test framework's `NotSupportedError` there, the
  exception the contract documents; `testprotocols` defines neither exception. no proposal;
  design `docs/architecture/cpe-gateway-protocol-design.md` M33, M24; PR #101.
- **enum members** `testprotocols.models:RouteOrigin.ISIS`, `RIP`, `AGGREGATE`, `EIGRP`,
  `KERNEL`, `SUBSCRIBER`, `DHCP`, `PPP`, `VPN`, `CELLULAR`, `OMP`, `NHRP`, `ODR`, `LISP` — a
  reader that matches `RouteOrigin` exhaustively handles the fourteen new members, which a type checker reports as
  unhandled; a reader that falls back on `UNKNOWN` or a default branch is unaffected. A route
  whose printed origin now has a member reads that member where it read `UNKNOWN`, so a test
  that expected `UNKNOWN` for it expects the member.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P5; Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P9;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P9; PRs #112, #122.
- **enum member** `testprotocols.models:StpMode.OFF` — a reader that matches `StpMode`
  exhaustively handles `OFF`, which a type checker reports as unhandled; a switch whose
  spanning tree is off reads `OFF` where it read `UNKNOWN`.
  Proposal `docs/proposals/2026-12-02-harmonisation.md` P6; PR #112.
- **field** `testprotocols.models:SyslogServer.roles` — a caller that passes a role handles
  `NotSupportedError` on a family that selects messages per role and cannot map it; a read
  never returns an empty role list.
  Text the proposal `docs/proposals/2026-12-02-harmonisation.md` records as the maintainer's
  decision (Design delta (2026-12-04) (f)), no proposal item id; PR #113.
- **field** `testprotocols.models:OneToOneNatRule.allowed_inbound` — a caller that passes a
  non-empty list handles `NotSupportedError` on a family that cannot hold an allowance, where
  the list was dropped before, and one that passes an empty list handles it on a family whose
  plane requires an allowance on every rule.
  Text the proposal `docs/proposals/2026-12-02-harmonisation.md` records as the maintainer's
  decision (Design delta (2026-12-04) (f)), no proposal item id;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PRs #113, #122.
- **field** `testprotocols.models:StaticRoute.name` — a caller that must hold across families
  passes `name=None`, or handles `NotSupportedError` for a name on a family with no name field;
  the name is a label, and an entry is removed by its key.
  Text the proposal `docs/proposals/2026-12-02-harmonisation.md` records as the maintainer's
  decision (Design delta (2026-12-04) (f)), no proposal item id;
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P2; PRs #113, #124.
- **field** `testprotocols.models:NtpServer.prefer` — a caller that passes `prefer=True`
  handles `NotSupportedError` on a family that cannot mark a preferred server, where the flag
  was dropped before.
  Text the proposal `docs/proposals/2026-12-02-harmonisation.md` records as the maintainer's
  decision (Design delta (2026-12-04) (f)), no proposal item id; PR #113.
- **enum** `testprotocols.models:UplinkState` — a reader that tested `STANDBY` tests
  `state is UplinkState.UP and carrying_traffic is False` on `UplinkStatus`
  (`carrying_traffic is False` alone also matches an uplink that is down). A reader that matches
  `UplinkState` exhaustively handles `CONNECTING`, which a type checker reports as unhandled.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P2; PR #122.
- **protocol member** `testprotocols.router:Router.get_link_health(uplink, *, wan_label)` — a
  keyword caller passes `uplink=`; a positional caller changes nothing. A consumer that runs
  with warnings as errors migrates the call before it upgrades, or filters this
  `DeprecationWarning` for the period (`filterwarnings`); the migrated call never warns. A test
  that compared a member's uplink with a label compares it with `get_uplinks()` names, and
  reads a label from `UplinkStatus.transport`.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P3; PR #122.
- **model** `testprotocols.models.sdwan_appliance:UplinkSelectionSettings` — a reader handles
  `None` in `load_balancing_enabled` and `active_active_vpn`, which reads "the family has no
  such setting". `default_uplink` (and `get_default_uplink`) is the designated primary, which
  carries all default-routed traffic only while `load_balancing_enabled` is not `True`: a test
  that relied on the default uplink carrying all default-routed traffic checks
  `load_balancing_enabled is not True` first. A restore passes `settings.default_uplink or
  None` to `set_default_uplink` until removal.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P4; PR #122.
- **protocol member** `testprotocols.switch_qos:SwitchQos.set_rules(rules, ports)` — a caller
  adds `ports=PortScope.ALL` or the ports it means; during the period a call without `ports`
  keeps working, warned, with every port of the switch. A consumer that runs with warnings as
  errors migrates the call before it upgrades, or filters this `DeprecationWarning` for the
  period (`filterwarnings`); the migrated call never warns. A test reads where the rules take
  effect with `get_rule_ports`, and a trust write no longer moves them.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P5; PR #122.
- **protocol member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_peers` — a test
  that de-duplicated peers by name, or picked the first record, selects by the complete key
  `(kind, name, uplink, remote_device, remote_transport, tunnel_address)`; a peer named in a hub
  write is found by that name on a `VpnPeerKind.SITE` record. A test that asserts over every record
  and means the sites selects `kind is VpnPeerKind.SITE`.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P6;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P1; PR #122.
- **field** `testprotocols.models:BgpPeerStatus.admin_stopped` — a test that read
  `BgpSessionState.UNKNOWN` as "shut" reads `admin_stopped`: "shut, not failing" is
  `state is BgpSessionState.IDLE` and `admin_stopped is True`, and `None` means the family does not
  publish the stop, or its report leaves the neighbour out. Proposal
  `docs/proposals/2026-12-05-unambiguous-members.md` P8; PR #122. A neighbour the report leaves out:
  Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P6; PR #162.
- **protocol member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_path_metrics` — a
  reader moves to `get_vpn_session_metrics` before the removal and selects the records it
  needs by key, a per-uplink figure by `name is None`; a test of the deprecated read on a
  family whose driver now refuses it moves to the session read, and on a family that has no
  admitted figure then, it has none to read. A test that compares figures across families
  requires the same `figures_span` on both.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P11;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P2; PR #122.
- **protocol member** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_config` — a test
  that withdrew a subnet by omitting it lists it with `advertise=False`; a test that advertised
  a prefix no local network holds through `subnets` is refused (the device's own
  advertised-prefix list is not modelled); a caller that builds `VpnSubnet(subnet)` passes
  `advertise=` explicitly.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P3; PR #122.
- **protocol members** `testprotocols.site_to_site_vpn:SiteToSiteVpn.set_vpn_exclusions`,
  `get_vpn_exclusions` — a released call keeps working where the exclusions already exist or the
  family leaves the exit to the device; on the family that requires a named exit, and on any
  unit where the test means one uplink, the test passes `VpnExclusion` entries; on a family
  whose exit is a class, it passes `UplinkClass` with the labels read from `get_uplinks()`, and
  `DEVICE_CHOICE` where the device is to choose among the uplinks the family breaks out to the
  internet by; a reader of exits passes `form="current"`, and a caller that passes no argument
  passes `form="current"` before the flip (the type checker reports the call until then).
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P4; PR #122.
- **model** `testprotocols.models.sdwan_appliance:UplinkState`, `UplinkStatus` — a test treats
  `UNKNOWN` as "cannot tell": a test that needs a state requires it. A test that sets a default
  uplink on a family without a designation is refused; it passes `None` for no designation.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P5; PR #122.
- **protocol member** `testprotocols.router:Router.get_active_wan_interface` — a test reads
  `testoperations.sdwan.carrying_uplinks(device.uplinks).carrying`. With several uplinks
  carrying, the released call now raises and the test moves to the role read; on a family
  that publishes no role neither the member nor the role read names a carrying uplink (the
  role read lists every uplink in `role_unknown`).
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P6; PR #122.
- **protocol members** `testprotocols.wan_link_admin:WanLinkAdmin.bring_wan_down`,
  `bring_wan_up` — a keyword caller passes `uplink=`; a consumer that runs with warnings as
  errors migrates the call before it upgrades, or filters the driver's `DeprecationWarning` for
  the period.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P8; PR #122.
- **protocol member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.remove_policy` — a
  caller that removed a typed rule or policy by it writes the typed list without the rule, or
  calls `remove_sla_policy`.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P8; PR #122.
- **protocol member** `testprotocols.gateway_redundancy:GatewayRedundancy.get_group` — a test
  that reads one redundancy group passes its interface, or `None` for a group that holds none,
  and sets `interface` on a group it writes; a consumer that runs with warnings as errors
  migrates the call before it upgrades, or filters the driver's `DeprecationWarning` for the
  period.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **protocol member** `testprotocols.link_aggregation:LinkAggregation.remove_group` — a test
  that removes an aggregation group passes its identifier as the keyword `group_id=`, during the
  period and after it (the positional `name` is kept only for the period); a test that writes a
  group names it by `group_id`.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **protocol member** `testprotocols.sip_server:SipServer.remove_endpoint` — a test that removes
  a registered device calls `remove_registration`; a consumer that runs with warnings as errors
  migrates the call before it upgrades, or filters the driver's `DeprecationWarning` for the
  period.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **protocol members** `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules`,
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_uplink_selection`,
  `testprotocols.switch_qos:SwitchQos.set_rules`, the `testprotocols.nat_rules:NatRules` writes
  — a test that relied on a driver's pick between two same-named objects names the object by its
  key; a test that writes a list the device holds duplicates in removes them on the device
  first; on a family that stores no rule name, a test writes `name=""`.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P7; PR #122.
- **enums and fields** `testprotocols.models:RuleAction`, `MalwareMode`, `L3Rule.syslog_enabled`,
  `ReservedRange.comment`, `DhcpReservation.name` — a test that means "blocked" reads `action in
  {RuleAction.DENY, RuleAction.REJECT}`, and one that means a rule set to answer reads `REJECT`
  after the period; a test that means "anti-malware on" reads `mode in {MalwareMode.ENABLED,
  MalwareMode.DETECTION}`; an exhaustive match of the two enums adds the cases; a reader of
  `syslog_enabled` reads `testoperations.pairs.l3_rule_traffic_logging` and treats its `None` as
  "logs, level not stated"; a writer of `L3Rule` on a family with several logging levels passes
  `traffic_logging`. On a family whose plane requires a range label or a reservation name, the
  released default `""` of `ReservedRange.comment` and `DhcpReservation.name` is refused, and a
  test passes a non-empty one; on a family that holds none, a test passes `""`. On a family that
  stores no rule name, a test writes `name=""`; on a family whose logging is per list, the rules
  of one list agree.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **protocol members** `testprotocols.content_filtering:ContentFiltering.get_url_patterns`,
  `set_url_patterns`, `set_url_rules`, `read_url_rules` — a restore reads `get_url_patterns` and
  writes it back (`set_url_patterns` takes the list's `patterns`); a test on a family that holds
  the match per pattern names it; a test that means "the filters after the list decide" passes
  `DEFER` where the family holds it; on the custom-category family a test keeps its allowed and
  blocked patterns disjoint; on the two-stage family, a unit whose allowed patterns an earlier
  driver wrote as exemptions of a wider scope, which the new read raises on, is cleared through
  the URL pair after upgrading and then written (`set_url_patterns` with the empty list, then
  with the patterns as `ALLOW`). Proposal
  `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P10; PR #122.
- **behaviour** driver-facing rules, the text a caller passes — `docs/archetypes/README.md`,
  "Driver-facing rules", "Reads back" and "Matched by key": a caller handles `ValueError`, in
  every family and before any request, for an address, prefix, host name or MAC address with
  leading or trailing blanks, a control character, host bits where a network is meant, a
  malformed IPv6 zone or host name, or other malformed text; for an IPv6 address where the
  protocol carries only IPv4; and for a control character in any text argument outside a field
  whose docstring says it carries several lines and outside the console input of
  `Console.execute_command` and `sendline`. It handles `NotSupportedError` for an address
  of a family the device's form cannot take, a zone the field or family cannot carry, a
  character the family's plane has no form for, and the same entry twice in a list with no
  stated key. A read reports addresses, prefixes and MAC addresses in the standard spelling, so
  a test compares them by value, not as the text it wrote; the read of an object whose held text
  its own write would refuse raises the no-acknowledgement error, and the object can still be
  removed by its key, except where the removal's docstring states a refusal under "Undo". no
  proposal (the exception: Proposal `docs/proposals/2026-12-11-reversible-writes.md` P1); PRs
  #122, #124.
- **field** `testprotocols.models:RoutedInterface.subnet` — a caller passes the network as a
  prefix (`192.0.2.0/24`, or the network with a dotted mask, `192.0.2.0/255.255.255.0`), where a
  mask alone, a prefix with host bits set or an `ip_address` outside `subnet` raises
  `ValueError`, and a reader reads a prefix. no proposal; PR #122.
- **field** `testprotocols.models:ShapingRule.priority` — a caller that relied on the default
  `ShapingPriority.NORMAL` passes it; a rule with neither `priority` nor `priority_level` raises
  `ValueError`; a reader handles `priority` `None`, a device level with no documented neutral
  level, where the released field was never `None`; a rule the device holds with no priority
  still reads `NORMAL`, and on a family whose rules hold no priority every other level is
  refused. no proposal; PR #122.
- **enum members** `testprotocols.models:HostAttachment.USB`, `XPON`, `THREAD` — only for a test
  written against `main` since PR #101: a reader that matches the enum exhaustively handles the new
  members, which a type checker reports as unhandled. no proposal; PRs #122, #142. *Temporary row:
  the release PR removes it.*
- **enums and models** `testprotocols.models:WanMode`, `WanModeKind`, `WanConnectionConfig`,
  `HeldWanConnection` — only for a test written against `main` since PR #101: a read gives
  `WanModeKind` and `WanIpv6ModeKind`, whose `UNKNOWN` is on no request; a test keeps a part with
  `AS_HELD`, states `lower_interface` in every request, and writes a read record back through
  `testoperations.wan_connection.restore_request`. A test that asserts "IPv6 is off" accepts `ipv6
  is None` and `WanIpv6ModeKind.DISABLED`. Proposal `docs/proposals/2026-12-15-wan-mode-split.md`
  P1, P2, P3, P6; PR #142. *Temporary row: the release PR removes it.*
- **fields and protocol members** `testprotocols.models:HostBlock.schedules`,
  `LanHost.ipv4_addresses`, `AcsConfig.password`, `DnsHostOverride.match_subdomains`,
  `WpsMethod.UNSTATED`, `testprotocols.usp_agent:UspAgent.list_controllers` — only for a test
  written against `main` since PR #101: `HostBlock(mac, schedule)` becomes `HostBlock(mac,
  frozenset({schedule}))`, and `HostBlock(mac, None)` becomes `HostBlock(mac)`; `get_controller()`
  becomes `list_controllers()`, and `set_controller` no longer removes other controllers
  (`remove_controller` for each); `password="x"` in `AcsConfig` becomes
  `password=Secret(SecretForm.CLEAR, "x")`, and a test that asserts `None` on a read asserts the
  form; `host.ipv4_address == a` becomes `a in host.ipv4_addresses`, and `host.ipv6_addresses` can
  be `None`; `WpsState.method` reads `UNSTATED` where a session has no stated method;
  `DnsHostOverride(name, address)` asks for *name* alone, and a caller who relied on names below it
  states `match_subdomains=True`. Proposal `docs/proposals/2026-12-25-home-gateway-records.md` P1,
  P2, P3, P4, P5, P6; PR #142. *Temporary row: the release PR removes it.*
- **fields** `testprotocols.models:WifiStation.associated_since`, `WifiStation.tx_bytes`,
  `WifiStation.rx_bytes`, `WifiStation.tx_packets`, `WifiStation.rx_packets`,
  `WifiStation.tx_retries`, `WifiBssConfig.mfp`, `WifiBssConfig.dtim_period`,
  `WifiBssConfig.captive_portal` — code that builds either record keeps working; code that reads
  one of the nine fields handles `None`, where it received an invented value: check
  `associated_since` for `None` before subtracting it (a test for `0.0` tests for `None`); where a
  counter is `None` the test cannot judge the traffic from the station, and uses another
  observation or states that the family does not support the check; `config.mfp ==
  MfpMode.REQUIRED` is false for `None`, so a test tells "not reported" from "not required"; check
  `captive_portal` for `None` before `.enabled`; skip `set_dtim_period` for a `dtim_period` of
  `None`. Proposal `docs/proposals/2026-12-25-wifi-not-reported.md` P1, P2; PR #142.
- **models and protocol members** `testprotocols.models:DhcpOption`, `NtpServer`,
  `SyslogServer`, `OneToManyNatRule`, `StaticRoute.name`,
  `testprotocols.static_routes:StaticRoutes.add_static_route`, `list_static_routes`,
  `testprotocols.access_lists:AccessLists.set_acl`,
  `testprotocols.firewall:Firewall.add_port_mapping`,
  `testprotocols.wifi_bss:WifiBss.create_bss`, `set_security`,
  `testprotocols.aaa_client:AaaClient.add_server`, `update_server` — a caller handles
  `ValueError` for a DHCP option code outside 1 to 254 or one a field of the record states, a
  static-route destination with host bits or a next hop of the other address family, a
  passphrase outside the stated format, malformed server address text, a DHCP option code twice,
  one NTP host and VRF twice, and one syslog destination twice (host, port, transport and VRF); and
  `NotSupportedError` for a
  NAT rule with no forwards where it cannot read back, an access list a management binding also
  uses, a held external port under a new name, and a host name where the family takes only an IP
  address. `list_static_routes` raises where the device holds two entries of one key;
  `StaticRoute.name` reads `None` for a held entry whose name field is empty. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P2; Proposal
  `docs/proposals/2026-12-25-syslog-transport.md` P1; PRs #122, #124, #151.
- **model** `testprotocols.models:RedundancyGroup` (`secondary_virtual_ips`, `priority`,
  `preempt`) — name the three in every construction (`()` and `None` for a group that holds
  none); change a group by reading it and writing it back with the changed field
  (`set_group(replace(group, priority=...))`); compare a read record field by field.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P4; PR #124.
- **protocol member** `testprotocols.gateway_redundancy:GatewayRedundancy.set_group` — on a
  family that refuses `remove_group`, a test does not create a group: `set_group` refuses a group
  the device does not hold (`NotSupportedError`). Write onto a group the device holds, read with
  `get_group` and written back with the changed field, or treat the refusal as the family's
  unsupported case.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P4; PR #127.
- **protocol members** `testprotocols.firewall_zones:FirewallZones.add_zone`,
  `set_zone_defaults`, `set_forwarding`, `remove_forwarding` — on a family that has a zone
  firewall switch, read `get_zone_firewall_enabled` and switch it on with
  `set_zone_firewall_enabled(True)` before the zone writes, which neither do it nor are
  refused while it is off (a test that relied on the refusal switches the zone firewall on
  itself); where
  `set_forwarding` refuses `DROP` for a pair the family holds as "no pair", remove the pair with
  `remove_forwarding`.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P5; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P11; PRs #124, #132.
- **protocol members** `testprotocols.interface_dhcp:InterfaceDhcp.set_interface_dhcp`,
  `get_dhcp_service_enabled`, `set_dhcp_service_enabled` — on a family that has a DHCP service
  switch, switch it on with `set_dhcp_service_enabled(True)` before a server or relay write,
  which neither does it nor refuses over it; list the gateway as a reserved range where the pool
  should not lease it.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P6, `docs/proposals/2026-12-18-own-state-per-object.md` P14; PRs #124, #132.
- **return types** `testprotocols.bgp:Bgp.get_bgp_config`,
  `testprotocols.ospf:Ospf.get_ospf_config` — a reader handles `None` (no process held), which
  no longer reads as a disabled record; remove a process with `set_bgp_config(None)` or
  `set_ospf_config(None, version=...)`, as `enabled=False` now holds it switched off (or is
  refused where none can be held); read the running OSPF router ID with
  `Ospf.get_ospf_router_id(version=...)`, as `OspfConfig.router_id` carries the configured one
  only. On the shared families that cannot hold a switched-off process (`Bgp` on 2 of the 5
  switch and 4 of the 5 SD-WAN appliance families that compose it, an acceptance only with AS 0
  counted as a refusal; `Ospf` on 1 of the 7 switch families), `enabled=False` is refused per
  value: a caller that used it to take a process away passes `None`. Proposal
  `docs/proposals/2026-12-11-reversible-writes.md` P7; PR #124.
- **field and member** `testprotocols.models:SiteToSiteVpnConfig.hubs` — a reader of a hub-role
  device reads its held hubs on the families that hold them, where it read `[]`; a caller that
  writes a record back with a non-spoke role passes the held hubs, or `hubs=[]`, as hubs the
  family cannot hold are now refused per value rather than dropped.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P9; PR #124.
- **protocol members** `testprotocols.nat_rules:NatRules.set_one_to_one_uplink_enabled`,
  `set_nat_interface_marks` — on a family with the per-uplink 1:1 switch, a test switches the
  uplinks on with `set_one_to_one_uplink_enabled` before its 1:1 rules; on a family with NAT
  interface marks, a test sets them with `set_nat_interface_marks` before its outbound, 1:1,
  one-to-many and port-forwarding rules, which no longer refuse while they are missing: a test
  that relied on the refusal checks the switch or the marks itself.
  Proposal `docs/proposals/2026-12-11-reversible-writes.md` P14; Proposal
  `docs/proposals/2026-12-18-own-state-per-object.md` P12; PRs #124, #132.
- **protocol members** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_config`,
  `set_vpn_config` — a test that reads `role is VpnRole.DISABLED` opts into `form="current"`
  and reads `None` (no participation) or `enabled` (switched off); a test that rebuilds the
  record passes `enabled` through (`dataclasses.replace`), since a record built without it
  states "on"; a test that read `VpnHub.use_default_route` as "in use" reads
  `default_route_enabled` beside it. A call with no argument or `form="legacy"` is reported by
  the type checker until the default flips.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4; PR #132.
- **fields and enum member** `testprotocols.models:SyslogServer.enabled`, `NtpServer.enabled`,
  `AaaServerConfig.enabled`, `SnmpCommunity.enabled`, `testprotocols.models.switch:NtpSyncStatus.NOT_RUNNING`
  — read `enabled` where a list of destinations, NTP servers, AAA servers or communities was
  counted or iterated; a test that rebuilds a record passes `enabled` through
  (`dataclasses.replace`), since a record built without it states "on". Read the NTP client's
  switch with `NtpConfig.get_ntp_enabled` and write it with `set_ntp_enabled` where a test
  switched the client by writing a server list or read `NtpSyncStatus.DISABLED` for "switched
  off": `NOT_RUNNING` says only that synchronisation does not run. `NtpSyncStatus.DISABLED` was
  never released and is removed.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P15; PR #132.
- **fields and enum members** `testprotocols.models.switch:PortStatusEntry.admin_enabled`,
  `PoePortStatus.admin_enabled`, `LinkState.DISABLED`, `PoeStatus.DISABLED` — test
  `admin_enabled is False` where `link_state is LinkState.DISABLED` or
  `status is PoeStatus.DISABLED` was tested; with an updated driver a port switched off reads
  `DOWN` (or its printed link) and a port whose PoE is switched off `OFF`, so only the field
  says it. A test that rebuilds a record passes `admin_enabled` through
  (`dataclasses.replace`).
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P16; PR #132.
- **protocol member** `testprotocols.firewall_zones:FirewallZones.set_forwarding(enabled)` — a
  released write whose effect changes (the default of the new keyword is "on"): called without
  `enabled` on a pair the device holds switched off, it writes the pair on. A test that keeps a
  pair's state passes the `enabled` it read (`ZonePolicy.enabled`, from `list_forwarding`). On
  the 1 family that holds one switch for both directions of a pair, that default also switches
  on the other direction held off: `set_forwarding(B, A, action)` without `enabled` switches the
  pair (A, B) on too, and `list_forwarding` then reports both directions changed, as the
  released docstring states for the action written to the other direction.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P11; PR #132.
- **fields** `testprotocols.models.sdwan_appliance:UplinkStatus.admin_enabled`,
  `testprotocols.models.cpe_gateway:WanConnectionState.admin_enabled` — a test that read `DOWN`
  or `DISCONNECTED` after switching an uplink or a connection off reads
  `admin_enabled is False` beside it; the state keeps the value each driver reports today. A
  test switches an appliance uplink off and on through the archetype's `wan_admin`
  (`bring_wan_down`, `bring_wan_up`); a plugin appliance driver composes it, or both stubs.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P17; PR #132.
- **field** `testprotocols.models.wifi:WifiMeshStatus.meshed` — read `meshed` for "meshed now";
  `enabled` states the participation switch, and on a family with no such switch it is `True`
  whether or not the device is meshed. A test that rebuilds the record passes `meshed` through
  (`dataclasses.replace`).
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P18; PR #132.
- **field** `testprotocols.models.tr069:AcsConfig.enabled` — retyped from `bool` to
  `AcsClientSwitchKind`; `AcsConfig` was never released, so a consumer of a released version has
  nothing to do. A reader of a driver written against `main` reads `ON` or `OFF`, and treats
  `UNKNOWN` as "the family publishes no read of the switch", neither on nor off; a writer passes
  the switch to `Tr069Client.set_acs` as its keyword `enabled`, mapping `UNKNOWN` to
  `AcsClientSwitch.AS_HELD`.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P18; PR #132.
- **behaviour** the lists that report more, and the writes that replace more — a test that
  counts entries, or treats an empty list as "nothing configured", reads the list again; a
  test that takes a rule for the whole match reads *unreported_matches* first. Before a
  whole-list write, read the list and write back the entries to keep: an entry left out is
  removed, whoever created it. Settings no read reports are lost on an entry that was removed
  and written again. A test on a device that holds one key twice repairs it by writing the
  list without that key. Proposal `docs/proposals/2026-12-24-driver-rules.md` P3, P4; PR #141.
- **behaviour** removals, shared settings and errors — a test that relied on a removal being
  refused (a VLAN a port still names, a probe a route follows) finds the object gone and reads
  what the device did with the rest; a write that reaches a setting another function also
  reports changes both reads; a test that expects `NotSupportedError` over something the
  device holds and the record cannot state expects the no-acknowledgement error
  (`add_static_route` of a key `list_static_routes` raises over, `get_url_patterns`,
  `set_vpn_exclusions`, `set_vlan` of an id held on two parent interfaces). Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P2, P5, P7; PR #141.
- **enum members** `testprotocols.models:AccessPolicyType`, `AggregationMode` — expect
  `DOT1X_OR_MAC_AUTH` or `MAC_AUTH` on a port that accepts MAC authentication, where `DOT1X` or
  `OPEN` was read; write `DOT1X_OR_MAC_AUTH` to keep MAC authentication, which a write of
  `DOT1X` or `OPEN` switches off; expect `PAGP` on a PAgP group; give an exhaustive `match` a
  branch for each new value.
  Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P1, P3; PR #144.
  ```python
  # Before (0.13.0): also passed on a port that accepts MAC authentication
  assert switch.port_security.get_access_policy(port).policy_type is AccessPolicyType.DOT1X

  # After (0.14.0): say which one is meant
  assert (
      switch.port_security.get_access_policy(port).policy_type
      is AccessPolicyType.DOT1X_OR_MAC_AUTH
  )
  ```
- **fields** `testprotocols.models:SwitchPort.allows_no_vlan`, `DhcpReservation.enabled`,
  `DhcpOption.enabled`, `StaticRoute.discard` — test `allows_no_vlan` before `allowed_vlans`;
  filter reservations and options on `enabled`, and routes on `discard` before using `gateway`,
  since each is now listed where the read raised; write a discard route back as it was read,
  `discard_notice` included. Proposal `docs/proposals/2026-12-25-router-and-switch-records.md`
  P2, P7, P8; PR #144.
- **protocol members** `testprotocols.switch_qos:SwitchQos.get_rules`, `set_rules` — read
  `get_port_rules(port)` for the rules of every list on a port; a write that would replace
  another list on a port is refused: name the ports, without that one. Proposal
  `docs/proposals/2026-12-25-router-and-switch-records.md` P4; PR #144.
- **protocol member** `testprotocols.aaa_client:AaaClient.add_server` — pass
  `acct_secret=found.acct_secret` beside `secret=found.secret` when putting a server back.
  Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P12; PR #144.
- **docstring** `testprotocols.models:BgpConfig` — compare *advertised_networks* as a set.
  Proposal `docs/proposals/2026-12-25-router-and-switch-records.md` P15; PR #144.
- **protocol members** `testprotocols.ospf:Ospf.set_ospf_config`, `Ospf.get_ospf_config`,
  `testprotocols.bgp:Bgp.set_device_router_id`, `Bgp.get_bgp_config`, `Bgp.get_bgp_neighbors`,
  `Bgp.get_learned_routes` — pass `version` to `get_ospf_config`; a test that relied on an
  OSPFv3 write to remove OSPFv2 removes it itself, `set_ospf_config(None,
  version=OspfVersion.V2)`; one that wants another instance's process, neighbours or routes
  names it (`get_bgp_neighbors(vrf="blue")`), and finds what else is held in the listings;
  where the device holds two processes of one key, the configuration, neighbour and route calls
  raise the no-acknowledgement error naming both (remove them with `None`, or configure one
  alone outside the test); a new `as_number` or a changed neighbour list is refused where the
  family could only send it over the section of an instance (remove the section first,
  `set_bgp_config(None, vrf=...)`, where the family writes sections; otherwise outside the
  test); where the device holds one AS number for all its processes, write theirs, or remove the
  processes of the other instances first (`set_bgp_config(None, vrf=...)`); an OSPFv3 write is
  refused where it could only be sent by removing the part for another address family, which the
  listing shows and no member removes; an OSPFv3 process with no address family
  (`OspfAddressFamily.NONE` in the listing) is filled by an OSPFv3 configuration where the
  instance holds one such process, on a family whose form enters it (`set_ospf_config`), and
  `None` removes it from then on; on a family whose OSPF holds no router ID of its own, read and write
  the device's:
  ```python
  # 0.13.0
  device.ospf.set_ospf_config(OspfConfig(enabled=True, router_id="192.0.2.1", areas=["0.0.0.0"]))
  assert device.ospf.get_ospf_config().router_id == "192.0.2.1"
  # 0.14.0
  device.bgp.set_device_router_id("192.0.2.1")
  device.ospf.set_ospf_config(OspfConfig(enabled=True, router_id="", areas=["0.0.0.0"]))
  assert device.bgp.get_device_router_id() == "192.0.2.1"
  found = device.ospf.get_ospf_config(version=OspfVersion.V2)
  assert found.router_id == ""   # OSPF holds none of its own
  others = device.ospf.list_ospf_processes()   # what else the device holds
  ```
  Proposal `docs/proposals/2026-12-25-routing-processes.md` P1 to P3, P5; PRs #143, #144.
- **protocol members** `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_exclusions`,
  `set_vpn_exclusions` — 0.13.0 left application-based exclusions alone; read the list with
  `form="current"` first, and write back what must stay. `get_vpn_exclusions()` raises where an
  exclusion holds a condition `FlowMatch` cannot state; pass `form="current"`. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P4; PR #145.
- **models** `testprotocols.models:PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule` — name
  the uplink in the rule, one rule per uplink; do not count entries by `uplink == "any"`. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P6; PR #145.
- **fields** `testprotocols.models:L3Rule.src_cidr`, `dst_cidr` — read
  `testoperations.pairs.l3_rule_src_cidrs(rule)` and `l3_rule_dst_cidrs(rule)` in place of the
  texts, which can hold a comma list on a rule with several addresses; a rule built for a write
  member fills both forms. Proposal `docs/proposals/2026-12-25-filter-and-nat-rules.md` P7; PR #145.
- **field** `testprotocols.models:ShapingRule.limit_scope` — on a family that limits each client,
  write `limit_scope=LimitScope.CLIENT`; the default is refused there. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P9; PR #145.
- **protocol members** `testprotocols.firewall_zones:FirewallZones.set_forwarding`,
  `list_forwarding` — `accept` between two zones passes every protocol; to test a selection, use the
  rule members; for replies, accept the opposite pair too. On the family that accepted three
  protocols only, remove a pair written earlier with `remove_forwarding` and write it again.
  Proposal `docs/proposals/2026-12-25-filter-and-nat-rules.md` P11; PR #145.
- **protocol members** `testprotocols.network_probe:NetworkProbe.icmp_can_reach`, `tcp_can_connect`,
  `udp_can_reach` — expect an error, not `False`, for a name that does not resolve. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P12; PR #145.
- **model** `testprotocols.models:OutboundNatRule.uplink` — widened to `str | None`, `None` meaning
  every uplink, and several rules may share an uplink; a reader keys the rules by uplink, sources,
  destinations and `unreported_matches`. No released version carries the earlier shape, so a
  consumer of a released version has nothing to do. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P5; PR #145. *Temporary row: the release PR
  removes it.*
- **models** `testprotocols.models:TrafficMatch` — gains the kind `DscpMatch`; code that handles
  each kind handles it too. No released version carries the earlier shape, so a consumer of a
  released version has nothing to do. Proposal `docs/proposals/2026-12-25-filter-and-nat-rules.md`
  P8; PR #145. *Temporary row: the release PR removes it.*
- **model** `testprotocols.models:SyslogServer` — `SyslogServer("192.0.2.1", 514, roles)` keeps
  working and asks for UDP in the default instance, so a caller who rebuilds a TLS or TCP
  destination, or
  one in a VRF, from host and port alone now asks for another destination: write back the record
  that was read, or change it with `dataclasses.replace`. A caller who asks for another transport
  than UDP states the port. A test that counts destinations, or compares whole records, states
  `transport` and `vrf`. A reader of `SyslogServer.transport` handles `SyslogTransport.UNSTATED`,
  which says that nobody states the transport, never that it is UDP; on a family whose setting names
  no transport, a caller asks for `UNSTATED`, and every other one is refused. A destination written
  with `UNSTATED` can read back with a transport the device filled in: compare it by the read.
  Proposal `docs/proposals/2026-12-25-syslog-transport.md` P1, P2; PR #151.
- **protocol members** `testprotocols.syslog_config:SyslogConfig.set_syslog_servers`,
  `get_syslog_servers` — a list write replaces every destination, those over TCP, TLS and BEEP and
  those in a VRF included, some of which drivers hid and left alone: read the list first and keep
  the entries that must stay. The read returns destinations it left out, and raises the
  no-acknowledgement error over a held one whose port or TLS object cannot be stated, or whose
  transport is a word the driver does not recognise. Proposal
  `docs/proposals/2026-12-25-syslog-transport.md` P1, P2; PR #151.
- **protocol members** `testprotocols.syslog_config:SyslogConfig.get_syslog_enabled`,
  `set_syslog_enabled` — `isinstance(x, SyslogConfig)` is false for a driver without them. A test
  that switches syslog as a whole uses the pair, handles `NotSupportedError` on a family whose
  switch is not established, and reads the driver's docstring for the other logging the switch
  stops. Proposal `docs/proposals/2026-12-25-syslog-transport.md` P3; PR #151.
- **fields** `testprotocols.models:SLAPolicy.max_latency_ms`, `max_jitter_ms`, `max_loss_percent` — a
  caller that omits a threshold now writes a policy without it, and gets no error: traffic may stay
  on a path that failed over before. To keep the old policy, state the three figures. A reader
  handles `None`: a test that compares measured figures with a policy skips that threshold. On a
  family whose classes are fixed `get_sla_policies` raises `NotSupportedError`. An update of a held
  policy also takes away a held `min_mos`, `use_remote_status`, `probe_thresholds`,
  `best_path_fallback` and `utilization_thresholds` that the call does not state, which drivers kept
  without saying so, and it is refused where the policy holds a condition that only
  `unreported_conditions` names: build the write from the read. Proposal
  `docs/proposals/2026-12-27-sla-policy-thresholds.md` P1; PR #157.
  ```python
  # Before: 150 ms, 30 ms and 10 % without saying so
  sdwan.configure_sla_policy(SLAPolicy("voice"))

  # After (0.14.0): state the three figures to keep them
  sdwan.configure_sla_policy(
      SLAPolicy("voice", max_latency_ms=150.0, max_jitter_ms=30.0, max_loss_percent=10.0)
  )

  # After (0.14.0): an update of a policy that may hold more starts from the read
  found = next(p for p in sdwan.get_sla_policies() if p.name == "voice")
  sdwan.configure_sla_policy(dataclasses.replace(found, max_latency_ms=100.0))
  ```
- **field** `testprotocols.models:UplinkSelectionRule.when_no_path_meets` — on the family that has
  the setting, a list written by `set_uplink_selection` without the field takes a held "drop" or
  "best path" away, and the traffic then uses any path where none meets the policy. Build the write
  from the read, for example `dataclasses.replace(rule, preferred_uplink="wan2")`. Proposal
  `docs/proposals/2026-12-27-sla-policy-thresholds.md` P2; PR #157.
- **behaviour** one key twice in a request — a test that sends one key twice, and expects
  `NotSupportedError` or skips on it, now gets `ValueError` on every family: change
  `pytest.raises(NotSupportedError)` to `pytest.raises(ValueError)` for that case, and do not treat
  it as a family that lacks the feature. The error is raised before any request, so the device is
  as it was. Where the two entries were a mistake, send one. Keep `NotSupportedError` for two
  entries that are two keys of the contract and that the device can hold only as one, such as one
  syslog host on two ports on a family with one entry per host. The keyed lists are named under
  *Breaking for driver authors*. no proposal: the maintainer's decision of 2026-12-27; PR #154.
  ```python
  # Before: a refusal per value
  with pytest.raises(NotSupportedError):
      device.ntp.set_ntp_servers([NtpServer("192.0.2.1"), NtpServer("192.0.2.1", prefer=True)])

  # After (0.14.0): the caller's own error, on every family
  with pytest.raises(ValueError):
      device.ntp.set_ntp_servers([NtpServer("192.0.2.1"), NtpServer("192.0.2.1", prefer=True)])
  ```
- **field** `testprotocols.models:AaaServerConfig.acct_port` — a number no longer says that
  accounting is on: ask `testprotocols.operator_login:OperatorLogin.get_accounting`. no proposal:
  the maintainer's decision of 2026-12-27; PR #154.
- **field** `testprotocols.models:AccessPolicy.max_macs` — a policy written with `max_macs=None`
  or with *max_macs* left at its default, over a port that holds a limit removes the limit, or
  raises `NotSupportedError`; to keep the limit, state it. no proposal: the maintainer's decision of 2026-12-27; PR #154.
- **fields** `testprotocols.models:PortForwardRule.lan_ip`,
  `testprotocols.models:VlanConfig.vlan_id` — handle `None` where you read them. Proposal
  `docs/proposals/2026-12-27-every-rule-shown.md` P2; Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P3; PR #155.
- **protocol members** `testprotocols.appliance_vlans:ApplianceVlans.get_vlan`, `delete_vlan`,
  `set_vlan` — a call or a hand-built record without `vrf` means the default instance only. On three
  families `list_vlans` already listed VLANs of another instance, without saying so: pass `vrf`. A
  clean-up loop becomes `delete_vlan(v.vlan_id, name=v.name if v.vlan_id is None else None,
  vrf=v.vrf)`, and may reach more VLANs. A clean-up that removes without checking first gets a
  `KeyError` from `delete_vlan` where the VLAN is not held, on every family: check with `get_vlan`.
  Proposal `docs/proposals/2026-12-27-lan-and-routing-records.md` P2 and its "Design delta
  (2026-12-27)"; PR #155.
- **protocol members** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_uplink_selection`,
  `set_uplink_selection` — on one family the calls now cover the default instance only; pass `vrf`
  for another. Proposal `docs/proposals/2026-12-27-every-rule-shown.md` P1; PR #155.
- **protocol member** `testprotocols.static_routes:StaticRoutes.list_static_routes` — on three
  appliance families the list now holds the routes of every instance, and on two of them it can
  raise where it did not. Filter on `vrf is None` to compare the whole list; a clean-up should
  remove only the routes it added. Pass `gateway_learned` and `gateway_vrf` along when removing a
  listed route. Read `discard`, not "no `gateway` and no `interface`", for a discard route. On one
  family `gateway` no longer holds `address@table`: read `gateway_vrf`. Proposal
  `docs/proposals/2026-12-27-probes-and-routes-shown.md` P3 to P5; PR #155.
- **protocol members** `testprotocols.nat_rules:NatRules.set_port_forwarding_rules`,
  `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules` — on one family a list built by
  hand now removes held redirects, and marks with their queues, that the read did not return before;
  on two families a rule without `limit_group` leaves a shared shaper. Start from the read. Proposal
  `docs/proposals/2026-12-27-every-rule-shown.md` P2, P6; PR #155.
- **protocol member** `testprotocols.bgp:Bgp.set_bgp_config` — on the families that advertise by
  policy `advertised_networks` may list more, and a shorter list removes those too. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P4; PR #155.
- **behaviour** every rule list on one appliance family — returns, and removes, the rules of every
  policy set of the stack, sets shared with other sites included. Proposal
  `docs/proposals/2026-12-27-every-rule-shown.md` P8; PR #155.
- **behaviour** the instance `None` stands for — on one appliance family with several service VPNs
  the driver's inventory must name the one `None` stands for; without it every member that takes or
  reports a `vrf` raises. Proposal `docs/proposals/2026-12-27-every-rule-shown.md` P1; PR #155.
- **field and protocol members** `testprotocols.models:RedundancyGroup.kind`,
  `testprotocols.gateway_redundancy:GatewayRedundancy.get_group`, `list_groups` — a hand-built group
  needs `kind=`; pass *interface* and *kind* to `get_group`; `list_groups` may return more. An
  anycast gateway that read `RedundancyRole.PRIMARY` now reads `ACTIVE_ACTIVE`: a test that compares
  its role, or writes such a group, uses that value. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P1; PR #155.
- **protocol member** `testprotocols.reachability_probe:ReachabilityProbe.list_probes` — returns
  keys: read the settings with `get_probe`, and remove only the names the test wrote, since the list
  holds the operator's probes too. Proposal `docs/proposals/2026-12-27-probes-and-routes-shown.md`
  P1; PR #155.
- **protocol members and field** `testprotocols.aaa_client:AaaClient.list_servers`,
  `testprotocols.models:AaaServerConfig.name` — the list has more entries, and `name` can be `None`:
  code that uses it as text handles that, and selects such a server by `server_id=`. A call with a name
  that one held server carries does not change. A removed server that had no name, or was held in an
  entry or a group, cannot be put back with `add_server`. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P1; PR #155.
- **protocol members** `testprotocols.ntp_config:NtpConfig.set_ntp_servers`, `get_ntp_servers` — the
  write also removes the servers of other routing instances that the list leaves out: read the list
  first and write back what it gave. On four families `NtpServer("192.0.2.20")` could name a server of
  another instance; it now means the default one. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P2; PR #155.
- **field and protocol member** `testprotocols.models:LinkAggregationGroup.mode`,
  `testprotocols.link_aggregation:LinkAggregation.list_groups` — the list has more entries, and `mode`
  can be `None`, for a group without a port on a family whose ports hold the mode; a test that expects
  `LACP` for an empty group there changes. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P3; PR #155.
- **protocol members** `testprotocols.syslog_config:SyslogConfig.set_syslog_servers`,
  `get_syslog_servers` — the write also removes the destinations of other segments and those that were
  hidden because no role selects a message for them, and the other messages of a destination the list
  names without *other_messages*: read the list first and write back what it gave. On the family with
  service VPNs `SyslogServer("192.0.2.30")` without *vrf* now means the service VPN, and `vrf="0"` the
  transport VPN; with several service VPNs the inventory names one, or the read raises. A test that
  takes a non-empty list as "logs are sent" looks for `SyslogRole.NONE`, and a role received in part is
  no longer listed. Proposal `docs/proposals/2026-12-27-servers-channels-bindings.md` P4, P5; PR #155.
- **enum member and protocol member** `testprotocols.models:BindingSource.UNKNOWN`,
  `testprotocols.first_hop_security:FirstHopSecurity.get_dhcp_bindings` — a test that expects
  `DYNAMIC_SNOOPING` may read `UNKNOWN` on a family that gives no source. Proposal
  `docs/proposals/2026-12-27-servers-channels-bindings.md` P6; PR #155.
- **protocol member** `testprotocols.traffic_shaping:TrafficShaping.set_shaping_rules` — a rule
  built without `limit_burst` asks for the device's own burst, so one the read reports is removed;
  until now some drivers kept it at a changed limit, and no read showed it. Start from the read to
  keep it: `dataclasses.replace(rule, bandwidth_limit_kbps=20_000)` keeps the burst. A rule read and
  one built by hand are unequal (`==`) where the read gives a burst: compare the fields you test.
  Proposal `docs/proposals/2026-12-27-burst-size.md` P1; PR #156.
- **protocol members** `testprotocols.traffic_shaping:TrafficShaping.set_uplink_bandwidth`,
  `get_uplink_bandwidth` — `set_uplink_bandwidth(uplink, down, up)` removes a held burst, also
  with unchanged rates. Pass the bursts that were read; the deprecated `get_uplink_bandwidth` gives
  the rates only, so take them from `get_uplink_limits`. Proposal
  `docs/proposals/2026-12-27-burst-size.md` P2; PR #156.
  ```python
  # Before: a held burst was kept or lost, by family, and no read showed it
  down, up = device.traffic_shaping.get_uplink_bandwidth()["wan1"]
  device.traffic_shaping.set_uplink_bandwidth("wan1", down, up)

  # After (0.14.0): the found limit, its bursts included
  held = device.traffic_shaping.get_uplink_limits()["wan1"]
  device.traffic_shaping.set_uplink_bandwidth(
      "wan1",
      held.down_kbps,
      held.up_kbps,
      down_burst=held.down_burst,
      up_burst=held.up_burst,
  )
  ```
- **field** `testprotocols.models:BgpPeerStatus.remote_as` — handle `None`: a configured neighbour
  the device's report leaves out has no number. No `testoperations` operation reads the field.
  Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P6; PR #162.
- **fields** `testprotocols.models:MemoryUtilization.shared_bytes`, `cache_bytes`, `available_bytes`
  — check each figure you use: one that is given no longer says that the other two are. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P10; PR #162.
- **type aliases** `testprotocols.operator_login:LoginSource`,
  `testprotocols.operator_login:AccountingServer` — an order that was read can hold a `ServerById`,
  and a login or authorization order a `DevicePassword` and two more `LocalAccounts` members; so can
  the lists of `testprotocols.aaa_client:AaaClient.get_server_order` and
  `OperatorLogin.get_accounting` hold a `ServerById`. Code that matches on every kind of entry
  handles them. On a family where a refusal goes on to the next entry (`get_login_after_refusal`
  gives `NEXT_ENTRY`; two reviewed families), write `LocalAccounts.ALSO_AFTER_REFUSAL` for local
  accounts behind a server: `LOCAL_ACCOUNTS` is refused per value there. `ALSO_AFTER_REFUSAL` and
  `PRIVILEGED` stand in a login order only, `LOCAL_LOGINS_ONLY` in a command-authorization order
  only. The parameters of `set_server_order` and `set_accounting` are lists of the wider type, so a
  type checker refuses a variable declared `list[str]`: declare it with the new type, or pass
  `list(names)`. Proposal
  `docs/proposals/2027-01-01-router-state-as-found.md` P2, P3; PR #162.
- **field** `testprotocols.models:SnmpCommunity.sources_cover` — a read of a community with sources
  states which requests they cover, so it no longer equals a record built without the field, and
  `view` is stated too. Migration: compare the fields a test is about, or compare with
  `dataclasses.replace(found, sources_cover=None)`. Writing a record without `sources_cover` is as
  before; one without `view` takes a held view away, so write back the record that was read.
  Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P1; PR #162.
- **parameter** `testprotocols.pcap_capture:PcapCapture.start_capture(duration_s)` — on a family
  whose capture always ends by itself (one reviewed family), a call without *duration_s* is refused
  per value: pass one. Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P9; PR #162.
- **fields** `testprotocols.models:RoutedInterface.vrf`, `description`,
  `testprotocols.models:BgpNeighbor.password`, `description`,
  `testprotocols.models:BgpPeerGroup.password`, `description`,
  `testprotocols.models:NtpServer.source`, `source_interface`,
  `testprotocols.models:SyslogServer.source`, `source_interface`, `facility` — a record built by
  hand for an object that holds one of these values takes the value away where it leaves the field
  out. An interface leaves its routing instance, or the write is refused where the family cannot
  move it; a neighbour loses its password; a time server loses its source; a log destination loses
  its source and facility. A record without *description* for a routed port or an aggregate also
  clears the text
  `SwitchPort.description` or `LinkAggregationGroup.name` reports, by which some drivers still find
  the group. Migration: start from the record the read gives (`dataclasses.replace`), or state the
  value. Proposal `docs/proposals/2027-01-02-router-settings.md` P1, P2, P3, P4; PR #164.
- **field** `testprotocols.models:BgpNeighbor.password` — on a family that can only replace its
  whole neighbour table, a change is refused while the password of a neighbour that stays reads
  `UNREADABLE`. Migration: state that password. Proposal
  `docs/proposals/2027-01-02-router-settings.md` P2; PR #164.
- **protocol member** `testprotocols.bgp:Bgp.get_bgp_config` — raises over a neighbour that states
  "no password" below a group with one, or holds a password switched off; it read before. Migration:
  remove that statement, or the neighbour. Proposal `docs/proposals/2027-01-02-router-settings.md`
  P2; PR #164.
- **protocol member** `testprotocols.syslog_config:SyslogConfig.get_syslog_servers` — raises where a
  destination holds a facility word whose number the family's documentation does not settle; it read
  before. Migration: give that destination a facility with a documented number. Proposal
  `docs/proposals/2027-01-02-router-settings.md` P4; PR #164.
- **fields** `testprotocols.models:VpnHub.name`, `testprotocols.models:VpnPeerStatus.name` — on a
  family whose hub entry holds the tunnel address, both are the address or host name the hub is
  reached at, where a driver gave the test bed's name before, and a new hub needs *tunnel_address*.
  A hub given without it asks for an entry that holds none. Migration: give both addresses, or start
  from the read; `reset_tunnel` takes the same *name*. Proposal
  `docs/proposals/2027-01-02-router-settings.md` P5; PR #164.
- **models** `testprotocols.models:RoutedInterface`, `BgpNeighbor`, `BgpPeerGroup`, `NtpServer`,
  `SyslogServer`, `VpnHub`, `VpnPeerStatus`, `AaaServerConfig` — a record that is compared with one
  built by hand can differ by the new fields. Migration: compare the fields a test is about, or
  state the new ones. Proposal `docs/proposals/2027-01-02-router-settings.md` P1, P2, P3, P4, P5,
  P6; PR #164.

### testoperations

#### Added

- **function** `testoperations.wan_connection:restore_request` — `restore_request(held, *,
  pppoe_password=None) -> WanConnectionConfig`: the request that writes a read `HeldWanConnection`
  back: each result mode to the request mode of its name, `UNKNOWN` to `AS_HELD`, a part
  `NOT_REPORTED` to `WanKeep.AS_HELD`, a `STATIC` IPv6 part with no address to `AS_HELD`. A
  password the read gave is written back as read; one it did not give is the caller's to pass
  (`ValueError` where it is missing). Migration: none. Proposal
  `docs/proposals/2026-12-15-wan-mode-split.md` P1, P2, P3, P6; PR #142.
- **functions** `testoperations.pairs:switch_acl_rule_src_ports`, `switch_acl_rule_dst_ports`,
  `flow_match_src_ports`, `flow_match_dst_ports`, `port_forward_rule_public_ports`,
  `port_forward_rule_local_ports`, `shaping_rule_match`, `l7_rule_match`, `parse_traffic_match` and
  `parse_acl_binding` — the readers of the managed-appliance text/typed pairs, by the module's read
  rule (the released default `"any"` for the switch-ACL and flow ports; `ValueError` naming the
  record and field for the required forward ports and match pairs), and the parsers of the released
  match pair and `SwitchAcl` binding text. `shaping_rule_match` and `l7_rule_match` return `None`
  where every condition of the rule is a word of `unreported_matches`, and only there. Each goes in
  the release that removes its text fields. Migration: none. design
  `docs/architecture/managed-router-protocol-design.md` M87; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P8; PRs #66, #145.
- **field** `testoperations.homing:HomeDetails.peers` — `tuple[VpnPeerStatus, ...] = ()`,
  after `peer_states`: every record `get_vpn_peers` returned, in the order read, unchanged
  (`verify_home` fills it; a `HomeDetails` built with the released three fields reads `()`).
  Migration: a reader of `peer_states` moves to `peers` (see *Deprecated*).
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P6; PR #122.
- **operation and record** `testoperations.sdwan:carrying_uplinks`, `CarryingUplinks` —
  `carrying_uplinks(uplinks: WanUplinks) -> CarryingUplinks`: one `get_uplinks()` read
  partitioned by `UplinkStatus.carrying_traffic` into `carrying`, `not_carrying` and
  `role_unknown` (`carrying_traffic` `None`, never counted as carrying or not carrying), each a
  `tuple[str, ...]` in the read's order; frozen; the operation asserts nothing. It replaces
  `Router.get_active_wan_interface`. Migration: none.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P6; PR #122.
- **parameters** `testoperations.sdwan:measure_failover_convergence(uplinks, deadline_ms)` —
  the new form, keyword-only and without `router`:
  `measure_failover_convergence(netem_controller, *, impaired_wan, uplinks, deadline_ms,
  timeout_ms=3000)`, declared by an overload beside the released form's; `router` and
  `impaired_wan` default to `None` in the implementation, and the call is checked at run time
  to be one of the two forms (`ValueError` otherwise, before the injection). It waits until
  `impaired_wan` is in `not_carrying` and another uplink is in `carrying`, an uplink in
  `role_unknown` never ending the wait, and raises `TimeoutError` naming `impaired_wan`,
  `deadline_ms` and the last `CarryingUplinks` read when the deadline passes first; nothing is
  left to undo on any exit. Migration: none.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P6; PR #122.
- **operation** `testoperations.pairs:l3_rule_traffic_logging` —
  `l3_rule_traffic_logging(rule: L3Rule) -> TrafficLogging | None`: `traffic_logging` when
  filled; else `TrafficLogging.OFF` where `syslog_enabled` is `False`; else `None`, "the record
  states only that the rule logs", never read as `ALL`. Removed with `L3Rule.syslog_enabled`.
  Migration: none.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **parameters** `testoperations.segmentation:build_deny_rule(traffic_logging, action)`,
  `find_matching_deny(action)` — keyword-only; `action: RuleAction` takes `DENY` or `REJECT`
  (`ALLOW` raises `ValueError`), omitted it is `DENY` and the call warns (a private sentinel of
  `testoperations`); `find_matching_deny` returns the rule whose action equals it.
  `traffic_logging: TrafficLogging | None = None`: the logging of the rule; `build_deny_rule`
  fills both forms (`syslog_enabled` is `traffic_logging is not OFF`); `syslog_enabled` and
  `traffic_logging` both given raise `ValueError`. After the period `traffic_logging` and
  `action` are required. Migration: none.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **field and parameters** `testoperations.segmentation:SpokeCandidate.model` (read-only during
  the period), the constructor keyword `model`, and `select_roles(source_model=)` — `model` is
  the spoke's appliance model: during the period a read-only property returning the released
  field `mx_model`. The constructor takes `model` or the released keyword `mx_model`, exactly
  one (`ValueError` otherwise); `select_roles` takes `source_model`, in the released
  parameter's position, or the released keyword `source_mx_model`, exactly one (`ValueError`
  otherwise). A positional call is unchanged. Migration: pass `model=` and `source_model=` by
  keyword, and read `.model`.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P14; PR #122.
- **functions** `testoperations.pairs:l3_rule_src_cidrs`, `l3_rule_dst_cidrs` — the readers of the
  `L3Rule` address pairs: the tuple when filled, else the text split at its commas (`"any"` and
  `None` are any address, the empty tuple). Each goes in the release that removes its text field.
  Migration: none. Proposal `docs/proposals/2026-12-25-filter-and-nat-rules.md` P7; PR #145.
- **parameter** `testoperations.segmentation:find_matching_deny(dst_port)` — keyword-only,
  `dst_port: int | None = None`: the destination port whose block is asked for. A rule that blocks
  that port, or every port, is a match; `None` asks for a block of every port. It requires
  *protocol* `TCP` or `UDP` and a port number from 1 to 65535 (`ValueError` otherwise).
  Migration: none. no proposal; PR #152.
- **parameter** `testoperations.pcap_capture:tcpdump(duration_s)` — keyword-only, `int | None =
  None`: the time after which the device ends the capture by itself, passed on to
  `PcapCapture.start_capture`. Without it a driver that does not take the argument yet works as
  before. Migration: none. Proposal `docs/proposals/2027-01-01-router-state-as-found.md` P9; PR
  #162.

#### Changed

- **operation** `testoperations.segmentation:find_matching_deny` — a rule whose `enabled` is
  `False` is not a match: it is held and matches nothing. The signature stays. The result stays
  where the read left such a rule out before; on a family whose read reported it as in use, the
  rule is no longer a match (see the *Consumer action* entry on released reads). Migration: none.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P11; PR #132.
- **operation** `testoperations.device_management:wait_for_reboot_completion` — its parameter
  accepts any `testprotocols.device_health:DeviceHealth`, so a host's `DeviceManagement` and a
  gateway's `health` alike; the parameter name and the behaviour are unchanged. no proposal; design `docs/architecture/cpe-gateway-protocol-design.md` M38;
  PR #101.
- **operations** `testoperations.pcap_capture:tcpdump` and `read_tcpdump` — call
  `start_capture` / `stop_capture` / `read_capture` when the driver has them and the released
  names otherwise; new keyword-only `capture_filter` (`tcpdump`) and `display_filter`, `fields`
  (`read_tcpdump`). A call passing `filters` or `opts` warns at the caller and goes through the
  released name. A test fake built without a spec has every attribute, so these operations call
  the new names on it; a consumer test asserting the released calls builds its fake with
  `spec=`. Migration: pass the typed options.
  An old-name driver still receives the released call, in the protocol's signature as
  0.13.0 fixed it; a display filter (`read_tcpdump`'s `display_filter` and the
  capture-analysis operations' own filters) reaches it single-quoted as `-Y '<filter>'`, each
  `'` written `'\''`, where 0.13.0 sent `-Y "<filter>"`: the shell the released helpers
  send the line to reads the filter back unchanged, with no `$`, backtick or `!` expansion.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M37, M93; PR #66.
- **module** `testoperations.pairs` — its docstring states, per record, which released port
  text means an unrestricted side (the typed `()`): `"any"` in `FirewallRule.dst_port` and the
  `L3Rule`, `SwitchAclRule` and `FlowMatch` ports, `""` or `"any"` in the `NatRule` ports, and
  that a writer renders an unrestricted side as `any`, or in the plane's own spelling where the
  plane spells it otherwise. Text only; no reader changes. Text the proposal
  `docs/proposals/2026-12-02-harmonisation.md` assigns to its `feat:` PR ("Driver-facing rules
  and text"), no proposal item id; PR #112.
- **operation** `testoperations.homing:verify_home` — the verdict is stated over the overlay's
  site peers: `peers_reachable` is at least one site record, and every record that may be a
  site reads reachable (at least one record of kind `VpnPeerKind.SITE`, and every record of
  kind `SITE` or `UNKNOWN` reads `VpnPeerState.REACHABLE`); a `GATEWAY` record takes no part,
  and an `UNKNOWN`-kind record never makes the verdict `True` and counts against it where it
  does not read reachable. On a family whose driver reported tunnels to endpoints outside the
  overlay among its peers, those tunnels no longer decide `peers_reachable`; no overlay still
  reads `False`. `details.peer_states` holds the `SITE` records only: for each site name, the
  state its records share, leaving out a name whose records differ, where it kept the state of
  the name's last record; it never maps such a name to `VpnPeerState.UNKNOWN`. A record that
  reads `VpnPeerState.UNKNOWN` counts as no state: it never counts as reachable and never as
  unreachable, and makes `peers_reachable` `False`. `details.peers` keeps every record as read,
  the kind included, and the released `details` dict follows `peer_states`, its keys
  unchanged. The docstring states the operation's three checks and reads "Appliance-side"
  where it named a product.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P6;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P1; PR #122.
- **docstrings** `testoperations.homing:set_subnet_advertised`, with the module docstring and
  the helper behind `home_client` — they rest on "Read and write reach"
  (`docs/archetypes/README.md`) where they rested on a configuration "replaced whole (the
  `SiteToSiteVpn` contract)": `set_vpn_config` writes the fields `get_vpn_config` reports,
  and a request lists every subnet the read reports and states each one's advertisement; the
  write never creates or removes a subnet. `home_client` says
  that re-homing to the same target updates the VLAN in place (`ApplianceVlans.set_vlan`),
  where it said "replaces the VLAN". UM-P7's change is text only; the behaviour addendum P3
  changes is under the entries below.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P7;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P3; PR #122.
- **operation** `testoperations.homing:home_client`, `realize` — on an appliance that is not
  the target the advertisement is withdrawn before the VLAN is deleted, and withdrawal keeps
  the subnet's entry with `advertise=False`. Migration: none.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P3; PR #122.
- **operation** `testoperations.homing:set_subnet_advertised` — advertising a subnet the read
  does not report raises the driver's `NotSupportedError`, where the entry was appended.
  Migration: define the subnet first.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P3; PR #122.
- **docstring** `testoperations.homing:set_subnet_advertised` — tells the caller to pass a
  subnet, and a VLAN's subnet, in the standard spelling the reads report ("Reads back"): the
  operations compare subnets as strings, so another spelling matches no reported entry
  (advertising it passes a second entry for the driver to refuse, withdrawing it writes
  nothing, and `verify_home` reads it as neither defined nor advertised). The behaviour is
  unchanged. Migration: pass subnets in the standard spelling.
  no proposal; PR #122.
- **operation** `testoperations.sdwan:measure_failover_convergence` — without `uplinks=` it
  raises the `NotSupportedError` of `Router.get_active_wan_interface` where several uplinks
  carry traffic or the family publishes no role, where it took the driver's pick; with
  `uplinks=` and `deadline_ms=` it waits on the reported role and raises `TimeoutError` at the
  deadline; on the released form a `None` read ends the wait, so that form measures to the
  first read in which `impaired_wan` is not the one carrying uplink. Migration: pass
  `impaired_wan=`, `uplinks=` and `deadline_ms=` by keyword and drop `router`.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P6; PR #122.
- **operation** `testoperations.segmentation:SpokeCandidate` — `dataclasses.replace(c, model=...)`
  raises `ValueError` during the period. Migration: replace through `mx_model` until the removal.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P14; PR #122.
- **operation** `testoperations.homing:set_subnet_advertised` — reads
  `get_vpn_config(form="current")` and the legacy form where a driver refuses it; reads `None` (no overlay participation) as "no
  local subnet": a withdrawal writes nothing, an advertisement is refused (`NotSupportedError`,
  naming the absent participation); rebuilds the record with `dataclasses.replace`, so
  `enabled` and the hubs' `default_route_enabled` pass through (a converged state still performs
  no write). Not breaking.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4; PR #132.
- **operation** `testoperations.homing:verify_home` — reads `get_vpn_config(form="current")`
  and the legacy form where a driver refuses it; a device with no overlay participation
  (`None`) advertises no subnet, so `subnet_advertised` is `False`. Not breaking.
  Proposal `docs/proposals/2026-12-18-own-state-per-object.md` P4; PR #132.
- **function** `testoperations.segmentation:find_matching_deny` — skips a rule whose
  *unreported_matches* is not empty: it blocks part of the traffic only, so it does not confirm the
  block. A later rule that blocks the whole match is still found. A rule with several addresses on a
  side matches where the asked source and destination are each among them, compared by value, in
  either form of the record. Migration: none; a test that confirmed a block by such a rule finds no
  match. See the fields `unreported_matches` under `### testprotocols`, *Added*. Proposal
  `docs/proposals/2026-12-24-driver-rules.md` P4; Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P7; PRs #141, #145.
- **function** `testoperations.segmentation:build_deny_rule` — fills both address forms of the rule,
  the texts and the tuples. Migration: none; a test that compares whole records compares `src_cidrs`
  and `dst_cidrs` too. Proposal `docs/proposals/2026-12-25-filter-and-nat-rules.md` P7; PR #145.
- **operations** `testoperations.homing:home_client`, `realize`, `verify_home` — a VLAN of another
  routing instance (`VlanConfig.vrf`) is refused (`NotSupportedError`), by `realize` before its
  first write, since `VpnSubnet` names no instance; a LAN network without a VLAN id is selected by
  its name. A call with a released record is unchanged. Migration: none. Proposal
  `docs/proposals/2026-12-27-lan-and-routing-records.md` P2, P3; PR #155.
- **docstrings** `testoperations.homing:HomeDetails` — the records of one site name that differ can
  be those of two hubs that carry the name (`VpnHub.tunnel_address`); the deprecated `peer_states`
  leaves the name out then, as before. Text only. Proposal
  `docs/proposals/2027-01-02-router-settings.md` P5; PR #164.

#### Deprecated

- **parameter** `testoperations.pcap_capture:tcpdump(filters)` as a BPF `str` — deprecated.
  Replacement: `capture_filter` (`CaptureFilter`); at removal `filters` goes. Earliest removal:
  the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M93;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **parameter** `testoperations.pcap_capture:read_tcpdump(opts)` as decoder arguments —
  deprecated. Replacement: `display_filter`, `fields`; at removal `opts` goes. Earliest removal:
  the first release 6 months after the release that deprecates it.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` M93;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #66.
- **field** `testoperations.homing:HomeDetails.peer_states` — deprecated. Replacement: `peers`
  (every record `get_vpn_peers` returned, as read); at removal `peer_states` goes. During the
  period the mapping holds the `VpnPeerKind.SITE` records only: for each site name, the state
  its records share; a name whose records differ is left out of the mapping. Reading the field
  never warns. Earliest removal: the first release 6 months after the release that deprecates
  it.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P6;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P1;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testoperations.sdwan:measure_failover_convergence(router)` — deprecated.
  Replacement: pass `impaired_wan=`, `uplinks=` and `deadline_ms=` by keyword and drop
  `router`; that call is unchanged at the removal of `Router.get_active_wan_interface`, when
  the released form goes. A call in the released form warns (`DeprecationWarning`, at the
  caller's line), as the released `tcpdump(filters)` does; the new-form call never warns. No
  type-checker marker. Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P6;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testoperations.segmentation:build_deny_rule(syslog_enabled)`, and the call with
  neither logging keyword — deprecated; the default is now `None` (released `True`): given, it
  warns and gives `TrafficLogging.ALL` for `True` and `OFF` for `False`; with neither keyword the
  rule logs `ALL`, as the released default built, and the call warns. Replacement:
  `traffic_logging`; at removal `traffic_logging` becomes required. A call in the released form
  warns (`DeprecationWarning`, at the caller's line: "build_deny_rule(syslog_enabled) is
  deprecated; pass traffic_logging", "build_deny_rule() without traffic_logging is deprecated;
  pass traffic_logging"). Earliest removal: the first release 6 months after the release that
  deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testoperations.segmentation:build_deny_rule`, `find_matching_deny` called
  without `action` — deprecated. Replacement: `action` passed; required at removal. The call
  without it builds and finds the released `DENY` rule and warns (`DeprecationWarning`, at the
  caller's line: "build_deny_rule() without action is deprecated; pass action",
  "find_matching_deny() without action is deprecated; pass action"). Earliest removal: the
  first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **field** `testoperations.segmentation:SpokeCandidate.mx_model` — deprecated. Replacement:
  `model`, the same position; at removal `model` is the field and `mx_model` goes. Earliest
  removal: the first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P14;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.
- **parameter** `testoperations.segmentation:select_roles(source_mx_model=)` as a keyword —
  deprecated. Replacement: `source_model`, the same position; at removal the keyword goes. A
  call that passes it warns (`DeprecationWarning`, at the caller's line:
  "select_roles(source_mx_model) is deprecated; pass source_model"). Earliest removal: the
  first release 6 months after the release that deprecates it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P14;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #122.

#### Fixed

- **docstrings** `testoperations.segmentation:find_matching_deny` — "effective-policy read-back"
  now reads "a read of the effective policy": the operation inspects a policy the test read, and
  the archetypes README's "Write outcome" rule (PR #89) reserves "read-back" for what a driver
  does not do. Text only; no proposal (wording, not a contract change); PR #93.
- **operations** `testoperations.path_placement:count_signature_on_path`,
  `locate_streams_by_size`, `await_stream_on_path` and
  `testoperations.marking_observation:observe_flow_dscp` — the shared capture window they
  run left a capture running on two exits: a start that raised after earlier starts had
  succeeded stopped none of them, and a stop that raised skipped the stops after it. Every
  started capture is now stopped on every exit and every stop is attempted, after a stop
  that raised `KeyboardInterrupt` too. One error is raised after the stops, every other
  error added to it as a note: the first in order (the failed start or the interrupted
  wait, then the stops), except that an interrupt outranks an ordinary error and, when it
  outranks a failed start, is raised from it (its cause, not also a note). On a device
  that runs one capture at a time, a leaked capture made the next start fail. No change to
  a signature.
  no proposal; design `docs/architecture/managed-router-protocol-design.md` §6 Method grain,
  M94; PR #66.
- **docstrings** `testoperations.segmentation` (module, `SpokeCandidate`, `select_roles` and its
  error message) and `testoperations.homing:verify_home` — neutral words in place of a vendor's
  product and overlay names. Text only.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P14; PR #122.
- **function** `testoperations.segmentation:find_matching_deny` — it ignored the ports of a rule,
  so a rule that blocks TCP port 22 alone was found as the block of all TCP traffic. Without
  `dst_port` only a rule that blocks every port is a match now, and a rule limited by its source
  port never is. A later rule that blocks every port is still found. The ports are read in either
  form of the record; a malformed port text on a rule that matches otherwise raises `ValueError`.
  no proposal; PR #152.

#### Consumer action

- **field** `testoperations.homing:HomeDetails.peer_states` — a reader moves to `peers`, and a
  test selects a peer's records by the complete key `(kind, name, uplink, remote_device,
  remote_transport, tunnel_address)`; a test that read `peer_states[name]` for a peer with several
  records found the state of whichever record came last, and now finds the name absent where its
  records differ, and absent where only `GATEWAY` or `UNKNOWN` records carry it; a test
  comparing whole `HomeDetails` / `HomeVerification` records adds `peers`.
  Proposal `docs/proposals/2026-12-05-unambiguous-members.md` P6;
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P1; PR #122.
- **operation** `testoperations.homing:verify_home` — a caller that meant every tunnel,
  gateways included, reads `details.peers` and judges the records itself; `peers_reachable`
  judges the site peers, and a record whose kind the driver cannot tell counts against it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P1; PR #122.
- **operation** `testoperations.homing:set_subnet_advertised` — a caller that advertised a
  subnet not yet local defines it first (the member that owns the local network), then
  advertises it.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P3; PR #122.
- **operation** `testoperations.sdwan:measure_failover_convergence` — a test calls
  `measure_failover_convergence(netem, impaired_wan=..., uplinks=..., deadline_ms=...)` by
  keyword, without `router`; that call is unchanged at the removal. With several uplinks
  carrying, the released call now raises and the test moves to the role read; on a family that
  publishes no role neither form measures a switch (the role read lists every uplink in
  `role_unknown`, so the wait reaches its deadline). A consumer that runs with warnings as
  errors migrates the released call before it upgrades, or filters its `DeprecationWarning`
  for the period (`filterwarnings`); the new-form call never warns.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P6; PR #122.
- **operations** `testoperations.segmentation:build_deny_rule(syslog_enabled)`,
  `find_matching_deny` — a caller of `build_deny_rule` passes `traffic_logging=` in place of
  `syslog_enabled=` (the keyword's default is now `None`, released `True`; a call that omits
  both still logs `ALL`); a caller of `build_deny_rule` or `find_matching_deny` passes `action=`,
  `RuleAction.REJECT` for a rule set to answer the sender. A call in the released form warns; a
  consumer that runs with warnings as errors migrates it before it upgrades, or filters its
  `DeprecationWarning` for the period. A reader of `L3Rule.syslog_enabled` reads
  `testoperations.pairs.l3_rule_traffic_logging` and treats its `None` as "logs, level not
  stated". During the period a rule from `build_deny_rule` carries `traffic_logging`, so it does
  not compare equal to a rule read from a driver that has not yet filled the field: a test
  confirms the rule with `find_matching_deny`, not with `==` or `in`.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P11; PR #122.
- **function** `testoperations.segmentation:find_matching_deny` — a test that confirmed a block by
  a rule for some ports passed wrongly and now finds no match (`None`). A test that means one port
  passes `dst_port=`; a test that means all traffic of the protocol needs a rule that blocks every
  port. A rule limited by its source port is not found, with or without `dst_port`.
  no proposal; PR #152, PR #154.
- **operations** `testoperations.segmentation:SpokeCandidate`, `select_roles` — a keyword
  caller passes `model=` and `source_model=`, and a reader reads `.model`; a consumer that runs
  with warnings as errors migrates its `select_roles` calls before it upgrades, or filters the
  `DeprecationWarning` for the period; a consumer that reads `asdict` keys or calls
  `dataclasses.replace` with the released field moves to `model` at the removal.
  Proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P14; PR #122.
- **functions** `testoperations.pairs:shaping_rule_match`, `l7_rule_match` — return `TrafficMatch |
  None`; `None` is a rule whose every condition is a word of `unreported_matches`. No released
  version carries the earlier shape, so a consumer of a released version has nothing to do. Proposal
  `docs/proposals/2026-12-25-filter-and-nat-rules.md` P8; PR #145. *Temporary row: the release PR
  removes it.*

## [0.13.0] — 2026-10-15

### testprotocols

#### Breaking for driver authors

- **protocol members** `testprotocols.snmp_client:SnmpClient.snmp_get(host, oid, community, *,
  timeout_s=10, retries=3, command_timeout=30) -> str`, `snmp_walk(...)` (same parameters,
  `timeout_s=100`; an empty `oid` walks from the root), `snmp_set(host, oid, community, value,
  value_type: SnmpValueType, *, timeout_s=10, retries=3, command_timeout=30) -> str`, `snmp_bulk_get(host, oid,
  community, *, non_repeaters=0, max_repetitions=10, timeout_s=100, retries=3,
  command_timeout=30) -> str`, and `testprotocols.ntp_client:NtpClient.set_date_time(value:
  datetime) -> bool` — new mandatory members. Migration: implement them (the first runs
  `snmpget -v 2c -On -c <community> -t <timeout_s> -r <retries> <host> <oid>`, the others the
  matching `snmpwalk`, `snmpset` and `snmpbulkget` command; the NTP member formats `value` for
  the device's `date`); keep `set_date` and `execute_snmp_command` until their removal.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P9;
  design `docs/architecture/precise-types-design.md` (Tool option strings); PR #73.
- **parameters** `testprotocols.http_client:HttpClient.curl(..., *, no_proxy: bool = False,
  insecure: bool = False, follow_redirects: bool = False)`, `HttpClient.http_get(..., *,
  no_proxy: bool = False, insecure: bool = False, follow_redirects: bool = False)` and
  `testprotocols.nmap_scanner:NmapScanner.nmap(..., *, fast: bool = False)` — new keyword-only
  parameters with defaults on released members; they replace the deprecated free option
  strings (`options`, `opts`). Every released call still type-checks. Cost: a released
  implementer's declaration without them no longer conforms statically on upgrade, and a
  caller that passes one of them to such a driver fails with `TypeError`; there is no
  deprecation period for the declaration. Migration: add the keyword-only parameters to the
  implementation's signature (with the protocol's defaults); a declaration without them is
  reported by the checkers. The driver builds the tool's arguments from them; passing both the
  old string and a typed parameter raises `ValueError`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md` (Tool option strings); PR #73.
- **protocol members** `testprotocols.packet_filter:PacketFilter.get_rule_counter_values(chain: Chain, name) -> RuleCounters`
  and `testprotocols.nat:Nat.get_nat_rule_counter_values(name) -> RuleCounters`
  (so also `Firewall`, which inherits `PacketFilter`) — new mandatory members,
  taking the parameters of the old counter members, except that `chain` is the bare `Chain`
  (a new member has no released text form to keep). Migration: implement them
  (a driver without per-rule counters adds a one-line stub raising `NotSupportedError`) and
  keep `get_rule_counters` / `get_nat_rule_counters`, with their released
  `NotImplementedError` text, until their removal.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2 (Design delta 2026-10-05);
  design `docs/architecture/precise-types-design.md` (firewall and NAT ports and counters); PR #73.
- **protocol member** `testprotocols.router:Router.read_telemetry() -> Telemetry` —
  new mandatory member. Migration: implement it, and keep `get_telemetry`, which keeps its
  released `dict[str, Any]` return and returns the reported fields of the new member.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md` (telemetry and policy); PR #73.
- **protocol member** `testprotocols.wifi_client:WifiClient.supported_channels(band: WifiBand) -> list[int]` —
  new mandatory member, replacing `iwlist_supported_channels` (which returned the
  channel numbers as text). Migration: implement it;
  `iwlist_supported_channels` returns the same channels as text until its removal.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md` (Wi-Fi vocabularies); PR #73.
- **protocol member** `testprotocols.sip_server:SipServer.read_rtp_relay_stats() -> RtpStats` —
  new mandatory member, replacing `get_rtpengine_stats` (which returns a dict). Migration:
  implement it, and keep `get_rtpengine_stats`, returning the record's fields as the released
  dict. Proposal `docs/proposals/2026-10-05-precise-types.md` P7 (Design delta 2026-10-05);
  design `docs/architecture/precise-types-design.md` (Voice vocabularies); PR #73;
  *proposed as* `testprotocols.sip_server:SipServer.read_rtpengine_stats`.
- **protocol members** `testprotocols.sip_server:SipServer.read_mwi_status(user) -> MwiStatus` and
  `read_offline_messages(user) -> list[OfflineMessage]` —
  new mandatory members, replacing `get_mwi_status` and
  `get_offline_messages` (which return dicts). Migration: implement them, and keep each old name,
  returning the record's fields as the released dict (one dict per offline message).
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md` (Voice vocabularies); PR #73.
- **protocol member** `testprotocols.wifi_radio:WifiRadio.get_modes(band: WifiBand) ->
  frozenset[WifiPhyMode]` — new mandatory member, replacing `get_mode`: a radio operates a set of
  802.11 PHY modes at once (TR-181 `Device.WiFi.Radio.{i}.OperatingStandards` is a list), which
  one `str` cannot report. Migration: implement it; keep `get_mode`, returning the released
  `str`, until its removal.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6 (Design delta 2026-10-05);
  design `docs/architecture/precise-types-design.md` (Wi-Fi
  vocabularies); PR #73.
- **protocol member** `testprotocols.ip_interface:IpInterface.is_link_admin_up(interface) -> bool`
  — new mandatory member: True when the interface is administratively up (the state
  `set_link_state` sets), whether or not a carrier is present. Migration: implement it
  (a Linux host reads the `UP` flag of `ip link show`).
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md` (Host-tool and service vocabularies); PR #73.
- **protocol members** `testprotocols.content_filtering:ContentFiltering.read_url_rules() -> UrlRules`,
  `testprotocols.device_management:DeviceManagement.read_memory_utilization() -> MemoryUtilization`,
  `read_running_processes() -> list[ProcessInfo]` and
  `read_log_entries() -> list[EventLogEntry]`,
  `testprotocols.dns_client:DnsClient.resolve(domain_name, record_type: DnsRecordType | str) -> list[DnsRecord]`,
  `testprotocols.iperf_client:IperfClient.start_sender_session(host, traffic_port, *, ..., window_bytes) -> IperfProcess`,
  `testprotocols.iperf_server:IperfServer.start_receiver_session(traffic_port, *, ...) -> IperfProcess`,
  `testprotocols.ip_routing:IpRouting.ping_stats(ping_ip, ping_count, ping_interface, timeout) -> PingResult`,
  `testprotocols.nmap_scanner:NmapScanner.scan_ports(target, ip_version: IpFamily, *, ports, protocol, max_retries,
  min_rate, timeout, fast) -> NmapResult` (not `scan`, which `testprotocols.wifi_rf:WifiRf` has with another
  signature), `testprotocols.arp_client:ArpClient.read_arp_table() -> list[ArpEntry]`,
  `testprotocols.ntp_client:NtpClient.read_date() -> datetime | None` and `testprotocols.netem_controller:NetemController.inject_event(event:
  TransientEvent, duration_ms)` — new mandatory members. The iperf pair has two names because
  one class implements both protocols; the window is `window_bytes` (bytes) on the new member
  only; with `fast=True` the scan covers fewer ports than the default set (an explicit `ports`
  wins). The new members take no free tool-option string. Migration: implement them; keep the old names until their removal:
  `get_url_rules`, `get_memory_utilization`, `start_traffic_sender` /
  `start_traffic_receiver` return the record's fields in the released shape (one dict per process for `get_running_processes` with the
  default `"-A"` on a procps host), and `inject_transient` applies the event the new member would. `read_event_logs` (whose
  output includes unparsable lines), `dns_lookup`, `ping(json_output=True)`, `nmap`,
  `get_arp_table` and `get_date` keep their released output (which the records cannot
  rebuild).
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8, P9, P10 and P11;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.
- **field** `testprotocols.models:FirewallRule.dst_port` — now `str | None`, still required
  and in its released position; `None` when the producer fills only `dst_ports`. A reader of
  the field sees `str | None`. Read the pair as: `dst_ports` when filled, else `dst_port`
  parsed, else `ValueError` (neither form filled). Write: a caller building a rule for
  `PacketFilter.add_rule` fills both forms until removal, because a driver not yet updated
  reads only `dst_port`; a driver implementing the member reads `dst_ports` when filled,
  else `dst_port`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md` (firewall and NAT ports and counters); PR #73.
- **fields** `testprotocols.models:NatRule.dst_port` and `translated_port` — now
  `str | None`; the default stays the released `""` (no port), and `None` passed explicitly
  reads as `""`. A reader sees `str | None`. Read a pair as: the typed form when filled, else
  the text, else (text `None`) `""`. Write: a caller building a rule for `Nat.add_nat_rule`
  fills both forms until removal, because a driver not yet updated reads only the text; a
  driver implementing the member reads the typed form when filled, else the text. A caller
  that fills only the typed form leaves the text at `""`, and a driver not yet updated acts
  on that: no port.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md` (firewall and NAT ports and counters); PR #73.
- **fields** `testprotocols.models:L3Rule.src_port` and `dst_port` — now `str | None`; the
  default stays the released `"any"`, and `None` passed explicitly reads as `"any"`. A reader
  sees `str | None`. Read a pair as: the typed form when filled, else the text, else (text
  `None`) `"any"`. Write: a caller building rules for the `L3Firewall.set_*_rules` members
  fills both forms until removal, because a driver not yet updated reads only the text; a
  driver implementing the members reads the typed form when filled, else the text. A caller
  that fills only the typed form leaves the text at `"any"`, and a driver not yet updated
  acts on that: any port.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md` (SD-WAN models); PR #73.
- **field** `testprotocols.models:SecurityEvent.ts` — now `str | None`, still required and in
  its released position; `None` when the driver fills only `timestamp`. A reader sees
  `str | None`. Read the pair as: `timestamp` when filled, else `ts` parsed (`""`: no time),
  else `None` (no time reported: the typed form holds `None` as a value).
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md` (SD-WAN models); PR #73.
- **field** `testprotocols.models:QosRule.match` — now `str | None`, still required and in
  its released position; `None` when the producer fills only `classifier`. A reader sees
  `str | None`. Read the pair as: `classifier` when filled, else `match` parsed, else `None`
  (every frame: the typed form holds `None` as a value). Write: a caller building rules for
  `SwitchQos.set_rules` fills both forms until removal, because a driver not yet updated
  reads only `match`; a driver implementing the member reads `classifier` when filled, else
  `match`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P5;
  design `docs/architecture/precise-types-design.md` (switch QoS classifier); PR #73.
- **fields** `testprotocols.models:FirewallRule.action` / `protocol`, `NatRule.mode` /
  `protocol`, `PortMapping.protocol`, `Connection.protocol`, `LinkStatus.state` and
  `LinkHealthReport.state`, `TrafficSpec.protocol`, `MeasurementSpec.tool` /
  `completion`, the `band` of `WifiBssConfig`, `WifiStation`, `WifiNeighbor`,
  `WifiChannelUtilization`, `WifiRadioStats` and `WifiMeshLink`,
  `WifiBssConfig.security_mode` / `mfp`, `WifiAcl.mode` and the `role` of
  `WifiMeshStatus` and `WifiMeshNode` — now `E | str` (the enum or its released word,
  stored as given), so a reader sees `E | str`. Migration: pass the members; the *Changed*
  entries for these models give each enum.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2, P4, P6 and P10;
  design `docs/architecture/precise-types-design.md`; PR #73.
- **fields** `testprotocols.models:WifiRadioStats.tx_retries` and `tx_failed` — now
  `int | None` (released: `int`), still required and in their released positions; `None` when
  the device reports no per-radio count (TR-181 and Wi-Fi Data Elements define none, and not
  every access-point API reports one), never `0` as a stand-in. A reader now sees `int | None`
  and handles `None`. A type change of a released field with no deprecation period, under the
  stated no-period exception (no form of the released field can be kept: an `int` cannot say
  "not reported"). Migration: readers check for `None`; a driver whose device reports no
  per-radio count fills `None`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md` (The
  contract model, "The no-period exception"; Wi-Fi vocabularies); PR #73.
- **parameter** `testprotocols.multicast_client:MulticastClient.send_mldv2_report(mcast_group_record)`
  — now `Sequence[tuple[list[McastSource], McastGroup, MulticastGroupRecordType]]` (released:
  `MulticastGroupRecord`, an invariant `list` of that tuple), so a caller's `list[GroupRecord]`
  type-checks as well as the released list of tuples. Every released call still type-checks.
  Cost: an implementer declaring the parameter as `list[...]` (or `MulticastGroupRecord`) no
  longer conforms statically, because a protocol parameter wider than the implementer's is a
  conformance error; nothing changes at run time. Migration: widen the declaration to
  `Sequence[...]`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.

#### Added

- **enum** `testprotocols.models:SnmpValueType` (`integer`, `unsigned`, `octet-string`,
  `object-identifier`, `ip-address`, `timeticks`, `bits`) — the SNMP value type of a SET;
  `SnmpClient.snmp_set` takes it as `value_type`, and a driver maps each member to its tool's
  own type code. Counter types are left out (a counter only increments, RFC 2578).
  Proposal `docs/proposals/2026-10-05-precise-types.md` P9;
  design `docs/architecture/precise-types-design.md` (Tool option strings); PR #73.
- **type checking** mypy now runs `disallow_any_explicit` on `testprotocols.*` and
  `testoperations.*` (internal; the contract is unchanged). The only
  exemptions are released signatures, in two classes, all in `testprotocols`
  (`testoperations` has none): 10 deprecation-period exemptions, marked
  `# type: ignore[explicit-any]  # released signature kept until removal` and removed
  with their members or forms (the announced `SipServer.verify_sip_message(since)`
  narrowing among them); and 16 compatibility
  exemptions on live members: `flash_via_bootloader` and `start_tcpdump`, marked
  `# released parameter kept: implementers declare their own types`, the 12
  TR-069 RPCs of `Tr069Server`, marked `# released signature kept: vendors extend the
  parameter model`, and the `HwConsole.get_console` / `get_interactive_consoles` returns,
  marked `# released return kept: implementers return their own types`.
  `tests/test_typing_ratchet.py` counts the non-exempt `Any` (ceiling 0) and pins each class.
  It counts `object` used as a type in a public parameter, return, field or type alias the
  same way (ceiling 0): 4 lines in `testprotocols` and 6 in `testoperations` are a deprecated
  form, marked `# object: deprecated form kept until removal`, and 3 in `testprotocols` are a
  live open value, marked `# object: open value: the contract does not enumerate it`.
  Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P1;
  design `docs/architecture/precise-types-design.md` (Exemption policy); PR #73.
- **model** `testprotocols.models:PortRange` (`first`, `last`, inclusive,
  `1 <= first <= last <= 65535`; frozen; `PortRange.single(port)`) — the typed L4
  port range. A typed port field is a tuple of `PortRange`.
  Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`
  (Text and typed fields: either form); PR #73.
- **enum** `testprotocols.models:DefaultAction` (`ACCEPT`, `DROP`, `REJECT`) —
  what a chain, zone or zone pair does with traffic no rule decides.
  Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`;
  PR #73.
- **enums** `testprotocols.models:Chain` (`INPUT`, `OUTPUT`, `FORWARD`),
  `FirewallRuleAction` (`ALLOW`, `DENY`, `REJECT`, `LOG`, `ALERT`), `NatMode` (`SNAT`,
  `DNAT`, `ONE_TO_ONE`) and `PortMappingProtocol` (`TCP`, `UDP`, `TCP_UDP`).
  Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md` (firewall, NAT and conntrack vocabularies); PR #73.
- **member** `testprotocols.models:FirewallRuleAction.ALERT` (`"alert"`) — the action value a
  released implementer reports for `FirewallRule.action` beside the documented four, so the
  value stays valid when `FirewallRuleAction | str` narrows to `FirewallRuleAction`.
  Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md` (firewall, NAT and conntrack vocabularies); PR #73.
- **model** `testprotocols.models:RuleCounters` (`packets`, `bytes`: non-negative
  ints; frozen) —
  what a rule has matched since it was added. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md` (firewall and NAT ports and counters); PR #73.
- **fields** `testprotocols.models:FirewallRule.dst_ports`, `NatRule.dst_ports`
  and `NatRule.translated_ports` — `tuple[PortRange, ...] | None` (keyword-only,
  default `None`), the empty tuple meaning no port restriction: the typed form of
  the deprecated text fields `dst_port` / `translated_port`. A driver fills either
  form, or both, describing the same ports. Migration: pass `PortRange` tuples; a caller
  passing a rule to a write member fills the text form too until removal.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md` (firewall and NAT ports and counters); PR #73.
- **fields** `testprotocols.models:L3Rule.src_ports` and `dst_ports` —
  `tuple[PortRange, ...] | None` (keyword-only, default `None`), the empty tuple
  meaning any port: the typed form of the deprecated text fields `src_port` /
  `dst_port`. A driver fills either form, or both, describing the same ports.
  Migration: pass `PortRange` tuples; a caller passing a rule to a write member fills the
  text form too until removal.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md` (SD-WAN models); PR #73.
- **field** `testprotocols.models:SecurityEvent.timestamp` — `datetime | None`
  (keyword-only, default `None`; `None`: the product reports no time), the typed
  form of the deprecated ISO-8601 text `ts`. A driver fills either form, or both,
  describing the same instant. A timezone-naive value stays naive. Migration: pass
  `timestamp`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md` (SD-WAN models); PR #73.
- **enum member** `testprotocols.models:UplinkState.UNKNOWN` (a state the
  product could not determine, such as a link with no health data). Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md` (WAN-edge models); PR #73.
- **model** `testprotocols.models:QosClassifier` (`vlan`, `protocol`, `src_ports`,
  `dst_ports`; frozen; every field left out places no restriction; `vlan` is 1 to
  4094) — what a QoS rule selects. **field** `testprotocols.models:QosRule.classifier`
  — `QosClassifier | None` (keyword-only, default `None`; `None`: every frame), the
  typed form of the deprecated text `match`. A driver fills either form, or both,
  describing the same traffic. A rule's classifier holds at most one source and one
  destination port range. Migration: pass `classifier`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P5;
  design `docs/architecture/precise-types-design.md` (switch QoS classifier); PR #73.
- **model** `testprotocols.models:Telemetry` (`uptime_seconds`, `cpu_load_percent`,
  `mem_used_percent`; frozen; each is `None` when the device does not report it, and
  `uptime_seconds` is required, so a driver states `None` rather than leaving it out; each
  value given is finite and not negative) — a device's resource telemetry. The absent uptime
  follows the shape recorded in `GAPS.md` 2026-06-11 "appliance health / online capability"
  (`float | None`), because a cloud-managed appliance composes `Router`. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md` (telemetry and policy); PR #73.
- **enums** `testprotocols.models:WifiBand` (`GHZ_2_4`, `GHZ_5`, `GHZ_6`),
  `WifiSecurityMode` (`OPEN`, `OWE`, `WPA2_PSK`, `WPA2_EAP`, `WPA3_SAE`, `WPA3_EAP`,
  `WPA2_WPA3_PSK_MIXED`, `WPA2_WPA3_EAP_MIXED`), `MfpMode` (`OFF`, `OPTIONAL`,
  `REQUIRED`), `WifiAclMode` (`DISABLED`, `ALLOW`, `DENY`), `WifiPhyMode` (`A`, `B`,
  `G`, `N`, `AC`, `AX`, `BE`), `ChannelWidth` (an `IntEnum`: 20, 40, 80, 160, 320 MHz),
  `MeshRole` (`CONTROLLER`, `AGENT`, `CONTROLLER_AND_AGENT`, `UNCOMMISSIONED`) — the Wi-Fi vocabularies;
  every value is the string the released contract used (`WifiBand.GHZ_5 == "5GHz"`).
  Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md` (Wi-Fi vocabularies); PR #73.
- **enum member** `testprotocols.models:WifiSecurityMode.WPA3_EAP_192` (`"WPA3-EAP-192"`) — the
  WPA3-Enterprise 192-bit security mode (CNSA suite, Suite B). Like the other WPA3-only modes it
  requires management-frame protection. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md` (Wi-Fi vocabularies); PR #73.
- **enums** `testprotocols.models:PhoneState` (`IDLE`, `DIALING`, `INCALL_DIALING`,
  `RINGING`, `CONNECTED`, `INCALL_CONNECTED`, `HOLD`, `DIALTONE`, `INCALL_DIALTONE`,
  `CALL_ENDED`, `CODE_ENDED`, `CALL_WAITING`, `CONFERENCE`, `BUSY`, `NOT_ANSWERED`;
  one per `is_*` call-state predicate of `SipPhone`; `HOLD == "hold"`) — the voice
  vocabulary; every value is the string the released contract or its implementer used. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md` (Voice vocabularies); PR #73.
- **records** `testprotocols.models:RtpStats` (`engaged`, `sessions`), `MwiStatus`
  (`waiting`, `new`, `old`) and `OfflineMessage` (`sender`, `body`, `stored_at: datetime |
  None`, `None` when the store reports no time) —
  frozen records for what the SIP server's media relay, message-waiting and offline-message
  readers returned as dicts (counts not negative). A driver parses its stored text (ISO 8601,
  as `datetime.fromisoformat` reads it, `T` or space separated) into a
  `datetime` for `read_offline_messages`; its deprecated `get_offline_messages` may keep
  returning that original text unchanged. Migration: read the new records.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md` (Voice vocabularies); PR #73.
- **enums** `testprotocols.models:IpVersion` (`IPV4 = "ipv4"`, `IPV6 = "ipv6"`; the
  `nmap(ip_type)` words), the `IntEnum` `IpFamily` (`V4 = 4`, `V6 = 6`; the iperf
  `ip_version` numbers), `DnsRecordType` (`A`, `AAAA`, `CNAME`, `MX`, `NS`, `PTR`, `SOA`,
  `SRV`, `TXT`), `HttpScheme` (`HTTP`, `HTTPS`), `LinkAdminState` (`UP`, `DOWN`; not
  `PortAdminState`, whose words are `enabled` / `disabled`), `QoeTool` (`BROWSER`,
  `HTTP_CLIENT`, `WEBRTC`, `TCP_PROBE`), `PageCompletion` (`LOAD`, `DOMCONTENTLOADED`,
  `NETWORKIDLE`, `COMMIT`), `QoeCompletion` (those four and `DURATION`, `RESPONSE`,
  `CONNECT`), `QoeScenario` (`PAGE_LOAD`), `TransportProtocol` (`TCP`, `UDP`), `ServiceStatus`
  (`RUNNING`, `STOPPED`, `ERROR`), `StormControlUnit` (`PERCENT`, `PPS`). Where the
  released contract or an implementer used a word, the member equals it. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P5, P8, P10 and P11;
  design `docs/architecture/precise-types-design.md` (Host-tool and service vocabularies); PR #73.
- **field** `testprotocols.models:StormControlConfig.unit` (`StormControlUnit | None`,
  default `None`, meaning "as the driver reads it"; released drivers ignore it). Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P5;
  design `docs/architecture/precise-types-design.md` (Host-tool and service vocabularies); PR #73.
- **models** `testprotocols.models:UrlRules` (`allowed`, `blocked`),
  `MemoryUtilization` (`total_bytes`, `used_bytes`, `free_bytes`, and `shared_bytes`,
  `cache_bytes`, `available_bytes` all given or all `None`; used and free at most total),
  `ProcessInfo` (`pid`, `tty`, `cpu_time: timedelta`, `command`), `EventLogEntry`
  (`timestamp` text, `hostname`, `tag`, `message`, `priority`; `severity`), `DnsRecord`
  (`name`, `record_type`, `ttl`, `data`; `record_type` is the resolver's own word),
  `IperfProcess` (`pid`, `log_file`), `PingResult`
  (`destination`, `transmitted`, `received`, `packet_loss_percent`, `duplicates`, `rtt_*_ms`;
  received at most transmitted, the loss within one point of what they give),
  `NmapResult` (`up`, `addresses`, `ports`) and `NmapPort` (`port`, `protocol:
  TransportProtocol`, `state`, `service`), `ArpEntry` (`address: IPv4Address`, `hw_type`,
  `hw_address`, `flags`, `interface`) — frozen records for the host-tier readers; each
  holds the figures the deprecated reader returned (the released event-log output also holds
  `{"unparsable": line}` entries, which no record holds). Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8, P10 and P11;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.
- **enums** `testprotocols.models:SyslogSeverity` (`IntEnum`, RFC 5424 severities 0 to 7),
  `NmapPortState` (nmap's six port states: `open`, `closed`, `filtered`, `unfiltered`,
  `open|filtered`, `closed|filtered`). Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8 and P11;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.
- **models** `testprotocols.models:Blackout`, `Brownout(latency_ms, jitter_ms,
  loss_percent)`, `LatencySpike(latency_ms, jitter_ms)`, `PacketStorm(loss_percent, latency_ms,
  jitter_ms, duplicate_percent)` (a burst of loss, as the released implementers apply it;
  `duplicate_percent` is `None`, not requested, unless given), and the union `TransientEvent` — the typed transient impairment events (every field
  optional: `None` is the driver's default; `event_name` gives the released `inject_transient`
  word, whose keyword for a spike's latency is `spike_latency_ms`). Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P10;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.
- **model** `testprotocols.models:GroupRecord(sources, group, record_type)` — a `NamedTuple`,
  so it is the released `(sources, group, record_type)` tuple; a `list[GroupRecord]` is
  accepted by the widened `send_mldv2_report` parameter (see *Breaking for driver
  authors*). Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.
- **marker** `@deprecated` on every deprecated protocol member and model class (the
  standard marker, re-exported by the internal `testprotocols._compat`), with the same
  sentence as the docstring: "Deprecated: use `<new>`. Removal not before the first release 6
  months after the release that deprecates it." It is passed `category=None`: the deprecation
  is stated for the type checkers and in the docstring, and nothing warns at run time. Type
  checkers read `typing_extensions.deprecated` from their bundled stubs; at run time Python
  3.13 and later supply `warnings.deprecated`, and Python 3.12 an identity marker that returns
  the object unchanged, so `testprotocols` keeps no runtime dependency. pyright in strict mode
  reports `reportDeprecated` as an error by default, so a consumer on pyright strict gets an
  error at every use of a deprecated member on upgrade; mypy reports a use only with
  `enable_error_code = deprecated`, as this workspace configures it. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P1;
  design `docs/architecture/precise-types-design.md`; PR #73.

- **protocol** `testprotocols.hw_console:Console` (also `testprotocols.Console`) — the
  interactive text console `HwConsole` hands out: `execute_command(command, /, timeout=-1) ->
  str`, `sendline(text="", /) -> int` (the bytes written, as pexpect's), a read-only `before: str | bytes | None` and
  `start_interactive_session()`: the members callers of the returned consoles were seen to use
  that a `pexpect.spawn` subclass can satisfy (checked against `types-pexpect`, a dev
  dependency only). `runtime_checkable`. `expect` and `expect_exact` are not members: a
  console's own pattern types cannot be matched by one contract type, so a caller that
  matches patterns keeps the concrete console type. `sendline` is positional-only, so a
  `Console` cannot be passed to a helper protocol that takes `string` as a named parameter.
  A returned-object contract, not a capability: `HwConsole` keeps its released `Any` returns,
  and the consoles it returns satisfy `Console`. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P11;
  design `docs/architecture/precise-types-design.md` (HwConsole); PR #73.

- **properties** `testprotocols.models:HTTPResult.status` (`int | None`: the status code, `None`
  when the response has no status line with a code from 100 to 599) and `body` (`str`, the text
  after the headers) — read-only typed reads over the released attributes, so they follow an
  assignment to `code` or `beautified_text`. The class is otherwise the released one: the
  released constructor and parser, plain assignable `raw`, `code` and `beautified_text`, and
  identity equality. Migration: read `status` and `body`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md` (Host-tool and service vocabularies); PR #73.

#### Changed

- **protocol member** `testprotocols.wifi_bss:WifiBss.create_bss` / `set_security` — the
  management-frame protection read-back changes: the WPA3-only modes (`WPA3_SAE`, `WPA3_EAP`,
  `WPA3_EAP_192`), `OWE` and any BSS on 6 GHz require protection, so a driver applies
  `REQUIRED` whatever `mfp` says and `get_bss_config` reports `mfp` as `REQUIRED` (released: the
  `mfp` passed, by default `"optional"`). Migration: a driver that today reports `optional` for
  such a BSS reports `REQUIRED`; a test that compared the read-back with the `mfp` it passed
  expects `REQUIRED` for these modes.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`
  (Wi-Fi vocabularies); PR #73.
- **protocol members** `testprotocols.packet_filter:PacketFilter` (every `chain`
  parameter except `get_rule_counter_values`, which takes the bare `Chain`; `set_default_policy(policy)`), `testprotocols.nat:Nat.list_nat_rules(mode)`
  and `testprotocols.conntrack:Conntrack` (`protocol` on `list_connections`,
  `count_connections`, `get_connection`, `drop_connection`) — now annotated `Chain | str`, `DefaultAction | str`,
  `NatMode | str | None` and `RuleProtocol | str`. A driver converts each once at its boundary. The `state`
  filters stay `str`, the device's own word. An unknown chain, policy, mode or
  protocol raises `ValueError`; a conntrack `protocol` of `any` is refused,
  because no flow has it. Migration: pass the members; a driver adds the annotations and the conversion.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md` (firewall, NAT and conntrack vocabularies); PR #73.
- **models** `testprotocols.models:FirewallRule` (`action`, `protocol`),
  `NatRule` (`mode`, `protocol`), `PortMapping` (`protocol`) and `Connection`
  (`protocol`) — each field is now `Enum | str`: a member or the released word,
  stored as given (a member compares equal to its word); the enums are
  `FirewallRuleAction`, `RuleProtocol`, `NatMode` and `PortMappingProtocol`.
  `NatRule.protocol` keeps its released default `"any"`. `Connection.state` stays a
  `str`, the device's own word. Migration: pass the members.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md` (firewall, NAT and conntrack vocabularies); PR #73.

- **models** `testprotocols.models:LinkStatus.state` and `LinkHealthReport.state` —
  now `UplinkState | str`: a member or the released word, stored as given. The
  vocabulary is the existing `up`, `down`, `degraded` plus `unknown` (a probe with no
  data). Migration: pass the members. Static only:
  `TrafficShapingRule.match` is `Mapping[str, object]` (was `dict[str, Any]`),
  so a reader gets `object` values.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md` (WAN-edge models); PR #73.
- **protocol member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.apply_policy` —
  static only, no runtime change: it takes `dict[str, object]` (was `dict[str, Any]`), so a
  caller's `dict[str, str]` variable no longer type-checks (an implementer's `dict` parameter
  still conforms).
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md` (telemetry and policy); PR #73.
- **models** `testprotocols.models:WifiBssConfig` (`band`, `security_mode`, `mfp`),
  `testprotocols.models:WifiStation.band`, `testprotocols.models:WifiNeighbor.band`, `testprotocols.models:WifiChannelUtilization.band`,
  `testprotocols.models:WifiRadioStats.band`, `testprotocols.models:WifiMeshLink.band`, `testprotocols.models:WifiAcl.mode`, `testprotocols.models:WifiMeshStatus.role` and
  `testprotocols.models:WifiMeshNode.role` — now `E | str` (`WifiBand`, `WifiSecurityMode`, `MfpMode`,
  `WifiAclMode`, `MeshRole`): a member or the released word, stored as given.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md` (Wi-Fi vocabularies); PR #73.
- **protocol members** `testprotocols.wifi_bss:WifiBss.create_bss` / `set_security` (`band`, `security_mode`,
  `mfp`; the `mfp` default stays `"optional"`),
  `WifiBss.set_acl_mode`, every `band` of `testprotocols.wifi_radio:WifiRadio` (except `get_modes`, which takes the bare `WifiBand`) and `testprotocols.wifi_rf:WifiRf`,
  `WifiRadio.set_bandwidth` (`ChannelWidth | int`), `WifiRadio.set_mode`,
  `testprotocols.wifi_mesh:WifiMesh.set_backhaul_band` and `testprotocols.wifi_client:WifiClient.set_wlan_scan_channel` (`int | str`) —
  parameter annotations widen to `E | str`, so every released call still type-checks;
  a driver converts once at the boundary. An `int` naming a `ChannelWidth` is that member.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md` (Wi-Fi vocabularies); PR #73.
- **protocol member** `testprotocols.sip_phone:SipPhone.wait_for_state(state)` — the annotation widens to
  `PhoneState | str`, so every released call still type-checks. A `wait_for_state` word
  that names no state raises `ValueError` (released implementer: the same). The presence
  parameters and return (`set_presence`, `notify_presence`, `get_user_presence`) stay
  `str`, the provider's own word.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md` (Voice vocabularies); PR #73.
- **models** `testprotocols.models:MeasurementSpec.tool` and `completion`, and `testprotocols.models:TrafficSpec.protocol` — now
  `E | str`: a member or the released word, stored as given (a member compares equal to
  its text). `QoEResult.protocol`, `RadiusUser.eap_methods` and
  `RadiusAccountingRecord.record_type` / `terminate_cause` stay `str`, the device's own
  word. The defaults stay the released words
  (`"browser"`, `"networkidle"`, `"udp"`). A new enum keeps the default `<Enum.MEMBER: 'x'>`
  repr: code that builds text with `repr(value)` or `{value!r}` from a member must use
  `str(value)`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P10;
  design `docs/architecture/precise-types-design.md` (Host-tool and service vocabularies); PR #73.
- **protocol members** `testprotocols.dns_client:DnsClient.dns_lookup(record_type)`, `testprotocols.http_client:HttpClient.curl(protocol)`,
  `testprotocols.iperf_client:IperfClient.start_traffic_sender(ip_version)`, `testprotocols.iperf_server:IperfServer.start_traffic_receiver(ip_version)`,
  `testprotocols.ip_interface:IpInterface.set_link_state(state)`, `testprotocols.nmap_scanner:NmapScanner.nmap(ip_type)`,
  `testprotocols.upnp_client:UpnpClient.create_upnp_rule(protocol)` and `delete_upnp_rule(protocol)` and
  `testprotocols.qoe_browser:QoeBrowser.measure_productivity(scenario, wait_until)` — annotations widen to `E | str` (a
  `StrEnum` is a `str`, so every released call and implementer still type-checks) and, for
  `ip_version`, to `IpFamily | int | None` (an `IntEnum` is an `int`, so an implementer that
  declares `int | None` still conforms and still formats `4` / `6`). A plain `str` naming a member is deprecated. The numeric-text parameters
  (`HttpServer` `port`, `ip_version`, `UpnpClient` `int_port` / `ext_port`, `VlanClient`
  `vlan_id`) and `IpRouting.traceroute(version)` stay `str`, because released implementers
  declare `str`; they are documented and their narrowing is announced.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8 and P10;
  design `docs/architecture/precise-types-design.md` (Host-tool and service vocabularies); PR #73.
- **protocol members** `testprotocols.netem_controller:NetemController.set_impairment_profile` / `set_interface_profile`
  (`profile: ImpairmentProfile | dict[str, object]`, was `dict[str, Any]`) and
  `testprotocols.dhcp_server:DhcpServer.provision_cpe` (`dhcpv4_options` / `dhcpv6_options: dict[str, dict[str, object]]`,
  was `dict[str, Any]`: a service-pool name to an option-name map, as the released implementer
  reads them) — no `Any`; static only: a caller's loosely typed dict variable no longer
  type-checks, and an implementer declaring `dict` or `dict[str, Any]` still conforms.
  `HeldPrefixes.hold(address)` stays `str` (released implementers declare `str`).
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8 and P10;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.
- **models** `testprotocols.models:DHCPTraceData.dhcp_packet` and `testprotocols.models:DHCPV6TraceData.dhcpv6_packet` —
  `Mapping[str, object]` (was `dict[str, Any]`): a decoder's nested bag with no fixed typed
  shape; static only, a reader narrows each value it uses.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.

#### Deprecated

- **member** `testprotocols.packet_filter:PacketFilter.get_rule_counters` (so also `Firewall`) —
  deprecated. Replacement: `get_rule_counter_values`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.nat:Nat.get_nat_rule_counters` — deprecated. Replacement:
  `get_nat_rule_counter_values`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.router:Router.get_telemetry` — deprecated. Replacement:
  `read_telemetry`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.sdwan_policy_manager:SdwanPolicyManager.apply_policy` — deprecated.
  Replacement: none: the typed steering and SLA members (`configure_sla_policy`,
  `set_uplink_selection`, `set_default_uplink`, `set_active_active_vpn`). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.wifi_client:WifiClient.iwlist_supported_channels` — deprecated.
  Replacement: `supported_channels`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.wifi_radio:WifiRadio.get_mode` — deprecated. Replacement: `get_modes`.
  Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.sip_server:SipServer.get_rtpengine_stats` — deprecated. Replacement:
  `read_rtp_relay_stats`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.sip_server:SipServer.get_mwi_status` — deprecated. Replacement:
  `read_mwi_status`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.sip_server:SipServer.get_offline_messages` — deprecated. Replacement:
  `read_offline_messages`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.content_filtering:ContentFiltering.get_url_rules` — deprecated.
  Replacement: `read_url_rules`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P11;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.device_management:DeviceManagement.get_memory_utilization` — deprecated.
  Replacement: `read_memory_utilization`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P11;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.device_management:DeviceManagement.get_running_processes` (with
  `ps_options`) — deprecated. Replacement: `read_running_processes`; a `ps_options` other than
  `"-A"` has no successor. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P11;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.device_management:DeviceManagement.read_event_logs` — deprecated.
  Replacement: `read_log_entries`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P11;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.dns_client:DnsClient.dns_lookup` (with `opts`) — deprecated.
  Replacement: `resolve`; `opts` has no successor. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.iperf_client:IperfClient.start_traffic_sender` — deprecated.
  Replacement: `start_sender_session`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P10;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.iperf_server:IperfServer.start_traffic_receiver` — deprecated.
  Replacement: `start_receiver_session`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P10;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.nmap_scanner:NmapScanner.nmap` (with `opts`) — deprecated. Replacement:
  `scan_ports`; `fast` replaces `opts="-F"`, any other `opts` has no successor. Earliest removal:
  the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.arp_client:ArpClient.get_arp_table` — deprecated. Replacement:
  `read_arp_table`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.ntp_client:NtpClient.get_date` — deprecated. Replacement: `read_date`.
  Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P9;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.ntp_client:NtpClient.set_date` — deprecated. Replacement:
  `set_date_time`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P9;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.netem_controller:NetemController.inject_transient` — deprecated.
  Replacement: `inject_event`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P10;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.snmp_client:SnmpClient.execute_snmp_command` — deprecated. Replacement:
  `snmp_get`, `snmp_walk`, `snmp_set` or `snmp_bulk_get`; any other command has no successor.
  Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P9;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **attribute** `testprotocols.models:HTTPResult.code` — deprecated (docstring and this entry; a
  plain attribute carries no marker). Replacement: `status` (`int | None`). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **attribute** `testprotocols.models:HTTPResult.beautified_text` — deprecated (docstring and this
  entry; a plain attribute carries no marker). Replacement: `body`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **class** `testprotocols.models:VPNPeerStatus` — deprecated. Replacement: none (no successor). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **class** `testprotocols.models:TrafficShapingRule` — deprecated. Replacement: none (`ShapingRule`
  where a capability needs one). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.ip_routing:IpRouting.ping(json_output=True)` — deprecated.
  Replacement: `ping_stats`; at removal `ping` returns `bool`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.ip_routing:IpRouting.ping` and `traceroute` `options` — deprecated. Replacement: none.
  Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.http_client:HttpClient.curl` and `http_get` `options` — deprecated.
  Replacement: keyword-only `no_proxy`, `insecure`, `follow_redirects`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.packet_filter:PacketFilter` `chain` (every member; `get_rule_counter_values` is excepted, it takes the bare `Chain`) and `set_default_policy(policy)`: `Chain |
  str`, `DefaultAction | str` — deprecated. Replacement: `Chain`, `DefaultAction` (narrows to the
  enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2 (Design delta 2026-10-05);
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.nat:Nat.list_nat_rules(mode)`: `NatMode | str | None` — deprecated. Replacement:
  `NatMode | None` (narrows to the enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.conntrack:Conntrack` `protocol` (`list_connections`, `count_connections`, `get_connection`,
  `drop_connection`): `RuleProtocol | str` — deprecated. Replacement: `RuleProtocol` (narrows to the
  enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** Wi-Fi `band` (`testprotocols.wifi_bss:WifiBss.create_bss`, every
  `testprotocols.wifi_radio:WifiRadio` and `testprotocols.wifi_rf:WifiRf` member,
  `testprotocols.wifi_radio:WifiRadioWhiteBox.inject_radar_event`,
  `testprotocols.wifi_mesh:WifiMesh.set_backhaul_band`, annotated `WifiBand | str | None`;
  `testprotocols.wifi_radio:WifiRadio.get_modes` is excepted, it takes the bare `WifiBand`): `WifiBand | str` —
  deprecated. Replacement: `WifiBand` (narrows to the enum; `WifiMesh.set_backhaul_band` narrows to
  `WifiBand | None`, the `None` releasing the band constraint stays). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6 (Design delta 2026-10-05);
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.wifi_bss:WifiBss.create_bss(security_mode, mfp)` and `set_security(mode, mfp)`:
  `WifiSecurityMode | str`, `MfpMode | str` — deprecated. Replacement: `WifiSecurityMode`, `MfpMode`
  (narrows to the enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.wifi_bss:WifiBss.set_acl_mode(mode)`: `WifiAclMode | str` — deprecated. Replacement:
  `WifiAclMode` (narrows to the enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.wifi_radio:WifiRadio.set_mode(mode)`: `WifiPhyMode | str` — deprecated. Replacement:
  `WifiPhyMode` (narrows to the enum; a compound mode names no member). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.wifi_client:WifiClient.set_wlan_scan_channel(channel)`: `int | str` — deprecated. Replacement:
  `int`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.sip_phone:SipPhone.wait_for_state(state)`: `PhoneState | str` — deprecated. Replacement:
  `PhoneState` (narrows to the enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.http_client:HttpClient.curl(protocol)`: `HttpScheme | str` — deprecated. Replacement:
  `HttpScheme` (narrows to the enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.ip_interface:IpInterface.set_link_state(state)`: `LinkAdminState | str` — deprecated.
  Replacement: `LinkAdminState` (narrows to the enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.upnp_client:UpnpClient.create_upnp_rule(protocol)` and `delete_upnp_rule(protocol)`:
  `PortMappingProtocol | str` — deprecated. Replacement: `PortMappingProtocol` (narrows to the
  enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.qoe_browser:QoeBrowser.measure_productivity(scenario, wait_until)`: `QoeScenario | str`,
  `PageCompletion | str` — deprecated. Replacement: `QoeScenario`, `PageCompletion` (narrows to the
  enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P10;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.http_server:HttpServer.start_http_service` / `stop_http_service(port)` and
  `start_http_service(ip_version)`: `str` — deprecated. Replacement: `int`, `IpFamily` (announced
  narrowing). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.upnp_client:UpnpClient` `int_port`, `ext_port` and `testprotocols.vlan_client:VlanClient` `vlan_id`: `str` — deprecated.
  Replacement: `int` (announced narrowing). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.ip_routing:IpRouting.traceroute(version)`: `str` (`""` or `"6"`) — deprecated. Replacement:
  `IpFamily | None` (announced narrowing). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.ip_interface:IpInterface.is_link_up(pattern)` — deprecated. Replacement: `is_link_admin_up` for
  the administrative state; at removal `pattern` goes. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.netem_controller:NetemController.set_impairment_profile` / `set_interface_profile(profile)` as a
  `dict` — deprecated. Replacement: `ImpairmentProfile` (narrows to it). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P10;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.multicast_client:MulticastClient.send_mldv2_report` records as plain tuples — deprecated.
  Replacement: `GroupRecord` (narrows to `Sequence[GroupRecord]`). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.held_prefixes:HeldPrefixes.hold(address)`: `str` — deprecated. Replacement: `IPv4Interface |
  IPv6Interface` (announced narrowing). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.packet_filter:PacketFilter.get_default_policy` return `str` — deprecated. Replacement:
  `DefaultAction` (announced narrowing). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.wifi_radio:WifiRadio.list_radios` and `get_bandwidth` returns (`list[str]`, `int`) —
  deprecated. Replacement: `list[WifiBand]`, `ChannelWidth` (announced). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`;
  PR #73.
- **member** `testprotocols.radius_server:RadiusServer.get_status` return `str` — deprecated. Replacement: `ServiceStatus`
  (announced narrowing). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P11;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:FirewallRule.dst_port` (port text, required) — deprecated. Replacement: `dst_ports`; at
  removal the text field goes and `dst_ports` becomes required. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:NatRule.dst_port` and `translated_port` (port text, released default `""`) —
  deprecated. Replacement: `dst_ports`, `translated_ports`; at removal the text fields go and the
  typed fields default to `()`, the typed form of the released default `""`, so a rule that never
  sets them keeps its meaning. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:L3Rule.src_port` and `dst_port` (port text, released default `"any"`) — deprecated.
  Replacement: `src_ports`, `dst_ports`; at removal the text fields go and the typed fields default to
  `()`, the typed form of the released default `"any"`, so a rule that never sets them keeps its
  meaning. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:SecurityEvent.ts` (ISO-8601 text, required) — deprecated. Replacement: `timestamp`; at
  removal `ts` goes and `timestamp` becomes required (`None`: no time reported). Earliest removal:
  the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:QosRule.match` (classifier text, required) — deprecated. Replacement: `classifier`; at
  removal `match` goes and `classifier` becomes required (`None`: every frame). Earliest removal:
  the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P5;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:FirewallRule.action` / `protocol`: `FirewallRuleAction | str`, `RuleProtocol | str` —
  deprecated. Replacement: the enums (narrows from `E | str` to `E`). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:NatRule.mode` / `protocol`: `NatMode | str`, `RuleProtocol | str` — deprecated.
  Replacement: the enums (narrows from `E | str` to `E`). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:PortMapping.protocol`, `testprotocols.models:Connection.protocol`: `PortMappingProtocol | str`,
  `RuleProtocol | str` — deprecated. Replacement: the enums (narrows from `E | str` to `E`).
  Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:LinkStatus.state`, `testprotocols.models:LinkHealthReport.state`: `UplinkState | str` — deprecated.
  Replacement: `UplinkState` (narrows from `E | str` to `E`). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** Wi-Fi fields: `band` of `testprotocols.models:WifiBssConfig`, `testprotocols.models:WifiStation`, `testprotocols.models:WifiNeighbor`,
  `testprotocols.models:WifiChannelUtilization`, `testprotocols.models:WifiRadioStats`, `testprotocols.models:WifiMeshLink`; `WifiBssConfig.security_mode` / `mfp`;
  `testprotocols.models:WifiAcl.mode`; `role` of `testprotocols.models:WifiMeshStatus`, `testprotocols.models:WifiMeshNode` — deprecated. Replacement: `WifiBand`,
  `WifiSecurityMode`, `MfpMode`, `WifiAclMode`, `MeshRole` (narrows from `E | str` to `E`). Earliest
  removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:MeasurementSpec.tool` / `completion`, `testprotocols.models:TrafficSpec.protocol` — deprecated. Replacement:
  `QoeTool`, `QoeCompletion | PageCompletion`, `TransportProtocol` (narrows from `E | str` to `E`).
  Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P10;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:NatRule.src_cidr`, `dst_cidr`, `translated_src`, `translated_dst` (`""`: absent) —
  deprecated. Replacement: `str | None`, `None` absent (announced). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:L3Rule.src_cidr`, `dst_cidr` (`"any"`), `testprotocols.models:UplinkStatus.ip`, `gateway`, `public_ip`,
  `primary_dns` and `testprotocols.network_attachment:NetworkAttachment.segment` (`""`) — deprecated. Replacement: `str | None`,
  `None` unconstrained or not reported (announced). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **field** `testprotocols.models:LinkStatus.ip_address` (`""`: no address) — deprecated. Replacement: `str | None`
  (announced). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** `testprotocols.hw_console:HwConsole.get_console` and `get_interactive_consoles`
  returns `Any`, `dict[str, Any]` — deprecated. Replacement: `Console`, `Mapping[str, Console]`
  (announced narrowing; a console lacking a `Console` member stops conforming then). Earliest
  removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P11;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testprotocols.sip_server:SipServer.verify_sip_message(since)` as `Any` —
  deprecated. Replacement: `datetime | None` (announced narrowing; a caller passing a text
  marker, and an implementer whose declared parameter does not accept `datetime | None`, stop
  type-checking then). The released annotation is kept until then,
  and `message_type` stays `str`. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.

#### Fixed

- **parameter** `testprotocols.packet_filter:PacketFilter` `chain` — the register row and the
  *Deprecated* entry for it no longer list the new
  `get_rule_counter_values`, which takes the bare `Chain`, under the `Chain | str` deprecation; the
  members' signatures are unchanged. A test pins that annotation to `Chain` and every other
  `PacketFilter` `chain` to `Chain | str`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2 (Design delta 2026-10-05);
  register `packages/testprotocols/DEPRECATIONS.md`; PR #75.
- **parameter** Wi-Fi `band` (`testprotocols.wifi_radio:WifiRadio`, `testprotocols.wifi_mesh:WifiMesh`) — the register row and the
  *Deprecated* entry for it no
  longer list the new `testprotocols.wifi_radio:WifiRadio.get_modes`, which takes the bare
  `WifiBand`, under the `WifiBand | str` deprecation, and the same row now gives
  `testprotocols.wifi_mesh:WifiMesh.set_backhaul_band` its `WifiBand | str | None` annotation and `WifiBand | None`
  replacement; the members' signatures are unchanged.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6 (Design delta 2026-10-05);
  register `packages/testprotocols/DEPRECATIONS.md`; PR #75.
- **docstrings** `testprotocols.packet_filter:PacketFilter`, `testprotocols.nat:Nat`, `testprotocols.conntrack:Conntrack`, `testprotocols.firewall:Firewall`, `testprotocols.models:FirewallRule`, `testprotocols.models:NatRule`, `testprotocols.models:PortMapping` and `testprotocols.models:Connection` — each docstring that announced a deprecation or a narrowing in
  running prose now states it in a separate "Deprecated:" paragraph that matches its
  `DEPRECATIONS.md` row, and the members a row names that carried no such statement (`Connection.protocol` among them) gain one; text only, no change to a
  signature, an annotation or a behaviour.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P2;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #77.
- **docstrings** `testprotocols.models:L3Rule`, `testprotocols.models:SecurityEvent`, `testprotocols.models:UplinkStatus` and `testprotocols.network_attachment:NetworkAttachment` — each docstring that announced a deprecation or a narrowing in
  running prose now states it in a separate "Deprecated:" paragraph that matches its
  `DEPRECATIONS.md` row; text only, no change to a signature, an annotation or a behaviour.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P3;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #77.
- **docstrings** `testprotocols.models:LinkStatus` and `testprotocols.models:LinkHealthReport` — each docstring that announced a deprecation or a narrowing in
  running prose now states it in a separate "Deprecated:" paragraph that matches its
  `DEPRECATIONS.md` row, and the members a row names that carried no such statement (`LinkHealthReport.state` among them) gain one; text only, no change to a
  signature, an annotation or a behaviour.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P4;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #77.
- **docstrings** `testprotocols.models:QosRule` — each docstring that announced a deprecation or a narrowing in
  running prose now states it in a separate "Deprecated:" paragraph that matches its
  `DEPRECATIONS.md` row; text only, no change to a signature, an annotation or a behaviour.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P5;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #77.
- **docstrings** `testprotocols.wifi_radio:WifiRadio`, `testprotocols.wifi_bss:WifiBss`, `testprotocols.wifi_client:WifiClient`, `testprotocols.wifi_mesh:WifiMesh`, `testprotocols.wifi_rf:WifiRf`, `testprotocols.models:WifiBssConfig` and `testprotocols.models:WifiStation` — each docstring that announced a deprecation or a narrowing in
  running prose now states it in a separate "Deprecated:" paragraph that matches its
  `DEPRECATIONS.md` row; text only, no change to a signature, an annotation or a behaviour.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P6;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #77.
- **docstrings** `testprotocols.sip_phone:SipPhone` and `testprotocols.sip_server:SipServer` — each docstring that announced a deprecation or a narrowing in
  running prose now states it in a separate "Deprecated:" paragraph that matches its
  `DEPRECATIONS.md` row; text only, no change to a signature, an annotation or a behaviour.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P7;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #77.
- **docstrings** `testprotocols.http_server:HttpServer`, `testprotocols.held_prefixes:HeldPrefixes`, `testprotocols.http_client:HttpClient`, `testprotocols.ip_interface:IpInterface`, `testprotocols.ip_routing:IpRouting`, `testprotocols.vlan_client:VlanClient`, `testprotocols.upnp_client:UpnpClient`, `testprotocols.nmap_scanner:NmapScanner`, `testprotocols.multicast_client:MulticastClient`, `testprotocols.models:HTTPResult` and `testprotocols.models:MulticastGroupRecord` — each docstring that announced a deprecation or a narrowing in
  running prose now states it in a separate "Deprecated:" paragraph that matches its
  `DEPRECATIONS.md` row, and the members a row names that carried no such statement (`HttpServer.stop_http_service` among them) gain one; the *ip_type* and *opts* of the
  whole-deprecated `NmapScanner.nmap` no longer claim a deprecation of their own, since
  they go with their member; text only, no change to a signature, an annotation or a
  behaviour.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P8;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #77.
- **docstrings** `testprotocols.iperf_client:IperfClient`, `testprotocols.iperf_server:IperfServer`, `testprotocols.netem_controller:NetemController`, `testprotocols.qoe_browser:QoeBrowser`, `testprotocols.models:MeasurementSpec` and `testprotocols.models:TrafficSpec` — each docstring that announced a deprecation or a narrowing in
  running prose now states it in a separate "Deprecated:" paragraph that matches its
  `DEPRECATIONS.md` row; the `ip_version` of the whole-deprecated
  `IperfClient.start_traffic_sender` and `IperfServer.start_traffic_receiver` no longer
  claims a narrowing, since it goes with its member; text only, no change to a signature,
  an annotation or a behaviour.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P10;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #77.
- **docstrings** `testprotocols.hw_console:HwConsole` and `testprotocols.radius_server:RadiusServer` — each docstring that announced a deprecation or a narrowing in
  running prose now states it in a separate "Deprecated:" paragraph that matches its
  `DEPRECATIONS.md` row; text only, no change to a signature, an annotation or a behaviour.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P11;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #77.

### testoperations

#### Added

- **module** `testoperations.pairs` — the public readers of a record field that has a
  released text form and a typed form: `firewall_rule_dst_ports(rule)`,
  `nat_rule_dst_ports(rule)`, `nat_rule_translated_ports(rule)`, `l3_rule_src_ports(rule)`,
  `l3_rule_dst_ports(rule)` (each `-> tuple[PortRange, ...]`),
  `security_event_timestamp(event) -> datetime | None` and `qos_rule_classifier(rule) ->
  QosClassifier | None`, and the parsers of the released text forms (`parse_port_ranges`,
  `parse_nat_port_ranges`, `parse_timestamp`, `parse_qos_classifier`). A consumer that reads
  such a pair uses them and gets one answer whichever form the driver filled. The read rule:
  the typed field when filled, else the text parsed, else the released default's meaning
  (`"any"` for `L3Rule` ports, `""`, no port, for `NatRule` ports), or `ValueError` when the
  released field was required and the typed field cannot hold `None` as a value
  (`FirewallRule.dst_port`). `SecurityEvent.ts` and `QosRule.match` are the exception: their
  typed fields hold `None` as a value (no time reported; every frame), so a record with both
  fields `None` reads as `None`. Each reader and parser is removed in the release that
  removes the text fields it reads. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Text and typed fields: either form); PR #73.
- **behaviour** the operations convert their own released `str` parameters to enums (a plain
  string naming a member warns at the operation's caller). Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md`; PR #73.
- **enum** `testoperations.segmentation:DenyScope` (`HOST`, `SUBNET`) — how wide
  a deny rule built by `build_deny_rule` matches. Migration: pass the member.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Segmentation deny scope); PR #73.
- **parameter** `testoperations.netem_controller:inject_packet_storm(loss_percent=None)` —
  keyword-only: the share of packets lost during the storm, which the released drivers apply
  for a packet storm. `duplicate_percent` now defaults to `None` (not requested): a
  new-name driver is asked for duplication only when the caller passes it; an old-name driver
  still receives the released `duplicate_percent=100.0`. A packet storm keeps its released
  meaning, a loss burst. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.
- **records** `testoperations.iperf_client:IperfSession` (`sender`, `receiver`: each an
  `IperfProcess`), `testoperations.homing:HomeVerification` (`vlan_defined`,
  `subnet_advertised`, `peers_reachable`, `details`) with `HomeDetails` (`defined_subnet`,
  `defined_gateway`, `peer_states`: peer name to `VpnPeerState`), and
  `testoperations.iperf_generator:FlowPair` (`a_to_b`, `b_to_a`) — frozen records replacing
  the released `dict` returns of `start_iperf`, `verify_home` and `saturate_link`. Each keeps
  the released dict readable for the deprecation period (see *Deprecated*). Migration: read the
  fields.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **enum** `testoperations.netem_controller:NetemPreset` (`CLEAN`, `DSL`, `CABLE`, `LTE`,
  `THREE_G` = `"3g"`, `SATELLITE`, `DEGRADED`, `LOSSY`) — the built-in presets `apply_preset`
  knows. Migration: pass the member.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **enums** `testoperations.throughput:NonCompletionSide` (`ENDPOINT`, `LOCAL_RECEIVER`,
  `UNKNOWN`) and `NonCompletionKind` (`ERROR_DOCUMENT`, `NO_COMPLETED_SESSION`) — replace the
  `Literal` aliases of the same names, with the same text values. Migration: none for a reader
  (`exc.which_side == "endpoint"` still holds); pass the member to `NonCompletion`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **protocol** `testoperations.throughput:MeasureFn` — the call shape of the `measure`
  parameters of `measure_path_rtt`, `measure_one_direction`, `measure_path_until` (and
  the private `_probe_flow`) (the flows and the three keyword-only timings), replacing
  `Callable[..., list[FlowThroughput]]`. Migration: none; a stand-in that takes those keywords
  fits.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **type alias** `testoperations.throughput:JsonValue` (`None | bool | int | float | str |
  list[JsonValue] | dict[str, JsonValue]`) — the recursive type of a parsed JSON value, as
  `json.loads` returns it; the element type of `iter_json_docs`. Migration: none.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.

#### Changed

- **operation** `testoperations.throughput:measure_external_path_until` — the
  `measure_flow` annotation narrows from `Callable[..., FlowThroughput]` to a call
  protocol: `(flow: ExternalFlow, /, *, duration_s: int, result_timeout_s: float,
  poll_interval_s: float) -> FlowThroughput`. Migration: a stand-in takes the flow
  (positional) plus the three keyword timings; the default is unchanged.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **operation** `testoperations.segmentation:build_deny_rule` — `scope` is now
  `DenyScope | str` and `proto` `RuleProtocol | str` (shape 1). A plain string
  naming a member warns (`DeprecationWarning`) and converts. The error for an
  unknown scope changes: it is the `coerce_enum` `ValueError` (`scope: 'vlan' is
  not one of ['host', 'subnet']`), still naming `scope`; an unknown `proto` is the
  same kind of `ValueError`, naming `proto`. The rule fills both port forms
  (`"any"` and the empty tuple). Migration: pass `DenyScope` and
  `RuleProtocol` members.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Segmentation deny scope); PR #73.
- **operation** `testoperations.iperf_generator:saturate_link(protocol)` — takes
  `TransportProtocol | str` (default `"udp"`, as released) and converts it at its boundary with
  `coerce_enum`: a plain `"udp"` / `"tcp"` the caller passes warns at the caller, a call that
  leaves `protocol` out does not; any other word is a `ValueError`. Migration:
  pass `TransportProtocol`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Host-tool and service vocabularies); PR #73.
- **operations** `testoperations.throughput:measure_concurrent_throughput` and
  `measure_external_flow` (and the operations built on them), `testoperations.netem_controller`
  `inject_blackout`, `inject_brownout`, `inject_latency_spike`, `inject_packet_storm` and
  `testoperations.sdwan:measure_failover_convergence` — call the new member names
  (`start_sender_session` with the window in bytes, `start_receiver_session`, `inject_event`)
  through `testoperations._renamed`, falling back to the released names; a driver with only
  the released names receives exactly the released call. With a new-name driver, a flow
  `window` that is not an iperf size raises `ValueError` before anything starts.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.
- **operation** `testoperations.iperf_client:start_iperf` — breaking for callers: gains the
  required keyword-only `host` (the address the sender connects to), returns an `IperfSession`
  (was `dict[str, Any]`), and takes `iperf_client: IperfClient` and `iperf_server: IperfServer`
  (were `Any`). The released operation called `start_sender` / `start_receiver`, which no
  capability protocol declares and no released implementer implements, and it could not name
  the receiver's address; it now calls `start_receiver_session`
  / `start_sender_session` (or the released `start_traffic_receiver` / `start_traffic_sender` on
  a driver that has only those). `ip_version` is `IpFamily | int` (default `4`, as released): `4` and
  `6` are accepted as numbers, any other value is a `ValueError` (released: passed through).
  Migration: pass `host=`; read the record's fields.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **operation** `testoperations.iperf_client:sender_life_record(iperf_client)` — typed
  `IperfClient` (was `Any`); behaviour unchanged.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **operation** `testoperations.homing:verify_home` — returns a `HomeVerification` (was
  `dict[str, object]`); the released keys still read through it with a `DeprecationWarning`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **operation** `testoperations.iperf_generator:saturate_link` — returns a `FlowPair` (was
  `dict[str, str]`); the released keys still read through it with a `DeprecationWarning`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **operation** `testoperations.netem_controller:apply_preset(preset_name)` — takes
  `NetemPreset | str` (shape 1). A plain string naming a preset warns and converts. The error
  for an unknown name is the `coerce_enum` `ValueError` (`apply_preset(preset_name): 'x' is not
  one of [...]`), not `unknown preset 'x'; available: [...]`. Migration: pass `NetemPreset`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **class** `testoperations.throughput:NonCompletion` — `which_side` and `what` take
  `NonCompletionSide | str` and `NonCompletionKind | str` (shape 1): a plain string naming a
  member warns and converts, any other word is a `ValueError`; the attributes are the enum
  members (equal to the released text). The message text is unchanged. Migration: pass the
  members.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **function** `testoperations.throughput:iter_json_docs` — returns
  `list[dict[str, JsonValue]]` (was `list[Any]`): each document is a JSON object, and
  `JsonValue` (new, in the same module) is the recursive type of a parsed JSON value. A caller
  indexing into a document narrows each nested value first.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **type alias** `testoperations.throughput:JsonObj` — `Mapping[str, JsonValue]` (was
  `Mapping[str, object]`): a parsed JSON object, typed over the recursive JSON value. A value
  of the alias still passes where `Mapping[str, object]` is expected; a caller that passes a
  `Mapping[str, object]` where `JsonObj` is expected narrows its values first.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.

#### Deprecated

- **parameter** `testoperations.segmentation:build_deny_rule(scope, proto)` as a plain `str` —
  deprecated. Replacement: `DenyScope`, `RuleProtocol` (narrows to the enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testoperations.netem_controller:apply_preset(preset_name)` as a plain `str` —
  deprecated. Replacement: `NetemPreset` (narrows to the enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md`;
  register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testoperations.throughput:NonCompletion(which_side, what)` as a plain `str` —
  deprecated. Replacement: `NonCompletionSide`, `NonCompletionKind` (narrows to the enum). Earliest
  removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **parameter** `testoperations.iperf_generator:saturate_link(protocol)` as a plain `str` —
  deprecated. Replacement: `TransportProtocol` (narrows to the enum). Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.
- **member** reading `testoperations.iperf_client:IperfSession`, `testoperations.homing:HomeVerification`
  or `testoperations.iperf_generator:FlowPair` as the released dict
  (indexing, `get`, `in`, `len`, `keys`, `items`, `values`, iteration, `==` a dict, `as_dict()`) —
  deprecated. Replacement: the record's fields; the mapping access is removed. Earliest removal: the first release on or after 2027-04-15, six months after 0.13.0.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md`; register `packages/testprotocols/DEPRECATIONS.md`; PR #73.

#### Fixed

- **operation** `testoperations.http_server:start_http_server` — the default `ip_version`
  was `"ipv4"`, which the released implementers rendered as `webfsd -ipv4`; the server
  command takes `-4` / `-6`. The default is now `"4"` and `ip_version` is documented as `"4"`
  or `"6"`. A caller that passed `"ipv4"` / `"ipv6"` explicitly reaches the same bug and
  should pass `"4"` / `"6"`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Host-tool and service vocabularies); PR #73.
- **operation** `testoperations.netem_controller:inject_latency_spike(latency_ms)` — the
  released drivers read a spike's latency as `spike_latency_ms`, so the value was ignored (they
  applied their 500 ms default). With a driver that implements `inject_event` it takes effect;
  an old-name driver still receives the released call (and still ignores it).
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #73.
- **operation** `testoperations.pcap_capture:tcpdump` — typed `PcapCapture` (was `Any`) and
  calls `start_tcpdump(interface, None, output_file=fname, additional_filters=filters or "")`,
  stopping the capture with the process id the start returned. The released operation called
  `start_tcpdump(fname, interface, ...)` (the file name as the interface) and
  `stop_tcpdump(fname)`, which does not match the protocol's signature.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.

#### Consumer action

- **operation** `testoperations.iperf_client:start_iperf` — every caller passes the new required
  keyword-only `host=` (the address the sender connects to: the receiver's address); a call
  without it raises `TypeError`. Read the returned `IperfSession`'s fields rather than the
  released dict keys. Migration: `start_iperf(client, server, port, host="<receiver address>")`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #73.
- **operation** `testoperations.http_server:start_http_server(ip_version)` — the default
  changed from `"ipv4"` to `"4"` (the server command takes `-4` / `-6`; see *Fixed*). A caller
  that relied on the default and passed the value on as text sees `"4"`; one that passed
  `"ipv4"` / `"ipv6"` explicitly should pass `"4"` / `"6"`.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Host-tool and service vocabularies); PR #77.
- **operation** `testoperations.netem_controller:inject_packet_storm(duplicate_percent)` — the default
  changed from `100.0` to `None` (duplication not requested; see *Added* for `loss_percent`).
  A new-name driver is asked for duplication only when the caller passes it; an old-name
  driver still receives the released `duplicate_percent=100.0`. A caller that relied on the
  released default passes `duplicate_percent=100.0` to ask for duplication.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (Host-tier records); PR #77.
- **operation** `testoperations.pcap_capture:tcpdump(pcap_capture)` — the parameter is typed
  `PcapCapture` (was `Any`). A caller passing an object that lacks the `PcapCapture` members
  fails type checking; migration: pass a `PcapCapture` implementer.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #77.
- **operation** `testoperations.throughput:measure_path_rtt(measure)`,
  `testoperations.throughput:measure_one_direction(measure)` and
  `testoperations.throughput:measure_path_until(measure)` — the `measure` parameter is typed
  `MeasureFn` (was `Callable[..., list[FlowThroughput]]`). A stand-in that does not take the
  flows and the three keyword-only timings (`duration_s`, `result_timeout_s`,
  `poll_interval_s`) fails type checking; migration: give the stand-in those keywords.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #77.
- **enums** `testoperations.throughput:NonCompletionSide` and
  `testoperations.throughput:NonCompletionKind` — now `StrEnum` classes (were `Literal` aliases
  of the same names), with the same text values. A caller that used either name as an
  annotation for a plain string, or as a `Literal` in its own type, uses `str` or the enum;
  reading `exc.which_side == "endpoint"` still holds. Migration: pass the member.
  Proposal `docs/proposals/2026-10-05-precise-types.md` P12;
  design `docs/architecture/precise-types-design.md` (testoperations: typed records); PR #77.

## [0.12.1] — 2026-09-09

### testprotocols

- no API change (version bump only)

### testoperations

#### Added

- **operation** `testoperations.homing:set_subnet_advertised` — flip one
  overlay subnet's advertise flag in place over the whole-replace
  site-to-site VPN configuration: an existing entry keeps its position and
  takes the flag, an absent entry is appended on advertise and left absent
  on withdraw, role and hubs pass through; exact-string subnet match; no
  write when the rebuilt configuration equals the one read.
  No proposal; PR #28.

## [0.12.0] — 2026-09-05

### testprotocols

#### Breaking for driver authors

- **model field** `testprotocols.models:VlanConfig.reserved_ranges` —
  `list[tuple[str, str]]` becomes `list[ReservedRange]`. Migration: readers
  build `ReservedRange(r["start"], r["end"], r.get("comment", ""))`;
  writers emit `{"start": r.start, "end": r.end, "comment": r.comment}`,
  supplying a label where the management plane requires one.
  No proposal; PR #27.
- **model field** `testprotocols.models:InterfaceDhcpConfig.reserved_ranges`
  — the same retype and migration as `VlanConfig.reserved_ranges`.
  No proposal; PR #27.
- **boundary-view member**
  `testprotocols.network_attachment:NetworkAttachment.test_interface` — new
  mandatory read-only property: the name of the endpoint's leg on the test
  segment, as the endpoint's own `IpInterface` keys it; `""` when there is
  no test leg. Migration: implement it on every `NetworkAttachment` view
  before bumping the pin; consumers replace structural reads of the
  attribute. No proposal; PR #27.

#### Added

- **model** `testprotocols.models:ReservedRange` — a reserved DHCP range
  with its label: `start`, `end`, `comment=""`. No proposal; PR #27.
- **capability protocol** `testprotocols.held_prefixes:HeldPrefixes` — a
  testbed instrument holds a caller-supplied `host/prefixlen` on a
  loopback-class interface it allocates (`hold` / `release` / `held`,
  address-keyed, idempotent); holding is not advertising.
  No proposal; PR #27.

### testoperations

- no API change (version bump only)

## [0.11.3] — 2026-08-30

### testprotocols

#### Breaking for driver authors

- **archetype member**
  `testprotocols.devices.client:QoeMeasurementClientDevice.http_client` —
  the QoE measurement client archetype composes `http_client: HttpClient`,
  as both sibling client archetypes already do. Migration: wire an
  `HttpClient` implementation on every driver of this archetype before
  bumping the pin. No proposal; PR #26.

#### Added

- **capability protocol** `testprotocols.packet_injector:PacketInjector` —
  put caller-supplied bytes on the wire (`emit_signature`; `port` required
  for TCP and UDP, `None` for portless transports) and replay a
  caller-supplied capture (`replay_pcap`); a substrate capability, distinct
  from a device-under-test threat-prevention subsystem.
  No proposal; PR #26.
- **model** `testprotocols.models:EmitResult` — the normalized result of
  `PacketInjector.emit_signature`. No proposal; PR #26.
- **model** `testprotocols.models:ReplayResult` — the normalized result of
  `PacketInjector.replay_pcap`. No proposal; PR #26.

### testoperations

- no API change (version bump only)

## [0.11.2] — 2026-08-23

### testprotocols

- no API change (version bump only)

### testoperations

#### Added

- **operation** `testoperations.waiting:await_reachability` — the
  result-returning sibling of `wait_for_reachability`: returns a
  `ReachabilityAwait` carrying what the probe actually read and the poll
  loop's bounds, never an echo of the expectation on budget expiry;
  `wait_for_reachability` is unchanged. No proposal; PR #25.
- **model** `testoperations.waiting:ReachabilityAwait` — the probe's last
  reading (`reachable`) plus the poll loop that found it: `elapsed_s`,
  `polls`, `poll_interval_s`, `not_converged_at_s`. No proposal; PR #25.
- **operation** `testoperations.segmentation:derive_decoy_target` — derive
  an inert deny target from a documentation range, with a fail-closed
  non-collision check against the caller's in-use CIDRs; returns a
  `DecoyDerivation`, assertion-free. No proposal; PR #25.
- **model** `testoperations.segmentation:DecoyDerivation` — a derived
  decoy deny-target (`subnet`, its first-host `host`) plus `collisions`,
  the in-use CIDRs it overlaps; empty means safe. No proposal; PR #25.
- **constant** `testoperations.segmentation:DECOY_RANGE` — the fixed
  RFC 5737 TEST-NET-2 range (`198.51.100.0/24`) `derive_decoy_target`
  derives its decoy target from; reserved for documentation, never
  routable in a production overlay. No proposal; PR #25.

## [0.11.1] — 2026-08-22

### testprotocols

- no API change (version bump only)

### testoperations

#### Added

- **operation**
  `testoperations.throughput:measure_concurrent_throughput_with_retry` — an
  engine over the one-shot `measure_concurrent_throughput` that re-runs the
  whole overlapping flow set on fresh ports when the caller's `retry_when`
  predicate accepts a `NonCompletion`, within a budget; the default
  `retry_when=None` never retries. `measure_concurrent_throughput` stays
  one-shot. No proposal; PR #24.

## [0.11.0] — 2026-08-12

### testprotocols

- no API change (version bump only)

### testoperations

#### Added

- **operation** `testoperations.marking_observation:observe_flow_dscp` —
  per-flow DSCP histograms (`{flow: {dscp: frames}}`) over one shared
  capture window at a capture vantage, flows selected by `FlowSelector`
  (fail-loud at construction); on an encapsulated vantage the outer header
  wins. No proposal; PR #22.
- **model** `testoperations.marking_observation:FlowSelector` — one
  observed flow selected by on-wire address facts (`dst_host`,
  `src_host`, `protocol`, `dst_port`); fail-loud at construction on an
  inconsistent host or port/transport combination. No proposal; PR #22.

## [0.10.0] — 2026-08-11

### testprotocols

#### Breaking for driver authors

- **protocol member**
  `testprotocols.iperf_client:IperfClient.start_traffic_sender` — gains
  `datagram_bytes: int | None = None` (a fixed on-wire datagram size) and
  `report_interval_s: int | None = None` (periodic interval reports);
  absent means no flag and unchanged behaviour. Migration: implementers add
  both parameters; callers need no change. No proposal; PR #20.

### testoperations

- no API change (version bump only)

## [0.9.0] — 2026-08-10

### testprotocols

#### Breaking for driver authors

- **archetype member**
  `testprotocols.devices.sdwan:SdwanApplianceDevice.uplink_ports` — the
  SD-WAN appliance archetype composes `uplink_ports: UplinkPorts`.
  Migration: provide an `UplinkPorts` view on every driver of this
  archetype. No proposal; PR #19.
- **protocol member**
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_sla_policies`
  — read-back for the SLA-policy write/remove pair. Migration: implement it
  on every `SdwanPolicyManager`. No proposal; PR #19.
- **protocol member**
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.get_uplink_selection_settings`
  — the scalar half of the uplink-selection surface, read as one
  `UplinkSelectionSettings` snapshot. Migration: implement it on every
  `SdwanPolicyManager`. No proposal; PR #19.
- **protocol member**
  `testprotocols.sdwan_policy_manager:SdwanPolicyManager.set_active_active_vpn`
  — the matching write. Migration: implement it on every
  `SdwanPolicyManager`. No proposal; PR #19.
- **protocol member**
  `testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_path_metrics` —
  observed overlay path quality per local uplink, distinct from the
  underlay probe metrics of `Router.get_wan_path_metrics`. Migration:
  implement it on every `SiteToSiteVpn`. No proposal; PR #19.

#### Added

- **boundary view** `testprotocols.uplink_ports:UplinkPorts` — a WAN edge's
  declared uplink-to-switch-port wiring; the switch's placement ports stay
  the write authorization. No proposal; PR #19.
- **model** `testprotocols.uplink_ports:UplinkPortRef` — one uplink's
  switch-port reference in `UplinkPorts`. No proposal; PR #19.
- **model** `testprotocols.models.sdwan_appliance:UplinkSelectionSettings`
  — the uplink-selection scalars read and written by
  `SdwanPolicyManager`. No proposal; PR #19.

### testoperations

#### Added

- **operation** `testoperations.path_placement:count_signature_on_path` —
  count frames of one packet-size signature on a wire vantage.
  No proposal; PR #19.
- **model** `testoperations.path_placement:SizeBand` — an inclusive
  on-the-wire frame-length band (`min_bytes`, `max_bytes`) identifying one
  stream by its packet-size signature. No proposal; PR #19.
- **operation** `testoperations.path_placement:locate_streams_by_size` —
  locate each stream's path by its size signature, one shared window across
  paths. No proposal; PR #19.
- **operation** `testoperations.path_placement:await_stream_on_path` — a
  caller-anchored bounded await returning a `ConvergenceRecord`; the budget
  verdict stays with the caller. No proposal; PR #19.
- **model** `testoperations.path_placement:ConvergenceRecord` — the
  recorded outcome of one bounded placement await: `elapsed_s`,
  `converged`, and the full `samples` trace of `(elapsed_s, located_path)`
  polls; facts only, no verdict. No proposal; PR #19.
- **operation** `testoperations.iperf_client:sender_life_record` — parse a
  stopped sender's interval reports into a `SenderLifeRecord` (intervals,
  gaps, total bytes). No proposal; PR #19.
- **model** `testoperations.iperf_client:SenderLifeRecord` — a stopped
  sender's life parsed from its interval reports: `intervals`, `gaps`
  (transmission holes), `total_bytes`; the end-of-run summary line is
  excluded from all three. No proposal; PR #19.
