---
id: ADR-114
title: A pull request's run tests only what its change can reach, by a map main keeps
status: accepted
date: 2026-12-06
author: Aleš Kalfas <kalfas.ales@gmail.com>
deferred-builds:
  "8": "once the planted-fault proof of point 7 passes against maps that main's traced run recorded"
---

## Summary

**In plain terms:** on a pull request, CI runs only the tests its change can reach, and `main` runs them all.
- **The map.** A traced whole-suite run on each push to `main` records the files each test reaches.
- **The selection.** The base's selector keeps each test the map ties to a changed file, and every test the map does not know.
- **Run all on doubt.** The test setup, the backbone's code, a file the map cannot place, a red `main` and any doubt run everything.
- **Proven, then on, until a miss.** Planted faults prove the selector before it is on. A left-out test that fails on `main` twice turns it off again.

**What it buys, and what it costs.** On 30 pull requests the median selection held a sixth of the suite's time, so a 13 to 15 minute run takes 7 to 9. The tests a change cannot reach first run on `main` after it lands.

## Context

**What a full run costs.** A full run of `checks` runs in four parallel parts ([ADR-078](ADR-078-ci-suite-parallel-jobs.md)). Its two suite slices take 13 to 15 minutes on a slow runner, and most rounds of a landing wait on them ([ADR-067](ADR-067-answers-only-short-check.md)).

**Selection was rejected unmeasured.** ADR-078 judged that the shipped templates make nearly every slow test reach every shipped file.

**The measurement,** posted on #3845. The maintainer traced 8,285 of the suite's 31,881 tests, in every Python process they started. The 30 pull requests merged on 4 and 5 December were replayed against that map.
- **Files run, read or copied:** a median of 12% of suite time.
- **With every run-all case here:** about 17%, with 7 of the 30 running whole.
- **Counting the install's walk of `.pkit/`:** 42%.
- **A core file every template copies** reaches 42%, so ADR-078's ground holds only for such a file.

**Its limits.** Only Python was traced, and what a process did once was charged only to its first test. A quarter of the tests stood for the suite, by file, on a moving tree. It measured savings, not misses.

**Why an ADR.** It deploys the enforcement boundary ([ADR-019](ADR-019-enforcement-gate-mechanism-vs-boundary.md) point 2).

## Decision

**Once planted faults prove the selector, a pull request's full run runs only the tests its change can reach, by a map `main` records. Doubt runs the whole suite.**

### 1. A pull request's run tests what its change can reach

- **The selection.** Once selection is on, a pull request's full run runs each test its change places on the map (point 3). It also runs every test the map does not know. Any other test is *left out*.
- **The rest stands.** Every other line, the parallel parts and the short check keep their shape (ADR-078, ADR-067), save while `main` is red (point 4).

### 2. The map records what each test reaches

A test *reaches* a file when a process it starts does one of these:
- runs, reads or looks for the file, a look that finds nothing included
- lists the file's folder, the import system's listings included
- copies the file, through an adopter template or an install. An install's walk of folders it copies nothing from is no listing, since it changes no template.
- hands the file to a program the trace does not follow, such as git. Handed a folder, it reaches every file under it. Handed a script, it reaches the script's whole component.

What a process does once is charged to every test that needs it. A process the trace loses makes its test reach every file. Where the trace is blind, a run-all case, a wider charge or the proof of point 7 covers it. A workflow of its own traces the whole suite on each push to `main`. Only a whole, passing run writes a map, kept with the run, never in the tree.

### 3. The selection is computed once, from a map the selector trusts

- **The change** is every file that differs between the map's commit and the merge the run tests.
- **A changed or removed file** selects each test the map says reaches it.
- **An added or removed file** also selects each test that looked for its path, listed its folder or copied its folder's files. An unknown folder is placed by its nearest known one, short of the root. A rename is a removal and an addition.
- **The base's selector decides,** so a change to the selector, the map's format or the recorder cannot choose its own tests.
- **It trusts only** the newest map of a passing traced run on a push to `main` of this repository.
- **One job computes it,** once per run, for every part.

### 4. What runs the whole suite

Any one of these runs the whole suite on a pull request:
- **What sets up or runs the tests:** each `conftest.py` with the modules it imports, the test helpers, the suite's package files, and the test runner's configuration and plugins. So are the dependency manifest and lock, the aggregator, the workflow, the short check's decider, the recorder and the traced run's workflow.
- **An added file at a path of such a role:**
  - a configuration file the test runner reads, such as `pytest.ini`, `tox.ini` or `setup.cfg` at the root
  - a `conftest.py` in a folder of the suite, or between the suite and the root
  - a file the interpreter loads as it starts, such as `sitecustomize.py`, `usercustomize.py` or a `.pth` file
  - a file that pins the interpreter's or the tools' version, such as `.python-version`
