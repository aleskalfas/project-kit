---
id: DEC-010
title: A piece's design is approved before its code where the piece adds structure, and a Feature's structure is sketched before its Tasks
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** where a piece of work adds a module or a building block that other code will share, or grows a file close to the floor's size limit, the people and agents that the project names for the step approve its structure before its code is written. A Feature's structure is sketched and approved the same way before its Tasks start. Where the build command starts the builders, it first runs the builder for the design alone, under rules that let it edit no code, decides from the structure the builder declares whether the step applies, and checks the code against that structure at the hand-back. Where no command starts the builders, the step holds only by the builder's instructions and the review's block, which sees a skipped step only once its code is written. An agent's asked change binds only where it cites a line the builder reads before it builds; any other is advice. Work already under way when a project takes the step goes on as before. A review also blocks on a comment a change adds that restates the code or tells its history.

Say a builder takes a Task to add a CSV export to a reporting tool. The build command first runs it for the design alone. Its short design puts a new module beside the JSON exporter, behind the interface the command already calls. A new module triggers the step, so the design is posted on the Task. The architect, the project's default reviewer of designs, approves it, and the build runs and writes the code. Halfway through, the builder finds that both exporters need one quoting helper. A shared building block triggers the step again, so the builder stops, revises the structure and has it approved before going on. A later fix to the JSON exporter's dates changes one line in a file near its size limit. It adds no module and grows no file, so it skips the step: its design run goes straight on into the build, and the reviewers judge its design with the diff.

## Context

The development process frames each piece of work in a short design, which names the code it reuses, its modules, their boundaries, which way their dependencies point, any pattern and why, and the trade-offs ([software-engineering:DEC-006-development-process] point 4, [software-engineering:DEC-008-senior-engineer-method] point 1). The reviewers read that design beside the diff, once the code is written. A structure judged wrong there costs the code built on it. project-kit#2658 found files of thousands of lines doing many jobs, each grown one reviewed diff at a time: each builder saw one issue, each review one diff, and nothing looked at how the pieces fit.

[software-engineering:DEC-009-structure-lines-block] holds structure at the diff: the floor refuses duplicated code, a review blocks on the second job it names, and no change adds work to code already doing several jobs, while a change that only fixes or edits work already there passes (point 3). It considered structure left advisory with designs reviewed before code, and found that drift also enters through diffs no design showed. A review of the design before code is the other half: it judges the structure while it costs nothing to change. The floor already refuses to let a file over its size limit grow ([software-engineering:DEC-005-floor-of-checks], "A change that grows a file already over its limit").

The development process is carried by the software-engineer's definition and a loaded rule, never by a process definition on the process substrate (DEC-006 point 10). An adopting trip planner ran a ladder of steps on the substrate, with a stored run receipt, and gave it up within four days. Nothing consulted that ladder, so leaving it cost nothing, and its gate for screen designs never fired (DEC-006, Context). The substrate's engine reads a subject's position from reality on every check and stores none ([pkit:COR-033] point P3), and each gate is a committed predicate, or an authorisation that an authority other than the gated actor produced (P4).

Project-management's build command starts a fresh builder for each Task in a project with a topology of seats, under rules of the run's own that deny what is the seat's work, and ends each run with a result or a question ([project-management:DEC-063-task-builder] points 4 and 5). A project with no topology builds as before, and may run the command by hand (DEC-063 point 1). The architect, the core's architectural custodian, is advisory: it never refuses a proposal alone, and making it a gate is a decision of its own ([pkit:COR-024]). A reviewer may block on a judgement it names, against a line that a document the builder reads before it builds marks as blocking, never against its own preference, and the builder may contest it to the person who authorises the merge ([project-management:DEC-091-judged-blocks] points 1 and 2).

The general page of good practice holds that no comment restates what the code does or tells its history, as an advisory line ([software-engineering:DEC-007-page-of-good-practice] point 3). Both of project-kit#2658's readings found such comments.

## Decision

**A piece of work whose change adds a module or a shared building block, or grows a file near the floor's size limit, has the structure of its short design approved before its code is written, and a Feature whose work changes code has a short structure sketch approved before its Tasks start. The steps are a process definition the engine holds, each naming a role a project binds to its participants, and each gate passing only once every participant the step requires approved that exact text; an agent participant's asked change binds only where it cites a line the builder reads before it builds. Where the build command starts the builder, it runs the builder first for the design alone, decides the triggers from the structure declared, and checks the code against it at the hand-back; elsewhere the step holds by the builder's instructions and the review's block. Work begun before a project takes the step goes on without it. A review blocks on a comment a change adds that restates the code or tells its history.**

