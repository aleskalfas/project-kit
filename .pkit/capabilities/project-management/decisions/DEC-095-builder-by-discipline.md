---
id: DEC-095
title: A Task's discipline chooses its producer, and a Task with a discipline is built where the person is at hand
status: accepted
date: 2026-12-05
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a Task may carry a **discipline**, such as `visual`, on an optional axis of its own. Each capability that ships a producer for a discipline names it for that discipline, so a Task marked `visual` is built by visual-communication's designer. The build command, which builds unattended, builds only Tasks with no discipline, through the builder the project names today. A Task with a discipline is built in a session where the person is at hand, on the person's word, by the producer its discipline names. Where no producer is named for it, the session stops and says so, and never hands it to another agent.

Say a board-game project files "design the lobby page as a web page in the platform's brand", with discipline `visual`, and "build the lobby screen in the app, reading the brand as code", with none. A worker's loop never takes the first. The person opens a session, says to build it, and the session starts the designer, which draws the page in two or three variants inside the project's visual location for the person to choose among. The second goes to a worker as before, whose build command starts the software engineer.

## Context

The build command starts one builder for every Task: the agent the point `<methodology>::work-tracking:builder` names, whose combination is `single` ([project-management:DEC-063-task-builder] point 2). In a project with software-engineering installed, that is its producer. A visual Task in such a project is built by an agent with none of the design discipline: no variants, no brand's design knowledge, no review of the drawn pages. DEC-063 left a seat's own builder open (Alternatives), and [project-management:DEC-059-topology-of-seats] point 7 has a discipline the type axis does not carry, such as design, wait for a record that decides how a Task carries it. This is that record.

What the visual discipline's producer needs is known. The designer draws variants of an open choice for the person to choose among, steers rounds by the person's word until the person's ship call, starts a sketcher and the reviewer of drawn pages for its rounds, keeps the variants it drew in its agent workspace, and commits nothing while a variant the person has not chosen is in the files ([visual-communication:DEC-083-variants-and-rounds] points 1 to 5). It writes only within the location its overlay grants, `visual-communication.work`. A build runs with nobody watching, may start no agent, and brings back only its commits (DEC-063 points 4 and 7).

The words it uses:
- **A discipline** is a body of work one producer agent is shaped for, such as visual design, named by a short value such as `visual`.
- **A producer** is an agent that authors a project's work, as software-engineering's producer and visual-communication's designer do ([pkit:COR-026]).
- **The person is at hand** in a session where the person gives the word to build a given Task: a session in a clone that holds no seat, a lead's session, or a worker's session where the person directs that one Task be built in it (DEC-063 point 1).

## Decision

**A Task carries its discipline on an optional axis. A data point names each discipline's producer. The build command builds no Task that carries a discipline; such a Task is built where the person is at hand, on the person's word, by the producer its discipline names, and stops where none is named.**

### 1. A Task carries its discipline on an optional axis

- **The axis.** The classification gains an optional axis, `discipline`, with one value per Task ([project-management:DEC-012-classification-axes]). Most Tasks carry none, and a Task with none draws no finding.
- **Carried as the review axis is.** A Task carries its discipline as the methodology's own label, `discipline:<value>`, as it carries its review mode as `review:<mode>` ([project-management:DEC-027-review-modes]). The axis lies outside the substrate map ([project-management:DEC-062-axes-chosen-in-the-map]), so no map binds it and no map is changed for it.
- **The label is made on first use,** when a Task is first filed or edited with that discipline, never asked for before, so a project that files no Task with a discipline holds no such label.
- **Its values** are the disciplines the data point of point 2 holds, read when a command runs, not fixed in the classification schema. A value the point names no producer for is a warning at filing. Where the point does not resolve, because a contributor is stale on its version, the warning says that the point did not resolve, never that no producer is named ([pkit:COR-052] point 6).
- **What it covers.** A Task carries a discipline where the work it asks lies within that discipline's producer's grant: `visual` for work in the project's visual location, its pieces and libraries. A Task whose work lies partly outside it is split where it can be, such as a page designed as a piece and the code that reads it. Where it cannot be split, it carries the discipline of its dominant part, as the type axis takes the dominant kind (DEC-012).
- **Who sets it:** whoever files the Task, the planner among them, from what the Task asks of the files; the filing procedure asks where it is unclear.

### 2. A data point names each discipline's producer

