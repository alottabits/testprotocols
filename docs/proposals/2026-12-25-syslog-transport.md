# Proposal: syslog transport

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `syslog-transport` — maintainer-originated: a test reads and writes where a device sends its syslog messages, over which transport, encrypted or not, and in which routing instance, before 0.14.0 |
| Round | 2 |
| Status | `accepted with conditions` |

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
  driver; 22 hold TLS by page. 11 hold a VRF by page and 3 more by driver.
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
     "Unrecognised word" and "Ambiguous object"). This covers a family with no transport setting, and an
     entry that prints none: the driver reads the transport the family's documents state, and never
     assumes UDP ("Nothing derived").
  5. **VRF.** The field means what `ProbeConfig.vrf` and `StaticRoute.vrf` mean. `None` is the main
     table, on a read and on a write. Where a family holds its destinations per part of its network, and
     its documents do not establish that such a part is a routing instance, the part is not named by
     *vrf*. The driver manages one part, and the contract says that the others are not reported.
  6. **Settings with no field.** Facility, severity, source and format stay out of the record until
     after 0.14.0. Until then a write leaves them as held.
  7. **Format.** Some families can send a format that is not a syslog format. The collector then receives
     something else, but host, port, transport and VRF stay true, so the destination is reported (the
     driver rules, P4, items 3 and 4). A new destination is sent in a syslog format, also where the
     family's own default is another: the caller asks for a syslog destination. The driver's docstring
     names the setting and the format it sends.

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
  > value. A family with no transport setting, and an entry that prints none, read the transport the
  > family's documents state; where they state none, the read raises the no-acknowledgement error,
  > naming the entry, and a write of any transport the family has no documented form for is refused
  > per value. ``BEEP`` is syslog over BEEP (RFC 3195), also where the family calls it "legacy
  > reliable"; whether that session is encrypted is not reported, and a driver that can hold it says
  > so.

  > *vrf* is the routing instance the destination is reached in; ``None`` means the device's main
  > table. The main table has no name in this contract: a driver refuses the family's own name for it
  > per value, the message pointing to ``None``, and a read reports it as ``None``. A family with no
  > form for a routing instance refuses a *vrf* per value. A *vrf* that is well-formed but that the
  > device does not hold raises ``KeyError`` before anything is sent.

  *Docstring of `SyslogConfig.get_syslog_servers`.* The first sentence of the second paragraph is
  **replaced** (unreleased): "Every destination the device holds is reported, one switched off with
  ``enabled=False``." becomes:

  > Every destination the device holds is reported, whatever its transport, one switched off with
  > ``enabled=False`` and one in a routing instance with its *vrf*. One case is left out by design: where
  > the family holds its destinations per part of its network, and its documents do not establish that
  > such a part is a routing instance, the read reports the destinations of the one part the driver
  > manages. The driver's docstring names that part and says that the others are not reported.

  *Docstring of `SyslogConfig.set_syslog_servers`.* The driver rules (P3, third case) name an entry of
  another routing instance, "which the record cannot name", as one that is left as held. For
  `SyslogConfig` that case is **replaced**: "a destination of a part of the network that
  ``get_syslog_servers`` leaves out by design is left as held". Two paragraphs are **added**:

  > A destination the write keeps, keeps the settings the record has no field for: its facility,
  > severity, source and message format. A new destination takes the family's default for each; where
  > the family's form requires a value, or its default message format is not a syslog format, the
  > driver sends a value, a syslog format for the latter, and its docstring states which. The write does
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
  | A held destination whose transport is not recognised or not documented, or whose port cannot be stated | the no-acknowledgement error, naming the entry; a non-empty write raises the same, and the empty list is sent (P3 there) |
  | The device rejects what was sent | a rejection error, naming the step |

  *Choices of the author:*
  - The refusal over a shared removal form rests on the kept destination, which is an object the
    request names: the removal would take it, with the settings no read reports. The alternative, to
    remove both and add one again, loses those settings without saying so.
  - A destination whose port or transport is not known raises. The alternatives are a guess, which can be
    false, and leaving the entry out, which hides it.
- **Mechanism**: `defaulted field`
  Rung 1 and 2 do not fit: no field or member states either value. The enum comes with the field. The key
  sentence is unreleased and is edited in place.
- **Placement**: promote — `testprotocols.models.syslog`, `testprotocols.syslog_config`. The bar for a
  field, two reviewed families that document the form, is met for each: a transport setting by page on 25
  of 28, a VRF by page on 11.
- **Affected**: `SyslogServer`, and `SyslogConfig` on the managed router, the managed switch, the SD-WAN
  appliance, the CPE gateway, the traffic controller and the QoE client. All 28 implementing drivers fill
  *transport*, refuse the values they cannot write, and stop hiding or flattening a destination. The
  traffic controller and the QoE client are host-substrate implementations and not among the 32
  families; what they write is in the neutrality evidence. No
  `testoperations` operation reads the record. The design documents of the L2 switch and the SD-WAN
  appliance get a dated note on the new key.
