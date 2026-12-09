---
id: COR-067
title: Each accepted point is marked where the system carries it out
status: accepted
date: 2026-10-26
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** once a record is accepted, each of its points is marked where the system carries it out. An artefact, such as a document, names the point as one it carries out, beside its anchors on what carries it out, and also anchors the point itself. A mark that breaks the rules of a mark fails validation, and marks nothing. A reviewer checks each mark, and friction, the check that asks whether an artefact still holds when what it rests on changes, asks again whenever what the mark anchors changes, or the point does. A point that needs nothing to carry it out says so in its record, and a person, or the delegate where the delegation setting lets it, accepts that with the record (refinement per COR-072). A point that commits to build later, once a condition holds, is named so in its record too, with that condition. One command lists the decision debt: what is proposed on the default branch, each accepted point neither marked nor named as needing nothing, as overturned or as taken up, the deferred builds no artefact marks apart from the rest, and each mark gone stale or deferred (refinement per COR-076). A project chooses when it starts tracking.

## Context

[COR-065](COR-065-records-and-projection.md) makes the rest of the system, where an accepted record decides, its projection. Nothing yet shows, for each point of an accepted record, whether anything carries it out. A decision can be accepted and forgotten, with no sign anywhere that the system never followed it.

[COR-050](COR-050-anchors-and-friction.md) already gives an artefact anchors, including anchors on one point of a record, answers when what an anchor stands on changes, a reviewer who checks the answers a change writes, and debt derived from history. [COR-066](COR-066-accepted-before-landing.md) has a record reach the default branch only accepted.

## Decision

**Each point of an accepted record is marked by an artefact that declares it carries the point out, or is named in its record as needing nothing to carry it out. The decision debt is derived from those marks and names, and one command lists it.**

### 1. A point is marked by an artefact that declares it carries the point out

An artefact other than a record, held in a declared place (COR-050 point 1) and not under an excluded path (COR-050 point 7), marks a point of an accepted record when it names that point, in a field beside its anchors, with those of its anchors that name what carries the point out: code, a schema, a skill, a configuration or other content. Each anchor a mark names is one of the artefact's, and not an anchor on a record. A mark names none only where the artefact's own text carries the point out, such as a specification that states a rule. The artefact also anchors the point it marks, on the point itself or on its record whole. The mark rests on both: a change to what its own anchors name asks whether the artefact still holds, and so does a change to the point, through the anchor on it.

A record whose decision has no points, or holds them in list form ([COR-058](COR-058-record-points.md) point 2), is **tracked whole**: a mark names the record, and marks it whole.

An anchor with no mark marks nothing. An artefact may anchor a point it rests on, states, plans or says is not yet carried out, as COR-050 point 2 allows, and the point stays debt. A record marks no other record's points, since it decides and carries nothing out.

Validation fails a mark in each of these cases, and a mark that fails marks nothing:
- it names an anchor its artefact does not hold, or an anchor on a record;
- its artefact anchors neither the point it marks nor that point's record whole;
- its artefact is a record.

Validation fails a mark of a proposed record's point in the same cases, and the mark counts once its record is accepted.

The work that carries a point out writes or updates the artefact with its mark, in the same change, as it writes the answers that change owes: that is how an agent marks a point carried out. A point the system carries out with no artefact describing how stays on the list, so the debt also shows what is undocumented. A project that keeps no artefact in a declared place has all its points as debt, and may leave tracking off (point 4).

A mark is not a proof. It says where its writer judged the point is carried out. It is not one of its artefact's anchors, so adding, changing or removing one asks for no revalidation (COR-050 point 6), though the anchor on its point does where the change adds that anchor. For a change, friction's change check lists the marks COR-050 point 1 gives, among them each mark the change adds, removes or changes, and the marks of each artefact the change asks an answer of or whose content it changes. A reviewer other than the mark's writer works from that list:
- It checks each mark added or changed against what its anchors name.
- It checks that the change removes each mark it leaves untrue. A change that leaves the artefact saying the point is no longer carried out removes the mark.
- Where the change defers the artefact's answer on an anchor a mark rests on, the reviewer leaves the mark to the deferral's follow-up, and the decision debt lists the mark until it is answered (point 3).
- A mark the change removes needs no check. It is listed so that the reviewer sees the debt the removal adds.

