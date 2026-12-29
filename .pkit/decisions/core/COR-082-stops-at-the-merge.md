---
id: COR-082
title: A person chooses how often a merge still stops for them
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** once a person lets changes merge without them, one word in the same setting says how often a change still stops to ask. At *few*, which counts where they say nothing, a change stops for what it does: it weakens a check, or lets agents do more. At *off*, such a change merges too once its reviewers approve it, and heads the report the person gets afterwards. At *full*, every change to a file that governs reviews, merges, agents or dependencies stops as well, whatever it means. Until a project's list of those files can be read, full merges nothing without the person.

A few things stop at every step: loosening this setting or its guards, a release, a consent, a change to a rule set, a decision the person has not let an agent accept, and code from outside that no check has passed. A stop asks one short question. Only a decision comes with a text to read.

Say an agent rewords a reviewer's instructions. At full the change waits. At few it merges once its checks pass and its reviewers approve it. If the change deletes a test instead, few asks: "This change deletes the test that a refund is paid once. Merge it?" At off it merges where the reviewers approve it, and heads the next report.

## Context

[COR-072](COR-072-delegation-levels.md) lets a person hand merges on, at its level *land*. Its point 7 keeps two nets under every such merge. The first is by effect: a change that loosens a check, widens what agents may do, or releases. The second is the *floor*, a list of files whose every change waits for a person, whatever it means: configuration, agents' instructions, rules, workflows, the code of the checks. Nothing may narrow it, save for the dependencies [COR-081](COR-081-libraries-handed-to-an-agent.md) frees.

The floor stops many changes that loosen nothing, since most changes to such files are wording. A person asked that often answers unread, which is the rubber stamp COR-072 set out to end. The floor also needs a list of files that every component declares and keeps complete, and land hands nothing on before that list can be read. How much a person wants to be asked differs between people and projects, and no record can settle it for them.

**Terms.** *Land*, *the merging component*, a *raise* and a *lowering* are COR-072's. The *stops* are the value this record adds, with three *steps*: full, few and off. A change *loosens* where it does any of these, by any means:
- it removes or weakens a check, an existing test, a required reviewer, what a reviewer judges by, or a condition of a merge or an acceptance, or puts something weaker in its place;
- it widens what agents may run, write, start or reach;
- it widens what an agent may decide in a person's place, or eases the tests it decides by.

Rewording that asks no less loosens nothing, nor does a test brought in line with a behaviour the change means to alter.

## Decision

**The delegation setting holds one more value for the project, the stops: full, few or off. It says which changes still wait for a person at their merge, where the setting lets changes merge without one. Few holds each change that loosens. Off merges those too, and reports them to the person ahead of all others. Full is few with COR-072's floor. Unset reads few. A short list waits at every step.**

### 1. One value for the project

- **Where.** The stops are part of the delegation setting (COR-072 point 1), one value for the whole project, read as the setting is. For files whose every change the person wants to see, they set an area at a level below land.
- **When.** They bear only on a merge the setting would let through without a person. The project's checks pass and every reviewer approves at each step (COR-072 point 5).
- **Unset reads few.** The change that raises a level to land shows the person which stops it brings, few included.

### 2. What waits at every step

- **This setting and its guard.** A raise of the setting (point 5), a change of which branch is the default one, since the setting is read there, and a change that loosens the guard:
  - what this point holds;
  - the two questions and the signs of point 3;
  - the check of packages below;
  - how the person is told;
  - that nothing reaches the default branch past the merging component.
- **Releasing and publishing,** as COR-072 point 7 has it. A project where only some merges do either may name, in the person's declaration, the files a merge must alter to do so. A change that alters one waits at every step, and for any other change the declaration says that its merge does neither.
- **A consent** that a record has the person keep in a file, such as one to an unattended cleanup or the choice of which agent an agent may start: a change that gives, changes or withdraws it. So is the target of a version transition ([COR-059](COR-059-version-transition.md) point 4). An ordinary value in a configuration file is no consent, and a permission or a tool given to an agent is none here: it loosens.
- **A question only someone's account can settle,** as COR-072 point 7 has it.
- **A decision:** a record or a rule that a person must accept, any other change to a rule set, a raise of a rules file's budget, and an edit to an accepted record that COR-072 point 5 holds. A record the delegate accepted, at COR-072's level accept, is not held for being one.
- **Code from outside:** a change that adds a package or moves its version, changes where packages come from, copies in code from elsewhere, or otherwise has the project load or run code from elsewhere. It passes only where all it takes from outside is packages from a registry the check reads, the check of COR-081 point 4 passes for the head it merges, and an accepted record or the chooser's approval of that head (COR-081 point 2) covers each library it adds. A change to that check's own code, measures or workflow passes nothing on its result.

