---
id: COR-052
title: Components exchange knowledge through slots, without depending on each other
status: accepted
date: 2026-09-27
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Context

Components often need knowledge that another component, or the project itself, is better placed to provide. A documentation discipline needs to know who the readers are. A merge gate needs to know what documentation a change owes. Some other component may know the answer, but the consumer must also work when that component is absent, and the provider must not need the consumer installed either.

A required capability dependency (COR-030) makes one capability require another, which is right when it cannot work without it. It is wrong when the second capability merely makes the first *better*: users who want only one of them would be forced to install both. An optional dependency forces nothing, but it names one specific capability, while the inputs here may come from any component or from the project itself. Meanwhile the same "consumer defines an interface, providers contribute to it" pattern has been built several times for single purposes, each with its own rules for precedence, collisions and failure.

## Decision

**A component that needs an input declares a *slot*. Project files, installed capabilities and the component's own default fill it. The backbone resolves and validates what fills it, with no dependency in either direction.**

### 1. The slot belongs to its consumer

**The slot belongs to its consumer** — read, since slots became the data kind of connection point, as *the provider of the role defines the point* (refinement per [COR-053](COR-053-connection-points.md)).
- A capability declares a slot in its package metadata.
- The slot is named by its role-qualified point address, `<publisher>::<role>:<point>`, so slot names cannot collide (refinement per [COR-053](COR-053-connection-points.md)).
- The declaration gives a versioned schema for the slot's data, a combination policy (point 3), how the consumer's default takes part, and an inert policy (point 6).
- The consumer owns the interface: what the data means, and what shape it has.

### 2. Three kinds of filler

- **A project file.** Its location is derived under the internal documentation root (COR-049), from a sub-path the backbone owns for slot files, keyed by the slot's name.
  - It holds the slot's entries in the slot's shape, inside an envelope the backbone defines. The envelope carries the schema version the file targets, plus any suppressions or removal overrides, each with its reason.
  - The project owns the file and writes it through its own reviewed changes.
  - A malformed file, or one targeting the wrong version, is a validation error whatever the slot's inert policy, because the project can fix it.
- **An installed capability** that declares it fills the slot. It maps its own knowledge onto the slot's shape, keeping whatever richer model it has internally.
- **The consumer's default**, if it has one. The slot declares whether the default is **always included**, in which case it contributes like any other filler, or **used only when no other filler is declared**.

A filler for a slot whose consumer is not installed is inert. It is not an error, and nobody depends on anybody.

### 3. Combination policy, declared per slot

- **`single`**: one filler answers alone.
- **`union`**: entries from all fillers are merged by id. The project may override an entry, or suppress one explicitly.
- **`additive`**: entries are merged, and any collision is an error, including a collision with the project. Removing an entry needs a removal override recorded with its reason. This policy is for slots whose entries carry requirements, where silently dropping one would defeat its purpose.

### 4. Precedence and collisions

- **Precedence**, in `single` and `union` slots: a project file beats a capability, which beats the default.
- **Whole entries:** an override replaces a whole entry, never individual fields.
- **Two capabilities, same id, `union` slot:** an error naming both, which the project resolves by overriding that id.
- **Two capabilities filling one `single` slot:** an error until the project selects one.
- **The selection key.** The selection lives in a key this record owns in the backbone configuration (COR-048). It maps a slot name to a capability name — the contributor-selection key, beside the provider-selection key that picks one capability per role (refinement per [COR-053](COR-053-connection-points.md)).
  - Its default is empty.
  - Its writers are the backbone's configuration commands and the command that reports the ambiguity, which offers to write the selection. Both act under COR-048's consent rule.
  - Validation checks that each entry names a declared `single` slot, and a capability that is installed and fills it.
  - Uninstalling a capability offers, with consent, to clear its entries; otherwise validation reports the stale entry with the fix.
  - Install order never decides.

### 5. Schemas and versions

A slot's schema is a companion schema of the consumer (COR-018), named after the slot and bound in the usual way (COR-022). Its schema version is the integer that companion schemas already carry. For slots, that integer increases only on a change that breaks existing fillers; additive changes leave it alone. A capability filler states the version it targets and is accepted when the version matches. When the consumer increases the version, capability fillers still targeting the old one go inert until they catch up. That is intended.

