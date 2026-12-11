---
id: COR-077
title: A slot may declare that the commands its entries name read over the network
status: proposed
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "3": "It states that this record changes nothing about how writes are carried, which no artefact carries."
  "5": "It leaves a kind of connection point open for a record of its own and commits nothing to build."
---

**In plain terms:** a slot's entry may name a command that the slot's consumer runs through the backbone's means, and that command must otherwise work without the network. Some consumers need a reading that only a system outside the repository holds, such as a gate that counts the notes and rulings a work tracker keeps on one work item. Such a consumer declares, on its slot, that it accepts commands that read over the network, and the component that holds the reading fills the slot with an entry naming its command, which declares that it reads over the network. The consumer runs it through the means, never naming who answers, and the means lets it reach the network. Every other limit stands: the time bound, the stop of the command's whole process tree, the duty to change nothing, here or in the system it reads, and the consumer's check of the answer against the slot's schema. This record lets only reads cross, and changes nothing about how writes are carried.

## Context

A slot's entry may name a command for the slot's consumer to run, through the means the backbone gives ([COR-052](COR-052-slots.md) point 8). That command is a query command: it keeps the obligations of a command filler, among them that it needs no network, and whoever names it declares them with one declaration for the whole contract (COR-052 points 6 and 8, [COR-050](COR-050-anchors-and-friction.md) point 2). The obligation serves a consumer whose answer must depend on the repository alone, such as a floor of checks run on one change: one that reached the network would change the consumer's answer for reasons no change made.

Some consumers need the opposite. A gate on a staged process, say, may move a work item only once a person's ruling on it is recorded, and the rulings live in a work tracker outside the repository. The component that provides the work-tracking role holds the reading: it knows where the notes are and how to tell a person's ruling from anything else posted. Connections address roles, not implementations ([COR-053](COR-053-connection-points.md)). The first such gate's component already requires the component that tracks the work today ([COR-030](COR-030-capability-dependencies.md)), so naming it would work there, but its own records meet the tracker through the role ([software-engineering:DEC-005-floor-of-checks] point 2). A second consumer is expected, not yet known in detail: a product discipline that meets the tracker only through the role, and leaves how its work reaches the tracker to a later record ([product-development:DEC-001-product-development-discipline]).

No connection point carries such a read today. A process predicate reads reality to answer ([COR-033](COR-033-process-substrate.md) P3), but a predicate is its definer's own code, and nothing lets it ask another component's reading about one subject. Command fillers, the commands an entry names, anchor-kind resolvers and event subscribers all need no network. One networked read across components exists already: the backbone's report reads the current workstream from the work-tracking capability, by name, as an optional value that is never a gate, under a runner policy of its own. It is a special case in the backbone, not a route a component can take.

Two routes were weighed for a component that needs another's tracker partway through its work. One adds a fourth kind of point through which a component asks a role's provider to answer or to act, writes included. The other lets only reads cross, through a slot the needing side declares. The second was chosen.

## Decision

**A slot whose entries name commands may accept commands that read over the network, and a command that reads over the network declares so. On such a slot the means lets those commands reach the network, and every other obligation of a command an entry names stands. Only reads cross this way.**

### 1. Both sides declare the network

- **The slot accepts it.** A slot whose entries name commands (COR-052 point 8) may declare, in its declaration in its consumer's package metadata, that it accepts commands that *read over the network*: they may reach a system outside the repository, such as a service, to answer. This record calls such a slot a **networked slot**. A slot that declares nothing is not networked.
- **The command declares it.** A command that reads over the network carries, in place of the declaration every query command carries, a networked one, again one declaration for its whole contract: it is bounded, it changes nothing in the project or in the system it reads, it adds no variation of its own, and it reads over the network (point 2). Whoever names the command declares it, as COR-052 point 8 has them declare the other: a capability on the command it registers, a project on the entry that names its file.
- **Validated, and refused.** Validation reports an entry whose command carries the networked declaration on a slot that does not accept it, naming the slot, the entry and the command, and the means refuses it, as it refuses a command that lacks a declaration. A command with the declaration every query command carries may answer a networked slot.
- **The commands an entry names, not the slot's value.** The acceptance reaches only the commands the slot's entries name, which the consumer runs. The slot's fillers, its command fillers among them, still need no network, so the slot's value, which the status report shows, a project's file overrides and the resolver keeps for a run, never depends on one (COR-052 point 6).
- **No project's own file behind a person's decision.** A networked slot whose answer backs a gate that a person's decision passes (COR-033 P4) admits no entry that names a project's own file (COR-052 point 8), so no project's entry answers that the person decided. The trace COR-033 P4 requires, of who can write the ruling the command reads, is the gate's own record to establish, and the gate reads a missing or suppressed entry as not passed.
- **Part of the slot's contract.** The acceptance is read under the slot's version (COR-053 point 5). Withdrawing it breaks every entry whose command carries the networked declaration, which validation then reports, so it increases the version. Granting it breaks none.

