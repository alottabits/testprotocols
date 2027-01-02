# Proposal: settings a router holds on an object the contract already states

| Field | Value |
| --- | --- |
| Date | 2027-01-02 |
| Use case | `router-settings` — maintainer-originated: a test removes an object of a router and puts it back as it was found, or adds one the device accepts |
| Round | 3 |
| Status | `accepted with conditions` |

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
| P5 | `VpnHub`, `VpnPeerStatus` | the hub's address inside the overlay |
| P6 | `AaaServerConfig`, `AaaClient` | the source of the requests and the timeout |

Three choices hold for every item:

1. **A field states what the object's own entry holds, or the named container the object is kept in** (P6: a template, a
   scheme). Where a family holds the setting for the whole device, an instance, a segment, several services, or a group
   that only refers to the object, it is a setting of another object. A field here neither reports nor writes that one:
   it reads ``None``, a value is refused per value, and the docstring says that such a setting may decide then. The
   instance an interface is in (P1) is no such setting: it says where the interface itself is, also where the instance
   lists it.
2. **``None`` in a request means that the object holds none,** as "`None` in a request" has it, except in
   `update_server` (P6). A caller that leaves the field out takes a held value away. This is why the fields come before
   0.14.0: added later, they would make an unchanged test remove a value that the driver keeps today.
3. **No read gives ``None`` while the object holds a value the field can state.** A value the record cannot state makes
   the read raise, naming it ("Own state", its last sentence; "Ambiguous object").

P3 and P5 are held on the entry by fewer than half of the drivers. They are fields all the same: two families or more
hold the value, no read reports it, and the others read ``None`` (question 12, *Visibility*).

The first choice needs a sentence in `docs/archetypes/README.md`, "Shared-object scope", **added**:

> A field whose docstring says that it states only what the entry itself holds is not a shared setting where the device
> holds the value on another object: a value is refused per value, naming where the device holds it. *Why:* a family can
> hold both, and the entry would else read a value it does not hold.

## Decisions of the maintainer

Taken on 2027-01-02, on the draft of this text:

1. A field covers only what the object's own entry holds. A value the device holds elsewhere for another function gets
   its own member to read it and its own to write it.
2. One member for one device object is preferred, not required. Several members may address the values of one device
   object where that makes them more portable, and their overlap is kept to a minimum, preferably none.
3. One overlap stays: the description of an interface (P1) is the text that `SwitchPort.description` reports for a
   routed port, and `LinkAggregationGroup.name` for an aggregate, on some families. Each member reads and writes it,
   and the docstrings say so. The other way, a field that only reads there, would refuse on one interface what it
   writes on another.

The `feat:` PR records decisions 2 and 3 in `GAPS.md`, as an update of 2026-12-25 (settings two functions reach), with
the interface description as its row.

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
  > that contradicts *name* is refused per value, and a part of the name that is no instance reads ``None``. Where a
  > service that ``list_interface_services`` lists is a routing instance, both reads give the same membership, also
  > after a move. Where the family keeps no object for an instance (a number on the interface), none can be missing: a
  > number is written as given. Elsewhere the instance must exist; no write here creates one.
  >
  > *description* is the free text the device holds on this interface; ``""`` is malformed (``ValueError``). Where the
  > device holds one text on the port and one on the logical unit, it is that of the object *name* names. A second text
  > beside it (an alias) has no field, and the driver's docstring names it. A text the device writes by itself where
  > none is configured reads ``None`` where the family's pages give its form, and that text in a request is then refused
  > per value, pointing to ``None``; elsewhere it reads as text, also after a write of ``None`` (a stated exception to
  > "Reads back").

  *Docstring of `set_interface`*, **added**:

  > A *vrf* other than the held one moves the interface. Many families take the addresses away with the move, and
  > settings no field states. The driver enters again, in the same call, the addresses as the request states them, and
  > every other setting the interface held before the move that the family's pages do not say stays; it reads them
  > before the move. Where the family's pages show that one cannot be entered again in the new instance, or the family
  > fixes the instance when the interface is made, the move is refused per value, naming the setting, before anything is
  > sent; removing the interface and adding it is the way out, where it can be removed. Where the family documents a way
  > to make the move in one step (a commit, a configuration session), the driver uses it; elsewhere the interface has no
  > address for a moment, which the driver states (``lossy:``). A session over the interface can end; that is the
  > device's reaction.
  >
  > *description* ``None`` takes a held text away. Where another member reports the same text
  > (``SwitchPort.description``, ``LinkAggregationGroup.name`` on some families), the write changes it there too, and
  > the driver's docstring states the shared place (``docs/archetypes/README.md``, "Shared-object scope").

  *Docstring of `remove_interface`*, **added**:

  > The removal takes the interface's place in its routing instance with it, also where the instance lists its
  > interfaces.
  >
  > (in the list of what the contract can put on an interface) The instance and the description:
  > ``RoutedInterfaces.set_interface`` with *vrf* or *description* ``None``.

  *Docstring of `RoutedInterfaces`*: "Scope is the default VRF; multi-VRF is deferred (GAPS.md)" becomes "The lists
  cover every routing instance".

  This ends "Scope — default VRF only" of `docs/architecture/l3-switch-protocol-design.md` for `RoutedInterfaces`, which
  its delta of 2026-12-27 still keeps, and `GAPS.md`, 2026-06-14 (`Vrf`). That entry waits for a test over several
  instances. The reason here is another one and enough by itself: the list already holds the interfaces of every
  instance, and a reader cannot tell. The `feat:` PR adds the delta to the L3-switch and the managed-router design.

