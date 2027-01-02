# Proposal: settings a router holds on an object the contract already states

| Field | Value |
| --- | --- |
| Date | 2027-01-02 |
| Use case | `router-settings` — maintainer-originated: a test removes an object of a router and puts it back as it was found, or adds one the device accepts |
| Round | 1 |
| Status | under review |

## Summary

Six records state an object and leave out a setting that routers hold on it. A test that changes the object keeps the
setting. A test that removes the object and adds it again loses it: a BGP neighbour comes back without its password and
stays down, and a time server is asked from another address than the far end allows. Two reviewed families cannot add a
VPN hub at all, because the record has no place for an address they require.

| Item | Record | What it gains |
| --- | --- | --- |
| P1 | `RoutedInterface` | the routing instance and the description |
| P2 | `BgpNeighbor`, `BgpPeerGroup` | the password and the description |
| P3 | `NtpServer` | the source of the requests |
| P4 | `SyslogServer` | the source of the messages, and their facility |
| P5 | `VpnHub` | the hub's address inside the overlay |
| P6 | `AaaServerConfig`, `AaaClient` | the source of the requests and the timeout |

Three choices hold for every item:

1. **A field states what the object itself holds.** Some families hold the setting once for the whole device, for an
   instance or for a group. That is another setting, with another reach. A field here neither reports it nor writes it:
   it reads ``None``, and its docstring says that such a setting may decide then ("One meaning", question 12).
2. **``None`` in a request means that the object holds none,** as "`None` in a request" has it, except in P5. A caller
   that leaves the field out takes a held value away. This is why the fields come before 0.14.0: added later, they would
   make an unchanged test remove a value that the driver keeps today.
3. **No read gives ``None`` while the object holds a value the field can state.**

## Items

### P1 — model `RoutedInterface`: the routing instance and the description

- **Item**: P1, model (`RoutedInterface`, two fields more) and capability protocol (docstrings of `RoutedInterfaces`).
- **Need**: `list_interfaces` lists the interfaces of every instance, and one in an instance of its own reads like one
  in the main table. `StaticRoutes.list_vrfs` names the instances, not their members. A logical interface that is
  removed and made again comes back in the main table and without its description. Checked: `SwitchPort.description`
  is the text of a switch port, and a router has no `SwitchPorts`.
- **Proposed design**:

  ```python
  class RoutedInterface:                    # models/switch_routing.py, two fields more
      vrf: str | None = field(default=None, kw_only=True)          # the instance; None = the default one
      description: str | None = field(default=None, kw_only=True)  # None = it holds none
  ```

  *Docstring of `RoutedInterface`*, **added**:

  > *vrf* is the routing instance the interface is in (``docs/archetypes/README.md``, "One meaning of `vrf`"). It is no
  > part of the key, which stays *name*. Where the instance is part of the name the family gives an interface, a *vrf*
  > that contradicts *name* is refused per value.
  >
  > *description* is the free text the device holds on this interface, without a line break; ``""`` is malformed
  > (``ValueError``). Where the device holds one text on the port and one on the logical unit, it is that of the object
  > *name* names. A second text beside it (an alias) has no field, and the driver's docstring names it. A text the
  > device writes by itself where none is configured reads ``None`` where the family's pages give its form.

  *Docstring of `set_interface`*, **added**:

  > A *vrf* other than the held one moves the interface. Many families take the addresses away with the move, and
  > settings no field states. The driver enters again, in the same call, what the device takes away: the addresses as
  > the request states them, and every other setting as held. Where the family's pages or the held configuration show
  > one it cannot enter again, or where the family fixes the instance when the interface is made, the move is refused
  > per value, naming the reason, before anything is sent. On a family without an atomic commit the interface has no
  > address for a moment, which the driver states (``lossy:``). A session over the interface can end; that is the
  > device's reaction.
  >
  > *description* ``None`` takes a held text away. Where another member reports the same text
  > (``SwitchPort.description``, ``LinkAggregationGroup.name`` on some families), the write changes it there too, and
  > the driver's docstring states the shared place (``docs/archetypes/README.md``, "Shared-object scope").

  *Docstring of `RoutedInterfaces`*: "Scope is the default VRF; multi-VRF is deferred (GAPS.md)" becomes "The lists
  cover every routing instance".

