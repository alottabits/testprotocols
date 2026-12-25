# Proposal: syslog transport

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `syslog-transport` — maintainer-originated: a test reads and writes where a device sends its syslog messages, over which transport, encrypted or not, and in which routing instance, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

`SyslogServer` names a host and a port. Devices hold more: the transport, the routing instance (VRF)
the server is reached in, and, for an encrypted destination, the TLS object that verifies the
server. The record cannot state any of these, and the read is wrong in one of two ways:

- **It leaves the destination out.** A device that sends its log to two collectors over TLS can read as
  a device with none.
- **It reports the destination as an ordinary one.** A test cannot see that the log travels encrypted,
  or that it travels in clear.

It also blocks a test today. A router under test holds one host twice, once over TLS and once over
UDP. The key of the record is *host* and *port*, so the contract has no way to name the two.

| Item | Subject | Released in 0.13.0 | Mechanism |
| --- | --- | --- | --- |
| P1 | model `SyslogServer`: the transport and the VRF, in the record and in the key | `SyslogServer`, `SyslogConfig`; the key is new in 0.14.0 | defaulted field |
| P2 | model `SyslogServer`: the name of the TLS object | as P1 | defaulted field |
| P3 | capability `SyslogConfig`: syslog's own switch | `SyslogConfig` | extend |

**Why before 0.14.0.** The key is stated for the first time in 0.14.0. A key that changes after its
release changes what an equal request does.

**Order.** This change lands after the implementation of
`docs/proposals/2026-12-24-driver-rules.md` ("the driver rules" below), whose terms and error classes
it uses. Where both change a docstring of `SyslogConfig`, the sentences here are added to the text the
driver rules leave.

**Counts.** 32 reference families compose `SyslogConfig`. 28 implement it: 8 routers, 11 switches, 5
SD-WAN appliances and 4 CPE gateways. The other 4 refuse it whole, and nothing changes there. A family
is counted "by page" where its own document shows the form, and "by driver" where only its reference
driver does. A driver is a claim, not evidence.

## Items

### P1 — model `SyslogServer`: the transport and the VRF, in the record and in the key

- **Item**: P1, model (`SyslogServer`; a new enum `SyslogTransport`) and the docstrings of
  `SyslogConfig`.
- **Need**: `SyslogServer(host, port, roles, enabled)` is the only record of a syslog destination, and
  `SyslogConfig` the only capability that reads or writes one. No other protocol or operation states a
  destination's transport. A driver alone cannot repair it: it has no field to report the transport in,
  and two destinations of one host and port are one key. 19 families hold TCP by page and 2 more by
  driver; 18 hold TLS by page, 1 more by driver, and 1 more on a router under test. 11 hold a VRF by page
  and 3 more by driver.
