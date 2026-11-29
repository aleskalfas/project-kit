---
id: DEC-082
title: On a projector, a slide's margin and the space around its picture step down
status: proposed
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** under a brand that sets its type half again larger on a projector, as the neutral brand does, a slide stays as wide as on a desktop, so its picture is left too little height. The foundations' deck therefore draws a slide on a projector with a margin of one large space, rather than two. It also uses the next step down for the space between the slide's head, its picture, its limit and its foot. Under the neutral brand, that gives the picture 96 px more height, 112 px where the slide has a limit, and 64 px more width, and no text gets smaller. Every other size is drawn as before. The deck sets these spaces by the size, in the brand's steps of space. A brand sets what those steps measure, and draws a slide of its own where it needs other proportions. A deck's content sets neither. The picture still takes only the height that is left, so the check still reports a picture that asks for more.

## Context

The foundations' deck is the top component a presentation is drawn in. Its slide layout draws a page in four *groups*, from the top down:

- **the head:** the title, with the lead under it, a small space (`space.2`) apart;
- **the picture:** what the slide's `visual` slot places;
- **the limit:** where what the slide says stops holding;
- **the foot:** the footer, with the documents the slide's claim rests on under it, a small space apart.

The deck's own drawing writes the spaces around the groups ([visual-communication:DEC-009-layout-defaults] point 1). The *margin*, between the page's edge and every group, is two large spaces (`space.4`) on each side. The *space between groups* is one large space. It stands between the head and the picture, between the picture and the limit or the foot, and between the limit and the foot, wherever each is drawn. The picture takes the height left between the head and what stands below it. So a picture that asks for more gets less, and the check reports it ([visual-communication:DEC-005-engine-and-plugins] point 14). The deck draws its cover with the same margin, and with a short rule under the cover's title, as long as the margin.

A brand that gives the size axis's mode `projector` gives its own values for that size, a slide's width among them where it changes it ([visual-communication:DEC-021-size-and-shape] points 1 and 2). The neutral brand gives no other width on a projector, so a slide stays 1280 px wide and 720 px tall. Its type grows by half, for a room: a body of 24 px, a lead of 30 and a page's title of 48. The spaces keep the desktop's values, since the deck's drawing writes them for every size alike.

**What a slide gives its picture today.** These figures come from the engine, with the neutral brand on a projector. They are the scenes of every slide of two decks of the repository where the capability is authored, in English and Czech, and of one of those slides given a footer of two lines. A line takes 56 px in the title, 38 in the lead and 32 in the body. With a title of one line, the picture gets:

| The rest of the page | The picture's height |
|---|---|
| a lead of one line and a footer of one line | 394 px |
| a lead of two lines and a footer of one line | 356 px |
| a lead of two lines and a footer of two lines | 324 px |
| a lead of two lines, a limit of one line and a footer of one line | 292 px |
| as above, with a limit of two lines | 260 px |

