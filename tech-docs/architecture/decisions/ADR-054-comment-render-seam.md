---
id: ADR-054
title: Compose every pkit comment's text from structured data through one composer
status: proposed
date: 2026-09-15
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** every comment project-management's commands post gets its text from one place, the *comment composer*. A command hands the composer the comment's kind and its facts, and the composer returns the finished text: the visible words, the hidden lines programs read, and the footer. The command, or the seam that owns that kind of comment, then posts it. The composer never posts.

How a comment looks is decided once, in one style file the capability owns, `comment-style.yaml`. Which kinds of comment exist, and the formats programs read in them, are decided in the registry of machine-read notes ([ADR-119](ADR-119-machine-note-library.md)). A test joins the two lists by kind name. No project restyles any kind: every comment reads the same in every project.

Some visible lines are read by programs too, such as a review's verdict line. They are *contract lines*. The composer places each one word for word, and refuses a style that would change or imitate one. The first composer gives today's comments byte for byte; the house style of [project-management:DEC-052](../../../.pkit/capabilities/project-management/decisions/DEC-052-comment-house-style.md) then comes one kind at a time.

## Context

DEC-052 decided what every comment the capability posts carries and how it reads: the boundary rule, the two content categories, the frame of a kind marker and a provenance footer, and the house style. It left out how the text is built. Today each poster builds its own: the audit step, the filing helper, the move step, the review step and the free-form and hook pass-through each join icons, words, a marker and a footer inline.

Three things cannot hold while each poster builds its own text:

1. **One look.** DEC-052's frame and boundary rule are only as consistent as the least careful poster. One that forgets the footer, or repeats the `🧰` mark on the payload line, drifts unseen.
2. **Readable by programs.** Several readers parse pkit comments back: the merge gate reads a verdict from its first line ([project-management:DEC-028](../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)); the free-form verb's spoof guard reads the same grammar to refuse a forged verdict ([project-management:DEC-047](../../../.pkit/capabilities/project-management/decisions/DEC-047-freeform-comment-verb.md)), a reader where a miss lets an approval be forged; and kinds and hook retries are found by their hidden markers. A hand-built comment has no guarantee that what it writes is what those readers expect.
3. **A change of look that breaks nothing.** The house style is to come kind by kind. Where a retry finds its earlier comment by the comment's visible text, a change of wording makes it post twice.

[project-management:DEC-101-machine-notes-one-mechanism] and ADR-119 have since put every hidden note behind one library: one grammar, one parser, a writer for each kind, and a registry of kinds, markers, readers and contract lines. Each seam keeps deciding what a note means and whom to trust. ADR-119 leaves the visible text, and how a comment looks, to this record.

## Decision

### 1. One composer builds every comment's text

A single module of the capability's library, the comment composer, is the only place a pkit comment's text is built. Every poster gets the text it posts by handing the composer structured data, and posts what it returns. No poster joins comment markup (icons, layout, marker, footer) inline. This is [ADR-026](ADR-026-substrate-map-read-path-contract.md)'s sole constructor and [ADR-031](ADR-031-substrate-write-path-contract.md)'s single construction point, applied to the whole comment.

### 2. The interface is `format(data) → string`

The composer takes the comment's **kind** and that kind's fields, and returns the final text. Producers hand over data, never text, and the composer writes every character. A producer can build against the interface before the look it will wear is settled, and the look can change behind the interface without touching a producer. The producer never owns the comment's bytes, as under [ADR-037](ADR-037-provenance-write-path-contract.md) the agent never owns the footer's.

### 3. Its home is the capability's library, until a second capability renders a comment in code

The composer lives with its one code consumer, the project-management capability, not in the backbone. Other capabilities' agents post through this capability's commands, so they consume the contract, not the function. It moves to a shared backbone home the day a second capability ships code that renders a pkit comment, and the code-home boundary of [ADR-003](ADR-003-permission-core-code-home.md) is revisited then.

### 4. The registry decides what programs read; one style file decides the look

- **The registry is the authority** on what programs read: each kind's name, marker and hidden lines, each reader's category, and each contract line with the record that owns its wording ([ADR-119](ADR-119-machine-note-library.md) point 3). The composer adds no kind, marker or contract line of its own.
- **`comment-style.yaml` holds the look and the roster.** The capability owns it. It holds, for each kind, how it reads: its icon, its label, its section labels and its glyphs, and the off-surface payload DEC-052's roster names for it. It holds no format a program parses.
- **Joined by kind name, and a test holds the join.** A test fails where a kind is in the style file and not in the registry, or in the registry, posted as a comment, and not in the style file.
- **Code assembles.** The composer reads the look from the style file, lays out the human structure and places the parts the registry owns. There is no template layer: the layout lives in code, which is tested directly, and no templating engine joins the comment-posting scripts.
- **No project overrides either.** The look is the capability's, as its commands' own output is. No project file restyles a kind, and none adds or changes a marker, a hidden line or a contract line. So every project's comments read alike, the gallery shows what every project sees, and no override can move a line a program reads.

