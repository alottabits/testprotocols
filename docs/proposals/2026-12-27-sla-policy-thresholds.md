# Proposal: an SLA policy that says what the device judges a path by

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `sla-policy-thresholds` — maintainer-originated: a test that reads or writes an SLA policy can tell a threshold of the device from no threshold at all, and sees each further condition of the policy, before 0.14.0 |
| Round | 3 |
| Status | `accepted with conditions` |

## Summary

`SLAPolicy` holds a maximum latency, jitter and loss. Each is a plain `float` with a default: 150 ms, 30 ms
and 10 %. Two things are wrong with that. On several families a policy may hold only some of the three, and the record
cannot say so. And some families judge a path by more than these three, which no read shows.

| Item | Record or rule | Change | Mechanism |
| --- | --- | --- | --- |
| P1 | `SLAPolicy` | the three thresholds may be `None`, the new default; a threshold on the voice-quality score; three more conditions, each an optional field; what no field states is named in `unreported_conditions` | deprecate, changed at once |
| P2 | `UplinkSelectionRule` | an optional field for what happens where no path meets the policy | defaulted field |
| P3 | the driver-facing rules | device text is only a signal in a read; a condition a test needs gets a field | extend |

The text of round 1 had one item and a "Design delta". Both are folded into the items below.

## Decisions of the maintainer

Of 2026-12-27:

1. The need is solved before 0.14.0. `None` in a threshold means "the policy states no such threshold", and it is the
   default.
2. A family whose classes are fixed refuses `get_sla_policies` whole, as it refuses both writes.
3. The voice-quality threshold is added now.
4. Nothing the device holds is hidden from the test author.

Of 2026-12-28:

5. Every condition whose meaning is clearly documented gets an optional field with a neutral name, although one family
   holds it. This is a stated exception to the bar of two families for a new field (P1, *The bar*).
6. A condition without a clear meaning stays in `unreported_conditions`. The read shows it, and an update keeps it. A
   request that leaves out a held one is refused per value, naming it. The way out is to remove the whole policy. No
   write accepts device words that a test wrote.
7. Two general rules go to `docs/archetypes/README.md` (P3).
8. `UplinkSelectionRule` gets an optional field for what happens where no path meets the policy (P2). Its values are
   drop and best path. "Any path" is no value: the one family with the setting holds no such switch, so it would be a
   second word for a rule that holds none.
9. A field a request leaves out means "none", in the policy and in this field of the rule alike. A 0.13.0 call that
   updates an object without stating a held condition takes the condition away (P1, P2, *Mechanism*).
10. A selected measure that no document names is reported in `unreported_conditions`; the read does not raise.
11. The names `use_remote_status`, `when_no_path_meets` and `UnmetPolicyAction`.

Everything else is proposed here.

### P1 — model `SLAPolicy`: thresholds that may be absent, and the further conditions

- **Item**: P1, model (`SLAPolicy`, with `PathMeasure`, `BestPathFallback`, `ProbeLimit`, `ProbeThresholds` and
  `UtilizationThresholds`), and the docstrings of `SdwanPolicyManager.configure_sla_policy`, `remove_sla_policy` and
  `get_sla_policies`.
- **Need**:
  - *A test that reads a policy.* A policy holds a latency threshold only. The driver reports 30 ms of jitter
    and 10 % of loss as well. The test then expects a failover at 12 % loss that the device never makes.
  - *A test that writes a policy.* `SLAPolicy("voice", max_latency_ms=100)` also writes 30 ms and 10 %. The
    caller did not choose them, and nothing tells the caller. A policy for latency alone cannot be written.
  - *A driver that follows the rules.* "Nothing derived" (`docs/archetypes/README.md`) forbids the made-up
    figure, so the driver raises. One policy without a jitter threshold then makes `get_sla_policies`
    unreadable for every policy on the device.
  - *A test on a policy with a further condition.* The device moves traffic because a separate probe fails, or because
    the other end reports a breach. The three thresholds are all met, so the read gives the test no reason for the
    move, and the test cannot set the condition either.

  Checked, and why each fails: a driver cannot solve it, since the record requires a figure and has no place for a
  condition. `UplinkSelectionRule.performance_class=None` means that a rule uses no policy, not that a policy lacks a
  threshold. No other member reads or writes the thresholds, and no `testoperations` function uses them.
