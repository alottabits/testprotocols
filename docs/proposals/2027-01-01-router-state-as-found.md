# Proposal: router state as found

| Field | Value |
| --- | --- |
| Date | 2027-01-01 |
| Use case | `router-state-as-found` — maintainer-originated: a test reads the state a router is found in, changes it, and puts it back, also where the router holds a common setting that no field states today |
| Round | 2 |
| Status | `accepted with conditions` |

## Summary

Drivers for two router families were run against real devices. Several reads raised on a router as it is normally
configured: the login order, the order of the AAA servers, the access list of the remote-login lines, the port settings.
In each case the device holds a common setting that a record cannot state. A few texts also contradict each other, or
contradict how a family works.

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | `SnmpCommunity.view` and `sources_cover` | defaulted field |
| P2 | Three sources of a login or authorization order; what a refusal does to a login order | `extend` |
| P3 | A server without a name in an order | `extend` |
| P4 | `ManagementBinding.line`: one range of remote-login lines | defaulted field |
| P5 | `PortLinkConfig`: negotiation off, and no speed or duplex stated | `extend` |
| P6 | `BgpPeerStatus.remote_as` may be `None`; neighbours the device does not report | `deprecate`, changed at once |
| P7 | `FlowExportConfig.source_interface` | defaulted field |
| P8 | `AaaClient.update_server`: take the accounting port away | `extend` |
| P9 | `PcapCapture.start_capture`: a duration | `extend` |
| P10 | `MemoryUtilization`: each optional figure by itself | `deprecate`, changed at once |
| P11 | `DeviceLifecycle`: an activation that restarts the device, and `commit_image` | `extend` |
| P12 | Texts | `extend` |

Names in quotes such as "Undo" are rules of `docs/archetypes/README.md`. The *reviewed families* are the eight of the
managed router (`docs/architecture/managed-router-protocol-design.md`, "Reviewed-family list"). "Not found" means that
the saved vendor pages do not say, not that the device cannot.

## Decisions of the maintainer

Taken on 2027-01-01, before the first round:

1. All items land before 0.14.0. Most change a type, a signature or a rule, which costs more after a release. For a
   new field the reason is "`None` in a request": a field added later would make an unchanged test remove a value that
   the driver keeps today.
2. A login order gets three separate sources (P2), as they mean different things.
3. An object only one family has gets no member: the container of the zones (P12, row 13) is made outside the contract.
4. A second proposal adds settings of interfaces, BGP neighbours, time, log and AAA servers, and VPN hubs.

## Items

### P1 — model `SnmpCommunity`: the view, and what its sources cover

- **Item**: P1, model (`SnmpCommunity`, two fields more; *allowed_sources*, text; `SourcesCover`, new).
- **Need**: a community can be limited to a part of the MIB. No field states it, so a limited community reads like an
  unlimited one, or the read raises. *allowed_sources* does not say what it holds on a family with one list per address
  family. Checked: `SnmpAccess` has the access level only; no other member names a view.
- **Proposed design**:

  ```python
  class SourcesCover(StrEnum):              # models/router.py
      ALL_REQUESTS = "all_requests"
      OWN_ADDRESS_FAMILY = "own_address_family"

  class SnmpCommunity:                      # models/router.py, two fields more
      view: str | None = field(default=None, kw_only=True)
      sources_cover: SourcesCover | None = field(default=None, kw_only=True)
  ```

  *Docstring of `SnmpCommunity`*. The sentence on *allowed_sources* becomes:

  > *allowed_sources* are the CIDRs of both address families that may use the community. ``()``: the device holds no
  > list for it.

  **Added**:

  > *view* names the MIB view the community is limited to. ``None``: it is limited to none, and the family's own rule
  > applies, which the driver's docstring gives. A family that cannot limit a community to a view refuses a value per
  > value. The view itself is another object: a write that names one the device does not hold is sent, and the device
  > decides.
  >
  > On a family where the community names a group and the group names the view, *view* is the one the group gives for
  > the community's *access*. A held community whose *view* and *access* stay the same keeps its group, also when its
  > sources change. Any other community with *view* ``None`` names no group, a new one included. Any other with a view
  > names the held group that gives that view; where none does, or several do, it is refused per value, naming them. No
  > write changes or creates a group, since others can use it.
  >
  > *sources_cover* says which requests *allowed_sources* decides; the family's form fixes it, and every read with
  > sources states it. ``ALL_REQUESTS``: one list decides all requests, so a request from an address family without a
  > source is refused. ``OWN_ADDRESS_FAMILY``: a list decides the requests of its own address family alone. Where the
  > sources name one address family, the device holds no list for the other, and they say nothing of its requests.
  > ``None``: there are no sources or, in a request, the caller asks for neither form and takes the family's. A request
  > that states the other one is refused per value, so a test that needs one of the two asks for it.

- **Mechanism**: `defaulted field`
  No existing field states a view, or what the sources cover (`reuse`).
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `SnmpCommunity`; the 8 reference drivers of `SnmpAgent`, three of which raise over a view today.
- **Neutrality evidence**:

  | Family | A view on the community | Sources |
  | --- | --- | --- |
  | Cisco IOS XE | `view <name>` | one list per address family (`ipv6 <list>`) |
  | OneOS 6 | through the group the community names (`v2group`) | one list per address family |
  | Huawei VRP | `mib-view <name>`, else `ViewDefault` | one IPv4 list |
  | H3C Comware 7 | `mib-view <name>`, else `ViewDefault` | one list per address family |
  | Junos | `view <name>` | one list of both |
  | FortiOS | `set mib-view` | `hosts` and `hosts6` |
  | Nokia SR OS | none | one list of both |
  | RouterOS | none; a list of excluded objects | one list of both |

  No page of a family with two lists says what an IPv4 list alone does to IPv6 requests. Hence a tag says what the
  sources decide, and no field says that the other requests pass.

  On VRP and Comware a community without a view uses `ViewDefault`. Whether the configuration then prints that name is a
  device check: the driver reads a printed name as *view*, and ``None`` where none is printed.

### P2 — model `LoginSource`: three sources

- **Item**: P2, model (`LocalAccounts`, two members more; `DevicePassword` and `AfterRefusal`, new; `LoginSource`) and
  capability protocol (`OperatorLogin.get_login_after_refusal`, new).
