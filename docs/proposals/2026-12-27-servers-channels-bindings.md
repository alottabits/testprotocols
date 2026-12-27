# Proposal: servers, port channels and address bindings that a read leaves out

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `servers-channels-bindings` — maintainer-originated: a test sees every AAA, NTP and syslog server, every port channel and every address binding the device holds, before 0.14.0 |
| Round | 2 |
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

The maintainer decided five points ("Decisions of the maintainer"); all else is proposed. The rules for `vrf` stand once,
in the text "One meaning of `vrf`" that `2026-12-27-every-rule-shown.md`, P1, adds to `docs/archetypes/README.md`: what
`None` is, and an instance that is not held, not listed, without a name, or one of two with one name.

**Order.** This change lands after that text is merged. If it changes, a sentence here that no longer agrees is changed
first. If it is declined, `SyslogServer.vrf` keeps the rules it states today, with decisions 2 and 3 in place of the main
table; P1 and P2 refer to that docstring, and the driver concerned states the inventory key of P4.

### P1 — capability protocol `AaaClient`: every server the device holds

- **Item**: P1, capability protocol (`AaaClient`), with the model `AaaServerConfig`.
- **Need**: a device holds the RADIUS server 192.0.2.10 by address, without a name. Another device holds 192.0.2.11
  as the second server of an entry. `list_servers` shows neither. A test that checks "only the agreed servers may
  authenticate" passes, although both can log an operator in. A third server is reached in the instance `mgmt`, and
  the read does not say so. The record requires a name and has no field for the other facts; `get_server_order` and
  `OperatorLogin` give names only.
