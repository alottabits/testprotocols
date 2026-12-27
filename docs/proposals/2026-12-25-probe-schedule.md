# Proposal: the schedule of a reachability probe

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `probe-schedule` — maintainer-originated: a test reads and sets when a configured probe starts, how long it runs and whether it repeats, before 0.14.0 |
| Round | 3 |
| Status | `accepted with conditions` |

## Summary

A device can hold a probe that starts at a time, waits for a trigger, stops after a while, or runs
once. `ProbeConfig` has no field for any of this. Two things follow today:

- A probe with a start other than "now" makes `get_probe` and `list_probes` raise, so one such probe
  blocks the reading of all others. 5 of the 8 reviewed router families can hold one.
- A lifetime, an age-out or a daily repeat is not reported. A probe that stops after ten minutes
  reads like one that runs for ever.

The raise was accepted as a stopgap until the schedule has fields (`packages/testprotocols/GAPS.md`,
entry of 2026-12-22). This proposal adds them.

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | `ProbeConfig.schedule`, a `ProbeSchedule` record: start, lifetime, daily repeat, age-out | extend |
| P2 | `ProbeConfig.interval_s` may be `None`: one run; what `get_probe_state` then reports | extend |

**Why before 0.14.0.** Nothing of this capability is in 0.13.0, so the change costs no consumer
anything now. After the release it would not be free. A new field needs a default, and a call that does
not name the field would then rewrite a lifetime it leaves alone today.

**Relation to accepted proposals.** The own-state proposal
(`docs/proposals/2026-12-18-own-state-per-object.md`, P9) named the schedule settings as a proposal of
their own. The errors follow the driver-rules proposal (`docs/proposals/2026-12-24-driver-rules.md`,
P7), which is accepted and lands in the same release.

"Router families" are the eight reviewed families of the managed router, the only archetype that
composes `ReachabilityProbe`.

## Items

### P1 — model `ProbeSchedule` and capability protocol `ReachabilityProbe`: the schedule is a record

- **Item**: P1, model (`ProbeStart`, `ProbeStartDate` and `ProbeSchedule`, new; `ProbeConfig`, new in
  0.14.0, all in `testprotocols.models.router`) and capability protocol (`ReachabilityProbe`, new in
  0.14.0).
- **Need**: a test cannot create a probe that starts at a time or stops by itself, cannot see that a held
  probe does, and cannot read any probe while one with another start is held.

  *What was checked.* `ProbeConfig.enabled` is a boolean and says whether the probe is scheduled at all.
  `ProbeState` holds results. `NetworkProbe` is a one-shot check that the device does not hold. No
  operation of `testoperations` reads a probe. `WeeklySchedule` (`testprotocols.models.cpe_gateway`) is a
  weekly window with a start and an end, which no reviewed probe schedule is.
- **Proposed design**:

  ```python
  from datetime import time


  class ProbeStart(StrEnum):
      NOW = "now"  # starts when the schedule is written
      AT_TIME = "at_time"  # starts at start_time
      ON_TRIGGER = "on_trigger"  # held ready; something outside this record starts it


  @dataclass(frozen=True, kw_only=True)
  class ProbeStartDate:
      month: int
      day: int
      year: int | None = None  # None = the date names no year


  @dataclass(frozen=True, kw_only=True)
  class ProbeSchedule:
      start: ProbeStart = ProbeStart.NOW
      start_time: time | None = None  # set exactly with AT_TIME
      start_date: ProbeStartDate | None = None  # AT_TIME only; None = no date is named
      lifetime_s: int | None = None  # None = no end is set
      daily: bool = False  # True = starts again every day
      age_out_s: int | None = None  # None = the device never deletes the probe by itself


  @dataclass(frozen=True)
  class ProbeConfig:
      name: str
      target: str
      source: str | None = None
      interval_s: int | None = 60  # P2
      timeout_ms: int | None = None
      vrf: str | None = None
      enabled: bool = field(default=True, kw_only=True)
      schedule: ProbeSchedule = field(default=ProbeSchedule(), kw_only=True)
  ```

  The three new types are exported from `testprotocols.models`, as `ProbeConfig` is. `ProbeSchedule` is
  frozen and compares by value, so it is hashable, and a dataclass accepts one shared instance as a
  default. No member of `ReachabilityProbe` changes its signature.

  *What `enabled` means.* `True`: the device holds the probe scheduled, also while it waits for its time
  or its trigger, and after its lifetime has passed. `False`: it holds the probe not scheduled. Both are
  read from the configuration. Whether the probe runs now stays `get_probe_state`.

  *A write states the whole schedule.* `set_probe` writes every setting of the record. The default record
  means "start now, no end, not daily, never deleted". So
  `set_probe(ProbeConfig("a", "192.0.2.1"))` over a probe that holds a lifetime of 600 seconds takes the
  lifetime away, and over a probe that waits for 03:00 it starts the probe now. To keep the
  schedule, the caller changes the record that was read (`dataclasses.replace`).

  *Switched off, with a schedule.* On some families the switch is the schedule entry itself: switching the
  probe off deletes the entry, with the lifetime in it. What the record states decides:

  - The record states a schedule the family cannot hold for a probe not scheduled: refused per value, and
    nothing is sent. `replace(found, enabled=False)` over a probe with a lifetime is this case, so the
    lifetime is never lost unseen.
  - The record states the default schedule: sent. It takes a held schedule away, as every write of the
    default does. The read then gives what was written, and the found record, written back, states the
    schedule again.

  The test is per setting. A family that holds the switch, or one setting, apart from the schedule entry
  can hold it for a probe that is off; it accepts that setting and reads it back.

  *A family without a setting* reads the default for it and refuses any other value per value
  (`NotSupportedError`), before anything is sent.

  *Forms that still raise.* A start after a delay, a start at a random moment, and an end given as a
  time of day or as a delay from now; and any other form of start or end the driver does not recognise. For
  these the read raises the no-acknowledgement error, naming the
  probe. `set_probe` over such a probe raises the same error and sends nothing. Today that write raises
  `NotSupportedError`; the accepted rule on error classes changes it. `remove_probe` can still take the
  probe away.

  *A static route that follows the probe.* `set_probe` writes an age-out also while a route follows the
  probe. The device deletes the probe later by itself, and a write is not refused for that. The accepted
  driver-rules proposal (P2) already allows the same state: `remove_probe` no longer refuses while a route
  follows the probe. The route is then another object, and its read is true to what the device holds:

  - The route's configuration still holds the probe's name: the read reports it.
  - The device still holds the binding, but the name can no longer be read from it: the read raises the
    no-acknowledgement error, naming the route. `None` would be false, since it states that the route
    follows no probe. As with every such entry, `list_static_routes` raises as a whole, and removing the
    route by its key is the way out.

  "The probe must exist" then concerns the write alone. A write that names a deleted probe raises
  `KeyError`, also where the held route still names it: the caller writes the probe again first, or states
  another value.

  *Errors*, by the accepted rule:

  | The case | The error |
  | --- | --- |
  | `AT_TIME` without *start_time*; *start_time* or *start_date* with another start; a *start_time* with a time zone or a fraction of a second; a date no calendar holds; a *lifetime_s* or *age_out_s* below 1 | `ValueError` |
  | A start, date form, lifetime, daily repeat or age-out this family cannot hold | `NotSupportedError`, naming the value |
  | `enabled=False` in a record that states a schedule the family cannot hold for a probe not scheduled | `NotSupportedError`, naming the settings and the way out |
  | A held schedule the record cannot state, on a read or on a write to that probe | the no-acknowledgement error, naming the probe |
  | A static route bound to a deleted probe whose name can no longer be read, on a read or on a write to that route | the no-acknowledgement error, naming the route |
  | A static route written with the name of a probe the device does not hold | `KeyError` |
  | The device rejects the schedule | a rejection error |

  *Docstrings.* All are unreleased and edited in place.

  `ProbeStart`, new:

  > How a held probe starts, as `ProbeSchedule.start` names it. `NOW`: when the schedule is written.
  > `AT_TIME`: at `ProbeSchedule.start_time`. `ON_TRIGGER`: the probe is held ready, and an event or a
  > command outside this record starts it; what that is, no member here reads or writes. The value is the
  > setting the device holds: it stays the same after the time has passed or the trigger has fired.

  `ProbeStartDate`, new:

  > The date of a probe's start. *year* `None` means that the date names no year. On a write, a month
  > outside 1 to 12, a day the month does not have and a year below 1 are caller errors (`ValueError`); 29
  > February without a year is a date. A family that needs a year, or holds none, refuses the other form
  > per value.

  `ProbeSchedule`, new:

  > When a probe runs, as `ProbeConfig.schedule` holds it. *start* says how it starts. *start_time* is a
  > time of day on the device's own clock, set exactly with `ProbeStart.AT_TIME`. *start_date* belongs to
  > `AT_TIME` too; `None` means that no date is named, and a device that fills one in reads back with it.
  > *lifetime_s* is how long the probe runs from its start; `None` means that no end is set. *daily* `True`
  > means that it starts again every day: at *start_time* with `AT_TIME`, and with another start at a time
  > of day that is the device's own. *age_out_s* is how long the device keeps the probe while it does
  > not run before deleting it; `None` means that it never does. After that deletion the probe is an
  > unknown name, also where a static route follows it; `StaticRoute.probe` says what the route then reads. On a write these are caller errors (`ValueError`, before any request): `AT_TIME` without
  > *start_time*; *start_time* or *start_date* with another start; a *start_time* with a time zone or a
  > fraction of a second; a *lifetime_s* or *age_out_s* below 1.

  `ProbeConfig`: the text from "*enabled* is the caller's choice" up to "It is not part of the key." is
  replaced by:

  > *enabled* is the caller's choice, read from the configuration: `True` means the device holds the probe
  > scheduled, also while it waits for its start time or its trigger and after its lifetime has passed;
  > `False` means it holds the probe not scheduled (no schedule, or its own switch off). *schedule* is the
  > schedule the device holds for the probe. A probe not scheduled reads each setting the device still
  > holds, and the default for every other. A delay after the probe or the device starts is not a start
  > time: it is not reported, and a write keeps it as held. A delay the schedule holds as its start, in
  > place of "now", is a start this record cannot state (`ReachabilityProbe.list_probes`). Whether the
  > device is running the probe now, and what it found, are read through
  > `ReachabilityProbe.get_probe_state`. Neither field is part of the key.

  `ReachabilityProbe`, module docstring: "scheduled to run or not, keyed by name, and the probe's current
  verdict" becomes "with its schedule, keyed by name, and the probe's current verdict". The list after
  "Out of scope:" gains "what starts a probe that waits for a trigger,".

  `set_probe`: "and schedules it to run, or holds it not scheduled, as ``probe.enabled`` says, until it is
  removed" stays. The three sentences from "It sets no start time or trigger" up to "naming the probe."
  are replaced by:

  > It writes the whole of `probe.schedule`: a setting left at its default is written as the default, also
  > over a held value. So `enabled=False` with the default schedule takes a held schedule away.
  > `enabled=False` with a schedule the family cannot hold for a probe not scheduled is refused per value,
  > naming the settings; stating the default schedule is the way out. A family that
  > cannot hold a probe not scheduled refuses `enabled=False` per value. An age-out is written also while a
  > static route follows the probe. A write to a held probe whose schedule the record cannot state
  > (`list_probes`) raises the no-acknowledgement error, naming the probe, and nothing is sent. A write of exactly what the device holds sends nothing, and
  > starts no new run.

  Further on, "A field left ``None`` on a write reads back as the value the device holds" becomes "A
  ``source`` or ``timeout_ms`` left ``None`` on a write reads back as the value the device holds", because
  `None` in *interval_s*, *lifetime_s* and *age_out_s* has a meaning of its own. "A family that replaces a
  probe by delete-and-re-create records" becomes "A family that replaces a probe by delete-and-re-create,
  or stops it to change it, records", because several families lock a scheduled probe against changes.

  `list_probes`: the second paragraph is replaced by:

  > A probe held not scheduled is listed, with `enabled=False`. A probe that waits for its start time or its
  > trigger is listed with `enabled=True` and its schedule. A schedule `ProbeSchedule` cannot state makes
  > the read raise the no-acknowledgement error, naming the probe (`get_probe` likewise): a start after a
  > delay, a start at a random moment, an end given as a time or as a delay, and any other form of start or
  > end the driver does not recognise. It is never read as the nearest value. A delay after the probe or the
  > device starts is not a start time: such a probe is listed, and the delay is not reported.

  `ProbeVerdict` (twice), `ProbeState` and `get_probe_state`: "does not run (``ProbeConfig.enabled``)"
  becomes "does not run (``ProbeConfig.enabled``, ``ProbeConfig.schedule``)", because a probe can now be
  read as switched on and waiting.

  `StaticRoute.probe` (`models/sdwan_appliance.py`): "The probe must exist: the field does not create it."
  is replaced by:

  > On a write the probe must exist: the field does not create it. The device may delete the probe later
  > (`ProbeSchedule.age_out_s`), and so may a caller (`ReachabilityProbe.remove_probe`). The read then
  > reports the name where the route's configuration still holds it. Where the device still holds the
  > binding and the name can no longer be read, the read raises the no-acknowledgement error, naming the
  > route; it never reports `None` for a binding the device holds. Whether the route is then installed is
  > the family's, recorded in the same `lossy:` line.

  `StaticRoutes.list_static_routes`: after the sentence that names a discard entry, a next hop learned from
  DHCP and a next hop in another routing instance is added:

  > So does an entry bound to a deleted probe whose name can no longer be read (`StaticRoute.probe`).

  `add_static_route` keeps its sentence: a *probe* the device does not hold raises `KeyError`.

  Choices of the author:
  - *A date type of its own.* The alternative is `datetime.date`. It always holds a year, and one family's
    schedule names none; a driver would have to invent it.
  - *`datetime.time` for the time of day*, as `WeeklySchedule` has it. The alternative is text, which would
    need a format rule.
  - *No caller error for a daily repeat without a start time.* Two families' command syntax allows it.
    The device's answer is the outcome.
