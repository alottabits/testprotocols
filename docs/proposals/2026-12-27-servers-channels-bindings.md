# Proposal: servers, port channels and address bindings that a read leaves out

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `servers-channels-bindings` — maintainer-originated: a test sees every AAA, NTP and syslog server, every port channel and every address binding the device holds, before 0.14.0 |
| Round | 2 |
| Status | `accepted with conditions` |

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
table; P1 and P2 refer to that docstring, and the driver concerned states the inventory key of P4. A read or write that
needs the key and finds none then raises the no-acknowledgement error.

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
  | Junos (router) | a server without the driver's configuration group; keyed by address | `routing-instance` on the server, described for the management instance; another one is unverified: the read reports what is configured, not that the device uses it there (*CLI Reference*, `radius-server`, `tacplus-server`) |
  | Juniper EX (its TACACS+ servers take only the address as name) | `system radius-server`; an `access radius-server` no profile names; the read raises over several in a profile | as Junos |
  | Nokia SR OS | a server outside the driver's groups; keyed by index | a VPRN holds its own servers (*MD-CLI Command Reference* 25.3, `configure service vprn aaa remote-servers`) |
  | RouterOS | an entry without a comment; keyed by `.id` | `address=192.0.2.10@vrf1` (*RouterOS Manual*, "VRF") |
  | Comware | `secondary authentication`, up to 16 per scheme | `vpn-instance` on the server, which "takes precedence over" the one of its scheme; **dropped without a word today** (*Security Command Reference*, "AAA commands": `primary authentication` and `secondary authentication`, "Usage guidelines"; `vpn-instance (RADIUS scheme view)` and `(HWTACACS scheme view)` say the same) |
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
  > twice in a request is a caller error (``ValueError``). A second instance of one host is refused per value on a
  > family that identifies a server by its host alone.

  This is `docs/archetypes/README.md`, "Which error", question 1: "the same key twice where the contract defines the
  key" is a caller error. `SyslogServer` said "refused per value"; PR #154, which applies the rule to every list,
  corrects it.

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
  key can be left out, and `None` is that VPN. With several and no key, `get_syslog_servers` raises the configuration
  error of the driver that P1 there states, naming the key, and so does a write of a non-empty list. Today that read
  works.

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
reference driver of the five capabilities keeps the plugin driver shape, implements its row, refuses per value where the
row says so, raises on a rejection or a missing acknowledgement, and reads no state back after a write.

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

## Status refresh after round 2 — response to conditions

| Condition or note | Resolution |
| --- | --- |
| C1 (was C11) | Stays a condition on the `feat:` PR. Verification now also names the plugin driver shape |
| N1 | P2 cites "Which error", question 1, so the sentence stands without the other pull request |
| N2 | **Order**: if the other text is declined, a missing inventory key raises the no-acknowledgement error |
| N3 | P1, the family's row: the read reports what is configured |
| N4 | P1, the family's row names the sections that state the precedence |

## Outcome

Decided by the maintainer on 2026-12-28, after the last review, which accepted every item with one condition, C1, on the reference drivers.
Each row names what binds the `feat:` PR. The document was merged on that day without this section; the `feat:` PR adds it.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P2 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P3 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P4 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P5 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P6 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |

Its note N1 is folded in (P2).

## Design delta (2026-12-27)

What building the contract and the reference drivers changed or added to the items above. Where a line differs from an
item, the line is the later reading.

- **`ValueError` cases.** No record of the package checks itself (`docs/architecture/precise-types-design.md`, C1).
  Each `ValueError` is a rule in a docstring, and the driver raises it before anything is sent.
- **P1, `OperatorLogin`.** Added: an order that holds a server without a name cannot be stated by names; its read
  raises the no-acknowledgement error, naming the *server_id*. The same holds for an order with a server whose name
  another held server carries.
- **P5, `SyslogServer`.** "A family with no selection per destination accepts any roles" now excepts
  `SyslogRole.NONE`, which such a family refuses.
- **P1, module `aaa_client`.** It says that each server has the device's identifier and, where it has one, a name, in
  place of "indexed by a logical *name*". `get_server` and `remove_server` say "*name* or *server_id* selects".
- **P1, `AaaClient.set_server_order`.** Two sentences added: a server with *held_in* has no place, so *names* does not
  hold it; and where the read raises over a server without a name or two of one name, the request is refused per
  value.
- **P2, `NtpConfig`.** The paragraph on identity is replaced whole. The pointer to "Matched by key" and the sentence
  on another *prefer* stay, for the key of *host* and *vrf*.