Two decks met this limit ([project-kit#3212](https://github.com/aleskalfas/project-kit/issues/3212)). In one, the deck cut its texts to one line and moved a limit into a card to fit. In the other, a page whose accepted words give it a lead of two lines and a footer of two lines asks about 424 px for its picture and gets 324. No layout local to the piece mends that page.

The question is how a slide gives its picture more room on a projector, and who may set it: the foundations, a brand, or a deck's content. These records already decide who owns what:

- **The top's own drawing** draws a layout wherever the brand draws none (DEC-009 point 1).
- **A brand** gives every role its value ([visual-communication:DEC-004-brands-and-notations] point 1). It may also draw a layout of its own, which then wins (DEC-009 point 2).
- **A component token** lets a brand restyle one component apart. Its default aliases a role, never a value (DEC-004 point 7; [visual-communication:DEC-035-component-tokens] point 4).
- **Content** fills a layout's slots and never sets the layout's look. A page that names its own component is drawn by it under every brand (DEC-009 points 2 and 5).

## Decision

**On a projector, the foundations' deck draws a slide with a margin of one large space and with the second-largest step between its groups. At every other size it draws as before. The deck sets both spaces by the size, in the brand's steps of space. A brand sets what those steps measure, and draws a slide of its own where it needs other proportions. A deck's content sets neither. The picture still takes the height that is left, so the check reports a picture that asks for more.**

### 1. On a projector, the margin is one large space

- **On every side of a slide:** `space.4`, rather than two of it.
- **The cover takes the same margin,** so a deck's pages keep one set of edges on a projector, as on every other size.
- **The short rule under the cover's title keeps its length,** two large spaces at every size. It marks the title and holds none of the room the margin keeps, so it does not shrink beside the projector's larger title.

### 2. On a projector, the space between a slide's groups is the second-largest step

- **`space.3`, rather than `space.4`,** wherever the deck sets one large space between groups at the other sizes: between the head and the picture, between the picture and the limit or the foot, and between the limit and the foot.
- **The spaces inside a group stay the small step,** `space.2`, between the title and the lead and between the footer and the documents.
- **So the spaces keep their order at every size.** In a brand whose steps rise, as the neutral brand's double, the margin is larger than the space between groups, and that space is larger than the space inside a group. On a projector that is 32, 16 and 8 px under the neutral brand. What belongs together still stands closer than what is separate, and the page's edge stays the widest space on it.

### 3. Every other size draws as before

- **A switch by the size** sets each of the two spaces, naming the axis's default ([visual-communication:DEC-021-size-and-shape] point 3).
- **Every mode but `projector` takes the default's branch,** today's two large spaces and one large space. So does a piece that names no size.
- **A brand that gives no projector meets no change,** since no piece drawn in it names one (DEC-021 point 2).

### 4. The deck sets the spaces, a brand sets what they measure, and content sets neither

- **The foundations' deck** sets the two spaces, by the size, in its own drawing of its layouts (DEC-009 point 1). Each is one of the brand's steps of space, never a value.
- **A brand** sets what each step measures, at each size it gives (DEC-004 point 1). It sets a slide's width on a projector too (DEC-021 point 1). Where it needs other proportions on a slide than its steps give, it draws the slide in a form of its own, which keeps the sizes the top sets and wins over the deck's drawing (DEC-009 point 2). The deck declares no component token for either space.
- **A deck's content** sets neither. A page that needs another form names a component of its own to draw it, which draws it under every brand (DEC-009 point 2). That page then leaves the deck's edges to that component.

### 5. The check still reports a picture that asks for more than the slide gives

- **The picture takes the height that is left** between the head and the limit or the foot, one space between groups from each, as before. So a picture that asks for more than a slide gives is still reported where it lies (DEC-005 point 14).
- **A head and a foot that leave the picture no height** are reported as before ([visual-communication:DEC-073-zero-sizes-reported] point 1).
- **No text changes its size,** so each text's size is measured against its medium as before ([visual-communication:DEC-055-smallest-text-size] point 4).

## Rationale

**What each way gives.** These figures come from the engine, with the neutral brand on a projector. They are the slides of the same two decks, in both languages, drawn with each candidate written into the deck or the brand. The last row is read from the frames above, since no layout without a lead was drawn:

| The way | The picture's height | The picture's width |
|---|---|---|
| the margin at one large space alone | +64 px | +64 px |
| the space between groups at `space.3` alone | +32 px, or +48 with a limit | none |
| both (points 1 and 2) | +96 px, or +112 with a limit | +64 px |
| a slide 1440 px wide on a projector, as a brand may give it | +90 px, on a page 810 px tall | +160 px |
| a slide drawn without its lead | +46 px, or +84 for a lead of two lines | none |

**Why both spaces together.** A slide with a lead of two lines and a footer of two lines goes from 324 to 420 px, and a slide with a limit from 292 to 404. At the same lines, both together come within 4 px of the page that asks about 424, and neither alone comes near it. The wider measure also folds lines. That page's lead of two lines fits on one at 64 px more width, so with a footer of two lines its picture gets 458 px, where the margin alone would give it 426. A page whose words still ask for more is reported (point 5), and its words or its picture give way. On every slide of the two decks, in both languages, no picture asks for more at the wider measure: each asks what it asked, or less. So every page that fits today still fits. The deck gives each picture at least 96 px more height, and asks nothing of any picture's shape.

**Why the spaces can step down on a projector.** A projected slide fills the screen, and a dark room and the screen's edge set it apart from what lies around it. A slide on a screen at hand often stands among other windows. So on a projector the margin needs only to keep the text clear of the image's edge, and one large space does that. It still sets a slide's content apart as one block, as the largest space on the page. The space between groups keeps twice the space inside a group. So the head, the picture, the limit and the foot still read as four groups (RS-GRAPHIC-002). The cost: a display set to crop the edges of its image cuts closer to the text. A brand meant for such displays draws the slide itself (point 4).

**Why spend space, not type.** On a page of fixed size, the picture's room comes from the empty space or from the text. The brand sized its projector type to be read from the back of a room, and empty space carries none of the page's content. A wider slide gives the picture room by making every text a smaller share of the image's height. That share is what a measure of legibility in a room reads (DEC-055 point 8). At 1440 px, every text takes 11 % less of the image's height, undoing part of the type the brand set for the room. No check measures a room's smallest size yet (DEC-055 point 8), so nothing would report the loss.

**Why the deck sets them, by the size.** The need follows the size, not the deck: every brand that sets larger type on a projector and keeps a desktop's width there meets it. A switch by the size is how a component follows the size (DEC-021 point 3). It reaches every brand that draws the deck by its own drawing, with no file of the brand's to change. Written in steps, the spaces still follow each brand's scale.

**Why no token.** A component token's default aliases a role, never a value (DEC-004 point 7, DEC-035 point 4). Today's margin is two large spaces, which no role holds. So a margin token would either draw every deck under every brand at a new margin, at every size, or hold half the margin under a name that says otherwise. A token for the space between groups could default to `space.4`, but that space alone gives too little. A brand that needs proportions of its own already has a place for them: its own drawing of the slide (DEC-009 point 2).

**Why no shorter head.** The lead states the page's point ([visual-communication:DEC-029-piece-brief] point 2), so a layout without it loses that point to gain its height. A layout that sets the lead beside the title or the picture narrows the picture, and the pictures that run out of height on these decks are wide. Every brand that draws the slide would meet a new layout too, and draw it or leave it to the deck (DEC-009 point 6).

### Alternatives considered

- **The margin at one large space, and the space between groups as it is.** Not taken: it gives 64 px, and the page that asks about 424 would get 388 at the same lines.
- **The space between groups at `space.3`, and the margin as it is.** Not taken: it gives 32 px, or 48 with a limit.
- **A margin of `space.3`.** Rejected: the margin would equal the space between groups, so the page's edge would no longer stand apart from the gaps inside it.
- **A smaller margin at the top and the foot only, and the margin across kept.** Not taken: it gives the same height, and loses the lines that the wider measure folds. It needs two spaces where one serves.
- **Component tokens for the margin and the space between groups, which a brand sets.** Rejected, for the reasons under "Why no token". Revisit if a brand needs proportions on a slide other than its steps give, short of drawing the slide itself.
- **A brand's own drawing of the slide as the only way.** Rejected as the way for every brand: each brand that gives a projector would copy the whole slide's drawing to change two spaces. A fix to the deck's drawing would then no longer reach it (DEC-009 point 2). It stays the way for a brand whose proportions differ (point 4).
- **An option of the deck that content chooses, such as a tighter set of spaces for a deck or a page.** Rejected: it puts a choice of layout on each deck's author, where the need follows the size. A deck's pages could then differ in their edges, which a reader sees jump from one slide to the next (RS-GRAPHIC-003, on the page's frame).
- **A wider slide on a projector, given by the brand.** Rejected as the deck's answer, for the reasons under "Why spend space, not type". A brand may still give a projector's width (DEC-021 point 1).
- **Smaller type on a projector.** Rejected, for the same reason: the room the picture gains would come from the text's legibility in the room.
- **Smaller steps of space on a projector, in the brand.** Rejected: every space on the page would shrink, the spaces inside the picture among them, to give room around it.
- **A slide layout without a lead, or with the lead beside the title or the picture.** Rejected, for the reasons under "Why no shorter head".

## Implications

- **No edit to an accepted record.** The deck's drawing is the foundations' own (DEC-009 point 1), and no record decides its spaces.
- **Read against this record, and left as they stand:**
  - DEC-004 point 7 and DEC-035 point 4, since no token is declared, so no default aliases a value;
  - DEC-005 point 14 and DEC-073 point 1, since a picture that asks for more, or gets none, is reported as before;
  - DEC-009 points 1, 2 and 5, since the deck draws its own layouts, a brand may draw the slide, and content sets no look;
  - DEC-021 points 1 to 3, since a brand gives a projector's width and values, and the deck reads the size in a switch that names the default;
  - DEC-029 point 2, since the lead stays the page's point;
  - DEC-055 points 4 and 8, since no text changes its size, and no room's value is set;
  - [visual-communication:DEC-056-paths-in-content] points 3 and 4, since the documents stay under the footer, a small space between the two;
  - [visual-communication:DEC-003-change-over-time] point 6 and [visual-communication:DEC-013-shipped-library-releases] point 3, since a change of look breaks nothing, and needs the minor that the foundations' version being built already carries.
- **Nothing released moves.** The change lies in the foundations' version being built, 1.2.0, above the released 1.1.0. The neutral brand's values do not change.
- **Left to [project-kit#3212](https://github.com/aleskalfas/project-kit/issues/3212),** in this record's change once it is accepted:
  - the foundations' deck: the margin and the space between groups, each a switch by the size (points 1 to 3), with the cover's rule at its own length and the comments over them;
  - the copy of the foundations' 1.2.0 in the library folder of the repository where the capability is authored. Each piece of that repository locked to it that names a projector is rendered again, with its findings record;
  - the capability's page on components, at the deck's slide and its groups: the excerpt, and the spaces by the size;
  - the capability's page on files, in its section on the foundations, where it describes the deck's look. In its section on the neutral brand, and in the descriptions of that brand's token files, wherever either names the brand's steps of space, it says what a slide on a projector takes of them;
  - the tests: a slide's frames on a projector and on a desktop, the cover's rule at both, and the check reporting a picture that asks for more than a slide on a projector gives;
  - the reference renders that draw the deck on a projector;
  - a changeset for the capability, whose segment the build judges (PRJ-002).
- **This record's change** moves no surface by itself, and owes no migration (COR-010).
- **Revisit this record** if a brand needs proportions on a slide other than its steps give, short of drawing the slide itself, or once a room's smallest text size is set (DEC-055 point 8) and shows what a projector's type may spare.
