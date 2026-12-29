---
id: COR-078
title: A person may consent once to a kind of removal whose bounds are checks in code
status: accepted
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

> **Partially superseded by [COR-084](COR-084-one-place-and-cleanup.md).** Cleanup is on by default, and past the size limit it removes. Overturned:
> - "size limit only warns" in the opening, the Decision and point 10; point 10's "Passing the limit only warns", "It removes nothing", "It errs low, since a limit too low costs a warning", "Its writers are those COR-048 point 5 gives any key" and "that it removes nothing"; and the rejected "A size limit that removes";
> - as to the limit, point 1's "The kind's bounds are the only bounds of such a run", point 2's "No configuration sets or widens them", the Rationale's "Why one entry per kind, holding only yes or no" and the rejected "Bounds the configuration sets";
> - as to a kind on by default, point 3's "The key's default, and each entry's, is no consent" and "An absent key", point 4's "Only a person gives it", and the Rationale's "So the consent is explicit, given by the person alone";
> - point 9's "another repository's work inside the item", where a kind's record lets it go;
> - for a removal, point 10's "from a working tree too, never only at the default branch" and "A fault reads as the default", and the Rationale's "Why the limit is read from a working tree";
> - "COR-072 point 11 keeps its mark", in the Rationale and the rejected alternatives.

**In plain terms:** a person may consent once, in the project's committed configuration, to a kind of removal that runs with nobody asked. A kind qualifies only where checks in the backbone's code decide what goes, no run can widen them, and its record says what a removal loses. The consent counts only as the default branch on the shared remote holds it. Each clone shows its words and removes only after the next landing, and anyone may stop it there at once. Without a consent, a removal goes only on the person's word at the time, for the items they name. A size limit only warns.

Say a kind deletes scratch files untouched for two weeks: once the consent merges, it runs after each landing, sparing files marked to keep.

## Context

Work leaves things behind in a clone, such as scratch files and finished checkouts, and nothing removes them, so they fill the disk, and quickly. A person who wants them removed without being asked each time has nowhere to say so that lasts:

- **The operational rule on destructive operations** asks the person's confirmation for each one, even where the task seemed to authorise it, because what it destroys cannot be got back, and because an agent reads permission into a task and judges for itself what is safe to remove. It lets an agent remove only what it made itself, where a check shows nothing is lost. The rule is one of the backbone's loaded set ([COR-068](COR-068-loaded-rule-sets.md)).
- **The delegation setting** hands agents a person's questions by level, and reaches no confirmation an agent's operational rules ask before a destructive operation ([COR-072](COR-072-delegation-levels.md) point 7).
- **A word in a session** lasts only for that session, an agent in another clone never hears it, and nothing tells it from an agent's own reading of the task.

What could stand in for the person's answer to each removal is a description, given once and ahead, of what may be removed and what that loses, where something other than an agent's judgement applies it, and where no agent can change it alone.

**Terms.**

- A *kind of removal* is a removal the backbone defines: which files and folders of a clone it may remove, and the checks that decide each one.
- Its *bounds* are those checks, in the backbone's code.
- A *protection* is one of those checks that keeps an item the kind's other bounds would remove, such as a lock a person set on it.
- A *standing consent* is a person's consent, given once and ahead of the removals it covers, to one kind of removal.
- *The person* is [COR-064](COR-064-answer-delegate.md)'s. *The default branch* is [COR-054](COR-054-default-branch.md)'s, resolved as its point 2 resolves it.

## Decision

**A person may give a standing consent to a kind of removal, in the backbone's configuration, read only as the default branch on the shared remote holds it. Only a kind whose bounds are checks in code, which no run on the consent can widen, and whose record says what a removal loses, qualifies. The consent is the confirmation the rule on destructive operations asks, for that kind alone, once each clone has shown its words. Without it, the person's word at the time confirms only the items it names, and a size limit only warns.**

### 1. Which kinds of removal a standing consent may cover

A kind of removal qualifies only where all of these hold:

