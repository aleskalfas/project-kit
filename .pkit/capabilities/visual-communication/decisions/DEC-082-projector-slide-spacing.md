---
id: DEC-082
title: A brand sets the margin at a slide's top and foot, and the neutral brand halves it on a projector
status: proposed
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** on a projector the neutral brand sets its running text half again larger and a page's title twice as large, and keeps a desktop's slide there, so the type takes the height a slide's picture needs. The foundations' deck therefore lets a brand set the margin at a slide's top and foot, beside the type that took the room, as it already lets a brand size a slide's title and lead. It declares a component token for that margin. Its default is the brand's largest step of space, so under a brand that sets nothing every page is drawn as before. The neutral brand sets the token to its second-largest step on a projector. There the margin at a slide's top and foot goes from 64 px to 32. Its picture gets 64 px more height and keeps its width. The side margin stays as it is, and so do the spaces between a slide's groups and inside them, and the size of every text. A deck's content sets none of it. The picture still takes only the height that is left, so the check still reports a picture that asks for more.

## Context

The foundations' deck is the top component a presentation is drawn in. Its slide layout draws a page in four *groups*, from the top down:

- **the head:** the title, with the lead under it, a small space (`space.2`) apart;
- **the picture:** what the slide's `visual` slot places;
- **the limit:** where what the slide says stops holding;
- **the foot:** the footer, with the documents the slide's claim rests on under it, a small space apart.

The deck's own drawing writes the spaces around the groups ([visual-communication:DEC-009-layout-defaults] point 1). The *margin*, between the page's edge and every group, is two large spaces (`space.4`) on each side. The *space between groups* is one large space. The picture takes the height left between the head and what stands below it. So a picture that asks for more gets less, and the check reports it ([visual-communication:DEC-005-engine-and-plugins] point 14). The deck draws its cover with the same margin: its title a third of the way down, its author and link at the foot, and a short rule under the title as long as the margin.

