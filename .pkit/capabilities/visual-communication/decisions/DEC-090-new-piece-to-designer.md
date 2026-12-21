---
id: DEC-090
title: An agent hands a new piece to the designer before anything is built
status: accepted
date: 2026-12-12
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** an agent that would draw a new piece of visual work through the capability's commands, or a page or part in a form the piece does not draw yet, hands the work to the capability's designer, `graphic-designer`, before it builds anything. A mend, or a change to words, facts or translations that leaves the layout as it is, needs no hand-off. A person drawing by hand builds as they choose. The rule gives way where the project has switched the designer off, or the person asks the agent to draw the piece itself. An agent that cannot start the designer asks whoever dispatched it to, and builds nothing meanwhile.

## Context

[visual-communication:DEC-030-design-agents] gives the capability a designer that turns a piece's brief into a piece by a designer's method, as a session's own agent or dispatched by another (point 2). The skill that guides building a piece walks the commands for anyone, and sends a page to the designer only once it is built and fails to carry its point. Nothing sends a new piece there first.

Two runs show what that leaves open:
- **The cold-start test** ([project-kit#2986](https://github.com/aleskalfas/project-kit/issues/2986)). A fresh agent with only the skill and its commands built a one-off figure itself, and the designer never saw it.
- **The canary run** ([project-kit#3950, its account](https://github.com/aleskalfas/project-kit/issues/3950#issuecomment-7626390868)). A session with the designer as its own agent, given only a game's overview, set out by its method on its own, from the brand's brief to variants and rounds until the person's call.

**How far it goes:** one run of each, for one person. The canary run paused before any design, so it shows the designer's plan, not its result.

The words it uses:
- **An agent drawing a piece** is an agent session that would draw a piece ([visual-communication:DEC-001-visual-communication-discipline] point 3) through the capability's commands, whoever started or dispatched it. The designer is not one, nor the sketch session of [visual-communication:DEC-071-sketch-and-rebuild], which draws only what the designer hands it.
- **A person drawing by hand** runs the capability's commands and writes the piece's files themselves.

## Decision

**An agent drawing a piece hands a new piece, or a page or part in a new form, to the designer before it builds anything, and where it cannot start the designer, it asks whoever dispatched it to.** What the designer then does stays as DEC-030, DEC-071 and [visual-communication:DEC-083-variants-and-rounds] give it.

### 1. A new piece, or a new form, goes to the designer first

- **Whom it binds.** An agent drawing a piece. A person drawing by hand builds as they choose.
- **The trigger,** each an open choice of form in DEC-083's terms (point 1): a new piece; a new page or part that is not another use of a layout or a component the piece already draws; a page or part the person asks to have drawn again rather than mended; a piece redesigned whole.
- **No trigger.** A mend, which leaves the form as it stands; a change to words, facts or translations that leaves the layout as it is; a new page reusing a layout the piece draws; a new catalogue under the brand whose values go to code as tokens, since its top gives its form ([visual-communication:DEC-089-hand-off-to-code] point 3) (refinement per [visual-communication:DEC-092-catalogue-of-cases]).
- **Before anything is built.** Before the hand-off, the agent makes none of the piece's choices of design, such as its brand or a page's form, and writes none of its files.
- **What it hands over.** The request as it reached the agent, with the person's words quoted where it has them, the facts it was given, and the piece where it exists. Between the person and the designer, it relays each side's words whole, adding no choice of its own.
- **The ways out.** The rule holds unless the project has switched the designer off by an empty grant (DEC-030 point 5), or the person asks the agent to draw the piece itself, in their own message or quoted word for word, as DEC-083 has a word of the person reach the designer.

### 2. An agent that cannot start the designer asks whoever dispatched it

- **It asks.** An agent with no way to start an agent asks whoever dispatched it to start the designer, and hands them what point 1 hands. Started by the person, it asks the person, as the designer asks for the reviewer (DEC-030 point 2).
- **A dispatched builder.** A builder dispatched on one task of a batch, which cannot start agents, hands its task back with the piece unbuilt, naming the designer as needed. How its dispatcher then routes the work, this record leaves open.
- **It builds nothing meanwhile,** unlike the designer, which goes on without the reviewer and says the piece is not reviewed (DEC-030 point 2).

## Rationale

**Why route the work, and not teach every agent to design.** The method needs the knowledge the designer reads, and the skill is the tool's procedure for everyone, so the method stays out of the skill (DEC-030, Alternatives, "The method in the skill that guides building a piece"). The canary run shows the designer leading by its method once the work reaches it.

**Why DEC-083's terms.** One term then says both when the designer gets the work and when it may draw variants. Its cases are listed, so the agent judges no form.

**Why a quick figure too.** The cold-start test's piece was one. For a figure the designer draws no sketches and no variants unless the person asks (DEC-071 point 1; DEC-083 point 1).

**Why the ways out.** A project without the designer has no one to hand the work to, and who draws a piece is the person's to say.

**Why never build in its place.** That is the failure the cold-start test showed. A review can follow a build that lacked one, so the designer goes on without it. A design cannot follow a build without redoing it, so the agent waits.

### Alternatives considered

- **The hand-off after a first build, as the skill has it for a page that fails.** Rejected: the build's choices anchor the design, and a piece that passes its checks may never fail visibly, as in the cold-start test.
- **Binding a person drawing by hand too.** Rejected: the gap is an agent without the method, and a person judges their own design.

## Implications

- **No accepted record's text changes.** DEC-001, DEC-030, DEC-071 and DEC-083 stand as they are.
- **The work resting on it,** in this change once this record is accepted, or in a change built on it that lands no earlier: the first step of **the skill that guides building a piece**, which hands a trigger of point 1 to the designer before anything is built, its hand-off for a page that fails staying beside it; and **the capability's README**, for who designs a new piece.
- **Its changeset.** The skill's edit changes what an agent does in every project where the capability is installed, so its change declares that in a changeset. It changes no file a project holds, so it owes no migration (COR-010).
