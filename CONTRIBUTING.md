# Contributing to testprotocols / testoperations

This repository owns the contracts several test beds pin, and it owns the
process its consumers follow to change them. This page is that process,
from a first pull request to a released symbol. Two other pages carry the
parts that have their own shape: `docs/proposals/README.md` for the
proposal format and cycle, and `SECURITY.md` for private reports.

## How this differs from a typical GitHub project

- **Agents are the independent reviewers; a maintainer's merge is the
  human go-ahead.** Every reviewed PR is read by the project's review
  team, which posts one review and sets the `review` check. A maintainer
  then reads that review and merges. There is no approval button in the
  path: GitHub cannot express "one approval, the author may self-approve",
  so the merge is the approval and only maintainers can merge.
- **Zero required approving reviews**, for the reason above; branch
  protection enforces the checks and restricts who may push instead.
- **`/review` is maintainer-only.** It spends model budget and touches
  secrets, so only a handle listed in `MAINTAINERS.md` can trigger it. This
  is a spend and secret-exposure control, not a judgement on contributors.
- **Authoring and reviewing agents never share a session.** The agents
  that draft proposals or code in a consumer repository are not the agents
  that review here; the reviewer runs from its own checklist with no
  authoring transcript. Agents never merge and never push to a
  contributor's branch.
- **Three rounds** on a proposal, then the consumer decides (see the
  proposals README). A **status refresh** after an approve verdict is not a
  round ("A PR's life", step 4).
- **The maintainer's three-line glance.** Before merging, the maintainer
  reads the neutrality answer, the per-item table or the changelog entry,
  and one finding they agree with or override.
- **Criteria public, method private.** What a change is judged against is
  published in this repository (`docs/proposals/README.md` and the
  reviewer tables below). How the reviewer works through those questions
  is not. The reviewer runs in a private repository so that its working
  method never appears in this repository's public workflow logs; the
  review and the status arrive under a GitHub App's identity.

## Developer Certificate of Origin (DCO)