### 3. Few holds each change that loosens

- **Held by what it does.** Beyond point 2, altering a file is never by itself what holds a change at few, so land does not wait for the floor's declaration.
- **The reviewers answer two questions.** Each reviewer the merge waits for says in its verdict, in a form the merging component asks for and reads, whether the change loosens anything and whether it is of a kind point 2 holds, and names what. It judges the change on its merits, and withholds its approval for neither answer. A yes, a doubt or a missing answer holds the change. Where a reviewer is a person, the component puts the two questions to them.
- **Signs a program reads.** A program also reads the change itself, and no reviewer's answer clears what it finds.
  - **The backbone** reads, once for every component, a permission or a tool of an agent added, and each kind of point 2 it can tell from the files, such as this setting, the default branch, a consent, a decision, and a package added, moved or taken from another place.
  - **The merging component** reads an existing test's file deleted and not moved, a required reviewer gone, and a check that the base's workflow runs and the head's does not.
  - **None missing.** The project says where its tests lie and which files name its packages, or that it has none. Until it does, and until each sign is read, no step hands a merge on.
- **A changed check runs as the change leaves it,** save the check of packages. The reviewers judge whether the change loosens it.

### 4. Off merges what loosens, and reports it first

At off, a change that loosens merges as any other does. The answer that it loosens, a doubt whether it does, and the signs of loosening mark the change instead of holding it. The record of the merge (COR-072 point 12) says what it loosens and how to undo it, and the report the person gets afterwards lists the marked changes ahead of all others. A change with a missing answer, or whose record cannot be written, waits. What point 2 holds waits, and so does a doubt whether point 2 holds it.

### 5. Changing the stops

A change towards off is a raise: it is held at every step, and its words say what will no longer stop, and that undoing a change does not undo what ran meanwhile. A change towards full is a lowering: nothing holds it, and it counts at once in a working tree or by the person's word (COR-072 point 9). A change that raises one part of the setting and lowers another is a raise.

### 6. Full adds the floor

Full is few, with the floor of COR-072 point 7 as that record decides it, the files the project adds to it included. So full hands no merge on until the floor's declaration can be read. At few and off the floor holds nothing, so validation warns of a file the setting adds to it there, and names an area below land as the way.

### 7. A stop asks one short question

- **The question** says in plain words what the change does and what it loosens or needs, and asks whether to merge it. Its words come from the reviewers' answers and the signs, never from the change's author alone. The person can answer from those words. A stop for a decision also shows the text the person accepts ([COR-066](COR-066-accepted-before-landing.md) points 3 and 5).
- **The count.** The merging component records each stop with its cause, so the person sees how often each cause asks, and can choose another step.

## Rationale

**Why few where nothing is said.** It asks where an answer matters, and hands on nothing by itself: a merge without a person still needs the person's own raise to land, whose words name the stops. Full in its place would keep land waiting for the floor's list in every project.

**Why reviewers answer, and a program looks too.** Whether a change loosens is a judgement, and one that can miss what a list would catch. So every reviewer must answer, silence holds, and a program looks for the plainest signs whatever they answer. A reviewer that withheld its approval instead would say that the change is wrong, and would hold its diff until a person lifted it, where a question is what is wanted.

**Why the guard holds at off too.** Off merges what loosens. Were the code that holds a raise of this setting among it, one change could drop that hold and the next raise the setting, and nobody would be asked. The same goes for a way past the merging component and for the check of packages. A change to the guard's code that loosens nothing merges as any other does.

**Why a project may name the files that make a release.** COR-072 hands no merge on in a project whose merges release. Where only one kind of merge does, such as one that moves the version, that would keep every other merge with the person too.

**Why code from outside waits at every step.** It runs on a person's computer once installed, a reviewer sees its name and not its content, and no revert recalls what it ran.

**Why a changed check judges itself.** A project's host runs a change's own workflow and checks. Asked to pass the base's instead, no change to a check could merge without a person, and mending one is ordinary work.

**What this cannot hold.**
- A change that weakens a guard so quietly that every reviewer answers no, and no sign shows, merges at few. Once merged, a weakened reviewer or check judges what follows. At full a person would have been asked about its file, with nothing to say why it mattered.
- A check edited to pass everything passes the change that edits it. Only the reviewers and the signs stand against that.

### Alternatives considered

- **A shorter floor.** Not taken: any list of files stops wording and fixes, and somebody must keep it complete.
- **Stops for each area.** Not taken: a level already holds an area, and two dials for each would be hard to read.
- **Off where nothing is said.** Not taken: guards would loosen without the person's word.

## Implications

Each edit to an accepted record is made once this one is accepted (COR-066 point 5).

