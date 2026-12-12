---
id: DEC-103
title: pkit's comments read the same in every project
status: proposed
date: 2026-12-13
author: Aleš Kalfas <kalfas.ales@gmail.com>
overturns:
  - "project-management:DEC-044#3"
---

**In plain terms:** every comment this capability's commands write looks the same in every project that runs them. How each kind of comment looks is decided once, in the capability's own comment style file, and no project restyles any kind. The words a person or a project writes, in a free-form comment or a hook's message, stay theirs, and the capability only frames them. Say a team would like its move comments in another language: the capability's look is the same for everyone, so that is a change to the capability, never a file of the team's own. This withdraws a promise the audit-log facility made, that a project may restyle its audit comments. It was never built, so nothing a project holds changes.

## Context

**The terms.**

- **A comment kind** is one kind of comment the capability posts, as the house style's roster lists them ([project-management:DEC-052-comment-house-style]), such as filing, move, override, verdict or claim. Each is closed by its own marker, `<!-- pkit-<kind> -->`.
- **An event's kind.** An event the audit-log facility records ([project-management:DEC-044-audit-log-facility]), such as a claim or a state issue's release, is a comment kind of its own, named by its event type. Among the notes programs read it is an event type of the one audit kind, not a kind of its own ([project-management:DEC-101-machine-notes-one-mechanism] point 2).
- **The comment style file** is the capability's schema of how each comment kind reads, its look, which the house style destines its roster for (DEC-052).
- **A contract line** is a visible line of a comment that a program parses, such as a verdict's first line or a bypass's line, whose wording a record owns ([pkit:ADR-119] point 3).

**What the records say.** DEC-044 point 3 lets a project restyle the audit comments by editing their template, while the hidden stamp stays fixed, for the reason that the methodology must not impose one look on every project ([pkit:COR-014]). DEC-078 point 2 repeats that a project's own template stays its own. No other kind is restyleable, and no project override was ever built: the audit module reads only the capability's own template. The comment composer ([pkit:ADR-054]) is to build every comment's text from one style file, and the house style is to come kind by kind, each change reviewed against a gallery of rendered comments.

## Decision

### 1. Every comment pkit authors reads the same in every project

- **What reads alike:** the frame of every comment, its marker and its footer, and every payload the capability authors, in every kind.
- **What stays its writer's:** a pass-through payload, a person's words in a free-form comment and the words of a hook's message, which the project commits. The capability frames them and never restyles them (DEC-052).

### 2. The comment style file is the only source of the look

- **What it holds:** for each comment kind, how it reads: its icon, its label, its section labels, its glyphs and its layout, and the payload DEC-052's roster names for it. For each event the audit-log facility records, it also holds the event's verbosity, a full comment or a one-line one (DEC-044 point 4).
- **No project overrides it.** No project file restyles a kind. None adds, drops or changes a comment kind, a marker or a contract line.
- **A change of look is the capability's,** made in its own release under DEC-052's house style.

### 3. A comment kind's marker is the registry's, and its look the style file's

- **The marker,** and every format a program reads in the comment, are held where the notes programs read are listed: the registry of machine-read notes, and the audit-log schema for each event type's name and fields (DEC-101 points 1 and 2).
- **The look and the payload** are held in the comment style file, which holds no format a program parses.
- **A new comment kind** is an entry in both, under DEC-052's boundary rule, joined by the kind's name.

### 4. A kind another capability declares wears one entry for all such kinds

- **The kinds:** those another capability declares through the tracking role's point for note kinds, which this capability's commands post (DEC-101 point 9).
- **One entry.** The comment style file holds one entry for all of them: the frame, and a payload line in one look.
- **The declaration gives words, never a look.** The kind's label and its payload's words come from the declaration, as data the composer places in that entry. They are committed configuration, trusted as a hook's words are (DEC-101 point 7).

### 5. An agent posts no audit comment by hand

- **Through the command.** An agent overrides a rule a severity lets be bypassed only through the command that checks the rule, passing `--bypass "<reason>"`. That command posts the audit comment, its text built by the composer, before the mutation runs (DEC-014).
- **Never from a template.** No agent builds an audit comment's text itself.

## Rationale

**Why the methodology's neutrality does not stand against one look.** COR-014 asks where an artefact belongs: in the core, where it is useful to any project, or in the project's own files. A capability's comments are part of what it ships, as the messages its commands print are, and one look any project can read passes that test. The test asks nothing of how a shipped artefact looks, nor that a project may restyle it. DEC-044 read it as forbidding the methodology to impose an aesthetic. Read so, every message the commands print would be the project's to restyle too, which no record asks.

