---
id: ADR-054
title: Compose the text of every comment project-management posts through one composer
status: proposed
date: 2026-09-15
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

## Summary

**In plain terms:** every comment project-management's commands post gets its text from one place, the *comment composer*. A command hands the composer the comment's kind and its facts, and the composer returns the finished text: the visible words, the hidden lines programs read, and the footer. The command, or the seam that owns that kind of comment, then posts it. The composer never posts.

How a comment looks is read from one style file the capability owns, and from nowhere else: no project restyles any kind ([project-management:DEC-103-comments-read-alike]). Words a person, a hook or a declaration supplies never open a comment the composer builds. Which kinds of comment exist, and the formats programs read in them, are listed in the registry of machine-read notes ([ADR-119](ADR-119-machine-note-library.md)). A test joins the two lists by kind name.

Some visible lines are read by programs too, such as a review's verdict line. They are *contract lines*. The composer places each one word for word, and refuses a style that would change or imitate one. The first composer gives today's comments byte for byte; the house style of [project-management:DEC-052](../../../.pkit/capabilities/project-management/decisions/DEC-052-comment-house-style.md) then comes one kind at a time, each change reviewed in a committed gallery of rendered comments.

## Context

DEC-052 decided what every comment the capability posts carries and how it reads: the boundary rule, the two content categories, the frame of a kind marker and a provenance footer, and the house style. It left out how the text is built. Today each poster builds its own: the audit step, the filing helper, the move step, the review step and the free-form and hook pass-through each join icons, words, a marker and a footer inline.

Three things cannot hold while each poster builds its own text:

1. **One look.** DEC-052's frame and boundary rule are only as consistent as the least careful poster. One that forgets the footer, or repeats the `🧰` mark on the payload line, drifts unseen.
2. **Readable by programs.** Several readers parse pkit comments back: the merge gate reads a verdict from its first line ([project-management:DEC-028](../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)); the free-form verb's spoof guard reads the same grammar to refuse a forged verdict ([project-management:DEC-047](../../../.pkit/capabilities/project-management/decisions/DEC-047-freeform-comment-verb.md)), a reader where a miss lets an approval be forged; and kinds and hook retries are found by their hidden markers. A hand-built comment has no guarantee that what it writes is what those readers expect.
3. **A change of look against a retry's match.** An audit writer skips a retry only where an earlier comment of its own is byte for byte the comment it would post. That was chosen so that a comment which merely quotes a stamp cannot pass for the record and suppress it, at the price of an extra comment now and then (#902). A change of look between a post and its retry makes that match miss, so the retry posts a second comment: noise, not a lost record.

[project-management:DEC-101-machine-notes-one-mechanism] and ADR-119 have since put every hidden note behind one library: one grammar, one parser, a writer for each kind, and a registry of kinds, markers, readers and contract lines. Each seam keeps deciding what a note means and whom to trust. ADR-119 leaves the visible text, and how a comment looks, to this record.

## Decision

### 1. One composer builds every comment's text

A single module of the capability's library, the comment composer, is the only place the text of a comment project-management's commands post is built. Every poster gets the text it posts by handing the composer structured data, and posts what it returns. No poster joins comment markup (icons, layout, marker, footer) inline. This is [ADR-026](ADR-026-substrate-map-read-path-contract.md)'s sole constructor and [ADR-031](ADR-031-substrate-write-path-contract.md)'s single construction point, applied to the whole comment.

### 2. The interface is `format(data) → string`

The composer takes the comment's **kind** and that kind's fields, and returns the final text. Producers hand over data, never text, and the composer writes every character. A producer can build against the interface before the look it will wear is settled, and the look can change behind the interface without touching a producer. The producer never owns the comment's bytes, as under [ADR-037](ADR-037-provenance-write-path-contract.md) the agent never owns the footer's.

### 3. Its home is the capability's library

The composer lives with its one code consumer, the project-management capability, not in the backbone. The comments it builds are those project-management's commands post: only this capability writes the notes programs read (DEC-101 point 9), and a declared kind is posted by its commands, in the one entry the style file holds for such kinds (DEC-103 point 4). So a home more than one component imports would serve no second consumer, as ADR-119 point 1 finds of the library beneath it. A comment another capability posts by its own means, such as a living-docs agent's comment on a pull request, is outside this record.

### 4. The registry decides what programs read; one style file decides the look