- **Proposed design**:

  ```python
  # testprotocols.models.syslog, new; re-exported from testprotocols.models
  class SyslogTransport(StrEnum):
      """How messages travel to a syslog destination."""

      UDP = "udp"  # one datagram per message, not encrypted
      TCP = "tcp"  # a TCP stream, not encrypted
      TLS = "tls"  # a TCP stream, encrypted with TLS
      BEEP = "beep"  # RFC 3195, syslog over BEEP


  # SyslogServer, new fields after enabled
  transport: SyslogTransport = field(default=SyslogTransport.UDP, kw_only=True)
  vrf: str | None = field(default=None, kw_only=True)  # the routing instance; None = the main table
  ```

  1. **Key.** *host*, *port*, *transport* and *vrf* together identify a destination. A family that
     identifies a destination by less than the key refuses the second one per value.
  2. **Port.** The default stays 514 for every transport. It is released, and a default that moves with
     another field would hide what is sent. The documented defaults also differ between families. A
     caller who asks for TCP, TLS or BEEP therefore states the port. A read reports the port the device
     uses. Where an entry prints no port and the family's documents give no default for its transport,
     the port cannot be stated truthfully, and the read raises.
  3. **BEEP is a value of its own.** Some families call it "legacy reliable". Read as TCP it would be
     false: a plain TCP collector does not understand it.
  4. **No `UNKNOWN` member.** The transport is part of the key. A destination whose transport the driver
     cannot tell has no key that can be stated, so the read raises (`docs/archetypes/README.md`,
     "Unrecognised word" and "Ambiguous object").
  5. **VRF.** The field means what `ProbeConfig.vrf` and `StaticRoute.vrf` mean. `None` is the main
     table, on a read and on a write.
  6. **Settings with no field.** Facility, severity, source and format stay out of the record until
     after 0.14.0. Until then a write leaves them as held.

  *Docstring of `SyslogServer`.* The paragraph on the key is **replaced** (unreleased). Today:

  > A destination is identified by *host* and *port* (the host an address by value or a name
  > without regard to case; ``docs/archetypes/README.md``, "Matched by key"): one host on two
  > ports is two destinations, and a family that holds one destination per host refuses the
  > second per value. The same host and port twice in a request is refused per value,
  > whatever *roles* say; other *roles* on a held host and port edit that entry.

  It becomes:

  > A destination is identified by *host*, *port*, *transport* and *vrf* together (the host an address
  > by value or a name without regard to case; ``docs/archetypes/README.md``, "Matched by key"): one
  > host on two ports, over two transports or in two routing instances is two destinations. A family
  > that identifies a destination by less refuses the second one per value. The same four twice in a
  > request is refused per value, whatever the other fields say; another value of a field outside the
  > key on a held destination edits that entry.

  Three paragraphs are **added** after the sentence on a family with no port setting:

  > *port* is 514 where the caller states none, whatever *transport* is: a caller who asks for another
  > transport than UDP states the port. A read reports the port the device uses: an entry that prints
  > none reads the default the family documents for its transport, and where the family documents none
  > the read raises the no-acknowledgement error, naming the entry.

  > *transport* is how the messages travel. A transport the family has no form for is refused per
  > value. A family with no transport setting reads the one transport it sends over. ``BEEP`` is
  > syslog over BEEP (RFC 3195), also where the family calls it "legacy reliable"; whether that
  > session is encrypted is not reported, and a driver that can hold it says so.

  > *vrf* is the routing instance the destination is reached in; ``None`` means the device's main
  > table. The main table has no name in this contract: a driver refuses the family's own name for it
  > per value, the message pointing to ``None``, and a read reports it as ``None``. A family with no
  > form for a routing instance refuses a *vrf* per value. A *vrf* that is well-formed but that the
  > device does not hold raises ``KeyError`` before anything is sent.

  *Docstring of `SyslogConfig.get_syslog_servers`.* The first sentence of the second paragraph is
  **replaced** (unreleased): "Every destination the device holds is reported, one switched off with
  ``enabled=False``." becomes:

  > Every destination the device holds is reported, whatever its transport and routing instance, one
  > switched off with ``enabled=False``.

  *Docstring of `SyslogConfig.set_syslog_servers`.* Two paragraphs are **added**:

  > A destination the write keeps, keeps the settings the record has no field for: its facility,
  > severity, source and message format. A new destination takes the family's default for each; where
  > the family's form requires a value, the driver's docstring states the one it sends. The write does
  > not touch such a setting where the family holds it once for the device.

  > Where the family's removal names less than the key, and would also take a destination the request
  > keeps, the request is refused per value, naming both. A request that leaves both out is sent.
  > Writing the list without both, and then with the one to keep, is the way out.

  *Errors*, by the accepted driver rules (P7 there):

  | The case | The error |
  | --- | --- |
  | An empty *vrf*, or a port outside 1 to 65535 | `ValueError` |
  | A transport, a *vrf* or a port the family has no form for; a second destination the family cannot tell apart; the same key twice | `NotSupportedError`, naming the value and the way out |
  | A *vrf* the device does not hold | `KeyError` |
  | A held destination whose transport word is not recognised, or whose port cannot be stated | the no-acknowledgement error, naming the entry; a non-empty write raises the same, and the empty list is sent (P3 there) |
  | The device rejects what was sent | a rejection error, naming the step |

  *Choices of the author:*
  - The refusal over a shared removal form rests on the kept destination, which is an object the
    request names: the removal would take it, with the settings no read reports. The alternative, to
    remove both and add one again, loses those settings without saying so.
  - A destination whose port is not known raises. The alternatives are a guessed port, which can be
    false, and leaving the entry out, which hides it.
