---
id: DEC-102
title: One HTML file holds a web page at several sizes, and shows the one that fits the window
status: accepted
date: 2027-01-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the first page of the board game Tide and Tower is drawn twice: 1440 px wide for a desktop, and 390 px for a phone. Today those are two files, and the desktop's, opened on a phone, shrinks until nobody can read it. From now on one file holds both. A window 1080 px wide or wider shows the desktop's, and a narrower one the phone's.

On screen a drawing shrinks whole. So a browser's smallest text size no longer pushes words out of their buttons, unless it is larger than the text was designed at. Below a short page lies the page's own colour, not the browser's black.

**Given up:**
- **Weight:** a phone downloads the desktop's pictures too, about 2.4 MB here in place of 0.8 MB.
- **A window between the two sizes:** at 1000 px wide it shows the phone's drawing, with room at its sides. A tablet's size, where the piece names one, fills that gap.
- **The desktop's drawing on paper:** an A4 sheet takes the phone's, about half as wide as the sheet.

## Context

[project-kit#4461](https://github.com/aleskalfas/project-kit/issues/4461) tells what the maintainer met: the desktop's file, opened on an Android phone, had words running out of their buttons. Today each size has a file of its own, and no rule follows the window's width ([visual-communication:DEC-023-html-page-modes] points 1 and 5).

A *drawing* here is one size's pages in a page file. A browser's *smallest size* is a font size it draws no text below, which a phone's browser may set with no reader asking.

**The test** joined page files by hand, in headless Chrome 159 on one Mac. Its code is thrown away.

| "Start a table" against its button's right edge, under a smallest size of 8 px | The desktop's file today | One file |
|---|---|---|
| Window 320 px wide | 9.7 px past it | 18.5 px inside, the phone's drawing |
| Window 384 px | 3.8 px past it | 22.2 px inside, the phone's |

- **Why it grew.** At 384 px the file asks for text of 5.6 px. Chrome draws 8 px, and the button stays small.
- **Scaled whole,** by a CSS transform, each text kept its share of the page from 320 to 2200 px, under that smallest size too.
- **A deck** did the same, and its keyline stayed 1 px wide.
- **Three sizes in light and dark** each drew, at its own width, the same image as its own file.
- **In print the transform fails.** On a page taller than a sheet, the second sheet's text left its boxes. Lengths as shares of the page kept them together.
- **Hidden by `display: none`,** a drawing stayed out of a search, a selection and Chrome's accessibility tree.
- **The neutral brand's gradient** met its plain colour in a faint edge, 8 steps of 255 at most, in light and dark.

**Not reached:** a real phone, and its own enlarging of text. A window resized by hand, and other browsers. Faces merged into one set, and the viewing step's reads on a scaled page.

## Decision

**A page file holds a drawing for each size a window can tell apart, and CSS shows one by the window's width. On screen a drawing shrinks whole.**

### 1. One file holds the sizes a window tells apart

- **Which sizes share a file.** The renderer's declaration names them, beside its signal pairs (DEC-023 point 5): `desktop`, `tablet` and `phone`.
- **Any other size takes a file of its own.** `projector` does, since a window's width does not tell a room from a desk. So does the later of two equally wide, in the axis's order.
- **Fixed pages stay out.** A deck's file still holds one size, since it never changes its slides' layout ([visual-communication:DEC-031-html-page-backdrop] point 1).
- **Each drawing keeps its own pages,** pictures and values in each mode. Each picture and face lies in the file once, and a trace id once in each drawing. What several drawings share lies outside them all, so hiding one takes nothing from another.

### 2. The window's width picks the drawing

- **The rule.** A size shows from three quarters of its width up, and the next smaller size below that. The smallest has no lower end. A size's width is its widest page's.
- **A size's own window is its own.** Where three quarters would reach the next size's width, the larger shows only in windows wider than that width.

| The sizes' widths | The larger shows from |
|---|---|
| Tide and Tower: 1440 and 390 | 1080 |
| Three sizes: 1280, 768 and 390 | 960, and the tablet's from 576 |
| Two close ones: 1000 and 768 | just over 768 |

- **No setting, and no script.** The renderer declares the share, and the brand gives the widths.
- **The drawing not shown** takes no part in a search, a selection or what a reader's tools read.
- **In print the sheet's area is the window** ([visual-communication:DEC-026-html-page-print] point 2), so the same rule picks. A sheet of a size's own shape is the PDF export's.

### 3. On screen a drawing shrinks whole

- **Laid out at its own size, then scaled** to the page's width, in every page file, a deck's among them. So a browser's smallest size meets each text at the size it was designed at, and text and box shrink together.
- **A guard.** The file also sets `text-size-adjust: 100%`, which asks a phone's browser not to enlarge text. In the test it changed nothing.
- **In print each length is a share** of the page's width ([visual-communication:DEC-020-html-page-drawing] point 2). There a shrunk text may still grow past its box.
- **What is left.** A piece with one size still shrinks past reading on a phone. A smallest size above the design's, such as a reader's 20 px, still grows text in its box.

### 4. Below and beside the pages lies their own ground

- **What it is.** The fill of the first box that covers the whole page, in each mode. On screen it fills the window below the last page and at the pages' sides.
- **A gradient gives the plain colour beside it** ([visual-communication:DEC-095-brand-gradients] point 1), so a faint edge may show.
- **The gap between two pages** keeps the browser's ground, so they do not merge.
- **The browser's ground stays** where there is no such box, where any of its fill is translucent, or where the drawing's pages differ in it. A file of fixed pages keeps its backdrop.
- **A 3D scene's picture still ends at the page's foot,** and an edge may show there.
- **Under forced colours and in print** nothing changes.

### 5. The viewing step looks at each size on its own

It draws each size in a window as wide as that size, with the gutter it adds for every file. Each size has its own starts and device scale, and the step reads only the drawing shown. Where two sizes lie so close that this window would show the larger, the run stops and names both.

## Rationale

- **Why three quarters.** A laptop's window of 1280 px keeps a desktop's page of 1440, and no change of the content moves the switch.
- **The low end is accepted.** Text of 11 px, the foundations' least on a screen at hand, falls to 8.25 px before a smaller size takes over. In a window of 320 px the phone's falls to about 9.

### Alternatives considered

- **Switch where the page's smallest text falls to 11 px.** Rejected. That is 754 px here, but one 12 px caption would move it to 1320, and a laptop would show the phone's drawing.
- **The phone's drawing grown to fill a wider window.** Rejected. A page never grows (DEC-020 point 4).
- **CSS `zoom` in place of a transform.** Not taken. It held too, but lines moved slightly.

## Implications

**Edits to accepted records,** made once this record is accepted. In a point, each ends its last sentence with "(refinement per [visual-communication:DEC-102-page-sizes-by-window] point N)", N being the point here. "Adds" puts its words straight after the old ones.

| Where | Point here | Now | Becomes |
|---|---|---|---|
| [visual-communication:DEC-001-visual-communication-discipline] point 2 | 4 | "it changes no piece's look." | adds "The one exception is a page's own ground, which a renderer may carry on below and beside the pages." |
| [visual-communication:DEC-005-engine-and-plugins] point 9 | 1 | "with the signal pairs it reads" | adds " and the sizes it tells apart" |
| [visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 7 | 1 | "one key over the size axes" | adds ", or the several its format tells apart by the window's width" |
| DEC-020 Context | 1 | "at one size, in one web document" | "at each size a window tells apart, in one web document" |
| DEC-020 point 2 | 3 | "**Every length is a share of the page's width,** so a page scales with no script." | "**A page scales with no script.** On screen it is laid out at its own size and scaled whole. In print every length is a share of the page's width." |
| DEC-020 point 4 | 1 | "Each size has a file of its own." | "It holds each size a window's width tells apart, and any other size has a file of its own." |
| DEC-020 point 4 | 4 | "The file sets no colour value around them." | "The file sets no colour value around them but their own ground." |
| DEC-020 point 5 | 5 | "Its pages share one device scale" | "The pages of one size share one device scale" |
| [visual-communication:DEC-021-size-and-shape] point 8 | 2 | "Nothing answers a window's width" | "Its sheet answers no window's width" |
| DEC-021 point 8 | 1 | "A page file holds one size" | "A page file holds each size a window's width tells apart" |
| DEC-021 point 8 | 1 | "at that key, as" | "at each size's key, as" |
| DEC-023 title | 1 | "a page's modes at its size" | "a page's modes at each size" |
| DEC-023 plain terms | 1 | "for each language and size, one HTML file" | "for each language, one HTML file" |
| DEC-023 plain terms | 2 | "a window's width never changes the size" | "a window's width picks among the sizes the file holds" |
| DEC-023 plain terms | 1 | "at the file's own size" | "at each size" |
| DEC-023 plain terms | 1 | "A mode no system setting names" | "A value mode no system setting names" |
| DEC-023 Decision | 1 | "for one language and one size" | "for one language and each size a window tells apart" |
| DEC-023 Decision | 1 | "A mode no signal names" | "A value mode no signal names" |
| DEC-023 point 1 | 1 | "(point 5). So a file serves one key over the size axes, called below the file's size. It serves one language too (DEC-020 point 4)." | "(point 5), or in sizes it tells apart by the window's width. Below, *the file's size* is each size it holds. A file serves one language (DEC-020 point 4)." |
| DEC-023 point 1 | 1 | "its file at the phone's size" | "a file of the phone's size alone" |
| DEC-023 point 2 | 1 | "the format, the scene, those keys" | "the format, the scene of each size, those keys" |
| DEC-023 point 2 | 1 | "The keys share the scene's size, so their colours are that size's." | "Each key's colours are its own size's." |
| DEC-023 point 2 | 1 | "with the signal pairs it reads. What hands the keys groups them by those pairs, read as data" | "with the signal pairs it reads and the sizes it tells apart. What hands the keys groups them by those, each scene's width and whether its pages are fixed, all read as data" |
| DEC-023 point 4 | 2 | "The page picks a mode" | "The page picks a value mode" |
| DEC-023 point 4 | 1 | "The plain rule is the first key's." | "The plain rule is the first key's of each size." |
| DEC-023 point 4 | 1 | "The keys a file holds share its size" | "The keys of one size share its scene" |
| DEC-023 point 5 | 1 | "takes a scene and a file of its own" | "takes a scene of its own" |
| DEC-023 point 5 | 2 | "so a rule on a window's width would" | "so a rule on a window's width that changed values alone would" |
| DEC-023 point 5 | 2 | "The file holds none, and a narrow window shrinks the page" | "So the file's rule shows one size's pages whole, and a window narrower than they are shrinks them" |
| DEC-023 point 6 | 5 | "in the file's first start" | "in the first start of its size" |
| DEC-023 point 7 | 4 | "the file sets no colour value around its pages" | adds " but their own ground" |
| DEC-026 point 2 | 2 | "as in a narrow window (DEC-020 point 4)." | adds "Where the file holds several sizes, that width picks one too." |
| [visual-communication:DEC-027-forced-colours-viewing] point 2 | 5 | "They pick the page files, each at its size, and each file takes both." | "They pick the sizes of each page file, and each size takes both." |
| DEC-027 point 3 | 5 | "A second start of each page file" | "A second start of each size of a page file" |
| DEC-031 point 2 | 2 | "is left to the record of a page that switches sizes by the window's width" | "is settled by the window's width, which picks its size" |
| DEC-031 point 2 | 1 | "One scene is one language at one size, as one file is." | "One scene is one language at one size, and a file holds several only where none has fixed pages." |
| DEC-031 point 4 | 1 | "No rule switches the layout by the window's width (DEC-023 point 5)." | "No rule picks a fixed page's size by the window's width, since its file holds one size." |
| DEC-031 point 5 | 5 | "Its window is as wide as the widest page" | adds " of the size it draws" |
| [visual-communication:DEC-055-smallest-text-size] point 1 | 1 | "which of its files each medium shows" | "which of its sizes each medium shows" |
| [visual-communication:DEC-099-made-scenes] point 4 | 4 | "beyond lies the browser's ground" | "beyond lies the page's own ground, or the browser's" |

**The rest:**
- **Two Revisit items are answered, and go:**
  - DEC-026's: "a record lets a page switch its layout by the window's width, since the sheet's area would then pick a layout too". Its item on how a page scales stays.
  - DEC-055's: "A file an export makes comes to serve more than one size, since a medium's sizes name files". The check still measures each size's scene.
- **Left as they stand,** as reasons of their day: the other sentences outside the points of [visual-communication:DEC-022-web-site-and-parts], DEC-023, DEC-026, DEC-031 and DEC-055. Some give a page file one size or lengths as shares, or say that nothing answers a window's width.
- **The seam's version rises once** (DEC-005 point 8), since the renderer is handed several scenes for one file.
- **A link may break.** A piece of a desktop's and a phone's size hands out one HTML file, under the key of the first, and no phone's file.
- **The record of a page's reader's side** ([project-kit#2740](https://github.com/aleskalfas/project-kit/issues/2740)) settles how a link to a place in the page finds the drawing shown.
- **The viewing step gains no read for grown text.** A browser test holds that text and box shrink together under a smallest size of 8 px. So #4461's criterion, "The viewing step reports a text that grows out of its box in such a browser", changes to name that test.
- **The Task of #4461 builds it,** with the capability's pages and a `minor` changeset. Before it closes, a person opens the page on a real phone.
- **Revisit this record** in any of these cases:
  - a real phone still grows a text past its box
  - a plain page looks lost in a window between two sizes
  - a page's weight on a phone matters. Pictures beside the page would not mend that alone, since a browser may download a hidden drawing's too.
