---
id: DEC-099
title: A page may open on a 3D scene made for it in three.js, which draws the page's title too
status: proposed
date: 2027-01-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
design-brief: true
---

**In plain terms:** a page can open on a 3D *scene* made for it alone. Say the board game Tide and Tower wants a first page. The designer writes a lighthouse in a dark sea, with the title's letters standing in the foam, each at its own depth. Chrome draws it once, in the brand's colours, and the page shows that picture. Over it lies the library's button. The title is also there as real text, so a screen reader reads it and a search finds it. Selecting it marks its place, not the carved letters. The Czech page has its own picture, with the Czech title. A wider window shows more sea.

![Chrome draws the scene's file once, with the brand's colours and the title's letters. The picture lies behind the page and runs past its sides, the unpainted real title lies over it, and the library's parts lie in front.](DEC-099-made-scenes-system.svg)

Blue marks what is new on the page.

- **three.js makes the scene,** since its still picture comes close to Blender's, and a project installs only Chrome.
- **The scene's code reaches nothing,** since Chrome runs it with its network shut and hands back only a picture.
- **Only the title may be in the picture,** since the page keeps it as real text.
- **The scene runs past the page's sides,** so a wider window shows more of it while no part moves.
- **Full pictures are made last,** since eight of them take about 11 minutes.

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

