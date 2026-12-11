---
id: DEC-100
title: The person names the escalation label where the default cannot be used, and where no label can be made the mirror is off
status: proposed
date: 2026-12-07
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** this record names the label that mirrors open escalations ([project-management:DEC-099-stuck-tasks] point 3). It is project-management's own, `escalation` by default, and in a project with no substrate map bootstrap creates it wherever that name is free. Otherwise bootstrap asks the person at a terminal for the default name, another, or none, and the answer counts once it lands in the project's configuration. While no such label stands, the mirror is off: pre-check warns, escalations work as before and are still listed, and no command refuses.

Say a trip-planner web app's team, whose project has a substrate map, already marks support issues with a hand-made label `escalation`. After the upgrade, pre-check warns that the label is not set up and says to run bootstrap at a terminal; meanwhile a stuck Task escalates and is listed as before. Bootstrap leaves the team's label alone and offers `escalation-pm`, another name, or none. The person takes `escalation-pm`; bootstrap creates it, marked, and writes the name into the configuration, which the person lands. From then on a stuck Task gets `escalation-pm`, never the team's label.

## Context

DEC-099 point 3's label only mirrors: the escalation is a record on the Task, which a reader lists, and no command decides anything by the label. A capability declares a label it needs, bootstrap creates it under its default name, and pre-check only warns of a missing one ([project-management:DEC-042-label-contributions] points D1, D3 and D4); an adopter's own name is put off, behind a seam (its point D5). Project-management may not write a label the project owns, and a tracker adopted through a substrate map may not let it add labels ([project-management:DEC-036-substrate-pluggable-adoption] points 2, 4 and 5).

## Decision

**The label is project-management's own, `escalation` by default, marked by bootstrap. A project may record another name, or none; bootstrap creates the label unasked where it can, and otherwise asks the person. While it cannot be made, the mirror is off and pre-check warns; no command refuses for it.**

### 1. The label

- **Declared by project-management,** in its own files, as any capability declares a label (DEC-042 point D1, as edited below), with the default name `escalation`.
- **Marked.** Bootstrap marks the label it creates in its description, through the capability's mechanism for machine-read notes (DEC-099 point 1), in its form for a label's description; a later version still reads an earlier mark.

### 2. Its name

- **The answer.** A project may record another name, or *no label*, in its committed configuration for project-management, keyed by the contribution's identifier, through bootstrap's question or by hand: the adopter's own name DEC-042 point D5 puts off, brought forward for this label alone. It counts once landed on the default branch, read as the topology is read ([project-management:DEC-059-topology-of-seats] point 1).
- **The name that counts** is the recorded name; with none, the default name in a project with no substrate map. A project with a substrate map and no recorded name has none, and so does one that records *no label*. The seam of DEC-042 point D5 returns it.
- **Taken.** A name is taken where a label of that name stands without bootstrap's mark, or the substrate map binds it to an axis or to the lifecycle.
- **Unasked.** Bootstrap creates the label under the name that counts wherever that name is free, `--yes` among its runs, and asks nothing.
- **Asked.** Where no answer counts, and the default name is taken or the project has a substrate map, bootstrap asks the person at a terminal: the default name, another name, or no label. It offers no taken name, and first offers a marked label already standing, so a run before the answer lands makes no second label. No flag answers; with nobody at a terminal, bootstrap creates nothing for the label and says so.
- **Written for the person to land.** Bootstrap creates the label under the chosen name, with its mark, and writes that name, or *no label*, into the configuration, on a change the person lands. Where the tracker refuses the creation, it writes nothing, says so, and tries again on its next run.
- **Never taken over.** Bootstrap never marks, renames or writes a label it did not mark, nor creates one under a taken recorded name. To change the answer, the person records another, or removes it so that bootstrap asks again; a label already made keeps its name.

### 3. Where it cannot be made, the mirror is off

- **Off.** The mirror is off while no label under the name that counts stands with bootstrap's mark: a taken name, a refused creation, *no label*, an answer not yet landed, or bootstrap not yet run since the label shipped. DEC-099 point 3's check before each write keeps every writer off the label meanwhile.
- **Pre-check warns** at each run while the mirror is off (DEC-042 point D4, as edited below), naming why and how to set a name. A warning fails no check, in CI or elsewhere.
- **Escalations are unchanged.** They work and are listed as DEC-099 decides, whether or not the label stands. No command refuses or waits for the label.

## Rationale

**Why `escalation`.** It says what happened: the Task went up a level.

