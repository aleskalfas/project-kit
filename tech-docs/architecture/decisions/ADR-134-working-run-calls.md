---
id: ADR-134
title: The run command says whether a build can start, runs its checks and tells its refused calls apart
status: proposed
date: 2027-01-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** the build command starts an agent that builds a Task in a sandboxed copy of the project. Everything that touches the sandbox belongs to the backbone, so the build command has to ask for it. Accepted records say what must happen, and leave open how three things are asked for. This record settles them, mends one rule that would fail builds for no fault, and keeps the tested versions of each form of run apart:

- **"Can a build run here?"** The build command asks before it writes anything on the Task. The answer names everything that is missing, at once.
- **"Run the project's checks."** The build command hands over the list. The backbone runs each in the same sandboxed copy, with no agent, and says how each ended.
- **"Was this refused because it is not the builder's to do?"** Each refused call says so. You see every refused call at the end, and a build that tried to push stops and asks you about it, even where it says it is done.
- **Files the project's tools leave behind, such as a test cache, no longer fail a build.** They are listed, as long as the project's own ignore rules name them. Only commits come back. A builder that hides a file where no commit shows it still fails.
- **Each form of run has its own list of tested versions,** so allowing one never allows another.

**An example.** You run the build of Task 412 on a Linux machine with no sandbox installed. The command says so, and the Task shows nothing. You install it and run the command again. The builder writes the code, tries to push it, is refused, and finishes. The checks pass. The build still stops with a question for you, since the push was not the builder's to make.

**Why an ADR.** It fixes the interface between the backbone and the capability that builds ([COR-025](../../../.pkit/decisions/core/COR-025-adr-decision-space.md), "Distinct from PRJ").

## Context

- **What is decided already.** A capability starts an agent only through the backbone's run command, which has one call that starts no agent ([ADR-066](ADR-066-unattended-agent-runner.md) point 1, [ADR-100](ADR-100-runs-in-seat-clone.md) point 2). The build command confirms the sandbox's prerequisites before it posts the start, and has the project's checks run in the builder's clone ([ADR-073](ADR-073-builder-runs.md) point 5). A build is built only where no call the build's own denies refused (ADR-073 point 6). A hand-back checks the clone again before it fetches (ADR-073 point 8).
- **What is not.** No record says how the build command asks for the first, the second or the last of these, though the sandbox and the clone's check are the backbone's and the adapter's. Nor does one say how a refused call shows what refused it: the harness reports the tool and its input, and not the rule.
- **The clone's check and ignored files.** ADR-073 point 1 counts as a breach any ignored file that appeared outside the run's folder. It took the rule from the confined run, which edits nothing (ADR-066 point 7). A builder runs the project's tests, and a test tool may write a cache beside the code, which the project has version control ignore, as `pytest` and Python's own cache do in project-kit. The rule also catches what it should: a file the builder hides through the clone's own list of ignored paths, `.git/info/exclude`, which no commit shows.
- **The tested range.** ADR-066 point 2 refuses a confined run outside the range its author tested that form on. No record gives the working form a range.

**Terms.** *The build's own denies* are the rules the capability declares for the build command's runs ([project-management:DEC-063-task-builder] point 4). *The record* is the backbone's record of a run, and *the latest* is the latest for a clone and a Task (ADR-100 point 2). *Built* is ADR-073 point 6's. *The call that starts no agent*, in ADR-066, ADR-100 and [ADR-133](ADR-133-held-builds-freed.md), stays the one call those records describe.

## Decision

**The run command gains two calls that start no agent and are no run: one says whether a working run can start, and one runs a build's checks in its kept clone, or only checks that clone again. Its answer for a working run says of each refused call whether the build's own denies refuse it. An ignored file a working run leaves is listed and is no breach, unless something other than the committed ignore rules hides it. Each form of run in a clone has a tested range of its own.**

### 1. A call says whether a working run can start

- **What it is given:** what the run itself would be given to shape its rules: the agent, the command whose rules hold the run, the default branch's head they are read from, the network hosts, the host of the work tracker, which no listed host may reach (ADR-073 point 3), and a permission given once (ADR-073 point 7). For a resumed run, it is given the caller's clone and the Task too.
- **What it tests:** the causes that would refuse the run before its harness starts, for a resumed run those the latest record gives among them, and the causes that would refuse a check (point 2). It tests by the code the run itself uses, so the two never differ. It also starts the sandbox the checks run in once, on a command that does nothing, since a sandbox can be installed and still fail to run.
- **What it leaves to the run:** what only making the clone shows, such as a full disk, a commit that holds something at the path of the run's folder, or what the harness reports once it starts.
- **What it answers:** that the run can start, or each cause it found, never only the first.
- **What it leaves behind:** nothing. It makes no clone and no record, and removes what it wrote to test.
- **Refused inside a run,** as every run is (ADR-066 point 8).
- **No promise.** It holds nothing for the caller, and the run tests again. A run refused after a good answer ends its build as refused, its start already posted (ADR-073 points 6 and 9).

