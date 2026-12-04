---
id: DEC-010
title: A piece's design is approved before its code where the piece adds structure, and a Feature's structure is sketched before its Tasks
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** where a piece of work adds a module or a building block that other code will share, or touches a file close to the floor's size limit, its builder writes the structure part of its short design, and stops. The people and agents that the project names for the step approve that structure before any code is written. A Feature's structure is sketched and approved the same way before its Tasks start. The process engine holds these steps, and the command that starts a builder asks it before going on, so no builder can skip a step by forgetting it. A review also blocks on a comment a change adds that restates the code or tells its history.

Say a builder takes a Task to add a CSV export to a reporting tool. Its short design puts a new module beside the JSON exporter, behind the interface the command already calls. A new module triggers the step, so the build stops and the design is posted on the Task. The architect, the project's default reviewer of designs, approves it, and the build resumes and writes the code. Halfway through, the builder finds that both exporters need one quoting helper. A shared building block triggers the step again, so the builder stops, revises the structure and has it approved before going on. A later fix to the JSON exporter's dates adds no module and touches no large file, so it skips the step, and the reviewers judge its design with the diff.

## Context

The development process frames each piece of work in a short design, which names the code it reuses, its modules, their boundaries, which way their dependencies point, any pattern and why, and the trade-offs ([software-engineering:DEC-006-development-process] point 4, [software-engineering:DEC-008-senior-engineer-method] point 1). The reviewers read that design beside the diff, once the code is written. A structure judged wrong there costs the code built on it. project-kit#2658 found files of thousands of lines doing many jobs, each grown one reviewed diff at a time: each builder saw one issue, each review one diff, and nothing looked at how the pieces fit.

[software-engineering:DEC-009-structure-lines-block] holds structure at the diff: the floor refuses duplicated code, a review blocks on the second job it names, and no change adds work to code already doing several jobs. It considered structure left advisory with designs reviewed before code, and found that drift also enters through diffs no design showed. A review of the design before code is the other half: it judges the structure while it costs nothing to change.

The development process is carried by the software-engineer's definition and a loaded rule, never by a process definition on the process substrate (DEC-006 point 10). An adopting trip planner ran a ladder of steps on the substrate, with a stored run receipt, and gave it up within four days. Nothing consulted that ladder, so leaving it cost nothing. The substrate's engine reads a subject's position from reality on every check and stores none ([pkit:COR-033] point P3), and each gate is a committed predicate, or an authorisation that an authority other than the gated actor produced (P4).

Project-management's build command starts a fresh builder for each Task in a project with a topology of seats, and ends each run with a result or a question ([project-management:DEC-063-task-builder] point 5). The architect, the core's architectural custodian, is advisory: it never refuses a proposal alone ([pkit:COR-024]). A reviewer may block on a judgement it names, and the builder may contest it to the person who authorises the merge ([project-management:DEC-091-judged-blocks]).

The general page of good practice holds that no comment restates what the code does or tells its history, as an advisory line ([software-engineering:DEC-007-page-of-good-practice] point 3). Both of project-kit#2658's readings found such comments.

## Decision

**A piece of work whose change adds a module or a shared building block, or touches a file near the floor's size limit, has the structure of its short design approved before its code is written, and a Feature whose work changes code has a short structure sketch approved before its Tasks start. The steps are a process definition the engine holds, each naming a role a project binds to its participants, and each gate passing only once every participant the step requires approved that exact text. A review blocks on a comment a change adds that restates the code or tells its history.**

### 1. What the change does triggers a piece's design step

A piece of work's design is approved before its code where its change does any of these:

- **Adds a module** of the project's code, its tests' modules aside.
- **Adds a shared building block:** a function, a type or a module that code in two or more modules is to call.
- **Touches a file near the floor's size limit:** a file the floor measures, at the change's base, at four fifths of its limit for a file's lines or more ([software-engineering:DEC-005-floor-of-checks] point 1). A project may set another share.

Every other piece is judged with its diff, its short design read beside it, as before.

- **What the change does decides, never the kind of work.** A bug fix inside existing code skips the step. A fix that turns out to need a new module, a shared building block or a large restructuring stops, writes its design and has it approved before going on.
- **Found while building.** A builder that finds its piece triggers the step only once code is written stops there, writes its design and has it approved before it goes on. The code it wrote waits with it.
- **One piece at a time.** A design covers one piece of work, or one Feature (point 2), never the whole system up front. Only a foundation's records come before that ([project-management:DEC-060-foundation-before-slices]).

