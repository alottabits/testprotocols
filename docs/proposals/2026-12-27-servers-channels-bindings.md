# Proposal: servers, port channels and address bindings that a read leaves out

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `servers-channels-bindings` — maintainer-originated: a test sees every AAA, NTP and syslog server, every port channel and every address binding the device holds, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

Five reads leave an object out, or fill in a value the device did not give, because the record has no way to
say what the device holds. Each item adds the missing value to the record.

| Item | Member or record | Change | In 0.13.0 | Mechanism |
| --- | --- | --- | --- | --- |
| P1 | `AaaClient`, `AaaServerConfig` | a server without a name is listed; new `entry_id` and `vrf` | the record, under its old name | deprecate, changed at once |
| P2 | `NtpServer` | new `vrf`, part of the key | yes | defaulted field |
| P3 | `LinkAggregationGroup.mode` | `None` for a group without a port, where the ports hold the mode | yes | deprecate, changed at once |
| P4 | `SyslogConfig` | a destination of another segment is listed with `vrf` | the read, without `vrf` | extend |
| P5 | `SyslogRole`, `SyslogServer` | new roles `OTHER` and `NONE`; new `other_roles` | yes | defaulted field |
| P6 | `BindingSource` | new member `UNKNOWN` | yes | extend |

**What is decided, and what is not.** The maintainer decided on 2026-12-27 that the need of each item is solved
before 0.14.0. Everything else here is proposed and open to the review: names, types, defaults and texts.

**What this rests on.** Some of the text it changes is not on `main` yet: `SyslogServer.vrf` and `transport`
come with `docs/proposals/2026-12-25-syslog-transport.md`. The meaning of `vrf` comes with
`docs/proposals/2026-12-27-every-rule-shown.md`, which is under review: the part of the device with its own
routes, whatever the family calls it. P1, P2 and P4 use that meaning; P4 depends on it.

### P1 — capability protocol `AaaClient`: a server without a name, and a server in a routing instance

- **Item**: P1, capability protocol (`AaaClient`), with the model `AaaServerConfig`.
- **Need**: a device holds the RADIUS server 192.0.2.10, entered by address, with no name. `list_servers` does
  not show it. A test that checks "only the agreed servers may authenticate" passes, although this server can
  log an operator in. A second case: a server is reached in the instance `mgmt`, and the read does not say so.
  A test that removes that server and adds it again puts it in the wrong instance.

  Checked, and why each fails: `AaaServerConfig.name` is a required `str`, so a driver would have to invent a
  name. `get_server_order` and `OperatorLogin` give names only. No field of the record holds an instance.
- **Proposed design**: the methods not shown, and the arguments shown as `...`, stay as they are.

  ```python
  @dataclass
  class AaaServerConfig:
      name: str | None  # None: the device holds the entry without a name
      # address, port, acct_port, protocol, secret, acct_secret, enabled: unchanged
      entry_id: str | None = field(default=None, kw_only=True)  # the device's own key
      vrf: str | None = field(default=None, kw_only=True)  # the instance the entry names

  def add_server(self, name: str, ..., *, ..., vrf: str | None = None) -> None: ...
  def update_server(self, name: str | None = None, *, ..., entry_id: str | None = None) -> None: ...
  def remove_server(self, name: str | None = None, *, entry_id: str | None = None) -> None: ...
  def get_server(self, name: str | None = None, *, entry_id: str | None = None) -> AaaServerConfig: ...
  def test_server_reachable(
      self, name: str | None = None, timeout: float = 5.0, *, entry_id: str | None = None
  ) -> bool: ...
  ```

  *Docstring of `AaaServerConfig`*, **added**:

  > *name* is ``None`` where the device holds the entry without a name. A driver does not put the device's key
  > in its place, except where ``add_server`` takes only that key as the name. *entry_id* is the device's own key of
  > the entry, as text. A read always fills it, and no two entries of ``list_servers`` have the same one; the
  > driver's docstring states its form. It can equal *name*. It is ``None`` only on a record a caller builds.
  >
  > *vrf* is the routing instance the entry itself names. ``None`` means that the entry names none. The device
  > then uses its main table, or the instance of the server group that uses the entry, where the family holds
  > the instance there; the driver's docstring says which.

  *Docstring of `list_servers`*, **replacing** the paragraph on `GAPS.md`:

  > Every server the device holds is reported: one without a name with ``name=None``, and one in a routing
  > instance with its *vrf*.

  *Docstrings of the four members that select a server*, **added**:

  > Exactly one of *name* and *entry_id* is given (``ValueError`` otherwise). *entry_id* is taken from
  > ``list_servers``; one the device does not hold raises ``KeyError``.

  *Docstring of `add_server`*, **added**:

  > *vrf* is the routing instance the server is reached in; ``None`` names none. An instance the device does
  > not hold raises ``KeyError`` before anything is sent. A family whose entry has no form for one refuses it
  > per value, and so does a family whose form does not cover this protocol or address family.

  *Docstring of `update_server`*, **added**: "The routing instance is kept. To change it, remove the server and
  add it again."

  **1. Writes.** `add_server` still needs a name. A server without a name can be updated and removed by
  `entry_id`. After a removal, `add_server` puts it back *with* a name; the unnamed form cannot be restored,
  and the docstring of `remove_server` says so.

  **2. Order.** `get_server_order` returns names. Where an unnamed server is part of the order, the read raises
  the no-acknowledgement error, now naming its `entry_id`, and so does the write. This is as today.

  **3. Migration.** Calls that pass a name do not change. Code that uses `server.name` as text must handle
  `None`. A test that counts the servers may now count more. A driver that gave an unnamed server its address as
  name now gives `None`; its caller uses `entry_id`.

  **4. The other form.** `name` could hold the device's key for an unnamed server. Then the caller cannot tell a
  name from an address, and a name that looks like an address answers for two servers.
