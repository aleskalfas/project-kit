---
id: COR-017
title: Capability pattern — opt-in installable disciplines
status: accepted
date: 2026-05-18
author: Ales Kalfas <kalfas.ales@gmail.com>
---

> **Partially superseded by [COR-059](COR-059-version-transition.md).** Overturned: that sync upgrades installed capabilities, its refusal of an upgrade that would bring a new collision, and, in the "Sync extension" implication, the refresh to a newer version and the refusal. A version transition moves every installed capability the methodology ships with its release. It resolves a new collision inside it with the install-time flow, or refuses before it writes. Sync keeps each capability at the version the project records. Among what stands: install and its collision flow, the warning for a capability the methodology no longer ships, the skipped-artifact records, the single-capability upgrade command, and uninstall. COR-059's "What this overturns, and what stands" lists each passage.

## Context

Pkit today ships three packaging primitives:

- **Areas** (COR-011) — top-level slices of `.pkit/` (`decisions`, `agents`, `skills`, `scratchpad`, `workflow`, etc.). Areas are mandatory: every adopter has every area.
- **Bundles** (COR-005) — alternative implementations within a single bundle-based area (e.g., `github-issues` as one of several possible workflow bundles). Adopters pick at most one bundle per bundle-based area.
- **Adapters** (COR-005, COR-013) — translation layers to external systems. Today scoped to harnesses (`adapters/claude-code/`); adopters install one or more.

