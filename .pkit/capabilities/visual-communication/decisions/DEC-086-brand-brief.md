---
id: DEC-086
title: A brand starts from the brand's brief, the person's words kept in the brand's version
status: proposed
date: 2026-12-07
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** before the designer draws a brand it builds, or changes as a whole, it asks the person for the brand's *brief*: who the brand's pieces are for, a few words for how the brand should feel, and any brands the person admires or dislikes. It saves the person's words, as they said them, in a short plain-text file in the brand's version folder, `brand-brief.txt`, and draws the brand's two or three variants to answer them. Once the person chooses a variant, their choice goes into the same file. The file has no schema. The commands that check and read a brand's version raise nothing on it, yet it stays one of the version's files, released, copied and fetched with the rest. It holds no value: colours, type and space stay the brand's. No review judges a drawing against it, since how a brand feels is taste, and taste is the person's. The person may decline any part of it, for one brand or standing, and a brand that has no brand's brief reads as before.

## Context

[visual-communication:DEC-083-variants-and-rounds] has the designer draw two or three *variants* of a brand it builds, or changes as a whole, each giving another *character*, and the person chooses among them (point 1). It does not say where the characters come from. Nor does any other record: a piece's brief says what a piece must show and why ([visual-communication:DEC-029-piece-brief]), and in this capability's records *brief* alone means a piece's brief (DEC-029 point 1). A brand dresses many pieces, so no piece's brief speaks for it.

