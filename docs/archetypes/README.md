# Introducing a device archetype

A device archetype is the vendor-neutral shape tests are written against for
one device class. Introducing one is not a proposal for a symbol: it is a
survey of how the vendor offerings in a device category publish their
operations, carried out to arrive at a method set that is neither too narrow
(one vendor's model in neutral clothing) nor too wide (members no family can
satisfy). This page is the canonical statement of how that is done here. The
reviewer's working method is not published (CONTRIBUTING.md, "How this
differs from a typical GitHub project").

A consumer **requests** an archetype; a maintainer runs the work. The design
still passes agent review before it merges.

## The stages

One document, `docs/architecture/<slug>-protocol-design.md`, grows through
the stages. Its **Status** names the stage: `chartered` → `accepted for
verification` → `verified`.

| # | Stage | Where | Reviewer | Exit |
| --- | --- | --- | --- | --- |
| 0 | Request | issue from the `archetype-request` template, or a private request held by the maintainers | maintainer | a charter is opened, or the request is declined with the reason |
| 1 | Charter | PR `charter: <slug>`, merged to `main`; adds the document with Status `chartered` and only its Charter section | archetype reviewer, charter questions | merge ratifies the class definition and the reviewed-family list; it commits scope only, no contract |
| 2 | Exploration | branch `archetype/<slug>`, no PR | none | the maintainer opens the design PR |
| 3 | Design | PR `archetype: <slug>`, the document only | archetype reviewer, design questions; three rounds | verdict not `request changes`, every manifest row has an Outcome, Status `accepted for verification`; **not merged** |
| 4 | Verification | the same PR gains the core code, tests and changelog entries; a reference driver per ratified family is written in the private corpus | code reviewer and archetype reviewer, verification questions | `conformance` green; every finding folded back into the document in place and recorded in its review record |
| 5 | Land | merge with Status `verified`; then a `release:` | release reviewer | tag, publish |

Nothing but the charter reaches `main` before verification: an accepted
design on `main` is a recorded decision every later review reads.

A tier below the majority, left `tier-staged`, becomes a GAPS pointer at merge. When its trigger
fires (a second consumer or a second trigger family), it arrives through an
ordinary `proposal:` citing the design path and row id, and its reference
drivers arrive with the implementing `feat:` PR.

A charter that cannot be agreed after three rounds is closed, not merged. A
status refresh after an approve verdict (CONTRIBUTING.md, "A PR's life",
step 4) is not a round at any stage. A
design that fails verification is reshaped on its branch, or its PR is closed
with the reason recorded; the charter stays on `main` with a closing note in
its review record.

## The request

Open an issue from the `archetype-request` template. The consumer's tests may
live in a private repository, so the request states their **intents in
neutral domain terms**, never their code:

- **Device class**, in neutral words, never a product line.
- **Trigger families**, preferably at public version lines. Example models
  from a vendor's public catalog are welcome as illustrations of the class.
  **No inventory**: no counts, no sites, no per-box firmware list. The charter
  turns examples into version lines.
- **Use case ids** (`UC-nnn`), optional.
- **Test intents**, one row per test the consumer needs to write:

  | Intent | Operations exercised | Nearest archetype, and why it fails |
  | --- | --- | --- |
  | one sentence | the operations, neutrally named | the archetype tried, and the over- or under-specification that rules it out |

The neutrality rule of `docs/proposals/README.md` applies to the issue.

**A private request.** When the test intents come from material the consumer
cannot make public, a maintainer records the same fields in the maintainers'
private reference corpus instead of an issue. The charter then lists only the
operations it needs and says that the demand evidence is held privately; the
archetype reviewer reads the private request and answers the demand question
by intent id and by the charter's operations, never by quoting it. A review
that quotes a private request is withheld, like one that quotes the corpus.

## The design document

The document uses this skeleton; `hygiene` reads the Status row, `## 1.
Charter` and `## 12. Landing manifest`.

```markdown
# Design: vendor-neutral **<class>** archetype

| Field | Value |
| --- | --- |
| Status | chartered |
| Author | <handle> |
| Date | YYYY-MM-DD |

## 1. Charter
## 2. Cross-family matrix
## 3. Decision
## 4. The archetype
## 5. Reuse vs. net-new
## 6. Modelling decisions
## 7. Levels
## 8. Driver-facing neutrality notes
## 9. Verification
## 10. Sources
## 11. Open questions
## 12. Landing manifest
## Review record
```

1. **Charter** — the class defined by the operations its management planes
   publish, never by transport, management mode or vendor; the boundary with
   each registered archetype (where it is over- or under-specified for this
   class, and why no tier or extension of it meets the need); the trigger
   families at public version lines; the reviewed-family list, each family
   with a one-line reason in or out. At stage 1 this section is the whole
   document, with the review record.
2. **Cross-family matrix** — operation × family, every cell ✓ / ◐ / ✗ with a
   source; denominators counted against the ratified list; every ◐ listed as
   a verification item.
3. **Decision.**
4. **The archetype** — core plus optional tiers, each tier with its trigger.
5. **Reuse vs. net-new** — every operation the design adds, placed on the
   placement ladder (below): its rung, and for every item above rung 2 why
   no cheaper rung fits; a shared-with table per sibling archetype.
6. **Modelling decisions** — each stated as the decision and the condition
   that would overturn it.
7. **Levels** — sea-level and white-box per `packages/testprotocols/LEVELS.md`.
8. **Driver-facing neutrality notes.**
9. **Verification** — the reference families, and the cells expected to be
   unsupported.
10. **Sources.**
11. **Open questions.**
12. **Landing manifest** — below.

**Review record** — the only place for the design's history; every other
section states decisions only. It holds the charter review, both design
rounds, every verification finding and its fold-back, and the corpus commit
the verification ran against.

Vendor and product names appear only in the matrix, the sources and the
driver-facing notes.

### The landing manifest

| Id | Kind | Symbol | Mechanism | Placement | Breaking | Outcome |
| --- | --- | --- | --- | --- | --- |
| M1 | new protocol / new field / new archetype / new tier / rename / SPLITS entry / GAPS entry / LEVELS entry | `module:Symbol` | a ladder rung, or `archetype` / `record` | `core`, `tier — <tier name>` or `tier-staged — <trigger>` | yes / no | accepted / accepted with conditions / declined, date |

Every symbol change the body mentions has a row. `core` and `tier` rows are
implemented on the `archetype:` PR and get changelog entries citing `<design path> M<n>`.
`tier-staged` rows get a pointer in `packages/testprotocols/GAPS.md` naming the
document before the PR merges at `verified`. A later `feat:` PR cites a row
the way it cites a proposal's `P<n>`.

## The placement ladder

Every operation a design adds is placed on the placement ladder of
`docs/proposals/README.md` ("The placement ladder"): the lowest rung that
genuinely fits, with the reason no lower rung does for every item above
rung 2. The manifest records each row's rung in its Mechanism column, with
`archetype` for an archetype or tier row and `record` for a tracking-file
entry; the Breaking column is `yes` exactly for `extend` and `remove` rows. `hygiene`
checks both.

## The evidence bar

For an archetype **core**, a ratified reviewed-family list plus the sourced
matrix plus the reference corpus substitutes for a second consumer. A core
member is supported on every trigger family and on a majority of the ratified
list; anything else is a tier or a documented per-method unsupported case. A
**tier** is built on the archetype PR when its members are supported on a
majority of the ratified list: its matrix evidence stands in for the second
consumer, as the core's does. Its manifest rows carry Placement
`tier — <tier name>` and are implemented and tested like core rows, and a
family that lacks a member raises the documented unsupported case. A tier
below the majority still waits for a second consumer or a second trigger
family and stays `tier-staged` (amended 2026-10-19; until then every tier
waited).

A change to an existing contract may be proposed at three bars
(`docs/proposals/2026-12-24-driver-rules.md`, P1, item 9). A new field or
function: two reviewed families document it. A new value in an existing
enumeration: one reviewed family documents the word, since without it the read
could only say "unknown". The removal of an ambiguity in an existing function:
no bar; it is split or tagged even where one family shows it
(`docs/proposals/README.md`, question 12, *One meaning*). Where the member is
then placed is unchanged: the paragraph above decides whether it is core, a
tier, or a documented per-method unsupported case.

