---
reader: maintainer
kind: reference
pkit:
  friction:
    anchors:
      path:
        - src/project_kit/release.py
        - src/project_kit/cli.py
        - src/project_kit/changesets.py
        - src/project_kit/versioning.py
        - src/project_kit/stranded_migrations.py
        - src/project_kit/release_candidate.py
        - src/project_kit/candidates.py
        - src/project_kit/upgrade.py
        - src/project_kit/remote_refs.py
        - pyproject.toml
        - .changie.yaml
        - .github/workflows/checks.yml
        - .github/workflows/release-pr.yml
        - .github/workflows/release-tag.yml
        - scripts/latest_tag.py
        - scripts/release_pr.py
        - .pkit/capabilities/visual-communication/scripts/release.py
        - .pkit/capabilities/visual-communication/scripts/_lib/shipped.py
      record:
        - COR-010
        - COR-030
        - COR-041
        - "COR-054#2"
        - PRJ-002
        - PRJ-004
        - PRJ-016
        - ADR-040
        - "ADR-059#3"
        - "ADR-061#5"
        - "ADR-061#8"
        - "ADR-089#1"
        - "ADR-089#2"
        - "ADR-089#3"
        - "ADR-089#9"
        - "ADR-092#2"
        - "ADR-092#3"
        - "ADR-092#5"
        - "ADR-092#6"
        - "ADR-092#8"
        - "ADR-092#9"
        - "ADR-092#10"
        - "ADR-092#4"
        - "ADR-092#7"
        - "ADR-089#8"
        - "ADR-063#1"
        - "ADR-120#9"
      artefact:
        - .pkit/lifecycle/manifest.md#backbone-manifest-projectpkitmanifestyaml
        - .pkit/lifecycle/upgrade-flow.md#the-replay-a-missing-completion
        - .pkit/lifecycle/migrations.md#which-version-a-migration-targets
      source:
        - common-changelog
        - keep-a-changelog
---

# Release flow — changesets + the release step