- **Mechanism**: `defaulted field`
  Rung 1 and 2 do not fit: no field or member states either value. The enum comes with the field. The key
  sentence is unreleased and is edited in place.
- **Placement**: promote — `testprotocols.models.syslog`, `testprotocols.syslog_config`. The bar for a
  field, two reviewed families that document the form, is met for each: a transport setting by page on 24
  of 28, a VRF by page on 11.
- **Affected**: `SyslogServer`, and `SyslogConfig` on the managed router, the managed switch, the SD-WAN
  appliance, the CPE gateway, the traffic controller and the QoE client. All 28 implementing drivers fill
  *transport*, refuse the values they cannot write, and stop hiding or flattening a destination. No
  `testoperations` operation reads the record. The design documents of the L2 switch and the SD-WAN
  appliance get a dated note on the new key.
- **Neutrality evidence**: "Page" is the family's own document; "driver" is the reference driver's
  statement; "device" was seen on a router under test; "n.e." is not established. The last column says
  what a driver writes with P1.

  | Family | Transports held | Default port | VRF | Written |
  | --- | --- | --- | --- | --- |
  | IOS XE | page: `beep`, `tcp`, `udp`; device: `transport tls profile <name>` | page: 514 UDP, 601 TCP and BEEP; TLS n.e. | page | UDP, TCP, BEEP; TLS after a page or device check |
  | Catalyst 9200L, 9300 | the same page: `beep`, `tcp`, `udp` | the same | page | UDP, TCP, BEEP |
  | OneOS6 | page: `udp`, `tcp`, `tls` | page: 514, 601, 6514 | page | UDP, TCP, TLS |
  | Comware 7 | page: UDP; `tcp`; `tcp` with an SSL client policy, which encrypts | page: 514 | page | UDP, TCP, TLS |
  | VRP | page: `udp`; `tcp`, only with an SSL policy | page: 514 UDP, 6514 TCP | page | UDP, TLS; TCP refused |
  | Junos, EX2300, EX4400 | page: `transport` and `tlsdetails`; the words of `transport` are not printed | n.e. | page | UDP; others once the words are found |
  | SR OS | page: UDP; TLS when a client profile is set | page: 514 for UDP; TLS n.e. | page: a second list, under the VPRN | UDP, TLS |
  | FortiOS (router), FortiGate | page: `udp`, `reliable` (RFC 6587), `legacy-reliable` (RFC 3195); `enc-algorithm` encrypts | page: 514 | n.e. | UDP, TCP, TLS, BEEP |
  | FortiSwitch 400 | page: the same three modes; `enc-algorithm` | page: 514 in the table, other figures per mode in the text | n.e. | UDP, TCP, TLS, BEEP |
  | RouterOS (router, CPE gateway) | page: `udp`, `tcp`, `tls` | page: 514 for all | n.e. | UDP, TCP, TLS |
  | CX 6300 | page: `udp`, `tcp`, `tls` | page: may be empty, no default printed | page | UDP, TCP, TLS |
  | Arista 720D, 720XP | driver: UDP, TCP | driver: 514 | driver: a separate command | UDP, TCP |
  | Meraki MX, MS225, MS355 | page, newer call only: UDP, TCP, and encryption on or off | page: the port is required | n.e. | UDP, TCP, TLS, on the newer call |
  | Catalyst SD-WAN | driver: TLS on or off | driver: no port field | driver | UDP; TLS refused |
  | VeloCloud | page: TCP, UDP | n.e. | n.e.; the setting is held per segment | UDP, TCP |
  | Prisma SD-WAN | page: `tcp`, `udp`, `tls` on the server profile; the server's own field lists no words | n.e. | n.e. | UDP; others once the words are confirmed for the server |
  | OpenWrt | page: `udp`, `tcp` | page: 514 | n.e. | UDP, TCP |
  | RDK-B | page: TCP, UDP | n.e. | n.e. | UDP, TCP |
  | prplOS | page: UDP, TCP, TLS | page: 514 | n.e. | UDP, TCP, TLS |
  | Omada SG3452P | page: no transport setting; that it sends UDP is n.e. | n.e.; the page has a port field | n.e. | UDP |
  | FRITZ!OS, UniFi Pro 48 and Pro Max, Instant On 1960 | the capability is refused | — | — | — |

  *Documents*: Cisco IOS Embedded Syslog Manager Command Reference, `logging host`; OneOS6 Data Book,
  2.8.1.1.1; Comware 7 Information center commands, `info-center loghost`; NetEngine AR V300R019 Command
  Reference, 5.3.23; Junos OS, `syslog (System)`; MD-CLI Command Reference Guide 24.10.R1, `configure log
  syslog` and `configure service vprn log syslog`; FortiOS 7.2.0 and FortiSwitchOS CLI references,
  `config log syslogd setting`; RouterOS manual, `/system logging action`; AOS-CX REST API 10.15,
  `/system/syslog_remotes`; Dashboard API v1, `updateNetworkDevicesSyslogServers`; VeloCloud
  device-settings schema, `device_settings_syslog_collector`; Prisma SD-WAN API, syslog server and
  syslog server profile; OpenWrt `ubox` `log.init`; RDK-B TR-181 data model, `Syslog.RemoteLog`; prplOS
  `tr181-syslog` data model, `LogRemote`; Omada Open API 6.2.0, `RemoteLogSettingVO`.

  *What drivers do today.* A destination over another transport than UDP is left out by IOS XE, Comware 7,
  Junos, Catalyst 9200L and 9300, both Arista families, VeloCloud and Catalyst SD-WAN. It is reported
  as an ordinary one by VRP, SR OS, FortiOS, FortiGate, FortiSwitch 400, CX 6300, RouterOS, Prisma
  SD-WAN, OpenWrt, RDK-B and prplOS. OneOS6 reports it with 514 as the port where the line prints none,
  whatever the transport, and can take a source interface's number for the port. EX2300
  and EX4400 look at host and port only. The older call that the three Meraki drivers use has no
  transport.

  *Families that identify a destination by less than the key.* OneOS6 keys by address, VRF and
  protocol, so two ports of one host and transport are refused. CX 6300 keys by host alone. The removal
  commands of IOS XE and OneOS6 (host), VRP and Comware 7 (host and VRF) name less than the key. Whether IOS XE's
  removal takes one or both destinations of a host is not established.

  *Corpus impact*: every one of the 28 families can fill *transport* and *vrf*, with a fixed value where
  it has no setting. Writing a *vrf* is possible by page on 6 of 8 routers and 5 of 11 switches. Elsewhere
  it is a per-value refusal.

