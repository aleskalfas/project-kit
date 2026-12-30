---
id: ADR-128
title: Build product-development's pages on one shared base
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
design-brief: true
nothing-to-carry-out:
  "8": "It names what stays apart from the base and commits nothing to build."
---

**In plain terms:** product-development's commands write web pages for a person shaping a product: a report's pictures, how things worked in real life, and an explorer of sketches. The explorer has its own look, and the other two share one patched page by page. This work gives them one shared *base*, so a list is mended in one place, and the next page starts from it.

![The base gives its outer page, basic look and plain blocks to the pages that only show and to the sketch explorer, and its plain blocks to the subject blocks, which stand on the pages that only show. A saved sketch takes nothing from it.](ADR-128-shared-page-base-system.svg)

- **Three layers,** so each thing has one place: a base that knows no product; *subject blocks*, each for one kind of thing, such as a numbered picture; and pages, which arrange them.
- **One outer page, in three kinds,** since only the explorer is drawn by scripts, and one page needs a script to search. It brings every shared look, so no page forgets one.
- **The explorer takes the base and keeps its scripts,** since it shows too much to lay out in advance.
- **Nothing is shared before a second page needs it,** since one use is no pattern.
- **A test keeps each block's look to itself,** since today's looks undo each other.
- **Every page works on a phone,** where most are read, and what a finger presses grows there.
- **Four steps, the explorer last,** each shown to the person before and after. They cost work and bring no new page.

**What changes:** the explorer's text and headings grow, so less fits at once, its title shrinks, and links in sentences are underlined. The other two change slightly. Saved sketches do not change.

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

A *style* is a file that says how a page looks. Three things are wrong with today's:

- **The basics stand twice.** Colours, text sizes and links are set for the pages that only show and, slightly differently, for the explorer.
- **Styles correct each other.** A change meant for a brewing lever's card also reaches its photo's, which must undo it.
- **One name means two things.** `missing` is a warning colour in the explorer and a list on another page.

## Decision

**Each page a command builds for a person stands on one base, which knows no product. It chooses, arranges and adds its own, and each look is made in one place.**

### How it works

Say the next page sets a home coffee machine's handle beside the real levers it came from.

1. Its command asks the base for a page that only shows.
2. It takes a block that exists, the statement with its sources.
3. The small picture stood on one page. Now a second needs it, so it is shared.
4. How handle and lever are joined is new, so it stays the page's own.
5. The base adds the looks and makes one file that loads nothing.

### 1. Three layers

- **The base** holds the outer page, the *basics*, such as colours, text sizes and links, and *plain blocks*, such as a list, a box, a fold, a note and facts under their names.
- **A subject block** knows one kind of thing, and holds its text and style together.
- **A page** keeps what no other has, such as the table that compares models.

Chosen over a library, which adds a build step, and over one large style, which gathers every page's special cases.

### 2. One outer page, in three kinds

The base writes the *policy*, the line that tells the browser what to refuse, so no page can loosen it:

- **A page that only shows** runs no script ([product-development:DEC-010-field-pictures] point 6).
- **A page that finds,** so far only that of all a product's pictures, shows everything without a script, and runs one of the capability's own. The base works out that script's digest and puts it in the policy, which admits no other ([product-development:DEC-010-field-pictures] point 10).
- **A page that works,** so far only the explorer, runs the capability's own scripts.

**The base puts every shared block's look into each page,** used or not, since a page that named its blocks could miss one. The kind that shows sets its width. Chosen over today's two outer pages, which repeat each other.

### 3. The explorer takes the base and keeps its scripts

- **Each plain block is written once.** The command puts an empty one, a *template*, unseen in the page. The scripts copy it and fill it in.
- **It keeps** its columns, timeline and windows onto sketches, with their sizes.
- **Where two values differ, the showing pages' is taken,** since larger text reads better on a phone. Where those differ, the larger size wins, or else the page of pictures' value.
- **What changes there:** text grows from 15 to 17 pixels and headings from 17 to 21, while the title shrinks from 27 to 24. Links in sentences become underlined, not names in lists. Colours shift slightly.

Chosen over writing each block again in the scripts, where the two drift apart, and over laying out every page in advance, which swells the file.

### 4. What is shared, and when

