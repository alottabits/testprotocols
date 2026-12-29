# Proposal: BGP peer groups

| Field | Value |
| --- | --- |
| Date | 2026-12-28 |
| Use case | `bgp-peer-groups` — maintainer-originated: a test reads and writes what a BGP neighbour, its peer group and the process each hold, and which group a neighbour is in |
| Round | 2 |
| Status | `accepted with conditions` |

## Summary

Most reviewed families can put settings of a BGP neighbour in a peer group. `BgpNeighbor` states the setting that
applies, whoever holds it. So a test that reads a neighbour switched off cannot tell whether the neighbour or its whole
group is off, a neighbour once given a setting of its own can never go back to following its group, and no test can
change a group (`packages/testprotocols/GAPS.md`, 2026-12-28, "BGP peer groups").

The proposal reports each level by itself, and lets a test write each: what the neighbour holds, what the group holds,
which groups a neighbour is in, and the one default a process can hold for all.

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | `BgpConfig.peer_groups` and `ipv4_unicast_default`: the groups and the default of the process, read and written | defaulted field |
| P2 | `BgpNeighbor`: its groups, and its own settings only | `deprecate`, without a period (`remote_as`); two defaulted fields |
| P3 | `BgpNeighborRange`: the same for a range | `deprecate`, without a period: no release holds the record |

Names in quotes such as "Reads back" are rules of `docs/archetypes/README.md`. The *reviewed families* are the 18 that
compose `Bgp`: eight of the managed router, five of the managed switch and five of the SD-WAN appliance.

## Decisions of the maintainer

Taken on 2026-12-28 and 2026-12-29, before the first round:

1. The need is met before 0.14.0.
2. A group that can be read can be written: created, changed and removed, and a neighbour can move between groups.
3. The contract reports what each level holds itself. It has no field for the setting that applies in the end. The
   families work that out by different rules, and some do not document theirs. A consumer that knows its device can work
   it out in a helper of its own.
4. `BgpNeighbor.enabled` and `ipv4_unicast` state the neighbour's own setting. This replaces the decision of
   2026-12-28, "each states the setting that applies". Neither field is released.
5. The default of a process for IPv4 is one field, read and written.
6. `BgpNeighbor.remote_as` reads `None` for a neighbour whose number stands on its group, as the other two settings do.

## Items

### P1 — model `BgpConfig`: the peer groups, and the default of the process

- **Item**: P1, model (`PeerGroupKind`, `PeerGroupKey`, `PeerAs` and `BgpPeerGroup`, new; `BgpConfig`, two fields).
- **Need**: a test finds five neighbours switched off at once. The cause is one switch on their group, and no read shows
  it and no write reaches it. A group without neighbours, or one the device uses to accept neighbours on an interface,
  shows nowhere at all: on one family a unit with running sessions reads `neighbors=[]`. Two devices with equal
  neighbours and groups can still differ, since a process can hold the switch that counts where neither sets it.
  Checked: `BgpNeighborRange.group` names a group only where an address range uses it; `AdvertisementRule.words` names a
  policy; `BgpPeerStatus` is the session.
