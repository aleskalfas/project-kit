---
id: COR-076
title: A build a record leaves for later is named in its front matter, and an open issue claims it
status: accepted
date: 2026-11-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** sometimes a record commits to change the system only once something outside the planned work happens: "a cache is built once measurements show the same reads repeating". This record calls such a change a *deferred build*, and what sets it going its *start*. The record gives it a point of its own and names that point in its front matter, with its start; it names no issue. Instead an open issue claims the build until the part is built, and no work on it starts before the start holds. The part counts as built only once an artefact *marks* the point, that is, declares that it carries the point out, the same sign on which the *decision debt*, the list of accepted points nothing yet carries out, stops listing it ([COR-067](COR-067-decision-debt.md)).

## Context

Where an accepted record decides, the rest of the system carries its decision out ([COR-065](COR-065-records-and-projection.md)). Each point of an accepted record is marked where the system carries it out, or named in the record as needing nothing to carry it out, and the decision debt lists each point that is neither (COR-067). COR-067 counts only a mark, never an anchor, since a design written before the code anchors the point it plans.

A record can also commit to change the system later. It says the part is built, and that the building starts once something outside the work the project plans holds: evidence it names comes in, an event happens, or a need recurs often enough ([COR-007](COR-007-pattern-extraction.md)). Some such records build the part through a record of its own, written once the evidence is in. That condition is part of the decision, not a shortfall of the system. Nothing says who carries the promise, or how anyone learns that the condition holds. A record accepted with such a promise, and no issue to carry it, can sit unseen while work goes on around the part it left unbuilt, and other work can come to rest on the lack of that part.

Friction holds the like case for an artefact: a deferred answer names an open follow-up ([COR-050](COR-050-anchors-and-friction.md) point 3). A record's promise to build later has no such rule.

A record holds the choice and its reasons, and nothing of how far the system has got (COR-065 points 5 and 6). An issue number in a record would be such a thing: it says which work item carries the build today, which changes when that item is replaced, and is not part of the choice. Whether an issue is open moves outside the project's files, so validation does not read it ([COR-055](COR-055-validation.md) point 1). And the methodology's core reads no issue tracker: reading one is the discipline of a component a project installs ([COR-014](COR-014-universal-applicability.md), [COR-026](COR-026-agent-placement-by-discipline.md)).

## Decision

**A record names in its front matter, as a deferred build with its start, each change it commits to make once a condition outside the planned work holds, and an open issue claims each from before the record is accepted until the part is built, which only a mark shows.**

### 1. A deferred build is a change the record commits to make once a condition outside the planned work holds

A record leaves a build for later where it decides that the system changes, and that the change starts only once a condition holds that lies outside the work the project plans: evidence still to come, an event outside the project's work, or a need recurring. To build, here, is any change to the system: adding a part, changing one or removing one, a default flipped among them. This record calls such a change a **deferred build**, and the condition its **start**. Two tests tell one:

- **The form of the commitment.** The record says the part *is built once* the start holds, never that it *may be built if* it does.
- **Where the start lies.** No planned work brings the start about. It holds when evidence comes in, an event happens or a need recurs, and someone has to watch for it.

What fails either test is no deferred build:

- **What the record does not commit to build.** A question it leaves open, a scope it leaves out, and an extension it names that a later record may take up if a need recurs decide nothing to build. They owe nothing here.
- **Work meant now, ordered after other work.** A record may mean a part to be built now, and have its building follow another change: a part the record also decides, or work already planned. The order is planning. The part is meant now, the system falls short of the record until it is built (COR-065 point 4), and the decision debt lists the point (COR-067 point 3). A record's list of the work that carries it out, each piece following another, is such an order.

**A build carried out through a later record is a deferred build.** A record may commit that a record of its own decides and builds the part once the start holds. That commitment is a deferred build like any other, and point 4 says how the later record ends it.

### 2. A deferred build is a point of its own, named in the front matter with its start