### 2. A call runs a build's checks in its kept clone, or only checks that clone again

- **What it is given:** the caller's clone and the Task, and, to run checks, the run's id and the checks in order, each a name, the words of one command and a limit. The backbone takes the kept clone, the runner's head and the network hosts from the record, never from the caller.
- **When it runs checks:** only where the id is the latest record's, that run's own check of the clone found no breach, and the record keeps no commit the run ended built at. Otherwise it refuses, and says why. It refuses inside a run too (ADR-066 point 8).
- **A prerequisite gone missing** since the run refuses the call before the first check, with a cause of its own, apart from a check that failed. The build is then refused, as ADR-073 point 5 has it (exit 7), and not read as not borne out.
- **Each check** runs from the clone's root, with no shell, in the sandbox, network and environment ADR-073 point 5 and [ADR-120](ADR-120-sign-in-kept-from-commands.md) point 4 decide. It carries the marker of a run (ADR-066 point 8). Its process is held until the caller has named it, as the run's harness is (ADR-100 point 2).
- **One after another.** Before the first check, and after each, the runner ends what is left of the run and of a check, and confirms that nothing is (ADR-073 point 1). A check that fails stops none of the others, so the person sees every failure at once.
- **A process left.** Where the runner cannot confirm that none is left, no further check runs, the clone is not checked, and the answer says so. The build is then not borne out (ADR-073 point 1), whatever its checks returned.
- **What it answers, for each check:** passed, failed with its exit, stopped at its limit, or did not run, with the reason. Only *passed* counts as a pass. Its output comes back as text nobody vouches for.
- **Then the clone is checked again,** and the answer carries that verdict and the commit at the branch's head. A head other than the one the run's own check saw is a breach. So no check adds to what the builder committed.
- **With no checks named,** it only checks the clone, under the same confirmation, whatever the record keeps. A hand-back asks for this right before it fetches.
- **What the record keeps for it:** the verdict of the run's own check, the network hosts, and what the clone held when it was made, which each later check compares with, a resumed run's among them.
- **Who reads the builder's result.** The caller. The backbone runs the checks it is given, and knows neither the builder's result block nor whether the build is built.

### 3. Each refused call says whether the build's own denies refuse it

- **How it is told.** The run command judges each call the harness reports as refused by the build's own denies alone, and marks it with one of three answers. The permission core gains this reading: it finds the commands a shell call runs by the core's reading that minds quotes, and holds each against the rules, their arguments included. The core and the rules are those the run itself ran under, from the default branch's head its record names. The harness's words about the cause are not read.
- **The three answers,** for a shell call split into the commands it runs:
  - **refused by them:** one of its commands, or the tool itself, is one they refuse;
  - **not refused by them:** every command can be read, and none is one they refuse; or a part cannot be read, and the words of none of the rules stand in the call;
  - **cannot tell:** a part cannot be read, and the words of a rule stand in the call in their order, such as `git` and then `push`; or the call came with no input; or judging it failed.
- **What the build command makes of them.** It treats *cannot tell* as *refused by them*. It shows every refused call with the ending, whatever its mark (ADR-073 point 6).
- **Whichever rule stopped it first.** A call the build's own denies refuse is marked so, though the project's rules refused it too.
- **A report that is missing or cannot be read,** in whole or for one call, is no report of none refused. The answer says so, and a build that would otherwise be built or unfinished is then not borne out (exit 5). Where a limit ended the run before the harness reported, the answer says the same, and the build's ending is the limit's.
- **A report, not the lock.** The denies and the sandbox stop the call. The mark only says what the person is asked about, so a call worded to hide what it does was still refused, and is still shown.
- **Written without exceptions.** The build's own denies are lists of what they refuse. The harness's own deny rules hold no exception, so a deny with one would stop other calls than the mark names.
- **Calls only.** A program the sandbox stops, such as one that reaches for a host off the list, made no call that was refused, and is not listed.

### 4. An ignored file a working run leaves is listed, and is no breach

