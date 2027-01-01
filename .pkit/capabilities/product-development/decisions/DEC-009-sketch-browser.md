---
id: DEC-009
title: The sketch check opens a page in a browser a person already has, and installs none
status: accepted
date: 2026-12-23
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** before a sketch is saved, the check opens it in a browser, goes through its states, measures what the sketching records say must hold, and takes pictures for the sketcher and the guide to look at. It uses a browser already on the person's machine, Chrome or one built on the same engine, such as Edge or Brave, in the background, with an empty throwaway profile, so it never meets the person's tabs or sign-ins. It downloads nothing, and the page reaches no network. Where no such browser works on the machine, the check reads the page's text alone and says so.

Say a sketcher saves a panel whose dial is too small to read. The check opens the page, finds the dial's numbers at 7 units where 13 are asked, names the part and the size, and refuses the save. The sketcher draws a smaller dial with fewer, larger numbers, and saves again.

## Context

- **What must be decided.** [product-development:DEC-007-sketching-elements] point 8 has the check open a page in a browser the command can drive, and leaves which browser and driver to a record. [product-development:DEC-008-element-views] leaves to it, too, how lettering is measured in its most squeezed direction, how the check knows that a movement has ended, and how a view is opened by itself.
- **The person's word,** on 2026-12-23: the Chrome already on the computer, not a browser the methodology downloads and keeps up to date. They then asked about people who do not use Chrome.
- **Why a record of the capability's.** It decides what the capability does in every project that installs it, which an architecture record of the project that ships it never reaches ([COR-025](../../../decisions/core/COR-025-adr-decision-space.md)).
- **A way that works already.** visual-communication draws its pages through the installed Chrome or Chromium, driven over a pipe with Python's standard library, its sandbox on and its profile thrown away ([visual-communication:DEC-020-html-page-drawing] point 7, [visual-communication:DEC-024-outside-programs-sandbox]). That capability may not be installed where this one is, and its code reads its own page form.
- **What was measured there.** A session's OS sandbox may refuse the browser its start, or stop it seconds after. Chrome wrote a crash database's settings in the person's own Chrome folder and a lock in the system's temporary folder, and reached two of its maker's hosts despite its flags (DEC-024's Context).
- **What a rehearsal showed, and did not.** Some 100 lines of JavaScript opened the dial of DEC-008's rehearsal and measured it over the same protocol, in Playwright's build and over a port. They caught the panel a person had found hard to read, and passed two street scenes nobody had found fault with. They measured by area. A trial on 2026-12-23, in the installed Chrome on a Mac over a pipe, then tried what that rehearsal had not. Lettering squeezed on one side, skewed, and HTML in a turned and squeezed drawing were each measured right, also on a page whose script lied about its measures. Movement with an end was set to it, and a script's own was seen to stop. A page that tried eight ways out, a peer connection among them, reached a listener on the same machine by each with no protection, by a socket and the peer connection with requests refused alone, and by none once the browser was started with no way out.

## Decision

**One module of the capability finds a browser of Chrome's engine on the machine, starts it over a pipe with a throwaway profile and its own sandbox on, opens one page, reads and pictures it state by state, and ends it. The check, the save, the opening of a view by itself and the command that writes pictures all go through it. It installs no browser, and a page it opens reaches nothing outside itself. Where no browser works, the page's text alone is checked, and that is said.**

### 1. Which browser

- **The first found of a list the capability keeps:** Chrome, Chromium, Edge, Brave and others built on Chrome's engine, which speak the same protocol. Chrome alone was tried so far. Each is looked for where it installs itself, then by the names it goes by on the path. So a person needs no Chrome, and sets nothing. It need not be the browser they use: the check runs beside it, and they open their sketches in any.
- **Each is trusted by its reading, not its name.** One counts only where it reads the check's own page rightly (point 7). Where it does not, the next found is tried.
- **Where none is found,** as on a machine with Safari or Firefox alone, the check reads the text alone and names the browsers that would let it open the page, so the person may install one.
- **No setting names a program.** No flag, setting or environment variable of the capability's names a program to start. The check starts it with no prompt, and on a Mac it may do so outside the session's sandbox (point 2), while the project's configuration is a file an agent can write. Which browsers a machine has is each person's, not the project's, so a project's setting would be wrong for some of its people.
- **None is installed or pinned.** Two machines may measure a hair apart, so each limit has a small allowance, kept beside it.
- **The pipe needs macOS or Linux.** On another system the check reads the text alone.

### 2. How it is driven