- **Mechanism**: `deprecate`
  `name` is widened at once, under the no-period exception. First condition: three reviewed families report no
  name for such a server. Second: a second field beside `name` would leave the required `name` unfillable. The
  other fields and arguments have defaults. No lower rung fits: a driver cannot report the server without a name.
  *Consumer check* (2026-12-27, consumers at hand): the callers that read `name` read servers they named.
- **Placement**: promote — `testprotocols.aaa_client`, `testprotocols.models.radius`.
- **Affected**:
  - Every driver of `AaaClient` (router and switch): the new arguments, `entry_id` on every read.
  - `CHANGELOG.md`: *Breaking for driver authors*; *Consumer action* for `name` and for longer lists.
  - `GAPS.md`, 2026-12-26 "objects that a read leaves out on some families": the `AaaClient` line is closed. New
    entry: an instance that is held on the server group is not reported.
  - `docs/architecture/precise-types-design.md`: one more instance of the exception.
- **Neutrality evidence**: the reviewed router and switch families.

  | Family | A server without a name | Instance of a server |
  | --- | --- | --- |
  | Junos (router) | **yes**: keyed by address [1] | `routing-instance` on the server [1] |
  | Nokia SR OS | **yes**: keyed by an index [2] | a service VPRN holds its own servers [2] |
  | RouterOS | **yes**: keyed by `.id`; a comment is optional | `address=192.0.2.10@vrf1` [3] |
  | Cisco IOS XE, Catalyst | the older global form has none | on the server **group**, not on the server [4] |
  | Comware | no: the scheme name | `vpn-instance` on the server or on the scheme; the scheme's wins [5] |
  | Huawei VRP | no: the template name | `vpn-instance` on the server; for RADIUS with IPv4 only [6] |
  | OneOS6 | a definition outside a group | `vrf` on the server, also in its removal [7] |
  | Juniper EX | no: the access profile, or for TACACS+ the address, which is the name it takes | as Junos |
  | AOS-CX | **yes**: keyed by address and port; the driver gives the address or the key as name today [8] | part of the key [8] |
  | Arista EOS | no: the name of the server's own group | on the host line; unverified, no page read |
  | FortiOS, FortiSwitch, Meraki, Omada | no | none found; refused per value |
  | UniFi, Aruba Instant On | the capability is refused whole | — |

  On Comware the instance is dropped without a word today, so the server reads as if it were in the public
  network. On VRP the read raises. Both now report it.

  *Documents*:
  1. Junos OS CLI Reference, `radius-server` and `tacplus-server` (System), option `routing-instance`. The pages
     describe it for the management instance; that another instance works is unverified.
  2. SR OS 25.3 MD-CLI Command Reference Guide, `configure system security aaa remote-servers` and
     `configure service vprn aaa remote-servers`.
  3. RouterOS Manual, "Virtual Routing and Forwarding (VRF)", supported features.
  4. Cisco IOS XE Security Configuration Guide, "Per VRF AAA": `ip vrf forwarding` in the server group.
  5. H3C Comware Security Command Reference, AAA, `vpn-instance` (RADIUS scheme view) and
     `primary authentication`.
  6. Huawei VRP Command Reference, `radius-server authentication`, `hwtacacs-server authentication`.
  7. OneOS6 Data Book, section 2.3.1 (`radius-server`) and section 2.3.2 (`tacacs-server`).
  8. AOS-CX REST API 10.15, `/system/vrfs/{VRF.name}/radius_servers` and `tacacs_servers`.

  *Corpus impact*: three router drivers list servers they leave out today; nine fill `vrf`; all fill `entry_id`.