What's missing is a packaging primitive for **discipline-level opt-in**. Many methodology concepts — evidence-management citation discipline, product-management coordinator agents, observability conventions, audit-logging patterns — apply to *some* projects but not all. Without an opt-in primitive, the methodology either forces every adopter to inherit a discipline they don't need (wrong by COR-014's universal-applicability principle), or scatters discipline-specific content across adopters' project namespaces (loses reusability, leaks methodology work into adopter-owned files).

This gap was first articulated in a `example-adopter` scratchpad note proposing evidence-management as an opt-in discipline. The same shape recurs in pkit-itself: the `product-manager` and `orchestrator` agents shipped under COR-013 as universal core agents are not actually universal — they imply a particular product-management workflow many adopters lack. The `storyboard-author` skill from COR-016 is similar — useful only for projects building scripted-scenario agents. Three concrete cases is enough to extract the pattern.

This record introduces the **capability** as the missing packaging primitive.

## Decision

A **capability** is a self-contained installable unit of methodology — decisions, skills, agents, scripts, schemas — that adopters opt into per project. Capabilities slot alongside areas, bundles, and adapters as the kit's fourth packaging primitive.

### Structural shape

Each capability lives at `.pkit/capabilities/<name>/` as a self-contained subtree:

```
.pkit/capabilities/
├── <capability-name>/
│   ├── package.yaml                # manifest
│   ├── README.md                   # entry-point doc
│   ├── decisions/                  # capability-scoped decisions
│   │   └── DEC-NNN-<slug>.md
│   ├── skills/                     # skills the adopter invokes
│   │   └── <skill-slug>.md
│   ├── agents/                     # agents (optional)
│   │   └── <agent-slug>.md
│   ├── scripts/                    # runtime tools
│   │   └── <script>.py
│   └── schemas/                    # data-shape declarations
│       └── <schema>.json
```

The capability owns its subtree. Decisions, skills, agents are self-contained — no projection into the kit's main `.pkit/decisions/`, `.pkit/agents/`, `.pkit/skills/` directories. The kit's tooling (deploy primitives, validator, sync) extends to walk capability subtrees in addition to the existing area paths.

### Manifest schema

Each capability ships a `package.yaml` modeled on the kit's existing bundle/adapter manifests:

```yaml
schema_version: 1
component:
  kind: capability
  name: evidence
  version: 0.1.0
description: One-line summary surfaced in `pkit capabilities list`.
requires_backbone: ">=1.19.0,<2.0.0"
```

Required fields: `schema_version`, `component.kind`, `component.name`, `component.version`, `description`, `requires_backbone`. The `component.name` matches the directory name (`.pkit/capabilities/<name>/`). `component.version` is semver, independent of the kit's backbone version. `requires_backbone` mirrors the bundle/adapter convention.

Capability content is not enumerated in the manifest — the directory layout convention defines what files exist (mirrors how bundles and adapters work). Adding a new skill to a capability does not require manifest churn.

**A declared project rule set.** A capability may ship a method rule set: rules of its own, which bind in a project only through a rule set of the project's (COR-051 points 6 and 7). Such a capability may declare one project rule set in its manifest, for its install to create (below). The declaration gives the set's name and scope, and names the capability's own method rule set that the set inherits. The field's layout is the package-metadata reference's.

**The categories its agents write** (refinement per [COR-073](COR-073-capability-grant-defaults.md))**.** A capability's name holds no dot. A capability declares in its manifest each overlay category it introduces for its agents' writes (COR-013 point 5). Each is under the capability's name and a dot, with its one owning agent and an optional query that answers its default.

**An agent point and its agent category** (refinement per [COR-079](COR-079-agent-grant-from-point.md))**.** A capability's manifest may also give an agent point's declaration and its agent category (COR-079 points 1 and 2).

### Naming convention for capability artifacts

Filenames inside a capability follow the kit's existing per-type conventions:

- **Decisions** use `DEC-NNN-<slug>.md` filenames. The capability's directory is the namespace; no per-capability prefix is encoded in the filename (the path provides it).
- **Skills, agents, scripts, schemas** use slug-only filenames (`add-evidence.md`, `validate.py`), mirroring how core skills and agents are named in the kit today.

The asymmetry between numbered decisions and slug-only skills mirrors the kit's existing convention (CORs are numbered; core skills are not).

### Citation convention

Body prose cites capability decisions with a namespaced token:

```
Per [<capability-name>:<filename-stem>], every factual claim cites a record.
```

For example: `[evidence:DEC-001-citation-discipline]`. The capability name disambiguates from other capabilities and from the kit's core / project decisions; the filename-stem identifies the specific record.

Adopter content (PRJ records, project-side skill bodies, prose anywhere in the adopter's tree) can cite capability decisions using this form. The reference graph spans CORs, PRJs, and installed capability decisions.

### Lifecycle: install, sync, uninstall

Capabilities have an explicit install / sync / uninstall lifecycle, in contrast to areas (which are mandatory and have no install).

> **Refined by [COR-031](COR-031-capability-origin.md).** The lifecycle below assumes a capability is copied from kit source on install (origin `kit-shipped`). A capability *authored in the adopter's own repo* (origin `incubated-in-repo`) is registered in place — no copy — and excluded from source-reconciliation by sync/upgrade, since there is no kit source to reconcile against. See COR-031 for the origin axis.

**Install** (`pkit capabilities install <name>`) copies the capability subtree from kit source into the adopter's `.pkit/capabilities/<name>/`, registers it in `.pkit/manifest.yaml`'s `components` list, and re-runs deploy primitives so the harness picks up the capability's skills and agents. Three pre-flight checks must pass before any files are touched: the capability exists in kit source; the kit version satisfies the capability's `requires_backbone`; no naming collisions exist with already-installed content. On collision, the install flow is interactive — for each colliding artifact the adopter chooses to override (replace; the prior content recovers via git), skip (the colliding artifact is omitted; the rest of the capability installs partially with the decision recorded in the manifest), or inspect (show a unified diff inline, then re-prompt with the same three choices). An override removes only the project's own artefact. Against another capability's agent it records the capability being installed as the project's choice for that agent's name ("Collision prevention" below), and against core's artefact or another capability's skill it removes nothing, since neither is the project's to remove.

**The declared project rule set.** Install also creates the project rule set the capability declares, once for each install. Running install is the consent.
- **Where none inherits.** It creates the set only where no rule set of the project's own inherits the capability's method set, directly or not.
- **At the method set's major.** The created set pins the method set's major when the set is created (COR-051 point 7).
- **Never over the project's content.** Install never writes over a file (COR-001), nor takes a name another rule set declares (COR-051 point 3). Where it cannot create the set, it creates none, and says why.
- **The project's from then on.** The file is project-owned (COR-001's extension), as any set the project wrote. While the capability stays installed, nothing creates it again. The project may edit or remove it.
- **Earlier installs.** A migration of the capability may create the set, on the same conditions, for a project that installed the capability before it declared one. Choosing the upgrade's target is the consent (COR-059 point 4).
- **No seed path.** Install writes the set by the seed operation (COR-004), but the set is no declared seed path. So no transition creates it where it is missing (COR-059 point 8).

**The defaults of its agents' categories** (refinement per [COR-073](COR-073-capability-grant-defaults.md))**.** Before it deploys, install writes into the agents overlay the answer of each default the capability declares, where the category is undefined. Running install is the consent, except over a path that already holds content, where install asks. COR-073 says what every such write keeps.

**Its agent categories** (refinement per [COR-079](COR-079-agent-grant-from-point.md))**.** Install writes each agent category the capability declares where the project has no value for it, as COR-079 point 8 says.

**Sync** (`pkit sync`) auto-upgrades installed capabilities along with the rest of kit content. When the kit no longer ships a capability the adopter has installed, sync warns but does not auto-uninstall (adopter must explicitly remove). When sync would introduce a new collision (e.g., the upgraded capability now ships a skill that matches one the adopter authored project-side after install), sync refuses to upgrade that specific capability and instructs the adopter to run `pkit capabilities upgrade X --interactive` to resolve.

**Uninstall** (`pkit capabilities uninstall <name>`) refuses by default if references to the capability's content (citations of `[<name>:...]`, path references to the capability's scripts/schemas) exist in the adopter's tree. A project rule set that inherits one of the capability's method sets is such a reference. This includes the set that install created. The adopter cleans references first, then re-runs uninstall. A `--force` flag overrides the safety check for adopters who explicitly accept dangling references (typical use cases: scripted migrations, replacing one capability with another).