- **Proposed design**:

  ```python
  class PeerGroupKind(StrEnum):             # models/sdwan_appliance.py, request and result
      GROUP = "group"
      TEMPLATE = "template"

  @dataclass(frozen=True, kw_only=True)
  class PeerGroupKey:                       # models/sdwan_appliance.py
      kind: PeerGroupKind
      name: str

  class PeerAs(StrEnum):                    # models/sdwan_appliance.py, request and result
      INTERNAL = "internal"
      EXTERNAL = "external"

  @dataclass(frozen=True, kw_only=True)
  class BgpPeerGroup:                       # models/sdwan_appliance.py
      key: PeerGroupKey
      remote_as: int | PeerAs | None = None
      accepted_as: tuple[AsRange, ...] | None = None
      enabled: bool | None = None
      ipv4_unicast: bool | None = None
      follows: tuple[PeerGroupKey, ...] = ()
      interfaces: tuple[str, ...] = ()

  # BgpConfig, two fields more
      peer_groups: tuple[BgpPeerGroup, ...] | None = field(default=None, kw_only=True)
      ipv4_unicast_default: bool | None = field(default=None, kw_only=True)
  ```

  *Docstring of `PeerGroupKey`*, **new**:

  > The device's key of a peer group within one BGP process. ``GROUP``: an object neighbours are members of.
  > ``TEMPLATE``: a named set of settings that neighbours take over, on a family that has such an object, also beside
  > its groups. The two are named apart because one device can hold a group and a template of the same name. A kind of
  > template that can hold none of the settings of ``BgpPeerGroup`` is not listed, on the neighbour either; the driver's
  > docstring names it (``lossy:``).

  *Docstring of `BgpPeerGroup`*, **new**:

  > A peer group the device holds, and the settings the group itself holds. ``None`` in *remote_as*, *accepted_as*,
  > *enabled* or *ipv4_unicast*: the group holds no such setting. It never means "off". What a member then does follows
  > from its own settings, its groups and the process, by the device's rules, which this contract does not work out: the
  > driver's docstring cites them where they are documented, and ``Bgp.get_bgp_neighbors`` reports the sessions.
  >
  > *remote_as* is the AS number the group assigns: a member without an AS of its own has it. ``PeerAs``: the group
  > assigns no number, only that its members are internal or external, and so it follows the device's own number when
  > that changes. A group that holds both reads the number, and a write of another number changes the word with it where
  > the two would contradict. A family on which every group is one of the two refuses ``None`` per value.
  >
  > *accepted_as* is the set of AS numbers (``AsRange``) the group lets a member have, the assigned one included. ``()``
  > is a caller error (``ValueError``). A family that holds no such list on a group reads ``None`` and refuses a value
  > per value, naming ``BgpNeighborRange.accepted_as`` where the list stands on the range. A family that holds the list
  > only beside an assigned number refuses it per value without one, or where the set lacks that number.
  >
  > *follows* names the groups this group takes settings from itself, as a set (``BgpNeighbor.groups``). *interfaces*
  > names the interfaces on which the device accepts neighbours for this group without an address or a range configured,
  > as a set.
  >
  > A setting of the group that no field states does not make the read raise. A write that keeps the group keeps it, and
  > the driver's docstring names it (``lossy:``).

  *Docstring of `PeerAs`*, **new**:

  > What a device states in place of an AS number. ``INTERNAL``: the device's own number, whatever it is. ``EXTERNAL``:
  > any number but the device's own; a member states its own.

  *Docstring of `BgpConfig`*, **added**:

  > *peer_groups* holds the peer groups of the process, also one without a member, as a set paired by key. A read always
  > gives a tuple, ``()`` where there is none or the family has no groups. Where the device holds its groups for all
  > processes together, each process reports them all, and the driver's docstring says so ("Shared-object scope").
  >
  > On a write, ``None`` makes no statement and keeps what is held. A tuple states the whole set: a group not held is
  > created, a held one is changed in place, and one left out is removed. The write changes what the group gives to
  > every member, range and group that follows it, also those the request does not name. A removed group takes with it
  > what no field states. The removal is refused per value, naming them, while a neighbour, a range or a group that
  > stays is still in it when the rest of the request is written: state the groups those shall have. So no removal
  > deletes a neighbour the request keeps. Refused per value too: a value the family cannot hold on a group; ``None``
  > for a setting the group holds, where no documented form takes it away; and every group on a family without groups.
  > ``enabled=True`` follows the rule of ``BgpNeighbor`` for a family that stores only the "off".
  >
  > In one request, a key named twice, and a key that a neighbour, a range or a group names and a stated *peer_groups*
  > lacks, are caller errors (``ValueError``). With *peer_groups* ``None``, a key the device does not hold is a
  > ``KeyError``. Excepted from both is a key the same object holds already: a device can hold the name of a group that
  > does not exist, and the read reports it.
  >
  > *ipv4_unicast_default* is the switch the process holds for the exchange of IPv4 unicast routes where neither a
  > neighbour nor its group states one. A read gives ``True`` or ``False`` on a family with the setting, also where it
  > stands at the device's default, and ``None`` on a family without it, whose fixed default the driver's docstring
  > names. On a write, ``None`` makes no statement. A family without the setting refuses a value per value. Where the
  > switch counts only for neighbours made after it, the driver's docstring says so.

  *Docstring of `Bgp.set_bgp_config`*, **added**. After "The removal takes the object whole, settings no read reports
  included":

  > Its peer groups go with it. Where the family holds its groups apart from any process, they stay, and the driver's
  > docstring says that no read shows them while no process is held.

  Under *One process for all instances*:

  > - *peer_groups* in a record holds every group a neighbour of that instance can be in, the process's own included. A
  >   group that also serves another instance or process is changed like any shared setting, and the driver's docstring
  >   says so. Its removal is refused per value, naming them, while a neighbour, a range or a group of any instance or
  >   process is still in it. *ipv4_unicast_default* in a section's record is the section's
  >   own where the family has one there, else the process's: a write of another value is then sent, changes the default
  >   of every instance, and the driver's docstring says so.

  *Text of `BgpConfig` that goes*: in the paragraph on *neighbor_ranges*, from "A driver creates no peer group" to "that
  is not held", and the whole paragraph "Where the AS numbers, or a range's *enabled* …". Each value then has one field,
  so one request cannot state two values for one place. In their stead:

  > A filter of AS numbers that a range needs and the device does not hold is refused per value. Where the range's own
  > command creates and removes its group, a new range may name a group that is not held, also with *peer_groups*
  > ``None``, and the group goes with its last range. A stated *peer_groups* that keeps such a group without a range, or
  > leaves it out beside one, is refused per value, naming the range.

  *What a caller meets.*

  | The caller | What happens |
  | --- | --- |
  | writes back the record it read | nothing is sent |
  | reads, sets `enabled=False` on a group, writes | the group is switched off; the driver writes nothing on a neighbour |
  | then writes the record it read first | the group is as it was; refused where no documented form takes the setting away |
  | leaves a group out while a neighbour is still in it | refused, naming the neighbour |
  | leaves out a group and the neighbours in it | all are removed |
  | then writes the first record again | both are made again, without what no field states. Where an export policy went with them, *advertisement_rules* must be `None`: the held rules are now others |
  | builds a record as today, without the new fields | the groups and the default of the process stay |