- **P2, P4, the citation of "Read and write reach".** It stays in the text on a server learnt from DHCP, where the
  clause around it is gone.
- **P4, `SyslogConfig.get_syslog_enabled`, `set_syslog_enabled`.** The first sentences say "above the destinations of
  *vrf*"; the write writes the switch only.
- **P6, `get_dhcp_bindings`, `set_dai`.** The item names both docstrings without a text. Added: an entry whose source
  the device does not give is reported with `BindingSource.UNKNOWN`, and that value in a request is a `ValueError`,
  before anything is sent.
- **P5, `SyslogConfig.set_syslog_servers`, `SyslogServer.roles`, a role the family cannot map.** "Whatever roles were
  written" and "accepts any roles but `NONE`" hold only for a family with no selection per destination. A family that
  can select per destination, in whatever form, refuses such a role per value: the destination receives what the
  record says and nothing else.

## Review response (testprotocols review team, 2026-12-27)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | sound widening under the no-period exception; the *name* selector, *held_in* and the two instance fields each leave a choice to the driver (C2–C4); depends on an unmerged text (C1) |
| P2 | accept with conditions | yes | a defaulted key field closes a real gap; reopens a recorded NTP decision with no "Decisions reopened" row (C5) |
| P3 | accept with conditions | yes | `None` has one meaning; the departure from "Reads back" must be recorded where the rule stands (C6) |
| P4 | accept with conditions | yes | segment as *vrf* by the maintainer's explicit decision; the driver writes a collector switch no read reports (C7); depends on an unmerged text (C1) |
| P5 | accept with conditions | yes | follows the `unreported_matches` pattern for open words, but `None` on a write means "keep" (C8) and `NONE` collides with a partial role (C9) |
| P6 | accept with conditions | yes | cannot-tell member justified by two families; the rule-2 departure needs its split tracked like `StpMode` (C10) |

Scope: the one added file `docs/proposals/2026-12-27-servers-channels-bindings.md`, matching `KIND=proposal`. Contract surface: no change (a proposal). Reference corpus read at commit 541d692. No `WebFetch` was needed: every condition below rests on the proposal's own evidence tables or on the public record, not on a vendor claim I would have to verify.

### 0. Neutrality
Met. Vendor and product names appear only under *Neutrality evidence* (and its source paragraphs). The addresses are from the RFC 5737 documentation ranges. `mgmt`, `Guest` and `Port-channel5` are generic. "The family with service VPNs" and "transport VPN" in *Migration*, *Affected documents* and the maintainer's decisions name no vendor. I found no organisation, site, host, person or ticket identifier.

### 1. Recorded decisions
- **P1.** Fits `aaa_client.py` and the `GAPS.md` entry of 2026-12-26 ("objects that a read leaves out on some families", the `AaaClient.list_servers` line), which this item closes. The limit in maintainer decision 4 (no write puts back a server with no name or with *held_in*) is recorded only in the proposal; see C10.
- **P2.** This reopens a recorded decision. `2026-12-25-syslog-transport.md`, "Decisions reopened", row 2, says of an entry of another routing instance that "For `NtpConfig` the rule stays whole". That rule comes from `2026-12-24-driver-rules.md` P3, and `docs/archetypes/README.md` *A whole-list write* repeats it. P2 removes those words, and the ground holds: the record can now name the instance, and the Juniper EX and SR OS rows show reads that are wrong today. But the document has no row that names the decision it replaces (C5). It is not a silent reopening, because P2 names every sentence it removes.
- **P3.** Departs from "Reads back" (`docs/archetypes/README.md`: "A write never accepts a value it cannot make read back … never dropped"). The departure is stated in *Migration* and in the member docstring. It is not recorded where the rule stands (C6).
- **P4.** Reopens item 5 of `2026-12-25-syslog-transport.md` P1, the condition its round 1 accepted ("a part … not established as a routing instance is not named by *vrf*"). The reopening is explicit (maintainer decision 2, plus a dated note listed under *Affected documents*). It rests on a new definition of `vrf` ("the part of the device with its own routes"), which stands in a sibling proposal not yet on `main` (C1).
- **P5.** Closes the `SyslogConfig` line of the 2026-12-26 GAPS entry and the "Out of scope" bullet of the syslog-transport proposal. Both are named.
- **P6.** Departs from rule 2 of "The cannot-tell member" (`precise-types-design.md`), explicitly, and lists the design-document change. The record's precedent for such a break, `StpMode` (the 2026-12-07 note in the same document, with `GAPS.md` "`StpMode`: split into a request enum and a result enum"), also tracks the split. P6 does not (C10).