**Why unasked without a substrate map, and asked with one.** A project with no substrate map reads the capability's labels as its own (DEC-036 point 2), and the test of a taken name keeps its own label safe. One with a map may not be free to add labels, so the person chooses, and no flag answers, so a run nobody watches does not answer for them.

**Why another name, or none.** Where the project's own label holds the default name, which DEC-036 forbids writing, a name the person chooses gives the mirror without it. It is chosen when the label is made, so nothing is renamed, and the rest of D5's deferral stands.

**Why a mark.** A label made by hand looks like one bootstrap made; the mark alone tells them apart.

**Why an answer counts once landed.** Read from the default branch, it reads alike in every checkout, so no checkout writes a label the others do not read.

**Why the mirror goes off, and nothing waits.** The escalation is the record on the Task, and the reader lists it (DEC-099 point 3). Without the label, what is lost is a filter in the tracker's page, which pre-check's warning names, so this label keeps DEC-042's warning, not a gate.

**Why only this label.** It is the only contributed label a command writes on issues, and project-management's own, so naming it tells project-management of no other capability (DEC-042 point D1).

**The cost.** The mirror is off until a person answers and the answer lands, where the default cannot be used; after *no label*, for good; and after the upgrade, until bootstrap runs. A warning can be missed, and meanwhile escalations are found only through the reader. A project with project-management alone now meets the label.

### Alternatives considered

- **Renaming the label already made when the answer changes.** Not taken: DEC-042 point D5 puts renaming off.
- **The mirror off until the default name is free.** Not taken: it costs the project its own label.
- **The name kept in the substrate map.** Not taken: the map cannot hold a bare label (DEC-042 point D5).
- **Creating the label unasked in a project with a substrate map, or taking a flag's answer.** Not taken, as the Rationale says.
- **Holding project-management's commands that can change something until the label's set-up is done or declined.** Not taken: the label only mirrors open escalations, which work and are listed without it, so holding every writing command for it costs more than it buys.
- **A gate of this record's own, refusing commands while the label is missing in the tracker.** Not taken: for the same reason, and it would read the tracker at every command's start.

## Implications

- **Accepted together.** This record and DEC-099 cite each other, and are accepted with [project-management:DEC-097-step-back], [project-management:DEC-098-change-base], [software-engineering:DEC-013-pages-by-kind-of-software], [software-engineering:DEC-014-design-round-limit] and [pkit:ADR-116] in one change, their words shown together; nothing rests on any of the seven until all are accepted.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first, and accepted with it (COR-066 point 5):
  - **DEC-017, bootstrap's operations,** completed: it adds the item *Create project-management's own contributed label, or ask the person at a terminal which name to give it, or none, as [project-management:DEC-100-escalation-label-name] point 2 decides (refinement per that point).*
  - **DEC-042 point D1,** completed: after "**pm never names a contributor** — it reads whatever declarations the installed capabilities ship." it adds *The one contributor it names is itself, for the label that mirrors open escalations, which it ships with its own files (refinement per [project-management:DEC-100-escalation-label-name] point 1).*
  - **DEC-042 point D3,** completed: after "and never issues a raw agent `gh label create` (which the permission layer denies)." it adds *Project-management's own contributed label it creates, marked, under the name that counts where that name is free, otherwise asking the person at a terminal, and it never takes over an unmarked label (refinement per [project-management:DEC-100-escalation-label-name] points 1 and 2).*
  - **DEC-042 point D4,** narrowed: "(a pm-only adopter sees nothing)" reads *(a pm-only adopter meets only project-management's own contributed label)*, and after "The set is recomputed from the current manifest on each run." it adds *For that label, pre-check warns wherever its mirror is off, naming why and how to set a name (refinement per [project-management:DEC-100-escalation-label-name] point 3).*
  - **DEC-042 point D5,** brought forward for one label: after "which the consuming capability **must** call rather than hard-coding the label text." it adds *For project-management's own contributed label, a name, or no label, recorded in the project's committed configuration for project-management, keyed by the contribution `id`, counts once landed on the default branch; the seam returns the name that counts, or none. Renaming a label already made stays a v2 follow-up (refinement per [project-management:DEC-100-escalation-label-name] point 2).*
- **The second Task DEC-099 names,** which accepting this record authorises, builds it too: declaring the label, bootstrap's creation with its mark and its question, the configuration key, pre-check's warning, and their tests. It builds the mark on the mechanism's form for a label's description, so it waits for that form as it waits on the first Task.
- **Surface change:** the second Task's changeset declares it. **No file migration (COR-010):** the configuration key is new and optional, and the label lives in the tracker; a project that upgrades meets pre-check's warning until bootstrap creates the label.