### P2 — model `NtpServer`: an NTP server of another routing instance

- **Item**: P2, model (`NtpServer`), with the docstrings of `set_ntp_servers` and `get_ntp_servers`.
- **Need**: a device takes its time from 192.0.2.20 in the instance `mgmt` and holds no server in the main
  table. `get_ntp_servers` returns `[]`. The test reports that no time server is configured, while the clock is
  synchronised. A whole-list write cannot remove that server either.

  Checked, and why each fails: the record holds a host, a preference and a state. `NtpSyncState.server` names
  only the server in use, by host. `SyslogServer` has the field; `NtpServer` has not.
- **Proposed design**:

  ```python
  @dataclass
  class NtpServer:
      host: str
      prefer: bool = False
      enabled: bool = field(default=True, kw_only=True)
      vrf: str | None = field(default=None, kw_only=True)  # the routing instance; None = main table
  ```

  *Docstring of `NtpServer`*, **replacing** the paragraph on identity:

  > *vrf* is the routing instance the server is reached in; ``None`` means the device's main table. The rules
  > of ``SyslogServer.vrf`` hold here: the family's own name for the main table, and any *vrf* on a family with
  > no form for one, are refused per value; one the device does not hold raises ``KeyError`` before anything is
  > sent. A server is identified by *host* (an address by value, a name without regard to case) and *vrf*
  > together. The same two twice in a request is refused per value. A family that identifies a server by its
  > host alone refuses a second instance of one host per value.

  *Docstrings of the two members*: the words on a server "of another routing instance" are **removed**. **Added**
  to `get_ntp_servers`: "A server in a routing instance is reported with its *vrf*." **Added** to
  `set_ntp_servers`: "The list is the whole list, in every routing instance."

  *`docs/archetypes/README.md`*, "Read and write reach", *A whole-list write*: the words on an NTP server of
  another routing instance are **removed**.

  | Request | Result |
  | --- | --- |
  | a held server left out, in any instance | removed |
  | the same host with another *vrf* | another server: the held one is removed, the new one added |
  | a removal that would also take a server the request keeps, since the family's removal names the host alone | refused per value, naming both |
  | `[]` | every server is removed, in every instance |

  **Migration.** `NtpServer("192.0.2.20")` means what it meant. A caller that writes a list built by hand now
  also removes the servers of other instances. To keep them, read the list first and add to it.

  **The other form.** A `vrf=` argument on both members, as `Ospf` and `Bgp` have. A test would then have to know
  every instance before it can ask, which is the present defect again.
- **Mechanism**: `defaulted field`
  The reach of the released write grows with it: a change at once, since one call cannot both keep and remove
  such a server. No released docstring promised to keep them. *Consumer check* (2026-12-27, consumers at hand):
  no caller was found that relies on a kept server.
- **Placement**: promote — `testprotocols.models.switch`, `testprotocols.ntp_config`.
- **Affected**: drivers of `NtpConfig` (router, switch, CPE gateway). `CHANGELOG.md`: *Breaking for driver
  authors*; *Consumer action*: "`set_ntp_servers` now also removes servers of other routing instances."
