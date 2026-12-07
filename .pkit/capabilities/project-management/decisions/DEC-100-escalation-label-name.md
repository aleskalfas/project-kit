---
id: DEC-100
title: Project-management's own label is `escalation`, and another name only on the person's confirmation at bootstrap
status: proposed
date: 2026-12-07
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** this record decides what the label that mirrors open escalations is called ([project-management:DEC-099-stuck-tasks] point 3). Project-management declares it as a label of its own, named `escalation` by default, and bootstrap creates it with a mark that says bootstrap made it. Where the project already uses that name for a label of its own, bootstrap leaves that label alone and proposes another name. It creates the label under that name only once the person confirms it, and writes the name into the project's committed configuration. The name counts once that change lands, and bootstrap never changes it afterwards.

Say the team behind a trip-planner web app already marks support issues about cancelled bookings with a label named `escalation`, made by hand. When they install project-management, bootstrap finds that label without its mark, leaves it as it stands, and proposes `escalation-pm`, which no label holds. The person confirms. Bootstrap creates `escalation-pm` with the mark, and writes the name into the project's configuration for project-management. Until the person lands that change, pre-check says it waits to land, and no Task gets the label. Once it lands, every clone reads `escalation-pm` from the default branch, and a Task whose build stops on a question gets that label. The team's own `escalation` label is never put on a Task or taken off one.

## Context

[project-management:DEC-099-stuck-tasks] point 3 has a label mirror each Task's open escalations, so that the person can filter for them in the tracker. A capability declares a label it needs, and bootstrap creates it under its default name where it is missing ([project-management:DEC-042-label-contributions] points D1 and D3). An adopter's own name for a contributed label is put off, since the substrate map is keyed by the classification axes and cannot hold a bare label (its point D5). Project-management may not write a label the project owns ([project-management:DEC-036-substrate-pluggable-adoption] points 4 and 5). A project may already hold a label of the default name, made for its own purposes, and a label made by hand looks no different from one bootstrap made.

## Decision

**Project-management declares the label as its own contribution, named `escalation` by default and marked by bootstrap. Where that name is taken, bootstrap proposes another, creates it only on the person's confirmation, and writes it into the project's committed configuration. The name counts once that change lands, and bootstrap never changes it.**

### 1. The label is project-management's own contribution, named `escalation` by default, and marked

- **Declared by project-management.** Project-management declares the label as a contribution of its own, in its own files, as any capability declares one (DEC-042 point D1, as edited below). Its default name is `escalation`.
- **Marked.** Bootstrap creates the label where it is missing, and marks it in the label's description, so that a later run knows the label as the one bootstrap made (DEC-042 point D3, as edited below). The mark is written and read through the capability's mechanism for machine-read notes ([project-management:DEC-099-stuck-tasks] point 1), which gives its form, and a later version that changes that form still reads a mark an earlier one made.

### 2. A taken name gives way to another the person confirms at bootstrap

- **Taken.** A name is *taken* where a label of that name stands without the mark, or the substrate map binds the name to a classification axis or to the lifecycle.
- **Another name, confirmed.** Where the name is taken, bootstrap leaves that label as it stands and proposes another name that is not taken. Once the person confirms it in that run, bootstrap creates the label under it, with the mark, and writes the name into the project's committed configuration for project-management, keyed by the contribution's identifier, on a change the person lands. A run with nobody to ask proposes, creates nothing, and says so. A project that installs or upgrades the capability meets the proposal at bootstrap's next run.
- **For this label alone.** The adopter's own name that DEC-042 point D5 puts off is brought forward for this label only, only where the default name is taken, and only when bootstrap creates the label. No label already made changes its name, and no other contributed label is tested as taken.

### 3. The confirmed name counts once it lands, and bootstrap never changes it

- **Recorded once landed.** A name is *recorded* once the change that writes it has landed on the default branch, from which every command reads it, as the topology is read ([project-management:DEC-059-topology-of-seats] point 1). With no name recorded, the default name stands, and the check of DEC-099 point 3 refuses it while it is taken. So no command writes the label until the confirmed name lands, and the reader of open escalations lists them meanwhile.
- **No second proposal.** Where bootstrap's marked label stands under a name other than the default not yet recorded, bootstrap proposes no other name, says that the change recording it waits to land, and offers to write that name into the configuration again, making no second label.
- **Never changed.** Bootstrap never changes a recorded name. Where it differs from the name of the label bootstrap marked, bootstrap reports it and creates nothing.
- **Pre-check warns** at each run where the name is taken and no other name is recorded, where the recorded name is taken, and where bootstrap's marked label stands under a name other than the default not yet recorded, that the change recording it waits to land (DEC-042 point D4, as edited below).

## Rationale

**Why `escalation`.** The name says what happened: the Task could not go on, and went up a level, whatever stopped it.

**Why another name, confirmed at bootstrap.** Where the project's own label holds the default name, writing it would write a label the project owns, which DEC-036 forbids, and turning the mirror off until the name is free would cost the project its own label. A name the person confirms gives the mirror without either. It is chosen when the label is made, so no label is renamed, and the rest of DEC-042 point D5's deferral stands.

**Why a mark.** A label made by hand and one bootstrap made look alike, so bootstrap marks its own, and the mark alone tells them apart. A project that edits the mark away has the label read as its own, which only turns the mirror off. A later version still reads a mark an earlier one made, so a label made before a release is still known as bootstrap's.

