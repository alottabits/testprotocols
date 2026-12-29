# Change proposals

A proposal is how a consumer of `testprotocols` / `testoperations` asks for
a change to the shared contracts. This page is the canonical statement of
the format, the cycle and what a proposal is judged against; the consumer
repositories point here. The reviewer's working method is not published
(CONTRIBUTING.md, "How this differs from a typical GitHub project").

## What enters a proposal

Interface vocabulary only: a capability protocol (a boundary view
included), an archetype extension, a WhiteBox extension, an operation. The
framing litmus: a function with logic of its own is an operation whatever
file it sits in; a forwarder or test plumbing is not, and never enters.

A new **device archetype** does not enter as a proposal. A consumer requests
one with the `archetype-request` issue template, and a maintainer runs it
through `docs/archetypes/README.md`.

## One document per originating use case

- Items are batched: one document per use case, however many items.
- The file is `docs/proposals/YYYY-MM-DD-<slug>.md`. The slug names the
  need in the domain's vocabulary, never the consumer or its use-case id.
- Branch `proposal/<slug>`, PR titled `proposal: <slug>`, opened with
  `?template=proposal.md`, *allow edits by maintainers* left on so the
  review can be appended in place.
- The PR adds that one file and nothing else; the `hygiene` job enforces
  it.

## Document format

Header table, first thing after the title:

| Field | Value |
| --- | --- |
| Date | YYYY-MM-DD |
| Use case | `<use-case id>` — one sentence on the goal |
| Round | 1 |
| Status | `under review` / `accepted` / `accepted with conditions` / `closed — consumer decision` |

Then one `### P<n> — <kind> <name>` block per item, with these headings in
this order:

- **Item**: `P1`, and the kind (capability protocol, boundary view,
  archetype extension, WhiteBox extension, operation, model).
- **Need**: what, and which existing protocols and operations were checked
  and why each fails.
- **Proposed design**: signature, models, framing rationale.
- **Mechanism**: the item's rung of the placement ladder (below) —
  `driver-only`, `reuse`, `defaulted field`, `white-box`, `extend`,
  `deprecate`, `remove`, `new capability` or `archetype` — and, above
  `reuse`, why no lower rung fits.
- **Placement**: **promote** to `testprotocols` or `testoperations`, or
  **keep local** with the trigger that would promote it. For a promote
  item: **plugin-staged** (a `PROMOTED_AS = "module:Symbol"` marker in the
  consumer) or **carried patch** (an `Upstream-Status:` header on a fork).
- **Affected**: existing symbols, consumers, drivers.
- **Neutrality evidence**: the domain's reviewed-family list, and how each
  family expresses the need. Vendor and tool names go here and nowhere
  else.

## The neutrality rule

This repository is public. No organisation or customer names, sites,
hostnames, addresses, people or ticket ids anywhere in the document;
vendor and tool names only inside Neutrality evidence; the originating
use-case id is allowed as a traceability key. Documentation uses the
RFC 5737 / RFC 3849 address ranges. A violation is a blocking condition
returned before any design question is answered.

## The placement ladder

Every operation a change adds reaches the contract by one of six mechanisms.
They cost different parties different things, so a proposal or an archetype
design places each operation on the lowest rung that genuinely fits, and
says why for every item above rung 2:

| Rung | Mechanism (value) | Cost |
| --- | --- | --- |
| 1 | driver-only (`driver-only`) — no contract change | none |
| 2 | reuse an existing capability as-is (`reuse`) | none |
| 3 | a defaulted field on an existing model (`defaulted field`) | none: existing drivers compile unchanged and fill the default |
| 4 | a white-box extension of an existing capability (`white-box`) | none for existing drivers; optional by construction |
| 5 | change an existing protocol: add a member (`extend`), rename or retype with a deprecation period (`deprecate`), and later remove the deprecated form (`remove`) | paid by consumers when they adopt the release that carries it — they pin a version range, so the timing is theirs (below) |
| 6 | a new capability (`new capability`) | grows the capability set, which costs structure and maintainability for as long as it exists |