- **Neutrality evidence**: the reviewed router, switch and CPE gateway families.

  | Family | Form | Today |
  | --- | --- | --- |
  | Cisco IOS XE, Catalyst | `ntp server [vrf name]` [1] | left out |
  | Comware; Huawei VRP | `vpn-instance`, also in the removal [2][3] | left out |
  | Junos (router) | `routing-instance`; one entry per address [4] | left out |
  | Juniper EX | the same [4] | **reported as if in the main table** |
  | Nokia SR OS | the instance is part of the key; a VPRN by its name [5] | VPRN left out; `management` read as the main one |
  | OneOS6 | `sntp server … [vrf name]`; the removal names the host alone [6] | left out |
  | RouterOS (router, gateway) | `@vrf` on the server, else the client's own `vrf` [7] | left out |
  | AOS-CX | the list is held per VRF [8] | other VRFs left out |
  | Arista EOS | `ntp server vrf`; unverified, no page read | left out |
  | FortiOS, FortiSwitch, Omada, FRITZ!Box, OpenWrt, prplOS, RDK-B | none found | refused per value |
  | Meraki, UniFi, Aruba Instant On | the member is refused | — |

  Three families need care. **SR OS**: `None` is the instance `Base`; a server in `management` now reads
  `vrf="management"`. **RouterOS**: a server without `@vrf` is reached in the client's `vrf`, so the read reports
  that one. **AOS-CX**: the client uses one VRF, named on the system; a server of another VRF is held and not
  used, and the driver says so.

  *Documents*:
  1. Cisco IOS Basic System Management Command Reference, `ntp server`.
  2. H3C Comware Network Management Command Reference, NTP, `ntp-service unicast-server`.
  3. Huawei VRP Command Reference, section 5.4.26, `ntp-service unicast-server`.
  4. Junos OS CLI Reference, `server` (NTP).
  5. SR OS 25.3 MD-CLI Command Reference Guide, `configure system time ntp server … router-instance`.
  6. OneOS6 Data Book, section 2.1.8.4.2.
  7. RouterOS CLI Reference, `/system/ntp/client` and `/system/ntp/client/servers`.
  8. AOS-CX REST API 10.15, `/system/vrfs/{VRF.name}/ntp_associations`, and `ntp_config_vrf` on `/system`.

  *Corpus impact*: the drivers of the first nine rows change. The Juniper EX read is false today, not only short.

### P3 — model `LinkAggregationGroup`: a port channel without a port

- **Item**: P3, model (`LinkAggregationGroup.mode`), with the docstring of `LinkAggregation.list_groups`.
- **Need**: a switch holds `Port-channel5` with no member port. The mode is a setting of the ports, so the
  device holds none. Several drivers leave the channel out, and a test that checks for leftover channels passes.
  Two router drivers report `LACP` instead, which the device never said.

  Checked, and why each fails: `mode` is an `AggregationMode`, whose members each state a mode. No other member
  lists port channels.
- **Proposed design**: the default stays `LACP`; only the type widens.

  ```python
  mode: AggregationMode | None = AggregationMode.LACP  # None: no port, and the ports hold the mode
  ```

  *Docstring of `LinkAggregationGroup`*, **added**:

  > *mode* ``None`` means that the group has no member port and the family holds the mode on the ports, so the
  > group has no mode. A family that holds the mode on the group reports it, also for a group without a port. A
  > driver never returns ``None`` because it could not read the mode: that read raises.
  >
  > On a write, ``None`` with a member port is a ``ValueError``. A family that holds the mode on the group
  > refuses ``None`` per value. A family that holds it on the ports refuses a mode without a member port per
  > value, since the mode could not read back.

  *Docstring of `list_groups`*, **replaced**: "Return every aggregation group, one without a member port
  included." The paragraph on `GAPS.md` goes.

  | Request | Mode held on the ports | Mode held on the group |
  | --- | --- | --- |
  | `[]`, `mode=None` | the group is created, or its last ports leave it | refused per value |
  | `[]`, `mode=LACP` | refused per value | written |
  | ports, `mode=LACP` | written | written |
  | ports, `mode=None` | `ValueError` | `ValueError` |

  A family that cannot hold a group without a port refuses the empty list, as today.

  **Migration.** `LinkAggregationGroup("Port-channel5", [])` carries the default `LACP`. On a family with the mode
  on the ports it is now refused; pass `mode=None`. Code that reads `mode` must handle `None`.

  **The other form.** A member `UNSTATED`. It would say that the device kept something back; here there is
  nothing to state. `None` as the new default would change what every existing short call writes.
- **Mechanism**: `deprecate`
  Widened at once, under the no-period exception. First condition: the families below report no mode for such a
  group. Second: a second field beside `mode` leaves the released one reporting a false `LACP`. A driver alone
  cannot solve it. *Consumer check* (2026-12-27): one test suite at hand writes and reads an empty group with
  `LACP` on such a family; it passes `mode=None` after the change.
- **Placement**: promote — `testprotocols.models.switch`, `testprotocols.link_aggregation`.
- **Affected**: drivers of `LinkAggregation` (router and switch). `CHANGELOG.md`: *Breaking for driver authors*
  and *Consumer action*, with the migration line. `GAPS.md`, 2026-12-26: the `LinkAggregation` line is closed.
  `docs/architecture/precise-types-design.md`: one more instance of the exception.