### 2. Vendor and tool neutrality
The lists used are the recorded ones: the router and switch reviewed families (P1, P2, P3, P6), the five SD-WAN appliance families (P4), and the families that compose `SyslogConfig` across the four archetypes (P5). None is improvised.

P4's table covers only the appliance families. For the new `vrf` argument of the switch pair, the router, switch and CPE gateway families that hold the switch (the syslog-transport P3 table) all hold it once for the device, so they refuse a *vrf* per value. That does not change the decision (N2).

### 3. Placement ladder walked
- **P1**: rung 5. `name` is retyped under the no-period exception, and both conditions hold: families report servers with no name, and a twin field would keep `name` required and unfillable. The selectors gain `server_id`, and the rest are defaulted fields. Labelling this `deprecate` follows the precedent of `2026-12-25-wifi-not-reported.md`. Rungs 1 and 2 fail: no field holds the facts, and `get_server_order` and `OperatorLogin` give names only.
- **P2**: rung 3. The longer reach of the write is argued as a change at once, with a consumer check.
- **P3**: rung 5, a no-period widening. Both conditions hold on the port-held families.
- **P4**: rung 5 `extend`, on two members that are not yet released (syslog-transport P3), so no consumer pays for it.
- **P5**: rung 3, plus an enum member.
- **P6**: one added enum member. The read changes at once on the "silently wrong" ground.

I found no cheaper rung any item missed.

### 4. Correct home
All six items belong in `testprotocols`: each is a record or member a capability takes or returns. None adds logic.

### 5. Overlap with capability protocols
- **P1**: `OperatorLogin` names servers by name only. `get_server_order` gets a stated rule for servers it cannot name. No sibling holds the instance.
- **P2**: `NtpSyncState.server` names a host and is now an incomplete reference (N1).
- **P4/P5**: `SyslogServer.enabled` and the switch pair stay distinct. P5 is right to keep `enabled` out of `NONE`.
- **P3/P6**: no other member carries the fact.

### 6. Overlap with operations
No `testoperations` operation calls any of the members touched (searched the public packages outside the contract modules: only tests and `GAPS.md` refer to them). No finding.

### 7. One consumer, and why now
Substitute accepted: neutrality evidence across the reviewed-family lists, for capability-protocol changes; the item kind is "removal of an ambiguity or of a read that looks complete" (Q12), whose bar is none. Why now: each changes a key or a read before 0.14.0 states it.

**Corpus impact**, from the proposal's tables against the reference corpus:
- **P1**: router and switch families; most fill the new fields; UniFi and Instant On refuse the capability whole.
- **P2**: router, switch and CPE gateway; about 9 families fill *vrf*, the rest refuse a *vrf*.
- **P3**: every `LinkAggregation` family; four port-held families change what they report.
- **P4**: 2 of 5 appliance families implement a *vrf*; 3 refuse per value.
- **P5**: 6 families fill words; the others fill `()`.
- **P6**: 2 switch families report `UNKNOWN`.

None of these adds a core member, so there is no threshold to meet. The reference drivers still have to follow every row (C11).

### 8. Every write verifiable
- **P1**: `add_server` (with *vrf*), `update_server` and `remove_server` (by *server_id*) are shown by `list_servers` / `get_server`, which now report every server. `remove_server` of an entry also takes its further servers; `list_servers` shows that, but no member puts them back (decision 4; C10).
- **P2**: `set_ntp_servers` is shown by `get_ntp_servers`, which now reports every instance.
- **P3**: `set` of a group without a port reads back `None` whatever mode was sent. This is the stated departure (C6).
- **P4**: `set_syslog_servers` and `set_syslog_enabled(vrf=)` are shown by their reads. **Finding**: on VeloCloud the driver sets the collector's `all_segments` switch (on for `vrf=None`, off for a named segment). No read reports that switch and its effect is unverified, which breaks "Reads back" and "Read and write reach" (a new object takes the device's default for what the read does not report) (C7).
- **P5**: `set_syslog_servers` with `NONE` and *other_messages* is shown by `get_syslog_servers`. The "keep" meaning of `None` is C8.
- **P6**: no write changes. `set_dai` refuses `UNKNOWN` with `ValueError` before anything is sent.

No member text promises the resulting state, and none asks for a read-back.

### 9. Precise types
- Every added field is typed precisely: `str | None` keys and names, `tuple[str, ...]` for instance names and device words, an `Enum` member for closed values.
- `AggregationMode | None` and `name: str | None` each have one stated meaning for `None`.
- Existing imprecision the items do not touch: `set_dai(binding_source=…)` defaults to a choice. That is a released member and a note under rung 5, not raised here.