- **Listed.** The check after a working run, and each later one, lists the ignored files outside the run's folder that the clone did not hold when it was made. It groups them by folder, and marks those that only an ignore rule the build itself committed covers. The build's ending shows the list, and says how much it left out where it is long.
- **Only committed rules ignore.** The check takes a file as ignored only by the `.gitignore` files the branch's head holds. Any other file outside the run's folder that the head does not hold is a breach, and the breach names the file and the rule that would cover it. So a tool's folder that only ignores itself fails the build until the project commits a rule for it.
- **The clone's own means of hiding are not trusted.** The check compares the working tree with the head's tree itself, never through the clone's index, in which a changed file can be marked as unchanged. A change to the files in the clone's `.git/info` folder that say what git ignores, or how it treats a file, is a breach.
- **The run's folder is left out by its name,** whatever ignores it.
- **Why it is safe to keep them.** Only commits come back (ADR-073 point 8). The builder's commands and the checks run in the sandbox. The harness, which does not, loads no settings file of the clone (ADR-073 point 2) and no instruction file it finds there ([ADR-123](ADR-123-unattended-run-carries-rules.md) point 6).
- **The rest of the check stands:** the branch, the other references, the git configuration, the hooks folder and a clean working tree, as the bullets above read it. A confined run keeps its own rule (ADR-066 point 7).

### 5. Each form of run in a clone has a tested range of its own

- **Apart.** The adapter declares a range for the working form beside the confined form's, and a run outside its form's range is refused.
- **For a platform.** The working form's range is declared for each platform. One with none declared refuses every working run. The confined form's stays one for every platform ([ADR-105](ADR-105-credential-scrub-where-confirmed.md) point 4).
- **Widened by its own probe.** Only the adapter's author widens a range, once that form's probe passes on the release, and for the working form on the platform. A probe of one form widens nothing for the other.
- **The checks' sandbox** has the releases ADR-120 point 3 has the adapter declare. This point adds none.

## Rationale

**Why ask first.** A start posted for a build that could not run spends the person's answer and leaves a record to close (ADR-073 point 5). Every cause at once, since a person who mends one cause and meets the next starts over each time.

**Why the same code.** Two lists of causes drift apart, and the answer would then promise what the run refuses.

**Why the checks are a call of their own.** Passed with the run's request, they would run after every ending, a question's among them, or the backbone would have to read the builder's result, which is the building capability's contract (DEC-063 point 2).

**Why words and no shell.** A list of words means the same on every platform, and nothing in it is expanded. A project that needs a shell names a script.

**Why judge the refused calls again.** Which layer of the harness refuses first, and how it words that, changes with its releases. The build's own denies and the core that judges them do not.

**Why *cannot tell* needs a rule's words in the call.** A builder often writes a compound command the project's rules refuse. Asking about each one the core cannot read whole would stop builds for harmless calls, and again after each answer. One in which no rule's words stand is shown, and is treated as any call the project's rules refused (ADR-073 point 6).

**Why ignored files are listed.** Were each a breach, a build whose tests leave a cache would end as not borne out. The sign that a file is hidden is not that it is ignored, but that no committed rule says so. A committed rule is one the change's reviewers read.

**The cost.** The question before the start takes the time of one sandbox's start. An ignored file can make a check pass in the clone that fails from the commits alone, and the seat ticks criteria by that check before continuous integration runs the commits (DEC-063 point 7). The list shows each such file, with those the build's own rules cover marked.

### Alternatives considered