### 6. Command fillers, and failure

- **Command fillers.** A capability may supply its data through a command registered in its package metadata (COR-021). The command runs under the same limits as anchor resolvers (COR-050 point 2): a time bound the backbone enforces, and the obligations its capability declares for it — it needs no network, changes nothing in the project, and gives the same output for the same inputs. It fails closed: an abnormal exit, a timeout, or output that does not validate against the slot's schema counts as *no answer*, never as an empty answer.
- **A filler takes no parameter.** A command filler is run with nothing but the request for machine-readable output, and prints the slot's value. A slot holds a *value*: the one thing the status report shows, a project file overrides, contributions merge into and the resolver may keep for the length of a run. A question that needs an input — which documentation does *this* change owe — is therefore not a slot. It belongs to the process kind of connection point (COR-053 point 2), whose predicates already take one subject, the identifier the engine threads through them (COR-032). A gate that asks what documentation one change owes is served either by a parameterless slot listing the obligations, which the gate applies to the change itself, or by a process point whose subject is the change. An anchor-kind resolver (COR-050 point 2) takes the anchor value as its one subject in the same way. A query command takes at most one subject: none for a filler, none for a validator — the command by which a component joins validation — none for the query that answers a capability's default for a category its agent writes, and the anchor value for a resolver (refinement per [COR-055](COR-055-validation.md) and [COR-073](COR-073-capability-grant-defaults.md)). A command a slot's entry names takes what the slot's schema defines (point 8).
- **A filler reads state, and never a base named for one run** (refinement per [COR-054](COR-054-default-branch.md))**.** The inputs of a command filler are the state of the repository it runs in: the working tree, the current history, and — of settled state — only the default branch, as the backbone resolves it (COR-054 point 2). Settled state is the default branch whatever branch a change targets. A base named for one run belongs to a comparison (COR-054 point 3) and is no input: a value that followed it would be answered per run, a parameter by another route. Nor does a filler compare the branch at hand with settled state: that answers about a change, which is a process point's question, or the work of the consumer that applies the slot's value.
  - **Enforced by the backbone:** a base named for a run does not reach a filler, whichever command resolves the slot; and a filler that declares it reads settled state is not started while the default branch cannot be read (COR-054 point 4). It is inert, and the fixes are to fetch the branch or declare the right name, never to name a base.
  - **Declared by its capability, and trusted,** as the obligations of COR-050 point 2 are: which state the filler reads beyond the working tree — history, settled state, or both; that it reads them through the backbone's reading commands and resolves no reference itself; and that it does not compare the branch at hand with settled state.
  - **Empty is an answer; unreachable is none.** State that does not exist yet holds nothing, and the filler answers with an empty value. State that exists and cannot be reached from this clone gives no answer, never an empty one. For the default branch the backbone tells the two apart only where a clone can: in a repository with no remote, a default branch before its first commit holds nothing, and a filler that reads settled state is started. Where a remote exists and this clone has no copy of its branch, a branch never pushed looks the same as one not fetched, so the backbone treats both as unreachable and does not start the filler — in such a repository it is inert until the branch is first pushed or fetched. Only the filler knows how much history it needs, so a history cut short of that is the filler's to detect.
- **The inert policy.** Each slot declares what happens when a filler that was meant to answer cannot: its version does not match, the state it declared it reads cannot be read, its command failed, or its output is invalid.
  - `fallback`: the slot resolves from the remaining fillers, with a warning naming the one that failed. If none remain, it is unresolved with a warning.
  - `fail`: the **whole** slot is unresolved, whatever its combination policy, so a gate never passes on the entries that happened to survive.