- **Not before a second page needs it** ([pkit:COR-007]). Then a page's part becomes a block.
- **A page never restyles a block.** Where it needs another look, such as a smaller picture, the block gains a variant, named for the look, never for the page.
- **A block is written only where it is made,** so a list is mended once. A test finds its names anywhere else.

Chosen over sharing at first use, which guesses what is general.

### 5. A look stays in its block

- **Names never meet.** Each name in a style, a value's too, begins with its block's or page's. The base comes first, and alone styles plain things, such as every link.
- **One piece, one style.** No piece of a page carries names from two, and a rule styles only what carries its own.
- **A block sets no space around itself.** What holds it does, and passes it lettering and colour.

A test holds this for each moved style. Chosen over browsers' own layers for styles, which still let one style reach another's block.

### 6. Every page works on a phone

Held either way, down to 360 pixels wide, the narrowest tested today:

- **Nothing runs off the side.** Below 900 pixels columns stand one under another, and long words break. Only a wide table scrolls sideways, in its own box.
- **What a finger presses is at least 44 pixels high and wide,** except links within sentences and a picture's numbers.
- **Each block sees to both itself,** and a page to what it sets side by side.
- **The explorer's list stands above its page,** and a sketch only shows until a tap opens it over the whole window, as today.

Real-browser tests hold this, and the person judges how it reads. Chosen over separate pages for phones, which are mended twice.

### 7. Four steps, the explorer last

1. The base, its tests and the first subject blocks, which change both showing pages.
2. The rest of the page of pictures.
3. The rest of the page of real life.
4. The explorer.

Each step keeps every word, and can land alone. The person sees each page it changes before and after. Chosen over moving all at once, where a fault is hard to place.

### 8. What is left out

- **Saved sketches and kept drawings.** Each carries its own style inside, so it stays as it is.
- **Other capabilities.** lean-business prints one document, and visual-communication draws designed pieces. Each may be installed alone.

## Rationale

**Why not only merge the basics?** The next page would again correct the last.

**The risks:**

- **Too much is shared.** No test can tell what is general, or a list made anew, so a reviewer judges both by point 4.
- **A page changes unnoticed.** The tests of its words stay, and the person compares.

## Implications

- **It edits no accepted record.** It keeps what binds these pages today:
  - a saved sketch's page, its policy and its own style and script ([product-development:DEC-007-sketching-elements] points 1 and 8)
  - no script and nothing loaded on the pages that only show (DEC-010 point 6, [product-development:DEC-012-field-places] point 6)
  - one model shown alone by a tap, which the style does with no script ([product-development:DEC-014-models-of-a-field] point 4)
- **It lands no earlier than** DEC-012 and DEC-014, whose pages it moves.
- **The first subject blocks** are the numbered picture, the picture card's frame and the statement with its sources. What a picture card says, and the small picture, are each page's own. A part shared later becomes a subject block or, if it knows no subject, a plain block.
- **Where the parts live:**
  - The base's module and its style, `base.css`, lie in `pages/base/` of the shared code. Each subject block's module and style, named alike, lie in `pages/blocks/`, and each page's own in that page's folder there, the explorer's among them (refinement per [ADR-129](ADR-129-product-development-folders.md)).
  - The base's module, `page_base.py`, takes the place of `still_page.py`. It reads every style in `blocks/`, so nobody keeps a list of them. In a page the base's style comes first, then the blocks', the page's own, and what the command makes, which is held to point 5 too. By that point the blocks' order never matters.
  - A saved sketch's style, `page.css`, stays as it is and lies in `sketches/saving/` (refinement per [ADR-129](ADR-129-product-development-folders.md)).