### 2. A Feature's structure is sketched before its Tasks

- **The sketch** names the modules the Feature's work touches, what it adds, and how it fits the architecture the project's records decide, in a few lines.
- **Before slicing.** Whoever plans the Feature's Tasks writes its sketch first, and slices the Tasks once the sketch is approved. Slicing writes no code, so the engine holds the step where code would begin: no Task of the Feature starts its build until the sketch is approved.
- **Which Features.** Each Feature whose work changes the project's code, save a foundation's: its accepted records and its walking skeleton settle its structure (DEC-060 point 2). A Feature that adds nothing new says so in a line.
- **A Task's own step still holds.** A piece of an approved Feature that triggers point 1 has its design approved too.

### 3. What is approved is one exact text

- **The structure, not the whole design.** The step approves the structure part of the piece's short design, as DEC-006 point 4 lists it, or the Feature's sketch. Each criterion's test and path stay for the reviewers of the change.
- **Exact.** An approval names the text it approves, by a digest of it. Any change to the text is a new text, which the step approves afresh. An approval of one text never approves another.
- **The change carries it.** The change's description carries the structure as it was approved. A builder that finds it must depart from it stops, revises it, and has the revision approved before going on, as point 1 has a trigger found while building.

### 4. The steps are a process definition, each naming a role

- **On the engine.** software-engineering ships the design step and the sketch step as a process definition on the substrate (COR-033). Its subjects are the pieces of work and the Features, as the work tracker keys them. The engine reads each from reality on every check: the text posted for approval, the approvals of that text, and the change's diff and the floor's measures for point 1's triggers. Nothing is stored between checks.
- **Each gate a committed predicate.** A gate passes once every participant the step's role requires approved the exact text (point 3), or the person ruled for the builder in their place (point 5). Each approval is an authorisation that a participant, never the builder, produced (COR-033 point P4). Where every clone works under one account, an approval's author does not prove who approved, so like the guard of [project-management:DEC-035-instance-ownership], this catches mistakes and is no security boundary.
- **Roles, never agents.** The design step names the role of *design reviewer*, and the sketch step the role of *sketch reviewer*. No step names an agent or a person.

### 5. A project binds each role to its participants

- **The binding is the project's.** software-engineering accepts, as a data point ([pkit:COR-052], [pkit:COR-053]), the participants of each role. The project fills it. Where it does not, each role is bound to the architect.
- **A participant** is an agent the project deploys, or a person the project names. A role may bind more than one, and the gate requires each.
- **A participant may hold a condition,** under which alone it takes part: a committed predicate over the text and its piece or Feature, such as one that holds where a design touches authorisation, for the security reviewer. A participant with no condition takes part in every step of its role.
- **An agent participant** is started on a brief the capability writes: the text, the piece's or the Feature's criteria, the conventions corpus and the pages of good practice, and the form its verdict takes. It answers *approved*, or *changes asked*, naming each change and why. No participant's definition changes for the step.
- **A person participant** approves or asks for changes by their own word, posted at their word.
- **The builder answers a change asked.** It revises the text, which goes back to every participant, or contests the change asked to the person who authorises the merge, with its reason, as it contests a judged block (DEC-091 points 2 to 4). A ruling for the builder stands in for that participant's approval of that text. So no agent refuses a design alone, and the architect stays advisory, as COR-024 keeps it: a project that binds the role to it has its advice answered, and the person decides where the builder disagrees.

### 6. The build command consults the engine

- **At each step a build takes.** The build command asks the engine before it starts a Task's build, before it resumes one, and before it hands one back. It refuses to go on while a gate holds, and says which.
- **A design ends a run.** A builder whose piece triggers point 1 ends its run with its design, as it ends one with a question. The design is posted on the Task for approval, and the build resumes once the gate passes, with the approved text in its brief.
- **Code past a trigger.** A run that comes back with code that triggers point 1, and no approved design, ends as a design, its code kept, rather than handed back.
- **Who starts the agent participants.** Whoever runs the build's seat, or the session that dispatches the builder where the project has no topology, has each agent participant review the text, as it asks for a change's reviews (DEC-063 point 8). No builder starts one.
- **What is project-management's.** The build command, its endings, and where the text, the approvals and a contest are posted are project-management's to decide, in a companion record this record rests on. This record decides what the step requires, never how project-management carries it out.