- **The registry is the authority** on what programs read: each comment kind's marker, each note's hidden lines, each reader's category, and each contract line with the record that owns its wording ([ADR-119](ADR-119-machine-note-library.md) point 3). An event's comment kind is an event type of the audit kind, named and fielded as the audit-log schema lists it (DEC-101 point 2). The composer adds no kind, marker or contract line of its own.
- **One style file holds the look and the roster.** It is the capability's own, and holds what DEC-103 point 2 gives it: each comment kind's icon, label, section labels, glyphs and layout, the payload DEC-052's roster names for it, and each event type's verbosity. It holds no format a program parses.
- **Joined by kind name, and a test holds the join.** A test fails where a kind is in the style file and in neither the registry nor the audit-log schema's event types, or is in either of those, posted as a comment, and not in the style file. A declared kind, whoever declares it, is joined to the style file's one entry for such kinds, and brings words only (DEC-103 point 4).
- **Code assembles.** The composer reads the look from the style file, lays out the human structure and places the parts the registry owns. There is no template layer: the layout lives in code, which is tested directly, and no templating engine joins the comment-posting scripts.
- **One path to the look.** The composer reads the style file from the capability's own folder, and resolves no path in a project's files, so no project file can reach a comment's look, its markers or its contract lines (DEC-103 point 2).

### 5. The footer comes from the provenance helper; a comment holds exactly one, and pass-through text is never stripped

The composer takes the footer's bytes from the provenance module's footer helper, the one that only builds them, not the one that strips and reissues a body's footer (ADR-037). A comment is built once and never edited, so it holds exactly one footer by construction, where a body, rewritten, needs strip-then-append. One hazard binds: the footer's strip must never run over a pass-through comment (free-form, hook), whose words are a user's or an adopter's, since a footer line pasted into them would make a strip delete everything after it. So pass-through kinds are append-only: the composer frames the untouched words, appends one footer and strips nothing. This is DEC-052's rule that pass-through text is framed, never restyled.

### 6. What programs read survives the round trip: `parse(render(x)) == x`

Each comment's machine parts are written to the formats the registry holds, so each reader recovers them from the posted text: the kind's marker, any id it carries (a hook's retry key, an act's id), the hidden lines the library's writers build, and each contract line. A test of `parse(render(x)) == x` over those parts holds the composer and every reader to one format, so they cannot drift; for the spoof guard a drift fails open, which is what earns the test its place. The test binds the machine parts, not the whole text: the visible prose stays free to change. The footer is out of its scope, since nothing parses a comment's footer back.

### 7. A guard proves no comment is built outside the composer

A scan of every capability's scripts, agent definitions and prompts, the set ADR-119 point 6 scans for hidden literals, holds that none builds the text of a comment project-management's commands post outside the composer's call path. It is keyed to that capability's comments: a body that carries one of the markers the registry lists, or is handed to one of the capability's posting calls, in code; and, in an agent definition or prompt, an instruction to compose such a comment from a template. The audit comment of a bypassable rule no command checks is exempt by name, each rule listed beside the scan, until the follow-up DEC-103 names gives it a path. A comment another capability posts with no marker of this one's is outside the scan. The round-trip test proves the composer builds the machine parts right; the guard proves it is the only builder. They ship together, as in ADR-026, ADR-031 and ADR-037.

### 8. The composer builds text and never posts

- **It posts nothing and reads no tracker.** It takes data and returns text. Each kind's poster, or the seam that holds the kind, posts it, and keeps deciding whose comment it trusts (ADR-119 point 2).
- **Its place in the layers.** It sits below the posters and seams, which call it, and above the machine-note library, whose writers give it each note's hidden bytes to place and through which it takes each contract line, as the registry holds it. The library never calls the composer, and the composer calls no seam and no poster.
- **A guard test holds the layering:** the composer imports no seam, no poster and nothing that reaches the tracker. Of the machine-note library it imports only the parts that read no GitHub, such as the writers, the parser, the reader of lines and the escaper, never the trust primitives, which read it (ADR-119 point 2). The library imports nothing of the composer.

### 9. Today's text first, then the house style kind by kind

The first composer is an identity renderer: for every kind it gives the bytes that kind's poster writes today, and the gallery of point 12, rendered from today's posters, holds it so. The posters move onto it with no change a reader can see. The house style then comes one kind at a time, each in a change of its own that changes that kind's entry in the style file and its pages of the gallery, and declares a changeset naming how the comment reads otherwise.

### 10. Contract lines are placed word for word, and no style can change or fake one