- **Neutrality evidence**: the reviewed router and switch families.

  | Family | Mode held on | A group without a port, today |
  | --- | --- | --- |
  | Arista EOS (two models) | the ports [1] | left out |
  | Cisco Catalyst (two models) | the ports [2] | left out |
  | Cisco IOS XE (router) | the ports [3] | **reads `LACP`** |
  | OneOS6 | the ports [4] | **reads `LACP`** |
  | Juniper EX (two models) | the group [5] | left out, although its mode is held |
  | Junos (router) | the group [5] | reported |
  | Comware, VRP, SR OS, FortiOS, RouterOS, AOS-CX, FortiSwitch | the group | reported |
  | Omada | the group; needs 1 to 8 ports | does not occur |
  | Meraki | no mode published; reads `LACP`, unverified | does not occur |
  | UniFi, Aruba Instant On | the capability is refused | — |

  *Documents*:
  1. Arista EOS User Manual: "A LAG that is created with the channel-group command inherits the mode of the
     member port". That a channel stays after its last port leaves is unverified; the chapter "Port Channels and
     LACP" was not at hand.
  2. Cisco IOS 15.2(2)E Command Reference (Catalyst), `interface port-channel` and `channel-group`: "No channel
     groups are assigned. No mode is configured." The same operating-system line, an earlier release.
  3. Cisco IOS Interface and Hardware Component Command Reference, `interface port-channel`.
  4. OneOS6 Data Book, sections 3.3.3.3.1.2 and 3.3.3.3.1.3.
  5. Junos OS CLI Reference, `aggregated-ether-options`, `lacp`.

  *Corpus impact*: eight drivers change. The two Juniper EX drivers need no `None`; they list the group with the
  mode it holds.

### P4 — capability protocol `SyslogConfig`: a destination of another segment

- **Item**: P4, capability protocol (`SyslogConfig`); docstrings only. The record does not change.
- **Need**: an appliance divides the network into segments and holds syslog destinations per segment. Segment
  `Guest` sends its log to 192.0.2.30. `get_syslog_servers` shows the global segment only. A test that checks
  where logs leave the network misses that destination.

  Checked, and why each fails: `SyslogServer.vrf` could name the segment. The accepted text prevents it: it asks
  for a document that establishes a segment as a routing instance, and none was found.
- **Proposed design**: a segment is a `vrf`, by the meaning of the companion proposal. **This replaces a
  condition the maintainer accepted** in `docs/proposals/2026-12-25-syslog-transport.md`, P1. If accepted, that
  document gets a dated note.

  *Docstring of `get_syslog_servers`*, **replacing** the text from "One case is left out by design" to "the
  others are not reported":

  > A destination of another part of the device with its own routes, such as a segment, is reported with the
  > name of that part as *vrf*.

  *Docstring of `set_syslog_servers`*, **replacing** the sentence on "a part of the network":

  > The list is the whole list, in every routing instance or segment.

  *`docs/archetypes/README.md`*, *A whole-list write*: the words on a syslog destination of a part of the network
  are **removed**.

  **1. The read.** `None` is the global segment. Every other segment reads its name.

  **2. The write.** Each destination goes to the list of its segment. A segment the request does not name ends
  with an empty list. A segment the device does not hold raises `KeyError`. The family's maximum per segment is
  checked per segment. The name of the global segment is refused per value, pointing to `None`.

  **3. One entry that serves several segments.** Where the family has a switch that makes one entry serve every
  segment, the driver does not set it on a new entry that names a segment, and keeps it on a held one.

  **Migration.** 0.13.0 had no `vrf`. A caller that writes a list built by hand now also removes the destinations
  of other segments; read the list first and add to it.

  **The other form.** A field `segment` beside `vrf`: two fields for one question, and a caller would have to know
  which one the family uses.

  **4. What `None` is on a family with service VPNs.** For routes, BGP, VLANs and rules the companion proposals
  take the service VPN of the driver's inventory. For syslog it is the transport VPN today. This proposal keeps
  that (open choice 2). NTP does not arise: the SD-WAN appliance does not compose `NtpConfig`.
- **Mechanism**: `extend`
  No member is added; the promise of two members grows. A driver alone cannot do it, since the present text tells
  it to leave the destination out. *Consumer check*: no caller was found that writes to a family with segments.
- **Placement**: promote — `testprotocols.syslog_config`.
- **Affected**: one driver. `CHANGELOG.md`: *Breaking for driver authors*; *Consumer action* on the longer reach
  of the write. `GAPS.md`, 2026-12-26: the line on another segment is closed.