### 1. What the change does triggers a piece's design step

A piece of work's design is approved before its code where its change does any of these:

- **Adds a module** of the project's code, its tests' modules aside.
- **Adds a shared building block:** a function, a type or a module that code in two or more modules is to call.
- **Grows a file near the floor's size limit:** adds to the lines of a file the floor measures that, at the change's base, stands at four fifths of its limit for a file's lines or more ([software-engineering:DEC-005-floor-of-checks] point 1). A file grows where its measured value at the change exceeds its value at the base, as the floor measures it (DEC-005 point 7). A project may set another share. A file already over its limit the floor refuses to grow, and the split that lets it grow adds a module, which triggers the step.

Every other piece is judged with its diff, its short design read beside it, as before.

- **What the change does decides, never the kind of work.** A fix or an edit inside existing code that adds no module and no shared building block, and grows no file near its limit, skips the step, however large the file it changes, as DEC-009 point 3 lets such a change pass. A fix that turns out to need a new module or a shared building block, or to grow such a file, stops, writes its design and has it approved before going on.
- **Found while building.** A builder that finds its piece triggers the step beyond the structure it declared (point 6) stops there, revises its design and has it approved before it goes on. The code it wrote waits with it.
- **One piece at a time.** A design covers one piece of work, or one Feature (point 2), never the whole system up front. Only a foundation's records come before that ([project-management:DEC-060-foundation-before-slices]).

### 2. A Feature's structure is sketched before its Tasks

- **The sketch** names the modules the Feature's work touches, what it adds, and how it fits the architecture the project's records decide, in a few lines.
- **Before slicing.** Whoever plans the Feature's Tasks writes its sketch first, and slices the Tasks once the sketch is approved. Slicing writes no code, so the engine holds the step where code would begin: no Task of the Feature starts its build until the sketch is approved.
- **Which Features.** Each Feature whose work changes the project's code, save a foundation's: its accepted records and its walking skeleton settle its structure (DEC-060 point 2). A Feature that adds nothing new says so in a line. A Feature begun before the project took the step goes on without a sketch (point 10).
- **A Task's own step still holds.** A piece of an approved Feature that triggers point 1 has its design approved too.

### 3. What is approved is one exact text

- **The structure, not the whole design.** The step approves the structure part of the piece's short design, as DEC-006 point 4 lists it, or the Feature's sketch. Each criterion's test and path stay for the reviewers of the change.
- **Exact.** An approval names the text it approves, by a digest of it. Any change to the text is a new text, which the step approves afresh. An approval of one text never approves another.
- **The change carries it.** The change's description carries the structure as it was approved. A builder that finds it must depart from it stops, revises it, and has the revision approved before going on, as point 1 has a trigger found while building.

### 4. The steps are a process definition, each naming a role

- **On the engine.** software-engineering ships the design step and the sketch step as a process definition on the substrate (COR-033). Its subjects are the pieces of work and the Features, as the work tracker keys them. The engine reads each from reality on every check: the structure the piece declared (point 6), the floor's measures at the change's base, the text posted for approval and the approvals of that text, and, at the hand-back, the change's diff. Nothing is stored between checks.
- **Each gate a committed predicate.** A gate passes once every participant the step's role requires approved the exact text (point 3), or asked of it only changes that bind nothing (point 5), or the person ruled for the builder in their place. Each approval is an authorisation that a participant, never the builder, produced (COR-033 point P4). Where every clone works under one account, an approval's author does not prove who approved, so like the guard of [project-management:DEC-035-instance-ownership], this catches mistakes and is no security boundary.
- **Roles, never agents.** The design step names the role of *design reviewer*, and the sketch step the role of *sketch reviewer*. No step names an agent or a person.

### 5. A project binds each role to its participants

