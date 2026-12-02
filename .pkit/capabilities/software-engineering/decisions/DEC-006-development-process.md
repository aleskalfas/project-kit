---
id: DEC-006
title: Each piece of work is framed, given a harness before its implementation, built against it and landed
status: proposed
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** every piece of work that software-engineering's builder takes climbs four steps. It is framed with a short design, which maps each thing the piece promises a user or a caller to a real path through the code, and says where the new code goes. It gets a harness, an automated test that runs those paths, and that test must fail against the code as it stood before the piece. It is built against that harness to the project's conventions, then tidied while the harness keeps passing. And it is done once the harness passes on the code that lands and the change has been reviewed. This record makes one order strict, the harness before the code it tests, and a later record may add others. The code reviewer blocks a change where a promised behaviour has no path in the harness, where the harness stands in for the project's own code, or where code changes with neither a harness nor a reason for having none. Choices that bind beyond the piece are decided only in the records and the conventions corpus, which a person accepts.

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

- **The process on the substrate was given up within four days.** One unit of the four had a descriptor and a receipt, three had verdicts and no descriptor, and none had all three, so no unit ever reached `verified`. The work after 11 July wrote no descriptor, receipt or verdict at all, and the project's main application never started a unit. One reading is that the ladder asked more on disk of each unit than the unit was worth. The project's own note of 31 July reads it otherwise: the connectors that were to start the application's units were missing, one designed and never built, the other built and never fired.
- **The stored receipt went stale the day it was written.** The next change to its files, the same day, left it describing code that no longer existed, and nothing refreshed it.
- **The parts that answered no use went unused:** the discipline presets stayed at their default, the design gate's kickoff never fired for the application, and the conventions corpus the foundation was to establish was put off and never written.
- **A test can pass and check nothing.** The project found self-tests whose failures never failed the test runner, so a broken test passed.

The records of this project also bear on the process. [project-management:DEC-060-foundation-before-slices] has a person accept the records of a foundation's architectural choices before its walking skeleton, and [software-engineering:DEC-004-skeleton-conventions-in-corpus] has a person accept the conventions the skeleton writes into the corpus. The trip planner's foundation needed no person's sign-off, so it is not taken up. project-management already opens a change's pull request, runs its reviewers' gate and lands it. And pull requests are to leave project-management for a capability of their own (project-kit#3719), so a process written in project-management's terms would have to be rewritten then.

## Decision

**Each piece of work climbs four steps. It is framed with a short design that maps its criteria to the real paths a harness will run, given that harness, implemented against it to the project's standard, and landed once the harness passes at the head that lands and the change is reviewed. Each test the change adds or changes must fail against the code at the change's base, under the command the project's gate runs. This record makes that order strict, and a later record may add others. A choice that binds beyond the piece is decided only in the records and the conventions corpus.**

### 1. A piece of work, and where it meets project-management today