- **Neutrality evidence**: the five reviewed SD-WAN appliance families.

  | Family | Syslog destinations are held | `vrf` |
  | --- | --- | --- |
  | Arista SD-WAN (VeloCloud) | per segment: at most 2 per segment and 10 per Edge [1] | the segment |
  | Catalyst SD-WAN | per device, each with a VPN number, 0 to 65530 [2] | the VPN number; `None` is VPN 0 |
  | FortiGate, Prisma SD-WAN, Meraki MX | per device or network; no instance found | refused per value |

  *Is a segment a routing instance?* No page read says so in those words. The guide holds BGP, OSPF and multicast
  settings per segment. It also says that a server behind an interface of a non-global segment "must be reached
  through the same non-global segment" [1]. That fits the proposed meaning, a part with its own routes. Device
  check: the same prefix in two segments with two next hops; two entries in the route table settle it.

  Unverified: whether the settings of a segment apply while its Edge override is off. The driver sends the
  override as held, as today.

  *Documents*:
  1. VeloCloud SD-WAN 5.2 Administration Guide, "Configure Edge Overrides": "Configure Syslog Settings for Edges"
     and the DHCP server notes.
  2. Cisco Catalyst SD-WAN Systems and Interfaces Configuration Guide, IOS XE 17.x, "Configure System Logging".
     The page does not say that VPN 0 is the main table; that is inferred.

  *Corpus impact*: one driver reads and writes every segment.

### P5 — model `SyslogServer`: a destination that receives other messages, or none

- **Item**: P5, model (`SyslogRole` and `SyslogServer`), with the docstrings of `SyslogConfig`.
- **Need**: a device holds the destination 192.0.2.40 and sends it only messages that no `SyslogRole` names, such
  as those of its wireless part. Another destination is held with nothing selected. Neither is listed. An empty
  role list would say "every message", which is false for both. A test for unknown log destinations passes.

  Checked, and why each fails: `roles` has four members, and `[]` is taken. `enabled=False` means that the
  destination is switched off; these two are on.
- **Proposed design**:

  ```python
  class SyslogRole(StrEnum):
      EVENT_LOG = "event_log"
      FLOWS = "flows"
      SECURITY = "security"
      URLS = "urls"
      OTHER = "other"  # messages that no other member names
      NONE = "none"  # no message at all; stands alone

  @dataclass
  class SyslogServer:
      # host, port, roles, enabled, transport, vrf, tls_profile: unchanged
      other_roles: tuple[str, ...] | None = field(default=None, kw_only=True)  # the device's words
  ```

  *Docstring of `SyslogServer`*, **added**:

  > ``SyslogRole.OTHER`` in *roles* means that the destination also receives messages the driver has no other
  > role for, or only a part of a role's messages. *other_roles* names them in the device's own words. A read
  > always fills it: ``()`` where there are none, and one or more words exactly where *roles* holds ``OTHER``.
  > ``SyslogRole.NONE`` means that the destination is held and nothing selects a message for it. It stands alone,
  > and never means "switched off" (*enabled*). An empty *roles* list keeps its meaning.
  >
  > On a write, *other_roles* ``None`` makes no statement: a held destination keeps its other messages, whether
  > or not *roles* holds ``OTHER``. ``()`` removes them. Words are written as given, and need ``OTHER`` in
  > *roles*. ``NONE`` removes every selection, the device's own words included.
  >
  > These are caller errors (``ValueError``): ``NONE`` beside another role or beside words, words without
  > ``OTHER``, and ``OTHER`` with ``()``. ``OTHER`` without words for a destination that holds none is refused
  > per value. A family with no selection per destination refuses ``OTHER`` and ``NONE`` per value; so does a
  > family that cannot hold a destination without a selection for ``NONE``.

  *Docstring of `get_syslog_servers`*, **replacing** the last sentence: "An empty *roles* list is never returned.
  A destination that receives only other messages reads ``[SyslogRole.OTHER]``, and one that receives none reads
  ``[SyslogRole.NONE]``."

  *Docstring of `set_syslog_servers`*, and *`docs/archetypes/README.md`*, *A whole-list write*: the words on a
  destination that no role selects a message for are **removed**.

  | Request for a held destination | Result |
  | --- | --- |
  | `[EVENT_LOG]` | the event log; the device's other messages stay, and read back as `OTHER` |
  | `[EVENT_LOG]`, `other_roles=()` | the event log only |
  | `[OTHER]`, with the words of the read | those messages only |
  | `[NONE]` | nothing is selected |
  | the destination left out | removed; before, it was kept without a word |

  **Migration.** A 0.13.0 list writes what it wrote for the destinations it names. Three things change for a
  caller. The write now removes a destination that was hidden. A read may hold `OTHER` beside the known roles, so
  compare with `in`, not with an equal list. A test that takes a non-empty list as "logs are sent" must also look
  for `NONE`.

  **The other form.** A flag `receives_nothing`, with the other messages left to the driver's docstring. The test
  would then still not see that a destination receives more than its roles say.