- **Need**: the login order of two families, as found on a device, ends in a source no member states. The read raises,
  so the found order cannot be put back. Checked: `LOCAL_ACCOUNTS` says something else in each case; `NO_CHECK` admits
  anybody.
- **Proposed design**:

  ```python
  class LocalAccounts(Enum):                # operator_login.py, two members more
      LOCAL = "local"
      ALSO_AFTER_REFUSAL = "also_after_refusal"
      LOCAL_LOGINS_ONLY = "local_logins_only"

  class DevicePassword(Enum):               # operator_login.py
      PRIVILEGED = "privileged"

  LoginSource = str | ServerById | LocalAccounts | DevicePassword | AaaProtocol | NoCheck   # ServerById: P3
  ```

  *Docstring of `LocalAccounts`*, **added**:

  > ``LOCAL`` is an ordinary entry: it is asked when the entries before it cannot be reached.
  > ``ALSO_AFTER_REFUSAL``: the local accounts are asked also when an entry before them was reached and did not admit
  > the operator, so a local account gets in while the servers work. In which attempt of a login that happens is the
  > family's; the driver's docstring says it. Only in a login order, and not as its first entry (``ValueError``). On a
  > family where one setting decides this for every entry of the order, a read gives the member that setting means,
  > and a write of the other is refused per value. This applies to the local accounts behind another entry. As the
  > first or only entry they are always ``LOCAL``.
  > ``LOCAL_LOGINS_ONLY``: the local accounts authorize an operator who logged in with one of them, and nobody else.
  > Only in a command-authorization order; in a login order it is a ``ValueError``, as nobody has logged in yet. A
  > family without one of them refuses it per value.

  *Docstring of `DevicePassword`*, **new**:

  > A password of the device that belongs to no operator, as a source. ``PRIVILEGED``: the shared password that guards
  > the privileged level. An operator it admits has no name of their own. The contract does not read or write the
  > password. Only in a login order; in a command-authorization order it is a ``ValueError``, as it names no operator to
  > authorize. A plain ``Enum``: it never compares equal to a server name.

  *What a refusal does to the order*, a read of its own:

  ```python
  class AfterRefusal(Enum):                 # operator_login.py
      ENDS = "ends"
      NEXT_ENTRY = "next_entry"

  def get_login_after_refusal(self) -> AfterRefusal: ...
  ```

  > What the device does when a server in the login order is reached and does not admit the operator. ``ENDS``: no
  > later entry is asked, except local accounts that the order states as ``ALSO_AFTER_REFUSAL``. ``NEXT_ENTRY``: the
  > next entry is asked, a server as well as the local accounts, and local accounts behind another entry read
  > ``ALSO_AFTER_REFUSAL``. What happens after local accounts that stand first is not stated here. Where the family's
  > pages do not say, ``NotSupportedError``.

  *`set_login_order`*: "a later entry is tried only when the earlier ones cannot be reached" becomes "a later entry is
  tried when the earlier ones cannot be reached; `get_login_after_refusal` says whether also after a
  server's refusal".

- **Mechanism**: `extend`
  The union gains members. A test that matches on every kind of source meets three more. No lower rung fits: the order
  is a list of this union.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `LoginSource`, `OperatorLogin` (login and command-authorization orders); 8 reference drivers, which
  all implement the new read. On two reviewed families a caller that writes `LOCAL_ACCOUNTS` behind a server writes
  `LocalAccounts.ALSO_AFTER_REFUSAL`.
- **Neutrality evidence**:

  | Family | Shared privileged password | Local also after a refusal | Local for local logins only |
  | --- | --- | --- | --- |
  | Cisco IOS XE | `… login default … enable`; one table of the vendor says the word cannot be used, the guide gives an example, and a device holds it | no: a later method follows an error, not a refusal | no; `if-authenticated` admits every operator who logged in |
  | OneOS 6 | no | `login default tacacs local`: TACACS+ servers for the first attempt, local accounts for all attempts; without the word, local accounts only where no server is reached | `authorization command <level> local tacacs+` |
  | Huawei VRP, H3C Comware 7 | no; `super` raises the level of an operator who is logged in | no | no |
  | Junos | no | `password` in the order is also tried after a refusal (an older book of the vendor) | not found |
  | Nokia SR OS | no | a later entry is tried unless `exit-on-reject` is set | not found |
  | FortiOS, RouterOS | not found | not found | not found |

  Each of the first and third is documented by one family. They are here because a test meets them in the found state
  ("A condition a test needs has a field").

  Junos, and SR OS unless `exit-on-reject` is set, therefore read `NEXT_ENTRY`, and the local accounts behind another
  entry as ``ALSO_AFTER_REFUSAL``. IOS XE, OneOS 6, VRP, Comware and SR OS with `exit-on-reject` read `ENDS`. FortiOS
  and RouterOS: not found.

### P3 — a server without a name in an order

- **Item**: P3, model (`ServerById`, new) and capability protocol (`AaaClient`, two members).
- **Need**: a router holds two servers, each known by its address only. It has one order across them, and
  `get_server_order` must raise. Checked: `get_server`, `update_server` and `remove_server` take a *server_id*; the
  order members and `LoginSource` do not.
- **Decision replaced**: P1 of `docs/proposals/2026-12-27-servers-channels-bindings.md` and its Design delta
  (2026-12-27), by which such an order raises. New evidence: routers as they are normally configured make the read
  raise. What stands of it: a server without a name cannot be registered again after it was removed.
