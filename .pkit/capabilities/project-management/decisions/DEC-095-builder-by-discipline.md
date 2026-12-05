---
id: DEC-095
title: A Task's discipline chooses its builder, and work that needs the person's choices is built where the person is
status: proposed
date: 2026-12-05
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a Task may carry a **discipline**, such as `visual`, on an optional axis of its own. Each capability that ships a producer for a discipline names it for that discipline, so a Task marked `visual` goes to visual-communication's designer, and a Task with no discipline goes to the builder the project names today. A discipline with no producer named stops the build and says why, and never falls back to the general builder. A producer that needs a person's choices as it works, as the designer needs the person's pick among variants and their ship call, is never started unattended by the build command: a worker passes its Task over, and a session the person runs builds it, starting that producer.

Say a board-game project files "design the lobby page" with discipline `visual`. A worker seat passes it over. The lead's session, which the person runs, takes it and starts the designer, which draws the lobby page in two or three variants for the person to choose among. A Task "store the lobby's settings", with no discipline, goes to a worker, whose build command starts the software engineer as before.

## Context

The build command starts one builder for every Task: the agent the point `<methodology>::work-tracking:builder` names, whose combination is `single` ([project-management:DEC-063-task-builder] point 2). In a project with software-engineering installed, that is its producer. A visual Task in such a project is built by an agent with none of the design discipline: no variants, no brand's design knowledge, no review of the drawn pages. DEC-063 left a seat's own builder open (Alternatives), and [project-management:DEC-059-topology-of-seats] point 7 has a discipline the type axis does not carry, such as design, wait for a record that decides how a Task carries it. This is that record.

What the visual discipline's producer needs is known. The designer draws variants of an open choice for the person to choose among, steers rounds by the person's word until the person's ship call, and starts agents of its own for each round: a sketcher and the reviewer of drawn pages ([visual-communication:DEC-083-variants-and-rounds] points 1 to 5). A build's run denies starting an agent, and nobody watches it (DEC-063 point 4).

The words it uses:
- **A discipline** is a body of work one producer agent is shaped for, such as visual design, named by a short value such as `visual`.
- **A producer** is an agent that authors a project's work, as software-engineering's and visual-communication's designer do ([pkit:COR-026]).
- **A session the person runs** is a lead's session, or the session of a project with no topology, where the person is at hand to answer ([project-management:DEC-059-topology-of-seats] point 2).

## Decision

**A Task carries its discipline on an optional axis. A data point maps each discipline to the producer that builds it and says whether that producer can work unattended. The build command starts the producer the Task's discipline names, or the general builder where it names none; a discipline with no producer stops the build. A producer that needs the person's choices is started only in a session the person runs.**

### 1. A Task carries its discipline on an optional axis

- **The axis.** The classification gains an optional axis, `discipline`, with one value per Task, carried as the project's substrate map says ([project-management:DEC-012-classification-axes], [project-management:DEC-062-axes-chosen-in-the-map]). Most Tasks carry none.
- **Its values** are the disciplines the data point of point 2 holds, so a value no producer is named for is a finding at filing, a warning, as an optional axis's wrong value is.
- **Who sets it:** whoever files the Task, the planner among them. The filing procedure infers it from the Task's subject where it can, and asks where it cannot.
- **A seat's scope may name disciplines,** beside workstreams and Task types ([project-management:DEC-059-topology-of-seats] point 7), so a seat may be kept to one discipline, or kept from it.

### 2. A data point names each discipline's producer, and the build command starts it

- **The point.** As the provider of the work-tracking role, this capability defines `<methodology>::work-tracking:builders`, a data point whose combination is `union` ([pkit:COR-052] point 3, [pkit:COR-053]). Each entry is keyed by its discipline, names the producer agent that builds it, and says whether that producer works **unattended** or **with the person**.
- **Who fills it.** A capability that ships a producer for a discipline contributes its entry. visual-communication contributes its designer for `visual`, with the person. A project may fill or override an entry itself, naming any deployed agent.
- **The general builder stays.** `<methodology>::work-tracking:builder` names the builder of a Task with no discipline, as DEC-063 point 2 decides, its version unchanged.
- **The build command** reads the Task's discipline, and starts the producer the point names for it, on the same brief, in the same sandbox, under the same rules, ending in a result or a question (DEC-063 points 3 to 6). The point's version covers that contract, as the general builder's does.

### 3. A discipline with no producer stops the build

- **Where a Task's discipline has no entry,** the build command starts nothing, names the discipline and says that no installed capability or project file names its producer. The worker passes the Task over and goes on with its other work.
- **Never the general builder in its place.** A Task marked with a discipline and built by an agent of another is the failure this record removes, and a fallback would bring it back silently.