The reviewer blocks the merge where a mark does not hold, or a direct commit to the default branch, as it would for an answer. A mark goes unchecked only where an answer would: where a person skipped the review on record, or the project chose no reviewer (COR-050 point 3). Friction keeps asking whether a mark holds after.

### 2. A point that needs nothing to carry it out is named in its record

A point of an accepted record that needs nothing to carry it out, because it decides a principle no artefact carries, is named in the record's front matter as having **nothing to carry out**, with a sentence saying why. A record tracked whole is named so only where none of it needs carrying out. A person accepts each name with the record, or, for a name added to an accepted record, in the change that adds it, whose check of a change on records lists the name among that record's edits. The delegate accepts a name only with a record it accepts, where the delegation setting lets it, and never one added alone (refinement per COR-072).

A point with a heading that a later accepted record overturns whole owes nothing while that record stands: the overturning record names it in its own front matter. A point overturned in part is not named, and owes a mark for what stands. The overturned record gains only the top line the specification gives it. A record tracked whole stays tracked whole when part of it is overturned.

A point that commits to build a part once a condition outside the planned work holds is named in the record's front matter as a deferred build, with that condition, its start (refinement per COR-076). The name is accepted as a name of a point needing nothing is, and is not text an anchor on the record stands on. It does not take the point off the debt: the point is built once an artefact marks it, and an anchor shows nothing built. A later accepted record that takes up a deferred build, deciding how it is built, names it in its own front matter, as an overturning record names what it overturns, and the point owes nothing while that record stands.

Validation warns ([COR-055](COR-055-validation.md) point 4) of a mark or a name for a point its record does not hold as a live point, and of a point both marked and named as needing nothing or as overturned. It also warns of a mark or a name of the whole of a record whose points have headings, which counts for each of its points until it is moved to them. Every other point no artefact marks is debt until one does.

A rule is not marked: the checks that enforce it, where a project runs them (COR-051 point 2), and the reviewer that judges a change against it ([COR-057](COR-057-rule-set-reviewer.md)) carry it out.

### 3. The decision debt is derived, and one command lists it

The **decision debt** of a project is derived from its records, the artefacts that mark them, and their history, each time it is read, and kept nowhere (COR-050 point 9). One command lists it:

- each proposed record or rule of the project's own on the default branch, with its age, which COR-066 points 1 and 4 have a person settle;
- each point of an accepted record of the project's own that is tracked (point 4), or each such record tracked whole, that no artefact marks, no record names as needing nothing, as overturned or as taken up, and its record does not name as a deferred build, with the age since it was accepted;
- each point of an accepted record of the project's own named as a deferred build, tracked or accepted before tracking, that no artefact marks and no record names as overturned or as taken up, apart from the rest, with its start (refinement per COR-076);
- each mark whose artefact is stale or deferred on an anchor the mark rests on (point 1), as friction reports it.

A record superseded whole owes nothing. A record or rule a project receives from elsewhere is never its debt. The command reads only what the repository holds, and fails nothing.

### 4. A project chooses when tracking starts

A project turns tracking on with a key in its backbone configuration that this record owns ([COR-048](COR-048-backbone-configuration.md) point 2). With the key absent, tracking is off and the debt is not listed. The key counts as the default branch holds it, so a change that turns it on or off counts only once it has landed. Its writers are an install and a change a person authorises, each with consent as COR-048 point 5 asks. An upgrade does not write it.

The **starting line** is the first commit, along the default branch's own line of commits, that turned tracking on. Turning tracking off stops the listing, and turning it on again keeps the line where it was. A point is **tracked** when the change that added it to an accepted record, or accepted its record, reached the default branch after the starting line, and so is a record tracked whole. A point converted from a list (COR-058 point 9) is as old as its record. A point split from another (COR-058 point 4) under a new id counts from the change that split it.

A point or record accepted before the line is listed apart, as accepted before tracking, until an artefact marks it or a record names it, and no later edit ends that. No one owes it backwards: that list is expected to remain, and shrinks as changes touch its records. A point named as a deferred build is listed with the deferred builds instead (point 3), whenever it was accepted (refinement per COR-076).

