# Proposal: BGP peer groups

| Field | Value |
| --- | --- |
| Date | 2026-12-28 |
| Use case | `bgp-peer-groups` — maintainer-originated: a test sees which peer group a BGP neighbour follows, what the group holds, and which settings are the neighbour's own |
| Round | 1 |
| Status | `under review` |

## Summary

Most reviewed families can put settings of a BGP neighbour in a peer group. `BgpNeighbor` states the setting that
applies, whoever holds it. So a test that reads a neighbour switched off cannot tell whether the neighbour or its whole
group is off, and a neighbour that was once given a setting of its own can never go back to following its group
(`packages/testprotocols/GAPS.md`, 2026-12-28, "BGP peer groups").

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | `BgpConfig.peer_groups`: every group the device holds, with its settings | defaulted field |
| P2 | `BgpNeighbor`: the groups it follows, and where each setting comes from, with the way back | defaulted field |

The maintainer decided on 2026-12-28 that this need is met before 0.14.0. The form, the names and the texts are
proposed. Names in quotes such as "Reads back" are rules of `docs/archetypes/README.md`. The *reviewed families* are
the 18 that compose `Bgp`: eight of the managed router, five of the managed switch and five of the SD-WAN appliance.

## Items

### P1 — model `BgpConfig`: the peer groups

- **Item**: P1, model (`PeerGroupKind`, `PeerGroupKey` and `BgpPeerGroup`, new; `BgpConfig`, one field).
- **Need**: a test finds five neighbours switched off at once. The cause is one switch on their group, and no read shows
  it. A group without neighbours, or one the device uses to accept neighbours on an interface, shows nowhere at all: on
  one family a unit with running sessions reads `neighbors=[]`. Checked: `BgpNeighborRange.group` names a group only
  where an address range uses it, and states the settings that apply to the range, not what the group holds;
  `AdvertisementRule.words` names a policy; `BgpPeerStatus` is the session.
- **Proposed design**:

  ```python
  class PeerGroupKind(StrEnum):             # models/sdwan_appliance.py
      GROUP = "group"
      TEMPLATE = "template"

  @dataclass(frozen=True, kw_only=True)
  class PeerGroupKey:                       # models/sdwan_appliance.py
      kind: PeerGroupKind
      name: str

  @dataclass(frozen=True, kw_only=True)
  class BgpPeerGroup:                       # models/sdwan_appliance.py
      key: PeerGroupKey
      remote_as: tuple[AsRange, ...] | None
      enabled: bool | None
      ipv4_unicast: bool | None
      follows: tuple[PeerGroupKey, ...] = ()
      interfaces: tuple[str, ...] = ()

  # BgpConfig, one field more
      peer_groups: tuple[BgpPeerGroup, ...] | None = field(default=None, kw_only=True)
  ```

  *Docstring of `PeerGroupKey`*, **new**:

  > The device's key of a peer group within one BGP process. ``GROUP``: an object neighbours are members of.
  > ``TEMPLATE``: a named set of settings that neighbours take over, on a family that has such an object, also beside
  > its groups. The two are named apart because one device can hold a group and a template of the same name. A kind of
  > template that can hold none of the three settings of ``BgpPeerGroup`` is not listed, on the neighbour either; the
  > driver's docstring names it (``lossy:``).

  *Docstring of `BgpPeerGroup`*, **new**:

  > A peer group the device holds, and the settings the group itself holds. ``None`` in *remote_as*, *enabled* or
  > *ipv4_unicast*: the group makes no such setting. It never means "off", and it is not the ``None`` of
  > ``BgpNeighborRange.accepted_as``. This is what the configuration states on the group; what applies to a neighbour is
  > on ``BgpNeighbor``.
  >
  > *remote_as* holds the AS numbers the group states, as a set (``AsRange``). One number: a member without an AS of its
  > own has it, the device's own number where the group is an internal one. More than one: a limit on the members, each
  > of which states its own, unless the driver's docstring says otherwise. A group that states only that it is external
  > gives every number but the device's own.
  >
  > *follows* names the groups this group takes settings from itself, in the device's order. *interfaces* names the
  > interfaces on which the device accepts neighbours for this group without an address or a range configured.
  >
  > A setting of the group that no field states does not make the read raise. The driver's docstring says so
  > (``lossy:``), as it does for a neighbour's.

  *Docstring of `BgpConfig`*, **added**:

  > *peer_groups* holds the peer groups of the process, also one without a member; a read always gives a tuple, ``()``
  > where there is none or the family has no groups. It is a set, paired by key; a difference in any field is another
  > value. Where the device holds its groups for all processes together, each process reports them all, and the driver's
  > docstring says so. On a write, ``None`` makes no statement. The value held before the write, or the one the rest of
  > the request leads to, changes nothing. Any other value is refused per value (``NotSupportedError``): this contract
  > does not create, change or remove a group by itself. A group named twice is a caller error (``ValueError``).

  *Docstring of `BgpNeighborRange`*, **added**:

  > *group* is the name of a ``PeerGroupKey`` of kind ``GROUP``. A template the range follows is not stated here; the
  > driver's docstring says so (``lossy:``).

  *What a caller meets.* A read shows the groups. Writing back the record it read, with a change elsewhere, changes no
  group. Where that change is a range whose AS numbers or switches stand in the group (`BgpNeighborRange`), the group
  changes as it does today, and *peer_groups* need not be edited. Writing the record saved before such a change puts the
  range and its group back.