- **The point.** As the provider of the work-tracking role, this capability defines `<methodology>::work-tracking:builders`, a data point whose combination is `union` ([pkit:COR-052] point 3, [pkit:COR-053]). Each entry is keyed by its discipline and names the producer agent that builds it. Its inert policy is `fail`: a command refuses on what the point says, so where it does not resolve the command fails closed, as the general builder's point does (COR-052 point 6, DEC-063 point 2).
- **Who fills it.** A capability that ships a producer for a discipline contributes its entry. visual-communication contributes its designer for `visual`. A project may fill or override an entry itself, naming any deployed agent.
- **The general builder stays.** `<methodology>::work-tracking:builder` names the builder of a Task with no discipline, as DEC-063 point 2 decides, its version unchanged.
- **The point's version** covers the entry's shape, a discipline and an agent. An unattended producer's mode, once one exists, is an additive field on an entry, so it does not raise the version; the pool's rule is refined then (Named, not built).
- **What the producer is handed** is the Task's content from the brief DEC-063 point 3 writes: its title, body, acceptance criteria and documentation boxes, and its parents. It is not handed the build contract, the endings in a result or a question, which belongs to the general builder's point.

### 3. The build command builds no Task that carries a discipline

- **The pool withholds them.** A worker's pool never offers a Task that carries a discipline, so a worker's loop takes it neither as new work nor as one to take over. A Task named to a worker by a directive is passed over, and the loop goes on with its other work.
- **The command refuses one it is given,** and says the Task carries a discipline, names its producer or that none is named, and says it is built where the person is at hand.
- **The listings show such Tasks as waiting for the person,** so ready visual work is never stranded unseen.

### 4. Where the person is at hand, the producer of a Task's discipline builds it

- **On the person's word.** A session where the person is at hand builds a Task that carries a discipline only once the person says to build it, so a lead whose person is away does not take one up.
- **It starts the producer the discipline names,** as a helper of its own (a lead may start helpers, [project-management:DEC-059-topology-of-seats] point 2), and the producer works as its own discipline decides: the designer's variants, rounds and ship call among them.
- **It starts the agents its producer asks for.** A producer that may not start agents itself asks the session to, as the designer asks for its sketcher and its reviewer of drawn pages. The session starts each, and each counts against the pace in the clone's one register of runs ([project-management:DEC-082-pace-of-subagents]; ADR-100).
- **It acts on the producer's own ending.** The designer ends a round at a hand-over to the person and its work at the person's ship call; the session brings each hand-over to the person, starts the next round on the person's word, and takes the Task on to its pull request once the producer has committed the work.
- **Where the discipline names no producer,** the session starts nothing, names the discipline and says that no installed capability or project file names its producer. It never hands the Task to another agent.
- **Every session reads the same point,** so the choice of producer is the same whichever session builds the Task.

## Rationale

**Why a person's session, not a question and a resume.** DEC-063 point 6 resumes a build from a question, so a designer could in principle end each run with its variants and resume on the person's choice. It cannot work:
- the person would never see the variants. They lie in the build clone's agent workspace, the build brings back only commits, and the designer commits nothing while a variant the person has not chosen is in the files (DEC-083 point 1);
- the designer starts a sketcher and a reviewer for its rounds, and a build may start no agent (DEC-063 point 4). Widening that deny for one producer would open the sandbox's one guard against a build that starts work of its own;
- what needs taste is the person's to judge ([visual-communication:DEC-083-variants-and-rounds] point 4).
A session where the person is at hand keeps the variants in its own workspace, where the person sees them. The designer, as such a session's helper, still returns at each hand-over and is started again for the next round; the difference is that the session, its workspace and the person stay.

**What it costs.** Visual work gets better and slower. Today ten visual Tasks could go to ten workers at once, each built badly by an agent without the discipline. Under this record each waits for the person's word, and the person's attention is the limit: they answer one hand-over at a time. A person with ten visual Tasks runs several sessions at once, each in a clone of its own, and directs each to one Task; two designers changing one unreleased brand version in one clone would collide, so one clone builds one such Task at a time.

**Why an axis of its own, not the type axis or a workstream.** The type axis says what kind of change a Task makes, a feature, a fix or documentation, and drives the pull request's title (DEC-012). A visual Task may be any of these. A workstream is a project's own area of work, its values the project's (DEC-045), so no capability could name a producer against it. DEC-059's rationale recalls that DEC-045 refused a classification for instances: that was routing work to agents by ownership. A discipline is a property of the Task, read whoever builds it. The review axis (DEC-027) is the precedent for an optional axis, and this one is carried the same way, as a label of the methodology's own. It is new in one thing: its values come from a connection point, which the wiring resolver reads when a command runs, rather than from the classification schema.

**Why a `union` data point beside the general builder.** Each discipline has its own answer, and several capabilities each answer one, so the entries merge by discipline, which is what `union` does, with the project able to override an entry. Keeping the general builder's `single` point as it stands leaves every project that names one unchanged, and a Task with no discipline builds exactly as before.