### Collision prevention

Naming collisions between capabilities are prevented by **install-time validation**, not by reserving global namespaces in advance. Capability authors are advised to give their artifacts (skills, agents) names distinctive enough to avoid common conflicts; if two capabilities ship artifacts with colliding names, the second installation surfaces the collision via the install flow, and the adopter resolves explicitly.

Where installed capabilities ship agents of one name, which definition is the agent follows [COR-013](COR-013-agent-architecture.md) point 8, and these rules place the capabilities' definitions:

- **A capability's definition counts while the capability is installed and the project has not skipped that definition.** A capability is installed while the component registry records it ([COR-010](COR-010-resource-lifecycle.md)), whatever its folder holds on disk. A capability whose per-component manifest is absent records no skip.
- **The project's choice between two capabilities is recorded once for each name.** The backbone manifest holds, beside its component registry, the capability the project chose for an agent's name, and that capability's definition wins. A choice counts only while it names an installed capability whose definition of the name counts; otherwise it decides nothing, and the reference validator reports it. An override of another capability's agent, chosen when installing or upgrading a capability, records the capability being installed or upgraded, in place of any earlier choice for that name. The project may record a choice at any other time too. Uninstalling a capability drops each choice that names it, in the same write that removes it from the registry, so the name goes to the definition that then wins.
- **Without a choice that counts, the first capability by name wins,** comparing names by their characters' code points, so every machine takes the same one. The reference validator reports each collision no choice settles, naming both capabilities.
- **An uninstall removes no agent another place ships.** Once a capability is uninstalled, the agent of each name it shipped is the definition that now wins, if any.

Decision citations use the capability's directory name as the namespace token (`[evidence:DEC-001]`), so decision collisions across capabilities are structurally impossible — each capability's directory is unique.

### Relationship to existing primitives

| Primitive | Mandatory? | Lives at | Choice per project |
|---|---|---|---|
| Area | Yes | `.pkit/<area>/` | None — all areas exist |
| Bundle | The area is mandatory; bundle choice is optional | `.pkit/<area>/bundles/<name>/` | One per bundle-based area |
| Adapter | Optional | `.pkit/adapters/<name>/` | One or more per harness |
| Capability | Optional | `.pkit/capabilities/<name>/` | Zero or more per discipline |