- **The binding is the project's.** software-engineering accepts, as a data point ([pkit:COR-052], [pkit:COR-053]), the participants of each role. The project fills it. Where it does not, each role is bound to the architect.
- **A participant** is an agent the project deploys, or a person the project names. A role may bind more than one, and the gate requires each.
- **A participant may hold a condition,** under which alone it takes part: a committed predicate over the text and its piece or Feature, such as one that holds where a design touches authorisation, for the security reviewer. A participant with no condition takes part in every step of its role.
- **An agent participant** is started on a brief the capability writes: the text, the piece's or the Feature's criteria, the conventions corpus, the pages of good practice, the accepted records the piece rests on, and the form its verdict takes. It answers *approved*, or *changes asked*, naming each change and why. No participant's definition changes for the step.
- **An agent's change asked binds only where it cites a line.** It binds where it cites a line that the conventions corpus or a page of good practice marks as blocking, or a point of an accepted record, an architecture record among them, and names what in the text breaks it, as DEC-091 point 1 has a judged block do. Any other change asked is advice: it binds nothing, a verdict that asks only such changes counts toward the gate as an approval, and the advice rides into the build's brief, for the builder to weigh and the reviewers to read with the diff.
- **A person participant** approves or asks for changes by their own word, posted at their word.
- **The builder answers a change asked that binds.** It revises the text, which goes back to every participant, or contests an agent's change asked to the person who authorises the merge, with its reason, as it contests a judged block (DEC-091 points 2 to 4). A ruling for the builder stands in for that participant's approval of that text.
- **The architect stays advisory.** What binds in its verdict is the line it cites, which the builder read before it built and whose owner chose to make it binding, as a reviewer's judged block binds by its line. On its own judgement the architect can only advise, so the step makes it no gate in COR-024's sense.

### 6. Where the build command starts the builder, the step holds by construction

- **A design run first.** For each build of a Task, the build command first runs the builder for the design alone, under run rules that deny it any edit to the project's code (DEC-063 point 4). The run ends with the short design, whose structure names, in fields the engine reads, the modules it adds, the shared building blocks it adds and the files it grows.
- **The triggers, from the structure declared.** The engine decides point 1's triggers from those fields, with the floor's measures at the base for each file the structure grows. Where none triggers, the build run starts at once, with the structure in its brief. Where one does, the structure is posted on the Task for approval, and the build run starts once the gate passes, with the approved text in its brief.
- **Checked at the hand-back.** Before it hands a build back, the command checks the diff against the structure declared. A module added, or a file near its limit grown, that the structure does not name ends the run as a design, its code kept, and the revised structure meets the triggers again. A shared building block the structure leaves out is no measure the engine reads, so the `code-reviewer` finds it (point 7).
- **At each step a build takes.** The command asks the engine before it starts a design run or a build run, before it resumes one and before it hands one back. It refuses to go on while a gate holds, and says which.
- **What this holds, and what it does not.** No code is written before a structure is declared, and none is handed back that departs from what the engine can measure of it. A structure the builder leaves out of its declaration is caught at the hand-back, after its code is written: the declaration is the builder's, and nothing reads the code it has not yet written.
- **Who starts the agent participants.** Whoever runs the build's seat, or the session that dispatches the builder where the project has no topology, has each agent participant review the text, as it asks for a change's reviews (DEC-063 point 8). No builder starts one.
- **What is project-management's.** The build command, the design run, its rules and its ending, the hand-back's check, where the text, the approvals and a contest are posted, and how a design run that needs a spike (DEC-006 point 3) gets one are project-management's to decide, in a companion record this record rests on. This record decides what the step requires, never how project-management carries it out.

### 7. The code follows the approved structure, and the review checks it

The `code-reviewer` blocks where, in what the change owns ([software-engineering:DEC-002-code-review-panel] point 3), on a change under the step (point 10):

- **No approved design.** The diff does what point 1 names, and the engine reports no approval of the structure the change's description carries. A block names the module added, the shared building block and the modules that call it, or the file near its limit that grew.
- **A departure.** The diff adds a module, a shared building block, or a dependency between modules, that the approved structure does not hold. A block names it.

Each compares the diff with a text, so each is an objective failure, as DEC-002 point 3 blocks on.

### 8. A comment the change adds that restates the code or tells its history blocks

