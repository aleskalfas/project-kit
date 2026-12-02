---
id: DEC-006
title: Each piece of work is framed, given a harness before its implementation, built against it and landed
status: proposed
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** every piece of work that software-engineering's builder takes climbs four steps. It is framed with a short design, which says what the work adds and which real paths its test will run. It gets a harness, an automated test that runs those paths end to end, written and seen failing before any of the implementation. It is built against that harness, to the project's conventions and, where they are silent, to software-engineering's page of good practice. And it is done once the harness passes at the head that merges and the change has been reviewed and merged through project-management's commands. Only the second step is strict: no implementation before its harness. Choices that bind beyond the piece go to the records and the conventions corpus, which a person accepts, never to a third place. A person who wants the code explained asks for an explanation built from the current code, never a comment kept in it.

## Context

software-engineering makes an agent write a project's code to the project's conventions ([software-engineering:DEC-001-producer-agent-and-conventions-seam]), reviews it before it merges ([software-engineering:DEC-002-code-review-panel]), and holds it to a floor of checks that tools run ([software-engineering:DEC-005-floor-of-checks]). Nothing says how a piece of work goes from its first idea to its merge: when its tests are written, what they must run, and when the work counts as done. An adopting project that wrote about 13,500 lines through 202 builder runs, with no conventions named, showed what follows: each builder saw one issue, each review read one diff, and nothing looked past either (project-kit#2658).

One adopting project, a trip planner, decided such a process for itself, in three records of its own copy of software-engineering, and built them on 7 and 8 July 2026:

- **A verification harness:** each unit of functionality ships an automated end-to-end test of its real production paths. It is done once a run receipt, fingerprinted against the code, is fresh, and a reviewer other than its builder has recorded that the test is substantive.
- **A ladder per unit,** `frame → harness → implement → verified`, as a keyed process on the core process substrate, with the harness before the implementation as its one strict order, discipline presets, and the development foundation as its entry floor, with no person's sign-off.
- **A design gate:** a unit with screens waits, at `implement`, for its screens' design.

Its use from then until 19 August 2026, its last commit, shows what held:

- **Testing the real paths held as practice.** Each of the four pieces of work built on 8 to 11 July came with a test that drove its real code, and so did the exporters and the transport model built after them, which kept no unit's files. The rule reached the builder through its agent's definition, which the project rewrote to carry it. Whether each test was written before its code, the squashed history does not show.
- **The reviews of the harness were substantive.** Three verdicts read the tests against the production code. They told a double at the edge of the system from a double of the code under test, confirmed that negative cases fail for real defects, and named gaps. Each approved, and none asked for a change.

And what did not:

- **The process on the substrate was given up within four days.** One unit of the four had a descriptor and a receipt, three had verdicts and no descriptor, and none had all three, so no unit ever reached `verified`. The work after 11 July wrote no descriptor, receipt or verdict at all, and the project's main application never started a unit.
- **The stored receipt went stale the day it was written.** The next change to its files, the same day, left it describing code that no longer existed, and nothing refreshed it.
- **The parts that answered no use went unused:** the discipline presets stayed at their default, the design gate's kickoff never fired for the application, and the conventions corpus the foundation was to establish was put off and never written.
- **A test can pass and check nothing.** The project found self-tests whose failures never failed the test runner, so a broken test passed.

The records of this project also bear on the process. [project-management:DEC-060-foundation-before-slices] has a person accept the records of a foundation's architectural choices before its walking skeleton, and [software-engineering:DEC-004-skeleton-conventions-in-corpus] has a person accept the conventions the skeleton writes into the corpus. The trip planner's foundation needed no person's sign-off, so it is not taken up. project-management already opens a change's pull request, runs its reviewers' gate and lands it. And pull requests are to leave project-management for a capability of their own (project-kit#3719), so a process written in project-management's terms would have to be rewritten then.

## Decision

**Each piece of work climbs four steps: it is framed with a short design, given a harness that runs its real paths, implemented against that harness to the project's standard, and landed through project-management's review and merge. The harness comes before any of the implementation, the one strict order. Choices that bind beyond the piece go only to the records and the conventions corpus, and done means the harness passes at the head that merges, which is reviewed and merged.**

### 1. A piece of work, and where it meets project-management today

- **A piece of work** is the smallest work that lands as one change and that a person can take as done: it adds, changes or removes one behaviour, or tidies code without changing any. The *builder* is whoever builds it: the software-engineer, or a person.
- **Its change** is the set of commits that carries it to the default branch, with a *description* that says why and how. The *head* is the change's last commit.
- **Where it meets project-management today.** A piece of work is a Task ([project-management:DEC-004-six-level-hierarchy]), its change the one pull request that closes it ([project-management:DEC-040-multi-pr-work-decline-partial-increment]), and the change's description that pull request's body ([project-management:DEC-013-branch-and-pr-conventions], its "PR body"). The process adds no issue state, label or gate. Where pull requests leave project-management, only this point's mapping changes.

### 2. Four steps, and one strict order

The steps are **frame**, **harness**, **implement** and **land**. The harness comes before any of the implementation: no code of the piece's own behaviour is written before its harness runs and fails for that behaviour (point 4). Every other step may be gone back to: implementing may widen the harness or change the design, and the description is brought up to date before the change is reviewed.

### 3. Frame: a short design, and one home for each choice

- **What the short design holds:** what the piece of work adds or changes, and for whom; the *real paths* its harness will run, each from the entry point a user or a caller uses, such as a command, an endpoint, a public function or a screen, through the project's own code to the effect the piece promises, the error paths among them; and the code it expects to touch.
- **Where it is written:** in the change's description, the design where the description says why and how, and the paths where it says how the change is tested. So the reviewers read it beside the diff, and it lands with the change ([project-management:DEC-013-branch-and-pr-conventions], its "PR body").
- **One home for each choice.** The short design holds only what binds nothing beyond its piece of work. A choice that later work builds on starts with its record, and no work rests on it until a person accepts the record (COR-065 point 3):
  - **An architectural choice** goes to an architecture record, which the architect writes where the project deploys it, and the builder otherwise ([project-management:DEC-060-foundation-before-slices] point 2, COR-025).
  - **A convention** goes to the conventions corpus. The software-engineer writes an entry there only for a walking skeleton (DEC-004). Elsewhere it never invents one, and names the missing convention in its hand-off for the person (DEC-001 point 5).
  - Nothing else holds such a choice: no design document of its own, no file beside the code, and no comment in it.

### 4. Harness: the real paths, run before the implementation

- **The harness** is the automated test, or the tests, that run the real paths the short design names, end to end. A *double* stands in only for what lies outside the project's own code, such as another service, the network or the clock. The project's own code that a path runs is never replaced by a double.
- **Before the implementation, and seen failing.** The builder writes the harness first and runs it. It must fail for the behaviour the piece adds or changes, which shows that it can fail. For a fix, it reproduces the fault. A harness that passes before the implementation exists checks nothing the piece adds.
- **The change's commits show the order.** The harness is committed before the first commit of the implementation. Nothing checks the order: the builder keeps it, and the commits show it to whoever reads them.
- **A piece that adds or changes no behaviour,** such as a tidying of code, a document or a setting, writes no harness of its own. Its description says so, with the reason, and the tests that already cover the code it touches pass at its head as at its base.

### 5. Implement: built against the harness, to the project's standard

- **Against the harness.** The builder builds the implementation until the harness passes, running it as it goes, with the tests of what it changed and the floor's check (RS-SWE-001, DEC-005).
- **To the project's standard.** The implementation follows the project's conventions corpus (DEC-001). Where the project's own conventions are silent, the standard is the page of good practice that software-engineering ships, which says what leaving the code a piece touches in order means; its content, and how it reaches the builder and the reviewers, are for the record of project-kit#3628 to decide. Until that page ships, DEC-001 point 5 stands. The reviewers judge against the same text the builder followed.
- **The code it touches is left in order,** to that standard, within the piece of work: the work's budget includes it.

### 6. Land: passing at the head that merges, reviewed and merged

- **Done** means three things: the harness passes at the head that merges, the change's reviewers have approved that head, and the change is merged.
- **Passing at the head.** The builder runs the harness at its last commit, and again in each fix round. Where the project's gate runs the tests on each change, its run at the head counts too. Nothing about a run is stored: a run says only what it ran on, and the next commit asks again.
- **Reviewed and merged through project-management's commands.** The change is opened, reviewed by the reviewers project-management's gate requires, and landed by its landing command, as for any change ([project-management:DEC-028-agent-as-approver-paths], [project-management:DEC-032-conditional-reviewer-requirements]). software-engineering adds no command, gate or verdict of its own to them.
- **The harness is reviewed with the code.** The `code-reviewer` reads the harness against the paths the short design names. A path the description names that the harness does not run, or a path whose code the harness replaces with a double, is a false statement of the change, and blocks, as DEC-002 point 3 has it. Whether the harness covers enough beyond those paths, and a change that names no harness and no reason for having none, are advisory. No reviewer apart from the panel records a verdict on the harness.

### 7. A new project or component starts from project-management's foundation

A new project or component, or work whose pieces would share a choice nothing settles, starts from the foundation [project-management:DEC-060-foundation-before-slices] decides. This process adds no second one. Its walking skeleton is a piece of work like any other, whose harness is the first of the project or component. A person accepts the foundation's records, and the conventions the skeleton writes into the corpus, as DEC-060 point 2 and DEC-004 point 3 decide.

### 8. How the process reaches the builder and the reviewers

- **The builder** follows it through the software-engineer's definition, which states the four steps as its order of work and cites this record.
- **The reviewers** judge it through their own definitions: the `code-reviewer`'s states what point 6 has it read in the harness.
- **A person who builds** reads it in the capability's user guide.
- **Nothing else carries it:** no process definition on the process substrate, no skill, no loaded rule and no command.

### 9. Explanations of the code are built from the current code

The code keeps only the comments its conventions allow, so an explanation for a person is not kept in it.

- **An explanation of the code** is generated when a person asks for one, by an agent that reads the code as it stands, and is not stored.
- **Documentation of an interface** is generated from the code's types and signatures, and the short docstrings the conventions allow, into the project's documentation. It is rebuilt from the code, never edited by hand, and never kept as comments in the code.

## Rationale

**Why the harness before the implementation, and only that order.** A piece of work whose test is written after its code is tested against what the code does, not against what the piece was meant to do, and code that was never run is reported as done. Written first, the harness tests the intent, and running it as the code grows is how the builder knows the code works. A test of the real paths is the part the trip planner kept on every piece of work, after it had given up the rest. Strictness elsewhere would make the process a sequence of phases, while a design that implementing corrects is how the design gets right.

**Why seen failing.** A test that cannot fail passes whatever the code does. The trip planner found self-tests whose failures never failed its runner. A harness run before the behaviour exists, and failing for it, has shown it can fail, at no cost beyond one run.

**Why the real paths, with doubles only outside the project's own code.** A test that replaces the code under test with a double tests the double. The trip planner's reviews drew this same line, between a double at the edge of the system and a double of the system itself, and drew it from the code alone, so a reviewer can check it.

**Why the short design goes in the change's description.** It frames the work for the builder, and lets the reviewers judge the harness against the paths it names. The description already says why and how, is read beside the diff, and lands with the change, so the design needs no place of its own. A design document of its own would be a third home for choices, where those that bind beyond the piece would be decided out of the records' and the corpus's sight.

**Why nothing about a run is stored.** The trip planner's receipt went stale the day it was written, and no later work refreshed one. A stored run states a fact the head can be asked for, and every way the two differ is a way to judge a change wrongly, as the floor of checks found for its base (DEC-005). The builder's run, the gate's run and the review all come at the head that merges.

**Why no reviewer of its own for the harness.** The trip planner's separate verdict was substantive, but each of its three verdicts approved, none asked for a change, and the review stopped with the rest of the process. The panel already reviews each change that touches code, and the line it would draw is one the `code-reviewer` can draw in the same reading. A second reviewer would add a run to every change for a judgement that has not yet blocked one.

**Why project-management's commands, and the process in its own words.** project-management already opens, gates and lands a change, so a second mechanism would duplicate it and could disagree with it. Written in terms of a piece of work and its change, the process names project-management in one place, point 1, so it holds when pull requests move (project-kit#3719).

**Why the agent's definition, and not the process substrate.** The trip planner carried the same process in both. The ladder on the substrate asked for a descriptor, a receipt and a verdict on disk for each unit, and was given up within four days. The rule in its agent's definition went on being followed on every later piece of work. A process on the substrate would also track a second position for a subject whose state project-management's issue lifecycle already tracks.

**Why not a skill or a rule.** A skill is read when it is invoked, while a builder started on a Task reads its own definition. A loaded rule would bind every session of every project that installs the capability, a person's one-line fix among them, before a measure shows the process pays (project-kit#3708 asks for one).

**Why explanations are built from the code.** A comment that explains code drifts from it, since nothing checks the two agree, and an agent reads the code itself. An explanation generated when asked is from the code as it stands, and interface documentation rebuilt from types and signatures cannot say what the code does not.

**The cost.** Each piece of work writes its test before its code, and some pieces take longer for it. The order is kept by the builder and shown by the commits, and nothing holds it. A review blocks only where the harness contradicts the description, so a thin harness that runs the paths it names passes. And a person who builds follows the process only by reading the user guide.

### Alternatives considered

- **The trip planner's ladder on the process substrate.** Rejected, as "Why the agent's definition" says.
- **A stored run receipt, fingerprinted against the code.** Rejected, as "Why nothing about a run is stored" says.
- **A cross-authority verdict on each harness, by a reviewer of its own.** Not taken, as "Why no reviewer of its own" says. It can be taken up where a measure shows the panel misses harnesses that check nothing.
- **Discipline presets, such as RUP and TDD, a project composes.** Not taken: the trip planner's stayed at their default, and the one order this record makes strict holds under each.
- **A gate that waits for a screen's design.** Not taken: it fired for none of the application's screens, and this project ships no capability for screen design.
- **A foundation with no person's sign-off,** established by the builder as the first piece's entry floor. Rejected: DEC-060 and DEC-004 keep acceptance with a person, and this record adds no second foundation.
- **The short design in a file of its own, or in the Task's body.** Rejected: a file of its own is a third home for choices, and the Task's body says what the work is, written by whoever filed it, before the builder frames it.
- **A missing harness, with no reason given, blocks the merge.** Not taken: it would make the process a requirement of every change that touches code, a person's among them, before a measure shows it pays.

## Implications

- **The edits this record names,** made in its change once it is accepted. Accepting this record accepts them (COR-066 point 5):
  - **[software-engineering:DEC-001-producer-agent-and-conventions-seam] point 3** says the agent's body also holds the development process this record decides, which is no coding opinion, beside its role, its contract to read the conventions first, its boundary with the checkers and its place among the reviewers. It takes a pointer to this record.
  - **[software-engineering:DEC-002-code-review-panel] point 1** says that the `code-reviewer`'s remit includes reading a change's harness against the paths its short design names, as this record's point 6 has it. It takes a pointer to this record.
  - **[software-engineering:DEC-003-purpose]** lists, among how each part works, that each piece of work an agent of the capability builds climbs the development process this record decides.
- **Texts changed in the Tasks that build this record,** none of them a record:
  - **The software-engineer's definition** states the four steps as its order of work, the short design in its hand-off for the change's description, the harness written and seen failing before the implementation, and that it stores no run. It cites this record.
  - **The `code-reviewer`'s definition** reads the harness against the short design, and says what blocks and what is advisory, as point 6 has it.
  - **The software-engineering README** describes the process, its vocabulary and where it meets project-management, and **the capability's user guide** gives it as a person's task, how to get an explanation of the code among it.
  - **The capability's package metadata** says in its description that it carries the development process.
  - **software-engineering's analysis** gains the use case this process calls for, to be written: building a piece of work harness first, from its short design to its merge. Its glossary defines a piece of work, its short design, its real paths and its harness. UC-001 stays as it is.
- **Not decided here:**
  - **How a build started by project-management's build command carries the short design** to whoever opens the pull request: the builder's result names none ([project-management:DEC-063-task-builder] point 5), so the builder puts it in its account of the work until project-management decides otherwise.
  - **The page of good practice** is project-kit#3628's: its content, its rule on comments, and how it reaches the builder and the reviewers.
  - **When a design is judged before code, and how often whole modules are read,** are for the records of project-kit#3629, which use this record's vocabulary.
  - **A tool that builds interface documentation** for a language is the choice of that language's capability, or of the project.
- **No measure yet.** Whether the process pays is for the measure project-kit#3708 asks for, which compares builds that follow it with builds that do not.
- **Surface change:** each Task that changes an agent's definition declares its own changeset for software-engineering. This record ships nothing.
- **No migration.** The process adds no file, command or state to a project.
