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
  > its groups. The two are named apart because one device can hold a group and a template of the same name.

  *Docstring of `BgpPeerGroup`*, **new**:

  > A peer group the device holds, and the settings the group itself holds. ``None`` in *remote_as*, *enabled* or
  > *ipv4_unicast*: the group makes no such setting, and its members have their own or the device's default. It never
  > means "off". This is what the configuration states on the group; what applies to a neighbour is on ``BgpNeighbor``.
  >
  > *remote_as* holds the AS numbers a member may have, as a set (``AsRange``): one number on most families, more where
  > the group accepts more, the device's own number where the group is an internal one, and every other number where the
  > device states only that it is external. ``()``: the group states that it accepts none.
  >
  > *follows* names the groups this group takes settings from itself, in the device's order. *interfaces* names the
  > interfaces on which the device accepts neighbours for this group without an address or a range configured.
  >
  > A setting of the group that no field states does not make the read raise. The driver's docstring says so
  > (``lossy:``), as it does for a neighbour's.

  *Docstring of `BgpConfig`*, **added**:

  > *peer_groups* holds every peer group of the process, also one without a member; a read always gives a tuple, ``()``
  > where there is none or the family has no groups. It is a set, compared by key. Where the device holds its groups
  > for all processes together, each process reports them all, and the driver's docstring says so. On a write, ``None``
  > makes no statement, and the value the read gives changes nothing. Any other value is refused per value
  > (``NotSupportedError``): this contract does not create, change or remove a group. A group named twice is a caller
  > error (``ValueError``).

  *What a caller meets.* A read shows the groups. A caller that writes back the record it read, with a change
  elsewhere, changes no group. Where that change is a range whose AS numbers or switches stand in the group
  (`BgpNeighborRange`), the group changes as it does today; *peer_groups* is compared with what is held before the
  write, so it need not be edited.

- **Mechanism**: `defaulted field`. The groups are part of the object `get_bgp_config` reads. A driver that fills
  nothing leaves `None`, which the docstring excludes for a read; every reference driver is brought up in the `feat:`
  PR. A lower rung does not fit: no existing field states a group. A capability of its own (rung 6) would read the same
  object through a second member.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `BgpConfig`, `Bgp.get_bgp_config` and `set_bgp_config` (docstrings); the 18 reference drivers; the
  BGP note of `docs/architecture/bgp-protocol-design.md`; the `GAPS.md` entry, closed; `CHANGELOG.md`. Two drivers of
  one operating system today leave out the ranges a group accepts through a statement inside the group. They report
  them in `neighbor_ranges` in the same PR ("Reads report what they can").
