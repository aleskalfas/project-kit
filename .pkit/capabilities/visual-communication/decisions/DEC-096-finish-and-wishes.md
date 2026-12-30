---
id: DEC-096
title: A brand's brief holds its finish, the person's wishes and its way of drawing, and a piece's brief its own wishes
status: proposed
date: 2026-12-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a person chooses once how rich a brand looks: *flat*, *quiet* or *full*, and quiet where they choose nothing. Whatever else they want of the look, they say in their own words, for the whole brand or for one piece, and the designer writes it down, so it still holds next time. Say a board game's brand is quiet, and its person wants "no shiny plastic". The rulebook follows both. For the box they say "make the box glow", and the box glows, while the rulebook stays as it was. The designer also notes how it draws for this brand, such as "light falls from the upper left", so a scoreboard drawn next month by another session looks like part of the same game.

## Context

A new session that draws in a brand knows its colours, type and space, and little else. What the person said of the look is lost with the session that heard it, and nothing says how the brand draws. The maintainer asked for a base level that a person can still depart from in their own words, and for one style across different kinds of piece ([project-kit#4341](https://github.com/aleskalfas/project-kit/issues/4341)).

A brand's brief already keeps the person's words ([visual-communication:DEC-086-brand-brief] point 2), and a piece's brief says what one piece must show ([visual-communication:DEC-029-piece-brief] point 2). *The person*, *a word of the person*, *a round* and *a hand-over* are as [visual-communication:DEC-083-variants-and-rounds] defines them (Context).

## Decision

**A brand's brief may also hold the brand's finish, the person's wishes about the look, and the designer's account of how the brand draws. A piece's brief may hold wishes for that piece, which win. The designer reads them all before it draws.**

### 1. A brand has a finish: flat, quiet or full

A brand's *finish* is how much light, depth and material its pieces show:

| `finish` | What the designer draws |
|---|---|
| `flat` | Even areas of colour, lines and type. No gradient, no shadow, nothing see-through. |
| `quiet` | Refined graphic design: gentle gradients, see-through layers, fine lines, a soft shadow where one thing lies over another. Nothing imitates a material. |
| `full` | Imitated materials, such as glass, paper or metal, or pictures prepared for their look. |

- **The person chooses it,** and no agent in their place, at any level of the delegation setting. The designer asks for it with the brand's brief, saying what each word means and that quiet is the default.
- **Quiet where none is chosen,** the key left out. A brand with no brand's brief is quiet too.
- **A guide to the designer, and nothing else.** It is no token and no mode, and no code draws from it, since the three differ in the form of a page, not only in its values.
- **Changing it** on a brand already drawn changes that brand as a whole, so it takes variants (DEC-083 point 1).
- **A piece has no finish of its own.** Wanting one piece richer or plainer is a wish.

### 2. Wishes are the person's words about the look, kept in the brand's brief or the piece's

- **What a wish is.** What the person says of the look that the next drawing should keep too, such as "less shine". A one-off mend, such as "move this label left", is none.
- **Where it lies.** Under `wishes`, in the brand's brief, or in the piece's brief, for the whole piece or one page. A wish belongs to the piece it was said of, unless the person says it of the brand or of all its pieces.
- **How it is written.** `words` holds what the person said, word for word. An optional `said-of` holds, in the designer's words, what they were looking at, since "less shine" alone tells a later reader little.
- **Who writes it, and when.** The designer, as the person says it: with either brief, or in a round before it draws the mend. It offers no sample wishes. At the hand-over it lists each wish it wrote and where, so the person can correct or move it.
- **Changed or withdrawn** on the person's word alone. A wish that contradicts an earlier one in the same place replaces it.
- **A value stays words,** such as "this blue" (DEC-086 point 2). In a piece, the designer takes the brand's nearest role and says so, since only a brand holds a value ([visual-communication:DEC-001-visual-communication-discipline] point 5).

### 3. The nearest wish wins, and none overrides what a piece must keep

- **The order.** A page's wish, then the piece's, the brand's, the brand's finish, and its way of drawing (point 4). Each gives way only on what one before it names.
- **A brand built on another.** What its own brand's brief leaves open, the nearest base that answers it gives.
- **What no wish overrides.** What the piece says, a check, and a rule that binds. The designer draws the nearest that keeps them, and tells the person why.
- **What the review would report.** A wish that would bring that in is treated as a mend the person names: the designer says so first, and draws it on their word (DEC-083 point 4).
- **What the engine cannot draw.** The designer draws the part plain, never faked, and names the lack to the person. The wish stays written, so a later drawing can meet it.

### 4. The brand's brief also says how the brand draws, in the designer's words

- **What it is.** Under `way-of-drawing`, a short list of sentences that hold for every piece: where the light comes from, how lines and gradients run, what the brand never does. It holds no value.
- **The designer's own.** The key marks these words as the designer's, as `label` does in the choice (DEC-086 point 3). The designer changes them alone, never against a wish or the finish.
- **Read before each new drawing** in the brand, on every piece, with the finish and the wishes. Before each hand-over the designer holds its pages to them, and names each departure and why.
- **How it grows.** The designer writes it once the person has chosen the brand's variant. It adds a sentence when a new drawing settles something other pieces will meet.
- **No review reads or cites it,** nor the finish. The reviewer leaves the brand's brief unread (DEC-086 point 4), and rests no finding on the wishes it meets in a piece's brief.

### 5. A new part others could use goes to the project's library when it is drawn

- **Look first.** Before it draws a new part, the designer looks for one in the libraries the project holds.
- **The test.** A part that would serve another page, with other content and the same form, goes to the project's library at once. Any other part stays in its piece.
- **Fit for others.** It takes its look from the brand's roles, and carries no words or wish of the piece.

### 6. A released brand takes them in its next version, one version for many remarks

- **One open version.** A released version never changes. At the first wish or new sentence, the designer starts the brand's next version, and each later one joins it until it is released.
- **Released as any version is,** at the ship call on a piece that locks it, or when the person asks ([visual-communication:DEC-079-designer-releases-own-library] point 2).
- **The newest words are read.** The designer reads the finish, the wishes and the way of drawing from the brand's newest version in the location, released or not, within the major the piece locks. Reading them moves no lock.
- **A brand with no brand's brief.** The designer asks for its three parts first, which the person may decline (DEC-086 point 1). Meanwhile a wish waits in the piece's brief.
- **A brand the project may not write,** such as a shipped one, takes none. Its wishes stay with each piece, or the project starts a brand of its own on it.

## Rationale

**Why quiet by default.** The maintainer asked for a professional finish that nobody has to ask for. Flat leaves it out, and full suits fewest.

**Why written guidance on drawing.** Tokens give a gradient its colours, and do not say that it runs away from the light.

**Why no review holds a drawing to it.** The designer may change these sentences, and a wish may set them aside, so a finding on them would mostly be taste.

**Why a part goes to the library when it is drawn.** Left in its piece, it is drawn again by a later session, differently.

### Alternatives considered

- **The way of drawing in a file of its own.** Rejected: a few sentences would need their own schema, readers and checks.
- **Notes from the reviewer where a drawing departs from the way of drawing.** Not taken. To revisit where the person finds that pieces of one brand do not belong together.

## Implications

- **Edits to accepted records,** made once this record is accepted, and accepted with it, each with a pointer to this record:
  - **DEC-086 point 1,** "As a request of its own": the request also asks for the finish.
  - **DEC-086 point 2:** a brand's brief may also hold `finish` and `wishes`, the person's, and `way-of-drawing`, which the designer writes and changes alone.
  - **DEC-086 point 5:** the schema takes these three keys, each optional.
  - **DEC-029's opening line and point 2:** a brief may also hold the person's wishes about the look, in any of its parts. **Point 4:** they come from the person, and the designer writes them.
  - **DEC-030 point 2,** "What it builds", and **point 4,** "Extend a library": a form other pieces *could use* goes to the project's own library when it is drawn, where they say one other pieces need.
  - **DEC-083 point 4,** "The person's word over the review's": a wish counts as a mend the person names.
- **Read against this record, and left as they stand:** [visual-communication:DEC-070-ship-call-and-one-round], since what each round mends stays as it is; [visual-communication:DEC-090-new-piece-to-designer], since whoever hands a piece over already quotes the person's words; [visual-communication:DEC-003-change-over-time] point 1, since an optional key is an addition.
- **The work resting on it,** under [project-kit#4341](https://github.com/aleskalfas/project-kit/issues/4341): the two schemas with their tests, the designer's and the reviewer's definitions, `files.md`, and a changeset declaring a minor. A file without these keys reads as before, so no migration is owed.