*Added 2026-12-28.* One stated exception, by the maintainer's decision of that
day (`docs/proposals/2026-12-27-sla-policy-thresholds.md`, P1, *The bar*, and
P2): `SLAPolicy.use_remote_status`, `probe_thresholds`, `best_path_fallback`
and `utilization_thresholds`, and `UplinkSelectionRule.when_no_path_meets`,
each rest on one family. Without a field a test could see the condition and
not set it, since no write takes device words from a test ("Device text is a
signal"). The bar itself does not change.

## The reference corpus and the `conformance` check

The maintainers keep a **private** reference corpus: one reference driver per
ratified family, written against the family's published documentation in the
shape a real driver takes (a `VitroDevice` with the family's transports as
routes and one implementation per capability). Every method carries out the
family's published operation and cites its source; an unsupported cell raises
`NotSupportedError` with the source of the absence. For the device-wide switch
reads that state three cases (`OperatorLogin.get_aaa_model_enabled`,
`FirewallZones.get_zone_firewall_enabled`,
`InterfaceDhcp.get_dhcp_service_enabled`,
`SyslogConfig.get_syslog_enabled`), only a complete command reference,
command tree, or complete reference of the feature's whole configuration
tree, of the family's own operating system, that shows no such switch
establishes its absence: the read returns `None` citing it, the write
refuses, and a device check confirms it later. A procedure, one cited section
or the listing of one hierarchy does not establish an absence; until a
complete reference or a device check does, the read and the write raise
`NotSupportedError`. The drivers validate the
**shape** — that the proposed methods map onto each family's way of working —
not driver behaviour, and they are never run against a device.

Four properties every reference driver shows, because a real driver needs
them and a design that makes them impossible is wrong:

- **The plugin driver shape.** One route holder per transport whose capability
  slots are annotated with the protocol types; every capability aliased from
  the typed route holder onto the driver explicitly, one at a time; static
  conformance checked by the type checker on the concrete driver class, not
  only by `isinstance`.
- **Write outcome.** A write promises its acknowledgement, not the
  device's resulting state: the call returns normally only when the
  family acknowledged the write, and raises a rejection error when the
  device refused it, from the device's own error output or status. Whether
  the device then holds the state asked for is shown by the contract's
  paired read (design question 8) and confirmed by the test, directly or
  through a `testoperations` operation it opts into — never by a read-back
  inside the driver. A read the driver makes before its first write (a
  lookup, a comparison, a value to carry across, a check) is not a
  read-back. The driver cannot tell per call whether an
  acknowledgement was silent about a partial failure; that is a property
  of the family, so a read-back "where the acknowledgement is unreliable"
  is a read-back on every write of that family, paid by every caller,
  needing family-specific equivalence code for what the device
  normalises, and hiding device behaviour a test may want to observe. The
  test, by contrast, verifies a write only where its own assertion would
  not reveal the failure. What the device normalises on a write
  (ordering, filled defaults, a mode it forces) is stated in the
  contract's docstring, as the management-frame-protection rule is, so
  the test author compares with that knowledge. A removal promises the
  same: the acknowledgement of the delete, not the absence. A rejection
  partway through a multi-step write raises naming the step, and the
  driver writes nothing on the failure path: putting the as-found state
  back would make a non-transactional family look transactional, with a
  second multi-step write that can itself fail. The state after a
  rejection is the as-found state where the family commits atomically,
  otherwise the steps applied before the rejection; the driver documents
  which, and a test that continues after a rejection reads it. A lever
  names the observation that confirms it. Where the family applies the change
  to the device asynchronously (a controller or dashboard), the
  acknowledgement is the controller's, and the device-side effect is a
  `testoperations` wait, never a wait inside the driver. A write the
  contract gives no way to show cannot be confirmed by any test — hence
  design question 8.
- **Acknowledged calls.** No call is one-shot. Every call — write, read and
  lever — checks the device's immediate response before using its result.
  The session classifies every response once, per family (error output, a
  commit or check failure, an HTTP status, an error field in a successful
  body), and raises a rejection error, so a test can tell "the device
  refused" from "the device accepted"; this classification is the whole
  of the driver's duty on a write. Where the family publishes a
  positive acknowledgement (a commit confirmation, a created object's id, a
  job id, a status field, a confirmation prompt), the driver requires it and
  fails when it is missing; silence counts as success only where the
  vendor documents a silent success, and the driver cites that source. A
  read whose output does not parse fails; it never returns an empty
  result. A rejection partway through a multi-step write raises naming
  the step and writes nothing more.

  *Messages and warnings.* A device can print messages of its own into a
  session. A read whose command echo, reply or prompt such a message
  interrupted is sent again, a bounded number of times, or raises; it is never
  parsed. A configuration line is never sent again for that reason: where the
  reply no longer shows whether the device took it, the write raises the
  no-acknowledgement error. A warning beside a line the device applied is an
  acceptance. A driver lets a warning it does not know pass only where the
  family's form tells a warning from a refusal.
- **Precise types.** Vendor responses are parsed into typed records at the
  session boundary; `Any` appears only where a third-party signature forces
  it and is narrowed at once; a closed set the driver compares on is an
  `Enum` or `Literal`; every type-checker suppression names its error code.
  The corpus runs mypy and pyright in strict mode.

The corpus is kept current with every archetype that went through this track:

- a change that **extends** such an archetype is promoted only when enough
  families can implement it (the core threshold above), and a maintainer adds
  it to every reference driver before the change merges;
- a change that **narrows** it shows which families no longer satisfy it.

A `conformance` status reports this on every PR that changes package source,
in public terms only: the public symbol and the number of families, never
the corpus content. A pull request from a fork gets `conformance` when a
maintainer runs `/review`. CONTRIBUTING.md lists the required checks. The
review record of a verified design names the corpus commit it was verified
against.

### Verifying a design that predates the track

An archetype that entered the contract before the track (Status
`Implemented`) is verified later the same way: reference drivers in the
corpus, merged to corpus `main`. A `docs:` PR then appends
`## Verification record (<date>)` to its design document and sets Status to
`Implemented; verified <date> against the reference corpus`. The record holds
the corpus `main` commit, the families with version lines, per-family counts
of members mapped, mapped with a stated gap and unsupported, the unsupported
cells by symbol and family, the findings for a later change proposal, and
the `GAPS.md` entries. Nothing else in the document changes, and no package
source; the `GAPS.md` entries the record lists may land in the same PR, as
entries of that file, since a record with its gaps is one decision. No
`conformance` check runs, since the PR carries no package source. Such a PR
takes the archetype reviewer, with the Verification record set below; its
question 5 reads the `GAPS.md` entries as part of the record.

## Driver-facing rules

Twenty-four named rules every driver of a capability follows, each for the members it binds (the
end of this paragraph and "Whom the rule binds" name the limits), beside the properties above ("Write
outcome", "Acknowledged calls"): "Per-value refusal", "Caller error", "Shared-object scope" and
"Asynchronous read", the harmonisation proposal's rules i to iv; "Read and write reach",
"Unrecognised word" and "Nothing derived" (the maintainer's decisions of 2026-12-05, with one clause
of 2026-12-06 that "Unrecognised word" names); and "Reads back", "Matched by key", "Ambiguous
object", "Nothing picked" and "Named statistic" (the maintainer's decisions of 2026-12-07); and
"Undo", "Secrets" and "No side effects" (the maintainer's decision of 2026-12-11, whose scope "Whom
the rule binds" states); and "Own state" and "Kinds of state" (the own-state proposal,
`docs/proposals/2026-12-18-own-state-per-object.md`, which also amends "No side effects", "Read and
write reach", "Ambiguous object" and "Undo"); and "Refusal grounds" (the driver-rules proposal,
`docs/proposals/2026-12-24-driver-rules.md`, which also rewords "Shared-object scope", "Read and
write reach", "Matched by key", "Ambiguous object", "Undo" and "No side effects", takes over the
error of "Which error" in "Own state", and adds "Terms", "Stated deviations" and "Which error"
below); and "One rule table" (the filter-and-NAT-rules proposal,
`docs/proposals/2026-12-25-filter-and-nat-rules.md`, "Design delta (2026-12-26)" and "Design delta
(2026-12-27)"); and "One meaning of `vrf`", "Which lists cover every instance" and "`None` in a request" (the
every-rule-shown proposal, `docs/proposals/2026-12-27-every-rule-shown.md`, P1 and P9); and "Device
text is a signal" and "A condition a test needs has a field" (the SLA-policy proposal,
`docs/proposals/2026-12-27-sla-policy-thresholds.md`, P3). The router-settings proposal,
`docs/proposals/2027-01-02-router-settings.md`, adds to "Shared-object scope", "Reads back" and
"Secrets". The maintainer's
consolidation of the rules of 2026-12-24 added sentences to "Own state" (a
write of a state with nothing held, an object stored as several items, the default of a missing
statement), to "Kinds of state" (the operator switch) and to "Acknowledged calls" (a read before the
first write). They rest on one principle: a write does what was asked on the named object, and is
refused only where that cannot be done exactly, cannot be read back, or cannot be undone; a read is
true, and leaves no object out. The five of 2026-12-07 bind the members added or changed from the
release that adds the rules on; in a released member a miss is a note, and correcting it is a rung-5
change of the placement ladder (`docs/proposals/README.md`, question 12). The clauses the release
adds on addresses, prefixes, host names, MAC addresses and the characters of text, on which read
raises and on the removal by key (the address-family and blank clauses of the three statements below
and the paragraphs that follow them, "Error text" included; under "Reads back", the standard
spelling; under "Matched by key", a list with no stated key; under "Ambiguous object", which read
raises and the removal by key) are not so limited: they bind every member, released ones included,
from that release on. A member's docstring cites a rule by its name (`docs/archetypes/README.md`,
"Per-value refusal") and states only what is particular to the member. The *plane* is the management
interface the driver drives (a CLI, an API or a controller). The error names are the driver's own,
its framework's or one it defines: `testprotocols` defines neither `NotSupportedError` nor the
no-acknowledgement error (`GAPS.md`, 2026-12-02).

**Terms.** A *function* is one read or write of a capability; older text, and
rule text below that was not reworded, says *member*. An *object* is the thing
on the device a function reads or writes: the single operational unit the
function targets. A *record* is the data a function takes or returns to
describe its object. A *driver* implements every function of the contract of
its archetype and stands for the interaction with one device in the testbed;
each device has its own driver. A *family* is a device family: one vendor
operating system or product line.