- **Mechanism**: `defaulted field`
  The groups and the default are part of the object `get_bgp_config` reads. A driver
  that fills nothing leaves `None`, which the docstring excludes for a read of *peer_groups*; every reference driver is
  brought up in the `feat:` PR. A lower rung does not fit: no existing field states a group. A capability of its own
  (rung 6) would write the same object through a second member, and could not move a neighbour and remove its group in
  one step.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `BgpConfig`, `Bgp.get_bgp_config` and `set_bgp_config` (docstrings); the 18 reference drivers; the BGP
  notes of `docs/architecture/bgp-protocol-design.md`, which also name the 18 families once; the `GAPS.md` entry,
  closed; `CHANGELOG.md`; `docs/archetypes/README.md`, "Shared-object scope", the third exception, one case added for
  `Bgp.set_bgp_config`: "the removal of a peer group that a neighbour, a range or a group of another instance or process
  is still in, which the device could answer by deleting them". On the three families whose BGP object always exists, a
  held group counts as a held process in the read, and the removal empties the groups. Two drivers of one operating
  system today leave out the ranges a group accepts through a statement inside the group. They report them in
  `neighbor_ranges` in the same PR ("Read and write reach"), or name them (`lossy:`) where the page that defines the
  statement is not found. A setting of its own that an interface of a group has (one family) is a `lossy:` line.