- **The backbone's code.**
- **A file the map cannot place:** a changed file no test reaches, or an added file nothing places.
- **A file of a kind untraced programs or compiled code read from the tree,** such as a shell script, code node runs, git's own settings or a database file.
- **A red `main`:** the newest finished full run on a push to `main` failed. It also denies a round the short check.
- **Selection off:** before the switch of point 8 is on, or while a miss stands (point 9).
- **Any doubt about the map, the selection or the switch.** The build's tests pin how each doubt runs the whole suite.

The tests README says where the selector keeps these roles' paths.

### 5. `main`, the merge queue and the hook run the whole suite

A run on a push to `main` and a merge queue's run never select. The pre-push hook runs the aggregator whole, as before.

### 6. What a green `checks` says on a selected run

It says the tests the run kept passed, on the merge of this head with its base. The tests left out first run on `main` after the landing, or in the merge queue once it is on. This is the residual gap selection leaves, declared as [ADR-019](ADR-019-enforcement-gate-mechanism-vs-boundary.md) point 3 asks. A short check whose basis ran a selection inherits it.

### 7. Planted faults prove the selector

Selection is on only while the selector has passed a proof by planted faults.
- **Three recent merged changes at least:** one to a capability's script, one to a capability's library, one to a core file the templates copy.
- **Each placed as CI would have,** against the newest map made at or before its base. A change that would run whole is replaced.
- **A fault in each,** planted in a changed file, chosen before its selection is seen. The selection must hold a test that fails on it.
- **A gap is mended.** A fault no test catches is replaced. A fault the selection misses mends the map's making or the run-all cases, and the proof runs again.
- **CI's selector is proven,** unchanged, by a committed command run locally.
- **Proven again on change.** A change to the selector, its run-all cases, the recorder or the traced workflow turns selection off. A change sets it on anew once the proof passes again.

### 8. Selection is switched on once the proof passes

Selection is switched on once the proof of point 7 passes against maps that `main`'s traced run recorded. It waits on evidence not yet there: such maps, and three changes landed since the traced run began. A *switch* kept with the selector holds the choice, read from the base. The change that sets it on shows the proof's result. It explains each would-be miss of point 9 by what mended its gap, or why none was needed.

### 9. A miss on `main` turns selection off

- **A miss** is a test that fails in a full run on a push to `main`, and fails again when run once more. The landing's last full run on its pull request must have selected and left it out. A landing with no pull request, or whose last full run did not select, has no miss. Any other failure that cannot be judged counts as one.
- **It turns selection off** for every pull request. A change sets the switch on anew once the gap is mended and the proof passes again, even where nothing needed mending.
- **While off, runs report would-be misses.** A pull request's run still computes its selection, save where point 4 runs all for another reason. It runs every test, and names each failing test the selection would have left out. Such a *would-be miss* fails nothing.

### 10. Software-engineering's rule gains a case

Software-engineering's rule spares a builder the full suite only where a gate runs it before each landing. No project rule may loosen it ([COR-070](../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md)). So the rule gains a case, in words for any project: the full suite after each landing, and a narrower run before it. The maintainer accepts this case for every project with software-engineering installed.

## Rationale

**Why a trace, not line coverage.** Most of the suite's time is in tests that build templates, copy shipped trees and run git, often in processes they start. A trace of every process sees these. Charging what is done once only to the first test would select too few.

**Why the setup, the backbone, blind files and a red `main` run all.** The setup acts before any test, so the map charges it to none. The backbone already reaches 41% to 47% of the time. A file only untraced programs read has no reader the map can trust. A broken `main` should turn every pull request red, which brings the fix first.

**Why the base's selector and a trusted map.** A pull request must not judge its own run with its change (ADR-067 point 5). No person reviews the map, so only a passing traced run on `main` may write it.

**Why planted faults, and why a miss turns selection off.** The measurement shows what a selection saves, not what it misses, and a planted fault asks that directly. A miss shows a gap the next change may fall in. Running all meanwhile costs time, never coverage.

### Alternatives considered

- **Keep running every test.** Rejected: five sixths of a median run's suite time tests what its change cannot reach.
- **Select by line coverage,** as pytest-testmon does. Rejected: it sees neither the processes a test starts nor what a template copies.
- **A shadow phase** until 30 failing runs held their failing tests. Not taken: it takes some eleven days, and proves only the faults those changes made.

## Implications

