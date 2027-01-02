---
id: DEC-096
title: A brand's finish, the person's wishes about its look and its way of drawing are written down, and whoever draws reads them first
status: accepted
date: 2026-12-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a person chooses once how rich a brand looks: *flat*, *quiet* or *full*. What else they want, for the brand or for one piece, is written down in their own words, so it holds next time. Say a board game's brand is quiet, with "no shiny plastic". For the box, the person adds "make it dark, like night": the box turns dark, and the rulebook stays as it was. One small file holds it all, with the designer's notes on how the brand draws, such as "corners are round", so a scoreboard another session draws looks like part of the same game.

## Context

What a person says of a brand's look is lost with the session that heard it. The maintainer asked for a base level a person can depart from in their own words, and for one style across kinds of piece ([project-kit#4341](https://github.com/aleskalfas/project-kit/issues/4341)).

*The person* and *a hand-over* are as in [visual-communication:DEC-083-variants-and-rounds] (Context).

## Decision

**A brand may keep a *house style*: one file with its finish, the person's wishes about its look and each piece's, and how it draws. Whoever draws reads it first, and wishes come before the rest.**

### 1. The house style is one file beside the brand's versions

- **Where it lies.** `house-style.yaml`, beside the brand's version folders, written only once there is one, since a brand cannot be started in a folder that holds a file. It names its schema ([visual-communication:DEC-002-files-and-validation] point 3), and holds `finish`, `wishes` and `way-of-drawing`, each optional, and no value.
- **Never locked or released,** so a remark costs no new version, and no command draws from it. A piece redrawn later follows today's wishes, and a brand fetched into another project comes without them.
- **The project's own file,** for any brand it draws in, the shipped neutral brand among them. A brand also follows the house style of each brand above it in the folders ([visual-communication:DEC-084-libraries-by-owner-and-kind] point 3), but not the shipped brand's.
- **No review reads it.** It lies outside the version folder the reviewer reads. A brief's reason quotes a wish only where the wish stands over a finding (DEC-083 point 4).

### 2. A brand has a finish: flat, quiet or full

A brand's *finish* is how much light, depth and material its pieces show:

| `finish` | What it aims at |
|---|---|
| `flat` | Even areas of colour, lines and type, with no light or depth. |
| `quiet` | Gentle light and depth that help a page read, as far as the engine draws them. Nothing imitates a material. |
| `full` | Imitated materials, such as glass, paper or metal, or pictures prepared for their look. |

- **A drawing follows it too,** in how much light and depth it shows, unless a wish gives it a style (refinement per [visual-communication:DEC-097-svg-drawings] point 7).
- **A new brand.** The designer asks the person after the brand's brief ([visual-communication:DEC-086-brand-brief] point 1), before it draws the variants (DEC-083 point 1). Where they choose none, the brand takes the finish of the nearest brand above it, and otherwise `quiet`.
- **A brand already drawn,** with no finish in its house style or above it, gets the finish it shows. The designer writes it down, tells the person, and goes on.
- **Changed on the person's word alone.** The designer first shows one page redrawn at the new finish. No variants are drawn, since the brand does not change as a whole.
- **A piece has no finish of its own.** Wanting it richer or plainer is a wish.

### 3. Wishes are the person's words about the look

- **What a wish is.** What the person says of the look that the next drawing should keep, such as "less shine". "Move this label left" is a mend.
- **How it is written.** `words` holds what the person said, word for word, and an optional `said-of` what they were looking at, in the writer's words. A value stays words, such as "this blue": the drawing takes the brand's nearest role.
- **Of one piece, or of the brand.** A wish of one piece names it under `piece`, in the house style of the brand it draws in. Any other holds for all the brand's pieces.
- **Changed or withdrawn on the person's word alone.** A new wish replaces an older one it clashes with. Where a wish of the brand clashes with a piece's, the agent asks whether the piece's still holds.
- **A piece renamed, copied or given another brand.** Whoever does it carries its wishes along: under the new name, repeated for the copy, or into the new brand's house style. The check asks for attention on a wish whose piece the location does not hold.

### 4. Whoever draws reads it first, and the person's wishes come first

