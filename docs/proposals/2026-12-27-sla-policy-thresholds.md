# Proposal: an SLA policy that states no threshold

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `sla-policy-thresholds` — maintainer-originated: a test that reads or writes an SLA policy can tell a threshold of the device from no threshold at all, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

`SLAPolicy` holds a maximum latency, jitter and loss. Each is a plain `float` with a default: 150 ms, 30 ms
and 10 %. On several families a class may hold only some of the three. The record cannot say so. A driver
must then report a figure the device does not hold, or raise and lose the whole read.

The three fields become `float | None`, and `None` becomes the default. `None` means that the policy states no
such threshold.

| Item | Record | Fields | In 0.13.0 | Mechanism |
| --- | --- | --- | --- | --- |
| P1 | `SLAPolicy` | `max_latency_ms`, `max_jitter_ms`, `max_loss_percent` | yes | deprecate, changed at once |

**What is decided, and what is not.** The maintainer decided on 2026-12-27 that this need is solved before
0.14.0, and that `None` means "the policy states no such threshold". That is a decision on the need. The new
default, the rules for a write and everything else below are proposed here and open to the review.

### P1 — model `SLAPolicy`: no threshold for latency, jitter or loss

- **Item**: P1, model (`SLAPolicy`), with the docstrings of `SdwanPolicyManager.configure_sla_policy` and
  `get_sla_policies`.
- **Need**:
  - *A test that reads a class.* A class holds a latency threshold only. The driver reports 30 ms of jitter
    and 10 % of loss as well. The test then expects a failover at 12 % loss that the device never makes.
  - *A test that writes a class.* `SLAPolicy("voice", max_latency_ms=100)` also writes 30 ms and 10 %. The
    caller did not choose them, and nothing tells the caller. A class for latency alone cannot be written.
  - *A driver that follows the rules.* "Nothing derived" (`docs/archetypes/README.md`) forbids the made-up
    figure, so the driver raises. One class without a jitter threshold then makes `get_sla_policies`
    unreadable for every class on the device.

  Checked, and why each fails: a driver cannot solve it, since the record requires a figure.
  `UplinkSelectionRule.performance_class=None` means that a rule uses no class, not that a class lacks a
  threshold. No other member reads or writes the thresholds, and no `testoperations` function uses them.