### 5. The footer comes from the provenance helper; a comment holds exactly one, and pass-through text is never stripped

The composer takes the footer's bytes from the provenance module's footer helper, the one that only builds them, not the one that strips and reissues a body's footer (ADR-037). A comment is built once and never edited, so it holds exactly one footer by construction, where a body, rewritten, needs strip-then-append. One hazard binds: the footer's strip must never run over a pass-through comment (free-form, hook), whose words are a user's or an adopter's, since a footer line pasted into them would make a strip delete everything after it. So pass-through kinds are append-only: the composer frames the untouched words, appends one footer and strips nothing. This is DEC-052's rule that pass-through text is framed, never restyled.

### 6. What programs read survives the round trip: `parse(render(x)) == x`

Each comment's machine parts are written to the formats the registry holds, so each reader recovers them from the posted text: the kind's marker, any id it carries (a hook's retry key, an act's id), the hidden lines the library's writers build, and each contract line. A test of `parse(render(x)) == x` over those parts holds the composer and every reader to one format, so they cannot drift; for the spoof guard a drift fails open, which is what earns the test its place. The test binds the machine parts, not the whole text: the visible prose stays free to change. The footer is out of its scope, since nothing parses a comment's footer back.

### 7. A guard proves no comment is built outside the composer

A scan of the comment-posting scripts holds that none builds a pkit comment's text (the body of an issue or pull-request comment, or of a review) outside the composer's call path. The round-trip test proves the composer builds the machine parts right; the guard proves it is the only builder. They ship together, as in ADR-026, ADR-031 and ADR-037.

### 8. The composer builds text and never posts

- **It posts nothing and reads no tracker.** It takes data and returns text. Each kind's poster, or the seam that holds the kind, posts it, and keeps deciding whose comment it trusts (ADR-119 point 2).
- **Its place in the layers.** It sits below the posters and seams, which call it, and above the machine-note library, whose writers give it each note's hidden bytes to place and through which it takes each contract line, as the registry holds it. The library never calls the composer, and the composer calls no seam and no poster.
- **A guard test holds the layering:** the composer imports no seam, no poster and nothing that reaches the tracker, and the library imports nothing of the composer.

### 9. Today's text first, then the house style kind by kind

The first composer is an identity renderer: for every kind it gives the bytes that kind's poster writes today, and a snapshot of today's comments holds it so. The posters move onto it with no change a reader can see. The house style then comes one kind at a time, each in a change of its own that changes that kind's entry in the style file and its pages of the gallery, and declares a changeset naming how the comment reads otherwise.

### 10. Contract lines are placed word for word, and no style can change or fake one

- **Each contract line has a slot of its own.** A contract line is a visible line a program parses: a verdict's first line, a finding's tag such as `[block]`, the `Approved` line, a typed wait, and the first line of a free-form comment under DEC-047's grammar. The record the registry names for it owns its wording. The composer places it word for word in its slot, and no part of the look reaches inside it.
- **The composer refuses a style that would change one.** It refuses a style entry that rewrites, moves, drops or wraps a contract line, and one whose own text a reader of a contract line would read as one, such as a label shaped like a verdict line. The refusal fails the tests, so no such entry reaches a release.
- **Pass-through words stay theirs.** A user's words that imitate a contract line are guarded by the readers and the free-form verb (DEC-047, DEC-101 point 5), not by restyling them.

### 11. A comment already posted is found by its hidden stamp, never by its words

Every check for a comment already posted, such as the skip of a retry, keys on the comment's hidden stamp or its act's id, never on its visible text. So a change of look never makes a retry post twice, nor a lookup miss the comment it seeks. This is DEC-044 point 2's skip, and the one-act-one-id rule of [ADR-071](ADR-071-state-issue-seam.md) point 5, made true of every kind.

## Rationale

**Why data in and text out, rather than shared helpers.** Helpers a poster calls to add a footer or a marker leave the poster in charge of assembly, so in charge of getting the look and the markers right at every call site. Handing the composer data moves both from trusted at each poster to guaranteed in one place.

**Why a record of its own, beside ADR-037.** ADR-037 protects a region inside a body an agent rewrites, and reads its footer back only to find it inert. Here the producer writes no comment text at all, and readers recover a positive value from the result, the verdict word, so the round trip is load-bearing.

**Why two lists, joined by name, and not one.** The registry answers what programs may rely on and whom a reader trusts; the style file answers how a person reads the comment. One file holding both would let a change of look touch what a reader trusts, and would make every icon a parser's concern. Joined by kind name under a test, neither can grow a kind the other lacks.

**Why no project may restyle.** A project's restyling would make the gallery show something other than what its readers see, would leave the contract lines guarded only by the hope that no override touches them, and would split one capability's voice into one per project. Its comments are its output, as its commands' messages are, and those no project restyles either.