### P2 — model `SyslogServer`: the name of the TLS object

- **Item**: P2, model (`SyslogServer`).
- **Need**: on several families a TLS destination names an object the device holds: a TLS profile, an SSL
  policy, a trustpoint. It decides how the server is verified, and four families need it to write a TLS
  destination at all. Without it, a destination that was read cannot be written back, so a test that
  removes one cannot restore it ("Undo"). No capability of the contract holds these objects, and no
  member names one.
- **Proposed design**:

  ```python
  # SyslogServer, a new last field
  tls_profile: str | None = field(default=None, kw_only=True)  # the device's TLS object; TLS only
  ```

  1. The value is the device's own name for the object. The contract does not create, read or change the
     object itself. The test bed provides it.
  2. The object must exist already.
  3. It is not part of the key. Another name on a held TLS destination edits that entry.
  4. It has one meaning: the object that decides how the server is verified. A certificate the device
     presents for itself is another setting. It has no field, the driver's docstring names it, and a write
     that keeps the destination keeps it.

  *Docstring of `SyslogServer`.* One paragraph is **added** after the one on *vrf*:

  > *tls_profile* is the device's own name of the object that decides how the server of a ``TLS``
  > destination is verified (a TLS profile, an SSL policy, a trustpoint, a CA certificate); ``None``
  > means the entry names none. The object must exist: a name the device does not hold raises
  > ``KeyError`` before anything is sent, and no member of this capability creates it. With another
  > *transport* than ``TLS`` it is a ``ValueError``. A family whose TLS form requires a name refuses
  > ``None`` with ``TLS`` per value; a family whose TLS form takes none refuses a name per value. A
  > certificate the device presents for itself is not this field: the driver's docstring names it, and
  > a write that keeps the destination keeps it.

  *Errors*, by the accepted driver rules (P7 there):

  | The case | The error |
  | --- | --- |
  | A name with another transport than TLS, or an empty name | `ValueError` |
  | TLS without a name where the family requires one; a name where the family takes none | `NotSupportedError`, naming the value and the way out |
  | A name the device does not hold | `KeyError` |

  *Choice of the author:* `KeyError` for a missing object, as `StaticRoutes.add_static_route` has for a
  *vrf*. At least one family accepts a destination whose policy does not exist and then sends nothing, so
  the device's own answer would not tell the caller.