- **Neutrality evidence**: "Page" is the family's own document; "driver" is the reference driver's
  statement; "device" was seen on a router under test; "n.e." is not established. The last column says
  what a driver writes with P1.

  | Family | Transports held | Default port | VRF | Written |
  | --- | --- | --- | --- | --- |
  | IOS XE | page: `beep`, `tcp`, `udp`; page, same operating system: `tls`; device: `transport tls profile <name>` | page: 514 UDP, 601 TCP and BEEP; page, same operating system: 6514 TLS | page | UDP, TCP, BEEP, TLS |
  | Catalyst 9200L, 9300 | the same pages; not seen on a device | the same | page | UDP, TCP, BEEP, TLS |
  | OneOS6 | page: `udp`, `tcp`, `tls` | page: 514, 601, 6514 | page | UDP, TCP, TLS |
  | Comware 7 | page: UDP; `tcp`; `tcp` with an SSL client policy, which encrypts | page: 514 | page | UDP, TCP, TLS |
  | VRP | page: `udp`; `tcp`, only with an SSL policy | page: 514 UDP, 6514 TCP | page | UDP, TLS; TCP refused |
  | Junos, EX2300, EX4400 | page: `tcp`, `tls`, `udp`; UDP by default | page: 514; with `tls` n.e. | page | UDP, TCP, TLS |
  | SR OS | page: UDP; TLS when a client profile is set | page: 514 for UDP; TLS n.e. | page: a second list, under the VPRN | UDP, TLS |
  | FortiOS (router), FortiGate | page: `udp`, `reliable` (RFC 6587), `legacy-reliable` (RFC 3195); `enc-algorithm` encrypts | page: 514 | n.e. | UDP, TCP, TLS, BEEP |
  | FortiSwitch 400 | page: the same three modes; `enc-algorithm` | page: 514 in the table, other figures per mode in the text | n.e. | UDP, TCP, TLS, BEEP |
  | RouterOS (router, CPE gateway) | page: `udp`, `tcp`, `tls` | page: 514 for all | n.e. | UDP, TCP, TLS |
  | CX 6300 | page: `udp`, `tcp`, `tls`; the transport where none is set is n.e. | page: may be empty, no default printed | page | UDP, TCP, TLS |
  | Arista 720D, 720XP | driver: UDP, TCP; UDP by default | driver: 514 | driver: a separate command | UDP, TCP |
  | Meraki MX, MS225, MS355 | page, newer call only: UDP, TCP, and encryption on or off | page: the port is required | n.e. | on the newer call: MX UDP, TCP, TLS; MS225 and MS355 UDP |
  | Catalyst SD-WAN | page: TLS on or off; the transport with TLS off is n.e. | page: no port field; the port used is n.e. | driver | none until the transport and port are established |
  | VeloCloud | page: TCP, UDP | n.e. | n.e.: the setting is held per segment; a segment has its own static routes, BGP and OSPF settings, but no page read calls it a routing instance or gives it a routing table | UDP, TCP, in the segment the driver manages |
  | Prisma SD-WAN | page: `tcp`, `udp`, `tls` on the server profile; the server's own field lists no words | n.e. | n.e. | UDP; others once the words are confirmed for the server |
  | OpenWrt | page: `udp`, `tcp` | page: 514 | n.e. | UDP, TCP |
  | RDK-B | page: TCP, UDP | n.e. | n.e. | UDP, TCP |
  | prplOS | page: UDP, TCP, TLS | page: 514 | n.e. | UDP, TCP, TLS |
  | Omada SG3452P | page: no transport setting; the transport used is n.e. | n.e.; the page has a port field | n.e. | none until the transport is established |
  | FRITZ!OS, UniFi Pro 48 and Pro Max, Instant On 1960 | the capability is refused | — | — | — |

  *Documents*: Cisco IOS Embedded Syslog Manager Command Reference, `logging host`; OneOS6 Data Book,
  2.8.1.1.1; Comware 7 Information center commands, `info-center loghost`; NetEngine AR V300R019 Command
  Reference, 5.3.23; Junos OS, `syslog (System)`; MD-CLI Command Reference Guide 24.10.R1, `configure log
  syslog` and `configure service vprn log syslog`; FortiOS 7.2.0 and FortiSwitchOS CLI references,
  `config log syslogd setting`; RouterOS manual, `/system logging action`; AOS-CX REST API 10.15,
  `/system/syslog_remotes`; Dashboard API v1, `updateNetworkDevicesSyslogServers`; VeloCloud
  device-settings schema, `device_settings_syslog_collector` and `device_settings_segment`, and the
  administration guide, "Configure Syslog Settings for Edges"; Prisma SD-WAN API, syslog server and
  syslog server profile; OpenWrt `ubox` `log.init`; RDK-B TR-181 data model, `Syslog.RemoteLog`; prplOS
  `tr181-syslog` data model, `LogRemote`; Omada Open API 6.2.0, `RemoteLogSettingVO`. Read after round
  2: Cisco Catalyst SD-WAN Command Reference, `logging host`; Embedded Syslog Manager Command Reference,
  IOS XE 3SE, and Configuration Guide, IOS XE 16.12; "SDWAN Cisco IOS XE TLS Syslog Configuration on
  syslog-ng Server" (17.9.4); "Configure System Logging", IOS XE Catalyst SD-WAN 17.x; Meraki "Syslog
  Server Overview and Configuration"; "How to Export System Logs from Omada Devices"; Omada Controller
  User Guide 6.0, "Configure Remote Logging". Read for the status refresh: Junos OS CLI reference,
  `transport (System Syslog)` and `port (Syslog)`.

  *Defaults on Junos.* Under `system syslog host`, the `transport` page prints "Transport protocol is UDP
  by default." and the `port` page "Default: 514". An entry that prints no transport reads `UDP`, and one
  over UDP or TCP that prints no port reads 514. The `port` page does not speak of TLS. The 6514 that
  another page prints for TLS belongs to another hierarchy, `security log stream`, and is not carried
  over. A TLS entry that prints no port therefore makes the read raise until a check settles it.

  *Arista.* The defaults are cited from the driver only; the vendor's manual has not been read for them.
  By the rule of item 4 and of the port, an entry that prints no transport, or no port, makes the read
  raise until the manual or a device shows the default. The VRF command is cited from the driver only as
  well: a held entry is read with its *vrf*, and a write of one is refused per value until then.

  *Host substrate.* The Linux host implementation read for this proposal forwards with rsyslog and writes
  UDP in the main table only, so it refuses every other value. Its read also accepts a TCP line, which it
  must report as `TCP`.

  *TLS on IOS XE.* The form and the default ports are printed in the Catalyst SD-WAN Command Reference,
  for the same operating system from release 17.2: `transport [ tcp [port port-no] | tls [port port-no |
  profile profile-name ] | udp [port port-no] ]`, and "TLS: 6514", "TCP: 601", "UDP: 514" where no port
  is given. `show logging` on 17.9.4 prints "tls port 6514" for a line with a profile and no port. No
  17.x command reference outside SD-WAN was found that prints them, so a device check is listed. A TLS
  entry that prints no port reads 6514. The syntax gives port and profile as alternatives. A TLS request
  with a *tls_profile* is therefore sent with the profile and no port, and is refused per value where
  its *port* is not 6514. This holds until the check shows a line that takes both. The read reports a
  held line that prints both as it stands.

  *Formats that are not syslog.* RouterOS sends by default the topics and the message, without time or
  host name; `syslog` and `cef` are the other two values of `remote-log-format`. Its drivers send
  `syslog` for a new destination. A held one keeps its format.

  *Encryption over UDP.* The Dashboard API's example for the newer call shows `transportProtocol` "UDP"
  with `encryption` enabled. The Meraki article says the opposite: "TLS encryption is only supported over
  TCP." So no document supports DTLS there, and what an entry held as in the example does is n.e. The
  read raises over it. The same article gives encrypted syslog to MX, MR and CW devices and asks for "a
  separate, non-encrypted, syslog server entry for Switch roles", and it names releases for TCP on MX
  and MR only. The MS225 and MS355 drivers therefore refuse TLS, and TCP until it is established. They
  report an entry the network holds over either.

  *No transport stated.* Omada: "The gateway uses UDP port 514" and the "UDP Port" field of a switch are
  in the sections for standalone devices. The same article lists a syslog server as "N/A" for
  controller-managed devices. The controller's guide says that "the Controller will send the system
  logs", and prints an address and a port only. So the sentences do not carry the controller's setting,
  and what is missing is the transport the controller sends with. Catalyst SD-WAN: the guide prints "TLS
  Enable" for an edge and no transport or port. Its "Port for transport (default 514)", with UDP as
  default, is for the control components, not for an edge. CX 6300: no document read states the
  defaults.

  *What drivers do today.* A destination over another transport than UDP is left out by IOS XE, Comware 7,
  Junos, Catalyst 9200L and 9300, both Arista families, VeloCloud and Catalyst SD-WAN. It is reported
  as an ordinary one by VRP, SR OS, FortiOS, FortiGate, FortiSwitch 400, CX 6300, RouterOS, Prisma
  SD-WAN, OpenWrt, RDK-B and prplOS. OneOS6 reports it with 514 as the port where the line prints none,
  whatever the transport, and can take a source interface's number for the port. EX2300
  and EX4400 look at host and port only. The older call that the three Meraki drivers use has no
  transport.

  *Families that identify a destination by less than the key.* OneOS6 keys by address, VRF and
  protocol, so two ports of one host and transport are refused. CX 6300 keys by host alone. The removal
  commands of IOS XE and OneOS6 (host), VRP and Comware 7 (host and VRF) name less than the key. For
  IOS XE the page says: "When the no logging host command is issued with or without the optional
  keywords, all logging to the specified host is disabled." Read as written, it takes every destination
  of the host. No page speaks of a host held over two transports, so the device check stays. That one
  host can be held so is by page: the 16.12 guide prints a running configuration with one host over UDP,
  BEEP and TCP.

  *Corpus impact*: 26 of the 28 families can fill *transport* and *vrf*, with a fixed value where the
  documents state one. On the other 2, Catalyst SD-WAN and Omada SG3452P, the read of a held destination
  raises until the transport is established. On the two Arista families it raises over an entry that
  prints no transport or no port, until the defaults are. Writing a *vrf* is possible by page on 6 of 8
  routers and 5 of 11 switches. Elsewhere it is a per-value refusal.

  *Added 2026-12-27.* What the pages read for the `feat:` PR say; "Design delta (2026-12-27)" states
  what follows from it, under the names "Device checks" gives the families.

  *Added 2026-12-27, Arista 720D and 720XP* (the two switch families cited from the driver only). The
  defaults: Arista EOS User Manual 4.37.1F, "Switch Administration Commands", `logging host`: the
  form is `[add port_number protocol [tcp | tls | udp]]`, and "port_number - Specify a port number
  from 1 to 65535 for the syslog server. By default, the syslog server uses port 514." The same
  manual, "System Event Logging", configures `logging host <address>` with neither (address replaced
  here), and `show logging` prints "Logging to '<address>' port 514 in VRF default via udp". The
  driver cites release 4.33 of the manual.

  *Added 2026-12-27, the same two families, the transports and the VRF.* TLS: `logging host
  test.example.com 1234 protocol tls ssl-profile test-profile` (Arista EOS User Manual 4.37.1F,
  "Control Plane Security", "Syslog with TLS Support"). The VRF command: `logging vrf vrf_name host
  ip_address [add port_number protocol [tcp | tls | udp]]` with its `remove` counterpart ("Switch
  Administration Commands", `logging vrf host`). `no logging host <host>` and `no logging vrf <vrf>`
  name less than the key; the `remove <port> protocol <transport>` form names all of it.
  `logging group server <name>` holds destinations of its own, with a VRF and a port, outside the
  `logging host` list ("System Event Logging").

  *Added 2026-12-27, Catalyst SD-WAN* (the appliance family whose documents print TLS on or off
  only). "Configure System Logging", IOS XE Catalyst SD-WAN 17.x, pp. 12-13, prints the fields of the
  edge's server: VPN, "TLS Enable" and the TLS profile, "for server or mutual authentication"; no
  transport and no port. The Command Reference of the same product, `logging host`, pp. 289-290,
  prints "TLS: 6514" where no port is given, and "SDWAN Cisco IOS XE TLS Syslog Configuration on
  syslog-ng Server" (17.9.4), pp. 6-7, shows "tls port 6514" for a line with a profile and no port.
  "Configure BGP" (Catalyst SD-WAN Routing Configuration Guide, Release 26.x and later) says that
  "the system automatically maps the VPN configurations to VRF configurations". With TLS off, page 2
  of the logging guide says only that devices send "using TCP and UDP". A device line without a
  transport is UDP by the same operating system's reference (Embedded Syslog Manager Command
  Reference, IOS XE 3SE, p. 11). Of a `logging host` line with neither transport nor port, the same
  reference says "The default port number of 514 is used" (p. 15), and in the same sentence that this
  is "the default UDP". The product's own Command Reference gives the port by transport, "TCP: 601"
  and "UDP: 514" (`logging host`).

  *Added 2026-12-27, Catalyst SD-WAN, the schema.* The vendor's Terraform provider
  (`CiscoDevNet/terraform-provider-sdwan`, commit fb7034a24,
  `gen/models/profile_parcels/system_logging.json`) carries the schema of the logging parcel. A
  server has an address, a VPN (0 to 65530, default 0), a TLS switch (default off), a TLS profile
  name, a priority and a source interface, and neither a transport nor a port. The guide's Table 5
  names a host name too, and requires one source interface for all servers.

  *Added 2026-12-27, RouterOS* (router and CPE gateway: the operating system the two share). RouterOS
  Manual, CLI reference, `/system logging action`, documents `vrf`: "VRF the remote action connects
  from. Default: main." `main` is the main table.

  *Added 2026-12-27, Omada SG3452P* (the switch family with no transport setting). "How to Export
  System Logs from Omada Devices" gives port 514 and UDP for standalone devices and "N/A" for a
  controller-managed one, and the "Configuring System Logs" guide applies to other models than this
  one (p. 2).

  *Added 2026-12-27, CX 6300* (the switch family that prints neither port nor transport). AOS-CX
  10.13 Diagnostics and Supportability Guide, 6300, 6400 Switch Series, `logging`, p. 98, prints a
  default port per transport: `udp` 514, `tcp` 1470, `tls` 6514. P. 99 shows `logging` with an
  address alone and names no default transport. The driver cites release 10.15. The REST page of the
  POST does not require `transport`.

  *Added 2026-12-27, Prisma SD-WAN and VeloCloud* (the appliance family whose server field lists no
  words, and the one that holds its destinations per segment). Prisma SD-WAN's schema requires a
  server's `name` alone, VeloCloud's marks no field of a collector as required, and neither prints a
  default for `protocol`. Prisma SD-WAN's syslog profile holds a `protocol` of its own.

  *Added 2026-12-27, Junos, EX2300 and EX4400* (the three families of one operating system that
  document 514 without naming a transport). The `port (Syslog)` page prints "Default: 514" and names
  no transport; no page prints a TLS default for `system syslog host`.

  *Added 2026-12-27, Meraki MS225 and MS355* (the two switch families whose syslog setting other
  products of the network share). "Syslog Server Overview and Configuration" says "MS Switches
  currently support only Event Log messages."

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
  5. ``None`` means that the entry names no such object. Where an entry names an object and the family's
     documents do not establish whether it verifies the server, ``None`` would be false, so the read
     raises.

  *Docstring of `SyslogServer`.* One paragraph is **added** after the one on *vrf*:

  > *tls_profile* is the device's own name of the object that decides how the server of a ``TLS``
  > destination is verified (a TLS profile, an SSL policy, a trustpoint, a CA certificate); ``None``
  > means the entry names none. The object must exist: a name the device does not hold raises
  > ``KeyError`` before anything is sent, and no member of this capability creates it. With another
  > *transport* than ``TLS`` it is a ``ValueError``. A family whose TLS form requires a name refuses
  > ``None`` with ``TLS`` per value; a family whose TLS form takes none refuses a name per value. A
  > family whose TLS form takes a name or a port, not both, refuses a name with another *port* than its
  > documented default per value. A certificate the device presents for itself is not this field: the
  > driver's docstring names it, and a write that keeps the destination keeps it. Where an entry names an
  > object and the family's documents do not establish whether it verifies the server, the read raises
  > the no-acknowledgement error, naming the entry.

  *Errors*, by the accepted driver rules (P7 there):

  | The case | The error |
  | --- | --- |
  | A name with another transport than TLS, or an empty name | `ValueError` |
  | TLS without a name where the family requires one; a name where the family takes none; a name with a port other than the default, where the family takes one or the other | `NotSupportedError`, naming the value and the way out |
  | A name the device does not hold | `KeyError` |
  | A held entry that names an object whose role is not established | the no-acknowledgement error, naming the entry; a non-empty write raises the same, and the empty list is sent |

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
  | IOS XE, Catalyst 9200L, 9300 | the TLS profile, optional; an alternative to a port in the printed syntax | page, same operating system; on IOS XE also device |
  | OneOS6 | the trustpoint to verify, required for TLS; the trustpoint to sign is the device's own, optional | page |
  | Comware 7 | the SSL client policy; its presence is what makes the destination encrypted, so it is required for TLS | page |
  | VRP | the SSL policy, required for TLS (its TCP form with an SSL policy) | page |
  | SR OS | the TLS client profile; its presence is what makes the destination encrypted, so it is required for TLS | page |
  | Junos, EX2300, EX4400 | the trusted CA group; the local certificate is the device's own | page |
  | prplOS | the CA certificate, by its path in the data model; `Certificate` is another setting | page |
  | Meraki MX, MS225, MS355 | an identifier of "the certificate for encryption with the syslog server"; whether it verifies the server is n.e. The article lets the user choose a CA bundle that does; that the identifier names this bundle is an inference | page |
  | Prisma SD-WAN | a CA certificate as text; whether it is a name is n.e. | page |
  | Catalyst SD-WAN | the TLS profile, "created for server or mutual authentication" | page |
  | FortiOS, FortiGate, FortiSwitch 400 | none: `certificate` is the device's own | page |
  | RouterOS (router, CPE gateway) | none: `check-certificate` is a switch over the device's trusted certificates | page |
  | CX 6300 | none: an authentication mode | page |

  Comware 7's reference says that with a policy that is not configured, the connection cannot be
  established and logs are not sent.

  *Corpus impact*: 11 families can write a name by page. 1 more follows once its transport and port are
  established, and Meraki MX once the meaning of the identifier is settled. Until then the read raises on
  all three Meraki families over an entry that holds an identifier, and on Prisma SD-WAN over one that
  holds a CA certificate. The others refuse a name per value.

  *Added 2026-12-27, Arista 720D and 720XP.* The SSL profile the `logging host` line names
  (`ssl-profile`). In the section "Syslog with TLS Support" (quoted under P1) the profile holds the
  device's own certificate and key and, by `trust certificate serverCA`, the certificate authority
  that verifies the server. The section says that remote logging over TLS "requires defining an SSL
  profile", and the syntax of `logging host` does not show the parameter.

  *Added 2026-12-27, Catalyst SD-WAN.* The TLS profile, "for server or mutual authentication"; the
  pages are those under P1.

  *Added 2026-12-27, Junos, EX2300 and EX4400.* The trusted CA group: `tlsdetails (System Syslog)`,
  `trusted-ca-group trusted-ca-group-name`, "Use this option to specify trusted CA group for
  authentication." An entry can name a `certificate-authority` instead. The same page and "Support
  for syslog over TLS" (release notes 21.2R1) state no default port.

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

  > Return whether syslog's own switch is on: the one switch above all the destinations
  > ``get_syslog_servers`` reports.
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
  (`docs/archetypes/README.md`, "The evidence bar"), with a `GAPS.md` entry. Two accepted rules carry
  it. A function may be proposed when two reviewed families document it (the driver rules, P1, item 9),
  and 7 do. A device-wide service switch is a thing of its own, with its own read and its own write
  (`docs/archetypes/README.md`, "No side effects", item 2).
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

  *Added 2026-12-27, Arista 720D and 720XP.* Arista EOS User Manual 4.37.1F, "System Event Logging",
  documents `logging on`: "Use the following command to enable system logging on the switch"; its no
  or default form "disables system logging on the switch", and `show logging` prints "Syslog logging:
  enabled".

  *Added 2026-12-27, Catalyst SD-WAN.* The device command `logging on` is named on p. 290 of the
  Command Reference; the guide of the plane the driver uses has no field for it.