- **Mechanism**: `defaulted field`
  `reuse` fails: no member states either value for an interface.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `RoutedInterface`, `RoutedInterfaces`; 14 reference drivers (8 router, 6 switch families). A caller that
  builds the record for an interface in another instance states *vrf*, or moves it to the default one.
- **Neutrality evidence**:

  | | Families |
  | --- | --- |
  | Instance stated on the interface | IOS XE, Catalyst 9300, VRP, Comware, OneOS 6, EOS, AOS-CX, FortiOS (a number), FortiSwitchOS (fixed when made), Meraki MS (in the API, for another operating system than the reviewed model's; not found for that model) |
  | Interface listed in the instance | Junos, EX4400, RouterOS (the first match counts) |
  | Instance is part of the interface's name | SR OS |
  | A move takes the addresses away | on any change: VRP, Comware, OneOS 6 (by a switch that is on by default), EOS; on leaving an instance: AOS-CX (by the command line; for entering one, and for the REST form, not found); IOS XE and Catalyst 9300 by an extract of the vendor's guide, the page itself not read |
  | Addresses stay | RouterOS. Not found: FortiOS, Junos, EX4400, Meraki MS |
  | One description on the interface | IOS XE, Catalyst 9300, VRP, Comware, OneOS 6, EOS, AOS-CX, SR OS, RouterOS (`comment`) |
  | Two texts | FortiOS and FortiSwitchOS (`alias` beside it); Junos and EX4400 (port and unit) |
  | No text beside the key | Meraki MS: a value is refused |
  | The device writes one by itself | VRP, Comware |
  | Refuses `RoutedInterfaces` whole | UniFi Pro Max |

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
  > *maybe_inherited* names one the device does not show to be the neighbour's own.
  >
  > A read gives ``None`` in *password* only where the device shows that the neighbour holds none of its own.
  > ``UNREADABLE`` says only that the read gives no form a write can take. It does not say that a password is held: a
  > device that leaves the password out of its reply without a word reads ``UNREADABLE`` too. ``None`` in a request
  > takes the neighbour's own away. ``None`` in *description* sends nothing where the held neighbour's *maybe_inherited*
  > names it and the read gave ``None``.
  >
  > Two held states the record cannot state: a statement of the neighbour that it has no password although its group has
  > one, and a password that a field beside it holds switched off. The read raises the no-acknowledgement error, naming
  > the neighbour ("Own state", "Ambiguous object"), and so does a write that would keep or change that neighbour. It
  > can still be removed.
  >
  > ``None`` in *password* does not say that the session is unprotected: a key chain or TCP-AO has no field here, and
  > the driver's docstring names it (``lossy:``). Where writing a password would take the place of such a statement, the
  > write is refused per value, naming it. Elsewhere it is sent, and the device answers.
  >
  > ``UNREADABLE`` in *password* is a stated exception to "Secrets". For a held neighbour whose password reads
  > ``UNREADABLE`` it asks for the password as held, and nothing is sent for it. Where the family can carry out another
  > change in the request only by entering the password again, that change is refused per value, naming the password.
  > For any other neighbour it is a ``ValueError``: the caller supplies the password.
  >
  > ``DEVICE_STORED`` text can be bound to the neighbour or the group it was read from; the driver's docstring says so.
  > A ``CLEAR`` password is written in the family's form that leaves it clear, where it has one, so that it reads back
  > as written; elsewhere the device stores it in its own form and the read gives that. A clear password that the driver
  > cannot compare with the stored one is sent again, which can restart the session. Whether a new password takes effect
  > at once is the device's, and a session that stays up does not show that it did.

  *Docstring of `BgpPeerGroup`*: *password* and *description* join the settings of which ``None`` means "the group holds
  none"; what *password* ``None``, ``UNREADABLE`` and ``DEVICE_STORED`` say of a neighbour holds for a group in the same
  words.

  *First line of the docstring of `BgpNeighbor`*: "timers/auth/multihop" becomes "timers/multihop".

  *`Secret`, and `docs/archetypes/README.md`, "Secrets"*: "malformed on a write (``ValueError``) in every family" gains
  "except where a field's docstring lets it stand for the secret as held (``BgpNeighbor.password``,
  ``BgpPeerGroup.password``)". The reason goes with it: the record is part of a whole-configuration write, so without
  the exception one unreadable password would stop every change of the configuration.

  The same rule, and the docstring of `Secret`, allow ``DEVICE_STORED`` "only where its documented command syntax has an
  input form for stored text". **Added**: "or where a device check showed that the device takes its printed line back as
  stored text: the line entered again prints unchanged and still holds the first secret. The driver's `source:` line
  names the check and the release." *Why:* the rule keeps a stored text from being written as a new secret, and such a
  check proves that it is not.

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
  | Stored text with an input form | Comware, SR OS, EOS; OneOS 6 (a type number beside the text: one for clear text to be stored, another for text already stored); VRP (clear, or stored by a keyword that takes both forms, which the page tells apart by length only: a device check) |
  | Clear, as entered | OneOS 6, where the line has no type number |
  | Clear, or stored by a device-wide switch | IOS XE, Catalyst 9300. Stored, the line prints as `password 7 <text>`. No page gives it as an input form; a device (IOS XE 26.02.01, neighbour shut down) took the printed line back, printed it again unchanged, and the text still decoded to the first password |
  | Clear by a further command or flag | Junos, EX4400, RouterOS (left out of the reply for a user without the right) |
  | Not given | Catalyst SD-WAN. Form not found: FortiOS, FortiGate, FortiSwitchOS, AOS-CX, Meraki MX, Prisma SD-WAN, VeloCloud |
  | A password can be held switched off | Prisma SD-WAN, VeloCloud (concluded from their two fields; no page says so) |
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
  >
  > *source_interface* is the interface's name as ``RoutedInterfaces`` lists it, on a read and in a request, also where
  > the device spells it otherwise in this entry. A name that list does not hold reads as the device prints it.
  >
  > An unspecified address (``0.0.0.0``, ``::``) that the device shows where no source is set reads ``None``. In a
  > request it is a ``ValueError``, and so is an empty or blank *source_interface*.