- **Its code decides.** Checks the backbone makes at the moment of each removal decide what goes, never an agent's judgement. A file the checks cannot account for, or cannot read, stays, and so does an item a check cannot judge, such as whether a program works in it.
- **A run on the consent widens nothing.** A run on the consent takes no list, no bound and no confirmation from whoever starts it. The kind's bounds are the only bounds of such a run.
- **Its loss is stated.** The record that realizes the kind says what a removal of it loses for good, and what it keeps because its checks cannot tell. That statement is part of the words each clone shows (point 5), so it is part of what the person consents to.
- **A copy it keeps is made first.** Where the kind keeps a copy of what it removes, its record says what the copy holds, where it lives, how long it stays and how it is brought back. The copy is made, and checked against what it copies, before anything it copies goes. An item whose copy cannot be made, or would exceed the size the record allows, stays.
- **It says what it did.** Each run reports what it removed and what it kept, with why, and records what it removed in the clone, as a run on the person's word does (point 9).

A kind that does not meet these is no kind a standing consent covers, whatever a configuration says.

### 2. The bounds change only with the record

A kind's bounds are set by the record that realizes it, and carried out in the backbone's code. No configuration sets or widens them. A change to them is a change to that record, which waits for a person (point 4), and gives the kind new words, which each clone shows again (point 5).

### 3. The consent is read where no agent can change it alone

- **One key, one kind per entry.** The standing consents are one key of the backbone's configuration, `cleanup.standing-consents`, owned by this record ([COR-048](COR-048-backbone-configuration.md) point 2). It holds one entry for each kind the person consents to, named as the record that realizes the kind names it, and the entry holds the person's yes or no and nothing else. The key's default, and each entry's, is no consent.
- **A top-level block of its own.** The key sits in `cleanup`, a top-level block of the configuration that this record owns, beside the size limit (point 10). No other record's key sits in it, and it sits in no other record's block.
- **A backbone that predates it.** Such a backbone's validation fails the configuration on the unknown block, and its configuration command, which checks the whole file before it writes, writes no key, until its collaborator upgrades. Its commands that only read the file read on (COR-048 points 4 and 6). A backbone that reads the delegation setting by COR-072 point 9 before this record narrows it (Implications) reads that setting as ask until it upgrades. That hands nothing on, the safe direction.
- **At the default branch's tip, on the shared remote.** The backbone reads the key at the tip of the default branch as the clone holds it from the remote the project's shared work is pushed to, never in a working tree. The reading is COR-054 point 5's one computation, in the stricter mode it exposes (Implications), and no resolver of its own: it resolves as COR-054 point 2 does, but never to a local branch. Where the default branch resolves only to a local branch, since the project has no such remote, no consent is read: a local branch carries what nobody reviewed. A base named for one run of a comparison never reaches the reading (COR-054 point 3).
- **The branch names itself, and the remote agrees.** The configuration at that tip must declare the same default branch the reading resolved, and an absent declaration, which reads as its default, declares that default. Where the clone holds the shared remote's own record of its default branch, that record must name the same branch. Otherwise no consent is read, and the run says which source named which branch. So naming another branch as the default in a working tree does not move where the consent is read from, where the clone holds that record.
- **A fault reads as no consent.** An absent key, one that cannot be read, a value that is not valid, an entry naming no kind the backbone defines and a default branch that cannot be resolved each read as no consent to any kind: a fault never widens what a removal removes (COR-048 point 4).

### 4. Only a person gives it, and anyone may stop it at once

