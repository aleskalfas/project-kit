---
id: DEC-099
title: A page may open on a 3D scene made for it in three.js, which draws the page's title too
status: proposed
date: 2027-01-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
design-brief: true
---

**In plain terms:** a page can open on a 3D *scene* made for it alone, with the library's parts over it. Say the board game Tide and Tower wants a first page. The designer writes a lighthouse in a dark sea, with the title's letters standing in the foam. Chrome draws it once, in the brand's colours, and the page shows that picture. Over it lies the library's button, of glass, since this brand has glass. The title is also there as real text, so a screen reader reads it and a search finds it. The Czech page has its own picture, with the Czech title. A wider window shows more sea.

![Chrome draws the scene's file once, with the brand's colours and the title's letters. The picture lies behind the page and runs past its sides, the unpainted real title lies over it, and the library's parts lie in front.](DEC-099-made-scenes-system.svg)

Blue marks what is new on the page.

- **three.js makes the scene,** since its still picture comes close to Blender's, and it can also run in a page.
- **A project installs only Chrome,** since one command fetches three.js, at a version the capability pins.
- **Only the title may be in the picture,** since the page keeps it as real text.
- **The scene runs past the page's sides,** so a wider window shows more of it while no part moves.
- **Glass is one colour of a brand,** with a plain colour for wherever glass cannot be drawn.

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