- **Edits** follow acceptance, in this change ([COR-066](../../../.pkit/decisions/core/COR-066-accepted-before-landing.md) point 5).
- **Built now:** the recorder, the traced workflow, the selector with its run-all paths and switch, and the aggregator's selection input. So are the short check's denial on a red `main`, the reports of misses, the proof's command and the docs.
- **The build decides the mechanics:** how CI's jobs pass and check the selection, how a miss is found and run again, and how traced runs queue. It also decides what each summary says. Its tests pin each case of points 3, 4 and 9.
- **Switching it on is a deferred build,** point 8, claimed by an open issue from before acceptance ([COR-076](../../../.pkit/decisions/core/COR-076-deferred-builds-named.md) point 4). Until then the switch is off, so every run runs the whole suite.
- **Costs.** The traced run adds a whole suite's runner minutes to each landing.
- **The rule's edit.** Accepting this record accepts the rule's edit, its origin and both budgets' raises ([COR-051](../../../.pkit/decisions/core/COR-051-rule-sets.md) point 4). The edit ships under a `minor` software-engineering changeset, and the rest under a backbone `none` one. A loosened rule breaks no installed state, so no migration is due.
- **Revisit** if misses recur, if most runs run whole, or once the merge queue is on.

### Edits

- **ADR-078** gains this line at the top of its body, and its words stay beneath it:

  > **Partially superseded by [ADR-114](ADR-114-ci-test-selection.md).** A pull request's full run may run in its slices and remainder only the tests its change can reach. For such a run, point 1's "together are the whole run" is overturned. So is point 5's "A slice that runs no test fails", for a slice whose share of the kept tests is empty. A slice that collects no test still fails. So is what the Summary, points 3, 5 and 8 and the Implications' "The aggregator" say of the parts holding the whole suite. Where selection or finding a miss needs it, what point 2 lets or forbids jobs to read or do is overturned too. So is what point 3 has parts attest. The alternative "Run only the tests a change can reach" is overturned whole, with the sentences on #2330 in the Context and the Rationale. The rest stands.

- **ADR-067** gains this line at the top of its body, and its words stay beneath it:

  > **Partially superseded by [ADR-114](ADR-114-ci-test-selection.md).** A pull request's full run may hold, of the suite, only the tests its change can reach. For such a run, point 1's "every line of `scripts/check.sh`" and point 7's "the suite included" are overturned. So are point 1's parts that "together are the whole run", and the like words of the Summary and the Decision's opening line. So is point 7's "The suite passed on the basis", where the basis's run selected. Point 6's "full suite" then means a full run, whose suite may be selected. Where selection needs it, what point 9 lets the parts' token read is overturned too. While `main`'s newest full run has failed, the short check and the second of "Two effects to watch" are overturned. So is the alternative "Run only the tests a change affects". The rest stands.

- **ADR-055 point 5** gains, after its sentence on the answers-only exception: "On a pull request's other heads, the suite holds only the tests the change can reach, save where ADR-114 runs it whole (refinement per [ADR-114](ADR-114-ci-test-selection.md))."

- **Software-engineering's rule on running the suite** (`software-engineering:RS-SWE-001`) is edited in `.pkit/capabilities/software-engineering/rule-sets/swe.md`.
  - **Its statement** gains, after its sentence on a gate before each landing: "The same holds where it runs the full suite on the default branch after each landing, and a narrower run before each landing. That narrower run holds the tests the change reaches, or the full suite on doubt or while the latest run after a landing has failed."
  - **Its origin** keeps its form, dated the day a person accepts this record. Its `why` becomes, for the maintainer to accept word for word: "A builder that runs the whole suite on its change waits on what the project's own runs report anyway, as does each builder beside it. So a builder runs the tests of what it changes and the project's fast checks. It leaves the full suite to a gate before each landing. Or it leaves it to a run on the default branch after each landing, where each change runs the tests it reaches before it lands. While that run has failed, or on doubt, each change runs the full suite first. Decided on project-kit#2269 and project-kit#3845, with project-kit#1182 as the evidence."
  - **Its set** takes `version: 3.1.0`, since a loosening needs no major, and its `budget` rises from 286 to 334 words.

- **Use case UC-113,** which restates the rule, is revalidated as `updated`.
  - **Its third assumption's** second sentence becomes "It also says where it runs its full suite: on each change before it lands, after each landing as 4b says, or nowhere."
  - **Variant 4a's** first sentence becomes "The project runs its full suite neither on each change before it lands, nor as 4b says."
  - **A variant 4b** follows 4a: "**4b.** The project runs its full suite on the default branch after each landing. Before each landing it runs the tests the change reaches. It runs the full suite instead on doubt, or while the latest run after a landing has failed. The agent does not run the full suite (RS-SWE-001). The path goes on at step 5."
  - **Its postconditions** gain, after their first case, "The project runs its full suite after the change lands, as 4b says."

- **Project rule 2** (`.pkit/rules/project.md`) changes in two places.
  - "to the project's gate" becomes "to the project's own runs of it, where that rule allows".
  - "Where no hook runs, CI's run is the change's first full run." becomes "Once selection is on, CI on a pull request runs only the tests the change can reach (ADR-114). It runs the whole suite on doubt or while `main` is red. `main` runs the whole suite after each landing. Where no hook runs, that may be a change's first run of it."
  - **Its file's budget,** `rule-sets.plain-file-budget`, rises from 540 to 582 words.
