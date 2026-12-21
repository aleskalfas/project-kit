---
id: COR-053
title: Components connect through role-named connection points, declared by the side that needs something
status: accepted
date: 2026-09-27
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** when one capability needs something from another — readers for its documentation, a process to wait on, a signal that an artefact was created — it does not name the other capability. It declares a *connection point* under a **role**, and whichever installed capability *provides that role* answers it. A role is written `<publisher>::<role>`, the publisher being whoever coined the role; a point is `<publisher>::<role>:<point>`. Nothing is required of the other side; every connection is optional unless it says, with a reason, that it is mandatory. Data slots, process connections and a new kind, *events*, are the three kinds of one mechanism, drawn in one wiring graph and checked by one resolver. Swapping one documentation capability for another that provides the same role is invisible to everything connected to it.

## Context

Capabilities need to exchange knowledge and to react to each other without depending on each other; a declared dependency between capabilities is the exception (COR-030). Two mechanisms already do part of this. Data *slots* let a consumer declare an input others fill (COR-052). Process *connections* let a process declare, inertly, which other process it relies on (COR-038), with an opt-in hand-off contract that the report-only health surface evaluates (COR-042) and a public interface a parent may embed (COR-036). Both were designed with the dependent side declaring the connection, which is right. Both address the other side **by implementation** — `<consumer>:<slot>`, `<capability>:<process-id>` — which is wrong for the case that motivated them: replacing one capability with another that does the same job must not touch anything connected to it. Records name roles, not the thing currently playing them (COR-046); the connection machinery should too.

A third need appeared while designing the disciplines that keep analysis and documentation true: a command in one capability finishing should let a connected capability act — without the first ever naming the second, and without agents orchestrating the flow. That is neither a slot nor a process connection.

Finally, nothing so far tells a user what a capability would connect to *in this project* before installing it, which points are unfilled, or what an uninstall would leave dangling.

## Decision

**A connection point is declared by the side that needs something, named under a role qualified by the publisher of its definition, versioned per point, optional by default, resolved and validated by the backbone, and drawn in one wiring graph. Slots, process connections and events are its three kinds.**

Vocabulary used below. The **publisher** of a role coins its name and is a namespace only. The **provider** of a role is the installed capability that supplies the role's points and their schemas; the provider of the role in a point's name is that point's **definer**. A **counterpart** is whatever sits at the other end of a connection: a contributor to a data point, a subscriber to an event, a process that depends on an offered process. Two versions are **compatible** when their integers are equal. A **writing command** changes project-owned files; a **plan** is a dry run of a lifecycle operation that reports what would change without changing it. Examples write the methodology's own qualifier as `<methodology>::`; the literal is this distribution's to choose and is documented in its reference, not here.

### 1. Roles

A capability declares, in its package metadata, the role or roles it *provides*. A role is an open name; there is no registry. The methodology documents the role names its own capabilities use as recommendations only.
- A role name is qualified by its **publisher**: `<publisher>::<role>`. The methodology reserves one qualifier for the roles it defines; a third party uses its own name. The qualifier names the origin of the definition, never the installed implementation, so another capability may provide `<methodology>::documentation` and be interchangeable with the one that first defined it, while `super-docs::documentation` is a different role that shares a word. Project-published roles are left to a later refinement; the grammar leaves room for them.
- **One active provider per qualified role.** Two installed capabilities providing the same qualified role is an error until the project selects one (point 7). An installed but unselected provider's *role* connections are inert — its points are not defined, its contributions under that role are not delivered — while its own commands still run.
- A capability may provide several roles, and may provide the same role under two publishers' names if it is compatible with both definitions.
- **The honest limit of publisher qualification.** There is no definition artefact, so a point's schema lives in whichever provider is installed. The fingerprint (point 5) catches two providers of one qualified point disagreeing only when both are present or when catalogues are compared; a single divergent provider is caught by nothing but its counterparts' validation failing.

### 2. Points, addressed `<publisher>::<role>:<point>`, in three kinds