- **Its writers.** A change a person authorises: by an edit, which an agent may make on the person's word, or by the backbone's configuration command at a terminal, which asks once. The command takes no confirmation flag for this key, so nothing writes it with nobody to ask (COR-048 point 5). No install, upgrade or migration writes it, and no agent writes it on its own initiative.
- **Held at every level.** A change that gives a consent is a consent a record asks of a person, and waits at its merge for a person at every delegation level. So does every change to the key, a withdrawal among them (COR-082 point 2) (refinement per COR-082).
- **Stopped in a clone at once.** Anyone may stop the removals of a kind in a clone, an agent included, by a refusal kept in the clone beside its mark (point 5). It counts from the next run, from every checkout of the clone, until the person's word takes it back. Where the refusal cannot be written, the stop fails and says so and why, so that nobody takes a stop as made that was not. An agent may carry the person's word from a session to the command that takes the refusal back, which records it in the clone, as a run on the person's word records its removals (point 9). Stopping narrows what runs, so it needs no person; taking it back widens it, so it waits for the person's word.
- **Withdrawn for the project** by a change that sets the entry to no, held as point 4's first two bullets say. Until it merges, each clone's refusal is what stops the runs there.

### 5. Each clone shows the words, and waits for a landing

- **Before the first removal.** A run on a standing consent that has not yet removed anything in a clone removes nothing. It shows the consent's words in its output, and leaves a mark in the clone, outside every working tree, where each of the clone's checkouts reads it. The mark names the commit of the default branch the run read.
- **Armed by the next landing.** A later run in the clone, from any of its checkouts, removes only once it reads the default branch at another commit than the mark names. So the first removal comes no earlier than the next change that lands after the words were shown, never from a second run of the same landing.
- **Armed only by the clone's own record of the remote.** The run reads that commit as the clone holds it from the shared remote (point 3), so arming waits for the clone to fetch the landing. A clone that never fetches never arms, which errs toward removing nothing.
- **The words** say, in plain words, which kind is consented to, its bounds, what a removal loses for good, what it never removes, how to keep a file from it, and how to stop it in the clone and withdraw it.
- **New words show again.** The mark names the version of the words it showed, and a run whose words differ, such as after the kind's bounds changed, stops again and waits again.
- **No mark, no removal.** A run that can keep no mark, or cannot read the one it finds, removes nothing on the consent, and says why.
- **What the mark shows** is that a run showed the words and that something landed after, not that a person read them. The words reach a person only as far as whatever started the run passes its output on.

### 6. The consent bounds a run, not who starts it

Anyone may start a run on a standing consent, an agent included, at any time. It removes only what the consent covers, within the kind's bounds, as the default branch held the consent when the run read it. No caller passes the consent: the run reads it itself.

### 7. The confirmation the rule asks, for its kind alone

A run on a standing consent, of the kind consented to, is confirmed by that consent, as the rule on destructive operations asks. Nothing else is: no other kind of removal, no removal of the same files by other means, and no list or bound a caller names. A word given in a session confirms no kind: it confirms only the items it names, at the time (point 9).

### 8. An interlock, not a security boundary

The consent stops an agent's run from removing more than the person agreed to, by accident or by habit. It is declared as no more. What gets past it:

- **a direct commit to the default branch,** pushed where the hosting service lets it, which gives the consent with no held change. In a project that commits straight to the default branch, every change to the key is such a commit;
- **a pull request merged past the component that holds it for a person,** such as in the hosting service's web interface;
- **a merge a component makes on an override of its own approval,** where the component takes the override and the authorisation to merge from an agent;
- **a git command or a program that rewrites** the clone's references to the shared remote, its record of the remote's default branch among them, or the backbone's own code;
- **a branch pushed under a new name** whose configuration declares itself the default branch, named so in a working tree too, where the clone holds no record of the remote's default branch, as a repository created locally and then pushed holds none;
- **a hand edit or a forgery of the mark or the refusal,** which anything that can write where the clone keeps them can make. It skips the notice, or takes a stop back with no word from the person.

Each is a deliberate act, never an accident or a habit. The rule on destructive operations binds the agent in each case: none of them is a confirmation the person gave. The last widens nothing past the consent itself, which the person gave in a committed change they accepted: the mark and the refusal only delay or narrow what that consent lets run.

### 9. On the person's word, the items named and no others