- **Proposed design**: the released names and their order stay. Every new field is keyword-only.

  ```python
  from dataclasses import dataclass, field
  from enum import StrEnum

  class PathMeasure(StrEnum):
      LATENCY = "latency"
      JITTER = "jitter"
      LOSS = "loss"

  @dataclass(frozen=True)
  class BestPathFallback:
      criteria: tuple[PathMeasure, ...]  # in the order they are applied; one to three, none twice
      latency_tolerance_ms: float | None = None  # milliseconds; None: no such tolerance
      jitter_tolerance_ms: float | None = None  # milliseconds; None: no such tolerance
      loss_tolerance_percent: float | None = None  # percentage points; None: no such tolerance

  @dataclass(frozen=True)
  class ProbeLimit:
      maximum: float  # in the unit of the field that holds it
      probe: str  # the name of the probe that measures the figure

  @dataclass(frozen=True, kw_only=True)
  class ProbeThresholds:
      max_latency_ms: ProbeLimit | None = None
      max_jitter_ms: ProbeLimit | None = None
      max_loss_percent: ProbeLimit | None = None
      max_dns_failure_percent: ProbeLimit | None = None
      max_connection_failure_percent: ProbeLimit | None = None

  @dataclass(frozen=True, kw_only=True)
  class UtilizationThresholds:
      max_circuit_percent: float | None = None
      max_flows_percent: float | None = None
      max_cpu_percent: float | None = None
      max_memory_percent: float | None = None
      max_disk_percent: float | None = None

  @dataclass
  class SLAPolicy:
      name: str
      max_latency_ms: float | None = None  # milliseconds; None: no such threshold
      max_jitter_ms: float | None = None  # milliseconds; None: no such threshold
      max_loss_percent: float | None = None  # 0 to 100; None: no such threshold
      min_mos: float | None = field(default=None, kw_only=True)  # 1 to 5, a minimum; None: none
      use_remote_status: bool = field(default=False, kw_only=True)
      probe_thresholds: ProbeThresholds | None = field(default=None, kw_only=True)
      best_path_fallback: BestPathFallback | None = field(default=None, kw_only=True)
      utilization_thresholds: UtilizationThresholds | None = field(default=None, kw_only=True)
      unreported_conditions: tuple[str, ...] = field(default=(), kw_only=True)  # () = none
  ```

  *Docstring of `SLAPolicy`*, **added** after the paragraph on the key:

  > ``None`` in a threshold means that the policy states no such threshold: the device does not judge a path
  > by that measure for this policy. ``0`` is a threshold like any other and never means "none". Latency and
  > jitter are in milliseconds, 0 or more. Loss is a percentage from 0 to 100, so ``1`` is one percent. *min_mos* is a
  > minimum, where the other three are maxima: a path whose voice-quality score (Mean Opinion Score, MOS) is below it
  > does not meet the policy. The score runs from 1 to 5, 5 the best.
  >
  > *use_remote_status*: ``True`` means that the device also judges a path by the SLA status the other end reports.
  > ``False`` means that it does not. It is a setting, not the status itself.
  >
  > *probe_thresholds*: limits on what a separate probe measures, beside the device's own measurement of the path.
  > *best_path_fallback*: how the device picks a path where none meets the policy. It takes effect for a rule whose
  > *when_no_path_meets* is ``UnmetPolicyAction.BEST_PATH`` (``UplinkSelectionRule``). *utilization_thresholds*:
  > limits above which the device raises an incident. They steer no traffic. ``None`` in any of the three, or in one
  > limit of *probe_thresholds* or *utilization_thresholds*, means that the policy holds no such condition in a form
  > the field can state. Where it holds one in another form, *unreported_conditions* has a word for it. So "none held"
  > is ``None`` with no word for that condition. *use_remote_status* has no other form: ``False`` always means "not
  > held".
  >
  > *unreported_conditions* names each condition of the policy that no field states, or that its field cannot state in
  > full, in the device's own words and with its value (``app_round_trip=100``, not ``app_round_trip``). The words are
  > sorted, so two reads of one policy are equal. The empty tuple means that
  > the fields are the whole policy. The words are a signal for the reader and no input ("Device text is a signal",
  > ``docs/archetypes/README.md``). They are no part of the key, and they are not *unreported_matches* of the rule
  > records: they say how the device judges or picks a path, not which traffic is meant. How the device measures a path is no
  > condition: the driver's docstring names such a setting.
  >
  > A figure outside its limits, or one that is not a finite number, is a caller error (``ValueError``). So is an
  > empty ``ProbeThresholds()`` or ``UtilizationThresholds()``: a request without such a
  > limit gives ``None``.

  *Docstring of `BestPathFallback`*:

  > How the device picks a path where no path meets the policy. *criteria* names the measures in the order the device
  > applies them. It holds at least one, and none twice: anything else is a caller error (``ValueError``). A tolerance
  > widens "best": each path whose figure lies within it of the best figure counts as equally good. With a latency
  > tolerance of 10 and a best path at 110 ms, every path up to 120 ms is as good. Latency and jitter tolerances are
  > in milliseconds, 0 or more. The loss tolerance is in percentage points, 0 to 100: with ``1`` and a best path at
  > 2 %, a path at 3 % is as good. ``None`` means that the policy states no such tolerance.

  *Docstring of `ProbeLimit` and `ProbeThresholds`*:

  > A limit on one figure of one probe. *maximum* is in the unit of the field that holds the limit: milliseconds from
  > 0 for latency and jitter, a percentage from 0 to 100 for loss and for the two failure rates. *probe* is the
  > probe's name, as the device lists it, and never the device's internal number. It is the same name ``ProbeConfig``
  > has where the device class also manages its probes. An empty name is a caller error. What the figure covers
  > follows from the probe: the latency of an echo probe is a round trip. Each limit names its own probe, and two
  > limits may name different ones. *max_dns_failure_percent* is the share of name lookups that fail,
  > *max_connection_failure_percent* the share of connections that cannot be set up.

  *Docstring of `UtilizationThresholds`*:

  > Limits on how busy the device and its circuits are, each a percentage from 0 to 100: the circuit, the concurrent
  > flows, the processor, the memory and the disk. Above a limit the device raises an incident. No limit here moves
  > traffic, and a rule that uses the policy does not fail over on it.

  *Docstring of `configure_sla_policy`*, **added**:

  > The record is complete: after the write the policy holds the thresholds and conditions given and no others. A
  > field given as ``None``, or ``False`` for *use_remote_status*, takes away what the policy held there. It never
  > means "leave as it is" ("``None`` in a request", ``docs/archetypes/README.md``). A family that has no such
  > threshold or condition refuses a value per value (``NotSupportedError``), naming the field, and its read reports
  > ``None`` or ``False``. A family that cannot hold a policy without a given threshold, or without any, refuses
  > ``None`` in the same way. All refusals come before anything is sent. The driver never writes a figure in the place
  > of ``None``, neither a large one nor the device's own default.
  >
  > *unreported_conditions* is no input. The words of the request must be those of the held policy, and the conditions
  > then stay as they are. A request that leaves a held word out is refused per value, naming the word, since the
  > condition could not be put back; ``remove_sla_policy`` is the way out, which takes the policy whole. A word the
  > held policy does not carry is refused per value too, and so is any word for a policy the device does not hold. A
  > field whose held form is among the words stays ``None`` in the request, as it was read, and the condition stays; a
  > value for it is refused per value, naming both. To change one threshold
  > and keep the rest, a caller writes the policy it read with that threshold replaced (``dataclasses.replace``).
  >
  > A probe the device does not hold is a ``KeyError``, naming it. The member creates no probe. A name that two held
  > probes answer to is refused per value, naming them, save where the held limit names one of them already: that one
  > stays.

  *Docstring of `remove_sla_policy`*, **added**:

  > The policy goes whole, its *unreported_conditions* included. These cannot be written back:
  > ``configure_sla_policy`` accepts no word that the held policy does not carry.

  *Docstring of `get_sla_policies`*, **replaced**: "thresholds as the product stores them" becomes "the thresholds and
  conditions the product applies, in the units of ``SLAPolicy``, and ``None`` for one the policy does not state".
  **Added**:

  > A figure the device stores but does not apply reads ``None``. Where the device applies a threshold and
  > does not publish the figure, ``None`` would be false: the read raises the no-acknowledgement error,
  > naming the policy and the field. ``None`` is read also where the family has no such threshold or condition, and
  > for a further condition held in a form its field cannot state, which has a word in *unreported_conditions*.
  >
  > A family whose classes are fixed, so that both writes are refused whole, refuses this read whole too
  > (``NotSupportedError``): ``[]`` would say that no class steers the traffic.

  **1. The default of the three thresholds.** Three choices were compared.

  | Default | `SLAPolicy("voice", max_latency_ms=100)` | For | Against |
  | --- | --- | --- | --- |
  | `None` (decided) | latency only | the record says what the caller said | a 0.13.0 caller that omits a figure gets another policy, without an error |
  | 150 / 30 / 10, as today | latency 100, jitter 30, loss 10 | nothing changes for a caller | figures nobody chose reach the device; a driver that forgets a field reports them as the device's |
  | none: all three required | `TypeError` | the omission is loud | each caller writes three arguments, also for one threshold |

  No page read for this proposal gives the present figures as a family's default. Keeping them also keeps the defect
  in reads: a driver that leaves a field out reports 10 % loss again, and no check sees it.

  **2. What a 0.13.0 caller must do.** Two calls behave differently.

  - *A caller that omits a threshold.* Its policy no longer holds it, so traffic may stay on a path that failed over
    before. The migration keeps the old behaviour exactly:

    ```python
    # 0.13.0: SLAPolicy("voice")
    SLAPolicy("voice", max_latency_ms=150.0, max_jitter_ms=30.0, max_loss_percent=10.0)
    ```

  - *A caller that updates a policy which holds more than the three thresholds.* In 0.13.0 the update kept the rest
    without saying so. Now it takes away a held `min_mos`, remote status, probe limit, fallback and utilization limit
    that the call does not state, and it is refused where the policy holds a condition only `unreported_conditions`
    names. The migration builds the write from the read:

    ```python
    found = next(p for p in sdwan.get_sla_policies() if p.name == "voice")
    sdwan.configure_sla_policy(dataclasses.replace(found, max_latency_ms=100.0))
    ```

  A caller that passes all three figures, for a policy with nothing else, writes the same policy as before. Code that
  reads a threshold must handle `None`: a type checker reports each comparison or conversion, and at run time
  `int(None)` and `x > None` raise `TypeError`. A driver that converts the three figures fails in the same loud way
  until it is updated.

  **3. What a write does.**

  | Request | Result |
  | --- | --- |
  | some thresholds `None` | the policy holds the others only, or the family refuses `None` per value |
  | an update, a held threshold or condition now `None` or `False` | it is removed |
  | no threshold and no condition at all | sent where the interface has a form for it; refused per value on a family that has none. It is no caller error, since at least one family's interface has a form |
  | `0` | the figure 0 is sent where the interface has a form for it, and the device decides; it never becomes "none" |
  | a figure outside a range that only the family's guide states | sent, and the device decides |
  | a fraction, where the family takes whole numbers | refused per value, as today |
  | a tolerance for a measure that *criteria* does not name | sent, and the device decides: no page forbids it |
  | *criteria* empty, or one measure twice; an empty group; an empty probe name | caller error (`ValueError`) |
  | the held words of `unreported_conditions`, unchanged | the conditions stay |
  | a held word left out, or a word not held | refused per value, naming the word |
  | any policy, on a family whose classes are fixed | the member is refused whole, as today |

  All refusals come before any write, a caller error before a per-value refusal. A rejection by the device is a
  rejection error, as today ("Write outcome").

  **4. What the read says.** `None` is not "the device did not say". A driver returns it only where the family's
  documentation shows the form of an absent threshold: a field left out, a `null`, or a measure that is not selected.
  For a threshold on latency, jitter, loss or the score, a form the driver does not know raises the no-acknowledgement
  error, naming the field. A further condition in such a form is a word of `unreported_conditions`, and its field reads
  `None`: "no such condition in a form this field states". One odd fallback or probe limit then does not make every
  policy of the device unreadable, and the word keeps it visible. A test reads "none held" from `None` only where no
  word stands for that condition. A write followed by the read gives the same record.

  **5. The other places that use the thresholds.**

  - `UplinkSelectionRule.performance_class` names a policy by its key and does not change. A rule whose policy states
    only latency fails over on latency only. A rule never fails over on quality where its policy states none of the
    four thresholds, no probe limit and no remote status, and `unreported_conditions` is `()`.
    `utilization_thresholds` and `best_path_fallback` cause no failover. The rule still names the policy, and the read
    reports the name, not `None`.
  - `LinkHealthReport.sla_compliant` does not change. It is the device's own verdict, and a driver does not
    work it out from the thresholds. A test that compares measured figures with a policy skips a threshold
    that is `None`; it counts neither as met nor as breached.
  - `testoperations`: no function reads or builds an `SLAPolicy`.

  **6. The bar.** `docs/archetypes/README.md`, "The evidence bar", asks two reviewed families for a new field.
  `min_mos` meets it. `use_remote_status`, `probe_thresholds`, `best_path_fallback` and `utilization_thresholds` are
  each documented by one family. They are the exception the maintainer stated on 2026-12-28. The reason: without a
  field the policy has a condition a test can see and not set, and the alternative, a write that takes the device's
  words from a test, is ruled out. The exception covers these fields and the values of P2. It does not change the bar.
  A dated sentence under "The evidence bar" cites this proposal, so that a later review finds the ground.

  **7. What gets no field.** A condition whose meaning no page settles stays a word. Today that is one family's limits
  on application measurements, which it holds twice, as a hard and a soft limit, without a page that says how the two
  differ. When a later release gives a condition a field, its word stays beside the field for the deprecation period,
  as "Match conditions" says for a rule. The conditions that get a field here were never released as words, so no word
  stays for them.
- **Mechanism**: `deprecate`
  Three released fields are retyped and get a new default, without a period. The five new fields and
  `unreported_conditions` are defaulted fields (rung 3), which cost no driver a change to compile. Their defaults do
  change what a released call does, so each step has its ground:

  1. *The type of the three: the no-period exception* (`docs/architecture/precise-types-design.md`). First condition:
     a reviewed family reports no value, shown below for a policy that leaves a threshold out. Second condition: no
     form of the released field can be kept. A second field beside it would leave the old one reporting 150, 30 or 10,
     which is the false figure itself.
  2. *The default of the three: "Change at once"* (`docs/proposals/README.md`). An omitted argument has one meaning.
     It cannot stand for 150 ms and for "no threshold" at the same time, and the record cannot see whether the caller
     omitted it. This is not a case of the no-period exception. It is recorded as a departure by maintainer decision,
     as the default of `ShapingRule.priority` was.
  3. *The defaults of the five new fields: "Change at once", the same ground.* An omitted field cannot mean "none", as
     the read reports it, and "as held", as 0.13.0 behaved. The rule of 2026-12-11 on released records
     (`RedundancyGroup`) says that a hand-built record must not take held settings away silently through defaults.
     Three ways were compared. Required fields would break every released construction, also for the families that
     hold none of the conditions. "Makes no statement" as the meaning of `None` would give one record two rules, since
     `None` in a threshold removes. So the defaults stay, and this is a second departure to record beside the first.
     Decided by the maintainer on 2026-12-28.
  4. *`unreported_conditions`.* A released call that updates a policy with such a condition is refused instead of
     keeping it unseen. The refusal is loud and nothing is lost.

  *Consumer check.* The consumers and example drivers at hand were searched on 2026-12-27; users of the published
  package cannot be. None of those searched writes a policy with an omitted threshold. The one test suite that writes
  policies states all three figures, on a family that holds none of the further conditions, so step 3 takes nothing
  away there. One driver fills the record's default into a threshold its product left out, and its unit test expects
  that; both change. That driver and the test code beside it convert the figures with `int()`, which fails on `None`
  until they handle it.

  No lower rung fits: `None` is not a value of the released type.