- **Over a pipe,** by the browser's own debugging protocol, never over a port, which any process of the machine could reach. The driver is Python's standard library: no package and no driver program.
- **A start of its own,** headless, in a process group of its own, with a profile in a throwaway folder under product-development's folder of the agent workspace, removed whenever the command ends, and otherwise by a later run, once the command that made it has ended. It never joins a browser the person has open, and reads no tab, cookie or sign-in.
- **Its own sandbox stays on.** No flag turns off or weakens it, and none lets a page read a file beside its own.
- **Which sandbox holds it.** Where the session's sandbox holds the command, it holds the browser too, and may stop it. Where the permission model runs `pkit` outside that sandbox, as it may on a Mac, the browser runs outside too, and its own sandbox is the only one around the page. The capability asks for no such exclusion and rests nothing on one.
- **Bounded.** The start, each call, the close and the whole run have a limit, the last kept under the time a harness gives one command, since the save holds the product's lock while the check runs (DEC-007 point 8). A browser that hangs is ended by its process group, and no other process is. Past the whole run's limit, the save is refused, naming the states not reached and saying that fewer states would fit.
- **Settings held still.** The window's size, a scale of 1, a light colour scheme and no preference for less movement are set, the scale by the browser's own flag, since an emulated one rounds HTML text. The machine's fonts may still change a measure.
- **Never in validation.** `pkit validate` starts no browser.

### 3. What a page may reach

- **Nothing but itself, held three ways.** The page opened is a copy of what the save would write, the policy first, or, for a picture with the evidence or the origin, the page a command built, its own policy first (refinement per [product-development:DEC-018-layers-of-a-sketch]). The browser is started so that it resolves no name and reaches no address, the machine's own included. And the module refuses, and names as a finding, each request but the first load of the page's own file and `data:` addresses.
- **Every window, frame and worker is held before it runs.** A new window is closed and is a finding. So are a download, a reload, and any move of the page, `about:blank` included.
- **Shown by a test, not assumed:** a planted page tries a fetch, a socket, a peer connection, a name lookup, a new window and a reload, against a listener on the machine, which must hear nothing.
- **A page's messages are data.** What it writes to the console or shows in a dialog is reported as text, never followed. A dialog is closed unanswered.

### 4. When a state is ready to be measured

- **Each state in turn,** the page's as it loads, then each the page declares, then each that a view on it declares, at any depth. A view's state is set by naming it on the part that holds the view. Each starts from the page freshly loaded, every other view at its start, the outline hidden. States are not tried in combination, and the report says so.
- **A first reading** is taken once the state is set and the page has painted.
- **Listed movement is not waited for.** Each movement the browser lists with an end is set to its end. Each that repeats without end is set to its start and held. The check asks again until the browser lists no new one.
- **What a script moves by itself,** or SVG's own animation, is not listed. So the check takes pictures until two, a second apart, are alike, for ten seconds at most. Where they never are, the state is measured by its first reading, which is where it starts (DEC-008 point 4), and the report says so.
- **Then the picture,** and the measures, of the same moment.

### 5. How things are measured

- **In the drawing's units.** Each element's place on the page is a matrix from its own units to the drawing's, which the browser gives. So neither the window nor the scale changes a measure.
- **Lettering in the direction it is squeezed most:** its size times the smaller of the two factors by which the matrix stretches a length, over all directions. **A flat view's size in the direction it is squeezed least:** the larger. For one that is only scaled and turned, the two are the same.
- **Tilted** is a view whose two factors differ by more than a hundredth of the larger. Unless it says it is flat, that is a finding, whatever set it.
- **HTML inside a drawing** has no such matrix, so its factors are read from the four corners the protocol gives for its box, never from the upright box around it, against its size as laid out.
- **Each run of text is measured at the element that directly holds it.** A text told to fit a length by squeezing its letters counts that squeeze. Lettering drawn as shapes, or inside a picture, is not found.
- **Only what is seen counts.** A thing is not seen where it or what holds it is not displayed, is hidden, is wholly transparent, or has neither width nor height. A level line has a width, so it is seen. A part, or an annotation the request asks for, that is seen in no state is a finding.
- **The reads run apart from the page's scripts,** in a world of their own that the protocol gives, so nothing a page redefines changes a measure.
- **The limits** are the records' and stand in one place of the capability, which the check, the README and the sketcher's instructions read.

### 6. A view opened by itself

- **On an empty page,** with the policy, each of two copies stands in a part of its own, at the size it was drawn, apart from the other, beside a few plain elements of the check's own. The module names the states on the first copy's part, and the second stays at its start.
- **What it looks for:** an error raised; a state in which the first copy draws nothing, where the picture with it and the picture with it hidden are the same; and a change to the markup outside the first copy, or to the look of the plain elements. It first watches the page for as long with no state named, and what changes then by itself is not counted.
- **What it does not claim.** A name a view adds to the page's window, a fault only a click or a drag brings out, and one that shows only later or on a page of a certain kind are not found.

### 7. When no browser works, and when one stops