- **Proposed design**: names and order stay.

  ```python
  from dataclasses import dataclass

  @dataclass
  class SLAPolicy:
      name: str
      max_latency_ms: float | None = None  # milliseconds; None: no such threshold
      max_jitter_ms: float | None = None  # milliseconds; None: no such threshold
      max_loss_percent: float | None = None  # 0 to 100; None: no such threshold
  ```

  *Docstring of `SLAPolicy`*, **added** after the paragraph on the key:

  > ``None`` in a threshold means that the policy states no such threshold: the device does not judge a path
  > by that measure for this policy. ``0`` is a threshold like any other and never means "none". Latency and
  > jitter are in milliseconds, 0 or more. Loss is a percentage from 0 to 100, so ``1`` is one percent. A
  > figure outside these limits, or one that is not a number, is a caller error (``ValueError``).

  *Docstring of `configure_sla_policy`*, **added**:

  > The record is complete: after the write the policy holds the thresholds given and no others. A threshold
  > given as ``None`` is removed where the policy held one; it never means "leave as it is". A family that
  > cannot hold a policy without that threshold refuses ``None`` per value (``NotSupportedError``), naming
  > the field, before anything is sent. A family that cannot hold a policy without any threshold refuses
  > three ``None`` in the same way. The driver never writes a figure in the place of ``None``, neither a
  > large one nor the device's own default.

  *Docstring of `get_sla_policies`*, **replaced**: "thresholds as the product stores them" becomes "the
  thresholds the product applies, in the units of ``SLAPolicy``, and ``None`` for one the policy does not
  state". **Added**:

  > A figure the device stores but does not apply reads ``None``. Where the device applies a threshold and
  > does not publish the figure, ``None`` would be false: the read raises the no-acknowledgement error,
  > naming the policy and the field.

  **1. The default.** Three choices were compared.

  | Default | `SLAPolicy("voice", max_latency_ms=100)` | For | Against |
  | --- | --- | --- | --- |
  | `None` (proposed) | latency only | the record says what the caller said | a 0.13.0 caller that omits a figure gets another policy, without an error |
  | 150 / 30 / 10, as today | latency 100, jitter 30, loss 10 | nothing changes for a caller | figures nobody chose reach the device; a driver that forgets a field reports them as the device's |
  | none: all three required | `TypeError` | the omission is loud | each caller writes three arguments, also for one threshold |

  No page read for this proposal gives the present figures as a family's default. Keeping them also keeps the defect in reads: a driver that
  leaves a field out reports 10 % loss again, and no check sees it. Required fields are the safe second choice
  (see "Open choices").

  **2. What a 0.13.0 caller must do.** Only a caller that omits a threshold is affected. Without a change, its
  policy no longer holds the omitted thresholds, so traffic may stay on a path that failed over before. The
  migration keeps the old behaviour exactly:

  ```python
  # 0.13.0: SLAPolicy("voice")
  SLAPolicy("voice", max_latency_ms=150.0, max_jitter_ms=30.0, max_loss_percent=10.0)
  ```

  A caller that passes all three figures writes the same policy as before. Code that reads a threshold must
  handle `None`: a type checker reports each comparison or conversion, and at run time `int(None)` and
  `x > None` raise `TypeError`. A driver that converts the three figures fails in the same loud way until it
  is updated.

  **3. What a write does.**

  | Request | Result |
  | --- | --- |
  | one or two thresholds `None` | the policy holds the others only, or the family refuses `None` per value |
  | an update of a held policy, a threshold now `None` | the held threshold is removed |
  | all three `None` | a policy that every path meets. The family writes it, or refuses it per value. It is no caller error, since at least one family's interface has a form for it |
  | `0` | the figure 0 is written; a family whose range starts at 1 refuses it per value, and never writes "none" |
  | a fraction, where the family takes whole numbers | refused per value, as today |
  | any policy, on a family whose classes are fixed | the member is refused whole, as today; `None` changes nothing |

  All refusals come before any write. A rejection by the device is a rejection error, as today ("Write
  outcome").

  **4. What the read says.** `None` has one meaning. It is not "the device did not say". A driver returns it
  only where the family's documentation shows the form of an absent threshold: a field left out, a `null`, or
  a measure that is not selected. A form it does not know raises the no-acknowledgement error, naming the
  field. A write followed by the read gives the same three values, `None` included.

  **5. The other places that use the thresholds.**

  - `UplinkSelectionRule.performance_class` names a policy by its key and does not change. A rule whose policy
    states only latency fails over on latency only. A rule whose policy states nothing never fails over on
    quality. It still names the policy, and the read reports the name, not `None`.
  - `LinkHealthReport.sla_compliant` does not change. It is the device's own verdict, and a driver does not
    work it out from the thresholds. A test that compares measured figures with a policy skips a threshold
    that is `None`; it counts neither as met nor as breached.
  - `remove_sla_policy` does not change. Writing three `None` does not remove a policy.
  - `testoperations`: no function reads or builds an `SLAPolicy`.
- **Mechanism**: `deprecate`
  A retype of three released fields and a new default, without a period. Two grounds:

  1. *The type: the no-period exception* (`docs/architecture/precise-types-design.md`). First condition: a
     reviewed family reports no value, shown below for a class that leaves a threshold out. Second condition:
     no form of the released field can be kept. A second field beside it would leave the old one reporting
     150, 30 or 10, which is the false figure itself.
  2. *The default: "Change at once"* (`docs/proposals/README.md`). An omitted argument has one meaning. It
     cannot stand for 150 ms and for "no threshold" at the same time, and the record cannot see whether the
     caller omitted it. This is not a case of the no-period exception. If accepted, it is recorded as a
     departure by maintainer decision, as the default of `ShapingRule.priority` was.

  *Consumer check.* The consumers and example drivers at hand were searched on 2026-12-27; users of the
  published package cannot be. None of those searched writes a policy with an omitted threshold. One driver fills the record's default into a threshold its
  product left out, and its unit test expects that; both change. That driver and the test code beside it
  convert the figures with `int()`, which fails on `None` until they handle it.

  No lower rung fits: `None` is not a value of the released type.
- **Placement**: promote — `testprotocols.models.wan_edge`, `testprotocols.sdwan_policy_manager`.
- **Affected**:
  - `SLAPolicy`; the docstrings of `configure_sla_policy` and `get_sla_policies`. No signature changes.
  - Every driver that implements `SdwanPolicyManager`, on an SD-WAN appliance or on a managed WAN edge router.
  - `CHANGELOG.md`: *Breaking for driver authors*, with the migration line above, which is for callers too.
    `DEPRECATIONS.md`: no row, since nothing is kept for a period.
  - `docs/architecture/precise-types-design.md`: one more instance of the exception, and the departure.
  - `docs/architecture/typed-path-steering-protocol-design.md`: the decision "Performance class = `SLAPolicy`
    referenced by name" stands. A dated note adds that a threshold may be absent, and the row
    "performance-class failover" gets each family's form.
  - `docs/architecture/sdwan-appliance-protocol-design.md`: a dated note, and the row of the refused SLA
    members if open choice 2 is accepted.
- **Neutrality evidence**: the five reviewed SD-WAN appliance families
  (`docs/architecture/sdwan-appliance-protocol-design.md`).

  | Family | May a threshold be left out? | What the device then does | What the interface prints for it |
  | --- | --- | --- | --- |
  | Meraki MX | **yes**, each of the three [1] | ignores that measure [1] | unverified: `null` or no field. Create and update accept `null` [2] |
  | Catalyst SD-WAN | **yes**, each of the three [3][4] | "There are no default values" [3]; that the measure is then ignored is unverified | no field, by the vendor's own client library [4]; unverified on a device |
  | FortiGate | **yes**, by the measures selected; the figure itself always has a value [5] | judges by the selected measures only [5] | the figure, also where the measure is not selected; the selection says which apply [5] |
  | Prisma SD-WAN | **yes**, by the schema [6]; the guide adds each measure by hand [7] | unverified | unverified: `null` or no field |
  | Arista SD-WAN (VeloCloud) | **no such policy**: the classes are fixed [8] | — | latency thresholds for quality scores only [9] |

  *Meraki MX.* The guide says of each field that it "may also be left blank to ignore" latency, jitter or
  loss. In the API only `name` is required, and the three figures are whole numbers marked as nullable in both
  requests. So three `None` have a form in the schema; that the device accepts them is unverified. The
  documents do not say whether a field left out of an update keeps the held figure, so a driver sends `null`.

  *Catalyst SD-WAN.* The command reference shows a class with a latency of 50 and no other threshold. The
  vendor's client library and its published data model both mark all three as optional; the data model
  describes a class as a maximum jitter, latency, loss "or a combination of these values". Whether a class may
  hold none is unverified. Latency starts at 0 in the command reference and at 1 in the library, so a write of
  0 is for the device to settle. The monitoring read prints 0 for all three on a built-in class that takes
  every tunnel [10]. That 0 cannot be told from a figure, so the driver reads the configured class.

  *FortiGate.* Each SLA target has a latency, a jitter and a loss threshold with a default (5 ms, 5 ms, 0 %),
  and `link-cost-factor`, the "criteria on which to base link selection", by default all three. A published
  configuration selects latency alone. So `None` is written by leaving the measure out of the selection, and
  read from the selection, never from the figure. A write that leaves only the figure out gives the device's
  strict default, which is the opposite of "none". Whether the selection may be empty is unverified; until a
  device shows it, three `None` are refused per value. The defaults are cited from the 7.6.2 reference, the
  same operating system; the 7.4 reference lists the settings without their table.

  *Prisma SD-WAN.* The link-quality thresholds of a profile are three whole numbers, none marked as required.
  The API names the error `PERFMGMT_NON_EMPTY_THRESHOLDS_EXPECTED_FOR_LQM`, which suggests that a profile with
  none of them is rejected; the page does not explain it. The guide gives ranges of 1 to 500 ms, 1 to 100 ms
  and 1 to 20 %, so 0 is outside them.

  *Arista SD-WAN (VeloCloud).* The recorded decision stands: configurable latency thresholds serve the quality
  score and "mean something else" (`sdwan-appliance-protocol-design.md`, cross-vendor review). They are no SLA
  policy. `None` for jitter and loss would also be false here. The vendor's guide says of the score that "all
  metrics are better than the objective thresholds", so thresholds exist that the interface does not publish.
  See open choice 2.

  *A fourth measure.* FortiGate (`mos-threshold`) and Prisma SD-WAN (`min_mos`) also hold a threshold on the
  voice-quality score [5][6]. See open choice 3.

  *Managed routers.* `WanEdgeRouterDevice` composes the same capability from probes and tracks. No reviewed
  driver implements it there, and no page was read for it. The meaning is the same: a measure the probe does
  not judge is `None`.

  *Documents*, read on 2026-12-27 or from copies saved this month:

  1. Meraki, *MX Load Balancing and Flow Preferences*, "VPN Traffic and Custom Performance Classes".
  2. Meraki Dashboard API v1, "Add a custom performance class for an MX network" and "Update a custom
     performance class for an MX network". The schemas of the replies do not mark the figures as nullable.
  3. Cisco IOS XE Catalyst SD-WAN command reference, "Configuration Commands", `sla-class`.
  4. Cisco, `cisco-catalyst-wan-sdk`, model `SLAClassListEntry`; Cisco *Network as Code*, SD-WAN data model,
     "SLA class". Neither replaces the schema of the Manager API, which was not found.
  5. FortiOS 7.4.0 and 7.6.2 CLI Reference, `config system sdwan`, `config health-check`, `config sla`. The
     latency-only target: Fortinet Community, "Technical Tip: How to configure SD-WAN ADVPN 2.0 with iBGP on
     loopbacks (Hub-and-Spoke, 3 sites)".
  6. Prisma SD-WAN API, "Update a Threshold Profile (v2.1)", schema `LQMThresholdConfigV2N1`. The pages of the
     create and of the list do not show `min_mos`.
  7. Prisma SD-WAN Administration, "Add Performance Policy SLA".
  8. VeloCloud SD-WAN 6.0 Administration Guide, "Configure Business Policy", as cited in
     `docs/architecture/sdwan-appliance-protocol-design.md`. The page could not be opened again.
  9. VeloCloud SD-WAN 6.1 Orchestrator Portal API Guide, `qoe_object`: `latency` with `yellow` and `red` for
     voice, video and transactional traffic, and no jitter or loss. The quoted sentence on the score is from
     the VMware SD-WAN Administration Guide, seen in a search extract only.
  10. Catalyst SD-WAN Manager API 20.12, "Get SLA class list from device (Real Time)", the example reply.

  *Corpus impact*: four of the five families can hold a policy with a threshold left out. The fifth refuses the
  write, as today.

  *Added 2026-12-27.* What building the contract and the reference drivers added to the evidence. "Design
  delta (2026-12-27)" states what follows from it and describes the families by how they hold an absent
  threshold: `null` (Meraki MX), a field left out of the class (Catalyst SD-WAN), a selection of measures
  (FortiGate), a profile with other thresholds beside the three (Prisma SD-WAN), fixed classes (Arista SD-WAN,
  VeloCloud).

  *Added 2026-12-27, the voice-quality threshold.* FortiGate documents 1.0 to 5.0 and takes a decimal; Prisma
  SD-WAN documents 1 to 5 and takes whole numbers only. Meraki MX and Catalyst SD-WAN have no such threshold.
  Prisma SD-WAN's page of the update shows `min_mos`; those of the create and of the list do not; the query
  call shows the field, takes a profile as its body and replies in pages.

  *Added 2026-12-27, the conditions no field states.* FortiGate: the word `remote` in the selection of a
  target, the SLA status that the other end reports; the selection has five documented words, and a target
  that states none has the documented default, the three measures. Catalyst SD-WAN: the class's
  `fallbackBestTunnel`, by which, by its name, the device chooses a tunnel where none meets the class. Prisma
  SD-WAN: the profile's other thresholds (application, probe, circuit, flow and system metrics). Meraki MX:
  none, by the fields of its schema. How the path is measured is no condition: the probe class of a Catalyst
  SD-WAN class, and the MOS codec of a FortiGate check.

  *Added 2026-12-27, Prisma SD-WAN, the limits.* The schema states no range. The controller has an error for
  each of the three thresholds, and one for a profile without any threshold.

  *Added 2026-12-27, Arista SD-WAN (VeloCloud).* The thresholds for quality scores rest on the Orchestrator
  Portal API Guide (`qoe_object`) alone. The model of the vendor's client library that the driver cited before
  is not in the saved copy.

## Open choices for the maintainer

1. **The default: `None`, or no default at all?** Recommended: `None`. No consumer that was searched omits a
   threshold on a write, so the silent case is not known to occur, and one threshold stays short to write. If a loud failure
   matters more, the three fields become required.
2. **`get_sla_policies` on a family whose classes are fixed: refuse the member, or return `[]`?** Recommended:
   refuse it whole (`NotSupportedError`), as both writes are. `[]` reads as "no class steers this traffic",
   which is false there. Reporting the quality-score latency with two `None` would be false as well.
3. **A threshold on the voice-quality score (MOS).** Two reviewed families hold one beside the three
   (Neutrality evidence, *A fourth measure*), and the record has no field for it. Recommended: not in this change;
   a `GAPS.md` entry, and each of the two drivers names the setting in its docstring. The three reported fields
   stay true without it.

## Verification

- A unit test of the record: `SLAPolicy("x")` holds three `None`; `0.0` stays `0.0`.
- Per family: a policy with one threshold is written, and the request is checked for the absent form; the read
  of that form gives `None`; a held threshold is removed by an update; three `None` are written or refused
  before any request; `0` is never sent as "none".
- On a device, per family: every point marked unverified above.

## Design delta (2026-12-27)

What the maintainer decided, and what building the contract and the five reference drivers showed to be different.
Where this section and the text above differ, this section is the later reading. The words of the devices and the
citations are in the Neutrality evidence, marked "Added 2026-12-27". The five families are named here by how they
hold an absent threshold: the family that takes `null` for a threshold, the family that leaves the field out of a
class, the family that selects the measures of a target, the family whose policy is a profile with other thresholds
beside the three, and the family whose classes are fixed.

- **Open choice 1 is decided: the default is `None`.**
- **Open choice 2 is decided: a family whose classes are fixed refuses `get_sla_policies` whole**
  (`NotSupportedError`). The docstring of the member says so; the accepted text had no sentence for it.
- **Open choice 3 is decided on 2026-12-27, against the recommendation: the voice-quality threshold is added now.**
  - The field is `SLAPolicy.min_mos`, `float | None`, default `None`, keyword-only and last. It is a *minimum*, where
    the other three are maxima: a path whose Mean Opinion Score is below it does not meet the policy.
  - The range is 1 to 5, which both families that hold the threshold document, one of them with a decimal. Any
    other figure is a caller error (`ValueError`).
  - Those two families, the one that selects the measures of a target and the one whose policy is a profile with
    other thresholds beside the three, read and write it. The first takes a decimal, the second whole numbers only,
    so a fraction is refused per value there. The family that takes `null` for a threshold and the one that leaves
    the field out of a class have no such threshold: they refuse a value per value and read `None`.
  - As with the other three, `None` removes a held threshold. "Three `None`" in the text above reads "all four
    `None`" wherever a policy without any threshold is meant. Three `None` beside a `min_mos` is an ordinary policy.
  - No `GAPS.md` entry is needed.
- **A fifth field, `SLAPolicy.unreported_conditions`, by the maintainer's principle that nothing the device holds is
  hidden from the test author.** `tuple[str, ...]`, default `()`, keyword-only and last.
  - It names each condition by which the device judges or chooses a path under the policy and that no field states,
    in the device's own words, sorted. Without it, on the family that selects the measures of a target, a target
    that selects only the SLA status that the other end reports reads as a policy without any condition, which is
    false.
  - It has the form of `unreported_matches` and is not that field. It says when a path is good enough, not which
    traffic is meant, and it is no part of the key.
  - *On a write* it follows the rule of `unreported_matches`. A word the held policy carries keeps the condition. A
    held condition the tuple leaves out is removed. A word the held policy does not carry is refused per value.
    Keeping a condition that the request leaves out was considered and not chosen: the write would not read back as
    written ("Reads back"), and the thresholds of the same record already work this way. The price: a removed
    condition cannot be put back through this function, which the docstring says.
  - *What the families report.* The family that selects the measures of a target: that SLA status of the other end.
    The family that leaves the field out of a class: the setting by which, by its name, the device chooses a tunnel
    where none meets the class. The family whose policy is a profile: the profile's other thresholds (application,
    probe, circuit, flow and system metrics), one word each. The family that takes `null`: none, by the fields of
    its schema.
  - How the device measures a path is no condition. The probe class of one family's class and the codec by
    which another family's check works out the voice-quality score stay in the drivers' docstrings.
  - `docs/archetypes/README.md`, "Read and write reach", gains the paragraph "Conditions of an SLA policy".
