---
id: DEC-103
title: Comments project-management posts read the same in every project, and only its commands write them
status: accepted
date: 2026-12-13
author: Aleš Kalfas <kalfas.ales@gmail.com>
overturns:
  - "project-management:DEC-044#3"
---

**In plain terms:** every comment this capability's commands post looks the same in every project that runs them. How each kind of comment looks is decided once, in the capability's own comment style file, and no project restyles any kind. The words a person or a project writes, in a free-form comment or a hook's message, stay theirs, and the capability only frames them. Which audit comments a project gets posted stays its own setting; only how they look is fixed. Say a team would like its move comments in another language: the capability's look is the same for everyone, so that is a change to the capability, never a file of the team's own. No agent writes such a comment itself either: to override a rule, it passes its reason to the command that checks the rule, which posts the audit comment, and an operation no command of the capability runs, such as a force-push, it records with one command before running it. This withdraws a promise the audit-log facility made, that a project may restyle its audit comments. It was never built, so nothing a project holds changes.

## Context

**The terms.**

- **A comment kind** is one kind of comment the capability's commands post, as the house style's roster lists them ([project-management:DEC-052-comment-house-style]), such as filing, move, override, verdict or claim. Each is closed by its own marker, `<!-- pkit-<kind> -->`.
- **An event's kind.** Some comment kinds are events the audit-log facility records ([project-management:DEC-044-audit-log-facility]): claiming a Task, say, posts a comment whose kind is the event type `claim`. Among the notes programs read, such a kind is an event type of the one audit kind, not a kind of its own ([project-management:DEC-101-machine-notes-one-mechanism] point 2). Where this record says comment kind, it means either.
- **A declared kind** is a kind of note another capability, or a project, declares through the tracking role's point for note kinds, which this capability's commands post (DEC-101 point 9).
- **The comment style file** is the capability's schema of the tokens each comment kind's look is made of, which the house style destines its roster for (DEC-052).
- **A contract line** is a visible line of a comment that a program parses, such as a verdict's first line or a bypass's line, whose wording a record owns ([pkit:ADR-119] point 3).

**What the records say.** DEC-044 point 3 lets a project restyle the audit comments by editing their template, while the hidden stamp stays fixed, for the reason that the methodology must not impose one look on every project ([pkit:COR-014]). DEC-078 point 2 repeats that a project's own template stays its own. No other kind is restyleable, and no project override was ever built: the audit module reads only the capability's own template. The comment composer ([pkit:ADR-054]) is to build every comment's text, and the house style is to come kind by kind, each change reviewed against a gallery of rendered comments. Agents today post some audit comments themselves, formatting them from the template.

## Decision

### 1. Every comment the capability's commands post reads the same in every project

- **What reads alike:** the frame of every comment the capability's commands post, its marker and its footer, and every payload the capability authors, in every kind.
- **What stays its writer's:** a pass-through payload, a person's words in a free-form comment and the words of a hook's message, which the project commits; and a declared kind's words (point 4). The capability frames them and never restyles them (DEC-052).
- **What stays the project's setting:** how many audit comments are posted, the projection level of [project-management:DEC-049-audit-journal-model] point 2, and so which comments a project gets at all. Only the look of what is posted is fixed.
- **Its reach:** the comments this capability's commands post. A comment another capability's agent or command posts by its own means is that capability's to decide.

### 2. The comment style file is the only source of the look

- **What it holds:** for each comment kind, the tokens of its look: its icon, its label, its section labels and its glyphs, and the payload DEC-052's roster names for it. For each event the audit-log facility records, it also holds the event's verbosity, a full comment or a one-line one (DEC-044 point 4).
- **Laid out by the capability's code.** The capability's code reads those tokens and lays the comment out. No template, the capability's or a project's, generates a comment.
- **No project restyles a kind.** No project file changes any kind's look, a marker or a contract line. A kind a project declares brings words only, as point 4 says.
- **A change of look is the capability's,** made in its own release under DEC-052's house style, and reviewed as the comments it renders ([pkit:ADR-054] point 12).

### 3. Nothing a program reads is part of the look

- **Kept apart.** The comment style file holds no format a program parses: no marker, no hidden line and no contract line. Those are held apart from the look, with the readers that rely on them; where, and how a kind's entry in the style file is joined to them, is [pkit:ADR-054]'s (point 4).
- **A new comment kind** of this capability's is added under DEC-052's boundary rule: its look in the style file, its formats where ADR-054 holds them.

### 4. A declared kind brings words, never a look