- **Mechanism**: `defaulted field`
  No lower rung fits: the name is part of the destination, and no field or member states it.
- **Placement**: promote — `testprotocols.models.syslog`. The two-family bar is met by page.
- **Affected**: as P1. A driver of a family without TLS refuses a name, since it refuses TLS.
- **Neutrality evidence**: the documents are those of P1.

  | Family | The object *tls_profile* names | Level |
  | --- | --- | --- |
  | IOS XE | the TLS profile | device; no page read |
  | OneOS6 | the trustpoint to verify, required for TLS; the trustpoint to sign is the device's own, optional | page |
  | Comware 7 | the SSL client policy; its presence is what makes the destination encrypted, so it is required for TLS | page |
  | VRP | the SSL policy, required for TCP | page |
  | SR OS | the TLS client profile; its presence is what makes the destination encrypted, so it is required for TLS | page |
  | Junos, EX2300, EX4400 | the trusted CA group; the local certificate is the device's own | page |
  | prplOS | the CA certificate, by its path in the data model; `Certificate` is another setting | page |
  | Meraki MX, MS225, MS355 | an identifier of "the certificate for encryption with the syslog server"; whether it verifies the server is n.e. | page |
  | Prisma SD-WAN | a CA certificate as text; whether it is a name is n.e. | page |
  | Catalyst SD-WAN | TLS properties | driver |
  | FortiOS, FortiGate, FortiSwitch 400 | none: `certificate` is the device's own | page |
  | RouterOS (router, CPE gateway) | none: `check-certificate` is a switch over the device's trusted certificates | page |
  | CX 6300 | none: an authentication mode | page |

  Comware 7's reference says that with a policy that is not configured, the connection cannot be
  established and logs are not sent.

  *Corpus impact*: 5 families can write a name by page. 3 more follow once the words of their transport
  setting are found, 1 once its TLS form is established, and the 3 Meraki families once the meaning of
  the identifier is settled. The others refuse a name per value.

### P3 — capability protocol `SyslogConfig`: syslog's own switch

- **Item**: P3, capability protocol (`SyslogConfig`).
- **Need**: 7 families hold one switch above all destinations. With it off, no destination receives
  anything, and each destination still reads ``enabled=True``, which is true of the destination. No
  member shows the switch, so a test cannot see why no message arrives, and cannot set it.
  `SyslogServer.enabled` is the destination's own state and cannot carry it. `NtpConfig` has the same pair
  for the NTP client (`get_ntp_enabled`, `set_ntp_enabled`).