- **Mechanism**: `defaulted field`. The groups are part of the object `get_bgp_config` reads. A driver that fills
  nothing leaves `None`, which the docstring excludes for a read; every reference driver is brought up in the `feat:`
  PR. A lower rung does not fit: no existing field states a group. A capability of its own (rung 6) would read the same
  object through a second member.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `BgpConfig`, `Bgp.get_bgp_config` and `set_bgp_config` (docstrings); the 18 reference drivers; the
  BGP note of `docs/architecture/bgp-protocol-design.md`; the `GAPS.md` entry, closed, and a new one on a range
  that follows a template; `CHANGELOG.md`. Two drivers of
  one operating system today leave out the ranges a group accepts through a statement inside the group. They report
  them in `neighbor_ranges` in the same PR ("Reads report what they can"), or name them (`lossy:`) where the page that
  defines the statement is not found.
- **Neutrality evidence**:

  14 of 18 families have groups. "Own shown" says whether the configuration lets a read tell a neighbour's own setting
  from the group's.

  | Family | Group | Holds AS / off / IPv4 | Own shown | Documented way back |
  | --- | --- | --- | --- | --- |
  | Cisco IOS XE routers; Catalyst 9300 | peer group; session template (AS and off only), which can follow another | yes / yes / yes | not documented | none found |
  | OneOS6 | peer group | yes / yes / yes | AS yes; a switch only where it differs from the default | off: `no shutdown`, by the data model; none for the other two |
  | Huawei VRP | `group` | yes / yes / yes | not for AS and IPv4: a guide's example repeats the group's lines on the member | off: `undo peer <ip> ignore`; none for the other two |
  | H3C Comware 7 | `group` | yes / yes / yes | not documented; the most recent command applies | none found |
  | Junos routers; EX4400 | every neighbour stands in a group | yes / by deactivating the group / yes | yes | AS, IPv4: `delete` of the neighbour's statement; off: `activate` |
  | Nokia SR OS | every neighbour names a group; a group also accepts neighbours on interfaces | yes / yes / yes | yes; for an own "on" not certain | `delete` of the neighbour's leaf; for IPv4 the guides disagree on what then applies |
  | RouterOS 7 | template; several per connection, and nested | no / no / yes (`afi`) | not documented | the parameter can be unset; no page prints the request |
  | FortiOS (router and SD-WAN appliance) | `neighbor-group`, for address ranges only | yes / yes / yes | a configured neighbour has no group | not needed |
  | FortiSwitchOS | `neighbor-group`, for VLAN interfaces | yes / yes / yes | a configured neighbour has no group | not needed |
  | Arista EOS | static group; group of a listen range | static: yes / yes / yes; listen range: AS, the switches not documented | an inherited setting is printed on the group only | `default neighbor <a> remote-as`, `shutdown`, `activate` |
  | AOS-CX | a neighbour row marked as a group | yes / yes / not by the guide | not documented for these settings | none found |
  | Catalyst SD-WAN, Meraki MX, Prisma SD-WAN, VeloCloud | none | – | no group to inherit from; on VeloCloud the whole section can come from a profile | – |

  Sources are in the `EVIDENCE.md` of each reference driver. Cisco IOS XE also has policy templates. They hold none of
  the three settings, so they are not in the list. A template of RouterOS has a switch of its own that turns the
  template off; its effect on a connection is not documented, so it is a `lossy:` line.