- **Placement**: promote — `testprotocols.models.wan_edge`, `testprotocols.sdwan_policy_manager`.
- **Affected**:
  - `SLAPolicy`, the five new types, and the docstrings of `configure_sla_policy`, `remove_sla_policy` and
    `get_sla_policies`. No signature changes.
  - Every driver that implements `SdwanPolicyManager`, on an SD-WAN appliance or on a managed WAN edge router.
  - `CHANGELOG.md`: *Breaking for driver authors*, with both migrations above, which are for callers too, and the
    refused `get_sla_policies` on a family with fixed classes for the callers of that read. `DEPRECATIONS.md`: no row,
    since nothing is kept for a period.
  - `docs/archetypes/README.md`: the paragraph "Conditions of an SLA policy" (P3).
  - `docs/architecture/precise-types-design.md`: one more instance of the exception, and the departures.
  - `docs/architecture/typed-path-steering-protocol-design.md`: the decision "Performance class = `SLAPolicy`
    referenced by name" stands. A dated note adds that a threshold may be absent and names the further conditions, and
    the row "performance-class failover" gets each family's form.
  - `docs/architecture/sdwan-appliance-protocol-design.md`: a dated note, and `get_sla_policies` in the row of
    "Unsupported cells" that holds the two SLA writes.
  - `docs/architecture/managed-router-protocol-design.md`: a dated note. A tier driver builds the policy from probes
    and tracks. What its track judges beyond the fields goes to `unreported_conditions`.
  - `GAPS.md`: two lines. The score behind `min_mos` is worked out with a codec the family chooses, so one figure can
    be a different bar on two families. And the application limits of one family wait for a page that tells hard from
    soft.
- **Neutrality evidence**: the five reviewed SD-WAN appliance families
  (`docs/architecture/sdwan-appliance-protocol-design.md`).

  *May one of the three thresholds be left out?*

  | Family | May a threshold be left out? | What the device then does | What the interface prints for it |
  | --- | --- | --- | --- |
  | Meraki MX | **yes**, each of the three [1] | ignores that measure [1] | unverified: `null` or no field. Create and update accept `null` [2] |
  | Catalyst SD-WAN | **yes**, each of the three [3][4] | "There are no default values" [3]; that the measure is then ignored is unverified | no field, by the vendor's own client library [4]; unverified on a device |
  | FortiGate | **yes**, by the measures selected; the figure itself always has a value [5] | judges by the selected measures only [5] | the figure, also where the measure is not selected; the selection says which apply [5] |
  | Prisma SD-WAN | **yes**, by the schema [6]; the guide adds each measure by hand [7] | unverified | unverified: `null` or no field |
  | Arista SD-WAN (VeloCloud) | **no such policy**: the classes are fixed [8] | — | latency thresholds for quality scores only [9] |

  *The further fields.* "Refused" is a value refused per value; the read then gives `None`, or `False` for
  `use_remote_status`. Arista SD-WAN (VeloCloud) refuses all three members whole, so it has no column.

  | Field | Meraki MX | Catalyst SD-WAN | FortiGate | Prisma SD-WAN |
  | --- | --- | --- | --- | --- |
  | `min_mos` | refused | refused | read and written, 1.0 to 5.0, a decimal [5] | read and written, 1 to 5, whole numbers [6][7] |
  | `use_remote_status` | refused | refused | read and written: `remote` in the selection [5] | refused |
  | `probe_thresholds` | refused | refused | refused | read and written, whole numbers [7][15] |
  | `best_path_fallback` | refused | read and written, whole numbers [4][11] | refused | refused |
  | `utilization_thresholds` | refused | refused | refused | read and written, whole numbers [7][13][15] |
  | `unreported_conditions` | `()` | `()`, save a fallback in a form no page shows | `()`, save a selected word outside the documented five | the application limits |

  *Meraki MX.* The guide says of each field that it "may also be left blank to ignore" latency, jitter or
  loss. In the API only `name` is required, and the three figures are whole numbers marked as nullable in both
  requests. A driver sends `null` on a create as well as on an update, since the documents do not say whether a field
  left out of an update keeps the held figure. Three `null` are sent, and the device answers; that it accepts them is
  unverified. By the fields of its schema a class holds nothing else.

  *Catalyst SD-WAN, the three.* The command reference shows a class with a latency of 50 and no other threshold. The
  vendor's client library and its published data model both mark all three as optional; the data model describes a
  class as a maximum jitter, latency, loss "or a combination of these values". A threshold given as `None` is taken
  out of the class, and three `None` are sent; whether a class may hold none is unverified. A field that is present
  without a figure makes the read raise. Latency starts at 0 in the command reference and at 1 in the library and the
  guide [11], so a write of 0 is for the device to settle. The monitoring read prints 0 for all three on a built-in
  class that takes every tunnel [10]. That 0 cannot be told from a figure, so the driver reads the configured class.
  The probe class of an SLA class says how the path is measured and is no condition.

  *Catalyst SD-WAN, the fallback.* The guide documents "Fallback Best Tunnel" of a class [11]: the Manager "uses best
  of worst (BOW) to find a best tunnel when no tunnel meets any of the SLA class requirements".

  - *Criteria.* The menu lists "None" and fifteen entries: one, two or three of latency, loss and jitter in a chosen
    order, none twice. The client library has the same fifteen words, requires the field, and has no word for "None"
    [4]. So a fallback without a measure has no documented form: an empty *criteria* is a caller error, and what the
    Manager stores for the menu entry "None" is a device check. A held fallback without a measure, or with another
    word, is a word of `unreported_conditions`, and `best_path_fallback` reads `None` (part 4).
  - *Tolerance.* The guide's "variance", in ms, ms and %. Its formula for latency is "(best_latency, best_latency +
    latency_variance)", with the example 110 ms to 120 ms for 10 ms. For loss the example is 2 % to 3 % for 1 %, so
    the figure is in percentage points. The library takes 1 to 1000 ms and 0 to 100 %.
  - *Order.* The guide speaks of a "criteria sequence". Its examples use one measure each. That the second measure
    decides between paths the first leaves equal is inferred: a device check.
  - *A tolerance for a measure that is not chosen.* The guide speaks of the variance "for the selected criteria". One
    helper of the library refuses another; the model itself does not. It is sent.

  *FortiGate.* Each SLA target has a latency, a jitter and a loss threshold with a default (5 ms, 5 ms, 0 %), and
  `link-cost-factor`, the "criteria on which to base link selection", by default those three. A published
  configuration selects latency alone. So `None` is written by leaving the measure out of the selection, and read from
  the selection, never from the figure. A write that leaves only the figure out gives the device's strict default,
  which is the opposite of "none". The selection is always written together with the figures. A stored figure that is
  no longer selected stays stored and reads `None`. A target that states no selection has the documented default, the
  three measures. The score threshold is `mos` in the selection and `mos-threshold`. The fifth documented word is
  `remote`, "Select link based on available remote SLA status": `use_remote_status`.

  Whether the selection may be empty is unverified. Until a device shows it, a request that selects nothing is refused
  per value, and a held empty selection makes the read raise, naming the health check. A target that selects `remote`
  alone is an ordinary policy. A word outside the five is reported in `unreported_conditions` and stays in the
  selection on an update. The defaults are cited from the 7.6.2 reference, the same operating system; the 7.4
  reference lists the settings without their table. A health check also has alert and warning thresholds for latency,
  jitter and loss. They belong to the check and not to its SLA target, and the reference ties them to no steering, so
  the driver's docstring names them.

  *Prisma SD-WAN, the link quality.* The thresholds of a profile are whole numbers, none marked as required. The guide
  gives ranges of 1 to 500 ms, 1 to 100 ms and 1 to 20 %. The schema states none, and the controller has an error for
  each of the three, so 0 and any other figure is sent. The API names the error
  `PERFMGMT_NON_EMPTY_THREHOLDS_EXPECTED` (its spelling), which suggests that a profile without any threshold is
  rejected; no page explains it. So a request that states no field and no word is refused per value. A profile of any
  one condition is a policy: the command reference prints one that holds utilization limits only [14].

  *Prisma SD-WAN, reading the score.* The page of the list call does not show `min_mos`. The page of the query call
  does, for each profile in its reply [6]. So the driver takes the names of the profiles from the list and their
  thresholds from the query, and follows the reply's `next_query` through every page. A profile that the list names
  and the query does not return makes the read raise the no-acknowledgement error, naming it. So no held score reads
  `None`, and an update never removes a score the driver could not read. The query takes a profile as its body;
  whether its `name` narrows the reply is a device check, and the comparison with the list holds either way.

  *Prisma SD-WAN, the probe limits.* The schema holds five: latency, jitter, packet loss, DNS transaction failure and
  initialization failure, each a whole number `value` and a `probe_config_id` [15]. The guide gives the units: ms
  for latency and jitter, % for loss and the two failure rates [7]. It says of the initialization failure rate, for
  application metrics, that it is "the percentage of TCP 3-way handshake failures". A breach moves traffic under "Move
  Flows Forced" [13].

  - *Naming the probe.* A probe has an `id` and a required `name` [15]. The driver resolves one to the other through
    "Get ProbeConfigList (v2.1)". No page says that a name is unique, so the docstring settles two probes of one name.
    A held limit without a probe, or with an `id` that the list does not hold, is a word of `unreported_conditions`,
    and that limit reads `None` (part 4).
  - *Transaction times.* For a DNS or HTTP probe the guide names a "Transaction Time", 1 to 500 ms, where it names a
    latency for an ICMP probe. The schema has no field for it. That it is stored as `latency` is inferred: a device
    check. The docstring is true either way, since the probe says what is timed.
  - *Combinations.* The controller has errors for a probe of the wrong protocol and for groups that exclude each other
    (`PERFMGMT_INVALID_CONFIG_PROTOCOL_IN_THRESHOLD_PROFILE`,
    `PERFMGMT_MUTUALLY_EXCLUSIVE_THRESHOLD_PARAMETERS_PRESENT`). No page says which, so they are sent and the device
    decides.

  *Prisma SD-WAN, the utilization limits.* Circuit, concurrent flows, CPU, memory and disk, each 1 to 100 % in the
  guide [7]. They serve the rule type "System Health", whose one action is "Create Incident" [13]. No page says what
  the percentages of the circuit and of the flows are taken from.

  *Prisma SD-WAN, the application limits.* `hard_limit_app_metrics` and `soft_limit_app_metrics` each hold three:
  initialization failure rate, round trip and UDP response time [15]. The guide explains each measure [7]. The guide's
  performance-policy pages, the command reference and the schema do not say how hard and soft differ. So they stay
  words, each with its block and its figure. *Device check*: save one application limit in the controller's own page,
  and read which block holds it.

  *Prisma SD-WAN, the create.* The page of the create shows only the link-quality and application thresholds. The
  create lists the errors of the score, the probe, the circuit, the flow and the system thresholds. That it takes them
  is inferred: a device check. A removal has an error for a profile in use (`PERFMGMT_THRESHOLD_PROFILE_IN_USE`): it
  is sent, and a rejection is reported as one.

  *Arista SD-WAN (VeloCloud).* The recorded decision stands: configurable latency thresholds serve the quality
  score and "mean something else" (`sdwan-appliance-protocol-design.md`, cross-vendor review). They are no SLA
  policy. `None` for jitter and loss would also be false here. The vendor's guide says of the score that "all
  metrics are better than the objective thresholds", so thresholds exist that the interface does not publish. The
  thresholds for quality scores rest on the Orchestrator Portal API Guide alone.

  *Managed routers.* `WanEdgeRouterDevice` composes the same capability from probes and tracks. No reviewed
  driver implements it there, and no page was read for it. The meaning is the same: a measure the probe does
  not judge is `None`, and a further value is refused per value where the family has no form for it.

  *Documents*, read on 2026-12-27 and 2026-12-28 or from copies saved this month. P2 cites them too.

  1. Meraki, *MX Load Balancing and Flow Preferences*, "VPN Traffic and Custom Performance Classes".
  2. Meraki Dashboard API v1, "Add a custom performance class for an MX network" and "Update a custom
     performance class for an MX network". The schemas of the replies do not mark the figures as nullable.
  3. Cisco IOS XE Catalyst SD-WAN command reference, "Configuration Commands", `sla-class`.
  4. Cisco, `cisco-catalyst-wan-sdk`, models `SLAClassListEntry` and `FallbackBestTunnel`; Cisco *Network as Code*,
     SD-WAN data model, "SLA class". Neither replaces the schema of the Manager API for a class, which was not found.
  5. FortiOS 7.4.0 and 7.6.2 CLI Reference, `config system sdwan`, `config health-check`, `config sla`. The
     latency-only target: Fortinet Community, "Technical Tip: How to configure SD-WAN ADVPN 2.0 with iBGP on
     loopbacks (Hub-and-Spoke, 3 sites)".
  6. Prisma SD-WAN API, "Update a Threshold Profile (v2.1)" and "Queries db for limit number of tenant level threshold
     profiles that match query params. (v2.1)", schema `LQMThresholdConfigV2N1`. The pages of the create and of the
     list do not show `min_mos`.
  7. Prisma SD-WAN Administration, "Add Performance Policy SLA".
  8. VeloCloud SD-WAN 6.0 Administration Guide, "Configure Business Policy", as cited in
     `docs/architecture/sdwan-appliance-protocol-design.md`. The page could not be opened again.
  9. VeloCloud SD-WAN 6.1 Orchestrator Portal API Guide, `qoe_object`: `latency` with `yellow` and `red` for
     voice, video and transactional traffic, and no jitter or loss. The quoted sentence on the score is from
     the VMware SD-WAN Administration Guide, seen in a search extract only.
  10. Catalyst SD-WAN Manager API 20.12, "Get SLA class list from device (Real Time)", the example reply.
  11. Cisco Catalyst SD-WAN Policies Configuration Guide, IOS XE Catalyst SD-WAN Release 17.x, "Application-Aware
      Routing": "Configure Best Tunnel Path", "Configure Variance for Best Tunnel Path", "Configure SLA class using
      classic policies", "Configure traffic rules using classic policies", "Default action of application-aware
      routing policy" and "Configure Application-Aware Routing Using CLIs".
  12. Cisco, Terraform provider for Catalyst SD-WAN, the Manager's schema of the application-priority traffic policy,
      `actions`, `slaClass`.
  13. Prisma SD-WAN Administration, "Prisma SD-WAN Performance Policy", "Performance Policy Default Behavior", "Add
      Performance Policy Rules" and "Move Flows".
  14. Prisma SD-WAN command reference, `dump performance-policy config threshold-profile`, the second example.
  15. Prisma SD-WAN API, schemas `PerfMgmtThresholdProfileV2N1`, `SyntheticProbeThresholds`,
      `SyntheticProbeThreshold`, `StaticAppMetricConfigV2N1`, `ProbeConfigV2N1`, `PerfMgmtAction` and
      `NetworkPolicyRuleV2N5`; "Create a new Threshold Profile (v2.1)", its errors.

  *Corpus impact*: four of the five families can hold a policy with a threshold left out, two hold `min_mos`, and one
  each holds the other four fields. They are fields, not members, so no member changes its place. `get_sla_policies`
  goes from five families to four, still a majority.