- **One entry.** The comment style file holds one entry for every declared kind, whoever declares it: the frame, and a payload line in one look.
- **The declaration gives words only.** The kind's label and its payload's words come from the declaration, as data the composer places in that entry. They are committed configuration, trusted as the words an adopter's committed templates supply are (DEC-101 point 7).
- **Guarded where they are placed.** A declared kind's words never open the comment: its frame's first line comes first, so no reader that reads a comment's first line reads them as a contract line ([pkit:ADR-054] point 10).

### 5. Only the capability's commands write an audit comment, and an override goes through them

- **Checked where the change is made.** A rule a severity lets be bypassed is checked by the capability's command that makes the change the rule governs, and an agent overrides it only through that command's bypass flag, by the convention of [project-management:DEC-046-override-flag-convention] point 1.
- **Posted by its one writer.** The audit comment is posted before the change by the writer DEC-049 point 4 names for it, its text built by the composer; where the change files the issue it would be posted on, it is the new issue's first write after filing. An agent builds no audit comment's text itself.
- **An operation no command runs is recorded before it runs.** Where the change a bypassable rule governs is an operation none of the capability's commands runs, such as a git operation the conventions of [project-management:DEC-013-branch-and-pr-conventions] govern, an agent records the bypass with one command, `record-bypass`, naming the issue or pull request, the rule and the reason, and runs the operation only after it posted. `record-bypass` is that audit comment's one writer, through the audit-log facility's builder (DEC-044); it records and checks nothing else.

## Rationale

**Why the methodology's neutrality does not stand against one look.** COR-014 asks where an artefact belongs: in the core, where it is useful to any project, or in the project's own files. A capability's comments are part of what it ships, as the messages its commands print are, and one look any project can read passes that test. The test asks nothing of how a shipped artefact looks, nor that a project may restyle it. DEC-044 read it as forbidding the methodology to impose an aesthetic. Read so, every message the commands print would be the project's to restyle too, which no record asks.

**Why one look, rather than a project override.**

- **One voice.** A person who reads pkit's comments in several projects reads one language of icons, labels and layout.
- **A gallery true for everyone.** Each change of look is reviewed against the rendered comments it produces. With an override, a project's readers would see comments no review saw.
- **Contract lines guarded once.** The composer's refusal of a style that would change or imitate a contract line runs in the tests over one file. An override would carry the same check into every project's runs, over files no review read.
- **Cost.** An override needs its file, its schema, its migrations as the look changes, and tests across both. The promise it serves was never built, and no project asked for it.

**Why tokens in the file and layout in code.** A layout in a template would put logic where no test reads it, for a handful of kinds whose layout a code edit changes cheaply. Tokens a person reviews as data, laid out by tested code, keep the look's choices in one file and its assembly testable.

**Why the projection level stays the project's.** How much of its timeline a project wants filled with audit comments depends on the project, and changes no reader's trust, since the canonical trail is the journal or the tracker as DEC-049 decides. The look of a comment, once posted, is what readers in every project learn.

**Why nothing a program reads is part of the look.** A style file that holds no format a program parses lets a change of look touch nothing a reader trusts, so the look can change kind by kind without a reader's review.

**Why one entry for declared kinds.** Were each declared kind given an entry of its own here, every capability that declares a kind would wait on this capability's release, and a project's kind would need a look of the project's. Were the declarer to give its kind a look, the look would have two sources. One entry, with the declaration's words as data, needs neither.

**Why an override goes through the command that makes the change.** The composer's guard holds only what passes through code. An audit comment an agent formats from a template is outside both the guard and the gallery, while a bypass the command records is posted the same way by every agent. And where the command that makes the change checks the rule, no bypass is recorded for a change nothing checked. An operation no command runs is recorded by one command before it runs, so its audit comment is built the same way too.

### Alternatives considered

- **A project override of every kind's look,** widening DEC-044 point 3. Rejected for the reasons above: it splits the voice, leaves comments no review saw, carries the contract-line check into each project, and costs an override path no one has used.
- **An override of the words alone,** such as a translation, with the look fixed. Rejected: the words of an authored payload are part of its look, and a project's translation would read outside the gallery as an override does. A language the capability's comments should read in is the capability's change.
- **Keep DEC-044 point 3 for the audit comments alone.** Rejected: one kind restyleable and every other fixed is the mix one style file removes.
- **Each declarer styles its own kinds.** Rejected: two sources of one comment's look.
- **A note-kinds point that admits no project's declaration.** Not chosen: it needs a change to how the core fills a point, while words only, placed in one entry, keeps every project's kind inside the one look.
- **One generic audit verb for every bypassable rule.** Not chosen: where a command already makes the change, the rule is checked best where the change is made, and a verb beside it would let a bypass be recorded without the change being checked. The verb is kept for operations no command of the capability runs.