### P2 — model `BgpNeighbor`: its groups, and where a setting comes from

- **Item**: P2, model (`SettingOrigin`, new; `BgpNeighbor`, four fields), and the write rule of `BgpNeighbor`.
- **Need**: a test switches one neighbour off and on again. The neighbour then holds a switch of its own, and no longer
  follows its group. The next test switches the group off by other means and finds this neighbour still up. No read
  shows the difference, and no write takes it back. Checked: `enabled` and `ipv4_unicast` state what applies, by the
  decision of 2026-12-28, and that stays.
- **Proposed design**:

  ```python
  class SettingOrigin(StrEnum):             # models/sdwan_appliance.py
      OWN = "own"
      INHERITED = "inherited"
      UNSTATED = "unstated"

  # BgpNeighbor, four fields more, all keyword-only
      groups: tuple[PeerGroupKey, ...] | None = None
      remote_as_origin: SettingOrigin | None = None
      enabled_origin: SettingOrigin | None = None
      ipv4_unicast_origin: SettingOrigin | None = None
  ```

  *Docstring of `SettingOrigin`*, **new**:

  > Whether a neighbour holds a setting itself. ``OWN``: it does, also where its group holds the same value.
  > ``INHERITED``: it does not; what its group or template, the BGP process or the device's default gives applies.
  > ``BgpNeighbor.groups`` and ``BgpConfig.peer_groups`` show what a group gives. ``UNSTATED``: the driver cannot tell,
  > because the configuration does not show it or the family's documentation does not say how it is shown.

  *Docstring of `BgpNeighbor`*, **added**:

  > *groups* names the peer groups and templates the neighbour follows, in the device's order. A read always gives a
  > tuple. On a write, ``None`` and the held value make no statement. A neighbour the device does not hold yet joins the
  > groups stated, each of which must be held; ``()`` is a neighbour without a group, refused per value where the family
  > requires one. Another value for a held neighbour is refused per value (``NotSupportedError``). Where the family can
  > change *remote_as* only by moving the neighbour to another group, the move is made as before and the held *groups*
  > makes no statement about it; the driver's docstring names the group the neighbour ends in.
  >
  > *remote_as_origin*, *enabled_origin* and *ipv4_unicast_origin* say whether the value beside them is the neighbour's
  > own. A read always states one. A family without such a setting reads ``INHERITED``. On a write:
  >
  > - ``None``, ``UNSTATED`` and the origin the neighbour holds make no statement: a value that applies already writes
  >   nothing, and another is written as the neighbour's own setting. So a value changed beside a held ``INHERITED``
  >   reads back ``OWN``.
  > - ``OWN`` where the neighbour inherits: it ends with the value as its own setting, also where its group holds the
  >   same.
  > - ``INHERITED`` where the setting is its own: its own setting is taken away. This is the way back to following the
  >   group. The value beside it must be the one that then applies; another is refused per value, naming the field and
  >   both values.
  >
  > An origin is judged against the group the neighbour ends in and the values that group ends with. A request for an
  > origin is refused per value, naming the field, where the family documents no form for it, where the read could only
  > give ``UNSTATED`` for the result, or where the form would also take away a setting no read reports. A form that
  > leaves a setting on the neighbour is no way back. The way out is the same value with the origin ``None``, which
  > writes it as the neighbour's own.

  The existing paragraph "On a write, a value that applies already writes nothing …" stays, with "unless
  *..._origin* asks for another origin than the held one" added to its first sentence.

  *What a caller meets.*

  | The caller | What happens |
  | --- | --- |
  | writes back the record it read | nothing is sent |
  | reads, changes `enabled` or `remote_as`, writes | as today: the value becomes the neighbour's own; the origin then reads `OWN` |
  | then writes the record it read first | the own setting goes, and the group's applies again; refused where the family has no way back, naming the way out |
  | switches a group off through a range, and leaves the members as read | as today (`BgpConfig`): each stated member keeps its value, as its own setting, or the write is refused |
  | removes a neighbour, then writes the first record again | the neighbour is created in its group again |
  | builds a neighbour as today, without the new fields | as today |