- **A point of its own.** The record writes each deferred build as a point with its id ([COR-058](COR-058-record-points.md) point 1), whose text states what is built and what starts it, and why the building is put off, as a record gives the reasons for any choice. A point that would decide both a part built now and a part built later is two points. A record in list form, or with no points, is converted first (COR-058 point 9), since a name needs a permanent id.
- **The name.** The record's front matter names each such point as a deferred build, keyed by its id, with its start in one sentence, such as "once measurements show the same reads repeating". It names the point and its start, and nothing else: no issue, no date and no state of the work.
- **Its field.** The decision-record specification fixes the name's field and layout, with those of the names COR-067 point 2 gives a record's points, so that the three read as one.

### 3. The name stays, repeats its point, and is accepted as the record is

- **It is part of the decision.** The name says what kind of commitment the point makes, not how far the system has got. Nobody removes it when the part is built. A later record that overturns the point, or takes it up (point 4), leaves it as it stood, as an overturned point stays (COR-058 point 5).
- **It never decides alone.** The point's text decides what is built and what starts it, and the name repeats them for a check that reads a field. A name that does not match its point's text, one for a point that commits to nothing or one with a start the text does not give, is a defect, which authoring and review catch (point 6), mended by bringing the name to the text. A change to what is decided, such as a point made to commit or its start changed, is a change to the point's text, made as any change to an accepted record is, and the name follows it.
- **A person accepts it.** A person accepts each name with its record, or, for a name added to an accepted record, in the change that adds it, as for a name of a point needing nothing (COR-067 point 2). The delegate accepts a name only with a record it accepts, where the delegation setting lets it, and never one added alone ([COR-072](COR-072-delegation-levels.md)).
- **No anchor stands on it.** A change to the names changes nothing an anchor on the record stands on (COR-050, as this record refines it below). What a dependant rests on is the point's text, which states the same promise.

### 4. An open issue claims each deferred build, and the record names none

- **The duty.** From before the record is accepted until the duty ends, at least one open issue in the project's issue tracker ([COR-008](COR-008-git-conventions.md)) **claims** each deferred build: it says, in a form that tooling reading the tracker can read, that its work builds that point. One issue may claim several deferred builds, of one record or of several, and several issues may claim one.
- **Where the duty ends:**
  - once the part is built (point 5);
  - once an issue that claims it closes as completed, and a person, shown at the close that no artefact marks the point, judges the part built. The point then owes only a mark: it is listed apart, as closed as completed and not shown built where the tracker is read, and counts as built only once an artefact marks it (point 5);
  - once a later accepted record **takes up** the point, deciding how the part is built: it names the point in its own front matter as one it takes up, as an overturning record names what it overturns (COR-067 point 2), and its own points then carry the build, each marked, named or deferred as any point is;
  - once a later accepted record overturns the point whole, or one replaces the record whole.
- **Where it holds again.** Where the record that took the point up, overturned it or replaced its record is itself overturned or replaced whole, so that the point stands again, the duty holds again, as for a point newly accepted.
- **A name for a part already built** needs no new issue for that reason. The issue whose change adds the name to an accepted record may claim the point, and its close as completed ends the duty as above.
- **A project's own records.** The duty holds for the records a project authors. A record the project receives from elsewhere owes its claims where it is kept, as its debt does (COR-067 point 3).
- **The record names no issue.** The mapping from a deferred build to the work that carries it lives in the tracker, where a project plans what to build next. Which issue carries it can change without any change to the record.
- **An issue closed with the duty still owed,** dropped or replaced, leaves the deferred build unclaimed. The project has another open issue claim it, or changes the decision so that the part is no longer promised, by a record a person accepts.
- **No work starts before the start holds.** A claim plans the build, and does not let its work start. Whatever hands out the project's work keeps a claim's work from starting until someone has found that its start holds.
- **Where the duty is checked.** Core sets the three moments the claims are checked: when a change makes a deferred build owed, by accepting its record, adding its name or bringing it back into force; when an issue that claims one closes; and in what is shown of the project's work. Core reads no issue tracker. Where an installed component reads the project's tracker, that component decides the form in which an issue claims a deferred build, how its start keeps the work from starting, and how each of the three checks is made. It reads which deferred builds are owed, and which artefacts mark a point, from the backbone (point 5), never from the records itself. A project with no such component keeps the duty by its own means, and has only the checks of the names (point 6).