**Rung 5 before rung 6.** Change an existing protocol rather than add a
capability. Add a new capability only when no existing protocol owns the
concern, or when extending would leave a whole archetype that composes the
protocol permanently unsupported (the splitting argument: a protocol that
half its archetypes can never satisfy promises less than it says). Group the
operations of one concern into one capability, never one capability per verb.

**How rung 5 is done.**

- **Extend.** Add the member. Implementers that cannot support it yet add a
  one-line stub raising `NotSupportedError`. A MINOR release; the changelog
  entry is under *Breaking for driver authors* with the stub as its
  migration line.
- **Rename.** A capability or model class keeps its old name for the
  deprecation period, marked `@deprecated` (type checkers report each use;
  `testprotocols` carries no runtime transition code, so nothing warns there
  at run time), or kept as a plain alias of the new class (`Old = New`),
  which keeps every released annotation that names the old class valid; the
  alias states the deprecation in its docstring and its register row has
  kind `alias` (type checkers do not report its use; the alias form does not
  fit where a registry key or a loader keys on the old class itself); tests
  and drivers keep working unchanged. A
  model field rename declares both names for the deprecation period: a
  driver fills either, and `testoperations` reads whichever is filled. A **protocol
  method rename** declares both names too, and implementers add the new
  one and let the old one delegate to it; but a structural protocol is
  satisfied only by an implementer that has every member, so the new name
  is a new member and the rename breaks every implementer on its own. It
  therefore lands in the same release as an `extend` of that protocol,
  whose migration line covers it, or is itself recorded as `extend`. The
  old name is removed after the period (`remove`).
- **Retype**, keeping the name:
  - *values going in* (parameters, constructor fields) — **widen, then
    narrow**: accept the old and the new type for the deprecation period
    (`E | str`; a record field holding a grammar as text keeps its released
    field, widened to `… | None`, beside an optional typed field), then
    narrow to the new type. The protocol carries no conversion code: a
    driver converts at its boundary, and `testoperations` reads either form;
  - *values coming out* (return types, fields tests read) — an **opt-in
    selector**: `form="legacy"` stays the default for the period while
    callers opt into `form="current"`, the default then flips, and the
    selector is removed after a second period;
  - only when neither fits, **rename, then reclaim**: a temporary name
    carries the new type, the old name is removed after the period and
    reintroduced with the new type, and the temporary name is deprecated in
    turn.
- **The deprecation period** lasts until the first release 6 months after
  the release that deprecates it. It is announced by a *Deprecated* changelog
  entry and a row in the deprecation register,
  `packages/testprotocols/DEPRECATIONS.md`, and a deprecated member or
  class carries the `@deprecated` marker (passed `category=None`: type
  checkers report each use, pyright in strict mode and mypy with
  `enable_error_code = deprecated`, as this workspace configures it). The
  one exception is a renamed class kept as a plain alias, which carries no
  marker and states the deprecation in its docstring
  (`docs/architecture/precise-types-design.md`, the alias exception to C2).
  `testprotocols` carries no runtime transition code and nothing warns
  there at run time; a `testoperations` operation's own released form
  warns at its caller (`_compat.coerce_enum`, `_released.ReleasedMapping`).
  A consumer reads a text/typed field pair
  through the public `testoperations.pairs` readers. A released record
  field may be widened to `… | None` without a period only under the
  no-period exception, whose two conditions are stated in
  `docs/architecture/precise-types-design.md` ("The no-period exception").
- **Change at once.** A released function changes without a period only where
  the old and new behaviour cannot exist side by side with one meaning, or the
  old result was silently wrong. The proposal states the result of a consumer
  check. "The no-period exception" of
  `docs/architecture/precise-types-design.md` is one case of the first ground,
  for a record field, and stays as it is.
- **Operations honour the period.** A published `testoperations` operation
  that calls a renamed or retyped member keeps working with a driver that has
  only the old form, for the whole period: it uses the new form when the
  driver has it and falls back to the old one otherwise, so an operation
  whose name did not change never breaks a consumer who has not migrated.
  The fallback is removed in the release that removes the old form, and the
  operation's changelog entry is *Changed*, not Breaking.