- **Proposed design**: methods not shown, and arguments shown as `...`, stay as they are.

  ```python
  class AaaContainerKind(StrEnum):
      ENTRY = "entry"  # a named entry that holds several servers
      SERVER_GROUP = "server_group"

  @dataclass(frozen=True)
  class AaaContainer:
      kind: AaaContainerKind
      name: str

  @dataclass
  class AaaServerConfig:
      name: str | None  # None: the device holds the server without a name of its own
      # address, port, acct_port, protocol, secret, acct_secret, enabled: unchanged
      server_id: str | None = field(default=None, kw_only=True)  # the device's own identifier
      held_in: AaaContainer | None = field(default=None, kw_only=True)  # the object it is part of
      vrf: str | None = field(default=None, kw_only=True)  # the server's own instance
      group_vrfs: tuple[str | None, ...] = field(default=(), kw_only=True)  # where groups decide it

  def add_server(self, name: str, ..., *, ..., vrf: str | None = None) -> None: ...
  def update_server(self, name: str | None = None, *, ..., server_id: str | None = None) -> None: ...
  def remove_server(self, name: str | None = None, *, server_id: str | None = None) -> None: ...
  def get_server(self, name: str | None = None, *, server_id: str | None = None) -> AaaServerConfig: ...
  def test_server_reachable(self, name: str | None = None, ..., *, server_id: str | None = None) -> bool: ...
  ```

  *Docstring of `AaaServerConfig`*, **added**:
  > *server_id* is the device's own identifier of the server, as text, and the server's key; the driver's docstring
  > states its form. It holds every part that makes the server unique, the protocol, the instance and *held_in*
  > included. A read always fills it; it is ``None`` only on a record a caller builds. A caller never writes one, and a
  > test compares it only within one device.
  >
  > *name* is ``None`` where the server has no name of its own. A driver does not put the device's identifier
  > there, except where ``add_server`` takes only that as the name.
  >
  > *held_in* is the object this server is part of and exists only in: the named entry whose further server it is
  > (``ENTRY``), or the group it is private to (``SERVER_GROUP``). The first server of a named entry carries the
  > entry's *name*, and *held_in* ``None``. A group that only refers to a server is not *held_in*.
  >
  > *vrf* is the routing instance of the server itself: the one it names, else the one its named entry names.
  > ``None``: neither names one, or it is the default one, which has no other name here
  > (``docs/archetypes/README.md``, "One meaning of `vrf`"). With *group_vrfs* ``()`` the server is reached there.
  > *group_vrfs* is filled only where the server states no instance and the groups that use it decide: it holds
  > each instance they give, ``None`` for the default one, without repeats, and the server is reached in those. A
  > group whose instance has no effect on the server is not in it. Where a server and its group both state an
  > instance and the family's documents do not say which counts, the read raises the no-acknowledgement error.

  *Docstring of `list_servers`*, **replacing** the paragraph on `GAPS.md`:
  > Every server the device holds is reported, each as an entry of its own: one without a name, a further server
  > of a named entry, and one private to a server group included (``AaaServerConfig.held_in``).

  *Docstrings of the four members that select a server*, **added**:
  > Exactly one of *name* and *server_id* is given (``ValueError`` otherwise). *server_id* is taken from
  > ``list_servers``; one the device does not hold raises ``KeyError``. *name* selects by the name alone, whatever
  > the protocol and the instance. One that two held servers carry is refused per value, naming their *server_id*,
  > and nothing is picked or removed.

  *Docstrings of `update_server` and `remove_server`*, **added**:
  > A server with *held_in* is changed or removed by its *server_id* where the family documents that write, else
  > refused per value. ``remove_server`` of a named entry also removes its further servers; ``update_server`` keeps
  > them, and the instance: to change that, remove the server and add it again. A changed part of the identifier,
  > such as an address, gives a new *server_id*.

  In `update_server`, what follows a rejected *protocol* change ends "``list_servers`` then lists *name* twice, and each
  is reached by its *server_id*", in place of the sentence that `get_server` picks one and `remove_server` takes both.

  *Docstring of `add_server`*, **added**: "*name* is already registered where any held server carries it, in either
  protocol and in any instance." And:
  > *vrf* is the instance the server is reached in; ``None`` names none (``docs/archetypes/README.md``, "One meaning
  > of `vrf`"). A family whose server entry has no form for it, or none for this protocol or address family, refuses
  > it per value.

  *Docstring of `get_server_order`*, **added**: "A server with *held_in* has no place of its own in this order. Any
  other server of *protocol* without a name, and two that carry one name, make the read raise the no-acknowledgement
  error, naming their *server_id*." `set_server_order` then refuses the request per value.

  *Migration.* A call with a name that one held server carries does not change. Code that uses `server.name` as text
  handles `None`. *Consumer check*: the callers at hand read names they wrote themselves. *Other form.* A field
  `further_servers` with the device's words: no address, port or secret to test.
- **Mechanism**: `deprecate`
  `name` is widened at once, under the no-period exception (`docs/architecture/precise-types-design.md`): reviewed
  families report no name for such a server, and a second field would leave the required `name` unfillable. The
  rest is defaulted.
- **Placement**: promote — `testprotocols.aaa_client`, `testprotocols.models.radius`.
- **Affected**: every driver of `AaaClient` (router and switch).
- **Neutrality evidence**: the reviewed router and switch families.

  | Family | Servers not shown today | Instance of a server, and source |
  | --- | --- | --- |
  | Cisco IOS XE | `server-private` in a group; the read raises over `radius-server host` | on the group, which decides: `ip vrf forwarding` (*Security Configuration Guide*, "Per VRF AAA"; *Command Reference*, `server-private (RADIUS)`) |
  | Cisco Catalyst | `server-private`; `radius-server host`, without a word | on the group, as IOS XE |
  | OneOS6 | a group with several servers; the read raises over a definition outside a group | the server's own `vrf`; a group uses it only where "the VRF of the group" matches (*Data Book*, 2.3.1 to 2.3.3) |
  | Junos (router) | a server without the driver's configuration group; keyed by address | `routing-instance` on the server, described for the management instance; another one is unverified (*CLI Reference*, `radius-server`, `tacplus-server`) |
  | Juniper EX (its TACACS+ servers take only the address as name) | `system radius-server`; an `access radius-server` no profile names; the read raises over several in a profile | as Junos |
  | Nokia SR OS | a server outside the driver's groups; keyed by index | a VPRN holds its own servers (*MD-CLI Command Reference* 25.3, `configure service vprn aaa remote-servers`) |
  | RouterOS | an entry without a comment; keyed by `.id` | `address=192.0.2.10@vrf1` (*RouterOS Manual*, "VRF") |
  | Comware | `secondary authentication`, up to 16 per scheme | `vpn-instance` on the server, which "takes precedence over" the one of its scheme; **dropped without a word today** (*Security Command Reference*, AAA) |
  | Huawei VRP | the read raises over a secondary server | `vpn-instance` on the server, RADIUS over IPv4 only; the read raises today (*Command Reference*, `radius-server authentication`) |
  | Arista EOS | a host line no group names; the read raises over a group with several | on the host line; "User Security" not at hand, so the read raises over a server that names one |
  | FortiOS | the secondary and tertiary server of an entry | none found |
  | AOS-CX | none; the driver gives the address or the key as name | part of the key; `default` reads `None` (*REST API* 10.15, `/system/vrfs/{VRF.name}/radius_servers`) |
  | FortiSwitch, Meraki, Omada | none found | none found |
  | UniFi, Aruba Instant On | the capability is refused whole | — |

  A group decides on two families only, whose servers have no form for an instance. Elsewhere `group_vrfs` is `()`.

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

  The refusal of a key given twice is the present rule of `SyslogServer` and `NtpServer`. Whether it becomes a
  `ValueError` in every list is a separate decision; this sentence then follows it.

  *Docstrings of `get_ntp_servers` and `set_ntp_servers`*: the words on a server of another routing instance are
  **removed**. **Added**: "The list is the whole list, in every routing instance." The rule of
  `set_syslog_servers` on a removal that names less than the key is **added** to `set_ntp_servers`.

  *Docstring of `NtpSyncState`*, **added**: "Where the list holds *server* in several instances, this read does not
  say which one the clock follows." A field for it would give `None` two meanings: the default instance, and not
  published.

  *Migration.* On most families `NtpServer("192.0.2.20")` means what it meant. On four it could name a server of
  another instance until now; there it now means the default one (evidence below). A list built by hand also
  removes the servers of other instances. Read the list first and write back what it gave. *Consumer check*: no
  caller at hand relies on a kept server. *Other form.* A `vrf=` argument: a test must first know every instance.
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
  docstring says so. In `docs/archetypes/README.md`, "Reads back", it is **added**: "One exception:
  `LinkAggregationGroup.mode` of a group without a port, on a family that holds the mode on the ports. No port takes the
  mode, so any mode is accepted and `None` reads back."
  *Consumer check*: one test suite at hand expects `LACP` for an empty group and changes.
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

- **Item**: P4, capability protocol (`SyslogConfig`), with the docstring of `SyslogServer`. By the decision of 2026-12-27
  a segment no longer needs a document that establishes it as a routing instance.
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
  > Where the family holds one switch per routing instance or segment, *vrf* names the one read or written
  > (``docs/archetypes/README.md``, "One meaning of `vrf`"). A family with one switch for the device refuses a *vrf*
  > per value.

  *Docstring of `SyslogServer`*, the paragraph on *vrf* **replaced**:
  > *vrf* is the routing instance the destination is reached in, by the rules of ``docs/archetypes/README.md``, "One
  > meaning of `vrf`". ``None`` is the same instance as for routes and BGP. A family with no form for one refuses a
  > *vrf* per value; where one list holds for every instance of the device, the message says so.

  *Migration.* 0.13.0 had no `vrf`. A list built by hand now also removes the destinations of other segments. On the
  family with service VPNs, `set_syslog_servers([SyslogServer("192.0.2.30")])` sent the log through the transport VPN.
  It now uses the service VPN, and removes the held destination in the transport VPN; `vrf="0"` keeps it. *Consumer
  check*: no caller at hand writes to a family with segments. *Other form.* A `segment` field: two for one question.
- **Mechanism**: `extend`
  Two arguments, and a longer promise for two members that no driver can give alone.
- **Placement**: promote — `testprotocols.syslog_config`, `testprotocols.models.syslog`.
- **Affected**: every driver of `SyslogConfig` takes the argument; two SD-WAN drivers change what they do.
- **Neutrality evidence**: the five reviewed SD-WAN appliance families.

  | Family | Destinations and switch | `vrf` |
  | --- | --- | --- |
  | Arista SD-WAN (VeloCloud) | per segment, each with `enabled`; at most 2 destinations per segment and 10 per Edge | the segment; `None` is the global one |
  | Catalyst SD-WAN | each destination has a VPN number, 0 to 65530 | the VPN number; `None` is the inventory's service VPN |
  | FortiGate, Prisma SD-WAN, Meraki MX | per device or network; no instance found | refused per value |

  *VeloCloud* (*SD-WAN 5.2 Administration Guide*, "Configure Syslog Settings for Edges"; *Portal API Guide* 6.1,
  `device_settings_syslog`). No page read calls a segment a routing instance. The guide holds BGP, OSPF and multicast
  settings per segment, and a note on DHCPv6 relay says that the server "must be reached through the same non-global
  segment". The vendor's SDK also has a switch `all_segments` on a collector, on by default there; the API guide does
  not print it. The driver writes it on today. It now does not write it: a new destination takes the device's default, a
  held one keeps its value, and the driver states that a destination may also receive the log of other segments.
  *Routers, switches and CPE gateways* with a syslog switch hold it once for the device, and refuse a *vrf*.

  *Catalyst SD-WAN* (*Systems and Interfaces Configuration Guide*, "Configure System Logging"). Syslog uses the one
  inventory key that `2026-12-27-every-rule-shown.md`, P1, names for every capability. With one service VPN the
  key can be left out, and `None` is that VPN. With several and no key, `get_syslog_servers` raises the
  no-acknowledgement error, naming the key, and so does a write of a non-empty list. Today that read works.

### P5 — model `SyslogServer`: a destination that receives other messages, or none

- **Item**: P5, model (`SyslogRole`, `SyslogServer`), with the docstrings of `SyslogConfig`.
- **Need**: a device sends 192.0.2.40 only messages that no `SyslogRole` names, such as those of its wireless part.
  Another destination is held with nothing selected. Neither is listed: an empty role list would say "every
  message". `enabled=False` would say "switched off", and both are on. A test for unknown log destinations passes.
- **Proposed design**:

  ```python
  class SyslogRole(StrEnum):
      ...  # the four members, unchanged
      NONE = "none"  # no role in full; stands alone

  @dataclass
  class SyslogServer:
      ...  # unchanged
      other_messages: tuple[str, ...] = field(default=(), kw_only=True)  # the device's words; () = none
  ```

  *Docstring of `SyslogServer`*, **added**:
  > A role is listed only where the destination receives all of its messages. A lowest severity does not count
  > against it: the role is listed, and the driver's docstring names the limit. *other_messages* names, sorted and in
  > the device's own words, the messages the destination receives beside those roles, a part of a role among them; the
  > driver's docstring says which role such a word belongs to. ``()`` means that there are none.
  > ``SyslogRole.NONE`` means that the destination receives no role in full: with *other_messages* it receives those
  > alone, with ``()`` nothing. It stands alone, and never means "switched off" (*enabled*).
  >
  > On a write the destination receives what the record says and nothing else: a held one asked for with the same
  > words keeps them, and one asked for without them loses them. A word is written where the family's form can state
  > it, so that a removed destination can be put back; any other word that the held destination does not carry is
  > refused per value. ``NONE`` beside another role is a ``ValueError``. A family with no selection per destination
  > refuses ``NONE`` and any word per value, and a family that cannot hold a destination without a selection refuses
  > a request for one.

  *Docstring of `get_syslog_servers`*, **replacing** the sentence on the empty *roles* list: "*roles* is never empty in
  a read." The sentence of `set_syslog_servers`, and the words of `docs/archetypes/README.md` (*A whole-list write*), on
  a destination that no role selects a message for are **removed**.

  *Migration.* A role received in part is no longer listed. The write now removes a destination that was hidden and that
  the list leaves out, and the other messages of one that the list names without them: write back what the read gave.
  A test that takes a non-empty list as "logs are sent" must look at the roles; one consumer at hand does so.
  *Other form.* A member `OTHER` with a companion for the words: question 10 rejects it.
- **Mechanism**: `defaulted field`
  One enum member and one field, on the pattern of `unreported_matches`. One difference: a word no held object carries
  is written where the family can state it, since it is the whole selection. It is not the raw-word companion of
  question 10: the words name what the roles leave out, not an unknown role. The reach changes at once, as in P2.
- **Placement**: promote — `testprotocols.models.syslog`, `testprotocols.syslog_config`.
- **Affected**: the drivers of the first five rows below; every other driver fills `()`.
- **Neutrality evidence**: the reviewed families of `SyslogConfig`.

  | Family | Selection per destination | Example of a word | `NONE` with no word |
  | --- | --- | --- | --- |
  | Meraki MX, Meraki MS | roles per product | `wirelessEventLog` | an empty role list; a write is refused until the check |
  | Junos; Juniper EX | facility and severity; EX reads `EVENT_LOG` for any selection today, afterwards for `any` only | `daemon info`, read as `NONE` with that word | no facility, or severity `none`; a write is refused until the check |
  | Nokia SR OS | the event streams of the log ids that name it | `change` | a collector no log id names |
  | RouterOS (router; gateway) | the rules that name the action | `dns`; `info,!debug` | an action no rule names |
  | Prisma SD-WAN | one flag per log type | `enable_dns_logging`, not read today | refused: events are always sent |
  | Arista SD-WAN (VeloCloud) | edge events, firewall events or both | none known | refused |
  | FortiOS (router) | forward traffic on or off | none | refused |
  | IOS XE, Catalyst, Catalyst SD-WAN, Comware, VRP, OneOS6, Arista EOS, AOS-CX, FortiSwitch, FortiGate, Omada, OpenWrt, prplOS, RDK-B | none that the driver writes | refused | refused |

  *Sources*: Meraki, "Syslog Server Overview and Configuration" and Dashboard API v1; it split two roles per product on
  10 March 2026. *Junos CLI Reference*, `syslog` (System), which does not list the severities. *SR OS MD-CLI Command
  Reference* 25.3, `configure log log-id source`. *RouterOS CLI Reference*, `/system/logging`, `topics`.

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
  *Consumer check*: no test at hand compares the source. *Other form.* `source: BindingSource | None`: a second way
  beside the cannot-tell member the contract uses.
- **Mechanism**: `extend`
  An enum member; the old result was silently wrong, so the read changes at once. **A departure, accepted on
  2026-12-27, from rule 2 of "The cannot-tell member"** (`docs/architecture/precise-types-design.md`): that keeps it out
  of an enum a caller passes, as in `set_dai`. A second enum would change the released type of `FhsBinding.source`.
- **Placement**: promote — `testprotocols.models.switch`, `testprotocols.first_hop_security`.
- **Affected**: every driver of `FirstHopSecurity`.
- **Neutrality evidence**: the reviewed switch families.

  | Family | Source of an entry |
  | --- | --- |
  | FortiSwitch | no such column (*FortiSwitchOS 7.6.4 CLI Reference*, `get switch dhcp-snooping client-db-details`); `UNKNOWN` until the check |
  | Omada | not in the record (*Open API* 6.2.0, `getDhcpSnoopImpbs`, `ImpbVO`), although static entries can be imported |
  | Arista EOS, Catalyst, Juniper EX, AOS-CX | given for each entry; an unknown word reads `UNKNOWN` |
  | Meraki, UniFi, Aruba Instant On | the read is refused |

## Affected documents

| Document | Change |
| --- | --- |
| `CHANGELOG.md`, *Breaking for driver authors* | all six items; no signature that a 0.13.0 caller uses breaks |
| `CHANGELOG.md`, *Consumer action* | `list_servers`: more entries, `name` can be `None`. `set_ntp_servers`: also removes servers of other instances; on four families a server without `vrf` now means the default instance. `set_syslog_servers`: also removes destinations of other segments and those that were hidden; on the family with service VPNs, `SyslogServer("192.0.2.30")` without `vrf` now means the service VPN, and `vrf="0"` the transport VPN; with several service VPNs the inventory must name one, or the read raises. A list built without *other_messages* removes them. `list_groups`: `mode` can be `None`. `get_syslog_servers`: look for `NONE`. `get_dhcp_bindings`: `UNKNOWN` |
| `GAPS.md`, 2026-12-26, "objects that a read leaves out on some families" | the lines on `AaaClient`, `LinkAggregation` and `SyslogConfig` are closed |
| `GAPS.md`, new | `AaaClient.add_server` cannot put back a server without a name or with *held_in*; trigger: a test that has to restore one. `BindingSource`: a split into a request enum and a result enum, as the entry on `StpMode` of 2026-12-07; trigger: the next change to `FirstHopSecurity`, or a source the enum lacks |
| `docs/archetypes/README.md` | *A whole-list write*: the words on an NTP server of another instance (P2), on a destination of another part of the network (P4) and on one that no role selects a message for (P5) are removed. "Reads back": one exception (P3) |
| `docs/architecture/precise-types-design.md` | two instances of the no-period exception (P1, P3); the departure of P6, beside the note on `StpMode`, pointing to the new `GAPS.md` entry |
| `2026-12-25-syslog-transport.md` | a dated note on the replaced condition (P4) |

## Decisions reopened

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| An NTP server of another routing instance is left as held, since the record cannot name the instance | `2026-12-24-driver-rules.md`, P3; `2026-12-25-syslog-transport.md`, "Decisions reopened", row 2: "For `NtpConfig` the rule stays whole" | P2 | the record now names it; on two families the read was false, not only short |
| A part of the network is a *vrf* only once a document establishes it as a routing instance | `2026-12-25-syslog-transport.md`, P1, item 5 | P4 | decision 2 below |

## Device checks

| Check | Item | Until then |
| --- | --- | --- |
| A server's instance other than the management one, on the family whose page describes only that | P1 | read and written as asked; the device answers |
| The form of an address in the main table, where the NTP client works in another instance | P2 | refused per value |
| The instance of an NTP or AAA server, the channel mode and an empty channel, on the family whose chapters are not at hand | P1–P3 | AAA: the read raises; else as the driver writes it |
| One prefix in two segments with two next hops | P4 | decision 2 holds; the names are reported |
| What the collector's switch for all segments does, and its default | P4 | never written; stated by the driver |
| A destination held without any selection, on the families marked in P5 | P5 | a held one reads `NONE`; a write of one is refused per value |
| Whether the binding table holds static entries, on the family without a source column | P6 | `UNKNOWN`; if it holds none, `DYNAMIC_SNOOPING` |

## Verification

The read written back sends nothing, and the empty list removes every object above. Before the `feat:` PR merges, every
reference driver of the five capabilities implements its row, refuses per value where the row says so, raises on a
rejection or a missing acknowledgement, and reads no state back after a write.

## Decisions of the maintainer, 2026-12-27

1. These needs are solved before 0.14.0.
2. `vrf` names the part of the device with its own routes, whatever the family calls it, a segment and a service VPN
   included. This replaces the condition accepted for syslog in `2026-12-25-syslog-transport.md`, P1.
3. On the family with service VPNs, `None` for syslog is the service VPN of the inventory, as for routes and BGP. The
   transport VPN is `"0"`.
4. A server without a name reads `name=None` with its `server_id` (P1). One limit stays: `add_server` needs a name, so
   a test cannot put back a removed server that had none, or one that was part of an entry.
5. One `BindingSource` serves reads and requests, recorded as a departure (P6).

## Round 2 — response to conditions

| Condition | Resolution |
| --- | --- |
| C1 | **Order** in the Summary, with what holds if the other text changes or is declined |
| C2 | *server_id* is the key. *name* alone selects; two servers of one name are refused, never picked, in every member |
| C3 | *held_in* is a record of kind and name. One tag is enough: no server is both a further server and private to a group |
| C4 | The server's own instance counts; *group_vrfs* is filled only where groups decide. Each family's source is in the table. The first text had the order of one family reversed: there the server's value wins over its scheme's |
| C5, C6, C10, C11 | As asked: "Decisions reopened"; "Reads back" (P3); two `GAPS.md` entries and the note; Verification |
| C7, C8 | (b), the switch is not written; `tuple[str, ...] = ()`, with no "keep" |
| C9 | A role is listed only in full; `NONE` is "no role in full". A word stays the device's own, so that it can be written back; the driver's docstring names its role |
| N1 to N7 | N1 is answered in P2: no field, since `None` would have two meanings. N2 to N7 are taken |