**Why stop rather than fall back.** The point of this record is that a Task reaches the producer of its discipline. Where none is named, the general builder would build it with a confidence it has not earned, and the result would read as done. A stop names the missing producer, which the person can install or name.

**Why no unattended producer for a discipline yet.** The one discipline with a producer today needs the person. An entry's mode, and the build command starting a discipline's producer unattended under the build contract, would serve no producer that exists, so they wait for the first that can work unattended ([pkit:COR-007]).

### Alternatives considered

- **The Task's discipline read from its files, or from its type.** Rejected: a Task's files are known only once it is built, and the type axis says another thing (above).
- **One `single` point whose value maps disciplines to agents.** Rejected: one capability's value would hold every discipline's answer, so a second capability could not contribute its own.
- **A point of its own for each discipline.** Rejected: each new discipline would need a new point defined by this capability, which would come to know every discipline.
- **Falling back to the general builder.** Rejected, as above.
- **A question and a resume for the designer under the build command.** Rejected, as above.
- **A session the person runs, told by its seat's role.** Rejected: a lead may run with nobody watching, and a person may sit at a worker. What matters is the person's word on the Task.
- **The axis bound in the substrate map, so a project may remap it.** Not taken: it would make `discipline` the first optional axis in the map, and so need a migration into every map present, the map's arms answered for a value set read at run time, and a sign that the migration has not yet run, which DEC-062 found an axis's binding cannot give. The review axis stays outside the map for the same reasons, and the two share one route; a project that needs either remapped may raise it for both.
- **A mode on each entry, with unattended producers started by the build command.** Not taken now (above); named below.
- **A builder named by each seat** (DEC-063, Alternatives). Not taken: the producer follows the Task, so the same Task gets the same producer whichever session builds it.

## Implications

**Edits to accepted records, made once this record is accepted:**
- **DEC-063, refined in place.** Point 2: a Task that carries a discipline is not built by the build command; it is built where the person is at hand, by the producer DEC-095 point 2 names. Point 1: the build command refuses a Task that carries a discipline, and the worker's loop goes on with its other work. Alternatives, "a builder named by each seat": settled by DEC-095.
- **DEC-059, refined in place.** Point 7: the pool withholds a Task that carries a discipline from a worker; the sentence on a discipline the type axis does not carry points to DEC-095.
- **The one reckoning of ready work** withholds such Tasks from a worker's take, as [project-management:DEC-061-pools-of-workers] point 5, [project-management:DEC-082-pace-of-subagents] point 5 and [project-management:DEC-025-parallelization-primitive] reckon it; each is refined where it names what a worker takes.
- **DEC-012, refined in place:** the classification gains the optional `discipline` axis, carried as a label of the methodology's own as the review axis is, its values read from DEC-095's point.

**Edits to architecture records, in the same change:**
- **ADR-073:** the build command's refusals gain a Task that carries a discipline.
- **ADR-100:** needs nothing. A producer a session starts, and the agents it asks for, are a lead's helpers, which the clone's register of runs already counts.
- **ADR-026, point 4:** gains a sentence on an axis kept outside the map whose values the wiring resolver supplies when a command runs, read as a label of the methodology's own by the classification check and the label read path. This is the first such axis, so it is named once there.

**What this capability builds:**
- under the unattended-builder EPIC (#2287): the `discipline` axis in the classification schema and its check, with values read from the point, and the filing commands; the `builders` data point and its companion schema; the pool's withholding, the build command's refusal and the listings' waiting Tasks;
- filed apart, since it is attended work and not the unattended builder's: the pm skill's procedures and the project-manager agent, which build a Task with a discipline only on the person's word, start its producer and the agents it asks for, and act on its ending.

**visual-communication** contributes its designer to the point for `visual`, in a change of its own that waits for the point.

**The analysis** gains the Task with a discipline that waits for the person, in the use cases of parallel work.

**project-kit, on its own side:** its `CLAUDE.md` "Builders" section dispatches `software-engineer` for every Task; once the point exists, its coordinator starts the producer a Task's discipline names, a follow-up in the project's own files.

**Named, not built:**
- a discipline whose producer works unattended, with a mode on its entry and the build command starting it under the build contract;
- a seat's scope that names disciplines, for seats a person attends, which adds a new key to the topology under [project-management:DEC-061-pools-of-workers] point 9's order;
- a discipline on a Feature or an EPIC;
- a topology with a planner and workers and no lead, where a Task with a discipline is built through DEC-063 point 1's direction in a worker the person attends.

**Acceptance:** this record refines the accepted DEC-063, DEC-059, DEC-061, DEC-082, DEC-025 and DEC-012 in place, and ADR-073 and ADR-026 as above, so accepting it needs the maintainer's sign-off. The record and its edits land in one change.