- **Mechanism**: `defaulted field`. The four fields default to `None`, so released callers and drivers stay valid. An
  enum and not a `bool | None`, because in a request `None` makes no statement, while a read that cannot tell must say
  so (question 12, "Values carry their meaning"). The enum does not tell group, process and default apart: that would
  be a statement a write cannot ask for, and the group's own values show it. One origin per setting, because the
  reviewed families hold each setting apart: a member can take its AS number from the group and hold its own switch.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `BgpNeighbor`; `Bgp.set_bgp_config` (docstring); the 18 reference drivers; `testoperations`: no
  operation builds or compares a `BgpNeighbor` whole (to be confirmed in the `feat:` PR); `CHANGELOG.md`. A test that
  compares a read neighbour with one it built, by `==`, now differs in the new fields. It compares the fields it
  states, or uses `dataclasses.replace` on the read one. The changelog names this.
- **Neutrality evidence**: the table of P1. Four families show own and inherited apart and document the way back for all
  or most settings (Junos routers, EX4400, SR OS, Arista EOS). Two more document it for the switch alone (OneOS6, Huawei
  VRP). Three need none, since a configured neighbour has no group (FortiOS twice, FortiSwitchOS); there a neighbour
  without a setting of its own reads `INHERITED`, and one whose print does not tell "set to the default" from "not set"
  reads `UNSTATED`. Four have no groups. On the other five (IOS XE, Catalyst 9300, Comware, RouterOS, AOS-CX), and for
  the remaining settings of OneOS6 and VRP, the way back is refused until a page or a device check shows the form. Every
  family whose configured neighbours can have a group documents how a new one joins it.

  Facts the texts allow for. On Junos a neighbour in a deactivated group is off whatever it holds: with no mark of its
  own it reads `INHERITED`, with one it reads `OWN` and stays off when the group returns. On Junos and SR OS the IPv4
  switch is part of one list of address families: the way back deletes the list, so it is refused where the neighbour's
  own list also names IPv6, which no read reports. On Comware the most recent command applies, so where neighbour and
  group both hold a line the origin is `UNSTATED`. On Huawei VRP the example in the table may mean that today's read
  takes a group's IPv4 switch for the neighbour's own; a device check decides.

## Verification

Binds the `feat:` PR.

- Paired read: `get_bgp_config` for every field. The way back is tested per family that documents it: own setting,
  back to the group, read; and that no other neighbour and no group line changes. So are: read, change one value and
  write, on every family; a range write that changes a group with members; a new `remote_as` that moves the neighbour;
  and the record saved before each of these, written back.
- Every reference driver of the 18 families is implemented before the merge, with a line in its `EVIDENCE.md` for
  "own shown" and for the way back, each with its source or marked as open.
- Device checks, none blocking: how each family prints a member's inherited AS number and switches; whether the way back
  resets the session; the form of the way back for each setting without one.

## Out of scope

- **Creating, changing and removing a group, and moving a held neighbour to another** (open choice 1).
- **Further settings of a group** (timers, password, policies): `BgpNeighbor` does not state them either. They grow
  together, on evidence.
- **A whole BGP section that follows a profile**, on one SD-WAN family. There the first write cuts the site off from its
  profile, and this contract has no way back. It is one level above a neighbour and touches more than BGP; the `feat:`
  PR adds a `GAPS.md` entry.

## Release and migration

Lands in 0.14.0. All new fields are keyword-only with defaults. No released signature changes.

## Open choices for the maintainer

1. **May a write change a group?** Proposed: **no, not now.** *For:* on several families the documentation says that
   removing a group removes its members, and on three that taking a neighbour out of a group removes the neighbour's
   whole configuration. A write of a group also changes every member, so a request would have to state each member
   again. No test needs it today. *Against:* what the read shows cannot be changed through the contract, except through
   a range. A later `feat:` can lift the refusal without changing a type.
2. **May a new neighbour join a held group?** Proposed: **yes.** Without it, a member that a test removes cannot be put
   back as it was. It changes no group and moves no neighbour, and every family concerned documents the command.