### 10. Proportionality
- **P1–P4, P6**: proportionate. These are defaulted fields and enum members with no runtime code (C1/C5 of `precise-types-design.md` respected). A type checker now catches a driver that returns a `str` where a reader must handle `None` (P1, P3), and a caller that leaves out the instance where the key needs it (P2).
- **P5**: *other_messages* is an open vocabulary beside a closed enum. It is not the rejected raw-word companion: as with `unreported_matches`, it names what the closed fields do not state, not an unknown role. Proportionate. Its write semantics depart from that precedent (C8).

### 11. Method grain
- **P1**: `update_server` and `remove_server` by *server_id* write one object each. There is no overlap with `set_server_order`.
- **P4**: the per-*vrf* switch and the list write share no setting. The `all_segments` switch is a second setting the list write touches (C7).
- **P3, P5**: no member overlaps.

No window, and no orchestration. No finding beyond C7.

### 12. Unambiguous members
- **P1, Identity.** "*name* selects the first server of the entry". The proposal's own rows show that a name is not unique across instances on at least one family: AOS-CX keys by address and VRF, and its driver gives the address as the name; SR OS VPRNs hold their own servers. A selector two held servers answer to must be refused, never resolved to one of them. `add_server`'s "already registered" `ValueError` and the names of `get_server_order` need the same scope (C2).
- **P1, One meaning.** *held_in* names either an entry (a further server) or a server group (a private server), in one `str`. Nothing in the item keeps an entry name and a group name apart. A test that reads `held_in="X"` cannot tell whether X is a server it can `get_server`, or a group no member of this capability reads (C3).
- **P1, Values carry their meaning.** *vrf* `None` covers "names none" and "names the default instance". This matters exactly when *group_vrfs* is non-empty, and the Comware row says that on that family one of the two values wins. The docstring only states the case where both are empty. A test cannot tell in which instance a server is reached when both are set (C4).
- **P1, cannot-tell.** `get_server_order` raising over an unnamed server is a raise where reporting would be false: no finding.
- **P2.** The key *host* + *vrf* is stated, and the refusal on families that key by host alone is stated. `NtpSyncState.server` keeps the host only; the docstring says so (N1).
- **P3.** `None` has one meaning (no port, mode held on the ports). A read failure raises. No finding.
- **P4.** `vrf: str | None = None` on the switch pair follows the released `Bgp` and `Ospf` members, where `None` names an instance rather than leaving the choice to the device: no finding. Catalyst SD-WAN raises with several service VPNs and no inventory key; that is a raise where `None` would be false, and it is listed under *Consumer action*: no finding.
- **P5, Omission / Values.** *other_messages* `None` on a write means "a held destination keeps them". This is a missing value given "leave as is", inside a complete-list write. A new destination and a held one would then read `None` two ways (C8).
- **P5, One meaning.** *other_messages* includes "a part of a role's messages", and `NONE` means "no message that a role names". A destination that gets part of the event log (the Junos example `daemon info`) does receive messages a role names, so `NONE` would be false there, yet listing `EVENT_LOG` would overstate. The read is left to the driver (C9).
- **P6.** `UNKNOWN` on a result fills both "the device does not say" and "an unrecognised word". This matches the `UNKNOWN` spelling of the design document. The request side is the rule-2 departure (C10).

### Conditions
- **C1 (P1, P2, P4).** The rules for *vrf* that P1, P2 and P4 cite ("One meaning of `vrf`" in `docs/archetypes/README.md`), and the Catalyst SD-WAN inventory key in P4, come from `2026-12-27-every-rule-shown.md`, P1. That text is neither on `main` nor in this PR. Add an **Order** line, as `2026-12-25-syslog-transport.md` has: this change lands after that text is merged. Also state what the docstrings of P1, P2 and P4 say if the sibling item is changed or declined.
- **C2 (P1).** State the key of a server selected by *name* (the name alone, or name and instance). Then state that a *name* two held servers answer to is refused (`NotSupportedError`, naming their *server_id*), never resolved by picking one. Scope `add_server`'s "already registered" `ValueError` and the names `get_server_order` returns by the same key.
- **C3 (P1).** Make *held_in* say which kind of object it names: a tag (an enum of the two containers, entry or server group) or two fields. Then a test can tell a further server of entry X from a server private to group X.
- **C4 (P1).** State what a reader can conclude when *vrf* and *group_vrfs* are both set. Either state which value the server is reached in, with each family's source, or have the read raise the no-acknowledgement error where the family's documents do not say which wins. Then `None` on *vrf* no longer hides whether the server names the default instance or names none.
- **C5 (P2).** Add a "Decisions reopened" row for the rule that an NTP server of another routing instance is left as held (`2026-12-24-driver-rules.md` P3; `2026-12-25-syslog-transport.md`, "Decisions reopened", row 2: "For `NtpConfig` the rule stays whole"). Give the reason it is replaced.
- **C6 (P3).** Record the exception to "Reads back" in `docs/archetypes/README.md` at that rule, naming `LinkAggregationGroup.mode` on a group without a port on a family that holds the mode on the ports, and its ground. Add that document to *Affected documents*.
- **C7 (P4).** Pick one of two for the VeloCloud collector's `all_segments` switch:
  - (a) Establish its effect by page or device before the `feat:` PR merges, and report it. Where the switch on means a `vrf=None` destination also receives other segments' log, `vrf=None` alone would be false, and the read must say so or raise.
  - (b) Do not write it: a new destination takes the device's default, and a held one keeps its value. The driver states the switch.

  As written, the driver sets a value no read reports.