The definer of a point is the provider of the role in its name.
- **data** — an input the definer *accepts* and others may contribute to. This is the slot of COR-052; every rule there stands — combination policy, precedence, project filler, defaults, inert policy, command fillers — with the slot's name replaced by the role-qualified address and "the consumer" read as "the role's provider".
- **process** — a process the definer *offers* through its interface (COR-036), which others may declare a connection to (COR-038, COR-042). The role form of a process address is an **additive refinement scoped to `depends_on`** — the readers that never move a subject. Embedding (`subprocess`, `cascade`) stays implementation-addressed: a role-addressed embedding would make the position engine consult the wiring resolver and the project's configuration to find the implementation, a new engine input that is left to its own decision. A process interface gains an integer version like any point; the process definition's own version keeps tracking internal change under live subjects, while the interface version changes only when the public contract breaks, and only validation reads it — the engine resolves live as before.
- **event** — a signal the definer *offers* when one of its writing commands completes, with a versioned payload schema that designates the field naming the event's **subject**. A command emits an event only when its package declares the event under `offers` naming that command; a capability declares emitters only on commands that write, so reading commands emit nothing. Others *subscribe* with a command of their own. The backbone runs subscribers after the producing command finishes; the producer never names a subscriber. A subscription belongs to the subscribing capability and is inert only when the capability provides a role for which it is not the active provider. **The position engine emits no events under this record**: its own operations keep the pull-only rule COR-038 fixed, and hooks stay the deferred slot COR-033 left them. A *capability command that wraps a move* — a work-tracking verb that starts or finishes work, say — is an ordinary writing command and may emit; only a bare engine operation is silent. The engine as an event producer is the named-deferred hooks decision, to be taken by a record of its own with the demand in front of it. An event is not the carrier of a `push` or triggering process edge; that mediation stays outside the engine as COR-038 says. Events are a reactive layer of the kind COR-038 left open, at command altitude.

### 3. Declared in package metadata, in one block named for the functionality