- **Enforcing uses fail closed.** A consumer declares `fail` for a slot when anything refuses or fails on the slot's value: a gate, a check, a finding that fails validation (COR-055 point 5). A slot whose every use is advisory may declare `fallback`. A use is advisory when it only reports: nothing refuses on the slot's value, nothing fails on it, and no finding is drawn from an entry's absence unless the slot resolved with no filler inert — what an inert filler would have supplied is unknown, not absent. Choosing is the consumer's responsibility, since the backbone cannot tell how a slot is read. Where one slot serves both advisory and enforcing readers, the stricter use decides — and decides again when an advisory reader comes to refuse or to fail anything.
- **A broken filler never promotes the default.** A default used only when no other filler is declared does not answer because a declared filler broke.

### 7. Visible

The status report shows, for each declared slot, how it resolved and why. That includes any filler that went inert, with the reason, and, for a filler that reads beyond the working tree (point 6), the state it declared and the commit it was read at. Validation's report names the same beside each such filler, since its answer for the slot depends on them. The health check flags whatever would make a slot's answer wrong or missing.

### 8. A command a slot's entry names, which the consumer runs

- **A query command whose answer its consumer reads.** A slot's entry may name a command for the slot's consumer to run: one its capability registers, or, in an entry from a project's file, one of the project's own. Such a command is a query command: it keeps the obligations of point 6, whoever names it declares them on it with the declaration every query command carries, and they are trusted (COR-050 point 2). Its consumer reads its answer, not the backbone, so it takes what the slot's schema defines, not the one subject of point 6.
- **The slot still holds a value.** The slot's value is the entry that names the command. Running the command and reading its answer is the consumer's work, which never becomes the slot's value, so nothing the status report shows, a project overrides or the resolver keeps follows one run. So what the command takes may include what no filler takes, such as a change or a base named for one run. What it takes and prints is defined by the slot's companion schema, under the slot's version (point 5). What it takes reaches it as one document on standard input, so no path or value the consumer passes is read as an option.
- **Marked, and validated.** The slot's schema marks three fields of such an entry: the one that names the command, the one that carries the declaration and the one that declares the time bound. It marks one field for a command a capability registers and another for a project's file (below), so no value is read as both. Validation reports a capability's entry whose marked field names a command its capability does not register, or one that lacks the declaration, naming the slot, the entry and the command, and such an entry makes its filler inert, so the slot's inert policy decides (point 6).
- **A project's own file, where the slot admits one.** A project registers no command with the backbone's command surface (COR-021), so an entry from a project's file names a file of the project's own instead, in the field the slot's schema marks for it. The slot's schema says whether its project entries may name one; where it does not, validation reports one that does. The file is one the project owns (COR-001) in its repository, executable, starting with the line that names its interpreter, and its path is resolved, links followed, before the backbone checks that it lies in the repository and that the project owns it. The means runs it directly: the consumer builds no shell command, and the file's interpreter line chooses what runs it. Refusing a file the core or a capability owns stops a project naming one, not calling one: a project's file that calls one is the project's, under the project's declaration. The entry carries the declaration itself. Validation reports such an entry whose file breaks any of this, or that lacks the declaration, naming the slot, the entry and the file. As a malformed project file is (point 2), it is an error the project fixes, which leaves the slot as it was: the project's other entries and its removal overrides stand, and the means refuses that entry alone.
- **A project's own file runs as the default branch holds it.** The means reads a project's entries, and the files they name, from the default branch as the backbone resolves it (COR-054 point 2), never from the change at hand. Where the working tree's copy of the file is the default branch's, it runs that copy; where the change alters the file, it runs the default branch's version, with the repository's root as its working directory; where the change adds an entry, or removes one, the default branch's entries are the ones that run. So a project's file runs with the backbone's permissions only once a reviewed change took it to the default branch, and no change weakens the check it is judged by. For an entry the change adds or alters, the consumer reports that the change's version did not run, and gives the command to try it by hand: the change's file, with its input document saved in the agent workspace on its standard input. That command runs as any other command a session runs, through the project's permissions. Where the default branch cannot be read, no project's file runs, and the consumer reads it as no answer for those entries.
- **Run through the backbone's means.** The consumer runs such a command only through the means the backbone gives, which it asks by the slot's name and the entry's id. The means resolves the slot, takes the entry, and runs the command in the entry's marked field: the command a capability registers, or the project's file as the default branch holds it. It runs it under the limits the backbone gives a query command and a finite time bound, in place of the backbone's fixed one: the bound the entry declares, unless the project sets a longer one through the consumer, whose schema for its project file validates it. The means enforces the bound, refuses a call with no finite bound, and refuses a command that validation would report: one its capability does not register, a project's file that breaks the conditions above, and any command that lacks the declaration.
- **No answer is never a pass.** The means reports how the run ended and passes what the command printed to the consumer, which validates it against the slot's schema. An abnormal exit, an overrun, a refusal or output the schema does not admit is no answer, never an empty one, and a consumer whose use of the answer can fail fails on no answer — for that entry, where the slot's other entries ran.