- **Neutrality evidence**:

  14 of 18 families have groups, and all 14 document how a group is made, changed and removed, two of them by a
  general rule only (RouterOS, FortiSwitchOS). "Own shown" says whether
  the configuration lets a read tell a neighbour's own setting from the group's.

  | Family | Group | Holds AS / off / IPv4 | Own shown | A removed group | A neighbour taken out |
  | --- | --- | --- | --- | --- | --- |
  | Cisco IOS XE routers; Catalyst 9300 | peer group; session template (AS and off only), which can follow another | yes / yes / yes | not documented | takes its members with it; for a template not documented | loses its whole BGP configuration |
  | OneOS6 | peer group | yes / yes / yes | AS yes; the session only as "off", IPv4 only as "on", by the data model | not documented | leaves; no more is said |
  | Huawei VRP | `group` | yes / yes / yes | not for AS and IPv4: a guide's example repeats the group's lines on the member | ends the sessions of members without an own AS | loses its whole configuration |
  | H3C Comware 7 | `group` | yes / yes / yes | not documented | not documented | "delete a peer from a peer group" |
  | Junos routers; EX4400 | every neighbour stands in a group | yes / by deactivating the group / yes | yes | takes its members with it | moves: deleted and set in the other group |
  | Nokia SR OS | every neighbour names a group; a group also accepts neighbours on interfaces | yes / yes / yes | yes; for an own "on" not certain | members and group are switched off first | moves; the device makes the entry anew |
  | RouterOS 7 | template; several per connection, and nested | no / no / yes (`afi`) | not documented | not documented | the parameter can be unset; no page prints the request |
  | FortiOS (router and SD-WAN appliance) | `neighbor-group`, for address ranges only | yes / yes / yes | a configured neighbour has no group | not documented for a range that names it | – |
  | FortiSwitchOS | `neighbor-group`, for VLAN interfaces | yes / yes / yes | a configured neighbour has no group | not documented | – |
  | Arista EOS | static group; group of a listen range | static: yes / yes / yes; listen range: AS, the switches not documented | an inherited setting is printed on the group only | static: members stay and lose what they inherited; listen range: the sessions end | keeps what it inherited |
  | AOS-CX | a neighbour row marked as a group | yes / yes / not by the guide | not documented for these settings | not documented | not documented |
  | Catalyst SD-WAN, Meraki MX, Prisma SD-WAN, VeloCloud | none | – | – | – | – |

  What a group states about AS numbers, and where a list of accepted numbers stands:

  | Family | Assigned number | The word | List of accepted numbers |
  | --- | --- | --- | --- |
  | Cisco IOS XE routers; Catalyst 9300 | `remote-as <n>` | – | on the group, same command: `alternate-as`, up to five more |
  | Huawei VRP | `as-number <n>` | always, `internal` or `external` | on the group, same command: `optional-as`, up to five more |
  | H3C Comware 7 | `as-number <n>`; only peers with that number can join | always, `internal` or `external` | – ; the range has a number of its own |
  | Junos routers; EX4400 | `peer-as` | `type`, alone or beside a number | on the group, `peer-as-list`; the saved pages give its name only, so its form is a device check |
  | Nokia SR OS | `peer-as` | `type`, alone or beside a number | on the range and on the interface entry, `allowed-peer-as`; without it a peer is checked against the group's `peer-as` |
  | Arista EOS | `remote-as <n>` | – | on the range: `remote-as` or a named `peer-filter` |
  | AOS-CX | `remote_as` | – | with the listen range, `listen_as_range` |
  | FortiSwitchOS | `remote-as`, a number or a word, never both | `internal`, `external` | – |
  | FortiOS (router and SD-WAN appliance) | `remote-as` | – | – |
  | OneOS6 | `remote-as` | – | – |
  | RouterOS 7 | – ; a template holds none | – | on the connection, `remote.allowed-as` |

  On the two Junos families a number can also stand above the groups, at `protocols bgp`. No field states it: the drivers
  name it (`lossy:`).

  Why no field states what applies: with the group off and the neighbour on, a neighbour is off on Junos, on Arista EOS
  its own setting wins, on SR OS too by the BGP guides, on Comware the command entered last wins, and on IOS XE and
  AOS-CX no page says it. VRP and OneOS6 have no form for an own "on".

  The default of the process: eight families hold it. IOS XE, Catalyst 9300, OneOS6 and Arista EOS as
  `[no] bgp default ipv4-unicast`, VRP as `undo default ipv4-unicast`, SR OS as the `family` of `bgp`, and the two Junos
  families as `family` at `protocols bgp`. On VRP, and by its page on IOS XE and Catalyst 9300, it counts for neighbours
  made after it. The other ten have a fixed default.

  Sources are in the `EVIDENCE.md` of each reference driver. Cisco IOS XE also has policy templates. They hold none of
  the three settings, so they are not in the list. A template of RouterOS has a switch of its own that turns the
  template off; its effect on a connection is not documented, so it is a `lossy:` line.

### P2 — model `BgpNeighbor`: its groups, and its own settings

- **Item**: P2, model (`BgpSetting`, new; `BgpNeighbor`, two fields more, one retyped, two redefined).
- **Need**: a test switches one neighbour off and on again. The neighbour then holds a switch of its own, and no longer
  follows its group. The next test switches the group off by other means and finds this neighbour still up. No read
  shows the difference, and no write takes it back. On a family where both switches must be on, a neighbour with an own
  "on" in a group that is off reads "off", and its own "on" shows nowhere. Checked: the two fields state what applies,
  by the decision of 2026-12-28, which decision 4 above replaces.