- **COR-072, overturned in part.** Its note gains a second paragraph: *"**Partially superseded by [COR-082](COR-082-stops-at-the-merge.md).** The setting also says how often a merge without a person stops: full, few or off, and few where it says nothing. For such a merge, COR-082 points 2 to 4 say what waits for a person, in place of what this record says waits at every level. Which records and rules the delegate may accept stands, and its held kinds are read as before (point 6). Overturned, for such a merge:*
  - *at every step, what waits by kind: the summary's "At every level some things stay a person's"; the Decision's "stay a person's at every level"; point 5's "the change is of no kind point 7 holds"; and point 7's list under "At every level, these wait for a person", with "no reviewer's approval, an agent's or a person's, stands for a change of these kinds";*
  - *at every step, that a reviewer withholds its approval of a change of a held kind: the Terms' "A reviewer holds a change by withholding its approval", point 7's "each reviewer the merge waits for, with the acceptance reviewer, withholds its approval", point 13's third item and the Implications' "each reviewer a merge waits for withholds its approval of a change of a held kind". The acceptance reviewer withholds as before;*
  - *at every step, that the base's code judges a change to a check: point 5's "What judges the change, the checks' code and the reviewers' definitions among it, is that state's", as to the checks' code;*
  - *at few and off, the floor: point 1's "the files it adds to the floor"; point 5's "alters no file on its floor" and "the files on the floor it touches"; point 6's "Its change then waits at the merge for a person"; and point 7 from "A change that alters a file on the floor waits at its merge for a person at every level, whatever it means" to "take none away";*
  - *at every step, in a project whose declaration names the files a merge must alter to release or publish: point 5's "that a merge neither releases nor publishes", point 7's "where it does, land hands nothing on" and point 8's "a statement that a merge neither releases nor publishes";*
  - *at every step, the rejected alternative "A floor the person may narrow"."*
- **COR-072, refined in place,** each *(refinement per COR-082)*:
  - **point 1:** the setting also holds the stops (COR-082 point 1).
  - **point 8:** the declaration says whether a merge into the default branch releases or publishes, or which files a merge must alter to do so (COR-082 point 2).
  - **point 5:** a merge also needs what COR-082 points 2 to 4 ask.
  - **points 3 and 9:** a change of the stops towards off is a raise, and one towards full a lowering (COR-082 point 5). Validation also warns of a file added to the floor at few or off (COR-082 point 6).
  - **point 11:** the words also say the stops, and what no longer stops.
  - **point 12:** the record of a merge says what the change loosens, and the report lists such changes first (COR-082 point 4).
- **COR-078,** "Held at every level", refined in place *(refinement per COR-082)*: "So does every change to the key, a withdrawal among them, since the backbone's configuration lies on the floor (COR-072 point 7)." reads "So does every change to the key, a withdrawal among them (COR-082 point 2)."
- **COR-081 point 5,** refined in place by a last item *(refinement per COR-082)*: "**At few and off.** No floor holds a file there, so nothing needs freeing, and COR-082 point 2 says when a change that takes something from outside waits for a person."
- **[software-engineering:DEC-016-technology-choices],** refined in place, each *(refinement per COR-082)*:
  - **Context:** its definition of *the floor* goes, since nothing here uses the word any more.
  - **point 1:** "and on the floor where it is" reads "and a change that adds one waits for a person ([pkit:COR-082] point 2)".
  - **point 3:** "Its workflow is on the floor." reads "A change that loosens its workflow waits for a person ([pkit:COR-082] point 2)."
  - **point 3:** "which is on the floor, so loosening it waits for the person" reads "and loosening it waits for the person ([pkit:COR-082] point 2)".
- **[visual-communication:DEC-070-ship-call-and-one-round]'s** Rationale and **[visual-communication:DEC-079-designer-releases-own-library]'s** "What stays a person's", refined in place *(refinement per COR-082)*: a change that widens what an agent may run or write waits for a person at its merge, save where the person's stops are off (COR-082 point 4).
- **Not edited.** COR-079 point 8, COR-069 point 4 and COR-070 points 3 and 4 rest on a person seeing each change of an agent category, each raise of a budget and each change to a rule set, which point 2 keeps.
- **An architecture record realizes this one,** with the one that realizes COR-072: the value's place in the setting, how a project names its tests and its package files, and the backbone's signs.
- **A merging component's own records** decide the form in which it asks the reviewers, its own signs, the form of a stop, the mark on a merge's record, and where the count of stops lives.
- **Order of the work:** few and off first. The floor's declaration, which full waits for, is planned work that follows.
- **No migration:** no file a project owns changes.
- **Stands on these records, all accepted:** COR-059, COR-066, COR-069, COR-070, COR-072, COR-078, COR-079 and COR-081.
