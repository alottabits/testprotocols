# Design: precise types across the released contracts

| Field   | Value                                                                 |
| ------- | --------------------------------------------------------------------- |
| Status  | Implemented, unreleased                                               |
| Author  | rjvisser                                                              |
| Date    | 2026-10-05                                                            |
| Related | `docs/proposals/README.md` (question 9, precise types), `CONTRIBUTING.md` (Versioning), `docs/architecture/precise-types-families.md` (the reviewed families and substrate surveys), `docs/proposals/2026-10-05-precise-types.md` (the proposal, items P1–P12), PR #73, `packages/testprotocols/DEPRECATIONS.md` (the deprecation register), `testprotocols._compat`, `testoperations.pairs`, `testoperations._compat`, `packages/testprotocols/tests/test_typing_ratchet.py` |

## The contract model

The capability protocols define the contract. A contract change may deprecate the old
form; the deprecation is stated, and the transition belongs to the drivers and to
`testoperations`. Six rules apply, and two stated exceptions.

- **C1. No runtime transition code in `testprotocols`.** No `DeprecationWarning`, no
  conversion, no sync and no field validation in a record or a protocol module.
- **C2. A deprecated protocol member or class** keeps its declaration and gets a docstring
  paragraph, "Deprecated: use `<new>`. Removal not before the first release 6 months after
  the release that deprecates it.", and `@deprecated("<the same sentence>", category=None)`,
  imported from `testprotocols._compat`. Type checkers resolve the marker as
  `typing_extensions.deprecated` from their bundled stubs and report each use (pyright in
  strict mode; mypy with `enable_error_code = deprecated`, as this workspace configures
  it). At run time Python 3.13 and later supply `warnings.deprecated`, and Python 3.12 an
  identity marker that returns the object unchanged, so the package keeps no runtime
  dependency; nothing warns at run time. The docstring does not tell a driver how to
  transition.
- **C3. A released record field that holds a grammar as text** (ports, timestamps, the QoS
  classifier) keeps its name and position during the deprecation, its type widened to
  `<released type> | None`. A field that was required stays required; a field that had a
  default keeps its released default text (a producer may pass `None`, which reads as that
  default). The typed form is an optional keyword-only field defaulting to `None`. A driver
  fills either form, or both, describing the same value; for a field that was required, at
  least one is filled. At removal the text field goes; the typed field becomes required, or,
  where the text field had a released default, defaults to the typed form of that default.
  The record holds no sync, parsing or check: the `testoperations` readers apply the rule at
  use time. A reader that reads the text field directly sees `… | None`. Read a pair: the
  typed field when filled, else the text, else the released default's meaning. Write a pair
  (a record passed to a write member): the caller fills both forms until removal, because a
  driver not yet updated reads only the text; a driver implementing the member reads the
  typed form when filled, else the text. A caller that fills only the typed form leaves the
  text at its released default, and a driver not yet updated acts on that default.
- **C4. A released `str` field or parameter whose values form a closed vocabulary** is
  annotated `E | str` during the deprecation, `E` a `StrEnum` (or `IntEnum`) whose values
  are the released spellings; the docstring announces the narrowing to `E`. Nothing converts
  at run time: a plain string is stored as given, and a member compares equal to its
  string. A new field or parameter, with no released form, is annotated `E`.
- **C5. A record new in this release** is a plain frozen dataclass with precise annotations:
  no `__post_init__` checks and no `__setattr__`. A constraint on a field is stated in its
  docstring.
- **C6. `testoperations` owns the transition:** the `_renamed.py` accessors (the new member
  when the driver has it, else the old one); `_released.py` (`ReleasedMapping`); the public
  readers of a text/typed pair in `testoperations.pairs` (the typed field when filled, else
  the text parsed, else the released default's meaning, or a `ValueError` naming the record
  and field when the released field was required), with the parsers of the released text
  forms, which a consumer that depends on `testprotocols` and reads a pair uses too; and
  the conversion of its own released string parameters, with a `DeprecationWarning` at its
  caller (`testoperations._compat`).