## Out of scope

- **Facility, severity, source and message format.** They follow after 0.14.0 as fields of their own.
  They do not decide which destination is meant, and leaving them out makes no reported field false; P1,
  item 7, says how a format that is not syslog is treated. On
  some families they are held once for the device, so two destinations could ask for two values of one
  setting; that needs its own round. Until then a driver names them in its docstring, and a write leaves
  them as held (P1).
- **The TLS object itself**: creating it, reading it, its certificates and its versions.
- **The certificate the device presents for itself**, and switches that turn verification on or off.
- **Filters, tags, prefixes, time stamps and rate limits.**
- **A destination that no rule selects any message for.** `get_syslog_servers` still leaves it out; the
  own-state proposal records the follow-up.
- **A repeated key as a caller error.** It stays a per-value refusal here, as today. The driver rules
  leave that question to the review of the list keys. *Superseded on 2026-12-27*: see the line of that date on a
  repeated key in "Design delta (2026-12-27)".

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
- `get_syslog_servers` can raise where it returned a list: a held destination whose port, transport or
  TLS object cannot be stated is no longer hidden or guessed.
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
The three whose current call states no transport move to the newer call, which does. Where a device
check below is still open, the driver refuses the value or raises, as the item states. Five checks decide
whether a destination in common use can be read at all, and are made before the `feat:` PR merges, by a
document or on a device: they are marked "before the merge" below.

## Decisions reopened

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| A syslog destination is identified by *host* and *port* (2026-12-08) | the 2026-12-09 deltas of `docs/architecture/l2-switch-protocol-design.md` and `docs/architecture/sdwan-appliance-protocol-design.md`; the `SyslogServer` docstring (unreleased) | P1 | A router under test holds one host twice, and only the transport differs. One reviewed family uses the protocol as part of its own key. "Identity" (question 12) asks for every part that makes the key unique |
| An entry of another routing instance is left as held, because the record cannot name where it applies | `docs/proposals/2026-12-24-driver-rules.md`, P3 | P1 | For `SyslogConfig` the record now names it. The case stays, in the contract's docstring, for a family whose parts of the network are not established as routing instances. For `NtpConfig` the rule stays whole |
| A device-wide logging switch stays plugin-local | `docs/proposals/2026-12-18-own-state-per-object.md`, P15 and "Out of scope"; `GAPS.md`, 2026-12-20 | P3 | The entry kept out a state below the bar for a new member. The bar for proposing a function is now two documenting families (the driver rules, P1, item 9), and "The evidence bar" places it as a per-method unsupported case. A device-wide switch is a thing of its own ("No side effects", item 2). The later reading found it on 7 families of all four archetypes, each by page; the entry counted one |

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
    key. A port, a transport or a TLS object that cannot be stated raises. The TLS name has one meaning,
    and the device's own certificate is kept out of it. The one partial read, on a family that holds
    destinations per part of its network, is stated in the capability's docstring.

## Settled with the maintainer (2026-12-25)

1. Host, port, transport and VRF together identify a destination.
2. The port default stays 514 for every transport, and a read reports the port the device uses.
3. The device's own name of the TLS object is in the record. The object must exist already.
4. The switch pair is added on the seven families that hold the switch, also where it affects local
   logging. The driver states the side effect.
5. "Legacy reliable" is a value of its own, `BEEP`.
6. Facility, severity, source and format follow after 0.14.0. Until then a write leaves them as held.

## Open points for the maintainer

Accepted as recommended by the maintainer on 2026-12-25.

1. **A destination that prints no port, on a family with no documented default for its transport** (P1).
   The read raises for the whole list, where drivers today leave the entry out or assume a port. These
   families are known to be affected: one router family for TLS, one switch family whose text and table
   disagree, and one switch family whose document prints no default for any transport, UDP included. The
   router under test is no longer among them: a document prints its default. Three families of one
   operating system are affected for TLS only, and two switch families until their manual is read.
   *Recommendation*: accept the raise. The checks that decide over an entry in common use are made before
   the `feat:` PR merges ("Release and migration").
2. **A TLS object the device does not hold** (P2). `KeyError` needs the driver to read the names of the
   objects, and it is not established that every family can list them. *Recommendation*: keep `KeyError`.
   If the driver work finds a family that cannot list them, the docstring gains that case in the `feat:`
   PR.
3. **Two destinations of one host, where the removal names the host only** (P1). The document of the
   router family under test says that the removal ends all logging to the host, but does not speak of a
   host held over two transports. *Recommendation*: refuse to remove one of the two until the device
   check shows what the removal takes. Lift the refusal on a family where it takes one.
4. **Destinations a family holds in another place per routing instance** (P1): a second list on one
   family, a separate command on two. *Recommendation*: read and write them with *vrf* in the same change.
   Left out, the list would look complete and not be.
5. **Encryption the enum does not name** (P1). Inside a BEEP session it is named in the driver's
   docstring. Over UDP, which one document shows in an example, the read raises. RFC 6012 (syslog over
   DTLS) is the standard form of that case, but another document of the same family says that it
   encrypts over TCP only.
   *Recommendation*: no `DTLS` member now. Add it as soon as a document or a device shows it: one family
   is enough for an enum value (the driver rules, P1, item 9).

## Device checks

Each settles a cell marked "n.e." or cited from a driver only. The last column says what the driver does
until then.

| Check | Item | Until then |
| --- | --- | --- |
| The TLS form and its default port on the three families of one operating system where they are cited from another book of that system | P1, P2 | as the book prints them: a TLS destination that prints no port reads 6514, and TLS is written |
| Whether the TLS line of those families takes a port and a profile together | P1, P2 | a profile with another port than 6514 is refused per value; a held line that prints both is reported |
| What a removal by host takes on those families, where the host is held over two transports. The document says all logging to the host | P1 | removing one of the two is refused, removing both is sent |
| The default port for TLS on the router family that documents it for UDP only | P1 | a TLS destination that prints no port makes the read raise |
| Before the merge (released on 2026-12-28, "Design delta": an ordinary device check): the default port for TLS on the three families of one operating system that document 514 without naming a transport | P1 | a TLS destination that prints no port makes the read raise |
| Before the merge (the port settled by a page; the transport released on 2026-12-28, "Design delta": an ordinary device check): the default port and the default transport on the switch family that prints neither | P1 | since the "Design delta": an entry that prints a port and no transport reads `UNSTATED`; one that prints neither makes the read raise |
| The default port on the switch family whose text and table disagree | P1 | an entry that prints no port makes the read raise |
| The words of the transport setting on the one appliance family whose server field lists none | P1 | a word that is not established makes the read raise; only UDP is written |
| Before the merge (released on 2026-12-28, "Design delta": an ordinary device check): the transport of the switch family with no transport setting | P1 | since the "Design delta": a held destination reads `UNSTATED` and is written so; the empty list is refused per value over a held server |
| Whether the part of the network by which one appliance family holds its destinations is a routing instance | P1 | the destinations of the one part the driver manages are reported; the others are left as held, as the docstring of `get_syslog_servers` says. Once a document shows it, they are reported with *vrf* |
| What a device does with encryption over UDP, which one document shows and another of the same family excludes | P1 | the read raises; a write cannot ask for it |
| Whether the two switch families of that vendor send over TCP | P1 | a write of TCP is refused per value; a held one is reported |
| Before the merge (settled by a page for UDP and TCP; the port for TLS released on 2026-12-28, "Design delta": an ordinary device check): the default transport and the default port on the two switch families cited from the driver only | P1 | an entry that prints no transport, or no port, makes the read raise |
| The form of the transport on those two families | P1 | as the driver cites it |
| The form of the VRF command on those two families | P1 | a held entry is read with its *vrf*, as the driver cites the command; a write that would add, change or remove such an entry is refused per value, naming it, until a page or a device shows the form |
| Before the merge (the VRF field settled by the product's schema; the transport with TLS off and the ports released on 2026-12-28, "Design delta": an ordinary device check): the transport of the appliance family whose documents print TLS on or off only, with TLS off, its ports, and its VRF field | P1, P2 | since the "Design delta": with TLS off a destination reads `UNSTATED` and is written so; the ports are inferred, 6514 with TLS on and 514 with TLS off; the empty list is sent |
| Whether the certificate identifier of three families, and the CA certificate of one more, names what verifies the server | P2 | a name is refused per value; an entry that holds the identifier makes the read raise |
| Syslog's own switch on the families where it is not established | P3 | both members raise `NotSupportedError` |
| Added 2026-12-28: whether the device keeps a destination that is sent without its transport as it is, or fills a transport in, on the three families whose form lets the transport be left out: the switch family that prints neither port nor transport, the appliance family whose server field lists no words, and the appliance family that holds its destinations per segment | P1 | it is sent without the transport. The read reports what the device holds: `UNSTATED`, or the transport the device filled in (it raises where the driver does not recognise the word). That is then another key, and the next write of the same list replaces the destination |

## Round 2 — response to conditions

Each condition was checked against the documents and drivers it speaks of. All three hold.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | The second form is taken. The family's pages were read again: a segment has its own static routes, BGP and OSPF settings, but no page calls it a routing instance or gives it a routing table. The case is in the docstring of `get_syslog_servers`, as an entry left out by design, and the unconditional promise is gone. A check is listed; once a document shows it, the entries are reported with *vrf*. The docstring of `get_syslog_enabled` now names the same destinations. | P1, item 5 and docstrings; P3; Device checks |
| C2 (P1) | A family with no transport setting reads the transport its documents state. Where they state none, the read raises naming the entry. The families' documents were searched, and none states UDP for the switch family. The same rule is applied to an entry that prints no transport. That reaches two more families: one appliance family with TLS off, and one switch family where the setting may be empty. The three families on the older call move to the newer call in the `feat:` PR. | P1, item 4, docstring and table; Release and migration; Device checks |
| C3 (P2) | An entry that names an object whose role is not established makes the read raise, naming the entry, until the check settles it. | P2, item 5, docstring, errors and *Corpus impact*; Device checks |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P3) | The two grounds replace the argument from the released read. | P3 *Placement*; "Decisions reopened" |
| N2 (P1) | Checked. The page shows an example with UDP and encryption on, and names no protocol. No member is added without evidence; the recommendation is to add `DTLS` once a document or a device shows it. | P1 Neutrality evidence; Open points, 5; Device checks |
| N3 (P1) | The check on that family is made before the `feat:` PR merges, and so are the three others that decide whether a destination in common use can be read. | Release and migration; Device checks |
| N4 (P1, P2) | One sentence says what the host implementation writes. | P1 *Affected* |
| N5 (P1) | A format that is not syslog makes no reported field false. The destination is reported, a write keeps the setting, and the driver's docstring names it. | P1, item 7 |