### P2 — model `UplinkSelectionRule`: what happens where no path meets the policy

- **Item**: P2, model (`UplinkSelectionRule`, with the enum `UnmetPolicyAction`).
- **Need**: a rule steers traffic by a policy, and no path meets that policy. One device sends the traffic anyway,
  another setting of the same device drops it, and a third picks the best of the bad paths. A test of a brownout
  expects one of the three and cannot see which the rule asks for. On the family that has the setting, the reference
  driver's read raises today over a rule that holds it, since the record cannot state it. And
  `SLAPolicy.best_path_fallback` (P1) does nothing until a rule asks for it. Checked: no other member has such a
  setting; `performance_class` names the policy only.
- **Proposed design**: one field, keyword-only, last.

  ```python
  class UnmetPolicyAction(StrEnum):
      DROP = "drop"
      BEST_PATH = "best-path"

  # on UplinkSelectionRule
  when_no_path_meets: UnmetPolicyAction | None = field(default=None, kw_only=True)
  ```

  *Docstring of `UnmetPolicyAction`*:

  > What a rule asks the device to do with its traffic while no path meets the rule's SLA policy. ``DROP``: drop it.
  > ``BEST_PATH``: use the path that the policy's *best_path_fallback* picks (``SLAPolicy``).

  *Docstring of `UplinkSelectionRule`*, **added**:

  > *when_no_path_meets* says what happens to the traffic where no path meets the policy *performance_class* names.
  > ``None``: the rule holds no such setting, and the device does what it does without one; the driver's docstring
  > names that where a document of the family states it. In a request ``None`` takes a held value away: it never means
  > "leave as it is" ("``None`` in a request", ``docs/archetypes/README.md``). A value without a *performance_class*
  > is a caller error (``ValueError``). A family that has no such setting refuses every value per value and reads
  > ``None``. The field is no part of the key.
  >
  > ``BEST_PATH`` for a policy without a *best_path_fallback* is sent: the fallback is a setting of another object,
  > and the driver neither adds it nor refuses in the device's place. A device that refuses the pair makes the call
  > raise a rejection error. The same holds for ``configure_sla_policy`` where it takes the fallback away from a
  > policy that a rule with ``BEST_PATH`` uses.

  **`None` has the meaning it has in P1.** What a request does not state is not held after the write, in the policy
  and in the rule. A field with "makes no statement" as its default would need a third value for "none held". On the
  one family with the setting that value is no switch of its own, so a rule written without it would read back with
  it. The cost is a released call: it builds the rule without the field, and it now takes a held "drop" away
  (*Mechanism*).

  **What a rule with `BEST_PATH` does over a policy without the fallback.** On the one family with the setting, the
  controller's own page refuses the choice. The contract does not make it a caller error: the rule record alone does
  not show what the policy holds. Nor does the driver refuse it, by "No side effects", 3: a write is sent whatever the
  state of a setting it depends on.