Without a consent, or beyond its bounds, a kind's removals go only on the person's confirmation at the time, for each item, as the rule on destructive operations asks. The person need not run the removal: an agent may carry their word from a session to the run. Such a run holds to these:

- **Named items only.** It removes only the items its call names one by one, each as a listing the backbone recently showed names it. It takes no pattern and no word for all, and refuses an item no such listing showed.
- **The guesses at disuse set aside.** The word sets aside the kind's guesses at whether a thing is still wanted, such as an age, for the items it names.
- **A protection only where named.** The word sets aside a protection of an item only where the call names that protection for that item, and the listing showed the item as held, with its size, the protection and the files its removal would lose.
- **What no listing can show still holds.** A protection that guards what the listing cannot show the person is never set aside. Examples are another repository's work inside the item, a program working in it, or a change too recent for the listing to have shown. The record that realizes the kind names these. A copy the kind keeps is made as on a consent (point 1).
- **Each thing beyond the kind, for it alone.** Anything the kind never removes, such as a branch, goes only where the call names it apart from the items, and the listing says first what removing it loses.
- **Recorded.** Each run records, in the clone, what it removed, each protection it set aside, and the listing it came from.

What gets past it is an agent that names items or protections the person did not name: the backbone cannot tell a word the person gave from one an agent claims. The rule on destructive operations forbids it, as it forbids every unconfirmed removal, and the run is an interlock and no more (point 8).

### 10. A size limit only warns

- **The key.** The backbone's configuration may hold a size limit, `cleanup.space-limit`, a key this record owns, beside the standing consents in the block point 3 names. It is the space a clone's leftovers of the kinds the backbone defines may take before the backbone warns, and the record that realizes the warning says what counts. Its writers are those COR-048 point 5 gives any key.
- **A default each project is expected to set.** Its default, 5 GB, is a starting point, not a size argued for every project: a clone's leftovers grow with its checkout and its tools, so no one size suits all. It errs low, since a limit too low costs a warning, and one too high lets a disk fill unwarned.
- **It removes nothing.** Passing the limit only warns, and points the person to their word (point 9).
- **Read where any key is read,** from a working tree too, never only at the default branch. A fault reads as the default (COR-048 point 4).
- **Owned here.** COR-048 point 2 gives the keys the backbone reads to core records, and lets a project's own records own keys only under the block reserved for them, so the record that realizes the warning cannot own the key. This record keeps only its meaning, its default, its writers and that it removes nothing.

## Rationale

**Why a standing consent can be the confirmation the rule asks.** The rule waits for the person's confirmation of each destructive operation for two reasons: what it destroys cannot be got back, and an agent reads permission into a task and judges for itself what is safe to remove. A qualifying kind answers the second outright: the person sets down in advance which kind may run, the checks in code decide each file, a run on the consent widens nothing, and the consent is read where no agent can write it alone. It answers the first by putting the cost before the person once, in advance, instead of at each removal: the record states what a removal loses, the words repeat it, and the person consents knowing it. What the per-operation confirmation would add is the person's look at each list, which is the question the person who asks for a standing consent refuses to keep answering, and which, answered by habit, confirms no more than the consent does. So the consent is explicit, given by the person alone, and for one kind alone, which is what the rule's "for it alone" guards.

**Three shapes of loss.** A kind's loss takes one of three shapes, or more than one for different files, and a record argues its kind's under the shapes it takes:

- **Nothing that is not kept elsewhere.** Where every file a removal takes is kept by another copy, such as a committed file a branch the removal never deletes still holds, or rebuilt by its tool, such as a cache that marks itself as one, and every other file keeps what holds it, a removal loses only what the record names as its remainder. The consent then covers a loss near nothing.
- **Kept by a copy the removal makes.** Where a removal first copies what nothing else keeps into the clone, in a form a tool already there holds, and keeps the copy for a stated time with one way to bring it back, it loses nothing until the copy goes, and then only what the copy held. A wrong guess at disuse then costs a command, not the files. The record states the copy's time, and a size past which an item stays instead, since a copy as large as what it copies frees nothing. This lets a kind remove what holds someone's unfinished work, which neither other shape could take: the first because nothing else keeps it, the third because its loss would be that work.
- **A loss sized in advance.** Where the checks guess at disuse, such as by age, a wrong guess loses a file for good. The consent then covers a loss the person sizes before giving it: whatever matches the bounds, save what the person marks to keep.

