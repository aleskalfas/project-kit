---
id: DEC-022
title: A web page is looked at in a real browser before a person sees it
status: proposed
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a bicycle repair shop wants a page where customers see how far their repair is. Most open it on a phone. An agent builds the page, and before the shop's owner sees it, the agent opens it in a real browser at three sizes: a phone, a phone held sideways and a computer. One command does this. It presses "Show the steps" as a finger would, and says that the bicycle's frame number runs off the side of the phone and that the button raised an error. It also saves pictures. The agent mends both faults, looks at the pictures, and only then hands the page over. The owner judges whether it says the right things and looks right. Where no browser can run, the agent says "not looked at", and never that all is well.

## Context

A test can pass on a page nobody has looked at. In project-kit, a person was the first to find lists that ran together and a page that could not be used on a phone. Every check and review had passed (project-kit#4230).

visual-communication opens pages in a browser already, but only the files its own renderer writes. Its record on outside programs found that Chrome cannot run inside the sandbox a harness gives a session on a Mac, and set the safeguards for running it ([visual-communication:DEC-024-outside-programs-sandbox]).

## Decision

**software-engineering has one command that opens a page file in the browser already on the machine, at three sizes. It presses the buttons it is told to, reports plain faults and saves pictures. Whoever builds a page runs it and looks at the pictures before a person sees the page, or says that the page was not looked at.**

*The builder* is whoever builds the piece of work ([software-engineering:DEC-006-development-process] point 1).

### 1. One command, for page files

- **What it opens:** an HTML file of the project, with the styles, scripts, pictures and fonts that lie in its folder or below. A page that a program writes is opened as the program wrote it.
- **When it is run:** on each change to what a person sees or does on such a page, and again after the last edit to it.
- **What is left out at first:** a page that needs a server, parts that cover each other, and things too small to press. A page that needs a server is reported as not looked at. Each may be added later.

### 2. What it does and reports

- **Three sizes,** in pixels: 360 by 740, a narrow phone; 780 by 340, a phone held sideways; and 1200 by 800, a computer. On the first two a finger points, and on the third a mouse.
- **The buttons it is told to press.** The builder gives each main button by the words on it, such as "Show the steps". The command finds the button by that name, as a screen reader would, and guesses at none. At each size it presses each one once, on a freshly loaded page. Where several share the name, it presses the first and says how many there are.
- **It fails on:**
  - text that runs off the left or right side, unless it stands in a box that scrolls sideways by itself, such as a wide table
  - a page that a phone would shrink to fit, so that its text is tiny
  - an error in a script, while loading or after a press
  - a button it was told to press that is missing, or that something else lies over
- **It also tells,** without failing: each button it was not told to press, and each thing the page asked for and did not get, since the pictures may then differ from the real page.
- **Pictures:** at each size, the page as it opens, the whole page, and the window after each press. They go into the agent workspace and are never committed.

### 3. Which browser, and how it is held

- **A browser of Chrome's engine that the machine already has.** The command installs none, needs no package, and starts it with an empty throwaway profile, so it never meets the person's tabs or sign-ins.
- **DEC-024's safeguards hold here too:**
  - The browser's own sandbox stays on, and no flag weakens it.
  - It is driven over a pipe, never over a port that other programs could reach.
  - The page reaches no network. Beyond what point 1 lets it load, every request is refused and named, a file outside its folder among them. DEC-024 lets a page read only its own file. Here its folder is added, since a page's styles and scripts usually lie beside it.
  - Nothing is let out of the session's sandbox. The command asks for no exclusion and names none, and an agent never goes around the sandbox.
- **It ends what it started,** and no other process.

### 4. What the agent looks at, and what is the person's

- **The agent opens every picture** and looks for faults that need no taste to see:
  - words that are cut, overlap or run together, such as list items that read as one sentence
  - something that hides what it points at
  - an empty place where something should be
  - a press after which nothing seems to have happened
  - what the person came for missing from a phone's first screen
- **It mends those** and runs the command again. It changes nothing for taste, and passes such a remark on to the person.
- **The person judges** whether the words make sense to them, whether it looks right, whether it is what they wanted, and how it works on their own phone.
- **The builder reports it** in the change's description: the sizes, the buttons pressed, what was mended, and what is left for the person.

### 5. Where no browser can run

- **The command stops and says why,** and never counts as passed. It names a sandbox where one stopped the browser.
- **The builder writes "not looked at", with the reason,** in the description and in its hand-off, so the person hears it before they open the page.
- **Someone else can look:**
  - a build pipeline, where the project sets one up: it draws the pushed commit and keeps the pictures, with no secret and a token that only reads
  - a person, by running the command in their own terminal
  - whoever started the builder, where no sandbox holds their session
- **No merge waits for it.** A gate would stop every page wherever no browser can run.

### 6. The code that drives the browser is one text

- **It stands in a file of its own,** which finds, starts, speaks to and ends the browser, and knows nothing of what is checked on a page.
- **Each capability that needs this file ships the same one, word for word.** A project may install one capability without another, so neither can use the other's code. Where the copies are written, a test fails once they differ, so a fault in a safeguard is mended in all of them.
- **The check for copied code** would fail on such a copy ([software-engineering:DEC-012-copy-findings-by-origin]). The file carries that check's exception, with this reason. Nobody rewrites the code only to get past the check.
- **visual-communication keeps its own code,** which is bound up with its renderer's files. Neither capability needs the other.

### 7. A short design answers what the pages of good practice ask

A page of good practice may name questions, such as "what shows while it loads, and when it fails?". The short design of a piece answers each question of every page that binds on its files. "Does not apply", with the reason, is an answer. For a web page it also names the main buttons and what the person must see first, such as how far the repair is, since the command and the agent need both.

## Rationale

**Why in software-engineering.** Looking at a page is part of building it, as running its tests is. visual-communication's command reads only its own files, and a project that builds web pages may not have it.

**Why Chrome's engine, already installed.** Many computers have such a browser, and what it shows is close to what the person will see. A small trial on 28 December 2026 drove an installed Chrome 159 on a Mac over a pipe with Python's standard library alone. It set the three sizes and touch, pressed buttons by name, and caught errors in scripts. It told an off-side text, a shrunk page and a covered button from a sound page. A listener on the same machine heard nothing from the page. Each size took under two seconds. Two other ways were set aside:
- **A browser downloaded for this,** as the Playwright package does, is a large download that someone must keep up to date.
- **Safari or Firefox** would each need a driver of its own.

**Why the builder names the buttons.** A tool that picks "main" buttons by size or colour would guess wrong in silence. A mark in the page would put test words into it. Named by their words, they are what a customer reads, and the list of buttons not pressed shows a forgotten one.

**Why the same file twice, and no shared place.** Written anew each time, the safeguards would have to be mended in each. A shared place needs an architecture record of its own, since one capability has no way to use another's code today.

**The cost.**
- On each change to a page, the builder runs the command and opens at least six pictures, and more for each button pressed.
- An iPhone's own browser is not tried, so the person's phone may still show something else.
- Chrome writes a little outside its throwaway profile, such as its crash settings in the person's Chrome folder (DEC-024, Context).
- Where a sandbox holds the builder on a Mac, someone else must look.

## Implications

- **Edits to accepted records,** made once a person accepts this one. Each only adds words, and takes *(refinement per [software-engineering:DEC-022-page-looked-at-in-browser])*:
  - **DEC-006 point 4,** at the end of its bullet "The short design": *It also answers each question that a page of good practice binding on the piece's files asks, "does not apply", with the reason, being an answer. For a web page it also names the main buttons and what the person must see first.*
  - **DEC-006 point 7,** a new last bullet: *__Looked at before a person sees it.__ A piece that changes what a person sees or does on a web page is opened in a real browser, its plain faults are mended and its pictures looked at before the page is handed to a person, or the description says that it was not looked at, and why.*
  - **[software-engineering:DEC-007-page-of-good-practice] point 1,** a new last bullet: *__A page may also name questions__ that the short design of a piece answers, each in words a person could ask. A question carries no mark, and enters as an advisory line does.*
  - **[software-engineering:DEC-003-purpose],** its list of how each part works: *A web page is looked at in a real browser before a person sees it, or reported as not looked at ([software-engineering:DEC-022-page-looked-at-in-browser]).*
- **DEC-024 stands as it is.** It binds visual-communication's own programs.
- **Work that builds on this:** the command with its tests, one planted fault of each kind among them (project-kit#4243); the questions on the web frontend's page (project-kit#4239); and the software-engineer's definition (project-kit#4242, project-kit#4243).
- **The README** lists this record.
- **No migration:** no file a project owns changes.