- **The caller error.** "One that is not a number" reads "one that is not a finite number": an infinity is an error
  too. The record itself checks nothing, as no record of this package does. The driver raises the `ValueError`,
  before a per-value refusal and before any request.
- **Section 5, what a policy without thresholds does.** "A rule whose policy states nothing never fails over on
  quality" is not true on every family, nor is "a policy that every path meets" in section 3. They read: three `None`
  say that the policy states no latency, jitter or loss threshold. A rule that uses it does not fail over on those
  three measures, and with a `min_mos` it still fails over on the voice-quality score. A rule whose policy states none
  of the four fails over on none of them. Only where `unreported_conditions` is `()` too does it never fail over on
  quality; a word there, such as that SLA status of the other end, is a condition the rule can still fail over on.
- **Section 3, the figure `0`.** "A family whose range starts at 1 refuses it per value" reads: a driver sends `0`
  where the interface has a form for it, and the device decides. It never writes "none" for it.
- **The family that takes `null` for a threshold.** A driver sends `null` on a create as well as on an update.
  Three `null` are sent, and the device answers.
- **The family that leaves the field out of a class.** A threshold given as `None` is taken out of the class, and
  three `None` are sent. A field that is present without a figure makes the read raise: no page shows that form for
  an absent threshold.
- **The family that selects the measures of a target.**
  - The selection is always written together with the figures. A stored figure that is no longer selected stays
    stored and reads `None`.
  - All four `None` are refused per value, unless the request keeps a held selection of the other end's SLA status:
    the selection is then not empty.
  - A target that states no selection has the documented default, the three measures. A write that changes something
    then states the selection.
  - A selection that is empty, or holds a word outside the documented five, makes the read and the write raise,
    naming the health check that holds it. Passed over, such a word would read as "no threshold" where one is held.
- **The family whose policy is a profile with other thresholds beside the three.** `0` is sent, as any figure
  outside the guide's ranges is. The schema states no range, and the controller has an error for each of the three.
  A profile that holds other thresholds only is a policy too: it reads four `None` and its words, and is updated
  and removed like any other. All four `None` are refused per value only where the request keeps no word either:
  the controller has an error for a profile without any threshold. The page of the update shows the voice-quality
  threshold; those of the create and of the list, the one read a driver makes, do not. Whether the list prints it
  is unverified. If it does not, a held score reads `None` and an update removes it. The query call shows the
  field, but takes a profile as its body and replies in pages, so a read through it could leave a profile out.
- **The family whose classes are fixed.** The thresholds for quality scores rest on one API guide of the vendor
  alone. The model of the vendor's client library that the driver cited before is not in the saved copy.

Not run on a device. Each point marked unverified above is a device check of the family's driver. None blocks a write
that a page documents.