- **Proposed design**:

  ```python
  @dataclass(frozen=True)
  class ServerById:                         # models/radius.py, beside AaaServerConfig
      server_id: str

  AccountingServer = str | ServerById | AaaProtocol   # operator_login.py

  def get_server_order(self, protocol: AaaProtocol) -> list[str | ServerById] | None: ...
  def set_server_order(self, protocol: AaaProtocol, names: list[str | ServerById]) -> None: ...
  ```

  *Docstring of `ServerById`*, **new**:

  > A held AAA server named by its ``AaaServerConfig.server_id``, in an order of servers or of login sources. A type of
  > its own, so that it is never taken for a name. A read gives it for a server without a name, and for each of two
  > servers that carry one name; every other server reads as its name. On a write it may name any held server; one the
  > device does not hold raises ``KeyError``. A server named twice, by name and by identifier, is a caller error
  > (``ValueError``). A server's form can thus change when another server takes its name: a test that compares two reads
  > compares the identifiers.

  *Docstrings of `get_server_order` and `set_server_order`*: the sentences that raise or refuse over a server without a
  name, or over two that carry one name, go.

  *Class docstring of `OperatorLogin`*: the last sentence, "An order that holds a server without
  a name … naming the *server_id*", becomes: "A server without a name, and each of two held servers that carry one
  name, is stated as a ``ServerById``." It holds for every order of the class: `AccountingServer`, the type of an entry
  of `get_accounting` and `set_accounting`, takes ``ServerById`` too.
- **Mechanism**: `extend`
  The element type widens. A plain string could be a name as well as an identifier.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `AaaClient`, `LoginSource`, `AccountingServer`, `OperatorLogin`; the 17 reference drivers of
  `AaaClient`, most by annotation only, and the 8 of `OperatorLogin`.
- **Neutrality evidence**: a server can be held without a name on IOS XE (the older host form), OneOS 6, Junos (key:
  the address), SR OS (key: an index) and RouterOS. VRP, Comware and FortiOS always have a name.

### P4 — model `ManagementBinding`: one range of remote-login lines

- **Item**: P4, model (`ManagementBinding`, one field more).
- **Need**: a list guards one range of remote-login lines and none guards another. The binding names all lines at
  once, so `get_acl` and `get_bound_list` raise, and the found state of one range cannot be written. Checked:
  `RemoteLoginLine.line` names a range, for the login mode only.
- **Proposed design**:

  ```python
  class ManagementBinding:                  # models/switch.py, one field more
      line: str | None = field(default=None, kw_only=True)
  ```

  **Added** to the docstring:

  > *line* names one line, line range or line class of remote logins, in the words of ``RemoteLoginLine.line``.
  > ``None``: all of them. A read with ``None`` where the lines hold different lists raises, naming the lines; a write
  > with ``None`` writes every line. So a caller that does not know of lines gets no wrong answer. A *line* without a
  > *service* is the one list that guards those lines, whatever service comes in on them. A *line* the device does not
  > hold raises ``KeyError``. A *service* that is not served by those lines, beside a *line*, is refused per value. So
  > is every *line* on a family that binds its lists for the whole device.

- **Mechanism**: `defaulted field`
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: every member that takes an `AclBinding`; drivers of `AccessLists`. Six of the eight refuse a value.
- **Neutrality evidence**: per line range on Cisco IOS XE (`access-class` under `line vty`) and Huawei VRP (`acl` under
  `user-interface vty`), where ranges can differ. For the whole device on OneOS 6, Comware, Junos, SR OS and RouterOS;
  per account on FortiOS.

### P5 — model `PortLinkConfig`: a port with negotiation off and nothing else stated

- **Item**: P5, model (`PortLinkConfig`, text and check).
- **Need**: two devices hold ports with `no negotiation` and neither speed nor duplex. The record calls that a caller
  error, so a read has to raise or hide the line. Checked: no other record states the port's negotiation.
- **Proposed design**. The sentence on ``auto_negotiate=False`` becomes:

  > ``auto_negotiate=False``: the configuration switches negotiation off. *speeds_mbps* then holds the one speed it
  > sets (two or more are a ``ValueError``), and *duplex* the mode it sets; an empty set or ``None`` means that it sets
  > none. The record states what is configured. What the port does with it is the device's, also whether it negotiates
  > after all, and ``PortStatus`` reports the result. A family that cannot hold the port without a speed, or without a
  > duplex mode, refuses that per value, naming the one it needs.

- **Mechanism**: `extend`
  Text of an unreleased record: a combination that was a caller error becomes a value. No field changes.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `PortLinkConfig`; 13 reference drivers.
- **Neutrality evidence**:

  | Family | Negotiation off, nothing else |
  | --- | --- |
  | Cisco IOS XE | `no negotiation auto` stands alone in the vendor's examples; what the port then runs at: not found |
  | OneOS 6 | `no negotiation`, held on a device; by the page it takes effect only beside a fixed speed, and a speed of 1000 negotiates all the same |
  | Huawei VRP | documented: highest speed (100 Mbit/s on a copper gigabit port), full duplex |
  | Nokia SR OS | documented: full duplex, speed by port type |
  | H3C Comware 7 | cannot be stated: negotiation is `speed auto` and `duplex auto`; one of the two can be fixed alone |
  | Junos | the page asks for both |
  | FortiOS | cannot be stated: one word holds speed and duplex |
  | RouterOS | not found |

### P6 — model `BgpPeerStatus`: a neighbour the device does not report

- **Item**: P6, model (`BgpPeerStatus.remote_as`, retyped) and `Bgp.get_bgp_neighbors` (text).
- **Need**: the member lists every configured neighbour, "whatever its own state". A device's report can leave one out,
  and nothing says what its entry then holds. Two reference drivers invent the AS number `0`. Checked: `BgpNeighbor`
  may hold no AS number (`None`, or the word a group gives); the status did not follow.
- **Proposed design**:

  ```python
  class BgpPeerStatus:                      # models/sdwan_appliance.py
      remote_as: int | None
  ```

  *Docstring of `BgpPeerStatus`*, **added**:

  > *remote_as* is the number the device reports for the session, ``None`` where its report gives none. The configured
  > number is ``BgpNeighbor.remote_as``, or the group's; neither is read from the other.
  >
  > *admin_stopped* is ``None`` where the report gives no value for this session: the family does not publish it, or the
  > report leaves the neighbour out.

  The field comment of *admin_stopped* says the same.

  *Docstring of `get_bgp_neighbors`*, **added**:

  > A configured neighbour that the device's report leaves out is listed with its *peer_ip*, ``state`` ``UNKNOWN`` and
  > ``None`` in every other field.

  *Docstring of `BgpSessionState`*: the cases of ``UNKNOWN`` gain "or its report leaves the configured neighbour out".