- **The page's line becomes `[block]`.** The general page's line that no comment restates what the code does or tells its history is marked `[block]`, under DEC-009 point 2's test: both of project-kit#2658's readings found such comments, and a reviewer can name each on the diff.
- **What the change owns.** Only a comment the change adds. A docstring that says what a public interface is for falls under the page's line on what a comment is for, never this one.
- **A block names the comment,** with the code it restates or the history it tells, such as an earlier state of the code, the change that made it or a date. Where seeing it takes a reading, it is a judged block, in DEC-091's form, which the builder may contest.
- **What tools hold stays with the floor.** A rule on comments that a tool of a language's floor holds, such as code left commented out, is the floor's ([software-engineering:DEC-005-floor-of-checks] point 1), and the page keeps its line only for the languages whose floor does not (DEC-007 point 1).

### 9. Where no command starts the builder, the step is an instruction and a review's block

- **In a project with no topology,** which builds as before and may run the build command by hand (DEC-063 point 1), nothing runs a design run or checks a hand-back unless someone runs the command. There the step holds only by the software-engineer's definition, which has it write a triggering design and hand it to whoever started it before it writes code, and by the `code-reviewer`'s block on a change with no approved design (point 7). A builder that skips the step is caught at review, its code written. The work tracker keys the subjects and holds the posted texts and the approvals, and the engine answers whoever asks it.
- **Without a capability that tracks the work,** nothing keys a piece or holds an approval, so the engine has nothing to read and no command asks it. The step is then the software-engineer's instruction alone: it writes a triggering design and hands it to whoever started it before it writes code, and the reviewers judge the design with the diff. With no approval to find, point 7's block on a missing one does not apply. software-engineering requires project-management today, so this holds only where that requirement is loosened, such as once pull requests move to a capability of their own (project-kit#3719).
- **Lasting, not a stage.** Each case holds for as long as the project builds that way. The step holds by construction only where a command starts the builders (point 6).

### 10. Work begun before a project takes the step goes on without it

- **A piece** is under the step only where the commit that brought the step's process definition into the project is an ancestor of its change's first commit of its own. A build already under way when the project takes the step, a bug fix's among them, goes on to its hand-back and its review as before, its design judged with its diff.
- **A Feature** is under the sketch step only where none of its Tasks has a change begun before the step, as the first bullet reads one. Once a project has the step, no Task of a new Feature starts before its sketch, so this lets through only Features begun before it.
- **Read, never stored.** The engine and the `code-reviewer` read both from the repository and the work tracker on every check.

## Rationale

**Why approve a design before code.** A structure judged at the diff is judged after the code is built on it, and moving it then costs the code. Before code, it costs a few lines. DEC-009 catches drift that enters through diffs, and this step catches it where a design makes it, so neither alone has to catch all of it.

**Why what the change does triggers it.** Each approval costs a round and a wait, so it is asked only where a piece decides structure: a new module, a building block other code will lean on, or growth in a file close to its limit, where project-kit#2658's large files grew. A change that only edits such a file grows nothing and decides no structure, so it passes, as DEC-009 point 3 lets it; a trigger on any change that touched such a file would hold up nearly every fix in a project whose files run to thousands of lines. A file already over its limit the floor refuses to grow, so the step adds nothing there. The kind of work does not tell, since a fix can turn out to need a module. The share for a file near its limit is a default, since only the project knows how fast its files grow.

**Why a sketch for a Feature.** A Feature's Tasks are sliced and built apart, so each piece sees only its own structure. A sketch of how they fit, approved before slicing, is the one place their structure is judged together, and it stays to one Feature. Design up front beyond that would decide what the pieces have not yet taught (DEC-006 point 2).

**Why a design run, and where the step holds.** An instruction leaves the step to the builder that would skip it, and DEC-063 rejected an instruction for the same reason. Before code there is no diff, so an engine that read the triggers from the diff would see one only once the code it should have preceded was written. A run that can edit no code makes the builder declare its structure before any code exists, and the check at the hand-back holds the code to what the engine can measure of it. The trip planner's ladder, and its gate for screen designs, were consulted by nothing, so the gate never fired and the ladder was left at no cost. Here the command that starts the builder runs the design first at every build, so the step is consulted at each one, and the triggers are read from the structure declared, never from the builder's sense of what kind of work it holds. The engine stores no position, only reads the declared structure, the posted text and its approvals, so nothing goes stale as the trip planner's receipt did. One step is held, never a ladder. Where no command starts the builders, nothing can run a design first, so the step rests on the instruction and on the `code-reviewer`'s block, which sees a skipped step only once its code is written. This record says so rather than promise more.

**Why one exact text.** An approval of one structure says nothing of another. A digest lets the engine check that the structure the change carries is the one approved, so no revised design rides an earlier approval.

**Why roles bound by the project.** Who should judge a structure differs between projects and between designs: the architect for most, a person where the project wants one, the security reviewer for a design that touches authorisation. A step that named an agent would bind every project to it. Conditions on participants follow DEC-032's reviewers, which a pull request's classification and diff require.

**Why an agent's change asked binds only by a line it cites.** COR-024 keeps the architect advisory, and DEC-002 point 3 keeps a veto on taste out of the gate. A change asked that the builder can only comply with, or appeal to the person, is a refusal, whatever the appeal. A change asked that cites a line the builder read before it built rests on that line's owner's choice, as a judged block does (DEC-091, "Why never the reviewer's own definition"), and the builder may still contest it to the person. Any other change asked is the agent's own reading, so it advises and never binds, and the builder meets it in its brief. An approval still needs a participant other than the builder, and the person keeps the last word.

**Why the brief, not the participants' definitions.** A participant may be any deployed agent, the architect a core one. A brief written by the capability lets any agent review a design without its definition learning the step, as DEC-063's builder needs nothing from the capability's files.

**Why the review checks the code against the approved structure.** An approved structure that the code leaves is no approval of the code. Comparing the diff with the approved text is objective, so it blocks without a judgement.

**Why a comment that restates the code blocks.** An agent reads the code itself, so a comment that restates it tells nothing, and turns false when the code changes; history lives in the commits (DEC-007, "Why strict comments"). Both readings found such comments, and the fix costs a deleted line. Seeing such a comment may take a reading, so the line blocks though its break is not always objective, as DEC-009 let the structural lines block; that overturns DEC-002 point 3, DEC-007 point 1, DEC-008 point 5 and DEC-009 point 2 in part, for this line. Where a reading is needed, the builder may contest, so a disputed comment costs the person a ruling, not a forced change.

**Why work already begun goes on.** Taking the step on would otherwise stop every build under way, bug fixes among them, at its resume or its hand-back, and every Feature already sliced at its next Task, for a design nobody was asked for when the work began. Read from the repository and the tracker, the cut-over stores nothing, and it closes itself: no new work begins outside it.

**The cost.** A piece that triggers the step waits for its approvals before its code, and a Feature for its sketch. Each build runs a design run first, triggering or not. The participants spend a review on each, and each contest costs the person a ruling. Where no command starts the builders, in every project with no topology of seats, the project that authors this record among them, the step holds only by the builder's definition and the review, and a skipped step costs the code written past it.

### Alternatives considered

- **A design approved before every piece.** Rejected: a bug fix decides no structure, and every piece would wait a round.
- **Designs judged only with the diff.** Not taken alone: the structure is then judged after code is built on it.
- **The trigger set by the kind of work,** such as every Feature's Task and no bug's. Rejected: a fix can need a module, and a Task may add none.
- **The trigger on any change that touches a file near its limit.** Rejected: a one-line fix in a large file would wait on an approval, though it decides no structure.
- **A design of the whole system up front.** Rejected, as DEC-006 point 2 rejects it.
- **The step as an instruction in the builder's definition.** Rejected where a command starts the builder, as "Why a design run" says. Elsewhere it is what holds the step, with the review's block.
- **The engine reading the triggers from the diff alone.** Rejected: before code there is no diff, so it sees a trigger only once the code is written.
- **The design in a file of its own.** Rejected, as DEC-006 rejects it: another place where choices are decided out of the records' sight.
- **A fixed participant, such as the architect.** Rejected: projects differ in who should judge.
- **Every change an agent participant asks binding, the builder free to contest it.** Rejected: an appeal does not turn a refusal into advice, and with the architect as the default participant that is the gate COR-024 leaves to a decision of its own.
- **The role filled by the person by default, the architect's advice attached.** Not taken: every triggering piece would wait on the person, while a change asked that cites a line binds by a choice the project already made.
- **The architect made a gate in core.** Not taken here: it is a core decision, and COR-024 waits for recurrence to show advice is not enough.
- **Every Feature and build under way held until its sketch and design are approved.** Rejected: taking the step on would stop work already under way, bug fixes among it.
- **A check at the landing as the backstop** ([project-management:DEC-089-landing-checks-slot]). Not taken: such a check needs no network, and the approvals live in the work tracker. The `code-reviewer`'s block holds that place.
- **Comments left advisory.** Not taken: both readings found them, and an advisory finding reaches no one ([project-management:DEC-091-judged-blocks], Rationale).

## Implications

- **This record rests on a companion project-management record,** which decides how the build command consults a capability's steps (point 6): the point through which a capability gives the build command its steps, the design run, its rules and its ending, the check at the hand-back, how a design run that needs a spike gets one, where the text, the approvals, a contest and a ruling are posted on the Task, and how planning writes a Feature's sketch before slicing. This record is accepted no earlier than it, and it cites this record.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5):
  - **[software-engineering:DEC-006-development-process]** takes a *Partially superseded by DEC-010* line. It names as overturned: point 10's "no process definition on the process substrate", for the design steps; point 2's "All else is designed piece by piece (point 4)" and the bold decision's "nothing is designed up front beyond a foundation", for a Feature's sketch; the Rationale's "a process on the substrate would track a second position for work the tracker already tracks", for the design steps; and the Alternatives' "a gate that waits for a screen's design", not taken there, for the design step. Each passage stays as it stood. Point 4, a refinement: where a piece triggers this record's step, the structure part of its short design is approved before code, and the description carries the approved text.
  - **[software-engineering:DEC-002-code-review-panel]** folds DEC-010 into its *Partially superseded* line. That line names as overturned point 3's "only on objective failures of the change", for a judged block on the comment line (point 8). Point 3 stays as it stood. Each a refinement: point 1 puts reading the diff against the approved structure, and against this record's triggers, in the `code-reviewer`'s remit; point 3 counts point 7's blocks among the objective failures it blocks on.
  - **[software-engineering:DEC-007-page-of-good-practice]** folds DEC-010 into its *Partially superseded* line. That line names as overturned point 1's "*advisory* where judging it takes judgement", for the comment line. Point 1 stays as it stood.
  - **[software-engineering:DEC-008-senior-engineer-method]** folds DEC-010 into its *Partially superseded* line. That line names as overturned point 5's "A blocking line enters only on evidence, where its break is objective on a diff", for the comment line. Point 5 stays as it stood.
  - **[software-engineering:DEC-009-structure-lines-block]** takes a *Partially superseded by DEC-010* line. It names as overturned point 2's "The page's other lines keep their marks", for the comment line, which becomes `[block]` under point 2's own test. Point 2 stays as it stood.
  - **[software-engineering:DEC-003-purpose]:** its list of how each part works gains a bullet: a piece that adds structure has its design approved before code, and a Feature its sketch, by participants the project binds.