- **Mechanism**: `extend`
  No lower rung fits: the driver cannot report a setting the record has no field for, and the promises of
  `set_probe` and `list_probes` change. The protocol and its records are unreleased and edited in place.
  Measured as if released, `ProbeConfig.schedule` alone would be a defaulted field (rung 3).
- **Placement**: **promote** to `testprotocols.models.router` and `testprotocols.reachability_probe`
  (maintainer change).

  No setting meets the core threshold for a member of its own (every trigger family and 5 of 8). They are
  fields of a core capability, so they are placed as `StaticRoute.enabled` was: read on every family, and
  a value a family cannot hold is a documented per-value refusal. Each setting is documented on at least two
  families, the bar for a field; *daily* provisionally, until the device check on the second family's
  period.
- **Affected**: `reachability_probe.py` (module docstring, `set_probe`, `list_probes`,
  `get_probe_state`); `models/router.py` (`ProbeConfig`, `ProbeVerdict`, `ProbeState`, three new types);
  `models/sdwan_appliance.py` (`StaticRoute`, the paragraph on *probe*); `static_routes.py`
  (`list_static_routes`);
  the exports of `testprotocols.models`; the tests that pin these fields and sentences; the
  `[Unreleased]` changelog entries of the capability and its models; the managed-router design document;
  the `GAPS.md` entry of 2026-12-22. All 8 router reference drivers, the `StaticRoutes` drivers of the
  three age-out families included. No `testoperations` operation. `StaticRoute` and `StaticRoutes` are
  released, but the field *probe* and the sentences on it are new in 0.14.0, so no released behaviour
  changes.
- **Neutrality evidence**: the reviewed-family list of the managed-router design. "Trigger families" are
  IOS XE, VRP and OneOS6.

  | Family | Start other than now | Lifetime | Age-out | Daily | Source |
  | --- | --- | --- | --- | --- | --- |
  | IOS XE | a time, with an optional month and day and no year; `pending`, the default; `after hh:mm:ss`; `random` | `life forever` or seconds, default 3600 | `ageout` seconds, default 0, "never ages out" | `recurring`: "start automatically at the specified time and for the specified duration every day" | IP SLAs Command Reference, `ip sla schedule` |
  | OneOS6 | a time without a date; `pending`, the default, "waiting to be triggered via an event" | `life` 0 to 2147483647 seconds, default 3600, or `forever` | `ageout` 0 to 2073600 seconds, default 0, "infinite" | none | Data Book Edition 17.1, "Probe Scheduling via CLI" |
  | Comware 7 | a time, with an optional full date | `lifetime` 1 to 2147483647 seconds or `forever`, a required word | not found | `recurring`: "at the start time and for the specified duration"; the period is not stated | Command Reference, 02-NQA commands, `nqa schedule` |
  | VRP | `start at` a time, with an optional full date; `start delay` | `end lifetime` 6 to 86399 seconds; also `end at` and `end delay` | `agetime`, a command apart from `start`, up to 23:59:59, default 0, "not aged" | none | Command Reference (Issue 15), §23.7.95, §23.7.3 |
  | Junos OS | none | none | none | none | CLI Reference, `test` (RPM) |
  | SR OS | a test not `continuous` waits for `oam saa … start` | none | none | none | MD-CLI Command Reference 25.3, `saa test`, `oam saa` |
  | FortiOS | none | none | none | none | FortiOS 7.2 CLI Reference, `config system link-monitor` |
  | RouterOS | none; `start-delay` and `startup-delay` count from adding or enabling the entry or from the start of the system | none | none | none | RouterOS Manual, Netwatch |

  "None" means that the cited page shows no such setting.

  How each family implements the record:

  | Family | `AT_TIME` | `ON_TRIGGER` | *lifetime_s* | *daily* | *age_out_s* | `enabled=False` in a record that states the setting |
  | --- | --- | --- | --- | --- | --- | --- |
  | IOS XE | yes; a date with a year refused | a held schedule that is pending | yes | yes | yes | refused: the schedule entry is the switch |
  | OneOS6 | yes; any date refused | a held schedule that is pending | yes | refused | yes | refused: the same |
  | Comware 7 | yes; a date without a year refused | refused | yes | yes, see *Device checks* | refused | refused: the same |
  | VRP | yes; a date without a year refused | refused | 6 to 86399 | refused | yes, up to 86399 | refused for a start or a lifetime; accepted for an age-out |
  | Junos OS | refused | refused | refused | refused | refused | no schedule to hold |
  | SR OS | refused | a test not `continuous` | refused | refused | refused | accepted for `ON_TRIGGER`: `admin-state` and `continuous` are two settings |
  | FortiOS, RouterOS | refused | refused | refused | refused | refused | no schedule to hold |

  On IOS XE and OneOS6 a probe with no schedule entry reads `enabled=False`, and one with a pending entry
  reads `enabled=True` with `ON_TRIGGER`. Both documents describe an event that can start a pending probe.

  Corpus impact:

  | Setting | Families | Trigger families |
  | --- | --- | --- |
  | A start time | 4 of 8 | 3 of 3 |
  | A trigger | 3 of 8 | 2 of 3 |
  | A lifetime | 4 of 8 | 3 of 3 |
  | An age-out | 3 of 8 | 3 of 3 |
  | A daily repeat | 2 of 8, one of them with its period not stated | 1 of 3 |

  A start other than "now" is held by 5 of 8 families: IOS XE, OneOS6, Comware 7, VRP and SR OS. The
  `GAPS.md` entry and P9 of the own-state proposal count 4. They leave out SR OS, whose reference driver
  raises too. Reference drivers today: 5 raise over another start; 1 (OneOS6) loses a held lifetime and
  age-out when it switches a probe off, although no read has shown them.

  How a static route names its probe, on the three families with an age-out:

  | Family | The route holds | When the probe is gone | Source |
  | --- | --- | --- | --- |
  | IOS XE | `track` and a number: a track object, which names the operation by its number | no name on the route or on the track object; the name is the operation's own label, so the read raises while the route holds its `track` | Protocol-Independent Command Reference, `ip route` |
  | OneOS6 | `track <obj-id>`: a track object, `ip-rtr <session-id>` | the same | Data Book Edition 17.1, "Configuring the Tracking of the State of an RTR probe" |
  | VRP | `track nqa admin-name test-name`: the name itself | the name stands on the route, so the read reports it while the route holds the words | Command Reference (Issue 15), `ip route-static` |

  *Device checks.* Not established from the documents. Until each check is made, the driver acts as stated.

  | Check | Family | Until then |
  | --- | --- | --- |
  | What the configuration holds after `start-time after` and `random`: the words or the resolved time | IOS XE | the words raise; a time reads as `AT_TIME` |
  | What it holds for a time without a date | IOS XE, Comware 7, VRP | a date that is printed is reported |
  | Whether a default `life` is printed | IOS XE | a schedule without `life` reads 3600, the documented default |
  | What `life 0` means | OneOS6 | a held 0 makes the read raise; it cannot be written |
  | Whether `recurring` repeats every day | Comware 7 | read and written as *daily*, marked `unverified:` |
  | At what time of day `recurring` starts the probe again when its start is not a time | IOS XE, Comware 7 | sent, and read as the device holds it. A device that stores a time of day reads back as `AT_TIME` with that time, not as the start written; once the check shows this, the driver's docstring says so |
  | What is held after `start delay` | VRP | the words raise |
  | Whether `start now` with a `frequency` and no `end` runs until it is stopped | VRP | read as no end, marked `unverified:` |
  | What a write does when its start time has passed | IOS XE, OneOS6, Comware 7, VRP | sent; the device's answer is the outcome. VRP's document says that the time must be later than the device's own |
  | What is held for a probe whose lifetime has ended | IOS XE, OneOS6, Comware 7, VRP | read from the configuration as it stands |
  | Whether the route keeps its binding after the probe has aged out | IOS XE, OneOS6, VRP | read as the table above states; a route that holds no binding any more reads `None` |
  | Whether that route is installed | IOS XE, OneOS6, VRP | stated as not established in the `lossy:` line, marked `unverified:` |
  | Which result is shown after a single run | Comware 7, VRP, Junos OS, SR OS | what the device reports, otherwise `NO_RESULT`; once settled, the docstring of a driver whose device keeps no result says so |