**Added after round 2 (2026-12-25).** More documents were read. Three answers above change:

- C2 and N3: the router family under test now has its TLS form and default port by document, from
  another book of the same operating system. Its TLS entries are read and written, and its check no
  longer has to come before the merge. Three such checks are left.
- N2: another document of the same family says that encryption runs over TCP only. The read still raises
  over an entry with UDP and encryption, and no `DTLS` member is added.
- C3: a further document points to a CA bundle, but does not say that the identifier names it. The read
  still raises.

## Status refresh after round 2 — response to conditions

The delta answers one condition and four notes; it is not a round. The condition holds, and every note is
taken.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | The first form is taken. The family's own reference pages for the two settings print both defaults, and both cells are marked "page". The first page also prints the words of the setting, so TCP and TLS are written on the three families, and P2 counts them. No page gives a default port for TLS there: such an entry makes the read raise, and a check is listed. | P1 and P2 Neutrality evidence and *Corpus impact*; Open points, 1; Device checks |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P1) | *Affected* says "host-substrate implementations", and the sentences on what they write moved to the neutrality evidence. | P1 *Affected*; Neutrality evidence |
| N2 (P1) | Taken. A new destination is sent in a syslog format on every family, and the driver's docstring states it. A held one keeps its format. | P1, item 7 and the docstring of `set_syslog_servers` |
| N3 (P1) | No document could be cited yet, so the item's rule is applied: an entry that prints no transport or no port makes the read raise. The check joins those made before the `feat:` PR merges, now four. | P1 Neutrality evidence and *Corpus impact*; Release and migration; Device checks |
| N4 (P2) | Rewrapped. | P2 docstring |

## Outcome

Decided by the maintainer on 2026-12-25, after the status refresh, whose review accepted every item with
one condition, C1 of the review of b5fe686, on the reference drivers. Every item is accepted with the
condition its row binds to the `feat:` PR.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-25 | every reference driver it reaches implemented before merge, in the shape C1 names (Release and migration, *Reference drivers*); the five checks marked "Before the merge"; the b5fe686 review's notes N1 (the check of the default TLS port on three families is now one of the five) and N2 (a *vrf* is refused on the two switch families until a page or a device shows its form), folded in this revision |
| P2 | accepted with conditions | 2026-12-25 | every reference driver it reaches implemented before merge, in the shape C1 names (Release and migration, *Reference drivers*); the check marked "Before the merge" that names P2; the b5fe686 review's note N3, folded in this revision |
| P3 | accepted with conditions | 2026-12-25 | the 7 families that hold the switch implemented and the others with the `NotSupportedError` stubs before merge, in the shape C1 names |

The open points for the maintainer are accepted as recommended.

The checks marked "Before the merge" that no page settled: see the line of 2026-12-28 in "Design
delta (2026-12-27)".

---

## Review response (testprotocols review team, 2026-12-25)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Sound key and enum. But one family's read is promised complete and leaves out per-segment destinations (C1), and a family with no documented transport reads a guessed `UDP` (C2) |
| P2 | accept with conditions | yes | One meaning for the name. But on the families whose identifier's role is not established, `None` covers two situations while the check is open (C3) |
| P3 | accept | yes | Mirrors `NtpConfig`'s three-case pair. Placed as a per-method unsupported case at 7 of 28, which the accepted driver rules allow; the stated basis is a note (N1) |

### 0. Neutrality
The document has no organisation, customer, site, host, person or ticket identifiers. The only address is `192.0.2.1` (RFC 5737), and the use case is maintainer-originated. Every product and operating-system name appears inside a Neutrality evidence block: the P1 table, its *Documents*, *What drivers do today*, *Families that identify a destination by less than the key* and *Corpus impact*; the P2 table and its follow-up lines; and the P3 table with its paragraphs. The Summary, Open points, Device checks and Decisions reopened sections stay family-anonymous ("a router under test", "one switch family"). The PR adds exactly one file under `docs/proposals/`, as `KIND=proposal` expects. **Met.**

