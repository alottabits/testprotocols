# Proposal: harmonisation — one shape per shared concept across the four archetype sets

| Field | Value |
| --- | --- |
| Date | 2026-12-02 |
| Use case | `—` (maintainer-originated, no consumer use-case id) — one shape for each concept the four verified archetype sets share, so that a consumer migrates once and a driver author finds one rule |
| Round | 1 |
| Status | `under review` |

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
  to the vendor's own hardware. Virtual routers (Cisco Catalyst 8000V, Juniper vSRX,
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
- `RedundancyGroup.virtual_ip` and `interface: str` to `str | None` (a group that prints
  no address; a pair whose standby member holds none).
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
  `ManagedRouterDevice` on 8); no count was taken of the gateway families' counters.
- `OspfConfig` by `Ospf` (`L3Switch`, `ManagedRouterDevice`; the 7 L3 switch columns and
  the 8 router families).
- `EventLogEntry` by `DeviceHealth.read_log_entries` (`CpeGatewayDevice`,
  `ManagedRouterDevice`; 5 gateway and 8 router families) and the released
  `DeviceManagement` (`CpeDevice`, itself deprecated).

Drivers change nothing in 0.14.0 beyond the two alignments noted under "Reference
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
  Cisco IOS-XE) and 3 print discards (Ekinops OneOS6, Nokia SR OS, Huawei VRP).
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
unchanged. No lower rung fits (the record has no field for a point in time).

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
  where the plane binds one; `None` is the driver's default LAN interface, which the
  driver states. A family that cannot bind the given interface refuses it per value.
- No test needs either field yet; the item is admitted at rung 3 only, as a field the
  findings name, and the maintainer chose to keep it.

**Mechanism**: defaulted field
Two new fields with defaults on a released record: existing drivers and callers are
unchanged. No lower rung fits (the record has no field for either value).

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
  source the forwarding table took the route from.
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
- `BridgeConfig.stp_mode`: on a write (`L2Bridge.create_bridge`), `StpMode.OFF` disables
  spanning tree on the bridge and `None` leaves the family's default as the device sets
  it; on a read, `None` is "not reported". Four sentences on `main` say `None` is off and
  change in the `feat:` PR, which adds `OFF`: the `BridgeConfig` docstring and the
  `L2Bridge.get_bridge` docstring (unreleased, amended in place), and the CPE gateway
  design document's two "`None` = off" sentences.
- `StpMode`'s docstring "Seeded in full" becomes "grows on evidence", under the rule P5
  states.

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
`OFF` on the 9 switch columns that show an off state; 2 columns have no off mode in their
read and 3 cannot reach `get_mode`, and stay as they are; 2 gateway families map their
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
- `get_dscp_cos_map(self) -> dict[int, int]`: the whole DSCP-to-CoS table the device
  holds, one entry per DSCP value 0 to 63, defaults included. A write of some keys
  followed by the read shows those keys changed and the others as the device holds them;
  the docstring states this normalisation, so a test compares on the keys it wrote. The
  read returns the shape the released write takes; retyping the write's `dict` would be a
  rung-5 change of its own and is not proposed.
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
- No vocabulary growth or retype argued from one family: an enum member follows the rule
  P5 states (families of at least two vendors in at least two archetype sets, naming a
  routing protocol or route kind), and a field or member is argued on the families of the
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
- The contracts name `NotSupportedError`, which `testprotocols` does not define: one line,
  out of scope here.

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
  reports the first, as the others do.
- `OspfConfig.router_id`: the one switch column that prints an all-zero address for "no
  router id" reports `""`, the sentinel P2 announces.
- `EventLogEntry.hostname`: the 2 gateway families and 4 router families whose drivers
  substitute the device's own name where the log line carries no host write `""`, the
  sentinel P2 announces.

## Release and migration

- 0.14.0 is the carrier and ships only with this proposal implemented: it carries the CPE
  gateway and managed-router rows already unreleased and every item above. P2 adds
  *Deprecated* entries and register rows; P1 (amended), P6 (the new `set_mode` input),
  P8 and P10 are *Breaking for driver authors*; P3, P4 and P5 are *Added*; P5 and P6 add
  *Consumer action* rows for exhaustive matches; P9 is *Changed*. An unreleased row this
  proposal overtakes is amended in place, never doubled. The `feat:` PR is the last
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