- **Mechanism**: `defaulted field`
  `reuse` fails: no member states either value for an interface.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `RoutedInterface`, `RoutedInterfaces`; 14 reference drivers (8 router, 6 switch families). A caller that
  builds the record for an interface in another instance states *vrf*, or moves it to the default one.
- **Neutrality evidence**:

  | | Families |
  | --- | --- |
  | Instance stated on the interface | IOS XE, Catalyst 9300, VRP, Comware, OneOS 6, EOS, AOS-CX, FortiOS (a number), FortiSwitchOS (fixed when made), Meraki MS (as its API states it) |
  | Interface listed in the instance | Junos, EX4400, RouterOS (the first match counts) |
  | Instance is part of the interface's name | SR OS |
  | A move takes the addresses away | on any change: VRP, Comware, OneOS 6 (by a switch that is on by default), EOS; on leaving an instance: AOS-CX; IOS XE and Catalyst 9300 by an extract of the vendor's guide, the page itself not read |
  | Addresses stay | RouterOS. Not found: FortiOS, Junos, EX4400, Meraki MS |
  | One description on the interface | IOS XE, Catalyst 9300, VRP, Comware, OneOS 6, EOS, AOS-CX, SR OS, RouterOS (`comment`) |
  | Two texts | FortiOS and FortiSwitchOS (`alias` beside it); Junos and EX4400 (port and unit) |
  | No text beside the key | Meraki MS: a value is refused |
  | The device writes one by itself | VRP, Comware |

### P2 — models `BgpNeighbor` and `BgpPeerGroup`: the password and the description

- **Item**: P2, model (`BgpNeighbor`, `BgpPeerGroup`, two fields more each; `BgpSetting`, two members more).
- **Need**: a neighbour with a password that is removed and added again stays down, and no member can say why. The
  description is lost the same way. Checked: no other record states either.
- **Proposed design**:

  ```python
  class BgpNeighbor:                        # models/sdwan_appliance.py, two fields more
      password: Secret | None = field(default=None, repr=False, kw_only=True)  # its own; None = it holds none
      description: str | None = field(default=None, kw_only=True)              # its own; None = it holds none

  class BgpPeerGroup:                       # the same two, the group's own
      password: Secret | None = field(default=None, repr=False)
      description: str | None = None

  class BgpSetting(StrEnum):                # two members more
      PASSWORD = "password"
      DESCRIPTION = "description"
  ```

  *Docstring of `BgpNeighbor`*, **added**:

  > *password* is the shared secret of the TCP MD5 signature (RFC 2385) that the neighbour holds itself, in the form the
  > family gives it (``Secret``). *description* is its free text, by the rules of ``RoutedInterface.description``. Both
  > are settings like the three above: ``None`` is "it holds none of its own", a group or the process may give one, and
  > *maybe_inherited* names one the device does not show to be the neighbour's own, also a ``None`` beside which the
  > neighbour may hold a statement that switches the password off.
  >
  > ``None`` in *password* does not say that the session is unprotected: a key chain or TCP-AO has no field here, and
  > the driver's docstring names it (``lossy:``). What the device does with a password beside one is the device's
  > answer.
  >
  > ``UNREADABLE`` in *password* is a stated exception to "Secrets". For a held neighbour whose password reads
  > ``UNREADABLE`` it asks for the password as held, and nothing is sent for it. Where the family can carry out another
  > change in the request only by entering the password again, that change is refused per value, naming the password.
  > For any other neighbour it is a ``ValueError``.
  >
  > ``DEVICE_STORED`` text can be bound to the neighbour or the group it was read from; the driver's docstring says so.
  > A clear password that the driver cannot compare with the stored one is sent again, which can restart the session.
  > Whether a new password takes effect at once is the device's, and a session that stays up does not show that it did.

  *Docstring of `BgpPeerGroup`*: *password* and *description* join the settings of which ``None`` means "the group holds
  none"; the paragraphs on ``UNREADABLE`` and ``DEVICE_STORED`` hold for a group too.

  *`Secret`, and `docs/archetypes/README.md`, "Secrets"*: "malformed on a write (``ValueError``) in every family" gains
  "except where a field's docstring lets it stand for the secret as held (``BgpNeighbor.password``,
  ``BgpPeerGroup.password``)". The reason goes with it: the record is part of a whole-configuration write, so without
  the exception one unreadable password would stop every change of the configuration.