## Rationale

**Why a mark is declared, not read from any anchor.** An anchor on a point carries other relations: a design written before the code anchors the point it plans, and a requirement anchors the decisions that answer it. Counting every anchor as a mark would clear the debt before the work is done. A mark names the anchors on what carries its point out, so a decision carried out and later undone asks again when that content changes. A reviewer checks the mark, and each point is tracked on its own. The record stays free of paths, and a change to busy code asks for answers only from the artefacts that describe it. Marks also lead from a changed path to the points it carries out, for the reading COR-065 point 7 asks.

**Why a mark needs an anchor on its point.** A mark says the artefact carries the point out as the point reads. Friction asks an artefact again only when what one of its anchors stands on changes (COR-050 point 5). Without an anchor on the point, a change to the point's text would leave the mark unasked, though its claim may no longer fit. With it, that change makes the artefact stale, and its revalidation is where its writer judges whether the mark still holds. Where that revalidation is deferred, the decision debt lists the mark until it is answered (point 3), as it lists one deferred on the mark's own anchors, so the claim stays in sight. Requiring the anchor, rather than counting the mark as one, keeps the anchors the one list friction reads.

**Why a broken mark fails validation, and marks nothing.** A broken mark claims a point is carried out on grounds no check can trust. Counted, it would take its point off the debt, or show a deferred build built, on that claim. A mark that names an anchor its artefact does not hold names grounds friction never asks the artefact about. One that names an anchor on a record names no content that carries the point out. One whose artefact anchors neither the point nor its record goes unasked when the point changes. A record marks nothing at all (point 1). Marking nothing errs toward the debt, where the point stays in sight. Validation fails each case because each is a break the artefact's own block makes in itself, which the change that writes the block can always mend there (COR-055 point 1). A mark of a proposed record's point is held to the same cases for that reason: let through while its record is proposed, a broken one would fail instead in whichever change accepts the record, far from the block that broke.

**Why point 2's cases are only warned of.** They follow from a change to a record, made apart from the artefact: a point retired, a point overturned, or a record given headings. Failing them would fail that change for every artefact that marks the point. Where an artefact anchors a point its record does not hold at all, that anchor is dead and fails validation (COR-050 point 7), so such a mark fails through its anchor. Where it anchors the record whole, point 2's warning alone shows it.

**Why a mark asks no revalidation of its own.** A revalidation says an artefact's content still holds against its anchors, and a mark is neither, sitting in the container (COR-050 point 5) beside the anchors. What a mark needs is a reviewer reading it against what its anchors name, which the change check's list gives. A revalidation as well would be an answer with nothing behind it.

**Why the change check lists a mark by its text.** The reviewer judges the writer's claim that these anchors carry this point out, and only the mark's text makes that claim. So the list holds each mark a change writes, rewrites or drops, and a mark that names a different set of anchors under the same point makes a new claim. A mark that starts counting with its text unchanged, as when its record is accepted, makes no new claim, and its reviewer checked it when it was written. An artefact that starts to count for marks, however it gets there (COR-050 point 1), brings each of its marks before the reviewer, since none was checked as a mark where the artefact did not count. One that stops counting takes its marks off, as removing them would. An artefact moved while it counts is the same artefact, and brings only the marks the move changes. A change may also leave a mark untrue without touching it, by changing what carries the point out or what the artefact says, so the marks of each artefact the change asks an answer of, or whose content it changes, are listed too, and the reviewer can check the removal point 1 asks for.

**Why the name sits in the record.** That a point needs nothing to carry it out says what kind of choice it is, not how far the system has got. It changes only when the point does, so it sits with the point's text and is accepted with it, by a person, or by the delegate with a record it accepts under the reviewers the delegation setting names, never by an agent alone (refinement per COR-072). These names change nothing an artefact resting on the record relies on, so they are not text an anchor on the record stands on. A person asked to read many such names at once would stamp them, so the list of points accepted before tracking is cleared as changes touch its records, not all at once. A point a later record overturns is named in that record, since the overturning is that record's decision, and the overturned record gains only the top line the specification gives it. A point that commits to build later is named the same way, for the same reasons, and a point a later record takes up is named in that record, as an overturned one is (refinement per COR-076).