- **Mechanism**: `defaulted field`
  `reuse` fails: no field of the entry states it.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `NtpServer`; 19 reference drivers, 13 of which read ``None`` and refuse.
- **Neutrality evidence**: on the entry, interface only: IOS XE (and Catalyst), VRP, Comware. On the entry, either: EOS,
  OneOS 6. On the whole client only: Junos, FortiOS, FortiSwitchOS, prplOS. In a setting shared with other services: SR
  OS, AOS-CX. None in the management interface the driver uses: RouterOS, Omada, OpenWrt, RDK-B, FRITZ!OS. IOS XE, VRP,
  Comware and EOS have both levels, and the entry wins.

### P4 — model `SyslogServer`: the source and the facility

- **Item**: P4, model (`SyslogServer`, three fields more) and capability protocol (docstring of `SyslogConfig`).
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
  > value. Whether it is in use is not reported.
  >
  > The number of a word is the one the family's documentation gives, or the one RFC 5424 gives where the word is that
  > RFC's own (``local0`` to ``local7``); the driver lists each word with its source. A held word that neither settles
  > makes the read raise the no-acknowledgement error, naming the entry and the word; its number in a request is refused
  > per value.
  >
  > ``None``: the entry, as the device shows it, states none. Each message then carries its own facility, the one the
  > device holds for all destinations, or the family's default, and the driver's docstring says which (``lossy:``).
  > Where the device shows a facility on every entry, the read gives it, the default included. A family that holds no
  > facility on the entry reads ``None`` and refuses a value per value.
  >
  > ``None`` in a request leaves the entry without a statement of its own. Where the line requires one, the driver sends
  > the documented default, or, where there is none, the number its docstring states. Where the device then shows a
  > number, the read gives it (a stated exception to "Reads back").

  *Docstring of `set_syslog_servers`*: of the settings a kept destination keeps, "its facility, severity, source and
  message format" becomes "its severity and message format".