- **Neutrality evidence**:

  14 of 18 families have groups. "Own shown" says whether the configuration lets a read tell a neighbour's own setting
  from the group's.

  | Family | Group | Holds AS / off / IPv4 | Own shown | Documented way back |
  | --- | --- | --- | --- | --- |
  | Cisco IOS XE routers; Catalyst 9300 | peer group; session template (AS and off only) | yes / yes / yes | not documented | none found for the three settings |
  | OneOS6 | peer group | yes / yes / yes | AS yes; a switch only where it differs from the default | none found |
  | Huawei VRP | `group` | yes / yes / yes | not for AS and IPv4: a guide's example repeats the group's lines on the member | none found for the three |
  | H3C Comware 7 | `group` | yes / yes / yes | not documented; the most recent command applies | none found |
  | Junos routers; EX4400 | every neighbour stands in a group | yes / by deactivating the group / yes | yes | `delete` of the neighbour's statement |
  | Nokia SR OS | every neighbour names a group | yes / yes / yes | yes; for an own "on" not certain | `delete` of the neighbour's leaf |
  | RouterOS 7 | template; several per connection, and nested | no / no / yes (`afi`) | not documented | the parameter can be unset; no page prints the request |
  | FortiOS (router and SD-WAN appliance) | `neighbor-group`, for address ranges only | yes / yes / yes | a configured neighbour has no group | not needed |
  | FortiSwitchOS | `neighbor-group`, for VLAN interfaces | yes / yes / yes | a configured neighbour has no group | not needed |
  | Arista EOS | static group; group of a listen range | yes / yes / yes | an inherited setting is printed on the group only | `default neighbor <a> remote-as`, `shutdown`, `activate` |
  | AOS-CX | a neighbour row marked as a group | yes / yes / not by the guide | the command line marks inherited values; the interface the driver uses: not documented | none found |
  | Catalyst SD-WAN, Meraki MX, Prisma SD-WAN, VeloCloud | none | – | every setting is the neighbour's own | – |

  Sources are in the `EVIDENCE.md` of each reference driver. Cisco IOS XE also has policy templates. They hold none of
  the three settings, so they are not in the list.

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
      GROUP = "group"
      DEFAULT = "default"
      UNSTATED = "unstated"

  # BgpNeighbor, four fields more, all keyword-only
      groups: tuple[PeerGroupKey, ...] | None = None
      remote_as_origin: SettingOrigin | None = None
      enabled_origin: SettingOrigin | None = None
      ipv4_unicast_origin: SettingOrigin | None = None
  ```

  *Docstring of `SettingOrigin`*, **new**:

  > Where the setting that applies to a neighbour is held. ``OWN``: on the neighbour itself, also where its group holds
  > the same value. ``GROUP``: on a group or template the neighbour follows, and not on the neighbour. ``DEFAULT``:
  > nowhere; the device's default applies. ``UNSTATED``: the driver cannot tell, because the configuration does not
  > show it or the family's documentation does not say how it is shown.

  *Docstring of `BgpNeighbor`*, **added**:

  > *groups* names the peer groups and templates the neighbour follows, in the device's order. A read always gives a
  > tuple. On a write, ``None`` makes no statement, and the held value changes nothing; any other value is refused per
  > value (``NotSupportedError``), for a new neighbour too: this contract does not move a neighbour between groups.
  > Where the family requires a group, the driver's docstring names the one a new neighbour gets.
  >
  > *remote_as_origin*, *enabled_origin* and *ipv4_unicast_origin* say where the value beside them comes from. A read
  > always states one. A family without groups reads ``OWN`` or ``DEFAULT``, and ``UNSTATED`` where it does not tell
  > the two apart. On a write:
  >
  > - ``None`` and ``UNSTATED`` make no statement about the place: a value that applies already writes nothing, and
  >   another is written as the neighbour's own setting.
  > - ``OWN``: the neighbour ends with the value as its own setting, also where its group holds the same.
  > - ``GROUP`` and ``DEFAULT``: the neighbour ends without a setting of its own. This is the way back to following the
  >   group. The value stated beside it must be the one that then applies; another one is a caller error
  >   (``ValueError``) naming the field and both values, and nothing is sent. To give such a neighbour a value of its
  >   own, a caller states ``OWN`` with it.
  >
  > A family with no documented form that takes a neighbour's own setting away refuses ``GROUP`` and ``DEFAULT`` per
  > value where the neighbour holds one, naming the field. Writing the default as a value is no such form.

  *Text of the existing paragraph* "On a write, a value that applies already writes nothing …" stays, with "unless
  *..._origin* states ``OWN``" added to its first sentence.

  *What a caller meets.*

  | The caller | What happens |
  | --- | --- |
  | writes back the record it read | nothing is sent |
  | reads, sets `enabled=False` and `enabled_origin=OWN` | the neighbour is switched off by a setting of its own |
  | reads a neighbour with `enabled_origin=GROUP`, sets only `enabled=False` | `ValueError`: the group gives `True`; nothing is sent |
  | afterwards sets `enabled=True` and `enabled_origin=GROUP` | the neighbour's own setting goes, and the group's applies again |
  | builds a neighbour as today, without the new fields | as today |

- **Mechanism**: `defaulted field`. The four fields default to `None`, so released callers and drivers stay valid. An
  enum with `UNSTATED` and not a `bool | None`, because the default is a third place, and because a family that cannot
  tell must be able to say so (question 12, "Values carry their meaning"). One origin per setting, because the
  reviewed families hold each setting apart: a member can take its AS number from the group and hold its own switch.
- **Placement**: promote to `testprotocols`; carried patch.
- **Affected**: `BgpNeighbor`; `Bgp.set_bgp_config` (docstring); the 18 reference drivers; `testoperations`: no
  operation builds or compares a `BgpNeighbor` whole (to be confirmed in the `feat:` PR); `CHANGELOG.md`. A test that
  compares a read neighbour with one it built, by `==`, now differs in the new fields. It compares the fields it
  states, or uses `dataclasses.replace` on the read one. The changelog names this.
- **Neutrality evidence**: the table of P1. Four families tell own from inherited and document the way back for all or
  most settings (Junos routers, EX4400, SR OS, Arista EOS). Three need none, since a configured neighbour has no group
  (FortiOS twice, FortiSwitchOS). Four have no groups. On the other seven a read gives `UNSTATED` where the pages do
  not settle it, and the way back is refused until a page or a device check shows the form. Two facts the texts allow
  for: on Junos a neighbour in a deactivated group is off whatever it holds itself, so `enabled_origin` is `GROUP` there
  and an own "on" stays refused; on Comware the most recent command applies, so where neighbour and group both hold a
  line the origin is `UNSTATED`.

## Verification

Binds the `feat:` PR.

- Paired read: `get_bgp_config` for every field. The way back is tested per family that documents it: own setting,
  back to the group, read; and that no other neighbour and no group line changes.
- Every reference driver of the 18 families is implemented before the merge, with a line in its `EVIDENCE.md` for
  "own shown" and for the way back, each with its source or marked as open.
- Device checks, none blocking: how each family prints a member's inherited AS number and switches; whether the way back
  resets the session; the form of the way back on the seven families without one. On Huawei VRP the first check also
  decides whether today's read takes a group's IPv4 switch for the neighbour's own.

## Out of scope

- **Creating, changing and removing a group, and moving a neighbour** (open choice 1).
- **Further settings of a group** (timers, password, policies): `BgpNeighbor` does not state them either. They grow
  together, on evidence.
- **A whole BGP section that follows a profile**, on one SD-WAN family. There the first write cuts the site off from its
  profile, and this contract has no way back. It is one level above a neighbour and touches more than BGP; the `feat:`
  PR adds a `GAPS.md` entry.

## Release and migration

Lands in 0.14.0. All new fields are keyword-only with defaults. No released signature changes.

## Open choices for the maintainer

1. **May a write change a group?** Proposed: **no, not now.** *For:* on two families the documentation says that
   removing a group removes all its members, and that taking a neighbour out of a group removes that neighbour's whole
   configuration; on a third the latter also deletes the neighbour. A write of a group also moves every member, so a
   request would have to state each member again. No test needs it today. *Against:* what the read shows cannot be
   changed through the contract. A later `feat:` can lift the refusal without changing a type.
2. **A changed value beside an origin of `GROUP`.** Proposed: **a caller error**, so that a test says in so many words
   that the neighbour stops following its group. The alternative is to write the value as the neighbour's own and
   ignore the stale origin: shorter for the caller, but the request then says two things that disagree.