The functionality is called *connections* everywhere it appears — package metadata, the backbone configuration, the commands — because one name for one functionality is how a reader finds it. The block answers two questions, *whose point is it* and *which way does it flow*, with two decided key pairs:
- `extension-points` — points this capability **defines**: `accepts` (data in), `offers` (processes and events out);
- `extensions` — where this capability **plugs into others**: `contributes` (data it supplies to another role's point), `subscribes` (events it reacts to, with its command), `depends-on` (processes it relies on).
The block also lists the roles the capability provides. Embedding edges are not listed; they are derived from `subprocess` and `cascade` declarations, exactly as COR-038 derives them. Every extension point carries a required prose description — what it means and what one may rely on; every extension may carry one. Nothing parses descriptions; people read them in plans and in the graph. Field layout and casing beyond the two pairs belong to the package-metadata reference.

### 4. `depends-on` is generated, never hand-written

Its single source is the process definitions' `depends_on` (COR-038). A refresh command regenerates it and marks it generated; validation fails a stale copy with the instruction to refresh, and the process definition always wins. This *is* a second copy of a fact, the thing COR-038's derive-don't-annotate rule forbids for hand-written annotations — allowed here because the copy is machine-written and a stale copy **fails validation** rather than lying quietly, the discipline lock files follow. Refresh is an **authoring-time** command run in the capability's source; in an adopting project the package file is core-owned and validation only checks consistency, so a stale copy there is the capability author's defect. Capabilities incubated in the project (COR-031) are the case where the adopter runs it.

### 5. Versions per point; roles unversioned

A point's version is an integer, increased only on a change that breaks existing counterparts; additive changes leave it alone. A counterpart states the version it targets and connects only to a compatible point. A fundamental redefinition of a role is a new role name. A schema **fingerprint** is kept as an integrity check only — two providers of the same qualified point and version must define the same shape — never as the point's identity.

### 6. Optional by default; mandatory only with a reason, on the individual connection

A connection may carry a mandatory mark with a reason; validation rejects the mark without one.
- On an accepted data point: it must be filled by something other than the default.
- On a contribution or subscription: the target point must exist at a compatible version.
- On a process connection: marked at its source, the `depends_on` entry, in whichever address form the entry uses; it means the upstream process definition must exist.
- **This adds exactly one reader of `depends_on`, and re-scopes COR-042's ruling.** The replacement ruling: *the runtime position operations and every gate never read `depends_on`; the health surface evaluates the opt-in hand-off contracts and nothing else; the capability lifecycle — install, upgrade, uninstall — reads the mandatory mark, and only to check that the upstream definition exists; nothing else reads it.* The lifecycle reads the mark from the generated `depends-on` in package metadata, validated fresh against its source, never by parsing process definitions at install time. Static wiring facts — unmet mandatory connections, role conflicts, stale generated lists, inert counterparts — are **validation** findings over repository state, not health findings; health keeps its one reader. COR-042 asked that any further enforcing coupling be taken at supersession weight with explicit sign-off; this record's acceptance carries that sign-off, and the sentences it touches are edited in place with a pointer here (Implications).
- **Disposition.** The side that carries the mark is refused, with a hint, when installed or upgraded against a missing or incompatible target; the *target* is warned, with each counterpart named, and proceeds only under an explicit force when upgraded or uninstalled past a mandatory counterpart — never a hard block, so no deadlock. This is the direction-split COR-030 already uses.
- Two mandatory marks facing each other form a lock that could never be installed one capability at a time; validation rejects a mandatory cycle and the install plan reports it.
- Self-contained capabilities remain the norm. Nothing here replaces `requires_capabilities` (COR-030), which stays for the rare case where one specific implementation is meant.

### 7. One wiring resolver, one graph, two selection keys

- The backbone resolves the wiring: which provider answers each role, which counterparts match each point at a compatible version, what is unfilled, what is inert, what is mandatory and unmet. It resolves wiring, not data: it never runs a command filler to plan.
- Selection lives in the backbone configuration, in the block named for this functionality, under COR-048's duties — empty by default, written with consent by configuration commands or when a conflict is reported, validated against what is installed, cleared on uninstall with consent. A **provider-selection key** selects one capability per qualified role; a **contributor-selection key** selects one contributor per `single` data point when several capabilities contribute to it. The second is COR-052's selection key with a role-qualified address; the two conflicts differ — who defines the points versus who answers one of them — so one key cannot serve both. No configuration key has shipped yet, so neither rename nor migration arises.
- The status report shows the resolved wiring, and one graph draws it: the process graph's derived and annotated edges (COR-038) together with data and event edges. The wiring graph subsumes the process graph; it does not sit beside it.

### 8. Discovery: a plan predicts the wiring exactly

A capability's connections are readable from its package metadata without installing it, and plans are computed by the same wiring resolver that builds the live wiring. So a user can see, before installing, what a capability would connect to in this project; an install plan lists the connections it would make, naming each data point that accepts commands that read over the network, and each data point whose entries are candidate agents, with the candidate its install would write into the agent category, if any (refinement per [COR-079](COR-079-agent-grant-from-point.md)), and the conflicts to resolve (refinement per COR-077); an uninstall plan lists what would be left without a provider, including project-owned artefacts whose role blocks would be orphaned; and where a point is unfilled, the status report may **suggest** an available capability — reading only local catalogues and manifests already fetched, never the network. A suggestion is never an action.

### 9. Events: bounded, visible, cascading with a guard, no separate consent model

- Subscribers run under the limits already set for capability commands the backbone runs on someone's behalf (COR-050 point 2): a time bound the backbone enforces, failing closed, and the obligations to need no network and to act the same on the same inputs, which are the subscriber's to keep — a subscriber writes, so changing nothing is not among them. How a subscriber declares them is decided with the event runner. A reaction that needs the network — posting to a work tracker, say — is therefore not an event subscriber; it belongs to an agent or to the next steps a command suggests. A failing subscriber never undoes the producer; it is reported.
- Consent already exists twice — the project installed the subscribing capability, and the user ran a writing command — so no third consent is asked. Predictability comes from visibility instead: the install plan shows what a capability subscribes to and writes; every run reports the subscriber effects it caused, and everything lands in the diff; a plan previews them where a subscriber supports a plan run; an opt-out runs the command alone; non-interactive runs behave the same.
- Cascades are allowed. An event already handled for the same subject within one command's chain is not delivered again and is reported as a loop; a depth limit backstops it; the whole chain is reported when the command ends.
- Edits made by hand emit no events; friction (COR-050) covers them.

### 10. The methodology's container in artefact front matter, and role blocks in it

An artefact's front matter, or the sidecar that holds it instead where COR-063 reads one (refinement per COR-063) — for a collection entry, the entry itself — may hold **one** key owned by the methodology, named for it; everything under that key is the methodology's, everything outside it is the artefact's own. Inside it, a *functionality block* is named for a functionality and its command group (friction, COR-050) and carries no version — the backbone owns its shape and migrates it. A *role block* is named for a role and holds, **keyed by point**, the data that role's provider keeps about the artefact; each point block carries the schema version of the point it targets, the same integer a project filler carries (COR-052 points 2 and 5).
- **Keys.** A role block's key is the role word alone, the qualifier being resolved from the active provider. The qualified form is written as the key when two active roles share a word — the install plan that introduces the second role lists the artefacts whose keys change, rewritten only with consent — and always when a role word equals a functionality block's name. Adding a functionality block name is a surface change checked against the role keys in use.
- **How validation reads the container.** A key naming a shipped functionality is that functionality's block. Any other key is a role block only if every child is a point block carrying its schema version. A key that is neither is an **unknown-key error**, with the nearest known key suggested and the reminder that a role block needs a versioned point block; the known set is the functionality names, the active role words and their qualified forms. A point block whose version is not compatible with the active provider's point is **inert** and reported, its body unvalidated, as an out-of-step filler is (COR-052 point 5). A role block whose role has no active provider is **orphaned**: preserved and reported, never an error, validated again when a provider is active — a later provider of the role adopts it.
- Any artefact may carry the container; validation reaches only the artefacts in declared places (COR-050 point 1), so a container elsewhere is inert.

### 11. Not everything is a process

The process substrate is content-free: it holds position, and domain data stays with the capability (COR-033). Data points are that data made shareable; events are the reaction to a completed command. The kinds share one addressing scheme, one versioning rule, one compatibility check, one command runner, one graph and one status view — the mechanisms are shared, not duplicated.

## Rationale

**Why the needing side declares.** It knows what it needs and what the data or signal means. Its counterparts each map their own model once. Because nothing is required of the other side unless a connection is marked mandatory — and mandatory cycles are rejected — mutual connections never form a lock: documentation may connect to analysis and analysis to documentation with neither depending on the other.

**Why roles, qualified by publisher.** Addressing by implementation is the one thing that defeats replacement. Roles fix that, and the publisher qualifier keeps role names from being reserved globally while making it plain which ecosystem a point belongs to — a fully qualified interface name keeps its name whichever class implements it. Qualifying by the *implementing* capability was rejected for breaking replacement; fingerprints as the identity were rejected as unreadable.

**Why one mechanism with three kinds.** Slots and process connections already share the paradigm and differed only in addressing; keeping them separate would mean two resolvers, two graphs and two versioning rules for one idea. Events are a third kind, not a fourth mechanism, because a subscriber is a command counterpart exactly as a command filler is.

**Why `extension-points` / `extensions`, split by direction.** Two classic vocabularies each answer one question: Eclipse's extension points versus extensions says *whose point is it*; UML's provided versus required says *which way it flows*. Together they make the metadata self-explaining, which is why these key names are decided here rather than left to a reference. `requires`/`provides` for points was rejected: "requires" sounds mandatory and collides with COR-030's key. Plain UML hides the definer; plain Eclipse hides the direction; exports/imports reads backwards for data.

**Why mandatory on the connection, with a reason.** A mandatory *role* only restated connections already listed; marking the connection names exactly what is needed, in one place. Requiring a reason keeps optional the norm. **Why take the added reader now rather than defer it.** Deferring mandatory process connections would put the mark in two places for two kinds and nowhere for the third; the added reader is narrow enough — one field, definition existence, read from package metadata — to state precisely and bound.

**Why per-point versions.** Compatibility is decided per connection; one version per role would break contributors to points that did not change, and two levels would be two numbers to keep consistent.

**Why generate `depends-on`.** The list belongs in the package so a reader — and a plan for an uninstalled capability — sees it without opening process definitions; a hand-written copy would drift silently (COR-006, COR-038). Generating it with fail-closed validation keeps one source and one visible copy.

**Why no consent model for events.** The methodology's consent rule is for a command that writes the project's own choices — the backbone configuration (COR-048), and a documentation location recorded over documents already there (COR-049 point 5) — and it has no consent model for a capability acting once installed and invoked; inventing one here would gate the common case to guard a rare one. Visibility — plans, per-run reports, the diff — is what makes behaviour predictable. Emitting only from writing commands keeps reading commands side-effect-free.

**Why core.** Three capabilities that must not depend on each other need it, the process substrate already carries half of it, and nothing here names a discipline (COR-007, COR-014).

### Alternatives considered

- **A separate contract package per role, which capabilities implement.** Rejected. "Contract" proved too strong: requiring one capability to implement another's contract creates loops, and a separate component was more machinery than the idea needs.
- **Aligning slots only and recording process connections as a known gap; or keeping the two mechanisms separate.** Rejected. Two copies of one idea.
- **A registered list of roles.** Rejected: friction for third parties. **No roles at all.** Rejected: names collide, and nothing groups a capability's points.
- **Role-addressed embedding now.** Rejected for this record: it moves the engine boundary; its own decision when a case needs it.
- **One version per role; versions at both levels.** Rejected (see Rationale).
- **Separate mandatory marks for roles and for points.** Rejected in favour of one mark on the connection. **Deferring mandatory process connections.** Rejected (see Rationale).
- **One selection key for both role and contributor conflicts.** Rejected: they are different conflicts.
- **Hand-written `depends-on`; or derived for display only.** Rejected: the first drifts, the second is invisible in the file.
- **Slots as process inputs.** Rejected. A process input is passed by an embedding parent per run; a data point is standing knowledge read by many, often outside any process.
- **Commands calling connected capabilities by name; agents as the only flow.** Rejected. The first re-couples what roles decoupled; the second makes the flow depend on who is driving.
- **Treating orphaned role blocks as errors.** Rejected: the project can do nothing about them but delete data it may want back.

## Implications

- **Records refined in place, atomically with this record's acceptance, each touched sentence edited and given a pointer here:** COR-052 (a slot is the data kind; its name is role-qualified; "the consumer owns the slot" reads "the role's provider defines the point"; its selection key is the contributor-selection key); COR-036 (interface version); COR-038 (role addressing in `depends_on`; `depends_on` as the source of the generated list; the reader-set sentences of its summary and point 1, and its existing amendment note); COR-042 (point 4's ruling and the Implications sentence reserving further enforcing coupling for supersession weight, plus the Alternatives sentence on gating); COR-050 (its front-matter fields move into the container of point 10, in the refinement this change-set carries). The two reference restatements of the reader set — the process area's shape reference and the process schema's field descriptions — are updated in the same change-set. Acceptance carries the sign-off COR-042 required for this carve-out.
- **Schema changes.** The connections block in package metadata is additive: no schema-version bump and no migration, as when capability dependencies were added (COR-030); whether unknown keys become errors is the lifecycle specification's decision and, if taken, a surface change of its own. The backbone-configuration schema gains the block with its two selection keys (COR-048; nothing has shipped, so no migration). The process schema gains the mandatory mark on a `depends_on` entry and a version on the interface, both additive. The citation grammar must admit the `::` form of a point address (COR-019). The on-disk location of a project filler derives from a point address that contains `::`; the mapping is the reference's concern and must be path-safe.
- **The backbone ships** the wiring resolver, the graph, the status and validation lines, the refresh command, the event runner with its loop guard and chain report, and the plan option on install and uninstall. Their placement is recorded in the project's architecture decisions, as for the other resolvers.
- **Capabilities** declare roles, points and extensions in their package metadata; capability records that name points switch to the role-qualified form.
- **Existing process definitions** are unchanged until their authors adopt role addresses in `depends_on`; the implementation form stays valid.