### 4. A producer that needs the person's choices is built in a session the person runs

- **The build command never starts it.** For a discipline whose entry says the producer works with the person, the command refuses the build and says why. A worker's pool does not offer such a Task, and a worker that is directed to it passes it over, so it waits for a session the person runs.
- **A session the person runs starts it.** A lead, or the session of a project with no topology, that builds such a Task starts the producer its discipline names, as a helper of its own ([project-management:DEC-059-topology-of-seats] point 6). The producer then works as its own discipline decides, the designer's variants, rounds and ship call among them.
- **Every session reads the same point.** A session that builds a Task itself, whatever the producer's mode, starts the producer the Task's discipline names, so the choice of producer is the same whether a worker's build command or a person's session builds the Task.

## Rationale

**Why an axis of its own, not the type axis or a workstream.** The type axis says what kind of change a Task makes, a feature, a fix or documentation, and drives the pull request's title (DEC-012). A visual Task may be any of these. A workstream is a project's own area of work, its values the project's (DEC-045), so no capability could name a producer against it. A discipline is neither, and an optional axis already has a precedent in the review axis (DEC-027).

**Why a `union` data point beside the general builder.** Each discipline has its own answer, and several capabilities each answer one, so the entries merge by discipline, which is what `union` does, with the project able to override an entry. Keeping the general builder's `single` point as it stands leaves every project that names one unchanged, its version unchanged, and makes a Task with no discipline build exactly as before.

**Why stop rather than fall back.** The build command's whole purpose here is that the Task reaches the producer of its discipline. Where none is named, the general builder would build it with a confidence it has not earned, and the result would read as done. A stop names the missing producer, which the person can install or name.

**Why the person's session, not a question and a resume.** DEC-063 point 6 resumes a build from a question, so a designer could in principle end each run with its variants and resume on the person's choice. It cannot work that way:
- the designer starts a sketcher and a reviewer each round, and a build's run denies starting an agent (DEC-063 point 4). Widening that deny for one producer would open the sandbox's one guard against a build that starts work of its own;
- its rounds wait on the person's word by design, so every round would be a stopped build, a new process and a fresh read of the brief, for what a session the person runs does at once;
- what needs taste is the person's to judge ([visual-communication:DEC-083-variants-and-rounds] point 4), and the person is at hand in their own session.

**Why the mode lives in the entry.** Whether a producer can work unattended is a fact of its discipline, known to the capability that ships it, not of each Task. The capability says it once, and the command and the pool read it.

### Alternatives considered

- **The Task's discipline read from its files, or from its type.** Rejected: a Task's files are known only once it is built, and the type axis says another thing (above).
- **One `single` point whose value maps disciplines to agents.** Rejected: one capability's value would hold every discipline's answer, so a second capability could not contribute its own.
- **A point of its own for each discipline.** Rejected: each new discipline would need a new point defined by this capability, which would come to know every discipline.
- **Falling back to the general builder.** Rejected, as above.
- **A question and a resume for a producer that needs the person.** Rejected, as above.
- **A builder named by each seat** (DEC-063, Alternatives). Not taken: a seat's scope keeps a seat to a discipline (point 1), and the producer follows the Task, so the same Task gets the same producer whichever seat builds it.

## Implications

**Edits to accepted records, made once this record is accepted:**
- **DEC-063, refined in place.** Point 2: the build command starts the producer the Task's discipline names, as DEC-095 point 2 decides, and the general builder for a Task with none. Point 1, "Where no builder can start": a discipline with no producer, and a producer that works with the person, are two more cases where the command starts no builder. Alternatives, "a builder named by each seat": now settled by DEC-095.
- **DEC-059, refined in place.** Point 7: a seat's scope may name disciplines; a worker's pool does not offer a Task whose discipline's producer works with the person; the sentence on a discipline the type axis does not carry now points to DEC-095.
- **DEC-012, refined in place:** the classification gains the optional `discipline` axis.

**What this capability builds,** each a Task under the unattended-builder EPIC:
- the `discipline` axis in the classification schema, the filing commands and the filing procedure's inference;
- the `builders` data point and its companion schema; the build command's choice of producer, its stop and its refusal; the pool's passing over; a scope's disciplines;
- the pm skill's work loop and the project-manager agent, which start the producer a Task's discipline names in a session the person runs.

**visual-communication** contributes its designer to the point for `visual`, with the person, in a change of its own that waits for the point.

**The analysis** gains the choice of producer, and the Task passed over for the person's session, in the use cases of parallel work.

**Acceptance:** this record refines the accepted DEC-063, DEC-059 and DEC-012 in place, so accepting it needs the maintainer's sign-off. The record and its edits land in one change.