### P2 — model `ProbeConfig` and `get_probe_state`: a probe that runs once

- **Item**: P2, model (`ProbeConfig`) and capability protocol (`ReachabilityProbe.get_probe_state`), both
  new in 0.14.0.
- **Need**: `interval_s` is an `int` of at least 1, "the time between probe runs". A probe that runs once
  has no such time. On two families the read raises over it, because there is no interval to report. On
  another it reads 0, which `set_probe` refuses with `ValueError`, so writing back what was read fails.
- **Proposed design**: `interval_s: int | None = 60`. `None` means one run. The default stays 60, and a
  value below 1 stays a `ValueError`: a device's own 0 for "once" is read as `None`.

  `ProbeConfig`, "*interval_s* is the time between probe runs." becomes:

  > *interval_s* is the time between probe runs; `None` means that the probe runs once each time it is
  > started.

  *One run* is one execution of the probe as the family defines it. It may send several echoes. With
  `ProbeStart.ON_TRIGGER` each trigger gives one run, and with *daily* each day does.

  *What `get_probe_state` reports.* The result of that run, for as long as the device reports it. Added to
  `get_probe_state`, after the paragraph on `UNREACHABLE`:

  > For a probe that runs once (`ProbeConfig.interval_s` is `None`), the verdict and the figures are those
  > of its latest run, and nothing replaces them until the probe is started again. The verdict is
  > `NO_RESULT` before the first run ends, and also afterwards where the device reports no result of it. The
  > driver keeps no result of its own.

  So a test waits for the first verdict of such a probe, and does not wait for it to change. On a device that
  keeps no result of a finished run, that wait can run out its budget; the driver's docstring says so where
  it is known.

  Choice of the author: the alternative is a separate flag. The interval beside it would then mean nothing.
- **Mechanism**: `extend`
  The type of an unreleased field is widened in place. No lower rung fits: the driver has no true value to
  report. Measured as if released, it would be a retype (`deprecate`), since a caller that reads an `int`
  today would meet `None`.
- **Placement**: **promote** to `testprotocols.models.router` and `testprotocols.reachability_probe`
  (maintainer change).
- **Affected**: `ProbeConfig.interval_s`, `get_probe_state`, the tests that pin them, the changelog entry of
  the models, and the 8 router reference drivers. No released symbol.
- **Neutrality evidence**:

  | Family | One run | Source |
  | --- | --- | --- |
  | Comware 7 | `frequency 0`, the default of an ICMP echo operation: "perform the operation only once, and not to generate any statistics" | Command Reference, 02-NQA commands, `frequency` |
  | VRP | no `frequency` line, the default: "the test is performed for one time" | Command Reference (Issue 15), §23.7.33 |
  | Junos OS | `test-interval 0`: the test stops after one run | CLI Reference, `test-interval` |
  | SR OS | a test not `continuous` runs once per start command; so only with `ON_TRIGGER`, and `ON_TRIGGER` with an interval is refused | MD-CLI Command Reference 25.3, `saa test` |
  | IOS XE, OneOS6 | not found; `None` is refused per value | IP SLAs Command Reference, `ip sla schedule`; Data Book Edition 17.1, "Probe Scheduling via CLI" |
  | FortiOS, RouterOS | none; `None` is refused per value | as in P1 |

  4 of 8 router families, 1 of 3 trigger families. Placement follows P1.

## Out of scope

- **A start after a delay.** Two families document one. What the device then holds, the
  delay or the resolved time, is not established, so a round trip is not proven. The read keeps raising. A
  further `ProbeStart` value and a field can follow after 0.14.0 without changing a write that exists.
- **A random start, and an end at a time or after a delay from now.** One family each, below the bar for a
  field.