- **Each contract line has a slot of its own.** A contract line is a visible line a program parses: a verdict's first line, a finding's tag such as `[block]`, the `Approved` line, a typed wait, a bypass's line, and the first line of a free-form comment under DEC-047's grammar. The record the registry names for it owns its wording. The composer places it word for word in its slot, and no part of the look reaches inside it.
- **The composer refuses a style that would change one.** It refuses a style entry that rewrites, moves, drops or wraps a contract line, and one whose own text a reader of a contract line would read as one, such as a label shaped like a verdict line. The refusal fails the tests, so no such entry reaches a release.
- **Supplied words never open a comment.** No comment the composer builds opens with words a person, a hook or a declaration supplies: a frame line the capability writes comes first, the note's hidden stamp or a title, so a reader that reads a comment's first line, as the merge gate's verdict reader and the approval reader do, never reads supplied words as a contract line. The one exception is a free-form comment, whose first line is the author's, and which the free-form verb refuses where it would read as a contract line (DEC-047 point 5). A test holds that every kind but the free-form one opens with a frame line. Today's hook comment already opens with its hidden stamp; the house style's trailing marker (DEC-052) never moves that stamp off a hook's first line.
- **Supplied words are guarded where they enter.** A person's words that imitate a contract line are refused or escaped by the free-form verb (DEC-047 point 5, DEC-101 point 7). A hook's message and a declared kind's words are committed configuration, which the commands let through unescaped (DEC-101 point 7). Beyond the frame-first rule, such a line is guarded only by the checks its reader makes of the comment that carries it: the merge gate's search for a verdict's marker and, on its remote path, its author check; and the approval reader's check of the account that posted. The project or capability that commits the words answers for them.

### 11. The composer carries each comment's stamp and act id

Every comment the composer builds carries the hidden stamp of its note, and its act's id where the kind has one, in the form the registry holds, so a reader can find a comment by them rather than by its visible text. How a retry finds its earlier comment is its reader's to decide, not the composer's: this record leaves the audit writers' byte-for-byte match, and its defence against a quoted stamp (Context, item 3), as they are.

### 12. A committed gallery shows every comment as it reads

- **What it is.** Since the composer is a pure function, a fixed set of sample inputs, with fixed versions, dates and numbers, renders to golden Markdown files in the repository, at least one for each comment kind.
- **How it is held.** One test renders them in its update mode and checks them by default, so any change to the composer or the style file that alters a comment fails the test and shows as a diff a person reviews before it ships.
- **What it guards.** The round trip guards the machine parts; the gallery guards everything a person sees. Since no project restyles a comment, what the gallery shows is what every project's readers see.

## Rationale

**Why data in and text out, rather than shared helpers.** Helpers a poster calls to add a footer or a marker leave the poster in charge of assembly, so in charge of getting the look and the markers right at every call site. Handing the composer data moves both from trusted at each poster to guaranteed in one place.

**Why a record of its own, beside ADR-037.** ADR-037 protects a region inside a body an agent rewrites, and reads its footer back only to find it inert. Here the producer writes no comment text at all, and readers recover a positive value from the result, the verdict word, so the round trip is load-bearing.

**Why two lists, joined by name, and not one.** The registry answers what programs may rely on and whom a reader trusts; the style file answers how a person reads the comment. One file holding both would let a change of look touch what a reader trusts, and would make every icon a parser's concern. Joined by kind name under a test, neither can grow a kind the other lacks.

**Why one path to the look.** DEC-103 decides that no project restyles a comment. Architecturally, that leaves the composer a single input for the look, which the tests, the refusal of point 10 and the gallery all read, so each holds of every project's comments with no case per project.

**Why the composer never posts.** Posting is where trust is decided: the ownership seam judges a claim, the state-issue seam whose comment counts. Keeping the composer a pure function of data leaves that judgement in each seam, and leaves the composer testable with no tracker.

**Why today's bytes first.** Moving every poster onto the composer and changing the look at once would make each move a change readers see, and a broken reader hard to tell from a new look. With an identity renderer first, the move changes nothing anyone can see, and each later change of look is small, reviewed in the gallery, and declared.

**Why the composer carries the stamp, and leaves the lookup.** A reader can find a comment by its stamp only where every comment carries one in one form, and that much is the composer's. Which match a retry trusts weighs a duplicate against a suppressed record, a judgement of trust, which ADR-119 point 2 leaves to each seam and DEC-101 point 3 to its named changes of what a reader counts.

### Alternatives considered