A proposal names each item's rung on its **Mechanism** line; `hygiene`
checks that every item names one.

## What a proposal is judged against

The review answers these questions, in this order, for every item:

0. **Neutrality.** Does the document meet the rule above? A miss ends the
   round here.
1. **Recorded decisions.** Is it in line with `docs/architecture/`,
   including recorded prior decisions? Reopening one needs new evidence,
   argued explicitly.
2. **Vendor and tool neutrality.** Does it hold against the domain's
   reviewed-family list, as recorded in the domain's design document? A
   domain with no recorded list gets a proposed list, presented as
   proposed, and ratifying it becomes a condition.
3. **Placement ladder walked.** Can the need be met in the driver or plugin
   without changing a contract? Promote is earned, not the default. When a
   contract change is earned, the item sits on the lowest rung of the
   placement ladder that fits — an existing protocol changed before a new
   capability is added — and its Mechanism says so.
4. **Correct home.** `testprotocols`, `testoperations`, or plugin-local?
5. **Overlap with capability protocols.** Is there an existing protocol or
   a sibling of one?
6. **Overlap with operations.** Is there an existing operation, or a
   consumer reconstructing one field by field?
7. **One consumer, and why now.** The GAPS freeze bar wants a test that
   needs the shape, ideally two consumers agreeing before the design
   freezes. A proposal from one consumer says what substitutes for the
   second: for a capability protocol, neutrality evidence across the
   domain's reviewed-family list is the accepted substitute; for an
   archetype core, the ratified family list, the sourced matrix and the
   reference corpus (`docs/archetypes/README.md`); for a boundary view that
   folds several devices, a second consumer is still required and the item
   defaults to plugin-staged or keep-local with the trigger recorded; for an
   archetype tier, support on a majority of the ratified list substitutes
   for it, otherwise a second consumer or a second trigger family does
   (`docs/archetypes/README.md`, "The evidence bar").
   **Corpus impact:** for an item that touches a capability reachable from
   an archetype in the reference corpus, the review states how many
   reference families could implement it. At or above the core threshold
   (every trigger family and a majority of the ratified list), the item is
   promoted on condition that every reference driver implements it before
   the `feat:` PR merges; below it, the item is a tier or optional member,
   or keep-local, and the count is the argument. Those implementations have
   the plugin driver shape and acknowledge every call
   (`docs/archetypes/README.md`, "The reference corpus").
8. **Every write verifiable.** Each member that changes device state has a
   read in the contract that shows the effect — `set_x` beside `get_x`, an
   `add` beside the list or get that finds it — so a test can show the
   state after the write. A member with no
   state to show (a reload, a session reset, a lease renewal) is a
   **lever**, and the item names the observation that confirms it (the boot
   wait, the uptime, the session or lease state). A write-only member with
   neither is `not met`: no test could ever show that it worked.
   A write changes nothing its paired read does not show; a setting it depends on has its own
   read and write, and the write is sent whatever that setting's state
   (`docs/archetypes/README.md`, "No side effects").
   The member promises its **acknowledgement**, not the device's resulting
   state: the call returns normally only when the family acknowledged the
   write, and raises a rejection error when the device refused it. Whether
   the device then holds the state asked for is what the paired read is
   for: the test confirms it, directly or through a `testoperations`
   operation, when its own assertion would not reveal the failure. A
   driver does not read the state back after a write
   (`docs/archetypes/README.md`, "Write outcome"). What the device
   normalises on a write (ordering, filled defaults, a mode it forces) is
   stated in the member's docstring, so the test compares with that
   knowledge; a normalisation the item leaves unstated is a condition.
   For each write a reviewed family realises in more than one device step
   (a list replace, delete-then-create, an ordered restore), the contract
   states its failure outcome: a write rejected at any step raises naming
   the step, and the driver writes nothing on the failure path. The state
   is then the as-found state where the family's own mechanism gives it
   (one commit of a candidate configuration, a transaction), and otherwise
   the steps applied before the rejection; which it is, is a per-family
   fact in the matrix or a `lossy:` line, never something the driver puts
   back. A multi-step write with no stated failure outcome, or one whose
   docstring promises the as-found state on every family, is `met with
   conditions`.
   A member whose effect a family applies to the device asynchronously (a
   controller that stores the change and pushes it later) promises the
   controller's acknowledgement; the item names the read that shows the
   device-side effect and the `testoperations` wait that observes it
   (question 11, Orchestration).