- **The price of point 2** is a little unused style in each page, small beside one photo. That of point 3 is that less of the explorer fits on a screen, and that of point 5 is many more names.
- **The numbers of point 6** all stand today. Where they differ, one is taken:
  - *360 pixels* is the narrowest window the tests of all three pages open. A saved sketch's own tests use 412, and stay as they are.
  - *900 pixels* is where columns part today. At exactly 900 the explorer has one column today and the other pages two. All take the wide form there.
  - *44 pixels* is what a saved sketch gives a finger. As there, it is asked only where a finger does the pointing, so the explorer's list stays dense under a mouse. What is that large everywhere today stays so. What counts is the room that answers a finger, which may be larger than what is drawn. A link is within a sentence where other words stand beside it. A picture's number answers in a room 44 high and 34 wide, as today, since up to seven stand in a row.
  - *The explorer's list* takes at most 42 hundredths of the window's height, and scrolls up and down within itself. *A sketch there* only shows in a window up to 700 pixels wide or, where a finger points, up to 500 high, as a phone held sideways is. That limit stays apart from the 900, since it asks something else: whether the sketch has room to be worked with in its place.
- **Also on a small screen:** the box of a wide table keeps the names of its lines in sight as it scrolls, as today. The base keeps a phone from enlarging text by itself, as a saved sketch's style does.
- **What falls short of point 6 today** is what a finger presses. Each step mends it on the pages it moves. The heights, in pixels, are worked out from the styles and not measured:
  - on the page of pictures, folds and the link that opens a picture alone (20 to 22)
  - on the page of real life, a step's links to the things used (34), the names at the table's edges (35 where they take one line), folds and links alone on a line (38 or less), and the choice of one model and the ways to each view (42 to 43)
  - in the explorer, the names of the overviews and folds (23), the buttons for a view's states (29), the search box (37), and the lines of its lists (28 to 43)
- **How a template is made and filled:** the code that writes a block for the showing pages writes the template too, with a marked place wherever something goes in: words, a link, a sketch or another block. A row of a list, or of facts, is a template of its own. One helper in the scripts copies a template and fills its places, words always as text. A script asks for a block by the block's name, which the test of point 4 allows: it looks only at the names pieces are given for a style.
- **Point 5 follows what binds a drawing in a sketch:** its names begin with its code, and each rule of its style ends on one of them ([product-development:DEC-008-element-views] point 6). The new test calls the part of the sketch check that judges this, in `sketch_view_names.py`, which lies in `sketches/checks/` (refinement per [ADR-129](ADR-129-product-development-folders.md)).
- **One model shown alone** works by names on what belongs to that model. They are the page's, so a shared block, such as a fold, stands in a piece of the page's that carries them.
- **A photo's data** stands in a style once for all its small pictures, under a name of the page's, and once in its card, as today, never on each picture.
- **Tests that need no browser:** those of points 4 and 5, and one that keeps the explorer's policy equal to a saved sketch's, since sketches play inside it. They read the styles, the text of the commands and scripts, and pages built from samples. That the scripts fill a template rightly is seen by the explorer's own tests, which need a browser.
- **Tests in a real browser, for point 6:** the step that finishes moving a page adds its test, for the explorer on each kind of thing it shows. Each page is opened with its folds open and with words too long for a line, at sizes that stand in today's tests: 360 by 740 pixels and, as a phone held sideways, 780 by 340, both with a finger pointing, and 1200 wide. At each size nothing but a wide table may reach past the window. At the first two, all a finger presses must have its room. Such a test is skipped on a computer without a browser, never on the project's pipeline.
- **What those tests cannot see** is left to the person's eye, on their own phone, with the page sent into the chat as they get it: whether it reads well, and what their phone's own browser does, since the tests run on Chrome's engine alone.
- **What changes on the page of pictures:** labels grow from 13 to 14 pixels, and folds gain room for a finger. On the page of real life, small spaces change, and what a finger presses grows on a phone.
- **A page that shows a moving drawing** takes the kind that works.
- **While the pages move,** an old style stays until no page needs it. Until a page's own style has moved, its old rules for plain things, such as every small heading, may still reach the new blocks. So each step shows the person every page it changes, on a phone and a wide screen.
- **For whoever adds a page,** the base's style opens with points 4, 5 and 6 in a few lines, and shows how each plain block is written.
- **It is no design loop** (project-kit's own rule 5). Where two values differ, point 3 says which is taken, and the person's look before and after finds faults, never a new look.
- **The capability's README** names the folders of the shared code, in its list and its anchors (refinement per [ADR-129](ADR-129-product-development-folders.md)).
- **Each step carries its own papers,** since it can land alone: a migration where it removes or renames a file the capability ships, as the one for its renamed modules did, and a changeset that says how the pages it moves change.