- **Mechanism**: `deprecate`
  Changed at once: a released field is retyped under "The no-period exception" of
  `docs/architecture/precise-types-design.md`. Both conditions hold. A reviewed family's report leaves a configured
  neighbour out, so its driver can only invent a number. A twin field would leave the released `int` required and
  unfillable. The `feat:` PR adds the instance to that list. Consumer check: no `testoperations` operation reads the
  field. A consumer that calculates with it handles `None`.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `BgpPeerStatus`, `Bgp`; 18 reference drivers; consumers of *remote_as*.
- **Neutrality evidence**: RouterOS documents that a disabled connection leaves the list. IOS XE and VRP list a
  neighbour that is shut down. Whether a neighbour without IPv4 unicast is listed: not found on any family. All eight
  print an AS column; none says that it is always filled. The SD-WAN appliance and L3 switch families that have the
  member report through a neighbour list too; the change only widens what their read may give.

### P7 — model `FlowExportConfig`: the source as an interface

- **Item**: P7, model (`FlowExportConfig`, one field more).
- **Need**: *source* is "in address form only". Two families name an interface and nothing else, so the field can never
  be written there and a found source cannot be stated. Checked: `ProbeConfig` has the pair `source` and
  `source_interface` for the same question.
- **Proposed design**:

  ```python
  class FlowExportConfig:                   # models/router.py, one field more
      source_interface: str | None = field(default=None, kw_only=True)
  ```

  > *source_interface* is the interface whose address the export packets carry. ``None``: the export names none, on a
  > read and on a write. A family that holds either an address or an interface refuses both together, and refuses the
  > form it does not have per value, naming the other. A read gives the form the device holds and derives neither from
  > the other.

- **Mechanism**: `defaulted field`
  `reuse` fails: an address is not an interface name, and deriving one is excluded ("Nothing derived").
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `FlowExportConfig`; 8 reference drivers.
- **Neutrality evidence**: interface only: IOS XE, OneOS 6, Comware (NetStream). Both: VRP, SR OS. Address only:
  FortiOS, RouterOS, Junos.

### P8 — `AaaClient.update_server`: take the accounting port away

- **Item**: P8, capability protocol (`AaaClient.update_server`) and model (`NoAccounting`, new).
- **Need**: `add_server` registers a server without accounting by *acct_port* ``None``. In `update_server`, ``None``
  "changes nothing", so accounting can be given to a server and not taken away again ("Undo").
- **Proposed design**:

  ```python
  class NoAccounting(Enum):                 # aaa_client.py
      NO_ACCOUNTING = "no_accounting"

  NO_ACCOUNTING: Final = NoAccounting.NO_ACCOUNTING

  def update_server(..., acct_port: int | NoAccounting | None = None, ...) -> None: ...
  ```

  **Added** to the docstring:

  > *acct_port* ``NO_ACCOUNTING`` takes the accounting port of the entry away: it then reads ``None``. An entry without
  > one is not changed, and so a TACACS+ entry never is: the ``ValueError`` of an *acct_port* there is for a number. A
  > family whose entry always has an accounting port refuses it per value.

- **Mechanism**: `extend`
  ``None`` and ``0`` are taken: the first means "no change", the second is a port a caller can only mean by mistake.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `AaaClient`; 17 reference drivers, most by annotation and a refusal.
- **Neutrality evidence**: VRP and Comware remove the accounting server by `undo`; FortiOS has a switch on its
  accounting entry; IOS XE documents `acct-port 0` for its older host form, for the named form not found. Junos, SR OS,
  RouterOS and OneOS 6 have no such setting per server.

### P9 — `PcapCapture.start_capture`: a duration

- **Item**: P9, capability protocol.
- **Need**: a capture runs until `stop_capture`. A test run that dies leaves it running on the device. Checked:
  `CaptureFilter` limits what is kept, not how long.
- **Proposed design**:

  ```python
  def start_capture(self, interface: str, output_file: str = "pkt_capture.pcap",
                    capture_filter: CaptureFilter | None = None, *, duration_s: int | None = None) -> str: ...
  ```

  > *duration_s* is the time after which the device ends the capture by itself. ``None``: no time limit; the capture
  > runs until ``stop_capture``. Below 1 is a ``ValueError``. A family whose capture always ends by itself refuses
  > ``None`` per value, naming the range it takes. A family whose capture has no time limit refuses a value per value:
  > the driver never ends the capture in the device's place. A limit in packets that the family applies is named in the
  > driver's docstring.
  > ``stop_capture`` is accepted after the capture has ended by itself and gives the same file.

  The operation `testoperations.pcap_capture.tcpdump` takes an optional keyword *duration_s* and passes it on, so that
  it works on a family that refuses ``None``.

- **Mechanism**: `extend`
  Every implementer of the protocol gets the argument.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `PcapCapture` and all its implementers, servers and clients included; the operation `tcpdump`.
- **Neutrality evidence**: IOS XE `limit duration`, OneOS 6 `limit duration` (0: none), VRP `time-out` (1 to 300 s; 60
  s and 100 packets where not given), Comware `autostop duration`. RouterOS has one only for its interactive form.
  Junos and SR OS: none. FortiOS: not found.

### P10 — model `MemoryUtilization`: each optional figure by itself

- **Item**: P10, model (text and check).
- **Need**: one family prints the free memory, the cache, and an estimate of what can be allocated, and nothing called
  shared. The record takes the three optional figures together or not at all, so the driver reports the estimate as
  *free_bytes*, about three times the free memory the device prints.
- **Proposed design**. The sentence on the three figures becomes:

  > *shared_bytes*, *cache_bytes* (buffers and page cache) and *available_bytes* (an estimate of what can be allocated
  > without swapping) are each ``None`` where the device prints no such figure. An estimate that counts memory the
  > device can take back is *available_bytes* and never *free_bytes*. Memory in no use is *free_bytes*, whatever word
  > the device has for it. A family that prints only such an estimate has no free figure, and its read raises.

- **Mechanism**: `deprecate`
  Changed at once: a released guarantee ("reported together or not at all"). Ground: the old result was silently wrong,
  as the Need shows. The old guarantee still allowed an honest report, all three figures ``None``; what makes the change
  at once harmless is the consumer check: no `testoperations` operation reads the three figures. A consumer that checks
  one of them and uses another checks each.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `MemoryUtilization`; one reference driver.