### 1. Recorded decisions
- **P1** reopens the key that the 2026-12-09 deltas of the L2 switch and SD-WAN appliance designs record (`host` and `port`, by the maintainer's decision of 2026-12-08). The CHANGELOG states it only under `[Unreleased]`, so the key is not yet released. The reopening is named in "Decisions reopened" with new evidence: one host held twice over two transports on a device, and one family that keys by protocol. The proposal also narrows P3 of the accepted driver rules ("a server of another routing instance" left as held) for `SyslogConfig` only, and names that too. **In line.**
- **P2** reopens nothing.
- **P3** reopens the 2026-12-20 `GAPS.md` bullet ("a device-wide logging switch (1 router family page-cited, 1 not established)") and the own-state proposal's "Out of scope", and it names both. See N1 on the basis it gives.

### 2. Vendor and tool neutrality
No syslog-specific list is recorded. `SyslogConfig` is composed by the four reference archetypes, and each archetype's design document records its own ratified list (router, switch, SD-WAN appliance and CPE gateway). The proposal covers their union: 32 families, of which 28 implement and 4 refuse whole. This is the right list, not a borrowed one. The reference corpus (commit 82152e3) reaches `SyslogConfig` on the same four archetypes, and its implementing count per archetype agrees with the proposal's (8, 11, 5 and 4). The traffic controller and QoE client also compose the capability and are named under Affected, but they have no row (N4). Where a cell rests on a driver only, or on a device, the document says so and gives the interim behaviour.

### 3. Placement ladder walked
- **P1, rung 3 (defaulted field), with a new enum.** Rungs 1 and 2 fail for a stated reason: no field reports the transport, and two destinations of one host and port are one key. No cheaper rung fits. Editing the key sentence in place is allowed because it is unreleased. **Met.**
- **P2, rung 3.** No member names the TLS object. **Met.**
- **P3, rung 5 (`extend`).** A field on `SyslogServer` would give one device setting one writer per destination, and a new capability would duplicate the concern `SyslogConfig` owns. Rung 5 is the cheapest rung that fits. The stubs and the `isinstance` change are listed as *Breaking for driver authors*. **Met.**

No item renames or retypes a released member, so no `testoperations` fallback is needed. `INDEX` lists no operation that reads `SyslogServer`.

### 4. Correct home
All three items belong in `testprotocols`. They are record fields and protocol members with no logic of their own.

### 5. Overlap with capability protocols
No other protocol states a destination's transport, VRF or TLS object, or the logging switch. `NtpConfig.get_ntp_enabled` / `set_ntp_enabled` is the sibling pattern for another client, and P3 copies its three-case text. No overlap.

### 6. Overlap with operations
No operation reads or rebuilds a syslog destination field by field. No overlap.

### 7. One consumer, and why now
- **Substitute accepted:** for capability members, the neutrality evidence across the four ratified lists. The accepted driver rules (P1, item 9) set the bar for proposing a field or function at two documenting families. P1 meets it with a transport setting by page on 24 of 28 families and a VRF by page on 11. P2 meets it by page on 5. P3 meets it by page on 7.
- **Corpus impact:** P1 and P2 are filled on all 28 implementing families, with a fixed value or a per-value refusal where a family has no form. That is at the core threshold on every archetype. The proposal's own condition, that all 28 reference drivers implement P1 and P2 before the `feat:` PR merges, is the right one. Those implementations keep the plugin driver shape and acknowledge every call: check the immediate response, raise on a rejection, require a published positive acknowledgement, and read nothing back after a write.
- **P3:** 3 of 8 routers, 2 of 11 switches, 1 of 5 appliances and 1 of 4 CPE gateways. That is below the core threshold on every archetype, so the pair is an optional member: a documented per-method unsupported case with its `GAPS.md` entry, as "The evidence bar" and driver-rules item 9 allow. The same condition applies to the 7 reference drivers that implement the pair.
- **Why now:** 0.14.0 states the key for the first time. The reason is concrete.

### 8. Every write verifiable
- `set_syslog_servers` (P1, P2): the read is `get_syslog_servers`, which returns *transport*, *vrf* and *tls_profile*. The normalisation is stated: an unprinted port reads as the family's documented default for the transport, or raises. The multi-step failure outcome is unchanged, and the "Undo" text states what a write keeps and what it loses. **Met.**
- `set_syslog_enabled` (P3): the read is `get_syslog_enabled`. The text promises the acknowledgement, names no read-back, and states the failure outcome: "as-found where the family commits atomically, otherwise the steps applied". **Met.**

### 9. Precise types
`SyslogTransport` is a `StrEnum` over a closed set. *vrf* and *tls_profile* are `str | None`, each `None` with one stated meaning. `get_syslog_enabled` returns `bool | None`, as `NtpConfig` does. There is no `Any`, `object` or empty-string sentinel, and an empty *vrf* or name is a `ValueError`. The released `SyslogServer` is still a non-frozen `@dataclass`; the item does not touch that, and C5 binds new records only. **No finding.**

### 10. Proportionality
- **Vocabulary is closed.** Syslog's transports are the RFC-defined set (RFC 5426, 6587, 5425 and 3195), so an `Enum` with no `OTHER` is proportionate. See N2 on RFC 6012.
- **What a checker now catches:** a driver that reports a transport as free text, and a caller that passes a transport outside the set. **Cost:** three keyword-only fields, a four-member enum and one member pair. There is no runtime code in `testprotocols`, and the checks are stated in docstrings (C1 and C5 of the precise-types design are respected).
- **Result:** P1, P2 and P3 are all `yes`.

### 11. Method grain
- **`set_syslog_servers`.** *Atomic*: unchanged. The shared-removal refusal and its two-write way out leave the order of the writes to the caller, so they create no window inside the call. *Orthogonal*: no other member writes a destination. No finding.
- **`set_syslog_enabled`.** *Orthogonal*: no other member of the composing archetypes writes the logging switch, the local log buffer or local files. The switch's wider reach on three operating systems is a shared value that is written and has its reach stated (driver-rules P1, item 5). No displacement occurs. No finding.
- **Orchestration:** none.

### 12. Unambiguous members
- **(a) Nothing-values.**
  - *vrf* `None` means the main table, and a family's own name for it is refused, as `StaticRoute.vrf` and `RouteEntry.vrf` do. No finding.
  - *tls_profile* `None` means "the entry names none". On the families whose identifier's role is still not established, a held identifier would also read `None`: **C3**.
  - `get_syslog_enabled` `None` means "established absent", and both members raise where absence is not established. No finding.
- **(b) Driver-filled enum.** `SyslogTransport` has no `UNKNOWN`. That is correct here: it is a key part, not a state, so an unrecognised word leaves no statable key and the read raises ("Ambiguous object", "Unrecognised word"). However, "a family with no transport setting reads the one transport it sends over" is filled by a guess on one family: **C2**.
- **(c) Defaults.** *port*'s 514 is a released convenience that states its value. It is not a hidden choice between quantities. No finding.
- **(d) Key.** The four-part key is the device's own key on the families that show the form. Families that key by less refuse the second destination per value. A removal that names less than the key is refused where it would take a kept destination. No picking.
- **(e) Forms.** BEEP is kept apart from TCP. TLS is one form whether the family expresses it as a mode word or as a policy attached to TCP. No finding.
- **(f) Omission.** No missing entry gets a meaning of its own. No finding.
- **(g) Partial reads.** The new `get_syslog_servers` sentence says every destination is reported "whatever its transport and routing instance". Open point 4 lets one appliance family leave out destinations held per segment, with only its driver's docstring saying so: **C1**.
- **(h) One device list.** A family that holds a second list per routing instance is read and written as one list with *vrf* (open point 4). No finding.

### Conditions
- **C1 (P1):** The replaced `get_syslog_servers` sentence (proposal lines 129–130) promises every destination "whatever its transport and routing instance". Open point 4 (lines 490–491) lets the family that holds the setting per segment leave the other segments' destinations out, with only the driver's docstring saying so. That read looks complete and is not.
  - *Either:* report those destinations with *vrf* set to the segment, if the family's documents treat a segment as a routing instance.
  - *Or:* add the case to the capability's docstring as an entry left out by design (driver-rules P3, third case), so the caller can see from the contract that entries may be missing and why, and drop "whatever its … routing instance" as an unconditional promise.
- **C2 (P1):** "A family with no transport setting reads the one transport it sends over" (line 115) is filled on one switch family by a value its documents do not establish. Device checks, line 510: "reads `UDP`, marked in the driver as not verified". "Nothing derived" forbids a guess. Open point 5 states the same issue for the three families on the older call.
  - State that such a family reads the transport its documents state.
  - Where they state none, the read raises naming the entry until the device check settles it, as the item already does for transport words that are not established. Or cite a source that states UDP.
  - The three families that stay on the older call follow the same rule, unless the `feat:` PR moves them to the newer call.
- **C3 (P2):** On the families whose certificate identifier's role is not established (three by page, plus one whose CA certificate may not be a name), the interim (line 513) keeps the held value and names it only in the driver's docstring. A read then reports `tls_profile=None` for an entry that names an object, which is the same `None` as "the entry names none".
  - Until the check settles the meaning, a held identifier on those families makes the read raise naming the entry, as the item does for unestablished words.
  - Or the meaning is settled, and the cells updated, before the `feat:` PR merges.

### Notes
- **N1 (P3):** The Placement text says the pair is promoted below the core threshold "because it makes a released read unambiguous". Under "Own state", `SyslogServer.enabled` already has one meaning (the destination's own state), and the contract says nothing about effect, so the released read is not ambiguous. The item stands on other grounds:
  - driver-rules P1, item 9: a function may be proposed at two documenting families, and "The evidence bar" places it as a per-method unsupported case;
  - "No side effects", item 2: a device-wide service switch is a thing of its own, with its own read and write.

  Citing those grounds, in Placement and in the "Decisions reopened" row, would make the reopening's basis exact. The row currently argues only the family count, and the count alone does not meet the bar that entry recorded.
- **N2 (P1):** Open point 6 makes a destination encrypted over UDP raise for the whole list. RFC 6012 (syslog over DTLS) is the standard form of that case. If the family whose document shows it is confirmed to send DTLS, a `DTLS` member would keep the enum closed over the standard set and let that read succeed. One documenting family is enough for a new enum value (driver-rules item 9).
- **N3 (P1):** With the raise of open point 1, every `get_syslog_servers` call on the switch family that prints no default port raises for any entry without an explicit port, UDP included. Today that read works. Consider doing the device check for that family before the `feat:` PR merges, as the proposal recommends.
- **N4 (P1, P2):** Affected names the traffic controller and the QoE client, which also compose `SyslogConfig`, but they have no neutrality row. One line saying what their host substrate writes (UDP only, or which transports) would close the gap.
- **N5 (P1):** A message format that changes what the collector receives (one router family offers a non-syslog format) may be a meaning-changing parameter rather than a neutral one. Consider saying how a driver treats it under "Read and write reach".

---

## Review response (testprotocols review team, 2026-12-25)

Not a status refresh: the delta closes the three conditions of the approve-with-conditions review on a6a63e0, but it also changes the Junos rows in a way that raises a new condition on P1 (C1). This review counts as the round-2 response.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Prior C1 and C2 are met. But the new Junos row and its device check read a default transport and port that no document states, which the item's own new rule forbids (C1) |
| P2 | accept | yes | Prior C3 is met: a held object whose role is not established makes the read raise. The new name-or-port refusal has one meaning and round-trips with the read |
| P3 | accept | yes | Placement now rests on driver-rules P1 item 9 and "No side effects" item 2. The docstring now ties the switch to the destinations `get_syslog_servers` reports, which is consistent with prior C1 |

Scope: the delta from a6a63e0 to bbcd0ec (one file, `docs/proposals/2026-12-25-syslog-transport.md`) and the three prior conditions. All three items are touched, so no row is carried.

### 0. Neutrality
The PR still adds only the one proposal file. The changed hunks add no organisation, customer, site, host, person or ticket identifier. The new paragraphs in Neutrality evidence (*TLS on IOS XE*, *Formats that are not syslog*, *Encryption over UDP*, *No transport stated*) carry the vendor names. The Round 2 response, Open points and Device checks stay family-anonymous.

One exception: the *Affected* field of P1 (`pr-head/docs/proposals/2026-12-25-syslog-transport.md:184-185`) names "Linux" and "rsyslog". That field is outside Neutrality evidence. The own-state round treated the same slip as a note, so this review does the same (N1). **Met**, with N1.

### 1. Recorded decisions
- **P1.** The "Decisions reopened" row for driver-rules P3 now says the left-out case stays in the contract's docstring for a family whose network parts are not established as routing instances (`:145-148`, `:511`). That matches the prior C1 fix and is named. **In line.**
- **P3.** The row now argues from driver-rules P1 item 9, "The evidence bar" and "No side effects" item 2, not only from the family count. **In line.**

### 2. Vendor and tool neutrality
These are the same four ratified lists as before.

The delta moves evidence from driver to page on four families:
- the IOS XE TLS form, cited from the Catalyst SD-WAN command reference for the same operating system;
- Catalyst SD-WAN's TLS switch and profile;
- the meaning of the VeloCloud segment.

It narrows the writes in three places:
- the MS225 and MS355 write UDP only;
- Catalyst SD-WAN and Omada SG3452P write no destination until their transport is established.

It adds a row for the host substrate, as N4 asked; see N1 on where that row sits.

The recounts agree with the table:
- a transport setting by page: 25 of 28;
- TLS by page: 22;
- a P2 name writable by page: 8.

### 3. Placement ladder walked
- **P1 and P2.** Unchanged: rung 3. **Met.**
- **P3.** Unchanged: rung 5 `extend`. The Placement now names the grounds it stands on. **Met.**
- **No escalation.** The delta adds no member, signature or placement. The new per-value refusal in the P2 docstring (`:319`) is a refusal case, not a design change.

### 7. One consumer, and why now
**Corpus impact (P1).** It is now 26 of 28 fill *transport* and *vrf*. On Catalyst SD-WAN and Omada SG3452P, a held destination makes the read raise until the before-merge checks settle the transport.

Per archetype, the families that fill are:
- routers: 8 of 8;
- switches: 10 of 11;
- appliances: 4 of 5;
- CPE gateways: 4 of 4.

That is still a majority of each ratified list.

The "Before the merge" commitment (`:501-504`) is the right companion to the round-1 condition that all 28 reference drivers implement P1 and P2. So is the move of the three Meraki drivers to the newer call. That condition stands unchanged: plugin driver shape, every call acknowledged, no read-back after a write.

If C1 is met by making the read raise, three more families raise on any entry with no explicit transport (2 switches, 1 router). That would still leave 8 of 11 switches. This is why C1 asks for that check to join the before-merge list.

### 8. Every write verifiable
- **`set_syslog_servers`.** The new refusal (a profile with a port other than the documented default, on a family whose TLS form takes one or the other) is stated per value in the docstring and the errors table. The normalisation on the read is stated: a held line with a profile and no port reads 6514. The write and the read round-trip. **Met.**
- **`set_syslog_enabled`.** Unchanged. **Met.**

### 9. Precise types
The delta adds no type. **No finding.**

### 10. Proportionality
- **Enum.** No member is added. The delta keeps DTLS out until a document shows it, which is proportionate.
- **Runtime code.** None.
- **Result:** all three items are `yes`.

### 11. Method grain
- **`get_syslog_enabled`.** Its docstring now names "the one switch above all the destinations `get_syslog_servers` reports" (`:386-387`). This adds no concern and moves no writer. No finding.
- **Format sentence (P1 item 7).** It adds driver docstring text, not a member. No finding.

### 12. Unambiguous members
- **(a) Nothing-values.** *tls_profile* `None` now has one meaning. Where an entry names an object whose role is not established, the read raises (`:307-308`, `:321-323`, error row `:332`). No finding.
- **(b) Driver-filled enum.** P1 item 4 and the *transport* docstring now say:
  - an entry that prints no transport reads what the family's documents state;
  - where they state none, the read raises (`:83-85`, `:121-124`).

  The Junos row (`:200`) and its device check (`:594`) fill both the transport and the port from the driver ("driver: UDP by default", "driver: 514", "as the driver cites them"). The document's own line says "A driver is a claim, not evidence". The Junos CLI pages I could reach state neither default: "Directing System Log Messages to a Remote Destination", and the `syslog (System)` statement page, whose syntax section is empty. **C1**.
- **(c) Defaults.** The new refusal at `:319` is the result of the released 514 default meeting a family whose TLS form takes a name or a port. It is a refusal, not a silent choice. No finding.
- **(g) Partial reads.** The case is now in the contract (`:139-143`), with the matching write rule (`:145-148`). The unconditional promise is gone. No finding.
- **(d), (e), (f), (h).** The delta does not change them.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-25-syslog-transport.md:139-143` (left-out case in the `get_syslog_servers` docstring, "whatever its … routing instance" dropped); `:145-148` (left as held on write); `:86-89`; `:209` (segment evidence); Device checks `:590` |
| C2 | met | `:83-85` and `:121-124` (documents state the transport, otherwise raise); Omada row `:214`; `:501` (the older-call families move to the newer call); Device checks `:589` |
| C3 | met | `:307-308` and `:321-323` (held object whose role is not established makes the read raise); errors row `:332`; *Corpus impact* `:362-366`; Device checks `:596` |

### Conditions
- **C1 (P1):** The Junos, EX2300 and EX4400 row (`:200`) and the device check at `:594` read an unprinted transport as UDP and an unprinted port as 514 "as the driver cites them". The item's own rule says otherwise:
  - P1 item 4 and the *transport* docstring (`:83-85`, `:121-124`): an entry that prints no transport reads what the family's *documents* state; otherwise the read raises.
  - The *port* paragraph (`:116-119`) applies the same rule to the port.

  Round 1 had the port at "n.e.". Moving it to a driver figure is the guess that prior C2 and "Nothing derived" exclude. Do one of these:
  - Cite the Junos document that states the default transport and the default port (the `transport` and `port` statement pages under `system syslog host` would do), and mark both cells "page".
  - Or apply the rule: an entry that prints no transport or no port makes the read raise on those three families until the check settles it, and change the interim at `:594` to say so. That makes the common case unreadable on three families, so move that check into the "Before the merge" set (`:501-504`), like the other three.

### Notes
- **N1 (P1):** *Affected* (`:184-185`) names "Linux" and "rsyslog" outside Neutrality evidence. Say "host-substrate implementations" there, and move the sentence on what the host implementation writes into the Neutrality evidence block, as the own-state proposal did for its host-substrate twin.
- **N2 (P1):** Item 7 and the *Formats that are not syslog* paragraph (`:243-244`) show that one router and CPE family's default format for a new destination is not syslog. `set_syslog_servers` already has the driver state "the one it sends" where a family's form requires a value (`:151-152`). Consider letting such a family send its `syslog` format for a new destination and say so in the docstring. Then "a new destination" means a syslog destination on every family.
- **N3 (P1):** The Arista 720D and 720XP row reads its default port "as the driver cites them" (`:206`, Device checks `:593`). That text is on unchanged lines and was accepted in round 1, so it is not raised here. If C1 is met by citing documents, the same citation for that row would make the table consistent.
- **N4 (P2):** In the quoted P2 docstring, the line at `:321` runs past the wrap width of its neighbours. This is cosmetic.

---

## Review response (testprotocols review team, 2026-12-25)

This is a full review of the head. The document already holds the round-1 and round-2 responses, and a contributor section "Status refresh after round 2" that answers round-2 C1 and notes N1 to N4. This review checks those answers. It also reads every item again against the question set.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Round-2 C1 is met: both Junos defaults are cited from the vendor's statement pages, and an unprinted TLS port raises. The only condition is the carried reference-driver companion condition (C1) |
| P2 | accept with conditions | yes | Unchanged since round 2, apart from the Junos count. One meaning for the name. Carried companion condition (C1) |
| P3 | accept with conditions | yes | Mirrors `NtpConfig`'s three-case pair, placed as a per-method unsupported case on 7 of 28. Carried companion condition (C1) |

### 0. Neutrality
The PR adds one file, `docs/proposals/2026-12-25-syslog-transport.md`, as `KIND=proposal` expects. In the contributor's text, every product, operating-system and tool name sits inside a Neutrality evidence block:
- the P1 table and its paragraphs (`pr-head/docs/proposals/2026-12-25-syslog-transport.md:194-299`);
- the P2 table and its follow-up lines (`:361-382`);
- the P3 table and its paragraphs (`:450-466`).

Round-2 N1 is taken:
- *Affected* now says "host-substrate implementations" (`:186`);
- the sentence on Linux and rsyslog has moved into the evidence (`:245-247`).

The Summary, Open points, Device checks and both response sections are family-anonymous. Vendor names after `:662` are in the review team's own responses, as in merged proposals. The only address is `192.0.2.1` (RFC 5737), and the use case is maintainer-originated. **Met.**

### 1. Recorded decisions
- **P1.** P1 reopens the *host* and *port* key, recorded on 2026-12-08 in the 2026-12-09 deltas of the L2 switch and SD-WAN appliance designs. That key is still unreleased. P1 also narrows driver-rules P3, third case, for `SyslogConfig` only. Both are named in "Decisions reopened" (`:527-528`) with new evidence: one host held over two transports on a device, and one family that keys by protocol. **In line.**
- **P2.** P2 reopens nothing.
- **P3.** P3 reopens the 2026-12-20 `GAPS.md` bullet and the "Out of scope" of the own-state proposal. It names both, on the grounds of driver-rules P1 item 9 and "No side effects" item 2 (`:529`, `:439-444`). **In line.**

### 2. Vendor and tool neutrality
No list specific to syslog is recorded. The list used is the union of the four ratified archetype lists that compose `SyslogConfig`: 32 families, of which 28 implement and 4 refuse whole. That is the right list, not a borrowed one.

The reference corpus (commit 82152e3) reaches `SyslogConfig` on the same four archetypes, with the same implementing counts: 8 routers, 11 switches, 5 appliances and 4 CPE gateways.

The recounts agree with the text:
- a transport setting by page on 25 of 28;
- TCP by page on 19, plus 2 by driver;
- TLS by page on 22;
- a VRF by page on 11, plus 3 by driver;
- a writable *vrf* on 6 of 8 routers and 5 of 11 switches;
- a P2 name by page on 11, now with the three Junos-family rows;
- the P3 switch on 7.

**Factual crux (round-2 C1).**
- The Junos CLI reference page "port (Syslog)" prints "Default: 514". I checked it on the vendor's documentation site, which now redirects to `networkingdocs.hpe.com`.
- I could not reach the `transport (System Syslog)` page from here. The vendor's site has moved, and the pages render client-side. The proposal quotes that page verbatim ("Transport protocol is UDP by default.", `:235-236`) and names both pages in its *Documents* (`:232-233`). I accept the citation as given.
- The proposal does not carry the 514 over to TLS (`:237-239`). It makes a TLS entry with no port raise and lists a check for it (`:604`). That is the conservative reading, and it follows the item's own rule. See N1.

### 3. Placement ladder walked
- **P1 and P2, rung 3 (defaulted field), plus the new `SyslogTransport` enum.** Rungs 1 and 2 fail for a stated reason: no field reports transport, VRF or TLS object, and two destinations of one host and port share one key. The key sentence is unreleased and is edited in place. **Met.**
- **P3, rung 5 (`extend`).** A field on `SyslogServer` would give one device setting one writer per destination. `SyslogConfig` owns the concern, so a new capability would duplicate it. The stubs and the `isinstance` change are listed as *Breaking for driver authors* (`:504-509`). **Met.**

No released member is renamed or retyped, so no `testoperations` fallback is needed. `INDEX` lists no operation that touches `SyslogServer` or `SyslogConfig`.

### 4. Correct home
All three items belong in `testprotocols`: record fields and protocol members, with no logic of their own.

### 5. Overlap with capability protocols
No other protocol states a destination's transport, VRF or TLS object, or a syslog switch. `NtpConfig.get_ntp_enabled` / `set_ntp_enabled` is the sibling pattern, and the P3 docstrings repeat its three-case text. No overlap.

### 6. Overlap with operations
No operation reads or rebuilds a syslog destination. No overlap.

### 7. One consumer, and why now
- **Substitute accepted:** neutrality evidence across the four ratified lists. The bar is driver-rules P1 item 9, two documenting families for a field or a function. Each item meets it by page.
- **Corpus impact, P1 and P2.** P1 and P2 are filled or refused per value on all 28 implementing families:
  - 8 of 8 routers, 10 of 11 switches, 4 of 5 appliances and 4 of 4 CPE gateways fill *transport* and *vrf*;
  - on the other two families, a held destination raises until the four before-merge checks settle them (`:517-521`, `:605`, `:608`, `:612`, `:614`).

  That is at the core threshold on every archetype.
- **Corpus impact, P3.** 3 of 8 routers, 2 of 11 switches, 1 of 5 appliances and 1 of 4 CPE gateways. That is below the core threshold, so P3 is an optional member, a documented per-method unsupported case with its `GAPS.md` entry.
- **Companion condition.** "Release and migration" (`:517`) commits the 28 reference drivers to P1 and P2, and the 7 to P3, before the `feat:` PR merges. The shape those implementations must keep has so far appeared only in the prose of the earlier reviews. It is recorded here as C1, so that it binds the `feat:` PR.
- **Why now:** 0.14.0 states the key for the first time. The reason is concrete.

### 8. Every write verifiable
- **`set_syslog_servers` (P1, P2).** The paired read `get_syslog_servers` returns *transport*, *vrf* and *tls_profile*. Normalisations are stated:
  - an unprinted port reads the documented default for its transport, or raises;
  - on IOS XE, a TLS line with a profile reads 6514;
  - a new destination is sent in a syslog format, which the driver's docstring states.

  The multi-step failure outcome is unchanged. The shared-removal refusal names both destinations. **Met.**
- **`set_syslog_enabled` (P3).** The paired read is `get_syslog_enabled`. The member promises the acknowledgement, asks for no read-back, and states the failure outcome. **Met.**

### 9. Precise types
- `SyslogTransport` is a `StrEnum` over a closed set.
- *vrf* and *tls_profile* are `str | None`, each `None` with one stated meaning; an empty value is a `ValueError`.
- `get_syslog_enabled` returns `bool | None`, as `NtpConfig` does.

There is no `Any` and no `object`. **No finding.**

### 10. Proportionality
The vocabulary is closed: syslog's RFC transports (RFC 5426, 6587, 5425 and 3195). An enum with no `OTHER` is proportionate, and keeping DTLS out until a document shows it is consistent with that.

- **What a type checker now catches:** a transport reported as free text, and a caller passing a transport outside the set.
- **Cost:** three keyword-only fields, a four-member enum and one member pair.

There is no runtime code in `testprotocols`; C1 and C5 of the precise-types design hold. All three items: **yes**.

### 11. Method grain
- **`set_syslog_servers`.**
  - *Atomic*: unchanged.
  - *Orthogonal*: no other member writes a destination.
- **`set_syslog_enabled`.** *Orthogonal*: no member in `PUBLIC_MAIN` writes a logging switch, a local log buffer or local files. The reach of the switch on three operating systems is written, and that reach is stated (driver-rules P1 item 5).
- **Orchestration:** none.

No finding.

### 12. Unambiguous members
- **(a) Nothing-values.**
  - *vrf* `None` means the main table, and the family's own name for it is refused.
  - *tls_profile* `None` means the entry names none; an object whose role is not established raises.
  - `get_syslog_enabled` `None` means the absence is established.

  No finding.
- **(b) Driver-filled enum.** `SyslogTransport` is a key part, so it correctly has no `UNKNOWN`. An unrecognised or undocumented transport raises.
  - The status refresh brings the Junos rows into line with the rule. Transport and the UDP and TCP port are now read from the documents, and a TLS entry with no port raises (`:235-239`).
  - The Arista rows now raise on an unprinted transport or port, and that check is before the merge (`:241-243`, `:612`).

  No finding.
- **(c) Defaults.** The *port* default of 514 is a released convenience that states its value. No finding.
- **(d) Key.** The four-part key is complete. Families that key by less refuse the second destination per value. A removal that names less than the key is refused where it would take a kept destination. No finding.
- **(e) Forms.** BEEP is kept apart from TCP. TLS is one form, whether a family writes it as a mode word or as a policy attached to TCP. No finding.
- **(f) Omission.** No missing entry gets a meaning of its own. No finding.
- **(g) Partial reads.** The per-segment case is stated in the contract docstring (`:140-144`). No finding.
- **(h) One device list.** A second list per routing instance is read and written as one list with *vrf* (open point 4). No finding.

### Conditions
- **C1 (P1, P2, P3):** This is the companion condition of question 7, recorded so that it binds the `feat:` PR; the document already commits to the first part (`:517-521`).
  - Every reference driver of the 28 implementing families implements P1 and P2 before the `feat:` PR merges. So do the 7 that hold syslog's own switch for P3, while the rest add the `NotSupportedError` stubs.
  - The four checks marked "Before the merge" are made, by a document or on a device.
  - The implementations keep the plugin driver shape and acknowledge every call: they check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read no state back after a write.

### Notes
- **N1 (P1):** The `port (Syslog)` page prints "Default: 514" without qualifying it by transport. Raising on a Junos TLS entry with no port is the safe reading, but it makes a whole `get_syslog_servers` call fail on three families wherever such an entry is held. Consider moving that device check (`:604`, the three Junos-family rows) into the "Before the merge" set if TLS without an explicit port turns out to be in common use.
- **N2 (P1):** The Arista rows are unclear on whether a *vrf* is written. *Corpus impact* says a *vrf* is written by page on 5 of 11 switches and refused elsewhere (`:300-301`), which leaves the two Arista families refusing. The device check at `:613` says the VRF command is used "as the driver cites them" until the check. The "Written" cell (`:207`) names no VRF. Say which applies, so the `feat:` code review has one reading.
- **N3 (P2):** In the P2 table, the VRP cell "the SSL policy, required for TCP" (`:366`) reads as if plain TCP needed the policy. "Required for TLS (its TCP form with an SSL policy)" would match the P1 row at `:200`.
- **N4:** The header still says Round 2, and the contributor's section calls the last push a status refresh. The runner sent this as a full review. It raises no new design finding, so the push is consistent with a refresh. Whether it counts as a round is the maintainer's call (CONTRIBUTING.md, "A PR's life", step 4).

---

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on b5fe686; not a round.

The delta changes one file, `docs/proposals/2026-12-25-syslog-transport.md`. It does five things:
- folds in notes N1 to N3 of the b5fe686 review;
- appends that review;
- marks the open points accepted;
- adds an **Outcome**;
- sets the Status to `accepted`.

It adds no member, field, signature or placement. The two behaviour changes narrow what a driver does until a check is made: a *vrf* on two switch families is refused per value, and one existing device check now comes before the `feat:` PR merges. No item escalates. The one new condition (C2) concerns the wording of the Outcome and the Status that this delta adds, not the design.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Delta checked: the Arista *vrf* is now refused per value until a page or a device shows the form (`:243-244`, `:617-618`). The Junos TLS-port check is now a before-the-merge check, so five checks come before the merge (`:520`, `:607-608`). Companion condition still deferred (C1); the Outcome word goes past the review decision (C2) |
| P2 | accept with conditions | yes | Delta checked: the VRP cell now reads "required for TLS" (`:367`), matching the P1 row at `:200`. C1 deferred; C2 as P1 |
| P3 | accept with conditions | yes | The design is unchanged and carried from b5fe686. Only the Outcome row is new (`:677`). C1 deferred; C2 as P1 |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | It binds the `feat:` PR, and the document says so. "Release and migration", *Reference drivers*, commits the 28 drivers to P1 and P2 and the 7 to P3, with five before-the-merge checks (`pr-head/docs/proposals/2026-12-25-syslog-transport.md:518-522`). The five rows are marked at `:608`, `:609`, `:612`, `:616` and `:619`. The Outcome binds each item to "the shape the latest review's C1 names" (`:675-677`) |

### 0. Neutrality
The changed lines name a vendor only in the P1 Neutrality evidence (*Arista*, `:241-244`) and in the appended review response. The new Device checks rows (`:607-608`, `:617-618`), the open-points line (`:569`) and the Outcome (`:667-679`) name no family. **Met.**

### 1. Recorded decisions
The delta reopens nothing. "Decisions reopened" (`:524-530`) is unchanged. Carried from b5fe686.

### 2. Vendor and tool neutrality
The counts did not change.
- *Corpus impact* already counted a writable *vrf* on 5 of 11 switches, with the two Arista families refusing (`:301-302`). The P1 text (`:243-244`) and the Device checks row (`:618`) now say the same.
- There are five before-the-merge rows, and "Five checks" at `:520` matches them.
- The router family that documents a default port for UDP only stays an ordinary check (`:607`), in line with open point 1 (`:571-578`).

### 3–6. Placement, home, overlaps
The delta does not touch these. Carried from b5fe686: rung 3 for P1 and P2, rung 5 `extend` for P3, `testprotocols`, no overlap.

### 7. One consumer, and why now
The substitute (neutrality evidence across the four ratified lists) is unchanged. The corpus counts for P1 and P2 are unchanged: the Arista *vrf* was already counted as a refusal. The new fifth before-the-merge check makes the companion condition stricter, not looser. C1 is repeated below with the new count.

### 8. Every write verifiable
- **`set_syslog_servers`.** On the two Arista families it now refuses a *vrf* per value. A refusal raises and sends nothing, so it needs no new paired read.
- **`set_syslog_enabled`.** Not touched.

No finding.

### 9. Precise types
The delta adds no type. **No finding.**

### 10. Proportionality
There is no typing or contract change in the delta. **yes** for all three items, carried.

### 11. Method grain
The delta adds no member and changes no member's transition. No finding.

### 12. Unambiguous members
- **(d) Key** and **(e) Forms.** No change.
- **(f) Omission** and **(g) Partial reads.** The new Arista row speaks of the write only (`:618`). See N1.

No other finding on the changed lines.

### Conditions
- **C1 [was C1] (P1, P2, P3):** This is the companion condition. It binds the `feat:` PR and stays deferred until then.
  - Every reference driver of the 28 implementing families implements P1 and P2 before the `feat:` PR merges. So do the 7 that hold syslog's own switch for P3, while the rest add the `NotSupportedError` stubs.
  - The **five** checks marked "Before the merge" (`:608`, `:609`, `:612`, `:616`, `:619`) are made, by a document or on a device.
  - The implementations keep the plugin driver shape and acknowledge every call: they check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read no state back after a write.
- **C2 (P1, P2, P3):** The Outcome records each item as `accepted` (`:675-677`), and the header Status is `accepted` (`:8`). The b5fe686 review decided `accept with conditions` for every item, with C1 binding the `feat:` PR. The Outcome's own first sentence says so (`:669-670`).
  - `docs/proposals/README.md` keeps `accepted with conditions` as its own Status (`:40`). The merged `2026-12-17-static-route-base-fields.md` uses it for the same kind of reference-driver condition.
  - As written, the header and the decision column upgrade the items past their review decision. A reader of either would take it that nothing binds the `feat:` PR.
  - Fix: write `accepted with conditions` in the Status and in the three Decision cells. The *Binds the `feat:` PR* column can stay as it is.

### Notes
- **N1 (P1):** The new Arista row (`:618`) and the sentence at `:243-244` say what the driver does with a *vrf* on a write. They do not say what the read does with an entry the device holds under its separate VRF command. That entry could be reported with *vrf* (from the driver's citation), or it could make the read raise. Open point 4 (`:587-589`) rules out leaving it out. Also say that a list write which would have to keep or remove such an entry is refused per value: the write cannot express it, and leaving it out of the request has no meaning of its own (question 12, *Omission*). One sentence in the row gives the `feat:` code review a single reading.
- **N2 (P1, P2, P3):** The Outcome cites "the latest review's C1" (`:675-677`). Every review response in the document is dated 2026-12-25, and this refresh appends another. This review keeps the condition as C1, so the reference still holds. Naming the review by its commit (b5fe686, or this one) would make the reference stable.

---

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on 9a0b4ae; not a round.

The delta changes one file, `docs/proposals/2026-12-25-syslog-transport.md`, in 14 lines. It does three things:
- it sets the header Status and the three Outcome decisions to `accepted with conditions` (prior C2);
- it names the review that C1 comes from by its commit, b5fe686 (`:670`);
- it rewrites the Arista VRF row of the Device checks (`:618`) to cover the read as well as the write.

It adds no member, field, signature or placement, and it reopens no decision. No item escalates. The one new condition (C2) asks for the fold-back's own record: appending the 9a0b4ae review, as the README requires. It raises nothing about the design, so this push still counts as a refresh.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Prior C2 met: the Status is `:8` and the Outcome row is `:675`. The new Arista row (`:618`) gives the read and the write one reading each and adds no design. C1 deferred; the 9a0b4ae review is not appended (C2) |
| P2 | accept with conditions | yes | Prior C2 met (`:676`); the item text is unchanged and carried from 9a0b4ae. C1 deferred; C2 as P1 |
| P3 | accept with conditions | yes | Prior C2 met (`:677`); the design is unchanged and carried from 9a0b4ae. C1 deferred; C2 as P1 |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | It binds the `feat:` PR, and the document says so. *Reference drivers* commits the 28 families to P1 and P2 and the 7 to P3, with five checks before the merge (`pr-head/docs/proposals/2026-12-25-syslog-transport.md:518-522`). Those five are the rows at `:608`, `:609`, `:612`, `:616` and `:619`. The Outcome now ties each item to "C1 of the review of b5fe686" (`:669-671`, `:675-677`) |
| C2 | met | The header Status reads `accepted with conditions` (`:8`), and so do the three Decision cells (`:675-677`). The Outcome's first sentence agrees with them (`:670-671`). This is a Status in `public-main/docs/proposals/README.md:40` |

### 0. Neutrality
The changed lines name no vendor, organisation, site, address or person. The new row (`:618`) says "those two families", and the Outcome names the review by its commit. **Met.**

### 1. Recorded decisions
The delta reopens nothing, and "Decisions reopened" (`:524-530`) is unchanged. Carried from 9a0b4ae.

### 2. Vendor and tool neutrality
The counts are unchanged.
- *Corpus impact* still counts a writable *vrf* on 5 of 11 switches (`:301-302`), so the two Arista families refuse a write. The new row agrees: a write that would add, change or remove an entry there is refused (`:618`).
- On the read, the row reports a held entry with its *vrf* from the command the driver cites. That matches the transport row just above it ("as the driver cites it", `:617`) and open point 4 (`:587-588`), which reads and writes these entries rather than leaving them out.

### 3–6. Placement, home, overlaps
The delta does not touch these. Carried from 9a0b4ae: rung 3 for P1 and P2, rung 5 `extend` for P3, home `testprotocols`, no overlap.

### 7. One consumer, and why now
The substitute (neutrality evidence across the four ratified lists) is unchanged, as are the corpus counts. C1 is repeated below as it stands.

### 8. Every write verifiable
- **`set_syslog_servers`.** On the two Arista families, a write that adds, changes or removes an entry held under the separate VRF command is refused per value and names the entry (`:618`). A refusal sends nothing, so it needs no paired read. The entry stays visible through `get_syslog_servers` with its *vrf*.
- **`set_syslog_enabled`.** Not touched.

No finding.

### 9. Precise types
The delta adds no type. **No finding.**

### 10. Proportionality
The delta makes no typing or contract change. **yes** for all three items, carried.

### 11. Method grain
The delta adds no member and changes no member's transition. **No finding.**

### 12. Unambiguous members
Checked on the new row (`:618`):
- **(f) Omission.** A list write that leaves out a held Arista VRF entry would remove it, so it is refused per value. An entry listed unchanged needs no VRF command and is kept. A missing entry has no meaning of its own. No finding.
- **(g) Partial reads.** A held entry is now reported with its *vrf* instead of being left out, so the list does not look complete when it is not. No finding.
- **(d) Key** and **(e) Forms.** No change.

### Conditions
- **C1 [was C1] (P1, P2, P3):** This is the companion condition. It binds the `feat:` PR and stays deferred until then.
  - Every reference driver of the 28 implementing families implements P1 and P2 before the `feat:` PR merges. So do the 7 that hold syslog's own switch for P3, and the rest add the `NotSupportedError` stubs.
  - The five checks marked "Before the merge" (`:608`, `:609`, `:612`, `:616`, `:619`) are made, by a document or on a device.
  - The implementations keep the plugin driver shape and acknowledge every call. They check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read no state back after a write.
- **C2 (P1, P2, P3):** The review of 9a0b4ae is not in the document. The last appended response is the b5fe686 review (`:890-1024`). The README requires each review block to be appended verbatim, after a `---` rule, in the next push, because "The document, not the PR conversation, is the record" (`public-main/docs/proposals/README.md:479-482`).
  - The 9a0b4ae review raised C2, which changed the header Status (`:8`) and the Outcome decisions (`:675-677`). Without it, the document does not show why its Status changed.
  - Fix: append the 9a0b4ae review block verbatim after a `---` rule, then this one, in the next push. No other text needs to change.

### Notes
- **N1 (P1, P2):** The Outcome's P1 and P2 cells still cite "the latest review's notes N1 … N2" and "N3" (`:675-676`). Those are the notes of b5fe686. Once the 9a0b4ae review is appended, it becomes the latest review, and its N1 and N2 say different things. The parentheses keep the meaning clear, but "the b5fe686 review's notes" would match how `:670` already names C1.
- **N2 (P1):** The P1 sentence on Arista (`:243-244`) still speaks only of refusing a *vrf*. One clause, "a held entry is read with its *vrf*", would match it to the Device checks row (`:618`).

---

## Design delta (2026-12-27)

What the vendor pages settle of the five checks marked "Before the merge" ("Release and migration", "Device
checks"), what the implementation states beyond the accepted text, and one decision of the maintainer that changes
the text of the contract, the first line below. Where this section and the text or a table above differ, this
section is the later reading. The pages, with their quotes, are in the Neutrality evidence of P1, P2 and P3, each
marked "Added 2026-12-27"; this section names the families as "Device checks" does.

- **P1, a transport nobody states: `SyslogTransport.UNSTATED`, the maintainer's decision of 2026-12-27.** It
  replaces P1, item 4, for a transport that neither the device nor its documents state, and with it the interim of
  the three checks "Before the merge" on a transport: the switch family with no transport setting, the switch
  family that prints neither port nor transport (for the transport; its port is in its own line below), and the
  appliance family with TLS off. The reason: a read hides nothing the device holds, a documented form is sent and
  the device decides, and a refusal needs a documented reason.
  - On a read, a held destination whose transport no output and no cited page states reads `UNSTATED`. The read no
    longer raises for it. A word the driver does not recognise still makes it raise, so the enum has no `UNKNOWN`.
  - On a write, `UNSTATED` asks for the destination without choosing a transport. It is taken, and sent, only where
    the setting, or the form of it the destination takes, names no transport and no document states one. There a
    transport the form cannot name is refused per value, the message naming `UNSTATED`, since it could not read
    back. Elsewhere a new destination with it is refused per value, and a held one that reads so is kept.
  - Added after the review of the implementation (2026-12-27): a field that names the transport and that the
    documents let a destination leave out is such a form too. So the three families below that can hold a
    destination without it (the switch family that prints neither port nor transport, the appliance family whose
    server field lists no words, and the appliance family that holds its destinations per segment) take a new one
    with `UNSTATED` and send it without the field. Otherwise a held destination could be removed and not written
    back ("Undo").
  - Added after the first review of the `feat:` PR (2026-12-28): on those three families the device may fill a
    transport in. No page says whether it does. If it does, the read reports that transport, which is another key,
    and the next write of the same list replaces the destination. The docstring of `SyslogServer` says so, each of
    the three drivers states what is known of its family, and "Device checks" has a row for the three.
  - It is part of the key, as every transport is. A *tls_profile* with it is a caller error.
  - The port is as accepted: the printed port, or the default the documents give an entry that names no transport,
    and where there is neither the read raises.
  - It is an exception to rule 2 of "The cannot-tell member" (`docs/architecture/precise-types-design.md`), as
    `DiscardNotice` is.
  - The checks themselves stay listed: a page or a device that shows the transport ends `UNSTATED` on that family.
- **P1, the default transport and port on the two switch families cited from the driver only: settled for UDP and
  TCP.** The vendor's manual gives port 514 for a destination that states none, and shows a destination entered
  with neither port nor transport that the device prints with port 514 over UDP. So an entry that prints no
  transport reads `UDP`, and one over UDP or TCP that prints no port reads 514. The page's sentence on the port
  names no transport and no page shows a TLS line without a port, so a TLS entry that prints none makes the read
  raise, as on the three families of one operating system that document 514 without naming a transport. The driver
  cites another release of the manual than the one read; the page is of the same operating system, so the device
  check stays listed.
- **P1, the transports and the VRF form on the same two families.** They hold TLS too, by a page of the same
  manual. The evidence row that reads "UDP, TCP" is UDP, TCP and TLS. The VRF command is on a page as well, with
  the counterpart that removes a destination, so the per-value refusal of a write with a *vrf* ends, as its row
  under "Device checks" provides. Writing a *vrf* is then possible by page on 7 of 11 switches. The two negated
  forms, with and without a VRF, name less than the key; the form that removes by port and transport names all of
  it. A server group holds destinations of its own, with a VRF and a port, outside the ordinary list. The driver
  reports these or raises naming the group; it does not leave them out.
- **P2, *tls_profile* on the same two families.** The TLS object is the TLS profile the line names. By the manual
  the profile holds the device's own certificate and key and the certificate authority that verifies the server.
  The manual says that logging over TLS requires a profile, and the syntax of the command does not show the
  parameter. The name is therefore required for TLS: a write of `TLS` without one is refused per value, for a new
  destination and for one held with a name. A held TLS line that names none reads `None`, and such a destination is
  kept: written back as it was read, nothing is sent for it, so `set(get())` holds ("Undo"). The docstring of
  `SyslogServer` says so for every family (added 2026-12-28). 14 families can write a name by page once the
  appliance family whose documents print TLS on or off only, below, is counted.
- **P3, two more families hold the switch.** The same manual documents it: a command that enables the system
  logging, the negated form that disables it, and an output that prints the state. The driver takes the state from
  that output, not from a missing line. So 9 of 28 families implement the pair, 4 of 11 switches among them. That
  is still below the core threshold on every archetype, so the placement stands: a documented per-method
  unsupported case (`GAPS.md`, 2026-12-27).
- **P1, P2, the appliance family whose documents print TLS on or off only: TLS on by inference, TLS off open.** Its
  guide prints the fields of the server: the VPN, the TLS switch and the TLS profile, which is for server or mutual
  authentication; no transport and no port. The command reference of the same product gives 6514 for TLS where no
  port is given, and another page of the vendor shows port 6514 for a line with a profile and no port. An entry
  with TLS on therefore reads `TLS`, port 6514, with the profile in *tls_profile*, and is written so; another port
  is refused per value, since the family has no port field. That the product renders a TLS server without a port,
  so that the default 6514 applies, is an inference: the guide has no port field, and no page shows the rendered
  line. The driver marks it so, and the device check stays listed. The VPN is the *vrf*: another guide of the
  product says that the system maps its VPNs to VRFs. That VPN 0 is the main table, `None`, is an inference from
  the product's transport VPN, which the driver has to mark as one. With TLS off, the logging guide says only that
  devices send over TCP and UDP. A device line without a transport is UDP by the same operating system's reference,
  but no page shows which line the product renders. Such an entry reads `UNSTATED`, and is written so (the first
  line of this section). Its port is 514: of a line with neither transport nor port, the same reference says that
  port 514 is used, and in the same sentence that this is the default of UDP. The product's own command reference
  gives the port by transport, 601 over TCP and 514 over UDP, so 514 holds only if the messages go over UDP. That
  the product renders a line with neither is an inference; the driver marks it, naming 601 as the port over TCP,
  and the device check stays listed. A port has no value for "not stated", so without this inference the read would
  raise. Another port with TLS off is refused per value. The device command of syslog's own switch is named in the
  command reference too; the guide of the plane the driver uses has no field for it, so the family is not counted
  under P3 and both members raise.
- **P1, the VRF on the operating system that a router and a CPE gateway family share: settled.** Its manual
  documents the field, with its default, which is the main table, `None`. The evidence cell "n.e." is "page". A
  *vrf* is then written by page on 7 of 8 routers and 1 of 4 CPE gateways.
- **P1, the switch family with no transport setting: the transport stays open, and reads `UNSTATED`.** Two pages
  were read again. One gives port 514 and UDP for standalone devices, and says that a syslog server does not apply
  to a controller-managed one; the other applies to other models than this one. Neither speaks of the controller's
  own setting, which is what the driver writes. A held server is read with `UNSTATED` and the port the setting
  prints, and one is written so; a held server that prints no port still makes the read raise. Every other
  transport is refused per value. Another server takes the held one's place, but no page shows a form that removes
  the server: the empty list over a held one is refused per value, so a first server written cannot be removed
  again through the contract. The driver states this deviation from "Undo" with its reason: the site's one server
  could not be written otherwise, and `enabled=False` stops the log.
- **P1, the switch family that prints neither port nor transport: the default port settled by transport, the
  transport open.** The vendor's guide prints a default port per transport: 514 over UDP, 1470 over TCP, 6514 over
  TLS. The driver cites another release than the guide's; the operating system is the same, so the device check
  stays listed. An entry that prints a transport and no port reads that default. No page states a default transport
  (the guide shows the command with an address alone and names none): an entry that prints a port and no transport
  reads `UNSTATED`, and a new one is sent without the transport, which the page of the call that creates it does
  not require. One that prints neither makes the read raise.
- **P1, two more appliance families, the one whose server field lists no words and the one that holds its
  destinations per segment: `UNSTATED` read and written too.** The first one's schema requires a server's name
  alone, the second one's marks no field of a destination as required, and neither prints a default for the
  transport. An entry that prints a port and no transport reads `UNSTATED`. On the first an entry that also names a
  syslog profile makes the read raise, since the profile holds a transport of its own. A new destination with
  `UNSTATED` is sent without the transport on both; whether the product keeps it so is a device check.
- **P1, the three families of one operating system that document 514 without naming a transport, TLS without a
  port: open.** The page of the port prints the default 514 and names no transport; no page prints a TLS default
  for a system syslog destination. The interim stands: a TLS entry that prints no port makes the read raise.
- **P1, P2, the appliance family whose documents print TLS on or off only: the fields, from the product's own
  schema.** A client library that the vendor publishes carries the schema of the logging setting. A server has a
  VPN (0 to 65530, default 0), a TLS switch (default off), a TLS profile name, a priority and a source interface,
  and neither a transport nor a port. So the transport with TLS off stays open, and 6514 with TLS on stays an
  inference. The schema takes only an address for a new server, where the guide names a host name too; the driver
  refuses a new host name per value, with a device check. The guide requires one source interface for all servers,
  so a new server takes the one a kept server of its VPN holds, and the driver's docstring says so.
- **P2, *tls_profile* on the three families of one operating system that document 514 without naming a transport.**
  The TLS object is the trusted CA group, by the page of the setting. An entry that names a certificate authority
  instead makes the read raise, since the record names one object. The same page and the release notes that
  introduce syslog over TLS state no default port.
- **P1, the switch family with no transport setting: the empty list over a held server is refused.** The accepted
  interim says that it is sent. No page shows a form that clears the server's host, and switching the setting off
  is no removal ("Removals"), so the driver sends nothing and refuses. Where no server is held the empty list is
  accepted. Another server in the list replaces the held one. A first server is still written, though it cannot be
  removed again: a named exception to "Undo", *Removals*, by the maintainer's decision of 2026-12-28, recorded in
  the delta of that date of `docs/architecture/l2-switch-protocol-design.md` and in `GAPS.md`.
- **P1, the roles on the two switch families whose syslog setting other products of the network share.** By the
  vendor's article these switches send event-log messages only. The driver writes `EVENT_LOG` alone and refuses the
  other roles per value, as `SyslogServer` provides for a role the family cannot map. A transport other than UDP on
  a server that another product of the network uses is reported and kept.
- **P1, `get_syslog_servers`.** The accepted sentence "One case is left out by design" stands word for word beside
  two cases the docstrings already state: a destination no role selects a message for (the same docstring), and a
  server learnt from DHCP (`set_syslog_servers`).
- **P1, a repeated key.** It stays a per-value refusal, `NotSupportedError` ("Out of scope"), as the docstring
  says; the driver-facing rules leave a docstring its own class. *Superseded by the next line.*
- **2026-12-27, P1, a repeated key.** One key twice in a request is a caller error (`ValueError`), by the maintainer's
  decision recorded in `docs/proposals/2026-12-24-driver-rules.md`, "Design delta (2026-12-27)". This replaces the line
  above and the bullet in "Out of scope". A family that holds one destination per host still refuses two keys of the
  contract on one host per value.
- **2026-12-27, P1, item 5.** The condition that a part of the network is a *vrf* only once a document establishes it
  as a routing instance is replaced by the maintainer's decision of 2026-12-27:
  `docs/proposals/2026-12-27-servers-channels-bindings.md`, P4. The left-out case, and the one of a destination no
  role selects a message for (P5), end.
- **2026-12-28, P2, `TLS` without a name on a family that requires one.** The refusal is for a new destination: a held
  one that names no object is kept when it is written back, as the same docstring says further on.
- **P1, P2, the checks "Before the merge" that are still open: the maintainer's decision of 2026-12-28.** The
  Outcome binds the `feat:` PR to the five checks marked so. The maintainer releases the parts named here from that
  set and keeps each as an ordinary device check, with this interim:
  - the default port for TLS on the three families of one operating system that document 514 without naming a
    transport: a TLS destination that prints no port makes the read raise;
  - the default transport on the switch family that prints neither port nor transport: a destination that prints a
    port and no transport reads `UNSTATED`, and one that prints neither makes the read raise;
  - the transport of the switch family with no transport setting: a held server reads `UNSTATED` and is written so,
    and one that prints no port makes the read raise;
  - the default port for TLS on the two switch families cited from the driver only: a TLS destination that prints
    no port makes the read raise;
  - the transport with TLS off and the two ports of the appliance family whose documents print TLS on or off only:
    with TLS off a server reads `UNSTATED` and is written so; the ports, 6514 with TLS on and 514 with TLS off, are
    inferences the driver marks.
  Why: no page states any of these, and no device is at hand. Nothing unknown is read as known: the read raises, or
  reads `UNSTATED`. The one figure that could be false is the inferred port of the last family: 514 is the port
  over UDP, and over TCP it would be 601. The driver says so. A page or a device that settles a check ends its
  interim.