### 7. The code follows the approved structure, and the review checks it

The `code-reviewer` blocks where, in what the change owns ([software-engineering:DEC-002-code-review-panel] point 3):

- **No approved design.** The diff does what point 1 names, and the engine reports no approval of the structure the change's description carries. A block names the module added, the shared building block and the modules that call it, or the file near its limit.
- **A departure.** The diff adds a module, or a dependency between modules, that the approved structure does not hold. A block names it.

Each compares the diff with a text, so each is an objective failure, as DEC-002 point 3 blocks on.

### 8. A comment the change adds that restates the code or tells its history blocks

- **The page's line becomes `[block]`.** The general page's line that no comment restates what the code does or tells its history is marked `[block]`, under DEC-009 point 2's test: both of project-kit#2658's readings found such comments, and a reviewer can name each on the diff.
- **What the change owns.** Only a comment the change adds. A docstring that says what a public interface is for falls under the page's line on what a comment is for, never this one.
- **A block names the comment,** with the code it restates or the history it tells, such as an earlier state of the code, the change that made it or a date. Where seeing it takes a reading, it is a judged block, in DEC-091's form, which the builder may contest.
- **What tools hold stays with the floor.** A rule on comments that a tool of a language's floor holds, such as code left commented out, is the floor's ([software-engineering:DEC-005-floor-of-checks] point 1), and the page keeps its line only for the languages whose floor does not (DEC-007 point 1).

### 9. With project-management and without it

- **With project-management,** the work tracker keys the subjects, holds the posted texts and the approvals, and its build command consults the engine (point 6). In a project with no topology, which may build with no build command (DEC-063 point 1), the builder's definition and the `code-reviewer`'s block (point 7) hold the step, and the engine answers whoever asks it.
- **Without a capability that tracks the work,** nothing keys a piece, holds an approval or starts a builder, so the engine has nothing to read and no command asks it. The step is then the software-engineer's instruction alone: it writes a triggering design and hands it to whoever started it before it writes code, and the reviewers judge the design with the diff. software-engineering requires project-management today, so this holds only where that requirement is loosened, such as once pull requests move to a capability of their own (project-kit#3719).

## Rationale

**Why approve a design before code.** A structure judged at the diff is judged after the code is built on it, and moving it then costs the code. Before code, it costs a few lines. DEC-009 catches drift that enters through diffs, and this step catches it where a design makes it, so neither alone has to catch all of it.

**Why what the change does triggers it.** Each approval costs a round and a wait, so it is asked only where a piece decides structure: a new module, a building block other code will lean on, or growth in a file close to its limit, where project-kit#2658's large files grew. A bug fix inside existing code decides none, and the kind of work does not tell, since a fix can turn out to need a module. The share for a file near its limit is a default, since only the project knows how fast its files grow.

**Why a sketch for a Feature.** A Feature's Tasks are sliced and built apart, so each piece sees only its own structure. A sketch of how they fit, approved before slicing, is the one place their structure is judged together, and it stays to one Feature. Design up front beyond that would decide what the pieces have not yet taught (DEC-006 point 2).

**Why on the engine, and not an instruction.** An instruction leaves the step to the builder that would skip it, and DEC-063 rejected an instruction for the same reason. The trip planner's ladder was given up because nothing consulted it. Here the command that starts the builder asks the engine before every step a build takes, so leaving the step out stops the build where everyone sees it. The engine stores no position, only reads the posted text and its approvals, so nothing goes stale as the trip planner's receipt did. One step is held, never a ladder.

**Why one exact text.** An approval of one structure says nothing of another. A digest lets the engine check that the structure the change carries is the one approved, so no revised design rides an earlier approval.

**Why roles bound by the project.** Who should judge a structure differs between projects and between designs: the architect for most, a person where the project wants one, the security reviewer for a design that touches authorisation. A step that named an agent would bind every project to it. Conditions on participants follow DEC-032's reviewers, which a pull request's classification and diff require.

**Why the person settles a contested change.** The architect is advisory (COR-024), so its asked change never binds alone. The builder answers it or contests it, and the person who authorises the merge rules, as for a judged block. The person keeps the last word, and an approval still needs a participant other than the builder.

**Why the brief, not the participants' definitions.** A participant may be any deployed agent, the architect a core one. A brief written by the capability lets any agent review a design without its definition learning the step, as DEC-063's builder needs nothing from the capability's files.