### 5. A deferred build is built only once an artefact marks its point

The proof that a deferred build is built lies in what carries it out, never in a field of the record. A deferred build counts as built once an artefact other than a record marks its point as carried out (COR-067 point 1), in the state a check reads. That is the sign on which COR-067's decision debt stops listing a point, so a point is built here exactly when it leaves the debt.

- **An anchor shows nothing built.** An artefact that anchors the point, and names no mark of it, may plan the part, rest on it or say it is still to come, as COR-050 point 2 allows.
- **A removal or a flipped default** is marked as any point is: by the artefact that describes the system as the change leaves it, such as the specification that gives the new default, with its anchors on what applies it.
- **A closed issue proves nothing.** A claim closed as completed ends the duty to claim (point 4), never the debt, and no field in the record says the part is built. Where a component reads the tracker, what it shows of the project's work lists such a point apart, as closed as completed and not shown built. The decision debt reads no tracker, so it lists every deferred build no artefact marks apart from the rest, with its start (COR-067 point 3), whatever became of its claims.
- **Where nothing answers, nothing is shown built.** Where the backbone gives no answer to which artefacts mark a point, a check that asks whether a deferred build is built has the answer "not shown built", and holds for a person on it. It never reads a weaker sign, such as an anchor or a closed issue, in its place.

### 6. Validation checks the names' shape, and authoring and review check them against the text

- **Validation,** over the project's own records in the working tree (COR-055 points 1 and 2), and skipping a record received by sync and a superseded record, as COR-058 point 7 does:
  - **fails** a name of a deferred build that keys no point id in a form COR-058 point 1 gives, or gives no start in a non-empty sentence, and a name of a point taken up that names no record's point;
  - **warns,** and never fails, of a name for a point the record does not hold as a live point, as COR-067 point 2 warns of its names; of a point named both as a deferred build and as needing nothing to carry it out, since a point cannot be both; and of a point named as taken up that its record does not name as a deferred build;
  - reads no prose for a commitment, and no tracker.
- **The check of a change on records,** which compares a change with its base (COR-055 point 2, COR-058 point 8), **warns** of a name of a deferred build the change adds for a point a later accepted record overturns whole or takes up, since that point owes nothing to build.
- **Whoever authors a record,** before it is shown for acceptance, names each point that commits to build once a condition outside the planned work holds, and gives each name a point whose text makes that commitment with that start.
- **The reviewer that audits an authored record's disciplines** checks the same both ways: each conditional commitment has its name, and each name has a point that commits.

## Rationale

**Why an issue claims the build.** An issue is where a project plans what to build next. A promise no issue carries is planned by nobody, and comes to light only when someone rereads the record. Friction makes a deferred answer name an open follow-up for the same reason (COR-050 point 3).

**Why the start lies outside the planned work.** Work meant now and ordered after other work is already planned, and the system falls short of the record until it is done, which the debt shows. Counting it as a deferred build would make every order in a plan a promise to claim, and fill the tracker with claims for work already filed. What owes a claim is a part nobody plans yet, because what starts it is not anyone's work.

**Why the record names no issue.** A record holds the choice and its reasons. Which issue carries a build is the state of the planning, which changes when an issue is closed, split or replaced, while the choice stays as it was. In the record, it would need an edit to the record for every change of plan, and an issue number in a record the project receives by sync would need its repository named too. In the tracker, the mapping changes where the plan changes.

