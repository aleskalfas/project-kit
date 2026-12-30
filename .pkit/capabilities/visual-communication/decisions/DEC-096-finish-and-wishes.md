---
id: DEC-096
title: A brand's house style, a file beside its versions, holds its finish, the person's wishes and how it draws
status: proposed
date: 2026-12-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a person chooses once how rich a brand looks: *flat*, *quiet* or *full*. Whatever else they want of the look, they say in their own words, for the whole brand or for one piece, and it is written down, so it still holds next time. Say a board game's brand is quiet, and its person wants "no shiny plastic". The rulebook follows both. For the box they say "make the box glow", and the box glows, while the rulebook stays as it was. The designer also notes how it draws for this brand, such as "light falls from the upper left", so a scoreboard drawn next month by another session looks like part of the same game. All but the box's own wish lies in one small file beside the brand.

## Context

A new session that draws in a brand knows its colours, type and space, and little else. What the person said of the look is lost with the session that heard it, and nothing says how the brand draws. The maintainer asked for a base level a person can depart from in their own words, and for one style across kinds of piece ([project-kit#4341](https://github.com/aleskalfas/project-kit/issues/4341)).

*The person* and *a hand-over* are as in [visual-communication:DEC-083-variants-and-rounds].

## Decision

**A brand may keep a *house style*: one file beside its versions, with its finish, the person's wishes about its look, and how it draws. A piece's brief may hold wishes for that piece, which win. Whoever draws reads both first.**

### 1. The house style is one file beside the brand's versions

- **Where it lies.** `house-style.yaml`, in the brand's folder of the library folder, beside its version folders. It names its schema ([visual-communication:DEC-002-files-and-validation] point 3), and holds `finish`, `wishes` and `way-of-drawing`, each optional, and no value.
- **Never locked or released.** No version holds it, no lock names it, and nothing that draws or checks reads what it says. So a remark costs no new version.
- **For any brand the project draws in,** the shipped neutral brand among them. The file is the project's own.
- **Brands above it.** A brand also follows the house style of each brand above it in the folders ([visual-communication:DEC-084-libraries-by-owner-and-kind] point 3), the nearer winning. It takes nothing from the shipped brand's.
- **What is lost.** A brand fetched into another project does not bring its house style. A piece redrawn later follows today's wishes, not those of its time.

### 2. A brand has a finish: flat, quiet or full

A brand's *finish* is how much light, depth and material its pieces show:

| `finish` | What it aims at |
|---|---|
| `flat` | Even areas of colour, lines and type, with no light or depth. |
| `quiet` | A finished look nobody has to ask for: gentle light and depth that help a page read. Nothing imitates a material. |
| `full` | Imitated materials, such as glass, paper or metal, or pictures prepared for their look. |

- **A new brand.** The designer asks the person before it draws the variants, as a question of its own after the brand's brief ([visual-communication:DEC-086-brand-brief] point 1). Where they choose none, the brand takes the finish of the nearest brand above it, and otherwise `quiet`.
- **A brand already drawn, with no finish given,** by itself or above it, is not quiet by default. The designer writes down the finish it shows, tells the person, and goes on.
- **Quiet as far as the engine draws.** Gradients ([project-kit#4340](https://github.com/aleskalfas/project-kit/issues/4340)), free shapes ([project-kit#4343](https://github.com/aleskalfas/project-kit/issues/4343)) and soft shadows ([project-kit#4344](https://github.com/aleskalfas/project-kit/issues/4344)) bring it closer. Until then no hand-over reports their lack as a shortfall of the finish.
- **Changed on the person's word alone.** On a brand already drawn, the designer first redraws one page at the new finish and shows it. That is no change of the brand as a whole, so it takes no variants (DEC-083 point 1).
- **A guide to whoever draws,** no token and no mode. A piece has none of its own: wanting one richer or plainer is a wish.

### 3. Wishes are the person's words about the look

- **What a wish is.** What the person says of the look that the next drawing should keep too, such as "less shine". "Move this label left" is a mend, and no wish.
- **Where it lies.** Under `wishes`: in the piece's brief, in its part for the whole piece, where it was said of a piece, and in the house style where it was said of the brand or of all its pieces. A piece's wish may name a page in its words.
- **How it is written.** `words` holds what the person said, word for word. An optional `said-of` holds, in the writer's words, what they were looking at. A value stays words, such as "this blue": the drawing takes the brand's nearest role.
- **Written as the person says it,** and changed or withdrawn on their word alone.
- **A new wish against an older one.** In the same place, the new one replaces it. Before writing a wish for the brand, the agent reads the wishes of the brand's pieces, shows the person each one that clashes, and asks which holds there.

### 4. Whoever draws reads them first, and the nearest wins

- **The designer,** before each drawing in the brand.
- **Any other agent,** before a mend or a new page that reuses a layout ([visual-communication:DEC-090-new-piece-to-designer] point 1). It writes down each wish it was told, names it when it reports, and changes nothing else of the house style.
- **The order.** The piece's wishes, the brand's wishes, a sketch the person chose for the piece, the finish, and the way of drawing. Each gives way only on what one before it names.
- **What no wish overrides.** What the piece says, a check, and a rule that binds. The nearest that keeps them is drawn, and the person told why. A wish for something the review steers is handled as such a mend is (DEC-083 point 4).
- **What the engine cannot draw** is drawn plain, never faked, and named to the person. The wish stays written.
- **Listed at each hand-over,** a line each: the wishes followed, and those set aside, so the person can withdraw one.

### 5. The way of drawing says how the brand draws, in the designer's words

- **What it is.** Under `way-of-drawing`, a few sentences that hold for every piece: where the light comes from, how lines and gradients run, what the brand never does.
- **When it starts.** With the first piece drawn in the brand, whether or not it had variants. For a brand already drawn, from what its pieces show.
- **Kept short.** It fits on half a page. The designer rewrites it as drawings settle more, rather than only adding to it.
- **The designer's own,** to change alone, never against a wish or the finish. It tells the person what it changed.

### 6. The designer sets new pages beside a piece the person shipped

- **The look.** Once new pages are drawn, before any review reads them, the designer looks at them beside a piece of the same brand the person has shipped, where there is one.
- **What it does.** It names each difference in how things are drawn that neither the content nor a wish explains. It mends its own, or tells the person at the hand-over.
- **The reviewer stays as it is,** and reads no house style. Reconsider that once the person finds that pieces handed over so do not belong together.

### 7. A part goes to the project's library once others use it, or clearly could

- **Look first.** Before it draws a new part, the designer looks for one in the libraries the project holds, and in the local components of its other pieces.
- **When it goes.** When a second piece uses it, or at the person's ship call on its piece where others clearly could, with other content in the same form. Never while a variant is open.
- **Fit for others.** It takes its look from the brand's roles, and carries no words of the piece.
- **The first piece keeps its own part,** so its ship call stands, and takes the library's when it is next drawn, if it still may change.

## Rationale

**Why beside the versions, and not in the brand's brief.** None of the three is a value, and nothing draws from them. Inside a released version, one remark would cost a new version, with its fonts judged again ([visual-communication:DEC-088-designer-stages-fonts]).

**Why the designer looks beside a shipped piece.** Its word that it kept to the brand is weak. Two pages side by side show differences the person can check.

### Alternatives considered

- **A folder of house styles beside the library folder.** Rejected: whoever opens the brand's folder would not see it.
- **A part goes to the library as soon as it is drawn.** Rejected: most parts serve one piece.

## Implications

- **Edits to accepted records,** made once this record is accepted, and accepted with it, each with a pointer to this record:
  - **DEC-084 points 1, 2 and 6:** a brand's folder may also hold its house style, under `standard` too, and the check does not refuse it there.
  - **[visual-communication:DEC-029-piece-brief], the Decision's opening line, and points 2 and 4:** a brief may also hold the person's wishes, which change on their word alone.
  - **[visual-communication:DEC-030-design-agents] point 4,** "Extend a library": also a form others clearly could use, at the ship call.
- **The work resting on it,** under [project-kit#4341](https://github.com/aleskalfas/project-kit/issues/4341): the new schema and the brief's, with tests; the check, which refuses any file beside a brand's versions; the designer's definition; the skill `visual-author`; `files.md` and `checks.md`; and a changeset declaring a minor. A project without the file reads as before, so no migration is owed.