**Why a copy is not a hold.** A kind could move everything it removes aside and delete it later, so that a wrong guess could be taken back. That keeps, until it ends, the space the removal exists to free, on a disk that fills quickly. A copy of the second shape keeps only the part nothing rebuilds and nothing else keeps, under a size the record bounds, while the rest goes, so it frees the space and still gives the work back. A person may want a hold of everything for a kind whose guesses are costly, and nothing here forbids one; but no kind needs one to qualify, since the stated loss is what the person consents to.

**Why the person's word, carried by an agent, confirms named items.** The rule on destructive operations already takes the person's confirmation of each removal. A person who runs no commands gives it in the session, so the run takes that word as an agent carries it, rather than wait for a terminal the person never opens. Naming each item from a listing the backbone showed ties the word to what the person could see; a pattern or a word for all would confirm a list nobody looked at.

**Why the word may set aside a protection, but not every one.** The word answers whether the person still wants a thing, which is the guess an age stands in for. A protection answers another question: whether removing the thing loses what nothing else keeps. Where the listing shows the person that loss, file by file, they can answer it too, so the word may set the protection aside, but only by name, so that a word about the item is never read as a word about its protections. Where the listing cannot show the loss, as for another repository's commits inside the item or a session still writing in it, the person would be answering blind, so the check keeps judging. Without this, an item held by a protection the person can see and does not want could never go at all, however full the disk.

**Why the limit is read from a working tree.** A limit read wrong warns early or late and removes nothing, so where it is read bounds no loss. Reading it only at the default branch would delay a person's change to it until a merge, for no protection. Size says nothing of whether a thing is in use, so a limit that removed would be a guess no person sized in advance; one that warns leaves the choice to the person's word.

**Why the default branch on the shared remote, and never a local branch.** A key read in a working tree, or on a local branch, is one an agent writes alone. At the shared remote's tip, the consent arrives only through a change merged there, which waits for a person (point 4). The branch's own configuration names the branch, and the remote's record of its default branch, where the clone holds one, must agree, so editing the name in a working tree moves nothing. A record of the remote's default branch can be stale, left from before the remote's default branch was renamed, so the run names which source named which branch, rather than read no consent with no reason given.

**Why the delegation setting keeps the local branch and the consent refuses it.** Both are read at the default branch's tip, and the delegation setting takes COR-054's fallback to the local branch where a project has no remote. What that setting hands on is a decision a person may undo afterwards, by a revert, a new answer or a lower level (COR-072 point 12). What the consent lets through destroys files, which nothing undoes. So the consent takes the same one computation in a mode that never answers with a local branch, rather than a resolver of its own, which could drift from the one every other reader takes (COR-054 point 5).

**Why one entry per kind, holding only yes or no.** A person consents to a kind as its record bounds it, and the words say what that is. A bound the configuration could widen would make the words false the moment it changed, and would be a bound an edit widens with no change to the record that argues it. So the bounds live in code and in the record, and the key says only which kinds the person consents to.

**Why a top-level block, and COR-072 point 9 narrowed.** The narrowing is a general change to how the delegation setting reads a key no record owns, not one this record's keys need for themselves. It is made here because this record brings the first top-level key a core record adds after COR-072. COR-072 point 9 reads any top-level key no record owns as the delegation setting misspelt. As it reads, every key a core record adds at the top level would make a backbone that predates the key read its delegation setting as ask, and the only way round would be to nest each new key in a block whose meaning it does not share. The risk point 9 guards is a lowering written under a misspelt name. A misspelling lies near the name it misspells, so a key whose name lies far from the setting's is no misspelling of it, and validation still fails it where no record owns it. So point 9 is narrowed to a key whose name resembles the setting's. The consents and the limit then take a block of their own, which they share because one record owns both and the same removals read both. A backbone built to point 9's earlier reading reads the setting as ask until it upgrades, which hands nothing on.