## Implications

- **Overturns DEC-044 point 3** whole. Its other passages that rest on the same reason, or that the single source of the look decides otherwise, stand as they were, named in its superseded-by line.
- **The composer and its guards** are [pkit:ADR-054]'s, built in the Tasks DEC-101 names: point 2's single source, point 3's separation and point 4's one entry are built with the composer; point 5 with the move of the audit writers onto it.
- **The commands point 5 needs,** as the capability stands. `open-pr` checks that a pull request of an issue carrying an `Integration:` marker targets its integration branch, and `edit-issue` that a child issue's marker is removed only on the person's word (DEC-013), each taking a bypass flag; `create-issue` and `edit-issue` take the bypass of the body checks' bypassable findings, since validate-body changes nothing, and validate-body's sub-procedure points to them; `record-bypass` records the bypasses of DEC-013's force-push and `--no-verify` rules. Each is built in a Task under the comment house-style EPIC ([#756](https://github.com/aleskalfas/project-kit/issues/756)) that lands no earlier than this record's acceptance, on today's audit writer and template, and moves to the composer with the other audit writers. Until each lands, an agent bypassing its rule posts the audit comment itself, in the capability's form. The doc-mapping override is none of these: a pull request's body records it, and it posts no comment.
- **What the agents read.** The capability's skill, in its severity dispatch, and the project-manager agent, in its audit trail, say that a bypass is passed to the command that makes the change through its bypass flag (DEC-046), or recorded with `record-bypass` before an operation no command runs, and that the agent posts no audit comment itself. The pm-reviewer agent checks a bypass's audit comment by the registry's bypass line, not a template. This lands with the move of the audit writers, and the composer's guard scans agent definitions and prompts from then on, once each command named above has landed (ADR-054 point 7).
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5). They include the edits to this capability's records that rest on ADR-054, which lands in the same change:
  - **DEC-044, a superseded-by line** below DEC-078's: no project restyles an audit comment, and the capability's comment style file is its look's one source, laid out by the capability's code. Overturned: point 3; the title's and the summary's "overridable"; point 2's "generated from the record through a template"; the Context's closing "the presentation is the adopter's to restyle"; the Rationale's "Why the render is overridable but the stamp is not" and "Why defer the exact default glyphs"; the alternatives that reject a fixed format and a frozen aesthetic; the Implications' "the per-event-type verbosity defaults, and the default render template", their "Adopter override is a template file the render resolves through", and their deferred glyph set and template-authoring; and in point 4, its clause that a project's own template stays its own, and its last sentence.
  - **DEC-044 point 4,** refined: the default carries an event's class in the look the comment style file holds for its event type under the house style, in place of the alert callouts it names; authorisation events render in full and routine ones as one line, as the style file holds each event type's verbosity.
  - **DEC-044's Implications,** refined: the second bullet, the module builds the stamp and the composer the text.
  - **DEC-078, a superseded-by line:** no project restyles a comment. Overturned: point 2's "A project's own template stays its own (DEC-044 point 3)", and the same sentence in its Implications' bullet on DEC-044 point 4.
  - **DEC-049, a superseded-by line:** the one canonical format is the capability's, its look from the comment style file alone and the formats a program reads apart from it, and no project overrides it. Overturned: point 4's "sourced from a single schema field", the Rationale's "single schema-sourced format", and the first sentence of the Implications' bullet on `audit_comment_template`.
  - **DEC-052,** refined: the per-kind paragraph and the Implications' roster bullet say that a kind's look and payload go to the comment style file and its marker to the registry, a new kind being an entry in both, joined by name under ADR-054's test; the house style's icon bullet adds that no project restyles a kind.
  - **DEC-014,** refined: in "`bypassable-with-audit`", a rule is bypassed through the bypass flag of the command that makes the change, or recorded with `record-bypass` before an operation no command runs, and the comment is posted before the change by its one writer; its Implications' bullet names the bypass flags of DEC-046 and the registry's bypass line.
  - **DEC-021,** refined: the audit comment's form is DEC-014's, its bypass line as the registry holds it.
  - **DEC-047 point 5,** refined: the bypass's line it refuses is the one the registry holds.
  - **DEC-050,** refined: its Decision 3 and its Implications' audit comment are built by the composer in DEC-049's one canonical format, not from `audit_comment_template`.
  - **DEC-101 point 1,** refined: the marker that closes each comment the commands post belongs to the mechanism, whether or not a command reads it yet, so each spelling the capability writes into the tracker has one home in the registry.
  - **DEC-101 point 7,** refined: a declared kind's words, beside hook messages and the words of an adopter's committed templates, are trusted configuration, and pass through.