- **A piece of work** is the smallest work that lands as one change and that a person can take as done: it adds, changes or removes one behaviour, or tidies code without changing any. The *builder* is whoever builds it: the software-engineer, or a person.
- **Its criteria** say what it promises, each something a person can check. A criterion *names a behaviour* where it says what the software does for a user or a caller.
- **Its change** is the set of commits that carries it to the default branch, with a *description* that says why and how. The *base* is the commit the change starts from, and the *head* its last commit. The *gate's command* is the command the project's gate runs the tests with.
- **Where it meets project-management today:**
  - A piece of work is a Task ([project-management:DEC-004-six-level-hierarchy]), and its criteria are the Task's acceptance criteria. Its change is the one pull request that closes it ([project-management:DEC-040-multi-pr-work-decline-partial-increment]), and the change's description is that pull request's body ([project-management:DEC-013-branch-and-pr-conventions], its "PR body"). A pull request that closes several Tasks carries several pieces of work (point 7).
  - The build brief that project-management's build command writes holds the Task's acceptance criteria word for word ([project-management:DEC-063-task-builder] point 3). So a build that command starts keeps the criteria the review checks the harness against. The builder's result names the criteria it meets (DEC-063 point 5), and with each it names the paths that show it, and how the harness ended at the base and at the head.
  - Where the harness cannot run where the build runs, the builder asks an environment question ([project-management:DEC-063-task-builder] point 6).
  - A change lands as any change does: opened as a pull request, reviewed by the reviewers project-management's merge gate requires, and merged by its landing command ([project-management:DEC-028-agent-as-approver-paths], [project-management:DEC-032-conditional-reviewer-requirements]). software-engineering adds no command, gate or verdict to them, and the process adds no issue state or label. A project may add a reviewer of its own to the gate through the socket DEC-032 decides.
  - Under the build command, the reviewers run unconfined in the seat's clone ([project-management:DEC-063-task-builder] point 4). A reviewer there does not run a build's code to see the harness fail at the base, and judges from the builder's report.
  - A foundation is the one [project-management:DEC-060-foundation-before-slices] decides: accepted records of the shared architectural choices, then a walking skeleton. The architect writes those records where the project deploys it, and the builder otherwise (DEC-060 point 2).
  - Where pull requests leave project-management (project-kit#3719), only this point's mapping changes.

### 2. Four steps, and the order this record makes strict

- **The steps** are **frame**, **harness**, **implement** and **land**.
- **One strict order.** No code of the piece's own behaviour is written before its harness runs and fails for that behaviour (point 4). This record makes that order strict, and a later record may add others.
- **Every other step may be gone back to.** Implementing may widen the harness or change the design, and the description is brought up to date before the change is reviewed.
- **The riskiest path first.** Within a piece, the builder frames and harnesses first the path it is least sure it can build.
- **A spike, where the behaviour is not yet known.** Where the builder cannot yet say what a path must do, or whether it can be built, such as whether a library does what the piece needs, it may first write a spike: code that answers that one question. The spike produces the answer, written into the short design, or into a record where it settles a choice beyond the piece (point 3). Its code is not kept: no commit of the change carries it, and the piece then starts at its harness.

### 3. Frame: a short design, and one home for each choice

- **What the short design holds:**
  - **What the piece adds or changes,** and for whom.
  - **Its paths.** For each criterion that names a behaviour, the real path or paths that show it. A *real path* runs from the entry point a user or a caller uses, such as a command, an endpoint, a public function or a screen, through the project's own code to the effect the criterion promises. The error paths are among them. The short design is the builder's mapping from criteria to paths, so it names every path the piece promises, and the harness runs each.
  - **The layer of each path's test:** end to end from the entry point, at the public interface of a component, or within one unit. End to end is the default for a new path. A lower layer is named with its reason, such as a component whose only callers are other code, or a rule within one unit whose many cases an end-to-end test would run slowly.
  - **Its structure:** where the new behaviour lives, which seam it extends, which abstraction it adds, if any, and the code it expects to touch.
- **Where it is written:** in the change's description, the design where the description says why and how, and the paths and their layers where it says how the change is tested. So the reviewers read it beside the diff, and it lands with the change.
- **One home for each choice.** The short design holds only what binds nothing beyond its piece of work. A choice that later work builds on starts with its record, and no work rests on it until a person accepts the record (COR-065 point 3):
  - **An architectural choice** goes to an architecture record (COR-025), written as point 1 says.
  - **A convention** goes to the conventions corpus. The software-engineer writes an entry there only for a walking skeleton (DEC-004). Elsewhere it never invents one, and names the missing convention in its hand-off for the person (DEC-001 point 5).
  - **Nothing else decides such a choice:** no design document of the piece's own, no file beside the code, and no comment in it. A document that describes or explores choices, such as an architecture document, a scratchpad note or an analysis, may describe one, and decides none.

### 4. Harness: the real paths, seen failing

- **The harness** is the automated test, or the tests, that run the paths the short design names, each at the layer it names.
- **What a double may stand in for.** A *double* stands in for something a path reaches. It may stand in only for what lies outside the project's own code:
  - **The outermost adapter** of the project's own code to something outside it, such as its client of another service, of the network or of the clock, may be doubled, so that the code within it runs.
  - **A sibling service** that the project builds and deploys apart counts as outside, and is doubled at its interface.
  - **Generated and vendored code** that a path runs counts as the project's own, and is not doubled.
  - **A call whose answer varies from run to run,** such as a call to a language model, is doubled at its outermost adapter with answers the test fixes. The harness checks what the project's code does with them. Whether the model's own answers serve the piece is an evaluation, not the harness's.
  - **The project's own code** that a path runs is never replaced by a double.
- **Seen failing, under the gate's command.** Each test the change adds or changes fails against the base's implementation, or against the head with the implementation reverted, when run under the gate's command. A test that fails only when run some other way, alone or by another runner, does not count, since the gate would never see it fail. For a fix, the failure reproduces the fault. This is the property the review judges. Writing the harness before the implementation is how the builder keeps it, and is the builder's practice.
- **Who runs it.** The builder runs the harness against the base under the gate's command, and reports in its hand-off, for the change's description, how each test ended. A reviewer may run it again where it may run the change's code (point 1).
- **Where it cannot run where the build runs,** such as a path that needs a device or a service the build cannot reach, the builder stops and asks, as an environment question where its builds ask one (point 1). It never weakens the harness to fit where it runs.

### 5. Implement: built against the harness, then restructured, to the project's standard

- **Against the harness.** The builder builds the implementation until the harness passes, running it as it goes, with the tests of what it changed and the floor's check (RS-SWE-001, DEC-005).
- **Then restructured.** Once the harness passes, the builder restructures the code the piece touches, with the harness passing after each step, and leaves that code in order. This is within the piece of work: the work's budget includes it.
- **To the project's standard.** The implementation follows the project's conventions corpus (DEC-001). Where the project's own conventions are silent, the standard is the page of good practice that software-engineering ships, which says what leaving code in order means; its content, and how it reaches the builder and the reviewers, are for the record of project-kit#3628 to decide. Until that page ships, DEC-001 point 5 stands. The reviewers judge against the same text the builder followed.

### 6. Land: passing at the head, and reviewed

- **Done** means three things: the harness passes at the head that lands, the change's reviewers have approved that head, and the change has landed.
- **Passing at the head.** The builder runs the harness at its last commit, and again in each fix round. Where the project's gate runs the tests on each change, its run at the head counts too. Nothing about a run is stored: a run says only what it ran on, and the next commit asks again.
- **The harness is reviewed with the code.** The `code-reviewer` reads the harness against the criteria and the short design. Each of these is a failure of the change, and blocks, as DEC-002 point 3 has it:
  - a criterion that names a behaviour, with no path in the harness;
  - a path the description names that the harness does not run;
  - a harness that replaces with a double the project's own code a path runs (point 4);
  - a run, the builder's reported or the reviewer's own, that shows a test the change adds or changes passing against the base;
  - a change that touches code and gives neither a harness nor a reason for having none. A reason may be short, such as "covered by the existing test X" or "a tidying that changes no behaviour".
- **Advisory:** whether the harness covers enough beyond its paths, a double at the edge drawn elsewhere than the reviewer would draw it, a layer below end to end whose reason is thin, a description that reports no run at the base where the reviewer cannot run one, and the order of the commits.
- **No reviewer apart from the change's own reviewers** records a verdict on the harness.

### 7. Changes of other kinds

- **A change that changes no behaviour,** such as a tidying of code, a document, or a setting that changes nothing a user or caller sees, writes no harness of its own. Its description says so, with the reason, and the tests that already cover the code it touches pass at its head as at its base.
- **A setting that changes behaviour** is a change of behaviour, and its harness runs the path under the setting.
- **A dependency's upgrade** changes no behaviour where nothing the project promises changes with it. Where the upgrade is taken for a behaviour, such as a fix or a feature the code starts to use, that behaviour has a harness.
- **A change of performance** promises a measure. Its harness checks a bound that does not vary from run to run, such as a count of queries or calls, and fails at the base. Where no such bound exists, the description gives the measure taken at the base and at the head, as its reason for having no harness.
- **Removing a behaviour.** The harness shows it gone: a test that the entry point refuses it, or no longer has its effect, which fails at the base. The tests of the removed behaviour go with it.
- **A change that carries several pieces of work** gives each its short design. Each piece's criteria map to paths, and the review judges each piece's.
- **A change that only brings together pieces of work already reviewed,** such as an integration branch brought into the default branch, carries no piece of its own. Its harness is the harnesses of the pieces it carries, which pass at its head, and no test of it is judged against its base.
- **A walking skeleton's rig,** the runner, fixtures and drivers its harness runs on, need not be seen failing, since it has no behaviour of its own. The skeleton's own paths do.

### 8. A new project or component starts from a foundation

A new project or component, or work whose pieces would share a choice nothing settles, starts from a foundation (point 1). This process adds no second one. Its walking skeleton is a piece of work like any other, whose harness is the first of the project or component. A person accepts the foundation's records, and the conventions the skeleton writes into the corpus, as DEC-004 point 3 decides.

### 9. How the process reaches the builder and the reviewers

- **This record is its one source.** Each text below cites it, and none restates it.
- **The builder** follows it through the software-engineer's definition, which cites this record and says what the builder's hand-off reports. Once accepted, the rule RS-SWE-002 of software-engineering's loaded rule set also has every agent that writes code changing behaviour, in a project where the capability is installed, write the test of the real path first and see it fail.
- **The reviewers** judge it through their own definitions: the `code-reviewer`'s cites point 6.
- **A person who builds** reads it in the capability's user guide, which walks one piece of work through it and cites this record.
- **Nothing else carries it:** no process definition on the process substrate, no skill and no command.

## Rationale

**Why the harness before the implementation, and that order strict.** Writing the test before the code is long-standing general practice, known as test-driven development. A piece of work whose test is written after its code is tested against what the code does, not against what the piece was meant to do, and code that was never run is reported as done. Written first, the harness tests the intent, and running it as the code grows is how the builder knows the code works. What the trip planner showed is that tests of the real paths held on every piece of work after the rest of its process was given up; its history does not show the order. Strictness elsewhere would make the process a sequence of phases, while a design that implementing corrects is how the design gets right. A later record may still make another order strict, such as a design judged before its code (project-kit#3629).

**Why a property, judged under the gate's command, rather than the order.** No reviewer can see the order: a squashed history hides it, as the trip planner's did, and commits can be arranged after the fact. Whether a test fails against the base is a fact anyone can check by running it. A test that has failed has shown it can fail. The trip planner's self-tests failed when read, and the runner passed them anyway, so only a failure under the command the gate runs counts.

**Why the criteria anchor the harness.** The paths alone are the builder's own choice, so a harness could run every path the builder named and miss what the piece was for. The criteria are written when the work is filed, by whoever filed it, and travel with the build. Anchored on them, the review checks the work that was asked for, and each criterion either has a path in the harness or it does not, which the reviewer can check by reading.

**Why the real paths, with doubles only outside the project's own code.** A test that replaces the code under test with a double tests the double. The trip planner's reviews drew this same line, between a double at the edge of the system and a double of the system itself, and drew it from the code alone, so a reviewer can check it. End to end is the default for a new path, since a new path is where the joins between parts are least proven. A lower layer stays open where it says more for less, with its reason stated.

**Why every change that touches code gives a harness or a reason.** A change that gives neither leaves the reviewer no claim to check. A reason costs one line, such as the name of the test that already covers it, so a person's one-line fix pays one line, while a change of behaviour with no test can no longer pass unremarked.

**Why the short design goes in the change's description.** It frames the work for the builder, and lets the reviewers judge the harness against the paths it names. The description already says why and how, is read beside the diff, and lands with the change, so the design needs no place of its own. Its structural part puts where the code goes before the reviewers, at the scale of one piece. A design document of its own would be another place where choices that bind beyond the piece could be decided, out of the records' and the corpus's sight.

**Why nothing about a run is stored.** The trip planner's receipt went stale the day it was written, and no later work refreshed one. A stored run states a fact the head can be asked for, and every way the two differ is a way to judge a change wrongly, as the floor of checks found for its base (DEC-005). The builder's run, the gate's run and the review all come at the head that lands.

**Why the `code-reviewer`, and no reviewer of its own for the harness.** The cost decides it. The `code-reviewer` already reads every change that touches code, and the harness and the code it runs are in the same diff. Reading the harness against the criteria adds a lens to a reading that happens anyway. A reviewer of its own would add a run to every such change, and read the same diff a second time, for checks one reading can make. The trip planner's separate verdict was substantive, but each of its three verdicts approved, and none asked for a change.

**Why the process in its own words.** project-management already opens, gates and lands a change, so a second mechanism would duplicate it and could disagree with it. Written in terms of a piece of work and its change, the process names project-management in one place, point 1, so it holds when pull requests move (project-kit#3719).

**Why the agent's definition and a loaded rule, and not the process substrate.** The trip planner carried the same process in both its agent's definition and the substrate. The ladder on the substrate asked for a descriptor, a receipt and a verdict on disk for each unit, and was given up within four days, whether for that cost or for the missing connectors its own note names. The rule in its agent's definition went on being followed on every later piece of work. A process on the substrate would also track a second position for a subject whose state project-management's issue lifecycle already tracks.

**Why a loaded rule, and so narrow.** The agent's definition reaches only the software-engineer. A session that writes code itself, a coordinator fixing a defect among them, never reads it, while a loaded rule reaches every session where the capability is installed. The rule binds only where an agent writes code that changes behaviour, so a document, a tidying or a review asks nothing of it, and it holds one line, since every session pays for each word it loads (COR-069). A skill is read only when it is invoked, so it reaches none of these.

**Why this is no coding opinion.** DEC-001 point 3 keeps the agent's definition free of coding opinions, so that the conventions corpus stays the one authority on how code is shaped, and so that a build with the corpus can be compared with one without it. This process says in what order a piece of work is done and what its test must run to count. It holds the same under any corpus, and asks nothing of names, modules, layout or comments, so it leaves both reasons whole. The line between what a double may and may not stand in for stays here, since it defines a real path and a reviewer must be able to check it from the code. How tests are written, such as which kind of double to use, how fixtures are laid out and how tests are named, is style, and stays with the corpus and the page of good practice (project-kit#3628).

**How it maps onto the Rational Unified Process.** Each principle of that process lives somewhere already:
- **Risk first.** Within a piece, the riskiest path is framed and harnessed first (point 2). Across pieces, the order is planning's. project-management's foundation puts the shared choices that carry most risk first (DEC-060). Whether its batch planning orders the remaining pieces riskiest first is project-management's to decide.
- **Architecture early.** The foundation's records and walking skeleton come before any slice (DEC-060), and each short design states its structure (point 3).
- **Iterations.** Within a piece, implementing goes back to the harness and the design (point 2). Across pieces, planning sets one piece after another.
- **Use-case driven.** The criteria say what a user or a caller gets, and the harness is anchored on them (point 3).

**The cost.** Each piece of work writes its test before its code, and some pieces take longer for it. The failure at the base is reported by the builder, and checked again only where a reviewer may run the change's code. A description that reports no such run passes with an advisory finding where the reviewer cannot run one. A review blocks only on what the harness and the criteria show, so a thin harness that runs every path its criteria call for passes. And a person who builds follows the process only by reading the user guide.

### Alternatives considered

- **The trip planner's ladder on the process substrate.** Rejected, as "Why the agent's definition and a loaded rule" says.
- **A stored run receipt, fingerprinted against the code.** Rejected, as "Why nothing about a run is stored" says.
- **The order shown by the change's commits, the harness committed first.** Rejected: nothing can check it, and a squashed history hides it.
- **A cross-authority verdict on each harness, by a reviewer of its own.** Not taken, as "Why the `code-reviewer`" says. A project may still add one through the gate's socket (point 1), and it can be taken up where a measure shows the panel misses harnesses that check nothing.
- **Every test end to end.** Not taken: a component whose callers are other code, or a rule with many cases, is tested better at a lower layer. End to end stays the default for a new path.
- **A missing harness blocks, whatever the reason.** Not taken: a tidying or a document has no behaviour to test, and a reason costs a line and leaves the reviewer a claim to check.
- **Discipline presets, such as RUP and TDD, a project composes.** Not taken: the trip planner's stayed at their default, and the order this record makes strict holds under each.
- **A gate that waits for a screen's design.** Not taken: it fired for none of the application's screens, and this project ships no capability for screen design.
- **A foundation with no person's sign-off,** established by the builder as the first piece's entry floor. Rejected: DEC-060 and DEC-004 keep acceptance with a person, and this record adds no second foundation.
- **The short design in a file of its own, or in the Task's body.** Rejected: a file of its own is another place where choices could be decided, and the Task's body says what the work is, written by whoever filed it, before the builder frames it.

## Implications

- **The edits this record names,** made in its change once it is accepted. Accepting this record accepts them (COR-066 point 5):
  - **[software-engineering:DEC-001-producer-agent-and-conventions-seam] point 3** says the agent's body also holds the development process this record decides, which is no coding opinion. Its rationale, "Why conventions-thin", says the process is the same with and without the corpus, so a comparison of the two still measures the corpus. Its Context needs no change, since its fourth fact concerns coding opinions alone.
  - **[software-engineering:DEC-002-code-review-panel] point 1** says that the `code-reviewer`'s remit includes reading a change's harness against its criteria and short design, as this record's point 6 has it. Its point 4 says that this reading is universal review knowledge, since it holds in any project, while the criteria, the paths and the gate's command are the change's and the project's own.
  - **[software-engineering:DEC-003-purpose]** states a third aim in its bold purpose: work that agents build is tested on its real paths. Its list of how each part works gains the development process this record decides, and its rationale speaks of the aims, not of two.
- **A rule a person accepts:** RS-SWE-002 of software-engineering's loaded rule set, proposed in this record's change and accepted with it. On its acceptance, in the same change, the set takes version 3.0.0, since a new accepted rule needs a new major (COR-051 point 7), and the budget of its loaded file rises from 241 words to 279, a raise the person authorises (COR-069). The loaded file then changes what every session in a project with the capability loads, so that change declares a changeset for software-engineering.
- **Texts changed in the Tasks that build this record,** none of them a record. Each cites this record and restates none of it (point 9):
  - **The software-engineer's definition** follows the process, and says what its hand-off reports: the short design, and how the harness ended at the base and at the head, or the reason for having none.
  - **The `code-reviewer`'s definition** reads the harness as point 6 has it.
  - **The software-engineering README** describes the process in brief and where it meets project-management, and **the capability's user guide** gives it as a person's task, with an example.
  - **The capability's package metadata** says in its description that it carries the development process.
  - **software-engineering's analysis** gains the use case this process calls for, to be written: building a piece of work harness first, from its short design to its landing. Its glossary defines a piece of work, its criteria, its short design, a real path and its harness. UC-001 stays as it is.
- **Not decided here:**
  - **How the code is explained to a person, and how interface documentation is built,** are for the page of good practice and its record, project-kit#3628.
  - **The page of good practice** is project-kit#3628's too: its content, its rule on comments, its style of tests, and how it reaches the builder and the reviewers.
  - **When a design is judged before code, and how often whole modules are read,** are for the records of project-kit#3629, which use this record's vocabulary.
  - **Whether planning orders pieces riskiest first** is project-management's to decide.
- **No measure yet.** Whether the process pays is for the measure project-kit#3708 asks for, which compares builds that follow it with builds that do not.
- **Surface change:** each Task that changes an agent's definition declares its own changeset for software-engineering, as does the change that accepts RS-SWE-002. This record ships nothing else.
- **No migration.** The process adds no file, command or state to a project.