- **Mechanism**: `defaulted field`
  `reuse` fails: `Secret` exists, and no field of a neighbour takes one.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `BgpNeighbor`, `BgpPeerGroup`, `BgpSetting`, `Secret`; 18 reference drivers. A driver that writes a
  whole table never writes a masked text back as the password.
- **Neutrality evidence**:

  | | Families |
  | --- | --- |
  | Password on the neighbour and on a group | IOS XE, Catalyst 9300, VRP, Comware, Junos, EX4400, SR OS, OneOS 6, EOS, AOS-CX; FortiOS and FortiGate from a release after 7.2.0 |
  | On the neighbour only | RouterOS, Meraki MX, Catalyst SD-WAN, Prisma SD-WAN, VeloCloud |
  | On the group only | FortiSwitchOS |
  | Stored text with an input form | Comware, SR OS, EOS, OneOS 6, VRP (one keyword for both forms, so a driver that cannot tell them apart reads ``UNREADABLE``) |
  | Clear by a further command or flag | Junos, RouterOS |
  | Not given | Catalyst SD-WAN. Form not found: FortiOS, FortiSwitchOS, AOS-CX, Meraki MX, Prisma SD-WAN, VeloCloud |
  | A key chain or TCP-AO excludes the password | IOS XE, VRP, Comware, Junos, AOS-CX; on SR OS both are held and the key chain counts |
  | A statement "no password" below a group that has one | EOS |
  | Session after a change | IOS XE: until the hold time ends; VRP: made anew; RouterOS: restarted; AOS-CX: unchanged until cleared; others not found |
  | Description on the neighbour | 16 of 18; not Meraki MX, VeloCloud |

### P3 — model `NtpServer`: the source of the requests

- **Item**: P3, model (`NtpServer`, two fields more).
- **Need**: a time server that is removed and added again is asked from another address. Where the far end or an access
  list expects the old one, it answers no more. Checked: `ProbeConfig` and `FlowExportConfig` have the pair *source*
  and *source_interface* for the same question.
- **Proposed design**:

  ```python
  class NtpServer:                          # models/switch.py, two fields more
      source: str | None = field(default=None, kw_only=True)            # an address of the device
      source_interface: str | None = field(default=None, kw_only=True)  # None = the entry names none
  ```

  > *source* and *source_interface* are the source the server entry itself names for its requests: an address of the
  > device, or the interface whose address they carry. It is not the interface they leave by. ``None`` in both: the
  > entry names none. The device then chooses, or a source it holds for all servers, for an instance or for several
  > services decides; no member reads that one, and the driver's docstring names it (``lossy:``). A family that has no
  > source on the entry reads ``None`` and refuses a value per value. Both together are refused on a family that holds
  > one of them, and a form it does not have is refused per value, naming the other. A read gives the form the device
  > holds and derives neither from the other. Another source on a held server edits that entry. Whether the source is in
  > use (its interface down or without an address) is not reported.

- **Mechanism**: `defaulted field`
  `reuse` fails: no field of the entry states it.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `NtpServer`; 19 reference drivers, 13 of which read ``None`` and refuse.
- **Neutrality evidence**: on the entry, interface only: IOS XE (and Catalyst), VRP, Comware. On the entry, either: EOS,
  OneOS 6. On the whole client only: Junos, FortiOS, FortiSwitchOS, prplOS. In a setting shared with other services:
  SR OS, AOS-CX. None: RouterOS, Omada, OpenWrt, RDK-B, FRITZ!OS. IOS XE, VRP, Comware and EOS have both levels, and the
  entry wins.

