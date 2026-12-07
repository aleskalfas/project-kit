---
id: DEC-086
title: A brand starts from the brand's brief, the person's words kept in the brand's version
status: proposed
date: 2026-12-07
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** before the designer draws a brand it builds, or changes as a whole, it asks the person for the brand's *brief*: who the brand's pieces are for, a few words for how the brand should feel, and any brands the person admires or dislikes. It saves the person's words, as they said them, in a short YAML file in the brand's version folder, `brand-brief.yaml`, and draws the brand's two or three variants to answer them. Once the person chooses a variant, their choice goes into the same file. A light schema holds the file's shape, so a part left out, a part's name mistyped or a part out of shape is caught, and never judges the words. A brand version released with the file names a release of the capability that reads it, so an older install refuses that version by name. The check fails a malformed brand's brief only where the project can correct it, and inside a released version asks for attention instead. The file holds no value: colours, type and space stay the brand's. No review judges a drawing against it, since how a brand feels is taste, and taste is the person's. The person may decline any part of it, for one brand or standing, and a brand that has no brand's brief reads as before.

## Context

[visual-communication:DEC-083-variants-and-rounds] has the designer draw two or three *variants* of a brand it builds, or changes as a whole, each giving another *character*, and the person chooses among them (point 1). It does not say where the characters come from. Nor does any other record: a piece's brief says what a piece must show and why ([visual-communication:DEC-029-piece-brief]), and in this capability's records *brief* alone means a piece's brief (DEC-029 point 1). A brand dresses many pieces, so no piece's brief speaks for it.