**Why each clone shows the words, and waits for a landing.** The consent is committed, so it holds in every clone, each collaborator's included. A collaborator who never saw it would otherwise lose files to a removal they never heard of. The first run in a clone shows the words and removes nothing. An agent may start another run a moment later, in the same landing, before anyone has read the first one's output, so no run removes until the default branch has moved since the words were shown. The notice then lasts at least until the next landing. Arming reads the clone's own record of the shared remote, so it waits for a fetch, and a clone that never fetches stays unarmed, which removes nothing. The stop comes once for each version of the words, as COR-072 point 11 has for the delegation setting, and a run with no mark removes nothing rather than remove unshown. The person runs nothing for it: the run that shows the words is any run.

**Why the mark lives in the clone, outside its working trees, and not in the person's configuration.** COR-072 point 11 keeps its mark in the person's own configuration on the machine, so that it shows once on each machine. A run that removes here already writes in the clone, outside its working trees, for what it records of each removal, so a mark there asks no place of the run that it does not already need. A place in the person's configuration, outside every repository, would ask a run confined to the repository for one more, which widens what it may write. Outside the working trees, no checkout's edit moves the mark, and every checkout of the clone reads the same one. The cost is that the words show once in each clone rather than once on each machine, which errs toward showing them. Anything that can write there can forge the mark, which point 8 lists. That skips a notice and widens nothing the person did not consent to, since the consent is the person's committed and accepted word. A run that cannot read a mark it finds removes nothing on it, so a mark one backbone cannot read never arms a removal for it.

**Why anyone may stop it, and only the person's word starts it again.** A stop narrows what runs, so an agent stopping it on a person's word, or on its own, endangers nothing. Taking the stop back widens it again, which is the person's consent to give. The person runs no commands, so a stop that only a terminal could take back would hold for good once an agent made it. So the person's word takes it back, carried by an agent like a word for a removal, and recorded the same way, so that a resumption nobody asked for shows. A stop that could not be written and said nothing would be taken as made, so it fails aloud.

**Why no confirmation flag for the key.** COR-048 point 5 lets a key's writer act with nobody to ask on a confirmation flag. For this key the flag would be one an agent passes by habit, giving the consent in a commit nobody asked for. An edit shows in the change's diff, and the change waits for a person anyway (point 4).

**Why the delegation setting's limit stands.** COR-072 point 7 says the delegation setting reaches no confirmation an agent's operational rules ask before a destructive operation. That stays true: a standing consent is no level of the setting, no level gives it, and COR-072 point 7 itself holds the change that gives it, as a consent a record asks of a person. The setting hands a person's questions to an agent that judges; the consent hands nothing to any judge, since the code decides. So COR-072 point 7 stands as it reads, and only point 9's reading of an unknown key is narrowed, for the reason above.

**Why principles and not one command.** Any kind the backbone defines that meets point 1 may rest on this record, and none needs another. The record names no kind, so one that later fails a test loses its consent without a change here.

### Alternatives considered

