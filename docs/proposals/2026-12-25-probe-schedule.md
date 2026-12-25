# Proposal: the schedule of a reachability probe

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `probe-schedule` — maintainer-originated: a test reads and sets when a configured probe starts, how long it runs and whether it repeats, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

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
  probe off deletes the entry, with the lifetime in it. There, `enabled=False` is refused while the probe
  holds a schedule that would be lost, and when the record itself states one. On a family that holds the
  switch apart from the schedule, both are kept and both are read. The test is per setting: an age-out
  that a family holds outside the schedule entry is kept, and is no ground to refuse.

  *A family without a setting* reads the default for it and refuses any other value per value
  (`NotSupportedError`), before anything is sent.

  *Forms that still raise.* A start after a delay, a start at a random moment, and an end given as a
  time of day or as a delay from now. For these the read raises the no-acknowledgement error, naming the
  probe. `set_probe` over such a probe raises the same error and sends nothing. Today that write raises
  `NotSupportedError`; the accepted rule on error classes changes it. `remove_probe` can still take the
  probe away.

  *Errors*, by the accepted rule:

  | The case | The error |
  | --- | --- |
  | `AT_TIME` without *start_time*; *start_time* or *start_date* with another start; a *start_time* with a time zone or a fraction of a second; a date no calendar holds; a *lifetime_s* or *age_out_s* below 1 | `ValueError` |
  | A start, date form, lifetime, daily repeat or age-out this family cannot hold | `NotSupportedError`, naming the value |
  | `enabled=False` where the schedule would be lost | `NotSupportedError`, naming the settings and the way out |
  | A held schedule the record cannot state, on a read or on a write to that probe | the no-acknowledgement error, naming the probe |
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
  > means that it starts again every day. *age_out_s* is how long the device keeps the probe while it does
  > not run before deleting it; `None` means that it never does. After that deletion the probe is an
  > unknown name. On a write these are caller errors (`ValueError`, before any request): `AT_TIME` without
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
  > over a held value. `enabled=False` is refused per value, naming the settings, where switching the probe
  > off would lose a schedule the probe holds, or where the family cannot hold the schedule the record
  > states for a probe not scheduled; removing the probe and writing it not scheduled is the way out. A
  > family that cannot hold a probe not scheduled refuses `enabled=False` per value. A write to a held
  > probe whose schedule the record cannot state (`list_probes`) raises the no-acknowledgement error,
  > naming the probe, and nothing is sent. A write of exactly what the device holds sends nothing, and
  > starts no new run.

  Further on, "A field left ``None`` on a write reads back as the value the device holds" becomes "A
  ``source`` or ``timeout_ms`` left ``None`` on a write reads back as the value the device holds", because
  `None` in *interval_s*, *lifetime_s* and *age_out_s* has a meaning of its own. "A family that replaces a
  probe by delete-and-re-create records" becomes "A family that replaces a probe by delete-and-re-create,
  or stops it to change it, records", because several families lock a scheduled probe against changes.

  `list_probes`: the second paragraph is replaced by:

  > A probe held not scheduled is listed, with `enabled=False`. A probe that waits for its start time or its
  > trigger is listed with `enabled=True` and its schedule. A schedule `ProbeSchedule` cannot state makes
  > the read raise the no-acknowledgement error, naming the probe (`get_probe` likewise), such as a start
  > after a delay, a start at a random moment, or an end given as a time or as a delay. A delay after the probe or the
  > device starts is not a start time: such a probe is listed, and the delay is not reported.

  `ProbeVerdict` (twice), `ProbeState` and `get_probe_state`: "does not run (``ProbeConfig.enabled``)"
  becomes "does not run (``ProbeConfig.enabled``, ``ProbeConfig.schedule``)", because a probe can now be
  read as switched on and waiting.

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
  families, the bar for a field.