- **Mechanism**: `defaulted field`
  Two enum members and one defaulted field. The change in what the write removes is made at once, as in P2.
  *Consumer check* (2026-12-27): one consumer at hand takes a non-empty list as "forwarding"; it needs the check
  for `NONE`. No lower rung fits: every value of `roles` has a meaning already.
- **Placement**: promote — `testprotocols.models.syslog`, `testprotocols.syslog_config`.
- **Affected**: the drivers of families with a selection per destination. `CHANGELOG.md`: *Breaking for driver
  authors* and *Consumer action*. `GAPS.md`, 2026-12-26: the line on messages of other products is closed.
- **Neutrality evidence**: the reviewed families of `SyslogConfig`.

  | Family | Selection per destination | `OTHER`, with an example word | `NONE` |
  | --- | --- | --- | --- |
  | Meraki MX, Meraki MS | roles per product [1] | yes: `wirelessEventLog` | an empty role list; unverified that it is taken |
  | Junos; Juniper EX | facility and severity [2] | yes: `daemon info` | no facility, or severity `none`; unverified |
  | Nokia SR OS | the event streams of the log ids that name it [3] | yes: `change` | a collector no log id names |
  | RouterOS (router, gateway) | the rules that name the action [4] | yes: `dns`; `info,!debug` | an action no rule names |
  | Prisma SD-WAN | one flag per log type | yes: `enable_dns_logging` | refused: events are always sent |
  | Arista SD-WAN (VeloCloud) | edge events, firewall events or both | no other word known | refused |
  | FortiOS (router) | forward traffic on or off | refused | refused |
  | IOS XE, Catalyst, Catalyst SD-WAN, Comware, VRP, OneOS6, Arista EOS, AOS-CX, FortiSwitch, FortiGate, Omada, OpenWrt, prplOS, RDK-B | none that the driver writes | refused | refused |

  *Meraki.* The vendor split two roles per product on 10 March 2026, and an existing configuration keeps both
  halves selected [1]. So many servers of a combined network will read `OTHER` beside the appliance's own roles.

  *Junos.* A read today either leaves such a host out, or raises for the whole list when it selects only
  facilities no role names. The Juniper EX driver reports `EVENT_LOG` for a host with any selection. All three
  become true reads.

  *Documents*:
  1. Meraki, "Syslog Server Overview and Configuration", "Types of syslog messages"; Dashboard API v1, "Updates
     the syslog servers configuration for a network", and the example reply of the roles by network.
  2. Junos OS CLI Reference, `syslog` (System), `host`. The page does not list the severities; that `none` selects
     nothing, and that a host without a facility can be committed, is unverified.
  3. SR OS 25.3 MD-CLI Command Reference Guide, `configure log log-id source` and `destination syslog`.
  4. RouterOS CLI Reference, `/system/logging`, `topics`: "A message matches only when it has every topic listed".

  *Corpus impact*: the drivers of the first five rows change; the others return `other_roles=()`.

### P6 — model `BindingSource`: a binding whose source the device does not give

- **Item**: P6, model (`BindingSource`), with the docstrings of `FhsBinding` and `set_dai`.
- **Need**: a switch keeps a table that binds a MAC address, an IP address, a VLAN and a port. A test checks that
  the entry of a printer is a static one, which never expires. On two families the table does not say how an
  entry came in. The driver reports `DYNAMIC_SNOOPING`, the default, and the test fails on a correct switch.

  Checked, and why each fails: `BindingSource` has two members, and each is a claim. `FhsBinding` has no other
  field that tells them apart.