- **Take the delegation setting's level as the consent.** Rejected. That setting hands questions to an agent's judgement, which is what the rule on destructive operations guards against, and it reaches no such confirmation (COR-072 point 7).
- **A consent in each clone's own git configuration.** Not taken. A git command can get past either reading (point 8), so the difference is not that an agent cannot. It is what each reading holds, and how long a forgery lasts. The shared remote's tip holds only what a merge held for a person let in. A tracking reference rewritten in the clone is overwritten by the next fetch, which each landing's pull makes, unless the clone's fetch settings are rewritten too. So a consent forged there lasts until the next landing at most. A setting in the clone's git configuration holds what nobody reviewed. One ordinary command writes it, of the kind an agent runs while setting a clone up, and it lasts until someone removes it.
- **A flag the caller passes to say the person consented.** Rejected. The backbone could not tell it from one an agent passed by habit, so the consent would bound nothing.
- **Hold what a kind removes for a set time, and require a hold to qualify.** Not taken; see Rationale, "Why a copy is not a hold".
- **Take the person's answer only at a terminal.** Rejected: a person who runs no commands could then remove nothing without a consent, and the rule already takes their confirmation in a session.
- **Let the person's word set every protection aside.** Rejected: some protections guard what no listing shows the person, so a word could not confirm their loss.
- **Let the word set no protection aside.** Rejected: an item held by a protection the person can see and does not want would then never go.
- **A size limit that removes.** Rejected: size says nothing of whether a thing is in use, so it would be a guess no person sized in advance.
- **Bounds the configuration sets.** Rejected; see Rationale, "Why one entry per kind, holding only yes or no".
- **Nest the keys in the block that holds the default branch's declaration,** and leave COR-072 point 9 as it reads. Not taken. That block has no bearing on the keys, and every later top-level key would meet the same choice; see Rationale, "Why a top-level block, and COR-072 point 9 narrowed".
- **A resolver of the consent's own for the default branch.** Rejected: two resolutions drift, which COR-054 point 5 rules out; the stricter reading is a mode of the one computation.
- **Keep the mark and the refusal in the person's configuration on the machine,** as COR-072 point 11 keeps its mark. Not taken: a run confined to the repository would need a place outside it to write; see Rationale, "Why the mark lives in the clone, outside its working trees".
- **Let a configuration command write the key on a confirmation flag.** Rejected. See Rationale.
- **Require a terminal at each clone's first run.** Rejected. The person would have to run a command in each clone, and a removal meant to run with nobody asked would wait for one.
- **Let the run after the one that showed the words remove.** Rejected: an agent may start it a moment later, in the same landing, before anyone has read the words.
- **Take a stop back only at a terminal.** Rejected: the person runs no commands, so a stop would hold for good.

## Implications

The edits this record makes to accepted records and rules are made in its change once it is accepted (COR-066 point 5).

**Accepted by a person, together with the architecture record that realizes the first kind, this record first.** This record loosens two rules of the backbone's loaded set, lets an agent start a removal on its own, narrows when the delegation setting reads as ask, and raises a rules file's budget, each of which stays a person's at every delegation level (COR-072 point 7, its "Who accepts or who merges", "What gates a merge or an acceptance", "What agents may run, write, start or reach" and "Raising a rules file's budget"). So a person accepts it, never the delegate. The person accepts it and the architecture record that realizes the first kind in the same change, together, this record first. The two rule edits name the command that architecture record decides, so the command's name is fixed when this record is accepted. Any record of a component that runs that kind is accepted after both, since it rests on both.

**COR-054 is refined in place,** its decision standing. Point 5's first sentence, "The backbone computes the resolution in one place and exposes it through one reading command, in machine-readable form, as its other readings are (COR-050, Implications): the default branch, and a comparison's base with where the current branch left it.", is followed by:

> The same computation also exposes a stricter mode, for a reader that must not rest on a branch nobody reviewed: it resolves as point 2 does but never answers with a local branch, and answers only where the configuration at the resolved tip declares that branch, an absent declaration declaring its default, and where the clone holds its own record of the remote's default branch, that record names the same branch. Otherwise it reports, as point 4 does, and names which source named which branch (refinement per COR-078).

**COR-072 is refined in place,** its decision standing. Point 9's bullet "**What cannot be read reads as ask.**", whose second sentence "So does a configuration that holds a top-level key no record owns, which may be the setting misspelt." reads:

> So does a configuration that holds a top-level key no record owns whose name is near enough the setting's own to be it misspelt, by a measure the architecture record that realizes this record states (refinement per COR-078). Another top-level key no record owns leaves the setting as it reads, and validation fails the key (COR-048 point 4).

