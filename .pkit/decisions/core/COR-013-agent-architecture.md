---
id: COR-013
title: Agent architecture
status: accepted
date: 2026-05-14
author: Ales Kalfas <kalfas.ales@gmail.com>
---

## Context

COR-006 establishes *agents* as one of five content shapes — the *who*, a persistent role with boundaries. The shape is named but its internal structure has not been settled. Adopters that already operate agent layers (the methodology framework's near-term validation targets) prove the value of the shape and surface a working pattern: a path-ownership matrix, coordinator and specialist roles, declared tool access, declared reading lists.

What remains to settle, and what this record fixes, is the *structural* layer that lets the methodology ship an agent backbone every adopter inherits — and lets adopters specialise on top of it — without either side hand-coding agent infrastructure each time. Five concerns interlock:

- How agents declare their references (paths, records, operations) so that the references survive area refactors, slug refinements, and adopter-specific paths.
- How agents *execute* operations whose implementations live in different sources (core, bundles, adapters, project).
- How agents reach adopter-specific paths that the methodology cannot enumerate.
- How the core / project split (per COR-001's content mechanisms) applies to agents specifically.
- How the agent matrix (the cross-cutting view of who owns what and who handles what task domain) is stored and kept consistent.

Each concern admits multiple viable shapes. Settling them piecemeal would force forward references between records; this record fixes them as one interlocking architecture.

## Decision

The methodology's agent layer is structured by eight interlocking rules. The agents area is materialised as a first-class area per COR-011; agents declare references and operations in a unified frontmatter shape; an agent declares its tool access as tools granted, tools withheld, or neither; at most one of the definitions of a name is the agent of that name; a reference graph spans agents and skills with bidirectional consistency; a hook pattern decouples agents from concrete implementations; an overlay mechanism lets adopter-specific paths populate core-shipped agent templates at deploy time; and a small set of universal agents ships in core under the universal-applicability test.

### 1. The agents area

Agents live in a first-class area at `.pkit/agents/`, in the universal variant of COR-003 (`core/` for core-shipped content, `project/` for adopter additions). The area's README is the spec. Each agent is a self-contained directory carrying a single canonical file describing the role, or that file alone where the agent has no other files (refinement per [COR-015](COR-015-artifact-file-layout.md)); the file's frontmatter holds machine-readable metadata, and the body is the role description and instructions.

Agent file content is harness-neutral per COR-006, save the tool names of an agent's tool access (point 7). Translation to a specific harness's expected deployment paths is the responsibility of that harness's adapter (per COR-005).

### 2. Unified frontmatter shape (agents and skills)

Agents and skills share a single frontmatter schema for the fields that participate in the reference graph. The shape:

```yaml
reads:
  paths:                        # filesystem paths (area docs, READMEs, project-root files)
  records:                      # decision-record IDs (resolved by ID, not slug)
  patterns:                     # adopter-overlay placeholders (see rule 5)
owns:                           # paths whose modification is the agent's responsibility (agents only)
needs:                          # hook names the artifact invokes (see rule 4)
answers:                        # hook names the artifact provides (skills only)
gates:                          # records whose accepted-status is load-bearing (skills only)
```

- `reads` lists the references the artifact consults at task time.
- `owns` lists paths whose modification is the agent's responsibility; every managed path has exactly one owning agent. A write made by one of the methodology's own mutating commands (COR-004), whichever part of the methodology ships it, is that command's and is not declared in `owns`: what it may write, and what it checks before writing, are fixed by the command, whichever agent runs it. An agent runs such a command on a path it does not own only where its body, or a skill its body hands the work to, names the command and the conditions for running it. A write the agent makes itself — with a file tool, or with any other program through a shell — is never such a command's write.
- `needs` and `answers` express the hook contract from rule 4.
- `gates` carries the acceptance-gate semantic from `.pkit/decisions/README.md` for skills; an entry there asserts the skill refuses to run unless the named records are `accepted`.

Fields that don't apply to a particular artifact are omitted. The body of the artifact is the role description (for agents) or the procedure (for skills); it cites the same references with a strict convention so the graph walker can extract them.

### 7. An agent's tool access

An agent's frontmatter declares its tool access in one of three forms. `tools` names the tools it is granted, and it has only those. `withheld` names the tools it is withheld, and it has every other tool the harness would give it. With neither, it has what the harness gives it: as a whole session's agent, the session's tools; as a helper, those the session gives a helper. A definition never names both, since the two would say the same thing twice and could disagree.

A definition names a form by holding its key, whatever the key holds, so one that holds both keys is refused. A grant with no entries gives no tools, and a withheld list with no entries withholds none. Each entry names one of the harness's tools, and may narrow it with one argument in parentheses after the name, written in the harness's own terms. A check that an agent holds or lacks a tool reads the tool each entry names, whatever its argument: a tool a grant names with an argument counts as held, and a tool a withheld list names with an argument counts as withheld. A check that an agent lacks a tool holds only where its grant leaves the tool out, since a withheld list gives every tool it does not name.

Where the harness runs an agent as a whole session's agent, the session's own agent has only the tools its access gives it, so a grant there narrows what the session's agent can use.

The tool names are the harness's own, and the adapter writes the tool access in its harness's form (point 1). A grant fails closed: a tool it does not name is not given. A withheld list fails open: a tool it does not name is given, a tool a later harness release adds among them. So an adapter refuses to deploy a definition that withholds tools where its harness cannot withhold them, or where it cannot translate the names, rather than deploy it with tools it should lack. Where an adapter refuses a definition for its tool access, it leaves in place no earlier copy of that agent it deployed, since that copy may give tools the definition no longer gives.

An entry of a grant whose tool starts an agent may name, as its argument, an agent category (COR-079 point 3); a withheld list names none. A category's entry holds only where the adapter declares the tool as one that starts an agent and its harness measured to narrow it by name, and is otherwise not written. An entry of names is access the harness cannot enforce where the adapter declares the tool and not its harness measured, and stands, with a warning, where the adapter does not declare the tool (COR-079 point 5). A check that an agent holds the tool reads a category's entry as the deploy wrote it: where it wrote none, the tool is not held through it (refinement per [COR-079](COR-079-agent-grant-from-point.md)).

### 8. Which definition of a name is the agent

Several places may each ship a definition of one name: the project's, core's, and others that later records add. At most one of them is the agent of that name, and every part that deploys, runs, checks or names an agent takes that one, so none runs one definition while another checks a different one.

- **The project's wins over every other place's, and core's yields to every other.** A project ships a name to have the last word on its agent, and core's is the default every other place may specialise. A record that adds a place states where it falls between them.
- **One place, one definition.** A place ships a definition of a name in one of two layouts, point 1's folder or its canonical file alone, as [COR-015](COR-015-artifact-file-layout.md) sets them, and a folder without that file ships none. A definition is its place and its name, whichever layout holds it, and an agent's name is the name of its canonical file. A definition whose front matter gives the agent another name is refused. A place that would win, and holds both layouts of one name, ships two texts under it, so its definition is refused, as below.
- **A refused winner is still the agent, and no other definition stands in.** Where an adapter refuses the definition that wins, that definition stays the agent of the name. No definition below it stands in, since the place above shipped the name to replace it, and the one below may give what the winner withholds.
- **What is deployed is the agent's.** An adapter leaves in place no copy it deployed from a definition that is not the agent, nor any copy of a name with no agent. Where it refuses the agent's current text, it removes the copy it deployed earlier from that definition if it refuses the text for its tool access (point 7). For another cause, it may keep that copy only where the copy gives nothing the current text does not give, reading each tool with its argument, an agent category's entry read as the deploy recorded it (refinement per [COR-079](COR-079-agent-grant-from-point.md)). Whatever the other cause, it keeps the copy only where, besides, the overlay gives, for each category the copy's opening statement gives a value (point 5), that very value when the deploy runs, and each such value passes every check the deploy makes of a value the overlay gives, and, for each agent category, only where the entry the copy records is what COR-079 point 4's check gives when the deploy runs (refinement per [COR-079](COR-079-agent-grant-from-point.md)). A copy whose stated values its adapter cannot tell is not kept (refinement per [COR-075](COR-075-agent-told-overlay.md)). A kept copy runs, so each part that checks the definition says where the copy that runs is not of the definition's current text, and each part that reports the state of the deployed copies to a person says where one is out of date with the overlay, as COR-075 point 7 has it.
- **An agent written straight into a harness's own folder** is no place's definition. The methodology neither deploys nor checks it, and an adapter never writes over it. Where it takes a name a place ships, the harness may run it in the agent's place, so the adapter's deploy says so.
- **Where a part cannot tell which definition is the agent,** because it cannot read what decides it, it changes nothing for the names it cannot tell, rather than take a definition that may not be the agent.

Each part that finds a name with no agent, or an agent whose current text it refuses, says why.

### 3. Reference graph and bidirectional consistency

Every reference an agent or skill carries is *declared in frontmatter* and *cited in the body*. The validator enforces both directions:

- **Forward**: every entry in `reads`, `owns`, `needs`, `answers` must appear in the body.
- **Backward**: every path / record-ID / hook name extracted from the body must be declared in frontmatter.
- **Closure**: every `needs:` entry has at least one matching `answers:` (skill) or `provides:` (per rule 4) in the installation.

The body's citation convention makes extraction unambiguous:

- Paths inside backticks: `` `.pkit/decisions/README.md` ``.
- Markdown link targets: `[text](.pkit/foo.md)`.
- Record IDs as literal tokens: `COR-005`, `PRJ-002` (matching `^(COR|PRJ)-\d+\b`).
- Anything inside fenced code blocks, HTML comments, or strikethrough does not count.

The CLI exposes graph operations through a `pkit refs` family: show outgoing references for an artifact, reverse lookup of who references a target, forward validation, bulk rename of frontmatter values across artifacts, detection of references to superseded or deleted targets, ID-to-path resolution. Validation runs at install / sync / on demand / in CI.

### 4. The hook pattern (agents executing in other areas)

Agents execute operations through *hooks* — named entry points that decouple the consumer (the agent) from the provider (a skill, command, or script). Agents declare `needs: [hook-name]`; providers declare `answers: [hook-name]` (skill frontmatter) or `provides: {hook-name: implementation}` (bundle / adapter `package.yaml`).

#### Provider value syntax

The implementation string in a `provides:` entry is parsed by prefix:

- `/<skill-name>` invokes the named skill through the harness's skill mechanism.
- Anything else is executed as a shell command.

#### Hook signature

A hook invocation takes positional string arguments and produces text on standard output. The implementation's exit code signals success (0) or failure. The per-hook contract — what arguments it expects, what its output looks like — is documented in the body / README of its provider; no typing system is imposed.

#### Hook naming

Two segments — `<topic>.<operation>` — for *contract* hooks that multiple providers in the same topic are expected to implement (bundle-agnostic). Three segments — `<topic>.<provider>.<operation>` — for *provider-specific* extensions that only one provider implements (the dependency is visible in the name). Lowercase kebab-case segments; dot separators. Regex: `^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){1,2}$`.

Adopter-defined hooks use the reserved `project.*` topic.

#### Provider precedence

```
project > bundle > adapter > core
```

Same-tier collisions (two installed bundles providing the same contract hook) refuse rather than silently picking; the adopter must disambiguate by uninstalling one or adding a project-side override.

#### Unsatisfied needs

All `needs:` are required by default. Validation fires at install / sync / CI; runtime is the safety net. Optional-hook semantics are deferred to a future refinement once concrete cases for graceful degradation surface (per COR-007).

### 5. Adopter overlay for paths outside `.pkit/` and, through an agent category, which agents an agent may start

Agent references to adopter-specific paths (source code, project docs, project-root files), and, through an agent category, which agents an agent may start, are expressed as *placeholder tokens* in agent templates, resolved at deploy time against a single overlay file shipped by the adopter (refinement per [COR-079](COR-079-agent-grant-from-point.md)).

#### Template form

Agent templates contain `<category-name>` placeholders wherever a reference would otherwise be a hardcoded adopter path:

```yaml
owns:
  - <code-paths>
reads:
  paths:
    - <project-root-docs>
```

#### Overlay form

A single file at `.pkit/agents/project/overlay.yaml` defines categories. Top-level keys are *default* categories applying to every agent unless overridden; a reserved `overrides:` key holds per-agent specialisations.

```yaml
code-paths: [src/...]
project-root-docs: [README.md, CLAUDE.md]
overrides:
  <agent-name>:
    code-paths: [tests/...]
```

#### Resolution

A deploy primitive — `deploy-agents.sh` for the Claude-Code adapter, with sibling primitives for future adapters — substitutes placeholders with the overlay's resolved values and writes the resulting agent file to the harness's expected location. The resolved file is what every downstream tool reads (the harness, the validator, the matrix renderer), and its front matter carries the resolved values for the tools that read it; the bidirectional consistency check operates on resolved paths, not placeholders.

A harness may give a running agent only the file's instructions, not its front matter. So the deploy primitive also opens the instructions with a statement of the value the overlay gives each category the definition names by a placeholder in its reference fields, or that the overlay names nothing for it, made from the definition and the overlay alone. The running agent learns its values from that statement (refinement per [COR-075](COR-075-agent-told-overlay.md)).

A placeholder of an agent category may also stand as the whole argument of a grant's entry whose tool starts an agent; the deploy resolves it from the overlay alone and writes it only where COR-079 point 4's check holds, writing no entry otherwise (refinement per [COR-079](COR-079-agent-grant-from-point.md)).

Per-agent overrides *replace* the default value for that category (no merge); copying base entries into the override is the explicit way to extend rather than replace. Merge semantics are deferred per COR-007.

Every part reads one text for each value (refinement per [COR-075](COR-075-agent-told-overlay.md)):

- **One reader.** Core ships one reader of overlay values, and every part that reads what the overlay gives a category reads it through that reader, as the text the overlay writes, whatever YAML would read the entry as. A part that compares such a value as a path normalises it only by the one rule core ships for comparing a repository path.
- **An entry with no value names nothing.** In an agent's override, a key so written replaces the top-level value all the same, so that agent's category names nothing.
- **No entry is refused for its form.**
- **An overlay that does not read tells nothing.** Where a part cannot read the overlay, because its text cannot be read or lacks the form this point gives an overlay, a mapping of keys at its top level and under `overrides:` a mapping from each agent to a mapping of that agent's keys, it cannot tell what the overlay gives, and says so. The deploy then writes, keeps and removes no copy it needed the overlay to resolve.

#### Documentation locations are chosen from the project's documentation roots (refinement per COR-049)

When a command fills a missing documentation category in the overlay, it computes the conventional location from the project's internal documentation root ([COR-049](COR-049-documentation-roots.md)) and records it explicitly. Deploy-time resolution is unchanged: placeholders resolve only from values the overlay explicitly contains.

#### A capability's default for a category its agent writes (refinement per COR-073)

A capability can name where the agents it ships write, so they deploy from its install on ([COR-073](COR-073-capability-grant-defaults.md)):

- **Declared under its name.** A capability declares each category it introduces for its agents' writes, under its name and a dot. It may name a default for each, which a query of its own answers. A dotted category name is a capability's alone.
- **Written into the overlay.** The capability's install and the commands that fill missing categories write the default. Deploy-time resolution is unchanged: placeholders resolve only from values the overlay explicitly contains.
- **Moved only as written.** A written value moves with the default only while it stays exactly as written.
- **Consent.** A person's run is the consent, except over a path that already holds content.
- **Nothing sync overwrites.** The deploy's check against content the next sync overwrites binds every category a capability's agent owns, beside core's categories that carry writes.

### 6. Backbone — what ships in core vs project

The core / project split for agents follows the universal-applicability principle (the same test that distinguishes COR records from PRJ records in `.pkit/decisions/README.md`; see the project's tracking work for lifting this test into a cross-artifact principle).

#### Core ships (the infrastructure floor)

- The agents area itself, with its README spec.
- The deploy primitive per harness adapter.
- The authoring command `pkit new agent <name>` paired with the `agent-author` skill (per COR-005).
- The `pkit hooks` and extended `pkit refs` CLI families for matrix, validation, and graph queries.

#### Core ships (the universal agents)

A small set of agents that pass the universal-applicability test ships in `core/`. Specific roles are inventory and belong in the area README, not this record; but the test is uniform: an agent ships in core iff its role makes sense in any adopting project.

#### Adopter authors (the project layer)

Agents tied to the adopter's domain — implementers, domain reviewers, customised coordinators — live in `.pkit/agents/project/`. Core ships the scaffold (`pkit new agent`); adopters fill it in with concrete paths and per-project judgement.

## Rationale

**Why a first-class area for agents.** Agents satisfy COR-011's criteria for an area: a named slice of the namespace with its own contract, README, and content layout. Without the area, agents would have to share storage with skills or docs, conflating the artifact shapes COR-006 explicitly distinguishes.

**Why the unified frontmatter shape spans agents and skills.** Both kinds participate in the reference graph; both make declarations about what they reference and what they answer. Splitting the schema across two shapes would force the graph walker to handle two normalisations and create asymmetric authoring ergonomics for what is structurally the same data. The fields that only apply to one kind (`owns` for agents; `answers` and `gates` for skills) are omitted from the other.

**Why references in frontmatter, not prose.** Bulk rename across hardcoded text references is sed-and-pray; bulk rename across structured frontmatter is YAML-aware and zero false positives. The frontmatter is queryable for reverse lookup and impact analysis. The body's job is the role / procedure description; the frontmatter's is the machine-readable declaration. The bidirectional consistency check keeps them in sync — neither can drift from the other.

**Why command-routed writes stay out of `owns`.** A mutating command writes what it names, after its own checks, whichever agent runs it, and several agents may run it on the same file. `owns` answers a different question — which agent answers for a path — and only that question can have exactly one answer. Naming the command and its conditions in the body, or in the skill the body hands the work to, keeps what an agent may write visible where its role is read, without claiming an ownership no check could hold.

**Why the body's citation convention is strict.** A loose convention forces the validator to parse arbitrary prose, with high false-positive risk for things that look like paths but aren't (sentences containing dot-separated tokens, version strings, etc.). Backticks-for-paths plus `(COR|PRJ)-\d+` for record IDs are unambiguous, parser-friendly, and authoring-natural — authors already write paths in backticks for rendering.

**Why hooks instead of bundle-embedded agents or universal-contract agents.** Bundle-embedded agents (one agent file per bundle) fragment the role layer; universal-contract agents (agents that call `<workflow>.promote` directly with no contract resolution) require a heavyweight contract definition upfront. Hooks split the difference: agents are universal (one file per role), bundles provide implementations through declarative bindings, contract definition emerges incrementally as bundles converge on shared hook names. Per COR-007, the formal contract document arrives when concrete recurrence justifies it; before then, hook names are the contract.

**Why string args and stdout output rather than typed JSON.** Agents reading text natively (the role's whole purpose) are more robust against stdout text than against potentially-malformed structured I/O. Per-hook typed signatures are an option for the future on a case-by-case basis; imposing JSON on every hook would force every shell-callable implementation through a marshalling layer that doesn't pay for itself when the consumer is an LLM agent.

**Why two- and three-segment hook names.** Two segments express *contract* hooks that multiple providers in a topic implement (the bundle-agnostic case); three segments make provider-specific extensions visible in the name itself, so an agent invoking a three-segment hook is *knowingly* bundle-locked. Forcing one form would either lose the abstraction (everything three-segment) or hide bundle dependencies (everything two-segment).

**Why `project > bundle > adapter > core` precedence.** This is the same precedence skills already follow when the deploy step picks `.pkit/skills/project/<name>` over `.pkit/skills/core/<name>`. Generalising the rule to hooks keeps the mental model consistent. Same-tier collisions refuse rather than picking silently because silent picking is the worse failure mode — an agent calling the wrong provider produces wrong outcomes without warning.

**Why one definition is the agent everywhere (point 8).** A check of an agent, such as of its tools, holds only for the definition it reads. Where the part that runs an agent takes another, the check passes while the agent that runs breaks it. A refused winner has no stand-in for the same reason: the definition below may give what the winner was written to withhold, and running it would pass for the agent the project chose. An earlier copy of the agent's own definition may keep running where its current text is refused for a cause other than its tool access, such as a gap in the project's configuration, so the agent stays available, but only where the copy gives no tool the current text took away, since such a copy is the stand-in point 7 refuses. The checks then say the copy that runs is not the current text, rather than pass on a text that does not run. A part that cannot read what decides the agent changes nothing, since a guess read as "no agent" would remove agents that work.

**Why required-by-default needs, with optional deferred.** Most agents really do require their declared hooks; making required the default forces honest declarations. Optional semantics add a flag and a runtime fallback path that pays for itself only when concrete graceful-degradation cases pile up — defer per COR-007.

**Why placeholders + deploy-time resolution rather than read-time substitution or no-overlay-at-all.** Read-time substitution forces every reader (the harness, validators, matrix renderer) to know about resolution and produces inconsistent views when readers differ in their handling. Deploy-time substitution produces a single resolved file that all readers see uniformly. A harness may hand a running agent only that file's instructions, so deploy-time resolution states the values there too. The values it states, from each category to what the overlay gives it, are made from the definition and the overlay alone, so they are the same whichever adapter delivers them. No-overlay would force the core layer to ship adopter-path-free templates and leave every core-shipped agent unable to reference adopter content — making them less useful than competitive alternatives.

**Why a single overlay file with per-agent overrides, not per-agent overlay files.** Adopter categories are mostly shared across agents (project-root docs appear in every agent's reading list, etc.). Per-agent overlay files would duplicate the shared categories N times and produce drift. A single file with `overrides:` for per-agent specialisation handles the common case (shared categories) cleanly while supporting the rare case (one agent needs different paths).

**Why whole-category replacement on override rather than merge.** Merge semantics need a rule (append? prepend? deduplicate?) and produce surprises when an adopter expects "replace" and gets "extend". Replacement is the simpler primitive; an adopter who genuinely wants to extend writes the extended list inline. Per COR-007, merge can land later if real cases for "override should add to default" recur.

**Why the methodology is opinionated about core agents.** The methodology already ships opinion in decisions, rules, and skills — the no-shared-files invariant, the acceptance gate, the artifact-role discriminator, the bundle pattern. The agent layer is no different. Shipping zero universal agents would deliver only infrastructure; shipping carefully-chosen universal ones — those that pass the universal-applicability test — delivers methodology value out of the box. The specific roster of universal agents is inventory belonging in the area README; the rule that core ships *some* is a principle belonging here.

**Why no abstract bundle contract upfront.** A contract that pre-specifies the full vocabulary of workflow operations risks over-fitting to the first bundle and under-fitting to the second. Hook names converge organically as bundles ship; the formal contract document arrives when convergence is visible. This is the same evolutionary mechanism COR-007 names: pattern extraction after recurrence, not before.

### Alternatives considered

- **Per-area or per-bundle agent files** (one `pm` agent per workflow bundle). Rejected — fragments the role layer; an adopter switching bundles cannot reuse their agent definitions; core cannot ship a universal coordinator.
- **Prose-only references (no frontmatter declaration)** with parsing extracting references from body text. Rejected — bulk rename becomes sed-and-pray; the parser has to disambiguate genuine references from prose that resembles them; validation has high false-positive rates.
- **Centralised matrix document hand-maintained alongside per-agent files** (the working-but-drifty pattern in one adopter target today). Rejected — two sources of truth that drift in opposite directions; the auto-generated view from frontmatter is strictly better.
- **Per-agent overlay files** instead of one overlay file with per-agent overrides. Rejected — shared categories duplicate across files; drift across overlays produces inconsistent agents.
- **Typed (JSON) hook signatures from the start.** Rejected — adds marshalling overhead and brittleness for LLM consumers; per-hook typed contracts can opt in case-by-case when concrete needs surface.
- **Universal bundle contract defining all workflow primitives upfront.** Rejected — risks over-fitting to the first bundle; defer formalisation per COR-007 until convergence is observed.
- **Zero universal agents in core; core ships only infrastructure.** Rejected — gives up the opinionated stance the rest of the methodology already takes; adopters lose immediate value; the framework becomes a thin frame rather than a methodology.

## Implications

- **`.pkit/agents/` is materialised** as a universal-variant area per COR-011 with `{README.md, core/, project/}`. The README is the area's spec — frontmatter schema, body conventions, matrix shape, overlay format, deploy semantics.
- **`deploy-agents.sh` ships per harness adapter** — symmetric to `deploy-skills.sh`. Walks `.pkit/agents/{core,project}/`, applies the overlay, writes resolved files into the harness's expected location.
- **`new agent <name>` authoring command** ships paired with the `agent-author` skill per COR-005's pairing rule. The skill carries the slug-choice judgement, the body-drafting conventions, the citation discipline.
- **CLI extensions**: `<refs>` family (show, who-references, validate, rename, rot, graph, lookup) and `<hooks>` family (list, resolve, who-needs, who-provides). Folds into `<validate>` for PR-time CI integration.
- **Existing skills migrate** to the unified frontmatter shape. Their current `metadata.depends_on.{decisions,docs}` translates to `reads.{records,paths}` plus `gates:` for the records currently treated as gate-bearing. The migration surfaces existing drift (declarations not cited in the body) which the bidirectional check catches.
- **`package.yaml` schema for bundles and adapters gains an optional `provides:` block** for non-skill hook implementations.
- **Skill frontmatter schema gains `answers:`** for skills that ship as hook implementations.
- **CLAUDE.md surfaces the agent layer** so future sessions invoke the matrix conventions and reference-graph commands rather than reinventing per-author placements.
- **The universal-applicability principle**, which underwrites the core / project split for agents, is named explicitly across all artifact kinds in a separate refinement (tracking work in the methodology repo's audit of the existing core rules). This record applies the principle to agents; the explicit cross-artifact framing lives where the principle does.
- **No abstract bundle-contract record is needed yet**. Bundles converge on hook names through use; the formal contract document lands when concrete recurrence justifies it (per COR-007).
- **Composition / multi-agent workflow primitives are deferred per COR-007**. Orchestration logic lives in coordinator agents' bodies; a first-class composition artifact lands only when concrete multi-agent chains recur across enough adopters to make the primitive shape observable rather than speculative.