**Stated deviations.** What binds without exception stays so: every public
docstring, and the three statements below that are contract for every member.
A rule that a member's docstring cites by name binds for that member as its
docstring does. For the other rules, a driver may deviate where following one
on one family costs clearly more than it returns, or gives the caller a worse
result. The deviation is stated with its reason in the driver's docstring and
listed in the body of the public pull request, even where the driver itself is
in the companion branch, and the review grades it with the corpus coverage: an unstated deviation
fails, a stated one is accepted or refused there. A rule carries its reason. A
new rule says which text it replaces, and that text is removed in the same
change. *Why:* a silent deviation cannot be judged; a stated one can.

Three statements are contract for every member:

- A caller error or a refusal is raised before any write to the device.
- A member the family does not support at all is refused and sends nothing.
- A caller error is a `ValueError`; a per-value refusal is the
  unsupported-capability error (`NotSupportedError`). The two are distinct:
  text that no family could accept is a caller error, and a value another
  family accepts and this one cannot express is a per-value refusal.
  The address family follows the same line. An IPv6 address where the
  protocol itself carries only IPv4 (a DHCPv4 pool's DNS servers, its
  gateway, its range) is a caller error, since no family could accept
  it; a well-formed address of a family that this family's form cannot
  take, and another family's can, is a per-value refusal.
  Leading or trailing blanks make an address, a prefix or a host name
  malformed: such text from a caller is a caller error in every family. A
  value the device holds with such blanks is device text, not a caller
  error.

**Which error.** Six questions, asked in this order, pick the error. The order
says which error fits a case that two of them describe; in which order a
driver makes its checks stays outside the contract ("Recommended order").

1. The call is wrong on every family (malformed text, a missing required
   argument, a limit the contract states, the same key twice where the
   contract defines the key): a caller error (`ValueError`).
2. This family cannot do this value: a per-value refusal
   (`NotSupportedError`), naming the value and the way out ("Refusal
   grounds").
3. The call names an object the device does not hold: `KeyError`.
4. The device holds something the record cannot state: the no-acknowledgement
   error, naming the object ("Ambiguous object"). It is never answered with
   the unsupported-capability error, which says that the family cannot do it.
5. This family cannot do this read at all: `NotSupportedError`, the function
   refused whole, nothing sent.
6. The device rejects what was sent: a rejection error ("Write outcome").

A limit that only this family's documentation states is a per-value refusal. Two entries that
collide only under this family's key, where the contract states none or a wider one, are a per-value
refusal ("Matched by key"). A write that names something the read lists, but for which this family
holds no configuration of its own (a port the device lists and gives no settings), is a per-value
refusal, not `KeyError`. *Why:* the caller tells from the class whether to correct the call, choose
another value or another function, or look at the device.

Two cases follow from the fourth question. A write that would keep or change an object its read
raises over raises the same no-acknowledgement error, and nothing is sent. Excepted are what a
cut-off write left ("Matched by key"), also where a function's docstring repeats this rule, and a
case the function's docstring states as an exception (`InterfaceDhcp.set_interface_dhcp`,
`ApplianceVlans.set_vlan`, `HostFilter.block_host`, `AccessLists.set_acl` over a missing or empty
list, and it and `set_bound_list` over login lines that hold different lists). A held entry that cannot be read may be the
one a call names: where any readable part of its key differs from the request, it is another
object, and the write goes ahead; where nothing readable differs, the call raises the
no-acknowledgement error, naming the entry, and nothing is sent. It never raises `KeyError`,
because the driver cannot know that the object is absent.

These statements do not make a driver check every value: outside the fields
named next, a value a driver does not check is written to the device as
given, and the device's answer is the outcome ("Acknowledged calls"). An
address, a prefix, a host name and a MAC address are the exception. Every driver checks
them in every field, from the call's arguments alone and before any request
to the device: blanks, a control character, host bits where a network is
meant ("Reads back") and any other malformed text are a caller error in
every family, and are never written as given. A *blank* is any character
Python's `str.strip()` removes. A *control character* is any character of
Unicode category Cc (the C0 codes, DEL and the C1 codes) and the line and
paragraph separators U+2028 and U+2029, wherever it stands in the text.

One check reaches every text argument, whatever it names: a control
character in any text a caller passes (a name, a description, a comment, a
secret) is a caller error in every family, raised from the call's arguments
alone and before any request to the device. Two cases are outside the
check: a field whose docstring says it carries several lines, and a member
that hands the caller's text to the device as its own input rather than as
a value inside a command the driver builds
(`testprotocols.hw_console:Console.execute_command` and `sendline`, on the
console `HwConsole.get_console` returns). A driver builds the device's
own commands and requests from such text, and a line break inside a value
would otherwise be read by the device as the start of another command.

Every other character in such text is the caller's to choose: a quote, a
backslash, a space, `?`, `#`, `;` or `/`. A driver either writes the value
so that the device holds exactly it, or refuses it per value
(`NotSupportedError`) before any write to the device, naming the value,
where the family's management plane has no form that carries the character.
Written, the value reads back as the same text and takes the same commands
as a plain value would. A driver never writes a changed or shortened value,
and no character of a value ends or alters the command it stands in. A field
whose docstring gives its text a narrower form is checked against that form
first.

A device can hold such text all the same, set by another hand: a host name
with blanks around it, or a prefix with host bits where a network is meant.
A read does not report it as held, since its own write would refuse it, and
does not strip or normalise it, since the device does not hold the result.
The read that would have to report that object fails with the
no-acknowledgement error, naming the object and the field: its own keyed
read, and a list read that includes it ("Ambiguous object"). So does a
write that would keep or change that object. The keyed reads and the
writes of every other object are unaffected. A read-only operational
record, which has no write that could refuse the text, does not fail on
it: it reports such malformed text as the device gives it. A well-formed
address, prefix or MAC address in it is still reported in the standard
spelling ("Reads back").

An object whose read fails this way, or as an "Ambiguous object", can still be
removed: a write that only removes it and names it by its key (its `remove_…`
or `delete_…` member, or the clear its member defines, such as an empty rule
list for one binding) is sent, since it needs nothing the read could not state
("Undo", on removals). A write that would keep or change such an object fails
with the no-acknowledgement error ("Which error"). A whole-list write that
would drop the object only by leaving it out is not such a removal: a
non-empty list fails the same way, and nothing is sent, since the driver
cannot tell whether the caller meant to keep the object; the empty list is
sent and removes it.

Where two or more held objects answer to the key itself, the removal
removes every one of them; nothing is picked, since the caller asked for
the key to be gone. One removal can therefore remove several device
objects. This holds for every removal by key, whether or not the read of
those objects fails. It applies to the key alone: a name that is not the
key (a description, a label) is a selector, and a removal by such a name
that two held objects answer to stays under "Nothing picked", refused per
value and nothing removed. A removal by key that removes some of the
objects and not all (the device rejects a step) raises naming the step ("Write outcome"); the driver
puts nothing back, so the state is the as-found objects where the family
commits atomically, otherwise the removals applied before that step.

**Error text.** A caller error names the field by its path in the request
(`servers[0].host`); it need not show the value, and it never passes on a
library's own message. A per-value refusal names the value it refuses
("Per-value refusal"). A device-side error names the object by its key and
the field; it may quote the line the device holds or the reply the device
gave. An error may show a value the caller passed or the device returned, a
secret among them: the contract does not ask a driver to keep secrets out of
error text. What a test run keeps of its errors, its logs and its read
results is the concern of the test execution (the maintainer's decisions of
2026-12-16 on quoting a held line and on secrets).

**Recommended order.** This paragraph is about when a driver makes its checks,
not about which error a case gets ("Which error"). It is not contract, and a
driver is not graded on it. A check that depends only on the call's arguments
is best made before any request to the device, reads included. The reference
drivers follow this order for the checks they make, as far as the
harmonisation proposal's Design delta (2026-12-03) (e) measured.

- **Per-value refusal.** Where a member's docstring says a value is refused
  per value, the driver raises the unsupported-capability error
  (`NotSupportedError`) naming the value, before any write. Where the
  docstring names another error for a value, that error is raised instead:
  a storm-control unit the driver cannot honour is a `ValueError`
  (`StormControlConfig`), and so is a channel, width, power or mode the
  radio does not support (the `WifiRadio` setters). For a loss of
  precision, see the verification question "Faithful mapping and precise
  types" below.
- **Refusal grounds.** A write that keeps or changes an object is refused only
  where, on the named object, it cannot be *exact* (it would lose something the
  driver can neither read nor carry across), cannot *round trip* (the value
  would not read back: "Reads back"), or has no *way back* (the result cannot
  be taken away through the contract: "Undo"). A refusal another named rule
  asks for is a ground too, such as "Matched by key", "Read and write reach",
  "Ambiguous object" or *Omission* in proposal question 12. Two more grounds are not about a
  condition: no documented form exists, since nothing is invented; or the
  family has no such object. The refusal names the ground and the way out. What
  happens outside the named object is not a ground: it is the device's reaction
  ("No side effects", 1) or another object's state ("Own state").
  "Shared-object scope" names the only exceptions. Nor is it a ground that
  another function can do the same. A documented form whose effect is not
  documented is sent, and the open question is listed with the driver as a
  check still to make. *Why:* each refusal takes a lever away from a test, and
  the grounds say where a refusal stops.

  *A removal* is judged differently, because the caller asked for the object
  to be gone. It is exact when the named object is gone. Its way back is the
  object's own write, which restores what the record states and not the
  settings no read reports. That loss is stated by the member and is no ground
  to refuse ("Undo", on removals).

  *A change of kind.* Where the device holds two kinds as separate objects (a
  DHCP pool and a relay), changing the kind is a removal and a new object: it
  is sent, the old object goes whole, and the driver's docstring states the
  loss. Where one object only changes mode (a switch port), its other settings
  stay or the write is refused. *Why:* a refusal would protect nothing, since
  the caller loses the same settings in two calls.