[project-kit#4453](https://github.com/aleskalfas/project-kit/issues/4453) asks for pages at the level of three trial pages the maintainer confirmed. Today the designer models no 3D scene, and a picture holds no words.

A test copied one design in both tools, on one Mac. *Path tracing* follows light as it bounces.

| | Blender | three.js, path traced | three.js, real time |
|---|---|---|---|
| Look | the model to match | very close | clearly worse |
| 2880 by 1800 pixels | 87 to 148 s | 74 to 81 s | 7 to 13 s |
| Equal pixels, drawn twice | 99.96% | 46% | nearly all |
| In a page | cannot run | not tried | 25 ms a frame |

That test used a flag [visual-communication:DEC-024-outside-programs-sandbox] point 1 forbids. Path traced again without it, through the capability's own start of Chrome, the scene looks the same:

| One picture | Pixels | Time | JPEG |
|---|---|---|---|
| The page alone | 2880 by 1800 | 73 s | 0.6 MB |
| With its sides | 5632 by 1800 | 125 s | 0.9 MB |
| About a phone's | 1488 by 1800 | 41 s | 0.3 MB |

**Not shown:** a scene invented in three.js, a machine without a graphics card, Linux or a phone.

## Decision

**The designer may write a three.js scene for one page, and Chrome draws a picture of it beforehand. The picture may draw the page's title, which stays as real text, and may run past the page's sides.**

### How it works

1. The designer writes the scene's file, and a component of the piece shows it.
2. A render measures its frame and the title.
3. `pkit visual produce` has Chrome draw the picture, a JPEG, and records what it read.
4. The page shows it under the library's parts.

### 1. The designer writes the scene, and a producer has Chrome draw it

- **One file builds the scene and its camera** from what it is handed. It neither draws nor reads a clock. The producer, the capability's own program, draws it, path traced.
- **Its colours** are the brand's, by role. Others, for what no role stands for, such as wood, stay the same in every mode.
- **One flat picture, behind every part,** since path tracing cannot cut out a layer and keep its shadows.
- **Over Blender,** which repeats and cuts layers, but is a large second program. A scene that moves could keep this file, though not this look.

### 2. The scene's code reaches nothing, and the capability pins three.js

- **Chrome's own sandbox stays on,** and the scene never gets the command's rights. Where a session's sandbox stops Chrome, a person runs the command.
- **Refusing requests is not enough.** In a trial, a page still got out by WebSocket, WebTransport and WebRTC, and saved a file among the person's downloads. A content policy did not stop WebRTC.
- **So this start shuts Chrome's network,** by a proxy that does not exist, WebRTC included, and refuses downloads. No route tried then got out, and the scene still drew. A test plants a scene that tries each.
- **The producer takes back only the picture's bytes,** and keeps them only where they are a JPEG of the size asked.
- **The pin** is the version, hash and licence of each file drawing loads: three.js, its path tracer, `three-mesh-bvh`, the denoiser and its weights. One command fetches them from npm's registry, and keeps them uncommitted in the clone. Drawing fetches nothing, and stops where one is missing or changed.
- **Only whoever makes the picture** needs them, and a graphics card.
- **A new pin** raises the producer's version, so scenes' pictures turn stale.

### 3. The title is drawn in the scene, and stays in the page

- **Handed over letter by letter,** each an outline with its place and its line. The scene may move, turn and carve each.
- **Not painted.** The title names the picture that draws it, and stays a heading that is read and found. Selecting it marks where the engine laid it, not the drawn letters, which this record accepts.
- **Each language has its own picture.**
- **Checks.** The check for dropped text passes over such a title, and says so. The reviewer judges whether the drawn letters read, and match the text.

### 4. A scene runs past the page's sides, and is never cropped

- **The component gives this overhang,** and the picture is made for its frame and overhang together, at two pixels to one of the page's. At most 5632 wide, it fills windows up to 2816, and beyond lies the browser's ground.
- **The page still never grows,** and nothing scrolls sideways. A slide takes no overhang.

| | The scene | The title |
|---|---|---|
| Dark mode | its own picture, only where a brand colour it reads changes | in the picture |
| Forced colours | not shown where it draws the title | painted as text |
| PDF, SVG, print | ends at the page's edge | in the picture |
| Phone | its own picture | its own line breaks |

### 5. Full pictures are made last, and are stale by what they were made from

- **The cost.** Two languages, two modes, and a desktop and a phone make eight pictures: about 11 minutes, and 5 MB committed each time all are made.
- **Small first.** While the scene changes, a command draws it small, in about 10 s, into the clone's local folder. The full pictures wait until the look is settled. A scene in colours of its own needs half.
- **Its record compares** the scene's file, the brand's values it read, the title's letters, the frame and the overhang.
- **Nothing compares two pictures,** whose grain differs.

### 6. What is left out

- **Glass** is a brand's own colour, decided in [visual-communication:DEC-100-glass-role].
- **Movement:** a scene always has a still picture, and a later record decides how one moves.
- **For later:** a scene down a whole page or in front of the parts, and 3D figures with labels ([project-kit#2575](https://github.com/aleskalfas/project-kit/issues/2575)).
- **A new kind of software:** none to declare, since a scene's file runs in no reader's browser.

## Rationale

**The risks, and their guards:**
- **The path tracer is young,** and failed on the newest three.js. The pin holds a set that works.
- **The look was copied, not invented.** The first screen is judged beside the trial page before more is built.
- **A large scene** needed more of the card's memory than WebGPU gives unasked. The producer asks for what the card has, and a smaller one may refuse.

## Implications

- **Edits to accepted records,** made once this record is accepted. Each ends "(refinement per [visual-communication:DEC-099-made-scenes])", with the point named here.
  - **[visual-communication:DEC-001-visual-communication-discipline] point 5,** "Roles stand between structure and values", adds after the sentence on a drawing's colours: "Nor is a colour a scene's file names for what no role stands for" (point 1).
  - **DEC-001 point 8,** "Checked like everything else": "save a drawing's own colours" becomes "save a drawing's own colours and a scene's", and "holds none of the piece's words" becomes "holds none of the piece's words but a page's title, which the page keeps as text" (points 1 and 3).
  - **DEC-001 point 9,** "Making the art", adds: "It may also write a 3D scene for one page, as a three.js file" (point 1).
  - **[visual-communication:DEC-002-files-and-validation] point 8,** "No network to draw", adds: "One command fetches the pinned files of three.js before a scene is drawn, and drawing fetches nothing" (point 2).
  - **[visual-communication:DEC-004-brands-and-notations] point 8,** "Checked as drawn", adds: "A title that a picture draws is not measured" (point 3).
  - **[visual-communication:DEC-005-engine-and-plugins] point 5,** the image's bullet, adds: "A scene, a three.js file of the piece, is shown by its picture too, which may run past the page's sides by the overhang its part gives" (points 1 and 4). The text's bullet adds: "A page's title may name the picture that draws it, and is then not painted" (point 3).
  - **DEC-005 point 7,** "What a program run while preparing receives", adds: "For a title a scene draws, it adds each letter's outline, its place and its line" (point 3).
  - **DEC-006's plain terms, Decision, and point 2, "Values from the brand":** "save a drawing's own colours" becomes "save a drawing's own colours and a scene's" (point 1). In the first two, "holds none of the piece's words" becomes "holds none of the piece's words but a page's title" (point 3).
  - **DEC-006 point 1,** "Who starts it", adds: "A scene's file is the piece's own code. It never gets the command's rights: Chrome runs it in its own sandbox, its network shut" (point 2).
  - **DEC-006 point 2,** "Roles in what is written for the picture", adds: "A scene made for one page is another exception, for what no role stands for" (point 1). "None of the piece's words" adds: "The exception is a page's title, which a scene may draw from its letters' outlines, while the page keeps it as text" (point 3).
  - **DEC-006 point 3,** "Variants", adds: "A scene that draws a title has a picture for each language" (point 3). "A fixed pixel size" adds: "A scene's comes from its frame and its overhang" (point 4).
  - **DEC-006 point 5,** "What it compares", at what was read from the engine, adds: "or a title's letters" (point 5).
  - **DEC-006's Rationale,** "Why none of the piece's words", adds: "A page's title that a scene draws pays that price on purpose: it stays as text, and has a picture for each language" (point 3).
  - **DEC-006's Implications,** "The first real producer": "The change that builds one for 3D scenes" becomes "A scene made for one page is a three.js file. The change that builds a producer for 3D figures" (point 1).
  - **[visual-communication:DEC-015-viewing-step-and-reviewer] point 3,** "Each text, or run of a text, the tool dropped", adds: "A title that a picture draws is none, and the report names it so" (point 3).
  - **[visual-communication:DEC-020-html-page-drawing] point 4,** "A page shrinks and never grows", adds: "A scene's picture may run past the page's sides, clipped to the window, and in print to the page" (point 4).
  - **DEC-020 point 6,** "Ink", adds: "It passes over a title that a picture draws" (point 3).
  - **[visual-communication:DEC-023-html-page-modes] point 7,** "Under forced colours", adds: "A scene's picture that draws a title is not shown, and the title is painted" (points 3 and 4).
  - **DEC-024 point 8,** "No host for what it is handed", adds: "A scene is code of the piece's, so the start that draws one also shuts Chrome's network and refuses downloads" (point 2).
  - **DEC-024's Implications,** "The first real producer": "as does the one for 3D scenes" becomes "as does the one that draws a page's scene, and the one for 3D figures" (point 1).
  - **[visual-communication:DEC-025-picture-files] point 2,** "A bare name's shape", adds: "In a piece it may also name a scene's file, with the extension `js`" (point 1).
  - **DEC-025 point 6,** "The same file", adds: "A scene's picture fills its frame and its overhang together" (point 4).
  - **[visual-communication:DEC-030-design-agents] point 2,** "What it makes", adds: "It may write a scene for one page, looks at it small first, and has its pictures made so too" (points 1 and 5).
  - **DEC-030 point 6,** "What records leave to a reviewer's reading of a drawing", adds: "A title a scene draws is no such word: the reviewer judges whether it reads, and whether it matches the page's text" (point 3).
  - **[visual-communication:DEC-037-text-the-page-hides] point 1,** "What is named", adds: "A title that a picture draws is not named" (point 3).
  - **[visual-communication:DEC-096-finish-and-wishes] point 4:** "A finish neither the engine nor a drawing can draw" becomes "A finish that neither the engine, a drawing nor a scene can draw" (point 1).
  - **[visual-communication:DEC-097-svg-drawings] point 4,** "Made on purpose", adds: "The same command makes a scene's picture, which Chrome draws on the graphics card, in a start of its own" (points 1 and 2).
- **Read, and left as they stand:** DEC-001 point 2, DEC-024 point 3, [visual-communication:DEC-022-web-site-and-parts] point 1, [visual-communication:DEC-031-html-page-backdrop], and [visual-communication:DEC-033-structure-for-readers] points 4 and 5. So are DEC-097's limits, such as "Lettered titles, for now" and "never cropped", which bind drawings. The component gives the overhang, so no renderer adds to a page. The title keeps its heading, and the content gives the scene's picture empty text where it shows no more than the title says.
- **The seam's version rises once** (DEC-005 point 8), for the overhang and a title that names its picture.
- **The next Task builds it** on one first screen, with the capability's pages and a `minor` changeset. Before it closes, a person looks once in a window wider than the page, which the viewing step does not show.
- **Revisit this record** if the path tracer stops being kept up, a scene must be made on a machine with no graphics card, or windows wider than 2816 pixels matter.