**The alias exception to C2.** A renamed class may keep its old name as a plain alias of
the new class (`Old = New`) instead of a marked declaration. It applies when a released
annotation names the old class and a marked separate class would not serve it: an instance
of the new class is not an instance of a second nominal class (a record a driver builds as
`New` would not type-check where a released annotation says `Old`), and a second
declaration of a protocol is a second object that can drift from the first. With the alias
`Old is New`, so every released annotation, `isinstance` check and subclass stays valid
with no driver change. What is given up: an assignment cannot carry `@deprecated` (the
marker applies to a class, function or method), so type checkers do not report a use of
the alias; a consumer learns of the deprecation from the alias's docstring (the C2
sentence, naming the new class), the *Deprecated* changelog entry and the register row,
whose kind is `alias`. The alias form does not fit where a registry or a loader keys on
the old class as a distinct object or name: there the old class stays a separate marked
declaration. It does not fit either where the old and the new class differ in a member
(the old class then keeps its released declaration, marked). The evidence as it
stands: the class renames were proposed in pull request #66 (`archetype: managed-router`,
closed unmerged; its manifest rows M4, M5 and M35, each a class rename "with a deprecated
alias for the deprecation period": three capability protocols and one record), under the
managed-router charter (pull request #62). The exception is recorded ahead of that
archetype's resubmission, so that the register and contract-surface checks accept its
alias rows; no alias row exists until then.

**The no-period exception.** A released record field whose values a reviewed family
cannot report at all, and of which no form can be kept through a period, may be widened
to `T | None` at once, without a deprecation period. Both conditions must hold: a reviewed
family reports no value for the field (so a driver for it can only invent one), and
neither a twin field (C3) nor a rename-then-reclaim keeps the released form usable (a
twin would leave the released field required and still unfillable). The change is
recorded under *Breaking for driver authors* with its migration line. There are three
instances. The first: `WifiRadioStats.tx_retries` and `tx_failed` (`int` to
`int | None`). TR-181 gives retry counters per SSID, not per radio; Wi-Fi Data Elements
has no radio counters (checked
against TR-181 Issue 2 Amendment 21, data model `Device:2.21`, file
`tr-181-2-21-0-usp-full.xml` at `https://usp-data-models.broadband-forum.org/`):
`Device.WiFi.SSID.{i}.Stats.` holds `RetransCount`, `FailedRetransCount`, `RetryCount`
and `MultipleRetryCount` (as does `Device.WiFi.AccessPoint.{i}.AssociatedDevice.{i}.Stats.`,
per station); `Device.WiFi.Radio.{i}.Stats.` holds no retry or failed-retransmission
counter (its `ErrorsSent` and `DiscardPacketsSent` count packets not sent because of
errors or discards, not retries); and the Data Elements radio object,
`Device.WiFi.DataElements.Network.Device.{i}.Radio.{i}.`, holds no frame counter, only
channel-time shares (`Utilization`, `Transmit`, `ReceiveSelf`, `ReceiveOther`), with
retries reported per station (`...Radio.{i}.BSS.{i}.STA.{i}.RetransCount`). One
reviewed access-point family gives no retries and another no radio counters
(`precise-types-families.md`, "Wi-Fi"). The released `int` therefore forces a driver for
those families to report `0`, a false fact, and a twin field would keep that required
`int` for the whole period, which is the defect itself. The second: `ProcessInfo.cpu_time`
(`timedelta` to `timedelta | None`; proposal `docs/proposals/2026-12-02-harmonisation.md`
P10). Two reviewed router families print a process list with a process id and no CPU time
(none, or a run time in ticks of no published length), so the released required
`timedelta` leaves their drivers unable to return the list at all, and a twin field would
keep that required `timedelta` beside it, still unfillable. One reviewed gateway family
wrote a CPU time of `0` for "none", a false fact as in the first instance.
`ProcessInfo.pid` stays `int`: no reviewed family prints a process row without a process
id. The third (*added 2026-12-07*): `UplinkSelectionSettings.load_balancing_enabled` and
`active_active_vpn` (`bool` to `bool | None`; proposal
`docs/proposals/2026-12-05-unambiguous-members.md` P4). A reviewed family reports no value
for each: a reviewed SD-WAN appliance family publishes no load-balancing setting, and
several have no active-active switch, their tunnels being concurrent, or not, by design;
their drivers filled a constant or a different quantity. A twin field would leave the released
`bool` required and still unfillable. `None` is "the family has no such setting", never a
constant.

*Added 2026-12-10.* The three instances are not the whole record of released fields changed
at once. Two more change in this release without a deprecation period, outside this
exception: they are maintainer departures from the rule on released defaults and deprecation
periods (`docs/proposals/README.md`, the placement ladder), not further instances of it.
`ShapingRule.priority` is widened from `ShapingPriority`, default `ShapingPriority.NORMAL`, to
`ShapingPriority | None`, default `None`. `RoutedInterface.subnet` has its form stated (the
network as a prefix), so that a mask alone is now a `ValueError`. The maintainer's decision
of 2026-12-10 keeps both as stated Breaking changes, each departing from the written rule on
released defaults and the deprecation period by maintainer decision, since two forms could
not coexist with one meaning. The changes are recorded in the 2026-12-09 deltas of
`sdwan-appliance-protocol-design.md`, `l3-switch-protocol-design.md` and
`managed-router-protocol-design.md`, and in their *Breaking for driver authors* rows of
`CHANGELOG.md`.

*Added 2026-12-11.* Four more released forms change in this release without a deprecation
period, each a maintainer departure of 2026-12-11 from the rule on released defaults and the
deprecation period, outside the no-period exception as the two above are (proposal
`docs/proposals/2026-12-11-reversible-writes.md`, "Release and migration", *Recorded
departures*; its `feat!:` PR):

1. **`StaticRoute` breaks** (P2): the record is keyword-only, `next_hop` is renamed `gateway`,
   `interface` and `distance` are added and the name becomes a label, because two identities for
   one route cannot coexist and a re-add by name would silently add a path.
2. **`get_bgp_config()` and `get_ospf_config()` return `None` for no process** (P7), with no
   opt-in selector period, because the selector's legacy form cannot tell "absent" from "switched
   off", so a caller writing its legacy read back would keep creating a switched-off process.
3. **`RedundancyGroup` gains three required keyword-only fields** (P4), `secondary_virtual_ips`,
   `priority` and `preempt`, because a released hand-built record would otherwise take held
   settings away silently through defaults, so every released construction fails loudly with a
   `TypeError` instead.
4. **`""` on a `RoutedInterface` write removes the held primary address** (P3), because `""`
   already means "no address" on a read, so the write becomes its mirror.

Each has its *Breaking for driver authors* or *Consumer action* row in `CHANGELOG.md`, and the
first is recorded in the static-routes design's delta of 2026-12-13.

*Added 2026-12-20* (proposal `docs/proposals/2026-12-18-own-state-per-object.md`, P1, P4, P6,
P16 to P18; its `feat!:` PR, PR #132). Three records of the rules above.

1. **A departure from the rule on released defaults, for the new state fields (rule (d), D1).** A
   field that states an object's own administrative state, added to a released record (some two
   dozen), defaults to the on value and is keyword-only on every record, those laid out
   positionally included (rule (g), the maintainer's decision of 2026-12-22), so that every
   released construction keeps compiling and no two booleans can be swapped by position. A
   released, hand-built write that names an object the device holds switched off therefore
   states "on" for it from this release: the rule
   of 2026-12-11 (item 3 above) would have the field required. The argument is the one P6's
   Mechanism gives: nothing is taken away. A stopped neighbour keeps its configuration, the read
   shows the state, and the found record written back restores it; the caller who builds a
   write by hand states the on value, which is what it meant. The alternatives cost more: a
   required field breaks every released construction of some two dozen records, and "widen then
   narrow", where "not stated" means "as held" for the period, gives a missing value a meaning of
   its own (`docs/proposals/README.md`, question 12, "Omission"). The 2026-12-11 decision on
   `RedundancyGroup` stands: its three fields have no on value to default to. *Consumer action*:
   build a write from the read (`dataclasses.replace`), or state the field. The departure is
   the maintainer's, accepted with P1 on 2026-12-22 (the proposal's "Outcome").
2. **`admin_enabled: bool | None` as an instance of "cannot tell"; the ACS client switch as a
   request and a result.** `None` on these fields means the driver cannot say whether the
   object's own setting is on: the family publishes no state for it, or its form is not yet
   established. It is never a guess and never the same as "off". `UplinkStatus.admin_enabled`,
   `WanConnectionState.admin_enabled`, `PortStatusEntry.admin_enabled` and
   `PoePortStatus.admin_enabled` are the instances, as the cannot-tell member of a result enum
   is (`UNKNOWN` above). The field `enabled: bool = True` of a configuration record is not: it states the setting, and `True` is a true fact on a family
   without the setting. The two spellings follow the rule that an enum holds one kind of
   state: `admin_enabled` sits beside `state`, never inside it. The ACS client switch, which on one
   family has a write and no read, is not a `bool | None`: `None` would be "cannot tell" on a read
   and "keep as held" on a write, two meanings ("Omission"). It is a further instance of rule 2:
   the request enum `AcsClientSwitch` (`ON`, `OFF`, `AS_HELD`, an explicit choice to keep the
   switch as held) taken by `Tr069Client.set_acs` as its keyword-only `enabled`, and the result
   enum `AcsClientSwitchKind` (`ON`, `OFF`, `UNKNOWN`, the cannot-tell member) read in
   `AcsConfig.enabled`, as `RemoteLoginAuth` and `RemoteLoginAuthKind` (round 2 of the proposal,
   P18).
3. **A new check, "Kinds of state"** (`docs/proposals/README.md`, question 12): no field and no
   enum holds both a setting the caller writes and a finding of the device. A value that says
   someone switched the object off sits in the object's configuration record; a status enum has
   no such value. It is applied to every status enum the four archetypes reach, and the values
   that fail it are deprecated for the period or edited in place if unreleased:
   `VpnRole.DISABLED`, `LinkState.DISABLED`, `PoeStatus.DISABLED` and `PortAdminState` (each a
   register row), `RedundancyState.INIT` (now operational only), `ProbeVerdict.PENDING` (renamed `NO_RESULT`),
   `NtpSyncStatus.DISABLED` (renamed `NOT_RUNNING`) and `DhcpMode.DISABLED` (no longer the read of
   a server held switched off). A closed enum that a driver fills from what the device says may
   still carry the cannot-tell member above; "Kinds of state" is what keeps the two
   kinds apart, and the cannot-tell member does not stand for a setting.

*Added 2026-12-26.* Two further instances of the no-period exception, beside the three that "The
no-period exception" names, both proved by the CPE gateway's reviewed families
(`cpe-gateway-protocol-design.md`), since only the CPE archetypes compose the two records:
`WifiStation.associated_since`, `tx_bytes`, `rx_bytes`, `tx_packets`, `rx_packets` and
`tx_retries`, and `WifiBssConfig.mfp`, `dtim_period` and `captive_portal`, each widened by
`None` (proposal `docs/proposals/2026-12-25-wifi-not-reported.md` P1, P2). One reviewed gateway
family reports no counter, no retry count and none of the three settings, and another no
association time in a build without its optional mesh controller; their drivers filled `0`, the
time of the read, a constant or a value worked out from another field. All nine are required, so
a twin field would leave the released one unfillable.

*Added 2026-12-27* (proposals `docs/proposals/2026-12-27-every-rule-shown.md` P2,
`docs/proposals/2026-12-27-lan-and-routing-records.md` P3 and
`docs/proposals/2026-12-27-servers-channels-bindings.md` P1 and P3; their `feat!:` PR). Four
further instances of the no-period exception. `PortForwardRule.lan_ip` (`str` to `str | None`):
a reviewed router family holds a forward to the device itself, which names no inside host.
`VlanConfig.vlan_id` (`int` to `int | None`): a reviewed SD-WAN appliance family holds LAN
networks without a VLAN id. `AaaServerConfig.name` (`str` to `str | None`): reviewed router and
switch families hold AAA servers without a name. For these three a second field would leave the
released one required and unfillable. `LinkAggregationGroup.mode` (`AggregationMode` to
`AggregationMode | None`, the default unchanged): on the families that hold the mode on the
member ports, a group without a port has none, and a second field would leave the released one
reporting a false `LACP`.

One further case of the departure of 2026-12-11 on `RedundancyGroup` (item 3 above): the record
gains a fourth required keyword-only field, `kind`
(`docs/proposals/2026-12-27-lan-and-routing-records.md` P1). A default would name a protocol the
caller did not state, and *kind* is part of the key. With it the role of an anycast gateway changes
at once: a driver that reported `RedundancyRole.PRIMARY` reports `ACTIVE_ACTIVE` (2026-12-28; the
proposal's "Design delta", with the ground and the consumer check).

*Added 2026-12-28* (proposal `docs/proposals/2026-12-27-sla-policy-thresholds.md` P1, P2; its
`feat!:` PR). One more instance of the no-period exception, and three departures beside it. The
instance: `SLAPolicy.max_latency_ms`, `max_jitter_ms` and `max_loss_percent` (`float` to
`float | None`). On four of the five reviewed SD-WAN appliance families a policy may leave a
threshold out, so there is no figure to report, and a second field beside the released one would
leave that one reporting 150, 30 or 10, a threshold the device does not hold. The departures are the
maintainer's, from the rule on released defaults, as `ShapingRule.priority` above:

1. **The default of the three thresholds becomes `None`** (decided 2026-12-27). An omitted argument
   cannot stand for 150 ms and for "no threshold" at the same time, and the record cannot see that
   the caller omitted it.
2. **The defaults of `min_mos`, `use_remote_status`, `probe_thresholds`, `best_path_fallback` and
   `utilization_thresholds` say "none"** (decided 2026-12-28). A released call that updates a policy
   without stating a held condition takes it away. The rule of 2026-12-11 on `RedundancyGroup` (item
   3 of the note of that date) would have the fields required. That would break every released construction, also for
   the families that hold none of the conditions. `None` as "makes no statement" would give one
   record two rules, since `None` in a threshold removes.
3. **The default of `UplinkSelectionRule.when_no_path_meets` says "none"** (decided 2026-12-28), on
   the same ground: a released call that writes a rule over a held value takes the value away.

`SLAPolicy.unreported_conditions` needs no departure: a request that leaves a held word out is
refused, so nothing is lost silently. The changes have their *Breaking for driver authors* and
*Consumer action* rows in `CHANGELOG.md`; the migration builds the write from the read
(`dataclasses.replace`).

*Added 2026-12-29* (proposal `docs/proposals/2026-12-28-bgp-peer-groups.md` P2; its `feat!:` PR). Two
departures of the maintainer on `BgpNeighbor`, neither an instance of the no-period exception:

1. **`remote_as` becomes `int | PeerAs | None` at once** ("Change at once"). Released drivers fill the
   field with the group's number where the neighbour holds none, so the exception's first condition
   is not met. The old and the new meaning cannot stand in one field, and a second field would let a
   request state two numbers for one neighbour. No `testoperations` operation uses the record.
2. **The defaults of `enabled` and `ipv4_unicast` become `None`**, against item 1 of the note of
   2026-12-20 (the on value). The on value is now a statement of the neighbour's own; a default that
   makes it would take every neighbour written by hand out of its group's control. The two fields are
   not released. *Consumer action*: build the write from the read (`dataclasses.replace`), and state
   `ipv4_unicast=True` on a new neighbour that has to exchange IPv4 routes.

*Added 2027-01-01* (proposal `docs/proposals/2027-01-01-router-state-as-found.md` P6, P8, P10; its
`feat!:` PR). One more instance of the no-period exception, one change at once outside it, and one
annotation beside rule C4.

1. **The instance: `BgpPeerStatus.remote_as`** (`int` to `int | None`). Both conditions hold. The
   read lists every configured neighbour, and a reviewed router family's report leaves a disabled
   one out, so its driver can only invent a number; two reference drivers filled `0`. A twin field
   would leave the released `int` required and still unfillable. `None` is "the report gives no
   number", never "no number is configured". Consumer check: no `testoperations` operation reads
   the field; a consumer that calculates with it handles `None`.

2. **`MemoryUtilization`, its three optional figures**, changed at once
   (`docs/proposals/README.md`, "Change at once"), not an instance of the exception: a released
   guarantee ("reported together or not at all") ends, and no type changes. The ground is that the
   old result was silently wrong: one router family prints free and cached memory and an estimate,
   and nothing called shared, and its driver reported the estimate as `free_bytes`, about three
   times the free memory. Consumer check: no `testoperations` operation reads the three figures; a
   consumer that checks one of them and uses another checks each.

3. **`AaaClient.update_server(acct_port: int | NoAccounting | None)`.** C4 asks for the bare enum
   on a new parameter. The `int` is a port number and no other form of the enum, whose one member
   asks to take the port away, so the parameter is a recorded exception (`OPEN_VOCABULARY` in
   `scripts/contract_surface.py`).

The members that join `LoginSource` (`ServerById`, `DevicePassword`) are a frozen record and a
plain `Enum`, so none equals a server name, as before.

*Added 2027-01-02* (proposal `docs/proposals/2027-01-02-router-settings.md` P5, P6; its `feat:` PR).
One annotation beside rule C4 and one change at once.

1. **`AaaClient.update_server(source, source_interface, timeout_ms)`**, each `str` or `int` beside
   `NoOwnSetting` and `None`. C4 asks for the bare enum on a new parameter. The text and the number
   are an address, an interface name and a time, no other form of the enum, whose one member asks to
   take the server's own value away, so each parameter is a recorded exception as `acct_port` is
   (`OPEN_VOCABULARY` in `scripts/contract_surface.py`).

2. **`VpnHub.name` and `VpnPeerStatus.name`** change their meaning at once
   (`docs/proposals/README.md`, "Change at once", first ground) on the families whose hub entry
   holds a tunnel address; no type changes. *name* is the address or host name the hub is reached
   at, where a driver gave a name of the test bed before: the two cannot share one field with one
   meaning. Consumer check: no `testoperations` operation builds a `VpnHub`. `verify_home` reads the
   sessions, and its deprecated `HomeDetails.peer_states` holds, for a name with several records,
   the state they share, as before.

**Why the runtime warning left `testprotocols`.** The released rung-5 rule announced a
deprecation with a runtime `DeprecationWarning` and normalised an old input form with a
shared helper that warned. Applied to the records and protocol modules of
`testprotocols`, it put transition code in the contract package, and a first
implementation of this change that did so produced four findings, which C1 rests on:

1. Records stopped being plain dataclasses: equality, hashing, `dataclasses.replace`,
   truthiness and `dict(record)` each needed special handling, and each produced a fix.
2. The warning's stack level named the wrong caller on one supported Python version: the
   same test passed on CPython 3.13 and failed on 3.12.
3. A consumer running its tests with warnings as errors would fail at run time on upgrade,
   for code that type-checks, before it had a chance to migrate.
4. The warning cannot tell a driver how to transition anyway: the driver knows its device,
   the contract does not.

The deprecation period itself (until the first release 6 months after the release that
deprecates it) is kept. This formula subsumes the released "and at least one MINOR release,
whichever is later": a removal is a *Breaking for driver authors* entry, and the Versioning
table in `CONTRIBUTING.md` makes any release carrying one a MINOR bump, so a removal release
is always a MINOR. `testoperations` keeps the runtime warning for its own
operations' released forms (C6), where the warning names the operation's caller. The
change governs the rung-5 items of the retypes below; it adds no protocol member of its
own.

Each deprecation is a row of the deprecation register,
`packages/testprotocols/DEPRECATIONS.md`, with its earliest removal: the first release 6
months after the release that deprecates it.

## Purpose

The proposal review asks every added or changed member to be typed precisely
(question 9). Members released before that question existed are not all typed
that way: closed vocabularies are plain `str`, grammars are text, absent values
are `""` or `0`, and some records are `Any`. This document records how the
released contracts are brought to precise types without breaking a caller or a
driver in one step: every retype is a deprecation (widen, then narrow), and the
shapes below are the only ones used.

## The precise-types rule

- A value from a closed set (a mode, state, action, direction, protocol) is an
  `Enum` (`StrEnum` or `IntEnum`), never a free-form `str` and never a
  `Literal`. A set a registry closes is a pure enum.
- A vocabulary a device may legitimately extend (connection states, DNS record
  types, EAP methods, accounting types, presence words) stays `str`: the docstring
  lists the common values in prose, and the driver reports its own word. Such a
  vocabulary is not enumerated and has no companion field.
- `str` stays only for open values: interface, object, route, server, zone,
  file, BSS and user names, and similar.
- A grammar held as text (port lists, `(kind, value)` pairs) becomes a typed
  record; the text form stays readable during the deprecation period.
- Records are dataclasses, never a `dict` or a bare `tuple`; a new record is
  `@dataclass(frozen=True)` unless it extends a model that is already mutable.
- An absent value is `X | None`, never an empty-string or zero sentinel.
- No explicit `Any` in a signature or field. mypy enforces it
  (`disallow_any_explicit` for `testprotocols.*` and `testoperations.*`); the
  exceptions are released signatures, marked line by line (see
  "Exemption policy for explicit `Any` and `object`" below). `tests/test_typing_ratchet.py`
  is the second line of defence, because pyright has no such rule: it counts
  the non-exempt `Any` (ceiling 0) and pins the exempted lines per class (11
  deprecation-period lines and 15 compatibility lines).
- No `object` as a type in a public signature or field either: it is as imprecise as
  `Any`, and no checker flags it, so the ratchet is the only defence. It counts `object`
  the same way (ceiling 0) and pins the exempted lines per class and package.
- The checker configuration (`pyproject.toml`): pyright in strict mode with
  `reportDeprecated = "error"`; mypy in strict mode with `enable_error_code =
  ["explicit-override", "exhaustive-match", "deprecated"]` and `disallow_any_explicit`
  for both packages. The dev group requires `mypy>=1.17`: `deprecated` came in mypy 1.14
  and `exhaustive-match` in 1.17, and an unknown code in `enable_error_code` fails the run.

*Added 2026-12-07* (addendum `docs/proposals/2026-12-07-unambiguous-members-addendum.md`, P4).
One `Literal` in the contract, an exception confined to the placement ladder's opt-in selector:
`SiteToSiteVpn.get_vpn_exclusions(form: Literal["legacy", "current"])`, the ladder's own
spelling of the selector for values coming out (`docs/proposals/README.md`, the placement
ladder, "an **opt-in selector**: `form="legacy"` stays the default for the period while callers
opt into `form="current"`"), and its first use. The selector picks a return form during a
retype; it is not a domain value, and a closed set of values stays an enum, never a `Literal`,
as before. The same item puts a plain `Enum` in a `str` union: `VpnExclusion.exit: str |
UplinkClass | ExclusionExit`, where `ExclusionExit` (its one member `DEVICE_CHOICE`) is a plain
`Enum`, not a `StrEnum`, so that no uplink name equals the member. It follows
`LoginSource`, whose members beside `str` are plain `Enum`s and a record, never equal to a name
(`docs/architecture/managed-router-protocol-design.md`, `OperatorLogin`).

## The cannot-tell member

*Added 2026-12-06 (maintainer decision of 2026-12-05; the PR #115 review, note N3 of the
proposal reviewer's first round, asked for the pattern to be recorded here).*

A closed enum that a driver fills from what the device says may carry one member that names
no value and says the driver cannot tell. It comes in two spellings, by what is missing:

- **`UNKNOWN`**, on a state or status enum: which of the enum's states applies is not
  known. Either the device says so itself (a link with no health data yet, the precedent
  `UplinkState.UNKNOWN` of "WAN-edge models" below), or it printed a word the driver's
  mapping does not hold. Further instances: `WanStatus.UNKNOWN`, `NtpSyncStatus.UNKNOWN`,
  `UplinkTranslationState.UNKNOWN`. For a word it does not recognise the driver reports
  the member instead of raising and instead of the nearest state
  (`docs/archetypes/README.md`, "Unrecognised word").
- **`UNSTATED`**, on an enum that tags a result: the family publishes the figure and does not
  say the property the tag names. Instances: `CpuCoverage.UNSTATED`, `ProbeSpan.UNSTATED`,
  `UptimeStart.UNSTATED`, `OspfAddressFamily.UNSTATED` (2026-12-26),
  `SyslogTransport.UNSTATED`,
  `EchoCount.UNSTATED` (2026-12-27).

Neither is the `OTHER` member the proportionality question rejects
(`docs/proposals/README.md`, question 10). That `OTHER` stands for device words the enum does
not name, so an enum that needs it enumerates an open vocabulary and should be a `str`. The
cannot-tell member stands for no value: the set of values stays closed, and the member says
which of them applies is not known.

A member that names a closed remaining case is a third thing, and question 10 does not reject
it either. `UplinkTranslationState.OTHER` is the instance: "translated another way (to a pool
or another address)". With `OWN_ADDRESS` and `UNTRANSLATED` it covers every possibility, so
the set is closed, and the member states a fact about the device: the uplink's traffic is
translated, and not to the uplink's own address
(`docs/architecture/managed-router-protocol-design.md`, "2026-12-05 — outbound source NAT in
two pairs, one meaning each", the maintainer's decision of that date). That enum carries
`UNKNOWN` beside it, for a translation word the driver does not recognise (the same document,
"2026-12-06 — one writer covers both pairs"). `OspfAddressFamily.NONE` (2026-12-27) is a second
instance: "the process holds no address family" is a state the device shows, so it is not
`OspfAddressFamily.UNSTATED`, which keeps the one meaning that the device does not say which.

Three rules keep the cannot-tell member from becoming a rejected `OTHER`:

1. It is never the name for a state the device does report and the enum lacks. A state a
   reviewed family reports is a member of its own, or the enum is not closed.
2. It is a member of result enums only. An enum a caller passes has no cannot-tell member;
   where the caller may leave the choice to the device, that is an explicit member of the
   request enum (`CpuScope.ANY`), and the request and the result are two enums
   (`CpuScope`, `CpuCoverage`).
3. It carries no companion field for the unrecognised word. A test that needs a state
   requires that state; the word itself is the driver's to log.

A released enum without the member gains it as an added enum member, which the contract
surface check reports as an addition; a consumer that matches the enum exhaustively adds
the case.

*Added 2026-12-07* (proposal `docs/proposals/2026-12-05-unambiguous-members.md`, P2, P8 to
P11). Further instances of `UNKNOWN`: `BgpSessionState.UNKNOWN` and `VpnPeerState.UNKNOWN`,
whose docstrings now give it the cannot-tell meaning (the released `BgpSessionState`
sentence, "absorbs vendor representations that do not map to an FSM state", read as an
`OTHER` and is replaced); `RouteOrigin.UNKNOWN`, narrowed to "the origin is not known" once
every printed origin has a member; the cannot-tell sentence on `RedundancyState.UNKNOWN` and
`DslLineStatus.UNKNOWN`; and `UNKNOWN` added to the four result-only enums new in this
cycle, `ProbeVerdict`, `WpsSessionState`, `CellularTechnology` and `HostAttachment` (a word
the driver does not recognise, and nothing else). Further instances of `UNSTATED`:
`UplinkStateBasis.UNSTATED` (what the uplink's state reflects) and `VpnMetricsSpan.UNSTATED`
(what a session's figures cover). `StpMode` breaks rule 2: it is both the request enum of
`SpanningTree.set_mode` and the result enum of `get_mode` (and of `BridgeConfig.stp_mode`),
and its `UNKNOWN` may also absorb modes the enum lacks, which rule 1 excludes; it is
recorded for a split into a request enum and a result enum (`GAPS.md`, 2026-12-07), and until
then `StpMode.UNKNOWN` on a write is a caller error (`ValueError`).

*Added 2026-12-07* (addendum `docs/proposals/2026-12-07-unambiguous-members-addendum.md`, P5
and P1). The `UNKNOWN` spelling gains a third source: an object the driver cannot state under
"Ambiguous object" (`docs/archetypes/README.md`). On `UplinkState.UNKNOWN` (P5) the product's
own indicators for the uplink disagree (two health checks that measure it report different
states), and the driver never picks one ("Nothing picked"); disagreeing indicators are not a
state the enum lacks, so rule 1 holds, and `UNKNOWN` keeps one meaning, the driver cannot say.
On `VpnPeerKind.UNKNOWN` (P1), a member of a result enum only (rule 2), the third source is
that the driver cannot place the identifier the device prints for the far end; a kind word the
driver does not recognise is the existing second source ("Unrecognised word"). The
addendum's items state these further instances of the rules. `UNSTATED`:
`CapacityEnforcement.UNSTATED` (P12, the cannot-tell member of a result enum, never a guess at
`INFORMATIONAL`) and `UrlMatchKind.UNSTATED` (P10, the result tag, apart from the request enum
`UrlMatch`). No cannot-tell member, by rule 2: `ExclusionExit` (P4; an exit the driver cannot
state comes under "Ambiguous object" and the read raises) and `WebAction` (P10; passed and
returned, so an action word the driver does not recognise makes the read raise). No `UNKNOWN`,
so an unrecognised word makes the read raise, naming the rule: `RuleAction` and the new
`TrafficLogging` (P11); `MalwareMode` and `ShapingPriority` have no cannot-tell member either, and
a value they cannot state raises under "Ambiguous object" (P11). (*Added 2026-12-10*: for
`ShapingPriority` this now holds only where the SD-WAN appliance design's delta of 2026-12-09
leaves the read raising; a device level with no documented neutral level reads
`ShapingRule.priority` `None` beside `priority_level`.) `HostAttachment.OTHER` (P9) is
a closed remaining case, as `UplinkTranslationState.OTHER` is: the gateway states that the host
is on a medium outside the list it can name, apart from `UNKNOWN` (a word the driver does not
recognise) and from `LanHost.attachment` `None` (the gateway does not state the medium).

*Added 2026-12-11* (proposal `docs/proposals/2026-12-11-reversible-writes.md`, P8 and P10; its
`feat!:` PR). One exception to rule 2, by the maintainer's decision of 2026-12-11: `SecretForm`
(`CLEAR`, `DEVICE_STORED`, `UNREADABLE`) is one enum for the read and the write, carried in the one
record `Secret`, although `UNREADABLE` is a member only a device reports. The reason: one `Secret`
type lets a value that was read be written back unchanged, which the "Undo" rule
(`docs/archetypes/README.md`) rests on; two types would make every restore convert. The write
rejects `UNREADABLE` with `ValueError`, before any write. A further instance of rule 2 as written:
the remote-login modes of `OperatorLogin` are two enums, the request enum `RemoteLoginAuth`
(`LOGIN_ORDER`, `PASSWORD`, `LOCAL_ACCOUNTS`, `NONE`, and `AS_HELD`, an explicit choice to keep a
line's mode as held, not a cannot-tell member) and the result enum `RemoteLoginAuthKind` (the same
four and `UNKNOWN`, a mode word the driver does not recognise); a read written back maps each
result member to the request member of the same name and `UNKNOWN` to `AS_HELD`, a transition for
`testoperations` (rule C6).

*Added 2026-12-26* (proposal `docs/proposals/2026-12-15-wan-mode-split.md`, P1, P2, P3 and P6;
its `feat!:` PR), in place of the sentence that recorded `WanMode` as a breach of rule 2.
`WanMode` and `WanModeKind`, and `WanIpv6Mode` and `WanIpv6ModeKind`, are further instances of
rule 2, as `AcsClientSwitch` and `AcsClientSwitchKind` are: the request enum has `AS_HELD`, an
explicit choice, and the result enum has `UNKNOWN`. So are `WanKeep` (`AS_HELD`) and
`WanUnreported` (`NOT_REPORTED`), which stand beside a tag, a service name or an interface
name; each is a plain `Enum`, so it never equals a name. No field admits both: the credentials
are split into `PppoeCredentials` and `HeldPppoeCredentials`, and the `SecretForm` exception
above is not extended.

One exception to rule 1, by the maintainer's decision of 2026-12-25: until a proposal after
0.14.0, four states a device does report read `UNKNOWN`, although the rule asks for a member of
its own for each: IPv4 switched off and IPv4 carried over IPv6 (DS-Lite) in `WanModeKind`, IPv6
in a tunnel and a DHCPv6 address without a prefix in `WanIpv6ModeKind`. Both docstrings name
them, and `GAPS.md` (2026-12-26) carries them. A member added to a result enum later breaks no
record and no signature.

*Added 2026-12-26* (proposal `docs/proposals/2026-12-25-router-and-switch-records.md`, P8, P9
and P11; the maintainer decided on 2026-12-26, open point 7). A second exception to rule 2,
beside `SecretForm`: `DiscardNotice` (`SENT`, `SILENT`, `UNSTATED`) serves the read and the
write of the one record `StaticRoute`, so that a route that was read can be written back
unchanged. Unlike `SecretForm.UNREADABLE`, which a write rejects, `UNSTATED` is taken on a
write: it means that the caller makes no statement, and the driver touches no setting that
decides the notice. A family takes it only where its read can give nothing else, and refuses it
per value elsewhere. The exception was for this enum only; those
added since are named below, each with its proposal. `RemoteLoginAuthKind` gains
`OWN_ORDER`, a state the device does report (rule 1), and a read written back maps it to
`AS_HELD`, as it does `UNKNOWN`. `LoginSource` is `str | LocalAccounts | AaaProtocol | NoCheck`
(`ServerById` and `DevicePassword` joined it on 2027-01-01):
`AaaProtocol` becomes a plain `Enum`, as every enum of that union is, so that none equals a
server name.

*Added 2026-12-27* (proposal `docs/proposals/2026-12-25-syslog-transport.md`, P1).
A third exception to rule 2, by the maintainer's decision of 2026-12-27: `SyslogTransport`
(`UDP`, `TCP`, `TLS`, `BEEP`, `UNSTATED`) serves the read and the write of the one record
`SyslogServer`, and `UNSTATED` is part of its key, so that a destination whose transport neither
the device nor its documents state is reported, and can be written back. On a write it asks for
the destination without choosing a transport. A family takes a new one only where its setting, or
the form of it, names no transport and no document states one; it refuses it per value elsewhere,
and keeps a held destination that reads so. The enum has no `UNKNOWN`: a word the driver does not
recognise makes the read raise, naming the entry. A state the device does print is never
`UNSTATED` (rule 1).

*Added 2026-12-27* (proposal `docs/proposals/2026-12-27-servers-channels-bindings.md`, P6). A
further exception to rule 2, by the maintainer's decision of 2026-12-27: `BindingSource` is both
the request enum of `FirstHopSecurity.set_dai` and the result enum of `FhsBinding.source`, and
gains `UNKNOWN` for reads only. A second enum would change the released type of
`FhsBinding.source`. `BindingSource.UNKNOWN` as a request is a caller error (`ValueError`), as
`StpMode.UNKNOWN` is; the split is recorded in `GAPS.md` (2026-12-27).

`EchoCount` (`UNSTATED`; proposal `docs/proposals/2026-12-27-probes-and-routes-shown.md`, P1) is
one more exception to rule 2, accepted by the maintainer with that proposal (2026-12-28): it serves the read
and the write of `ProbeConfig`, as `DiscardNotice` does for `StaticRoute`. In a read it says
that the probe holds no number of its own and that the family's documentation states no default.
In a request it is that same state: the driver writes no number and removes a held one. It never
says that the caller cannot tell.

## Deprecation shapes

Each retype names one of these shapes. A deprecation is stated, not implemented:
`testprotocols` carries no code for it. A deprecated protocol member, model or property
keeps its declaration and gets a docstring paragraph ("Deprecated: use `<new>`. Removal not
before the first release 6 months after the release that deprecates it.") and the standard
`@deprecated` marker with the same sentence, imported from `testprotocols._compat` (no
runtime dependency: see C2). The marker is passed `category=None`, so it is seen by the type
checkers (pyright's `reportDeprecated`, an error in strict mode; mypy with
`enable_error_code = deprecated`, as this workspace configures it) and nothing warns at run
time. `packages/testprotocols/tests/typing/deprecated_usage.py` uses every marked
name under `# type: ignore[deprecated]`; a missing marker leaves that ignore unused, which
fails both checkers. A deprecated parameter or field cannot carry the marker: its docstring
states it. A renamed class kept as a plain alias (`Old = New`) carries none either: the
alias's docstring states it (the alias exception to C2, under "The contract model"). A released plain attribute (`HTTPResult.code`) cannot carry it either: a property
in its place would change the attribute's released writability. The transition belongs to the
drivers and to `testoperations` (the public readers of either form and the parsers of
released text forms in `testoperations.pairs`, and `coerce_enum` in `testoperations._compat`
for an operation's own released `str` parameter).

- **Shape 1: a released `str` parameter becomes an enum.** The parameter is
  annotated `E | str`. A driver converts it once, at its boundary and before any
  device I/O; any other string raises `ValueError`. A `testoperations` operation
  converts its own released parameter with `testoperations._compat.coerce_enum(E, value,
  what=…)`: a member passes, a plain string naming a member warns (`DeprecationWarning`,
  at the operation's caller) and converts, any other string raises `ValueError` listing
  the legal values, and a value of another type (`None`, `bytes`, a `bool`, a `float`, a
  list) raises `TypeError`. For an `IntEnum` an `int` is a legal type, so a number that
  names no member is a `ValueError`.
- **Shape 1i: a released `str` parameter that is really a number becomes
  `int`.** The parameter is annotated `int | str`; a driver converts a numeric
  string, and a non-numeric string raises `ValueError`.
- **Shape 3: a released model field becomes an enum.** The field is annotated
  `E | str`, where `E` is a `StrEnum` (or `IntEnum`) whose values are the released
  spellings. Nothing converts at run time: a plain string is stored as given, and a
  member compares equal to its string. The docstring announces the narrowing to `E`.
  A field with no released form is annotated `E`.
- **Records hold no code.** A record new in this release is a plain frozen
  dataclass with precise annotations: no `__post_init__` checks and no
  `__setattr__`. A constraint on a field (not negative, 1 to 65535, at most another
  field) is stated in the docstring.
- **Shape 4(ii): a released field holding a grammar becomes structured.** A
  new typed field is added beside the text field, and a driver fills either
  form (below).
- **Shape 4p: a free-string tool parameter becomes typed keyword
  parameters.** The typed keyword-only parameters are added; the old string
  parameter stays, documented as deprecated; passing both raises `ValueError`. No parameter changes position.
- **Shape 5: a tuple, dict or `Any` record return becomes a dataclass.** A new
  member name returns the dataclass. The old name is documented "Deprecated
  name of …" and an implementer delegates to the new one. `testoperations` callers move to the new name through a
  typed fallback accessor, new name first, then the old, in
  `testoperations/_renamed.py` (each accessor casts to a callable Protocol whose
  shape a typing-only test checks against the contract). Where the old return
  holds more than the record (a tool's full parse, or device text), the old
  name is not a delegation: the driver keeps its released output until the
  removal step, and the member's docstring says so.
- **Shape 6: announced only.** A return narrowing to an enum, and a `""`,
  `0` or `"any"` placeholder becoming `None`, get a docstring sentence and a
  *Deprecated* changelog entry. The type changes at the removal step.

A narrowing that takes effect at once (a value that was never meaningful now
raises) is recorded under *Changed* in the changelog.

## Text and typed fields: either form

A shape 4(ii) retype keeps a released text field and adds its typed successor.
The record holds no code for the pair: no sync, no parsing and no check.

- The released text field keeps its name and position; its type widens to
  `<released type> | None`. A field that was required stays required (a driver
  that fills only the typed form passes `None`); a field that had a default keeps
  its released default text (`"any"` for the `L3Rule` ports, `""` for the `NatRule`
  ports), and a producer may pass `None`, which reads as that default.
- The typed field is keyword-only and defaults to `None`.
- A driver fills either field, or both; when both are filled they describe the
  same value. For a field that was required, at least one is filled. At removal
  the text field goes; the typed field becomes required, or, where the text field
  had a released default, defaults to the typed form of that default.
- `testoperations.pairs` reads a pair, for the operations and for any consumer: the typed
  field when filled, else the text parsed, else the released default's meaning, or `ValueError` naming the
  record and field when the released field was required. Where the typed field
  holds `None` as a value (`SecurityEvent.timestamp`: no time reported;
  `QosRule.classifier`: every frame), a record with both fields `None` reads
  as that `None`, because the typed `None` is a real value; only
  `FirewallRule.dst_port` raises. The parsers of the text forms live there too.
- A record also flows into a driver through a write member (`PacketFilter.add_rule`,
  `Nat.add_nat_rule`, the `L3Firewall.set_*_rules` members, `SwitchQos.set_rules`).
  A caller building one fills both forms until removal: a driver not yet updated
  reads only the text. A driver implementing the member reads the typed form when
  filled, else the text. A caller that fills only the typed form leaves the text at
  its released default (`"any"`, `""`), and a driver not yet updated acts on it: a
  rule meant for some ports would apply to any port, or to none.
- At removal, a pair whose text field had a released default (`NatRule` and `L3Rule`
  ports) gives the typed field a `()` default, the typed form of `""` and `"any"`, so a
  caller that never set the ports changes nothing, before or after removal.
- A reader that reads the text field directly sees `… | None`; this is listed
  under *Breaking for driver authors*.

## Retypes

Each retype that has landed, with its shape. A capability's own design document,
where one exists, also records its retype.

- **Firewall, NAT and conntrack vocabularies** (shapes 1, 3 and 6). Four
  enums in `testprotocols.models`: `Chain` (`INPUT`, `OUTPUT`, `FORWARD`),
  `FirewallRuleAction` (`allow`, `deny`, `reject`, `log`, `alert`: a released implementer
  reports `alert`), `NatMode` (`snat`,
  `dnat`, `1to1`) and `PortMappingProtocol` (`tcp`, `udp`, `tcp-udp`). A rule's,
  NAT rule's and connection's transport is the existing
  `RuleProtocol`; a chain default policy is `DefaultAction`. The `chain`,
  `policy`, `mode` and `protocol` parameters of `PacketFilter`, `Nat`
  and `Conntrack` are `E | str` and a driver coerces once at each member
  (shape 1). The four closed vocabularies on `FirewallRule`, `NatRule`,
  `PortMapping` and `Connection` are shape 3: `E | str`, stored as given. A connection's `state` stays `str`: the released contract
  listed nine TCP states, `UNREPLIED` and `ASSURED`, "or driver-specific
  values", so the device reports its own word and the docstring lists the common
  ones. A conntrack `state` filter is the same word. A conntrack `protocol` filter of `any` is refused: a
  flow has one transport, and `Connection.protocol` is never `RuleProtocol.ANY`
  (stated in its docstring). `get_default_policy` keeps returning `str`
  (shape 6, announced only).
- **Firewall and NAT ports and counters** (shapes 4(ii), 5 and 6). `FirewallRule`
  gains `dst_ports` and `NatRule` gains `dst_ports` and `translated_ports`, each a
  `tuple[PortRange, ...] | None` beside its deprecated text field (either form).
  `FirewallRule.dst_port` stays required (`str | None`). The released `NatRule`
  contract used `""` for no port, which stays the default of the `NatRule` text
  fields and reads as no port (`"any"` reads the same), while `FirewallRule` reads `"any"` as any port. The
  `NatRule` cidr and translated-address `""`
  placeholders are announced only (shape 6). `RuleCounters(packets, bytes)`
  replaces the `(int, int)` tuple: the new members
  `PacketFilter.get_rule_counter_values` and `Nat.get_nat_rule_counter_values`
  are mandatory (breaking for driver authors), the old names deprecated (shape 5).
  `testoperations` does not call either old name.
- **SD-WAN models** (shapes 4(ii) and 6). `L3Rule` gains `src_ports` and
  `dst_ports`, `tuple[PortRange, ...] | None` beside the deprecated `src_port` /
  `dst_port` text (either form; the text keeps its released default `"any"`).
  `SecurityEvent` gains `timestamp: datetime | None` beside the deprecated
  ISO-8601 `ts`, which stays required and in its released position. The text
  parser is `datetime.fromisoformat`; a timezone-naive value stays naive and no
  zone is assumed. The `"any"` cidr placeholders
  of `L3Rule`, the `""` placeholders of `UplinkStatus` and `NetworkAttachment.segment`
  are announced only (shape 6).
- **WAN-edge models** (shape 3 and the orphan deprecation). `LinkStatus.state`
  and `LinkHealthReport.state` are `UplinkState` (shape 3): the released words `up`,
  `down` and `degraded` are existing members, and `UplinkState` gains `UNKNOWN`
  because the reference implementer reports `"unknown"` for a link with no health
  data (a value the released contract did not forbid, so it must keep working); an
  `UplinkState` is not the appliance's state of record, only the shared vocabulary.
  `AppFlow.category` stays `str`: the product's own word, whose common values are
  the `ApplicationCategory` values. `VPNPeerStatus` and
  `TrafficShapingRule` have no capability using them and no successor: both are deprecated with
  the `@deprecated` marker and stay exported from `testprotocols.models` as released, so
  a consumer's type checker reports a use and nothing warns at run time.
  `TrafficShapingRule.match` is `Mapping[str, object]` (an exempted line, deprecated
  form). `ShapingRule` is not a drop-in successor: its match is one `(match_type, value)` pair, so it cannot express the
  dict match (destination prefix, source prefix, protocol, port) a reference
  consumer builds into `TrafficShapingRule`.
- **Switch QoS classifier** (shape 4(ii)). `QosRule.classifier` is
  `QosClassifier | None` beside the deprecated `match` text, which stays required. `QosClassifier`
  is a frozen record of neutral fields: `vlan`, `protocol` (`RuleProtocol`),
  `src_ports` and `dst_ports` (`PortRange` tuples); a field left out places no
  restriction. The released contract described `match` as a vendor-neutral
  expression "by VLAN, protocol, or port" and gave it no grammar, so free text is
  legal and a pinned test used `"vlan 10"`. The reference producers write a comma
  list of `key=value` terms over a VLAN, a protocol, and source and destination
  ports (a port, or an `a-b` range). The parser accepts that list (protocol in any
  letter case, `any` is `RuleProtocol.ANY`); text that is not such a list has no
  classifier: the reader gives `None`, and `match` keeps the text exactly as given.
  A term given twice raises `ValueError` in the reader. A rule holds one source and one destination range at most, because
  the text spells one range per direction.
- **Telemetry and policy** (shapes 5 and the no-successor deprecation). `Telemetry`
  replaces the `dict[str, Any]` that `Router.get_telemetry` returned (shape 5):
  `Router.read_telemetry() -> Telemetry` is a new mandatory member, and the old name
  is deprecated in its favour. The old member keeps its released `dict[str, Any]` return
  until its removal (a deprecation-period exemption), as the other deprecated readers do; a
  driver returns the reported fields of `read_telemetry()`. The fields come from evidence,
  not from design. The released docstring said only "a dict of current device
  telemetry data" and named no key. The only implementer in the consumer examples
  (a Linux router) returns `uptime_seconds`, `cpu_load_percent` and
  `mem_used_percent`, all floats, and omits a CPU key when it cannot read one; so
  `Telemetry` has exactly those three fields and no other (a temperature or load average
  would be a guess). Each is `None` when the device does not report it, and
  `uptime_seconds` stays required, so a driver states the absence. The uptime is
  `float | None`, not `float`: `SdwanApplianceDevice` composes `routing: Router`, and
  `GAPS.md` 2026-06-11 ("appliance health / online capability") records that host-shaped
  health was kept off the cloud-managed appliance and that an uptime read there has the
  shape `float | None`. A required `float` would force a host-shaped read onto that
  archetype. Each value given is a finite, non-negative number, stated in the docstring
  (the record does not check it). `testoperations` does not
  call `get_telemetry`, so there is no accessor in `_renamed.py`.
  `SdwanPolicyManager.apply_policy` is deprecated with no successor (the typed
  steering and SLA members cover it) and keeps its name and place; `Any` becomes
  `object` (`dict[str, object]`, an exempted line, deprecated form). A `Mapping` parameter would be the wider type, but
  a protocol parameter wider than an implementer's `dict` parameter makes the
  implementer fail to conform statically, so the parameter stays a `dict`.
- **Segmentation deny scope** (shape 1, `testoperations`). `build_deny_rule(scope,
  proto)` takes `DenyScope | str` (`DenyScope`: `HOST`, `SUBNET`, defined in
  `testoperations.segmentation`) and `RuleProtocol | str`; both are coerced once at
  the top with `coerce_enum`, so a bad word raises before a rule is built. The
  released text accepted `"host"`, `"subnet"` and a `RuleProtocol` value, all of which
  still work and now warn. The released ``ValueError`` for an unknown scope read
  `unknown rule scope 'vlan' (expected 'host' or 'subnet')`; it now reads
  `scope: 'vlan' is not one of ['host', 'subnet']` (same exception type, still names
  `scope`).
- **Wi-Fi vocabularies** (shapes 1, 1i, 3, 5 and 6). Seven closed
  enums in `testprotocols.models`, all equal to their released
  strings: `WifiBand` (`2.4GHz`, `5GHz`, `6GHz`), `WifiSecurityMode` (the eight words
  of the `create_bss` docstring, `WPA2-WPA3-PSK-Mixed` included), `MfpMode`,
  `WifiAclMode`, `WifiPhyMode`, `ChannelWidth` (an `IntEnum`) and `MeshRole`. The `band`, `security_mode`, `mfp`, `mode`, `bandwidth_mhz` and
  `set_acl_mode` parameters are `E | str` (`ChannelWidth | int`), converted by the
  driver once; a plain `int` naming a `ChannelWidth` is that member (the number is the
  value, not a deprecated spelling). `WifiClient.set_wlan_scan_channel` takes `int | str`
  (shape 1i). The model fields (`WifiBssConfig`, `WifiStation`, `WifiNeighbor`,
  `WifiChannelUtilization`, `WifiRadioStats`, `WifiMeshLink`, `WifiAcl`,
  `WifiMeshStatus`, `WifiMeshNode`) are shape 3, stored as given. Decisions
  taken on evidence rather than from a first assessment: `WifiNeighbor.security_mode` stays free text
  (a best-effort identification of a foreign network); `WifiClient.wifi_client_connect`'s
  `security_mode` stays `str | None` because the only implementer passes a client
  key-management word (`NONE`, `WPA-PSK`, `WPA-EAP`), not an access-point
  `WifiSecurityMode`; `WifiClient.iwlist_supported_channels(wifi_band)` keeps its
  `wifi_band: str` because that implementer passes `"2.4"` and `"5"`, not `WifiBand`
  values; `WifiRadio.set_mode` documents that a compound mode (`"n/ac/ax"`, which the
  released contract allowed at a driver's discretion) names no member and is the
  driver's own `str`, and may leave the radio operating further modes as well.
  `get_mode -> str` is shape 5: a radio operates a set of modes at once (TR-181
  `Device.WiFi.Radio.{i}.OperatingStandards` is a list), so the new mandatory member
  `get_modes(band: WifiBand) -> frozenset[WifiPhyMode]` replaces it (breaking for driver authors)
  and `get_mode` keeps its released `str`; `testoperations` does not call either.
  `list_radios` and `get_bandwidth` returns are announced (shape 6).
  `WifiSecurityMode.WPA3_EAP_192` is the WPA3-Enterprise 192-bit mode (CNSA suite,
  Suite B). `WifiBss.create_bss` and `set_security` state that the WPA3-only modes
  (`WPA3_SAE`, `WPA3_EAP`, `WPA3_EAP_192`), `OWE` and any BSS on 6 GHz require
  management-frame protection, so a driver applies `REQUIRED` whatever `mfp` says
  and the paired read reports `REQUIRED` (a driver that reported `optional` for such a BSS
  changes; recorded under *Changed* with its migration line). `WifiRadioStats.tx_retries`
  and `tx_failed` become `int | None` under the no-period exception (see "The contract
  model"; breaking for driver authors; still required, in their released positions):
  TR-181 and Wi-Fi Data Elements define no per-radio retry or failed count and not every
  access-point API reports one, so `None` means not reported, never `0` as a stand-in. `WifiStation.capability_flags`
  stays `list[str]`: the device's own words (`HT`, `VHT`, `HE`, `EHT`, `MLO` and
  whatever else the driver reports), listed in the docstring.
  `WifiClient.iwlist_supported_channels -> list[str]` is shape 5: the new mandatory
  member `supported_channels(band: WifiBand) -> list[int]` replaces it (breaking for driver authors); `testoperations` does not
  call either. `WifiMeshWhiteBox.get_raw_easymesh_tlvs(message_type)` stays `str |
  None`: no local source lists the EasyMesh message names (the repository mentions
  two examples in a docstring and no vocabulary), and an enum from memory would
  guess; it is revisited when a reference driver and the specification supply them.
- **Voice vocabularies** (shapes 1, 5 and 6). `PhoneState` in `testprotocols.models`,
  every member equal to a released or used
  string: it has one member per `is_*` predicate of `SipPhone` and the
  `wait_for_state` words the example implementer accepts (note `HOLD == "hold"`, not
  `on_hold`). Presence statuses and SIP methods are the provider's own words and stay
  `str`: `set_presence(status)`, `notify_presence(user, status)`, `get_user_presence`
  and `verify_sip_message(message_type)` take or return `str`, and their docstrings
  list the common words (`online`, `busy`, `away`, `offline`; `INVITE`, `MESSAGE`, ...).
  `wait_for_state` is closed: an unknown word raises `ValueError`, as the released
  implementer did. An `int`
  for a response code was considered and is deferred: the example implementer declares
  `message_type: str`, so adding `int` to the protocol parameter makes it fail
  static conformance (a parameter widening breaks an implementer declared narrower),
  which is neither a missing member nor a retyped record. A response code stays its
  released text (`"486"`), a raw word. The example's callers also pass a log marker (`"[VOICEMAIL]"`) and a numeric string
  (`"408"`), which are raw words and still work. `since` keeps its released `Any`
  (a deprecation-period exemption) and its narrowing to `datetime | None` is announced
  (shape 6): the example's step definitions pass a `datetime`; its unit test passes a text
  marker straight to the implementer. The three dict readers are shape 5:
  new mandatory `read_rtp_relay_stats`, `read_mwi_status` and `read_offline_messages`
  (the new name drops the relay's product name, which the released `get_rtpengine_stats`
  keeps until its removal; `precise-types-families.md` section 1) return frozen
  `RtpStats`, `MwiStatus` and `OfflineMessage`; the old names are deprecated
  and a driver delegates, returning the record's fields in the released dict shape. Fields
  come from evidence only. `RtpStats`
  (`engaged`, `sessions`): the released docstring says only "a dictionary"; the one
  implementer returns exactly those two keys and the step definitions read `engaged`.
  `MwiStatus` (`waiting`, `new`, `old`) and `OfflineMessage` (`sender`, `body`,
  `stored_at`): the released docstrings list the keys `waiting`/`new`/`old` and
  `from`/`body`/`timestamp`; `timestamp` was ISO-8601 text and becomes `stored_at:
  datetime | None` (`None` when the store reports no time; a driver parses the text with
  `datetime.fromisoformat`, `T` or space separated: `isoformat(sep=" ")` gives
  `"2026-04-22 10:00:00"`, the form the implementer's database returns), and the deprecated reader may instead keep returning the driver's original
  text unchanged (the implementer returns the database's text unparsed, so it must parse
  it). The records are plain frozen dataclasses. `testoperations` calls none of the three readers.
- **Host-tool and service vocabularies** (shapes 1, 3, 4p, 5 and 6).
  Evidence for every set, from the released docstrings, the `testoperations` callers, the
  example implementers and the released reference implementers of the host templates
  (a Linux host device and the LAN device of a released open-source implementer framework):
  - `start_http_service(ip_version)` is `"4"` / `"6"`: both implementers run the server
    as `-{ip_version}`. It stays `str` (implementers declare `str`) and its narrowing to
    `IpFamily` is announced. The `testoperations` default `"ipv4"` was a pre-existing bug
    (it rendered `-ipv4`); it is corrected to `"4"` and recorded under *Fixed*.
  - `traceroute(version)` is a command suffix, `""` or `"6"` (`traceroute{version}`). It
    stays `str = ""`; narrowing to `IpFamily | None` is announced. `IpVersion` (`ipv4`,
    `ipv6`) is therefore used only for `nmap(ip_type)`, where the reference
    implementer raises `ValueError` for any other word.
  - `curl(protocol)` is the URL scheme, not an IP version: the docstring says "using
    *protocol*", the example implementer folds it into the target as `<protocol>://<url>`
    and its test calls `curl(host, protocol="http")`. `HttpScheme` (`http`, `https`).
  - Numbers stay `str` wherever a released implementer declares `str`: `HttpServer`
    `port`, `UpnpClient` `int_port` / `ext_port`, `VlanClient` `vlan_id` (the Linux host
    device and that framework's LAN device declare `str`; `curl` and `nmap` already take
    `str | int`). Widening to `int | str` would fail static conformance for them, which is
    outside the accepted classes. Their narrowing to `int` is announced.
  - `ip_version` of the iperf members is `IpFamily | int | None`, with `IpFamily` an
    `IntEnum` (`V4 = 4`, `V6 = 6`): an implementer that declares `int | None` still
    conforms, and a driver that formats it as `-{ip_version}` still emits `4` / `6`. 
  - `LinkAdminState` (`up`, `down`) is new and is not `PortAdminState` (`enabled` /
    `disabled`): every implementer passes `up` or `down` to `ip link set`. `set_link_state(state)`
    is `LinkAdminState | str`.
  - (shape 4p) `is_link_admin_up(interface) -> bool` is a new mandatory member; the
    `pattern` parameter of `is_link_up` is documented deprecated. A Linux host reads the `UP` flag of `ip link show`.
  - UPnP port mapping reuses `PortMappingProtocol` (`tcp`, `udp`, `tcp-udp`); `tcp-udp` is not a UPnP
    protocol and a driver refuses it. The plain `str` stays legal.
  - `DnsRecordType` (for `dns_lookup` and `resolve`), `QoeScenario` (`page_load`, the only
    released word) and `PageCompletion` (the four page-load events a browser automation framework waits on;
    `precise-types-families.md` section 6) are `E | str`
    parameters.
    `ServiceStatus` is shape 6, announced only (`get_status -> str`).
  - `MeasurementSpec.tool` / `completion` are shape 3 (closed): `QoeTool` is the four
    tools the example implementer dispatches on (`browser`, `http_client`, `webrtc`,
    `tcp_probe`); `completion` is `QoeCompletion`: the four `PageCompletion` events plus
    `DURATION` (the example's streaming and conferencing specs), and `RESPONSE` and `CONNECT`
    (that framework's QoE specification's tool by completion matrix: `http_client` completes on
    `response` or `duration`, `tcp_probe` on `connect`). A `PageCompletion` has the same
    words. The defaults stay the released words (`"browser"`, `"networkidle"`), so the
    example browser measurement, which embeds `repr(spec.completion)` in a generated
    script, is unchanged for a default spec; every enum keeps the default repr.
  - `QoEResult.protocol` stays `str | None`: the HTTP version as the device reports it
    (`h2`, `h3`, `http/1.1`, `http/1.0`, ...), listed in the docstring.
  - `TransportProtocol` (`tcp`, `udp`): the released docstring of `saturate_link` lists
    exactly those two; `saturate_link` converts at its boundary.
  - `RadiusAccountingRecord.record_type` and `terminate_cause` stay `str` and
    `RadiusUser.eap_methods` stays `list[str]`: the server's own words (the accounting
    types `Start`, `Interim-Update`, `Stop`; EAP methods such as `PEAP-MSCHAPv2`), whose
    registries have an open assignment policy. `add_user(eap_methods: list[str] | None)`
    keeps its type.
  - `StormControlConfig.unit: StormControlUnit | None = None` is an addition.
  - `HTTPResult` stays the released class: the released constructor and parser, plain
    assignable `raw`, `code` and `beautified_text`, identity equality. A frozen dataclass
    would need conversion code in its constructor (C5 forbids it) and would break attribute
    assignment and non-frozen subclasses with no period. The typed reads are read-only
    properties over the released attributes, so they follow an assignment: `status: int |
    None` (`None` when no status line with a code from 100 to 599 was parsed; a new name has
    no released form, so no `0` sentinel) and `body: str`. `code` and `beautified_text` are
    deprecated by docstring and the deprecation register only: they are plain attributes, and
    a `@deprecated` property in their place would make them read-only. The example
    implementer builds `HTTPResult(response)` and its test reads `result.code == "200"`,
    which is unchanged.

- **Host-tier records** (shapes 5, 1-like converters and 6). New frozen records and the
  mandatory members that return them, each beside its deprecated name: `UrlRules`
  (`read_url_rules`), `MemoryUtilization` (`read_memory_utilization`), `ProcessInfo`
  (`read_running_processes`), `EventLogEntry` (`read_log_entries`), `DnsRecord` (`resolve`),
  `IperfProcess` (`IperfClient.start_sender_session`, `IperfServer.start_receiver_session`),
  `PingResult` (`ping_stats`), `NmapResult` / `NmapPort` (`scan_ports`), `ArpEntry`
  (`read_arp_table`), `datetime | None` (`read_date`) and the transient events
  (`inject_event`). Fields come from the released docstrings and what the released
  implementers return (the tool output they parse: `free`, `ps -A`, BSD syslog, `dig`,
  `ping`, `nmap -oX`, `arp -n`); a field nothing supports is left out.
  - Released shapes: the records hold what the deprecated readers returned for `UrlRules`,
    `MemoryUtilization` (`total`, `used`, `free`, then `shared`, `cache`, `available` when
    reported, in bytes as the released docstring says), `ProcessInfo` (`pid`, `tty`, `time`
    as procps `[DD-]hh:mm:ss`, `cmd`: the `ps -A` entry of a procps host) and `IperfProcess`,
    tested against captured tool output parsed with the implementers' own parsers.
    `EventLogEntry` holds the released entry of a parsed line only: the released output
    also holds `{"unparsable": line}` entries, so
    `read_event_logs` keeps its released output, as do `dns_lookup`, `ping(json_output=True)`,
    `nmap`, `get_arp_table` and `get_date` (a tool's full parse or device text, which the
    record cannot rebuild). The new readers' names avoid near-collisions: `read_log_entries`
    (one letter from `read_event_logs`) and `scan_ports` (`WifiRf.scan` exists).
  - `ContentFiltering.set_url_rules` replaces two lists in more than one device step, and
    states, as the `L3Firewall.set_*_rules` members and `SwitchQos.set_rules` do, that a write
    rejected at any step raises naming the step; the driver puts nothing back. The state is
    then the as-found object where the family commits atomically, otherwise the steps applied
    before the rejection. (Until 2026-10-16 the five said "rejected or not verified"; the "not
    verified" branch went when a write's promise became its acknowledgement and a driver
    stopped reading the state back, design question 8; and the same day the as-found promise
    went with the driver's restore (PR #91, `docs/archetypes/README.md`, "Write outcome");
    proposal condition C12 of `docs/proposals/2026-10-05-precise-types.md` records the
    superseded form as history.)
  - `EventLogEntry.timestamp` stays the device's text: the BSD syslog date has no year, and a
    `datetime` would invent one. `severity` is derived from `priority` (`SyslogSeverity`, RFC
    5424, closed). `DnsRecord.record_type` is `str`, the resolver's own word: an answer can
    hold a type `DnsRecordType` does not name, and `resolve` takes `DnsRecordType | str`.
    `NmapPortState` is nmap's six documented states. Named
    `record_type`, not `type`, to match the `dns_lookup` parameter and not shadow the builtin.
  - New iperf names: one class implements both `IperfClient` and `IperfServer` in the
    released implementers, so the two new members need two names (`start_sender_session`,
    `start_receiver_session`), not one `start_traffic_session`. The window moves to the new
    member only: `start_sender_session(window_bytes: int | None)`, keyword-only;
    `start_traffic_sender(window: str)` is unchanged. `testoperations._compat.parse_window_size`
    reads the size text (iperf's grammar, binary units: `"8M"` is 8388608).
  - `NmapScanner.scan_ports` takes `IpFamily` for the version (the released `nmap` takes the
    words of `IpVersion`). The new members take no free tool-option string (`options`, `opts`,
    `ps_options`); typed options come with the tool-option retype.
  - Transient events: `Blackout()`, `Brownout(latency_ms, jitter_ms, loss_percent)`,
    `LatencySpike(latency_ms, jitter_ms)` and `PacketStorm(loss_percent, latency_ms,
    jitter_ms, duplicate_percent)`, every field optional (`None`: the driver's default; the
    released implementers' defaults differ). The fields are the keywords the released
    implementers read (a spike's latency is `spike_latency_ms` there), and
    each event's `event_name` is its released word. A packet storm keeps its released meaning, a loss burst:
    `duplicate_percent` (from the in-repo caller; no released implementer reads it) is `None`,
    not requested, unless given, and a driver that cannot apply a requested field raises.
  - Parameters, checked against every known implementer's declaration (contravariance): the
    netem `profile` is `ImpairmentProfile | dict[str, object]` (a `Mapping` would break
    implementers declaring `dict`; the dict is deprecated); `provision_cpe` options are
    `dict[str, dict[str, object]]`, the released shape (service pool to option-name map), not
    option codes, which the one implementer indexes by pool (an open value: an exempted
    `object` line); `GroupRecord` is a `NamedTuple`, a subtype of the released tuple, so
    implementers that unpack the tuple work (a plain tuple is deprecated). Because `list` is
    invariant, a `list[GroupRecord]` is not a `MulticastGroupRecord`; `send_mldv2_report`'s
    parameter is widened to `Sequence` of the released tuple, which accepts both. The cost,
    recorded under *Breaking for driver authors*: an implementer declaring the parameter as
    `list[...]` must widen its declaration; `HeldPrefixes.hold(address)` stays `str` (an implementer declares
    `str`), its narrowing to `IPv4Interface | IPv6Interface` announced.
  - `DHCPTraceData.dhcp_packet` / `DHCPV6TraceData.dhcpv6_packet` are
    `Mapping[str, object]`: a decoder's nested bag with no stable typed shape (an open value:
    exempted `object` lines). The device
    registry reads a protocol's members through `typing.get_protocol_members` (3.13 and
    later; on 3.12 a cast to a one-member Protocol over `__protocol_attrs__`), not `Any`.
  - `testoperations` (`throughput`, `netem_controller`, `sdwan`) call the new names through
    `_renamed.py` (`start_sender_session`, `start_receiver_session`, `inject`); an old-name
    driver gets exactly the released call. `inject_packet_storm` gains `loss_percent`, and its
    `duplicate_percent` reaches a new-name driver only when the caller passes it.

- **Tool option strings** (shape 4p, tool command lines and `ps_options`). A tool member whose callers
  were seen to pass options gets the typed keyword-only parameters for exactly those options.
  A member no caller passes anything to through that member gets none: nothing is invented.
  The string keeps its position and its released type (`options: str`, `opts: str | None`), is
  documented deprecated; with a typed parameter also set a driver raises `ValueError`. Where
  the typed form is turned into the tool's command line is the driver's job: the protocol only
  declares the parameters. Evidence (every option string seen, from `testoperations`
  on this branch and on `origin/main`, the implementers, templates and use cases of a released
  open-source implementer framework, downstream implementers, and the released example
  implementers):
  - `testoperations` passes no option string to any of these members, so no operation adopts
    the typed parameters and no `_renamed.py` accessor exists. A future operation that does
    must detect a driver from before the typed parameters (`inspect.signature` shows no such
    parameter, or catch the `TypeError` a call raises) and fall back to
    the option string.
  - `HttpClient.http_get`: that framework's use case builds `--noproxy '*'`, `-k` and `-L`, which
    become `no_proxy`, `insecure`, `follow_redirects`. `curl` takes the same three: no caller
    passes `options` to it, but every implementer builds the same `curl` command line, so the
    flags seen on `http_get` are the ones `curl` can use (same-tool evidence, not a caller of
    `curl`).
  - `NmapScanner.nmap`: `-F` (that framework's `nmap_scan` use case) becomes `fast`, also on the
    unreleased `scan_ports`, so the successor loses nothing. `protocol` keeps its text form.
  - `IpRouting.ping` and `traceroute` `options`: no caller passes one through these members
    (the use case only forwards a caller string; ping options seen on hand-built command lines
    in the consumer examples do not count). Deprecated with no typed successor, like the next
    item.
  - `DnsClient.dns_lookup(opts)` and `DeviceManagement.get_running_processes(ps_options)`:
    no caller was seen to pass anything through the members but the released default, so there
    is no typed parameter. `opts` and a `ps_options` other than the default `"-A"` are
    deprecated with no typed successor (`resolve` and `read_running_processes` take no option);
    the default `"-A"` is not a deprecated spelling. This is a gap before
    removal: that framework's `dns_resolve` use case forwards a caller's `opts` to `dns_lookup`, and
    options such as `+short` and `@server` are used with `dig` by hand, so a typed form (or an
    maintainer decision to drop them) is needed before the strings go.
  - `SnmpClient.execute_snmp_command` takes a whole command line. The command lines seen
    (that framework's SNMP library) are `snmpget`, `snmpwalk`, `snmpset` and `snmpbulkget`, with `-v
    2c -On -c <community> -t <seconds> -r <retries> <host> <oid>`. The new mandatory members
    `snmp_get`, `snmp_walk`, `snmp_set(value, value_type)` (`value_type` is the `SnmpValueType` enum, not a tool's type letter) and `snmp_bulk_get(non_repeaters,
    max_repetitions)` take `host`, `oid`, `community` and keyword-only `timeout_s`, `retries`
    and `command_timeout`, with the library's defaults. An empty `oid` of `snmp_walk` or
    `snmp_bulk_get` starts at the root. The library's free `extra_args` string has no typed
    form (no caller's value was seen). `execute_snmp_command` is deprecated: any other command
    has no successor.
  - `NtpClient.set_date(opt, date_string)`: the one `opt` seen is `-s`. `set_date_time(value:
    datetime) -> bool` is a new mandatory member and `set_date` is deprecated.

- **HwConsole** (shape 6 for the returns; compatibility exemptions). `HwConsole` returned
  `Any` consoles and took `dict[str, Any]` / `Any` for the flash arguments. Evidence
  (callers and implementers of `get_console`, `get_interactive_consoles` and
  `flash_via_bootloader`, read-only, in a released open-source implementer framework, the
  released example implementers and downstream implementers; `testoperations` never touches
  a console):
  - Implementers: the framework's CPE hardware classes return a pexpect-based console from
    `get_console` and a `dict` of them from `get_interactive_consoles`; the example devices
    and downstream implementers return a `dict` of their own pexpect subclass from
    `get_interactive_consoles`. No example implements `get_console` or
    `flash_via_bootloader`.
  - Callers of a returned console: `execute_command(cmd, timeout=...)` (the dominant
    member); `sendline` and `before` (read after a `sendline` / `expect` exchange);
    `start_interactive_session()` (the interactive shell over `get_interactive_consoles()`);
    and `expect`, `expect_exact` (the framework's networking helpers).
  - Decision: the returns keep their released annotations, `Any` and `dict[str, Any]`
    (compatibility exemptions, marker `released return kept: implementers return their own
    types`), and the docstrings state that the returned objects satisfy `Console`. Narrowing
    them now would break a console lacking a `Console` member with no period; the narrowing
    to `Console` / `Mapping[str, Console]` is announced in the deprecation register, at the
    earliest removal release. `Console` is a returned-object contract, not a capability
    (`precise-types-families.md`, section 8).
  - `Console` holds only members a stubbed `pexpect.spawn` subclass can satisfy without
    this package depending on pexpect, so `expect` and `expect_exact` are NOT members: a
    parameter is contravariant and `list` invariant, so only pexpect's exact pattern type
    would match. Members: `execute_command`, `sendline(...) -> int` (the bytes written, as
    pexpect's `sendline` returns), a read-only `before: str | bytes | None`,
    `start_interactive_session`. A caller that pattern-matches keeps the concrete console
    type. A mypy-backed test (`test_console_pexpect_conformance.py`, `types-pexpect` as a
    dev dependency) checks that a `pexpect.spawn` subclass with `execute_command` and
    `start_interactive_session` satisfies `Console`. `sendline` is positional-only, so a
    `Console` cannot be passed to a helper protocol that takes `string` as a named
    parameter. `timeout` is `int` (every declaration seen); the leading parameter is
    positional-only so an implementer's name for it does not matter, while `timeout=` stays
    keyword-callable because callers use it.
  - `flash_via_bootloader`: every implementer seen raises "not supported" and never reads
    `tftp_devices` or `termination_sys`; the arguments are framework device objects passed
    through opaquely. Decision: the released `dict[str, Any]` and `Any` annotations are KEPT
    (a commented exception to the no-`Any` rule). Implementers declare the framework's own
    types (a dict of TFTP-server objects, a termination-system object); a parameter is
    contravariant and `dict` invariant, so no contract type narrower than `Any` accepts them
    without breaking those declarations (`Mapping[str, object]` and `object` were tried and
    do). The existing `TftpServer` protocol is not used: no member of it is called. Cost if
    wrong: two `Any` parameters remain in the contract.
- **Managed-router contracts** (shapes 1, 3, 4(ii), 5 and 6): firewall zones, the
  switch-ACL, flow and forward ports, the shaping and L7 match, the bandwidth readers,
  packet capture; recorded in `docs/architecture/managed-router-protocol-design.md` §9.

### testoperations: typed records

The last explicit `Any` of `testoperations` goes (ratchet `TESTOPERATIONS_CEILING` 7 to 0; no
`Any` is kept on a released signature, so nothing in this package is exempted). The two
`Callable[..., X]` seams that `disallow_any_explicit` also rejects become call protocols
(`_Member` in `_renamed.py`, `_FlowMeasurer` in `throughput.py`). The second narrows
the annotation of `measure_external_path_until(measure_flow=)`, which was
`Callable[..., FlowThroughput]`: a stand-in now takes the flow (positional-only) plus the
keyword timings `duration_s`, `result_timeout_s` and `poll_interval_s` (recorded in the
CHANGELOG under *Changed*).

Evidence: a search of the released implementers and example consumers found no caller of
`start_iperf`, `verify_home`, `saturate_link`, `iter_json_docs`, `NonCompletion*` or the
`_capture` helpers; `apply_preset` is named in prose only (the example's testbed document, whose
presets are strings from configuration). The consumer gate is unchanged by this change (the
output equals that of the commit before it).

- **Released dict returns (shape 5, kept readable).** `start_iperf` returns `IperfSession`,
  `verify_home` returns `HomeVerification` (with a nested `HomeDetails`) and `saturate_link`
  returns `FlowPair`: frozen records, each over the shared mixin `testoperations._released
  .ReleasedMapping`. The mixin keeps the released dict readable: indexing, `get`, `in`,
  iteration, `len`, `keys`, `items`, `values` (so `dict(result)` and `**result` work), `==`
  against the released dict and `as_dict()` all return the released values and warn, once per
  call (a `dict(result)` or `{**result}` conversion warns once for `keys()` and once per
  key read); reading a field never warns, and
  two records compare by field and hash by field when their fields hash (`HomeVerification` does not: its
  `peer_states` is a dict). Static types narrow: the records are not a `Mapping`, and `[]` and
  `get` return `object`, so a typed caller that relied on `dict[str, str]` reads the fields or
  calls `as_dict()`. The operation keeps its name (no `*_dict` sibling), so
  a released caller needs no edit. `HomeVerification.details` reads as the released nested dict
  (peer states as text); the typed `HomeDetails.peer_states` holds `VpnPeerState` members.
- **`start_iperf` calls protocol members.** The released body called `start_sender` and
  `start_receiver`, declared by no protocol and implemented by no driver found, so the
  parameters were `Any`. It now starts the receiver, then the sender, through `start_receiver_session`
  / `start_sender_session`, or the released `start_traffic_*` names on a driver that has only
  those (`_renamed` accessors). The sender needs the receiver's address, which the released
  signature never took: `host` is a new required keyword-only parameter (a released signature
  lacking a new keyword-only parameter; recorded under *Changed* as breaking for callers,
  and under *Consumer action* with its migration line).
  `ip_version` is `IpFamily | int` and `udp` maps to the sender's `udp_protocol` and the
  receiver's `udp_only`.
- **Closed sets.** `NonCompletionSide` and `NonCompletionKind` are `StrEnum` with the released
  text (shape 1: `NonCompletion` coerces a plain string, with a warning); `NetemPreset` is a
  `StrEnum` whose members are the keys of the preset table (`apply_preset` takes
  `NetemPreset | str`, shape 1; a test checks the enum and the table agree).
- **`MeasureFn`** is a Protocol with the call shape the path operations use (flows, then
  keyword-only `duration_s`, `result_timeout_s`, `poll_interval_s`). `iter_json_docs` returns
  `list[dict[str, JsonValue]]` (each document is a JSON object; `JsonValue` is the recursive
  type of a parsed JSON value); its callers narrow nested values through `_obj`, `_seq` and
  `_num`.
- **`CaptureSpec` and `FieldRead`** (frozen, private module) replace the tuple records of
  `_capture.capture_shared_window` and `read_fields`; `marking_observation` and `path_placement`
  construct them.
- **`tcpdump`** takes a `PcapCapture` (was `Any`). The released body called
  `start_tcpdump(fname, interface, ...)` and `stop_tcpdump(fname)`, which does not match the
  protocol (`interface` first, the file as `output_file`, the stop by the returned process id);
  it now makes the protocol's calls. This is a fix, recorded under *Fixed*.
- **`start_http_server`** is as the HTTP-service change left it: `port` stays `str` and
  `ip_version` is the text `"4"` / `"6"`.

## Vocabulary and boundary decisions

- **`RuleAction` is not extended for `FirewallRule.action`.** `RuleAction` (`allow`,
  `deny`) types the actions of `L3Rule`, `L7Rule` and `SwitchAclRule`; adding `REJECT` and
  `LOG` would widen what those rules may carry. `FirewallRule.action` gets its own enum.
  `DefaultAction` (what happens to traffic no rule matches) and `SecurityAction` (the outcome
  of a security event) are different sets, not a third spelling of the same one.
- **`RuleCounters` comes from new members, not a retype in place.** Narrowing the released
  `get_rule_counters` return to a `NamedTuple` would break every implementer that declares
  `tuple[int, int]` (a return is covariant: the implementer's type must be the narrower
  one). `GroupRecord` differs because it appears in a parameter, where the released tuple
  form stays accepted.
- **`Router` telemetry and `DeviceManagement` are separate concerns.** `DeviceManagement`
  is host access (uptime, load, memory, processes, logs), composed only by `CpeDevice`.
  `Router.read_telemetry` is the routing device's summary health, composed by the SD-WAN
  archetypes. An API-managed appliance composes `Router`, not `DeviceManagement`, so it
  reports telemetry without having to offer host access; `uptime_seconds` is `None` when it
  reports none.

## Exemption policy for explicit `Any` and `object`

`disallow_any_explicit = true` applies to every module of `testprotocols` and
`testoperations` (a mypy per-module override in `pyproject.toml`). The only exemptions
are released signatures, marked on the `def` line (or the field line), in two classes. Per
package: `testprotocols` has 11 deprecation-period exemptions and 15 compatibility exemptions,
and no other explicit `Any`; `testoperations` has none of either. `object` used as a type is
exempted on 7 lines in `testprotocols` and 6 in `testoperations` (table below).
`tests/test_typing_ratchet.py` pins the number of each, so a new exemption needs a reviewed
change.

**(a) Deprecation period, 11 lines.** Marker `# type: ignore[explicit-any]  # released
signature kept until removal`. These are members, or a deprecated form of a member, whose
released `dict[str, Any]` / `list[Any]` returns stay readable until removal: `ip_routing.ping`
(`json_output=True`), `dns_client.dns_lookup`, `nmap_scanner.nmap`,
`device_management.get_running_processes` and `read_event_logs`,
`sip_server.get_rtpengine_stats`, `get_mwi_status` and `get_offline_messages`, and
`router.get_telemetry`; one deprecated member whose released parameter stays until removal:
`pcap_capture.start_tcpdump` (`filters: dict[str, Any]`), deprecated in favour of
`start_capture`; and one released parameter whose narrowing is announced:
`sip_server.verify_sip_message(since: Any)`, which narrows to `datetime | None` (marked on
the `def` line that opens the multi-line signature). The line is deleted with the member (or form) at the removal
release, and the pinned count drops with it.

**(b) Compatibility, 15 lines.** These members are live, not deprecated, and the exemption
is not tied to a removal.
- Marker `# type: ignore[explicit-any]  # released parameter kept: implementers declare
  their own types` (1 line). Implementers declare framework types and parameters are
  contravariant, so no precise type accepts those declarations:
  `hw_console.flash_via_bootloader` (two framework-object parameters).
  `pcap_capture.start_tcpdump` moved to class (a) when it was deprecated in favour of
  `start_capture`.
- Marker `# type: ignore[explicit-any]  # released signature kept: vendors extend the
  parameter model` (12 lines): the released TR-069 RPCs of `Tr069Server` (`GPV`, `SPV`,
  `GPA`, `SPA`, `FactoryReset`, `Reboot`, `AddObject`, `DelObject`, `GPN`,
  `ScheduleInform`, `GetRPCMethods`, `Download`). TR-069 RPCs keep their released
  signatures; vendors extend the parameter model, so the contract does not enumerate it.
- Marker `# type: ignore[explicit-any]  # released return kept: implementers return their
  own types` (2 lines): `hw_console.get_console` (`Any`) and `get_interactive_consoles`
  (`dict[str, Any]`). Implementers return their own console types; the returned consoles
  satisfy `Console`, and the narrowing to `Console` is announced (deprecation register), so
  these two lines go at that narrowing.

**`object` used as a type.** `object` in a public signature or field is as imprecise as
`Any`, and neither checker flags it, so the ratchet counts it with the same discipline. The
rule, by AST: every `object` name inside a parameter or return annotation of a function or
method, an annotated assignment at class or module level (a field), or a module-level type
alias (a `type` statement, or an assignment of a subscripted type), including inside a
generic (`list[object]`, `Mapping[str, object]`), in a public scope. A scope is private when
its function name starts with `_` and is not a dunder, when it is inside a class whose name
starts with `_`, or when it is a module-level function or alias of a module whose name starts
with `_`; a public class in a private module counts, because a public record can inherit it
(`ReleasedMapping`). Not counted: the parameter of `__eq__`, `__ne__` and `__contains__` (the
data model types it `object`), and every `object` outside an annotation (a base class, an
`isinstance` or `cast` argument, a local variable's annotation). The ceiling of non-exempt
`object` is 0 in both packages. An exempt line carries a plain comment marker (mypy reports
no error to ignore) and is pinned per class and package:

| class | marker | `testprotocols` | `testoperations` |
| --- | --- | ---: | ---: |
| (a) deprecated form | `# object: deprecated form kept until removal` | 4 | 6 |
| (b) open value | `# object: open value: the contract does not enumerate it` | 3 | 0 |

- (a) `testprotocols`: `SdwanPolicyManager.apply_policy` (deprecated member),
  `TrafficShapingRule.match` (deprecated class), `NetemController.set_impairment_profile`
  and `set_interface_profile` (the deprecated `dict` form of `profile`).
  `testoperations`: the released-dict reads of `ReleasedMapping` (`as_dict`, `[]`, `get`,
  `items`, `values`) and `HomeDetails.released_form`, which go with the mapping access at
  its removal.
- (b) `testprotocols`: `DhcpServer.provision_cpe` (the option maps of both families, one
  `def` line; the option values are vendor-extensible), `DHCPTraceData.dhcp_packet` and
  `DHCPV6TraceData.dhcpv6_packet` (a decoder's nested bag with no stable typed shape).
- Replaced rather than marked, because a precise type exists: `Console.sendline` returns
  `int` (pexpect's), `iter_json_docs` returns `list[dict[str, JsonValue]]`, and the released
  public alias `testoperations.throughput.JsonObj` keeps its name as `Mapping[str, JsonValue]`
  (was `Mapping[str, object]`).
- Removed rather than marked: the `cast("Any", …)` in `testprotocols.devices` that read a
  protocol's member names. `typing.get_protocol_members` reads them on Python 3.13 and later,
  and a cast to a small private protocol over `__protocol_attrs__` on 3.12, so no explicit
  `Any` remains outside the two exempt classes.

## Deprecations

The deprecations this change makes are rows of the repo-wide deprecation register,
`packages/testprotocols/DEPRECATIONS.md`, one row per deprecated item in `testprotocols`
and in `testoperations`, each with its replacement and earliest removal; the CHANGELOG
*Deprecated* sections list exactly those rows. For a text/typed pair (C3) or an `E | str`
annotation (C4) a row's replacement names the removal step: the text field goes and the
typed field becomes required, or `E | str` becomes `E`.

Notes:

- Text/typed pairs (C3): with both fields `None`, `testoperations.pairs` reads
  `SecurityEvent.ts` / `timestamp` and `QosRule.match` / `classifier` as `None` (no time
  reported; every frame), because the typed `None` is a real value; only
  `FirewallRule.dst_port` raises (`ValueError` naming the record and field). The
  `NatRule` text fields keep their released default `""` (no port), the `L3Rule` text
  fields `"any"` (any port); a text passed as `None` reads as that default.
- Until removal, a caller passing a pair to a write member fills both forms, because a
  driver not yet updated reads only the text; filling only the typed form leaves the text
  at its released default, which such a driver acts on.
- Released-defaulted pairs (`NatRule`, `L3Rule`): at removal the typed field defaults to
  `()`, the typed form of the released default.
- The gaps left open on purpose (option strings with no typed successor, vocabularies
  awaiting evidence, the compatibility exemptions) are in `packages/testprotocols/GAPS.md`,
  "precise types: gaps left open".