- **C8 (P5).** Give *other_messages* one meaning on a write. Follow `unreported_matches`: `tuple[str, ...] = ()`, `()` meaning none. Or, if `None` stays, give it no "keep" meaning; a caller who wants to keep the words writes back what the read gave.
- **C9 (P5).** State how a destination that receives part of a role's messages reads. Either the role is listed only where the destination gets all of it (lowest severity aside, as written), and `NONE` is redefined as "no whole role". Or the partial role is listed and the part named in *other_messages*. Either way `NONE` must not stand beside messages a role names.
- **C10 (P1, P6).** Add the `GAPS.md` entries the items leave open:
  - (a) `AaaClient.add_server` cannot put back a server without a name or with *held_in* (maintainer decision 4), with its trigger.
  - (b) `BindingSource` split into a request enum and a result enum, as the `StpMode` entry of 2026-12-07 does. Record P6's departure in `precise-types-design.md` beside the `StpMode` note, pointing to that entry.
- **C11 (all items).** Before the `feat:` PR merges, every reference driver of `AaaClient`, `NtpConfig`, `LinkAggregation`, `SyslogConfig` and `FirstHopSecurity` implements the change the item's table gives its family, and refuses per value where the table says "refused". Each driver keeps the plugin driver shape and acknowledges every call: it checks the immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. Cells marked "unverified" raise or refuse until checked, as each item states.

### Notes
- N1 (P2): `NtpSyncState.server` stays a host while the server key becomes *host* and *vrf*. Where reviewed families publish the instance of the peer they follow, a defaulted `vrf` there would complete the reference. The docstring sentence is honest in the meantime.
- N2 (P4): the neutrality table covers the appliance families only. One line saying that the router, switch and CPE gateway families with syslog's switch (syslog-transport P3) hold it once for the device, and so refuse a *vrf*, would complete it.
- N3 (P4): the evidence for "a segment has its own routes" is mostly what syslog-transport round 1 already had. The device check ("one prefix in two segments with two next hops") would read better in a *Device checks* table with what the driver does until then.
- N4 (P5): the `NONE` cells marked unverified (Meraki, Junos) should say what the driver does meanwhile: refuse `NONE` per value.
- N5 (P5): "The Juniper EX driver reports `EVENT_LOG` for a host with any selection; that read becomes true" is unclear until C9 is settled. Say what it reads afterwards.
- N6 (P6): FortiSwitch. If static entries are not in its table, `DYNAMIC_SNOOPING` is true there and `UNKNOWN` would be wrong. State the until-then reading. Omada alone already justifies the member.
- N7 (P1): *server_id*'s form is per driver. Consider saying in the docstring that a test compares it only within one device, never across families.

## Review response (testprotocols review team, 2026-12-27)

Status refresh after the approve-with-conditions review on 17b377c; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | C1–C4 and C10(a) of the prior review met; the reference drivers remain for the `feat:` PR (C1 [was C11], deferred) |
| P2 | accept with conditions | yes | C5 met; the duplicate-key error now follows "Which error" question 1; reference drivers deferred (C1 [was C11]) |
| P3 | accept with conditions | yes | C6 met; reference drivers deferred (C1 [was C11]) |
| P4 | accept with conditions | yes | C1 and C7 met (the collector switch is no longer written); reference drivers deferred (C1 [was C11]) |
| P5 | accept with conditions | yes | C8 and C9 met; `other_messages` has one meaning on a write and `NONE` is "no role in full"; reference drivers deferred (C1 [was C11]) |
| P6 | accept with conditions | yes | C10(b) met; reference drivers deferred (C1 [was C11]) |