- **Proposed design**:

  ```python
  # SyslogConfig (testprotocols.syslog_config), new
  def get_syslog_enabled(self) -> bool | None: ...
  def set_syslog_enabled(self, enabled: bool) -> None: ...
  ```

  `get_syslog_enabled`, new docstring:

  > Return whether syslog's own switch is on: the one switch of the device above all its syslog
  > destinations.
  >
  > ``True``, ``False``, or ``None`` where the family has no such switch. Three cases: where the family
  > holds the switch, the read returns its state; where the family's cited pages establish that it has
  > no such switch, the read returns ``None`` and the write refuses; where the cited pages neither show
  > the switch nor establish its absence, both members raise ``NotSupportedError``. The switch of one
  > destination is ``SyslogServer.enabled``, never this one, also on a family that holds a single
  > destination.

  `set_syslog_enabled`, new docstring:

  > Write syslog's own switch; the member writes the switch only. Where the switch also governs other
  > logging of the device (a local buffer, local files, traps), the write is sent all the same, and the
  > driver's docstring states what else it reaches.
  >
  > Raises ``NotSupportedError`` where the family has no such switch, and where the cited pages neither
  > show the switch nor establish its absence (``get_syslog_enabled``).
  >
  > A write rejected at any step raises naming the step; the driver puts nothing back. The state is then
  > the as-found switch where the family commits atomically, otherwise the steps applied before the
  > rejection.

  `set_syslog_servers`, one sentence **added**: "The write does not touch syslog's own switch
  (``set_syslog_enabled``)."

  The module docstring's "In scope: read/replace the syslog-server list." becomes "In scope:
  read/replace the syslog-server list, and syslog's own switch."

  The switch is also written on the families where it stops local logging. A setting with a wider reach is
  written and its reach is stated (the driver rules, P1, item 5). Limited to the families where the switch
  reaches syslog alone, the pair would hide the switch on most of the 7.
- **Mechanism**: `extend`
  A field of `SyslogServer` would give one device setting as many writers as there are destinations. A new
  capability does not fit: `SyslogConfig` owns the concern, and each of the four archetypes has a family
  with the switch.
- **Placement**: promote — `testprotocols.syslog_config`. 7 of 28 is below the core threshold on every
  archetype. The pair is therefore a documented per-method unsupported case on the other families
  (`docs/archetypes/README.md`, "The evidence bar"), with a `GAPS.md` entry. It is promoted all the same
  because it makes a released read unambiguous: a list of destinations that are all on, from a device
  that sends nothing.
- **Affected**: every implementer of `SyslogConfig` adds the two members, or the stubs: *Breaking for
  driver authors*. The list of three-case reads in `docs/archetypes/README.md` gains this one. The
  `GAPS.md` entry of 2026-12-20 drops its bullet part on the device-wide logging switch.
- **Neutrality evidence**: every row is by page.

  | Family | The switch | What it governs |
  | --- | --- | --- |
  | VeloCloud | `enabled` of the segment's syslog setting | the syslog of the segment |
  | prplOS | `Syslog.Enable`, on by default | the syslog service, local files included |
  | IOS XE, Catalyst 9200L, 9300 | `logging on` | every destination but the console, the local buffer included; the page warns that switching it off may slow the router substantially |
  | Comware 7 | `info-center enable`, on by default | the whole information center |
  | VRP | `info-center enable`, on by default | the whole information center: logs, traps and debugging messages are not recorded while it is off |

  *Documents*, beside those of P1: `logging on` in the same Cisco reference; `info-center enable` in the
  same Comware 7 and NetEngine AR references; the `tr181-syslog` definition.

  OpenWrt, RDK-B and Omada hold one switch, and it is the destination's: it is already
  `SyslogServer.enabled`. OneOS6's `syslog-server enable` belongs to a syslog server on the device itself,
  and is not this switch. On every family outside the table the switch is not established: no complete
  reference was read for its absence. Both members raise there until one is.

  *Corpus impact*: 3 of 8 routers, 2 of 11 switches, 1 of 5 appliances and 1 of 4 CPE gateways implement
  the pair.

## Out of scope

- **Facility, severity, source and message format.** They follow after 0.14.0 as fields of their own.
  They do not decide which destination is meant, and leaving them out makes no reported field false. On
  some families they are held once for the device, so two destinations could ask for two values of one
  setting; that needs its own round. Until then a driver names them in its docstring, and a write leaves
  them as held (P1).
- **The TLS object itself**: creating it, reading it, its certificates and its versions.
- **The certificate the device presents for itself**, and switches that turn verification on or off.
- **Filters, tags, prefixes, time stamps and rate limits.**
- **A destination that no rule selects any message for.** `get_syslog_servers` still leaves it out; the
  own-state proposal records the follow-up.