9. **Precise types.** Every member and model the item adds or changes is
   typed precisely, so that the structural check of a `Protocol` verifies
   something: no `Any` or `object` in a signature or field; a value from a
   closed set (a mode, state, action, direction or protocol) is an `Enum`,
   never a free-form `str`; `str` only for open values; records are
   dataclasses, never a `dict` or a bare `tuple`; an absent value is
   `X | None`, never an empty-string sentinel. An imprecisely typed added
   or changed member is accepted with the precise type as a condition. An
   existing member the item does not touch is noted, not blocking;
   retyping one is a rung-5 `deprecate` (widen, then narrow), named as the
   item's Mechanism.
10. **Proportionality.** Does each typing or contract change strengthen the
    static checks enough to justify its maintenance cost? The review flags:
    an `Enum` with an `OTHER` member that stands for device words the enum
    does not name (a member naming a closed remaining case is not one:
    question 12), or a raw-word companion beside it; an
    enum over a vocabulary that vendors extend; runtime transition,
    coercion or validation code in `testprotocols`; and a precise type
    forced where an honest `str` (the device's own word, an open value) is
    the contract. The rules a typing change is held to are C1 to C6 of
    `docs/architecture/precise-types-design.md` ("The contract model").
11. **Method grain.** Each member means one transition from one stable
    state to another: the device holds the end state without further
    driver action, the member's paired read shows it (question 8), and it
    is the same state on every family that implements the member. The
    review applies the checks below to each added or changed member, and to
    each existing member an added one overlaps.
    **Atomic.** No window inside the call: no in-between state, made by
    the driver's sequencing of device commands, that traffic or another
    management session can observe and the paired read cannot show (an
    access list replaced in place while bound; unbind, change, rebind;
    remove-then-re-add of a route or NAT rule). What the device itself
    does after one atomic change, such as a protocol reconverging, is the
    member's documented behaviour, not a window.
    Atomicity is decided at three levels. The shape: the Atomic and
    Orthogonal checks on the member set, which only a split or a merge
    changes. The driver: a window a documented mechanism avoids (a second
    generation and a binding swap; one commit of a candidate
    configuration) is a condition on the driver. The family: a window no
    documented mechanism avoids is a `lossy:` line with its source.
    A window is worked at the driver level first. The review looks for the
    family's mechanism, and a comparable driver's, before it asks for a
    split; until that search is exhausted the window is not a defect of
    the shape.
    **Orthogonal.** No member writes a concern another member of the
    archetypes composing the capability writes. A member whose transition
    includes a concern another member writes is split there, one member per
    shared concern, the unshared remainder staying whole; a member none of
    whose parts another member writes stays whole, however many device steps
    it takes. Translation — rendering the neutral model in a family's syntax
    and parsing it back (rule lists, NAT rules, shaping classes, zones) — is
    one concern, shown correct by driver tests against recorded device output.
    Where a family cannot write a member's concern without displacing
    another's object (one filter slot shared by an access list and a QoS
    classifier), the write refuses with `NotSupportedError` naming what
    occupies the slot; it never disturbs the other concern. Where two members
    share a *value*, the write is sent, both reads report the new value, and
    the driver states the shared place (`docs/archetypes/README.md`,
    "Shared-object scope").
    **Granularity.** The object is the unit the device operates on. Several
    read/write pairs may share the values of one object, no value in two
    pairs, and its removal stays with one function, which takes the object
    whole. This is a rule for designing a member. Where the contract has one
    setting in two pairs today, "Shared-object scope"
    (`docs/archetypes/README.md`) says how a driver behaves until the contract
    is corrected.
    **Covered.** Each member resulting from a split is core when it meets
    the core threshold, otherwise a tier member. If most ratified families
    cannot hold the intermediate states, the unsplit member stays core and
    the split members are a tier. A family left with no route to the end
    state is a GAPS pointer; a coarser member defined by the split members
    (the same end state and paired read as calling them in sequence) is
    added only when a consumer needs that family to reach it.
    **Orchestration.** A sequence of steps over time (configure a probe,
    wait, read, remove it), or an input derived from another capability's
    state, is broken into thinner members that a `testoperations`
    operation combines; the operation owns the order and the cleanup on
    every exit, an abandoned wait included, and tests that path.
    The contract states no combined outcome of members and prescribes no
    call order: what a member does may depend on the state earlier calls
    left, and combining members, two on one interface included, is the
    test designer's choice. An avoidable window, an overlap left unsplit
    in an added or changed member, or an added member that overlaps an
    existing one without its split, is a condition; an overlap in a
    released member is split through rung 5 of the placement ladder. A
    split that adds members no other member overlaps is a note under
    question 10.