To keep the project legally safe and permanently open source, we use the
[Developer Certificate of Origin](https://developercertificate.org/) (DCO) —
the same lightweight process used by the Linux kernel, Git, and Docker. There
is no separate agreement to sign and nothing to email.

The DCO is a statement that you wrote the contribution (or otherwise have the
right to submit it) and that you agree to license it under the project's
inbound license, **Apache-2.0**. Inbound equals outbound: your contributions
are offered under the same terms as the project itself, which keeps the code
open source and the provenance clear. You retain copyright in your work.

### How to sign your work

Add a `Signed-off-by` line to each commit message, using your real name and an
email you can be reached at:

```text
This is my commit message

Signed-off-by: Jane Doe <jane.doe@example.com>
```

Git can add this for you — just pass the `-s` / `--signoff` flag when you
commit:

```bash
git commit -s -m "Your message"
```

By adding the sign-off you certify the statements in the DCO. **Every commit in
a pull request must be signed off.** If you forget, amend the most recent
commit with `git commit --amend -s`, or sign off a whole branch against `main`
with `git rebase --signoff main`.

A DCO check runs on every pull request and will flag any commit missing a valid
`Signed-off-by` line, with instructions on how to fix it.

## Development workflow

This is a [uv](https://docs.astral.sh/uv/) workspace with two packages under
`packages/`. To get started:

```bash
uv sync                       # install all workspace packages + dev tools
uv run pytest                 # run the test suite
uv run ruff check .           # lint
uv run ruff format --check .  # format check
uv run mypy .                 # type-check (strict)
uv run pyright                # type-check (strict, second checker)
```

Please make sure tests, linting, and type checks pass before opening a pull
request, and add tests for new behavior. The `Lint` workflow runs exactly these
commands on every pull request, so anything that fails locally fails there too.

Both type checkers are run because they disagree usefully: pyright reports
implicitly-`Any` ("unknown") types that mypy accepts, which is what keeps the
test fakes and the JSON-parsing helpers honestly typed. Both are pinned by
`uv.lock`; bump them deliberately in their own pull request rather than letting
a release change what CI enforces.
mypy runs with `enable_error_code = ["explicit-override", "exhaustive-match",
"deprecated"]` and `disallow_any_explicit` for both packages, so the dev group
requires `mypy>=1.17`: `deprecated` came in mypy 1.14 and `exhaustive-match` in
1.17, and an older mypy fails outright on an unknown code.

## Roles

| Role | Who | May |
| --- | --- | --- |
| Contributor | anyone with a GitHub account | open PRs of any kind; append an Outcome to their own proposal |
| Maintainer | listed in `MAINTAINERS.md`, mirrored in `.github/CODEOWNERS` | trigger a review, merge, tag, cut a release, write a GAPS pointer, override a review verdict with a recorded reason |
| Review team | the agents behind the `review` check, one per PR kind, run in the maintainers' private runner | post reviews and set the `review` status; never merge, never push |

## PR kinds

The title's prefix names the kind; `hygiene` rejects a title without one.

| Prefix | Meaning | Reviewer | Merge condition |
| --- | --- | --- | --- |
| `proposal: <slug>` | one new document at `docs/proposals/YYYY-MM-DD-<slug>.md` | proposal reviewer | every item has an Outcome |
| `delta: <slug>` | a dated **Design delta** section appended to a merged proposal; touches that one file | proposal reviewer | `records only, merge on sight`, or as `proposal:` when a contract changed |
| `charter: <slug>` | a new `docs/architecture/<slug>-protocol-design.md` with Status `chartered` and only its Charter section; maintainer-opened (`docs/archetypes/README.md`) | archetype reviewer | verdict not `request changes`; merge ratifies the reviewed-family list |
| `archetype: <slug>` | that design document through design and verification, then the core code, tests and changelog entries beside it; maintainer-opened | archetype reviewer; also the code reviewer once package source is present | Status `verified`, verdict not `request changes` |
| `feat: <scope>: <summary>` (`feat!:` when breaking) | implementation of accepted items, or a maintainer addition; the body cites the proposal path and item ids, or says `no proposal` with a one-paragraph rationale | code reviewer | verdict not `request changes`; changelog entry present |
| `fix: <scope>: <summary>` | behaviour fix, no shape change | code reviewer | as `feat:` |
| `docs:`, `chore:`, `ci:`, `test:` | nothing under `packages/*/src/` and none of the decision files | hygiene only | hygiene green |
| `release: X.Y.Z` | the version bump | release reviewer | verdict `approve` |

On a `release:` PR the `review` check enforces that merge condition
directly: `approve with conditions` sets `review` to failure, so
conditions are fixed before the release merges.

**Decision files override the prefix.** `docs/architecture/*.md`,
`packages/testprotocols/GAPS.md`, `SPLITS.md`, `LEVELS.md` and
`DEPRECATIONS.md` are the recorded decisions reviews are answered
against. A PR that touches any of them takes the proposal reviewer
whatever its prefix, and `hygiene` does
not set the `review` status for it; the exception is a `charter:` or
`archetype:` PR, whose design document and tracking-file entries the
archetype reviewer reads instead. A `docs:` PR whose decision files are
design documents under `docs/architecture/` (with `GAPS.md` entries beside
them, nothing else) also takes the archetype reviewer: it records a
verification of a design, which is the archetype reviewer's question set.
A `feat:` PR that also adds a SPLITS
or LEVELS entry takes both the code and the proposal reviewer; the worse
verdict wins.

**Proposal first.** A `feat:` PR that changes a public symbol's shape
without a merged proposal is not merged. The code reviewer's first
question is whether the diff is covered by a merged proposal or is a
maintainer change with `no proposal` and its rationale.

## A PR's life

1. **Open.** Branch from `main`: `proposal/<slug>`, `feat/<slug>`,
   `fix/<slug>`, `release/X.Y.Z`. Commits signed off. A draft is fine; the
   deterministic gates run on it, `/review` on a draft is refused.
   A new device archetype follows its own stages
   (`docs/archetypes/README.md`): a `charter:` PR, then one long-running
   `archetype:` PR from `archetype/<slug>`.
2. **Deterministic gates on every push:** `dco`, `lint`, `hygiene`. All
   three green before a review is requested.
3. **Review requested.** A maintainer comments `/review`. The reviewer
   for the kind runs, posts one PR review, sets the `review` status on the
   head commit. (A PR that takes two reviewers — a `feat:` that also
   touches a decision file — gets two reviews, and the worst verdict sets
   the status.) A re-review checks the change since the last review and
   the previous conditions; `/review full` asks for a full review. A
   `/review` after pushes that change nothing a reviewer reviews (an empty
   commit, or a merge of `main` that touches none of the PR's files)
   carries that reviewer's earlier verdict, so after a changed PR body, a
   moved `main` or updated review criteria ask for `/review full`, which
   forces a fresh full review. (A repeated `/review` on an unchanged head
   already runs in full.)
4. **Rework.** Push fixups; a new head commit clears the status; a
   maintainer comments `/review` again once the gates are green (a
   re-review checks the change since the last review and the previous
   conditions; `/review full` asks for a full review). Fixup
   commits may stay; the merge commit groups the PR. No interactive
   rebase is asked of you.
   **Status refresh.** When the last review's verdict was approve or
   approve with conditions, the push that folds its conditions back is
   re-reviewed as a *status refresh*: the delta against those conditions
   only, the `review` status set on the new head, and **not a round** of
   the kind's cap. On a branch PR the refresh starts by itself when a
   maintainer pushes (the deterministic gates must be green; a push by
   anyone else, a draft or a fork PR gets no refresh and no comment, and
   `/review` remains the way to ask). A refresh whose delta adds design or
   raises a new condition is an ordinary re-review and counts as a round.
5. **Go-ahead.** A maintainer reads the review and merges with a merge
   commit. Merging over a `request changes` verdict follows the override
   procedure under Branch protection on `main` below (finding and reason
   recorded, `review-overridden` label, the requirement lifted for that one
   merge).
6. **Record.** For a proposal, the document. For code, the PR page, which
   the changelog entry cites by number.

## The hygiene gate

`hygiene` runs on every push, with no agent, from this repository's
`main` (it never checks out your branch; it reads the PR through the API):

- the title has a recognised kind prefix;
- a PR that changes files under `packages/*/src/` also changes
  `CHANGELOG.md`, unless it carries the `skip-changelog` label;
- a `proposal:` PR adds exactly one file under `docs/proposals/`, named
  `YYYY-MM-DD-<slug>.md`, with the header table, a `### P1` block and a
  placement-ladder Mechanism on every item, and
  touches nothing else; a `delta:` PR modifies exactly one existing file
  there; a new document there enters only through a `proposal:` PR, and a
  `docs:`, `chore:`, `ci:` or `test:` PR may not change one; a `feat:`, `fix:`
  or `release:` PR may carry the in-PR design delta on the proposal it
  implements;
- a `charter:` or `archetype:` PR is opened by a handle listed in
  `MAINTAINERS.md`; the title's slug names the document
  `docs/architecture/<slug>-protocol-design.md`;
- a `charter:` PR adds exactly that document, with Status `chartered` and
  `## 1. Charter` as its only numbered section, and touches nothing else;
- an `archetype:` PR modifies that document (already on `main`) and changes
  nothing but existing `docs/architecture/*.md` documents it updates,
  package source, package tests, `CHANGELOG.md`, `GAPS.md`, `SPLITS.md`,
  `LEVELS.md` and `DEPRECATIONS.md`; the Status is one of `chartered`, `accepted for
  verification`, `verified` and never moves backwards; package source needs
  `accepted for verification` or later and a `## 12. Landing manifest`; at
  `verified`, a document with `tier-staged` manifest rows is named in
  `GAPS.md`, and `tier — <name>` rows are implemented like core rows; every manifest row names its Mechanism, a rung of the
  placement ladder (or `archetype` / `record`), and says Breaking `yes`
  exactly for `extend` and `remove` rows;
- a `release:` PR sets both version fields to the title's version and
  renames the `[Unreleased]` heading to it, with a fresh `[Unreleased]`
  above; the released section has at least one entry, no
  `- no entries yet`, and is not `- no API change (version bump only)`
  for both packages; no `DEPRECATIONS.md` row still reads `next release`;
- on `proposal:` and `release:` PRs, every merged proposal whose Outcome
  has a keep-local or declined item has a pointer in
  `packages/testprotocols/GAPS.md`;
- on a PR that changes `CHANGELOG.md` or
  `packages/testprotocols/DEPRECATIONS.md`, the changelog and register
  checks below;
- a **neutrality scan** over the added lines of the diff (below).

The changelog and register checks read the PR head's `[Unreleased]`
section only; released sections are history. Every entry there starts
with a `**kind**` field, names its symbol in merged importable
`module:Symbol` form before its ` — ` (the exceptions are under The
changelog), cites the proposal path and item id (`P<n>`) or says
`no proposal`, and then gives `PR #<n>`. An entry the PR adds (its
package, subsection, kind and first code span are new to `[Unreleased]`
on `main`) cites this PR's number. Every register row whose "deprecated in" reads `next release` has
a *Deprecated* entry in `[Unreleased]` under the same package, and every
such entry has a row: the two match when the kind is equal and they name
the same code spans in the same order, read without the
`package.module:` prefix. A row with a released version belongs to that
release's section and is not matched. Each failure names the file, the
line and the rule. The checks run with or without `skip-changelog`; the
label waives an entry, not the format of one that is written.

For `docs:`, `chore:`, `ci:` and `test:` PRs that touch no package source
and no decision file, `hygiene` sets the `review` status itself
(`no agent review for this kind`), so such a PR needs no `/review`.

## The contract checks

`lint` runs these beside the tests, reading the source with `ast` only:

- **Contract surface.** On a pull request, `scripts/contract_surface.py`
  compares the contract surface of the PR's merge base with the head:
  protocols and their members, dataclass and `NamedTuple` fields (order,
  annotation, default, frozen), enum members, public type aliases and the
  public `testoperations` functions. It classifies each difference (an
  added or removed member, a new or removed parameter, a changed
  annotation, default or field order, a model newly frozen, an enum member
  removed or revalued, a new `@deprecated` marker) and, where the syntax
  decides it, whether an annotation widens or narrows. Every breaking
  change is named by an `[Unreleased]` entry of its package, in
  `module:Symbol` form before the entry's ` — `, under a subsection it
  needs: a new protocol member or parameter under *Breaking for driver
  authors*; a removal, a narrowed parameter or protocol return, a widened
  return, a changed default, a reordered, retyped or newly required field,
  a model newly frozen or an enum member removed or revalued under
  *Breaking for driver authors* or *Consumer action* (or *Deprecated*, for
  an announced narrowing); a change whose direction the syntax cannot
  decide may be under *Changed* too. A change on a `@deprecated` member or
  class with a register row is covered by its *Deprecated* entry. The step
  fails on each uncovered change, in one line naming the file, the line,
  the symbol, the classification and the subsections it needs; its
  checklist is the run's summary. It also fails a protocol member the PR
  adds that takes `E | str` where `E` is an enum (rule C4 of
  `docs/architecture/precise-types-design.md`).
- **Deprecation parity.** `scripts/deprecation_parity.py`, run by the
  tests: every `@deprecated` sentence equals its docstring's deprecation
  paragraph (whitespace and `:meth:` markup aside) and a register row names
  it; every row, released or not, names a marked member or class, or, for a
  parameter, field, attribute, return type or `testoperations` form, a
  symbol whose docstring states the deprecation or the narrowing. A renamed
  class may instead keep its old name as a plain alias, `Old = New`, with no
  marker: its register row has kind `alias`, and the alias's docstring (the
  string on the line after it) carries the deprecation sentence;
  `contract_surface.py` treats the released class as kept. The register and
  the changelog are matched by `hygiene` (above).
- **Contract rules.** `packages/testprotocols/tests/test_contract_rules.py`:
  no `__post_init__`, `__setattr__`, `warnings.warn` or `DeprecationWarning`
  in `packages/testprotocols/src` (the `_compat` marker stand-in aside);
  every `@deprecated` passes `category=None`; and a protocol member added
  since the last release tag takes the bare enum.

## The conformance check

`conformance` runs on every PR. A PR that changes nothing under
`packages/*/src/` gets `success` at once. Otherwise the maintainers' private
reference corpus (`docs/archetypes/README.md`) is type-checked against the
PR's source and the result is posted as `conformance`, naming only public
symbols and counts. A PR from a fork waits (`pending`) until a maintainer
runs `/review`, which starts it. A failure means the change narrows or
extends an archetype in a way the reference drivers do not yet follow; the
maintainer decides whether the corpus follows or the shape goes back to its
proposal.

## Neutrality

This repository is public. Nothing in it names an organisation, a
customer, a site, a host, an address, a person or a ticket, in code,
comments, tests, docstrings or documents. Vendor and tool names appear
only as neutrality evidence in proposals and design documents. The
originating use-case id (`UC-nnn`) is allowed as a traceability key.

The scan in `scripts/neutrality_scan.py` fails a PR on: IPv4/IPv6 literals
outside the RFC 5737 / RFC 3849 documentation ranges (RFC 1918 and the RFC
2544 benchmarking range are tolerated under `tests/`); hostnames under
`.local`, `.lan` or `.internal`; e-mail addresses outside the example domains;
ticket-shaped ids (two or more capitals, a dash, digits) other than the
allowed prefixes listed in the script. The script carries no names on purpose;
the semantic check is the reviewers'. Use `192.0.2.0/24`, `198.51.100.0/24`,
`203.0.113.0/24`, `2001:db8::/32` and `example.com`.

When the scan is wrong about a line that must carry such a token (a vendor
model number in neutrality evidence, a standards document, an address in a
documented range the rule does not know), end that line with
`neutrality: allow` (as a comment in code, `<!-- neutrality: allow -->` in
Markdown); the marker is visible in the diff the reviewers read. A
maintainer may instead apply the `neutrality-override` label to the PR,
with the reason as a PR comment. In Python files the hostname rule reads
string literals, comments and docstrings only, since `.lan` and friends are
ordinary attribute names in this codebase.

## Versioning

Both packages carry one version, `0.MINOR.PATCH`, always equal.

| Bump | When |
| --- | --- |
| MINOR | the release contains at least one entry under *Breaking for driver authors* in either package: a new mandatory protocol member (a protocol method rename's new name included), a removal (the end of a deprecation period included), a moved symbol without an alias |
| PATCH | everything else: new protocols, views, archetypes, operations, models; compatible changes; fixes |

Consumers pin `testprotocols>=0.M.P,<0.(M+1).0`; a PATCH never breaks a
driver that type-checks today. `testoperations` pins `testprotocols` the
same way from its first release under this process. The MAJOR digit stays
0 until the contracts are declared stable, by a proposal of its own.

A contract change may deprecate the old form. The deprecation model:

- protocols state a deprecation (docstring, `@deprecated` marker, CHANGELOG) and carry no transition code: nothing in `testprotocols` warns at run time; a renamed class kept as a plain alias (`Old = New`) carries no marker and states it in the alias's docstring (`docs/architecture/precise-types-design.md`, the alias exception to C2);
- a record keeps a released field during a deprecation, widened to `… | None` next to an optional typed twin, so a driver fills either form, or both describing the same value; a released default stays the released default;
- reading such a pair: the typed field when filled, else the text, else the released default's meaning (or `ValueError` where the released field was required and the typed field cannot hold `None`; a typed field that holds `None` as a value reads it as that value);
- writing such a pair: a caller building a record for a write member fills both forms until removal, because a driver not yet updated reads only the text; a driver implementing a write member reads the typed form when filled, else the text. A caller that fills only the typed form leaves the text at its released default, and a driver not yet updated acts on that default;
- drivers decide how they transition;
- `testoperations` supports both forms until removal, and its public `testoperations.pairs` module reads a text/typed pair by the rule above (each reader goes with the text fields it reads); a `testoperations` operation's own released form (a plain-`str` parameter, a released dict read) warns at its caller with a `DeprecationWarning` (`_compat.coerce_enum`, `_released.ReleasedMapping`);
- the deprecation period lasts until the first release 6 months after the release that deprecates it; every deprecation is a row of the deprecation register, `packages/testprotocols/DEPRECATIONS.md`, from the deprecating change until the removal release.

## The changelog

`CHANGELOG.md`, Keep-a-Changelog layout, one `[Unreleased]` section.
The PR that makes a change writes its entry, under the package and the
subsection that applies (*Breaking for driver authors*, *Added*,
*Changed*, *Deprecated*, *Fixed*, *Consumer action*). One entry per item:

```markdown
- **capability protocol** `testprotocols.overlay:OverlayAdvertisements` —
  read the overlay subnets a site advertises, keyed by subnet.
  Proposal `docs/proposals/2026-08-23-overlay-advertisements.md` P1; PR #31.
```

Fields in order: kind; the **merged** importable path in `module:Symbol` form;
one line of behaviour (for Breaking and Changed: old shape, new shape,
migration line); the proposal path and item id, or `no proposal`; the PR
number; a *proposed as* field naming the old symbol path, only when the
maintainer reshaped the item at the PR. A `delta:` that changes a contract
before the release updates the item's existing entry.

The PR number is the PR's own number, `PR #<n>`, known once the PR is
opened; there is no `PR pending` placeholder. An entry a PR adds cites that
PR; an entry it edits keeps the number it had and may add its own. An entry
whose kind names no single public symbol (`behaviour`, `marker`,
`type checking`) has no path field; a `module` entry gives the dotted
module path.

*Changed* lists public symbols only; a change to an underscore-prefixed
symbol gets no entry (apply `skip-changelog` when that is the PR's only
source change).

Each entry is a `- ` bullet at the start of the line, continuation
lines indented two spaces — the release checks count only those
lines as entries.

## Releases

Cut on demand by a maintainer when every promote item of the triggering
use case is on `main`, when a consumer needs a released fix, or when a
breaking entry has waited long enough. Never per merged PR, never with an
empty `[Unreleased]`. A merged PR is in the next release without
exception; a change that must wait stays unmerged.

Before tagging, remove or carry forward every row of `packages/testprotocols/DEPRECATIONS.md` whose earliest removal has passed.

1. Branch `release/X.Y.Z` from `main`; bump both version fields and the
   `testoperations` pin on `testprotocols`; rename `## [Unreleased]` to
   `## [X.Y.Z] — YYYY-MM-DD`, replace a package's `- no entries yet` with
   `- no API change (version bump only)`, and add a fresh empty
   `[Unreleased]` above; commit `release: X.Y.Z`, signed off.
2. On the same branch, replace `next release` in every row of
   `packages/testprotocols/DEPRECATIONS.md` with `X.Y.Z`, and
   `next release + 6 months` with the date six months after the release
   date; `hygiene` fails a `release:` PR that leaves a `next release`
   row. The register and changelog parity check then stops matching
   those rows against `[Unreleased]`, by design: their *Deprecated*
   entries are now in the `X.Y.Z` section.
3. Open the PR `release: X.Y.Z`; `hygiene` checks the mechanics;
   `/review` runs the release reviewer.
4. Merge. The merge commit is the release commit.
5. Tag it `vX.Y.Z` (annotated, message `Release X.Y.Z`) and push the tag;
   `release.yml` publishes both packages behind the environment approvals,
   then creates the GitHub Release from the version's changelog section,
   the same section `hygiene` checked on the release PR.

A tag is never moved or deleted. A broken release is yanked on PyPI and
followed by a PATCH; the yank is noted in the changelog section. Fixes
land on `main` first; there are no stable branches at 0.x, and a consumer
that cannot take the next release carries the fix as a `Backport` patch.
A removal, rename or retype is preceded by a deprecation period where the
two forms can coexist: a *Deprecated* changelog entry, a row in
`packages/testprotocols/DEPRECATIONS.md`, and for a member or class the `@deprecated` marker that
type checkers report (pyright in strict mode; mypy with
`enable_error_code = deprecated`, as this workspace configures it; the marker
adds no runtime dependency; a renamed class kept as a plain alias carries no
marker and states the deprecation in its docstring), until the first release
6 months after the release that deprecates it. The period covers the published
`testoperations` operations too: an operation that calls a renamed or
retyped member accepts a driver with only the old form until the old form
is removed. `testprotocols` carries no runtime transition code, so nothing
warns there at run time; a `testoperations` operation's own released form
warns at its caller (`_compat.coerce_enum`, `_released.ReleasedMapping`).
A released record field may be widened to `… | None` without a period only
under the no-period exception, whose two conditions are stated in
`docs/architecture/precise-types-design.md` ("The no-period exception").
How a rename or a retype keeps both forms alive is in
`docs/proposals/README.md` ("The placement ladder", rung 5).

## Branch protection on `main`

Applied by a maintainer and recorded here so it can be re-applied:
required checks `dco`, `lint`, `hygiene`, `review` and `conformance`; strict up-to-date
off; required approving reviews 0; push restricted to maintainers;
conversation resolution required; force pushes and deletions off; merge
commits only; rules enforced for admins.

`review` is accepted from any app, because `hygiene` (GitHub Actions)
and the review App both set it; before merging, the maintainer checks
that the `review` status was set by `testprotocols-review[bot]` or
`github-actions[bot]` and by no other account. A reviewer's verdict
counts toward that status only when its review was posted on the PR;
otherwise the run errors rather than guessing a verdict.

`conformance` is accepted only from the review App: the public dispatch
workflow and the private reference corpus both post it under that App.
When the corpus pipeline is down, the override procedure for `review`
applies to `conformance` too, with the reason recorded.

Overriding a verdict: the maintainer records the finding and the reason
in a PR comment, applies the `review-overridden` label, lifts the
`review` requirement for that one merge (a branch-protection edit),
merges, and restores the requirement immediately after.

## Questions

Open an issue with the `question` label. A proposal is not a question;
see `docs/proposals/README.md`.