*Mechanics for project-kit-the-project's declared, release-driven version
policy. [PRJ-002](../decisions/project/PRJ-002-version-bump-policy.md) carries
the **policy** (what warrants a bump, declare-then-apply, main-only writes);
this README carries the **mechanics** (the changeset file format, the release
command's behaviour, the contributor workflow, and the CI guard). It is
maintainer-facing — project-kit's own release process — and is not propagated
to adopters.*

## The model in one line

A surface-changing PR **declares** version intent in a changeset file; a
release PR on `main` is the **sole writer** of version numbers, computed from
the changesets.

## Changeset files

Changesets live under `.changes/unreleased/` and are consumed at release. Each
names one tier and the semver segment its surface moved:

```yaml
component: backbone          # `backbone`, or an adapter/capability name
kind: minor                  # the semver SEGMENT: patch | minor | major | none
body: Add the `pkit release` command.   # the note (a changelog line)
```

- **`component`** — `backbone` (the `.pkit/VERSION` tier) or a kit-shipped
  component's name (`claude-code`, `project-management`, …). `pkit release`
  rediscovers the valid set from each `package.yaml`, so a changeset naming an
  unknown component is refused.
- **`kind`** — the segment, a **human surface judgment** (PRJ-002 D2), *not*
  inferred from the commit type. `none` declares "this touched a component's
  tree but is not a surface change" (the escape hatch). The release consumes a
  `none` changeset without moving a version, and adds no changelog line for
  it, even when another changeset moves its component (PRJ-002).
- **`body`** — the human-readable note. It becomes a changelog line, unless
  the changeset is `none`.

Several changesets may name the same component (e.g. two PRs each touch the
backbone). The release takes the **highest** segment, and the changelog lists
the note of each changeset but a `none` one.

### Declaring that a component needs a backbone

A component's `requires_backbone` floor is a version cell, so a feature branch
never writes it (PRJ-002 D1) — yet a branch can make a component depend on
backbone surface. The branch says so in the component's changeset with one
optional field, and the release writes the floor:

```yaml
component: project-management
kind: minor
body: The capability leaves the journal ignore line to the backbone. Upgrade it together with the backbone.
custom:
  requires_backbone: release   # needs the backbone this release ships
```

- **`requires_backbone`** names the backbone the component needs, one of two
  ways. `pkit release apply` raises the lower bound of the component's
  `requires_backbone` range to it (the floor raise, below). Top-level or under
  `custom:`, like `category` and `pr`.
  - **`release`** — the backbone this release ships: the new one when the
    backbone moves in the same release, else the current `.pkit/VERSION`. For a
    need on backbone surface that has not shipped yet — typically a backbone
    change in the same pull request or one merged beside it.
  - **An explicit `X.Y.Z`** — a backbone that has shipped: a release version
    (no pre-release suffix, no leading zero) that the tree **records as
    released** — a `## X.Y.Z — <date>` release heading in `CHANGELOG.md`, or
    the backbone the tree carries — **at or below the current
    `.pkit/VERSION`**. For a need an older backbone already meets — the
    component starts using a command that shipped in `1.144.0`, say — so the
    floor names that backbone instead of the current one down to its patch.
    Quote it: YAML reads an unquoted `1.150` as the number 1.15.
- An explicit version the tree records no release of — `1.148.7`, or a typo
  like `1.14.0` — is refused, with the lowest recorded release above it named.
  The changelog records releases from `1.140.0` on, so a need an older backbone
  meets names `1.140.0`.
- A version **above the current `.pkit/VERSION`** is refused: it would predict
  the release, which is what `release` is for. If `main` released it after the
  branch was cut, update the branch from `main` instead. The bound is against
  the backbone the tree carries — in an adopter's repo, the installed one,
  which a pin or a downgrade can lower. A pending explicit floor above it then
  blocks the release until the backbone is upgraded or the floor lowered. An
  adopter's changelog records its own components' releases, keyed by date, so
  there the explicit version can name only the installed backbone.
- Two paths serve two needs, so pick by where the surface the component uses
  lives: **unreleased** → `release`; **already shipped** → the version that
  shipped it. Several changesets for one component may declare; the floor goes
  to the highest backbone they name.
- When the backbone does not move in that release, `release` names the current
  one — which may lack the change the component needs (a backbone change
  declared `none`, or one merged after the component's). The floor then goes
  to the current version, and `plan` and `apply` say so under the component's
  bump: confirm the surface the component needs shipped in it. An explicit
  version needs no such notice; a `release` declaration keeps it even when an
  explicit one names the same backbone, since its own need may still postdate
  it.
- It belongs on a **version-moving changeset** (`patch` / `minor` / `major`) of
  a **capability or adapter whose range is `">=X.Y.Z,<A.B.C"` or `">=X.Y.Z"`**,
  since a raised floor changes what the component requires, which is surface
  and never ships under an unchanged version. `release` also needs a release
  that ships a release version of the backbone, since no floor is raised to a
  pre-release (a component-only release under a `.pkit/VERSION` of
  `1.150.0rc1` is refused; an explicit, shipped version is not). `pkit release
  lint` refuses the field on a backbone changeset, on a `none` changeset, on an
  unknown component or one with no such range, with any other value, with an
  explicit version that is not one the tree records at or below the current
  backbone, and with `release` against a pre-release backbone; `pkit release
  plan` and `apply` refuse to compute a release from such a changeset rather
  than drop the declaration or write half of it.
- It rides on a **change to that component, or a release of it**: the pull
  request that declares the floor touches the component's tree, or the
  changeset carrying it moves the component's version. The second is the
  correction path — discovering after a release that the component needs a
  backbone it never declared, say — a `patch` changeset carrying only the
  floor, in a pull request that changes nothing else of the component.
  `pkit release check` refuses a floor with neither behind it (the CI guard,
  below).
- The release states the raised floor in the component's changelog entry —
  *Requires backbone >=X.Y.Z.* (below). Say in the changeset's body what the
  adopter must do — typically *upgrade the component together with the
  backbone*.

### Declaring that a capability needs another capability's version

A branch may add a capability's `requires_capabilities` entry, but the floor it
writes there names no version above the one the tree carries for the
capability depended on (PRJ-002 D1). In the tree where that capability is
installed, `pkit validate` refuses a higher floor, since the range then
excludes the installed version. Yet a branch can make a capability depend on
another capability's unreleased surface. The branch says so in the dependent's
changeset, and the release writes the floor:

```yaml
component: living-docs
kind: minor
body: The capability contributes the rule-set reviewer to the merge gate. Upgrade project-management with it.
requires_capabilities:
  project-management: release   # needs the project-management this release writes
```

- **`requires_capabilities`** maps each capability the component needs a
  version of to one of two values. `pkit release apply` raises the `>=` floor
  of that capability's entry in the component's `requires_capabilities` to it
  (the capability floor raise, below). Top-level or under `custom:`, like
  `requires_backbone`. changie's prompts write single values, not a mapping,
  so add the field by hand after `changie new`. Once the entry exists, its
  floor and upper bound move only at the release, on a changeset's declaration
  (PRJ-002 D1): to raise an existing floor, declare it, and the release states
  it in the changelog. The one exception is a range that excludes the version
  the tree carries, which a branch corrects ("Correcting a range that excludes
  a carried version" below).
  - **`release`** — the version this release writes for that capability. For
    a need on its surface that has not shipped yet — typically a change to it
    in the same pull request, or one merged beside it. The release must move
    that capability: a pending changeset of it is `patch` or above. A release
    that does not move it writes no version for it, so it refuses the
    declaration: name the version that shipped the surface instead.
  - **An explicit `X.Y.Z`** — a release of that capability the tree records:
    the `**<capability> X.Y.Z**` tag that opens a changelog entry in
    `CHANGELOG.md`, or the version the tree carries for it. It is at or below
    the version the tree carries. That version is the installed one `pkit
    validate` reads: the capability's manifest's where the project registers
    it, else its `package.yaml`'s. So a floor the release writes is one
    validation reads as met. For a need an older release already meets.
    Quote it, as for `requires_backbone`. The changelog tags components'
    entries from `1.142.0` on, so a need an older release meets names the
    first release it records.
- **A release can overtake a `release` declaration.** The lint passes it on
  the pull request while the capability's own changeset is pending. If a
  release consumes that changeset before the pull request merges, the
  declaration names nothing. Where `main` merges through a queue, the queue's
  run of `pkit release lint` refuses it before it lands. A merge that bypasses
  the queue lands it, and every later release refuses until it is fixed.
  Either way, name the version that release shipped.
- **In an adopter's repository** the capabilities the project depends on are
  installed, not released there. The project writes no changeset for them,
  since a release of one would rewrite files the project does not own (the
  no-shared-files invariant), so no release there moves them and `release`
  never names a version. The invariant, not the release step, keeps such a
  changeset out. Its changelog records only the project's own components, so
  the explicit version can name only the installed one.
- It belongs on a **version-moving changeset** (`patch` / `minor` / `major`) of
  a component whose `requires_capabilities` lists that capability **once**, its
  `version` a range `">=X.Y.Z,<A.B.C"` or `">=X.Y.Z"`, double-quoted. Add the
  dependency itself on the branch, its floor no higher than the version the
  tree carries, and declare the raise in the same pull request.
- A raise that would leave the range admitting no version of the capability
  depended on refuses the release before anything is written.
- The release states the raised floor in the component's changelog entry —
  *Requires project-management >=0.55.0.* — as for a backbone floor.
- **The upper bound** moves only on declaration too (PRJ-002 D4): the next
  section. The same exception holds for a bound that excludes the version the
  tree carries.

### Declaring that a capability runs on another capability's new version

A release that moves a capability past the upper bound in a dependent's entry
for it trips that range, as COR-030 means it to: a new major may break the
dependent. Whether the dependent runs on it is a claim only its author can make.
The branch makes it in the dependent's changeset, and the release writes the
bound:

```yaml
component: software-engineering
kind: minor
body: The reviewers run on project-management 1.0.0.
runs_on_capabilities:
  project-management: release   # runs on the project-management this release writes
```

- **`runs_on_capabilities`** names each capability whose new version the
  component runs on. Each name maps to `release`, the field's only value: the
  version this release writes for that capability. `pkit release
  apply` widens the upper bound of that capability's entry in the component's
  `requires_capabilities` to admit that version, up to the next major: `<2.0.0`
  for a capability this release writes at 1.0.0, `<1.0.0` for one at 0.55.0. It
  is widen-only: a bound that already admits the version stays, and `plan` says
  so. Top-level or under `custom:`, added by hand like `requires_capabilities`.
  The floor fields are named for the package key each writes. This field
  writes the same key as `requires_capabilities`, so it is named for the claim
  it makes.
- **A `release` floor declares it too**, since a need on the version this
  release writes is a claim to run on it. A `release` floor raised past the
  bound widens it, and the changelog states both. An explicit floor names a
  release that has shipped, so it widens nothing: a floor at or above the bound
  the release leaves, after any widening, leaves a range that admits no
  version, which refuses the release.
- One changeset may carry both fields: an explicit floor on a release that has
  shipped, and the claim to run on the major this release writes.
- **`release` needs the release to move the capability**, as for a floor: a
  release that does not move it writes no version to run on, so it refuses the
  declaration. A release can overtake the declaration, as it can a `release`
  floor. The field has no explicit form to name the version that release
  shipped, so drop the declaration: that release widened the range, or found it
  wide enough.
- It belongs on a **version-moving changeset**, since a wider bound changes
  what the component claims to run on. The component's `requires_capabilities`
  lists that capability once, with a range `">=X.Y.Z,<A.B.C"` or `">=X.Y.Z"`,
  double-quoted. The lint, `plan` and `apply` refuse it
  elsewhere, with any other value, and on a capability the component does not
  list, as for `requires_capabilities`. `--no-broaden` does not skip it: it
  was declared.
- **The release refuses a range that excludes its dependency.** It refuses to
  leave a capability whose range excludes the version it writes or carries
  for a capability it depends on ("The declared upper bound and the refusal"
  below). So a pending major of a capability holds every release until each
  dependent in the tree declares it runs on that major, or the major waits.
  The pull request that adds the major passes the lint: the dependents'
  declarations can land in their own pull requests once the major is pending.

### Correcting a range that excludes a carried version

A range can come to exclude the version the tree already carries for the
capability it names. A branch written before a major merges after it, or a
merge bypasses the queue. While no pending changeset moves the capability,
no declaration fixes that: the release reads the version the tree carries,
so every such release refuses until the range admits it. A branch corrects
the range by hand (PRJ-002 D1): the version it then admits has shipped, so
the branch predicts no number.

```yaml
requires_capabilities:
  - name: project-management
    version: ">=0.54.0,<2.0.0"   # was <1.0.0, which excludes the 1.0.0 the tree carries
```

- **Only the bound that excludes the version moves, and only as far as it
  needs.** An upper bound at or below the carried version rises above it, to
  the next major of that version at most, as the release widens a bound:
  `<2.0.0` for 1.0.0, `<1.0.0` for 0.55.0. A floor above the carried version
  falls to that version exactly. The other bound stays as it is. A bound past
  the next major claims a major the tree does not carry, and a floor below the
  carried version claims versions nothing in the tree vouches for.
- **The carried version is the merge base's**: the one the tree carries for
  that capability where the branch left its base, read as the release reads
  it, from the capability's manifest where the project registers it, else
  from its `package.yaml`.
- **The correction writes one entry**, `">=X.Y.Z,<A.B.C"` or `">=X.Y.Z"`.
  The range it corrects is one `>=` floor and at most one `<` upper bound,
  however spelled. Where the base lists the capability twice, the
  correction lists it once.
- **The edit touches the dependent's tree**, so the pull request carries a
  changeset for the dependent, as for any change there. Whether it moves the
  dependent's version is a surface judgment (PRJ-002 D2).

`pkit release check` refuses every other edit to the range of an entry the
base already holds, with or without the `skip-changeset` label. A release
diff's own range writes pass when it consumes a changeset of the dependent
that declares that capability's floor or upper bound. Adding a capability's
entry, or removing it, is no edit to a range, and neither is dropping one of
two entries for it.

### Authoring a changeset

A contributor writes a changeset by hand, or with **changie**, a dev-only tool
installed however they choose:

```
changie new
```

changie's native `component` / `kind` / `body` fields are exactly the schema
above, and its `fragmentFileFormat` (`.changie.yaml`) names files
`<component>-<kind>-<timestamp>-<random>.yaml` — the random suffix makes
**parallel PRs collision-free**. Its `custom:` prompts write the optional
`category`, `pr` and `requires_backbone` fields (the last a free string —
`release` or a shipped `X.Y.Z` — which the lint checks). To write one by hand,
drop a YAML file with the three keys into `.changes/unreleased/`.

### changie is adopter-invisible

changie is **never** bundled in the wheel, **never** a runtime dependency, and
**never** required to install or use pkit. It is contributor convenience only.
The CI guard and `pkit release` read the **file**, not the tool
(`project_kit.changesets` parses the YAML with the already-present
`ruamel.yaml`); nothing under `project_kit/_kit/`, no `pyproject` runtime
dependency, and no install doc references it.

## Changelog format + language discipline

`pkit release` generates `CHANGELOG.md` in the **[Keep a
Changelog](https://keepachangelog.com)** format with **[Common
Changelog](https://common-changelog.org)** language. This section is the
contract a contributor and a future maintainer follow.

### Format — Keep a Changelog

One section per release, **newest first**, dated, with entries **grouped by
category** under the universal Keep-a-Changelog set:

> `Added` · `Changed` · `Deprecated` · `Removed` · `Fixed` · `Security`

```markdown
## 1.141.0 — 2026-07-05

### Added
- Ship the `pkit release check` guard. ([#470])

### Changed
- pkit now runs the version each project pins, so one install works everywhere. ([#465])

[#465]: https://github.com/aleskalfas/project-kit/pull/465
[#470]: https://github.com/aleskalfas/project-kit/pull/470
```

### Multi-tier grouping (the load-bearing rule)

project-kit versions **two tiers** — the backbone and each kit-shipped
component (adapter / capability) — but Keep a Changelog assumes *one* version
per section. The reconciliation:

- A release section is **keyed by the backbone version + date** (the same
  identity a backbone tag carries — annotated tags track `.pkit/VERSION` and
  are backbone-only, per PRJ-004).
- A **backbone** entry is written plain. A **non-backbone component** entry is
  **tagged inline** with its name and new version — `**project-management 0.5.0**
  — <entry>` — because its version differs from the section's backbone key.
- A **component-only release** (a component moves but the backbone does not)
  has no backbone version to key on, so the section **keys by date alone** and
  the inline component tags are what surface *which* component(s) moved and to
  what version.
- A component whose `requires_backbone` floor the release raises carries it
  **once**, at the end of the entry of the changeset that set it and before its
  link: `**project-management 0.55.0** — <entry> Requires backbone >=1.150.0.
  ([#1120])`. A period closes an entry that lacks one first; after an entry
  ending in a list, the sentence is its own paragraph. When an explicit version
  and `release` name the same backbone, the explicit one's entry carries it. A
  floor already at or above the declared backbone changes nothing and is not
  mentioned.

**Rationale (do not "fix" this back).** Keying the section on the backbone
version and carrying component versions inline is a **deliberate deviation from
strict one-version-per-section Keep a Changelog**. It keeps the changelog
faithful to the two-tier semver + compatibility model the project dogfoods
(COR-010, which gives the backbone and each component independent version
lines) and to the backbone-only tag identity (PRJ-004). A future maintainer
who "corrects" the changelog to one version per section would break that
alignment — the deviation is intentional.

Note the altitude split: the **format** above (categories, backbone-keyed
section, inline component tags) is what the shipped `pkit release` generator
produces for *every* adopter — it is universal tool behaviour derived from the
two-tier model (COR-010), not an adopter-optional choice. Only the **language**
discipline below (plain, user-facing sentences, no in-body jargon/refs) is an
editorial policy this project layers on top of that output.

### Where the format departs from its two sources

Read against the versions this page's `source` anchors capture — Keep a
Changelog 1.1.0, and Common Changelog at commit `bed3ea6` of the repository
it is published from, `vweevers/common-changelog` — the format departs from
them, besides the multi-tier grouping above, in these ways:

- **No Unreleased section.** Keep a Changelog advises keeping one at the top
  for changes not yet released; `CHANGELOG.md` has none, nor does Common
  Changelog: a pull request declares its change in a changeset, and the
  release step writes the section. Nor does the file say whether the project
  follows Semantic Versioning, as Keep a Changelog asks.
- **Release headings.** A section's heading is `## <version> — <date>`, or
  `## <date>` for a component-only release: an em dash, the version neither
  bracketed nor linked. Keep a Changelog's own headings bracket the version
  and use a hyphen (`## [1.1.2] - 2024-09-27`). Common Changelog requires
  `## VERSION - DATE`, a hyphen between, and says the version should link to
  further information, preferably through a reference-style link
  (`## [1.0.1] - 2019-08-24`).
- **Categories.** The groups are Keep a Changelog's six, in its order. Common
  Changelog allows only `Changed`, `Added`, `Removed` and `Fixed`, in that
  order.
- **An entry's words.** Common Changelog requires a change in the imperative
  mood, starting with a present-tense verb (`Add`, `Fix`), and a breaking
  change prefixed `**Breaking:**`. Here an entry is one plain sentence saying
  the outcome for the reader, in any mood (`pkit now runs the version each
  project pins, …`), and nothing marks a breaking change.
- **References and authors.** Common Changelog requires a change to reference
  its commits — and asks for its pull request or ticket, when there is one —
  and to name its authors after the references, which only a project with one
  contributor may leave out. Here an entry names no commit and no author: its
  only reference is the trailing link to its pull request, `([#N])`
  (Language, below).

### Language — Common Changelog

Each entry is **one plain sentence describing the user-visible outcome**, not
the mechanism:

- Capital start, period end; one sentence.
- **No internal jargon or references in the body** — no ADR / COR / PR numbers,
  no module or shim names the reader can't see. Say what changed *for the
  reader*, not how it was built.
- The **only** reference is a trailing `([#N])` link resolved in a block at the
  foot of the section.

Contrast — before/after, drawn from the `1.140.0` entry:

> ✗ *Fold the `pkit-router` shim's CWD-aware routing into the installed `pkit`
> entry point (ADR-039)…*
>
> ✓ *pkit now automatically runs the version each project pins, so one install
> works everywhere.* `([#465])`

### The changeset fields behind it

Two optional fields on a changeset drive the format:

- **`category`** — the Keep-a-Changelog group above. It is **orthogonal to the
  `kind` segment**: a `patch` may be `Fixed` *or* `Changed`, a `minor` may be
  `Added` *or* `Changed` — **never derive one from the other**. `category` is
  **optional** (defaults to `Changed` at render) and **irrelevant for `none`**
  changesets, which move no version and add no changelog line.
- **`pr`** — the PR reference for the `([#N])` link. It is **optional and
  captured at author time**: the release step does *not* derive it, because
  squash / rebase makes the commit→PR mapping unreliable (the same reason
  release tagging is `.pkit/VERSION`-driven, not message-driven). It takes
  **one of two forms**, and `pkit release lint` refuses any other (`#465`,
  `PR 465`, a URL with no number):
  - **The pull request's number** (`465`, quoted or not) — the entry is
    labelled `[#465]` and linked to that pull request of the repository the
    release runs in: `https://github.com/<owner>/<repo>/pull/465`, the owner
    and repository read from the **`origin` remote's URL** (any form git
    records — `https://`, `git@github.com:`, `ssh://`; credentials in the URL
    are never copied into the link). When the address cannot be derived — no
    `origin`, or an `origin` not on `github.com` — the entry **keeps its
    `([#465])` label and no reference line is written**, so it reads as plain
    text rather than a broken link, and `pkit release apply` warns how many
    numbers it left unlinked.
  - **A full URL** (`https://…/pull/465`) — used **verbatim** as the link
    target, its trailing number the `#N` label. Use it for a pull request in
    another repository, or where the repository is not on GitHub.

  **When `pr` is absent the entry simply carries no link** — the format
  degrades gracefully.

Both may be given **top-level** in a hand-written changeset or under changie's
**`custom:`** map (what `changie new` writes); the parser reads either. A
changeset remains fully **hand-writable** — the `category` / `pr` keys are just
two more optional lines:

```yaml
component: backbone
kind: minor
body: pkit now runs the version each project pins, so one install works everywhere.
category: Changed
pr: 465
```

## The release step — `pkit release`

The sole main-only writer of version state (PRJ-002 D3). Run from a **release
PR** a human merges — it is *not* auto-run on every merge.

| Command | Writes? | What |
|---|---|---|
| `pkit release plan` | no | Preview the computed release (which tiers move, to what, and the notes). Refuses a release `apply` would refuse. With `--pre`, the release candidate a cut at HEAD would write, with its number and base (below). |
| `pkit release apply` | yes | Consume changesets → compute each tier from current `main` → write versions → broaden `requires_backbone` → raise declared floors, on the backbone and on capabilities → widen declared upper bounds on capabilities → update `CHANGELOG.md` → delete consumed changesets. Confirms first (`--yes` for CI). Prints, last, the trailer line naming the commit its plan read, for the release commit and the PR's body (below). Tagging is a separate step after the merge (below), and `--tag` without `--pre` is refused before anything is written. With `--pre`, it cuts a release candidate from HEAD instead, committed on no branch, and `--tag` tags it (below). |
| `pkit release merge <pr>` | yes (merges) | Merge a release PR (the sanctioned path — below). Guarded to `release/*` heads in this repository, never a fork's; merges only an open, mergeable, green PR that lands only what `apply` wrote and the answer files it adds, onto the commit its plan read, and in project-kit's own source records no pre-release version, as one squash commit whose subject is the PR title — through the base's merge queue where it has one — and deletes the head branch once GitHub reports the PR merged. Does not tag. `--dry-run` reports without merging; `--no-wait` / `--wait-minutes` set how long it waits for a queue. Runs the cross-repository guard first; `--allow-foreign-repo` confirms a merge in another repository than the session's anchor's. |
| `pkit release publish-notes <version>` | no (publishes) | Publish a **notes-only** GitHub Release for tag `v<version>`, body = that version's `CHANGELOG.md` section, or short notes pointing to it when it is longer than a Release keeps (below). Idempotent (updates if it exists); **no artifact**. `--dry-run` prints the notes, and which of the two forms they take, without calling `gh`. Runs the cross-repository guard first; `--allow-foreign-repo` confirms publishing in another repository than the session's anchor's. |
| `pkit release check` | no | The CI guard (below). |
| `pkit release check-queue` | no | The queue's check: fails where a release a squashing merge queue's merge holds would not land what `apply` wrote and the answer files it adds, onto the commit its plan read (below). |
| `pkit release check-shareable <component>` | no | Pre-sharing lint: is a capability ready to be consumed externally-sourced (COR-041)? (below). |

`apply` in order: writes each tier's version (`.pkit/VERSION` for the backbone,
and with it the self-host `.pkit/manifest.yaml`'s `backbone_version:` and
`completed_version:` lines, as
[the lifecycle reference's manifest schema, "Backbone manifest"](../lifecycle/manifest.md#backbone-manifest-projectpkitmanifestyaml)
and [PRJ-007](../decisions/project/PRJ-007-release-maintains-self-host-manifest.md)
say; the `version:` line in a component's `package.yaml`); **broadens**
`requires_backbone` (see below); **raises the declared floors**, on the
backbone and on capabilities, and **widens the declared upper bounds** on
capabilities (below); prepends a `CHANGELOG.md` entry from the notes, stating
each raised floor and widened bound; and deletes the consumed changesets.
`plan` shows each floor it will raise and each bound it will widen under the
component's bump. `plan` and `apply` refuse a release that would leave a range
on a capability excluding the version the release writes or carries for it,
before anything is written.

In project-kit's own source no capability has a manifest (ADR-059), so the
`version:` line `apply` writes in a capability's `package.yaml` is the version
`pkit validate` reads for it.

The release of a library the visual-communication capability ships reads
this step's work too (`pkit visual release <library> --shipped`): the
capability's `CHANGELOG.md` entry, the change that wrote it, and the version in
its `package.yaml`.

### A replay may restore a removed default

A version transition may run every backbone migration again, over a project
whose migration history is unknown (COR-010;
[the lifecycle reference's upgrade flow, "The replay"](../lifecycle/upgrade-flow.md#the-replay-a-missing-completion)).
A backbone migration that adds a missing default then restores one
the project removed after the migration first ran. COR-010 has the release's
notes say so. No command checks it: before `apply`, whoever runs the release
checks that a pending changeset says it, naming the default, in each of two
cases:

- the release ships a backbone migration that adds a missing default
- the release ships a change that replays the backbone migrations, as the
  release that first records `completed_version` does

Where none says it, add the sentence to the changeset that ships the change,
so the changelog `apply` writes carries it.

### The requires_backbone broaden — two shapes (PRJ-002 D4 + #494)

`apply` widens `requires_backbone` upper bounds so a compatibility claim stays
current without hand-editing. Which components it widens depends on **what
moved**, and it is always **widen-only** — it raises an upper bound to cover a
target version, never narrows a range that is already wider. It never touches
a lower bound; that moves only on declaration (the floor raise, below):

- **A backbone release** widens **every** kit-shipped component's upper bound to
  cover the new backbone minor (`<X.(Y+1).0` for a new backbone `X.Y.Z`). This
  is the original PRJ-002 D4 broaden, driven by the *new* backbone version.
- **A component release** (a component moves, the backbone does not) widens each
  **released** component's own upper bound to cover the repo's **current**
  backbone (`.pkit/VERSION`) — the version the author is releasing under and
  tested against. Releasing a capability under backbone X asserts compatibility
  with X, so its declared range comes to include X. This is #494's author-side
  auto-broaden, the follow-up [COR-041](../decisions/core/COR-041-external-source-distribution.md)
  names and [ADR-040](../../tech-docs/architecture/decisions/ADR-040-external-source-write-path.md)
  point 5 relies on: the author owns an externally-sourced capability's
  compatibility claim, and this keeps it current on release rather than by hand.

The broaden is **keyed on "a component moved under backbone X"**, not on being
project-kit — so it fires the same way in an adopter's own repo releasing its
own capability. Pass **`--no-broaden`** to skip it (both shapes) when an author
deliberately does *not* want to claim the current backbone — e.g. shipping a
patch known-incompatible with the newest backbone; the upper bound then stays
exactly as authored.

### The declared floor raise (PRJ-002 D4; COR-041)

Beside the widen-only upper bound, `apply` raises a **lower bound** — and only
where a changeset declared it (`requires_backbone`, "Declaring that a
component needs a backbone" above). For each such component that the release
moves, it raises the `>=` floor of its `requires_backbone` range to the highest
backbone its changesets name: for `release`, the backbone version the release
ships — the new backbone when the backbone moves, else the current one — and
for an explicit version, that version. PRJ-002 D4 sets this policy for
project-kit's own components; an adopter releasing its own capability runs the
same step, and there the floor is part of the compatibility claim the
capability's author owns
([COR-041](../decisions/core/COR-041-external-source-distribution.md)).

- **Declared, never automatic.** A floor asserts the component no longer works
  on an older backbone, which only the change's author knows; no floor moves
  without a changeset saying so, and a component that declared nothing keeps
  its floor however far the backbone moves.
- **Raise-only.** A floor already at or above the declared backbone is left as
  it is; `plan` says the floor stays, and prints "floor raised to" only when
  the raise changes the range.
- **When the backbone does not move**, `release` resolves to the current
  `.pkit/VERSION`, and `plan` and `apply` add a notice under the component's
  bump: confirm the surface the component needs shipped in that version. A
  pre-release there (`1.150.0rc1`) is refused before anything is written; no
  floor is raised to a pre-release. An explicit version is a shipped release
  version by construction, so it carries neither the notice nor the refusal.
- **In the changelog.** A raise that changes the range is stated at the end of
  the component's changelog entry — *Requires backbone >=X.Y.Z.* — once per
  component, on the entry of the changeset that set the floor: the one naming
  the highest backbone, an explicit version before `release` when both name
  it, else the first by file name ("Multi-tier grouping" above). The release
  notes published from the changelog carry it too.
- **Two range shapes.** Only `">=X.Y.Z,<A.B.C"` — whose upper bound the broaden
  widens — and `">=X.Y.Z"` — which has no upper bound to widen — are raised.
  Any other shape (single-quoted, spaced, the floor not first) is refused up
  front, by the lint and by `plan`. Both rewrites read the top-level key at the
  start of its line, so a comment quoting an older range is never touched.
- **No empty range.** The raise runs after the broaden, and before anything is
  written `apply` computes every raised range in memory as it will write it —
  broadened first when the broaden runs, then raised — and refuses the release
  if one would not admit the floor it now names, since such a range admits no
  backbone. With the broaden that cannot happen; `--no-broaden` does not skip
  the raise (the need was declared), so there an authored upper bound at or
  below the declared backbone refuses the release: drop `--no-broaden` or widen
  the upper bound. An upper bound that admits the declared backbone but not the
  shipped one is left as authored — that is what `--no-broaden` is for — and
  `apply` warns of it under the plan it prints, before it asks to confirm: the
  component then ships beside a backbone its range refuses. (`release plan` runs
  with the broaden, under which no raised range excludes the shipped backbone.)
- The rewrite touches the one `>=X.Y.Z` in place, like the broaden: the upper
  bound and comments survive, and the release PR's `package.yaml` diff stays
  inside what the changeset guard recognises as the release's writes.
  `pkit release plan --json` carries each raise (`requires_backbone_floor` on
  the component's release: the floors `from` and `to`, whether it is `raised`, the `declared`
  backbone and whether the declaration that set it `names_release` — `false`
  for an explicit version — the shipped `backbone` and whether it moves, the
  plan `lines`, and the `changelog` sentence, null when the range does not
  change), which the release-PR workflow prints under the bump; the PR body's
  generated changelog shows the sentence in the component's entry.

### The declared capability floor raise (PRJ-002 D4; COR-030)

The same raise, one tier over: for each component the release moves whose
changesets declare `requires_capabilities` ("Declaring that a capability needs
another capability's version" above), `apply` raises the `>=` floor of each
named capability's entry to the highest version the component's changesets
name for it — for `release`, the version this release writes for that
capability, and for an explicit version, that version.

- **Declared, never automatic; raise-only.** As for the backbone: a component
  that declared nothing keeps its floor, and a floor already at or above the
  declared version is left as it is, which `plan` says.
- **`release` needs the release to move the capability.** It never falls
  back to the capability's current version: a release that does not move the
  capability is refused before anything is written, by the lint, `plan` and
  `apply` alike.
- **No empty range.** Before anything is written, `plan` and `apply` compute
  each raised range, widened where a changeset declares it (below), and refuse
  the release if one would not admit the floor it names after the raise.
- **The rewrite** touches the one `>=X.Y.Z` in the entry's `version:` line, in
  place: the upper bound, `optional:` and comments survive. Only a block list
  item under the top-level `requires_capabilities:` key is read, its `name:`
  and `version:` on lines of their own or on the `- ` line.
- **In the changelog**, on the entry of the changeset that set the floor — the
  one naming the highest version, the first by file name among equals — after
  any backbone sentence:
  *Requires project-management >=0.55.0.* Each raised capability gets its own
  sentence, in name order.
- `pkit release plan --json` carries each raise under the component's release
  as `requires_capabilities_floors`, a list (empty when none): the
  `capability`, the floors `from` and `to`, whether it is `raised`, the
  `declared` version and whether the declaration that set it `names_release`,
  the capability's `version` after the release and whether it `moves`, the
  plan `lines`, and the `changelog` sentence. The release-PR workflow prints
  the lines under the bump.

### The declared upper bound and the refusal (PRJ-002 D4; COR-030)

For each component the release moves whose changesets declare it runs on the
version this release writes for a capability (`runs_on_capabilities`, or a
`release` floor; "Declaring that a capability runs on another capability's new
version" above), `apply` widens the upper bound of that capability's entry.

- **Declared, never automatic, and widen-only.** The bound is computed on the entry
  as the floor raise leaves it. Where it excludes the version this release
  writes, it becomes the next major of that version, `<2.0.0` for 1.0.0. A
  bound that admits the version stays. `plan` says so for a
  `runs_on_capabilities` declaration, and says nothing of a bound only a
  `release` floor declares and leaves as it is. `--no-broaden` skips neither the
  widening nor the floor raise: both were declared.
- **The rewrite** touches the `<A.B.C` of the same `version:` line the floor
  raise rewrites, in place, so the release PR's diff stays inside what the
  changeset guard recognises as the release's writes.
- **In the changelog**, on the entry of the first changeset by file name that
  declares it either way, after that capability's floor sentence:
  *Runs on project-management <2.0.0.*
- `pkit release plan --json` carries each under the component's release as
  `requires_capabilities_bounds`, a list (empty when none): the `capability`,
  the bounds `from` and `to` (null where the range has none), whether it is
  `widened`, the `version` this release writes for the capability, the plan
  `lines`, and the `changelog` sentence. The release-PR workflow prints the
  lines under the bump.
- **The refusal.** `plan` and `apply` read each component in the tree that
  lists a dependency, with its range as the release writes it: floors raised
  and bounds widened. They read the capability it names at the version the
  release writes for it, or else the version the tree carries. A range that
  excludes that version refuses the release before anything is written,
  `plan --json` included. The refusal lists every such range, naming the
  dependent, its range, the capability and the version. For a version the
  release writes, it says what to declare. For a version the tree carries, no
  declaration helps, since the release does not move that capability. A
  branch corrects the range instead ("Correcting a range that excludes a
  carried version" above), and `pkit validate` reports the same pair where
  both are installed. A dependency
  the tree carries no component of is left to validation. The release-PR
  workflow then fails at its plan step and opens no pull request. A release
  that moves no version, only consuming `none` changesets, is not refused: it
  writes nothing a range could exclude.
- **Not the lint's.** `release lint` refuses a malformed declaration, but not a
  range that excludes a pending major. The lint refuses a declaration until the
  capability's change is pending, so refusing the range too would let the
  major and its dependents' declarations land only in one pull request.

**Tagging is a separate, anchored step** (COR-004's each-step-its-own-command
principle — the same reason `version bump` and `version tag` are distinct).
PRJ-004 tags the *committed* `.pkit/VERSION`, so the tag must point at the
release commit, which does not exist yet when `apply` runs. The sequence:

    pkit release apply                 # on the release branch: write versions + changelog; prints the trailer line last
    # commit the release, the trailer line its message's last paragraph; open the release PR to main, the line in its body
    pkit release merge <pr>            # merge the release PR (checked; lands only what apply wrote and the answer files it adds, onto its plan's commit; one squash commit, through the queue if any; head branch deleted)
    # release-tag.yml cuts v<new-backbone> on the push to main — or, fully manual:
    pkit version tag --push            # on main: cut v<new-backbone> (PRJ-004)

**The tag names the commit the release PR landed** (ADR-092 point 6). `pkit
version tag` tags the newest commit at or before HEAD on `main`'s first-parent
history that changed `.pkit/VERSION`, and names the tag by the version that
commit records. So a push that carries more than the release, or a run after a
later merge, still tags the release's own commit, and `release-tag.yml` and a
run by hand tag the same one. `main` here is the default branch as `pkit
repository base` resolves it: `origin/main` where `origin` holds it (COR-054
point 2). It refuses, tagging nothing, where:

- HEAD is off that history, as on a branch.
- That commit records no final release version, `major.minor.patch`. A
  candidate's tag stays on the commit its cut made.
- The tag exists.

It refuses in other cases too, such as in a shallow clone.
[The CLI reference's `version tag`](../cli/README.md#version-tag---push--version-untag---push) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->
lists every case.

`apply --tag` without `--pre` is refused before anything is written, naming
`pkit version tag` after the merge: the release commit does not exist yet when
`apply` runs. A component-only release (no backbone move) cuts no tag — PRJ-004
tags the backbone `.pkit/VERSION`. A release candidate's tag is cut by `apply
--pre --tag`, on the commit its cut makes (below).

### The trailer line (ADR-092 point 6)

A release consumes the changesets pending at the commit of the default branch
its plan read, so it lands sound only onto that commit, holding only what
`apply` wrote there and the answer files it adds. The history does not say
which commit that was, so `apply` prints, as its last line,
`Release-plan-commit: <the commit's full 40-character id>`, naming HEAD as it
planned: cut the release branch from the default branch's head, and run
`apply` there. Commit the release with the line as its message's last
paragraph (`git commit -m "chore(release): v<new-backbone>" -m "<the line>"`),
and put the line in the release PR's body, which the squash commit's message
takes. A reader matches the line as a whole line anywhere in a message or a
body. Push nothing else onto the release branch, and never amend the release
commit: where the default branch has moved since the plan, run the release
again from its head. An empty release commits nothing, and `apply` prints no
line.

### A release candidate — `plan --pre` and `apply --pre`

A release candidate tests a change before it merges
([PRJ-016](../decisions/project/PRJ-016-candidates-hold-no-release.md)). It is
cut from the head of the branch that holds the change, once that branch has
taken in the default branch's head, or from the default branch's head to try
the next release. `pkit release plan --pre` and `apply --pre` plan it from the
commit they run at: the versions it records and the changesets pending in its
tree, the default branch's and the branch's own (ADR-092 point 2). The plan is
the one a final release would make there, at release versions, so every check
reads it as it reads a final release's. Only the writes add the suffix `rcN`
(ADR-089 point 1).

**The refusals.** A cut refuses before it writes anything (ADR-089 point 2),
and
[the CLI reference's `release plan` and `release apply` rows](../cli/README.md#surface) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->
list each refusal with its message, and give the prompt and `--json` keys of a
cut.

**The number.** `N` is one past the highest number any release candidate's
tag on `origin` carries, whatever its version, and 1 where there is none
(ADR-092 point 3). The cut counts a tag whose full reference is
`refs/tags/v<X.Y.Z>rc<N>`. A `withdrawn/` tag, a final release's tag and
`latest` count for none, and nor does a tag only the clone holds.

**What it writes**, on top of the commit:

- each version the release moves, with the suffix and one `N` for all:
  `.pkit/VERSION`, the self-host manifest's `backbone_version:` and
  `completed_version:` lines, and each moved component's `version:` line.
- the broaden and each declared upper bound on a capability, as the final
  release writes them, at release versions, so the candidate's own components
  admit it. It raises no floor, on the backbone or on a capability, and
  consumes no changeset (PRJ-002 D4 and D5).
- the changelog section, headed by the candidate's version, each component's
  entry tagged with its candidate version. The changelog lint reads such a
  heading.
- the cut's base, in `src/project_kit/candidate_base.json`: the commit the cut
  is made from, and the version the backbone and each component record there
  (ADR-092 point 9). It sits in the package, so the wheel built from the
  candidate's commit carries it.

The wheel's version pattern in `pyproject.toml` reads PEP 440's pre-release
form, so a candidate's tree builds (ADR-089 point 9).

**Where it commits.** `apply --pre` commits the writes as `chore(release):
v<candidate>` on no branch: it detaches HEAD first, so the branch stays where
it was. `--tag` tags that commit `v<candidate>`, annotated, and only the tag
then holds it. The tag is pushed alone, and only once the wheel built from the
commit is checked (ADR-089 point 9). `apply --pre` prints no trailer line: a
candidate has no pull request. By hand:

    pkit release apply --pre --tag            # at the branch's head: write, commit on no branch, tag
    uv build --wheel                          # from the candidate's commit; install it, check `pkit --version`
    git push origin refs/tags/v<candidate>    # the tag alone, never forced
    pkit release publish-notes <candidate>    # a pre-release Release, its notes read at the tag
    git switch <branch>                       # back to the branch

No candidate's tag is moved or deleted (PRJ-016 point 5). The cut's checks
are an interlock against a mistake, not a defence: a run on a branch runs
that branch's `pkit` (ADR-092 point 10). Git refuses a push that would move a
tag `origin` holds, whatever code runs, and nothing here forces a push.

### Withdrawing a candidate

A candidate found unfit is withdrawn by a tag of its own, never by deleting
its tag (ADR-092 point 4). A dropped branch's candidate may otherwise stay the
newest for good, and `pkit upgrade --pre` would keep finding it. A person
pushes the tag `withdrawn/v<candidate>` on the candidate's commit, and says on
its Release that it is withdrawn, and why:

    git tag -a withdrawn/v<candidate> -m "<why>" 'v<candidate>^{commit}'
    git push origin refs/tags/withdrawn/v<candidate>    # the tag alone, never forced

Neither tag is moved or deleted afterwards (PRJ-016 point 5). `pkit version
untag` refuses a candidate's tag, and its refusal names the withdrawal in its
place. A deletion by hand lies outside, as any act write access allows. A
later `pkit release publish-notes <candidate>` writes the notes from the
changelog afresh, so say so on the Release again after one.

What the withdrawal changes:

- **`pkit upgrade --pre` passes it by,** and takes the newest release left,
  an older candidate or a final release. A project already on the candidate
  stays on it, since a project on a candidate moves to no other release, and
  leaves it by leaving the testers' branch (ADR-092 point 7).
- **`pkit pin <candidate>` warns of it,** and pins it all the same, since
  whoever names a withdrawn candidate asked for that one.
- **It names no install** (PRJ-004 as PRJ-016 refines it). Every reader of
  release and candidate tags matches a tag by its full reference,
  `refs/tags/v…`, so none takes a tag under `withdrawn/` for either: the tool
  update's lookup of the latest release and `--pre`'s, the cut's counter, the
  stranded-script guard's fixed version, `scripts/latest_tag.py`, which keeps
  `latest` on the highest release, and the release workflow's search for notes
  left unpublished. A `v*` pattern would match the tail of `withdrawn/v…` too.
  `--pre` and `pkit pin` match a withdrawal tag the same way, by
  `refs/tags/withdrawn/v…`, so a tag whose tail alone reads as one withdraws
  nothing.

The withdrawal is project-kit's, and the reading of it binds every project
that tests a candidate.
[The CLI reference's `upgrade`](../cli/README.md#upgrade) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->
gives `--pre`'s reading, and its `pin` and `version untag` give their
messages.

### Merging the release PR — `pkit release merge <pr>`

A release PR closes **no issue** — it is a release, not issue work — so the
project-management capability's issue-PR merge gate (`pkit
project-management merge-pr`) legitimately **refuses** it: that gate *requires*
a `Closes #N` reference. That gate is the **universal** pm capability adopters
install, and a "release PR" (the `release/*` branch + `chore(release):` title)
is project-kit's **own** release-flow concept — so baking a release exemption
into the project-neutral issue-PR gate would leak project-specific convention
into it (COR-014). Instead the release flow owns its own merge verb, beside the
`release-pr.yml` that opens the PR and the `release-tag.yml` that tags it.

`pkit release merge <pr>`:

- **Runs the cross-repository guard first** (COR-039; ADR-061 point 6). Once,
  at its entry, before it reads the PR, it compares the session's anchor with
  the repository it runs in, and the clearance covers everything the run
  changes there — the merge or the enqueue, a dequeue, the head branch's
  deletion and the local clean-up. In another repository than the session's
  anchor's it asks at a terminal, and refuses where there is none, merging
  nothing; `--allow-foreign-repo` confirms the merge. With no anchor — a
  release run from a pipeline — there is no session to compare with, the
  guard does not fire, and no flag is needed. `--dry-run` asks nothing: it
  reports how the guard passed, or ends refused, saying a run at a terminal
  would ask. The guard and its residual gaps are the CLI reference's
  (`.pkit/cli/README.md`, "Pull-request commands").
- **Guards to release PRs only.** It refuses unless the PR's head branch is
  `release/*` **and** its title is a `chore(release):` one — a PR on another
  head branch is refused with a pointer to `pkit pull-request land`. It is not a
  general issue-PR-gate bypass.
- **Refuses a release PR from a fork.** A fork's author chooses its branch's
  name and its PR's title, so a fork can open a PR that looks like a release
  PR. Release PRs come only from this repository, so it refuses a PR whose head
  is in another repository, before anything is merged or deleted — and one
  `gh pr view` does not say where its head is, since an unknown answer never
  permits a release.
- **Checks preconditions.** The PR must be open, mergeable, and have all
  required checks green; a conflicting, red, or still-running PR is refused with
  a clear reason.
- **Lands only what its release step wrote and the answer files it adds,
  onto the commit its plan read** (ADR-092 point 6), on every base. After
  its gates, just before the landing that sends the request, it reads the
  base's head from `origin` (`git ls-remote`), and fetches it and the PR's
  head where the clone lacks them.
  It refuses, nothing merged, exit 1, in a dry run too, where:
  - no commit of the release branch past the base's head carries the trailer
    line, or more than one does, or the one that does names no commit or
    more than one;
  - the PR's body carries no trailer line, or names another commit than the
    release commit does, since the squash commit's message takes the body;
  - the base's head is not the commit the trailer names: the default branch
    has moved since the release was planned;
  - the change from that commit to the PR's head holds a file or a line
    `apply` does not write. Answer files the change adds pass, and nothing
    else does, whichever commit of the branch made it.

  Each refusal names the way on: run the release again, so that it is
  planned from the default branch's head, and never amend the release
  commit. The files and lines `apply` writes are read from the clone's
  working tree, as `pkit release check` reads them, so a clone behind the
  default branch can refuse a sound release, never pass an unsound one: pull
  the base, and run again. A push to the base in the moments between this
  check and the request is not seen on a base without a queue; on one with a
  queue, the queue's check below judges the merge the queue makes.
- **Lands no pre-release version, in project-kit's own source** (ADR-089
  point 3). The default branch holds release versions alone, and a
  candidate's versions live only in its tag. The check above reads which files
  and lines a release changes, not which versions they record, so it can pass
  one. So, right after that check, in the repository the marker test
  finds (ADR-059 point 3), it reads the versions the PR's head records, as
  `pkit release check` reads HEAD's (below), and refuses where any is a
  pre-release. A release PR is never a candidate's own commit, which no pull
  request carries. Elsewhere it reads nothing, since candidates are cut only
  in project-kit's own source (ADR-089 point 2).
  [The CLI reference's `release merge` row](../cli/README.md#surface) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->
  gives the refusal and its message.
- **Is first in the queue, or waits.** On a base with a merge queue it
  enqueues the release only where the queue holds no other PR ahead of it,
  since each would land first and the release would land on another commit
  than its plan read. The landing applies this to its reading just before
  the request (its `--first-in-queue`); a queue with PRs ahead is refused,
  nothing enqueued, exit 1, naming them. Run again once the queue ahead is
  empty, and run the release again where any of them merged. A release PR
  already queued is waited for, as below.
- **Lands through `pkit pull-request land`'s sequence**, by import, and holds
  no copy of it (`.pkit/cli/README.md`, "Pull-request commands"):
  - it plans first: the landing as a dry run, pinned to the head its gates
    read, with `--force` as the landing's `--allow-dropped-head` and
    `--queued-bad-shape warn`;
  - a plan that finds the PR merged, or closed, or cannot read it, or finds
    it already queued — at the checked head, waited for, or at another
    head, taken out of the queue — skips the gates;
  - the landing after a plan that skipped the gates allows no merge and no
    enqueue (`--no-request`): a PR that left the queue between the plan and
    the landing is refused, nothing sent, exit 1, and a re-run plans afresh
    and gates;
  - every other plan runs the gates first, then the plan's own refusal,
    then the landing, which reads the PR again just before its request;
  - `--dry-run` reports from the plan and lands nothing;
  - how the landing ended is read from its end document, decoded strictly
    as a caller of the command decodes it, never from an exit code or the
    landing's in-memory end; an end that does not decode ends the run,
    exit 1, nothing deleted; every word of the report is release's own.
- **Ends with the clone's cleanup** (ADR-120 point 9). Once the PR has merged, its local clean-up pulls the base with `git pull --ff-only --prune`. It then runs `pkit workspace clean --unattended` in its own process, waiting for it up to 5 minutes, printing its line, and its warning where the clone passes its size limit. Each is a warning on failure and changes no exit code. `--dry-run` runs neither.
- **Exits by how the landing ended.**
  - `0` — merged, after the clean-up; or closed, nothing to merge. Exit 0
    does not mean merged.
  - `4` — queued, or unconfirmed: nothing deleted, a re-run completes it.
  - `3` — the head moved; the queue dropped the PR; or, no queue seen,
    GitHub never reports it merged once it was merged or queued; nothing
    deleted.
  - `1` — refused, unreadable or failed; a gate refused; or the landing's
    end did not decode.
- **What landing through the sequence changed**, one outcome each:
  - Every run that lands reads the PR once more first: the plan's reading,
    and the squash-commit defaults where the base has a queue.
  - A PR auto-merge holds on a base without a queue is gated, then merged
    directly; it used to be taken for a queued PR and waited for without
    the gates. Its base's requirements met, it merges, exit 0.
  - The same PR, its base's requirements unmet, is refused by gh: exit 1,
    with a warning that auto-merge is still armed and will merge it,
    unpinned, once they are met.
  - A head that moved between release's view and the landing's reading
    exits 3, nothing sent; the pinned request used to fail, exit 1.
  - A base changed after release's view, to one whose queue would not make
    the release's commit, is refused at the landing's reading, exit 1; the
    PR used to be enqueued there.
  - A queue switched on after release's view is found at the landing's
    reading: the defaults are read, and the PR is enqueued; it used to be
    merged directly, which gh turned into an enqueue nothing had judged.
  - A release PR closed without merging after release's view now exits 0,
    "nothing to merge"; gh's refused merge used to exit 1. Exit 0 does not
    mean the release merged: a script that needs to know reads the PR —
    `pkit pull-request read <n> --json`, its `reading.merged` — never the
    exit code.
  - A direct merge GitHub reports merged at another head than the checked
    one deletes the head branch at the head that merged, with a warning,
    exit 0; it used to name the checked head, so the deletion was refused
    and the branch kept.
  - A PR the plan finds queued that leaves the queue before the landing's
    reading is refused, nothing sent, exit 1; release used to wait for it
    and report it dropped, exit 3.
- **Merges** per the project's merge convention: one squash commit on the
  base branch whose subject is the PR title and whose body is the PR's body,
  read just before the request, so the trailer line lands with it (ADR-061
  point 8), pinned to the head whose checks it read, head branch deleted on
  merge. The merge is the backbone's one merge
  mechanic (`pkit pull-request`), the one project-management's merge verbs
  land issue PRs with. A merge command that succeeds is not taken for a
  merge: the PR is read again, and only once GitHub reports it merged is the
  head branch deleted — on GitHub by the backbone's deletion (`pkit
  pull-request delete-branch`'s, imported), only while its tip is the head
  the PR merged at, in one compare-and-delete request, so a push made after
  the merge is not lost; then a best-effort local cleanup (below), so a run
  from a worktree or a detached HEAD completes once the merge lands. What
  became of the remote branch is said in one line and does not fail the
  run: kept — its tip
  moved, another open PR uses it as its head or as its base, or GitHub
  refuses to delete it — not there, or asked for with no answer that tells
  whether it was deleted; where it was not deleted, the line names the
  command that deletes it later (`pkit pull-request delete-branch <n>
  --expect <sha>`). The local head goes only with the remote one — it is
  deleted only once that one was deleted or is gone, and kept, said in one
  line, otherwise — and only when everything on it merged: its tip is the
  head the PR merged at, or behind it; a local head holding commits past it,
  or one this clone cannot compare, is kept with a warning. A merge at a head other than
  the one whose checks were read is warned about. A head that lives in a fork
  is never deleted — its name is the fork author's choice and could name an
  unrelated branch here. No `Closes #N` requirement — a release PR has none.
- **Leaves a clone with work in progress where it is** (#2189). After the
  merge, the local cleanup depends on where the clone is:
  - **On the head branch with a clean working tree**, the run switches the
    clone to the base and fast-forwards the base. The run deletes the local
    head on the terms above. Where the switch fails, as when another
    worktree holds the base, the run warns and keeps the clone on the head
    branch
  - **On the base with a clean working tree**, where a release is usually
    merged from, the run only fast-forwards the base. Any local head is
    kept, and a fast-forward that fails warns and changes nothing
  - **Anywhere else**, the run leaves the clone where it is, pulls nothing
    and keeps any local head, saying so in one line. That is a clone on
    another branch or a detached HEAD, one with uncommitted changes,
    untracked files included, or one whose working tree git cannot read. A
    checkout would move such a clone, with any changes, onto the base,
    where its next commit could land
- **Lands through the merge queue** where the base has one, rather than
  around it. The queue makes the squash commit itself, by its own merge
  method and from the repository's squash-commit defaults, ignoring what a
  merge command passes — so the run refuses, enqueuing nothing, unless the
  queue squashes and the defaults are the PR title and the PR body
  (`PR_TITLE` and `PR_BODY`; set them with `gh api -X PATCH
  repos/{owner}/{repo} -f squash_merge_commit_title=PR_TITLE -f
  squash_merge_commit_message=PR_BODY`). A head the queue already dropped is
  not enqueued again unchanged: its checks may have failed on the merge the
  queue was about to make, or a maintainer may have taken it out on purpose.
  The run refuses, naming when and why the queue dropped it; push a fix and
  run again, or pass `--force` to enqueue the same head again — the rule
  project-management's merge verbs keep. It enqueues the PR pinned to the
  checked head, prints where it stands (`position 2 in the queue, awaiting
  checks, about 5 min to merge`), and waits for the merge — as long as the
  queue estimates plus 2 minutes, at most 30, or `--wait-minutes`. Then:
  - **merged** — the head branch is deleted (at the head that merged), exit 0;
  - **still queued** when the wait ends, or with `--no-wait` at once — exit
    4, nothing deleted; the PR is accepted, and the same command run again
    once it has merged deletes the head branch. A run on a PR already in the
    queue waits for it rather than enqueueing it again — warning when the
    queue would not make the release's squash commit, since the PR lands as
    the queue composes it unless it is taken out first — and a run on a
    merged PR runs only the clean-up;
  - **dropped** by the queue — its checks failed on the merge it was about
    to make, or it no longer merged cleanly — exit 3, with what the queue
    reported; nothing is deleted. Fix it and run again;
  - **head moved** after the checks were read, while the run waits — the PR
    is taken out of the queue; exit 3, nothing deleted. Taking it out races
    the queue, so commits nobody checked may merge, and which way it goes
    turns on timing. Where taking it out finds the PR merged, the run says
    at which head and exits 3, and a re-run deletes the head branch; where
    it cannot tell whether the PR is out, it says how to take it out by
    hand. Where the run's first reading at the new head already shows the
    PR merged, that is a merge as above, exit 0, warned about as "Merges"
    above says. Once a run has exited 4, nothing takes the PR out on a
    push, and the queue may merge the later head. A release merged at a
    later head is tagged as any other ("Does not tag" below), though the
    run read only the earlier head's checks. Whether such a release is
    tagged before a person has looked at it is open (#3357).

  Without a queue the merge is direct, pinned to the checked head; if GitHub
  then reports the PR queued rather than merged (a queue switched on
  meanwhile), it is waited for as above, and if GitHub cannot be read to
  confirm the merge the run exits 4 with nothing deleted, for a re-run to
  complete. A direct merge gh accepted that GitHub never reports merged
  exits 3, naming the PR's state — nothing is deleted.

  Every `gh` call is bounded, the reading of the release PR among them, so
  no stuck call holds the run. A merge or an enqueue that gets no answer is
  settled by reading the PR (`.pkit/cli/README.md`, "Pull-request
  commands"): made, the run goes on as it would; not seen made on two
  readings, it refuses, exit 1, saying what the readings saw and that this
  run saw nothing merged — never that nothing merged, since GitHub may still
  apply the request — and naming the reading (`pkit pull-request read <n>`)
  and the re-run that tell; and when GitHub cannot be read since, the run
  says so plainly — what was asked, that whether it was made is not known,
  and the command that reads the PR — claiming neither that the release
  merged nor that it did not, and exits 4 with nothing deleted, for a run
  once GitHub answers to complete. A run that cannot read the release PR —
  its view answered with something that is not JSON among it — or how its
  base merges, before it asks anything says that this run asked nothing; so
  does one whose view names the head in another form than a full commit id,
  which the landing refuses before it reads.
- **Does not tag.** `release-tag.yml` cuts the backbone tag on the resulting
  push to `main` (VERSION-driven, PRJ-004); the merge and the tag stay split.
- **Is idempotent**: on a closed PR it reports there is nothing to merge, and
  on a merged one it runs only the clean-up — neither is an error. It derives
  the repo from the ambient `gh` context (no hardcoded owner/repo), so it is
  project-neutral.

It stays **human-gated**: a human decides to run it; nothing auto-merges.
One exception is the queue's merge of a later head ("head moved" above).

### The queue's check — `pkit release check-queue`

A merge queue makes the squash commit itself, onto whatever the PRs ahead of
the release left, so `pkit release merge`'s check before the request does not
judge what the queue merges. `pkit release check-queue` judges it, on the
queue's merge, applying the same predicate from the same module. For each
commit from where the merge left the base to its head, on its first-parent
line, whose subject is a `chore(release):` one — the squash commit the queue
made of a release PR — it fails where:

- the commit's message carries no trailer line, or names more than one
  commit;
- the commit has more than one parent;
- its parent is not the commit the trailer names, as when another PR's
  squash commit came before it in the group;
- its change from that commit holds a file or a line `apply` does not write,
  beyond the answer files it adds.

It prints a line for each release commit it judged, and the way on where one
fails: run the release again, so that it is planned from the default branch's
head, and never amend the release commit. A merge with no release commit
passes. It reads git alone: no fetch and no pull request.

- **`--base REF`**: the group's base.
  [The CLI reference's release commands](../cli/README.md#release-plan--release-apply--release-merge--release-publish-notes--release-check--release-check-queue--release-lint) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->
  give its default.
- **`--head REV`**: the group's head, by default `HEAD`.

It binds only where a project's required check runs it on the queue's merge
(ADR-092 point 6).

### Release notes — `pkit release publish-notes <version>`

Cutting a release leaves a bare git tag; the GitHub release page
(`…/releases/tag/vX`) then shows nothing about *what changed*. `pkit release
publish-notes <version>` fills that gap: it extracts that version's
`CHANGELOG.md` section (the lines from its `## <version> …` heading up to the
next release heading, including the section's trailing `[#N]:` link block) and
publishes it as the body of a GitHub Release for tag `v<version>`.

- **Notes only — never an artifact (the guard).** The Release carries **no
  file, tarball, or wheel**, and does not use `--generate-notes` (the section
  is supplied verbatim). The no-artifact posture is project-kit's distribution
  choice — see **PRJ-004** for the why; in short, install stays the git URL at a
  tag, and the Release is a **notes overlay** on that tag, never an
  artifact/download channel. Do not add an upload.
- **A section too long for a Release gets short notes.** GitHub keeps at most
  125,000 characters in a Release's body, and a section within that is
  published whole. A longer section is replaced by short notes, which hold:
  - the section's heading;
  - a link to that section of `CHANGELOG.md` at the tag, on the GitHub
    repository `origin` names (without a GitHub `origin`, the file and the
    section are named, unlinked);
  - each component's bump, from the version an older section last records
    for it to the one this section gives it.

  The notes reach `gh` on its standard input, never as an argument, so their
  length never meets the system's limit on one argument.
- **Idempotent.** Re-running **updates** the Release's notes rather than
  erroring; it creates the Release the first time and edits it thereafter. A
  **missing tag is a clear error** (the create path passes `--verify-tag`, so
  `gh` refuses to publish notes for a tag that does not exist).
- **A candidate's notes** (a version `X.Y.ZrcN`) are read from `CHANGELOG.md`
  at its tag, since only the tag holds the commit that records them, and its
  Release is marked a pre-release (`--prerelease`). So GitHub never shows a
  candidate as its latest release (ADR-089 point 9). Where the clone lacks the
  tag, it says to fetch it.
- **A candidate's notes end with how to try it,** after its section or its
  short notes (ADR-092 point 4): on a branch of the project, left to go back;
  by `pkit pin <candidate>`, which reaches the candidate the notes describe,
  where `pkit upgrade --pre` takes the newest, which may be another branch's;
  or, where `pkit pin` refuses a candidate, as a release from before
  candidates does, by the first hop, the candidate's own upgrade through the
  router's bypass. A move cut short goes on with the command that started it,
  run again (ADR-089 point 8).
- **`--dry-run`** prints the notes it would publish, and whether they are the
  whole section or the short notes, without calling `gh`.
- **Project-neutral.** The repo is derived from the ambient `gh` context (the
  git remote in the working directory), with no hardcoded owner/repo — the same
  discipline as `pkit release merge`.
- **Runs the cross-repository guard first**, at its entry, as `pkit release
  merge` does: in another repository than the session's anchor's it asks at a
  terminal and refuses without one, publishing nothing, unless
  `--allow-foreign-repo` confirms it; in a pipeline, with no anchor, it needs no
  flag. `--dry-run` never asks. So does `pkit version tag --push` — and
  `version untag --push` — before the tag is made or pushed; a tag made only
  locally runs no guard.

It slots into the sequence after the tag is cut:

    pkit version tag --push            # on main: cut v<new-backbone> (PRJ-004)
    pkit release publish-notes <new-backbone>   # notes-only Release for that tag

In CI this runs automatically inside `release-tag.yml` (below), right after the
tag is cut.

## Automated flow (CI)

Two workflows under `.github/workflows/` turn the manual sequence above into a
human-gated automation. They **never auto-merge** — a human reviews the release
PR and merges it with `pkit release merge <pr>` (the sanctioned path above); the
automation only proposes and, post-merge, tags.

**1. `release-pr.yml` — open the release PR, or cut a candidate.** Started by
hand only (`workflow_dispatch`): a release is cut when the maintainer starts
it. One concurrency group, `release`, keeps two runs apart (ADR-089 point 9).
Every run starts in the job `start`, which:

- **Refuses** a run started without the input `pre-release` on any branch but
  the default branch, the one `pkit repository base` names (ADR-092 point 5).
- **Finishes the notes an earlier run left unpublished.** A tag on `origin`, of
  a final release or a candidate, with no GitHub Release lacks its notes: the
  run that pushed it stopped before it published them. The job lists the tags
  with `git ls-remote` and the Releases with `gh api`, and
  `scripts/release_pr.py unpublished` names each such version, oldest first.
  It passes by a tag below the oldest tag that has a Release, since that tag
  predates the notes. It runs `pkit release publish-notes` for each version it
  names. Where one fails, or the listing does, it warns and goes on, and the
  next run tries again.

Started without the input, the job `release-pr` then:

- Computes the release from the pending changesets (`pkit release plan --json`)
  and **no-ops cleanly** when nothing moves a version (an empty release, or only
  `none` changesets — those wait for the next real release rather than opening a
  version-less PR).
- Creates a release branch off `main`, runs `pkit release apply --yes`
  (versions + broaden + declared floors + `CHANGELOG.md`, consuming the
  changesets), and commits `chore(release): v<new-backbone>`, the trailer
  line `apply` printed its message's last paragraph. It then pushes and opens
  a **release PR**, the trailer line last in its body. `scripts/release_pr.py` names the branch, and
  writes the PR's body before the push:
  - **The branch** is `release/v<new-backbone>`, or `release/<run id>` for a
    release that moves no backbone. A run that failed after its push leaves
    `release/v<new-backbone>` on `origin`. Where that branch exists with no PR
    open from it, the run pushes `release/v<new-backbone>-<run id>` instead.
    `pkit release merge` takes any head under `release/`, so it merges each.
  - **The body** shows the computed bumps, each with the floor raises and upper
    bounds a changeset declared for it, on the backbone and on capabilities, as
    `plan` prints them. It shows any migration-dir warnings, and the generated
    changelog section, raised floors included, for review.
  - **A long changelog:** GitHub keeps at most 65,536 characters in a PR's
    body. Where the changelog section would take the body past that, a link to
    `CHANGELOG.md` on the release branch takes the section's place. The bumps
    and the warnings stay whole. `pkit release publish-notes` links a section
    too long for a Release the same way.
- **Replaces a release PR planned from an older head.** A release PR open
  from a head under `release/` whose body's trailer line names the head it
  runs on is current, and the run skips rather than opening a duplicate. One
  that names another commit, or none, can no longer land sound, so the run
  closes it, deleting its branch, with a comment naming the head it plans
  from, and opens the release planned from that head.
- Does **not** tag — the tag must point at the *merged* release commit (PRJ-004),
  which does not exist until the human merges. Tagging is workflow 2.

Started with the input `pre-release`, on any branch, the job `pre-release`
cuts a candidate from that branch's head instead (ADR-092 point 2; ADR-089
point 9). It opens no pull request and merges nothing, so `release-tag.yml`
does not run. In order, it:

- runs `pkit release check --base <default branch>`, so no candidate carries a
  surface change no changeset moves. It reads no label, so a branch whose pull
  request passes by `skip-changeset` is cut only once it carries a `none`
  changeset. It runs before the cut, so it reads the branch's tree, never the
  candidate's, and fails where the branch records a pre-release version
  (ADR-089 point 3; "The surface-without-changeset CI guard" below).
- runs `pkit release apply --pre --tag --yes`, which commits the candidate on
  no branch and tags it, or refuses before it writes anything (above).
- builds the wheel from the candidate's commit, installs it apart from the
  checkout, and checks that its `pkit --version` names the candidate. Where it
  does not, the run stops before the tag is pushed.
- pushes the tag alone, never forced, and publishes the candidate's notes as a
  pre-release Release. Where the notes fail, the next run's `start` finishes
  them.

**2. `release-tag.yml` — tag + notes post-merge.** Runs on `push` to `main`.
Detection is **VERSION-driven, not message-driven** (a release PR may land as a
merge, squash, or rebase, so the head commit's message is unreliable): if the
tag matching `.pkit/VERSION` does not yet exist, it cuts it via `pkit version
tag --push`, on the commit the release PR landed (above), then — **only when it
just cut a tag** — publishes the notes-only
GitHub Release for that version via `pkit release publish-notes` (body = the
`CHANGELOG.md` section, or its short notes when it is too long; **no
artifact**, per the guard above). Naturally
**idempotent** — a non-release push doesn't change `.pkit/VERSION`, so that
version's tag already exists, the publish step is skipped, and the job no-ops.
Backbone tag only (per-component tags were dropped by design, PRJ-004).

On every run, tag cut or not, it then points the tag **`latest`** at the
commit of the highest release tag, through `python3 scripts/latest_tag.py
--push` (PRJ-004). That is what `uv tool install …@latest` installs. The script
creates `latest` where it is missing and moves it where it lags. Where `latest`
already points there, it pushes nothing.

- **The push** is forced, since git moves no tag without force, and leased on
  the value the run read. A run that read an older state never moves `latest`
  back. Where its push fails, the script reads `origin` again: the run passes
  where `latest` already points at the highest release, and fails otherwise,
  and the next push to `main` mends it.
- **The writer:** by design this step alone writes `latest`, and nothing on the
  host enforces it. Outside GitHub Actions the script's `--push` refuses, and
  without it the script says what it would do.
- **No branch named `latest`:** uv can take a branch before a tag of the same
  name. While such a branch exists on `origin`, the script refuses and the run
  fails.
- **The readers:** a release tag is `v<major>.<minor>.<patch>`, judged as `pkit
  upgrade` judges every tag the release step cuts, so the script and every reader
  of release tags skip `latest`.
- **What it needs:** the standard library and git, on the runner's own
  `python3`. Nothing is installed for it.

### One-time repo setup (enable the automation)

Before the first automated release, enable one repository setting — without it
`release-pr.yml` fails at `gh pr create` with *"GitHub Actions is not permitted
to create or approve pull requests"* (observed cutting v1.140.0):

- [ ] **Settings → Actions → General → Workflow permissions** → check **"Allow
  GitHub Actions to create and approve pull requests."** This is a repo/org
  toggle that gates *every* Actions-created PR; the workflow's own
  `pull-requests: write` permission is necessary but **not sufficient** without
  it.
- [ ] *(Optional, recommended)* add a **`RELEASE_PAT`** secret so `checks.yml`
  runs on the release PR automatically — see Token handling below. Without it the
  release PR still opens; its CI just has to be kicked manually.

That is the whole setup — both workflows already ship in `.github/workflows/`;
nothing else is needed to turn the automation on for a repo.

### Token handling (read before relying on downstream CI)

The default `GITHUB_TOKEN` opens the release PR, but by GitHub's loop-prevention
rule a PR it opens does **not** trigger `on: pull_request` workflows — so
`checks.yml` would not auto-run on the release PR. Two ways this is handled:

- **Preferred:** set a repo/environment secret **`RELEASE_PAT`** (a PAT or
  fine-grained token with `contents` + `pull-requests` write). `release-pr.yml`
  uses it when present, so the PR triggers `checks.yml` normally.
- **Without it:** the workflow still works; a maintainer kicks the PR's checks
  (re-run or an empty commit), and `checks.yml` runs on `push` to `main` after
  the merge regardless. Pushing the tag with `GITHUB_TOKEN` likewise won't fire
  a future `on: push: tags:` workflow — there are none today; `RELEASE_PAT`
  covers that case if one is added.

Workflow permissions are minimal: `release-pr.yml` gets `contents: write`
(the branch, a candidate's tag, and the notes it finishes or publishes) +
`pull-requests: write` (the PR); `release-tag.yml` gets `contents:
write` (the tag, `latest` **and** the notes-only Release — all are `contents`).
Neither has merge authority.

### Migration-dir prediction warning (#465)

Migration dirs are named `<X.Y.0>` and authored in the same change-set as the
surface they migrate (COR-010) — so the name *predicts* the release version
before the release computes it. `pkit release plan` (and `apply`) warn when a
migration dir above the version its tier records does **not** match the
version the release computes for that tier — an orphaned prediction (the
coupling flagged on \#465). That holds for the backbone's dirs, against
`.pkit/VERSION`, and for each adapter's and capability's, against its
`package.yaml`. A dir of a tier the release does not move warns too. The
warning is **non-fatal** (surface is a human judgment) and rides along in the
release PR body via the `--json` summary's `migration_warnings`, the
backbone's first.

### The stranded-script refusal (ADR-092 point 8)

`pkit release plan` and `apply` refuse, before anything is written, a release
that would ship a stranded migration script. Such a script sits in a folder at
or below its tier's fixed version, and is new since the commit that fixed that
version, so no project that took the version runs it. In project-kit a version
is fixed at the first final release tag that carries the version the newest
tag records, read from the remote's tags.

So a run needs the remote's tags and the commits they name, which
`release-pr.yml`'s full checkout gives it, and refuses without them. The
refusal names a folder to move each script to, past the version `main`
records, which `pkit migrations check-diff` accepts too.
[The lifecycle reference, "Which version a migration targets"](../lifecycle/migrations.md#which-version-a-migration-targets)
gives where each kind of project fixes a version, what the refusal skips, and
the window a merge after a release leaves.

### Cutover — the old path still works

This is the **introduce** step of introduce → migrate → retire. `pkit version
bump <segment>` (and its `unbump` / `--pre` siblings) is unchanged and fully
functional; the release step *adds* the declare-then-apply path beside it.
`version tag` tags a final release only, on the commit its release PR landed
(above). Both broaden `requires_backbone` today (broadening is idempotent), so the
two coexist safely; only the release step raises a declared floor, since only
it reads changesets. Retiring in-branch bumping — once the release path is
trusted — is a downstream change.

## The surface-without-changeset CI guard

`pkit release check [--base <ref>]` fails a PR that touches a component's
surface but adds no changeset for it. The diff runs from where the branch left
its base: `--base`, else `$PKIT_CHECK_BASE`, else the project's default branch
(COR-054; `pkit repository base` shows it). Wired as a PR-scoped step in
`.github/workflows/checks.yml` (it needs the PR base ref and PR labels, which a
local pre-push hook lacks — so it is not in `scripts/check.sh`). Run it locally
with `pkit release check`.

**What a green surface check means.** Every component whose surface the diff
touches is named by a changeset the diff itself carries — a file under
`.changes/unreleased/` it adds, edits or renames — or an escape hatch or the
release-PR exemption (below) waived the check. A pending changeset the diff
leaves alone does not count, even when it names the same component: one an
earlier PR merged, or one merging the base brought onto the branch, declares
that PR's change, not this one's. Editing a pending changeset counts whatever
the edit — the guard reads which files the diff changes, not what changed in
them — so extending a pending changeset's note to cover this change declares
it; review judges whether the note does. The diff is committed work only: a
changeset not yet committed is not in it.

**A declared floor rides on its component or a release of it (PRJ-002 D4).**
From the same diff, the guard also fails a PR that declares a
`requires_backbone` or `requires_capabilities` floor, or a
`runs_on_capabilities` upper bound, for a component it neither touches nor
moves. A wider bound changes what the component claims to run on, so it is
held as a floor is:

- **Declares** — the PR adds or edits a changeset, and the floor it carries
  differs from the one the file held at the merge base (added, or its value or
  component changed). A note-only edit of a pending floor changeset, or a
  re-quoting, declares nothing and is not judged; a pending changeset an
  earlier PR merged was judged on that PR.
- **Touches** — any changed file under the component's subtree, the same path
  heuristic as the surface check. A README-only or comment-only edit counts:
  the guard cannot tell it from a code change, so it holds a declaration to a
  diff, not to the truth of the need, which review judges.
- **Moves** — the changeset carrying the floor is `patch` or above. That is the
  correction path: a need found after the component shipped, declared in a
  floor-only `patch` changeset for it, passes although the PR touches nothing
  of the component.

What is left is a floor on a `none` changeset for a component the PR leaves
alone — which the lint also refuses, whatever the diff, since a `none`
changeset may not carry a floor (check 3 below); what the guard adds is the
pull request that declared it. **No escape
hatch waives this check**: the `skip-changeset` label and the release-PR
exemption below both waive the surface check only, and a release diff only
deletes changesets, so it declares no floor. A changeset whose
`requires_capabilities` or `runs_on_capabilities` is not a mapping of
capability names to single values cannot be read, so it fails the guard, as it
fails every release command.

**A branch edits a range only to correct it (PRJ-002 D1).** From the same
diff, the guard reads each package file a component's tree changes, at the
merge base and at HEAD, and fails a PR that edits the range of a
`requires_capabilities` entry the base already holds. It passes the one
correction D1 allows, and a release's own writes ("Correcting a range that
excludes a carried version" above). Ranges are compared as version ranges,
so a re-quoting or a respelling of the same range is no edit. No escape
hatch waives this check either.

**The default branch holds release versions alone (ADR-089 point 3).** In
project-kit's own source, the repository the marker test finds (ADR-059
point 3), the guard also fails where HEAD's tree records a pre-release
version, PEP 440's: the backbone's in `.pkit/VERSION`, or a component's in its
`package.yaml`. A candidate's versions live only in its tag, on a commit no
branch holds (ADR-089 point 1), so a tree bound for the default branch that
records one took in a candidate's commit, by hand or by a mistaken run. The
guard reads the tree, not the diff, and committed work only.

- **A candidate's own commit passes:** HEAD where the backbone records a
  candidate's version, `X.Y.ZrcN`, and the clone's tag `vX.Y.ZrcN` names
  HEAD, as a cut leaves it. A commit made on top of it, or a merge that takes
  it in, is no candidate's own commit. CI checks a pull request on the merge
  GitHub makes, which no tag names, so the pass never reaches a pull request.
- **Elsewhere it binds nothing.** Candidates are cut only in project-kit's own
  source (ADR-089 point 2). In another repository, an adopter's own component,
  or a default branch a tester moved to a candidate, may record a pre-release.
- **No escape hatch waives it,** the `skip-changeset` label included.
  [The CLI reference's `release check` row](../cli/README.md#surface) <!-- unanchored: points the reader on to a page that anchors this one, so an anchor back would make a cycle -->
  gives its message.

`pkit release merge` holds the same rule at the merge (above).

**Escape hatches for the surface check** (so trivia / docs PRs aren't forced
into ceremony):

1. A **`none` changeset** naming the component, carried by the PR like any
   other — an in-repo, reviewable "not a surface change" declaration.
2. The **`skip-changeset` label** — surfaced to the guard as
   `PKIT_CHANGESET_SKIP=1`; passes the surface check unconditionally.

**Release-PR exemption (automatic, no label).** A release PR *is*
`pkit release apply`'s output — it bumps `.pkit/VERSION` and each moving
`package.yaml`, rewrites `requires_backbone` lines (the broaden and any declared
floor) and the `version:` line of a `requires_capabilities` entry whose floor or
upper bound a changeset declared, moves the self-host `.pkit/manifest.yaml`'s `backbone_version` on a
backbone release, prepends `CHANGELOG.md`, and **deletes** the consumed
`.changes/unreleased/*` changesets. That diff would trip the guard (VERSION and
`package.yaml` are surface) while the changesets it would need are exactly the
ones it just consumed. The guard recognises a release diff **by its content**,
against one list of what a release writes (`release_writes` in
`project_kit/release.py`), made of the files and line patterns the release step
writes through — each file, the status the write leaves, and, for a file
rewritten in place, the only lines it changes, through the patterns the
writers rewrite them by (a `package.yaml`'s `version:` line and a
`requires_backbone:` range the broaden widens or a declared floor raises, a
`requires_capabilities` entry's `version:` range a declared floor raises or a
declared bound widens, the
manifest's `backbone_version:`). A release PR may also carry the answers its
writes need, in answer files the diff adds: an answer file is no surface, so it
may stand beside the writes, though it shows no release on its own. A diff that
is *only* those writes and the answer files it adds, and more than the consumed
changesets and those answer files, is the release itself, not a new surface
change, and passes the surface check with no `skip-changeset` label. The signal
is the content rather than the branch name, so it is self-contained (works locally
and in CI, on any branch, in any adopter's repo) and a branch named `release/*`
does not produce it; CI raises no hatch for one. It is strict — a single stray
file or line outside the list (a `src/` edit riding along, a document, an
answer file the diff edits or removes, a manifest line beside
`backbone_version`, a `requires_backbone` range the release never writes, such
as `"*"`) makes the diff no longer the release, so the guard
runs normally and the exemption can never smuggle real surface through. A write
the release step gains joins the list in the same change; otherwise the guard
fails the next release PR that makes it.

**Limits (read this).** Surface is ultimately a **human judgment** (PRJ-002
D2); the guard is a **path heuristic** and cannot be exact:

- It **false-positives** — a README-only or comment-only edit under a
  component subtree, or under a backbone-surface prefix, trips it even though no
  surface moved. Override with a `none` changeset or the label.
- It **false-negatives** — a genuine surface change expressed only in a path
  outside the heuristic's prefixes (see `BACKBONE_SURFACE_PREFIXES` in
  `project_kit/release.py`) slips through. The guard is a reminder, not a
  proof; reviewers still judge surface.
- **Decision-only PRs** (a COR / PRJ / ADR / DEC) trip the guard on purpose —
  `.pkit/decisions/` is a backbone-surface prefix. Declare **`none`** for a
  *design-ahead* decision (the feature ships in a later implementation PR that
  carries the real changeset) or a **real** changeset for a *self-executing*
  rule change (its text is itself an adopter-observable behaviour change). The
  design-ahead-vs-self-executing test is spelled out in PRJ-002.

The backbone-surface prefixes and per-component subtrees are reviewable data in
`project_kit/release.py` — tune them as the tree evolves.

## The changeset + changelog format lint

`pkit release lint` validates the **objective, mechanically-checkable subset**
of the format contract above. It is a *format* check distinct from the surface
guard: the guard asks "does a surface change carry a changeset?"; the lint asks
"is the changeset / changelog **well-formed**?". It reads committed files only
(no PR base ref, no labels), so — unlike `release check` — it rides in the
shared aggregator (`scripts/check.sh`), which both the local pre-push hook and
`checks.yml` run. Run it locally with `pkit release lint`.

**What it checks (objective only):**

1. **Changeset category and `pr`** — when a changeset carries a `category`, it
   must be one of the Keep-a-Changelog groups (`Added` · `Changed` ·
   `Deprecated` · `Removed` · `Fixed` · `Security`). Absent is fine (it
   defaults at render); an *unknown* category fails. When it carries a `pr`, it
   must be the pull request's number (`465`) or an `http(s)://` URL ending in
   it — the two forms the renderer links (see "The changeset fields behind it"
   above); anything else (`#465`, `PR 465`, `0465`, a URL with no number)
   fails. Absent is fine.
2. **Changeset body** — for a version-moving changeset (not `none`), the body
   must be non-empty, **not solely a bare reference** (`#478` / `ADR-013` /
   `DEC-001` / `COR-010` / a bare URL — the objective proxy for "no
   jargon-only entry"), start capitalized, and end with a period. A `none`
   changeset produces no changelog line, so its body is not linted (its
   category and `pr` still are).
3. **Changeset floor field** — a `requires_backbone` field must say `release`
   (in a release that ships a release version of the backbone) or name a
   release version the tree records (a `CHANGELOG.md` release heading, or the
   backbone it carries) at or below the current `.pkit/VERSION`, on a
   version-moving changeset of a capability or adapter whose
   `requires_backbone` is `">=X.Y.Z,<A.B.C"` or `">=X.Y.Z"`. It fails on the
   backbone, on a `none` changeset, on an unknown component or one with no
   floor in that shape to raise, on any other value — an explicit version
   above the current backbone, one the tree records no release of, a
   pre-release, or one with a leading zero included; an unquoted `1.150`,
   which YAML reads as a number, is reported as written, with a hint to quote
   it — and, for `release`, when the backbone the release would ship is a
   pre-release — the same check `release plan` / `apply` refuse on, so the
   lint reports it before the release does. An empty value declares no floor.
   A `.pkit/VERSION` that holds no version is reported once, at that file,
   since no floor can be checked against it. Whether the PR declared the
   floor on a change to the component or a release of it is the guard's
   check, not the lint's: the lint reads no diff. The components are read only
   when a changeset carries the field. **The escape hatch does not cover this
   check**: it is the release's own refusal, reported early, and an invalid
   field blocks every later release on `main` until it is fixed.

   A `requires_capabilities` field is checked the same way, for each
   capability it names: the value must say `release` — when a pending changeset
   moves that capability — or name a release of that capability the tree
   records (the `**<capability> X.Y.Z**` tag that opens a `CHANGELOG.md`
   entry, or the version the tree carries for it) at or below the version the
   tree carries, on a
   version-moving changeset of a component whose `requires_capabilities` lists
   that capability once with a range `">=X.Y.Z,<A.B.C"` or `">=X.Y.Z"`. It
   fails on the backbone, on a `none` changeset, on an unknown component, on a
   name that is the backbone or no component the tree carries, on a capability
   the component does not list or lists more than once or in another shape, and
   on any other value. A field that is not a mapping of names to single values
   is refused when the changeset is read, by every release command and the
   guard alike. The escape hatch does not cover it either.

   A `runs_on_capabilities` field is checked the same way: for each capability
   it names, the value must say `release`, and a pending changeset must move
   that capability, on a version-moving changeset of a component that lists it
   once with such a range. It fails on the same carriers, names and entries,
   and on any other value. The escape hatch does not cover it. A range that
   excludes a pending major is not checked here: the release refuses it ("The
   declared upper bound and the refusal" above).
4. **`CHANGELOG.md` structure** — release-section (`## `) headings match the
   generator's shape (`## <version> — <date>` or a date-only `## <date>`; the
   canonical KaC `## [<version>] - <date>` is also accepted), and every
   category (`### `) heading is a known group. Only heading **structure** is
   checked — the entry text itself is not.

**What it does NOT check (and why).** It makes **no attempt** at the
plain-language / no-in-body-jargon discipline (the "Language — Common
Changelog" section above). Whether an entry is a plain, user-facing sentence
free of internal jargon is **human judgment**, left to the guide and to review
— exactly the line the surface guard draws for "is this a surface change?".

**Limits (read this).** Like the surface guard, the lint is a **reminder, not
a proof**:

- The capital-start check **false-positives** on a legitimate entry that opens
  with an inherently lowercase identifier (e.g. an entry beginning `pkit …`, as
  the `1.140.0` changelog entry does — that entry is *not* linted because the
  lint reads changelog *structure* only, but a changeset body written the same
  way would trip it). Override with the escape hatch.
- It cannot judge whether a well-formed sentence is *actually* plain and
  jargon-free — a body that is grammatically perfect but full of module names
  passes the lint and is caught only in review.

**Escape hatch:** `pkit release lint --skip`, or set `PKIT_CHANGELOG_LINT_SKIP`
(any of `1`/`true`/`yes`) — passes the format checks unconditionally, for the
rare case an objective rule mis-fires. It does not pass an invalid floor field
(check 3).

The category set and heading shapes are reviewable constants in
`project_kit/release.py` (`CHANGELOG_CATEGORIES` and the heading regexes).

## The shareability check — `pkit release check-shareable <component>`

A **pre-sharing lint**: before a capability is shared to be consumed
**externally-sourced** ([COR-041](../decisions/core/COR-041-external-source-distribution.md)),
verify it is ready. A consumer pulls the capability **whole at a pin**, reads its
manifest, and gates compatibility on the declared `requires_backbone` range
against the consumer's own backbone
([ADR-040](../../tech-docs/architecture/decisions/ADR-040-external-source-write-path.md)
point 4). For that to work the capability must declare the pieces the consumer's
gate reads — this checks that objective subset and reports **pass or the
specific gaps**:

- **A `version`** — a consumer pins by version, so the manifest must declare a
  non-empty `component.version`.
- **A well-formed manifest** — the `package.yaml` must parse as a YAML mapping
  with a `component:` block.
- **A bounded `requires_backbone` range** — a `>=LOW,<HIGH` form the consumer's
  compatibility gate can evaluate. An unbounded or open form (`*`, a bare
  `>=X`) cannot gate a backbone and is flagged.

It also **warns** (non-blocking) on cheaply-detectable **local-only
assumptions** — an absolute filesystem path or a `file://` URL in the manifest,
which a consumer will not have. That is a **heuristic reminder, not a proof**;
deeper local-only coupling in scripts is human judgment left to review.

```
pkit release check-shareable <capability-name>
```

It **checks any component by name** and is **project-neutral** — no hardcoded
project-kit specifics — so an adopter runs it on their own capability before
sharing it across their repos. The backbone tier is not a shareable component
and is refused; an unknown name is a clear usage error.

## Related

- [COR-041](../decisions/core/COR-041-external-source-distribution.md) —
  externally-sourced distribution; the author owns the compatibility claim the
  component-release broaden keeps current and the shareability check verifies.
- [PRJ-002](../decisions/project/PRJ-002-version-bump-policy.md) — the policy.
- PRJ-004 — annotated tags matching `.pkit/VERSION` (`pkit version tag`).
- [COR-010](../decisions/core/COR-010-resource-lifecycle.md) — semver +
  `requires_backbone` compatibility model the broaden dogfoods.
- `.pkit/cli/README.md` — the `release` command surface entry.