- **Neutrality evidence**: OneOS 6 prints total, free, cached, buffers and the estimate. SR OS prints the memory in no
  pool, under the word "available": it is *free_bytes*, as its driver reports today. Comware prints all. IOS XE, VRP,
  FortiOS and RouterOS print none of an estimate by that name.

### P11 — `DeviceLifecycle`: an activation that restarts, and one that must be committed

- **Item**: P11, capability protocol (`commit_image`, new; `activate_image` and `rollback_image`, one argument more;
  texts) and model (`SoftwareImage`, text).
- **Need**: `activate_image` "takes effect at the next reset", and `upgrade_firmware` resets after it. On one family, in
  the mode its devices ship in, the activation restarts the device itself, and the device goes back to the old image
  unless the new one is committed within two hours. A driver for it cannot follow the text, and no member commits.
- **Proposed design**.

  ```python
  def activate_image(self, image_id: str, *, restart: bool = False) -> None: ...
  def rollback_image(self, *, restart: bool = False) -> None: ...
  def commit_image(self) -> None: ...
  ```

  The caller asks for the form, so that a test never learns from a restart which one it got.

  *`activate_image`*, **added**:

  > *restart* ``False``: the image takes effect at the next reset, and the device keeps running. ``True``: the
  > activation restarts the device at once, and the member records the baseline that ``wait_for_boot`` and
  > ``verify_booting`` compare with, as ``reset`` does. A family that has one form only refuses the other per value,
  > naming the one it has. On a family that takes an activated image back unless it is committed, the docstring names
  > the time the family gives; this member never commits (``commit_image``).

  *`rollback_image`*, **added**:

  > *restart* as in ``activate_image``. Before the commit of an activated image it ends that activation; after it, it
  > returns to the image that ran before. Where a family says that the device may restart, *restart* ``True`` is the
  > value to give, and the member records the baseline only where the device's answer announces the restart.

  *`commit_image`*, **new**:

  > Keep the activated image the device runs: without this, a family that asks for a commit goes back to the image it
  > ran before, after a time or at the next restart. Confirmed by ``list_images``: the running image is then
  > ``next_boot``. With nothing to commit, nothing is sent. A family that keeps an activated image without a commit
  > raises ``NotSupportedError``. ``finalize_boot`` does not commit.

  *`upgrade_firmware`*, **added** after "``activate_image`` and ``reset`` in that order":

  > On a family whose only activation restarts the device it is ``stage_image`` and ``activate_image`` with *restart*.
  > The member never commits. Call ``wait_for_boot``; where ``list_images`` then shows that the running image is not
  > ``next_boot``, call ``commit_image``.

  In its paragraph on the way back, "is ``activate_image`` with the previously running image, then ``reset``" gets the
  addition: "; on a family whose only activation restarts the device, it is ``rollback_image`` with *restart*, or
  ``activate_image`` with *restart*, and ``commit_image`` where ``list_images`` shows the same".

  *Class docstring of `DeviceLifecycle`*: the members that a family without staged images refuses become five, with
  ``commit_image``.

  *`list_images`*: "after ``activate_image`` that image is ``next_boot``" gets the addition: "; after one with
  *restart* it is ``running``, and where the family asks for a commit it is ``next_boot`` only after ``commit_image``".

  *`finalize_boot`* stays as released.

  *`wait_for_boot`*: "the most recent ``reset()``" becomes "the most recent restart a member of this protocol caused".
  **Added**:

  > A restart no member caused, such as the device's own return to the committed image, has no baseline: a test
  > recognises it by ``DeviceInfo.software_version`` and the uptime.

  *`verify_booting`*, **added**: "since the most recent restart a member of this protocol caused".

  *`SoftwareImage`*, **added**:

  > *next_boot* is the image a restart gives now. Between an activation and its commit that is the committed image,
  > while *running* is the activated one.

- **Mechanism**: `extend`
  A member for the commit, since `finalize_boot` asks whether the device is ready, and a test that asks that must not
  commit an image by it. The arguments are on unreleased members.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `DeviceLifecycle`, `SoftwareImage`; every implementer gets `commit_image`, and all but one refuse it.
  The one family's driver commits in `finalize_boot` today; its commit moves to `commit_image`.
- **Neutrality evidence**:

  | Family | Activation restarts | Commit |
  | --- | --- | --- |
  | Cisco IOS XE, install mode | yes, `install activate` | `install commit` within 120 minutes by default; back by `install abort` before it (it may restart) and `install rollback to` after it (it restarts) |
  | Cisco IOS XE, bundle mode | no | – |
  | FortiOS | `execute restore image` yes; by partition (`set-next-reboot`) no | – |
  | Junos, OneOS 6, RouterOS | only by an option or another command | none found |
  | VRP, Comware, SR OS | no | none found for the boot image |

### P12 — texts