- **Proposed design**:

  ```python
  class BgpSetting(StrEnum):                # models/sdwan_appliance.py, result only
      REMOTE_AS = "remote_as"
      ENABLED = "enabled"
      IPV4_UNICAST = "ipv4_unicast"

  @dataclass
  class BgpNeighbor:
      peer_ip: str
      remote_as: int | PeerAs | None                                      # was: int
      enabled: bool | None = field(default=None, kw_only=True)            # was: bool = True
      ipv4_unicast: bool | None = field(default=None, kw_only=True)       # was: bool = True
      groups: tuple[PeerGroupKey, ...] | None = field(default=None, kw_only=True)
      maybe_inherited: tuple[BgpSetting, ...] = field(default=(), kw_only=True)
  ```

  *Docstring of `BgpNeighbor`*, in place of its two paragraphs on *enabled* and *ipv4_unicast*:

  > *remote_as*, *enabled* and *ipv4_unicast* are the settings the neighbour holds itself. ``None``: it holds none, and
  > what its groups, the process (``BgpConfig.ipv4_unicast_default``) or the device's default gives applies. No field
  > states what applies in the end (``BgpPeerGroup``). *enabled* is the session switch, *ipv4_unicast* the switch of the
  > exchange of IPv4 unicast routes; ``False`` is held off, ``True`` is held on by the neighbour's own statement. The
  > two are independent. ``PeerAs`` in *remote_as*: the neighbour states no number, only that it is internal or
  > external. A neighbour that holds both reads the number, and a write of another number changes the word with it where
  > the two would contradict. A family without the word on a neighbour refuses it per value. A new neighbour with
  > ``None`` in *ipv4_unicast* exchanges IPv4 unicast routes only where its group, the process or the device's default
  > switches the exchange on; a caller that needs it states ``True``. Neither is the session's state
  > (``Bgp.get_bgp_neighbors``), and a switch-off of the whole process is ``BgpConfig.enabled``, not the neighbour's.
  > None of the three is part of what identifies the neighbour.
  >
  > *groups* names the peer groups and templates the neighbour is in, as a set: the order has no documented meaning on
  > any reviewed family, so a request that differs only in order sends nothing. A read always gives a tuple.
  >
  > *maybe_inherited* names the settings for which the device does not show, or its documentation does not say, whether
  > the value read is the neighbour's own: a value that may come from its group, the process or the device's default,
  > also where the device writes that line itself when the neighbour is made, or a ``None`` beside which the neighbour
  > may hold one. On a write it makes no statement.
  >
  > On a write, each setting ends as stated: a value becomes the neighbour's own, also where its group holds the same,
  > and ``None`` takes the neighbour's own away, so that it follows its group again. The value the read gives changes
  > nothing. Refused per value, naming the setting: a value the neighbour could not hold as its own; ``None`` for a held
  > setting where no documented form takes it away, or where that form would also take away a setting that no read
  > reports and that the neighbour would not then have from its group or the process; and ``None`` in *remote_as* where
  > the device cannot hold the neighbour without a number of its own. A family without such a setting reads ``None``.
  >
  > One exception to "Reads back". Some families store only the "off", or have no switch at all. There ``True`` on a
  > neighbour that is in no group is accepted, since nothing above it can switch it off: its own "off" is taken away,
  > and ``None`` reads back. In a group ``True`` is refused per value, and ``None`` is the way to follow the group.
  >
  > For a setting that the held neighbour's *maybe_inherited* names: ``None`` sends the documented form that takes the
  > neighbour's own away, and is refused per value, naming the setting, where there is none. One case sends nothing: the
  > family's documentation gives the rule for what applies without a statement of the neighbour's own, which the
  > driver's docstring cites, and the value held is that one. The read may then still give the value and name the
  > setting (a stated exception to "Reads back"). A driver without such a rule never judges it. The value left as read
  > is not written for a neighbour that stays, also where its group changes in the same request: what the neighbour then
  > holds is the device's, and the next read shows it. For a neighbour made anew, a value the request states is written
  > as its own; ``None`` has it follow its group.
  >
  > In *groups*, ``None`` and the held value make no statement. Another value moves the neighbour: into the groups
  > stated, ``()`` out of every one. ``()`` is refused per value where the family requires a group, and so are more
  > groups than the family allows. Where the family can move a neighbour only by making it anew, the driver does so in
  > the one call and enters again what the neighbour held, also what no read reports; where it cannot, the move is
  > refused per value. A setting the neighbour had only from the group it leaves, that the device keeps on it and the
  > request does not state, is taken away again. What the move does to the session is the device's reaction. A new
  > neighbour without a statement is in no group, or, where the family requires one, in the group the driver's docstring
  > names, which the driver makes where it is not held, also beside a stated *peer_groups*; the read then lists it, and
  > a later request that states the set names it (a stated exception to "Nothing picked" and "Reads back"). Where the
  > family can change *remote_as* only by moving the neighbour, the held *groups* does not stand in the way; the
  > driver's docstring names the group it ends in.

  *Docstring of `BgpSetting`*, **new**: "A setting of a ``BgpNeighbor`` that a peer group can also hold."

  *What a caller meets.*

  | The caller | What happens |
  | --- | --- |
  | reads, sets `enabled=False` on a neighbour, writes | it holds its own "off" |
  | then writes the record it read first | its own "off" goes, and it follows its group again; refused, naming the way out, where no documented form takes it away |
  | sets `enabled=True` on a neighbour in no group | it is on, on every family; it reads `True`, or `None` where the family stores only the "off" |
  | sets `enabled=True` on a neighbour whose group is off | its own "on" is written where the device can hold one; else refused |
  | removes a neighbour, then writes the first record again | the neighbour is made again, in its groups, without what no field states; for a policy of its own, as in P1 |
  | builds `BgpNeighbor("192.0.2.1", 65001)` for a held member | the number is its own, an own switch it held goes or the write is refused, its groups stay |