- **Starting the run and reading its refusal.** Not taken: the start would already stand on the Task.
- **The build command running the checks itself, through the sandbox.** Not taken: the sandbox is the adapter's, and a capability names no harness (ADR-066 point 1).
- **Stopping at the first check that fails.** Not taken: each round of mending is a build, and costs more than the remaining checks.
- **Reading the cause of a refusal from the harness's message.** Not taken, as the Rationale says.
- **Removing the ignored files before the checks.** Not taken: that also removes what the builder installed for them, which a check with no network cannot fetch again.
- **A breach for a file only the build's own ignore rules cover.** Not taken: a build that adds a tool adds the rule for its cache, in a commit its reviewers read.
- **One tested range for both forms.** Not taken: a probe of one form says nothing of the other, and one may start before the other is safe.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first, and accepted with it (COR-066 point 5):
  - **ADR-066 point 1,** completed: its bullet "Reached through one backbone command." adds at its end *It has two more calls that are no run, apart from that one: one says whether a working run can start, and one runs a build's checks in its kept clone, or only checks that clone again (refinement per [ADR-134](ADR-134-working-run-calls.md) points 1 and 2).*
  - **ADR-066 point 2,** completed in four places:
    - under "The caller passes", it gains the bullet *for a working run, also the command whose rules hold the run, the network hosts, the host of the work tracker, and, for a resumed run, a permission given once (refinement per [ADR-134](ADR-134-working-run-calls.md) point 1)*
    - under "The caller gets back", the bullet "the calls the harness refused, where it reports them" adds *, and for a working run whether the build's own denies refuse each, or that no report of them could be read (refinement per [ADR-134](ADR-134-working-run-calls.md) point 3)*
    - under "The caller gets back", "for a working run, its kept clone, the check's verdict, the harness session's id" reads *for a working run, its kept clone, the check's verdict, the commit it saw at the branch's head and the ignored files it listed, the harness session's id*
    - under "A run is refused before it starts when", it gains the bullet *for a working run, the harness's version lies outside the range the adapter's author tested the working form on for the platform, which is apart from the confined form's (refinement per [ADR-134](ADR-134-working-run-calls.md) point 5)*
  - **ADR-073, opening block:** it adds *Overturned by [ADR-134](ADR-134-working-run-calls.md) point 4: point 1's "no ignored file appeared outside the run's folder", in "Checked after the run", which stays as it stood. Such a file is listed, and is a breach only where no committed rule ignores it.* Its first words name ADR-134 beside ADR-100 and ADR-116.
  - **ADR-073 point 1,** completed: its bullet "Recorded before the run:" adds at its end *It records too the files of `.git/info` that say what git ignores or how it treats a file, and the check after the run finds them unchanged, and compares the working tree with the head's tree itself, never through the clone's index. What the clone held when it was made is what every later check of it compares with (refinement per [ADR-134](ADR-134-working-run-calls.md) points 2 and 4).*
  - **ADR-073 point 5,** completed twice: the bullet "The checks." adds at its end *The process asks for them through the run command's call for it, which says how each ended (refinement per [ADR-134](ADR-134-working-run-calls.md) point 2).* The bullet "The checks fail closed." adds, after its first sentence, *It asks through the run command's call that says whether a working run can start (refinement per [ADR-134](ADR-134-working-run-calls.md) point 1).*
  - **ADR-073 point 6,** completed twice: in the table, exit 5's "the builder ended with no result and no question" reads *the builder ended with no result and no question, no report of the refused calls could be read on a run that would otherwise be built or unfinished (refinement per [ADR-134](ADR-134-working-run-calls.md) point 3)*. The bullet "The refused calls" adds at its end *Each says whether the build's own denies refuse it, and one that cannot be told counts as one they refused (refinement per [ADR-134](ADR-134-working-run-calls.md) point 3).*
  - **ADR-073 point 8,** completed: in its bullet "Pinned to what the check saw.", "checks the clone again right before it fetches" reads *checks the clone again right before it fetches, through the run command's call for it (refinement per [ADR-134](ADR-134-working-run-calls.md) point 2)*.
  - **ADR-073 point 11,** completed: "on the adapter's tested range and on each platform the adapter supports" reads *on each release and platform before the working form's tested range takes it in (refinement per [ADR-134](ADR-134-working-run-calls.md) point 5)*.
  - **ADR-100 point 2,** completed: in its bullet "What it holds.", before "The runner records there what identifies the run's sandbox and each check's as it starts them." it adds *It keeps too the verdict of the run command's own check of the clone, the network hosts of the run, and what the clone held when it was made, for the run command's call that runs the build's checks (refinement per [ADR-134](ADR-134-working-run-calls.md) point 2).* In its bullet "How it is reached.", "given the clone and the Task alone: a command asks it, and takes what it acts on from its answer." adds *The call that runs the build's checks is given the run's id too, which only refuses a run that is not the latest (refinement per [ADR-134](ADR-134-working-run-calls.md) point 2).*
- **DEC-063 is not edited.** It has a call the build's own denies refused become a decision question, and every refused call shown (its point 5), and this record says how the command tells which those are.
- **What is built.** The Task that builds the working run builds points 1 to 5 on the backbone's and the adapter's side, and declares the build's own denies for project-management ([project-kit#4420](https://github.com/aleskalfas/project-kit/issues/4420)). The build command's Task asks the calls and acts on their answers for a first build ([project-kit#2290](https://github.com/aleskalfas/project-kit/issues/2290)). What a resumed build asks, with a permission given once, and the project's list of network hosts come with the slices that build those (#2287).
- **Surface change, and no migration (COR-010).** The calls and the field are new. No project runs a working run yet, so point 4 changes no build that exists.
