# Proposal: servers, port channels and address bindings that a read leaves out

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `servers-channels-bindings` — maintainer-originated: a test sees every AAA, NTP and syslog server, every port channel and every address binding the device holds, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

Six reads leave an object out, or give a value the device did not state: the record cannot say what it holds.

| Item | Member or record | Change | In 0.13.0 | Mechanism |
| --- | --- | --- | --- | --- |
| P1 | `AaaClient`, `AaaServerConfig` | every server is an entry; new `server_id`, `held_in`, `vrf`, `group_vrfs` | the record, under its old name | deprecate, changed at once |
| P2 | `NtpServer` | new `vrf`, part of the key | yes | defaulted field |
| P3 | `LinkAggregationGroup.mode` | `None` for a group without a port, where the ports hold the mode | yes | deprecate, changed at once |
| P4 | `SyslogConfig` | destinations and switch of every segment, by `vrf` | the server list, without `vrf` | extend |
| P5 | `SyslogRole`, `SyslogServer` | new role `NONE`; new `other_messages` | yes | defaulted field |
| P6 | `BindingSource` | new member `UNKNOWN` | yes | extend |

The maintainer decided on 2026-12-27 that these needs are solved before 0.14.0. All else here is proposed. The text
of `SyslogServer.vrf` and `transport` comes with `2026-12-25-syslog-transport.md`. The meaning of `vrf` ("One
meaning of `vrf`") comes with `2026-12-27-every-rule-shown.md`, which is under review; P1, P2 and P4 only use it.

### P1 — capability protocol `AaaClient`: every server the device holds

- **Item**: P1, capability protocol (`AaaClient`), with the model `AaaServerConfig`.
- **Need**: a device holds the RADIUS server 192.0.2.10 by address, without a name. Another device holds 192.0.2.11
  as the second server of an entry. `list_servers` shows neither. A test that checks "only the agreed servers may
  authenticate" passes, although both can log an operator in. A third server is reached in the instance `mgmt`, and
  the read does not say so. The record requires a name and has no field for the other facts; `get_server_order` and
  `OperatorLogin` give names only.
- **Proposed design**: methods not shown, and arguments shown as `...`, stay as they are.

  ```python
  @dataclass
  class AaaServerConfig:
      name: str | None  # None: the device holds the server without a name of its own
      # address, port, acct_port, protocol, secret, acct_secret, enabled: unchanged
      server_id: str | None = field(default=None, kw_only=True)  # the device's own identifier
      held_in: str | None = field(default=None, kw_only=True)  # the entry or group it is part of
      vrf: str | None = field(default=None, kw_only=True)  # the instance the server itself names
      group_vrfs: tuple[str, ...] = field(default=(), kw_only=True)  # instances its groups name

  def add_server(self, name: str, ..., *, ..., vrf: str | None = None) -> None: ...
  def update_server(self, name: str | None = None, *, ..., server_id: str | None = None) -> None: ...
  def remove_server(self, name: str | None = None, *, server_id: str | None = None) -> None: ...
  def get_server(self, name: str | None = None, *, server_id: str | None = None) -> AaaServerConfig: ...
  def test_server_reachable(
      self, name: str | None = None, timeout: float = 5.0, *, server_id: str | None = None
  ) -> bool: ...
  ```

  *Docstring of `AaaServerConfig`*, **added**:

  > *server_id* is the device's own identifier of the server, as text; the driver's docstring states its form. It
  > holds every part that makes the server unique, the protocol, the instance and *held_in* included. A read always
  > fills it; it is ``None`` only on a record a caller builds. A caller never writes one.
  >
  > *name* is ``None`` where the server has no name of its own. A driver does not put the device's identifier
  > there, except where ``add_server`` takes only that as the name.
  >
  > *held_in* names the entry or server group this server is part of and exists only in: a further server of a
  > named entry, or a server private to a group. The first server of a named entry carries the entry's *name*, and
  > *held_in* ``None``. A group that only refers to a server is not *held_in*.
  >
  > *vrf* is the routing instance the server itself names; ``None``: it names none. *group_vrfs* holds the
  > instances named by the server groups that use it, sorted; ``()``: no such group names one. With ``None`` and
  > ``()`` the server is reached in the default instance.

  *Docstring of `list_servers`*, **replacing** the paragraph on `GAPS.md`:

  > Every server the device holds is reported, each as an entry of its own: one without a name, a further server
  > of a named entry, and one private to a server group included (``AaaServerConfig.held_in``).

  *Docstrings of the four members that select a server*, **added**:

  > Exactly one of *name* and *server_id* is given (``ValueError`` otherwise). *server_id* is taken from
  > ``list_servers``; one the device does not hold raises ``KeyError``. *name* selects the first server of the
  > entry.

  *Docstrings of `update_server` and `remove_server`*, **added**:

  > A server with *held_in* is changed or removed by its *server_id* where the family documents that write;
  > otherwise the call is refused per value. ``remove_server`` of a named entry also removes its further servers,
  > and ``update_server`` keeps them. The instance is kept: to change it, remove the server and add it again. A
  > changed part of the identifier, such as an address, gives the server a new *server_id*.

  *Docstring of `add_server`*, **added**:

  > *vrf* is the instance the server is reached in; ``None`` names none. One the device does not hold raises
  > ``KeyError`` before anything is sent. A family whose server entry has no form for it, or none for this protocol
  > or address family, refuses it per value.

  *Docstring of `get_server_order`*, **added**: "A server with *held_in* has no place of its own in this order. Any
  other server without a name makes the read raise the no-acknowledgement error, naming its *server_id*."

  *Migration.* A call that passes a name does not change. Code that uses `server.name` as text handles `None`.
  *Consumer check*: the callers at hand read names they wrote themselves. *Other form.* A field `further_servers` with
  the device's words: no address, port or secret to test.
- **Mechanism**: `deprecate`
  `name` is widened at once, under the no-period exception (`docs/architecture/precise-types-design.md`): reviewed
  families report no name for such a server, and a second field would leave the required `name` unfillable. The
  rest is defaulted.
- **Placement**: promote — `testprotocols.aaa_client`, `testprotocols.models.radius`.
- **Affected**: every driver of `AaaClient` (router and switch).
- **Neutrality evidence**: the reviewed router and switch families.

  | Family | Servers not shown today | Instance of a server, and source |
  | --- | --- | --- |
  | Cisco IOS XE | `server-private` in a group; the read raises over `radius-server host` | on the group: `ip vrf forwarding` (*Security Configuration Guide*, "Per VRF AAA"; *Command Reference*, `server-private (RADIUS)`) |
  | Cisco Catalyst | `server-private`; `radius-server host`, without a word | on the group, as IOS XE |
  | OneOS6 | a group with several servers; the read raises over a definition outside a group | `vrf` on the server, and `ip vrf forwarding` on the group (*Data Book*, 2.3.1 to 2.3.3) |
  | Junos (router) | a server without the driver's configuration group; keyed by address | `routing-instance` on the server, described for the management instance; another one is unverified (*CLI Reference*, `radius-server`, `tacplus-server`) |
  | Juniper EX (its TACACS+ servers take only the address as name) | `system radius-server`; an `access radius-server` no profile names; the read raises over several in a profile | as Junos |
  | Nokia SR OS | a server outside the driver's groups; keyed by index | a VPRN holds its own servers (*MD-CLI Command Reference* 25.3, `configure service vprn aaa remote-servers`) |
  | RouterOS | an entry without a comment; keyed by `.id` | `address=192.0.2.10@vrf1` (*RouterOS Manual*, "VRF") |
  | Comware | `secondary authentication`, up to 16 per scheme | `vpn-instance` on the server or the scheme, whose value wins; **dropped without a word today** (*Security Command Reference*, AAA) |
  | Huawei VRP | the read raises over a secondary server | `vpn-instance` on the server, RADIUS over IPv4 only; the read raises today (*Command Reference*, `radius-server authentication`) |
  | Arista EOS | a host line no group names; the read raises over a group with several | on the host line; unverified, "User Security" not at hand |
  | FortiOS | the secondary and tertiary server of an entry | none found |
  | AOS-CX | none; the driver gives the address or the key as name | part of the key (*REST API* 10.15, `/system/vrfs/{VRF.name}/radius_servers`) |
  | FortiSwitch, Meraki, Omada | none found | none found |
  | UniFi, Aruba Instant On | the capability is refused whole | — |

### P2 — model `NtpServer`: an NTP server of another routing instance

- **Item**: P2, model (`NtpServer`), with the docstrings of `NtpConfig` and `NtpSyncState`.
- **Need**: a device takes its time from 192.0.2.20 in the instance `mgmt`. `get_ntp_servers` returns `[]`. The test
  reports that no time server is configured, while the clock is synchronised. The record has no field for the
  instance, and `NtpSyncState.server` names a host only.
- **Proposed design**: one field.

  ```python
  vrf: str | None = field(default=None, kw_only=True)  # the instance; None = the default one
  ```

  *Docstring of `NtpServer`*, **replacing** the paragraph on identity:

  > *vrf* is the routing instance the server is reached in, by the rules of ``SyslogServer.vrf``. A server is
  > identified by *host* (an address by value, a name without regard to case) and *vrf* together. The same two
  > twice in a request is refused per value, and so is a second instance of one host on a family that identifies a
  > server by its host alone.

  *Docstrings of `get_ntp_servers` and `set_ntp_servers`*: the words on a server of another routing instance are
  **removed**. **Added**: "The list is the whole list, in every routing instance." The rule of
  `set_syslog_servers` on a removal that names less than the key is **added** to `set_ntp_servers`.

  *Docstring of `NtpSyncState`*, **added**: "Where the list holds *server* in several instances, this read does not
  say which one the clock follows." In `docs/archetypes/README.md`, *A whole-list write*, the words on an NTP server of
  another instance are **removed**.

  *Migration.* On most families `NtpServer("192.0.2.20")` means what it meant. On four it could name a server of
  another instance until now; there it now means the default one (evidence below). A list built by hand also
  removes the servers of other instances. Read the list first and write back what it gave. *Consumer check*: no
  caller at hand relies on a kept server.
  *Other form.* A `vrf=` argument on both members: a test must then know every instance before it can ask.
- **Mechanism**: `defaulted field`
  The longer reach of the released write is a change at once: one call cannot both keep and remove such a server.
- **Placement**: promote — `testprotocols.models.switch`, `testprotocols.ntp_config`.
- **Affected**: every driver of `NtpConfig` (router, switch, CPE gateway).
- **Neutrality evidence**: the reviewed router, switch and CPE gateway families.

  | Family | A server of another instance, today | A new server without `vrf` is written |
  | --- | --- | --- |
  | Cisco IOS XE, Catalyst | left out | `ntp server`, no `vrf` word: the global table (*Basic System Management Command Reference*) |
  | Comware; Huawei VRP | left out | no `vpn-instance`: the public network, also in the removal (*Command References*, `ntp-service unicast-server`) |
  | Junos (router) | left out | no `routing-instance`; one entry per address (*CLI Reference*, `server` (NTP)) |
  | Juniper EX | **reported as of the main table**, and kept by a write | as Junos; now another server than the held one |
  | Nokia SR OS | `management` **reported as of the main table**, and kept; a VPRN's left out | `router-instance "Base"`; `management` reads by its name (*MD-CLI Command Reference* 25.3, `configure system time ntp server`) |
  | OneOS6 | left out; the removal names the host alone | `sntp server`, no `vrf` word (*Data Book*, 2.1.8.4.2) |
  | RouterOS (router; gateway) | router: `@vrf` left out; gateway: the read raises over it; the client's own `vrf` is ignored | the bare address, where the client's `vrf` is `main`; otherwise refused (*CLI Reference*, `/system/ntp/client`) |
  | AOS-CX | left out | in the VRF `default` (*REST API* 10.15, `ntp_associations`) |
  | Arista EOS | left out | no `vrf` word; unverified, "System Clock and Time Protocols" not at hand |
  | FortiOS, FortiSwitch, Omada, FRITZ!Box, OpenWrt, prplOS, RDK-B | no instance found; any *vrf* is refused | as today |
  | Meraki, UniFi, Aruba Instant On | the member is refused | — |

  *RouterOS*: a bare address is reached in the client's `vrf`, so it reads that instance, and is written bare for it.
  With a client in `mgmt`, a server with `vrf=None` is refused until a page shows the form `@main`. *AOS-CX*: the
  client uses one VRF, `ntp_config_vrf`; a server of another one is held and not used, and the driver says so.

### P3 — model `LinkAggregationGroup`: a port channel without a port

- **Item**: P3, model (`LinkAggregationGroup.mode`), with the docstring of `LinkAggregation.list_groups`.
- **Need**: a switch holds `Port-channel5` without a member port. The mode is a setting of the ports, so there is
  none. Several drivers leave the channel out, and a test for leftover channels passes. Two report `LACP`, which the
  device never said. Every `AggregationMode` states a mode, so the record cannot say "none".
- **Proposed design**: the default stays `LACP`; only the type widens.

  ```python
  mode: AggregationMode | None = AggregationMode.LACP  # None: no port, and the ports hold the mode
  ```

  *Docstring of `LinkAggregationGroup`*, **added**:

  > *mode* ``None`` means that the group has no member port and the family holds the mode on the ports. A driver
  > never returns ``None`` because it could not read the mode: that read raises.
  >
  > A family that holds the mode on the ports gives *mode* to each listed port. With no port listed there is none
  > to give it to: any *mode* is accepted, the group is written without a port, and it reads back ``None``.
  > ``None`` with a member port is a ``ValueError``. A family that holds the mode on the group refuses ``None`` per
  > value.

  *Docstring of `list_groups`*, **replaced**: "Return every aggregation group, one without a member port included."

  *Migration.* `LinkAggregationGroup("Port-channel5", [])` keeps working and reads back `None`; code that reads
  `mode` handles that. This departs from "Reads back", since a value is accepted that reads back otherwise; the
  docstring says so. *Consumer check*: one test suite at hand expects `LACP` for an empty group and changes.
  *Other form.* A member `UNSTATED`: it would say that the device kept something back.
- **Mechanism**: `deprecate`
  Widened at once, under the no-period exception: the families below report no mode for such a group, and a second
  field would leave the released one reporting a false `LACP`.
- **Placement**: promote — `testprotocols.models.switch`, `testprotocols.link_aggregation`.
- **Affected**: every driver of `LinkAggregation`. One switch driver sends nothing for a new group without a port and
  a description; it must create the group.
- **Neutrality evidence**: the reviewed router and switch families.

  | Mode held on | Family | A group without a port, today |
  | --- | --- | --- |
  | the ports | Cisco Catalyst; Arista EOS | left out |
  | the ports | Cisco IOS XE (router); OneOS6 | **reads `LACP`** |
  | the group | Juniper EX | left out, although its mode is held |
  | the group | Junos (router), Comware, VRP, SR OS, FortiOS, RouterOS, AOS-CX, FortiSwitch | reported |
  | the group | Omada; needs 1 to 8 ports | does not occur |
  | not published | Meraki; reads `LACP`, unverified | does not occur |
  | — | UniFi, Aruba Instant On | the capability is refused |

  *Cisco*: "No channel groups are assigned. No mode is configured" (*Command Reference* 15.2(2)E, Catalyst,
  `channel-group`; the same operating-system line, an earlier release); `interface port-channel` creates the channel
  alone (*Interface and Hardware Component Command Reference*). *OneOS6*: *Data Book*, 3.3.3.3.1.2 and 3.3.3.3.1.3.
  *Arista EOS*: `channel-group <n> mode {on | active | passive}` on the port, as the driver writes it. That, and
  whether an empty channel stays, is unverified: the chapter "Port Channels and LACP" is not at hand.

### P4 — capability protocol `SyslogConfig`: the destinations and the switch of every segment

- **Item**: P4, capability protocol (`SyslogConfig`), with the docstring of `SyslogServer`. **It replaces a condition the
  maintainer accepted** in `2026-12-25-syslog-transport.md`, P1: a segment is reported only once a document
  establishes it as a routing instance. The new ground is the companion's meaning of `vrf`.
- **Need**: an appliance holds syslog destinations per segment. Segment `Guest` sends its log to 192.0.2.30. The read
  shows the global segment only, so a test of where logs leave the network misses it. `Guest` also has its own
  syslog switch, which no member reads.
- **Proposed design**: a segment is a `vrf`. The two switch members get the argument; neither is in 0.13.0.

  ```python
  def get_syslog_enabled(self, *, vrf: str | None = None) -> bool | None: ...
  def set_syslog_enabled(self, enabled: bool, *, vrf: str | None = None) -> None: ...
  ```

  *Docstring of `get_syslog_servers`*, **replacing** "One case is left out by design" to "the others are not
  reported": "A destination of a segment is reported with the segment's name as *vrf*."

  *Docstring of `set_syslog_servers`*, **replacing** the sentence on "a part of the network": "The list is the whole
  list, in every routing instance or segment. One that the list does not name ends without a destination."

  *Docstrings of the switch members*: the first sentence now speaks of the switch above the destinations of *vrf*.
  **Added**:

  > Where the family holds one switch per routing instance or segment, *vrf* names the one read or written; a name
  > the device does not hold raises ``KeyError``. A family with one switch for the device refuses a *vrf* per value.

  *Docstring of `SyslogServer`*, **replacing** "``None`` means the device's main table. The main table has no name in
  this contract: a driver refuses the family's own name for it":

  > ``None`` means the instance the driver works in by default, the same one as for routes and BGP; on most families
  > that is the device's main table. That instance has no other name here: a driver refuses the family's own name
  > for it

  This text follows open choice 2 as recommended. In `docs/archetypes/README.md`, *A whole-list write*, the words on a
  destination of a part of the network are **removed**, and "One meaning of `vrf`" names syslog beside routes and BGP.

  *Migration.* 0.13.0 had no `vrf`. A list built by hand now also removes the destinations of other segments. *Consumer
  check*: no caller at hand writes to a family with segments. *Other form.* A `segment` field: two for one question.
- **Mechanism**: `extend`
  Two arguments, and a longer promise for two members that no driver can give alone.
- **Placement**: promote — `testprotocols.syslog_config`, `testprotocols.models.syslog`.
- **Affected**: every driver of `SyslogConfig` takes the argument; two SD-WAN drivers change what they do.
- **Neutrality evidence**: the five reviewed SD-WAN appliance families.

  | Family | Destinations and switch | `vrf` |
  | --- | --- | --- |
  | Arista SD-WAN (VeloCloud) | per segment, each with `enabled`; at most 2 destinations per segment and 10 per Edge | the segment; `None` is the global one |
  | Catalyst SD-WAN | each destination has a VPN number, 0 to 65530 | the VPN; open choice 2 |
  | FortiGate, Prisma SD-WAN, Meraki MX | per device or network; no instance found | refused per value |

  *VeloCloud* (*SD-WAN 5.2 Administration Guide*, "Configure Syslog Settings for Edges"; *Portal API Guide* 6.1,
  `device_settings_syslog`). No page read calls a segment a routing instance. The guide holds BGP, OSPF and multicast
  settings per segment, and a note on DHCPv6 relay says that the server "must be reached through the same non-global
  segment". Device check: one prefix in two segments with two next hops. The vendor's SDK also has a switch
  `all_segments` on a collector; the API guide does not print it, so its effect is unverified. A new destination
  with `vrf=None` is written with it on, as today, and one that names a segment with it off. No field shows it:
  the driver states it as a loss. *Catalyst SD-WAN*: *Systems and Interfaces Configuration Guide*, "Configure System
  Logging". That VPN 0 is the main table is inferred.

### P5 — model `SyslogServer`: a destination that receives other messages, or none

- **Item**: P5, model (`SyslogRole`, `SyslogServer`), with the docstrings of `SyslogConfig`.
- **Need**: a device sends 192.0.2.40 only messages that no `SyslogRole` names, such as those of its wireless part.
  Another destination is held with nothing selected. Neither is listed: an empty role list would say "every
  message". `enabled=False` would say "switched off", and both are on. A test for unknown log destinations passes.
- **Proposed design**:

  ```python
  class SyslogRole(StrEnum):
      ...  # the four members, unchanged
      NONE = "none"  # no message that a member of this enum names; stands alone

  @dataclass
  class SyslogServer:
      ...  # unchanged
      other_messages: tuple[str, ...] | None = field(default=None, kw_only=True)  # the device's words
  ```

  *Docstring of `SyslogServer`*, **added**:

  > *other_messages* names, in the device's own words, the messages the destination receives that *roles* does not
  > state, a part of a role's messages included. A lowest severity is no such part: the role is reported, and the
  > driver's docstring names the limit. A read always fills the field; ``()`` means that there are none.
  > ``SyslogRole.NONE`` means that the destination receives no message that a role names. It stands alone, and never
  > means "switched off" (*enabled*). With ``NONE`` and ``()`` it receives nothing.
  >
  > On a write, *other_messages* ``None`` makes no statement: a held destination keeps them. A tuple replaces them,
  > and ``()`` removes them. Words are written as given, so that a removed destination can be put back; a word that
  > is not of the family's form is refused per value. ``NONE`` beside another role is a ``ValueError``. A family
  > with no selection per destination refuses ``NONE`` and any word per value, and a family that cannot hold a
  > destination without a selection refuses a request for one.

  *Docstring of `get_syslog_servers`*, **replacing** the sentence on the empty *roles* list: "*roles* is never empty in
  a read." The sentence of `set_syslog_servers`, and the words of `docs/archetypes/README.md` (*A whole-list write*), on
  a destination that no role selects a message for are **removed**.

  *Migration.* The roles of a destination read as before. The write now removes a destination that was hidden and that the
  list leaves out. A test that takes a non-empty list as "logs are sent" must look at the roles; one consumer at
  hand does so.
  *Other form.* A member `OTHER` with a companion for the words: question 10 rejects it, and a destination
  with the event log and wireless messages would then read another role list than today.
- **Mechanism**: `defaulted field`
  One enum member and one field, on the pattern of `unreported_matches`. It is not the raw-word companion of question
  10: the words name what the roles leave out, not an unknown role. The reach of the write changes at once, as in P2.
- **Placement**: promote — `testprotocols.models.syslog`, `testprotocols.syslog_config`.
- **Affected**: the drivers of the first five rows below; every other driver fills `()`.
- **Neutrality evidence**: the reviewed families of `SyslogConfig`.

  | Family | Selection per destination | Example of a word | `NONE` with no word |
  | --- | --- | --- | --- |
  | Meraki MX, Meraki MS | roles per product | `wirelessEventLog` | an empty role list; that it is accepted is unverified |
  | Junos; Juniper EX | facility and severity | `daemon info` | no facility, or severity `none`; unverified |
  | Nokia SR OS | the event streams of the log ids that name it | `change` | a collector no log id names |
  | RouterOS (router; gateway) | the rules that name the action | `dns`; `info,!debug` | an action no rule names |
  | Prisma SD-WAN | one flag per log type | `enable_dns_logging`, not read today | refused: events are always sent |
  | Arista SD-WAN (VeloCloud) | edge events, firewall events or both | none known | refused |
  | FortiOS (router) | forward traffic on or off | none | refused |
  | IOS XE, Catalyst, Catalyst SD-WAN, Comware, VRP, OneOS6, Arista EOS, AOS-CX, FortiSwitch, FortiGate, Omada, OpenWrt, prplOS, RDK-B | none that the driver writes | refused | refused |

  *Sources*: Meraki, "Syslog Server Overview and Configuration" and Dashboard API v1; it split two roles per product on
  10 March 2026. *Junos CLI Reference*, `syslog` (System), which does not list the severities. *SR OS MD-CLI Command
  Reference* 25.3, `configure log log-id source`. *RouterOS CLI Reference*, `/system/logging`, `topics`.
  The Juniper EX driver reports `EVENT_LOG` for a host with any selection; that read becomes true.

### P6 — model `BindingSource`: a binding whose source the device does not give

- **Item**: P6, model (`BindingSource`), with the docstrings of `FhsBinding`, `get_dhcp_bindings` and `set_dai`.
- **Need**: a switch keeps a table that binds a MAC address, an IP address, a VLAN and a port. A test checks that the
  entry of a printer is static, so that it never expires. On two families the table does not say how an entry came
  in. The driver reports `DYNAMIC_SNOOPING`, and the test fails on a correct switch. Both members are a claim.
- **Proposed design**:

  ```python
  UNKNOWN = "unknown"  # read only: the device does not say, or in a word the driver does not know
  ```

  *Docstring of `BindingSource`*, **added**:

  > ``UNKNOWN`` is for reads only: the entry is in the table, and the device does not say how it came in, or says it in
  > a word the driver does not recognise. As a request it is a ``ValueError``, before anything is sent.

  *Docstring of `FhsBinding`*, the note **replaced**: "A driver always sets *source* and never relies on the default.
  Static entries do not expire."

  *Migration.* A test that expects `DYNAMIC_SNOOPING` may read `UNKNOWN` on two families; the old value was a guess.
  *Consumer check*: no test at hand compares the source. *Other form.* `source: BindingSource | None`: a second way beside the cannot-tell member the contract uses.
- **Mechanism**: `extend`
  An enum member; the old result was silently wrong, so the read changes at once. It is **a dated departure from rule 2 of
  "The cannot-tell member"** (`docs/architecture/precise-types-design.md`), which keeps such a member out of an enum a
  caller passes, as `set_dai` does here. A second enum would change the released type of `FhsBinding.source`.
- **Placement**: promote — `testprotocols.models.switch`, `testprotocols.first_hop_security`.
- **Affected**: every driver of `FirstHopSecurity`.
- **Neutrality evidence**: the reviewed switch families.

  | Family | Source of an entry |
  | --- | --- |
  | FortiSwitch | no such column (*FortiSwitchOS 7.6.4 CLI Reference*, `get switch dhcp-snooping client-db-details`); whether static entries are in the table is unverified |
  | Omada | not in the record (*Open API* 6.2.0, `getDhcpSnoopImpbs`, `ImpbVO`), although static entries can be imported |
  | Arista EOS, Catalyst, Juniper EX, AOS-CX | given for each entry; an unknown word reads `UNKNOWN` |
  | Meraki, UniFi, Aruba Instant On | the read is refused |

## Affected documents

| Document | Change |
| --- | --- |
| `CHANGELOG.md`, *Breaking for driver authors* | all six items; no signature that a 0.13.0 caller uses breaks |
| `CHANGELOG.md`, *Consumer action* | `list_servers`: more entries, `name` can be `None`. `set_ntp_servers`: also removes servers of other instances; on four families a server without `vrf` now means the default instance. `set_syslog_servers`: also removes destinations of other segments and those that were hidden; with open choice 2, a server without `vrf` is sent through another VPN on one family. `list_groups`: `mode` can be `None`. `get_syslog_servers`: look for `NONE`. `get_dhcp_bindings`: `UNKNOWN` |
| `GAPS.md`, 2026-12-26, "objects that a read leaves out on some families" | the lines on `AaaClient`, `LinkAggregation` and `SyslogConfig` are closed |
| `docs/architecture/precise-types-design.md` | two instances of the no-period exception (P1, P3); the departure of P6 |
| `2026-12-25-syslog-transport.md` | a dated note on the replaced condition (P4) |

Check for every item: the read written back sends nothing, and the empty list removes every object above.

## Open choices for the maintainer

1. **Is a segment a `vrf` (P4)?** Recommended: yes. A test asks one question, "in which part of the device?", and
   `list_bgp_processes` already answers with the segment's name. No page calls a segment a routing instance. If the
   answer is no, P4 is withdrawn and the accepted condition stays.
2. **What does `None` mean for syslog on the family with service VPNs (P4)?**
   - *The service VPN of the inventory, as for routes and BGP; the transport VPN reads `"0"`.* A 0.13.0 call without
     `vrf` then sends the log through the service VPN, and removes a held destination in the transport VPN that the
     list does not name. The caller adds `vrf="0"` to keep it.
   - *The transport VPN, as today.* A 0.13.0 call does what it did. But `None` is then another VPN for syslog than
     for routes on one device, and a test that combines the two compares the wrong table without an error.

   Recommended: the first. The field is not released yet, so its meaning is free now. With the second, the exception
   goes into the docstring of `SyslogServer.vrf`.
3. **How is a server without a name shown (P1)?** Recommended: `name=None` with `server_id`. The device's key in
   `name` mixes names with addresses. One limit stays: `add_server` needs a name, so a test cannot put back a removed
   server that had none, or one that was part of an entry. A later release can add that without a break.
4. **One `BindingSource` for reads and requests (P6)?** Recommended: yes, as a recorded departure. A second enum for
   one member costs every reader of `FhsBinding.source` a changed type.