**Why the composer never posts.** Posting is where trust is decided: the ownership seam judges a claim, the state-issue seam whose comment counts. Keeping the composer a pure function of data leaves that judgement in each seam, and leaves the composer testable with no tracker.

**Why today's bytes first.** Moving every poster onto the composer and changing the look at once would make each move a change readers see, and a broken reader hard to tell from a new look. With an identity renderer first, the move changes nothing anyone can see, and each later change of look is small, reviewed in the gallery, and declared.

**Why stamps, not words, for duplicates.** The look is meant to change. A retry that finds its comment by its words is correct only until the words change, and then posts a second comment.

### Alternatives considered

- **Shared formatting helpers, posters keep assembly.** Rejected: the look and the markers stay only as consistent as the least careful poster.
- **Move the composer to the backbone now.** Rejected: there is one code consumer today. Point 3's trigger moves it when a second appears.
- **A byte-exact round trip of the whole comment.** Rejected: it would forbid the changes of look the composer exists to allow. Readers need only the machine parts.
- **A template layer for the human layout.** Rejected: a templating engine would join every comment-posting script, and logic in templates is not tested, for a handful of kinds whose layout a code edit changes cheaply. The gallery gives the review a template layer was meant to serve, as real output.
- **A project override file for the look.** Rejected by the person who decides the capability's design: every comment reads the same in every project (point 4).
- **The registry holds the look too.** Rejected: it mixes what readers trust with how a comment reads (Rationale above).
- **Fold the composer into DEC-052.** Rejected: what a comment carries is the capability's own decision; how its text is built is a contract the posters, the seams and the library share.

## Implications

- **Rests on ADR-119 and DEC-101,** whose registry and library it joins, and lands no earlier than the change that proposes them. The composer's Task, which DEC-101 names, builds point 9's identity renderer, the guards and the tests of points 4, 6, 7 and 8, once this record and those are accepted.
- **The posters move onto the composer** in DEC-101's writers' move, each writer's hidden lines byte for byte and its visible text through the composer. Adding a poster later means routing it through the composer, or failing the guard.
- **The existing homes of comment formats move onto it.** The audit template in `validation-severity.yaml`, read by the audit module, and the marker literals across the library move: formats a program reads into the registry, the look into `comment-style.yaml`. Until each has moved, the guard of point 7 is not written green over it.
- **`comment-style.yaml` is authored through the schema skill,** citing DEC-052, with the roster DEC-052 destines for it, and a test holding it to the registry. It is a schema the capability alone reads: no project fills it, so it needs no migration.
- **A committed gallery, kept as a snapshot test.** Since the composer is a pure function, a fixed set of sample inputs, with fixed versions, dates and numbers, renders to golden Markdown files in the repository. One test renders them in its update mode and checks them by default, so any change to the composer or the style file that alters a comment fails the test and shows as a diff a person reviews before it ships. The round trip guards the machine parts; the gallery guards everything a person sees.
- **Pass-through kinds are append-only** in the composer (point 5): neither it nor the guard routes free-form or hook words through a path that strips.
- **The review round's one combined comment** is decided in a project-management record of its own, refining DEC-028, which carries the verdict's contract lines into that comment (#795). It builds on this composer, the library and the verdict reader's move onto it. This record decides no verdict grammar.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first, and accepted with it (COR-066 point 5):
  - **DEC-044, point 3,** replaced: the look of audit comments is the capability's alone, and no project restyles it; the machine stamp stays fixed. Its title and summary say the presentation is rendered, not overridable. No project override was ever built, so nothing migrates.
  - **DEC-044, point 4,** refined: the default render follows DEC-052's house style, through the composer, and its clause that a project's own template stays its own is withdrawn.
  - **DEC-049, point 4,** refined: the one canonical format is the capability's, built by the composer, read from `validation-severity.yaml`'s `audit_comment_template` until the style file holds it, and no project overrides it.
  - **ADR-041, point 3,** first bullet: the ownership-event comment's stamp is built by the audit-log facility's builder through the machine-note library's writer, and its text by the composer, which places that stamp; this seam's writer posts it.
  - **ADR-071, point 1,** "The guard": the code allowed to build a state issue's marker or event comments includes the composer, beside the seam, the shared builder and the library's writers.
  - **ADR-071, point 5,** "The builder." and "The frame.": the event's stamp is built through the library's writer, and its comment's text, with DEC-052's frame, by the composer; the seam's writer posts it.
- **Accepted by the maintainer before anything builds on it** ([PRJ-005](../../../.pkit/decisions/project/PRJ-005-adopt-adrs.md)), a forward design contract, not accepted by its author.
- **What this record pins, and what it leaves.** It pins how a comment's text is built. What each comment carries and how it reads are DEC-052's; the formats programs read are the registry's; the concrete look is the style file's. For maintainers on call: where a posted comment drops its footer, doubles the `🧰` mark, posts twice after a change of look, or a gate cannot read a verdict back, the composer or its guard has been bypassed; check that first.