- **Item**: P12, capability protocols, models and `docs/archetypes/README.md` (texts).
- **Need**: each row is a question a driver author could not answer from the text, or two texts that contradict.
- **Proposed design**:

  | # | Where | Text |
  | --- | --- | --- |
  | 1 | "Acknowledged calls" | **Added**: "A device can print messages of its own into a session. A read whose command echo, reply or prompt such a message interrupted is sent again, a bounded number of times, or raises; it is never parsed. A configuration line is never sent again for that reason: where the reply no longer shows whether the device took it, the write raises the no-acknowledgement error." |
  | 2 | "Acknowledged calls" | **Added**: "A warning beside a line the device applied is an acceptance. A driver lets a warning it does not know pass only where the family's form tells a warning from a refusal." |
  | 3 | "Undo", on removals | **Added**: "A sentence of the family's documentation that covers the whole command line (one word in front of a command takes it away) is a cited removal form. The driver marks it `unverified:` until a device check." It holds for `GatewayRedundancy.remove_group`, `FirewallZones.remove_forwarding` and every other member that asks for a cited form |
  | 4 | `ReachabilityProbe.get_probe_state` | **Added**: "The result code of the latest run is a verdict of the family's own." |
  | 5 | `ReachabilityProbe.remove_probe`, and the same sentence twice in `StaticRoutes` | "unless a route or another line names it" becomes "unless a static route names it" ("Undo") |
  | 6 | `ReachabilityProbe.set_probe` | "Such a rest is listed, and ``remove_probe`` takes it away" becomes "Such a rest is listed where the device's entry is already a probe of this record, and ``remove_probe`` then takes it away. The driver's docstring names a rest that is not." |
  | 7 | `NetworkProbe.tcp_can_connect`, `udp_can_reach` | "The probe is read-only — no data is sent on the connection" becomes "The driver sends no data of its own on the connection. Where the family has no command for it, a probe may be configured for its duration; the driver then takes a number or name nothing holds and removes the probe whatever ends the call. Where the command is a client of an application, the far end sees a client connect." |
  | 8 | `FirewallZones.remove_forwarding` | **Added**: "The pair of zones is the object. A policy that other pairs can name is another object." |
  | 9 | `LinkAggregationGroup`, `AggregationMode` | "any *mode* is accepted" becomes "any *mode* the family has is accepted". A write of ``LACP`` keeps the held side of the negotiation, as ``PAGP`` does |
  | 10 | `SiteToSiteVpn.set_vpn_config` | **Added**: "``None`` is not reversible on a family that marks the participation by a value no field states; the driver's docstring names it. A configuration may be written over a participation that states no role." |
  | 11 | `OperatorLogin.set_remote_login_auth` | **Added**: "Another mode over a line that reads ``OWN_ORDER`` is refused per value: no value writes the own order back." |
  | 12 | `AaaClient.test_server_reachable` | "any other response" becomes "any other reply the device attributes to the server" |
  | 13 | `FirewallZones.add_zone`, `set_zone_firewall_enabled` | **Added** to `add_zone`: "Where the family holds its zones in a named container, the member does not create one. The zone goes into the container that holds the zones; where none holds any, into the only one the device has. None, or several without a zone: refused per value." The switch covers the default instance, and raises where the same container is active in another instance too |
  | 14 | `PcapCapture.start_capture` | **Added**: "*output_file* is a place the test run can read. A family or test bed without one refuses it per value. A copy the driver made on the device for the transfer is removed by the driver. A filter that the family can only hold for one address family is refused per value unless the filter names an address of that family." |
  | 15 | `CellularState` | **Added**: "A status the device prints as not registered is ``False``. *plmn* is ``None`` where the printed digits do not show their number. Where several sessions are active, the one of the interface asked for is reported." |
  | 16 | `AccessLists.get_acl` | the allow rule for "a missing or empty list" holds "where the family documents, or a device shows, that the traffic passes; else the read raises, naming the slot" |
  | 17 | `AccessLists.set_acl` | "Writing that read back gives the same read and the same traffic treatment, each open part written as the explicit allow rule the read gave (the driver's closing deny-all then follows)" becomes "Writing that read back sends nothing, and the open part stays as the device holds it. In a list that differs from the read, the allow rule is written as the rule it is, and the driver's closing deny-all follows". The sentence "Writing back a deny-all list the binding holds … sends nothing" is then covered and goes. **Added**: "A found list with conditions no field states is put back by ``set_bound_list``." |
  | 18 | `InterfaceDhcp.set_interface_dhcp` | **Added**: "A change after which the server would start or stop serving another interface is refused per value, naming it, as the removal is." |
  | 19 | – | Withdrawn in round 2. A release that switches the client off needs a read of the client's line, which is an item of its own |
  | 20 | "Secrets" | **Added**: "Where the device stores a secret in a form the driver cannot compare with the clear one, writing the same clear secret again may send it again." |
  | 21 | `SnmpAgent.set_communities` | **Added**: "A community written back has the sources it had; which list holds them may differ." |
  | 22 | `NatRules.set_outbound_rules`, `Ospf.set_ospf_config`, `InterfaceDhcpConfig` | An exemption the device already holds alone may be written back. An area left out goes whole, with settings no field states. A key the device itself holds twice is no caller error when the found record is written back: the write is refused per value (`NotSupportedError`), naming the entries, as "Matched by key" of `docs/archetypes/README.md` says |
  | 23 | `TrafficShaping` | `get_uplink_limits` on a family that marks no uplinks reports every routed interface. `set_shaping_rules` on a family whose rules act only beside a limit: the docstring says so. `set_uplink_bandwidth` over a policy that is no limit raises the no-acknowledgement error |
  | 24 | `RoutedInterfaces.set_interface`, `RedundancyGroup` | "an address the interface leases as a DHCP client (``DhcpClient``) is not a configured primary address and reads ``""``; writing ``""`` does not stop the client" becomes "an address the interface takes at run time (as a DHCP client, or negotiated by its session) is not a configured primary address and reads ``""``; writing ``""`` sends nothing for it, and the interface goes on taking its address". ``""`` keeps its one meaning, "no configured primary address". For a group: a virtual address the group learns is not configured and reads the same |
  | 25 | `PortStatus.get_port_status` | **Added**: "*name* may also be a logical interface (for example a loopback, a bridge or VLAN interface, a sub-interface, a tunnel or a bundle). A family that publishes no status for a logical interface refuses it per value. ``list_port_status`` lists the ports, and only a port it lists is a key of ``PortLink``." `list_port_status` stays as released |
  | 26 | `AaaClient.add_server` | **Added**: "An address and port that a held server of the protocol already has, in the same instance, is refused per value, naming that server, on a family that cannot hold both." |

- **Mechanism**: `extend`
  Text only. Rows 5, 16, 17, 18 and 25 change what some drivers have to do.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: the members named; the reference drivers that state the old text.
- **Neutrality evidence**: rows 1 and 2: IOS XE and OneOS 6, seen on devices. Row 3: OneOS 6 states it for its command
  line. Row 4: IOS XE. Row 7: IOS XE, OneOS 6, VRP, Comware and Junos configure an object for a UDP probe, RouterOS for
  a TCP probe; a Telnet client serves for TCP on six families. Row 13: OneOS 6 alone holds its zones in a container.
  Row 16: Comware admits every host for a missing list on SNMP and none on SSH; VRP does not restrict by an empty list;
  OneOS 6 does not say. The other rows do not depend on a family.