- **Affected**: `reachability_probe.py` (module docstring, `set_probe`, `list_probes`,
  `get_probe_state`); `models/router.py` (`ProbeConfig`, `ProbeVerdict`, `ProbeState`, three new types);
  the exports of `testprotocols.models`; the tests that pin these fields and sentences; the
  `[Unreleased]` changelog entries of the capability and its models; the managed-router design document;
  the `GAPS.md` entry of 2026-12-22. All 8 router reference drivers. No `testoperations` operation and no
  released symbol.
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

  | Family | `AT_TIME` | `ON_TRIGGER` | *lifetime_s* | *daily* | *age_out_s* | `enabled=False` with a schedule |
  | --- | --- | --- | --- | --- | --- | --- |
  | IOS XE | yes; a date with a year refused | a held schedule that is pending | yes | yes | yes | refused: the schedule entry is the switch |
  | OneOS6 | yes; any date refused | a held schedule that is pending | yes | refused | yes | refused: the same |
  | Comware 7 | yes; a date without a year refused | refused | yes | yes, see *Device checks* | refused | refused: the same |
  | VRP | yes; a date without a year refused | refused | 6 to 86399 | refused | yes, up to 86399 | refused for a start or an end; an age-out alone is kept |
  | Junos OS | refused | refused | refused | refused | refused | no schedule to hold |
  | SR OS | refused | a test not `continuous` | refused | refused | refused | both held: `admin-state` and `continuous` are two settings |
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
  age-out when it switches a probe off, and does not refuse.

  *Device checks.* Not established from the documents. Until each check is made, the driver acts as stated.

  | Check | Family | Until then |
  | --- | --- | --- |
  | What the configuration holds after `start-time after` and `random`: the words or the resolved time | IOS XE | the words raise; a time reads as `AT_TIME` |
  | What it holds for a time without a date | IOS XE, Comware 7, VRP | a date that is printed is reported |
  | Whether a default `life` is printed | IOS XE | a schedule without `life` reads 3600, the documented default |
  | What `life 0` means | OneOS6 | a held 0 makes the read raise; it cannot be written |
  | Whether `recurring` repeats every day | Comware 7 | read and written as *daily*, marked `unverified:` |
  | What is held after `start delay` | VRP | the words raise |
  | Whether `start now` with a `frequency` and no `end` runs until it is stopped | VRP | read as no end, marked `unverified:` |
  | What a write does when its start time has passed | IOS XE, OneOS6, Comware 7, VRP | sent; the device's answer is the outcome. VRP's document says that the time must be later than the device's own |
  | What is held for a probe whose lifetime has ended | IOS XE, OneOS6, Comware 7, VRP | read from the configuration as it stands |
  | Which result is shown after a single run | Comware 7, VRP, Junos OS, SR OS | what the device reports, otherwise `NO_RESULT` |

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

  So a test waits for the first verdict of such a probe, and does not wait for it to change.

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
migration and no breaking entry. All of it ships in 0.14.0, and the `[Unreleased]` changelog entries are
edited in place.

- **Reference drivers.** All 8 router drivers implement both items before the `feat:` PR merges.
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
| `interval_s: int` | `docs/proposals/2026-12-04-managed-router-scope.md`, P12 | P2 | It has no true value for a probe that runs once |

## Reviewer questions

0. **Neutrality.** Vendor and product names appear only in Neutrality evidence.
1. **Recorded decisions.** See "Decisions reopened".
2. **Vendor neutrality.** All eight reviewed families are graded, setting by setting.
3. **Placement ladder.** Rung 5, on unreleased text. No member and no capability is added.
4. **Correct home.** `testprotocols`: configuration the device holds.
5. **Overlap with capability protocols.** None. `WeeklySchedule` is another shape (P1).
6. **Overlap with operations.** None reads a probe.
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
6. Switching off a probe that holds a schedule of its own is refused.

## Open points for the maintainer

1. **Switching off with the default schedule in the record.** The text follows point 6 above: the write is
   refused while the device holds a schedule that would be lost, also where the record states the default. But
   a write states the whole schedule, so that caller did ask for it to go, and the driver-rules proposal (P1,
   item 3) gives no ground to refuse. *Recommendation*: refuse only where the record itself states a schedule
   the family cannot keep. `replace(found, enabled=False)` is then still refused.
2. **The schedule of a probe that is off.** Where the device holds none, it reads as the default record.
   The alternative is `ProbeSchedule | None`, which every reader of a running probe would have to handle.
   *Recommendation*: keep the default; `enabled` already says that nothing is scheduled.
3. **The daily repeat on the second family.** Two families document a repeat. One says "every day"; the
   document of the other does not state the period. *Recommendation*: map it to *daily*, marked
   `unverified:`. If the device check shows another period, the field rests on one family and
   is taken up again.
4. **A write of exactly what is held sends nothing.** Otherwise writing back a probe that runs once would run
   it again. The caller then starts it again by removing and writing it. *Recommendation*: keep.

## Device checks

The checks are listed with their families under Neutrality evidence of P1. None is a condition of the
proposal. Each states what the driver does until it is made. They ask what a device holds after a delayed or
random start, after a time without a date and after a lifetime has ended, whether one family's repeat is
daily, and which result is shown after a single run.