- **Mechanism**: `defaulted field`
  Rung 3. The default changes what a released call does, on the family with the setting only: a 0.13.0 call that writes
  a rule over a held "drop" or "best path" takes the setting away, and the traffic then uses any path. The ground is
  that of P1, *Mechanism*, 3, and it is recorded as a departure beside those: an omitted field cannot mean "none" and
  "as held" at once. Decided by the maintainer on 2026-12-28. *Migration*: build the write from the read
  (`dataclasses.replace`).
  The bar of two families is excepted as in P1 (*The bar*); the maintainer decided the field on 2026-12-28. No lower
  rung fits: a driver has no place in the record to report it.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`.
- **Affected**: `UplinkSelectionRule`; every driver of `set_uplink_selection` and `get_uplink_selection`;
  `CHANGELOG.md`, *Added* and, for the departure, beside the entries of P1, with the migration; `precise-types-design.md`, the departure;
  `typed-path-steering-protocol-design.md`, a dated note at "No `FailoverCriterion` enum",
  which stands: that enum would say when a rule fails over, this one what follows where nothing is left to fail over
  to. `GAPS.md`: one line, for the family whose performance policy rules are reported by no function (evidence below).
- **Neutrality evidence**: the documents are those of P1.

  | Family | Read | Write |
  | --- | --- | --- |
  | Catalyst SD-WAN | the two values; `None` for a rule with neither switch | the two values; `None` takes the switch off |
  | Meraki MX | `None` | refused per value |
  | FortiGate | `None` | refused per value |
  | Prisma SD-WAN | `None`: a rule names no policy | refused per value, as `performance_class` is |
  | Arista SD-WAN (VeloCloud) | `None`: a rule names no policy | refused per value, as `performance_class` is |

  *Catalyst SD-WAN.* The guide [11]: "If no tunnel matches the SLA, data traffic is sent through one of the available
  tunnels": `None`, a rule with neither switch, and the driver's docstring says so. "Click Strict/Drop to perform strict matching of the SLA class. If
  no data plane tunnel is available that satisfies the SLA criteria, traffic is dropped": `DROP`, `strict`. "Click
  Fallback to best path to select the best available tunnel to avoid a packet drop": `BEST_PATH`,
  `fallbackToBestPath`. The schema bars `strict` beside `fallbackToBestPath` [12], so the driver writes one and leaves
  the other out, and a held rule with both switched on makes the read raise. A switch held as `false` reads as not
  set; this is inferred.

  The best-path switch needs the fallback of the class. The guide: "You can select the Fallback to best path action
  only when the Fallback Best Tunnel option is enabled while defining a SLA class", and the Manager shows "SLA Class
  selected, does not have Fallback Best Tunnel enabled." This describes the Manager's page. Whether its API refuses
  the same pair, and what the device does if it does not, are device checks. A class's fallback has no documented
  effect on a rule without the switch. Other settings of a rule also act where the policy is not met: a backup color,
  a remote color with a restriction, a color group with a restriction. No field states them, and the read raises over
  a rule that holds one, as today.

  *Meraki MX.* The guide says that traffic "will fail over to the other uplink if performance does not meet the
  specified Performance class" [1]. It does not say what happens where neither uplink meets it.

  *FortiGate.* A rule in SLA mode assigns "interfaces a priority based on selected SLA settings", and `tie-break` is
  for "more than one meets the SLA" (`config service`, 7.6.2 [5]). No page read says what happens where no member
  meets it. *Device check*, for this family and for Meraki MX: breach the policy on every path and see where the
  traffic goes. If a document then states it, the driver's docstring names it.

  *Prisma SD-WAN.* The contract's rule is a rule of the network policy. It has no field for a threshold profile, so
  the driver reads `performance_class` as `None` and refuses a value. The profile is named by a rule of another
  policy, the performance policy, whose actions are `MOVE_FLOWS` and `MOVE_FLOWS_FORCED` among others [15]. There the
  guide does answer the question: with "Move Flows Forced", "if no better path is available, the NAT boundary is
  violated, and the best available path is selected to move the flows", and the default rules use the backup paths
  where no active path is compliant [13]. But that rule has its own match, order and actions. Reporting its action on
  a network rule would join two objects by a match the driver would have to work out ("Nothing derived"). So the
  family refuses the field. That no function reports the performance policy rules is the `GAPS.md` line.

  *Arista SD-WAN (VeloCloud).* The classes are fixed, and `performance_class` is refused already.

  *Corpus impact*: one of the five families. It is a field of a record whose members are core, and moves none of them.

### P3 — two driver-facing rules on device text

- **Item**: P3, `docs/archetypes/README.md`, "Driver-facing rules": two rules and one paragraph.
- **Need**: two records now report conditions in the device's own words. The first draft of this proposal let a write
  drop such a word, and nothing could put it back. A test could also have come to write such words, and would then
  have been written for one device. The maintainer's decision of 2026-12-28 settles both for every record. Checked:
  "Match conditions" says what a rule list does with such words. No rule says it in general.
- **Proposed design**: **added** after "Unrecognised word":

  > - **Device text is a signal.** Text in the device's own words that a read gives because no field states a
  >   condition (*unreported_matches*, *unreported_conditions*) tells the reader that the device holds something more.
  >   It is no input. No write creates or changes a condition from it, and no driver parses it. A write only compares
  >   it with what the device holds: to find the held rule it is part of ("Match conditions"), or to see that the
  >   caller knows what stays ("Conditions of an SLA policy"). Text the device does not hold is refused per value.
  >   Where a condition later gets a field and its word stays beside it for the deprecation period, the driver writes
  >   the field in the device's words and compares the texts; it does not read the word.
  >   *Why:* a test that writes device words works on one device only, and a mistake in such text cannot be told from
  >   a condition.
  > - **A condition a test needs has a field.** Where a test has to set, change or remove such a condition, the
  >   condition gets a field of its own, with a neutral name and one stated meaning, through a proposal. *Why:* only a
  >   field can be checked, refused per value and written back.

  **Added** to "Read and write reach", after "Match conditions":

  > *Conditions of an SLA policy.* `SLAPolicy.unreported_conditions` names, in the same form and with its value, each
  > condition of a policy that no field states. The words are no part of the key, which is the policy's name. So a
  > request that leaves out a held word would change the same policy and take away what nothing can put back ("Undo").
  > It is refused per value, naming the word, before any request; removing the whole policy is the way out. A word the
  > held policy does not carry is refused per value too. *Why:* without the field, a policy that judges a path by such
  > a condition alone reads as a policy without any.

  *What they replace.* The two rules replace no text, and "Match conditions" stays as it is: there the words are part
  of the key, so a rule without them is another rule. The paragraph is an exception to one sentence there: "A setting
  that is not a match condition and has no field is named in the driver's docstring only." That sentence gets the
  addition: "The conditions of an SLA policy are the exception (next paragraph)." The opening paragraph of
  "Driver-facing rules" counts and names its rules; the count and the list grow by two.
- **Mechanism**: `extend`
  No contract change: driver-facing rules, for which the ladder has no rung.
- **Placement**: promote — the document of the driver-facing rules.
- **Affected**: `docs/archetypes/README.md`, with the dated sentence under "The evidence bar" (P1, *The bar*). The
  drivers of `SLAPolicy`. No driver of a rule list: "Match conditions"
  already asks what the first rule says.
- **Neutrality evidence**: not a matter of a family; the rules are on the contract's own records.

## Verification

- Unit tests of the records: `SLAPolicy("x")` holds `None`, `False` and `()`; `0.0` stays `0.0`; the exports.
- Per family: a policy with one threshold is written, and the request is checked for the absent form; the read
  of that form gives `None`; a held threshold is removed by an update; a policy without any condition is written or
  refused before any request; `0` is never sent as "none".
- Per family and new field: read, written and removed, or refused per value before any request.
- `unreported_conditions`: what was read is written back and sends nothing; a changed threshold keeps the words; a
  word left out, a word not held, and a word for a new policy are refused before any request, naming the word; after
  `remove_sla_policy` the found policy is refused.
- `when_no_path_meets`: `None` takes each of the two held values away; a held value given back sends nothing; a value
  without a `performance_class` is a `ValueError` on every family; `BEST_PATH` over a policy without the fallback is
  sent, and a rejection raises.
- On a device, per family: every point marked unverified, inferred or as a device check above. None blocks a write
  that a page documents. No driver was run against a device.

*What binds the `feat:` PR.* Every reference driver of the four families that hold SLA policies implements the
thresholds that may be `None`, `min_mos`, the four further fields, `unreported_conditions` and `when_no_path_meets`:
read and written, or a value refused per value with the read giving `None` or `False`. The driver of the family with
fixed classes refuses `get_sla_policies` whole, and its support grade changes with it. Each has the plugin driver
shape: it checks the device's immediate response, raises on a rejection, requires a published positive
acknowledgement, and reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | The first way, by the maintainer's decision of 2026-12-28: a request that leaves out a held word is refused per value before any request, naming it, and `remove_sla_policy` is the way out. A word not held is refused too. The paragraph names the sentence it is an exception to | P1, docstring of `configure_sla_policy`; P3 |
| C2 (P1) | *Mechanism* names a ground for each step, the new fields included; the consumer check and a second migration line, built from the read, are given. The maintainer accepted the departure on 2026-12-28 | P1, *Mechanism* and part 2; Affected; decision 9 |
| C3 (P1) | The sentence is deleted. The driver reads the score from the query call, every page, and compares the profiles with the list; a missing one raises | P1 evidence, "reading the score" |
| C4 (P1) | Each word carries its value. Of the profile family's other thresholds, the documented ones have fields now, and the application limits are words with their figures | P1, docstring of `SLAPolicy`; P3; P1 evidence |
| C5 (P1) | Stated as binding on the `feat:` PR; the refused read is in the "Unsupported cells" row and in the changelog | Verification; P1 *Affected* |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P1) | Taken: the delta is folded into the items, and *Affected* is complete | P1 to P3 |
| N2 (P1) | Taken: a line in the managed-router design's dated note | P1 *Affected* |
| N3 (P1) | Taken: a `GAPS.md` line on the codec behind the score | P1 *Affected* |
| N4 (P1) | No fuller citation was found: no saved page of that family states the fixed classes. [8] and [9] say so | P1 evidence, *Documents* |

*New since the reviewed text*: the four further fields and their types (P1), P2 and P3, from the maintainer's
decisions of 2026-12-28. The words that round 1 reported for the best-path fallback, the remote status, the probe
limits and the utilization limits are fields now.

## Round 3 — response to conditions

| Condition or note | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | The first way. `None` in a further field means "no such condition in a form this field states", and a word stands for a held form it cannot state. `use_remote_status` never reads `False` beside a word | P1, docstrings of `SLAPolicy` and `configure_sla_policy`, part 4; the evidence on the fallback and on the probe |
| C2 (P1, P2) | It is met by the `feat:` PR | Verification |
| N1 (P1) | Taken: a neutral example | P1, docstring of `SLAPolicy` |
| N2 (P1, P2) | Taken: a dated sentence under "The evidence bar" | P1, *The bar*; P3, *Affected* |
| N3 (P3) | Taken: a sentence in the first rule | P3 |
| N4 (P2) | Taken: both migrations stand together in the changelog | P2, *Affected* |

## Outcome

Decided by the maintainer on 2026-12-28. Every item is accepted; each row names what binds the `feat:` PR.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-28 | every reference driver of the four families implemented before merge, and the refused read of the family with fixed classes recorded (Verification) |
| P2 | accepted with conditions | 2026-12-28 | every reference driver of the four families implemented before merge, and the refused read of the family with fixed classes recorded (Verification) |
| P3 | accepted | 2026-12-28 | the document of the driver-facing rules says it |

## Design delta (2026-12-28)

What building the contract changed or added to the items above. Where a line differs from an item, the line is the
later reading.

- **P1, `configure_sla_policy`.** "takes away what the policy held there" reads "takes away what the policy held in that
  field's form". *Why:* a condition whose held form no field states is a word of `unreported_conditions`; its field
  stays `None` in the request, and the condition stays (note N1 of the review of 178b981, 2026-12-28, on PR #153).
- **P1, P2, Outcome.** The refused read of the family with fixed classes is recorded in the places that *Affected* names:
  the "Unsupported cells" row and the changelog (note N2 of the same review).
- **P3, `docs/proposals/README.md`.** Question 12, *Visibility*, names `unreported_conditions` beside
  `unreported_matches`. *Affected* did not list that file; the sentence follows from decision 5 and P3.

---

<!-- reviewer: reviewing-change-proposals sha: db315cbee7da8ca4f5406252aa1374dceb963b0c kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | The retype and the `None` default are sound and properly grounded. The two fields the Design delta adds have open gaps: the write rule for `unreported_conditions` loses its way back, the new defaults remove held settings from released calls with no ground recorded, and one family's read fills `None` for a figure it cannot see (C1–C5). |

The PR adds one file, `docs/proposals/2026-12-27-sla-policy-thresholds.md`, which matches `KIND=proposal`. The document's "Design delta (2026-12-27)" is part of round 1. Where it differs from the item text, this review reads the delta, as the document asks.

### 0. Neutrality
Met. Vendor and product names appear only in the Neutrality evidence (the family table, the per-family paragraphs, the document list and the "Added 2026-12-27" paragraphs). The Design delta names the families by how they hold an absent threshold. The document contains no organisation, site, host, address, person or ticket identifiers. The use-case id is a maintainer-originated slug.

### 1. Recorded decisions
- `typed-path-steering-protocol-design.md`, "Performance class = `SLAPolicy` referenced by name": not reopened. The key stays `name`. Affected lists a dated note.
- `sdwan-appliance-protocol-design.md`, cross-vendor v2, "Arbitrary SLA thresholds are 4/5": kept. The fixed-class family still refuses both writes. Open choice 2 adds a whole refusal of `get_sla_policies` on that family. The design's "Unsupported cells" table lists only `configure_sla_policy` and `remove_sla_policy` for it, and Affected still makes that row conditional on a choice that is now decided (C5).
- `precise-types-design.md`, "The no-period exception": the retype argues both conditions. Three families report no value for an absent threshold. A twin field would leave the released field reporting 150 / 30 / 10, which is the defect itself, as in the third recorded instance. Met.
- The new `None` default is argued under "Change at once" and recorded as a maintainer departure, as `ShapingRule.priority` was. The maintainer decided open choice 1 on 2026-12-27. Met for the three thresholds.
- `precise-types-design.md`, *Added 2026-12-11*, item 3 (`RedundancyGroup`): a released hand-built record must not "take held settings away silently through defaults". The two fields added in the Design delta, `min_mos` and `unreported_conditions`, do that on a write. No ground or departure is recorded for them (C2).

### 2. Vendor and tool neutrality
The SD-WAN appliance design records the reviewed-family list (five families), and the proposal uses it. Each family's form of an absent threshold is cited, and the unverified cells are marked as device checks. This is met for the appliance archetype.

`WanEdgeRouterDevice` also composes `SdwanPolicyManager` (managed-router design, "SD-WAN policy — behaviour by composition"). The proposal says it read no page for that tier. That cannot change the decision: every new value can be refused per value there, and `None` keeps one meaning (N2).

### 3. Placement ladder walked
- Retype of the three thresholds: `deprecate`, with no period under the no-period exception. A driver-only fix fails because the released `float` has no value for "no threshold". A twin field (C3 shape) keeps the false figure. Met.
- Default 150 / 30 / 10 → `None`: "Change at once", first ground (an omitted argument cannot mean both). The consumer check result is stated. Met.
- `min_mos` and `unreported_conditions` (Design delta): rung 3, defaulted fields, is the cheapest rung that fits. Rung 3's price is "none" only where the default changes nothing. Here the record goes to a write, and the default removes what the device holds. Under "Read and write reach", a 0.13.0 call keeps a held MOS threshold, or a held condition the record cannot state. Under this design the same call removes it. The Mechanism line names only the retype (C2).

### 4. Correct home
`testprotocols`: a record and two docstrings. No logic enters the contract, because the range and finiteness checks belong to the driver (C1/C5 of the contract model). No `testoperations` function builds or reads an `SLAPolicy` (checked against the index). Met.

### 5. Overlap with capability protocols
No finding. `UplinkSelectionRule.performance_class` refers to a policy and does not carry its thresholds. `LinkHealthReport.sla_compliant` is the device's verdict, not a threshold. No other member reads or writes the thresholds, the score threshold or the conditions.

### 6. Overlap with operations
No finding. No `testoperations` operation reads or builds the record, and no consumer reconstructs it field by field.

### 7. One consumer, and why now
- Substitute accepted: neutrality evidence across the recorded reviewed-family list, which is valid for a change to a capability's record. Evidence bar for a field change: `None` thresholds are documented by four families. `min_mos` is a new field documented by two families (the target-selection family and the profile family), which meets the bar of two. `unreported_conditions` has conditions documented on three families.
- Corpus impact: the reference corpus (commit 20bd530) grades the SD-WAN appliance archetype at 4/5 for `configure_sla_policy` / `remove_sla_policy` and 5/5 for `get_sla_policies`. Open choice 2 lowers the read to 4/5, which is still a majority. `min_mos` can be written on 2 of 5 families. It is a field, not a member, so the member's core placement does not change, and the other families refuse a value per value and read `None` truthfully.
- No reference driver at that commit implements the `None` thresholds, `min_mos` or `unreported_conditions`. The PR body says companion drivers exist. Their review belongs to the `feat:` PR (C5).

### 8. Every write verifiable
- `configure_sla_policy`: paired read `get_sla_policies`, which reports all five fields after the change (the three thresholds, `min_mos`, `unreported_conditions`). The new docstring promises the acknowledgement, not a read-back. What the device normalises is stated: on the target-selection family a stored figure that is no longer selected reads `None`, and `0` is never written as "none". Each family writes in one step (one class, one target block, one profile). Met.
- `remove_sla_policy`: unchanged. It takes the policy whole, so a removal loses nothing the "Undo" rule protects.
- Write rule for `unreported_conditions`: the docstring would remove a held condition that the request leaves out, and refuse putting it back ("a removed condition cannot be put back through this function"). Under "Undo", `set(get())` restores every found state as far as the record states it. The record now states the condition as a word, so the found read written back must restore it, and here it is refused. "Refusal grounds" lists "no way back" as a ground for a write that keeps or changes an object. The policy stays under its key, so this is a change, not a removal. The proposal weighed two options (keep, or remove). It did not weigh the option the rules give: refuse per value, before any request, a request that leaves out a held word, naming the word, with `remove_sla_policy` as the way out (C1). The `unreported_matches` precedent does not carry over, because there the conditions are part of the rule's key, and a rule without them is another object.

### 9. Precise types
Met. The changed and added fields are `float | None` with the absence meaning stated, and `tuple[str, ...]` for device words, which form an open vocabulary. Nothing in them is typed `Any`, `object`, `dict` or an empty-string sentinel. The released record is a plain (non-frozen) dataclass, and the item does not touch that.

### 10. Proportionality
`yes`, proportionate. Afterwards a type checker catches a caller or driver that compares or converts a threshold without handling `None`, and a driver that returns a figure where the record now allows absence. The cost is one *Breaking for driver authors* entry with a migration line, and no deprecation period or register row. The change adds no runtime code to `testprotocols` (C1, C5: the Design delta moves the `ValueError` to the driver), no enum and no `OTHER`.

### 11. Method grain
No finding. `configure_sla_policy` is the only writer of the thresholds, the score threshold and the conditions. The target-selection family's measure selection belongs to the target the driver writes, and no other member writes it. No step of any of the four families leaves a window. The record holds no orchestration.

### 12. Unambiguous members
- (a) `None` in a threshold has one meaning, "the policy states no such threshold". A device that applies a figure without publishing it raises instead, and the monitoring `0` of one family is not read. `None` in `min_mos` on the two families without a score threshold is true. **Finding:** on the profile family the delta allows a held score to read `None` if the list call does not print it ("a held score reads `None` and an update removes it"). That puts two situations behind one value, and it contradicts the proposal's own read rule ("Where the device applies a threshold and does not publish the figure, `None` would be false") (C3).
- (b) No enum is added.
- (c) The record defaults are not a choice between quantities. Their effect on a write is under C2.
- (d) The key stays `name`. `unreported_conditions` is stated to be no part of it. No finding.
- (e) The families' forms (a `null`, an absent field, a measure selection, a profile) differ only in how the driver translates them. They are one meaning, so no split is needed.
- (f) A complete-record write gives `None` no "leave as it is" meaning. The omission of a held condition word is under C1.
- (g) Visibility: `unreported_conditions` brings the conditions into the read. **Finding:** the delta has the profile family report "one word each" for its other thresholds, which reads as a category name without its figure. "Read and write reach" requires an unreported condition to name "its value (`dscp=46`, not `dscp`)". Without the value, two policies that differ only in an unreported threshold read the same, and "a word the held policy carries keeps the condition" cannot be checked (C4).
- (h) No device list is shared with another member.
- (i) Every field is a setting, including the remote-status selection word. None is a device finding.

### Conditions
- C1 (P1): Change the write rule for `unreported_conditions` so that "Undo" holds. Either refuse per value, before any request, a request that leaves out a word the held policy carries, naming the word and giving `remove_sla_policy` as the way out (which takes the policy whole, as its docstring states). Or argue explicitly why "the limit of the way back" covers an in-place change of a keyed record, and record that as a stated exception in the new "Conditions of an SLA policy" paragraph. Either way the paragraph says which sentence of "Read and write reach" it replaces or excepts ("A setting that is not a match condition and has no field is named in the driver's docstring only"), as "Stated deviations" requires of a new rule.
- C2 (P1): Extend the Mechanism, Affected and changelog text to the two fields the Design delta adds. Today a 0.13.0 call to `configure_sla_policy` keeps a held MOS threshold and any condition the record cannot state. With `min_mos=None` and `unreported_conditions=()` as defaults, the same call removes the held MOS threshold, and under C1's first option it refuses a request that leaves out a held condition. So rung 3's "no cost" does not hold, and the 2026-12-11 rule on released defaults (`RedundancyGroup`) applies. State the ground ("Change at once", or a maintainer departure recorded in `precise-types-design.md` beside the thresholds' departure), the consumer check result, and a migration line (build the write from the read, `dataclasses.replace`).
- C3 (P1): Delete "If it does not, a held score reads `None` and an update removes it" from the profile family's paragraph. On that family the driver reads `min_mos` from a call that prints it. The query call qualifies: reading it in pages is no reason to leave a profile out, because the driver reads every page. Until such a read is established, the family must not report `None` for a held score, and an update must not remove a score the driver cannot read ("Undo"). List the check with the driver.
- C4 (P1): State in the record's docstring and in the "Conditions of an SLA policy" paragraph that each word of `unreported_conditions` carries its value in the device's own words, as `unreported_matches` does. Apply this to the profile family's other thresholds, which are reported with their figures and not as category names.
- C5 (P1): Conditions on the `feat:` PR:
  - (a) Every reference driver of the four families that hold SLA policies implements the `None` thresholds, `min_mos` (read and written, or a value refused per value with the read giving `None`) and `unreported_conditions`. Each one has the plugin driver shape, checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write.
  - (b) The fixed-class family's driver refuses `get_sla_policies` whole, and its support grade changes accordingly.
  - (c) `sdwan-appliance-protocol-design.md`, "Unsupported cells", adds `get_sla_policies` to that family's row. The changelog states the refused read for its callers, now that open choice 2 is decided.

### Notes
- N1 (P1): The item text is out of date against the Design delta. The P1 design block, Mechanism and Affected do not show `min_mos` or `unreported_conditions`, and Affected does not list `docs/archetypes/README.md`. Folding the delta into the item, or a sentence under Affected pointing to the delta, would let the record stand on its own.
- N2 (P1): `WanEdgeRouterDevice` composes the capability from probes and tracks. A driver there reports in `unreported_conditions` what its track conditions on, beyond the three measures. A line on that in the managed-router design's dated note would help the first tier driver.
- N3 (P1): A MOS threshold is judged against a score the family computes with a codec of its choice. The delta leaves the codec to the drivers' docstrings as "how measured", which is acceptable. If a test ever compares one figure across the two families, a `GAPS.md` pointer would record that the same `min_mos` can mean a different bar.
- N4 (P1): The fixed-class family's citations are thin: [8] could not be opened again, and [9]'s quoted sentence comes from a search extract. A fuller citation would help at the next design delta. It does not change the decision, because that family refuses both writes and, after this change, the read.

---

<!-- reviewer: reviewing-change-proposals sha: c7f757fe8158495301eb1418f37fa15c46be2600 kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

Not a status refresh: the delta since db315cb folds back C1–C5, and it also adds new design. That design is four further fields of `SLAPolicy` with four new records and the enum `PathMeasure` (P1), a new item P2 (`UplinkSelectionRule.when_no_path_meets`, `UnmetPolicyAction`) and a new item P3 (two driver-facing rules). So this review counts as a round (round 2). P1's new fields, P2 and P3 are reviewed in full (escalated, step 6). The retype and the `None` default of the three thresholds are carried from db315cb.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | C1–C5 of round 1 are met or deferred. The retype and the `None` default of the three thresholds are carried from db315cb. The four further fields are sound. One gap: the docstring gives `None` in them two meanings, "none held" and "held in a form the field cannot state" (C1). The `feat:` conditions are carried (C2). |
| P2 | accept with conditions | yes | A closed two-value setting on the rule. Its `None` has one meaning, the dependency on the class's fallback follows "No side effects", 3, and every family's form is cited. It is bound only by the `feat:` conditions (C2). |
| P3 | accept | yes | Two rules that agree with "Match conditions" and "Refusal grounds". The paragraph names the sentence it is an exception to, as "Stated deviations" requires. Notes only. |

The PR still adds one file, `docs/proposals/2026-12-27-sla-policy-thresholds.md` (`KIND=proposal`). The delta touches only that file. The round-1 review is appended to the document, as the README requires.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-27-sla-policy-thresholds.md:189` (refused per value before any request, naming the word, `remove_sla_policy` as the way out); `:650`–`:660` (the paragraph, and the sentence of "Match conditions" it is an exception to, with the added cross-reference) |
| C2 | met | `…:300`–`:321` (a ground for each step, the five new fields included, recorded as a second departure beside the first); `:237`–`:245` (the migration built from the read); `:323`–`:328` (consumer check); `:336`, `:340` (changelog and `precise-types-design.md` in Affected) |
| C3 | met | `…:431`–`:436`: the sentence is gone. The score is read from the query call, every page. A profile the query does not return raises, so a held score never reads `None` |
| C4 | met | `…:142`–`:145` (each word with its value, `…=100`, not the bare name); `:650`; `:459`–`:462` (the application limits as words with block and figure) |
| C5 | deferred | `…:685`–`:690` binds the `feat:` PR to (a) and (b). (c) is now unconditional in Affected (`:336`–`:337`, `:344`–`:345`) and lands with the decision-file change |