## Verification

- Every new field and value: a round trip through a stateful stub on a family that has it, and a refusal before any
  request on one that has not.
- A record as a caller builds it today is written as before: P1, P4, P7 (their new field left out), P9.
- P2, P3: the two found orders of the Need read, and written back send nothing.
- P11: the contract tests check the texts; a stub that restarts on activation shows that `wait_for_boot` does not take
  the old start for the new one.
- The conformance run, mypy and pyright on every reference driver.

## Out of scope

- The source interface, the instance and the description of further records, and the password of a BGP neighbour: the
  second proposal.
- Members that create a view, a TLS profile, a local account or a container of zones: no test asks for one.
- The image procedure of the family of P11 in its reference driver: after 0.14.0, by the text of P11.
- The DHCP client's line of an interface, and what a release takes with it: no record states it today.
- A tag that says whether a family marks uplinks (P12, row 23).

## Release and migration

All items are in 0.14.0.

- *Breaking for driver authors*, each with its migration line: `BgpPeerStatus.remote_as` may be `None` (P6); the three
  optional memory figures each by itself (P10); `OperatorLogin.get_login_after_refusal` (P2) and
  `DeviceLifecycle.commit_image` (P11) to implement or refuse; one argument more on `start_capture` (P9),
  `activate_image` and `rollback_image` (P11); one more value of *acct_port* on `update_server` (P8).
- *Consumer action*: a check for `None` on *remote_as* and on each memory figure; more kinds of `LoginSource` and of
  entries in a server order, a list of accounting servers included, which can hold a `ServerById` (P2, P3).
- On two reviewed families a refusal passes to the next entry of the login order. There, local accounts behind a server
  are written as `LocalAccounts.ALSO_AFTER_REFUSAL`, and `LOCAL_ACCOUNTS` is refused per value (P2).
- On one reviewed family every capture ends by itself: a call of `start_capture` without *duration_s* is refused there
  (P9).

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 | Vendor and product names stand inside Neutrality evidence only | Summary; P2; Release and migration |
| C2 | The tag: `SnmpCommunity.sources_cover`. Two source fields would make a family with one list refuse what it can hold | P1 |
| C3 | A read of its own, `OperatorLogin.get_login_after_refusal`, for the refusal of a server, whatever entry comes next; the docstring sentence goes | P2 |
| C4 | A login order only; a `ValueError` in a command-authorization order | P2 |
| C5 | "The no-period exception", both conditions argued, with the consumer check | P6 |
| C6 | Taken: the reported number only | P6 |
| C7 | Taken: one more case in the list of `BgpSessionState`; *admin_stopped* is `None` | P6 |
| C8 | `None` is "no time limit"; a family whose capture always ends refuses it. `tcpdump` passes a duration on | P9 |
| C9 | "Change at once", second ground: the old result was silently wrong; with the consumer check | P10 |
| C10 | *free_bytes* never holds the estimate. The family with one figure prints memory in no use under another word, which is a free figure; a family with the estimate alone raises | P10 |
| C11 | `finalize_boot` stays as released; `commit_image` is new, rung 5 | P11 |
| C12 | The caller asks for the form by *restart*, and a family refuses the form it lacks: one member, and no answer left to a docstring. Two more members would differ by that one word | P11 |
| C13 | No second meaning: `set_interface` already states the leased address this way, and a write of `""` leaves the client on. The sentence now covers a negotiated address too, so writing a read back changes nothing | P12 row 24 |
| C14 | `list_port_status` stays as released; only a port it lists is a key of `PortLink` | P12 row 25 |
| C15 | Withdrawn | P12 row 19; Out of scope |

| Note | Resolution |
| --- | --- |
| N1, N2, N4, N7, N8, N10 | Taken in P4, P3, P5 and P12, P3, P4, P9 |
| N3 | One sentence in P6. For P10 the change only widens what a read may give |
| N5 | Kept whole: the call asks one question, and a family with a command for it configures nothing. A composed operation stays possible beside it |
| N6 | A device check, in P1 |
| N9 | Out of scope, as a later tag |

## Outcome — the review of round 2

Accepted with conditions. What the review asked for and how it stands:

| Point | Resolution | Where |
| --- | --- | --- |
| C1 | `deprecate`, changed at once, on the Mechanism lines and in the Summary | P6, P10 |
| N1 | Taken: ``None`` in a request asks for neither form; the sentence on comparing goes | P1 |
| N2 | Taken: one meaning, in the docstring and the field comment | P6 |
| N3 | The default stays, as on `import_configuration` | P11 |
| N4 | The `feat:` PR records, for each CPE gateway family, whether an activation asks for a commit | P11 |
| N5 | Taken: *restart* ``True``, and no baseline for a restart that does not come | P11 |
| N6 | Taken: the consumer check is what makes the change harmless | P10 |
| N7 | The `feat:` PR adds the `GAPS.md` entry: no member writes the setting that decides the login after a refusal | P2 |

One text was made exact beside these: P12, row 22 names the refusal that "Matched by key" already states.

## Outcome — the implementation (2027-01-01)

Implemented on 2027-01-01 by the `feat!:` PR of this proposal: P1 to P11, and P12 but for row 19, which was withdrawn.
The design documents of the touched capabilities hold a delta of this date, and `CHANGELOG.md` the entries of "Release
and migration". N4: `docs/architecture/cpe-gateway-protocol-design.md` states for each family whether an activation
asks for a commit. N7 is in `GAPS.md`, with two entries more: the captures an operation starts by itself give no
duration (P9), and a DHCP release can be a change of the configuration (row 19).

Texts the implementation states beyond the accepted ones, each with its reason. No field, type or default differs from
the items above.