- **Each start first opens a page of the check's own,** planted with lettering too small, a view squeezed on one side, a part of no size, a movement without end and a request to refuse. Only once the check has named each does it open the sketch.
- **No browser that works here:** none is found, or for each one found it does not start, or the check's own page does not open or is misread. The check then holds the text's findings alone. It says that the page was not opened and why, the save records that, and the guide says so when it shows the sketch.
- **A sandbox is named, never worked around.** Where the browser's own words show that a sandbox stopped it, or that it was run as root, the check says so. It never names an exclusion from the sandbox or the harness's way out of it, and an agent uses neither.
- **One that stops, or hangs, on the sketch,** after reading its own page, is a finding, and the save is refused. Where its words show that a sandbox stopped it, it counts as no browser that works.
- **A saved page may be looked at later.** The command that writes pictures of a saved sketch or view (DEC-008 point 8) also reports what the check then finds. It writes nothing on the sketch, which still says that its save did not open it, since that is what happened.

### 8. Where the module lives

- **In product-development,** as the one module of the capability that starts a browser. It knows pages, states, parts and views, and nothing of visual-communication's.
- **Written apart from its use:** starting, asking and ending the browser stand in one file that names nothing of a sketch, and what is asked of a sketch in another. So the first may move to a place both capabilities share, should a third user, or a fault found in both, call for it.

## Rationale

**Why a browser the person already has.** Most machines hold one of the list, and the check then sees nearly what the person will see. A browser the methodology kept would be a large download on each machine, with a version to raise at each security release, for a check whose limits are far coarser than what two versions differ by.

**Why no driver package.** A package such as Playwright brings its own browsers, or a match between its version and the browser's. The check needs a dozen calls of a protocol visual-communication has relied on over the same pipe.

**Why the check opens a page of its own first.** No browser is pinned, so an update may break a read, and a sandbox may stop a browser seconds after its start. A page whose faults are known tells both apart from a fault of the sketch.

**Why refuse the save when a page stops the browser, and not when no browser works.** The first is about the page. The second is about the machine: refusing would leave a person with no sketch at all, for no fault of the drawing. The cost accepted: until a browser works there again, small lettering is not caught, and each sketch says that it was not opened.

**Why movement is set to its end, not waited for.** What must be measured is how a state looks once its movement is over, and the browser can put it there at once. A pause long enough for the slowest sketch would slow every other, and one too short measures a dial half turned.

### Alternatives considered

- **A browser downloaded and pinned.** Not taken: the person chose otherwise, for the reasons above.
- **A browser the project names in its configuration,** as visual-communication's does. Not taken now, for point 1's reason. One of the listed browsers to try first could be named without that risk, and is added once a person needs it.
- **Safari and Firefox too.** Not taken: each speaks another protocol, so each needs a driver of its own, and measures a page by another engine. The cost accepted: a person with neither Chrome nor a browser of its engine has their sketches checked by the text alone, until they install one.
- **Reading sizes from the page's text, with no browser.** Not taken as a replacement: style, script and states decide the size. It stays what is done where no browser works.
- **One module shared by both capabilities now.** Not taken: it needs a record for a shared home, a new shipped folder, and visual-communication's module, some 2,400 lines, split first. The cost accepted: two modules hold the same start and end of a browser, some two hundred lines, and a fault found in one must be looked for in the other.
- **Importing visual-communication's module.** Not taken: a project may install one capability without the other.

## Implications

- **It lands no earlier than [product-development:DEC-008-element-views],** whose three questions it answers.
- **The build holds by tests what the trial showed,** on macOS and on the project's Linux pipeline: the most squeezed direction, HTML in a drawing, movement, and that a page reaches nothing. Where one does not hold, the build stops, and this record is corrected first.
- **The check, the save and the command that writes pictures** use the module. The README says which browsers count, what a page is refused, and what a sketch "not opened" means.
- **Tests:** the start, the limits and the end against a small program that stands in for a browser, as project-kit's tests already have; the measures and the refusals against pages with planted faults in a real one, skipped with a stated reason where none can start.
- **The sketcher's deny** (DEC-007 point 10) needs no change: its shell runs the check and the save, and these start the browser.
- **Edits to accepted records,** made once this record is accepted:
  - [product-development:DEC-007-sketching-elements]:
    - point 8, "Which browser and driver it uses is decided by the architecture record that realises the check, before it is built." becomes "[product-development:DEC-009-sketch-browser] decides which browser and driver it uses.";
    - point 8, "Where no browser is installed, it says that it read the text alone." becomes "Where none is installed, or none works there ([product-development:DEC-009-sketch-browser] point 7), it says that it read the text alone, and why.";
    - the rationale, "a version saved where no browser was installed says that it was not opened" becomes "a version saved where no browser was installed, or none worked, says that it was not opened";
    - the Implications, "**An architecture record** decides which browser and driver the check uses, before the check is built." becomes "**[product-development:DEC-009-sketch-browser]** decides which browser and driver the check uses."
  - [product-development:DEC-008-element-views]:
    - point 8, "**Where no browser is installed,** the last group is not held." becomes "**Where no browser is installed, or none works there,** the last group is not held.";
    - the Implications, "**For the architecture record on the browser:**" becomes "**For [product-development:DEC-009-sketch-browser]:**".