**What went wrong.** The designer built project-kit's first brand from its own guess at the project's character, and handed over one drawing, so the maintainer could only accept it or turn it down ([project-kit#3603](https://github.com/aleskalfas/project-kit/issues/3603); [project-kit#3616](https://github.com/aleskalfas/project-kit/issues/3616)). Variants now give the person a choice. Drawn from a guess, though, they span only what the designer guessed. The designer kept its reading of the character in a comment of the brand's library file, in its own words, where the person's never were.

**What the issue asked, and what is decided already.** The issue asks for the brand's brief first, for at least three distinct directions on the same few pages, and for only the chosen one to go through the designer's round. DEC-083 decides the last two: two or three variants, drawn on pages of a piece the brand dresses, and the rounds run only on the variant the person chose (points 1 and 5). This record leaves that count as it stands, and decides the brand's brief.

The words it uses:
- **The person, the asker, a hand-over, a word of the person, a variant and a brand's character** are DEC-083's (Context). The person is the one who makes the ship call ([visual-communication:DEC-070-ship-call-and-one-round], Context).
- **The brand's brief** is what this record decides: the person's intent for one brand, and their choice among its variants (point 2). *Brief* alone still means a piece's brief, and this record calls that one *the piece's brief*.
- **A brand's version folder** is the folder of one version of the brand in the project's library folder, which holds its library file, its tokens and its other files ([visual-communication:DEC-084-libraries-by-owner-and-kind] point 1).

## Decision

**Before it draws a brand it builds, or changes as a whole, the designer asks the person for the brand's brief, saves the person's words in a plain-text file of the brand's version folder, and draws the brand's variants to answer them. The person's choice among the variants joins the file. The brand's brief holds no value, no schema binds it, and no review judges against it.**

### 1. Before it draws a brand, the designer asks for the brand's brief

- **When.** Before the designer draws a brand it builds, or changes as a whole: the cases where DEC-083 point 1 has it draw a brand's variants. A brand it changes in part, such as by a mend, takes no new brand's brief. The designer reads the brand's brief, where the brand holds one.
- **Asked even where the variants are skipped.** Where the person skips the variants of a brand (DEC-083 point 1), the designer still asks for the brand's brief, and draws its one answer to it.
- **A brand's brief already there.** Where the brand already holds one, the designer shows it to the person, and asks whether it stands or what changes, before it draws a change as a whole.
- **As a request of its own,** before the variants, its three parts asked together (point 2). Where a piece the brand will dress is open too, the brand's brief comes before the brand's variants, and those before the piece's. This record decides that the brand's brief comes first. DEC-083 point 1 ("One choice at a time") puts the brand's variants before the piece's.
- **The person's words, as they said them.** The brand's brief takes what the person said, word for word. The designer offers no sample words for the feel before the person answers, so the words are the person's. It may ask what a word means, and writes the answer in the person's words too. An agent's account of what the person wants, which quotes nothing they said, is no brand's brief, as it is no word of the person (DEC-083, Context).
- **Where the person cannot be asked.** A designer dispatched by another agent returns its request to whoever dispatched it, and draws nothing of the brand until the person's words reach it, as their own message or quoted word for word. No agent writes a brand's brief in the person's place.
- **Declined on the person's word.** The person may decline to give a brand's brief, whole or in part. The person may also decline it standing, for a kind of work or for a batch of brands they name. A standing decline holds for each designer handed the person's words for it, and a designer handed none asks. The designer draws without what was declined, and names at the hand-over each part the person declined, with their words.

### 2. What a brand's brief holds, in one plain-text file of the brand's version

A brand's brief holds three parts of the person's intent, and then their choice:
- **The audience:** who the pieces the brand dresses are for, such as the developers who use a tool, or the families who visit a museum.
- **The feel:** a few words for how the brand should feel, such as calm, precise and warm.
- **References:** brands the person admires, and brands they dislike, each by its name and, where the person says it, what about it they admire or dislike.
- **The choice:** the person's word that chose among the variants (point 3).

Each part holds the person's words, or says that the person declined it, with the words they declined it in. So a brand's brief the person declined whole still has its file: each part says it was declined, and the choice follows.

It never holds a value, such as a colour, a typeface or a size. Values are the brand's tokens' to give ([visual-communication:DEC-001-visual-communication-discipline] point 5). A value the person names, such as a colour they want, is kept as their words in the part they said it in, and the designer weighs it as it draws.

The file:
- **Where it lies, and its name.** In the brand's version folder, beside its library file and its tokens, as `brand-brief.txt`. The name is fixed, so every reader finds it by that name, and it is never a piece's `brief.yaml`, which is what *the brief* names to a reviewer (DEC-029 point 1).
- **Plain words, with no schema.** It holds each part under its name, in the order above, and nothing binds its shape. No command writes or changes what it says. This record decides that for the brand's brief, as [visual-communication:DEC-002-files-and-validation] point 5 decides it for the piece's brief.
- **Part of the version.** It is released with the version, so the brand's brief in a released version never changes ([visual-communication:DEC-003-change-over-time] point 6). When the designer starts the brand's next version, it carries the brand's brief into it.
- **Changed on the person's word.** In a version not yet released, the designer changes the brand's brief where the person says it changes, in their words. In a released version, the change waits for the brand's next version.
- **One of the version's files, which nothing reads.** The check, the routine that reads a version in full, the command that brings in a version the capability ships and the command that fetches a version from another repository (DEC-003 points 4 and 5; [visual-communication:DEC-014-own-library-needed-release] points 1 and 4) raise no finding on `brand-brief.txt`, and refuse nothing for it. It stays one of the version's files all the same. The hash of a released version covers it, so an edit to it there is found as any change to a released version is (DEC-003 point 4), and every command that copies, moves, releases or fetches a version whole carries it with the rest. So it lies as a brand's font licences lie, a plain-text file in a version folder that nothing reads ([visual-communication:DEC-004-brands-and-notations] point 9). That is how these commands already treat such a file, and the build pins it with tests (Implications).
- **Optional.** Nothing that draws or checks a piece reads it, and a brand without one reads as before.

### 3. The brand's variants answer the brand's brief, and the person's choice joins it

- **Each within the brand's brief.** Each variant gives a character the feel of the brand's brief allows, suited to its audience. The variants still differ from one another in character, as DEC-083 point 1 asks.
- **A nested brand reads up its chain.** A brand that builds on another also reads the brand's brief of each brand in its chain of bases, in the versions it builds on (DEC-084 point 3). Its own brand's brief speaks for it, and each base's brand's brief says what the values it takes from that base were drawn to answer.
- **How each reads it.** At the hand-over, the designer says, for each variant, how it reads the words of the brand's brief, beside what DEC-083 point 1 has it name for each pair.
- **No recommendation before the person's first answer,** as DEC-083 point 1 has it. After it, or where the person asks for its view, the designer says which variant best meets the piece's brief's goals and relations, as DEC-083 point 1 has it, and also which best answers the brand's brief, and why. Where the person declined every part of the brand's brief, it says that it has no brand's brief to read the variants against.
- **The choice, written once the person chooses.** The designer writes into the brand's brief the person's word that chose among the variants, quoted, and beside it the label of the character of the variant they chose, as the designer named it at the hand-over, marked as the designer's words.
- **No choice where the variants were skipped.** Where the person skipped the variants, the brand's brief records no choice.
- **A later change as a whole.** Where the designer changes the brand as a whole again, the brand's brief in the new version holds the new choice. The earlier choice stays in the earlier version's file, where a designer that changes the brand later reads what the person chose, and in what words.

### 4. How a brand feels stays the person's to judge

- **No review judges against it.** Whether a brand feels as the brand's brief says is a judgement of taste, the person's alone (DEC-070, Rationale, "Why the person makes the ship call"). So no review reads or cites the brand's brief, and nothing a review steers rests on it (DEC-083 point 4). The reviewer, which reads the brand's version folder for its tokens, is told not to read `brand-brief.txt`.
- **At no level.** This record places neither the brand's brief nor its decline at any level of the delegation setting ([COR-072](../../../decisions/core/COR-072-delegation-levels.md) point 13). Each stays the person's at every level, as the choice among variants does.

## Rationale

**Why the designer asks first.** A brand's character is a judgement of taste, which only the person made reliably (DEC-070, Rationale, "Why the person makes the ship call"). A designer that guesses it draws what it guessed, and its variants span only that guess. A few words from the person aim every variant at what they want, before any drawing is spent. They cost one request, and spare the rounds that would steer a brand drawn from a guess toward what the person had in mind from the start. The same holds where the person skips the variants: the one answer is still aimed by their words.

**Why its three parts are asked together.** Core's rule on discussing one decision at a time (RS-OPS-017) is kept. The brand's brief is information the person gives, three parts of one request, and no choice among options, so asking its parts together puts no three decisions to the person at once.

**Why these three parts, and no values.** The audience says what will suit, since a brand for developers and one for children read apart. The feel names the character in the person's own terms, the terms DEC-083 measures a brand's variants in. References are how a person not trained in design shows taste fastest, and a brand they dislike rules a whole direction out. Colours, type and space are the brand's values to give (DEC-001 point 5). Asking the person for them would have the person design the brand, and leave the variants nothing to differ in. A value the person wants is still kept, in their words.

**Why word for word.** A paraphrase is the designer's reading again, the guess this record replaces. The person's own words let a later designer read the person, not an earlier designer. Sample words offered before the person answers would be the designer's too, and a person who picked among them would give back the designer's guess.

**Why a decline is written too, and may stand.** A later designer that finds a part empty cannot tell a part never asked from one the person declined, and would ask again or guess. A part that says it was declined, in the person's words, tells it which. A standing decline lets a person who wants no brand's brief for a kind of work, or a batch, say so once, as a standing skip of the variants does (DEC-083, Rationale), and it reaches each designer as the person's own words.

**Why one file in the brand's version folder.** The brand's brief describes the brand, so it lies with the brand and goes where the brand goes, into a release, a copy or a move. A version is fixed at its release, so the brand's brief stands with the values it was drawn to, and a nested brand finds the brand's brief of each base in the versions it builds on. The library file is rewritten by commands, and keeping people's words apart from what commands write is DEC-002 point 5's. A file beside the versions would be one the library folder's layout refuses (DEC-084 point 6), and it would change under versions already released. A piece's brief speaks for one piece, while a brand dresses many.

**Why plain words, with no schema.** What the brand's brief is worth is the person's words, and no check can judge words of taste. A schema and a check would hold only the file's shape, at the cost of a format, a check and its tests, for a file no command reads. A fixed name is all a reader needs to find it, and the commands that read a version already pass such a file by, as they pass a font's licence.

**Why the choice joins it.** The choice is the person's last word on the brand's character, and the reason its values are what they are. A later designer that changes the brand needs it, and would otherwise find only the values.

**Why no review judges against it.** What the review steers needs no taste to judge (DEC-083, Context, "What the review steers"). Whether a brand reads as calm is taste. A review that steered by it would set its taste above the person's, as the tests behind DEC-070 found a critic's loop did (DEC-070, Context). The designer's recommendation reads the variants against the feel all the same, and that is acceptable though taste is the person's, since it only advises, and comes only after the person's first answer, so the person has read the variants on their own first and the choice stays theirs.

**Why the brand's brief and its decline are at no level.** As with the choice among variants, nothing but the person could check an agent that wrote a brand's brief, or declined one, in the person's place (DEC-083, Rationale, "Why the choice and the skip are at no level").

### Alternatives considered

- **The designer reads the project's character from the project,** as it did. Rejected: the guess this record replaces (Context).
- **At least three variants for a brand,** as the issue asked. Not taken: DEC-083 decides two or three, and its trigger to revisit more stands ("More than three variants").
- **No file, the brand's brief kept in the hand-off.** Rejected: a later designer, in another session, would never see the person's words.
- **The brand's intent in a comment of its library file,** as project-kit's brand keeps it. Rejected: commands rewrite that file, and the comment held the designer's words, not the person's.
- **A file beside the brand's versions, one for the whole brand.** Rejected: the layout refuses a file outside a version, and the brand's brief would change under versions released against another.
- **The brand's intent in the brief of the piece it first dresses.** Rejected: the brand outlives that piece and dresses others.
- **A file in the capability's format, with a schema the check holds.** Rejected, for the reasons of "Why plain words, with no schema".
- **The person gives colours and typefaces.** Rejected, for the reasons of "Why these three parts, and no values".
- **The review judges the variants, or the brand, against the feel.** Rejected, for the reasons of "Why no review judges against it".
- **No brand's brief, the variants alone.** Not taken: variants drawn from a guess span only the guess (Context). Its trigger to revisit: a person says, of most brands they had drawn wherever the capability is installed, that the brand's brief did not change what the variants showed them.

## Implications

- **This record refines [visual-communication:DEC-083-variants-and-rounds]** in two passages of point 1, and overturns nothing. Edits made in this change once this record is accepted (COR-066 point 5), sorted as the decisions README sorts them ("Refining an accepted record"):
  - **DEC-083 point 1, "Each within the same limits", edited in place.** After its first sentence it gains: "A brand's variants each answer the brand's brief (refinement per [visual-communication:DEC-086-brand-brief] point 3)."
  - **DEC-083 point 1, "No recommendation before the person's first answer", edited in place.** After its second sentence it gains: "For a brand's variants, it also says which best answers the brand's brief, or, where the person declined every part of that brief, that it has no brand's brief to read them against (refinement per [visual-communication:DEC-086-brand-brief] point 3)."
- **Read against this record, and left as they stand:**
  - DEC-029, since *brief* alone still means a piece's brief, `brief.yaml`, and a reason for a library's own choice still lives with the library;
  - DEC-030, since the designer's method and what it writes of a piece's brief stay as they are;
  - DEC-001, DEC-002, DEC-003 and [visual-communication:DEC-004-brands-and-notations], since a brand's values, its formats and its modes stay as they are, and the brand's brief is one more file of a version that nothing reads, as a font's licence is, released with the version and covered by its hash. DEC-002 point 5 among them, since this record, not it, decides that no command changes what the brand's brief says;
  - DEC-014, point 1 among them, since its full read reads every file of a version, and reads only the formats the capability reads, so it passes the brand's brief as it passes a font's licence;
  - DEC-070 and DEC-083 beyond the edits above, since the count of variants, the rounds, the ship call and what the review steers stay as they are;
  - DEC-084, since the library folder's layout stays as it is;
  - [visual-communication:DEC-079-designer-releases-own-library], since the release of the project's own library runs as it does, the brand's brief released with its version;
  - COR-072, since this record places nothing at a level.
- **The work resting on it,** in this change once this record is accepted, or in a change built on it that lands no earlier:
  - **the designer's definition,** for asking for the brand's brief, taking a standing decline, saving the person's words and their choice in it, reading the brand's brief of each of its bases, and drawing, naming and recommending the variants against it;
  - **the reviewer's definition,** one line telling it not to read `brand-brief.txt` in the brand's version folder it reads for the brand's tokens (point 4);
  - **tests that pin how the commands that read a version already treat `brand-brief.txt`** (point 2): an edited brand's brief in a released version fails as `library-changed`, and the full read raises nothing on it;
  - **the skill that guides building a piece,** where it starts a brand of the project's own;
  - **the capability's page on files,** under brands, for the brand's brief's file, its parts and who writes it;
  - **the capability's README,** where it says how a brand's variants are drawn;
  - **the capability's analysis,** its use cases on making a brand (UC-105) and on building a brand on a brand (UC-106), for asking for the brand's brief and drawing the variants against it.
- **A brand that has no brand's brief.** A brand built before this record reads as before. The designer asks for the brand's brief the next time it changes that brand as a whole.
- **Its changeset.** The record alone moves no surface. The designer's definition and the reviewer's change what each does wherever the capability is installed, so the change that makes them declares that in a changeset. No schema changes, no command changes how it reads a version, and a brand that has no brand's brief reads as before, so it owes no migration (COR-010).
- **Left open:** whether a brand the capability ships carries a brand's brief. Nothing requires one.