12. **Unambiguous members.** Each member, field and value the item adds or
    changes means one thing on every family that implements it, so that a
    test written against it is right on each of those families, or fails
    where a family refuses. A member that answers with a plausible value
    meaning something else on one family gives a wrong test result nobody
    is told about; a refusal is found the first time the test runs.
    Portability across families is weighed against this and does not
    outrank it: the test design knows which kind of device it targets.
    Nothing is left for a driver to interpret. The review applies eight
    checks to each added or changed member and model.
    **One meaning.** Where reviewed families hold the concern in different
    forms (outbound translation as a switch per uplink on some, as a rule
    table on others), the item has one member or pair per form
    (`NatRules.get_uplink_translation` / `set_uplink_translation` beside
    `get_outbound_rules` / `set_outbound_rules`), and a family refuses the
    form it does not hold, whole. Members split by meaning are not
    siblings (question 5): each has its own state and its own paired read.
    Where a driver would otherwise have to interpret (which object a name
    means, what a switch does, which of two device words applies), the
    item adds a member or a tag instead, also when only one reviewed
    family shows the concept today: the other families report a fixed tag
    value or refuse. Question 7 and the placement ladder do not bar this,
    because such a member or tag makes an existing member unambiguous and
    adds no concern: it sits on rung 3 or 5, its neutrality evidence is
    each reviewed family's form, fixed value or refusal, and the corpus
    impact count still places it in the core or a tier, while a new
    concern meets question 7 in full.
    One member stretched over two forms, with the difference left to a
    docstring or to the driver, is a condition.
    **Values carry their meaning.** No value has two meanings. `None`, `0`,
    `""`, `False` and an empty collection each state one thing, named in
    the docstring. Where a second situation exists (the device publishes
    nothing; nothing is configured; the figure does not apply; the device's
    word covers two states), it gets a tag or an enum member of its own
    (`ProbeVerdict.NOT_REACHED` beside `UNREACHABLE`; `UptimeStart`). A
    state or status enum that a driver fills from the device's own words
    has an `UNKNOWN` member for a word the driver does not recognise
    (`UplinkTranslationState.UNKNOWN`, `NtpSyncStatus.UNKNOWN`), and a tag
    that a family may not state has an `UNSTATED` member
    (`CpuCoverage.UNSTATED`, `ProbeSpan.UNSTATED`). Neither is the `OTHER`
    question 10 rejects. That `OTHER` stands for device words the enum
    does not name, which makes the vocabulary open; `UNKNOWN` and
    `UNSTATED` name no value: they say the driver cannot tell. A member
    that names a closed remaining case is neither
    (`UplinkTranslationState.OTHER`: translated, but not to the uplink's
    own address) (`docs/architecture/precise-types-design.md`, "The
    cannot-tell member").
    **Ask or tag.** What the caller can choose between is a required
    request parameter, typed as an enum and refused per value where a
    family cannot give it (`DeviceHealth.read_cpu_load(scope: CpuScope)`).
    It has no default, and "whichever the device gives" is an explicit
    member the caller passes (`CpuScope.ANY`). What the device fixes is a
    tag on the result: what a figure covers (`CpuLoad.percent_scope`), the
    window it averages over (`CpuLoad.percent_window_s`), where a counter
    starts, the span of a set of figures. The request and the result take
    two enums where their members differ: a member only a caller can ask,
    or one only a device can report (`CpuScope` and `CpuCoverage`).
    **Identity.** A record's key, a `dict` key and every argument that
    selects an existing object (of a get-one, edit, remove, enable or
    disable member) are the device's own key for the object, with every
    part that makes it unique: a route is its name within its routing
    instance; an uplink is the interface the device names, or the uplink's
    own key where one interface carries several, and a label the device
    attaches to the uplink is an attribute. The docstring states the
    key. The same object has the same key in every member of the
    archetypes composing the capability. A selector two held objects
    answer to is refused, never resolved by picking one, except by a
    removal by key, which removes every object under the key
    (`docs/archetypes/README.md`, "Nothing picked"); in a list write,
    requested entries are paired with held ones by the key, never by
    position or by a label (`docs/archetypes/README.md`, "Matched by
    key"). A key that is unique on some families only, a label used as a
    key, or a selector resolved by picking, is a condition.
    **Omission.** A write that takes a complete list or record never gives
    a missing entry a meaning of its own: not "leave as is", not "turn off". A
    field whose docstring says that `None` makes no statement is no missing
    entry (`docs/archetypes/README.md`, "`None` in a request"). An entry the
    paired read reports and the member cannot remove is
    listed in every request, and a request that omits it is refused per
    value. The subnet list of `SiteToSiteVpnConfig` states advertisement,
    not existence: each local subnet the read reports is listed, with
    `VpnSubnet.advertise` false where it is not advertised.
    **Visibility.** The contract, not each single pair, gives visibility of
    every value the reviewed families hold on an object. A value no read
    reports and two families hold is a field; one that a single family holds
    goes to a product-specific function or is listed as not covered (one
    stated exception: `docs/archetypes/README.md`, "The evidence bar"). This is
    about a missing value: a member with two meanings is split or tagged also
    for one family, as *One meaning* says. No read leaves an object out
    because the record cannot state it: the object is reported with the fields
    the record has, a rule names the match conditions it does not state
    (*unreported_matches*), an SLA policy the conditions it does not state
    (*unreported_conditions*), and the read raises only where a reported field
    would be false or two objects differ only in something unreported
    (`docs/archetypes/README.md`, "Read and write reach"). An object's own
    state has a field where at least two reviewed families document the form.
    A read that looks complete and is not is a condition.
    **One device list.** Where several members read or write one device list
    or object, the contract says so, and the position of each member's entries
    across the members is readable, or fixed by a rule the contract states
    ("Matched by key"). A member's entry is never placed relative
    to another member's entries on a guess. Two functions that write one
    device setting are a design issue: a proposal gives the setting one
    function. Until it does, each write is sent, both reads report the new
    value, and the driver states the shared place; a write that would displace
    another member's object is refused (`docs/archetypes/README.md`,
    "Shared-object scope").
    **Kinds of state.** No field and no enum holds both a setting the caller
    writes and a finding of the device. A value that says someone switched
    the object off sits in the object's configuration record; a status enum
    has no such value.
    For an item that adds or changes a `testoperations` operation, the
    eight checks apply to the operation's parameters and result, and three
    more to what it composes.
    **Cannot-tell values.** The operation's docstring names the tagged
    values it acts on and says how it treats the others: a value that says
    the driver cannot tell (`UNKNOWN`, `UNSTATED`, a `None` that means "not
    published") never counts as the state the operation waits for or
    asserts, and never as its opposite.
    **The caller's choice.** The operation takes what the capability made
    the caller choose as a required parameter of its own and passes it
    through: it never chooses for the caller.
    **No mixed figures.** The operation does not combine the results of
    members with different meanings, or figures whose tags differ, into
    one figure or verdict.
    A member with two meanings, a value with two meanings, a defaulted choice,
    an incomplete key, a selector resolved by picking, a missing entry given a
    meaning, a read that looks complete and is not, or a write that changes
    what another member's read reports without the driver stating the shared
    place, in an added or changed member is a condition. In a released member
    the item does not touch it is a note, and correcting it is a rung-5 change
    of the placement ladder.

When the verdict hinges on a claimed vendor or tool behaviour, the review
verifies it against published documentation and cites what it checked.

## The review response

The review team posts one GitHub PR review whose body is:

```markdown
## Review response (testprotocols review team, YYYY-MM-DD)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept / accept with conditions / decline | yes / heavier than needed / no | one line |

### 0. Neutrality
...
### 7. One consumer, and why now
...
### 10. Proportionality
...
### 11. Method grain
...
### 12. Unambiguous members
...

### Conditions
- C1 (P1): ...

### Notes
- N1 (P1): ...
```

Decisions per item are `accept`, `accept with conditions` or `decline`.
The `Proportionate (Q10)` column answers question 10 for the item: `yes`,
`heavier than needed` or `no`. The PR-level verdict, which sets the
`review` check, is `approve`, `approve with conditions` or `request
changes`. Conditions are numbered `C1`, `C2`, ..., notes `N1`, `N2`, ...,
and each names the item it binds or concerns. `### Conditions` reads
`None.` when there are none; `### Notes` is left out when there are none.

A review separates **Conditions** (blocking: each must change before the
merge) from **Notes** (non-blocking: an observation or suggestion that may
go to a follow-up). The verdict is set by the conditions only; a note never
moves it. Notes follow the Conditions under their own `### Notes` heading.

The contributor, or a maintainer using *allow edits by maintainers*,
appends the block verbatim to the document after a `---` rule in the next
push. The agent never commits to the branch: authorship and sign-off stay
the contributor's. The document, not the PR conversation, is the record.

## The code and release reviews

A `feat:` or `fix:` PR is read by the code reviewer, a `release:` PR by the
release reviewer, against the same rule as proposals: the criteria are
public, the method is not. Each posts one review whose body is a
per-question table followed by one section per question and the
conditions, and sets the `review` status from the table. A PR that takes
two reviewers (a `feat:` that also touches a decision file) gets two
reviews, and the worst verdict sets the status.

**The code reviewer's questions**, in order:

1. **Proposal coverage.** Every shape change is covered by a merged
   proposal's accepted item (path and item id cited in the body), or the
   body says `no proposal` with a one-paragraph rationale.
2. **Conditions met.** Every condition the cited proposal's review recorded
   for an implemented item is met and cited.
3. **Contract rules.** `Protocol`-typed boundary, typed models, no vendor
   leakage into a shared contract, no sibling of an existing protocol or
   operation, no forwarder or test plumbing in either package. Every added
   or changed signature, field and model is typed precisely (proposal
   question 9): a public member typed with `Any` or a free-form `str` for a
   closed set is `not met`, and every added type-checker suppression names
   its error code and says why.
   Every added or changed member, model and operation is unambiguous
   (proposal question 12): a value with two meanings, a defaulted choice
   the proposal made the caller's, a key that is not the device's own, a
   missing entry given a meaning, a read that looks complete and is not,
   a write that changes what another member's read reports without the
   driver stating the shared place, or an operation that counts a cannot-tell value as a state, is `not met`
   where the accepted item does not record it.
4. **Tests for both outcomes.** Every new or changed symbol has a test for
   the positive path and one for the negative or edge path.
5. **Changelog entry.** Present under the right package and subsection, in
   the entry format, with a migration line for a breaking change.
6. **Neutrality** of code, comments, tests, fixtures and docstrings.
7. **Corpus coverage.** For a PR that touches a capability reachable from an
   archetype in the reference corpus: every new or changed member is
   implemented by every reference driver, each mapping cites its source,
   and an unsupported cell raises `NotSupportedError` with a source. The
   companion implementations have the plugin driver shape, acknowledge
   every call and keep vendor responses in typed records
   (`docs/archetypes/README.md`, "The reference corpus"). Each deviation the
   PR's body lists ("Stated deviations") is accepted or refused here. The
   `conformance` status is the deterministic half; this question applies
   once a corpus archetype exists.

**The release reviewer's questions**, in order:

1. **Versions and the pin.** Both versions equal the title and the changelog
   heading; `testoperations` pins `testprotocols>=X.Y.Z,<X.(Y+1).0`.
2. **Bump severity.** MINOR if the released section has a breaking entry in
   either package, PATCH otherwise; never an empty section.
3. **Breaking entries complete.** Old shape, new shape, migration line, and
   *proposed as* where the merged path differs.
4. **Every merged change has an entry.** Every merge since the last tag that
   touched package source is cited; no entry cites an unmerged PR.
5. **Cited proposals exist** on `main`.

The response body:

```markdown
## Review response (testprotocols review team, YYYY-MM-DD) — code | release

| Question | Answer | Reason |
| --- | --- | --- |
| 1. ... | met / met with conditions / not met | one line |

### 1. ...
...

### Conditions
- C1 (Q4): ...

### Notes
- N1 (Q3): ...
```

The verdict is `approve` when every row is `met`, `approve with
conditions` when none is `not met`, `request changes` otherwise. On a
`release:` PR only `approve` passes the `review` check; `approve with
conditions` sets it to failure.

As for proposals, **Conditions** block the merge and **Notes** do not: a
row is `met with conditions` or `not met` only for a condition, and a note
(a follow-up suggestion, a style preference) leaves it `met`. The mechanical
changelog and register format (fields, `module:Symbol` form, citation, PR
number, register parity) is checked by `hygiene` (CONTRIBUTING.md, "The
hygiene gate"), not by the reviewers; question 5 reads an entry for its
content: right package and subsection, accurate behaviour, a migration line
for a breaking change.

## Rounds

The contributor answers with an **Outcome** section (per item: decision,
date) or one revision in place with the round set to 2 and the round-one
response left below. Three rounds (two for a proposal whose review began
before 2026-10-19); a status refresh after an approve verdict
(CONTRIBUTING.md, "A PR's life", step 4) is not a round. After the last
round without agreement:

- a keep-local item is the consumer's call, recorded with the maintainer's
  reservations verbatim;
- a declined promote item may be implemented locally, recorded as
  `consumer decision — implemented locally after decline` with the
  objection and resubmission conditions copied in. A later proposal that
  meets those conditions is a new document citing this one.

## Merge

A maintainer merges once every item has an Outcome, declined and
kept-local included. At merge the maintainer writes a pointer in
`packages/testprotocols/GAPS.md` for every keep-local trigger and every
declined item, naming the proposal path and its conditions; the `hygiene`
job checks on later `proposal:` and `release:`
PRs that the pointer exists.

A proposal whose contributor has gone silent for 60 days after a review is
**closed, not merged**: the maintainer comments `closed — contributor
inactive` and closes the PR. The document stays on its branch; the closed
PR records that the need was raised. Merged proposals are the corpus every
later review reads, and an unfinished document must not enter it. A later
proposal for the same need cites the closed PR.

## After the review

- The merged document is the design record.
- The implementation arrives as a `feat:` PR citing the proposal path and
  item ids; the code reviewer checks it against the recorded conditions.
- A live run that forces a change is recorded as a dated **Design delta**
  section appended to the merged document, in a `delta:` PR that touches
  that one file. A delta that changes no accepted contract is answered
  `records only, merge on sight`; one that changes an item's signature,
  models or placement gets the per-item table and an Outcome per changed
  item.
- A reshape at the implementation PR is recorded as a design delta in the
  same PR, and the changelog entry carries the *proposed as* field.

## Consumer-side conventions this repository recognises

- A **plugin-staged** addition declares `PROMOTED_AS = "module:Symbol"`;
  the merged symbol path in the changelog entry is the value the marker
  must carry after switch-over.
- A **carried patch** on a fork carries `Upstream-Status:` with one of
  `Pending`, `Submitted <PR url>`, `Backport <version>`,
  `Denied <reason>`, `Inappropriate <reason>`. A fork header in any other
  state is one this repository makes no promise about.