Scope: the delta from 17b377c to ad940c3 on the one file `docs/proposals/2026-12-27-servers-channels-bindings.md`, plus the eleven conditions of the prior review. `KIND=proposal` still matches: one added file under `docs/proposals/`. Contract surface: no change. Reference corpus at commit db7ad31. The delta adds `AaaContainer` and `AaaContainerKind` and retypes `group_vrfs`. These are the fixes that C3 and C4 asked for, not new design, so no item escalated.

### 0. Neutrality
Met for the delta. The new text names vendors only inside *Neutrality evidence* (the P1, P4, P5 and P6 tables and their source paragraphs). "Decisions reopened", "Device checks", "Verification" and the round-2 response table refer to "the family whose page describes only that", "the family without a source column" and "one family", never to a vendor. The new text has no organisation, site, host, person or ticket identifier.

### 1. Recorded decisions
- **P2.** The NTP reopening is now explicit (`pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:437`), and its ground is new evidence: the record can name the instance, and the two families' reads were false. The changed duplicate-key sentence (`:161-163`) puts the same *host* and *vrf* twice under `ValueError`. Today's `NtpServer` docstring (`public-main/packages/testprotocols/src/testprotocols/models/switch.py:631-633`) says "refused per value". The archetype rule already says otherwise: "Which error", question 1, "the same key twice where the contract defines the key: a caller error" (`public-main/docs/archetypes/README.md:372-374`). The change therefore brings the docstring in line with a recorded rule; it does not reopen one. The decision it cites is not in "Decisions of the maintainer" (N1).
- **P4.** The reopening of syslog-transport P1 item 5 has its row (`:438`). It also has its **Order** dependency on `2026-12-27-every-rule-shown.md` (`:27-29`), which is still not on public `main`.
- **P3, P5, P6.** The departures are now recorded where their rules stand: `:229-231` and `:429` for P3, `:428` and `:430` for P6. P5 removes the *A whole-list write* sentence and names that change (`:429`).

### 2. Vendor and tool neutrality
No change to the families used. The one-switch-per-device families are now stated for P4 (`:311`).

### 3. Placement ladder walked
Unchanged by the delta. `AaaContainer` is a defaulted field's type on the rung-5 retype of P1. `group_vrfs` widens from `tuple[str, ...]` to `tuple[str | None, ...]` on a field that is not released. P5's field moves from `| None = None` to `= ()`, also unreleased. No cheaper rung was missed.

### 4–6. Home and overlap
Unchanged. Carried from 17b377c.

### 7. One consumer, and why now
Unchanged. The substitute is still the neutrality evidence across the reviewed-family lists, and the bar is still that of removing an ambiguity. Corpus impact is as in the prior review. The reference drivers' obligation is now stated in the document (`:452-456`) and stays a condition on the `feat:` PR (C1 [was C11]).

### 8. Every write verifiable
- **P1.** `set_server_order` now refuses per value where `get_server_order` raises over an unnamed server or over two servers that carry one name (`:115`). This follows the class the released docstring already gives to a held server left out of *names* (`public-main/packages/testprotocols/src/testprotocols/aaa_client.py:179-180`). An unnamed server cannot be listed, so it is always left out. No finding.
- **P1.** The changed sentence after a rejected *protocol* change (`:104-105`) drops "`get_server` returns the first entry", which picked one. No finding.
- **P4.** The VeloCloud driver no longer writes the collector's all-segments switch (`:308-310`, `:448`). A new destination takes the device's default, and a held one keeps its value. That is option (b) of the prior C7. No finding.
- **P5.** On a write, the destination receives what the record says and nothing else (`:346-351`). The paired read reports the words. No finding.

### 9. Precise types
- `AaaContainerKind` is a closed set the contract defines. The driver fills it from the device's structure, not from a device word, so no cannot-tell member is needed.
- `AaaContainer` is a frozen dataclass with no checks (C5 of `precise-types-design.md`).
- `group_vrfs: tuple[str | None, ...]` gives `None` one stated meaning, the default instance (`:83-84`).
- `other_messages: tuple[str, ...] = ()` gives `()` one meaning (`:342`).

No finding.

### 10. Proportionality
Proportionate. The delta adds no runtime code. Afterwards, a type checker catches a reader that compares `held_in` with a plain string, and a driver that returns `None` for `other_messages`.

### 11. Method grain
No change beyond C7: the list write no longer touches a second setting. No finding.