- **Mechanism**: `defaulted field`
  `reuse` fails: no field states either; a facility in *other_messages* would be a selection.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `SyslogServer`, `SyslogConfig`; 24 reference drivers.
- **Neutrality evidence**:

  | | Source | Facility put on the messages |
  | --- | --- | --- |
  | On the entry | address: FortiOS and FortiGate (an interface too in 7.6), FortiSwitchOS, RouterOS (router and gateway); interface: OneOS 6, Catalyst SD-WAN, Prisma SD-WAN, VeloCloud; on the entry and the device: Comware (the entry wins), Junos, EX (which wins: not found) | VRP, Comware, Junos, EX, SR OS, FortiOS, FortiGate, FortiSwitchOS, RouterOS (twice), OneOS 6 (required) |
  | On the device, an instance or a segment | IOS XE, Catalyst, EOS, VRP; in a setting per application: SR OS, AOS-CX | IOS XE, Catalyst, EOS, AOS-CX; VeloCloud |
  | None found | Meraki MS and MX, Omada, OpenWrt, RDK-B, prplOS | the same, Catalyst SD-WAN, Prisma SD-WAN |

  Names: `cron` is 9 on RouterOS and 15 on EOS and OneOS 6. SR OS, FortiOS, FortiGate and FortiSwitchOS print words
  without numbers; of those, RFC 5424 itself has only `local0` to `local7`. Default: `local7` on VRP, Comware, SR OS and
  the three Fortinet drivers; `daemon` on RouterOS; each message's own on Junos; none on OneOS 6.

### P5 — model `VpnHub`: the hub's address inside the overlay

- **Item**: P5, model (`VpnHub`, `VpnPeerStatus`, one field more each).
- **Need**: a spoke of two families registers with the hub's tunnel address, paired with its outer address, and the
  line is refused without it. `VpnHub.name` is one text, so a test can keep or remove such a hub and never add one the
  driver does not already know. A third family holds the same pair, and a read has no place for its second half.
  Checked: `VpnPeerStatus` describes a session, not the configuration; on the same families it leaves out the tunnel
  address the device prints for it.
- **Proposed design**:

  ```python
  class VpnHub:                             # models/sdwan_appliance.py, one field more
      tunnel_address: str | None = field(default=None, kw_only=True)  # the hub's address inside the overlay

  class VpnPeerStatus:                      # one field more, and part of the record's key
      tunnel_address: str | None = field(default=None, kw_only=True)  # the far end's address inside the overlay
  ```

  *Docstring of `VpnHub`*: its first sentence on ``name`` gains "except as stated for *tunnel_address*". **Added**:

  > *tunnel_address* is the hub's own address inside the overlay, where the hub's entry on this device holds one beside
  > the address it is reached at. ``None`` on a read: the entry holds none. It is an address; anything else is a
  > ``ValueError``.
  >
  > On a family whose entry holds a tunnel address, *name* is always the address or host name the hub is reached at, as
  > the entry holds it, never a name of the test bed: the two fields are the whole entry, and a hub needs no other
  > source. On every other family *name* is as before. The driver's docstring says which.
  >
  > ``None`` in a request asks for an entry that holds none, as on a read. A family that requires one refuses it per
  > value, naming this field; a family whose entry has no such address refuses a value per value.
  >
  > *name* and *tunnel_address* together identify a hub, ``None`` included: one hub address reached at two outer
  > addresses is two entries, and so is one outer address with two tunnel addresses. The same two twice in a request is
  > a ``ValueError``. A request that gives a held hub another tunnel address, or ``None``, takes the held entry away and
  > makes the one it names.

  *Docstring of `VpnPeerStatus`*, **added**:

  > *tunnel_address* is the far end's address inside the overlay, as the device prints it for the session; ``None``: the
  > record names none. It joins the record's key: ``(kind, name, uplink, remote_device, remote_transport,
  > tunnel_address)``. On a ``VpnPeerKind.SITE`` record *name* and *tunnel_address* are those of the hub's entry, where
  > that holds the address; the driver finds the entry by the addresses the device prints, so a hub held by host name
  > keeps that name here. Where two held entries answer to one session, the read raises the no-acknowledgement error,
  > naming them ("Ambiguous object"). Two sessions that differ in this address are two records, also where they differ
  > in address family.
  >
  > Where the hub's entry holds no tunnel address, the session still carries the one the device prints: the session
  > then belongs to the hub of its *name*, and the address is the session's alone.

  *Docstring of `SiteToSiteVpn.reset_tunnel`*, **added**:

  > A name that several hubs carry resets the sessions of each of them.