- **Shared formatting helpers, posters keep assembly.** Rejected: the look and the markers stay only as consistent as the least careful poster.
- **A home more than one component imports.** Rejected: only this capability's commands post the comments it builds (point 3).
- **A byte-exact round trip of the whole comment.** Rejected: it would forbid the changes of look the composer exists to allow. Readers need only the machine parts.
- **A template layer for the human layout.** Rejected: a templating engine would join every comment-posting script, and logic in templates is not tested, for a handful of kinds whose layout a code edit changes cheaply. The gallery gives the review a template layer was meant to serve, as real output.
- **A path that resolves a project's override of the look.** Rejected with DEC-103's reasons: it would leave comments the gallery never showed, and contract lines guarded per project rather than once.
- **The registry holds the look too.** Rejected: it mixes what readers trust with how a comment reads (Rationale above).
- **The composer looks up earlier comments by stamp.** Rejected: it would read the tracker and decide a matter of trust, both the seams' (point 8).
- **Fold the composer into DEC-052.** Rejected: what a comment carries is the capability's own decision; how its text is built is a contract the posters, the seams and the library share.

## Implications

- **Rests on ADR-119, DEC-101 and DEC-103,** whose registry, library and single source of the look it joins, and lands no earlier than the changes that propose them. The composer's Task, which DEC-101 names, builds point 9's identity renderer, the gallery, and the guards and tests of points 4, 6, 7 and 8, once this record and those are accepted.
- **The posters move onto the composer** in DEC-101's writers' move, each writer's hidden lines byte for byte and its visible text through the composer. Adding a poster later means routing it through the composer, or failing the guard.
- **The existing homes of comment formats move onto it.** The audit template in the validation-severity schema, read by the audit module, and the marker literals across the library move: formats a program reads into the registry, the look into the style file. The guard of point 7 is turned on over each poster only once that poster's formats have moved, so it never passes while a poster still builds part of a comment outside the composer.
- **The style file is authored through the schema skill,** citing DEC-052 and DEC-103, with the roster DEC-052 destines for it, and a test holding it to the registry. It is a schema the capability alone reads: no project fills it, so it needs no migration.
- **Agents post no audit comment themselves where a command checks the rule** (DEC-103 point 5): the scan of point 7 over agent definitions and prompts lands with the move of the audit writers, beside the edits to what the agents read that DEC-103 names, with the rules no command checks exempt by name.
- **Pass-through kinds are append-only** in the composer (point 5): neither it nor the guard routes free-form or hook words through a path that strips.
- **Declared words are placed at run time,** read from the declarations, so the style file's refusal in the tests never sees them; the frame-first rule of point 10 is what keeps them from reading as a contract line.
- **How a retry finds its earlier comment** is left to a change of its own, beside DEC-101's named changes of what a reader counts: whether the audit writers' skip keys on the stamp the composer carries, and what then stands in for the byte-for-byte match's defence against a quoted stamp (#902). Until it lands, a change of look between a post and its retry may leave one extra comment.
- **The review round's one combined comment** is left to a record of its own (#795), which builds on this composer. This record decides no verdict grammar.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5). The edits to project-management's records are DEC-103's, named there.
  - **ADR-041, point 3,** first bullet: the ownership-event comment's stamp is built by the audit-log facility's builder through the machine-note library's writer, and its text by the composer, which places that stamp; this seam's writer posts it, and none builds the stamped comment or its text inline.
  - **ADR-041, its summary, its Context's "The realization surface." and its Implications' "One event builder for two seams.":** the audit-log facility's builder builds and parses each event's stamp, and the composer builds its text; the ownership seam's writer asks the one for the stamp and the other for the text.
  - **ADR-071, point 1,** "The guard": no code outside the seam, the shared builder and the library's writers builds a state issue's marker, an event comment for it or its description's region, save that the composer builds an event comment's text around the stamp the writers build; the composer builds no state issue's marker and no region.
  - **ADR-071, point 1,** "What they share.", and its Rationale's "Why one reader of a log, and one builder.": one builder builds and parses both seams' event stamps, and the composer builds their comments' text.
  - **ADR-071, point 5,** "The builder." and "The frame.": the audit-log facility's module builds each event's stamp through the library's writer and parses a comment back into an event or nothing; the composer builds the comment's text, with DEC-052's frame, around that stamp; the module builds the ownership seam's events' stamps too, and the seam's writer posts each comment.
  - **ADR-119, point 3,** completed: the registry also lists each comment kind that is no event type of the audit kind, with its marker and the readers of it, none where nothing reads it yet.
- **Accepted by the maintainer before anything builds on it** ([PRJ-005](../../../.pkit/decisions/project/PRJ-005-adopt-adrs.md)), a forward design contract, not accepted by its author.
- **What this record pins, and what it leaves.** It pins how a comment's text is built. What each comment carries and how it reads are DEC-052's, and that it reads alike in every project DEC-103's; the formats programs read are the registry's; the concrete look is the style file's. For maintainers on call: where a posted comment drops its footer, doubles the `🧰` mark, or a gate cannot read a verdict back, the composer or its guard has been bypassed; check that first.