- **Tasks the coordinator files under project-kit#3629,** each citing this record and declaring its changeset:
  - the process definition of the two steps and its predicates, the cut-over of point 10 among them, with the participants' data point and its default;
  - the command that starts an agent participant on its brief and posts its verdict, telling a change asked that cites a line from advice;
  - the software-engineer's definition: in a design run it ends with its structure, its fields filled; it stops on a trigger or a departure found while building; it answers or contests a change asked that binds and weighs the advice in its brief; and where no command runs a design run, it frames a triggering design and hands it over before it writes code;
  - the `code-reviewer`'s definition, for point 7;
  - the general page's comment line, for point 8, its changeset saying the review gate gets stricter for adopters;
  - software-engineering's README and user guide;
  - software-engineering's analysis: the steps of building a piece of work from its short design to its landing (UC-114), and glossary terms for the design step, the design run, the structure sketch and a participant;
  - the companion project-management record, and its build in the build command, as part of DEC-063's build, project-kit#2287.
- **The architect's definition does not change:** the brief carries the review and the form of its verdict (point 5).
- **Not decided here:** how often whole modules are read, and by whom (project-kit#3712); the format of the brief, of a verdict and of the declared structure's fields, which the Tasks that build the command and the process definition decide.
- **No measure yet:** whether the step pays, and whether it fires where the trip planner's gate never did, is for the measure project-kit#3629 asks for.
- **No migration:** no file a project owns changes, the participants' point needs no filler, and the cut-over (point 10) is read from the repository and the tracker, so taking the step on stops no work under way. The process definition's changeset says so.