- **Caller error.** A scope or mode whose required argument is missing
  (`FhsScope.PER_VLAN` with `vlan=None`; `DhcpMode.RELAY` with no relay
  targets) is a `ValueError` on every family that implements the member,
  before any write. Where the check needs a value read from the device (the
  pool bounds of the deprecated `InterfaceDhcpConfig` form, checked against
  the interface's subnet), it follows that read. Two members state in their
  own docstrings that the caller error comes before a per-value refusal: a
  per-VLAN call without its VLAN is a `ValueError` also on a family that
  refuses the per-VLAN scope (`FirstHopSecurity`), and a malformed SHA-256
  digest (`ImageSource.checksum_sha256`) is one even on a family that
  verifies no digest. A family without the member refuses the member whole.
- **Shared-object scope.** A setting several objects share is written, never
  refused for its reach, and never graded unsupported for it; only the
  exceptions named below stay refused. Three steps. (1) Where the device can
  change the named object alone, the driver does that. (2) Where the device
  holds the setting in one place for several objects (a list several interfaces
  use, a profile several ports take, a network, a site or an organisation on a
  controller-managed plane), the driver writes that place and states in its
  docstring (a `lossy:` line) which other objects share it; every read of that
  place agrees. (3) Where most reviewed families hold the setting in one shared
  place, the driver still sends and states, and the case is a question for the
  contract: the setting belongs on the object that holds it. The reach may go
  beyond the addressed device. A driver stands for the interaction with one
  device. Where that device controls a value other devices use, the write is
  allowed whatever its reach; on a controller-managed plane not every value
  written for a device is shared, and for one that is, the addressed device is
  treated as its controller and the scope is stated. Where another component
  controls the value, the write is still sent: what the system then does (it
  passes the value on, restores the earlier one, marks the device out of step)
  is its reaction ("No side effects", 1), a rejection is reported as a
  rejection, and the driver does not read the device's role first in order to
  refuse on its behalf. *Why:* the named object reads back; the effect
  elsewhere is stated; a refusal would take away a lever a test needs.

  *Two functions, one value.* Where two functions reach one setting, both are
  sent, both reads report the new value, and each driver states the shared
  place. A refusal would not give the setting one writer: both functions still
  exist and both read it.

  *A field of the entry alone.* A field whose docstring says that it states only
  what the entry itself holds is not a shared setting where the device holds the
  value on another object: a value is refused per value, naming where the device
  holds it. *Why:* a family can hold both, and the entry would else read a value
  it does not hold.

  *The only exceptions, which stay refused.* First, a slot that holds one
  object at a time and that two functions need, such as one filter slot for an
  access list and a QoS classifier: writing one object displaces the other, and
  the other function's read loses its object instead of reporting a new value.
  The write is refused with `NotSupportedError`, nothing is sent, and the
  message names what occupies the slot, so that the caller can clear it first.
  *Why:* the driver's own command would destroy an object the caller did not
  name. A held policy of the kind `TrafficShaping.set_uplink_bandwidth` itself
  writes, which states no limit, is not such an object: its content cannot be
  told as a limit, and a limit asked over it raises the no-acknowledgement
  error ("Which error"), while `0` is sent as the removal it is. Second, one management service on a list several services share
  (`AccessLists.set_acl`): every list ends by denying everything else, so a
  list meant for one service would cut off the others, possibly the test's own
  connection.

  Third, one routing process that serves several instances or address families,
  in these cases only; a setting the process holds once is otherwise written
  like any shared setting. `Bgp.set_bgp_config` (*One process for all instances*) refuses: the removal
  of the process, and a new AS number the family can only write by removing it,
  while the section of an instance is held; a main-table write whose whole
  neighbour list would have to hold a neighbour of a section; a section written
  while no process is held, which would create the main table's; and a
  section's write with another AS number, which would renumber every instance
  and has a write of its own; and the removal of a peer group that a neighbour,
  a range or a group of another instance or process is still in, which the
  device could answer by deleting them (another process, where the family holds
  its groups for all processes together: the ground is the same). `Ospf.set_ospf_config` refuses a write or a
  removal that the family could only send by removing the part for another
  address family of an OSPFv3 process. *Why:* the ground of the first: the
  driver's own command would destroy, create or renumber what the caller did
  not name.

  Fourth, a port that holds a QoS rule list other than the one
  `SwitchQos.set_rules` manages, where the managed list could take effect there
  only by replacing it
  (`docs/proposals/2026-12-25-router-and-switch-records.md`, P4 and its Design
  delta). No function of `SwitchQos` removes that list, so unlike the first
  exception the caller cannot always clear it. The refusal names the port and
  the list. The way out is a port list without that port. Where the other list
  is bound to the whole switch no port list avoids it, and the refusal says so,
  since it has no way out to name ("Refusal grounds"). *Why:* the ground of the
  first.

  Fifth, a DHCP change after which the server would start or stop serving
  another interface (`InterfaceDhcp.set_interface_dhcp`). The write is refused
  per value, naming that interface, as the removal is. *Why:* the ground of
  the first: the driver's own command would start or stop a service the caller
  did not name.
- **Asynchronous read.** A read the plane computes asynchronously returns
  the completed result, or raises the no-acknowledgement error, the failure
  "Acknowledged calls" requires when a published acknowledgement is
  missing. The driver does not wait inside the read for the computation to
  complete: a wait belongs to `testoperations`, as it does after a write
  ("Write outcome"). A member whose own signature or docstring gives it a
  duration (a wait, a timeout or a measurement window, as `WifiRf.scan` and
  `SiteToSiteVpn.get_vpn_path_metrics` do) is not such a read: it takes
  that duration.
- **Read and write reach.** A paired read and write reach the same
  parameters. A write changes only the parameters its read reports; every
  other parameter of the object keeps the value it holds: the driver
  updates in place, and where the family can only recreate an object, the
  driver carries the other values across or refuses the write. A new
  object the write creates takes the device's own default for every
  parameter the read does not report (or the value its docstring states, where
  the family's form requires one or its default message format is not a syslog
  format: `SyslogConfig.set_syslog_servers`). A change outside the read's reach
  could not be confirmed by the read.

  A setting of the object that the record has no field for is no obstacle. The
  object is reported with the fields the record has, a write that keeps the
  object keeps the setting, and the driver's docstring states which settings
  it knows it does not report. A read raises, naming the object ("Ambiguous
  object"), in two cases only: a reported field would itself be false (a
  negated match, several values where the field holds one, `probe=None` on a
  route that follows a health check the record cannot name), or two objects
  differ only in something unreported.

  *Match conditions.* A rule that also matches on something the record has no
  field for (an application, a DSCP value), or that only applies in a time
  range, is reported, and its *unreported_matches* names the condition in the
  device's own words, with its value (`dscp=46`, not `dscp`), the words sorted;
  the empty tuple means that the reported fields are the whole match. One
  exception, on a port match, is named below. A protocol that `RuleProtocol` has
  no member for reads `RuleProtocol.ANY`, with the protocol among the words. When a later release gives a condition a field of
  its own, its word also stays in the tuple for the deprecation period, 6
  months. During that period a writer may give the field, the word, or both;
  where they disagree, the call is a `ValueError`. On a write, a rule equal to a
  held one keeps that rule and its conditions. A rule that names a condition no
  held rule carries is refused per value, since the record cannot say what the
  condition is. A rule given without the held rule's conditions is another rule:
  it is written as asked, without them. *Why:* without the field, a rule that
  blocks one application reads as a rule that blocks everything between two
  networks. An access-list rule also names there an action that lets traffic
  pass in a way `RuleAction` has no member for (`AccessLists.get_acl`). A
  setting that is not a match condition and has no field is named in the
  driver's docstring only. The conditions of an SLA policy are the exception
  (next paragraph).

  *Conditions of an SLA policy.* `SLAPolicy.unreported_conditions` names, in
  the same form and with its value, each condition of a policy that no field
  states. The words are no part of the key, which is the policy's name. So a
  request that leaves out a held word would change the same policy and take
  away what nothing can put back ("Undo"). It is refused per value, naming the
  word, before any request; removing the whole policy is the way out. A word
  the held policy does not carry is refused per value too. *Why:* without the
  field, a policy that judges a path by such a condition alone reads as a
  policy without any.

  A read-only operational list leaves out a row it cannot attribute and says
  so. No object is left out of a read because the record cannot state it. An
  object's own state is reported in its own field ("Own state"). *Why:*
  leaving an object out hides device state, and raising for the whole list
  lets one unusual object block the reading, and so the writing, of all the
  others; whether the record should define a setting is a question for the
  contract (`docs/proposals/README.md`, question 12, "Visibility").

  It follows that writing back what the read returned (`set(get())`) changes
  nothing on the device; a replace-style write (`set_x(list)`) replaces and removes
  only objects its read reports; removing a reported object removes it whole, its
  unreported settings included ("Undo"); and who created an object plays no part:
  an object the record describes is reported and managed whoever wrote it. A mark
  the driver writes decides only which of two functions a rule of one device list
  belongs to, where its content does not show it. The driver's docstring names the
  one function that reports the unmarked rules, so every rule is visible in exactly
  one place. Interim, for the lists `GAPS.md` (2026-12-26, rules without the
  driver's mark that no function reports) names, and for no other: until a
  proposal decides how such rules are reported, a driver may say that no function
  reports them. The same holds for the objects `GAPS.md` (2026-12-26, objects that
  a read leaves out on some families) names, and for no other: the docstring of
  the read says what may be missing. The contract itself states these exceptions
  (`docs/proposals/2026-12-25-router-and-switch-records.md`, P4 and P14):
  `SwitchQos.get_port_rules`, which has no write, also returns the rules
  `get_rules` returns, marked *managed*; `AccessLists.get_rule_table`, which has
  no write either, returns the rules of the device's one rule table that can match
  a binding's traffic, each with the function or list it belongs to (the
  filter-and-NAT-rules proposal, "Design delta (2026-12-27, first review of PR
  #145)");
  `TrafficShaping.get_shaping_rules`, on a family that holds every `PortMatch`
  for IPv4 packets only, reports a rule on a port without a word for the address
  family, since this is a fact of the family and not of one rule, and the word
  would make a released request read back differently (the same section
  of that proposal; `GAPS.md`, 2026-12-27); and a driver of `GatewayRedundancy` that does not
  cover the IPv6 groups leaves them out and says so. Three more, each without a
  write (`docs/proposals/2026-12-27-every-rule-shown.md`, P3, P4 and P7):
  `L3Firewall.get_rule_table` returns the rules of the device's rule table that
  the rule lists also return, each with its lists;
  `SiteToSiteVpn.get_policy_routes` returns every entry that sends a flow around
  the routing table, those of `get_vpn_exclusions` included; and
  `FirewallZones.list_interface_groups` returns every interface group, the zones
  `list_zones` returns included. A member's docstring that
  defines a mark keeps it. The driver states per member, in a `lossy:` line, which settings of the
  object it knows its read does not report.

  *A whole-list write* replaces what its read reports. An entry the read raises
  over makes a non-empty list raise the same no-acknowledgement error, nothing
  sent, since the driver cannot tell whether the caller meant to keep it; the empty
  list is sent and removes it. An entry that belongs to another function of the
  same device list is not part of this list and is left as held. So is an entry the
  member's docstring leaves out by design, because it is not the caller's
  configuration (an NTP server learnt from DHCP); the driver's docstring says
  so. A reported
  entry that holds an unreported part goes whole when the list leaves it out.

  **Whom the rule binds.** It binds the members the release that adds it adds
  and the members not yet released. A released member is brought under it by
  the released-members proposal announced in PR #115, not by this rule; until
  then it keeps the behaviour its docstring states. The maintainer's decision
  of 2026-12-05, recorded in the Design delta of that date of
  `docs/proposals/2026-12-04-managed-router-scope.md` and in the body of PR
  #115. *Added 2026-12-07*: the released write members that have a paired
  read, of the capabilities the four reference archetypes compose, were
  brought under the rule by P7 of the released-members proposal,
  `docs/proposals/2026-12-05-unambiguous-members.md`. *Added 2026-12-11*:
  "Undo", "Secrets" and "No side effects" bind every write member of every
  capability `ManagedRouterDevice` composes, released ones included (the
  maintainer's decision of 2026-12-11). *Changed 2026-12-24*: the refusal of a
  removal while the object holds settings its record does not report, which P1
  of `docs/proposals/2026-12-11-reversible-writes.md` stated for the removals
  that proposal adds or changes, is withdrawn for every removal ("Undo", on
  removals; `docs/proposals/2026-12-24-driver-rules.md`, P2).
- **One meaning of `vrf`.** `vrf` names the part of the device that has its own
  routes, whatever the family calls it: a routing instance, a segment, a service
  VPN. `None`, also when *vrf* is omitted and the member's docstring says
  nothing else, is the instance the driver works in by default, which its
  docstring names: the main table where the family has one. It has no other name
  here: a driver refuses the family's own name or number for it per value,
  pointing to `None`, and a read reports `None`. Only a record whose docstring
  says that `None` means "the entry names none" differs.

  The name is the device's own; where the family prints none, it is the
  instance's identifier. The empty string is malformed (`ValueError`). An
  instance the device does not hold raises `KeyError` before anything is sent.
  Where the interface does not list every instance, a name the driver cannot
  find is not called missing: it is sent and the device answers, or, where the
  write takes only an identifier the driver cannot find, it is refused per
  value. Where two instances have one name, a read that would report it and a
  call that names it raise the no-acknowledgement error.
- **Which lists cover every instance.** A list member without a *vrf* argument
  whose record has a `vrf` field covers every instance, in the read and in a
  whole-list write. One that takes *vrf* covers the instance named, and no
  other, unless its docstring says that an omitted *vrf* means all.
- **`None` in a request.** It states what the field's docstring says `None` is.
  For a setting that can be absent that is "none held", and a held value is
  removed. Where the docstring says that `None` makes no statement, the held
  value stays, and a read does not give `None` there while the device holds a
  value the field can state. Such a field has another value for "none held", the
  empty tuple for a list, unless a write cannot change it at all.
- **Reads back.** A write never accepts a value it cannot make read back:
  such a value is refused per value ("Per-value refusal"), never dropped,
  rounded or substituted. Nor does it set anything its paired read does
  not report: an existing value is carried, and a new object takes the
  device's own default there (or the value its docstring states, where the
  family's form requires one or its default message format is not a syslog
  format: `SyslogConfig.set_syslog_servers`) ("Read and write reach"). One
  exception: `LinkAggregationGroup.mode` of a group without a port, on a family
  that holds the mode on the ports. No port takes the mode, so any mode is
  accepted and `None` reads back. A second: a request with a burst of
  `None` may read back as the figure the device holds, on the families the
  docstring of `ShapingRule.limit_burst` describes. Three more on the settings of a BGP neighbour,
  each stated on `BgpNeighbor`: `True` on a neighbour in no group reads back as
  `None` where the family stores only the "off", and `ipv4_unicast=False`
  where it stores only the "on"; `None` for a setting
  `maybe_inherited` names may read back as the value that applies; and a stated
  `BgpConfig.peer_groups` may read back with the group the driver makes on a
  family that requires one ("Nothing picked"). Three more, each stated on its
  field: `None` in `SyslogServer.facility` or `AaaServerConfig.timeout_ms` may
  read back as the value the device shows on every entry; and `None` in
  `RoutedInterface.description` may read back as a text the device writes by
  itself, on a family whose pages do not give the form of that text. An address
  or a prefix
  has one standard spelling, the one Python's
  `ipaddress` module prints: an IPv4 address in dotted decimal, an IPv6
  address in lower case with its longest run of zero groups compressed
  (RFC 5952), and a prefix as an address and its length. A read reports
  every address and prefix in that spelling, whatever the device prints. A
  write accepts any valid spelling, compares it with the held value by
  value and writes the standard one; where the field is a prefix, an
  address given without a length is the full-length prefix (`/32`,
  `/128`), and an IPv4 prefix given with a dotted mask
  (`192.0.2.0/255.255.255.0`) is a valid spelling of the prefix with
  that length (`192.0.2.0/24`). A prefix with host bits set (`192.0.2.5/24` where a network
  is meant) is malformed, a caller error in every family: it is never
  written as the network it lies in. A field that is an interface's own
  address with its length keeps those bits. An IPv6 address may carry a
  zone after `%` (`fe80::1%eth0`): the zone is one or more letters,
  digits, dots, underscores and hyphens, and an empty zone or any other
  character in it is malformed, a caller error in every family. A
  well-formed zone on a field or family that cannot carry one is refused
  per value. A zone is compared as written and a read reports it as the
  device holds it. A MAC address follows the
  same rules: its standard spelling is six lower-case hexadecimal octets
  separated by colons (`aa:bb:cc:00:00:01`), a read reports that
  spelling, and a write accepts any valid spelling (hyphens, dotted
  groups, upper case), compares by value and writes the standard one;
  blanks, a control character or other malformed text in a MAC field
  from a caller are a caller error in every family. A host name is one
  or more labels separated by single dots; a label is 1 to 63 letters,
  digits, hyphens and underscores and neither starts nor ends with a
  hyphen; the name is at most 253 characters and carries no trailing
  dot. Any other text in a host-name field from a caller is a caller
  error in every family. Host names are compared without regard to case
  (a name held as `NTP.example` is the entry `ntp.example`) and a read
  reports the name as the device holds it. A read after the write
  returns the same value in the standard spelling, which need not be the
  caller's text.
- **Matched by key.** In a list write, requested entries are paired with held
  ones by the record's key fields (proposal question 12, "Identity"), never by
  position or by a name that is not part of the key. Where the device holds
  two entries of one key, the read reports both, save where the function's
  docstring says that the read raises over them (the server lists of
  `NtpConfig` and `SyslogConfig`, `StaticRoutes.list_static_routes`). A write
  whose list leaves that key out is sent and removes both, the empty list
  included. A write whose list keeps the key is refused per value
  (`NotSupportedError`), naming the entries, and nothing is sent, since the
  driver cannot tell which of the two to keep; writing the list without that
  key first is the way out. It follows that writing back exactly what was read
  stays refused while a duplicate is held. One case is excepted: two held
  entries of one key, or one held object the record cannot state, that have
  exactly the form a cut-off write of the same function leaves. The next write
  completes them, in favour of the entry the request asks for. The driver's
  docstring gives that form and says that what another hand made in it is
  treated alike. An object the function's read does not report, because the
  function's docstring puts it outside what the function owns ("Read and write
  reach"), still counts for placement: where the position of a requested entry
  relative to it is not determined by the request, the write is refused per
  value, naming the object. Where that object belongs to another list of the
  contract in the same device list, and what the two lists mean fixes the
  order, the position counts as determined and the write is sent: where
  traffic passes only if each list lets it through, a block of either list
  goes ahead of an allow of the other, whatever the order of the calls, and
  an order that cannot give this is refused per value, save between the access
  lists of two bindings and for an allow rule that matches replies only
  ("One rule table"). Two rules of different
  lists that both block with different actions (`RuleAction.DENY` and
  `RuleAction.REJECT`, or a `WebAction.BLOCK` URL pattern beside a rule that
  rejects) have no fixed order: the write is sent, the traffic both
  match is blocked either way, and whether the sender gets an answer is not
  promised; the driver's docstring says so in a `lossy:` line. The order inside one
  requested list is never changed: where the order is the list's meaning and
  the device cannot hold it, the write is refused per value, save between
  entries that no traffic can match both of. An order of its own choice
  across two lists is something a caller cannot ask for (`GAPS.md`,
  2026-12-26); a test of overlapping entries puts them in one list. What must
  be clear is the target of each entry. Where the contract states the key (in the record or in the
  function's docstring), a request holding two entries of one key is a caller
  error, naming the key, and nothing is sent: the request is wrong on every
  family. Where the contract states no key and the device keys the entries by a
  field of its own, the driver pairs by that family's key, an address compared
  by value, and two entries that collide under it are refused per value,
  naming them ("Which error"); such a list is a gap for the contract to close
  by stating the key. Where the contract states no key and the device can hold
  the same value twice (a list whose order is its meaning), the request is
  sent as given.
- **One rule table.** Some families hold the rules of all interfaces in one
  table, in which the first match decides. `AccessLists` and `FirewallZones`
  both write into it, and this rule gives each rule its place.
  `AccessLists.get_rule_table` reads the rules of that table that can match a
  binding's traffic, in the device's order; a stage outside the table that can
  decide the traffic first is named in the driver's docstring. Where the table
  judges every packet, a rule that blocks also blocks replies: the caller writes
  the rule that lets them pass (`SwitchAclRule.replies_only`), and the driver
  adds none.

  *An access list.* `AccessLists.set_acl` replaces the list it reads, the rules
  it shares with other bindings included, and keeps the request's order. A
  shared rule (`SwitchAclRule.beyond_binding`) that is held keeps its place
  where the request's order allows it, and is moved only where that order needs
  it, never only to put a block ahead of an allow. The one exception is an allow
  rule with `SwitchAclRule.replies_only`: held or new, shared or not, it stands
  ahead of each rule between two interfaces that blocks. It lets in nothing new,
  and without this "let replies pass, then block one direction" could not be
  written. The binding's own rules, the new shared rules and the closing element
  stand ahead of each rule between two interfaces that lets the binding's
  traffic through, and of a zone's default. An allow rule among these, other
  than one with `SwitchAclRule.replies_only`, stands behind each rule between
  two interfaces that blocks that traffic ("Matched by key"); a zone's default does not count as a rule that blocks. A
  list equal to the read sends nothing.

  Where a rule that the closing element has to stand ahead of itself stands
  ahead of a held shared rule, the closing element stands ahead of both,
  provided that every rule of the request from the shared rule on has
  `RuleAction.DENY`: the same traffic is dropped. Any other order that cannot
  give this placement is refused per value, naming the rules between two
  interfaces in the way, and nothing is sent.

  *Example, a changed shared rule.* The device holds one rule that allows
  `192.0.2.0/24` in from two interfaces, `lan1` and `lan2`. The list of `lan1`
  reports it with `beyond_binding=True`. Sent back equal, it stays, on `lan1`
  and `lan2`. Sent back with `198.51.100.0/24` instead, it equals no held rule:
  the held one is removed, and the new one is written without an interface. It
  then allows `198.51.100.0/24` in from every interface of the device, not only
  from those two. To keep the change on `lan1` and `lan2`, leave the shared rule
  out and write a rule with `beyond_binding=False` through each of the two
  bindings. Each of these two lists is then closed: it denies what no rule of it
  matches.

  *Two bindings.* The same traffic can match the lists of two bindings (ingress
  of one interface, egress of another). They are not judged one after the other.
  A block of either list goes ahead of an allow of the other where an order
  gives it without moving a held shared rule. An allow rule with
  `SwitchAclRule.replies_only` goes ahead of a block of the other list,
  whichever list is written, since it lets in nothing new. Where no order gives
  this, the written rules stand behind those of the other binding, and the
  device decides: the first match. Traffic that one list blocks may then pass by
  an allow rule of the other. Neither case is refused;
  `AccessLists.get_rule_table` shows which rule comes first.

  *A zone pair.* A pair that blocks is written behind each access-list allow
  rule with `SwitchAclRule.replies_only`, and ahead of every other access-list
  rule that allows and of every pair that accepts. A pair that accepts is
  written behind every access-list rule, the closing elements included, and
  behind every pair that blocks. Both stand ahead of the zones' defaults
  ("Matched by key"). A rule that is off, or that cannot match the pair's
  traffic, does not count in any of this. An order that cannot give this is
  refused per value, naming the rules in the way; for a zone's default in the
  way, the way out is `set_zone_defaults`.

  *A zone's default.* A zone's default is written behind every access-list
  rule, the closing elements included, and behind every zone pair, whatever its
  action. A default that is set again with the action it has is put in that
  place too.
- **Ambiguous object.** One object the record cannot state fails a read only where
  nothing true can be reported for it. An object's own state is not the ambiguous
  part where its record has a field for it. Where the record can say "not known"
  for the ambiguous part (a `None` the docstring permits, an enum's `UNKNOWN`),
  the object is reported with that value: `NatRules.get_uplink_translation` lists
  an uplink whose state is `UNKNOWN` or `None`. Only where the object's key cannot
  be stated, or the only value available would be false ("Read and write reach",
  the two cases), is the object not reported, and then the read raises: no object
  is left out. The read that raises is the one that would have to report the
  object: its own keyed read, and a list read that includes it. Both fail with the
  no-acknowledgement error, naming the object, in every family: the device holds
  something the record cannot state, which is neither a caller error nor a
  per-value refusal ("Which error"). So does a write that would keep or change the
  object. The keyed read and the writes of every other object are unaffected, and
  the object can still be removed by its key ("Undo", on removals).
- **Unrecognised word.** Where a record's state or status enum has an
  `UNKNOWN` member, a word of the device that the driver's mapping does not
  hold is reported as `UNKNOWN`. The driver does not raise on it and does
  not map it to the nearest state: a test that needs a state requires that
  state, and `UNKNOWN` is none. A reply the driver cannot use is a different
  case, and fails as "Acknowledged calls" requires: one it cannot parse, one
  that lacks the field, and an unrecognised word for an enum that has no
  `UNKNOWN` member. The mapping cites its source word by word; a word the
  family documents and the driver leaves to `UNKNOWN` for want of a
  recorded reply is listed with the driver as a check still to make.

  The maintainer's decision of 2026-12-05, recorded member by member in
  the deltas of that date ("an unrecognised WAN session status is
  `UNKNOWN`" in `docs/architecture/managed-router-protocol-design.md`;
  "`WanStatus.UNKNOWN`" and "`NtpSyncStatus`, one meaning per member" in
  `docs/architecture/cpe-gateway-protocol-design.md`) and in PR #115. The
  clause on an enum that has no `UNKNOWN` member is the maintainer's
  decision of 2026-12-06, recorded in the body of PR #116.
- **Device text is a signal.** Text in the device's own words that a read
  gives because no field states a condition (*unreported_matches*,
  *unreported_conditions*) tells the reader that the device holds something
  more. It is no input. No write creates or changes a condition from it, and
  no driver parses it. A write only compares it with what the device holds: to
  find the held rule it is part of ("Match conditions"), or to see that the
  caller knows what stays ("Conditions of an SLA policy"). Text the device
  does not hold is refused per value. Where a condition later gets a field and
  its word stays beside it for the deprecation period, the driver writes the
  field in the device's words and compares the texts; it does not read the
  word. *Why:* a test that writes device words works on one device only, and a
  mistake in such text cannot be told from a condition.
- **A condition a test needs has a field.** Where a test has to set, change or
  remove such a condition, the condition gets a field of its own, with a
  neutral name and one stated meaning, through a proposal. *Why:* only a field
  can be checked, refused per value and written back.
- **Nothing derived.** A field holds the figure the device publishes for
  that meaning. The driver does not sum, subtract, average, scale or
  substitute figures of another meaning to fill it (a queue's total from
  the counters of classes with a different scope; a rate from a counter
  and an assumed interval; a coverage the device does not state), unless
  the family's documentation states the relation, which the driver then
  cites. Where the device publishes no figure, the field is `None` where
  the record gives `None` that meaning; otherwise the value or the member is refused
  ("Per-value refusal"). For a tag the family does not state, the field
  carries the member that says so (`UNSTATED`). It is never `0`, an empty
  string or a guess. A refusal made for want of evidence, where the family
  may well publish the figure, is listed with the driver as a check still
  to make.

  The maintainer's decision of 2026-12-05, recorded in the deltas of that
  date ("the class counters name a shared queue and say where drops
  happened" and "the probe figures say what they cover" in
  `docs/architecture/managed-router-protocol-design.md`;
  "`read_cpu_load(scope)`; the figure's window is a tag" in
  `docs/architecture/cpe-gateway-protocol-design.md`) and in PR #115.
- **Nothing picked.** A driver never picks where the contract leaves
  nothing to pick: no default derived from cost or priority where no
  parameter designates one, no first match by position or table order.
  A selector two held objects answer to is refused (proposal question 12,
  "Identity"), except by a removal by key, which removes every object held
  under the key and so picks none (above, "Where two or more held objects
  answer to the key itself"); a figure is never combined from others
  ("Nothing derived"). An interpretation a test needs is a `testoperations`
  operation that names it. Two stated exceptions. On a family whose form
  requires a burst with a rate limit, and which documents none of its own, the
  driver writes the figure its docstring states where the request gives none
  (`ShapingRule.limit_burst`). On a family that has no BGP neighbour without a
  peer group, a new neighbour for which the request states no group enters the
  group the driver's docstring names, and a new AS number may move a neighbour
  to such a group (`BgpNeighbor.groups`). *Why:* the same call then adds a
  neighbour on every family, and the read names the group.
- **Named statistic.** A figure is reported only where a recorded source
  names its statistic (an average, a maximum, the latest sample);
  otherwise it is treated as a figure the device does not publish
  ("Nothing derived"). The span tag states what is known of what the
  figure covers, `UNSTATED` where the source does not say
  (`ProbeState.figures_span`).
- **Undo.** Each thing a capability manages has its own read, its own write, and its own way to take
  it away again: a removal member, or writing the found value back through the same write. What a
  test creates, a member or a stated value removes. `set(get())` restores every found state as far
  as the record states it, "nothing held" included: where "nothing held" is a state of its own, the
  read returns `None` for it and the write accepts `None` to return to it
  (`FlowExport.get_flow_export` / `set_flow_export(None)`). Where a write would lose something of
  its own object that it can neither read nor carry across, in this order: fix the record so that
  the read carries it; if that is not possible, refuse the write before it starts
  (`NatRules.set_uplink_translation`); state the loss on the member only where the device itself
  imposes it. The loss meant is one inside the member's own object: what a family's device does to
  other objects when this one changes is not stated on the member ("Own state"). A member's way to
  take its effect away takes away everything the write put inside the write's own object to make it
  work: a policy the write bound for the object, a value it set beside the one the record holds.
  Such a leftover is never a setting of its own. A setting something else on the device can depend
  on is not inside the object: it is a thing of its own ("No side effects").

  *Removals.* A removal is sent and takes the object whole, the settings no read reports
  included, and the removal function's docstring says that it does. It is refused only where the
  family cannot remove the object, or where the result would not read back. A removal names
  exactly the held object and takes no more than its key covers; it never sends a switch-off in
  place of a removal. Something elsewhere that merely names the object is another object: the
  removal is sent, what the device then does is its reaction ("No side effects", 1), and a
  rejection is reported as one. Where a family cannot remove an object, creating it through the
  paired write is refused too, since there would be no way back. Every refusal of a removal
  names the way out, or says that there is none through the contract. A sentence of the family's
  documentation that covers the whole command line (one word in front of a command takes it away)
  is a cited removal form. The driver marks it `unverified:` until a device check. This holds for
  every member that asks for a cited form. *Why:* the loss is inside the object the caller asked
  to be gone; the contract's part is that the object is fully visible before it goes
  (`docs/proposals/README.md`, question 12, "Visibility").

  *An object that is always present.* For an object the device always holds, `None` means that
  the record's fields are at their never-configured values, as the family's documentation prints
  them: the read returns `None` exactly then, and a write of `None` sets those values. A field
  whose never-configured value no document prints is not judged. Where no document shows the
  never-configured state at all, the read never returns `None` and a write of `None` is refused.
  Settings outside the record play no part.

  *The limit of the way back.* The way back restores the named object, not the device. "Undo"
  means restoring what the contract can state, not settings no read reports: after a removal, or
  after a list write that left an entry out, writing the found value back brings the object back
  without them. Where the device reacted to the write by changing other objects, undoing the
  write does not put those back: restoring them is the test's work, through those objects' own
  functions. The driver makes that possible. It states every known effect on other objects where
  the write is documented, and its reads report the affected objects, so that a test can record
  them before the write and compare afterwards.
- **Secrets.** A read returns a secret in the form the device gives it, as a `Secret` tagged
  with its `SecretForm`: `CLEAR` (the secret itself), `DEVICE_STORED` (the device's own stored
  text, valid for writing back to the device it was read from), or `UNREADABLE` (the read gives
  no form a write can take). A family reads `DEVICE_STORED` only where its documented command
  syntax has an input form for stored text (a keyword or a type marker), or where a device check
  showed that the device takes its printed line back as stored text: the line entered again prints
  unchanged and still holds the first secret. The driver's `source:` line names the check and the
  release. *Why:* the rule keeps a stored text from being written as a new secret, and such a check
  proves that it is not. A stored or masked form with neither reads `UNREADABLE`. A write accepts
  the clear or the device-stored form; an `UNREADABLE` secret carries no text and is malformed on a
  write (`ValueError`) in every family, except where a field's docstring lets it stand for the
  secret as held (`BgpNeighbor.password`, `BgpPeerGroup.password`). *Why:* the record is part of a
  whole-configuration write, so without the exception one unreadable password would stop every
  change of the configuration. The secret stays out of `repr`. A write that would replace a held
  secret the read gives as `UNREADABLE` without the caller supplying it is refused per value
  ("Undo"). Where the device stores a secret in a form the driver cannot compare with the clear one,
  writing the same clear secret again may send it again. An error may carry a secret the caller
  passed or the device returned ("Error text"); keeping it out of run logs that are shared is the
  concern of the test execution.
- **No side effects.**
  1. A write changes only what its own read reports. It changes no other setting of the device
     as a side effect, whether device-wide or not. It binds what the driver sends: what the
     device itself does to another object when this one changes is that family's behaviour, and
     is not refused.
  2. A setting that a write depends on is a thing of its own. It has its own read, its own
     write, and its own way to take it away again: a removal member, or writing the found value
     back where the setting only has values and cannot be absent.
  3. A write is sent whatever the state of a setting it depends on. The driver never sets that
     setting itself. Where the device refuses the write, the call raises a rejection error.
  4. The driver does not prepare the ground. It creates or switches on no prerequisite, clears
     no obstacle, and creates nothing its write refers to: it sends its write, and the device
     holds it or rejects it. Not ruled out are the pieces of the write's own object; what one
     documented form brings into being (stated where that is an object another function
     controls); the family's write mechanics (a mode, a commit, a session); and reads made
     before the write. One stated exception: a route bound to a probe that no tracking
     object follows (`StaticRoutes.add_static_route`). The driver creates the object: no
     function of the contract does, and a refusal would leave the probe unusable. The
     exception covers rules 2 and 3 too: the object has no read and no removal of its own, and
     `ReachabilityProbe.remove_probe` is its way back. A second stated exception: where the
     family has no command for a reachability check, `NetworkProbe` may configure a probe
     for the duration of the call. The driver takes a number or name nothing holds, and
     removes the probe whatever ends the call.
  5. A family may need several steps to reach what other families reach in one. The function
     then sends those steps: together they are its one operation, and none of them is a restore
     of earlier state. One stated exception: switching a remote-login line to the password it
     holds stays refused where it holds none (`OperatorLogin.set_remote_login_auth`), since the
     device may then admit nobody and the contract cannot write such a password.

  Whether a setting is a thing of its own is decided by one test: can anything else on the
  device depend on it? A setting inside the write's own object that nothing else uses is a
  leftover, taken away by the member's removal or restoring write ("Undo"). A shared or
  device-wide setting (a service switch, a profile active for the whole device, a mark other
  rules rely on, a list other services read) is a thing of its own.

- **Own state.** Every object a capability manages has its own state, read and written through
  its own member, and typed by the states the reviewed families' documents show: a `bool` for two
  states, an `Enum` for more that exclude each other, two fields for two independent settings,
  and, for objects that have no record of their own and are listed by identifier, a list of the
  identifiers held switched off beside the list of all (the rung-3 form). A read reports an
  object whatever its own state. A member concerns only its own object: its read and its write do
  not look at, depend on, promise anything about, or change any other object, whatever that
  object's state (the interface a route leaves by, the service an interface belongs to, the
  process a neighbour belongs to, a device-wide switch, the list a rule sits in). Whether an
  object takes effect depends on other settings of the device, which differ per family; the
  contract states an object's own state and nothing about its effect. A family that cannot hold a
  state reads the value every object has there and refuses a write of another per value
  (`NotSupportedError`) before anything is sent. A write of a state alone never creates the
  object. Where the function names the object by its key, an object the device does not hold is a
  `KeyError` ("Which error"). Where it names none, a switch-off with nothing held sends nothing,
  and a switch-on with nothing held is refused per value, since it would not read back. A write
  of a whole record is no such write: it creates the object in the state the record gives
  (`Bgp.set_bgp_config` with `enabled=False` creates the process switched off). Where a family
  stores one object as several items, each with a switch of its own, the object is off when all
  are off and on when all are on; while they differ the read raises naming them, and a write of
  the state sets every one. Excepted are `HostFilter.list_host_blocks`, which reports each state
  in a record of its own, and `HostFilter.block_host`, which is refused over such a host. Where an
  entry holds no statement of its own for a field, the field reports the default the device
  applies; where that default is a setting of the function's own object, the driver reads it for
  that purpose. Excepted are `BgpNeighbor`, `BgpNeighborRange` and `BgpPeerGroup`, whose settings
  can stand on several levels: `None` there means that the entry holds no statement of its own, or
  that the family has no such setting (`docs/proposals/2026-12-28-bgp-peer-groups.md`). Where a family keeps a statement in its
  configuration without applying it, an object so held reads as its own state off, and a setting
  so held inside an object reads as not set: the device itself treats a statement kept and not
  applied as absent from its active configuration. An entry inside an object that the record
  holds as a plain value, because fewer than two reviewed families document its switch, is one
  the record cannot state while it is held switched off: the read raises naming it ("Ambiguous
  object"), and a write that would change it raises the same error ("Which error").
- **Kinds of state.** An administrative state is a setting someone configured: the device holds it
  until it is changed, and a member writes it. An operational state is what the device finds: it
  changes by itself, and no member writes it. A field, and an enum, holds one kind. Where a family
  gives one word for both (a port shown as disabled, with no link state beside it), the
  operational field reports the operational value that word implies (a port switched off has no
  link: `DOWN`), and the administrative field is filled from the configuration. A documented
  operator switch counts as the object's administrative state whether or not the device keeps it
  across a restart, on one condition: the flag records only what an operator asked for. The
  driver states what resets it. Where the device also sets the same flag on its own account, it
  is not the switch: the field reads the value every object has there, and a write of another
  is refused per value ("Own state").

## What the archetype reviewer asks

The reviewer answers one set per stage, in order, with the response format and
verdicts of `docs/proposals/README.md`.

**Charter** (`charter:` PR):

0. **Neutrality.** The proposal rule; trigger families as public version lines;
   example models only as public-catalog illustrations, never an inventory.
1. **Defined by published operations**, not by transport, management mode or
   vendor.
2. **Boundary with every existing archetype**, and whether a tier or extension
   of one would meet the need instead.
3. **Family list.** Every trigger family present; the major competitor
   families in, each with a reason in or out; large enough that the matrix
   denominators mean something.
4. **Demand.** The request's test intents map onto the charter's operations
   (a private request is read privately and not quoted).

**Design** (`archetype:` PR, document only):

0. **Neutrality.** Vendor names only in the evidence sections.
1. **Recorded decisions.** In line with `docs/architecture/`, SPLITS, LEVELS
   and the capability-only rule; reopening needs new evidence.
2. **Matrix soundness.** Every cell sourced; denominators against the ratified
   list; every ◐ a verification item.
3. **Placement ladder walked.** Every added operation sits on the cheapest
   rung that fits, and every item above rung 2 says why no cheaper rung does;
   no new capability holds a single verb of a concern that an existing or
   another new capability owns.
4. **Core vs. tiers.** Every core member meets the core threshold; everything
   else is a tier built on this PR where a majority of the ratified list
   supports it ("The evidence bar"), `tier-staged` with its trigger, or a
   documented per-method unsupported case.
5. **Levels.** Sea-level vs. white-box per LEVELS.md; no vendor terms in method
   names at any level.
6. **No siblings.** No near-duplicate of an existing protocol, and no new
   name that reads as a variant of an unrelated existing one; every rename
   carries its deprecated form for the period.
7. **Manifest complete.** Every symbol change in the body has a row with its
   Mechanism, breaking flag and tracking-file entries.
8. **Every write verifiable.** Each member that changes device state has a
   read in the contract that shows the effect — `set_x` beside `get_x`, an
   `add` beside the list or get that finds it — so a test can show the
   state after the write. A member with no
   state to show (a reload, a session reset, a lease renewal) is a
   **lever**, and the item names the observation that confirms it (the boot
   wait, the uptime, the session or lease state). A write-only member with
   neither is `not met`: no test could ever show that it worked.
   A write changes nothing its paired read does not show; a setting it depends on has its own
   read and write, and the write is sent whatever that setting's state ("No side effects").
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
9. **Precise types.** Every member and model the design adds or changes is
   typed precisely, so that the structural check of a `Protocol` verifies
   something: no `Any` or `object` in a signature or field; a value from a
   closed set (a mode, state, action, direction or protocol) is an `Enum`,
   never a free-form `str`; `str` only for open values (names,
   descriptions, text the device returns verbatim); records are
   dataclasses, never a `dict` or a bare `tuple`; an absent value is
   `X | None` with its meaning stated, never an empty-string sentinel. An
   added or changed member typed imprecisely is `not met`. An existing
   member the design does not touch is noted, not blocking; retyping one is
   a rung-5 `deprecate` (widen, then narrow) with its manifest row.
10. **Proportionality.** As proposal question 10: each typing or contract
    change strengthens the static checks enough to justify its maintenance
    cost.
11. **Method grain.** As proposal question 11, over the ratified family
    list and the capabilities every archetype composing the design's
    capabilities holds. A window the corpus shows is worked at the driver
    level first (verification item 10; proposal question 11, Atomic).
12. **Unambiguous members.** As proposal question 12, over the ratified
    family list: where the matrix shows families holding a concern in
    different forms, the design has one member per form, and the matrix
    cell of a family that does not hold a form is ✗ for that member.

**Verification** (`archetype:` PR with package source):

1. **Coverage.** One reference driver per ratified family, pinned to the PR
   head; `conformance` green.
2. **Real mappings.** Every method carries out the family's published
   operation and fills the neutral model, citing its source; unsupported
   cells raise `NotSupportedError` with a source and nothing else. Citations
   are sampled against the published documentation.
3. **Matrix agreement.** ✓ is an implemented method, ✗ is `NotSupportedError`,
   ◐ is either, with a note naming what is partial; a mismatch names which
   side is wrong.
4. **Faithful mapping and precise types.** No vendor data carried in loosely
   typed fields; every lossy mapping recorded in the document; the package
   source meets design question 9 and the reference drivers have the
   precise types above, with mypy and pyright strict green.
5. **Driver shape.** Every reference driver has the plugin driver shape
   above, and the type checker verifies its conformance statically.
6. **Write outcome.** No state write reads the state back inside the
   driver, and no write puts anything back on a failure path; a
   device-reported failure fails the write naming the step; every lever
   names its confirming observation; every normalisation the family
   applies on a write is stated in the contract's docstring, or is a
   condition; and the matrix or a `lossy:` line says, per family, whether
   a rejected multi-step write leaves the as-found state or the steps
   before the rejection.
7. **Acknowledged calls.** Every call checks the device's immediate response
   as above: a rejection raises its own error, a published acknowledgement is
   required, a silent success cites its source, an unparsable read fails,
   and a rejection partway through a write raises naming the step and
   writes nothing more. The
   corpus's fakes emit each family's rejection output, so the negative path
   is tested.
8. **Findings folded back** into the matrix, body, manifest and review record.
9. **Method grain in the corpus.** Design question 11 applied to the
   reference implementations: an orchestration the drivers repeat family
   by family is noted with its breakdown; a combining operation that does
   not clean up on every exit, or does not test the abandoned path, is a
   condition.
10. **Atomicity and orthogonality in the corpus.** A driver whose write
    leaves a window inside the call is a condition where the family's
    documentation, or a comparable reference driver, shows a mechanism
    that avoids it (building a second generation and swapping the
    binding), otherwise a `lossy:` line with its source. A driver whose
    write displaces another member's object instead of refusing is a
    condition, and so is one that writes a value another member also
    reaches without stating the shared place ("Shared-object scope"). A
    device resource the drivers find two members writing, which the design
    does not show as split, shared or refused, is a condition folded back
    into the design. This item is worked before design item
    11's Atomic verdict: a window is a finding on the driver until neither
    the family's documentation nor a comparable driver shows a mechanism
    that closes it, and only then a question about the shape.
11. **Unambiguous members in the corpus.** Design question 12 applied to
    the reference implementations, with the driver-facing rules
    "Unrecognised word", "Nothing derived", "Reads back", "Matched by key",
    "Ambiguous object", "Nothing picked" and "Named statistic" (with "Undo",
    "Secrets" and "No side effects" for the writes, and "Refusal grounds" for what a write
    may refuse; "Own state" and "Kinds of state" for the objects' states; "Read and
    write reach", "Shared-object scope" and "Which error"; and "Stated deviations" for
    a driver that departs from a rule). A driver
    that fills a field with a figure of another meaning, reports a real
    state for a word it does not recognise, defaults a choice the contract
    made the caller's, picks where the contract leaves nothing to pick, or
    returns a key that is not the device's own, is a condition. Where
    two reference drivers fill one member with different meanings, the
    member is split or tagged in the design, and the finding is folded
    back.

**Verification record** (`docs:` PR on a design document):

1. **Corpus commit.** The record names a corpus `main` commit; the
   reviewer's checkout is that commit or a descendant of it.
2. **Counts.** Per family, mapped + mapped with a gap + unsupported = the
   archetype's member total; the totals agree with the corpus matrix.
3. **Unsupported cells sourced.** Every unsupported cell is a
   `NotSupportedError` with a source in the corpus (at least one checked per
   family, with one vendor page fetched).
4. **Matrix agreement.** The record's cells are checked against the design
   document's table: every disagreement has a correction line. Against the
   corpus matrix there is none.
5. **No shape change.** The diff touches only the appended section, the
   Status field and `GAPS.md` entries the record lists: no package source, no
   other document. The findings section and the entries propose and
   implement nothing.
6. **Neutrality.** Family names appear only in the record's version lines and
   cells; no customer trace; no corpus path or identifier.

The posted review cites only public documentation, public protocol symbols
and the corpus commit it verified against.