**Why committed configuration, read from the default branch.** The substrate map cannot hold a bare label (DEC-042 point D5), so the name goes into the capability's configuration, keyed by the contribution's identifier, where the seam DEC-042 ships already looks it up. Read from the default branch once landed, it reads alike in every clone, as the topology does, so no clone writes a name the others do not read. A name confirmed but not landed would be read in one clone alone, so it counts for nothing until it lands, and bootstrap proposes no second name meanwhile.

**Why only this label.** This label is the only contributed label a command writes on issues. Another, such as a design capability's marker, is set by people, who may have made it by hand, so a label of its name is the one meant.

**Why naming itself tells project-management of no other capability.** DEC-042 keeps project-management "ignorant of who contributes", so that it "offers the provisioning mechanism" and "capabilities supply the labels" (its Rationale). This label is the one it supplies itself, from its own files.

**The cost.** Where the default name is taken, the mirror is off until the change recording another name lands. A project with project-management alone now meets a warning at pre-check where the label's name is taken or waits to land.

### Alternatives considered

- **A name the project sets at any time.** Not taken: it renames a label already made, which DEC-042 point D5 puts off.
- **The mirror off until the default name is free.** Not taken: it costs the project its own label.
- **The name kept in the substrate map.** Not taken: the map is keyed by the classification axes and cannot hold a bare label (DEC-042 point D5).
- **The test of a taken name for every contributed label.** Not taken: the others are read, not written, by their commands, and a label of their name made by hand is the one meant.

## Implications

- **What accepting this record authorises:** its three points; the edits to accepted records named below; and this record's part of the second Task [project-management:DEC-099-stuck-tasks] names.
- **Accepted together.** This record names the label DEC-099 point 3 has mirror open escalations, and DEC-099 cites it for the label's name, so each cites the other. DEC-099 rests on [project-management:DEC-098-change-base] and [project-management:DEC-097-step-back], [software-engineering:DEC-013-pages-by-kind-of-software] and [software-engineering:DEC-014-design-round-limit] rest on DEC-099, and [pkit:ADR-116] is accepted with DEC-013. So a person accepts these four records, DEC-013, DEC-014 and ADR-116 in one change, their words shown together, and nothing rests on any of them until all seven are accepted.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5). Each changes what its record decides, so it is a decision of its own, which accepting this record accepts, and it carries the pointer *(refinement per [project-management:DEC-100-escalation-label-name] point N)*, N the points it rests on:
  - **DEC-042 point D1,** completed: after "**pm never names a contributor** — it reads whatever declarations the installed capabilities ship." it adds *The one contributor it names is itself, for the label that mirrors open escalations ([project-management:DEC-099-stuck-tasks] point 3), which it declares and ships with its own files, so naming it tells it of no other capability (refinement per [project-management:DEC-100-escalation-label-name] point 1).*
  - **DEC-042 point D3,** completed: after "and never issues a raw agent `gh label create` (which the permission layer denies)." it adds *For project-management's own contributed label, it marks the label it creates in the label's description, through the capability's mechanism for machine-read notes, whose later versions still read a mark an earlier one made. Where a label of that name stands without the mark, or the substrate map binds the name to an axis or to the lifecycle, the name is taken: bootstrap leaves that label as it stands, and proposes another name that is not taken. Once the person confirms it in that run, bootstrap creates the label under it, and writes the name as point D5 says, on a change the person lands. A run with nobody to ask proposes, creates nothing and says so. Where the marked label stands under a name other than the default not yet recorded, bootstrap proposes no other name, and offers to write that name again, making no second label. Bootstrap never changes a recorded name: where it differs from the name of the label bootstrap marked, bootstrap reports it and creates nothing (refinement per [project-management:DEC-100-escalation-label-name] points 1 to 3).*
  - **DEC-042 point D4,** completed: "(a pm-only adopter sees nothing)" reads *(a pm-only adopter is warned only of project-management's own contributed label; refinement per [project-management:DEC-100-escalation-label-name] point 3)*, and after "The set is recomputed from the current manifest on each run." it adds *It warns too where project-management's own contributed label's name is taken and no other name is recorded, with the remediation "run bootstrap and confirm another name", where the recorded name is taken, and, where the label bootstrap marked stands under a name other than the default not yet recorded, that the change recording that name waits to land (refinement per [project-management:DEC-100-escalation-label-name] point 3).*
  - **DEC-042 point D5,** its adopter-override brought forward for one label: after "which the consuming capability **must** call rather than hard-coding the label text." it adds *For project-management's own contributed label, the adopter-override is brought forward, only where the default name is taken and only when bootstrap creates the label. The name the person confirms then is written into the project's committed configuration for project-management, keyed by the contribution `id`, so that, unlike the substrate map, it holds a bare label. It is recorded once that change lands on the default branch, from which it is read as the topology is ([project-management:DEC-059-topology-of-seats] point 1). The seam returns the recorded name, and the `default_name` otherwise. Renaming a label already made stays a v2 follow-up (refinement per [project-management:DEC-100-escalation-label-name] points 2 and 3).*
- **The second Task [project-management:DEC-099-stuck-tasks] names** builds this record too. For it, the Task makes: the label's declaration as project-management's own contribution, under its default name; bootstrap's mark, its test of a taken name, its proposal of another and the name written for the person to land; the seam returning the recorded name; and pre-check's warnings.
- **Surface change:** the second Task's changeset declares it (DEC-099). **No migration:** the only file a project owns that changes is its configuration for project-management, whose key for the label's name is optional; with none, the default name stands.