| Item | Text | Reason |
| --- | --- | --- |
| P4 | `ManagementBinding`: a read without a *line* raises also where some lines hold a list and others none. `AccessLists.get_acl` adds an allow rule for a missing list only where no line holds one | The Need of P4 names exactly this case, and the accepted sentence, "different lists", left it open: two drivers could answer it differently, and a half-guarded device could read as a guarded one |
| P4 | `AccessLists.get_bound_list` says that a binding with a *line* names a slot and needs no *service*; `set_acl` names `ManagementBinding()` with the same *line* as the way out of a refused *service* | The text there asked for a *service* and would have a driver refuse the form P4 introduces |
| P3 | `ServerById`: an identifier no server has is a `KeyError` first, on every family; for a server of the other protocol or of another instance it follows the rules of a name; one with *held_in* is refused in a server order | The error was stated for a name only |
| P8 | `NO_ACCOUNTING` leaves only the accounting port of an entry without one as it is; the other arguments of the call are written as always | "An entry without one is not changed" could be read as dropping them |
| P11 | `factory_reset` and `upgrade_firmware` say that they record the baseline | `wait_for_boot` compares with the latest restart any member caused |
| P3 | `ServerById`: a name that two held servers carry is refused per value on a write, naming each *server_id* | A caller of an order has to know which form to use; every other member that takes a name says the same ("Nothing picked") |
| P11 | `rollback_image`: how a test sees whether the device restarted, by `wait_for_boot` and then the uptime | A family may say that the device "may restart", so the call alone does not tell |
| P12, row 7 | `tcp_can_connect`: the rest of the old sentence ("so it is safe to call against arbitrary targets without side effects on the destination") goes too. `udp_can_reach` gets the second sentence only | The far end can see a client connect, so the rest no longer holds. A UDP probe sends a datagram, so the first sentence would be false there; nothing connects over UDP, and the evidence of the row knows the client for TCP only |
| P12, row 7 | "No side effects", rule 4, names `NetworkProbe` as a second stated exception, on the condition of the row: a number or name nothing holds, removed whatever ends the call | The rule named one exception only, and a check that configures a probe is another |
| P12, row 13 | The sentence on the zone switch stands on the read and on the write | The read raises as the write does |
| P12, row 17 | "may differ in that read" becomes "may differ in the read after such a write" | "That read" was the read the old sentence spoke of |
| P12, row 18 | "Shared-object scope" gains a fifth exception, for `InterfaceDhcp.set_interface_dhcp`: a change after which the server would start or stop serving another interface is refused per value, naming it | The rule says that a shared setting is never refused for its reach and names the only exceptions, so by the rule a driver would send what the row refuses. The ground is that of the first exception: the driver's own command would start or stop a service the caller did not name |
| P12, row 22 | `set_interface_dhcp` points to the sentence on a key held twice, and `set_outbound_rules` says the same of its rules | Both call a key given twice a caller error |
| P12, row 23 | `set_uplink_bandwidth`: the no-acknowledgement error is for a limit asked over a held policy of the kind the member writes that states no limit; `0` is sent there. A policy of another function in the slot stays refused per value, naming it. "Shared-object scope" says the same at its first exception. This narrows the row | The content of the first cannot be told as a limit ("Which error"). `0` over it is the removal, which needs no content ("Ambiguous object"). The second is an object of another function that the write would displace, which the first exception already refuses. "A policy that is no limit" fitted both, with two errors |
| P2 | `set_command_authorization`: in the order the login order implies, the local accounts are `LOCAL`, also where the login order holds `ALSO_AFTER_REFUSAL` | That value stands in a login order only, so a login order copied as it is would be refused, and no text said why |
| P12, row 16 | `set_acl`: a non-empty list is written also over a slot that names a missing or empty list, where the read raises; "Which error" gains this stated exception | By the rule a driver would refuse what it cannot read. The caller would then have to remove the binding first, which opens it until the next write, and the same binding is lost. Decided by the maintainer on 2027-01-01, with this implementation |
| P12, row 14 | A filter names a family "by an address or by its protocol" | ICMP and ICMPv6 each name one address family without an address |
| P12, row 26 | `update_server`: an address another held server has is refused as in `add_server` | On a family that cannot hold both, the write would replace the other server's port and secret |
| P4 | `set_bound_list` and `set_acl`: lines that hold different lists, or some a list and others none, are written over by a binding without a *line*; `get_bound_list` calls them no such slot. "Which error" names the exception | `ManagementBinding` says that a write with `None` writes every line; a driver that refuses what its read raises over would break it |
| P3 | `OperatorLogin`: where an order names protocols and never servers, a `ServerById` is refused per value, as a name is | The family has no place for either |
| P9 | `tcpdump`: a `ValueError` where *duration_s* is given for a driver without the parameter, or beside *filters* | The operation would else drop the argument without a word |
| P8 | `update_server(acct_port)` is a recorded exception to rule C4, which asks for the bare enum on a new parameter (`docs/architecture/precise-types-design.md`; `OPEN_VOCABULARY` in `scripts/contract_surface.py`) | A number, or the one value that takes the port away |
| P5 | One family whose page asks for both values: no code path refuses one of the two statements alone; the value is sent and the commit decides | The found state has to be writable again ("Undo"), and a commit is atomic |
| P8 | One family counted as having no accounting port per server has one. `NO_ACCOUNTING` takes it away, and is refused per value where the accounting would go on at the default port. A second one counted so has a port on every server, always, and refuses the value | Pages of the vendors show the statement and its default |
| P2 | One of the two families with "not found" ends the login at a refusal by the server, so `get_login_after_refusal` reads `ENDS`. For the other it stays not found | A page of the vendor says so |

Neutrality evidence of the two corrections of counts, P8 and P2:

- P8: Junos, statement `radius-server (System)`: `accounting-port`, one per server, "Default: 1813". RouterOS, manual
  page "RADIUS": `accounting-port` of a `/radius` entry, "Default: 1813", with no form that leaves it out.
- P2: RouterOS, manual page "RADIUS": "When the server of the first matching entry refuses the user, the router does not
  ask the next entry." The family for which it stays not found is FortiOS.

Where the conditions of round 1 that bind this PR are met:

| Condition | Met in |
| --- | --- |
| C5 | `docs/architecture/precise-types-design.md`, the note of 2027-01-01, item 1: `BgpPeerStatus.remote_as` under the no-period exception |
| C8 | `testoperations.pcap_capture:tcpdump` passes *duration_s* on |
| C9 | The same note, item 2: the consumer check of `MemoryUtilization` |
| C11 | `DeviceLifecycle.finalize_boot` is unchanged; a test pins its text |
| C14 | `PortStatus.list_port_status` is unchanged |