- **A repeated key as a caller error.** It stays a per-value refusal here, as today. The driver rules
  leave that question to the review of the list keys.

## Release and migration

- **All in 0.14.0**, already a MINOR release.
- **No deprecation.** No released name or type goes. The new fields are keyword-only and have defaults.

*For users of 0.13.0:*

- `SyslogServer("192.0.2.1", 514, roles)` keeps working and asks for UDP in the main table.
- **A caller who rebuilds a TLS destination from host and port alone now asks for UDP.** The same holds
  for TCP and for a destination in a VRF. *Migration*: write back the record that was read, or change it
  with `dataclasses.replace`.
- A list write replaces every destination, those over TCP, TLS and BEEP and those in a VRF included. The
  released sentence, "Replace the configured syslog-destination list", already says so, but drivers hid
  some of these entries and left them alone. *Migration*: read the list first and keep the entries that
  must stay.
- `get_syslog_servers` returns destinations it left out. *Migration*: a test that counts entries, or
  compares whole records, states *transport* and *vrf*.
- `get_syslog_servers` can raise where it returned a list: a held destination whose port or transport
  cannot be stated is no longer hidden or guessed.
- `isinstance(x, SyslogConfig)` is false for a driver without the two members of P3.

*For driver authors*, each a *Breaking for driver authors* entry:

- `SyslogConfig.get_syslog_enabled` and `set_syslog_enabled` are new. *Migration*: implement them, or add
  the one-line stubs that raise `NotSupportedError`.
- `SyslogServer.transport` and `vrf`: fill both on every read; pair held and requested destinations by the
  four-part key; refuse per value what the family has no form for. A driver that ignores the fields still
  type-checks, but sends an encrypted destination in clear. *Migration*: a driver that writes UDP in the
  main table only refuses every other value before anything is sent.
- `SyslogServer.tls_profile`: refuse a name with another transport (`ValueError`), a missing object
  (`KeyError`), and what the family's TLS form does not take.

*Reference drivers.* All 28 implement P1 and P2, and the 7 of P3 the switch, before the `feat:` PR merges.
Where a device check below is still open, the driver refuses the value or raises, as the item states.

## Decisions reopened

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| A syslog destination is identified by *host* and *port* (2026-12-08) | the 2026-12-09 deltas of `docs/architecture/l2-switch-protocol-design.md` and `docs/architecture/sdwan-appliance-protocol-design.md`; the `SyslogServer` docstring (unreleased) | P1 | A router under test holds one host twice, and only the transport differs. One reviewed family uses the protocol as part of its own key. "Identity" (question 12) asks for every part that makes the key unique |
| An entry of another routing instance is left as held, because the record cannot name where it applies | `docs/proposals/2026-12-24-driver-rules.md`, P3 | P1 | For `SyslogConfig` the record now names it. For `NtpConfig` the rule stays |
| A device-wide logging switch stays plugin-local | `docs/proposals/2026-12-18-own-state-per-object.md`, P15 and "Out of scope"; `GAPS.md`, 2026-12-20 | P3 | That entry counted one router family by page. The later reading found the switch on 7 families of all four archetypes, each by page |

## Reviewer questions

0. **Neutrality.** Product names appear only in Neutrality evidence. The address is from RFC 5737.
1. **Recorded decisions.** See "Decisions reopened".
2. **Vendor neutrality.** P1 lists all 32 families of the four archetypes; P2 and P3 name those that hold
   the form. What is not established is marked.
3. **Placement ladder.** Rung 3 for the three fields; rung 5 for the switch pair. No new capability.
4. **Correct home.** `testprotocols`: the values are part of the record the capability takes and returns.
5. **Overlap with capability protocols.** None. `NtpConfig` has the same pair for another client.
6. **Overlap with operations.** No operation reads a syslog destination.
7. **One consumer, and why now.** Maintainer-originated, from a router under test. The neutrality evidence
   substitutes for a second consumer. The key is cheapest to correct before it is released.
8. **Every write verifiable.** `get_syslog_servers` shows all three fields; `get_syslog_enabled` shows the
   switch. The failure outcome of `set_syslog_servers` is unchanged, and that of the switch is stated.