- **Mechanism**: `deprecate`
  Without a period. `remote_as` is widened to `int | PeerAs | None` at once, a departure of the maintainer from the
  deprecation period ("Change at once"), not an instance of the no-period exception: today's drivers do fill the field,
  with the group's number. The old and the new meaning cannot stand in one field, and a second field beside it would let
  one request state two numbers for one neighbour. Consumer check: no `testoperations` operation uses `BgpNeighbor` or
  `BgpConfig`. `enabled` and `ipv4_unicast` are not released, and the two new fields are defaulted fields.
  `maybe_inherited` is a field of its own and not a value of the setting: the value the device prints would otherwise be
  lost, or `None` would have two meanings (question 12, "Values carry their meaning").
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `BgpNeighbor`; `Bgp.set_bgp_config` and `get_bgp_config` (docstrings); the 18 reference drivers;
  `docs/architecture/precise-types-design.md` (two more departures, recorded beside the exception: the retype of
  `remote_as`; and the defaults of `enabled` and `ipv4_unicast`, which change from the on value to `None`, against item
  1 of 2026-12-20. Ground: the on value is now a statement of the neighbour's own, and a default that states it would
  take every neighbour written by hand out of its group's control. *Consumer action*: as under "Release and migration");
  the own-state proposal and `docs/architecture/bgp-protocol-design.md`, a dated line each that decision 4 replaces
  their text of 2026-12-28 on these two fields; `docs/archetypes/README.md`, "Own state", one sentence added after "the
  driver reads it for that purpose": "Excepted are `BgpNeighbor`, `BgpNeighborRange` and `BgpPeerGroup`, whose settings
  can stand on several levels: `None` there means that the entry holds no statement of its own, or that the family has
  no such setting (`docs/proposals/2026-12-28-bgp-peer-groups.md`)", and three exceptions named there: under "Reads
  back" the family that stores only the "off", and `None` for a setting `maybe_inherited` names; under "Reads back" and
  "Nothing picked" the group a driver makes for a new neighbour, or moves one to for its AS number, on a family that
  requires a group. Ground of the last: the family has no neighbour without a group, `BgpNeighbor(ip, as)` is a released
  call that works on every family, and the read names the group; `CHANGELOG.md`, with the migration: code that reads
  `remote_as` handles `None`, and finds the number on the group, or on the session (`BgpPeerStatus.remote_as`).
- **Neutrality evidence**: the table of P1. A family requires a group on the two Junos families and SR OS. A neighbour
  can state the word on two families: SR OS (`type`, beside or without `peer-as`, whose number may then stand on the
  group) and RouterOS (`local.role`, always held; `remote.as` is optional; its eight roles are finer than the two words,
  a `lossy:` line). Prisma SD-WAN has a `peer_type` without documented values, beside a required number (a `lossy:`
  line); no page of the other families has the word on a neighbour. Order: only RouterOS allows several groups of a kind
  that holds one of the settings, and its pages give them no precedence (a device check). Per setting, the form that
  takes an own setting away:

  | Family | AS | Off | IPv4 | An own "on" for the session |
  | --- | --- | --- | --- | --- |
  | Junos routers; EX4400 | `delete` of the statement | `activate` | `delete` of the neighbour's list | none |
  | Nokia SR OS | `delete` of the leaf | `delete` of the leaf | the guides disagree on what then applies | `admin-state enable`; sent, and whether the plain print shows it is a device check |
  | Arista EOS | `default neighbor <a> remote-as` | `default neighbor <a> shutdown` | `default neighbor <a> activate` | `no neighbor <a> shutdown` |
  | OneOS6 | none found | `no shutdown`, by the data model | none found | none, by the data model |
  | Huawei VRP | none found | `undo peer <ip> ignore` | none found | none |
  | IOS XE; Catalyst 9300 | none found | `no neighbor <ip> shutdown`, also the only form of "on" | none found | not told apart from "no own setting" |
  | Comware | none found | none found for a member: `undo peer <ip> ignore` is itself an "on" that wins over the group | none found | `undo peer <ip> ignore` |
  | AOS-CX; RouterOS | none found | none found | none found | not documented over a group |
  | FortiOS (both); FortiSwitchOS | the neighbour has no group | setting the default | setting the default | the default |
  | the four without groups | the neighbour has no group | setting the default, where there is a switch | no switch (Prisma SD-WAN: open) | Catalyst SD-WAN `global` `false`; the others none |

  Where a page or a device check later shows a form, the refusal goes. On a neighbour without a group, "off" can be
  taken away on every family that has the switch, since the default then applies.

  Facts the texts allow for. On Junos and SR OS the IPv4 switch is part of one list of address families that replaces
  the group's list whole. Writing it enters every family the neighbour runs, so that none is lost, and an "off" is
  refused where the neighbour runs IPv4 alone. Taking it away removes the list whole. That is sent where the other
  families of the list are the ones the neighbour then takes from its group or the process, as after such a write, and
  refused, naming them, where they differ. A neighbour whose own list names IPv6 alone reads `False`. On VRP and
  RouterOS a print may repeat the group's value on the neighbour, and VRP enters the IPv4 line itself when a peer is
  made: *maybe_inherited* names the setting. On Comware and AOS-CX the exchange of IPv4 is off by default. On Arista EOS
  a neighbour taken out of its group keeps what it inherited, which the driver then takes away.

### P3 — model `BgpNeighborRange`: the same for a range

- **Item**: P3, model (`BgpNeighborRange`, three fields redefined, one replaced). The record is not released.
- **Need**: a range states the switches and AS numbers "that apply", its own or its group's. With P1 the group states
  them too, and one request could give two values for one place. Checked: decision 3 covers it, and without this item
  the same field name would mean two things on `BgpNeighbor` and `BgpNeighborRange`.
- **Proposed design**:

  ```python
  @dataclass(frozen=True, kw_only=True)
  class BgpNeighborRange:
      prefix: str
      groups: tuple[PeerGroupKey, ...] = ()                # was: group: str | None = None
      accepted_as: tuple[AsRange, ...] | PeerAs | None = None  # was: required
      enabled: bool | None = None                          # was: bool = True
      ipv4_unicast: bool | None = None                     # was: bool = True
  ```

  *Docstring*, in place of the present one:

  > An address range the device accepts neighbours from, identified by ``(groups, prefix)``, *groups* compared as a set.
  > The same key twice in a request is a caller error (``ValueError``); two held ranges of one key are both reported
  > ("Matched by key"). *groups* names the peer groups and templates the range is tied to, ``()`` where there is none.
  >
  > *accepted_as*, *enabled* and *ipv4_unicast* are what the range holds itself. ``None``: it holds none, and what its
  > groups, the process or the device gives applies (``BgpPeerGroup``). *accepted_as* holds the AS numbers a neighbour
  > may have, as a set: the numbers that remain where the device also rejects some; or ``PeerAs``, where the range
  > states only that its neighbours are internal or external. A range that states "any number" holds ``1`` to
  > ``4294967295``. What the device does where neither the range nor its group names a number is in the driver's
  > docstring. ``()`` is a caller error (``ValueError``). A family whose range has no such setting refuses a value per
  > value, naming the group's field; ``enabled=True`` follows the rule of ``BgpNeighbor``.

- **Mechanism**: `deprecate`
  Edited in place, unreleased, so without a period. The changelog entry of the record is amended.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `BgpNeighborRange`; the 13 reference drivers with ranges; a dated design delta in
  `docs/proposals/2026-12-27-lan-and-routing-records.md`, P5; `CHANGELOG.md`. A read of a range whose group names no
  number no longer raises: it reports what is held.
- **Neutrality evidence**: 13 families hold ranges. On IOS XE, Catalyst 9300, OneOS6, VRP and FortiOS (both) the numbers
  and switches stand on the group alone, so the range reads `None`. On Arista EOS (`remote-as` or a filter of the listen
  command), SR OS (`allowed-peer-as`), AOS-CX (`listen_as_range`) and RouterOS (`remote.as`, `remote.allowed-as`, `afi`,
  `disabled`) and Comware (`as-number`, `ignore` and `enable` of the range) the range holds its own numbers, on the last
  two its switches too. On the two Junos families a range is a statement of its group. A range has a name or number of
  its own on FortiOS (both), on RouterOS and in one Junos form, and a manual of Arista EOS prints two entries of one
  prefix and group; there "Matched by key" applies to two of one key.

## Verification

Binds the `feat:` PR.

- Paired read: `get_bgp_config` for every field. Tested on every family that documents the form: a group made, changed
  and removed; a neighbour moved, and taken out; a setting written and taken away again; the process default. Each time
  no other neighbour and no other group line changes, and the record saved before is written back.
- The refusals: a group left out with a neighbour still in it, naming it; and, per family, the forms the tables name as
  not found.
- Every reference driver of the 18 families is implemented before the merge, with a line in its `EVIDENCE.md` for each
  cell of the two tables, with its source or marked as open.
- Per family, the form that takes each setting off a group, or "none found", in the same file.
- On every family: `BgpNeighbor(ip, as)` written twice, the second time sending nothing; and a change of `as_number`
  alone beside an internal and an external group.
- Each driver has the plugin shape and acknowledges every call: it checks the device's immediate response, raises on a
  rejection and reads no state back after a write. A read before the write, to enter again what a moved neighbour held,
  stays allowed.
- Device checks, none blocking: how each family prints a member's inherited AS number and switches; what a removed group
  leaves on its members; the form that takes away each setting marked "none found"; whether each resets the session;
  whether the order of several templates has an effect.

## Out of scope

- **What applies in the end** (decision 3).
- **Further settings of a group** (timers, password, policies): `BgpNeighbor` does not state them either. They grow
  together, on evidence (`GAPS.md`, 2026-12-03, the hold time, keepalive and multi-hop of `BgpNeighbor`; the `feat:` PR
  adds the group to that entry). A write keeps them; a removed group takes them with it.
- **A whole BGP section that follows a profile**, on one SD-WAN family. There the first write cuts the site off from its
  profile, and this contract has no way back. It is one level above a neighbour and touches more than BGP; the `feat:`
  PR adds a `GAPS.md` entry.

## Release and migration

Lands in 0.14.0. One released field changes: `BgpNeighbor.remote_as` (P2). A released construction stays valid as a
call, but no longer switches the exchange of IPv4 unicast routes on by itself: on the families whose default is off, the
neighbour comes up without it, and over a held activation the write is refused where no form takes that away. The
changelog names both under *Breaking for driver authors* and *Consumer action*: build the write from the read
(`dataclasses.replace`), and state `ipv4_unicast=True` on a new neighbour that has to exchange routes.

## Design delta (2026-12-29)

P3, found while the reference drivers were built: a held filter may accept no AS number at all (its
rules reject every number). `BgpNeighborRange.accepted_as` then reads `()`, and the first text made
`()` a caller error, so a read could not be written back. `()` on a range now means "a filter that
accepts none", apart from `None`, "the range names none". A family without a form for it refuses a
new one per value and leaves a held one as it is. On a group `()` stays a caller error: the list
there always holds the assigned number.

P2, decided by the maintainer: `ipv4_unicast=False` on a neighbour in no group is accepted on a
family that stores only the "on", where the exchange is off without a statement; `None` reads back.
The first text made it a refusal per value, although the neighbour then did what was asked. It
mirrors the exception for `True`, and holds for a range too (P3). It is refused where no documented
form takes a held "on" away, where the exchange would still run, and in a group.

The `BgpNeighbor` docstring has one sentence more than the accepted text, where a family changes
`remote_as` by moving the neighbour: "The same request sent again leaves it there." It follows from
the Verification: a request written twice sends nothing the second time.

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 | Two fields on the group: `remote_as` (assigned number or word) and `accepted_as` (the set of accepted numbers). The clause on the driver's docstring is gone; a table gives each family's form | P1 |
| C2 | The default written through a section is sent and stated, as "Shared-object scope" asks. The refusal of the group's removal is added to its third exception | P1 *Docstring of `Bgp.set_bgp_config`*, *Affected* |
| C3 | The driver's choice stays, on the three families that require a group, as a stated exception to "Nothing picked" and "Reads back", with its ground | P2, *Affected* |
| C4 | Named under "Reads back", and bounded: nothing is left unsent unless the family documents the rule and the driver cites it | P2, *Affected* |
| C5 | Compared as a set in `groups`, `follows` and the key of a range: no reviewed family documents a meaning of the order | P1, P2, P3 |
| C6 | Two families have the word on a neighbour: `int \| PeerAs \| None`, in the same change | P2, *Neutrality evidence* |
| C7 | Recorded as a second departure, with its ground and consumer action | P2 *Affected* |
| C8 | Added to what binds the `feat:` PR | Verification |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Status and Outcome say `accepted with conditions` | header, Outcome |
| N2, N5 | The design document names the 18 families; the `GAPS.md` entry of 2026-12-03 is cited and grows by the group | P1 *Affected*, Out of scope |
| N3, N4, N7 | "Edited in place, unreleased"; the tag meant is that of the held neighbour; a range with a name of its own falls under "Matched by key" | P3, P2 |
| N6 | A group with a type and a number reads the number; the word alone reads as `PeerAs` | P1 |

## Outcome

Decided by the maintainer on 2026-12-29. The conditions of the review of that day bind the `feat:` PR as the round below
answers them.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-29 | the 18 reference drivers implemented before the merge |
| P2 | accepted with conditions, with the change of the short construction: `BgpNeighbor(ip, as)` no longer switches the exchange of IPv4 unicast routes on by itself | 2026-12-29 | the same; the migration line in `CHANGELOG.md` |
| P3 | accepted with conditions | 2026-12-29 | the 13 reference drivers with ranges implemented before the merge |