### 0. Neutrality
Met for the whole document. In the new text, vendor and product names, schema names and error codes appear only in the Neutrality evidence of P1 and P2 and in the document list. The maintainer decisions, the Need texts, the P1 parts 6 and 7 and P3 name families only by what they hold ("the one family with the setting"). There are no organisation, site, host, address, person or ticket identifiers. One family's schema word appears as the example in the `SLAPolicy` docstring. It is a device word, not a vendor name (N1).

### 1. Recorded decisions
- `typed-path-steering-protocol-design.md`, "Performance class = `SLAPolicy` referenced by name": stands. The key stays `name`, and every new field is stated to be no part of it. Carried from db315cb.
- Same document, "No `FailoverCriterion` enum … grow on evidence": not reopened. `UnmetPolicyAction` says what follows once no path is left to fail over to, not when a rule fails over. Affected adds a dated note that says so, and the enum rests on cited evidence. Met.
- `sdwan-appliance-protocol-design.md`, "Arbitrary SLA thresholds are 4/5": kept. The fixed-class family refuses all three members whole, and Affected now adds the read to "Unsupported cells" unconditionally.
- `precise-types-design.md`, the rule on released defaults (2026-12-11, `RedundancyGroup`): the defaults of the five new P1 fields and of P2's field are each argued under "Change at once" and recorded as maintainer departures beside the thresholds' departure (decision 9; P1 *Mechanism* 3; P2 *Mechanism*). Required fields and a "makes no statement" `None` were both weighed and rejected for stated reasons. Met.
- `docs/archetypes/README.md`, "The evidence bar" (two families for a new field): four P1 fields and the P2 field each rest on one family. This is argued openly as the maintainer's exception of 2026-12-28 (decision 5; P1 part 6). The reason is that, with no field, the only write would take device words from a test, which decision 6 rules out. The text states that the bar itself is unchanged. It is not a silent reopening (N2 on where it is recorded).