### P4 — model `SyslogServer`: the source and the facility

- **Item**: P4, model (`SyslogServer`, three fields more).
- **Need**: as P3 for the source. The facility tells a collector where to file a message. A destination that is removed
  and added again comes back with another one; where a family's line requires a facility, the driver chooses it and no
  read shows which. Checked: *roles* and *other_messages* select messages. On one family a word of *other_messages* is
  a facility, and it says which messages go, not what they carry.
- **Proposed design**:

  ```python
  class SyslogServer:                       # models/syslog.py, three fields more
      source: str | None = field(default=None, kw_only=True)
      source_interface: str | None = field(default=None, kw_only=True)
      facility: int | None = field(default=None, kw_only=True)  # 0 to 23 (RFC 5424); None = the entry states none
  ```

  > *source* and *source_interface* are by the rules of ``NtpServer``, for the messages to this destination.
  >
  > *facility* is the facility number (RFC 5424, 0 to 23) that the destination's entry puts on every message it sends.
  > It selects nothing: which messages go is *roles* and *other_messages*. A number, since vendors give one name to
  > different numbers; a number outside the range is a ``ValueError``, and one the family has no word for is refused per
  > value. ``None``: the entry states none, and each message carries its own facility or the one the device holds for
  > all destinations, which no member reads. A family that holds no facility on the entry reads ``None`` and refuses a
  > value per value.
  >
  > On a family whose entry always holds a facility, a read gives it, the default included, and ``None`` in a request
  > asks for the default its documentation gives, or, where the line requires one and the documentation gives none, for
  > the number the driver's docstring states. The read then gives that number (a stated exception to "Reads back").

- **Mechanism**: `defaulted field`
  `reuse` fails: no field states either; a facility in *other_messages* would be a selection.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `SyslogServer`; 24 reference drivers.
- **Neutrality evidence**:

  | | Source | Facility put on the messages |
  | --- | --- | --- |
  | On the entry | address: FortiOS, FortiGate, FortiSwitchOS, RouterOS (router and gateway); interface: OneOS 6, Catalyst SD-WAN, Prisma SD-WAN, VeloCloud; on the entry and the device: Comware (the entry wins), Junos, EX | VRP, Comware, Junos, EX, SR OS, FortiOS, FortiGate, FortiSwitchOS, RouterOS (twice), OneOS 6 (required) |
  | On the device, an instance or a segment | IOS XE, Catalyst, EOS, VRP; in a setting per application: SR OS, AOS-CX | IOS XE, Catalyst, EOS, AOS-CX; VeloCloud |
  | None found | Meraki MS and MX, Omada, OpenWrt, RDK-B, prplOS | the same, Catalyst SD-WAN, Prisma SD-WAN |

  Names: `cron` is 9 on RouterOS and 15 on EOS and OneOS 6. Default: `local7` on VRP, Comware, SR OS and the three
  Fortinet drivers; `daemon` on RouterOS; each message's own on Junos; none on OneOS 6.

### P5 — model `VpnHub`: the hub's address inside the overlay

- **Item**: P5, model (`VpnHub`, one field more).
- **Need**: a spoke of two families registers with the hub's tunnel address, paired with its outer address, and the line
  is refused without it. `VpnHub.name` is one text, so a test can keep or remove such a hub and never add one the driver
  does not already know. A third family holds the same pair, and a read has no place for its second half. Checked:
  `VpnPeerStatus` describes a session, not the configuration.