- **A delay after the probe or the device starts.** One family. It is no start time (the own-state
  proposal's Design delta of 2026-12-25, (c)): not reported, and kept by a write.
- **What fires a trigger.** The event or command is another object.
- **Waiting for a scheduled probe.** A `testoperations` concern, when a test needs it.

## Release and migration

Nothing of `ReachabilityProbe`, `ProbeConfig` or `ProbeState` is in 0.13.0. There is no deprecation, no
migration and no breaking entry. The sentences P1 edits in `StaticRoute` and `StaticRoutes` concern the
field *probe*, which is not in 0.13.0 either. All of it ships in 0.14.0, and the `[Unreleased]` changelog entries are
edited in place.

- **Order.** This lands with or after the driver rules. The text of `StaticRoute.probe` says that a caller may
  delete a probe a route follows, which is true once that proposal's P2 has withdrawn the refusal of `remove_probe`.
- **Reference drivers.** All 8 router drivers implement both items before the `feat:` PR merges. Each has the
  plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a
  rejection, and requires a published positive acknowledgement. None reads state back after a write
  (`docs/archetypes/README.md`, "The reference corpus"). Each driver's docstring states its per-value
  refusals, those of `enabled=False` as revised in round 2 included, and what it does until a device check is
  made (the tables of P1 and P2). The `unverified:` marks are carried into the matrix. The drivers of the
  families with an age-out also implement and state what a route that follows a deleted probe reads.
- **`GAPS.md`.** The entry of 2026-12-22 is replaced by one for the forms that still raise, by family count.
  *Trigger to act:* a page or a device that shows what is held for a delayed start, or a test that needs one
  of the forms.

## Decisions reopened

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| A probe whose start is not "now" makes the read raise, and a write to it is refused per value | own-state proposal, P9 and its decision of 2026-12-22; `GAPS.md`, 2026-12-22; managed-router design | P1 | It was a stopgap until the schedule has fields. It stays only for the forms named in P1 |
| `enabled=True` means scheduled to run, "starting now" | the same | P1 | *schedule* now says when. A waiting probe is on |
| `set_probe` never sets a start, a lifetime, a single run or an age-out | the same | P1, P2 | They are fields. Leaving them unreported hides state that two or more families hold (driver-rules proposal, P1, item 11) |
| The delay after a start is one of the settings the follow-up adds | `GAPS.md`, 2026-12-22, design notes | P1 | Not in this release; see "Out of scope" |
| "The probe must exist" of `StaticRoute.probe` | `docs/proposals/2026-12-04-managed-router-scope.md`, P12 | P1 | Limited to the write. A device can delete a probe by itself, and `remove_probe` no longer refuses (driver-rules proposal, P2) |
| `interval_s: int` | `docs/proposals/2026-12-04-managed-router-scope.md`, P12 | P2 | It has no true value for a probe that runs once |

## Reviewer questions

0. **Neutrality.** Vendor and product names appear only in Neutrality evidence.
1. **Recorded decisions.** See "Decisions reopened".
2. **Vendor neutrality.** All eight reviewed families are graded, setting by setting.
3. **Placement ladder.** Both items claim rung 5, `extend`, because promises of existing members change, on
   unreleased text. The rung each would have as if released is a comparison only, stated under *Mechanism*.
   No member and no capability is added.
4. **Correct home.** `testprotocols`: configuration the device holds.
5. **Overlap with capability protocols.** None. `WeeklySchedule` is another shape (P1).
6. **Overlap with operations.** None reads a probe or a route's *probe*.
7. **One consumer, and why now.** Maintainer-originated. The substitute for a second consumer is the
   evidence across the reviewed list; the counts are in P1 and P2. Later, a default would change what an
   existing call does.
8. **Every write verifiable.** `set_probe` writes the schedule; `get_probe` and `list_probes` read it back.
   A date the device fills in is stated in the docstring. The failure outcome of `set_probe` is unchanged.
9. **Precise types.** One enum for a closed set, frozen dataclasses, `time`, and `int | None` where `None`
   has one stated meaning. No bare tuple and no text.
10. **Proportionality.** Three types and one field for settings that 5 of 8 families hold. No runtime code in
    `testprotocols`: the drivers check the caller errors.
11. **Method grain.** No member is added. The schedule belongs to the probe and no other member writes it.
    Where a family locks a scheduled probe, changing it means stopping it first; the driver records that
    window in a `lossy:` line.
12. **Unambiguous members.** *One meaning*: `enabled` says whether, `schedule` says when, `get_probe_state`
    says what happened. *Ask or tag*: the start is the caller's choice, and it has a default because the
    field is part of a configuration record that is read and written whole, like `enabled`. The default is
    what `set_probe` writes for a new probe today. *Omission*: a setting left out is its stated default,
    never "as held". *Visibility*: the forms with no field raise.

## Settled with the maintainer (2026-12-25)

1. The whole schedule is a record, not a tag beside `enabled`.
2. A probe that waits for its time or its trigger is `enabled=True`. Whether it runs now stays
   `get_probe_state`.
3. `interval_s=None` means one run.
4. The year of a start date may be left out.
5. A delay after the start waits until after 0.14.0.
6. Switching off a probe that holds a schedule is refused only where the record itself states a schedule the
   family cannot hold for a probe not scheduled. Round 1 recorded a wider refusal here, also for a record
   with the default schedule. The first review found no ground for that part in the driver-rules proposal
   (P1, item 3), and the maintainer confirmed that the text leaves it out.

## Open points for the maintainer

Accepted as recommended by the maintainer on 2026-12-26.

1. **The schedule of a probe that is off.** Where the device holds none, it reads as the default record.
   The alternative is `ProbeSchedule | None`, which every reader of a running probe would have to handle.
   *Recommendation*: keep the default; `enabled` already says that nothing is scheduled.
2. **The daily repeat on the second family.** Two families document a repeat. One says "every day"; the
   documents of the other, its command reference and its configuration guide, do not state the period. The
   first review could not check it either, and names the alternative: refuse *daily* there until the device
   check. *Recommendation*: map it to *daily*, marked
   `unverified:`. If the device check shows another period, the field rests on one family and
   is taken up again.
3. **A write of exactly what is held sends nothing.** Otherwise writing back a probe that runs once would run
   it again. The caller then starts it again by removing and writing it. *Recommendation*: keep.

## Device checks

The checks are listed with their families under Neutrality evidence of P1. None is a condition of the
proposal. Each states what the driver does until it is made. They ask what a device holds after a delayed or
random start, after a time without a date, after a lifetime has ended and, on a route, after its probe has
aged out, whether one family's repeat is
daily and at what time a repeat starts, and which result is shown after a single run.

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | The first way is taken. `enabled=False` is refused only where the record states a schedule the family cannot hold for a probe not scheduled. A record with the default schedule is sent and takes the held schedule away, which the docstring says. The two cases are listed apart. The settled point is reworded, and the maintainer confirmed it. | P1, *Switched off, with a schedule*, *Errors*, `set_probe`, the table of families; "Settled with the maintainer", point 6 |
| C2 (P1, P2) | The driver shape, the acknowledgement, no read-back, and where refusals and interim behaviour are stated are now part of the text. | Release and migration, *Reference drivers* |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | The mapping stays, marked `unverified:`, with its device check. The command reference and the configuration guide were read again; neither states the period. The alternative is named. | Open point 2 |
| N2 | Any other start or end form the driver does not recognise raises the same error, and is never read as the nearest value. | P1, `list_probes`, *Forms that still raise* |
| N3 | A test's wait can run out its budget on a device that keeps no result. The driver's docstring names it once the check settles it. | P2; P1, *Device checks* |
| N4 | One clause: at *start_time* with `AT_TIME`, otherwise at a time of day that is the device's own. No document states that time, so it is a device check. | P1, `ProbeSchedule`, *Device checks* |

## Status refresh after round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1, P2) | It binds the `feat:` PR. The text already stated the driver shape, the acknowledgement, no read-back and the `unverified:` marks. It now also names the refusals of `enabled=False` as revised in round 2. | Release and migration, *Reference drivers* |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | The row says what the read reports where a device stores the repeat as a time of day, and that the driver's docstring says so once the check shows it. | P1, *Device checks* |

## Round 3 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | The first way is taken. An age-out is accepted while a route follows the probe: a write is not refused for what the device does later by itself (driver-rules proposal, P1, item 3). The guard of `remove_probe` that the condition names is withdrawn by P2 of the same proposal, so the same state exists without an age-out. The route's read reports the name its configuration still holds, and raises the no-acknowledgement error where the name can no longer be read. "The probe must exist" concerns the write. What the device keeps on the route is not documented, so it is a device check. | P1, *A static route that follows the probe*, *Errors*, `ProbeSchedule`, `set_probe`, `StaticRoute.probe`, `list_static_routes`, *Affected*, *Device checks*; "Decisions reopened" |
| C2 (P1, P2) | It binds the `feat:` PR, now with what C1 decides for the drivers of the age-out families. | Release and migration, *Reference drivers* |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | The mapping stays as written. The choice is the maintainer's. | Open point 2 |
| N2 | The sentence says that *daily* meets the bar provisionally. | P1, *Placement* |
| N3 | One place names the rung both items claim, and says that the other is a comparison. | "Reviewer questions", question 3 |

## Outcome

Decided by the maintainer on 2026-12-26, after the status refresh of the final round (at df9614a), which accepted both
items with one condition on the `feat:` PR. Each item is accepted with the condition its row binds.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-26 | condition C1 of the last review (all 8 reference drivers of the managed router implement the item before merge; Release and migration, *Reference drivers*); the last review's note N1, folded in this revision (Release and migration, *Order*) |
| P2 | accepted with conditions | 2026-12-26 | condition C1 of the last review (all 8 reference drivers of the managed router implement the item before merge; Release and migration, *Reference drivers*) |

The open points for the maintainer are accepted as recommended. The maintainer also accepted that a read of the static
routes raises where a route follows a deleted probe whose name can no longer be read (P1).

The review responses follow in order. They were given on the commits 4704438, bf5b10e (two, the second for the
records), 602c785 and df9614a.

---

## Review response (testprotocols review team, 2026-12-25)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Sound record. The design text refuses `enabled=False` over a held schedule even when the record states the default, a refusal with no ground under accepted driver-rules P1 item 3 (C1). Companion drivers need their stated shape (C2). |
| P2 | accept with conditions | yes | `None` has one stated meaning and the evidence clears the two-family field bar. The companion-driver condition applies (C2). |

### 0. Neutrality
Met. Vendor and product names appear only under Neutrality evidence and in the device-check table that Neutrality evidence points to. The use-case id is `probe-schedule`. The document names no organisation, customer, site, host, address, person or ticket. `192.0.2.1` is a documentation address (RFC 5737) inside an example call. The diff adds one file under `docs/proposals/`, which fits `KIND=proposal`.

### 1. Recorded decisions
- **P1.** Four decisions are reopened, and each is named under "Decisions reopened" with its reason: the stopgap raise of own-state P9 (round 3, 2026-12-22) and `GAPS.md` 2026-12-22; `enabled=True` as "starting now"; `set_probe` never setting schedule settings; the start delay listed for this follow-up. The evidence is new: the settings now have fields, which is the condition the stopgap named. The proposal keeps the GAPS design note that `enabled` stays "the caller's choice read from the configuration", and that whether the probe runs now stays `get_probe_state`. The forms that still raise follow driver-rules P3 item 4: a start after a delay, a random start, or an end at a time would otherwise make `start` or `lifetime_s` false. A write to one of those probes follows P7: it raises the no-acknowledgement error and sends nothing.
  One recorded rule is in tension and is not named: driver-rules P1 item 3 ("Refusal grounds"), accepted 2026-12-24. The design text (`*Switched off, with a schedule.*`, the `set_probe` docstring, the error table, "Settled" point 6) refuses `enabled=False` "while the probe holds a schedule that would be lost", also when the record states the default schedule. The document's own Open point 1 says item 3 gives no ground for this. That is not a silent reopening, since the document raises it, but the normative text and the accepted rule disagree. → C1.
- **P2.** Reopens `interval_s: int` (managed-router-scope P12) and names it. No finding.

### 2. Vendor and tool neutrality
The managed-router design records the reviewed-family list, ratified at eight (§ "Reviewed-family list"; review record). The proposal grades all eight families for every setting, cites a source for each family, and gives a per-family implementation table. The design holds against the list:
- Each setting is either a field the family maps, or a default the family reads truthfully and refuses per value otherwise. On Junos OS, FortiOS and RouterOS, "start now, no end, not daily, never aged out" is a true statement about the probe.
- Families that keep the switch apart from the schedule (SR OS, and VRP's age-out) read both. Families whose switch is the schedule entry refuse the loss, subject to C1.

Factual crux (the daily repeat on Comware 7): the proposal says the `nqa schedule` page does not state the period of `recurring`. I tried to check the published Comware 7 NQA command reference with `WebFetch`. The vendor's pages returned 404 and the search engines refused automated fetches, so the claim is not verified either way. The proposal already treats it as a device check with an `unverified:` marking and lists it as Open point 3 (see N1).

### 3. Placement ladder walked
- **Rungs 1 and 2.** They do not fit. The driver cannot report a start, a lifetime, an age-out or a single run that has no field. `NetworkProbe` is a one-shot check the device does not hold. `WeeklySchedule` is a window with an end, and no reviewed probe schedule has that shape. No `testoperations` operation reads a probe (checked against the index).
- **P1.** The named Mechanism, `extend`, matches the design. Nothing in `ReachabilityProbe` or `ProbeConfig` is released (0.13.0 holds neither), so the edit is made in place. Measured as if released, `ProbeConfig.schedule` would be rung 3 (a defaulted keyword-only field), as the item says. No member and no capability is added.
- **P2.** Widens an unreleased field in place. Measured as if released, it would be rung-5 `deprecate` (a retype), as the item says. No cheaper rung was missed.

### 4. Correct home
`testprotocols`: configuration the device holds, read and written through the existing members. The proposal adds no logic to the contract. The caller errors are stated in docstrings, and the drivers check them. Waiting for a scheduled probe is correctly left to a future `testoperations` operation.

### 5. Overlap with capability protocols
None. No other capability writes a probe's schedule. `WeeklySchedule` (`testprotocols.models.cpe_gateway`) is a weekly window with start and end. `ProbeSchedule` has no end time (that form stays out) and repeats daily, not weekly, so the two are not siblings. `NetworkProbe` holds no state.

### 6. Overlap with operations
None. No operation in the index reads `ProbeConfig` or `ProbeState`, and no consumer rebuilds the record field by field.

### 7. One consumer, and why now
- **Substitute accepted.** For a capability protocol, it is neutrality evidence across the ratified eight-family list, which both items give. The maintainer originated the item. "Why now" holds: after 0.14.0 a new defaulted field would make an existing call rewrite a held lifetime.
- **Corpus impact.** The reference corpus (commit 82152e3) reaches `ReachabilityProbe` from the managed-router archetype only, all five members on 8 of 8 families. The member stays core.
- **Per setting:** a start time on 4 of 8 families (3 of 3 trigger families); a trigger on 3 of 8 (2 of 3); a lifetime on 4 of 8 (3 of 3); an age-out on 3 of 8 (3 of 3); a daily repeat on 2 of 8 (1 of 3); a single run on 4 of 8 (1 of 3). These match the proposal's counts.
- **Placement.** No setting reaches the core threshold for a member of its own, and none asks to be one. Each is a field of a core member, documented on at least two families: the field bar of driver-rules P1 item 9. Every family reads it, and a value a family cannot hold is a documented per-value refusal (the `StaticRoute.enabled` placement). So "all 8 reference drivers implement both items" is the right scope. The companion implementations also need the driver shape and acknowledgement rules (C2).

### 8. Every write verifiable
- **`set_probe`** (the only write; P1 and P2). Its paired reads `get_probe` and `list_probes` return every field the write now sets: `schedule.start`, `start_time`, `start_date`, `lifetime_s`, `daily`, `age_out_s`, `enabled`, and `interval_s` including `None`. Met.
- **Normalisation is stated.** A date the device fills in reads back with it. A device's own 0 for "once" reads as `None`. A write equal to what is held sends nothing and starts no run.
- **Multi-step realisation.** Families that lock a scheduled probe stop it to change it. The existing failure-outcome text covers this: rejected at any step, the write raises naming the step, puts nothing back, and leaves the as-found state or the steps applied. The amended `lossy:` sentence ("or stops it to change it") records the window.
- **Acknowledgement.** The member text promises an acknowledgement, not a resulting state, and asks for no read-back. Deciding whether `enabled=False` is refused needs a read before the write, as `remove_probe` already does; that is not a read-back.
- **`remove_probe`.** Unchanged.
- **Lever.** P2's single run is started by the trigger or by the daily repeat, not by a member. No lever is added.

### 9. Precise types
Met.
- `ProbeStart` is an `Enum` over a closed set the contract defines.
- `ProbeStartDate` and `ProbeSchedule` are frozen keyword-only dataclasses.
- `start_time` is `datetime.time`; a time zone or a fraction of a second is a stated caller error.
- `int | None` is used only where `None` has one stated meaning (`year`, `lifetime_s`, `age_out_s`, `interval_s`).
- No `Any`, `object`, `dict`, bare tuple or text grammar. No imprecise member was found in the touched modules.

### 10. Proportionality
`yes` for both items.
- **What a type checker now catches:** a driver returning text or a tuple for the start or the date; a caller passing a start outside the three forms; a schedule passed where it is not a `ProbeSchedule`.
- **Cost:** three small types and one field, no deprecation period, no `testoperations` transition code.
- **C1/C5 (contract model):** no `__post_init__` and no validator; the caller errors are docstring-stated and driver-checked.
- **No enumerated open vocabulary:** `ProbeStart` has no `OTHER`, and the forms with no member raise instead.
- The own date type is justified: `datetime.date` would make a driver invent a year that IOS XE does not hold.
- **P2:** widening to `int | None` is the lightest form. A separate flag would leave `interval_s` meaningless beside it.

### 11. Method grain
- **`set_probe`, Orthogonal.** No finding. No other member of the capabilities that the managed-router archetype composes writes a probe's start, lifetime, repeat, age-out or interval. `StaticRoute.probe` refers to a probe by name and writes none of these.
- **Atomic.** A family that locks a scheduled probe must remove the schedule, change it and schedule it again. The cited documents show no mechanism that avoids this, so it is an unavoidable window. The proposal requires a `lossy:` line with its source for it. No finding.
- **Covered.** Families without a setting read the default and refuse others per value; no family is left without a route to the default schedule. No finding.
- **Orchestration.** Waiting for a scheduled or triggered probe is left out, for a `testoperations` operation when a test needs it. No member orchestrates. No finding.

### 12. Unambiguous members
Method (a) to (h), applied to `ProbeStart`, `ProbeStartDate`, `ProbeSchedule`, `ProbeConfig.enabled`, `ProbeConfig.interval_s` and the `get_probe_state` paragraph:
- **(a) Values for "nothing".**
  - `start_time None`: only with a start other than `AT_TIME`.
  - `start_date None`: no date named.
  - `year None`: the date names no year.
  - `lifetime_s None`: no end is set. IOS XE `life forever`; VRP "start now, no end" stays `unverified:`.
  - `age_out_s None`: never aged out. IOS XE and OneOS6 `ageout 0`; VRP `agetime 0`.
  - `daily False`: no repeat.
  - `interval_s None`: one run per start.
  Each has one situation on every graded family. A family without the setting reads the default, and the default is true there. `enabled=False` with the default record means "not scheduled, no setting held", and the `ProbeConfig` text states it. No finding.
- **(b) `ProbeStart` has no cannot-tell member.** Correct: the caller passes it ("The cannot-tell member", rule 2). A held form the record cannot state raises the no-acknowledgement error (P7) and is not mapped to a near value. See N2 on wording.
- **(c) Defaults.** `start=NOW`, `daily=False` and the `None` defaults are values of a configuration record that is written whole, each with a stated meaning. They follow the convention for keyword-only on-value defaults in record fields (`enabled`; the own-state design notes in `GAPS.md`). They are not a request parameter that chooses between quantities. No finding.
- **(d) Key.** `name`, unchanged. No finding.
- **(e) Forms.** `ON_TRIGGER` has one meaning across IOS XE and OneOS6 (`pending`) and SR OS (a test that is not `continuous`): the probe is held ready and is started from outside the record. A start after a delay, a random start and an end at a time are different forms. They are kept out and raise, rather than being stretched over `AT_TIME` or `lifetime_s`. No finding.
- **(f) Whole-record write.** An omitted setting is its stated default, never "as held". A delay after the probe or device starts has no field, and the write keeps it (driver-rules P3 item 1). No finding.
- **(g) Visibility.** The forms the record cannot state raise, naming the probe. The read does not look complete when it is not. No finding.
- **(h) One device list.** Not applicable.
- **P2.** `NO_RESULT` after a single run keeps its released meaning ("the device reports no current result"). See N3.

### Conditions
- C1 (P1): Bring the `enabled=False` refusal in line with driver-rules P1 item 3, or name item 3 as reopened. Today the design text, the `set_probe` docstring, the error table and "Settled with the maintainer" point 6 refuse `enabled=False` whenever the device holds a schedule that switching off would lose, even when the record states the default schedule. That write is exact and round-trips: afterwards the read gives `enabled=False` with the default record, which is what was written. Under item 3 there is no ground to refuse it, as Open point 1 itself says. Either:
  - adopt Open point 1's recommendation in all four places: refuse per value only where the record itself states a schedule the family cannot hold for a probe not scheduled, which `replace(found, enabled=False)` still is on IOS XE, OneOS6 and Comware 7; or
  - add driver-rules P1 item 3 to "Decisions reopened" with the evidence for the exception.

  Also make the sentence "refused while the probe holds a schedule that would be lost, and when the record itself states one" say which of the two conditions applies.
- C2 (P1, P2): Every one of the 8 managed-router reference drivers implements both items before the `feat:` PR merges, as "Release and migration" states. Each implementation:
  - has the plugin driver shape;
  - acknowledges every call: it checks the device's immediate response, raises on a rejection, and requires a published positive acknowledgement;
  - reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

  The per-family refusals and the device-check interim behaviours in P1's tables are stated in each driver's docstring, and the `unverified:` markings are carried into the matrix.

### Notes
- N1 (P1): The Comware 7 `recurring` period could not be checked here (the vendor reference returned 404). Under question 12, a refusal is found on the first run, while a plausible wrong value is not. So if the maintainer takes Open point 3, consider refusing `daily=True` per value on that family, and raising on a held `recurring`, until the device check. The cost is that the field then rests on one documented family until the check. Keeping the `unverified:` mapping is consistent with how the own-state proposal's device checks were accepted.
- N2 (P1): `list_probes` names three forms that raise: a start after a delay, a random start, and an end at a time or after a delay. Add that any other start or end form the driver does not recognise raises the same no-acknowledgement error, naming the probe, so `ProbeStart` is never filled with the nearest value.
- N3 (P2): For a single-run probe on a family that does not keep the result of a finished run, `NO_RESULT` stays forever. A test waiting for "the first verdict" then waits until its budget runs out. The device-check row "Which result is shown after a single run" covers it. Once it is settled, consider naming such families in the driver docstrings, so a test designer knows before waiting.
- N4 (P1): `daily=True` "starts again every day" does not say at what time when `start` is `NOW` or `ON_TRIGGER`, which two families' syntax allows. One clause would close it, such as "at the time of day it first started, as the device holds it", or "the device's own".

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on 4704438; not a round.

The delta only folds back the earlier review. It applies C1 in each place C1 named, writes C2's text into "Release and migration", and answers notes N1 to N4 in the wording those notes suggested. It adds no member, no field, no type and no placement. The two changed cells in the family table follow from C1. The document keeps the round-one response below its round-2 revision, as `docs/proposals/README.md` ("Rounds") requires.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | The `enabled=False` refusal now follows driver-rules P1 item 3 in every place (prior C1 met). The companion-driver condition binds the `feat:` PR (C1 [was C2]). |
| P2 | accept with conditions | yes | The only change is one sentence on a wait that can run out its budget, which answers prior N3. The companion-driver condition still applies (C1 [was C2]). |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-25-probe-schedule.md:109-120` (two cases listed apart: a record that states a schedule the family cannot hold for a probe not scheduled is refused per value; the default schedule is sent and takes the held schedule away), `:138` (error table), `:192-196` (`set_probe` docstring; the way out is now "stating the default schedule"), `:261-268` (family table column), `:430-433` ("Settled" point 6, with the round-1 wording and the reason it changed). The old Open point 1 is removed. The sentence that tied two conditions together is gone. |
| C2 | deferred | `pr-head/docs/proposals/2026-12-25-probe-schedule.md:375-380`. The text now states every part of the condition: driver shape, acknowledgement, no read-back, refusals and interim behaviour in each driver's docstring, and `unverified:` carried into the matrix. Only the 8 implementations can discharge it, in the `feat:` PR. It is carried below as C1. |

### 0. Neutrality
Met, as before. The delta adds no names outside Neutrality evidence and the device-check table. The new device-check row (`:298`) names only families.

### 1. Recorded decisions
- **P1.** The conflict with driver-rules P1 item 3 is resolved by following item 3, not by reopening it. Item 3 therefore does not belong under "Decisions reopened", and the document correctly leaves it out. "Settled" point 6 now records the narrower refusal and why it changed (`:430-433`). No other recorded decision is touched.
- **P2.** Unchanged; carried from 4704438.

### 2. Vendor and tool neutrality
The two changed cells in the family table (`:266`, `:268`) apply the per-setting test of `:119-120`:
- VRP holds `agetime` apart from `start`, so it accepts `enabled=False` with an age-out and refuses it with a start or a lifetime.
- SR OS holds `admin-state` apart from `continuous`, so it accepts `enabled=False` with `ON_TRIGGER`.

Neither cell changes a grade in the Neutrality-evidence table. The rest is carried from 4704438. The Comware 7 `recurring` period is still a device check marked `unverified:`. Open point 2 (`:440-445`) now names the alternative.

### 3. Placement ladder walked
Unchanged; carried from 4704438. The delta adds nothing that moves either item to another rung.

### 4. Correct home
Unchanged; carried from 4704438.

### 5. Overlap with capability protocols
Unchanged; carried from 4704438.

### 6. Overlap with operations
Unchanged; carried from 4704438.

### 7. One consumer, and why now
The substitute and the corpus counts are unchanged; carried from 4704438. The companion-driver rules are now in the document (`:375-380`) and bind the `feat:` PR (C1).

### 8. Every write verifiable
- **`set_probe`.** `enabled=False` with the default schedule is now sent. The paired reads `get_probe` and `list_probes` then return `enabled=False` and the default record, which is exactly what was written (`:115-117`), so the write is verifiable. A refused `enabled=False` sends nothing (`:112-113`). Deciding to refuse still depends only on the record written, plus a read before the write where the family needs one, never a read-back. Met.
- **`ProbeSchedule.daily` (`:164-165`).** With `AT_TIME` the repeat time is `start_time`, which the read returns. With another start the time is the device's own and the record does not hold it. The new device-check row (`:298`) states what the driver does until the check is made. See N1.

### 9. Precise types
Unchanged; carried from 4704438. The delta adds no type.

### 10. Proportionality
`yes` for both items; carried from 4704438. The delta adds no type, member or runtime code.

### 11. Method grain
- **`set_probe`, Orthogonal.** No finding. The new per-setting test (`:119-120`) keeps each setting with the one member that writes it.
- **Atomic.** No new finding. Where a family's switch is the schedule entry, `enabled=False` with the default schedule deletes that entry in one step. This is the same window the existing `lossy:` sentence covers.
- **Covered and Orchestration.** Unchanged; carried from 4704438.

### 12. Unambiguous members
- **(a) Values for "nothing".** `enabled=False` with the default record now means one thing in two situations: the device never held a schedule, or a caller sent the default and so removed it. Both leave the device holding no schedule, so the record is true in both. No finding.
- **(f) Omission.** `enabled=False` with the default schedule takes a held schedule away (`:193`). This follows the whole-record rule that the default is never "as held". No finding.
- **(g) Visibility.** An unrecognised start or end form now raises and is never read as the nearest value (`:126`, `:211-212`). No finding.
- **`daily` with a start that is not a time.** One stated meaning: the probe starts again every day at a time the device chooses. Whether a device stores that time as a resolved time of day is the open device check (`:298`). See N1.
- The rest is carried from 4704438.

### Conditions
- C1 [was C2] (P1, P2): Every one of the 8 managed-router reference drivers implements both items before the `feat:` PR merges, as "Release and migration" (`:375-380`) states. Each implementation:
  - has the plugin driver shape;
  - acknowledges every call: it checks the device's immediate response, raises on a rejection, and requires a published positive acknowledgement;
  - reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

  Each driver's docstring states the per-family refusals and the interim device-check behaviours in P1's and P2's tables, including the `enabled=False` column as revised in round 2. The `unverified:` marks are carried into the matrix.

### Notes
- N1 (P1): The device check at `:298` asks at what time `recurring` repeats when the start is not a time. It does not say what the read reports if the device stores the repeat as a resolved time of day. In that case a written `start=NOW, daily=True` would read back as `AT_TIME` with that time: a normalisation, which `set_probe`'s docstring must state. Once the check is made, name that outcome in the row's "Until then" cell and in the driver docstring, so a test does not read the changed `start` as a failed write.

## Review response (testprotocols review team, 2026-12-25)

No file this reviewer reviews changed since bf5b10ea99694e9296731020c41599d83ce8443b; the previous verdict (`approve-with-conditions`) stands, and its conditions (and any notes) are as stated in [that review](https://github.com/alottabits/testprotocols/pull/135#pullrequestreview-6507894580).

## Review response (testprotocols review team, 2026-12-25)

This is a full review of the document at `602c785`, round 2 of 3. The document already carries two review responses: the round-one response and the status refresh after it. Their conditions and notes are answered in the document's two response tables, and this review checks the whole document against the questions again. It raises one new condition, on age-out and the static routes that follow a probe. The companion-driver condition stands.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | A sound record that reopens the right decisions by name. Gap: `age_out_s` lets the device delete a probe a static route follows, which `remove_probe` refuses to do, and no text says what the route then reads (C1). Companion drivers need their stated shape (C2). |
| P2 | accept with conditions | yes | `None` has one stated meaning on 4 of 8 families, and `NO_RESULT` keeps its meaning. The companion-driver condition applies (C2). |

### 0. Neutrality
Met.
- Every vendor and product name in the contributor's text sits inside a Neutrality-evidence block. For P1 that is the evidence tables, the corpus count and the device-check table (`:243-303`); for P2 it is the evidence table (`:344-355`). The summary, Out of scope, Open points and Decisions reopened name no family.
- The use-case id is `probe-schedule`. `192.0.2.1` is a documentation address (RFC 5737) in an example call. No organisation, customer, site, host, person or ticket is named.
- The diff adds one file under `docs/proposals/`, which matches `KIND=proposal`.

### 1. Recorded decisions
- **P1.** Four decisions are reopened and named under "Decisions reopened", each with its reason:
  - the stopgap raise of own-state P9 (decision of 2026-12-22) and `GAPS.md` 2026-12-22;
  - `enabled=True` as "starting now";
  - `set_probe` never setting a schedule setting;
  - the start delay listed for this follow-up.

  The new evidence is the one the stopgap itself named: the settings now get fields. The GAPS design note that `enabled` stays "the caller's choice read from the configuration", with whether the probe runs now left to `get_probe_state`, is kept (`:99-101`, `:174-182`). The forms that still raise follow driver-rules P7 ("The device holds something the record cannot state"), and a write to such a probe raises the same error and sends nothing (P7, "Two cases that were left open"). The `enabled=False` refusal now rests only on what the record states (`:109-120`), so it fits driver-rules P1 item 3.

  One recorded rule is untouched but not followed through: `remove_probe` refuses while a static route follows the probe. That behaviour was kept this cycle by the reversible-writes record (`GAPS.md`, "The removals the proposal keeps"), and `StaticRoute.probe` says "The probe must exist". P1 adds `age_out_s`, a setting under which the device itself deletes the probe. The document does not say how this meets that rule (→ C1).
- **P2.** It reopens `interval_s: int` (managed-router-scope P12) and names it. No finding.

### 2. Vendor and tool neutrality
The managed-router design records the eight-family list (§ "Reviewed-family list"; ratified, review record), and the proposal grades all eight families for every setting, each with a cited source. The design holds against it:
- Each setting is either mapped by a family, or read as its default, which is true there, with any other value refused per value. On Junos OS, FortiOS and RouterOS, "start now, no end, not daily, never aged out" states the probe truthfully.
- Families whose switch is the schedule entry (IOS XE, OneOS6, Comware 7) refuse `enabled=False` only where the record states a schedule they cannot hold for a probe that is off. VRP (age-out apart from `start`) and SR OS (`admin-state` apart from `continuous`) accept it for those settings.

Factual crux, the Comware 7 `recurring` period. I tried to read the published `nqa schedule` page with `WebFetch`. The vendor URL returned 404, and the two search engines tried returned a bot challenge and unrelated results. The reference corpus (commit 82152e3) cites the same command-reference lines and does not settle the period either. The claim stays unverified both ways, and the proposal already treats it as a device check (see N1).

### 3. Placement ladder walked
- **Rungs 1 and 2 do not fit.** A driver cannot report a start, a lifetime, an age-out or a single run for which the record has no field; the reads raise today. `NetworkProbe` is a one-shot check the device does not hold. `WeeklySchedule` is a weekly window with an end, a shape no reviewed probe schedule has. No `testoperations` module reads `ProbeConfig` or `ProbeState` (I searched the package).
- **P1.** `ReachabilityProbe` and `ProbeConfig` are not in 0.13.0, so the edit is in place. The `extend` label follows the precedent of own-state P9 for unreleased protocols. Measured as if released, `schedule` is a defaulted keyword-only field (rung 3), as the item says. No member and no capability is added. See N3 on the rung named under "Reviewer questions".
- **P2.** It widens an unreleased field in place; as if released, it would be a rung-5 retype. No cheaper rung was missed.

### 4. Correct home
`testprotocols`: this is configuration the device holds, read and written through the existing members. No logic is added to the contract. The caller errors are stated in docstrings and checked by drivers, and waiting for a scheduled probe is left to a later `testoperations` operation.

### 5. Overlap with capability protocols
None. No other capability writes a probe's schedule. `WeeklySchedule` (`testprotocols.models.cpe_gateway`) has an end time and a weekly period, and `ProbeSchedule` has neither. `NetworkProbe` holds no state. `StaticRoute.probe` refers to a probe by name and writes no setting of it; its interaction with age-out is C1, not an overlap.

### 6. Overlap with operations
None. No operation reads a probe, and no consumer rebuilds `ProbeConfig` field by field.

### 7. One consumer, and why now
- **Substitute accepted.** For a capability protocol: neutrality evidence across the ratified eight-family list, which both items give. "Why now" holds: after 0.14.0 a new defaulted field would make an existing call rewrite a held lifetime.
- **Corpus impact.** In the reference corpus (commit 82152e3), only the managed-router archetype reaches `ReachabilityProbe`, with all five members on 8 of 8 families, so the capability stays core.
- **Per setting**, checked against the family drivers and the cited pages:

  | Setting | Families | Trigger families |
  | --- | --- | --- |
  | A start time | 4 of 8 | 3 of 3 |
  | A trigger | 3 of 8 | 2 of 3 |
  | A lifetime | 4 of 8 | 3 of 3 |
  | An age-out | 3 of 8 | 3 of 3 |
  | A daily repeat | 2 of 8, one with its period unstated | 1 of 3 |
  | A single run | 4 of 8 | 1 of 3 |

  These match the proposal. So does its correction of the earlier count: 5 of the 8 reference drivers raise today over a start other than now (SR OS included), and one of them drops a held lifetime and age-out when it switches a probe off.
- **Placement.** No setting asks for a member of its own. Each is a field of a core member, read on every family, with a value a family cannot hold refused per value (the `StaticRoute.enabled` placement, managed-router design M115). Each setting meets the driver-rules P1 item 9 bar of two documented families, `daily` only provisionally (N1, N2). "All 8 reference drivers implement both items" is the right scope; their shape is C2.

### 8. Every write verifiable
- **`set_probe`** (the only write; P1 and P2). The paired reads `get_probe` and `list_probes` return every field the write sets: `schedule.start`, `start_time`, `start_date`, `lifetime_s`, `daily`, `age_out_s`, `enabled`, and `interval_s` including `None`. Met.
- **Normalisation.** These are stated:
  - a date the device fills in reads back with it;
  - a device's own 0 for "once" reads as `None`;
  - a write equal to what is held sends nothing and starts no run.

  The possible `NOW` + `daily` → `AT_TIME` normalisation is a device check with its interim behaviour stated (`:298`).
- **Multi-step realisation.** A family that locks a scheduled probe stops it to change it. The amended `lossy:` sentence (`:203-204`) and the released failure-outcome paragraph cover this: a rejection at any step raises, names the step, and puts nothing back.
- **Acknowledgement.** The member text promises the acknowledgement, not a resulting state. Deciding an `enabled=False` refusal needs a read before the write, which is not a read-back.
- **Age-out.** After `age_out_s` the device deletes the probe, and `get_probe` raises `KeyError` (stated, `:166-167`). What a static route that follows it then reads is not stated (C1).

### 9. Precise types
Met.
- `ProbeStart` is an `Enum` over a closed set the contract defines.
- `ProbeStartDate` and `ProbeSchedule` are frozen keyword-only dataclasses. `ProbeSchedule()` is hashable, so it is a valid shared default.
- `start_time` is `datetime.time`.
- `int | None` appears only where `None` has one stated meaning (`year`, `lifetime_s`, `age_out_s`, `interval_s`).
- There is no `Any`, `object`, `dict`, bare tuple or text grammar, and no imprecise member in the touched modules.

### 10. Proportionality
`yes` for both items.
- **What a type checker catches afterwards:** a driver returning text or a tuple for the start, time or date; a caller passing a start outside the three forms; a non-`ProbeSchedule` value in `schedule`.
- **Cost:** three small types and one field. No period and no transition code.
- **C1/C5 of the contract model:** no `__post_init__`, validator or coercion. The calendar and range checks are docstring-stated and driver-checked.
- **No open vocabulary is enumerated.** `ProbeStart` has no `OTHER`; an unrecognised form raises.
- **The date type is the lighter honest form.** `datetime.date` would force a driver to invent a year that IOS XE and OneOS6 do not hold.
- **P2:** `int | None` is lighter than a flag beside a meaningless interval.

### 11. Method grain
- **`set_probe`, Orthogonal.** No finding. No other member of the managed-router archetype's capabilities writes a probe's start, lifetime, repeat, age-out or interval. The per-setting `enabled=False` test (`:119-120`) keeps each setting with this one member.
- **Atomic.** On IOS XE, OneOS6 and Comware 7, changing a scheduled probe means taking its schedule off and putting it back. The cited documents show no mechanism that avoids this, so the window is unavoidable, and the proposal requires a `lossy:` line with its source. No finding.
- **Covered.** No family is left without a route to the default schedule. No finding.
- **Orchestration.** Waiting for a scheduled or triggered probe is left to a `testoperations` operation when a test needs it. No member orchestrates. No finding.

### 12. Unambiguous members
Method (a) to (h), applied to `ProbeStart`, `ProbeStartDate`, `ProbeSchedule`, `ProbeConfig.enabled`, `ProbeConfig.interval_s` and the new `get_probe_state` paragraph:
- **(a) Values for "nothing".** One situation each on every graded family:
  - `start_time None`: no time with a non-`AT_TIME` start;
  - `start_date None`: no date named;
  - `year None`: the date names no year;
  - `lifetime_s None`: no end;
  - `age_out_s None`: never deleted (`ageout 0` / `agetime 0`);
  - `daily False`: no repeat;
  - `interval_s None`: one run per start.

  `enabled=False` with the default record leaves the device holding no schedule, whether none was held or one was just removed. No finding.
- **(b) Cannot-tell member.** `ProbeStart` is passed by the caller as well as read, so it carries none ("The cannot-tell member", rule 2). An unrecognised held form raises the no-acknowledgement error and is never mapped to the nearest value (`:126`, `:211-212`). No finding.
- **(c) Defaults.** `start=NOW`, `daily=False` and the `None` defaults are values of a configuration record written whole, each with one stated meaning, like `enabled`. They are not a request parameter that chooses between quantities. No finding.
- **(d) Key.** `name`, unchanged. No finding. However, `StaticRoute.probe` selects a probe by that key, and age-out can make it name a probe that no longer exists: C1.
- **(e) Forms.** `ON_TRIGGER` has one meaning on IOS XE, OneOS6 (`pending`) and SR OS (a test that is not `continuous`): the probe is held ready and is started from outside the record. A delayed start, a random start and an end at a time are separate forms; they raise rather than being stretched over `AT_TIME` or `lifetime_s`. The Comware 7 `recurring` mapping is the one place a driver interprets (N1).
- **(f) Whole-record write.** An omitted setting is its stated default, never "as held". The delay counted from the probe or device start has no field, and the write keeps it (driver-rules P4 item 1). No finding.
- **(g) Visibility.** The forms the record cannot state raise, naming the probe, so no read looks complete when it is not. No finding.
- **(h) One device list.** No list is shared. The cross-member effect is between `set_probe`'s `age_out_s` and the `StaticRoutes` read, by the device's own deletion afterwards: C1.
- **P2.** `NO_RESULT` after a single run keeps its released meaning, "the device reports no current result". The new paragraph says a test waits for the first verdict, and that the wait can run out its budget on a device that keeps no result. No finding.

### Conditions
- C1 (P1): State what happens when the device ages out a probe that a static route follows. Three of the families that hold an age-out (IOS XE, OneOS6, VRP) also bind a route to a probe. Today the contract has two guards: `remove_probe` refuses while a route follows the probe, and `StaticRoute.probe` says "The probe must exist". `age_out_s` lets the device itself delete such a probe after a write the contract accepted. Nothing then says what `StaticRoutes` reads for that route's `probe`, whether the route stays bound, or whether the read raises. Choose one and write it into `ProbeSchedule.age_out_s`, `set_probe`, `StaticRoute.probe`, and *Affected* (adding `models/sdwan_appliance.py` and the `StaticRoutes` docstrings):
  - accept it, and state what a route that follows an aged-out probe reads, and with which error if the read cannot state it (driver-rules P7). Add the case to the device checks where the families' read-out is not documented; or
  - refuse a non-`None` `age_out_s` per value while a static route follows the probe, and refuse binding a route to a probe that holds one. This extends the kept `remove_probe` guard. Since driver-rules P1 item 3 excludes effects outside the named object as a ground, name item 3 under "Decisions reopened", with `remove_probe`'s kept refusal as the evidence.
- C2 (P1, P2): Every one of the 8 managed-router reference drivers implements both items before the `feat:` PR merges, as "Release and migration" (`:375-380`) states. Each implementation:
  - has the plugin driver shape;
  - acknowledges every call: it checks the device's immediate response, raises on a rejection, and requires a published positive acknowledgement;
  - reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

  Each driver's docstring states its per-family refusals, the `enabled=False` column as revised in round 2 included, and the interim behaviour of every device check in P1's and P2's tables. The `unverified:` marks are carried into the matrix. Whatever C1 decides is part of each age-out family's driver.

### Notes
- N1 (P1): `daily` on Comware 7 is a driver interpreting an unstated period. If the period is not daily, the read reports a plausible wrong value (`daily=True`), and a test is not told: the `unverified:` mark lives in a docstring and the matrix, not in the result. A refusal would be found on the first run instead. This is the alternative Open point 2 names: refuse `daily=True` per value on that family, and raise on a held `recurring`, until the device check. The cost is that the field then rests on IOS XE alone until the check. That is the maintainer's choice under Open point 2. It is not a condition, because the document states the risk and the interim behaviour openly.
- N2 (P1): *Placement* says "Each setting is documented on at least two families, the bar for a field" (`:235-236`). For `daily`, the second family documents a recurrence whose period is not stated (the table at `:282` says so). Qualify the sentence there, e.g. "`daily` provisionally, pending the Comware 7 device check", so it does not read as a met bar.
- N3 (P1): "Reviewer questions" item 3 says "Rung 5, on unreleased text", while P1's *Mechanism* says that measured as if released, `schedule` alone is rung 3. Both are defensible (the `set_probe` and `list_probes` promises change too). Say in one place which rung the item claims and why, so the two do not read as a contradiction.

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on 602c785; not a round.

The delta answers the prior C1 by its first option and records C2 as binding the `feat:` PR. It also edits `StaticRoute.probe` and `StaticRoutes.list_static_routes`. C1 asked for those docstrings by name, so they are part of the fold-back and not new design. The delta adds no member, signature or placement beyond what C1 asked for, so nothing escalates.

One correction to the prior review. C1 relied on `remove_probe`'s refusal while a route follows the probe being kept this cycle. The accepted driver-rules proposal (P2, `docs/proposals/2026-12-24-driver-rules.md:170-175`, Outcome `:570`, "Decisions reopened" `:484`) already withdrew that refusal. The contributor's answer is right: the state C1 worried about can already be reached without an age-out.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Prior C1 met: a route that follows an aged-out probe reads its held name, or raises naming the route; "must exist" now applies only to writes. The companion-driver condition is carried to the `feat:` PR (C1 [was C2]). |
| P2 | accept with conditions | yes | carried from 602c785. The delta does not touch P2 except the companion-driver condition (C1 [was C2]). |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-25-probe-schedule.md:132-145` (an age-out is accepted while a route follows the probe; the read reports the held name, or raises the no-acknowledgement error naming the route; `None` is never reported for a held binding; "must exist" applies to writes), `:155-156` (two rows in the error table), `:183-184` (`ProbeSchedule.age_out_s`), `:213-214` (`set_probe`), `:237-252` (`StaticRoute.probe`, `list_static_routes`, `add_static_route` unchanged), `:273-282` (*Affected* adds `models/sdwan_appliance.py`, `static_routes.py` and the `StaticRoutes` drivers of the three age-out families), `:329-335` (how each age-out family's route names its probe, with sources), `:351-352` (device checks for whether the binding is kept and whether the route is installed), `:445` (row in "Decisions reopened") |
| C2 | deferred | `docs/proposals/2026-12-25-probe-schedule.md:426-432`. This binds the `feat:` PR, which is now also bound to whatever C1 decided for the age-out families' drivers. |

### 0. Neutrality
Met. The delta places the new vendor material (the route-binding table and the two device-check rows, `:329-335`, `:351-352`) inside P1's Neutrality evidence. The prose it adds to the design, the docstrings and "Decisions reopened" names no family. No organisation, site, person or ticket is named.

### 1. Recorded decisions
- **P1.** The delta reopens "The probe must exist" of `StaticRoute.probe` (managed-router-scope P12) and names it at `:445`, with its reason. That reason holds against the record:
  - Driver-rules P2 withdrew `remove_probe`'s refusal (`2026-12-24-driver-rules.md:174`).
  - Driver-rules P2/P7 also withdrew `remove_static_route`'s refusal over an entry the read cannot state ("A removal by key needs nothing the read could not state", `:483`). So "removing the route by its key is the way out" (`:140-141`) is true under the accepted rules.
  - Accepting the age-out rather than refusing it fits driver-rules P1 item 3, which excludes effects outside the named object as a ground for refusal.
- The raise over a route whose probe name can no longer be read is the case driver-rules P4 item 4 keeps explicitly ("`probe=None` on a route that follows a health check the record cannot name", `:286-288`). Raising as a whole matches P4's retained raise for `list_static_routes`.
- No silent reopening. No finding.

### 2. Vendor and tool neutrality
The new route-binding table grades the three families that hold an age-out, each with a cited command reference:
- **IOS XE and OneOS6** bind the route through a numbered track object.
- **VRP** names the test on the route itself.

This agrees with the recorded route-binding forms (`2026-12-11-reversible-writes.md:521-524`). It also agrees with managed-router-scope P12, which says a family that numbers its probes keeps the name in the probe's free label (`2026-12-04-managed-router-scope.md:618-619`). Once that probe is deleted, IOS XE and OneOS6 have no name left to read, so the raise there is a consequence of the recorded keying, not a guess. The other five families have no age-out and refuse a non-`None` `age_out_s` per value. No finding.

### 3. Placement ladder walked
- The delta's changes to "Reviewer questions" item 3 (`:453-455`) now agree with both items' *Mechanism* (`:261-264`, `:386-389`): `extend` on unreleased text, with the as-if-released rung given only as a comparison.
- The `StaticRoute.probe` and `list_static_routes` sentences it edits are unreleased: `StaticRoute.probe` and its sentences sit under `[Unreleased]` in `CHANGELOG.md`, not under 0.13.0. So the docstring edits are in place, as `:280-282` and `:421-423` say.

No finding.

### 7. One consumer, and why now
Unchanged; carried from 602c785. Corpus impact for the delta: the route-binding behaviour falls on the `StaticRoutes` drivers of the same three managed-router families that hold an age-out. The proposal brings them into the companion-driver scope (`:279-280`, `:431-432`).

### 8. Every write verifiable
- **`set_probe`.** Unchanged. The delta adds no write. Accepting an age-out while a route follows the probe is a write to the probe only. The device's later deletion is shown by `get_probe` raising `KeyError` (`:183-184`).
- **`add_static_route`.** It keeps its `KeyError` for a probe the device does not hold (`:252`). The delta states that this applies also where the held route still names the deleted probe, and gives the way out (`:143-145`).
- The paired read `list_static_routes` reports the name or raises. In neither case does it report a false `None`.

Met.

### 9. Precise types
No type changes in the delta. Carried from 602c785.

### 10. Proportionality
`yes`. The delta adds docstring sentences only: no type, no member, no runtime code in `testprotocols`.

### 11. Method grain
- **Orthogonal.** The delta adds no member. The age-out is still written only by `set_probe`, and the route binding only by `add_static_route`. Each family's device reaction afterwards is recorded as a device check. No finding.
- **Atomic.** No window is added. No finding.

### 12. Unambiguous members
`StaticRoute.probe` after the delta:
- **(a) Values for "nothing".** `None` keeps one meaning: the route follows no probe. It is explicitly never reported for a binding the device holds (`:243-244`). The interim device-check behaviour reads `None` only where the route holds no binding any more (`:351`), which is the same meaning.
- **(d) Key.** A reported name of a deleted probe (on VRP) is the name the route's configuration holds. That meaning is stated. A write of it raises `KeyError`, also stated. No finding.
- **(g) Visibility.** A route whose binding cannot be named makes the read raise, naming the route. It is not left out, and it is not reported as unbound. No finding.

### Conditions
- C1 [was C2] (P1, P2): Every one of the 8 managed-router reference drivers implements both items before the `feat:` PR merges, as "Release and migration" (`:426-432`) states. Each implementation:
  - has the plugin driver shape;
  - acknowledges every call: it checks the device's immediate response, raises on a rejection, and requires a published positive acknowledgement;
  - reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

  Each driver's docstring states its per-family refusals (including the `enabled=False` column as revised in round 2) and the interim behaviour of every device check in P1's and P2's tables. The `unverified:` marks are carried into the matrix. The `StaticRoutes` drivers of IOS XE, OneOS6 and VRP implement and state what a route that follows a deleted probe reads (`:132-145`, `:329-335`, `:351-352`).

### Notes
- N1 (P1): The new `StaticRoute.probe` text says a caller may delete the probe (`ReachabilityProbe.remove_probe`, `:241`). That is true only once the driver-rules P2 `feat:` PR has removed the refusal that `reachability_probe.py` still carries on main. Both changes ship in 0.14.0. Either mention this ordering in "Release and migration", or land the sentence together with or after the driver-rules change, so the released docstrings never contradict each other.

---

## Design delta (2026-12-26)

- P2, "Release and migration": the text plans no breaking entry in the changelog. `scripts/contract_surface.py` asks for
  one, since the type of `ProbeConfig.interval_s` on `main` widens. The entry says that the field was never released.