**Why the review checks the code against the approved structure.** An approved structure that the code leaves is no approval of the code. Comparing the diff with the approved text is objective, so it blocks without a judgement.

**Why a comment that restates the code blocks.** An agent reads the code itself, so a comment that restates it tells nothing, and turns false when the code changes; history lives in the commits (DEC-007, "Why strict comments"). Both readings found such comments, and the fix costs a deleted line. Where a reading is needed, the builder may contest, so a disputed comment costs the person a ruling, not a forced change.

**The cost.** A piece that triggers the step waits for its approvals before its code, and a Feature for its sketch. The participants spend a review on each, and each contest costs the person a ruling. Until project-management's companion record is built, the step holds only through the builder's definition and the review.

### Alternatives considered

- **A design approved before every piece.** Rejected: a bug fix decides no structure, and every piece would wait a round.
- **Designs judged only with the diff.** Not taken alone: the structure is then judged after code is built on it.
- **The trigger set by the kind of work,** such as every Feature's Task and no bug's. Rejected: a fix can need a module, and a Task may add none.
- **A design of the whole system up front.** Rejected, as DEC-006 point 2 rejects it.
- **The step as an instruction in the builder's definition.** Rejected, as "Why on the engine" says.
- **The design in a file of its own.** Rejected, as DEC-006 rejects it: another place where choices are decided out of the records' sight.
- **A fixed participant, such as the architect.** Rejected: projects differ in who should judge.
- **The architect's asked change binding.** Rejected: COR-024 keeps the architect advisory, and a gate for it is a core decision.
- **A check at the landing as the backstop** ([project-management:DEC-089-landing-checks-slot]). Not taken: such a check needs no network, and the approvals live in the work tracker. The `code-reviewer`'s block holds that place.
- **Comments left advisory.** Not taken: both readings found them, and an advisory finding reaches no one ([project-management:DEC-091-judged-blocks], Rationale).

## Implications

- **This record rests on a companion project-management record,** which decides how the build command consults a capability's steps (point 6): the point through which a capability gives the build command its steps, the run that ends with a design, where the text, the approvals, a contest and a ruling are posted on the Task, and how planning writes a Feature's sketch before slicing. This record is accepted no earlier than it, and it cites this record.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5):
  - **[software-engineering:DEC-006-development-process]** takes a *Partially superseded by DEC-010* line. It names as overturned: point 10's "no process definition on the process substrate", for the design steps; point 2's "All else is designed piece by piece (point 4)" and the bold decision's "nothing is designed up front beyond a foundation", for a Feature's sketch; and the Rationale's "a process on the substrate would track a second position for work the tracker already tracks", for the design steps. Each passage stays as it stood. Point 4, a refinement: where a piece triggers this record's step, the structure part of its short design is approved before code, and the description carries the approved text.
  - **[software-engineering:DEC-002-code-review-panel],** each a refinement: point 1 puts reading the diff against the approved structure, and against this record's triggers, in the `code-reviewer`'s remit; point 3 counts point 7's blocks among the objective failures it blocks on.
  - **[software-engineering:DEC-003-purpose]:** its list of how each part works gains a bullet: a piece that adds structure has its design approved before code, and a Feature its sketch, by participants the project binds.
- **Tasks the coordinator files under project-kit#3629,** each citing this record and declaring its changeset:
  - the process definition of the two steps and its predicates, with the participants' data point and its default;
  - the command that starts an agent participant on its brief and posts its verdict;
  - the software-engineer's definition: it stops after framing a triggering design, stops again on a trigger or a departure found while building, and answers or contests a change asked;
  - the `code-reviewer`'s definition, for point 7;
  - the general page's comment line, for point 8, its changeset saying the review gate gets stricter for adopters;
  - software-engineering's README and user guide;
  - software-engineering's analysis: the steps of building a piece of work from its short design to its landing (UC-114), and glossary terms for the design step, the structure sketch and a participant;
  - the companion project-management record, and its build in the build command, as part of DEC-063's build, project-kit#2287.
- **The architect's definition does not change:** the brief carries the review (point 5).
- **Not decided here:** how often whole modules are read, and by whom (project-kit#3712); the format of the brief and of a verdict, which the Task that builds the command decides.
- **No measure yet:** whether the step pays is for the measure project-kit#3629 asks for.
- **No migration:** no file a project owns changes, and the participants' point needs no filler.