### 2. Vendor and tool neutrality
The SD-WAN appliance design records the reviewed-family list (five families), and P1 and P2 use it. Each new field and each value of P2 has a cell per family: read and written with its source, refused per value, or (for the fixed-class family) the member refused whole. Each family's uncertain points are marked as unverified, inferred or a device check. None of them changes a decision, because each one either sends a documented form or refuses per value. The managed-router tier is still covered only by the statement that a further value is refused per value and a track's other conditions go to `unreported_conditions` (`…:476`–`:478`, `:346`). That is enough for a field. Met for P1 and P2. P3 concerns no family.

### 3. Placement ladder walked
- P1, the three thresholds: `deprecate` under the no-period exception, with the `None` default under "Change at once". Carried from db315cb.
- P1, `min_mos`, `use_remote_status`, `probe_thresholds`, `best_path_fallback`, `utilization_thresholds`, `unreported_conditions`: rung 3, defaulted keyword-only fields. No lower rung fits, because the record has no place to report them. The changed behaviour of a released call has its ground (step 3) and its migration. Met.
- P2: rung 3, a defaulted field, with the same ground and a departure recorded. A driver-only fix fails because the rule record has no place for the setting, and today the read of the family with the setting raises over such a rule. Met.
- P3: `extend` for driver-facing rules. This follows the merged driver-rules proposal, which names its rule additions the same way. Met.