- **Proposed design**:

  ```python
  class VpnHub:                             # models/sdwan_appliance.py, one field more
      tunnel_address: str | None = field(default=None, kw_only=True)  # the hub's address inside the overlay
  ```

  > *tunnel_address* is the hub's own address inside the overlay, where the hub's entry on this device holds one beside
  > the address it is reached at. ``None`` on a read: the entry holds none. It is an address; anything else is a
  > ``ValueError``.
  >
  > ``None`` in a request makes no statement. A held hub keeps its address. A new hub gets the one the driver knows for
  > *name*; where the family requires one and the driver knows none, the hub is refused per value, naming this field. An
  > address that contradicts the one the driver knows for *name* is refused per value. A family whose entry has no such
  > address refuses a value per value.
  >
  > *name* and *tunnel_address* together identify a hub: one hub address reached at two outer addresses is two entries,
  > and so is one outer address with two tunnel addresses. The same two twice in a request is a ``ValueError``. ``None``
  > beside a *name* that two held entries carry is refused per value, naming their addresses ("Nothing picked").

- **Mechanism**: `defaulted field`
  `reuse` fails: a pair in *name* would break the one namespace with `VpnPeerStatus.name`.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `VpnHub`; 11 reference drivers with hubs, 3 of which hold the address. The IOS XE driver then reads a
  hub given as a pair, over which its read raises today.