**Why a point not yet carried out has no entry.** It is the debt, and the list shows it with its age. A line in an artefact saying the work is still to come informs that artefact's readers (COR-065 point 6); the list is where the lag is tracked.

**Why the debt is derived.** A stored list of open decisions drifts from the records and the code. Derived from the marks, names and history each time, the debt is always what the files say, as friction's debt is.

**Why tracking waits for its key, and its line is held by the default branch.** A project that adopts this has many accepted points with no marks. Counting every old point as debt would bury the debt that matters under history no one will answer soon. So a project starts when it chooses, and a new one starts at once. Order read along the default branch's own line counts a record accepted on a branch from when it landed. A split point's new id records no origin, so it counts as new.

### Alternatives considered

- **Every anchor on a point marks it.** Rejected: anchors carry other relations, and the debt would clear before the work is done.
- **A separate answer for each point**, saying it is carried out, deferred or needs nothing. Rejected: a second kind of answer beside friction's, with rules of its own, and a "carried out" that stays true after the code that carried it out is gone.
- **The record anchors the code that carries it out.** Rejected: a record's anchors cover the whole record, so a record carried out in part leaves the debt; a change to busy code would ask for answers from every record anchoring it; and code a record anchors would count as described when no document describes it.
- **A field in the record that marks it carried out.** Rejected: it is state inside the choice, and it never goes stale when the code changes. A name for a point needing nothing is not state, so it stays.
- **Names kept in the project's answer folder** ([COR-062](COR-062-answers-in-own-files.md) point 2). Rejected: a name is part of the choice the person accepts, so it belongs with the record's text and its acceptance.
- **The overturned record names its overturned points.** Rejected: it would carry, beside its top line, a decision another record made.
- **A mark counts as an anchor on its point,** so the artefact writes none. Rejected: friction would read anchors from two fields, and what an artefact stands on would no longer be one list.
- **A mark of a point its artefact does not anchor is warned of,** as point 2's findings are. Rejected: the mark would go unasked when the point changes, and the break is the artefact's own to mend.
- **A broken mark is reported, and still counts.** Rejected: it would take a point off the debt on a claim no check can trust.
- **A mark of a proposed record's point fails nothing until its record is accepted.** Rejected: a broken one would fail in whichever change accepts the record, for every artefact that marks its points, far from the block that broke.
- **A mark asks for a revalidation,** as a change to an artefact's anchors does. Rejected: it would be an answer with nothing behind it, where a reviewer's check is what a mark needs.
- **The change check lists each mark by its effect,** each that starts or stops counting between the base and the head. Rejected: a mark that starts counting as its record is accepted makes no new claim, and the reviewer would be asked again of every mark on a record each time one is accepted.
- **The debt lists a mark only where its artefact is stale or deferred on the mark's own anchors.** Rejected: a mark whose point changed, on an artefact that deferred its answer, would count as carried out with nothing showing that no one has checked it since.

## Implications

- **COR-050** is refined in place, the refinement citing this record: an artefact may hold marks in its block, under a key that record names, each naming a point and anchors of its own; validation fails a mark in the cases point 1 gives; friction's change check lists, for the reviewer of marks, each mark a change adds, removes or changes, each mark of an artefact that starts or stops counting for marks, and the marks of each artefact a change asks an answer of or whose content it changes; and a record's names of points needing nothing, of points it overturns or takes up, and of its deferred builds, are not text an anchor on the record stands on (refinement per COR-076). **COR-064** is unchanged: the delegate decides no name, save one it accepts with a record where the delegation setting lets it (refinement per COR-072), and marks are written with the work, as the answers a change owes are.
- **The decision-record specification** gives the front matter that names points needing nothing, and the points a record overturns, and its check of a change on records lists a change to those fields among an accepted record's edits.
- **The authoring skill for records and the agent that authors architecture records** name in a record's front matter each point needing nothing, for the person to accept with it, or the delegate where the delegation setting lets it (refinement per COR-072).
- **A command** lists the decision debt, and the backbone configuration holds the tracking key.
- An architecture record realizes this record: the mark's field, the front matter of names, the command and the key, the lookup from a path to the points its marks carry out, and the lookup from a point to the artefacts that mark it (refinement per COR-076).