**Why the start is named, and holds the work back.** An open issue with no start cannot be told whether its work may begin. A condition of evidence has to say which evidence, or it is never met, and one of an event has to name the event, or nobody watches for it. A claim that let its work start at once would build the part before the condition the record set, which is the decision undone. The start is part of the choice, so it sits with the point, and the name repeats it for a check that reads a field without guessing.

**Why the test is the form of the commitment.** Records name many things they do not build: open questions, scopes left out, extensions a later need may call for. An issue for each would fill the tracker with work nobody chose, and bury the promises a record has made. "Is built once" commits; "may be built if" leaves the choice to a later record. Only the commitment owes an issue.

**Why any change counts as a build.** A removal or a flipped default promised for later is as easy to forget as a part to add, and its readers rest on it as much. A mark proves it the same way: the artefact that states the system as the change leaves it carries it out.

**Why a point of its own.** A name keys a point, and the proof that the part is built is a mark on a point. A point that held a part built now and a part built later would read as built when the first part is, and would never show the second.

**Why the name stays, and never decides alone.** That a point commits to build later is part of what the record decides, as that a point needs nothing to carry it out is (COR-067). Removing the name when the part is built would make the record say how far the system has got, which COR-065 point 6 keeps out of it, and would turn a built promise into one that was never deferred. Whether the part is built is read from the artefacts. The text decides because it is what a reader and a dependant read; a field that could change the decision without its text would decide where nobody looks.

**Why its field is left to the specification.** COR-067 leaves the front matter of its names to be fixed with the record system's schema. A third kind of name laid out here would fix a layout beside two not yet fixed, and the three must read as one.

**Why no anchor stands on the name.** The point's text states the promise and its start, and an anchor on the point or the record stands on that text. The name repeats it for a check. Were the name part of what an anchor stands on, adding a name to an accepted record whose point already commits would ask every dependant of the record to answer for a change to nothing it rests on. COR-067 keeps its names out of what an anchor stands on for the same reason, and both are written into COR-050 together.

**Why built means marked, and only marked.** A field in the record saying the part is built is state inside the choice, and never goes stale when the code changes, which COR-067 rejects for its points too. A mark sits in what carries the part out, a reviewer checks it, and friction asks again when that changes. An anchor carries other relations: a design written before the code anchors the point it plans, so counting it would show the part built from the day the design is written, and silence every check that looks for the build. One sign for both lists keeps a point from reading built here and owing there.

**Why a completed close ends the claim, and not the debt.** At the close, a person shown that nothing marks the point judges whether the part is built, which is the judgement the claim exists to bring about. Asking then for another issue would file work that the person judged done, and that nobody would plan. The files still show nothing built, so the point stays listed, apart, until a mark comes, and nothing reads the close as proof. A name added for a part already built is the same case met later: the issue that adds the name can claim it and close, so no issue is filed only to be closed.

**Why a later record may take a build up.** Some builds are too open to carry out from one point: the record commits that a record of their own decides them once the evidence is in. That later record is how the build is carried out, and its own points owe marks for what it decides. Holding the first point open until something marks it would ask for a mark of a commitment that another record now carries. The later record names what it takes up in its own front matter, since taking it up is its decision, as an overturning record names what it overturns.

**Why nothing answering reads as not shown built.** Where the backbone cannot say which artefacts mark a point, nothing in the files shows the part built. A check that read an anchor or a closed issue instead would teach the project to trust the sign COR-067 rejected. Holding for a person costs a look at each close of an issue that claims a build not shown built, which is the judgement the check exists to ask for.

**Why validation reads only the shape, and the base comparison sits with the check of a change.** A malformed name breaks an invariant this record owns, in the project's own files, so it fails validation as any such defect does. A point named both deferred and needing nothing, or taken up while no record defers it, contradicts itself, so it is warned of. A name added for a point already overturned is a fault of the change, seen only against its base, and validation takes no base (COR-055 point 2). Whether a point's text commits to build later is read from prose, and a reading of prose can only guess. Whoever authors a record and the reviewer of its disciplines read the text with judgement, before the record is accepted, which is when a missing name is cheapest to mend.