9. **Precise types.** An enum for the closed set. `str | None` for two device names, `None` having one
   meaning in each. `bool | None` as in `NtpConfig.get_ntp_enabled`.
10. **Proportionality.** Three fields, one enum of four members and one pair. No runtime code in
    `testprotocols`.
11. **Method grain.** The list write and the switch write have no setting in common. Neither prepares ground
    for the other.
12. **Unambiguous members.** Encrypted and plain destinations no longer read alike. The key is the whole
    key. A port or transport that cannot be stated raises. The TLS name has one meaning, and the device's
    own certificate is kept out of it.

## Settled with the maintainer (2026-12-25)

1. Host, port, transport and VRF together identify a destination.
2. The port default stays 514 for every transport, and a read reports the port the device uses.
3. The device's own name of the TLS object is in the record. The object must exist already.
4. The switch pair is added on the seven families that hold the switch, also where it affects local
   logging. The driver states the side effect.
5. "Legacy reliable" is a value of its own, `BEEP`.
6. Facility, severity, source and format follow after 0.14.0. Until then a write leaves them as held.

## Open points for the maintainer

1. **A destination that prints no port, on a family with no documented default for its transport** (P1).
   The read raises for the whole list, where drivers today leave the entry out or assume a port. This
   includes the router under test, until the first device check is done. The same holds for one switch
   family whose document prints no default for any transport, UDP included. *Recommendation*: accept the
   raise, and do both checks before the `feat:` PR merges.
2. **A TLS object the device does not hold** (P2). `KeyError` needs the driver to read the names of the
   objects, and it is not established that every family can list them. *Recommendation*: keep `KeyError`.
   If the driver work finds a family that cannot list them, the docstring gains that case in the `feat:`
   PR.
3. **Two destinations of one host, where the removal names the host only** (P1). *Recommendation*: refuse
   to remove one of the two until the device check shows what the removal takes. Lift the refusal on a
   family where it takes one.
4. **Destinations a family holds in another place per routing instance** (P1): a second list on one
   family, a separate command on two. *Recommendation*: read and write them with *vrf* in the same change.
   Left out, the list would look complete and not be. Where one family holds the setting per segment, a
   segment is not taken for a VRF, and the driver's docstring names what it leaves out.
5. **Three families whose current call has no transport** (P1). *Recommendation*: move the drivers to the
   newer call, which states it. Kept on the older call, their read says UDP without knowing it.
6. **Encryption the enum does not name** (P1): inside a BEEP session, or over UDP, which one document shows
   in an example. *Recommendation*: no further value. The first is named in the driver's docstring; the
   second makes the read raise.

## Device checks

Each settles a cell marked "n.e." or cited from a driver only. The last column says what the driver does
until then.

| Check | Item | Until then |
| --- | --- | --- |
| The TLS form of the router family where it was seen on a device only: its full line, the place of the port, and the port used where none is printed | P1, P2 | a TLS destination that prints no port makes the read raise; a write of TLS is refused per value |
| What a removal by host takes on that family, where the host is held twice | P1 | removing one of the two is refused, removing both is sent |
| The default port for TLS on the family that documents it for UDP only | P1 | a TLS destination that prints no port makes the read raise |
| The default ports on the switch family that prints none, and on the one whose text and table disagree | P1 | an entry that prints no port makes the read raise |
| The words of the transport setting on the three families of one operating system, and on the one appliance family | P1 | a word that is not established makes the read raise; only UDP is written |
| Whether the family with no transport setting sends UDP | P1 | reads `UDP`, marked in the driver as not verified |
| The transports, the default port and the VRF command on the two switch families cited from the driver only | P1 | as the driver cites them |
| The TLS and VRF fields of the appliance family cited from the driver only, and the port it sends TLS to | P1, P2 | a TLS destination makes the read raise; a write of TLS is refused per value |
| Whether the certificate identifier of three families, and the CA certificate of one more, names what verifies the server | P2 | a name is refused per value; the held value is kept and named in the driver's docstring |
| Syslog's own switch on the families where it is not established | P3 | both members raise `NotSupportedError` |