[project-kit#4453](https://github.com/aleskalfas/project-kit/issues/4453) asks for pages at the level of three trial pages the maintainer confirmed. Today the designer models no 3D scene, a picture holds no words, and a wider window shows empty margins.

A test copied one design in both tools, on one Mac. *Path tracing* follows light as it bounces.

| | Blender | three.js, path traced | three.js, real time |
|---|---|---|---|
| Look | the model to match | very close | clearly worse |
| 2880 by 1800 pixels | 87 to 148 s | 74 to 81 s | 7 to 13 s |
| Equal pixels, drawn twice | 99.96% | 46% | nearly all |
| In a page | cannot run | not tried | 25 ms a frame |

It did not show a scene invented in three.js, a machine without a graphics card, Linux or a phone. It used a flag [visual-communication:DEC-024-outside-programs-sandbox] point 1 forbids. A small second run without it, Chrome's own sandbox on, drew the scene too.

## Decision

**The designer may write a three.js scene for one page, and Chrome draws a picture of it beforehand. The picture may draw the page's title, which stays as real text, and may run past the page's sides. A brand may have one colour of glass.**

### How it works

1. The designer writes the scene's file, and a component of the piece shows it as it would a drawing.
2. A render measures its frame and the title.
3. `pkit visual produce` has Chrome draw the picture, a JPEG, and records what it read.
4. The page shows it under the library's parts.

### 1. The designer writes the scene, and a producer has Chrome draw it

- **One file builds the scene and its camera** from what it is handed. It neither draws nor reads a clock, which is all a later live drawing asks of it now. The producer draws it, path traced.
- **Its colours** are the brand's, by role. Others, for what no role stands for, such as wood, stay the same in every mode.
- **A producer, the capability's own program,** and not a helper, a project's script that would have to drive Chrome itself. [visual-communication:DEC-006-work-outside-the-engine-and-outputs] lets no command run a project's script, which would get the command's rights. The scene runs only inside Chrome's own sandbox, with no file and no network (DEC-024 point 8). Where a session's sandbox stops Chrome, a person runs the command.
- **One flat picture, behind every part,** since path tracing cannot cut out a layer and keep its shadows.
- **Over Blender,** which repeats and cuts layers, but cannot run in a page, so movement would need a second tool.

### 2. The capability pins three.js, and a command fetches it once

- **The pin** is the exact version and the hash of each file of three.js, its path tracer and its denoiser.
- **The command** takes them from npm's registry, without Node, checks each hash, and keeps them uncommitted in the clone.
- **Drawing fetches nothing.** Where a file is missing or changed, it stops.
- **Only whoever makes the picture** needs them, and a graphics card. The picture is committed.
- **A new pin** raises the producer's version, so scenes' pictures read as stale until made again.

### 3. The title is drawn in the scene, and stays in the page

- **Handed over as outlines.** The engine lays the title out as now, and hands over its letters' outlines, which stay within the title's frame. So the scene's file holds no words, and needs no font.
- **Not painted.** The title names the picture that draws it, and stays a heading that is read, found and selected.
- **Each language has its own picture.**
- **Checks.** The check for dropped text passes over such a title, and says so. The reviewer judges whether the drawn letters read, and match the text.

### 4. A scene runs past the page's sides, and is never cropped

- **The component gives this overhang,** and the picture is made for its frame and overhang together, at two pixels to one of the page's. At most 5632 wide, it fills windows up to 2816, and beyond lies the browser's ground.
- **The page still never grows,** and nothing scrolls sideways. A slide takes no overhang.

| | The scene | The title | Glass |
|---|---|---|---|
| Dark mode | its own picture, where a brand colour it reads changes | in the picture | the brand's dark value |
| Forced colours | not shown where it draws the title | painted as text | the reader's ground, with an edge |
| PDF, SVG, print | ends at the page's edge | in the picture | the plain colour |
| Phone | its own picture | its own line breaks | as elsewhere |

### 5. A picture is stale by what it was made from, never by its pixels

- **Its record compares** the scene's file, the brand's values it read, the title's outlines, the frame and the overhang. So a new Czech title makes only the Czech picture stale.
- **Nothing compares two pictures,** whose grain always differs.

### 6. Glass is one colour role, plain by default

- **`family.neutral.glass`,** a shared role, aliases `surface` by default, so the neutral brand has no glass.
- **Its value** is an opaque colour with a `glass` key beside it, as a gradient lies: a `blur` and a see-through `tint`. No other role takes the key.
- **Only a box filled with it is glass,** and only in the HTML page, which blurs what lies behind it. Other outputs, code included, take the plain colour and report that.
- **Contrast** is measured on the plain colour, and the reviewer judges the glass.

### 7. What is left out

- **Movement:** a scene always has a still picture, and a later record decides how one moves.
- **For later:** a scene down a whole page or in front of the parts, and 3D figures with labels ([project-kit#2575](https://github.com/aleskalfas/project-kit/issues/2575)).
- **A new kind of software:** none to declare, since nobody uses a scene's file in a browser. One that runs live is a web frontend's ([software-engineering:DEC-013-pages-by-kind-of-software]).

## Rationale

**Why these fit together.** The picture holds only what nobody presses, edits or translates, the title aside.

**The risks, and their guards:**
- **The path tracer is young,** and failed on the newest three.js. The pin holds a set that works.
- **The look was copied, not invented.** The first screen is judged beside the trial page before more is built.
- **Weight.** The test's PNG was 7 MB. The first screen measures the JPEG.

## Implications

- **Edits to accepted records,** made once this record is accepted. Each ends "(refinement per [visual-communication:DEC-099-made-scenes])", with the point named here.
  - **[visual-communication:DEC-001-visual-communication-discipline] point 5,** "Roles stand between structure and values", adds after the sentence on a drawing's colours: "Nor is a colour a scene's file names for what no role stands for" (point 1).
  - **DEC-001 point 8,** "Checked like everything else": "save a drawing's own colours" becomes "save a drawing's own colours and a scene's", and "holds none of the piece's words" becomes "holds none of the piece's words but a page's title, which the page keeps as text" (points 1 and 3).
  - **DEC-001 point 9,** "Making the art", adds: "It may also write a 3D scene for one page, as a three.js file" (point 1).
  - **[visual-communication:DEC-002-files-and-validation] point 8,** "No network to draw", adds: "One command fetches the pinned files of three.js before a scene is drawn, and drawing fetches nothing" (point 2).
  - **[visual-communication:DEC-004-brands-and-notations] point 1,** "What the format cannot say", adds: "The blur and the tint of glass, beside its plain colour, are another" (point 6).
  - **DEC-004 point 8,** "Checked as drawn", adds: "A title that a picture draws is not measured. A text on glass is measured on its plain colour" (points 3 and 6).
  - **[visual-communication:DEC-005-engine-and-plugins] point 5,** the image's bullet, adds: "A scene, a three.js file of the piece, is shown by its picture too, which may run past the page's sides by the overhang its part gives" (points 1 and 4). The text's bullet adds: "A page's title may name the picture that draws it, and is then not painted" (point 3).
  - **DEC-005 point 7,** "What it holds", adds: "Of glass it holds the plain colour alone" (point 6). "Who reads it" adds: "The blur and the tint of glass come with the scene too" (point 6). "What a program run while preparing receives" adds: "For a title a scene draws, it adds the letters' outlines" (point 3).
  - **DEC-005 point 9,** "Losses are known before a plugin runs", adds: "So is glass" (point 6).
  - **DEC-006's plain terms, Decision, and point 2, "Values from the brand":** "save a drawing's own colours" becomes "save a drawing's own colours and a scene's" (point 1). In the first two, "holds none of the piece's words" becomes "holds none of the piece's words but a page's title" (point 3).
  - **DEC-006 point 1,** "Who starts it", adds: "A scene's file is the piece's own code, which a producer runs only inside Chrome's own sandbox, with no file and no network" (point 1).
  - **DEC-006 point 2,** "Roles in what is written for the picture", adds: "A scene made for one page is another exception, for what no role stands for" (point 1). "None of the piece's words" adds: "The exception is a page's title, which a scene may draw from the letters' outlines, while the page keeps it as text" (point 3).
  - **DEC-006 point 3,** "Variants", adds: "A scene that draws a title has a picture for each language" (point 3). "A fixed pixel size" adds: "A scene's comes from its frame and its overhang" (point 4).
  - **DEC-006 point 5,** "What it compares", at what was read from the engine, adds: "or a title's outlines" (point 5).
  - **DEC-006's Implications,** "The first real producer": "The change that builds one for 3D scenes" becomes "A scene made for one page is a three.js file. The change that builds a producer for 3D figures" (point 1).
  - **[visual-communication:DEC-015-viewing-step-and-reviewer] point 3,** "Each text, or run of a text, the tool dropped", adds: "A title that a picture draws is none, and the report names it so" (point 3).
  - **[visual-communication:DEC-020-html-page-drawing] point 1,** "Boxes, ellipses, lines and pictures lie in layers", and **point 3,** "The renderer walks the page's tree in order", each add: "A box of glass is an element of its own between two layers" (point 6).
  - **DEC-020 point 4,** "A page shrinks and never grows", adds: "A scene's picture may run past the page's sides, clipped to the window, and in print to the page" (point 4).
  - **DEC-020 point 6,** "Ink", adds: "It passes over a title that a picture draws" (point 3).
  - **[visual-communication:DEC-023-html-page-modes] point 3,** "One custom property for each colour role the file paints", adds: "So do the blur and the tint of glass" (point 6).
  - **DEC-023 point 7,** "Under forced colours", adds: "Glass counts as its plain colour. A scene's picture that draws a title is not shown, and the title is painted" (points 3 and 6).
  - **[visual-communication:DEC-025-picture-files] point 2,** "A bare name's shape", adds: "In a piece it may also name a scene's file, with the extension `js`" (point 1).
  - **[visual-communication:DEC-030-design-agents] point 2,** "What it makes", adds: "It may write a scene for one page, and has its picture made so too" (point 1).
  - **DEC-030 point 6,** "What records leave to a reviewer's reading of a drawing", adds: "A title a scene draws is no such word: the reviewer judges whether it reads, and whether it matches the page's text" (point 3).
  - **[visual-communication:DEC-037-text-the-page-hides] point 1,** "What is named", adds: "A title that a picture draws is not named" (point 3).
  - **[visual-communication:DEC-089-hand-off-to-code] point 2,** "In the DTCG format", adds: "Glass is approximated by its plain colour, and reported" (point 6).
  - **[visual-communication:DEC-091-written-token-files] point 5** gains a bullet: "**The blur and the tint of glass** are left out, reported as approximated by the plain colour" (point 6).
  - **[visual-communication:DEC-095-brand-gradients]'s Implications,** "Left to later records": "Any other blur" becomes "Any other blur but glass's" (point 6).
  - **[visual-communication:DEC-096-finish-and-wishes] point 4:** "A finish neither the engine nor a drawing can draw" becomes "A finish that neither the engine, a drawing nor a scene can draw" (point 1).
  - **[visual-communication:DEC-097-svg-drawings]'s Alternatives considered,** "The engine learns masks, noise, blur and blending", adds: "So does glass" (point 6).
- **Read, and left as they stand:** DEC-001 point 2, [visual-communication:DEC-022-web-site-and-parts] point 1, [visual-communication:DEC-031-html-page-backdrop], [visual-communication:DEC-033-structure-for-readers] points 4 and 5, and DEC-097's limits, which bind drawings. The component gives the overhang, so no renderer adds to a page. The title keeps its heading, and the content gives the scene's picture empty text where it shows no more than the title says.
- **The seam's version rises once** (DEC-005 point 8), for glass, the overhang and a title that names its picture.
- **The next Task builds it** on one first screen, with the capability's pages and a `minor` changeset. Before it closes, a person looks once in a window wider than the page, which the viewing step does not show.
- **Revisit this record** if the path tracer stops being kept up, a scene must be made on a machine with no graphics card, or windows wider than 2816 pixels matter.
