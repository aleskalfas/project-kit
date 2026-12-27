---
id: DEC-020
title: Work that settles or changes a shared main choice starts with a design brief, an architecture record the person accepts
status: accepted
date: 2026-12-23
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** where the pieces of new work would share a main choice of the system that is open, or the work changes one an earlier brief made, the architect first writes a *design brief*: one to three pages, with one main picture and others where they help, saying what is built, how, on which technology and why. The first page is enough to decide from; the rest holds the details. The brief is an architecture record, so its choices bind the pieces. The person always accepts it themselves, and only then is the work sliced. They are not asked to approve each piece's design, and get a short summary at the end. They still approve plans, merges and closes ("The cost").

Say one repository is to publish results that another reads. One point chooses pinned releases of plain tables over a shared database, because a reviewer can read every changed row. The person accepts. Halfway through, the releases prove too slow. The architect writes a new brief that replaces the first, and the person accepts it.

## Context

The person wants to steer the design of new work without approving each piece. A foundation's records reach them one choice at a time ([project-management:DEC-060-foundation-before-slices] point 2). A parent's sketch names, in a few lines, the modules its pieces touch, what they add and how that fits the architecture ([software-engineering:DEC-010-design-before-code] point 2). Neither shows how the whole works, on what technology, and why.

## Decision

**Where a work's pieces would share an open main choice, or a work changes a main choice of a standing brief, it starts with one design brief: an architecture record of one to three A4 pages up to its Implications, whose first page stands on its own, with a main picture and any others the problem needs, that holds the main choices, each with its reason. The architect writes it, and the person alone accepts it, before the work is sliced or anything is built on it.**

*The work* is what DEC-060 plans together, a *piece* is a piece of work ([software-engineering:DEC-006-development-process] point 1), and *the person* is whoever approves the plan.

### 1. Which work takes a brief

- **A main choice** is a system's main parts, its storage, a framework, its architecture style, a pattern that decides how its main parts work together, or how it meets another system.
- **Shared and open.** Work whose pieces would share an open main choice needs a foundation, and DEC-060 point 1 says when a choice is open, one being replaced included. The brief is that foundation's record.
- **One piece's own choice takes no brief,** unless it changes a main choice of a standing one (point 6). It gets an ordinary record with that piece. A brief for a changed main choice takes a Task of its own, which the piece waits on, as a change to a foundation does (DEC-060 point 5).
- **The plan says which.** Every plan the person approves carries one line, "Design brief: yes" or "Design brief: no, because …", so they can ask for one the planner left out.

### 2. What it holds

A brief is one decision, the system's design, with a point for each part of it ([pkit:COR-058]). An opening comes before the four sections of every record ([pkit:COR-025]):

- **Opening, the first page:** what is built and for whom, in two or three sentences, the main picture, and one line for each main choice with its reason. A person can accept the brief from this page, and turns to the rest to ask why. A line only shortens its choice's point, which governs where the two differ.
- **Context:** the need.
- **Decision:** how it works, the main case in numbered steps, along a picture where one helps. Then a point for each main choice, with its reason and what it was chosen over, and a point for what is left out on purpose.
- **Rationale:** only what spans the choices, and the risks, each with its guard.
- **Implications:** the edits to accepted records.

The foundation's other architectural choices are points too. A main choice always stays a point of the brief. Another choice that does not fit under the cap takes a record of its own, which the brief cites, as it cites a choice an accepted record already holds.

**Libraries.** In a chooser's scope ([software-engineering:DEC-016-technology-choices]), a library that is itself a main choice, such as a framework or an embedded database, is decided by the brief, and its line in the table names the brief as what decided it. Any other library the chooser may decide is left to it, and is no point of the brief.

**At most three pages,** counted from the opening to the end of the Rationale as 1,450 words, each picture counting as 200 and the opening's text as at most 250. Superseded-by lines and refinement pointers do not count. A brief is as short as its choices allow, and a small one may end with its first page and a few lines under each section.

**Marked by a field.** A brief's front matter carries `design-brief: true`, a field software-engineering defines, which validation lets pass (COR-058 point 7). A check software-engineering adds to validation ([pkit:COR-055] point 3) reads it, and fails a marked brief that is over the cap, lacks a section, the main picture or point 5's line, or holds a picture identical to a shipped example. It skips a superseded brief. A brief without the field escapes the check, and only a reader can notice.

### 3. The pictures

- **One, and as many more as the problem needs.** The main picture shows the system, its main parts and what they talk to. Another is added only where it shows something the words explain poorly, such as how data moves, what happens in what order, or a layout before and after. None uses a formal notation.
- **Drawn by hand, by default.** The architect writes the shapes as SVG, by a short guide software-engineering ships with two examples.
- **Started from copies.** The architect can create no file, so whoever dispatches it, the *dispatcher*, stamps the record, fills it from the brief's template, and copies an example beside it for each picture the architect asks for, where the architect may edit ([pkit:COR-024]).
- **Looked at before the person does.** The architect cannot see how a picture looks. So the dispatcher opens each, and sends them back at most once, only for a fault that needs no taste to see: cut or overlapping text, a missing label, an arrow to nothing. It tells the person of any fault left, or that it could not look.
- **The text governs** where the two differ.

### 4. Who writes it, and who reads it first

- **The architect writes it** where the project deploys it, and the builder otherwise (DEC-060 point 2).
- **The dispatcher runs the check,** then starts the readers, each where the project deploys it: the critic, then another run of the architect, which judges how the brief fits the system and never gets the author's notes.
- **Both only advise** (COR-024), and the person sees what the author left unresolved.