- **Mechanism**: `defaulted field`
  `reuse` fails: a pair in *name* would break the one namespace with `VpnPeerStatus.name`.

  The released *name* changes at once, without a period, on the families whose entry holds a tunnel address ("Change
  at once", first ground): a name of the test bed and an outer address cannot share one field with one meaning.
  Consumer check: no `testoperations` operation builds a `VpnHub`. `verify_home` reads the sessions, and its
  deprecated `HomeDetails.peer_states` maps a name to the state its records share. Two hubs of one *name* then are one
  entry, and none where their states differ. That is what the field already says of a name with several records, so
  its code and its rule stay; `peers` holds every record. The `feat:` PR adds to its docstring that such records can
  be those of two hubs.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `VpnHub`, `VpnPeerStatus`, `SiteToSiteVpn`; 11 reference drivers with hubs, 3 of which hold the address.
  Two of the three stop naming hubs by the test bed's name. One router driver then reads a hub given as a pair, over
  which its read raises today.
- **Neutrality evidence**: required: VRP (`nhrp entry`, one line), OneOS 6 (`nhs` and `map`, two lines). Held, not
  required: IOS XE (`ip nhrp nhs … nbma …`, or `ip nhrp map` beside `ip nhrp nhs`; its dynamic form holds the outer
  address only). On another object than the hub's entry, so not this field: FortiOS and FortiGate (the tunnel
  interface), SR OS (the tunnel). Outer address or a name only: Junos, RouterOS. A server that hands out the hubs, in
  place of a hub: Comware. An identifier of the controller: Meraki MX, Catalyst SD-WAN, VeloCloud. No hub list: Prisma
  SD-WAN. One tunnel address at several outer addresses: IOS XE (the vendor's data model); one outer address with
  several tunnel addresses: VRP, on two tunnel interfaces; within one interface not found.
  The session read prints the tunnel address beside the outer one: IOS XE (`show dmvpn detail`), VRP (`display nhrp peer
  all`), OneOS 6 (`show nhrp forwarding statistics`), Comware (`display advpn session`).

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
  > turns to the next server, in milliseconds. ``None``: the entry, as the device shows it, states none; a value behind
  > it or the family's default applies, and the driver's docstring says which. Where the device shows a timeout on every
  > entry, the read gives it, the default included, also for a server added with ``None`` (a stated exception to "Reads
  > back").

  *`add_server`*, **added**:

  > *source*, *source_interface* and *timeout_ms* are as in ``AaaServerConfig``; with ``None`` the driver sends none,
  > and never a default of its own. A family that counts whole seconds refuses another timeout per value. A family
  > without the setting on the server refuses a value per value. 0 or less is a ``ValueError``.

  *`update_server`*, **added**:

  > ``None`` changes nothing. ``NO_OWN_SETTING`` takes the server's own value away; where the entry always holds a
  > timeout, it sets the documented default, or is refused per value where none is documented (``NO_ACCOUNTING`` is
  > refused there, since no port means "none"; a default timeout is what a server without its own has). A
  > *source_interface* takes the place of a held *source*, and the other way round, on a family that holds one of them.
  > Where the family enters the whole server line again for a change, the driver carries the source and the timeout, and
  > a setting no field states, into it.
  >
  > On a *protocol* change the source and the timeout are carried into the new entry. One it cannot hold is refused per
  > value, naming it, unless the call gives ``NO_OWN_SETTING`` or another value for it. A setting no field states goes
  > with the old entry, and the driver's docstring names it.

  `NoOwnSetting` beside ``str`` and ``int`` is an exception to rule C4, as *acct_port* is, and is recorded in
  `docs/architecture/precise-types-design.md` and in `OPEN_VOCABULARY`.

  `docs/archetypes/README.md`, "Reads back": the list of stated exceptions gains the facility (P4), the timeout (P6) and
  a description the device writes by itself (P1).

- **Mechanism**: `extend`
  The fields alone would be a `defaulted field`, but a found server is put back through `add_server`, which takes
  arguments. ``None`` is taken in `update_server`, where it changes nothing.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `AaaServerConfig`, `AaaClient`; 15 reference drivers, for 19 device families.
- **Neutrality evidence**:

  | | Source | Timeout |
  | --- | --- | --- |
  | On the server or its entry | RADIUS: Junos, EX (2), VRP, FortiOS, FortiSwitchOS, RouterOS, OneOS 6. TACACS+: Junos, EX (2), FortiOS, FortiSwitchOS, OneOS 6 | RADIUS: IOS XE, Catalyst (2), EOS (2), AOS-CX, each with a value for all servers behind it (EOS: from a listing, the page not read); Junos, EX (2), FortiOS, RouterOS, OneOS 6. TACACS+: the same without FortiOS and RouterOS |
  | On a template or scheme | Comware; VRP for TACACS+ | VRP, Comware |
  | On a group, an instance, the protocol or the device | IOS XE, Catalyst (2), EOS (2), AOS-CX, SR OS, Meraki (2) | SR OS, FortiSwitchOS; FortiOS for TACACS+ |
  | None | Omada | Meraki (2), Omada |

  The source is an address only on nine families, an interface only on six, either on three. The timeout is in whole
  seconds everywhere but on RouterOS, whose default is 1100 ms.

## Verification

- Contract tests pin each field, its type, its default and its docstring, and that a record built as before equals one
  with the fields left at their defaults.
- Before the `feat:` PR merges, every reference driver that reaches a changed member implements each field of it: it
  reads the held value, writes it and takes it away, or refuses a value per value where the family has no form on the
  object. That is P1 on 14 drivers, P2 on 18, P3 on 19, P4 on 24, P5 on 13 (11 of them with hubs) and P6 on 15. Each
  has the plugin driver shape and acknowledges every call: the device's own reply is checked, a rejection raises, and
  no state is read back after a write (`docs/archetypes/README.md`, "The reference corpus").
- Its tests cover, per field: the read of a held value, the write, the write back that sends nothing, the removal, and
  the refusal. A removed and added object reads as it was found, except for a secret that reads ``UNREADABLE``.
- P1: on each family that takes addresses away with a move, a move that keeps them, and one that is refused over a
  setting the driver cannot enter again.
- P5: on the family whose entry can hold either form, a found hub with the outer address alone is replaced by one with
  both, and the found list written back makes the first form again.
- P2: a configuration with an ``UNREADABLE`` password is changed elsewhere and written; the password is not sent. A
  neighbour with one of the two states the record cannot state makes the read raise, and can be removed.
- P2, one device check is open, on the family that takes clear and stored text behind one keyword: whether stored text
  is taken as stored ("Neutrality evidence"). Until it is done, the driver reads such a password as ``UNREADABLE``
  ("Secrets": stored text needs a proven input form). A neighbour that is changed keeps it; one that is removed comes
  back only with a password the caller supplies. The other check of the draft is done: the printed line is an input
  form. The Catalyst 9300 driver cites the same device check, as it runs the same operating system.
- P2: where a line without a type marker holds the password in clear, it reads ``CLEAR``, and ``CLEAR`` is written
  without one.
- P3, P4, P6: a source interface that the entry spells otherwise than the interface list reads by the name of the list,
  and the record written back sends nothing.

## Out of scope

- **The number of retransmissions of a login server.** One number has two meanings: 3 is four requests on some families
  and three on others, and for three families no page says which. A field would need a count with one meaning, which
  cannot be filled there. No test needs it yet. To `GAPS.md`.
- **A source, a facility or a timeout held for the whole device, an instance, a group or several services.** It is a
  setting of another object and gets its own pair of members, one that reads it and one that writes it, when a test
  needs it (decision 1). The pair and the fields here do not overlap: neither reports nor writes the other's value. To
  `GAPS.md`, with that test as the trigger and this shape as the design note.
- **A password on the whole BGP process, or on a range of accepted neighbours** (`BgpNeighborRange`), and a key chain or
  TCP-AO. Three families each hold the first two. They are left out because no test removes a range or the process and
  puts it back; a key chain is an object of its own, with several keys and lifetimes. Until then the driver's docstring
  names them (``lossy:``). To `GAPS.md`, with that test as the trigger.
- **Held by two or more reviewed families and left without a field.** Each gets an entry in `GAPS.md`, with its count
  and the trigger "a test that sets it, or that removes the object and needs it back"; until then the driver's docstring
  names it (``lossy:``). A second text of an interface, an alias (2 families). IPv6 addresses of an interface (at least
  6 of the 8 router families). Of a neighbour: whether communities are sent (at least 8), next-hop-self (at least 8),
  stored received routes (at least 7). Of a hub: its priority (3) and multicast (2).
- **The reset of one of two hubs that share an outer address.** `reset_tunnel` takes a name and resets both. A
  selector with the tunnel address waits for a test that needs it. To `GAPS.md`.
- **Timers and multi-hop of a neighbour**: `GAPS.md`, 2026-12-03, stands. **The cluster of a hub**: one family holds it.
  **Where an interface gets an address at run time**: `RoutedInterface` states the configured address.

## Release and migration

All six items land in 0.14.0.

- *Breaking for driver authors*: P6, the three arguments; for all items, the fields to read and to write. Migration:
  accept the arguments; report what the object holds; refuse a value the family has no form for.
- *Consumer action*, P1 to P4: a test that builds a record by hand for an object that holds one of these values, and
  leaves the field out, takes the value away. An interface leaves its instance, or the write is refused where the family
  cannot move it; a neighbour loses its password; a log destination loses its source and facility. A record without
  *description* for a routed port or an aggregate also clears the text that `SwitchPort.description` or
  `LinkAggregationGroup.name` reports, by which some drivers still find the group. Migration: start from the record the
  read gives (`dataclasses.replace`), or state the value.
- *Consumer action*, P2: on a family that can only replace its whole neighbour table, a change is refused while the
  password of a neighbour that stays reads ``UNREADABLE``. Migration: state that password.
- *Consumer action*, P4: the read of the destinations raises where one holds a facility word whose number the family's
  documentation does not settle; it read before. Migration: give that destination a facility with a documented number.
- *Consumer action*, P5: on a family whose entry holds the tunnel address, `VpnHub.name` and `VpnPeerStatus.name` are
  the address or host name the hub is reached at, where a driver gave the test bed's name before, and a new hub needs
  *tunnel_address*. A hub given without it asks for an entry that holds none. Migration: give both addresses, or start
  from the read; `reset_tunnel` takes the same *name*.
- *Consumer action*, P2: the read raises over a neighbour that states "no password" below a group with one, or holds a
  password switched off; it read before. Migration: remove that statement, or the neighbour.
- *Consumer action*, all items: a record that is compared with one built by hand can differ by the new fields.
- `GAPS.md`, 2026-06-14 (`Vrf`), closes for `RoutedInterfaces`; the entries named above are added.

## Round 2 — response to conditions

The review of round 1 (pull request #163, 2027-01-02) accepted all six items with conditions. Each is met in the text
above.

| Condition | Answer |
| --- | --- |
| C1 (P2) | Both states the record cannot state make the read raise, by "Own state" and "Ambiguous object". `UNREADABLE` is left for a password the device does not give. Choice 3 of the Summary follows the same sentence |
| C2 (P5) | `VpnPeerStatus` gets *tunnel_address*, and it joins the record's key. The families that hold the address on the hub print it for the session |
| C3 (P5) | On a family whose entry holds a tunnel address, *name* is always the address or host name the hub is reached at. The text about names the driver knows is gone |
| C4 (all) | In "Verification", with the number of drivers per item |
| C5 (P1, P2, P5) | In "Out of scope", each with its count and trigger. The cluster of a hub is held by one family, which is why it gets no entry |

Notes: N1, N2 and N3 in P1; N4 in "Verification"; N5 in P4, where only a documented number or a word of RFC 5424
itself maps; N6 in P6; N7 under "Decisions of the maintainer".

## Outcome — the review of round 2

2027-01-02: P1, P2, P3, P4 and P6 are accepted; P5 is accepted with one condition. What the review asked for and how it
stands:

| Point | Resolution | Where |
| --- | --- | --- |
| C1 | The ground for the change of *name* without a period, and the result of the consumer check | P5, under Mechanism |
| N1 | Taken: one sentence in the docstring of `VpnPeerStatus` | P5 |
| N2 | Taken: to `GAPS.md` | Out of scope |

## Outcome — the review of the final text

2027-01-02: P1, P3, P4 and P6 are accepted; P2 and P5 are accepted with conditions. What the review asked for and how it
stands:

| Point | Resolution | Where |
| --- | --- | --- |
| C1 | Taken, the second way: ``None`` is the key value "holds none". P5 is no exception to choice 2 any more, and no request selects an entry by leaving the address out | Summary; P5; Release and migration; Verification |
| C2 | Taken, the second way: `UNREADABLE` says only that no form a write can take is given, in the same words on neighbour and group | P2 |
| C3 | Taken: "Secrets" counts a device check as an input form, with the check cited in the driver | P2 |
| N1 | Taken | Summary, choice 1 |
| N2 | Taken | P1 |
| N3 | Taken | The two Outcome sections |
| N4 | Taken | P6, evidence |

## Outcome — the implementation (2027-01-02)

Implemented on 2027-01-02 by the `feat:` PR of this proposal: P1 to P6. The design documents of the touched capabilities
hold a delta of this date, `GAPS.md` the entries of "Out of scope" and the updates named above, and `CHANGELOG.md` the
entries of "Release and migration".

Texts the implementation states beyond the accepted ones, each with its reason. No field, type or default differs from
the items above.

| Item | Text | Reason |
| --- | --- | --- |
| P1 | `SwitchPort` and `LinkAggregationGroup`: one sentence each, that on some families *description*, or *name*, is the text `RoutedInterface.description` reports, and that a write through either changes both | Decision 3 says that the docstrings say so; the items quote it for `set_interface` only |
| P1 | `RoutedInterface`: the sentence on what the record carries names the routing instance and the description too | It listed every other group of fields |
| P2 | `BgpNeighbor`, *maybe_inherited*: a ``None`` beside which the neighbour may hold a value is "never in *password*, which then reads ``UNREADABLE``" | The older sentence allowed it for every setting, and the record written back would then ask to remove a password nobody saw |
| P2 | `BgpNeighbor`: "None of the three is part of what identifies the neighbour" becomes "No setting is"; "One case sends nothing" becomes "One case sends nothing, beside that of *description* below" | There are five settings now, and two such cases |
| P2 | `BgpPeerGroup`: *password* and *description* are the group's own, and *description* is by the rules of `RoutedInterface.description` | The item gives the rules of the text for a neighbour only |
| P2 | `Secret`: ``UNREADABLE`` is also said of a form without an input form "and no device check showed one", and "A form marked ``unverified:`` is never read so" is a sentence of its own | The definition has to agree with the added clause; behind "never on", that clause would have read as a second thing forbidden |
| P5 | `VpnPeerStatus` and `get_vpn_peers`: a family that cannot name the remote transport reports one record per ``(name, uplink, tunnel_address)``, the last ``None`` where the device prints none, and never derives "that state from the states of the sessions" (it was "a pair's state") | One record per ``(name, uplink)`` contradicts "two sessions that differ in this address are two records" |
| P5 | The same two: the read fails over two address families only where the sessions carry the same *tunnel_address* or none; the key is stated with six parts wherever it stands | It follows from the key |
| P5 | `VpnSessionMetrics`, `get_vpn_session_metrics` and *The join*: no metrics record resolves *tunnel_address*, which plays no part in the join | The metrics record was said to have the key of the peer record. The only driver that reports metrics holds no such address; `GAPS.md` names the trigger |
| P6 | `update_server`: "``None`` changes nothing" begins with "*source*, *source_interface* and *timeout_ms*:", and "Only fields passed are changed" names a held source that the other form replaces | The first had no subject in that docstring, and the second would contradict the exchange of the two forms |
| Header | *Round* is 3 | The review of the final text was the third |
| Verification | The sentence that a second driver cites the same device check | That driver rests on it, under "Secrets" |

The conditions of the three reviews, and where each is met:

| Condition | Where |
| --- | --- |
| Round 1, C1 (P2: two held states no field states) | `BgpNeighbor`; `Bgp.get_bgp_config` under *Consumer action* in `CHANGELOG.md` |
| Round 1, C2 (P5: the address on the session record) | `VpnPeerStatus`, `get_vpn_peers`, `SPLITS.md`, `HomeDetails` |
| Round 1, C3 (P5: one meaning of *name*) | `VpnHub` |
| Round 1, C4 (the number of drivers per item) | "Verification" |
| Round 1, C5 (what is left out) | `GAPS.md`, the entries of this date |
| Round 2, C1 (P5: the change of *name* at once) | `docs/architecture/precise-types-design.md`, the note of this date |
| Final text, C1 (P5: ``None`` is a key value) | `VpnHub` |
| Final text, C2 (P2: what `UNREADABLE` says) | `BgpNeighbor`, `BgpPeerGroup` |
| Final text, C3 (P2: a device check as an input form) | `docs/archetypes/README.md`, "Secrets"; `Secret` |