## Rationale

**Why the consumer owns the slot.** The consumer knows what it needs and what the data means. If providers defined the interface, each consumer would have to understand every provider's model. With the consumer defining it, each provider maps its own model once.

**Why no dependency in either direction.** A capability that merely improves another should not force its installation. A consumer should not name the one that answers it either, as even an optional dependency does, since any component or the project may answer. And a consumer should keep working with project files alone. Inert fillers and consumer defaults make every combination of installed components valid.

**Why three policies.** Some inputs are answers, where one source should decide. Some are data merged from several sources. Some are requirements that no source may quietly remove. A single policy would get one of these wrong. The requirement case is the one where letting the project win silently would defeat the point.

**Why fail closed where enforcement happens.** If a filler goes inert and its consumer quietly falls back to a weaker default, a gate can pass on less than it was meant to check, and look as if it passed. For advisory uses a warning is enough, as long as nothing is concluded from what the inert filler left out: a report drawn from a missing entry misleads as a gate passed on the survivors does. Declaring `fail` there would instead make an error of an answer nobody enforces — and, where the state a filler declared cannot be reached from a clone, of something the project cannot correct in its files. For gates and checks, an unresolved slot must say so.

**Why reuse the schema and command machinery.** Companion schemas, their versions, and fail-closed commands registered by capabilities already exist. Slot commands and anchor resolvers run under one set of limits, so there is one way of running a capability's data command, not two.

**Why core states the contract of a command an entry names.** A consumer's record cannot oblige the backbone to build anything, and two parts are the backbone's: the check at validation, which alone reads every capability's registrations, and the means that runs the command. One means stops a call's whole process tree, keeps a call made inside another within the time its caller has left, and is the one place a command without the declaration is refused. The means is asked for a slot's entry, not for a command, so it runs only what an entry names: a means that ran any declared command would be a second way for capabilities to call each other by name, and the checks on a project's entry would rest on each consumer's care. The consumer depends on the command as the backbone depends on a filler: one that reached the network, or answered differently on the same input, would change the consumer's answer for reasons no change made. What is the consumer's own, what the command takes and prints and what its answer means, stays in the slot's schema.

**Why a project's entry may name a file of its own.** A project that wants one check of its own should not have to package it: a capability written to hold one script is ceremony that buys nothing, the same file run under the same limits with a package around it. Naming a file, not a command, leaves the backbone's command surface the capabilities' (COR-021). The slot's schema says whether its project entries may name one, since only its consumer knows whether a project's own command belongs among its answers.

**Why a project's file runs as the default branch holds it.** The backbone may run with permissions a session's own commands lack, and a capability's command reached the project through a release someone reviewed. A project's file run from the working tree would have no such review: a session could write a file, name it in the slot's file and start the consumer, and the file would run with the backbone's permissions, where running it itself would have gone through the project's. The default branch holds only what a reviewed change took there, so a file read from it carries the review a capability's command carries. It also keeps a change from judging itself by a check it rewrote. A check a project is still writing is tried by hand, as an ordinary command, until its change lands.

**Why a broken project entry leaves the slot as it was.** A missing file or a wrong path is a mistake the project fixes, as a malformed project file is (point 2). Making the project's filler inert for it would drop its removal overrides and, under a `fail` policy, every other entry of the slot, so one typo would switch off checks that have nothing to do with it.