- **Proposed design**:

  ```python
  class BindingSource(StrEnum):
      DYNAMIC_SNOOPING = "dynamic_snooping"
      STATIC = "static"
      UNKNOWN = "unknown"  # read only: the device does not say, or uses a word the driver does not know
  ```

  *Docstring of `BindingSource`*, **added**:

  > ``UNKNOWN`` is for reads only: the entry is in the table, and the device does not say how it came in, or says
  > it in a word the driver does not recognise. As a request it is a caller error (``ValueError``).

  *Docstring of `FhsBinding`*, the note **replaced**:

  > A driver always sets *source*, and never relies on the default: ``STATIC`` for a static entry, and
  > ``UNKNOWN`` where the device does not give the source. Static entries do not expire.

  *Docstring of `get_dhcp_bindings`*, **added**: "An entry whose source the device does not give is reported with
  ``BindingSource.UNKNOWN``, never left out."

  `set_dai(binding_source=BindingSource.UNKNOWN)` raises `ValueError` before any request. No other write takes a
  source.

  **Migration.** The default of `FhsBinding.source` stays. A test that expects `DYNAMIC_SNOOPING` may now read
  `UNKNOWN` on two families; its old result was a guess. Code that lists every member needs a third case.

  **The other form.** `source: BindingSource | None`. The contract uses a cannot-tell member for this case
  (`docs/architecture/precise-types-design.md`, "The cannot-tell member"), so `None` would be a second way.
- **Mechanism**: `extend`
  A member of a released enum. The false value is replaced at once: the old result was silently wrong. No lower
  rung fits, since each existing member is a claim. *Consumer check* (2026-12-27): no test code was found that
  compares the source of a binding.
- **Placement**: promote — `testprotocols.models.switch`, `testprotocols.first_hop_security`.
- **Affected**: drivers of `FirstHopSecurity`. `CHANGELOG.md`: *Breaking for driver authors* and *Consumer
  action*. No `GAPS.md` entry names this case.
- **Neutrality evidence**: the reviewed switch families.

  | Family | Source of an entry |
  | --- | --- |
  | FortiSwitch | the client table has no such column [1]; static entries are set per VLAN [2] |
  | Omada | the record holds port, IP, MAC, client and VLAN, and no source [3] |
  | Arista EOS, Catalyst, Juniper EX, AOS-CX | given for each entry; an unknown word reads `UNKNOWN` |
  | Meraki, UniFi, Aruba Instant On | the read is refused |

  *FortiSwitch can do better than `UNKNOWN`.* The static entries of a VLAN are part of its configuration [2]. A
  driver can compare the table with them: an entry with the same MAC address in that VLAN is `STATIC`. Whether the table
  also shows static entries, and the REST name of that setting, are unverified. Until a device shows both, the
  driver reports `UNKNOWN`.

  *Documents*:
  1. FortiSwitchOS 7.6.4 CLI Reference, `get switch dhcp-snooping client-db-details`.
  2. FortiSwitchOS 7.6.4 CLI Reference, `config switch vlan`, `config dhcp-snooping-static-client`; Administration
     Guide, "Specifying any DHCP-snooping static entries".
  3. Omada Open API 6.2.0, `getDhcpSnoopImpbs`, schema `ImpbVO`. The same API imports "static impbs from file", so
     the table can hold static entries.

  *Corpus impact*: two drivers report `UNKNOWN`; four use it for a word they do not know.

## Verification

- **Records.** Unit tests: the new defaults; `NtpServer` with one host in two instances; `mode=None`.
- **Caller errors.** `ValueError` before any request for: both or neither of `name` and `entry_id`; `mode=None` with a
  port; each invalid mix of roles and words; `UNKNOWN` on `set_dai`.
- **Per driver.** For each object above: the read reports it; the read written back sends nothing; the empty list
  removes it, in every instance or segment.
- **On a device.** Every point marked unverified.

## Open choices for the maintainer

1. **A segment is a `vrf` (P4).** It replaces the condition accepted with the syslog proposal, and no page calls a
   segment a routing instance. Recommended: yes, together with the meaning of `vrf` in the companion proposal. If
   that meaning is not accepted, P4 is withdrawn and the present text stays.
2. **What `None` is for syslog on the family with service VPNs (P4).** Recommended: keep the transport VPN.
   Nothing changes for a caller. The price: `None` is another
   VPN for syslog than for routes on that family. The driver's docstring says so. The other choice is the service
   VPN of the inventory, with one meaning of `None` per device; the transport VPN then reads `"0"`.
3. **How to name a server without a name (P1).** Recommended: `name=None` and `entry_id`. The other form, the
   device's key in `name`, needs no new argument but mixes names with addresses.
4. **A server group that holds the instance (P1).** Two reviewed families keep it on the group, which no record
   shows. Recommended: not in this change; a `GAPS.md` entry, and the drivers say it.
5. **One `BindingSource` for reads and requests (P6).** Question 12 (*Ask or tag*) asks for two types where the
   members differ. Recommended: keep one, with `UNKNOWN` as a caller error. A second type would change the released
   type of `FhsBinding.source` for one member.
