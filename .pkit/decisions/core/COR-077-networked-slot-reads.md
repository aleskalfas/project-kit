---
id: COR-077
title: A slot may declare that the commands its entries name read over the network
status: proposed
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "4": "It decides where a write that crosses between components belongs, a principle no artefact carries."
  "6": "It leaves a kind of connection point undecided and commits nothing to build."
---

**In plain terms:** a slot's entry may name a command that the slot's consumer runs through the backbone's means, and that command must otherwise work without the network. Some consumers need a reading that only a system outside the repository holds, such as a gate that counts the notes and rulings a work tracker keeps on one work item. Such a consumer declares, on its slot, that the commands its entries name may read over the network. The component that holds that reading fills the slot with an entry naming its command, and the consumer runs it through the means, never naming who answers. On such a slot the means lets the command reach the network. Every other limit stands: the time bound, the stop of the command's whole process tree, the duty to change nothing, here or in the system it reads, and the consumer's check of the answer against the slot's schema. Only reads cross this way. A write stays with the component that owns its effect, and a kind of point through which one component asks another to act is left undecided.

## Context

A slot's entry may name a command for the slot's consumer to run, through the means the backbone gives ([COR-052](COR-052-slots.md) point 8). That command is a query command: it keeps the obligations of a command filler, among them that it needs no network (COR-052 point 6, [COR-050](COR-050-anchors-and-friction.md) point 2). The obligation serves a consumer whose answer must depend on the repository alone, such as a floor of checks run on one change: one that reached the network would change the consumer's answer for reasons no change made.

Some consumers need the opposite. A gate on a staged process, say, may move a work item only once a person's ruling on it is recorded, and the rulings live in a work tracker outside the repository. The component that provides the work-tracking role holds the reading: it knows where the notes are and how to tell a person's ruling from anything else posted. The gate's own component must not name it, since connections address roles, not implementations ([COR-053](COR-053-connection-points.md)), and a required dependency on one capability would name a single implementation where any provider of the role may answer ([COR-030](COR-030-capability-dependencies.md)). A second consumer of the same shape is known: a product discipline that later reads which work items deliver a product choice, from whichever component tracks the work.

No connection point carries such a read today. A process predicate reads reality to answer ([COR-033](COR-033-process-substrate.md) P3), and no core record holds it offline, but a predicate is its definer's own code, and nothing lets it ask another component's reading about one subject. Command fillers, the commands an entry names, anchor-kind resolvers and event subscribers all need no network. One networked read across components exists already: the backbone's report reads the current workstream from the work-tracking capability, by name, as an optional value that is never a gate, under a runner policy of its own. It is a special case in the backbone, not a route a component can take.

Two routes were weighed for a component that needs another's tracker partway through its work. One adds a fourth kind of point through which a component asks a role's provider to answer or to act, writes included. The other keeps writes with the component that owns their effect and lets only reads cross, through a slot the needing side declares. The second was chosen.

## Decision

**A slot whose entries name commands may declare that those commands read over the network. On such a slot the means lets them reach the network, and every other obligation of a command an entry names stands. Only reads cross this way: a write stays with the owner of its effect.**

### 1. The slot's consumer declares the network, on the slot

- **The declaration.** A slot whose entries name commands (COR-052 point 8) may declare, in its declaration in its consumer's package metadata, that the commands its entries name *read over the network*: they may reach a system outside the repository, such as a service, to answer. This record calls such a slot a **networked slot**. A slot that declares nothing is not networked.
- **The consumer's choice.** Only the consumer knows whether its use of an answer may follow the state of a system outside the repository, so the consumer declares it, never the component that fills the slot.
- **The commands an entry names, not the slot's value.** The declaration reaches only the commands the slot's entries name, which the consumer runs. The slot's fillers, its command fillers among them, still need no network, so the slot's value, which the status report shows, a project's file overrides and the resolver keeps for a run, never depends on one (COR-052 point 6).
- **Part of the slot's contract.** The declaration is read under the slot's version (COR-053 point 5). Withdrawing it breaks every entry whose command needs the network, so it increases the version. Granting it breaks none.

### 2. Every other obligation stands

On a networked slot, a command an entry names is held to every obligation COR-052 point 8 sets, save the one to need no network:

- **Bounded, and stopped whole.** It runs under the finite bound its entry declares, or the longer one the project sets through the consumer, and the means stops its whole process tree when it overruns.
- **It changes nothing, here or there.** It changes nothing in the project, and nothing in the system it reads: it posts, edits and moves nothing there. What that system records of being read, such as a log of requests, is no change, as a cache a tool keeps for itself is none in the project (COR-050 point 2).
- **The same output for the same inputs,** the state of the system it reads, as it stood when read, counted among its inputs.
- **No answer is never a pass.** A command that cannot reach the system it reads gives no answer, never an empty one. The means reports how the run ended, the consumer validates what the command printed against the slot's schema, and a consumer whose use of the answer can fail fails on no answer, for that entry (COR-052 point 8).
- **Declared and trusted.** As with every query command, its component declares these obligations and the backbone trusts the declaration. A project that needs a boundary around what reaches the network sets one where it runs the command (COR-050 point 2).

### 3. A run held to need no network stays held

The means tells each command it runs whether it may reach the network. It tells a networked slot's command that it may, save where the call is made inside the run of a command that is itself held to need no network, such as a filler, a validator or a resolver. There it tells the command what it tells any query: that it may not, so the command gives no answer rather than reach the network. A networked slot is never a way around another command's obligation.

### 4. Writes stay with the owner of the effect

A networked slot carries reads only. A command that writes, in the project or in a system outside it, is no command an entry names, on a networked slot or any other. Where a component needs an effect that another component owns, such as a note posted on a work item, the owner drives the flow: its own command performs the effect, and the needing component contributes what it knows through the connection points that exist, such as a data point naming its agents or an entry naming a command that computes what to post. The owner's command then acts on what it reads.

### 5. Visible before it is installed, and while it runs

- **The status report** says, for each networked slot, that its entries' commands read over the network, beside how the slot resolved (COR-052 point 7).
- **An install plan** names each networked slot among the connections it would make, so a person installing a component sees which of its contributions answer over the network before anything runs (COR-053 point 8).

### 6. A kind through which one component asks another to act is not decided here

A fourth kind of connection point, through which one component's own code asks a role's provider to act, is left open. It is a question for a record of its own, which may take it up where a component's own code must have another component change something partway through its work, and the owner of that effect cannot drive the flow. Such a record also needs a call made inside a command to be shown to the person, or gated where the person sees it, since an effect outside the repository is not in the diff, cannot be undone and may be repeated on a retry.

## Rationale

**Why a declaration on a slot, and not a new kind.** The need is a read about one subject, answered by whichever component provides a role. A slot's entry command already carries every part of that but the network: the needing side declares the point (COR-053), the provider fills it without being named, the means runs it under a bound, stops its tree, passes its answer whole and leaves the consumer to validate it (COR-052 point 8). Lifting one obligation on a slot that asks for it reuses all of that. A new kind would add an addressing form, a runner, a versioning rule and a graph edge for one known reader and one expected later, which the recurrence test does not yet justify ([COR-007](COR-007-pattern-extraction.md)).

**Why the consumer declares it.** Whether an answer may follow the state of a system outside the repository is a property of how the answer is used. A floor of checks judging one change must not have its findings move with a service; a gate waiting on a person's ruling must follow the tracker where the ruling lives. Only the consumer knows which it is. A declaration on each provider's command would let a consumer's answer start depending on the network without the consumer choosing.

**Why the slot's value stays offline.** A slot's value is shown, overridden, merged and kept for a run, and validation and the status report must give the same answer wherever they run (COR-052, "Why a filler reads state and never a run's base"). Letting fillers reach the network would make every one of those depend on a service being up. The commands an entry names are run by the consumer at the moment it needs them, so only that consumer's answer follows the network.

**Why every other obligation stands.** The bound and the stop of the whole tree keep one call from hanging its consumer, and a networked call is the likeliest to hang. Changing nothing keeps a read a read: a gate that wrote while it judged would change what it judges. Reading no answer as no answer keeps a gate from passing because a service was down. The same output for the same inputs still holds once the state read is counted as an input, so two runs that read the same state agree.

**Why a run held offline stays held.** A query command's duty to need no network keeps its answer the same wherever it runs, which validation and the friction checks rest on (COR-050 point 2). Were a networked slot's command let onto the network from inside such a run, any query could reach the network through it, and the duty would mean nothing.