- **Who, and when.** The designer, before each drawing in the brand. Any other agent, before a mend or a new page that reuses a layout ([visual-communication:DEC-090-new-piece-to-designer] point 1). That agent writes down each wish it was told, names it in its report, and changes nothing else in the file.
- **The order,** each giving way only on what one before it names:
  1. the piece's wishes;
  2. the brands' wishes, the nearer brand's first;
  3. a sketch the person chose;
  4. the finish, from the nearest brand that gives one;
  5. the way of drawing, the nearer brand's first.
- **A sketch is drawn without the wishes** (DEC-083 point 2), so the designer names each clash when it hands the sketches over.
- **What no wish overrides:** what the piece says, a check, and a rule that binds. The nearest that keeps them is drawn, and the person told why. A wish against what the review steers is handled as DEC-083 point 4 handles a mend.
- **A finish neither the engine, a drawing nor a 3D scene can draw** (refinement per [visual-communication:DEC-099-made-scenes] point 1) (refinement per [visual-communication:DEC-097-svg-drawings] point 7), where a wish or `full` asks for it, is drawn plain, never faked. The person gets the need as a question, the rest of the piece goes on, and the wish stays written.
- **Listed at each hand-over:** the wishes followed, and those set aside.
- **Look before drawing.** The designer looks for each new part first in the project's libraries and its other pieces' local components.

### 5. The way of drawing says how the brand draws, in the designer's words

- **What it is.** Half a page at most that holds for every piece: where the light comes from, how lines run, what the brand never does.
- **When it starts.** With the first piece drawn in the brand, or, for a brand already drawn, from what its pieces show.
- **The designer's own,** to rewrite alone as drawings settle more, never against a wish or the finish, telling the person what changed.

### 6. The designer sets new pages beside a shipped piece

Before any review reads new pages, the designer looks at them beside a piece of the brand that has had the person's ship call ([visual-communication:DEC-070-ship-call-and-one-round] point 1), if any. It mends each difference in drawing that neither the content nor a wish explains, or names it at the hand-over. It sets a new drawing beside those the person has accepted in the brand (refinement per [visual-communication:DEC-097-svg-drawings] point 7).

## Rationale

**Why beside the versions.** Inside one, each remark after its release would cost a new version, with its fonts judged again ([visual-communication:DEC-088-designer-stages-fonts]).

### Alternatives considered

- **A piece's wishes in its own brief.** Rejected: the review judges a piece by its brief, and would judge it by taste.

## Implications

- **Edits to accepted records,** made and accepted with this one:
  - **[visual-communication:DEC-003-change-over-time] points 1 and 2:** the house style is an addition, and a file people write.
  - **[visual-communication:DEC-030-design-agents] point 4,** "Stop": a finish neither the engine, a drawing nor a 3D scene can draw (refinement per [visual-communication:DEC-099-made-scenes] point 1) stops nothing else. **Point 5,** "What people write": the designer writes the house style, under `standard` too.
  - **[visual-communication:DEC-071-sketch-and-rebuild] point 4,** "What it keeps": the rebuild also departs from the sketch where a wish names it.
  - **DEC-083 point 3,** "What goes to the person at each hand-over": also what points 4 to 6 name.
  - **DEC-084 points 1, 2 and 6:** a brand's folder may also hold its house style, under `standard` too, and the check allows it there.
  - **DEC-086,** Rationale, "Why one file in the brand's version folder", and the alternative "A file beside the brand's versions": the layout is no reason against it. The other reason stands.
- **Read against this record, and left as they stand:** DEC-002, DEC-070, DEC-090, and [visual-communication:DEC-029-piece-brief] with DEC-030 point 6, since no wish lies in a brief. DEC-030 points 2 and 4 already send a form others need to the library.
- **The work resting on it,** under [project-kit#4341](https://github.com/aleskalfas/project-kit/issues/4341): the schema; the check, which allows the file only in a brand's folder and fails one that names no schema; tests; the designer's definition; the README on the designer, `files.md` and `checks.md`; the skill `visual-author`; and a changeset declaring a minor. It owes no migration, since a project without the file reads as before.
- **Quiet gains from** gradients ([project-kit#4340](https://github.com/aleskalfas/project-kit/issues/4340)), a box's soft shadow ([project-kit#4344](https://github.com/aleskalfas/project-kit/issues/4344)) and drawings (refinement per [visual-communication:DEC-097-svg-drawings] point 7).