### 5. The person accepts it, at every level

- **In its change,** once their questions on it are answered and before work rests on it ([pkit:COR-066] point 1), and so for each later edit that alters what it decides.
- **Never the delegate.** This record keeps the question for the person and places it at no level ([pkit:COR-072] point 13).
- **Said in the brief.** The template carries a fixed line: "Accepted by the person alone ([software-engineering:DEC-020] point 5)". So the brief itself asks for a person's consent, a kind COR-072 point 7 holds at every level, and the delegate and the acceptance reviewer both read the whole record for such a kind (its point 6).

### 6. A brief covers its own work

- **Where a new brief changes a main choice of an older one,** its main parts among them, it supersedes the older brief and restates what stands, so one record shows the whole. It carries over the older brief's refinement pointers, and its change has each line of the table that names the older brief name the new one.
- **Where it only adds,** the older brief stands, and gains a refinement pointer to the new one. So does a brief that one piece's own record adds to.
- **A change found while building** goes through a piece of its own (DEC-060 point 5). A piece that would depart from the brief makes no other choice: it waits or, where its review needs the change at its base, steps back once the person agrees ([project-management:DEC-097-step-back] point 1).
- **What catches a departure.** A reviewer of a sketch or a piece's design may block it by citing the brief's point (DEC-010 point 5). Nothing required compares any other piece's change with the brief.

### 7. A summary when the work ends

Before the person authorises closing the EPIC of a work with a brief, whoever closes it posts a short summary there, or on the piece's Task where the work has no EPIC: what was decided without them, each library added, and what changed in the brief. It draws on the merged changes, their records and, in a chooser's scope, the table (DEC-016 point 1). Only the person asked to close checks that it was posted.

### 8. Work already begun

Work already sliced when a project takes this record goes on without a brief, as does a foundation with an accepted record.

## Rationale

**Why one record for all the choices.** Storage, parts and integration constrain one another, so the person judges them together.

**Why only shared main choices.** A foundation settles these before slicing already, so this is no big design up front (DEC-006 point 2).

**Why replaced whole.** An overview corrected by later records stops being one. The price is a rewrite.

**The cost.** Around a brief the person still stops to:
- approve the first plan, and the second, and schedule the work;
- accept the brief, any record beside it that no delegate may accept, and the conventions the walking skeleton writes;
- authorise closing the foundation, each later Feature and the work, and each merge.

Today only the merges can go, at COR-072's level *land* and above, once the component that merges applies it, and never for the change that holds a brief. Later records may place other stops at a level (its point 13). A piece's design reaches the person only where its review stops or a block is contested, or where the project names them its reviewer (DEC-010 point 5).

### Alternatives considered

- **One page in all.** Not taken: with its picture a page holds about 250 words, so the reasons and the options set aside would go, which are what the person judges.
- **A set number of pictures.** Not taken: one problem is clear from a single picture, and another needs one for each step.
- **A document outside the records.** Rejected: a choice that binds later work belongs in a record (DEC-006 point 4).
- **Diagrams generated from text.** Not the default: on one sample brief drawn both ways, the generated ones tangled past a few boxes.

## Implications

- **Rests on** DEC-016, accepted first.
- **Edits to accepted records,** made once the person accepts this one (COR-066 point 5). Each refines, by added words alone, and takes *(refinement per [software-engineering:DEC-020])*:
  - **DEC-060 point 1,** in every project, after its sentence on what settles a choice: *A choice the work sets out to replace counts as open, where its Tasks would share the new one.* Its Rationale, "Why the trigger is a shared choice, and not new work", gains: *What settles the old choice settles nothing about the new one, which each Task would otherwise make alone.*
  - **DEC-060 point 2,** "The records first": *Where software-engineering is installed, one design brief holds the main choices, a point for each.*
  - **Step 5 of [project-management:DEC-029-project-manager-agent-shape]:** *Where software-engineering is installed, the plan carries the line "Design brief: yes" or "Design brief: no, because …".* DEC-029 step 3 and [project-management:DEC-059-topology-of-seats] point 7 restate DEC-060's trigger, and follow it as edited.
  - **[project-management:DEC-006-state-machine-and-cascade],** "Closure cascade": *Where software-engineering is installed and the work has a design brief, the agent posts the work's summary before it prompts for the close of its EPIC.*
  - **software-engineering's own DEC-006, point 9:** *A choice the work sets out to replace counts as open where its pieces would share the new one (DEC-060 point 1), and one design brief holds the main choices, a point for each.*
  - **[software-engineering:DEC-016-technology-choices] point 2,** "The gate": *A library that is a main choice of a design brief is decided by the brief, which only the person accepts, so the chooser approves none such.*
  - **[software-engineering:DEC-003-purpose],** its list of how each part works: *Work that settles or changes a shared main choice starts with a design brief, an architecture record the person alone accepts ([software-engineering:DEC-020]).*
- **Accepting this record** is the person's, since it settles who accepts a record (COR-072 point 7).
- **Work, each Task citing this record:**
  - in software-engineering: the template, examples and drawing guide; the check; the dispatcher's instructions; the documents. Its changeset declares `requires_capabilities: {project-management: release}`;
  - in project-management, with its own changeset: the planner's procedure, with the plan's line, the brief as the foundation's first Task and the summary, and the project manager's storyboard, whose first Task records a framework choice.
- **No migration:** the check reads only marked records.