**Why writes stay with the owner.** A write to a system outside the repository is not in the diff, cannot be undone and may be repeated when a call is retried, so it needs a rule against duplicates, an ending that says the outcome is unknown, and an answer to whose name it is made under. The owner of the effect already settles these for its own commands. Where the owner's command drives the flow, others contribute declarations and the owner acts, and the connection points that exist serve that today. Keeping writes there settles each of these questions once, in the one component that owns the effect.

**Why core.** The obligations of a command an entry names, and the means that runs it, are core's (COR-052 point 8), so lifting one of them for a declared slot is core's too. Nothing here names a discipline.

### Alternatives considered

- **A fourth kind of point, through which a component asks a role's provider to answer or to act.** Not taken now (point 6). It carries reads and writes alike, and writes bring keys against duplicates, an unknown ending and a rule on whose name an act is made under, for one known case where the owner of the effect can drive the flow instead.
- **Reads by name, under a required dependency on the component that holds the tracker.** Rejected. It names one implementation where any provider of the role may answer, and nothing in the wiring would show it (COR-030, COR-053).
- **A networked read the role's provider offers, which consumers call.** Rejected. It reverses the direction COR-053 fixes for data, where the side that needs something declares the point, and it would be a second way for components to run each other's commands with no slot between them (COR-052, "Why core states the contract").
- **The network declared on each command, by the component that fills the slot.** Rejected (see "Why the consumer declares it").
- **The network allowed for every command an entry names.** Rejected. A consumer that must judge the repository alone, such as a floor of checks, would have its answer follow systems outside it, with no way to say it must not.
- **Fillers that may reach the network on a networked slot.** Rejected (see "Why the slot's value stays offline").
- **A networked call from inside an offline run let through.** Rejected (see "Why a run held offline stays held").

## Implications

- **Edits to accepted records,** made in this change once it is accepted ([COR-066](COR-066-accepted-before-landing.md) point 5). Each takes the forward pointer (refinement per COR-077):
  - **COR-052 point 1,** the bullet on what a slot's declaration gives, which ends instead: "…, how the consumer's default takes part, an inert policy (point 6), and, for a slot whose entries name commands, whether those commands read over the network (point 8)."
  - **COR-052 point 7,** which gains: "For a slot that declares that the commands its entries name read over the network, the status report says so beside how it resolved."
  - **COR-052 point 8,** its first bullet, where "it keeps the obligations of point 6" reads: "it keeps the obligations of point 6, save that on a slot that declares it, it may read over the network, as COR-077 decides".
  - **COR-052 point 8,** its bullet on the means, where "under the limits the backbone gives a query command" reads: "under the limits the backbone gives a query command, save that on a slot that declares the network it lets the command reach it, unless the call is made inside a run held to need no network (COR-077 point 3)".
  - **COR-052's Rationale,** "Why core states the contract", whose sentence on a command that reached the network gains: "A consumer whose answer is meant to follow a system outside the repository declares so on its slot, and its answer then follows that system's state, read as one of its inputs."
  - **COR-053 point 8,** where "an install plan lists the connections it would make and the conflicts to resolve" reads: "an install plan lists the connections it would make, naming each data point whose entries' commands read over the network, and the conflicts to resolve".
  - **None of COR-050 point 2,** whose obligations bind anchor-kind resolvers unchanged. **None of COR-052 point 6,** whose command fillers still need no network. **None of COR-053 point 9,** whose network reactions, such as posting to a work tracker, stay outside event subscribers; point 4 keeps them with the owner of the effect.
- **The architecture record that realises the means** records how it honours the declaration: how the means tells a command it may reach the network and how it knows a call is made inside a run held offline, what the status report and install plan show, and whether the means' answer says the run was networked. That record is refined, or a new one decides it, before the work that builds it.
- **The backbone builds** the declaration in a slot's declaration, the means' handling of it (points 1 and 3), and the status and install-plan lines (point 5). The declaration is additive to package metadata: no slot that exists becomes networked, so nothing an installed project has changes and no migration arises.
- **A component that needs another's reading over the network** declares a networked slot for it, and the provider of the reading contributes an entry naming its command. A component that needs another's write leaves it to the owner's command (point 4).
- **The backbone's report's networked read of the current workstream** stays as it is: an optional value under its own runner policy, never a gate. It may move onto a networked slot when convenient, as single-purpose mechanisms may move onto slots (COR-052, Implications). This record moves nothing.
- **Hosts.** A networked command reaches only the hosts its environment allows. Where a session confines the network, the hosts a provider's command needs are allowed the same way as those its own commands need.