### 4. Correct home
`testprotocols` for all three: records, an enum, docstrings and rule text. No logic enters the contract. The range checks, "one to three measures, none twice", the empty-group check and the empty probe name are stated as caller errors for the driver to raise before any request, not as `__post_init__` checks (C5 of the contract model). No `testoperations` operation builds or reads `SLAPolicy` or the new field of `UplinkSelectionRule` (checked against the index). Met.

### 5. Overlap with capability protocols
No finding. `ProbeLimit.probe` refers to a probe by the name `ProbeConfig` has, and does not copy the probe. `configure_sla_policy` creates no probe and gives `KeyError` for one the device does not hold. `when_no_path_meets` is on the rule, and `best_path_fallback` is on the policy. These are two device objects with one writer each, and the docstrings say how they depend on each other. `LinkHealthReport.sla_compliant` is untouched.

### 6. Overlap with operations
No finding. No operation reads the policy or the rule's new field, and none reconstructs them field by field.

### 7. One consumer, and why now
- Substitute accepted: neutrality evidence across the recorded reviewed-family list. For `min_mos` the field bar is met (two families). For `use_remote_status`, `probe_thresholds`, `best_path_fallback`, `utilization_thresholds` and P2's field, the bar is replaced by the maintainer's stated exception (decision 5), each with one family's cited documentation. For P3, no substitute applies (rule text).
- Corpus impact: at the reference corpus commit 980722c the SD-WAN appliance archetype has `configure_sla_policy` / `remove_sla_policy` on 4 of 5 families and `get_sla_policies`, `get_uplink_selection` and `set_uplink_selection` on 5 of 5. Open choice 2 brings `get_sla_policies` to 4 of 5, still a majority. The new fields are fields, not members: `min_mos` can be written on 2 families, each further field and P2's values on 1, and the other families refuse per value and read `None` or `False` truthfully. No member changes its place. No reference driver at that commit implements any of the new fields yet (C2).

### 8. Every write verifiable
- `configure_sla_policy` (new fields): paired read `get_sla_policies`, which reports every field the write sets. The docstring promises the acknowledgement, not a read-back. What the device normalises is stated: whole numbers on two families (a fraction is refused per value), and a stored but unselected figure reads `None`. Each family writes the policy in one step (one class, one target, one profile), so there is no multi-step failure outcome to state. The refusals have grounds that "Refusal grounds" gives: no documented form, a held word left out (no way back), and a value for a field whose held form is among the words (not exact). A probe the device does not hold is `KeyError` ("Which error", 3). Met.
- `remove_sla_policy`: the docstring adds that the words go with the policy and cannot be written back. That is the statement "Undo, on removals" asks for. Met.
- `set_uplink_selection` (P2): paired read `get_uplink_selection` reports the field. A value is sent in the rule's own write. `BEST_PATH` over a policy without a fallback is sent, and a device refusal is a rejection error. That is "No side effects", 3, and the driver adds no fallback. The same holds in the other direction for `configure_sla_policy`. Met.

### 9. Precise types
Met. `float | None` with the unit and the meaning of `None` stated; `bool` for a two-state setting; `tuple[PathMeasure, ...]` over a closed enum; `str` for a probe name (an open value). The new records are plain frozen dataclasses with no checks in them (C5). `UnmetPolicyAction` is an `Enum`, not a free `str`. There is no `Any`, `object`, `dict` or empty-string sentinel.

### 10. Proportionality
`yes` for all three.
- P1: a type checker now catches a caller who passes a threshold without its probe, a fallback measure outside the three, or a utilization limit in a probe group. A driver that returns device words where a field exists is caught too. The cost is four small records and one closed enum. That is heavier than "listed as not covered" for a one-family value, but it is the form the maintainer chose over device words a test cannot check (decision 6), and it adds no runtime code and no `OTHER`.
- P2: a closed two-member enum (C4 of the contract model: a new closed value is an `E`), no period.
- P3: no typing change.

### 11. Method grain
No finding. Each new P1 field is written only by `configure_sla_policy`, and P2's only by `set_uplink_selection`. The class's fallback and the rule's switch are separate device settings with one writer each. Their dependency is a prerequisite ("No side effects", 2 and 3), not a shared concern. None of the reviewed families writes the policy or the rule in more than one step, so there is no window. No orchestration is held in the records.

### 12. Unambiguous members
- (a) Values standing for "nothing". In the three thresholds and `min_mos`, `None` has one meaning, because a held form the driver does not know raises (part 4). `use_remote_status=False` has one meaning on every family. `probe_thresholds`, `best_path_fallback` and `utilization_thresholds` are `None` for "the policy states none" (`…:139`–`:140`), and an empty group is a caller error, so `None` is the only "none". **Finding:** the same docstring then says that a field that cannot state the held form "reads as if nothing were held, and the word says what is" (`…:144`). The evidence applies this to a fallback held without a measure (`:397`–`:398`) and to a probe limit without a resolvable probe (`:446`). So `best_path_fallback is None` is both "no fallback" and "a fallback this field cannot state". A test that asserts "no fallback" from the field alone passes falsely. Under "Ambiguous object", a `None` may stand in for the part the record cannot state only where the docstring gives `None` that meaning. Here the field's own sentence gives it the opposite meaning (C1). The `RuleProtocol.ANY` precedent works the same way, but there the field's own text states it.
- (b) Enums. `PathMeasure` and `UnmetPolicyAction` are filled from documented switches and measure words, not from an open device vocabulary. A word outside them goes to `unreported_conditions`, and two Catalyst switches both set raise. So neither needs `UNKNOWN`. Request and result have the same members, so one enum each is right. No finding.
- (c) Defaults. The new fields are settings on a record, not choices between quantities in a request. Their write effect is argued under *Mechanism*. No finding.
- (d) Keys. The policy key stays `name` and the rule key stays `(scope, match, unreported_matches)`. Both docstrings state that the new fields are not part of the key. `ProbeLimit.probe` is the probe's listed name, never its internal number. A name two held probes answer to is refused, and only an unchanged held binding stays. That is "a write that keeps the object keeps the setting", not a pick. No finding.
- (e) Forms. The per-family forms are an absent field, a `null`, a selection word or a profile group, which is translation. The one family whose answer to P2 sits on a different object (a performance-policy rule) refuses the field whole and gets a `GAPS.md` line, rather than having a driver join two objects. No finding.
- (f) Complete-record writes. `None` and `False` take away and never mean "leave as is". A held word left out is refused per value. No finding.
- (g) Visibility. The documented further conditions now have fields, and the rest are words with their values. The other settings of a rule that act where no path meets the policy (a backup colour and others) make the read raise. That is correct, because `None` in `when_no_path_meets` would then be false. No finding beyond C1.
- (h) Shared device lists: none. No finding.
- (i) Kinds of state. `use_remote_status` is stated to be the setting, not the reported status. Every new field is a setting. No finding.

### Conditions
- C1 (P1): Give `None` in `probe_thresholds` (and each of its limits) and in `best_path_fallback` one stated meaning, so that the field and the words cannot contradict each other. Choose one way. (a) Keep the read: in the `SLAPolicy` docstring, change "``None`` in any of the three means that the policy states none" so that `None` means "no such condition in a form this field states". State there, at the field, that a held form the field cannot state reads `None`, with its word in `unreported_conditions`, and that a test reads "none held" only where no word stands for that field. Make P1 part 5 and the `configure_sla_policy` text say the same. (b) Or have the read raise the no-acknowledgement error over such a policy, naming the field, as part 4 does for the four thresholds, and drop the sentence at `…:144`. Either way, the evidence paragraphs at `:397`–`:398` and `:446` follow the chosen rule. If `utilization_thresholds` and `use_remote_status` can never read `None`/`False` beside a word, say so.
- C2 [was C5] (P1, P2): Conditions on the `feat:` PR, as the document states at `…:685`–`:690`:
  - (a) Every reference driver of the four families that hold SLA policies implements the `None` thresholds, `min_mos`, the four further fields, `unreported_conditions` and `when_no_path_meets`: read and written, or a value refused per value with the read giving `None` or `False`. Each driver has the plugin driver shape, checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write.
  - (b) The fixed-class family's driver refuses `get_sla_policies` whole, and its support grade changes with it.
  - (c) `sdwan-appliance-protocol-design.md`, "Unsupported cells", and the changelog record the refused read, as Affected now states.

### Notes
- N1 (P1): The `SLAPolicy` docstring's example word comes from one family's schema. A neutral example in the style of `dscp=46` (for instance `app_rtt_hard=100`) would keep a public docstring free of one family's field names. The family's own words belong in its driver's docstring.
- N2 (P1, P2): The exception to the two-family bar (decision 5) is recorded only in this proposal. A dated sentence under "The evidence bar" in `docs/archetypes/README.md`, or in the SD-WAN appliance design's dated note, citing this proposal would let a later review find why four fields rest on one family.
- N3 (P3): "Device text is a signal" says that no driver parses the words. "Match conditions" lets a writer give a field, its word, or both during a deprecation period, and makes a disagreement a `ValueError`. A clause saying that the driver detects such a disagreement by rendering the field in the device's words and comparing texts, not by parsing the word, would keep the two rules from appearing to conflict when an SLA condition first gets a field (P1 part 7).
- N4 (P2): Affected files P2's changelog entry under *Added* and *Consumer action*, while P1's equivalent change of a released call's behaviour is under *Breaking for driver authors*. Whatever the hygiene gate settles, one place for both migrations would be easier for a 0.13.0 caller to find.