**Why one look, rather than a project override.**

- **One voice.** A person who reads pkit's comments in several projects reads one language of icons, labels and layout.
- **A gallery true for everyone.** Each change of look is reviewed against the rendered comments it produces. With an override, a project's readers would see comments no review saw.
- **Contract lines guarded once.** The composer refuses a style that would change or imitate a contract line, and the tests run that refusal on one file. Each project's override would need the same refusal at each run, outside the tests.
- **Cost.** An override needs its file, its schema, its migrations as the look changes, and tests across both. The promise it serves was never built, and no project asked for it.

**Why the marker belongs with the notes programs read.** The registry is where each format a reader relies on is listed, with its readers. A style file that holds no such format lets a change of look touch nothing a reader trusts.

**Why one entry for another capability's kinds.** Were each declared kind given an entry of its own here, every capability that declares a kind would wait on this capability's release. Were the declaring capability to give its kind a look, the look would have two sources. One entry, with the declaration's words as data, needs neither.

**Why an agent goes through the command.** The composer's guard can hold only what passes through code. An audit comment an agent formats from a template is outside both the guard and the gallery, and a bypass the command records is posted the same way by every agent.

### Alternatives considered

- **A project override of every kind's look,** widening DEC-044 point 3. Rejected for the reasons above: it splits the voice, leaves comments no review saw, guards contract lines per project, and costs an override path no one has used.
- **An override of the words alone,** such as a translation, with the look fixed. Rejected: the words of an authored payload are part of its look, and a project's translation would read outside the gallery as an override does. A language the capability's comments should read in is the capability's change.
- **Keep DEC-044 point 3 for the audit comments alone.** Rejected: one kind restyleable and every other fixed is the mix one style file removes.
- **Each declaring capability styles its own kinds.** Rejected: two sources of one comment's look.

## Implications

- **Overturns DEC-044 point 3** whole. Its other passages that rest on the same reason stand as they were, named in its superseded-by line.
- **The composer and its guards** are [pkit:ADR-054]'s, built in the Tasks DEC-101 names: point 2's single source, point 3's join and point 4's one entry are built with the composer; point 5 with the move of the audit writers onto it.
- **What the agents read.** The capability's skill, in its severity dispatch, and the project-manager agent, in its audit trail, say that a bypass is passed to the command as `--bypass "<reason>"`, and that the agent posts no audit comment itself. This lands with the move of the audit writers, and the composer's guard scans agent definitions and prompts from then on (ADR-054 point 7).
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5):
  - **DEC-044, a superseded-by line** below DEC-078's: no project restyles an audit comment, and the capability's comment style file is its look's one source. Overturned: point 3; the title's and the summary's "overridable"; the Context's closing "the presentation is the adopter's to restyle"; the Rationale's "Why the render is overridable but the stamp is not"; the alternative that rejects a fixed format; the Implications' "Adopter override is a template file the render resolves through"; the deferred template-authoring; and in point 4, its clause that a project's own template stays its own and "overridable template".
  - **DEC-044 point 2,** refined: the presentation is generated from the record by the comment composer, not through a template.
  - **DEC-044 point 4,** refined: the default carries an event's class in the look the comment style file holds for its event type under the house style, in place of the alert callouts it names; authorisation events render in full and routine ones as one line, as the style file holds each event type's verbosity.
  - **DEC-044's Implications, first bullet,** refined: the audit-log schema carries the record's fields and the stamp's form, and the comment style file the per-event verbosity and the look.
  - **DEC-078, a superseded-by line:** no project restyles a comment. Overturned: point 2's "A project's own template stays its own (DEC-044 point 3)", and the same sentence in its Implications' bullet on DEC-044 point 4.
  - **DEC-049 point 4,** refined: the one canonical format is the capability's, built by the composer, its formats a program reads from the registry and its look from the comment style file, and no project overrides it.
  - **DEC-052,** refined: the per-kind paragraph and the Implications' roster bullet say that a kind's look and payload go to the comment style file and its marker to the registry, a new kind being an entry in both, joined by name under ADR-054's test; the house style's icon bullet adds that no project restyles a kind.
  - **DEC-014,** refined: in "`bypassable-with-audit`", the comment is posted by the command the agent runs with `--bypass "<reason>"`, before the mutation runs.