### 2. Every other obligation stands

On a networked slot, a command an entry names is held to every obligation COR-052 point 8 sets, save the one to need no network:

- **Bounded, and stopped whole.** It runs under the finite bound its entry declares, or the longer one the project sets through the consumer, and the means stops its whole process tree when it overruns.
- **It changes nothing, here or there.** It changes nothing in the project, and nothing in the system it reads: it posts, edits and moves nothing there. What that system records of being read, such as a log of requests or the use counted against a limit on requests, is no change, as a cache a tool keeps for itself is none in the project (COR-050 point 2).
- **No variation of its own.** Its answer varies only with the state it reads. It adds nothing of its own, such as the time, a random choice or the order a service happens to return results in. It reads under an account that sees all its answer counts, since one that cannot see a note gives a wrong answer, not no answer.
- **Held offline inside an offline run.** The means tells a command that carries the networked declaration, on a slot that accepts it, that it may reach the network, save where the call is made inside a run held to need no network, such as a filler's, a validator's or a resolver's. There the means does not start such a command, and the call gives no answer. A command with the declaration every query command carries is told, on any slot, what any query is told, that it may not reach the network.
- **No answer is never a pass.** A command that cannot reach the system it reads gives no answer, never an empty one. The means reports how the run ended, the consumer validates what the command printed against the slot's schema, and a consumer whose use of the answer can fail fails on no answer, for that entry (COR-052 point 8).
- **Declared and trusted.** As with every query command, whoever names it declares these obligations and the backbone trusts the declaration. Nothing checks that it changes nothing in the system it reads, as nothing checks it in the project. A project that needs a boundary around what reaches the network sets one where it runs the command (COR-050 point 2).

### 3. Only reads cross

This record lets only reads cross, and changes nothing about how writes are carried.

### 4. Visible before it is installed, and while it runs

- **The status report** says, for each networked slot, that it accepts commands that read over the network, and which of its entries' commands carry the networked declaration, beside how the slot resolved (COR-052 point 7).
- **An install plan** names each networked slot among the connections it would make, so a person installing a component sees which of its contributions answer over the network before anything runs (COR-053 point 8).

### 5. A kind through which one component asks another to act is not decided here

A fourth kind of connection point, through which one component's own code asks a role's provider to act, is left open for a record of its own.

## Rationale

**Why a declaration on a slot, and not a new kind.** The need is a read about one subject, answered by whichever component provides a role. A slot's entry command already carries every part of that but the network: the needing side declares the point (COR-053), the provider fills it without being named, the means runs it under a bound, stops its tree, passes its answer whole and leaves the consumer to validate it (COR-052 point 8). Lifting one obligation where both sides ask for it reuses all of that. A new kind would add an addressing form, a runner, a versioning rule and a graph edge for one known reader and one expected later, which the recurrence test does not yet justify ([COR-007](COR-007-pattern-extraction.md)).

**Why both sides declare.** Whether an answer may follow the state of a system outside the repository is a property of how the answer is used. A floor of checks judging one change must not have its findings move with a service; a gate waiting on a person's ruling must follow the tracker where the ruling lives. Only the consumer knows which it is. Whether a command reaches the network is a property of the command, and only whoever names it knows; since a query command carries one declaration for its whole contract, a command that reads over the network could carry the usual one only falsely. With both declared, validation reports a mismatch before anything runs.

**Why the slot's value stays offline.** A slot's value is shown, overridden, merged and kept for a run, and validation and the status report must give the same answer wherever they run (COR-052, "Why a filler reads state and never a run's base"). Letting fillers reach the network would make every one of those depend on a service being up. The commands an entry names are run by the consumer at the moment it needs them, so only that consumer's answer follows the network.

**Why no project's own file behind a person's decision.** A project's entry beats a capability's (COR-052 point 4) and may name a file of the project's own, which runs as the working tree holds it (COR-052 point 8), and a session can write one. On a slot whose answer passes a gate a person decides, such a file could answer that the person ruled, and the gate would pass on the gated actor's own word (COR-033 P4).

**Why every other obligation stands.** The bound and the stop of the whole tree keep one call from hanging its consumer, and a networked call is the likeliest to hang. Changing nothing keeps a read a read: a gate that wrote while it judged would change what it judges. Adding no variation of its own keeps two runs that read the same state in agreement. Reading no answer as no answer keeps a gate from passing because a service was down. Holding a call inside an offline run offline keeps any query from reaching the network through a networked slot's command, which would empty its duty to need none, on which validation and the friction checks rest (COR-050 point 2).

**Why only reads.** A read that fails gives no answer and can be repeated. A write to a system outside the repository is not in the diff, cannot be undone and may be repeated when a call is retried, which a read needs no rule for, so this record does not let one cross.