**Why the entry declares the bound, the project may lengthen it, and the backbone enforces it.** The capability that ships the command knows how long its tools take, so its entry declares the bound. The project knows how large its code is, so it may set a longer one where its code needs it. Only the means that started the call can stop its whole process, so the means enforces it. A bound with no end would let one call hang the consumer's run, so it is finite.

**Why a filler takes no parameter.** A slot answered per argument is a function, not a value: the status report could not show it, a project file could not override it, contributions could not be merged except for the same argument everywhere, and the resolver could keep nothing. The need that raised the question — what one change owes — already has a home in the process kind, whose predicates take exactly one subject.

**Why a filler reads state and never a run's base.** A slot's value is shown, overridden, merged and kept for the length of a run; that holds only if it depends on nothing chosen for the run. The working tree, the current history and the default branch are the same for every command run in a clone at one moment; a base a pipeline names for its comparisons is not. History and settled state are allowed because fillers need them — what is owed is read from history, and whether a thing exists for everyone is read from the default branch — and declared because they make a slot's answer depend on what a clone has fetched, which a reader of the report must be able to see.

**Why core.** Several components need to exchange knowledge without depending on each other, and nothing here names a discipline. The pattern has already been built several times as single-purpose contribution mechanisms, so extracting it follows the usual recurrence test (COR-007).

### Alternatives considered

- **Capability dependencies for every exchange.** Rejected. A required dependency forces installing components that are optional improvements. An optional one names a single provider, where any component or the project may answer.
- **Consumers reading providers' data directly, through shared data references.** Rejected. It forces every provider to store its data in the consumer's format, which couples their models.
- **A bespoke mechanism per pair of components.** Rejected. It adds a new copy of the same rules each time.
- **Silently falling back to the default everywhere.** Rejected. Gates would fail open while looking as if they passed.
- **Command fillers that take a parameter.** Rejected. The slot would stop being a value (see Rationale); a question with an input is a process point.
- **Fillers that read the working tree only.** Rejected. Each consumer would compute history and settled state for itself.
- **Fillers that follow the base a run names.** Rejected. A parameter by another route; see Rationale.
- **Letting install order decide between competing fillers.** Rejected. The answer would change without anyone choosing.
- **Each slot's consumer stating the contract of the commands its entries name.** Rejected. Each would restate the same obligations, and no consumer's record can oblige the backbone to run the commands or check their declarations.
- **Each consumer's own validator reporting the commands its entries name.** Rejected. Each would write the same check, where a field the slot's schema marks lets validation make it once for every slot.
- **A means that runs the command its caller names.** Rejected. Any capability could run another's declared command with no slot between them, which re-couples what roles decoupled (COR-053), and the checks on a project's entry would rest on each consumer.
- **A project's entry names no command; a project that wants a check of its own writes a capability for it.** Rejected. A package around one script is too heavy for what it adds: the script runs under the same limits either way, and its declaration is trusted either way.
- **A project's file run from the working tree.** Rejected. A file no one reviewed would run with the backbone's permissions, and a change could rewrite the check it is judged by (see Rationale).
- **A project's file run from the working tree inside a confinement of its own.** Rejected for now. The backbone would confine one child while running outside that confinement itself, a mechanism for each operating system, where the default branch already gives the review a capability's command has.
- **A broken project entry making the project's filler inert.** Rejected. One wrong path would drop the project's removal overrides and, under `fail`, the slot's other entries (see Rationale).

## Implications

- **The backbone ships** slot resolution and validation, the project-filler envelope, the status and health lines, the selection key in the backbone configuration, and, for a command a slot's entry names, the check of the fields a slot's schema marks, a project's own files among what they name, and the means that runs it (point 8). The means runs on POSIX systems, where a call's whole process group can be stopped, and reads a project's file's executable mark from the default branch, so a clone that ignores file modes sets it through version control.
- **Components** declare their slots and their fills in their own package metadata.
- **Existing single-purpose contribution mechanisms** can move onto slots when convenient. Where a mechanism's entries carry a safety meaning, its separate failure rules stay; moving it would change how it fails, and would need a migration.