**Why core decides the duty and a component checks it.** That a promise is carried by planned work holds for any project, and so do the moments it can be lost: when the promise is made, when the work closes, and between the two. Reading an issue tracker is a discipline a project installs, so the checks that read one live with the component that reads it.

### Alternatives considered

- **The record names the issue that builds the part.** Rejected. It puts the state of the planning into the record, needs an edit to the record whenever the plan changes, and needs the issue's repository named in a record received by sync. The issue names the point instead.
- **The name is removed when the part is built.** Rejected: it would record progress in the record, and erase that the decision was a promise.
- **A mark or an anchor proves the build.** Rejected, as COR-067 rejects counting every anchor as a mark: a page that plans the part anchors its point, and would show it built before any code exists.
- **A closed issue shows the part built.** Rejected: an issue closes on a judgement the files do not hold, and a part may be built by several issues, or not by the one that closed. A completed close ends the claim, and the point stays listed until a mark.
- **A completed close leaves the claim owed until a mark.** Rejected, as "Why a completed close ends the claim, and not the debt" says.
- **Work ordered after other work counts as a deferred build.** Rejected, as "Why the start lies outside the planned work" says.
- **A build carried out through a later record ends only with a mark.** Rejected, as "Why a later record may take a build up" says.
- **Leave it to the review of each record.** Rejected as the only check. A reviewer reads a record once, before its acceptance, and nothing reads it again when its issue closes. Review checks the names against the text; a component checks the claims.
- **Validation warns of prose that reads as a deferred build with no name.** Rejected. A reading of prose guesses, and warns of open questions and extensions that owe nothing. Authoring and review read the text instead.
- **Track deferred builds only as decision debt** (COR-067). Rejected. The debt lists a point until a mark carries it out, so a promise would sit among the lag with no start and no planned work, and tracking the debt is each project's choice. The debt shows a deferred build apart, with its start, and the claim is checked apart.
- **Core reads the tracker.** Rejected: reading an issue tracker is a discipline a project installs, and validation would fail the project for a state outside its files (COR-055 point 1).
- **Fix the name's field and layout here.** Rejected, as "Why its field is left to the specification" says.

## Implications

**This change lands this record, and the edits to COR-050 and COR-067 that it needs, once it is accepted. It builds nothing.** Each build below is work of its own, which follows this change.