### 12. Unambiguous members
- **P1, Identity.** *server_id* is the key (`:68-71`). *name* selects by the name alone across protocol and instance. When two held servers carry the name, the selector is refused per value, naming their *server_id*, and nothing is picked (`:93-96`). `add_server`'s "already registered" (`:107-108`) and `get_server_order` (`:113-115`) use the same scope. No finding.
- **P1, One meaning.** `held_in` now carries its kind (`:42-56`, `:76-78`). No finding.
- **P1, Values carry their meaning.** *vrf* is the server's own instance, or else its entry's. *group_vrfs* is filled only where the server states none and its groups decide. When both state an instance and the family's documents are silent on which wins, the read raises (`:80-86`). Each family's source is in the table (`:130-145`). I could not open the Comware page to confirm the quoted precedence ("takes precedence over"; `:137`): the fetch failed. Whichever way it reads, the contract text is right, and only that family's driver row depends on it (N4).
- **P5, Omission and One meaning.** A complete-list write gives no missing word a "keep" meaning (`:346-348`). A role is listed only where the destination receives all of it. `NONE` is "no role in full" and never stands beside a whole role (`:339-344`). The Junos `daemon info` case now reads `NONE` with that word (`:372`). No finding.
- **P6.** FortiSwitch has an until-then reading (`:416`, `:450`). No finding.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:23-29` |
| C2 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:68-71`, `:93-96`, `:107-108`, `:113-115` |
| C3 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:42-56`, `:76-78` |
| C4 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:57-58`, `:80-86`, `:130-145` |
| C5 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:433-438` |
| C6 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:227-231`, `:429` |
| C7 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:308-310`, `:448` |
| C8 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:335`, `:346-348`, `:426` |
| C9 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:330`, `:339-344`, `:372` |
| C10 | met | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:428`, `:430` |
| C11 | deferred | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:452-456`, `:440-450` |

### Conditions
- **C1 [was C11] (all items), deferred to the `feat:` PR.** Before the `feat:` PR merges, every reference driver of `AaaClient`, `NtpConfig`, `LinkAggregation`, `SyslogConfig` and `FirstHopSecurity` implements its family's row, and refuses per value where the row says so. Each driver:
  - keeps the plugin driver shape;
  - checks the immediate response;
  - raises on a rejection;
  - requires a published positive acknowledgement;
  - reads no state back after a write.

  Where a cell is not yet checked, the driver does what the "Device checks" table says until the check is done. The document's *Verification* section (`:452-456`) states all of this except the plugin driver shape. The condition binds as written here.

### Notes
- **N1 (P2).** The decision that a stated key given twice is a caller error in every list (`:165-166`) is not among "Decisions of the maintainer" (`:458-467`). "Which error", question 1 (`docs/archetypes/README.md`), already gives `ValueError` for that case. Citing that rule would let the sentence stand without the other pull request. Until that PR lands, `SyslogServer` still says "refused per value" (`models/syslog.py`).
- **N2 (P4).** The Catalyst SD-WAN read now raises "the configuration error of the driver that P1 there states" (`:315-316`). The **Order** fallback (`:28-29`) says what the driver states if the sibling text is declined, but not which error the read then raises. One clause would close that: the no-acknowledgement error, as in round 1.
- **N3 (P1).** The device-check row for an instance other than the management one (`:444`) writes as asked. That is sound: the write is acknowledged, and the read reports the configured instance. The family's row (`:133`) could say that the read reports what is configured, not that the device uses it there.
- **N4 (P1).** The Comware precedence (`:137`) could not be confirmed here. The `feat:` PR's driver for that family should cite the section of the *Security Command Reference* it follows.

<!-- reviewer: reviewing-change-proposals sha: 91c2039c8727cf8c62b12d1a6b31f5dbaaac0fe0 kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

Status refresh after the approve-with-conditions review on ad940c3; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | the delta folds back N3 and N4 in the family rows; no design change; reference drivers deferred (C1 [was C1]) |
| P2 | accept with conditions | yes | the duplicate-key sentence now cites "Which error", question 1 (N1); reference drivers deferred (C1 [was C1]) |
| P3 | accept with conditions | yes | not touched by the delta; carried from ad940c3; reference drivers deferred (C1 [was C1]) |
| P4 | accept with conditions | yes | the **Order** fallback now names the error (N2); reference drivers deferred (C1 [was C1]) |
| P5 | accept with conditions | yes | not touched by the delta; carried from ad940c3; reference drivers deferred (C1 [was C1]) |
| P6 | accept with conditions | yes | not touched by the delta; carried from ad940c3; reference drivers deferred (C1 [was C1]) |

Scope: the delta from ad940c3 to 91c2039 on the one file `docs/proposals/2026-12-27-servers-channels-bindings.md`, plus the one condition of the prior review. `KIND=proposal` still matches: one added file under `docs/proposals/`. Contract surface: no change. Reference corpus at commit 20bd530. The delta has five changes:

- one sentence in **Order**;
- two family-row citations in P1;
- the P2 paragraph on the duplicate key;
- the plugin driver shape in *Verification*;
- a response table.

Each answers a prior note or the deferred condition. None adds a member, a signature, a placement or a recorded decision, so no item escalated.

### 0. Neutrality
Met for the delta. Vendor names appear only in P1's *Neutrality evidence* table (`pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:134`, `:138`). The new response table (`:484-492`) and the **Order** sentence (`:29-30`) name no vendor. The delta adds no organisation, site, host, person or ticket identifier.

### 1. Recorded decisions
- **P2.** The sentence now rests on a recorded rule, not on a maintainer decision that "Decisions of the maintainer" does not list (`:166-168`). The rule is "Which error", question 1: "the same key twice where the contract defines the key" is a caller error (`public-main/docs/archetypes/README.md:375-377`). The sentence also records that `SyslogServer` still says "refused per value" (`public-main/packages/testprotocols/src/testprotocols/models/syslog.py:103`), and that another pull request corrects it. This keeps the record accurate and reopens nothing.
- **P4.** The fallback sentence (`:29-30`) gives the case of a declined sibling text the no-acknowledgement error. That is "Which error", question 4: the device holds several service VPNs, and the record's `None` cannot say which one is meant (`public-main/docs/archetypes/README.md:382-384`). It matches what round 1 gave. It does not reopen a decision.

### 2. Vendor and tool neutrality
The delta does not change which families are used. The Comware row now cites the sections it follows (`:138`). The Junos row says that the read reports what is configured (`:134`).

### 3. Placement ladder walked
Not changed by the delta. Carried from ad940c3.

### 4–6. Home and overlap
Not changed. Carried from ad940c3.

### 7. One consumer, and why now
Not changed. The substitute is still the neutrality evidence across the reviewed-family lists, at the bar for removing an ambiguity. The delta adds no member, so the corpus impact is as before. *Verification* now names the plugin driver shape (`:456-458`). The obligation remains a condition on the `feat:` PR (C1).

### 8. Every write verifiable
- **P4.** The fallback applies the no-acknowledgement error to "a read or write that needs the key" (`:29-30`). This agrees with the P4 text: the read raises, and so does a write of a non-empty list (`:317-318`). An empty-list write does not need the key. No finding.
- **P1.** The Junos row now says the write is sent as asked, and the read reports the configured instance, not that the device uses it there (`:134`, `:446`). Together they give the acknowledgement and the configured state, never a promise about the resulting state. No finding.

### 9. Precise types
The delta changes no type. Carried from ad940c3.

### 10. Proportionality
Proportionate. The delta changes no typing and adds no runtime code.

### 11. Method grain
The delta adds or changes no member. Carried from ad940c3.

### 12. Unambiguous members
- **P2, Identity.** The key is still *host* and *vrf* (`:161-164`). A duplicate is a caller error on every family. A second instance of one host is refused per value only on a family whose key is the host alone, which is the "Matched by key" class. No finding.
- **P1, Values carry their meaning.** On Comware, the server's own `vpn-instance` wins over the scheme's. The row now cites where that is stated (`:138`). The contract text holds either way, so the verdict does not depend on this, and it was not checked again here. No finding.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 (was C11) | deferred | `pr-head/docs/proposals/2026-12-27-servers-channels-bindings.md:456-458`, `:442-452`, `:488` |

### Conditions
- **C1 [was C1] (all items), deferred to the `feat:` PR.** Before the `feat:` PR merges, every reference driver of `AaaClient`, `NtpConfig`, `LinkAggregation`, `SyslogConfig` and `FirstHopSecurity` implements its family's row, and refuses per value where the row says so. Each driver:
  - keeps the plugin driver shape;
  - checks the immediate response;
  - raises on a rejection;
  - requires a published positive acknowledgement;
  - reads no state back after a write.

  Where a cell is not yet checked, the driver does what the "Device checks" table says until the check is done. *Verification* (`:456-458`) now states all of this. The condition binds as written here.

### Notes
- **N1 (P2).** The pull request that corrects `SyslogServer`'s "refused per value" is named only as "the pull request that applies the rule to every list" (`:167-168`). A number or title, once one exists, would let the `feat:` PR's reviewer check that the two land in step.
