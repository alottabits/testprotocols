# Proposal: harmonisation — one shape per shared concept across the four archetype sets

| Field | Value |
| --- | --- |
| Date | 2026-12-02 |
| Use case | `—` (maintainer-originated, no consumer use-case id) — one shape for each concept the four verified archetype sets share, so that a consumer migrates once and a driver author finds one rule |
| Round | 2 |
| Status | `accepted with conditions` |

## Scope

Four archetype sets are now public and verified against the reference corpus: the CPE
gateway (5 reference families), the SD-WAN appliance (5), the managed switches (14
columns, seven L2 and seven L3, where the five shared-plane L3 columns reuse their L2
twin's management plane) and the managed router (8). Each verification was run
shape-neutral: where a shared member or record did not fit a family, the reference driver
filled a sentinel, refused the value or the member, and recorded the finding instead of
changing the archetype. This proposal decides, once, what the shared surface says for
each finding that recurs.

**Why now.** The maintainer decided on 2026-12-02 that no release is cut before this
proposal lands, and that 0.14.0 carries it. Everything on `main` that 0.13.0 did not ship
is *unreleased*, and this proposal changes it by amending its changelog row, with no
deprecation; only what `v0.13.0` carries is *released* and takes the placement ladder's
rung-5 path. Releasing first would turn the changes to unreleased surface (P1, the
`BridgeConfig` part of P6, the unreleased docstrings below) into six-month deprecations of
members nobody has used yet. So:

- a consumer migrates **once**: every contract change here lands in 0.14.0, the release
  that already carries the CPE gateway's and the managed router's breaking rows, and the
  deprecations it adds are removed in the same later release as the rows 0.13.0
  announced (see "Release and migration");
- a driver author finds one rule for absence, refusal, scope and asynchronous reads,
  stated in the public text (see "Driver-facing rules and text"), instead of each
  verification's convention;
- the reference corpus stays the proof: every item is implemented in every reference
  driver of the sets that compose its capability before the `feat:` PR merges
  (question 7, corpus impact).

Each item's Mechanism follows the release status of what it changes, checked against the
tag `v0.13.0`. Item ids P1 to P6 and P8 to P10 are cited by the later `fix:` and `feat:`
PRs; P7 is closed (below). Member, field and enum names are exact.

## Standing after the managed-router merge

The managed-router PR (#66) already landed part of what this review set out to do. What is
left, and how:

| Item | Landed with PR #66 | Still to do here | Surface at `v0.13.0` | Mechanism for what is left |
| --- | --- | --- | --- | --- |
| P1 `DeviceInfo` | the router archetype composes the six-member record | `manufacturer`, `serial_number` become `str \| None`; one `oui` rule and one text form; the identity decision of the router and CPE gateway designs changes with it | unreleased (the five members beside `model`) | amend the unreleased contract (changelog row rewritten, no deprecation) |
| P2 absence sentinels | `RouteEntry.gateway`, `interface`, `metric`; the NAT rules' `uplink`; `DhcpLease`, `DhcpLeaseObservation`, `VpnPeerStatus`; the `"any"` address texts (register rows on `main`) | `LinkHealthReport`, `RedundancyGroup`, `PortStatusEntry`, `OspfConfig.router_id`, `EventLogEntry.hostname` | released | announced narrowing, as the rows PR #66 added |
| P3 `Telemetry.boot_time` | — | all | new field on a released record | defaulted field |
| P4 `VlanConfig` relay and parent interface | — | all | new fields on a released record | defaulted fields |
| P5 `RouteOrigin` | — | all | released open enum | extend (new members) |
| P6 `StpMode.OFF` | — | all; the `BridgeConfig.stp_mode` sentences | `StpMode` released; `BridgeConfig` unreleased | extend (a new member, a new input of a released write); amend `BridgeConfig` |
| P7 `SwitchAclRule` ports | all: the typed twins, their register rows, the `testoperations.pairs` readers; beyond it, `SwitchAcl` deprecated for `AccessLists` | nothing | — | closed |
| P8 `SwitchQos` reads | — | all | released protocol | extend |
| P9 `SyslogServer`, `SyslogRole` | the readback sentence on `SyslogConfig` | the module move | released names, re-exported | move, no contract change |
| P10 `ProcessInfo` | — | `cpu_time` becomes `timedelta \| None` | released record | no-period exception |
| rules i to iv | stated member by member in the router design and in many docstrings | one public statement; rule ii's ordering and its before-any-write promise with the corpus alignment | text | `fix:` PR; those two rule ii sentences, `feat:` PR |
| readback sentences | `Bgp`, `Ospf`, `SyslogConfig` | `GatewayRedundancy`, `StaticRoutes` | text | `StaticRoutes`, `fix:` PR; `GatewayRedundancy`, `feat:` PR |

**P7 is closed.** `SwitchAclRule.src_ports` and `dst_ports`, their register rows and the
`testoperations.pairs` readers are on `main` (PR #66), which also deprecated `SwitchAcl`
for `AccessLists`. Nothing is proposed for it; the `GAPS.md` 2026-10-05 line on
`SwitchAclRule` port text is closed as done by the `fix:` PR. The `RouteEntry` and NAT
`uplink` half of P2 is done too, and its register rows stand as PR #66 wrote them.

## Items

### P1 — model `DeviceInfo`: one six-member record, absence is `None`, one `oui` form

**Item**: `P1`, model (the `DeviceInfo` capability protocol's five members beside
`model`, all unreleased).

**Need**: `DeviceInfo.manufacturer` and `serial_number` are `str` on `main` and their
changelog row tells a driver to raise `NotSupportedError` where the device publishes no
such field, while `oui` and `hardware_version` are `str | None` with `None` for the same
absence. A test that reads the record across sets meets two conventions for one fact.
`oui` is filled in two text forms today and from sources of different standing: a
published OUI field, a base MAC address, a device MAC a controller API presents, and in
some columns an interface's current address, which an operator can set.

P1 changes a recorded decision of the managed-router design
(`docs/architecture/managed-router-protocol-design.md`): section 6, "Modelling decisions",
the `DeviceInfo` paragraph ("a property whose field the family does not print raises the
unsupported case (`manufacturer`, `serial_number`)"), and section 8, "Driver-facing
neutrality notes", the identity note ("no family prints an OUI, so `oui` is `None` on all
eight, and nothing is derived from a printed MAC address"). The design names a test as the
trigger that would overturn the first passage; P1 overturns both on other grounds: the
maintainer ruled on 2026-12-02 what `oui` means (the vendor-assigned identifier, of which
a base MAC the vendor assigned is a published form), three router families print such a
base or chassis address, and the members are unreleased. It is the one router decision
this proposal changes. The same change applies to the CPE gateway design
(`docs/architecture/cpe-gateway-protocol-design.md`, section 6, "The generic introductions
— identity, lifecycle, configuration transfer": "both properties raise the unsupported
case there"; and section 8, "Lossy mappings as built", whose line for one gateway
column takes the OUI from "the first three octets of the first Ethernet port's MAC", the
settable source P1 retires). The `feat:` PR records the change as a dated design delta in
each of the two documents. The L2, L3 and SD-WAN appliance design documents carry the
raising `manufacturer` only in their verification records, which stay as history and gain
the dated paragraph described under "Reference implementations".

**Proposed design**:

- `manufacturer: str | None` and `serial_number: str | None`, `None` where the family
  publishes no such field, as `oui` and `hardware_version` already read. Neither member
  raises for an unpublished field. A family whose management plane the driver cannot
  reach at all still raises the unsupported-capability error from every member, `model`
  included, as it does today.
- `oui`, the rule the maintainer set: **the vendor-assigned identifier, six upper-case
  hexadecimal digits; a published OUI field, or the first three octets of the base
  (chassis, burned-in) MAC the family prints; `None` otherwise; never an address an
  operator or hypervisor can set.** No separators: a driver that reads a field or an
  address in another form (colons, dashes, lower case) normalises it.
- The proposal reads that rule as a source order, in which the third step is the
  drafter's and is asked to be confirmed (see the last section):
  1. a published OUI field;
  2. the address the vendor's own documentation calls the base, chassis or system MAC;
  3. where the family prints neither, and only on hardware the vendor itself builds: a
     burned-in address the family prints as permanent and read-only (the
     lowest-numbered port's), or the device MAC a controller API presents as the
     device's identity; the driver states beside its cited source that the identifier
     is inferred.
  It is never the current, settable address of an interface. It is `None` on a virtual
  platform, whose addresses the hypervisor assigns, and on a software image running on
  third-party hardware, where a port's burned-in address is the interface maker's
  assignment, not the vendor's.
- The `DeviceInfo` docstring states the rule; the unreleased *Breaking for driver
  authors* row is rewritten (implement the five members; `None` where the family
  publishes no field).

**Mechanism**: extend
The five members are the unreleased *Breaking for driver authors* row of 0.14.0, an
`extend` of `DeviceInfo`; this item amends that unreleased contract (the changelog row is
rewritten, no deprecation, no register row). No lower rung fits: the members already
exist, and their return types change.

**Placement**: promote (maintainer change) — `testprotocols.device_info`; a dated design
delta in the managed-router and CPE gateway design documents (above), in the `feat:` PR.

**Affected**: the archetypes that compose `DeviceInfo`: `CpeGatewayDevice`,
`SdwanApplianceDevice`, `L2Switch` (and through it `L3Switch`, `L3SwitchRouted`) and
`ManagedRouterDevice`; all 32 reference columns implement it (5 gateway, 5 appliance, 14
switch, 8 router). Reference drivers that change: 22 columns whose `manufacturer` or
`serial_number` raises today return `None` (1 gateway, 5 appliance, 10 switch, 6 router;
one router family raises `serial_number` only on hardware not of its vendor's make, where it
returns `None`); the one switch column with no reachable management plane keeps raising
from every member. 12 switch columns change the `oui` text form from colon-separated lower
case to six upper-case digits. 4 columns that read an interface's address today (1 of them
verified settable, 3 whose current-or-burned-in status their sources leave open) change to
a source of the rule or return `None`. The router columns read `oui` where step 2 gives
one (3 families with a vendor text that says so) or step 3 does on the vendor's own
hardware; today all 8 return `None`. Virtual platforms (a virtual appliance edge, a
virtual router) return `None`. `testoperations` reads no `DeviceInfo`.

**Neutrality evidence**:
- `manufacturer` is published on 4 of 5 gateway families (FRITZ!OS `NewManufacturerName`,
  prplOS, RDK-B, and RouterOS as its platform word), 0 of 5 appliance families, 3 of 14
  switch columns (Arista CCS-720D and CCS-720XP, Aruba CX 6300) and 3 of 8 router families
  (HPE Comware 7, Huawei VRP, MikroTik RouterOS). A serial number is absent on 3 switch
  columns (UniFi Pro 48 and Pro Max print none, a classification not yet verified; Aruba
  Instant On 1960 shows one only in its web UI, which no published plane reaches) and on
  RouterOS routers that are not RouterBOARD hardware.
- `oui` from a published field on 3 columns: FRITZ!OS (TR-064 `GetInfo`
  `NewManufacturerOUI`), prplOS and RDK-B (`Device.DeviceInfo.ManufacturerOUI`).
  Derived from a MAC on 18 columns, `None` on 10, raising on 1. The 18 read: a base
  address the vendor names so on 7 (Arista EOS `show version` system MAC address,
  Aruba AOS-CX `base_mac_address`, Catalyst IOS-XE `show version` "Base Ethernet MAC
  Address", Juniper `show chassis mac-addresses` "Public base address"); a controller
  API's device MAC on 7 (Meraki MX, MS225, MS355 `GET /devices/{serial}` `mac`; Omada
  `getSwitchInfo` `mac`; UniFi `getDeviceDetails` `macAddress`; Arista SD-WAN
  (VeloCloud) `selfMacAddress`, where a virtual edge's address is the hypervisor's); an
  interface's address on 4 (RouterOS gateway, the first Ethernet port's `mac-address`,
  configurable, beside a read-only `orig-mac-address`; FortiGate and FortiSwitch, an
  interface `mac` whose current-or-permanent status the API reference leaves open, beside
  FortiOS `get hardware nic` `Current_HWaddr` (changeable) and `Permanent_HWaddr`
  (burned in); Prisma SD-WAN, an interface status `mac_address`).
- Router families: an address the vendor text calls base or chassis is published on 3 of
  8 (Juniper Junos OS `show chassis mac-addresses` "Base address of the MAC addresses
  allocated to this router or switch"; Nokia SR OS `show chassis` "Base MAC address —
  The base chassis Ethernet MAC address"; Cisco IOS-XE `show diag all eeprom details`
  "Chassis MAC Address", read on the ISR 4000 configuration guide). A MAC is printed
  without being called base on 3 (HPE Comware 7 `display device manuinfo`
  `MAC_ADDRESS`, a factory-written label per slot; Ekinops OneOS6
  `show product-info-area` `mac0` to `mac15`; Huawei VRP `display bridge mac-address`
  "System bridge MAC address", whose reference page did not render when read). Fortinet
  FortiOS and MikroTik RouterOS print burned-in addresses per port only; Fortinet's own
  description of `Permanent_HWaddr` is an address "programmed by the NIC manufacturer",
  and RouterOS also runs on x86 hardware of other makers, which is why step 3 is limited
  to the vendor's own hardware. No Fortinet statement was found that its hardware's port
  addresses carry Fortinet's own OUI, so the step-3 source of the FortiGate column and
  the FortiOS router family is unverified. One Fortinet example points that way: the
  community tech tip "Verifying physical and HA Virtual MAC addresses of FortiGate
  interfaces" shows a standalone unit's `Permanent_HWaddr` inside the IEEE MA-L block
  `00-09-0F` assigned to Fortinet; an example is not a statement. Virtual routers (Cisco Catalyst 8000V, Juniper vSRX,
  MikroTik CHR, FortiGate-VM) take their addresses from the hypervisor.
- `hardware_version` is read on 16 columns, `None` on 15, raising on 1; it needs no change.

### P2 — model absence sentinels in five released records, announced as `… | None`

**Item**: `P2`, model (fields of `LinkHealthReport`, `RedundancyGroup`, `PortStatusEntry`,
`OspfConfig`, `EventLogEntry`).

**Need**: Five released records carry a value with no form for "the family publishes no
such value", so drivers fill a stand-in a reader cannot tell from a real value: a loss of
`0.0` where no sample exists, a counter of `0` where the family has no such counter, an
empty virtual address on a group that prints none, an empty router id where the device
chooses or publishes none, an empty host name on a log entry that carries none. Question
9 states the precise form: an absent value is `X | None`, never a sentinel. PR #66
announced the same narrowing for `RouteEntry` and the NAT rules' `uplink`; the records
below are the ones this proposal announces. `EventLogEntry.hostname` is among them because
the trigger of its `GAPS.md` entry (2026-10-22, "a second archetype that composes
`DeviceHealth` on a family without a host in its log lines") is met: the managed router
composes `DeviceHealth`, and 4 of its 8 reference families print no host in their log
lines.

**Proposed design**:

- `LinkHealthReport.loss_percent: float` to `float | None` (no sample);
  `route_installed` and `sla_compliant: bool` to `bool | None` (the plane publishes no
  such flag or verdict).
- `RedundancyGroup.virtual_ip` and `interface: str` to `str | None`. On a read, `None` is
  a group that prints no address, or a pair whose standby member holds none. On a write
  (`GatewayRedundancy.set_group`), `None` writes a group holding no virtual address, or
  no interface, where the family can hold one, and is refused per value elsewhere (rule
  i). Until removal the empty text carries both meanings. Both meanings are stated in the
  `RedundancyGroup` `Deprecated:` sentence.
- `PortStatusEntry.rx_errors`, `tx_errors`, `rx_discards`, `tx_discards: int = 0` to
  `int | None = None` (no counter of that kind).
- `OspfConfig.router_id: str` to `str | None` (`""` today and `None` later: the device
  chooses or publishes none; a device that chooses one reports it on read).
- `EventLogEntry.hostname: str` to `str | None`: `None` where the log line carries no
  host. A driver never substitutes the device's own name: the field reports the host the
  entry itself carries, a name the driver adds from the device's configuration is not
  read from the entry, and a reader that needs the device's name has it from the
  inventory. Until removal it writes `""` there, and at removal `None`. The docstring
  says so.
- In 0.14.0 the annotations and defaults do not change. Each record's docstring gains the
  `Deprecated:` sentence, in the form of the `RouteEntry` one on `main`
  (`models/wan_edge.py`): the sentinel, its meaning until removal, the future type, and
  "Removal not before the first release 6 months after the release that deprecates it."
  For the two `bool` fields, which hold no sentinel, the sentence says what a family that
  publishes no flag or verdict fills until removal: the value it derives from the uplink's
  up state; which families do so is a stated gap in the SD-WAN appliance design's
  verification record. The register gets one row per record (kind `field`,
  `next release` / `next release + 6 months`, filled by the release), and a *Deprecated*
  changelog entry lists exactly those rows.
- At the removal release the annotations (and the `PortStatusEntry` defaults) change and
  drivers write `None`. Nothing in 0.14.0 lets a driver return `None` for these fields.

**Mechanism**: deprecate
An announced narrowing, the 0.13.0 form for an absence sentinel in a released field
(`DEPRECATIONS.md`, the `NatRule`, `L3Rule` and `LinkStatus` rows), and the form PR #66
used for `RouteEntry`, whose `0` metric is announced although `0` is also a real metric.
The field keeps its released type for the period, so no driver or reader breaks in 0.14.0,
and each record changes on one timeline, which the maintainer chose for every field that
has a sentinel. The no-period exception (`docs/architecture/precise-types-design.md`)
would be available for a field no reviewed family can report: the `PortStatusEntry`
counters a family does not publish are the case closest to its one recorded instance,
`WifiRadioStats.tx_retries` and `tx_failed`. It is not taken: no family refuses a member
because of one of these fields today, a driver keeps filling the released form through the
period, and the consumer then sees one change, at the removal release. P10 differs in that
respect (see there). The maintainer confirmed this for the two `bool` fields (last section).

**Placement**: promote (maintainer change) — `testprotocols.models` (`wan_edge.py`,
`switch_routing.py`, `switch.py`, `device_management.py`); `DEPRECATIONS.md`; `GAPS.md`
closes the 2026-10-23 `loss_percent`, 2026-10-24 `PortStatusEntry` and 2026-10-22
`EventLogEntry.hostname` entries, each recording its register row.

**Affected**:
- `LinkHealthReport` is returned by `Router`, which `SdwanRouterDevice` and
  `SdwanApplianceDevice` compose (5 appliance reference families).
- `RedundancyGroup` by `GatewayRedundancy` (`L3Switch`, `ManagedRouterDevice`; the 7 L3
  switch columns and the 8 router families).
- `PortStatusEntry` by `PortStatus` (`L2Switch` on 14 columns, `CpeGatewayDevice`,
  `ManagedRouterDevice` on 8); 2 of the 5 gateway families fill `0` for counters they do
  not read (Neutrality evidence).
- `OspfConfig` by `Ospf` (`L3Switch`, `ManagedRouterDevice`; the 7 L3 switch columns and
  the 8 router families).
- `EventLogEntry` by `DeviceHealth.read_log_entries` (`CpeGatewayDevice`,
  `ManagedRouterDevice`; 5 gateway and 8 router families) and the released
  `DeviceManagement` (`CpeDevice`, itself deprecated).

Drivers change nothing in 0.14.0 beyond the four alignments noted under "Reference
implementations". The one switch column that refuses a written router id refuses a
non-empty one per value, as today. `testoperations` reads none of the five records.

**Neutrality evidence**:
- `LinkHealthReport`: all 5 appliance families fill `loss_percent` with `0.0` where no
  probe sample exists and read `route_installed` from the uplink's up state; 4 of 5
  publish no SLA verdict (Meraki MX, Catalyst SD-WAN, Prisma SD-WAN, Arista SD-WAN
  (VeloCloud)), while FortiGate's SD-WAN health check reports one.
- `RedundancyGroup`: an empty address or interface on 4 switch columns (Meraki MS355 warm
  spare, both fields; Juniper EX4400, Aruba CX 6300, Catalyst 9300 where a group prints
  no virtual address) and on 2 of 8 router families (MikroTik RouterOS, a VRRP interface
  holding no address; Nokia SR OS, a `backup` with an empty list).
- `PortStatusEntry`: `0` for an unpublished counter on 7 switch columns of 4 families
  (UniFi Pro 48 and Pro Max, all four counters; Meraki MS225 and MS355, all four;
  Catalyst 9200L and 9300, receive discards; TP-Link Omada SG3452P, discards). Among the
  router families, 2 of 8 publish no discard counter (HPE Comware 7, Fortinet FortiOS), 3
  print drops where the model asks for discards (Juniper Junos OS, MikroTik RouterOS,
  Cisco IOS-XE) and fill the discard counters from those drops (Junos OS and RouterOS
  with a stated loss, IOS-XE without one, which gains the `lossy:` line as a corpus
  alignment), and 3 print discards (Ekinops OneOS6, Nokia
  SR OS, Huawei VRP). Among the gateway families, 2 of 5 read all four counters from
  published discard and error statistics (prplOS, RDK-B); OpenWrt reads the errors and
  fills the discard counters from its drop counters; FRITZ!OS publishes no error or
  discard counter and MikroTik RouterOS's driver reads none, both filling `0`.
- `OspfConfig.router_id`: `""` read where no router id is held on all 8 router families
  and on 5 switch columns (Meraki MS355 by design, Aruba CX 6300, Arista CCS-720XP,
  Catalyst 9300, Juniper EX4400); FortiSwitch 400 prints `0.0.0.0` for the same absence;
  Meraki MS355 has no router-id field and refuses a non-empty one per value.
- `EventLogEntry.hostname`: `""` on 3 of 5 gateway families (FRITZ!OS `GetDeviceLog`
  lines and RDK-B `Syslog.Entry.{i}` rows carry no host; prplOS fills `""`, its line
  format not checked), and on OpenWrt when its board host name cannot be read; OpenWrt
  and RouterOS otherwise substitute the device's name. Among the router families 0 of 8
  fill `""`: HPE Comware 7, Fortinet FortiOS, Juniper Junos OS and Huawei VRP print a host
  per entry; Cisco IOS-XE ("a buffered message prints none"), Ekinops OneOS6, MikroTik
  RouterOS and Nokia SR OS print none, and their drivers substitute the configured host
  name, identity or system name, which they stop doing at removal.

### P3 — model `Telemetry.boot_time`

**Item**: `P3`, model (`Telemetry`, released).

**Need**: `Telemetry.uptime_seconds` is `None` on every appliance family: none publishes
an uptime duration, but several publish the time the device last booted, which the record
cannot carry. A test that asks whether the device rebooted has no field to read there.

**Proposed design**: `Telemetry.boot_time: datetime | None = None`, added after the
released fields: the device's boot time, timezone-aware, where the plane publishes
one. `uptime_seconds` stays the duration where one is published. A driver fills whichever
the plane gives, and never computes one from the other with its own clock. The docstring
states both.

**Mechanism**: defaulted field
A new field with a default on a released record: existing drivers and readers are
unchanged. No lower rung fits: the record has no field for a point in time, and rung 1
(a driver filling `uptime_seconds` from the published boot time) fails because the boot
time is the observation a reboot test compares, and a derived duration depends on a clock
the plane does not publish.

**Placement**: promote (maintainer change) — `testprotocols.models` (`wan_edge.py`);
`GAPS.md` 2026-06-11 ("appliance health / online capability") gains an update: the
boot-time half is answered; whether the appliance composes `DeviceHealth` stays open.

**Affected**: `Router.read_telemetry`, composed by `SdwanRouterDevice` and
`SdwanApplianceDevice`; 3 appliance reference drivers fill the field, the other 2 leave it
`None`. The gateway and router sets publish the duration through
`DeviceHealth.get_seconds_uptime` and are not touched.

**Neutrality evidence**: 0 of 5 appliance families publish an uptime duration; 3 of 5
publish a boot time (FortiGate `/api/v2/monitor/web-ui/state` `utc_last_reboot`; Prisma
SD-WAN element status `last_rebooted_time`; Arista SD-WAN (VeloCloud) `systemUpSince`).
Catalyst SD-WAN's device list names an `uptime-date` field that is not yet verified; Meraki
MX publishes neither. All 5 gateway families and all 8 router families publish a duration.

### P4 — model `VlanConfig.relay_targets` and `VlanConfig.interface`

**Item**: `P4`, model (`VlanConfig`, released).

**Need**: `VlanConfig.dhcp_mode` admits `DhcpMode.RELAY`, but the record has no field for
the relay servers, so every appliance family refuses `RELAY` for want of a target. Some
appliance planes also bind a VLAN to a parent interface the record cannot name, so the
driver picks one by its own convention.

**Proposed design**:

- `VlanConfig.relay_targets: list[str] = field(default_factory=list)`, the relay server
  addresses, mirroring `InterfaceDhcpConfig.relay_targets`. `RELAY` with an empty list is
  a caller error (rule ii).
- `VlanConfig.interface: str | None = None`, the parent interface the VLAN is bound to,
  where the plane binds one. On a write, `None` is the driver's default LAN interface,
  which the driver states; a family that cannot bind the given interface refuses it per
  value. On a read, it is the name of the interface the plane binds, the default one
  included, and `None` only where the plane binds none. A VLAN written with
  `interface=None` therefore reads back with the default interface's name: the docstring
  states this normalisation.
- No test needs either field yet; the item is admitted at rung 3 only, as a field the
  findings name, and the maintainer chose to keep it.

**Mechanism**: defaulted field
Two new fields with defaults on a released record: existing drivers and readers are
unchanged, and a caller changes only where it passes `RELAY` with no relay targets, which
moves from `NotSupportedError` to `ValueError` (rule ii; a *Changed* changelog line). No
lower rung fits (the record has no field for either value).

**Placement**: promote (maintainer change) — `testprotocols.models`
(`sdwan_appliance.py`).

**Affected**: `ApplianceVlans`, composed by `SdwanApplianceDevice`; the 5 appliance
reference drivers (the relay where the plane publishes it, else a per-value refusal; the
interface where the plane binds one). A caller that passes `RELAY` with no relay targets
now gets a `ValueError` (rule ii); no reference family accepts `RELAY` today.
`testoperations.homing` takes a `VlanConfig` as a parameter and constructs none; it is
unchanged.

**Neutrality evidence**: all 5 appliance families refuse `RELAY` today for want of relay
servers (Meraki MX, Catalyst SD-WAN, FortiGate, Prisma SD-WAN, Arista SD-WAN
(VeloCloud)); 4 hold a relay the driver reads back (Catalyst SD-WAN `dhcpHelper`,
FortiGate, Prisma SD-WAN, VeloCloud). 3 bind the VLAN to a parent interface the driver
must choose: FortiGate (the first LAN-role interface), Prisma SD-WAN (a subinterface whose
tag the record cannot carry), Catalyst SD-WAN (the parent of a subinterface the service
VPN holds).

### P5 — model `RouteOrigin` grows `ISIS`, `RIP`, `AGGREGATE`

**Item**: `P5`, model (`RouteOrigin`, a released open enum).

**Need**: `RouteOrigin`'s docstring names `ISIS` and `RIP` as members that grow on
evidence. The learned-RIB L3 switch columns and the router families print routes from
those protocols, and from aggregate routes, and read them `UNKNOWN` today with a stated
loss.

**Proposed design**:

- New members `ISIS = "isis"`, `RIP = "rip"` and `AGGREGATE = "aggregate"`. `AGGREGATE` is
  a route the device itself originates as the summary of more specific routes it holds,
  whatever protocol then advertises it; a driver maps the printed origin its cited
  reference describes that way.
- The vocabulary rule, stated once in the docstring in place of "``ISIS`` / ``RIP`` grow
  on evidence": a member is admitted where families of at least two vendors, in at least
  two archetype sets, print it, and it names a routing protocol or a route kind, not the
  source the forwarding table took the route from. The released `CONNECTED` and `LOCAL`
  are route kinds (a route to an attached subnet; a route to an address the device
  holds), so the rule leaves them as they are.
- Under it `ISIS`, `RIP` and `AGGREGATE` are in. Not added, each staying `UNKNOWN`: EIGRP,
  printed by one vendor's families only (the `GAPS.md` 2026-09-28 entry on proprietary
  IGPs stands, "never a neutral contract"); kernel routes, printed by several vendors but
  naming where the forwarding table got the route; and access, DHCP, modem, PPP and IPsec
  routes, each printed by one vendor's planes only.

**Mechanism**: extend
New members of a released enum (rung 5), as precise-types P4 added `UplinkState.UNKNOWN`
under an `extend` item. Producers are unchanged (`UNKNOWN` stays valid for every route),
and the enum is open by its docstring, so there is no period; the cost is on readers that
match the enum exhaustively, whom a type checker tells statically to handle the new
members (precise-types P4, Affected). The changelog row is under *Added*, with a *Consumer
action* row for those readers; no driver must change. No lower rung fits: a defaulted
field cannot add a value to an enum.

**Placement**: promote (maintainer change) — `testprotocols.models` (`wan_edge.py`).

**Affected**: the readers of `RouteEntry.origin`: `RoutingRead` (`L3Switch`,
`ManagedRouterDevice`), `Router.get_routing_table` (`SdwanRouterDevice`,
`SdwanApplianceDevice`) and `Bgp.get_learned_routes` (`SdwanRouterDevice`,
`SdwanApplianceDevice`, `L3SwitchRouted`, `ManagedRouterDevice`). Reference drivers that
map the new members: the 5 learned-RIB L3 switch columns where they print the protocol,
and the 8 router families (RIP on 8, IS-IS on 6, aggregate routes where printed).
`testoperations` reads no `RouteOrigin`.

**Neutrality evidence**:
- L3 switch columns with a learned RIB: Aruba CX 6300 (RIP), Juniper EX4400 (IS-IS, RIP,
  aggregate, also access, kernel and others), Catalyst 9300 (RIP, IS-IS, EIGRP and
  others), FortiSwitch 400 (RIP, IS-IS, kernel), Arista CCS-720XP (IS-IS level 1 and 2,
  RIP, kernel, BGP aggregate and others).
- Router families: RIP printed on 8 of 8 (HPE Comware 7, Fortinet FortiOS, Cisco IOS-XE,
  Juniper Junos OS, Ekinops OneOS6, MikroTik RouterOS, Nokia SR OS, Huawei VRP); IS-IS on
  6 of 8 (all but OneOS6 and RouterOS); EIGRP on 1 of 8 (IOS-XE).
- EIGRP across both sets: 2 columns, one vendor (Cisco: Catalyst 9300, IOS-XE).
- Aggregate routes: 4 columns, three vendors (Juniper EX4400 and Junos OS, Arista
  CCS-720XP, Nokia SR OS), on both the switch and the router set.
- Kernel routes: 4 columns, three vendors (FortiSwitch 400 and FortiOS, Arista
  CCS-720XP, Juniper EX4400); excluded for what they mean, not for their spread.
- One vendor only: access routes (Juniper), DHCP and modem routes (MikroTik), PPP and
  IPsec routes (Ekinops).

### P6 — model `StpMode.OFF` and `BridgeConfig.stp_mode`

**Item**: `P6`, model (`StpMode`, a released enum; `BridgeConfig.stp_mode`, unreleased).

**Need**: `StpMode` has no member for "spanning tree disabled", so a switch whose spanning
tree is off reads `UNKNOWN`, which a test cannot tell from a mode the driver could not
classify. The gateway's `BridgeConfig.stp_mode: StpMode | None` (unreleased) uses `None`
for off, so the same fact has two forms across sets.

**Proposed design**:

- New member `StpMode.OFF = "off"`: spanning tree disabled. `SpanningTree.get_mode`
  reads it where the plane shows spanning tree off; `set_mode(StpMode.OFF)` disables it
  where the plane can, and is refused per value (rule i) where the plane has no off form.
  A family whose `get_mode` cannot report `StpMode.OFF` refuses `set_mode(StpMode.OFF)`
  per value too, so no column accepts a write its paired read cannot show.
- `BridgeConfig.stp_mode`: on a write (`L2Bridge.create_bridge`), `StpMode.OFF` disables
  spanning tree on the bridge and `None` leaves the family's default as the device sets
  it; on a read, `None` is "not reported". Four sentences on `main` say `None` is off and
  change in the `feat:` PR, which adds `OFF`: the `BridgeConfig` docstring and the
  `L2Bridge.get_bridge` docstring (unreleased, amended in place), and the CPE gateway
  design document's two "`None` = off" sentences.
- `StpMode`'s docstring states its own vocabulary: the IEEE modes (802.1D, 802.1w,
  802.1s) plus `OFF`, closed by the contract, with `UNKNOWN` for a mode the driver cannot
  classify. "Seeded in full" stays; the enum does not grow on evidence, and P5's rule,
  worded for routes, does not apply to it.

**Mechanism**: extend
A new member of a released enum and a new accepted input of the released write
`SpanningTree.set_mode` (rung 5). An implementer of `set_mode` refuses `StpMode.OFF` per
value until it supports it: a new accepted input of a released write, filed under
*Breaking for driver authors* as the unreleased section files the new `replace` keyword of
`import_configuration` and the widened `Zone` defaults. A reader that matches `StpMode`
exhaustively handles `OFF`: a *Consumer action* row. No lower rung fits: a
defaulted field cannot add a value to an enum. The `BridgeConfig` part amends the
unreleased contract (changelog row rewritten, no deprecation).

**Placement**: promote (maintainer change) — `testprotocols.models` (`l2_common.py`,
`cpe_gateway.py`), `testprotocols.l2_bridge`, `testprotocols.spanning_tree` (the
`set_mode` sentence).

**Affected**: `SpanningTree`, composed by `L2Switch` (14 switch columns); `L2Bridge`,
composed by `CpeGatewayDevice` (5 gateway families). Reference drivers: `get_mode` reads
`OFF` on the 9 switch columns that show an off state; the 2 columns with no off form in
their read refuse `set_mode(StpMode.OFF)` per value; the 3 that cannot reach `get_mode`
stay as they are; 2 gateway families map their
off state from `None` to `OFF`, and the other 3, which have no spanning-tree parameter,
keep `None` with its new meaning. `testoperations` reads neither `BridgeConfig` nor
`StpMode`.

**Neutrality evidence**:
- Switch: spanning tree off reads `UNKNOWN` today on 9 columns of 6 families (Arista
  CCS-720D and CCS-720XP `none`; Aruba CX 6300 `stp_enable` false; FortiSwitch 400 status
  disable; Meraki MS225 and MS355 `rstpEnabled` false; TP-Link Omada SG3452P `stp` 0
  "OFF"; Juniper EX2300 and EX4400 with no spanning-tree protocol configured). Catalyst
  9200L and 9300 select only `pvst`, `rapid-pvst` or `mst` in the mode read. UniFi Pro 48,
  Pro Max and Aruba Instant On 1960 publish no mode read on a reachable plane.
- Gateway: 2 of 5 express off today as `None` (OpenWrt bridge `stp` flag; RouterOS
  `protocol-mode none`); 3 of 5 publish no spanning-tree parameter (prplOS, RDK-B,
  FRITZ!OS).

### P8 — capability protocol `SwitchQos.get_trust_mode` and `SwitchQos.get_dscp_cos_map`

**Item**: `P8`, capability protocol (`SwitchQos`, released).

**Need**: `SwitchQos.set_trust_mode` and `set_dscp_cos_map` have no read in the contract,
so no test can confirm either write (question 8, every write verifiable), and the
failure-outcome sentence `set_dscp_cos_map` carries cannot be observed. `set_rules` has
`get_rules`. `GAPS.md` 2026-10-17 records the need and the design.

**Proposed design**:

- `get_trust_mode(self, port: str) -> QosTrustMode`: the trust mode on *port*, as
  `set_trust_mode` sets it.
- `set_dscp_cos_map` replaces, as its released docstring says ("Replace the DSCP->CoS
  map"), and its docstring now says what that means: a DSCP value absent from *mapping*
  returns to the device default. A family whose unmapped value is not the device default
  (one that merges, or whose driver writes what an unmapped value becomes) says so with a
  `lossy:` line naming that value. The reference drivers that write the map replace it
  today.
- `get_dscp_cos_map(self) -> dict[int, int]`: the whole DSCP-to-CoS table the device
  holds, one entry per DSCP value 0 to 63, defaults included. After a write, the keys
  written read as written and every other key reads the device default, or, on a family
  whose `lossy:` line names another unmapped value, that value; the docstring states this
  normalisation. The
  read returns the shape the released write takes; retyping the write's `dict` would be a
  rung-5 change of its own and is not proposed. Should the map ever be retyped to a
  record, both members change together, as one rung-5 change.
- Each raises `NotSupportedError` where the family publishes no such read, as every
  released docstring words it. A family that holds a DSCP-to-queue table rather than a
  DSCP-to-CoS map raises it from `get_dscp_cos_map` (per-method unsupported); its write
  is already a stated loss, and on that one column the map write keeps no paired read.

**Mechanism**: extend
Two new mandatory members of a released protocol: a MINOR release, *Breaking for driver
authors*, with the stub raising `NotSupportedError` as the migration line. No lower rung
fits: a read is a member, and the paired writes live on this protocol.

**Placement**: promote (maintainer change) — `testprotocols.switch_qos`; `GAPS.md`
2026-10-17 closes, naming this item.

**Affected**: implementers of `SwitchQos`; the archetype `L2Switch` (and through it
`L3Switch`, `L3SwitchRouted`), which all 14 switch reference columns compose. The trust
read can be implemented on 9 of 14 columns and the map read on 10 of 14, a majority of the
columns for each; the others refuse per method. On the one column that holds a
DSCP-to-queue table, `set_dscp_cos_map` stays supported with its stated loss and has no
paired read. `testoperations` calls no `SwitchQos` member.

**Neutrality evidence**: Per-port trust is absent on Meraki MS225 and MS355 (QoS rules
only); UniFi Pro 48 and Pro Max publish no QoS configuration (the classification is not
yet verified); Aruba Instant On 1960 has no reachable plane. FortiSwitch 400 maps DSCP to
an egress queue rather than to 802.1p, so its map read is per-method unsupported; Arista
CCS-720D and CCS-720XP map through traffic classes; TP-Link Omada SG3452P maps DSCP to a
class 0 to 7 (not yet verified). `set_dscp_cos_map` is refused on 3 columns (UniFi Pro 48,
Pro Max, Aruba Instant On 1960), which would refuse the read for the same reason.

### P9 — model `SyslogServer` and `SyslogRole` move to `testprotocols.models.syslog`

**Item**: `P9`, model (`SyslogServer` and `SyslogRole`, released in
`testprotocols.models.sdwan_appliance`).

**Need**: `SyslogServer` is the record `SyslogConfig` takes and returns, and archetype
classes of all four sets compose `SyslogConfig`, yet the record and its role enum are
defined in the SD-WAN appliance model module. A driver can import them from
`testprotocols.models` already; what is wrong is the defining module, which ties a
cross-set contract to one archetype's models (and `syslog_config.py`'s module docstring
still scopes it "to the SD-WAN appliance archetype").

**Proposed design**: `SyslogServer` and `SyslogRole` (`SyslogServer.roles` is a
`list[SyslogRole]`, so the two move together and the new module does not depend on the
appliance module) are defined in a new module `testprotocols.models.syslog` and
re-exported, unchanged, from `testprotocols.models.sdwan_appliance` and
`testprotocols.models`, so every released import keeps working. No field changes. The
readback sentence is on `SyslogConfig` since PR #66: reading the list back reports each
destination with the roles the device holds for it, and a device that holds no
per-destination roles reports the roles it sends to every destination, whatever roles
were written; its driver states the loss. A port the family fixes, or more destinations
than the family holds, is refused per value (rule i), which the `fix:` PR states on the
record.

**Mechanism**: reuse
The record and the enum are reused as they are; only their defining module moves, with
re-exports, so no annotation, import or driver changes. A `SPLITS.md` entry records the
move and the changelog lists it under *Changed*.

**Placement**: promote (maintainer change) — `testprotocols.models` (`syslog.py`,
`sdwan_appliance.py`, `__init__.py`); `SPLITS.md`; the `fix:` PR rewords
`syslog_config.py`'s module docstring to the cross-set scope.

**Affected**: `SyslogConfig`, composed by `CpeGatewayDevice`, `SdwanApplianceDevice`,
`L2Switch`, `ManagedRouterDevice`, `QoeClientDevice` and `TrafficControllerDevice`; the
reference columns that implement it (5 gateway, 5 appliance, 14 switch, 8 router) change
nothing.

**Neutrality evidence**: the destination port is carried on 8 of 8 router families.
Roles per destination: 4 of 8 router families (Fortinet FortiOS per-server flows, Juniper
Junos OS facilities, MikroTik RouterOS topics, Nokia SR OS event streams; HPE Comware 7,
Cisco IOS-XE, Ekinops OneOS6 and Huawei VRP send one set to every destination); 3 of 5
appliance families (Meraki MX `servers[].roles`, Prisma SD-WAN per-server flow, URL and
threat logging, Arista SD-WAN (VeloCloud) collector roles); 2 of 14 switch columns (Meraki
MS225 and MS355), with 8 sending one role to every destination and 4 refusing roles or
the member.

### P10 — model `ProcessInfo.cpu_time` widens to `timedelta | None`

**Item**: `P10`, model (`ProcessInfo`, released).

**Need**: `ProcessInfo.cpu_time: timedelta` is required, so a family that prints a process
list without a CPU time cannot return the list at all. `read_running_processes` is refused
whole on 5 of 8 router families, 2 of them only for want of that column. One gateway family
writes a CPU time of `0` today to mean "none", a value a reader cannot tell from a real
one.

**Proposed design**: `ProcessInfo.cpu_time: timedelta | None`, still required and in its
released position; `None` where the family prints no CPU time for the process, never `0`
as a stand-in. A row stays one running process, as the released docstring says: a family
that accounts CPU time per task group or per group of services, or that prints process
classes, has no process rows and keeps refusing the member. `ProcessInfo.pid` stays `int`:
no reviewed family prints a process row without a process id, so the no-period exception's
first condition does not hold for it.

**Mechanism**: deprecate
A rung-5 retype of a released record field, done under the no-period exception
(`docs/architecture/precise-types-design.md`, "The no-period exception"): no deprecation
period, no register row. The design text states two conditions, and both hold:

1. *A reviewed family reports no value for the field, so a driver for it can only invent
   one.* Two router families print a process list with a process id and no CPU time (none,
   or a run time in ticks of no published length); neutrality evidence below.
2. *Neither a twin field (C3) nor a rename-then-reclaim keeps the released form usable.* A
   twin would leave the released `cpu_time` required beside it, still unfillable on those
   families. A rename-then-reclaim would carry `timedelta | None` on a temporary name for a
   period while the released record stays as it is; either way the released form a driver
   must fill is the defect itself. Unlike every field P2 announces, this field makes the
   whole member unusable: those families cannot return the list at all, so there is no
   released form they could keep filling through a period.

As the one recorded instance (`WifiRadioStats.tx_retries`, `tx_failed`) was, the change is
recorded under *Breaking for driver authors* with its migration line: readers check for
`None`; a driver that fills the field keeps conforming.

**Placement**: promote (maintainer change) — `testprotocols.models`
(`device_management.py`, the `ProcessInfo` docstring); the `feat:` PR also updates the
sentence of `docs/architecture/precise-types-design.md` that names "The one instance" of
the exception, which then has two.

**Affected**: `DeviceHealth.read_running_processes` (unreleased protocol, composed by
`CpeGatewayDevice` and `ManagedRouterDevice`) and `DeviceManagement.read_running_processes`
(released; `CpeDevice`, itself deprecated). Reference drivers: of the 5 router families
that refuse today, 2 return the list with `cpu_time` `None`, and 3 keep refusing per method
(their rows are task groups, groups of services or process classes); the gateway family
that writes `0` writes `None`. `testoperations` reads no `ProcessInfo`; its own tests build
the record in fakes, which keep conforming.

**Neutrality evidence**: Router families that print the list with both columns: HPE
Comware 7 (its running time read as CPU time), Cisco IOS-XE, Juniper Junos OS. Refused
today: Fortinet FortiOS (`diagnose sys top` prints name, PID, status, CPU percentage and
memory, no CPU time); Huawei VRP (PID present, run time in CPU ticks of no published
length); Nokia SR OS (`show system cpu` prints CPU time per task group, no PID); Ekinops
OneOS6 (rows are groups of services); MikroTik RouterOS (`/tool profile` rows are process
classes with a CPU percentage). Gateway: 2 of 5 fill both columns (prplOS, RDK-B); OpenWrt
fills the PID and writes a CPU time of `0` for none; FRITZ!OS and RouterOS publish no
per-process list.

## Driver-facing rules and text

These are text with no contract change. The `fix:` PR lands them before the `feat:` PR,
so that the `feat:` docstrings can cite the rules by heading; the `feat:` PR owns the
docstrings of the members and fields it adds, announces or retypes (P1 to P6, P8, P10).
The test for the `fix:` PR: it changes no type and no member, and every sentence it adds
is true of the contract on `main` and of the reference drivers when it lands. A sentence
the reference drivers meet only after the corpus alignment (see "Reference
implementations and verification") goes in the `feat:` PR, with that alignment.

**The four rules**, added to `docs/archetypes/README.md` as one section of driver-facing
rules and cited by the member docstrings:

- **(i) Per-value refusal.** A value the plane cannot express is refused before any
  request, with the unsupported-capability error naming the value; a driver never
  approximates silently. A stated loss of precision is admitted only where the design text
  names it.
- **(ii) Caller error.** A scope or mode whose required argument is missing (`PER_VLAN`
  with `vlan=None`; `RELAY` with no relay targets; a unit the model forbids) is a
  `ValueError` on every family, before any request. The `feat:` PR adds two sentences,
  with the corpus alignments that meet them: a caller error is raised before a per-value
  refusal, so a malformed SHA-256 digest is a `ValueError` even on a family that verifies
  no digest; and it is raised before any write, where the check needs a value read from
  the device (the deprecated pool form of `InterfaceDhcpConfig`), "before any write"
  being the promise, not "before any I/O".
- **(iii) Shared-object scope.** On a controller-managed plane a write applies to the
  object the family shares (a network, a site, a profile); the driver states the scope,
  and the write is never graded unsupported for that reason.
- **(iv) Asynchronous read.** A read the plane computes asynchronously returns the
  completed result or raises the no-acknowledgement error; a driver never waits
  (`docs/archetypes/README.md`, "Write outcome": a wait belongs to `testoperations`).

**Per-member sentences**, one or two lines in the protocol or record docstring. Where the
name is now a deprecated alias or class (`RadiusClient` for `AaaClient`, `SwitchAcl` for
`AccessLists`), the sentence goes on the successor. The `fix:` PR checks each against
`main` and adds only what is missing.

- `Router.get_routing_table`: the plane's view (a controller publishes configured routes
  and subnets, not a RIB); rule i for the rest. `RoutingRead`: its three facets.
- `SdwanPolicyManager.remove_policy` (raises where rules carry no name or id);
  `set_active_active_vpn` (raises where tunnels are always concurrent or never; `False`
  refused per value); `set_default_uplink` (the family's primary-uplink notion, with a
  stated loss where it ends another uplink's load sharing); `get_application_flows` (an
  aggregate per application where no per-flow record exists).
- Rule names on `UplinkSelectionRule`, `ShapingRule` and `QosRule.name`: read as
  positions where the plane stores none; a written name dropped with a stated loss.
- `PortForwardRule.uplink` and its siblings: `"any"` is every uplink; a family that binds
  one or none refuses per value. `UplinkSelectionRule`, `L7Rule`, `ContentCategory`,
  `ApplicationCategory`, `IntrusionMode`, `ShapingRule` limits: rule i.
- `BgpConfig.enabled` (`False` refused where the plane has no disable form);
  `OspfConfig.version` `V3` (rule i); `MacTable.get_mac_table` (rule iv).
- `AaaClient.test_server_reachable`: raises where the family publishes no on-demand test;
  a periodic probe status is not one. (The `acct_port=None` sentence is on `main`.)
- `LinkAggregationGroup.name` (the family's identifier form; another name refused per
  value); `SwitchQos.set_rules` (the rules attach as the family's convention has it; the
  driver states it); `QosRule.cos` (rule i).
- `FirstHopSecurity.set_dhcp_snooping` and `set_dai`: rule ii for `vlan=None` in a
  per-VLAN scope; the global scope is every VLAN, with a stated loss where the plane has
  no global form.
- `AccessLists` bindings: a binding kind or direction the plane lacks is rule i; a plane
  that binds without direction states it. `SwitchPort.isolated`, `voice_vlan`,
  `PortMode.ROUTED`, the `PortSecurity` policy types: rule i.
- The released address-text fields (`src_cidr` and its siblings): IPv4 text in the
  released contract; an IPv6 value is refused per value. The `fix:` PR opens the IPv6
  `GAPS.md` entry below in the same change, so the sentence points at an entry on
  `main`.
- `DeviceHealth.read_log_entries` (unreleased): on `main` it states the order and the
  unparsed-line rule only; it gains "raises `NotSupportedError` where the family
  publishes no event log" and "an empty list where no entry can be parsed". Both hold
  today: the archetype README grades a cell the family cannot serve as
  `NotSupportedError`, and the sibling methods of `DeviceHealth` already say so; the
  empty list follows from the unparsed-line rule on `main`, and one family returns it
  under its default configuration, whose lines carry no timestamp.

**Readback sentences.** `Bgp`, `Ospf` and `SyslogConfig` carry them since PR #66. The
`fix:` PR adds the missing one on `StaticRoutes`, worded without any family; the one on
`GatewayRedundancy` is the `feat:` PR's (listed below).

Also in the `fix:` PR: the two switch design documents' archetype blocks list `placement`
and `info` (their verification records' correction lines stay as history);
`syslog_config.py`'s module docstring states the cross-set scope `SyslogConfig` already
has, and the record gains P9's per-value refusal of a fixed port or a destination count
past the family's; the L2 verification record's "removal 2027-04-15" phrase becomes "earliest
removal". Every sentence above meets the `fix:` test. The `feat:` PR carries the text
that describes a contract change (the design deltas of P1, the CPE gateway design's
`stp_mode` sentences (P6), and the precise-types design's count of no-period instances
(P10)) and the text the reference drivers meet only after the corpus alignment:

- rule ii's two sentences, quoted under rule ii above: the ordering, and "before any
  write" for the pool bounds;
- `ImageSource.checksum_sha256` (unreleased): on `main` it states the `None` case, and
  `stage_image` already states the per-value refusal; the record gains "64 hexadecimal
  digits in either letter case, compared lower-cased; any other text is a caller error
  (rule ii), raised before the refusal";
- `testoperations.pairs`: one sentence stating, per record, which released port text
  means an unrestricted side (`"any"`, or the empty text where the released default is
  empty), and that a writer renders an unrestricted side as `any`;
- `GatewayRedundancy`'s readback sentence: a group reports its first virtual address,
  worded without any family.

## Not proposed

- No new capability (rung 6). Everything here is rung 2, 3 or 5, or text.
- No `testoperations` operation; candidates for operations are a separate review.
- No other managed-router design decision is reopened: P1's `DeviceInfo` absence and
  `oui` rule is the one this proposal changes (see P1). The capability list, the renames
  with their alias and class rows, the staged lifecycle, the capture surface and the
  `AaaClient.update_server` secret rule were reviewed on PR #66 and are 0.14.0 content as
  they stand.
- No vocabulary growth or retype argued from one family: a member of `RouteOrigin`
  follows the rule P5 states (families of at least two vendors in at least two archetype
  sets, naming a routing protocol or route kind); `StpMode` is closed by the contract
  (P6) and gains only `OFF`; and a field or member is argued on the families of the
  set that composes its capability (so P3 and P4 rest on the appliance families and P8 on
  the switch columns alone).
- P7, and the `RouteEntry` and NAT `uplink` half of P2: done in PR #66 (above).

Left standing, each with a dated update naming this proposal where noted:

- `GAPS.md` 2026-05-02 `L2Bridge`; 2026-06-11 `Application` registry; 2026-06-14 `Vrf`
  (no multi-VRF carrier); 2026-06-15 per-port RADIUS-server selection; 2026-09-28
  proprietary IGPs (EIGRP, P5); 2026-09-28 first-hop redundancy operational state;
  2026-10-23 `ApplianceVlans.get_dhcp_leases`; 2026-10-24
  `RadiusClient.test_server_reachable` status read (the docstring now says what raises).
- `GAPS.md` 2026-06-11 appliance health: the boot-time half is answered by P3; whether
  the appliance composes `DeviceHealth` stays open, since 2 of 5 appliance families
  publish neither an uptime nor a boot time.
- `GAPS.md` 2026-10-05 precise-types gaps: the `SwitchAclRule` port text line closes
  (P7); `FlowMatch.src_port` / `dst_port` stay listed.
- `RedundancyRole` gains no active-active member; the enum's docstring keeps the
  candidate.
- Kernel routes stay `RouteOrigin.UNKNOWN` (P5).

Opened in `GAPS.md`, with design notes (the IPv6 entry by the `fix:` PR, the others by
the `feat:` PR):

- `RoutedInterface` default gateway (a family that requires one on the first IPv4
  interface).
- IPv6 in the released address-text fields (an `address_family` selector or typed
  address fields, decided when a consumer test needs IPv6 on one of these members).
- `BgpNeighbor` hold time, keepalive and multi-hop (an appliance family that requires
  them; no other set's model carries them; defaulted fields on a test).
- The contracts name `NotSupportedError` and the no-acknowledgement error (rule iv),
  neither of which `testprotocols` defines: one line covering both, out of scope here.

Closed by an item: 2026-10-17 `SwitchQos` paired reads (P8); 2026-10-22
`EventLogEntry.hostname` (its trigger met), 2026-10-23 `loss_percent` and 2026-10-24
`PortStatusEntry` counters (P2, announced; each entry records its register row and
closes).

## Reference implementations and verification

Every item is implemented in every reference driver of the sets that compose its
capability before the `feat:` PR merges: P1 on all 32 columns; P2 nothing until the
removal release beyond the alignments below; P3 and P4 on the 5 appliance families; P5 on
the 5 learned-RIB L3 switch columns and the 8 router families; P6 on the 14 switch
columns and the 5 gateway families; P8 on the 14 switch columns; P9 nothing; P10 on the
router and gateway families. Each set's matrix and findings are updated, the findings this
proposal resolves are marked so, and `conformance` runs the corpus pinned to the `feat:`
branch's head. The four public verification records are not rewritten; each gains one
dated paragraph naming the items that changed its cells.

The new and changed writes keep the plugin driver shape (`docs/archetypes/README.md`, "The
reference corpus"): `ApplianceVlans.set_vlan` with the new fields (P4),
`SpanningTree.set_mode(StpMode.OFF)` and `L2Bridge.create_bridge` with
`stp_mode=StpMode.OFF` (P6), and the writes P8 pairs with reads each acknowledge the call.
Each checks the device's immediate response, raises on a rejection, requires a published
positive acknowledgement, and reads no state back after the write.

The corpus also aligns where its drivers differ today, without a contract change; the
`feat:` PR carries the sentences these alignments meet:

- rule ii's order: 5 of 8 router families and 3 of 5 gateway families refuse a checksum
  per value without first checking its form; they check it first. 2 gateway families
  accept only a lower-case digest; they accept either case.
- the pool-bound check before any write: every router family checks the pool bounds
  before writing, and 3 more columns check them after a device read but before the write,
  which rule ii admits; 3 switch columns and 3 gateway families write the bounds with no
  order or in-subnet check today, and check them before any write.
- one port-text rendering per set for an unrestricted side; and the redaction of secret
  values that the gateway, switch and router drivers apply, ported to the appliance
  drivers.
- `GatewayRedundancy`: one router family reports the last virtual address it reads; it
  reports the first, as the others do. On `set_group`, a driver that passes an empty
  virtual address or interface into the device's command today, or refuses it where its
  family can hold a group without one, aligns to P2's write rule: a group holding none
  where the family can, a per-value refusal elsewhere. The `feat:` PR carries that
  sentence in the `RedundancyGroup` `Deprecated:` sentence (P2).
- `OspfConfig.router_id`: the one switch column that prints an all-zero address for "no
  router id" reports `""`, the sentinel P2 announces.
- `PortStatusEntry`: of the 3 router families that fill the discard counters from drop
  counters, the one that states no loss gains the `lossy:` line the other two carry.
- `EventLogEntry.hostname`: the 2 gateway families and 4 router families whose drivers
  substitute the device's own name where the log line carries no host write `""`, the
  sentinel P2 announces.

## Release and migration

- 0.14.0 is the carrier and ships only with this proposal implemented: it carries the CPE
  gateway and managed-router rows already unreleased and every item above. P2 adds
  *Deprecated* entries and register rows; P1 (amended), P6 (the new `set_mode` input),
  P8 and P10 are *Breaking for driver authors*; P3, P4 and P5 are *Added*; P5 and P6 add
  *Consumer action* rows for exhaustive matches; P9 is *Changed*, and so is P4's `RELAY`
  with no relay targets, now a `ValueError` where it was `NotSupportedError`. An
  unreleased row this proposal overtakes is amended in place, never doubled. The `feat:` PR is the last
  contract PR before the release PR.
- The removal release is the first release 6 months after 0.14.0; its date is set when
  0.14.0 ships (the rows read `next release` / `next release + 6 months` on the branch,
  and the release fills them).
- The rows 0.13.0 added to the register (earliest removal 2027-04-15) are held to that
  same removal release, not removed before it, so a consumer pinned to `<0.13.0` migrates
  once. The `DEPRECATIONS.md` header gains one sentence recording this; an earliest
  removal date is not a promise to remove on it.
- `testoperations` 0.14.0, in lockstep, gains the `pairs` sentence above; none of its
  operations reads a record this proposal changes.

## Points confirmed by the maintainer

The maintainer's answers already given are reflected above (announced narrowing for every
sentinel field; P4 and P8 kept; 0.14.0 as the carrier; the 0.13.0 removals held;
`NotSupportedError` as a `GAPS.md` line; `oui` as the vendor-assigned identifier;
`ProcessInfo` widened at once; no managed-router design decision reopened, P1's change to
the router's `DeviceInfo` decision following from the `oui` answer). Four points rested on
the drafter's reading; the maintainer confirmed all four on 2026-12-02, as written:

1. **The `oui` source order (P1).** Step 1 (a published OUI field) and step 2 (the address
   the vendor calls the base, chassis or system MAC) restate the rule. Step 3 is the
   drafter's: where the family prints neither, and only on hardware the vendor builds, a
   burned-in per-port address the family prints as permanent and read-only, or a
   controller API's device MAC, marked as inferred; the rule's "base (chassis, burned-in)
   MAC" read to cover families that print no chassis address. Without step 3 these read
   `None`: the 7 controller-API columns, the 3 columns whose only rule-conforming source
   is a per-port burned-in address (one gateway, two appliance), and the 2 router
   families that print per-port addresses only.
2. **The `RouteOrigin` members (P5)**: `ISIS`, `RIP` and `AGGREGATE`, under the rule P5
   states; not `EIGRP` (one vendor) and not kernel routes (not a route kind).
3. **The two `bool` fields of `LinkHealthReport` (P2).** `route_installed` and
   `sla_compliant` hold no sentinel: a family that publishes no such flag fills the value
   it derives today. This proposal announces them with the other P2 fields, so the
   consumer sees one change at the removal release, rather than widening them at once
   under the no-period exception as P10 does.
4. **`ProcessInfo.pid` stays `int` (P10).** The earlier intent widened both `cpu_time`
   and `pid` at once. This proposal narrows it to `cpu_time`: no reviewed family prints a
   process row without a process id, so the no-period exception's first condition does
   not hold for `pid`.

## Round 2 — response to conditions

Every item above is revised in place. The maintainer agreed the resolutions on 2026-12-02.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P2) | On `GatewayRedundancy.set_group`, `None` in `virtual_ip` or `interface` writes a group holding no virtual address, or no interface, where the family can hold one, and is refused per value elsewhere (rule i); the read meaning is kept beside it. Until removal the empty text carries both meanings. The reference drivers align before the `feat:` PR merges. | P2 Proposed design; "Reference implementations and verification" |
| C2 (P3) | Mechanism states why rung 1 fails: the boot time is the observation a reboot test compares, and a derived duration depends on a clock the plane does not publish. | P3 Mechanism |
| C3 (P4) | On a read, `VlanConfig.interface` is the name of the interface the plane binds, the default one included, and `None` only where the plane binds none; a VLAN written with `interface=None` reads back with the default interface's name, stated as the normalisation. | P4 Proposed design |
| C4 (P6) | A family whose `get_mode` cannot report `StpMode.OFF` refuses `set_mode(StpMode.OFF)` per value; Affected says the 2 switch columns with no off form in their read refuse it. | P6 Proposed design, Affected |
| C5 (P6) | `StpMode`'s docstring states its own vocabulary: the IEEE modes plus `OFF`, closed by the contract; "Seeded in full" stays and the pointer to P5's rule is removed. "Not proposed" no longer applies P5's rule to every enum. | P6 Proposed design; "Not proposed" |
| C6 (P4, P6, P8) | The commitment is stated: each new or changed write acknowledges the call (checks the immediate response, raises on a rejection, requires a published positive acknowledgement, reads no state back), citing `docs/archetypes/README.md`, "The reference corpus". | "Reference implementations and verification" |
| C7 (P8) | `set_dscp_cos_map` replaces: a DSCP value absent from *mapping* returns to the device default; a family that can only merge says so with a `lossy:` line. The `get_dscp_cos_map` sentence agrees. | P8 Proposed design |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P8) | One sentence: a later retype of the map to a record changes both members together, as one rung-5 change. | P8 Proposed design |
| N2 (P1) | No vendor statement was found that the vendor's hardware carries its own OUI on its port addresses; the Neutrality evidence says the step-3 source of that column is unverified and cites one vendor example output inside the vendor's IEEE block, as an example only. | P1 Neutrality evidence |
| N3 (P2) | The gateway families' counters are stated (2 of 5 read all four; one fills discards from drops; 2 fill `0`), and the three router families that print drops fill the discard counters from them. | P2 Affected, Neutrality evidence |
| N4 (P4) | `RELAY` with no relay targets moving from `NotSupportedError` to `ValueError` gets a *Changed* line; the Mechanism no longer says callers are unchanged. | P4 Mechanism; "Release and migration" |
| N5 (rules) | The `GAPS.md` line covers the no-acknowledgement error as well as `NotSupportedError`. | "Not proposed", opened in `GAPS.md` |
| N6 (P5) | One clause names `CONNECTED` and `LOCAL` as route kinds, which the rule leaves as they are. | P5 Proposed design |


## Status refresh — response to the refresh review

The refresh review on the round-2 head approved with conditions: one condition, deferred
to the `feat:` PR, and four notes. A status refresh is not a round; the round stays 2.

| Condition or note | Resolution | Where |
| --- | --- | --- |
| C1 [was C6] (P4, P6, P8) | Carried to the `feat:` PR (see Outcome): only its reference implementations can discharge it. The commitment stands as stated. | "Reference implementations and verification"; the `feat:` PR |
| N1 (P8) | The `lossy:` sentence covers every family whose unmapped value is not the device default (a merge, or a driver that writes what an unmapped value becomes); the read sentence predicts that value. | P8 Proposed design |
| N2 (P2) | The router family that fills the discard counters from drops without a stated loss gains the `lossy:` line, as a corpus alignment; P2 now counts four alignments. | P2 Affected, Neutrality evidence; "Reference implementations and verification" |
| N3 (P1) | Only the OUI block is cited, not a full address. | P1 Neutrality evidence |
| N4 (release) | The continuation line is indented under its bullet. | "Release and migration" |

Also: P2 names the `RedundancyGroup` `Deprecated:` sentence as the place where the
`set_group` write meaning is stated (round-one C1).

## Outcome

| Item | Decision | Date |
| --- | --- | --- |
| P1 | accepted | 2026-12-02 |
| P2 | accepted | 2026-12-02 |
| P3 | accepted | 2026-12-02 |
| P4 | accepted with conditions | 2026-12-02 |
| P5 | accepted | 2026-12-02 |
| P6 | accepted with conditions | 2026-12-02 |
| P8 | accepted with conditions | 2026-12-02 |
| P9 | accepted | 2026-12-02 |
| P10 | accepted | 2026-12-02 |

The conditions of the first review (C1–C7) are met, except C6, which the refresh review
carries as its C1 (P4, P6, P8). That condition is carried to the `feat:` PR, which cites
this document's path (`docs/proposals/2026-12-02-harmonisation.md`) and the item ids
P1–P6, P8–P10. The code reviewer checks each implemented item against it: the reference
implementations of `ApplianceVlans.set_vlan` with the new fields,
`SpanningTree.set_mode(StpMode.OFF)`, `L2Bridge.create_bridge` with
`stp_mode=StpMode.OFF` and the writes P8 pairs with reads each acknowledge the call
(`docs/archetypes/README.md`, "The reference corpus").

---

## Review response (testprotocols review team, 2026-12-02)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | Reopens the router and CPE gateway `DeviceInfo` decision explicitly, with new evidence; unreleased members amended in place |
| P2 | accept with conditions | yes | Announced narrowing follows the `RouteEntry` / `L3Rule` precedent; `RedundancyGroup` is also a write input and the meaning of `None` on `set_group` is not stated (C1) |
| P3 | accept with conditions | yes | The defaulted field is sound, but the rung-1 derivation (uptime from boot time) is ruled out without a reason (C2) |
| P4 | accept with conditions | yes | Rung 3 fits and mirrors `InterfaceDhcpConfig.relay_targets`; the read-side meaning of `VlanConfig.interface` is unstated (C3); corpus shape (C6) |
| P5 | accept | yes | `extend` of an enum that is open by its docstring, with a stated admission rule; counts meet the rule |
| P6 | accept with conditions | yes | `OFF` is a closed contract state; `set_mode(OFF)` is unverifiable on columns whose read has no off form (C4); the `StpMode` docstring cites a routing-only rule (C5); corpus shape (C6) |
| P8 | accept with conditions | yes | Closes a recorded Q8 gap at the core threshold (9/14, 10/14); what happens to unwritten DSCP keys on a write is unstated (C7); corpus shape (C6) |
| P9 | accept | yes | Module move with re-exports; no contract change |
| P10 | accept | yes | Both conditions of the no-period exception hold for `cpu_time` and are argued; `pid` correctly left alone |

### 0. Neutrality

Met. No organisation, customer, site, host, address, person or ticket identifiers appear. Every vendor and product name sits inside a **Neutrality evidence** block (P1, P2, P3, P4, P5, P6, P8, P9, P10). Need, Proposed design, Affected, the rules section and the confirmed points stay vendor-free. The use case is `—` (maintainer-originated), which the README allows. The PR adds only `docs/proposals/2026-12-02-harmonisation.md`, which matches the `proposal` kind.

### 1. Recorded decisions

- **P1** reopens two recorded decisions and says so: `managed-router-protocol-design.md` §6, the `DeviceInfo` paragraph (raise for `manufacturer` / `serial_number`), and §8, the identity note (`oui` is `None` on all eight). It also reopens `cpe-gateway-protocol-design.md` §6 (column 2 raises both properties). The new evidence is argued explicitly: a maintainer ruling on what `oui` means; three router families print an address their vendor calls base or chassis; and the members are unreleased (`CHANGELOG.md` [Unreleased], the `DeviceInfo` row). The router design's own overturn clause named a different trigger (a test, sourced from the test-bed inventory). The item says it overturns the decision "on other grounds" and records a dated design delta in both documents in the `feat:` PR. That is an explicit reopening, not a silent one. Met.
- **P2** follows the recorded announced-narrowing form (`DEPRECATIONS.md`: the `NatRule` / `L3Rule` cidr rows, `LinkStatus.ip_address`, the `RouteEntry` row from PR #66). The `EventLogEntry.hostname` trigger in `GAPS.md` 2026-10-22 is quoted and shown to be met (the router composes `DeviceHealth`). Met.
- **P5** replaces the `RouteOrigin` docstring's "grow on evidence" with a stated rule. EIGRP stays excluded, in line with `GAPS.md` 2026-09-28 (proprietary IGPs). Met.
- **P6** amends unreleased `BridgeConfig` / `L2Bridge.get_bridge` sentences and the CPE gateway design's two "`None` = off" sentences in the `feat:` PR. Met.
- **P10** uses the recorded no-period exception (`precise-types-design.md`, "The no-period exception"). It updates that document's "The one instance" sentence. Met.
- **P3, P4, P8, P9**: no recorded decision is reopened. P8 implements `GAPS.md` 2026-10-17 as recorded.
- **Release section.** Holding the 0.13.0 rows past their earliest removal (2027-04-15) is consistent with "Removal not before …". It reopens nothing.

### 2. Vendor and tool neutrality

Each item is argued on the ratified family list of the archetype set that composes its capability: CPE gateway (5), SD-WAN appliance (5), managed switches (14 columns), managed router (8). It never borrows another domain's list. I checked the counts the verdicts hinge on against the corpus matrices (reference corpus commit af73a20), and they match:
- `SwitchQos.set_trust_mode` is supported on 9 of 14 switch columns and `set_dscp_cos_map` on 11 of 14. That gives 10 of 14 for the map read once the one DSCP-to-queue column refuses per method.
- `SpanningTree.get_mode` is reachable on 11 of 14 columns (9 show off, 2 do not).
- `read_running_processes` is supported on 3 of 8 router families and 3 of 5 gateway families.

Gap noted (N3): P2's `PortStatusEntry` evidence takes no count of the gateway families' counters. The narrowing only widens what a reader accepts, so the missing count cannot change the decision.

### 3. Placement ladder walked

- **P1**: amends unreleased members (rung 5 `extend`, rewritten in place). No lower rung applies, because the return types themselves change. Met.
- **P2**: rung 5 `deprecate` (announced narrowing). The item weighs the no-period exception and declines it with a reason. Met.
- **P3**: rung 3 (defaulted field). **Not met as written**: "No lower rung fits (the record has no field for a point in time)" does not test rung 1. On rung 1, a driver derives `uptime_seconds` from the published boot time and a current time. The item forbids that derivation ("never computes one from the other with its own clock") but gives no reason. → C2.
- **P4**: rung 3. Rung 1 fails because a driver cannot know relay targets or a parent interface the caller did not pass. Met. The new `ValueError` for `RELAY` with no targets changes a released caller's error type (N4).
- **P5, P6**: rung 5 `extend` (new enum members; for P6 also a new accepted input of a released write, filed under *Breaking for driver authors*). A defaulted field cannot add an enum value. Met.
- **P8**: rung 5 `extend` (two mandatory members with a `NotSupportedError` stub as the migration line). No rename, no `testoperations` caller (`testoperations` calls no `SwitchQos` member). Met.
- **P9**: rung 2 (reuse), with the defining module moved and re-exported. Met.
- **P10**: rung 5 retype under the no-period exception. A twin field or a rename-then-reclaim is argued not to keep the released form usable. Met.

### 4. Correct home

Every item is a `testprotocols` contract change, or text in `docs/archetypes/README.md` and docstrings. No logic enters `testprotocols`: every check P4 and rule ii ask for is raised by the driver. `testoperations` gains only the `pairs` sentence. Met.

### 5. Overlap with capability protocols

- **P3**: `DeviceHealth.get_seconds_uptime` carries the duration for the gateway and router sets. `SdwanApplianceDevice` does not compose `DeviceHealth`, and the item leaves that open in `GAPS.md` 2026-06-11. No overlap.
- **P4**: `SdwanApplianceDevice` composes neither `RoutedInterfaces` nor `InterfaceDhcp` (`devices/sdwan.py`), so `VlanConfig.interface` and `relay_targets` duplicate no member of the composing archetype.
- **P6**: `CpeGatewayDevice` does not compose `SpanningTree`, and `StpPortConfig` has no enable field. Spanning-tree off is written by `SpanningTree.set_mode` on the switches and by `BridgeConfig.stp_mode` on the gateway: one writer per archetype.
- **P8, P9**: no overlap.

### 6. Overlap with operations

None. `testoperations` reads no `DeviceInfo`, `RouteOrigin`, `StpMode`, `BridgeConfig`, `ProcessInfo` or any P2 record. `testoperations.homing` takes a `VlanConfig` and constructs none, so it is unaffected by P4.

### 7. One consumer, and why now

- **Substitute accepted.** For P1, P2, P5, P6, P8 and P10, I accepted the archetype-core substitute: the ratified family lists, the sourced matrices and the reference corpus. For P3 and P4, I accepted neutrality evidence across the appliance list (3 of 5 publish a boot time; 5 of 5 refuse `RELAY` for want of targets, 4 hold one). P4 says plainly that no test needs it yet and that the maintainer kept it; I accept that on the evidence. P9 makes no contract change, so no substitute is needed.
- **Corpus impact.**
  - P8 is at the core threshold: 9 of 14 for the trust read, 10 of 14 for the map read. The managed-switch design records no trigger families.
  - P6's `OFF` is readable on 9 of 14 switch columns and mapped on 2 of 5 gateway families.
  - P10 brings 2 more router families to `read_running_processes`.
  - P1 touches all 32 columns.

  The proposal already commits every reference driver before the `feat:` PR merges. C6 adds the corpus shape for the items with changed writes.

### 8. Every write verifiable

- **P4 `ApplianceVlans.set_vlan`**: the paired read is `get_vlan` / `list_vlans`, which return `VlanConfig` with both new fields. The write meaning of `interface=None` is stated (the driver's default LAN interface). The read meaning is not: does a read of a VLAN bound to the default interface report that interface's name or `None`? A test that writes `None` cannot tell what to compare. → C3.
- **P6 `SpanningTree.set_mode(StpMode.OFF)`**: the paired read is `get_mode`. On the 2 switch columns whose mode read selects only among running modes, `get_mode` cannot report `OFF`. The item says those columns "stay as they are" but does not say whether `set_mode(OFF)` is refused there. If it is accepted, the write has no paired read. → C4.
- **P6 `L2Bridge.create_bridge`**: the paired read is `get_bridge`. `OFF` reads back as `OFF`, and `None` reads as "not reported". Met.
- **P8 `set_trust_mode` / `set_dscp_cos_map`**: the new reads are the paired reads. On the DSCP-to-queue column, the map write keeps a stated loss and no read, which is stated. For a partial mapping, the read side says unwritten keys appear "as the device holds them". But the released write says "Replace the DSCP->CoS map" and does not say whether keys absent from the mapping keep their value or return to the device default. That is a normalisation on a write, so it must be stated. → C7.
- **P2 `GatewayRedundancy.set_group`**: `RedundancyGroup` is the input of `set_group` as well as the output of `get_group` / `list_groups`. The announced `virtual_ip: str | None` and `interface: str | None` state only read meanings. At removal, `set_group(RedundancyGroup(virtual_ip=None, …))` becomes a legal call with no stated outcome. → C1. `Ospf.set_ospf_config` is covered: its docstring already gives the write meaning of an empty `router_id` (the device chooses), and P2 carries it to `None`.
- No member text promises the resulting state or asks for a read-back. Members judged: `set_vlan`, `set_mode`, `create_bridge`, `set_trust_mode`, `set_dscp_cos_map`, `set_group`, `set_ospf_config`.

### 9. Precise types

- **New and changed types:** `str | None` (P1, P2), `bool | None` / `float | None` / `int | None` (P2), `datetime | None` (P3), `list[str]` / `str | None` (P4), enum members (P5, P6), `QosTrustMode` (P8), `timedelta | None` (P10). Each absence meaning is stated, except the two named in C1 and C3.
- `get_dscp_cos_map` returns `dict[int, int]`. That mirrors the released write and is argued; a `dict` record is against the letter of question 9 (N1).
- No `Any`, `object` or free-form closed-set `str` is added.

### 10. Proportionality

Settled per vocabulary:
- `RouteOrigin` (P5) is **open** by its released docstring. P5 replaces "grow on evidence" with an explicit admission rule. There is no `OTHER` and no raw companion; `UNKNOWN` predates this item. Proportionate. A reader that matches exhaustively is told statically to handle three members.
- `StpMode.OFF` (P6) is a **closed** state the contract defines, so the enum form is proportionate. After the change, a driver that reads off as `UNKNOWN` is distinguishable from one that cannot classify.
- P1's six-upper-case-hex `oui` form is stated in the docstring with no validator (C1, C5 of `precise-types-design.md` respected). P3's timezone-awareness is likewise a docstring constraint (C5).
- P2 keeps released annotations through the period, with no transition code (C1). P10 is the recorded exception, with no runtime code.
- No item adds runtime code to `testprotocols`. All items: `yes`.

### 11. Method grain

- **P6 `set_mode`.** Atomic: one global mode change. Orthogonal: no other member of `L2Switch` writes spanning-tree enablement (`StpPortConfig` holds guard, edge, cost and priority only). Covered: 9 of 14 columns can show the end state; the rest refuse per value (subject to C4). No finding beyond C4.
- **P6 `create_bridge`.** The `stp_mode` part is the only writer of bridge spanning tree on `CpeGatewayDevice`. No finding.
- **P4 `set_vlan`.** The parent-interface binding is written by no other member that `SdwanApplianceDevice` composes, so the member stays whole. No finding.
- **P8.** Reads only; no finding.

### Conditions

- C1 (P2): In the `RedundancyGroup` `Deprecated:` sentence, state what `None` in `virtual_ip` and `interface` means on `GatewayRedundancy.set_group`, not only on a read. Either it is a caller error (rule ii), or it writes a group holding no address / no interface where a family can hold one, refused per value elsewhere. Then the narrowed input has a stated outcome, as the `L3Rule.src_cidr` row states "`None` unconstrained" for its write side.
- C2 (P3): Under **Mechanism**, state why rung 1 fails: why a driver should not fill `uptime_seconds` from the published boot time. For example, the boot time is the observation a reboot test compares, and a derived duration depends on a clock the plane does not publish. Without that sentence, the "never computes one from the other" rule in the docstring has no recorded reason.
- C3 (P4): State the read meaning of `VlanConfig.interface`. Say whether `get_vlan` reports the name of the interface the plane binds, including the default one, or `None` for the driver's default. Say what a VLAN written with `interface=None` reads back as, so that a test comparing write and read knows the normalisation.
- C4 (P6): State in the `set_mode` sentence that a family whose `get_mode` cannot report `StpMode.OFF` refuses `set_mode(StpMode.OFF)` per value (rule i). Then no column accepts a write its paired read cannot show. The item's Affected line for the 2 switch columns with no off form in their read should say they refuse it.
- C5 (P6): Do not point `StpMode`'s docstring at "the rule P5 states". That rule admits a member only where it "names a routing protocol or a route kind", which no spanning-tree member can meet. Either state `StpMode`'s own vocabulary in its docstring (the IEEE modes plus `OFF`, closed by the contract), or state a growth rule worded for spanning-tree modes.
- C6 (P4, P6, P8): The companion reference implementations required before the `feat:` PR merges have the plugin driver shape. Each write (`set_vlan` with the new fields, `set_mode(OFF)`, `create_bridge` with `stp_mode=OFF`) acknowledges the call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after the write (`docs/archetypes/README.md`, "The reference corpus").
- C7 (P8): State on `set_dscp_cos_map` (and in the `get_dscp_cos_map` sentence) what happens to DSCP values absent from *mapping*: either they return to the device default ("replace") or they keep their held value ("merge"). If this is a per-family fact, say it is stated by the driver with a `lossy:` line. "The others as the device holds them" leaves the test unable to predict the read.

### Notes

- N1 (P8): `get_dscp_cos_map -> dict[int, int]` keeps the released write's shape, which is a fair reason. Question 9 prefers a record over a `dict`; if the map is ever retyped, do both members together as one rung-5 change.
- N2 (P1): Step 3 cites Fortinet's description of `Permanent_HWaddr` as "programmed by the NIC manufacturer" to justify the vendor-hardware limit. On the vendor's own hardware, the same sentence leaves open whether the OUI is the vendor's or the NIC chip maker's. A citation that the vendor's hardware carries its own OUI would make step 3 firmer for the FortiGate column.
- N3 (P2): `PortStatusEntry` lists no count of the gateway families' counters. The three router families that print drops rather than discards should say in the matrix whether they fill the discard counters from drops or leave the sentinel.
- N4 (P4): "existing drivers and callers are unchanged" is not quite true. A caller that passes `RELAY` with no targets moves from `NotSupportedError` to `ValueError`. That is harmless, since no family accepts `RELAY`, but worth a *Changed* line.
- N5 (rules): Rule iv names "the no-acknowledgement error", which, like `NotSupportedError`, `testprotocols` does not define. Consider widening the new `GAPS.md` line on `NotSupportedError` to cover both.
- N6 (P5): The exclusion of kernel routes rests on the rule's second clause ("not the source the forwarding table took the route from"). `CONNECTED` and `LOCAL` could be read the same way; one clause naming them as route kinds would pre-empt the question.

---

## Review response (testprotocols review team, 2026-12-02)

Status refresh after the approve-with-conditions review on 0733e57; not a round.

The delta folds back C1 to C5 and C7 and states the commitment C6 asks for. It also answers N1 to N6. It adds no design beyond what those conditions asked for. The `set_group` write rule and its corpus alignment are the C1 answer, and the *Changed* line is the N4 answer. No item escalates.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | Explicit reopening of the router and CPE gateway `DeviceInfo` decision, unchanged; the delta only marks the step-3 source of one column as unverified (Neutrality evidence) |
| P2 | accept | yes | C1 met: `None` on `GatewayRedundancy.set_group` now has a stated write meaning, with the corpus alignment and the `feat:` sentence named |
| P3 | accept | yes | C2 met: rung 1 is ruled out with a reason |
| P4 | accept with conditions | yes | C3 met: the read meaning of `VlanConfig.interface` and the write-read normalisation are stated; corpus shape deferred to the `feat:` PR (C1) |
| P5 | accept | yes | Unchanged design; the rule now names `CONNECTED` and `LOCAL` as route kinds |
| P6 | accept with conditions | yes | C4 and C5 met: `set_mode(OFF)` is refused wherever `get_mode` cannot show it, and `StpMode` keeps its own closed vocabulary; corpus shape deferred (C1) |
| P8 | accept with conditions | yes | C7 met: `set_dscp_cos_map` replaces and the read states the normalisation; corpus shape deferred (C1) |
| P9 | accept | yes | Module move with re-exports; no contract change (carried from 0733e57) |
| P10 | accept | yes | No-period exception for `cpu_time`, `pid` left alone (carried from 0733e57) |

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-02-harmonisation.md:225` (write meaning of `None` on `set_group`; empty text carries both meanings until removal), `:872` (corpus alignment, sentence carried by the `feat:` PR) |
| C2 | met | `docs/proposals/2026-12-02-harmonisation.md:337` |
| C3 | met | `docs/proposals/2026-12-02-harmonisation.md:373` (read meaning; a VLAN written with `interface=None` reads back with the default interface's name, stated in the docstring) |
| C4 | met | `docs/proposals/2026-12-02-harmonisation.md:480`, `:510` (the 2 switch columns with no off form in their read refuse `set_mode(StpMode.OFF)` per value) |
| C5 | met | `docs/proposals/2026-12-02-harmonisation.md:491`, `:799` |
| C6 | deferred | `docs/proposals/2026-12-02-harmonisation.md:852` (the commitment is stated; only the `feat:` PR's reference implementations can discharge it) |
| C7 | met | `docs/proposals/2026-12-02-harmonisation.md:543` (replace; absent keys return to the device default; a merging family states a `lossy:` line; the read sentence agrees) |

### 0. Neutrality

Met. Every vendor name the delta adds sits inside a **Neutrality evidence** block (P1, P2). This includes the vendor community tech tip and the example MAC address P1 quotes from it. That address comes from a public vendor document and identifies no test bed, site or host, so it is not a neutrality violation (see N3). The rest of the delta, including the response table, is vendor-free. The PR still changes only the one proposal file.

### 1. Recorded decisions

The delta reopens nothing. The C5 answer keeps the released `StpMode` docstring ("IEEE spanning-tree mode (802.1D / 802.1w / 802.1s). Seeded in full.", `models/l2_common.py`) and adds only `OFF`. It no longer points that enum at P5's routing rule, and "Not proposed" no longer applies P5's rule to every enum. Other rows: carried from 0733e57.

### 2. Vendor and tool neutrality

The new P2 counts agree with the reference corpus (commit af73a20) where I checked them. The gateway families' counters are now counted: 2 of 5 read all four, 1 fills discards from drops, and 2 fill `0`. That closes the gap noted last round. For P6, the 3 switch columns that cannot reach `get_mode` implement no `set_mode` either (11 of 14 support both members), so "stay as they are" is consistent with the new refusal sentence. Other rows: carried from 0733e57.

### 3. Placement ladder walked

- **P3**: rung 3, with rung 1 now tested and ruled out for a stated reason (`:339`). Met.
- **P4**: the Mechanism no longer says callers are unchanged and names the `RELAY` → `ValueError` change as a *Changed* line (`:384`, `:890`). Met.
- Other items: carried from 0733e57.

### 4. Correct home

Unchanged. No logic enters `testprotocols`, and the `set_group` rule is driver behaviour stated in a docstring. Carried from 0733e57.

### 5. Overlap with capability protocols

Unchanged. Carried from 0733e57.

### 6. Overlap with operations

Unchanged. `testoperations` reads no `RedundancyGroup`, `VlanConfig` field, `StpMode` or `SwitchQos` member. Carried from 0733e57.

### 7. One consumer, and why now

Substitutes are unchanged and carried from 0733e57. Corpus impact: the delta adds one alignment for `GatewayRedundancy.set_group` across the 7 L3 switch columns and the 8 router families. This is the third P2 alignment, and the count at `:286` now matches. The commitment C6 asked for is written into "Reference implementations and verification" (`:852`). Only the reference implementations can discharge it, so it is repeated below as C1.

### 8. Every write verifiable

- **`GatewayRedundancy.set_group`**: the paired read is `get_group` / `list_groups`. A group written with no virtual address or interface reads back with `None` (or `""` until removal), and a family that cannot hold one refuses per value. Met.
- **`ApplianceVlans.set_vlan`**: the write-read normalisation of `interface=None` is stated. Met.
- **`SpanningTree.set_mode(StpMode.OFF)`**: no column accepts the write without a read that shows it. Met.
- **`SwitchQos.set_dscp_cos_map`**: replace semantics are stated on the write and the paired read. In the reference corpus, every column that writes the map rewrites it whole or rebuilds it, so "replace" holds today (see N1 on what an unmapped value reads as). Met.
- Members judged: `set_group`, `set_vlan`, `set_mode`, `set_dscp_cos_map`. No member text promises the resulting state or asks for a read-back.

### 9. Precise types

The two absence meanings missing last round (`RedundancyGroup` on a write, `VlanConfig.interface` on a read) are now stated. The delta changes no type. Other rows: carried from 0733e57.

### 10. Proportionality

`StpMode` is now explicitly a **closed** vocabulary the contract defines, with `OFF` and the released `UNKNOWN`: an `Enum`, proportionate. No runtime code enters `testprotocols`. All items: `yes`.

### 11. Method grain

Unchanged. The `set_group` write rule adds no new member and no window: a group without an address is one write, and a family that cannot hold it refuses. Carried from 0733e57.

### Conditions

- C1 [was C6] (P4, P6, P8): deferred to the `feat:` PR, as the proposal states at `:852`. The companion reference implementations required before the `feat:` PR merges have the plugin driver shape. `set_vlan` with the new fields, `set_mode(StpMode.OFF)`, `create_bridge` with `stp_mode=StpMode.OFF`, and the writes P8 pairs with reads must each check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read no state back after the write (`docs/archetypes/README.md`, "The reference corpus").

### Notes

- N1 (P8): "a DSCP value absent from *mapping* returns to the device default" holds for a family whose plane falls back to its own default. On some switch columns, though, the reference driver itself writes what an unmapped DSCP value becomes (it clears the entry, or it sets the table's default action). Whether that equals the device's factory mapping is a per-family fact. Consider widening the `lossy:` sentence from "a family that can only merge" to "a family whose unmapped value is not the device default". The read sentence at `:548` would then predict every column, and the matrix would show which columns differ.
- N2 (P2): the Neutrality evidence now says Cisco IOS-XE fills the discard counters from drops without a stated loss, while Junos OS and RouterOS state one. Adding that driver's `lossy:` line to the alignments under "Reference implementations" would make the three consistent.
- N3 (P1): the example `Permanent_HWaddr` is a public vendor-document value and is fine inside Neutrality evidence. Citing only its OUI block (`00-09-0F`) would carry the same evidence without a full device address.
- N4 (release): the continuation line at `:891` ("with no relay targets, …") is not indented under its bullet. It renders the same, but the indentation keeps the list's source tidy.

## Design delta (2026-12-03)

Records only: no item's signature, model or placement changes. This records the `fix:` PR's
departures from "Driver-facing rules and text" (PR #110), per `docs/proposals/README.md`
("After the review"), at its review's condition C1. For the `fix:` and `feat:` PRs, the
wording below supersedes the earlier wording it names. The accepted text above, its review
copies and the Outcome stand as they are.

The proposal's test is unchanged. A sentence the reference drivers meet only after a corpus
alignment goes in the `feat:` PR, with that alignment. Every alignment named in (b) joins
"Reference implementations and verification" and binds the `feat:` PR in the same way as the
alignments listed there.

### (a) The four rules as they land

The rules are in `docs/archetypes/README.md`, "Driver-facing rules".

- **Per-value refusal** (proposal rule i). The rule as landed reads: "Where a member's
  docstring says a value is refused per value, the driver raises the unsupported-capability
  error (`NotSupportedError`) naming the value, before any write. Where the docstring names
  another error for a value, that error is raised instead." The changes from the proposal,
  with the reason for each:
  - **"Before any write", not "before any request".** Three gateway families and one router
    family read the device first, then refuse a value that did not need the read.
  - **The rule says what "refused per value" means where a docstring uses it,** not that every
    value a plane cannot express is refused. One switch family, two router families and two
    appliance families do not refuse such a value today; see (b).
  - **Another error may be named.** `main` names `ValueError` for a storm-control unit
    (`StormControlConfig`) and for the `WifiRadio` setters, and the rule follows those
    docstrings.
  - **"A driver never approximates silently" and "a stated loss of precision is admitted only
    where the design text names it" are not added.** The rule points at the existing
    verification question "Faithful mapping and precise types" instead. One switch family
    and two router families do not yet state a loss they make. The switch and SD-WAN
    appliance designs count their drivers' losses but do not name them.
- **Caller error** (rule ii). The rule as landed reads: "a `ValueError`, raised before any
  write, on a family that has the scope or mode, unless the same call is first refused per
  value for another argument." On a family that lacks the scope or mode, the call is refused
  per value or raises the `ValueError`, whichever the driver checks first, or is mapped where
  the member's docstring admits a mapping. A family without the member refuses the member
  whole.
  - **Why not "on every family, before any request".** In the switch set, two families
    refuse the per-VLAN scope per value whatever the VLAN. One family reads the device before
    the `ValueError`, and one refuses another argument first. Two families lack DHCP
    snooping, and three lack ARP inspection. In the gateway set, one family raises the
    `ValueError` for a WAN mode it lacks before its per-value refusal.
  - **The example "`RELAY` with no relay targets" is dropped.** On `VlanConfig` it is a
    per-value refusal on `main`, and P4 changes it. "A unit the model forbids" became rule i's
    `StormControlConfig` example.
- **Shared-object scope** (rule iii). As the proposal words it, and it says where the scope is
  stated: in the driver's docstring, as a `lossy:` line or a note naming what is partial.
- **Asynchronous read** (rule iv). "A driver never waits" becomes "does not wait inside the
  read for the computation to complete". A member whose own signature or docstring gives it a
  duration is exempt (`WifiRf.scan`, `SiteToSiteVpn.get_vpn_path_metrics`). Five of eight
  router families measure a forward window on the second, and the managed-router design on
  `main` accepts that. This needs no alignment.

The section's introduction says that the stronger forms are expected with the `feat:` PR.

### (b) Sentences withheld for the `feat:` PR, and the alignment each needs

| Sentence (proposal wording, or the stronger form) | Alignment that lands first |
| --- | --- |
| Rule i: refused "before any request" | three gateway families and one router family check the value before their device read |
| Rule i: every value the plane cannot express is refused per value | one switch family refuses a voice VLAN on a non-access port; two router families map or refuse an application category; two appliance families check a steering rule's match text before the write |
| Rule i: "a driver never approximates silently: it states each loss of precision" | one switch family and two router families refuse or state the loss they make today (the same three as the row above) |
| Rule i: a stated loss is admitted only where the design text names it | the switch and SD-WAN appliance designs name their drivers' losses (design text, not corpus) |
| Rule ii: a `ValueError` on every family, before any request; the proposal's ordering sentence | two switch families check a missing VLAN before their scope refusal; one switch family checks before its device read; one switch family checks the VLAN before refusing another argument (one gateway family already raises first) |
| Rule ii: `RELAY` with no relay targets is a `ValueError` on every family | `InterfaceDhcpConfig`: a sentence that targets are required in `RELAY`, and the four families that do not raise `ValueError` align (one switch family refuses per value; one switch family and two router families write a relay with no target). `VlanConfig`: P4 |
| `L7Rule`: rule i | one appliance family maps or refuses a category match instead of writing the neutral word |
| `ApplicationCategory`: rule i | two router families map or refuse the value (and the appliance family above) |
| `SdwanPolicyManager.set_active_active_vpn`: raises where tunnels are always concurrent or never (landed: the `False` half only) | one appliance family raises instead of mapping the call to a tunnel-count setting, or the sentence admits that mapping |
| NAT rule `uplink`: a family that binds one uplink refuses `any` per value (landed: the "binds none" half) | one appliance family refuses `any` on a 1:many rule |
| `UplinkSelectionRule`: a match the family cannot express is refused per value (landed: the performance class only) | two appliance families check the match before the write |
| `UplinkSelectionRule`: a preferred uplink the family cannot express is refused per value | one appliance family refuses it, or the sentence leaves it out (a stated loss today) |
| `ShapingRule` limits: refused per value, plain (landed: "or written in the nearest form … with the loss stated") | one appliance family refuses instead of writing its per-client limit; only if the plain form is wanted |
| `SwitchPort.voice_vlan` on a non-access port is refused per value (landed: "a family with no voice VLAN on a port") | one switch family refuses it instead of skipping it |
| `FirstHopSecurity`: the global scope is every VLAN (landed: "every VLAN, stated, or refused per value") | one switch family maps `GLOBAL` to every VLAN instead of refusing it |
| `SyslogConfig`: a destination count past the family's is refused per value (landed: "a fixed number of setting slots", on `set_syslog_servers`) | one router family refuses past its stated maximum |

Landed narrower with no alignment owed: these sentences stand as the `fix:` PR wrote them.

- `Router.get_routing_table` names the views a plane without a routing table publishes. "Rule
  i for the rest" is not added, because the rule concerns writes.
- `remove_policy` says "no name", not "no name or id".
- `set_default_uplink` and `get_application_flows` name each family form.
- `AccessLists.set_acl` adds the direction refusal only. The direction-less clause waits until
  the switch set's drivers implement `AccessLists`.
- `DeviceHealth.read_log_entries` says "a log none of whose lines parses reads as an empty
  list".
- `StaticRoutes` readback says "may read back network-normalised".
- `SwitchQos.set_rules` gives its examples with "for example".

When P9 moves `SyslogServer`, the port refusal stays on the record and the count refusal on
`set_syslog_servers`.

### (c) Two sentences dropped by the maintainer's decision of 2026-12-02

The `feat:` PR does not owe either sentence, because `main` states otherwise.

- **`AaaClient.test_server_reachable`:** "raises where the family publishes no on-demand
  test; a periodic probe status is not one". The managed-router design on `main` accepts a
  periodic health-check status as a stated loss on one router family. Neither half is added.
  The "Left standing" note "(the docstring now says what raises)" on `GAPS.md` 2026-10-24
  lapses with it.
- **The released address-text fields:** "an IPv6 value is refused per value". The released
  `FirewallRule` docstring says the address family is not a contract dimension and is inferred
  from each rule's CIDR fields. The `GAPS.md` IPv6 entry records the facts on `main` instead.

### (d) Decided: `LinkAggregationGroup.name`

The maintainer decided on 2026-12-03: `name` is the group's description, a free name; a name
in the family's identifier form is also accepted where the family has one. The families
that refused a free name carry it as a description, the driver choosing the group number.
Two exceptions are stated with the sentence. A family whose plane holds no description for
a group, and whose identifier the caller chooses, refuses a name outside its identifier form
per value. Where the plane assigns the group id itself and holds no name for a group, a free
name is neither refused nor kept: the group is created under the assigned id, and the driver
states the loss of the name. The `feat:` PR writes this on `LinkAggregationGroup`. This
replaces the proposal's wording ("the family's identifier form; another name refused per
value").

How an identifier-form name is resolved is not part of the contract sentence; the reference
drivers differ, by archetype, and the docstring points here. Of the 15 implementing driver
modules (a module an L2 and an L3 column share counts once; two more refuse the member
whole):

- the name is the group's description where the family's groups carry one (four
  managed-switch drivers and six managed-router drivers);
- on the four managed-switch drivers among them, a name in the family's identifier form
  addresses the group of that number, whatever its description; any other name addresses
  the group that holds it as its description, else a new group at the lowest free number;
- on the six managed-router drivers among them, a name is matched against the held
  descriptions, a group holding no description answering to its interface identifier; an
  identifier-form name therefore addresses that group only while it holds no description,
  and otherwise names a new group at the lowest free number, described by that text;
- where a family's groups carry no description, the name is the group's identifier (one
  managed-switch driver and two managed-router drivers);
- the two exceptions above: one managed-switch driver refuses a name outside its identifier
  form per value, and one creates the group under the plane-assigned id with the loss of the
  name stated.

### (e) Addendum (2026-12-03): the `feat:` PR's text, as the aligned reference drivers meet it

Records only, like the sections above. The `feat:` PR writes each sentence of (b) and of the
`feat:` list in "Driver-facing rules and text" in the form the reference drivers of the
sets that compose the member meet after the corpus alignment. The introduction of
"Driver-facing rules" no longer says that stronger forms are expected; it points here.

**The rules as written.** In place of the flat "before any request" of rules i and ii,
"Driver-facing rules" states the order of a driver's checks as four points: a check that
depends only on the call's arguments comes before any request, reads included; a check that
depends on what the device holds follows the read it needs and comes before any write;
among checks that need the same information (the arguments alone, or the same read), a
caller error ranks before a per-value refusal, the first point coming before this one (an
argument-only refusal precedes a caller error that only a read can find: a call that is
refused anyway is not read for); a member a family does not support at all refuses and
sends nothing. The points order the checks a driver makes: a value a driver does not check is
written to the device as given; text no family could accept is a caller error, and a value
another family accepts and this one cannot express is a per-value refusal; a value outside
the declared type of an argument (a plain string where the argument is typed as the
enumeration itself) is outside the rules. The checks that depend on what the device
holds are of kinds such as whether a named entry is already held, the held value of the
setting the write changes (a held protocol deciding between a caller error and a refusal
among them), and the address or subnet an interface holds.

**The verification behind them.** Every reference driver meets the rules for the checks it
makes. 3312 malformed-argument probes over the reference drivers of the four archetype sets,
each beside a control call that differs from it only in the probed field, are pinned with
their outcome in a committed inventory in the reference corpus, together with every public
member. Where a driver checks the argument (854 probes), it raises `ValueError` before any
request, reads included; where the member is not supported at all (498 probes), it is
refused before any request. Where no check is made, the value is written as given, out of
the rules' scope: 696 probes, and among others 86 numbers and 32 probe texts written as
given, one CIDR form, and 197 of the probes whose member reads first, driven to their write.
No probe that met the rules on the drivers before the check-order alignment fails them now.
The calls compared between the two send the same requests: every probe's control call, and
the pre-existing write-outcome, round-trip and contract-form tests.

The probes do not show:

- the kind of a per-value refusal of a malformed value (45 probes, not judged);
- strings given where an argument is typed as an enumeration: outside the declared type and
  outside the rules, not judged; at least 50 of them end in an error after a request, none a
  `ValueError`, and keep their code;
- probes whose control call the family refuses or rejects for another reason (the field in
  any value, the control's own value, or a sibling field: 153 probes, which say nothing
  about the probed check);
- probes of a member that needs a tool absent from the test environment (2 probes);
- checks against what the device holds;
- the path past a read the test stub cannot take there (60 probes in 34 members), read by
  hand.

Other places that cite these figures refer here.

Decisions taken for the rows of (b) that offered a choice:

- `SdwanPolicyManager.set_active_active_vpn`: the family whose tunnels are always concurrent
  raises; the full sentence lands ("raises where tunnels are always concurrent or never;
  `False` refused per value").
- `UplinkSelectionRule`: a preferred uplink the family cannot express is refused per value,
  as is a match.
- `ShapingRule` limits: the landed wording stands ("refused per value, or written in the
  nearest form the family has with the loss stated"); one appliance family writes its
  per-client limit in both directions with the loss stated.
- `SyslogConfig.set_syslog_servers`: a family with a stated maximum number of destinations
  refuses a longer list per value; "a fixed number of setting slots" goes.
- `FirstHopSecurity`: the global scope is every VLAN, with the loss stated where the plane
  has no global form; the switch family that refused `GLOBAL` maps it. The released
  `set_dhcp_snooping` sentence that let a switch-wide-only product map `PER_VLAN` to
  `GLOBAL` loses its mapping half: no reference driver maps, and those planes refuse
  `PER_VLAN` per value after the caller-error check.
- `InterfaceDhcpConfig`: in `RELAY` the relay targets are required; an empty list is a
  caller error, as on `VlanConfig` (P4).
- Rule i, "a stated loss of precision is admitted only where the design text names it":
  deferred, not dropped. A `docs:` PR after 0.14.0 names the losses the switch and SD-WAN
  appliance designs' drivers make and restores the sentence in "Per-value refusal"; until
  then the rule points at the verification question "Faithful mapping and precise types".

Sentences written narrower than (b), with the reason:

- **Rules i and ii, "before any request".** Replaced by the order of checks above: "before
  any request" holds for a check that depends only on the arguments; a check that needs what
  the device holds comes after that read and before any write.
- **Rule i, "every value the plane cannot express is refused per value", and "a driver
  never approximates silently: it states each loss of precision where it makes it".** Not
  written; the rule keeps "where a member's docstring says a value is refused per value".
  Three switch families (five columns) write a voice VLAN on a non-access port as given,
  each marking its source unverified: whether their plane applies a voice VLAN there is not
  established, so neither a refusal nor a stated loss can be cited for it. `SwitchPort`
  keeps its narrower sentence (a family with no voice VLAN on a port refuses it per value);
  the other switch columns refuse it per value or refuse the member.
- **`ApplicationCategory`: rule i.** Not written. Two router families match a category
  through a group of that name the operator creates on the device, writing the member's
  word as the group's name; each states the precondition, and where no such group exists
  the rule matches nothing. That is neither a mapping nor a refusal, so the sentence holds
  only under the precondition. `L7Rule` gains the sentence for its category match, which
  holds on the five appliance families.
- **`LinkAggregationGroup.name`**: as (d), with its two stated exceptions.

Other differences from the proposal's wording, each in the `feat:` PR's text:

- **`testoperations.pairs`.** The proposal has "a writer renders an unrestricted side as
  `any`". The docstring adds "or in the plane's own spelling where the plane spells it
  otherwise", since some planes write an unrestricted side as an unset field or a value
  of their own, and it states that `""` in the `PortForwardRule` ports is no port given.
- **Four docstring sentences on checks that depend only on the arguments,** which the
  proposal does not list, say "before any request" where they landed with "before any
  write": `AaaClient.update_server` (an accounting port given with *protocol* TACACS+),
  `InterfaceDhcpConfig` (a reserved range outside the given bounds; bounds on a family
  with no pool-bounds setting), and `WanConnection.set_wan_connection` with
  `WanConnectionConfig` (parts that contradict the mode). They follow from the first
  point of the check order.
- **The `GAPS.md` IPv6 entry** also names `PortMapping` (`src_cidr`, `internal_host`),
  which the proposal's list of address-text fields does not carry.
- **Delta (a), the bullet "The example `RELAY` with no relay targets is dropped",** stands
  as merged. A correction to it, recorded here only: what `main` refuses per value on
  `VlanConfig` is `RELAY` itself, on every appliance family, for want of a target field,
  not only `RELAY` with no relay targets.
- **The redaction of secret values on the appliance drivers** landed narrower than the
  alignment "Driver-facing rules and text" lists ("the redaction of secret values that the
  gateway, switch and router drivers apply, ported to the appliance drivers"). The appliance
  drivers elide URLs and free text in their error texts as the other sets' drivers do. The
  redaction of secret lines those sets apply is not carried over: no appliance record field
  is secret-typed, so there is no secret line to redact. It is carried over with the first
  secret-typed field an appliance record gains.

Outcomes of the verification, recorded for the reference drivers (no contract change).
Some of them rest on a reading the maintainer has not yet confirmed; the `feat:` PR's
description lists each. They are: when an `oui` from an address is reported at all, and
with it the address label per slot, the system bridge MAC address, the scope of a
hardware-model column, the step-2 count on the router set and the appliance outcome; and
the network and gateway the 4 interface-subnet columns read. A reading overturned later is
recorded as a dated delta, here and in the design records that cite this section.

- **`DeviceInfo.oui`.** The reference drivers report an `oui` from an address only where
  they establish vendor-built hardware: a positive identification, a source that exists
  only on such hardware, or a documented check of the vendor's virtual-product names;
  elsewhere they return `None`, the failure direction the rule's "never an address an
  operator or hypervisor can set" points to. A device's own published manufacturer-OUI field
  (step 1) is not derived from an address and needs no such check. A reference column that
  is one hardware product line states that scope; a virtual image of the same operating
  system is outside it. A factory-written address label per slot is read as a step-3
  burned-in source on one family. On one family the address its vendor calls a system
  bridge MAC address (the P1 evidence) is read as step 3 too. Step 2 names the base,
  chassis or system MAC. The vendor reference describes this address only as the bridge
  MAC address of the device, and does not say that it is the device's base, chassis or
  system address, so the driver does not claim step 2 and marks the source inferred.
- **P1 evidence, router families.** The line "an address the vendor text calls base or
  chassis is published on 3 of 8" stands as the evidence read. The outcome: `oui` from the
  base or chassis address (step 2) on one router family, from an inferred burned-in source on
  the vendor's own hardware (step 3) on five, and `None` on two, for which neither a positive
  identification of the vendor's hardware nor a documented check of its virtual-product names
  was found. The Affected line's "3 families" for step 2 on the router set reads 1. Across
  the 32 columns: a published field on 3, step 2 on 8, step 3 on 12, `None` on 8, refused on
  1. One appliance family whose virtual-product name could not be read returns `None`, so
  the controller-API device MAC is read on 6 columns, not 7. The managed-router and CPE
  gateway designs record the change as dated deltas.
- **`InterfaceDhcpConfig.network` and `gateway`.** The write sentences of the docstring,
  unreleased, now hold on every reference column that implements `InterfaceDhcp`. So does
  the read sentence of `get_interface_dhcp` (in server mode, the network and gateway of
  the pool the device holds), on the 19 columns that implement the member: 15 read both
  from the pool's own fields, and the 4 whose plane serves a pool only on the interface's
  own subnet return that interface's subnet and address, the pair their write accepts.
  Where a plane holds one of the two without the other, both read `None`. On one switch
  column a pool written under a network other than the interface's is not found by the
  read; the driver states it.

## Design delta (2026-12-04)

The maintainer's decisions of 2026-12-04, taken before the 0.14.0 release and carried by
PR #113. No proposal item's signature, model or placement changes. The same PR trims three
record fields that no release carries (`NtpSyncState.last_sync` and `WpsState.remaining_s`
removed, `AutoPortMappingEntry.remaining_lease_s` renamed `lease_remaining_s`); those are
no item of this proposal, and are recorded in the dated 2026-12-04 deltas of
`docs/architecture/cpe-gateway-protocol-design.md` and
`docs/architecture/managed-router-protocol-design.md`. No reference driver fills
either removed field; `last_sync` is re-added as a defaulted field when a consumer needs it
(`packages/testprotocols/GAPS.md`, 2026-12-04). Sections (a) to (e) above stand as
records and are not edited.

### (f) Two points of the check order become a recommended order

**What changed.** "Driver-facing rules" (`docs/archetypes/README.md`) no longer states the
check order of (e) in four points. It states three things as contract: a caller error or a
refusal is raised before any write to the device; a member a family does not support at all
is refused and sends nothing; a caller error is a `ValueError` and a per-value refusal the
unsupported-capability error, with the sentence of (e) that tells the two apart. Two points
are demoted to a recommended order, on which a driver is not graded: point 1 (a check that
depends only on the call's arguments comes before any request, reads included) and point 3
(among checks that need the same information, a caller error ranks before a per-value
refusal). Point 2 is covered by "before any write", and point 4 is kept. The rules
"Per-value refusal" and "Caller error" say "before any write" where they said "in the check
order". The four docstring sentences that (e) lists as moved to "before any request"
(`AaaClient.update_server`, `InterfaceDhcpConfig` twice, `WanConnection.set_wan_connection`
with `WanConnectionConfig`) say "before any write" again.

**Why.** A test author can observe points 1 and 3 only on a call that is already wrong: the
call raises in either order, and "before any write" already leaves the device as found. The
verification behind the two points left more probes out of its judgement than it judged.
A rule with that little to show to a test author is advice to a driver author, not contract.

**What stands.** The paragraphs of (e) on the verification ("The verification behind them",
"The probes do not show") stand as a record of what was measured on the reference drivers;
"Driver-facing rules" points to (e) only for how far that measurement reaches: the reference
drivers follow the recommended order for the checks they make, as far as (e) measured. A
member docstring that states an order of its own keeps it: the per-VLAN call without its
VLAN (`FirstHopSecurity`) and the malformed digest (`ImageSource.checksum_sha256`), and the
three that say "before any I/O": an accounting port given with TACACS+
(`AaaClient.add_server`), pool bounds outside a given *network* (`InterfaceDhcpConfig`), and
a checksum given to a family that publishes no SHA-256 check (`DeviceLifecycle.stage_image`).
`DhcpMode.RELAY` with no relay targets (`VlanConfig`, `InterfaceDhcpConfig`) is a
`ValueError` before any write, as "Caller error" has it. The dated 2026-12-03 paragraphs of
the archetype design documents that say "before any request" record what the reference
drivers do, and bind no other driver.

**Docstrings shortened, meaning unchanged.** The same PR shortens three kinds of record
docstring. `LinkAggregationGroup` keeps the meaning of (d) and its two exceptions, and no
longer cites (d). `LinkHealthReport` keeps its pointer to the SD-WAN appliance design's
verification record. The records with a text and a typed form of one value say what the two
forms are and point to `testoperations.pairs` for the read; the rule itself stays in
`CONTRIBUTING.md` ("Versioning"), which now also says that a driver filling both forms
describes the same value in each. The announced narrowings keep their `Deprecated:`
sentence and at most one sentence of meaning: the two meanings of an empty
`RedundancyGroup.virtual_ip` or `interface` (P2) are now in the sentence before it, and
the `Deprecated:` sentence keeps the outcome of `None` on `GatewayRedundancy.set_group`.

**Four released members gain a stated meaning.** Decided by the maintainer for the same
PR. Each sentence is in the member's or record's own docstring, and no rule of
"Driver-facing rules" changes. The reference drivers that differed from a sentence are
aligned in the reference corpus with this PR.

- `SyslogServer.roles`: an empty list means the destination receives every message of the
  roles the family can map (all messages on a family with no selection per destination); a
  family whose mappable roles do not cover every message it sends states the loss in its
  driver. A family that selects messages per role writes every role it can map for
  an empty list, reads those roles back, and refuses, per value, a role it cannot map. A
  family with no selection per destination accepts any roles and sends each destination
  what the device sends; on a read it reports the roles whose messages it sends, at least
  `SyslogRole.EVENT_LOG`, never an empty list. `SyslogConfig.get_syslog_servers` does not
  report a destination the device holds that receives no messages;
  `SyslogConfig.set_syslog_servers` replaces the whole destination list, and so also removes
  such a held destination.
- `OneToOneNatRule.allowed_inbound`: an empty list states no inbound allowance of the
  rule's own, and whether inbound traffic passes is then the device's own firewall policy.
  A family that cannot hold an allowance refuses a non-empty list per value. A family whose
  plane requires an allowance on every rule writes the widest one for an empty list and
  reads that rule back with that widest allowance, not as an empty list, so a test sees that
  inbound traffic is admitted; the driver states the loss.
- `StaticRoute.name`: a free name where the family holds one (a name, description or
  comment field). A family with no such field accepts only the destination prefix as the
  name and refuses another name per value. On such a family a second `add_static_route`
  for the same prefix updates that route in place (the member is keyed by name). The
  released words "or a driver-side mapping" go.
- `NtpServer.prefer`: a family that cannot mark a preferred server refuses `prefer=True`
  per value.

An inbound allowance, a route name and a preferred-server mark the family cannot hold
are refused, never dropped. Syslog roles differ: a family with no selection per destination
accepts them and sends more than was asked, and its read shows what it sends.
`InterfaceDhcpConfig.pool_start` and `pool_end` need no new sentence: `None` bounds are the
whole subnet, a write replaces the held configuration, and a read returns `None` where the
pool is the whole subnet.