- **Neutrality evidence**: required: VRP (`nhrp entry`, one line), OneOS 6 (`nhs` and `map`, two lines). Held, not
  required: IOS XE (`ip nhrp nhs … nbma …`; its dynamic form holds the outer address only). On another object than the
  hub's entry, so not this field: FortiOS and FortiGate (the tunnel interface), SR OS (the tunnel). Outer address or a
  name only: Junos, RouterOS. A server that hands out the hubs, in place of a hub: Comware. An identifier of the
  controller: Meraki MX, Catalyst SD-WAN, VeloCloud. No hub list: Prisma SD-WAN. One tunnel address at several outer
  addresses: IOS XE (the vendor's data model); one outer address with several tunnel addresses: VRP.

### P6 — model `AaaServerConfig`, capability `AaaClient`: the source and the timeout

- **Item**: P6, model (`AaaServerConfig`, three fields more) and capability protocol (`add_server`, `update_server`,
  three arguments more each; `NoOwnSetting`, new).
- **Need**: as P3, with a harder result: a login server that answers only the old address refuses every operator. A held
  timeout is lost the same way. Checked: no member states either.
- **Proposed design**:

  ```python
  class NoOwnSetting(Enum):                 # aaa_client.py
      NO_OWN_SETTING = "no_own_setting"

  NO_OWN_SETTING: Final = NoOwnSetting.NO_OWN_SETTING

  class AaaServerConfig:                    # models/radius.py, three fields more
      source: str | None = field(default=None, kw_only=True)
      source_interface: str | None = field(default=None, kw_only=True)
      timeout_ms: int | None = field(default=None, kw_only=True)

  def add_server(..., *, source: str | None = None, source_interface: str | None = None,
                 timeout_ms: int | None = None) -> None: ...
  def update_server(..., *, source: str | NoOwnSetting | None = None,
                    source_interface: str | NoOwnSetting | None = None,
                    timeout_ms: int | NoOwnSetting | None = None) -> None: ...
  ```

  *Docstring of `AaaServerConfig`*, **added**:

  > *source*, *source_interface* and *timeout_ms* are settings of the server's own entry, or of the named object it is
  > kept in (a template, a scheme, an entry with several servers). There they are shared: a write changes the other
  > servers too, every one of them reads the new value, and the driver's docstring states it
  > (``docs/archetypes/README.md``, "Shared-object scope"). A value held by a server group that only refers to the
  > server, by an instance, by the protocol or by the device is not reported here: the fields read ``None``, and the
  > driver's docstring names the setting that decides then (``lossy:``).
  >
  > *source* and *source_interface* are by the rules of ``NtpServer``, for authentication; a separate one for accounting
  > has no field. *timeout_ms* is how long the device waits for the answer to one request before it sends it again or
  > turns to the next server, in milliseconds. ``None``: the entry holds none. On a family whose entry always holds a
  > timeout a read gives it, the default included.

  *`add_server`*, **added**:

  > *source*, *source_interface* and *timeout_ms* are as in ``AaaServerConfig``; with ``None`` the driver sends none,
  > and never a default of its own. A family that counts whole seconds refuses another timeout per value. A family
  > without the setting on the server refuses a value per value. 0 or less is a ``ValueError``.

  *`update_server`*, **added**:

  > ``None`` changes nothing. ``NO_OWN_SETTING`` takes the server's own value away; where the entry always holds a
  > timeout, it sets the documented default. A *source_interface* takes the place of a held *source*, and the other way
  > round, on a family that holds one of them. Where the family enters the whole server line again for a change, the
  > driver carries the source and the timeout, and a setting no field states, into it.

  `NoOwnSetting` beside ``str`` and ``int`` is an exception to rule C4, as *acct_port* is, and is recorded in
  `docs/architecture/precise-types-design.md` and in `OPEN_VOCABULARY`.

- **Mechanism**: `extend`
  The fields alone would be a `defaulted field`, but a found server is put back through `add_server`, which takes
  arguments. ``None`` is taken in `update_server`, where it changes nothing.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `AaaServerConfig`, `AaaClient`; 15 reference drivers, for 19 device families.
- **Neutrality evidence**:

  | | Source | Timeout |
  | --- | --- | --- |
  | On the server or its entry | RADIUS: Junos, EX (2), VRP, FortiOS, FortiSwitchOS, RouterOS, OneOS 6. TACACS+: 6 families | RADIUS: IOS XE, Catalyst (2), EOS (2), AOS-CX, each with a value for all servers behind it; Junos, EX (2), FortiOS, RouterOS, OneOS 6. TACACS+: the same without FortiOS and RouterOS |
  | On a template or scheme | Comware; VRP for TACACS+ | VRP, Comware |
  | On a group, an instance, the protocol or the device | IOS XE, Catalyst (2), EOS (2), AOS-CX, SR OS, Meraki (2) | SR OS, FortiSwitchOS; FortiOS for TACACS+ |
  | None | Omada | Meraki (2), Omada |

  The source is an address only on nine families, an interface only on six, either on three. The timeout is in whole
  seconds everywhere but on RouterOS, whose default is 1100 ms.

## Verification

- Contract tests pin each field, its type, its default and its docstring, and that a record built as before equals one
  with the fields left at their defaults.
- Each reference driver gets, per field: the read of a held value, the write, the write back that sends nothing, the
  removal, and the refusal where the family has no form. A removed and added object reads as it was found.
- P1: on each family that takes addresses away with a move, a move that keeps them, and one that is refused over a
  setting the driver cannot enter again.
- P2: a configuration with an ``UNREADABLE`` password is changed elsewhere and written; the password is not sent.

## Out of scope

- **The number of retransmissions of a login server.** One number has two meanings: 3 is four requests on some families
  and three on others, and for three families no page says which. A field would need a count with one meaning, which
  cannot be filled there. No test needs it yet. To `GAPS.md`.
- **A source, a facility or a timeout held for the whole device, an instance, a group or several services.** It is a
  setting of another object, with its own pair of members when a test needs it. To `GAPS.md`.
- **A password on the whole BGP process, or on a range of accepted neighbours** (`BgpNeighborRange`), and a key chain or
  TCP-AO. To `GAPS.md`.
- **Multicast, priority and cluster of a hub**; timers, communities and stored routes of a neighbour; IPv6 addresses of
  an interface; where an interface gets an address at run time.

## Release and migration

All six items land in 0.14.0.

- *Breaking for driver authors*: P6, the three arguments; for all items, the fields to read and to write. Migration:
  accept the arguments; report what the object holds; refuse a value the family has no form for.
- *Consumer action*, P1 to P4: a test that builds a record by hand for an object that holds one of these values, and
  leaves the field out, takes the value away: an interface leaves its instance, a neighbour loses its password.
  Migration: start from the record the read gives (`dataclasses.replace`), or state the value.
- *Consumer action*, all items: a record that is compared with one built by hand can differ by the new fields.
- `GAPS.md`, 2026-06-14 (`Vrf`), closes for `RoutedInterfaces`; the entries named above are added.