**Rules of the backbone's loaded set.** Each edit adds words to the rule's statement, and its anchors gain the point of this record it follows.

- **The rule on destructive operations (RS-OPS-008)** gains, after its last sentence:
  > An unattended run of `pkit workspace clean` on a standing consent the default branch holds needs none, for the kinds it consents to and nothing a caller names (COR-078).

  The exception covers the unattended run alone: a run on the person's word removes only the items that word names, which is the confirmation the rule already asks (point 9). Its friction container's `unanchored-because` is replaced by `anchors: {record: ["COR-078#7"]}`. Its origin's `why` gains, at its end: "A kind of removal whose bounds are checks in code may be confirmed once, ahead, by a consent the user gives in the project's configuration, in a change held for them. A word in a session confirms only the removal it names, at the time, and never stands as such a consent (COR-078)." Its origin's `date` moves to the date this record is accepted, since an origin says when the rule as it reads was decided (COR-051 point 5).
- **The rule on intermediate files (RS-OPS-016)** has its clause "and once done remove only what you wrote, with `pkit workspace remove`, never `rm`, since the folder is shared" read:
  > and once done remove what you wrote with `pkit workspace remove`, never `rm`, and what others wrote only through `pkit workspace clean` (COR-078), since the folder is shared

  Its anchors gain `"COR-078#7"` and `"COR-078#9"`, and read `{record: [COR-028, "COR-078#7", "COR-078#9"]}`. Its origin's `why` gains, at its end: "What others wrote leaves only through the backbone's cleanup, for the items the user names at the time, or by a run on a standing consent the user gave in the project's configuration (COR-078)." Its origin's `date` moves to the date this record is accepted, as the first rule's does (COR-051 point 5).
- **The set's version** goes from 9.0.0 to 9.1.0. COR-051 point 7 asks a new major version where an accepted rule is withdrawn, superseded or tightened, an extension point is removed, an accepted rule is added, or what the set inherits changes. Neither edit does any of these. The first adds an exception that lets a run remove without a confirmation, so it loosens its rule. The second rests on a premise the person confirms in accepting this record: before this edit, the rule forbade removing others' files from the workspace outright. On that premise, letting them leave only through the cleanup takes away nothing the rule allowed before, so it loosens the rule too. So the set takes a new minor version, as it did when the rule on destructive operations first let an agent remove what it made itself.
- **The set's budget** goes from 2668 words to 2706. The loaded file holds 2668 words, its budget, so it has no room. The two edits add 38 words, 29 to the first rule and 9 to the second, counted as the rules file's check counts them. The raise is the person's (COR-069 point 4), and this record names it so that the person who accepts the record accepts the raise beside the words that need it.

**Not edited.** COR-048 stands: this record owns its two keys and their block under point 2, and extends the schema. COR-072 point 7 stands (Rationale, "Why the delegation setting's limit stands").

**What carries it out.**

- **An architecture record realizes each kind,** and says how it meets point 1: its bounds and its checks, the name of its entry, what a removal loses, any copy it keeps, its words, how a person keeps a file from it, and its reports and record. It also realizes point 9's listing and run, names the protections the word may set aside and those it never may, and realizes point 10's warning and what the limit counts.
- **The schema** of the backbone's configuration gains `cleanup` among its top-level properties, holding `standing-consents` and `space-limit`, and nothing else. Validation fails an entry that names no kind the backbone defines, and a limit that is not a size.
- **The stricter reading of the default branch** is the mode COR-054 point 5 gains above, of the backbone's one reading command, realized by the record that realizes the first kind.
- **The CLI reference** documents the block and both keys in its configuration table, with this record as their owner and their writers.
- **Point 5's mark and point 4's refusal** are realized by the record that realizes the first kind, in the clone and outside every working tree.
- **Stands on these records, all accepted:** COR-048, COR-051, COR-054, COR-064, COR-066, COR-068, COR-069 and COR-072.