**Why core.** The obligations of a command an entry names, and the means that runs it, are core's (COR-052 point 8), so lifting one of them for a declared slot is core's too. Nothing here decides for a discipline.

### Alternatives considered

- **A fourth kind of point, through which a component asks a role's provider to answer or to act.** Not taken now (point 5). It carries reads and writes alike, and writes bring keys against duplicates, an unknown ending and a rule on whose name an act is made under, for one known need, which is a read.
- **Reads by name, under a required dependency on the component that holds the tracker.** Rejected. It names one implementation where any provider of the role may answer, even where the dependency exists, and nothing in the wiring would show it (COR-030, COR-053).
- **A networked read the role's provider offers, which consumers call.** Rejected. It reverses the direction COR-053 fixes for data, where the side that needs something declares the point, and it would be a second way for components to run each other's commands with no slot between them (COR-052, "Why core states the contract").
- **The network declared by the command alone.** Rejected. A consumer's answer would start depending on the network without the consumer choosing (see "Why both sides declare").
- **The network declared by the slot alone.** Rejected. The command would carry a declaration that it needs no network, which is false (see "Why both sides declare").
- **The network allowed for every command an entry names.** Rejected. A consumer that must judge the repository alone, such as a floor of checks, would have its answer follow systems outside it, with no way to say it must not.
- **Fillers that may reach the network on a networked slot.** Rejected (see "Why the slot's value stays offline").
- **A networked call from inside an offline run let through.** Rejected (see "Why every other obligation stands").

## Implications

- **Edits to accepted records,** made in this change once it is accepted ([COR-066](COR-066-accepted-before-landing.md) point 5). Each takes the forward pointer (refinement per COR-077):
  - **COR-052 point 1,** the bullet on what a slot's declaration gives, which ends instead: "…, how the consumer's default takes part, an inert policy (point 6), and, for a slot whose entries name commands, whether it accepts commands that read over the network (point 8)."
  - **COR-052 point 7,** which gains: "For a slot that accepts commands that read over the network, the status report says so, and which of its entries' commands carry the networked declaration, beside how it resolved."
  - **COR-052 point 8,** its first bullet, where "it keeps the obligations of point 6, whoever names it declares them on it with the declaration every query command carries" reads: "it keeps the obligations of point 6, save that, on a slot that accepts commands that read over the network, it may read over it, and whoever names it declares them on it with the declaration every query command carries, or with the networked one COR-077 decides".
  - **COR-052 point 8,** in each bullet that names a command or entry that lacks the declaration ("Marked, and validated", "Run through the backbone's means" and "A project's own file, where the slot admits one"), which gains: "…, or that carries the networked declaration on a slot that does not accept it (COR-077 point 1)".
  - **COR-052 point 8,** its bullet on the means, where "under the limits the backbone gives a query command" reads: "under the limits the backbone gives a query command, save that it lets a command that carries the networked declaration, on a slot that accepts it, reach the network, unless the call is made inside a run held to need no network, where it does not start such a command (COR-077 point 2)".
  - **COR-052's Rationale,** "Why core states the contract", whose sentence on a command that reached the network gains: "A consumer whose answer is meant to follow a system outside the repository accepts so on its slot, and its answer then follows that system's state."
  - **COR-052's Rationale,** "Why reuse the schema and command machinery", where "run under one set of limits" reads: "run under one set of limits, save the network a slot that accepts it lets its commands reach (COR-077)".
  - **COR-053 point 8,** where "an install plan lists the connections it would make and the conflicts to resolve" reads: "an install plan lists the connections it would make, naming each data point that accepts commands that read over the network, and the conflicts to resolve".
  - **None of COR-050 point 2,** whose obligations bind anchor-kind resolvers unchanged. **None of COR-052 point 6,** whose command fillers still need no network. **None of COR-053 point 9,** whose network reactions, such as posting to a work tracker, stay outside event subscribers; this record lets no write cross.
- **The architecture records that realise the means** record how it honours the declarations: how a command declares the networked contract and how it is checked against the slot, how the means tells such a command it may reach the network and refuses it inside a run held offline, and what the status report and install plan show. Those records are refined, or a new one decides it, before the work that builds it.
- **The backbone builds** the slot's acceptance and the networked declaration, the check between them, the means' handling of them (points 1 and 2), and the status and install-plan lines (point 4). Both declarations are additive to package metadata: no slot that exists becomes networked and no command that exists changes its declaration, so nothing an installed project has changes and no migration arises.
- **A component that needs another's reading over the network** declares a networked slot for it, and the provider of the reading contributes an entry naming its command, with the networked declaration.
- **The backbone's report's networked read of the current workstream** stays as it is: an optional value under its own runner policy, never a gate. It may move onto a networked slot when convenient, as single-purpose mechanisms may move onto slots (COR-052, Implications). This record moves nothing.