**What went wrong.** The designer built project-kit's first brand from its own guess at the project's character, and handed over one drawing, so the maintainer could only accept it or turn it down ([project-kit#3603](https://github.com/aleskalfas/project-kit/issues/3603); [project-kit#3616](https://github.com/aleskalfas/project-kit/issues/3616)). Variants now give the person a choice. Drawn from a guess, though, they span only what the designer guessed. The designer kept its reading of the character in a comment of the brand's library file, in its own words, where the person's never were.

**What the issue asked, and what is decided already.** The issue asks for the brand's brief first, for at least three distinct directions on the same few pages, and for only the chosen one to go through the designer's round. DEC-083 decides the last two: two or three variants, drawn on pages of a piece the brand dresses, and the rounds run only on the variant the person chose (points 1 and 5). This record leaves that count as it stands, and decides the brand's brief.

The words it uses:
- **The person, the asker, a hand-over, a word of the person, a variant and a brand's character** are DEC-083's (Context). The person is the one who makes the ship call ([visual-communication:DEC-070-ship-call-and-one-round], Context).
- **The brand's brief** is what this record decides: the person's intent for one brand, and their choice among its variants (point 2). *Brief* alone still means a piece's brief, and this record calls that one *the piece's brief*.
- **A brand's version folder** is the folder of one version of the brand in the project's library folder, which holds its library file, its tokens and its other files ([visual-communication:DEC-084-libraries-by-owner-and-kind] point 1).
- **The release a version needs** is the oldest release of the capability that reads it, which a library names and its release writes ([visual-communication:DEC-003-change-over-time] point 1; [visual-communication:DEC-014-own-library-needed-release] point 1).

## Decision

**Before it draws a brand it builds, or changes as a whole, the designer asks the person for the brand's brief, saves the person's words in a file of the capability's format in the brand's version folder, and draws the brand's variants to answer them. The person's choice among the variants joins the file. A schema holds the file's shape and never its words, and a brand's version released once the schema has shipped names a release that reads it. The brand's brief holds no value, and no review judges against it.**

### 1. Before it draws a brand, the designer asks for the brand's brief

- **When.** Before the designer draws a brand it builds, or changes as a whole: the cases where DEC-083 point 1 has it draw a brand's variants. A brand it changes in part, such as by a mend, takes no new brand's brief. The designer reads the brand's brief, where the brand holds one.
- **Asked even where the variants are skipped.** Where the person skips the variants of a brand (DEC-083 point 1), the designer still asks for the brand's brief, and draws its one answer to it.
- **A brand's brief already there.** Where the brand already holds one, the designer shows it to the person, and asks whether it stands or what changes, before it draws a change as a whole.
- **As a request of its own,** before the variants, its three parts asked together (point 2). Where a piece the brand will dress is open too, the brand's brief comes before the brand's variants, and those before the piece's. This record decides that the brand's brief comes first. DEC-083 point 1 ("One choice at a time") puts the brand's variants before the piece's.
- **The person's words, as they said them.** The brand's brief takes what the person said, word for word. The designer offers no sample words for the feel before the person answers, so the words are the person's. It may ask what a word means, and writes the answer in the person's words too. An agent's account of what the person wants, which quotes nothing they said, is no brand's brief, as it is no word of the person (DEC-083, Context).
- **Where the person cannot be asked.** A designer dispatched by another agent returns its request to whoever dispatched it, and draws nothing of the brand until the person's words reach it, as their own message or quoted word for word. No agent writes a brand's brief in the person's place.
- **Declined on the person's word.** The person may decline to give a brand's brief, whole or in part. The person may also decline it standing, for a kind of work or for a batch of brands they name. A standing decline holds for each designer handed the person's words for it, and a designer handed none asks. The designer draws without what was declined, and names at the hand-over each part the person declined, with their words.

### 2. What a brand's brief holds, in one file of the brand's version

A brand's brief holds three parts of the person's intent, and then their choice, each under its key:
- **The audience,** `audience`: who the pieces the brand dresses are for, such as the developers who use a tool, or the families who visit a museum.
- **The feel,** `feel`: a few words for how the brand should feel, such as calm, precise and warm.
- **References,** `references`: brands the person admires, under `admired`, and brands they dislike, under `disliked`. Each is a list of entries, each with the brand's `name` and, where the person says it, `why` they admire or dislike it. An empty list says the person named none.
- **The choice,** `choice`: the person's word that chose among the variants (point 3).

Each of the three parts of intent holds the person's words, or says that the person declined it, as `declined:` with the words they declined it in, and none is left out (point 5). So a brand's brief the person declined whole still has its file: each of its three parts says `declined`, and the choice follows.

It never holds a value, such as a colour, a typeface or a size. Values are the brand's tokens' to give ([visual-communication:DEC-001-visual-communication-discipline] point 5). A value the person names, such as a colour they want, is kept as their words in the part they said it in, and the designer weighs it as it draws.

The file:
- **Where it lies, and its name.** In the brand's version folder, beside its library file and its tokens, as `brand-brief.yaml`. The name is fixed, so every reader finds it by that name, and it is never a piece's `brief.yaml`, which is what *the brief* names to a reviewer (DEC-029 point 1).
- **Written by the designer, never by a command.** The designer writes the person's words into it, its binding at its top included (point 5). No command writes or changes what it says. This record decides that for the brand's brief, as [visual-communication:DEC-002-files-and-validation] point 5 decides it for the piece's brief.
- **Part of the version.** It is released with the version, so the brand's brief in a released version never changes (DEC-003 point 6). When the designer starts the brand's next version, it carries the brand's brief into it.
- **Changed on the person's word.** In a version not yet released, the designer changes the brand's brief where the person says it changes, in their words. In a released version, the change waits for the brand's next version.
- **Optional, and its words read by nothing that draws or checks.** A brand without one reads as before. What draws or checks a piece never reads what it says: the readers of a version take it up only to hold it to its schema (point 5).

### 3. The brand's variants answer the brand's brief, and the person's choice joins it

- **Each within the brand's brief.** Each variant gives a character the feel of the brand's brief allows, suited to its audience. The variants still differ from one another in character, as DEC-083 point 1 asks.
- **A nested brand reads up its chain.** A brand that builds on another also reads the brand's brief of each brand in its chain of bases, in the versions it builds on (DEC-084 point 3). Its own brand's brief speaks for it, and each base's brand's brief says what the values it takes from that base were drawn to answer.
- **How each reads it.** At the hand-over, the designer says, for each variant, how it reads the words of the brand's brief, beside what DEC-083 point 1 has it name for each pair.
- **No recommendation before the person's first answer,** as DEC-083 point 1 has it. After it, or where the person asks for its view, the designer says which variant best meets the piece's brief's goals and relations, as DEC-083 point 1 has it, and also which best answers the brand's brief, and why. Where the person declined every part of the brand's brief, it says that it has no brand's brief to read the variants against.
- **The choice, written once the person chooses.** The designer writes into the brand's brief the person's word that chose among the variants, quoted, under `words`, and beside it, under `label`, the label of the character of the variant they chose, as the designer named it at the hand-over. The key `label` marks those words as the designer's, not the person's.
- **No choice where the variants were skipped.** Where the person skipped the variants, the brand's brief records no choice.
- **A later change as a whole.** Where the designer changes the brand as a whole again, the brand's brief in the new version holds the new choice. The earlier choice stays in the earlier version's file, where a designer that changes the brand later reads what the person chose, and in what words.

### 4. How a brand feels stays the person's to judge

- **No review judges against it.** Whether a brand feels as the brand's brief says is a judgement of taste, the person's alone (DEC-070, Rationale, "Why the person makes the ship call"). So no review reads or cites the brand's brief, and nothing a review steers rests on it (DEC-083 point 4). The reviewer, which reads the brand's version folder for its tokens, is told not to read `brand-brief.yaml`.
- **At no level.** This record places neither the brand's brief nor its decline at any level of the delegation setting ([COR-072](../../../decisions/core/COR-072-delegation-levels.md) point 13). Each stays the person's at every level, as the choice among variants does.

### 5. The file is read in the capability's format, which holds its shape and never its words

- **Its schema.** The file names its schema, `visual-communication:brand-brief`, and its format number at its top, as every file of the capability's format does (DEC-002 point 3), and the capability names `brand-brief.yaml` a brand's brief only in a brand's version folder, so in a version of another kind of library nothing reads a file of that name as one. It holds these parts, and no other key, at its top or within a part:
  - `audience`, required: the person's words, or `declined:` with their words;
  - `feel`, required: the same;
  - `references`, required: `admired` and `disliked`, each a list of entries of a `name` and an optional `why`, empty where the person named none; or the whole part `declined:` with their words;
  - `choice`, optional: `words`, the person's word quoted, and `label`, the designer's label.
  The schema takes any words in each, and judges none. The three parts of intent are required, so a part never asked differs from one declined (Rationale, "Why a decline is written too"). The choice is optional, since it comes only once the person chooses, and none comes where the variants were skipped.
- **An addition, so the format number stays.** The brand's brief is an addition in DEC-003 point 1's sense, as this record has that point name it (Implications): no brand's version holds a `brand-brief.yaml` before this record, so no file written before changes shape, and the format number stays as it is (DEC-003 point 3). Nothing older is converted or migrated, and a later change of format reads the file through the converters with the rest of the version (DEC-003 point 2).
- **A version released once the schema has shipped names a release that reads it.** The release of a brand's version of the project's own writes the capability's current version as the release it needs, and the change that ships the schema moves that version at its release (DEC-014 points 1 and 2). So an older install refuses the version by its name and the release it needs: the fetch before it takes it (DEC-014 point 4), and the check, with each lock that names it, where the project already holds it (DEC-014 point 5). A fetched version therefore never reaches that install's data validation. One the project already holds meets both that failure and the core's finding on a binding that names no schema it holds, and so does one copied in by hand, as DEC-014 point 4 leaves open. Where the capability is authored, the number may understate (DEC-014 point 3), which is acceptable there, since the libraries written there for its own pieces are kept, never shipped ([pkit:PRJ-012-showcase-deck] point 3).
- **Read in its format.** The routine that reads a version in full reads the file against its binding and its schema, as it reads every file of the capability's format in a version (DEC-014 point 1). So the release of the project's own library, the fetch, the command that brings in a version the capability ships and the capability's own checks of the versions it ships each refuse a brand's brief whose binding is missing or that its schema refuses (DEC-002 point 3; DEC-003 points 4 to 6; [visual-communication:DEC-013-shipped-library-releases] point 6). None of them reads its words. A reader that takes up every YAML file of a version routes the file by its schema, and never reads it as a component.
- **The hash covers it.** The hash of a released version covers the file, so an edit to it there fails as any change to a released version does (DEC-003 points 4 and 9). Every command that copies, moves, releases or fetches a version whole carries it with the rest.
- **The check fails a malformed brand's brief only where the project can correct it** (DEC-002 point 7). In a version of the project's own not yet released, a brand's brief whose binding is missing or names another schema fails in the check (DEC-002 point 3), and one its schema refuses fails in the core's data validation (COR-023). Inside a released version, which only its releaser corrects, the check asks for attention on it, naming that owner, and never fails (DEC-002 point 7; DEC-084 point 6). Inside a copy of a version the capability ships, released or not, the attention names whoever maintains the capability, as DEC-003 point 9 has it. The core's data validation keeps its own severity on the file, as it keeps it on every bound library copy (DEC-002, Implications). The release and the fetch refuse a brand's brief its schema refuses, and the hash finds an edit after the release, so a released version with a malformed brand's brief reaches a project only by hand.

## Rationale

**Why the designer asks first.** A brand's character is a judgement of taste, which only the person made reliably (DEC-070, Rationale, "Why the person makes the ship call"). A designer that guesses it draws what it guessed, and its variants span only that guess. A few words from the person aim every variant at what they want, before any drawing is spent. They cost one request, and spare the rounds that would steer a brand drawn from a guess toward what the person had in mind from the start. The same holds where the person skips the variants: the one answer is still aimed by their words.

**Why its three parts are asked together.** Core's rule on discussing one decision at a time (RS-OPS-017) is kept. The brand's brief is information the person gives, three parts of one request, and no choice among options, so asking its parts together puts no three decisions to the person at once.

**Why these three parts, and no values.** The audience says what will suit, since a brand for developers and one for children read apart. The feel names the character in the person's own terms, the terms DEC-083 measures a brand's variants in. References are how a person not trained in design shows taste fastest, and a brand they dislike rules a whole direction out. Colours, type and space are the brand's values to give (DEC-001 point 5). Asking the person for them would have the person design the brand, and leave the variants nothing to differ in. A value the person wants is still kept, in their words.

**Why word for word.** A paraphrase is the designer's reading again, the guess this record replaces. The person's own words let a later designer read the person, not an earlier designer. Sample words offered before the person answers would be the designer's too, and a person who picked among them would give back the designer's guess.

**Why a decline is written too, and may stand.** A later designer that finds a part missing cannot tell a part never asked from one the person declined, and would ask again or guess. A part that says it was declined, in the person's words, tells it which. A standing decline lets a person who wants no brand's brief for a kind of work, or a batch, say so once, as a standing skip of the variants does (DEC-083, Rationale), and it reaches each designer as the person's own words.

**Why one file in the brand's version folder.** The brand's brief describes the brand, so it lies with the brand and goes where the brand goes, into a release, a copy or a move. A version is fixed at its release, so the brand's brief stands with the values it was drawn to, and a nested brand finds the brand's brief of each base in the versions it builds on. The library file is rewritten by commands, and keeping people's words apart from what commands write is DEC-002 point 5's. A file beside the versions would be one the library folder's layout refuses (DEC-084 point 6), and it would change under versions already released. A piece's brief speaks for one piece, while a brand dresses many.

**Why a schema that holds the shape alone.** A later designer finds a part by its name, so a part's name mistyped, such as `fele`, or a part out of shape, such as references written as one line, hides the person's words from it, and with no schema nothing would say so. Across a project's brands, briefs written by hand would drift in form, and each reader would have to guess each one's layout. A schema in the capability's format catches both where the file is written, with the binding, the strictness and the checks every other file of a version already has (DEC-002 point 3). It holds the shape and never the words, since what the brand's brief is worth is the person's words, and no check can judge words of taste.

**Why an addition, and the release a version needs.** A new kind of file, at a name no brand's version holds yet, leaves every older file as it was, which is what an addition is (DEC-003 point 1), so no format number need rise, and nothing waits on the core's reading of older numbers (DEC-003 point 3). What an older install lacks is the schema, and the release a version needs already says which release reads a version: an older install refuses the version by its name and that release, at the fetch or in the check, so its owner is told to upgrade, rather than left with only a binding that names nothing it holds.

**Why the check fails it only where the project can correct it.** That is the capability's policy for every finding (DEC-002 point 7). A malformed brand's brief in a released version is a fault only its releaser corrects in a new version, so the check asks for that owner's attention rather than fail the project for what it cannot mend. The core's data validation still fails a brand's brief its schema refuses, wherever it lies (DEC-002, Implications). Such a version arrives only by hand, since the release and the fetch refuse it and the hash finds an edit after the release.

**Why the choice joins it.** The choice is the person's last word on the brand's character, and the reason its values are what they are. A later designer that changes the brand needs it, and would otherwise find only the values.

**Why no review judges against it.** What the review steers needs no taste to judge (DEC-083, Context, "What the review steers"). Whether a brand reads as calm is taste. A review that steered by it would set its taste above the person's, as the tests behind DEC-070 found a critic's loop did (DEC-070, Context). The designer's recommendation reads the variants against the feel all the same, and that is acceptable though taste is the person's, since it only advises, and comes only after the person's first answer, so the person has read the variants on their own first and the choice stays theirs.

**Why the brand's brief and its decline are at no level.** As with the choice among variants, nothing but the person could check an agent that wrote a brand's brief, or declined one, in the person's place (DEC-083, Rationale, "Why the choice and the skip are at no level").

### Alternatives considered

- **The designer reads the project's character from the project,** as it did. Rejected: the guess this record replaces (Context).
- **At least three variants for a brand,** as the issue asked. Not taken: DEC-083 decides two or three, and its trigger to revisit more stands ("More than three variants").
- **No file, the brand's brief kept in the hand-off.** Rejected: a later designer, in another session, would never see the person's words.
- **A plain-text file with no schema.** Rejected: nothing would catch a part's name mistyped or a part out of shape, and briefs across a project's brands would drift in form (Rationale, "Why a schema that holds the shape alone").
- **The brand's intent in a comment of its library file,** as project-kit's brand keeps it. Rejected: commands rewrite that file, and the comment held the designer's words, not the person's.
- **A file beside the brand's versions, one for the whole brand.** Rejected: the layout refuses a file outside a version, and the brand's brief would change under versions released against another.
- **The brand's intent in the brief of the piece it first dresses.** Rejected: the brand outlives that piece and dresses others.
- **A raised format number for the new file.** Rejected: no older file changes, so nothing calls for one, and the release a version needs already refuses the version on an install that cannot read it (Rationale, "Why an addition, and the release a version needs").
- **The person gives colours and typefaces.** Rejected, for the reasons of "Why these three parts, and no values".
- **The review judges the variants, or the brand, against the feel.** Rejected, for the reasons of "Why no review judges against it".
- **No brand's brief, the variants alone.** Not taken: variants drawn from a guess span only the guess (Context). Its trigger to revisit: a person says, of most brands they had drawn wherever the capability is installed, that the brand's brief did not change what the variants showed them.

## Implications

- **This record refines [visual-communication:DEC-083-variants-and-rounds] in two passages of point 1, and DEC-003 in one of point 1, each in place with a pointer to it, and overturns nothing.** Edits made in this change once this record is accepted (COR-066 point 5), sorted as the decisions README sorts them ("Refining an accepted record"):
  - **DEC-083 point 1, "Each within the same limits", edited in place.** After its first sentence it gains: "A brand's variants each answer the brand's brief (refinement per [visual-communication:DEC-086-brand-brief] point 3)."
  - **DEC-083 point 1, "No recommendation before the person's first answer", edited in place.** After its second sentence it gains: "For a brand's variants, it also says which best answers the brand's brief, or, where the person declined every part of that brief, that it has no brand's brief to read them against (refinement per [visual-communication:DEC-086-brand-brief] point 3)."
  - **DEC-003 point 1, "The format number", edited in place.** After its sentence on the field in which a top declares whether its pieces' current copies carry their position in a series, it gains: "The brand's brief, a file of its own schema in a brand's version folder, is such an addition (refinement per [visual-communication:DEC-086-brand-brief] point 5)."
- **Read against this record, and left as they stand:**
  - DEC-029, since *brief* alone still means a piece's brief, `brief.yaml`, and a reason for a library's own choice still lives with the library;
  - DEC-030, since the designer's method and what it writes of a piece's brief stay as they are;
  - DEC-001, DEC-002 and DEC-003 beyond the edit above, read through point 5;
  - DEC-013 and DEC-014, since the release a version needs, the full read, the fetch and the capability's own checks of the versions it ships already read every file of the capability's format in a version, and already refuse a version on an install older than the release it needs, by its name;
  - DEC-070 and DEC-083 beyond the edits above, since the count of variants, the rounds, the ship call and what the review steers stay as they are;
  - DEC-084, since the library folder's layout stays as it is, and its point 6 still keeps a fault inside a released version from failing;
  - [visual-communication:DEC-079-designer-releases-own-library], since the release of the project's own library runs as it does, the brand's brief released with its version;
  - COR-072, since this record places nothing at a level.
- **The work resting on it,** in this change once this record is accepted, or in a change built on it that lands no earlier:
  - **the schema,** `visual-communication:brand-brief` with its JSON Schema companion, its three required parts of intent, its optional choice and no other key (point 5);
  - **its binding:** `brand-brief.yaml` in a brand's version folder named among the capability's files, so the check's finding on a missing binding and the full read reach it (point 5);
  - **the readers of a version that take up every YAML file in it,** such as the engine's library loader and the full read's component pass, routing `brand-brief.yaml` by its schema and never reading it as a component (point 5);
  - **the check's reading, with tests:** a malformed brand's brief in a version not yet released fails, a part of intent left out among them; one in a released version asks for attention, naming its owner, and fails nothing of the check; one in a copy of a version the capability ships asks for attention, naming whoever maintains the capability; an edited brand's brief in a released version fails as `library-changed`; a brand's version that holds one loads and draws as it would without it; and a file of that name in a library that is no brand raises nothing of the check;
  - **the designer's definition,** for asking for the brand's brief, taking a standing decline, saving the person's words and their choice in it, reading the brand's brief of each of its bases, and drawing, naming and recommending the variants against it;
  - **the reviewer's definition,** one line telling it not to read `brand-brief.yaml` in the brand's version folder it reads for the brand's tokens (point 4);
  - **the skill that guides building a piece,** where it starts a brand of the project's own;
  - **the capability's page on files,** under brands, for the brand's brief's file, its schema, its parts and who writes it;
  - **the capability's page on checks,** for each finding on the brand's brief and its fix;
  - **the capability's README,** where it says how a brand's variants are drawn;
  - **the capability's analysis,** its use cases on making a brand (UC-105) and on building a brand on a brand (UC-106), for asking for the brand's brief and drawing the variants against it;
  - **a changeset** declaring a minor of the capability, for the schema and the two definitions.
- **A brand that has no brand's brief.** A brand built before this record reads as before. The designer asks for the brand's brief the next time it changes that brand as a whole.
- **Its changeset and migration.** The record alone moves no surface. The schema and the designer's and the reviewer's definitions change what a project meets wherever the capability is installed, so the change that makes them declares a minor of the capability in a changeset. The schema is an addition: no file a project holds changes shape, the format number stays, and a brand that has no brand's brief reads as before, so it owes no migration (COR-010).
- **Left open:** whether a brand the capability ships carries a brand's brief. Nothing requires one.