Capabilities collaborate with other primitives via the kit's existing hook + reference-graph machinery: a capability's agent can declare `needs:` for hooks provided by installed bundles; a capability's skills deploy to harness-specific locations via installed adapters; a capability's decisions cite COR / PRJ records and vice versa.

## Rationale

**Why a new top-level concept rather than a fourth area variant.** Areas under COR-011 are mandatory and have three internal-layout variants (universal, specialized, bundle-based). Capabilities are *not* mandatory and have a different lifecycle (install / sync / uninstall) that areas don't have. Forcing capabilities into the area taxonomy would require either making some areas optional (breaks COR-011's "every area ships" rule) or inventing an `optional` variant that behaves nothing like the other three. A new sibling concept keeps the taxonomy honest: areas are the kit's mandatory backbone; capabilities are the kit's opt-in disciplines.

**Why self-contained subtrees rather than projection into existing areas.** An alternative considered: capabilities install their content *into* existing area folders (e.g., evidence's decisions land at `.pkit/decisions/core/` alongside CORs), with a manifest tracking ownership. Rejected because the projection model has compounding costs as capabilities multiply: file ownership becomes metadata rather than structural (have to consult the manifest to know which capability owns a record); core directories become variable namespaces (different content across different adopters); uninstall requires walking a manifest to find scattered files. The self-contained subtree makes ownership structural — the path tells you the owner. Uninstall is `rm -rf`. The trade-off is tooling extension (validator, deploy primitives must walk capability subtrees), which is finite one-time work.

**Why install-time collision detection rather than reserved namespaces.** The original proposal sketched per-capability prefixes (`EVR-NNN` for evidence-management's decisions). Rejected because 3-letter prefixes don't scale beyond a few capabilities and require a coordination registry. Using the capability's full directory name as the citation namespace (`[evidence:DEC-001]`) gives unlimited namespace depth, makes citations self-describing in body prose, and matches what authors already have to do (pick a directory name). Naming collisions for skills / agents (which don't have a global identifier) are caught at install time by the interactive flow, not by a registry.

**Why DEC-NNN-slug filenames for capability decisions, asymmetric with slug-only skills.** Decisions have natural ordering (chronological authoring) and benefit from being numbered for terse citations. Skills and agents are referenced by their `name` frontmatter (in deploy / harness loading), so prefixing their filenames adds ceremony without payoff. The asymmetry mirrors what the kit already does — CORs are `COR-NNN-slug.md`; core skills are `agent-author.md`.

**Why citations carry the full filename-stem rather than just the number.** A citation of `[evidence:DEC-001]` (number only) is terse but opaque — a reader has to look up the slug to know what the rule is. The full form `[evidence:DEC-001-citation-discipline]` is self-describing in prose. Adopters reading capability-heavy documents benefit from the longer form; the cost is verbosity, which is acceptable in body prose where readability matters most.

**Why interactive collision resolution rather than refusal.** Capability install could simply refuse on any collision (adopter must rename project content before retrying). Rejected because adopters legitimately have project-side content with names that overlap a capability's content, and the right resolution is per-collision: sometimes the adopter wants the capability's version, sometimes their own. Per-artifact interactive choice gives that agency. The skipped-artifact records persist in the manifest so sync respects them without re-prompting on each subsequent sync.

**Why an override between capabilities is recorded, once for each name, beside the registry.** Another capability's copy is that capability's content, which its next refresh writes back, so an override cannot remove it. One record for each name cannot disagree with another, needs one write, and is the project's own state, so it holds whichever capabilities ship the name and whether or not either keeps a manifest of its own. Dropping the choices that name an uninstalled capability gives back the agent it displaced.

**Why the first by name, rather than refusing as two hook providers are refused.** A hook collision is refused at validation, before anything runs. An agent collision that no record settles is met at deploy, in a project whose agent was working, often one whose override was never recorded. A fixed order keeps the agent, every machine agrees on it, and the project settles the collision by recording a choice, which the validator's report asks for, without uninstalling or forking either capability.

**Why the registry, not the folders on disk.** A folder on disk does not say a capability is installed: a capability authored in the project keeps its folder after it is uninstalled ([COR-031](COR-031-capability-origin.md), which adds such capabilities). The registry does.

**Why install may create one project rule set.** A method rule set takes no scope. So its rules bind only through a rule set of the project's own that inherits it (COR-051 point 7). Without one, a capability's shipped rules enforce nothing until the project learns to write such a set. Installing is the project's choice to take up the capability's discipline, so install creates the one set through which that discipline binds. The project keeps the choice not to inherit the method set: the file is its own to edit or remove.
- **Only one set,** since one set of the project's own is all a method set's rules need to bind.
- **Only where none inherits,** so a project that already chose where the method set binds keeps its choice. A second route to the method set could also pin it at another major on an artefact both reach, which validation fails (COR-051 point 7).
- **Once for each install,** so a set the project removed on purpose stays removed while the capability stays installed.

**What the set costs.** Validation may then fail where it passed, since the method set's accepted rules bind on artefacts written before they did. Validation reports them, as for any rule set. Three more costs remain:
- **Uninstall refuses while the set stands,** since the set cites the capability. Uninstall never writes a project rule set (COR-051 point 6), so the project removes the set, or forces the uninstall.
- **The migration for earlier installs creates a set a project may have chosen not to have.** The upgrade's target is the consent to it (COR-059 point 4), and the release's notes say so. The project may remove the set again. A capability's migrations run from the version its manifest records (COR-059 point 6), so once the upgrade completes, the migration does not run again.
- **An externally-sourced capability** (COR-041) runs none of its migrations until a record places them (COR-059 point 3). Until then the migration never reaches it.

**Why uninstall refuses with references rather than auto-cleaning.** Cleaning references is adopter content work — the kit's general disposition is "never edit adopter prose." Refusing forces the adopter to do the cleanup themselves, which preserves their authorship. A `--force` escape hatch handles legitimate cases (migrations, replacing one capability with another) without making the destructive path the default.

### Alternatives considered

- **Capability as a fourth area variant in COR-011 (`optional` / `installable`).** Rejected — areas are mandatory by definition; making some optional inverts the principle. Capabilities are a sibling concept, not an area variant.

- **Capability as projection into existing areas (manifest declares which files belong to it).** Rejected — file ownership becomes metadata, namespace pollution in core directories grows linearly with capability count, uninstall complexity compounds. Self-contained subtrees are cheaper to reason about at scale.

- **Per-capability 3-letter prefix (EVR-NNN, PMG-NNN) for citations.** Rejected — doesn't scale beyond a handful of capabilities, requires a coordination registry. Directory-name namespace (`[evidence:...]`) is unlimited and self-describing.

- **Refuse install entirely on any collision rather than offering interactive resolution.** Rejected — too heavy-handed. Per-artifact choice respects adopter agency without forcing pre-install cleanup.

- **Auto-uninstall capabilities removed from kit source.** Rejected — silently removing files the adopter chose to install is a surprise. Sync warns; explicit uninstall removes.

- **Strip references automatically on uninstall.** Rejected — editing adopter prose violates the kit's "never touch adopter content" disposition. Adopter cleans references at their own pace.

- **The declared project rule set as a seed path, created wherever it is missing.** Rejected. A transition of the backbone creates every missing seed path (COR-059 point 8). So a set the project removed on purpose would come back with the next upgrade.

- **No project rule set from install, so the project writes its own.** Rejected. The capability's shipped rules would enforce nothing until the project learned to write a set.

- **A command of the capability that writes the set when the project asks.** Rejected. Install is the moment the project chooses the discipline, and a separate step is one the project must first learn of.

- **Install asking whether to create the set.** Rejected. Installing is already the choice, and a run with nobody to answer would take it silently where a person is asked (COR-059 point 4).

- **A step of the version transition that creates the set for earlier installs.** Rejected. A transition step cannot tell an install that predates the declaration from one whose set the project removed, so it would bring a removed set back, as a seed path would. A capability's migrations run only above the version its manifest records, so a migration tells the two apart. The step would also add a write to every transition (COR-059 point 3), though only a capability's earlier installs need it.

- **Defer the concept entirely until a second example forces it.** Rejected this time — three concrete grounded cases exist already (evidence-management designed in example-adopter; product-manager + orchestrator agents shipped as core but mis-classified; storyboard-authoring skill similarly mis-classified). COR-007's recurrence threshold is met.

## Implications

### New kit content

- **`.pkit/capabilities/`** — new top-level directory. Empty by default in adopter trees; populates as capabilities are installed.
- **New CLI commands**: a noun-first `pkit capabilities` group — `pkit capabilities install <name>`, `pkit capabilities uninstall <name> [--force]`, `pkit capabilities upgrade <name> [--interactive]`, `pkit capabilities list`. All support `--dry-run`. (The grouping is harmonized with the other resource-domain groups; per COR-004 the exact spelling is a sub-principle spec choice.)
- **`pkit refs validate`** extension — walks `.pkit/capabilities/*/decisions/`, `.../skills/`, `.../agents/`; new citation regex for `[<capability>:<filename-stem>]`.
- **Deploy primitives extension** — `deploy-skills.sh` and `deploy-agents.sh` walk capability subtrees in addition to area-core and area-project.
- **Sync extension** — refreshes installed capabilities; surfaces no-longer-shipped capabilities; refuses upgrade on new collisions.
- **The declared project rule set** — the manifest field, install's creation of the set, and a migration that creates it for earlier installs.

### Refinements to existing records

- **COR-011 (areas first-class)** gains a refinement noting capabilities exist as a sibling top-level concept; the area variant taxonomy is unchanged.
- **COR-010 (resource lifecycle)** may gain a refinement noting capabilities slot into the existing install / upgrade / uninstall framework as another component class.
- **COR-001 (content mechanisms)** names a capability's install among the writers of project-owned paths, for the project rule set the capability declares. **COR-051 (rule sets)** names it, and the capability's migration for an earlier install, among the writers of a project rule set (point 6).
- **COR-005 (bundle pattern)** is unchanged. The adapter-generalization-beyond-harnesses idea (sketched in the original handoff note) is deferred until a concrete capability surfaces that needs swappable backends.

### Variants within a capability

A capability that needs swappable implementations (e.g., a `project-management` capability with scrum-software vs kanban-flow variants) can use COR-005's bundle pattern internally — `.pkit/capabilities/<name>/bundles/<variant>/`. The exact convention for nested namespaces, citation forms, and install-time bundle selection is deferred until the first variant-needing capability surfaces. Separate top-level capabilities for each variant is an equally valid alternative; the choice depends on how much content the variants share.

### Retroactive reclassification

Two existing kit-shipped artifacts are candidates for reclassification as capabilities:

- ~~`product-manager` and `orchestrator` agents (shipped in COR-013 as universal core)~~ **Fulfilled 2026-05-27.** The placement rule was generalised in [COR-026](COR-026-agent-placement-by-discipline.md); the agents were retired from core and their role absorbed by the project-management capability's renamed `project-manager` agent per [project-management:DEC-029-project-manager-agent-shape]. Backbone migration `1.31.0/001-retire-pm-core-agents.sh` handles the adopter-state cleanup.
- `storyboard-author` skill plus the `pkit new storyboard` command (shipped in COR-016) — useful only for projects building scripted-scenario agents. A `scripted-scenario-authoring` capability would be the right home. **Still open** — COR-026's rule covers agents, not skills; the skill case requires its own disposition record per COR-006's discriminator.

Reclassification is a follow-on activity, not part of this record's initial implementation. Each move is a structural change (touches the agent / skill location) worth its own PR.

### Authoring tooling

A future `pkit new capability <name>` command, paired (per COR-005) with a `capability-author` skill, scaffolds a new capability with the canonical layout. Not part of this record's initial implementation; tracked as a follow-on once the first hand-stamped capabilities have shipped and the canonical layout has stabilised.

### Migration

Introducing capabilities needs no migration for existing adopters. Capabilities are a new opt-in concept; existing kit-shipped content (CORs, area skills / agents) is unaffected unless and until reclassification work moves specific artifacts. When reclassification happens, each affected artifact gets a migration script per COR-010's framework.