The deck already lets a brand set what a slide's first texts take. It declares a component token for the type of a page's title and one for its lead, so a brand can size them apart from the rest of its text, such as larger on a projector ([visual-communication:DEC-072-shared-type-roles] point 3, on the lead's token). The neutral brand sets the title's token in its projector's token file. A brand that gives the size axis's mode `projector` gives its own values at that size, a slide's width among them where it changes it ([visual-communication:DEC-021-size-and-shape] points 1 and 2). The neutral brand gives no other width on a projector, so a slide stays 1280 px wide and 720 px tall. Its body grows from 16 px to 24, its lead from 20 to 30 and its code from 14 to 22, about half again, and a page's title from 24 to 48, twice. A line then takes 56 px in the title, 38 in the lead, 32 in the body and 28 in code. Its spaces keep a desktop's values, 4, 8, 16 and 32 px. The deck's smallest text size in a room is a thirty-fifth of a slide's height, 20.57 px on a slide 720 px tall, which the neutral brand's code at 22 px and its body at 24 pass ([visual-communication:DEC-055-smallest-text-size] point 8).

**What a slide gives its picture today.** These figures come from the engine, with the neutral brand on a projector, for slides whose title takes one line:

| The rest of the page | The picture's height |
|---|---|
| no lead and no foot | 496 px |
| a lead of one line and a footer of one line | 394 px |
| a lead of two lines and a footer of one line | 356 px |
| a lead of two lines and a footer of two lines | 324 px |
| a lead of two lines, a limit of one line and a footer of one line | 292 px |
| as above, with one document under the footer | 256 px |
| a lead of two lines, a limit of two lines and a footer of one line | 260 px |

**One measured case.** Two decks met this limit ([project-kit#3212](https://github.com/aleskalfas/project-kit/issues/3212)). In one, the deck cut its texts to one line and moved a limit into a card to fit. In the other, a page whose accepted words give it a lead of two lines and a footer of two lines asks about 424 px for its picture and gets 324. No layout local to the piece mends that page.

The question is how a slide gives its picture more room where a brand's type has taken it, and who may set it: the foundations, a brand, or a deck's content. These records already decide who owns what:

- **The top's own drawing** draws a layout wherever the brand draws none (DEC-009 point 1).
- **A brand** gives every role its value, at each size it gives ([visual-communication:DEC-004-brands-and-notations] point 1, DEC-021 point 2). It may also draw a layout of its own, which then wins (DEC-009 point 2).
- **A component token** lets a brand restyle one component apart. Its default aliases a role, never a value (DEC-004 point 7; [visual-communication:DEC-035-component-tokens] point 4). Only the component that declares it reads it. A brand's drawing of a top's layout reads none of the top's tokens and is written in the brand's own values, and nothing a piece writes names one (DEC-035 point 3).
- **Content** fills a layout's slots and never sets the layout's look. A page that names its own component is drawn by it under every brand (DEC-009 points 2 and 5).

## Decision

**The foundations' deck lets a brand set the margin at a slide's top and foot, through a component token whose default draws every page as before. The neutral brand sets it to its second-largest step on a projector. The side margin, the spaces between a slide's groups and inside them, and every text's size stay as they are, and a deck's content sets none of them. The picture still takes the height that is left, so the check reports a picture that asks for more.**

### 1. The deck declares a token for the margin at a slide's top and foot

- **`end-margin-step`, a `dimension`, defaulting to `{space.4}`.** The margin at a page's top and foot, its *ends*, is two of it. The deck declares it under `tokens`, beside the title's and the lead's: `end-margin-step: {type: dimension, default: '{space.4}'}`.
- **What takes the margin at the ends.** On a slide, the title stands that far from the top, and the last group drawn that far from the foot. On the cover, the author and the link under it stand at the foot by it.
- **The side margin stays two large spaces.** So does the cover's rule, as long as the side margin, and the cover's title stays a third of the way down.
- **A brand that gives the token no value draws as before,** at every size. The default takes the brand's `space.4`, so the margin at the ends is two large spaces, as today.

### 2. The neutral brand sets it to its second-largest step on a projector

- **In its projector's token file,** the neutral brand gives the token `{space.3}`, an alias of its second-largest step, so the margin at the ends is two of that step, 32 px.
- **Its other sizes give the token no value,** so a desktop, a tablet and a phone draw as before.

### 3. The spaces between a slide's groups and inside them stay as they are

- **One large space between groups,** at every size and under every brand.
- **The small step inside a group,** between the title and the lead and between the footer and the documents.
- **No token for either.**

### 4. The deck declares the token, a brand sets it, and content sets nothing

- **The foundations' deck** declares the token and draws its pages by it (DEC-009 point 1, DEC-035 point 1).
- **A brand** gives the token a value at each size it gives, in the token file of that size, beside the type it sets there (DEC-004 point 1, DEC-035 point 7).
- **A brand that draws one of the deck's layouts** writes that drawing in its own values (DEC-035 point 3), and owns its form there (DEC-009 point 2). Where it also gives the token a value, it does well to draw the cover and the slide with the same margin at the ends, at each size, so a deck's pages keep one set of edges. This is advice, not a rule: nothing checks it, since a brand's drawing reads no token of the deck's.
- **A deck's content** sets nothing of it (DEC-035 point 3). A page that needs another form names a component of its own to draw it, which draws it under every brand (DEC-009 point 2).

### 5. The check still reports a picture that asks for more than the slide gives

- **The picture takes the height that is left** below the head, one large space from it, and stands one large space above the limit or the foot, or at the margin where neither is drawn, as before. So a picture that asks for more than a slide gives is still reported where it lies (DEC-005 point 14).
- **A head and a foot that leave the picture no height** are reported as before ([visual-communication:DEC-073-zero-sizes-reported] point 1).
- **No text changes its size, and the slide keeps its height,** so each text's size is measured against its medium as before, and in a room each text takes the same share of the slide's height (DEC-055 points 4 and 8).

## Rationale

**What each way gives.** These figures come from the engine, with the neutral brand on a projector, at the same lines of text, against today's slide. The last two rows are computed from a slide's height and from the line heights above:

| The way | The picture's height | The picture's width | The side margin |
|---|---|---|---|
| the margin at the ends halved (points 1 and 2) | +64 px | none | 64 px |
| the margin halved on every side | +64 px | +64 px | 32 px |
| the space between groups at `space.3` too, with either | +16 px more, +32 with a foot, or +48 with a limit and a foot | as without | as without |
| a slide 1440 px wide on a projector, as a brand may give it | +90 px, on a page 810 px tall | +160 px | 64 px |
| a slide drawn without its lead | +46 px, or +84 for a lead of two lines | none | 64 px |

With the margin at the ends halved, a slide with a lead of two lines and a footer of two lines gives its picture 388 px rather than 324. One with a limit and a document under its footer gives 320 rather than 256. A slide with neither lead nor foot gives 560 rather than 496. Every picture keeps its width and gets 64 px more height, whatever the slide's words. So every picture that fits today still fits, and the deck asks nothing of any picture's shape. Under any brand, the gain is four times what its token gives up from `space.4`. A page whose words still ask for more is reported (point 5), and its words or its picture give way. The measured case's page gets 388 px of the about 424 it asks, so it is still reported.

**Why the brand sets it.** The need follows the type a brand sets at a size, against the page it gives at that size. The neutral brand grows its running text by half on a projector, and a page's title twice, and keeps a desktop's page, so its texts take half again the height, and its title twice. A brand that widens the slide there, or keeps its type, needs no change. A brand that grows its type at another size can set the token there too. So the room is set where its cause is, in the same token file as the type, as the neutral brand already sets the deck's title there. A switch by the size in the deck's own drawing would act on every brand that gives a projector, whether it needs it or not, and miss any other size where a brand grows its type.

**It rests on the page, not on where the deck is shown.** No size chooses a medium (DEC-055 point 1). The token follows the size alone, and what it answers is the share of the page that the brand's type takes at that size. A deck drawn at `desktop` and projected keeps a desktop's type and margin, since its type takes no more of the page. A projector's page shown on a screen at hand keeps the margin that its larger type leaves.

**Why the margin, and not the space between groups.** The space a reader sees runs between letters, not between the boxes the engine lays out. A text's line holds room above and below its letters. These gaps were measured on the projector's drawn pages under the neutral brand, between the edges of the ink, and of the picture's box, at the lines of the table above:

| The gap | Today | With the space between groups at `space.3` |
|---|---|---|
| inside the head, the title to the lead | 25 to 26 px | 25 to 26 px |
| the lead to the picture | 33.5 to 39 px | 17 to 23 px |
| the picture to the limit | 32 px | 16 px |
| the limit, or the picture, to the footer | 38 to 39 px | 23 px |
| inside the foot, the footer to the documents | 20 to 21 px | 21 px |

Today the spaces between groups are wider than the spaces inside them, if not by much in the head. With `space.3` between groups, the lead would stand nearer the picture than its own title. The documents would stand as far from the footer as the footer stands from the limit. The head and the foot would no longer read as groups (RS-GRAPHIC-002). So under this brand the space between groups cannot step down, and the only empty space a slide can give its picture is the margin.

**Why the ends, and not every side.** Halving the margin on every side gives the same height. Its wider measure folds a line only where a page's words happen to fold, so it promises no more height. And a picture that grows with its width asks more height for the 64 px it gains. Its sides would stand 32 px in, 2.5 % of the slide's width. A display may crop the edges of its image, as a television often does. The safe areas broadcasters keep for a 16:9 picture put action 3.5 % in from each edge and text 5 % in (EBU R 95, "Safe areas for 16:9 television production"). Halving the margin at the ends alone keeps the sides at 64 px, 5 % of the width, as today. It sets the ends 32 px in, 4.4 % of the height, inside the action area but outside the text area. On the drawn pages, the title's letters stand 42 px below the top and the foot's last letters 34 to 39 px above the foot, 4.7 % to 5.8 % of the height. The ends are accepted outside the text area, where the sides at 2.5 % are not, for two reasons. They stay inside the action area, which a display that crops within the broadcasters' allowance keeps whole, so it cuts no letter drawn there, while sides at 2.5 % would lie outside that area too. And at the ends the letters stand farther in than the margin: the title's inside the text area, and the foot's last letters at most 2 px outside it.

**The cost.** At the ends the margin is now as wide as a space between groups, so the head and the foot stand about as near the edge as to the picture. The sides still keep twice that. Against the type, the margin shrinks more than the type grows. On a desktop the margin is four times the body's size. On a projector the side margin is about 2.7 times the body's size. The margin at the ends is about 1.3 times the body's size, and two thirds of the title's 48 px. A brand that needs a wider margin at the ends gives the token a larger value, or draws the slide itself (point 4).

**Why spend space, not type.** On a page of fixed size, the picture's room comes from the empty space or from the text. The brand sized its projector type to be read from the back of a room, and empty space carries none of the page's content. A wider slide gives the picture room by making every text a smaller share of the image's height. That share is what the deck's smallest text size in a room reads, a thirty-fifth of a slide's height (DEC-055 point 8). At 1440 px, a slide is 810 px tall and every text takes 11 % less of it, undoing part of the type the brand set for the room. The least size becomes 23.14 px, so the check would report the neutral brand's code at 22 px, and its body at 24 would pass by less than a pixel. That value already assumes the largest viewing ratio at which the neutral brand's projector type passes on a slide 720 px tall, so its type has no share of the height to give up.

**Why no shorter head.** The lead states the page's point ([visual-communication:DEC-029-piece-brief] point 2), so a layout without it loses that point to gain its height. A layout that sets the lead beside the title or the picture narrows the picture. Every brand that draws the slide would meet a new layout too, and draw it or leave it to the deck (DEC-009 point 6).

### Alternatives considered

- **A switch by the size in the deck's own drawing, which halves the margin and narrows the space between groups on a projector.** Rejected: it acts on every brand that gives a projector, whether its type needs the room or not, and misses any other size where a brand grows its type ("Why the brand sets it"). Its narrower space between groups breaks the grouping ("Why the margin").
- **The margin halved on every side.** Not taken: it gives the same height, sets the sides outside the safe areas, and the gain of its wider measure depends on each page's words ("Why the ends").
- **The space between groups at `space.3` too, with either margin.** Rejected on the gaps measured on the drawn pages ("Why the margin").
- **A token for the space between groups, which no brand sets yet.** Not taken: under the neutral brand that space cannot step down, and no other brand needs it. A token added later is an addition, which breaks nothing (DEC-035 point 6).
- **A token that holds the whole margin at the ends.** Rejected: a token's default aliases a role, never a value (DEC-004 point 7, DEC-035 point 4), and no role holds two large spaces. So the token holds the step the margin is two of, and its name says so.
- **The margin at the ends at two of `space.2`, 16 px.** Rejected: the edge would stand nearer the head and the foot than the groups stand to each other, at 2.2 % of the height.
- **A brand's own drawing of the slide as the only way.** Rejected as the way for every brand: each brand would copy the whole slide's drawing to change one space, and a fix to the deck's drawing would then no longer reach it (DEC-009 point 2). It stays the way for a brand whose proportions differ (point 4).
- **An option of the deck that content chooses, such as tighter spaces for a deck or a page.** Rejected: it puts a choice of layout on each deck's author, where the need follows the brand's type. A deck's pages could then differ in their edges.
- **A wider slide on a projector, given by the neutral brand.** Rejected as the neutral brand's answer, for the reasons under "Why spend space, not type". A brand may still give a projector's width (DEC-021 point 1).
- **Smaller type on a projector.** Rejected, for the same reason: the room the picture gains would come from the text's legibility in the room.
- **Smaller steps of space on a projector, in the brand.** Rejected: every space on the page would shrink, the spaces inside the picture and between the groups among them.
- **A slide layout without a lead, or with the lead beside the title or the picture.** Rejected, for the reasons under "Why no shorter head".

## Implications

- **No edit to an accepted record.** Point 4's word to a brand that draws the deck's layouts is advice, and binds no brand, so it narrows neither DEC-009 point 2 nor [visual-communication:DEC-056-paths-in-content] point 4. The deck's drawing and its tokens are the foundations' own (DEC-009 point 1, DEC-035 point 1), and the neutral brand's values its owner's (DEC-004 point 1). No record decides the deck's margin, or the margin the neutral brand gives on a projector. DEC-072's Implications say the neutral brand gives the deck's lead token no value, and it still gives none.
- **Read against this record, and left as they stand:**
  - DEC-004 point 7 and DEC-035 point 4, since the token's default aliases a role, never a value;
  - DEC-035 points 1, 3, 6 and 7, since the deck declares the token and alone reads it, a brand's drawing and a piece name none, a new token is an addition, and the neutral brand reaches the foundations' roles;
  - DEC-005 point 14 and DEC-073 point 1, since a picture that asks for more, or gets none, is reported as before;
  - DEC-009 points 1, 2 and 5, since the deck draws its own layouts, a brand that draws the slide owns its form there, and content sets no look;
  - DEC-021 points 1 and 2, since a brand gives each size its values, and DEC-021 point 3, since the deck adds no switch by the size;
  - DEC-029 point 2, since the lead stays the page's point;
  - DEC-055 point 1, since nothing here reads where a deck is shown, and points 4 and 8, since no text changes its size and the slide keeps its height, so each text keeps its share of the height the deck's smallest size in a room reads;
  - DEC-072 point 3, whose token for the lead this token stands beside;
  - DEC-056 points 3 and 4, since the documents stand where the deck's design puts them, the check reads them from the slot as before, and a brand that draws the slide still draws them its own way;
  - [visual-communication:DEC-003-change-over-time] point 6 and [visual-communication:DEC-013-shipped-library-releases] point 3, since a change of look breaks nothing, and needs the minor that each library's version being built already carries.
- **Nothing released moves.** The deck's change lies in the foundations' version being built, 1.2.0, above the released 1.1.0. The neutral brand's change lies in its version being built, 1.1.0, above the released 1.0.0, which gives no projector.
- **Left to [project-kit#3212](https://github.com/aleskalfas/project-kit/issues/3212),** in this record's change once it is accepted:
  - the foundations' deck: the token, the margin at the ends where each page's parts stand, and the comments over them (point 1);
  - the neutral brand: the token's value in its projector's token file (point 2), and the words over it and in its library's own account of its projector, which the build chooses;
  - the capability's page on components, at the deck's tokens and its slide's margin, and its page on files, where it describes the neutral brand's projector;
  - the tests: a slide's and a cover's frames on a projector and on a desktop under the neutral brand, a brand that gives the token no value drawing as before, and the check reporting a picture that asks for more than a slide on a projector gives;
  - the tests' reference renders that draw the deck on a projector;
  - the copies of the foundations' 1.2.0 and the neutral brand's 1.1.0 in the library folder of the repository the capability is authored in, and each of its pieces locked to them that it draws at the projector size, whose look changes;
  - a changeset for the capability, whose segment the build judges ([pkit:PRJ-002]).
- **This record's change** moves no surface by itself, and owes no migration (COR-010).
- **Revisit this record** if a brand needs the space between a slide's groups set apart from its steps, or once the viewing ratio the deck's smallest text size in a room assumes is set from the rooms a deck is shown in ([project-kit#3592](https://github.com/aleskalfas/project-kit/issues/3592)), if it shows that a projector's type may spare some of its size.