- **COR-050 is refined in place, citing this record and COR-067.** In the Decision's lead, the paragraph that reads a record's content gains, after "Nothing in the methodology's container (COR-053 point 10) counts.", the sentence: "Nor do the names a record's front matter gives under COR-067 and COR-076: of its points that need nothing to carry them out, of the points of other records it overturns or takes up, and of its deferred builds with their starts (refinement per COR-067 and COR-076)." So a record anchor, which point 5 has stand on the record's content, stands on none of these names. This applies the part of COR-067's refinement of COR-050 that keeps its names out of what an anchor on a record stands on, and adds this record's names with them. The rest of COR-067's refinement of COR-050, on marks, is left to the work that builds marks.
- **COR-067 is refined in place, citing this record.**
  - In its plain-terms summary, the sentence "One command lists the decision debt: what is proposed on the default branch, each accepted point neither marked nor named so, and each mark gone stale." reads: "A point that commits to build later, once a condition holds, is named so in its record too, with that condition. One command lists the decision debt: what is proposed on the default branch, each accepted point neither marked nor named as needing nothing, as overturned or as taken up, the deferred builds no artefact marks apart from the rest, and each mark gone stale (refinement per COR-076)."
  - Point 2 gains, after its second paragraph, the paragraph: "A point that commits to build a part once a condition outside the planned work holds is named in the record's front matter as a deferred build, with that condition, its start (refinement per COR-076). The name is accepted as a name of a point needing nothing is, and is not text an anchor on the record stands on. It does not take the point off the debt: the point is built once an artefact marks it, and an anchor shows nothing built. A later accepted record that takes up a deferred build, deciding how it is built, names it in its own front matter, as an overturning record names what it overturns, and the point owes nothing while that record stands."
  - In point 2's paragraph on what validation warns of, "and of a point both marked and named" reads "and of a point both marked and named as needing nothing or as overturned".
  - Point 3's second bullet reads: "each point of an accepted record of the project's own that is tracked (point 4), or each such record tracked whole, that no artefact marks, no record names as needing nothing, as overturned or as taken up, and its record does not name as a deferred build, with the age since it was accepted;". A bullet follows it: "each point of an accepted record of the project's own named as a deferred build, tracked or accepted before tracking, that no artefact marks and no record names as overturned or as taken up, apart from the rest, with its start (refinement per COR-076);".
  - Point 4's paragraph on points accepted before the line gains, at its end: "A point named as a deferred build is listed with the deferred builds instead (point 3), whenever it was accepted (refinement per COR-076)." So a deferred build accepted before tracking leaves the list of points accepted before tracking, and is listed apart with its start.
  - "Why the name sits in the record" gains, at its end: "A point that commits to build later is named the same way, for the same reasons, and a point a later record takes up is named in that record, as an overturned one is (refinement per COR-076)."
  - In the first bullet of its Implications, on COR-050, "and a record's names of points needing nothing, or of points it overturns, are not text an anchor on the record stands on" reads "and a record's names of points needing nothing, of points it overturns or takes up, and of its deferred builds, are not text an anchor on the record stands on (refinement per COR-076)".
  - The last bullet of its Implications reads: "An architecture record realizes this record: the mark's field, the front matter of names, the command and the key, the lookup from a path to the points its marks carry out, and the lookup from a point to the artefacts that mark it (refinement per COR-076)."
- **Answers owed by that change.** Editing COR-050's lead changes what every point of COR-050 stands on, so each artefact anchored to COR-050, on any point or whole, owes an answer in the change that makes the edit, as friction's change check asks. The artefacts anchored to the points of COR-067 it edits owe theirs the same way.
- **The decision-record specification** gives the names of deferred builds and of points taken up their field and layout in its Schema, with COR-067's names, adds to "Writing a record" the discipline of naming each deferred build, says what validation checks of them beside "Checking a record's points", and adds the warning of point 6 to "Checking a change's numbering", the check of a change on records.
- **Validation's member for decision records** checks the names as point 6 says, and **the check of a change on records** warns as it says.
- **Friction's change check, and the debt it derives,** leave those names out of a whole record's content, as the edit to COR-050 says, with COR-067's names.
- **The backbone** gives two answers through reading commands, which a component reads rather than reading records or artefacts itself. One lists the project's deferred builds, each with its record, point and start, and whether it is owed at a given state, or ended by a record that takes it up, overturns it or replaces its record, whatever the tracking key of COR-067 point 4 says. The other answers, for a point of a record, which artefacts mark it, the lookup COR-067's marks give.
- **The authoring skill for records, and the agent that authors architecture records,** name each deferred build in the record's front matter, with its start, and say, where they show the record for acceptance, that planned work must claim each before it is accepted. They file no issue; where a component that reads the tracker is installed, its skill files the claim. **The reviewer of an authored record's disciplines** checks each conditional commitment against its name, both ways.
- **A component that reads the project's issue tracker** decides how an issue claims a deferred build, how its start holds the work back, and checks the claims at the three moments of point 4. Where none is installed, nothing reads the claims.
- **A project's accepted records** that commit to build later gain their names as changes touch them, each accepted by a person (point 3), with an open issue claiming each, or with the issue that adds the name claiming it where the part is already built (point 4). A record in list form is converted first (point 2).
- **No migration.** The front matter gains optional names, and no installed state changes shape.
