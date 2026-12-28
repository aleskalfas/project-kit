---
id: DEC-022
title: A web page is looked at in a real browser before a person sees it
status: proposed
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a bicycle repair shop wants a page where customers see how far their repair is. The web page of good practice asks "what must the person see first?", and the building agent's short design answers: how far the repair is. Before the shop's owner sees the page, one command opens it in a real browser at three sizes and presses every button, and every link that stays on the page. It says that the bicycle's frame number runs off the side of a phone, and saves pictures. The agent mends that, looks at the pictures, and only then hands the page over. Where no browser can run, the agent says "not looked at", and never that all is well.

## Context

In project-kit, a person was the first to find lists that ran together and a page that could not be used on a phone. Every check and review had passed (project-kit#4230).

visual-communication opens only its own renderer's files. Its record on outside programs set safeguards for a browser, and found that Chrome cannot run inside the sandbox a harness gives a session on a Mac ([visual-communication:DEC-024-outside-programs-sandbox]).

## Decision

**One command of software-engineering's opens a page file in the browser already on the machine, at three sizes, presses every button and every link that stays on the page, reports plain faults and saves pictures. The builder ([software-engineering:DEC-006-development-process] point 1) runs it and looks at the pictures before a person sees the page, and the change says whether that was done. A piece's short design answers the questions that the pages of good practice ask.**

### 1. One command, for page files

- **What it opens:** an HTML file of the project, one that a program wrote among them.
- **The page's files:** the command reads them itself and hands them to the browser under an invented address. The page gets what lies in its own folder, or in a wider one inside the project that the caller names. Nothing outside that folder is handed over, even through a link inside it.
- **When it is run:** on each change to what a person sees or does on a page, and again after the last edit.
- **Left out at first:** a page that needs a server, which is reported as not looked at.

### 2. What it does and reports

- **Three sizes,** in pixels: 360 by 740, a narrow phone; 780 by 340, a phone held sideways; and 1200 by 800, a computer. On the first two a finger presses, and on the third a mouse.
- **Every visible button, and every link whose address differs from the page's own only after the `#`,** once at each size, each on a freshly opened page. A button is what a screen reader calls one, and a part that folds open counts too. Of several links to one address it presses the first, and checks that nothing lies over the others. The builder may leave one out by name, for a reason the report shows.
- **It fails on:**
  - text that runs off the left or right side, save in a box that scrolls sideways, such as a wide table
  - a page that a phone would shrink to fit, so that its text is tiny
  - an error in a script, while loading or after a press
  - a button or such a link that something else lies over
  - a file of the project's that the page asks for and cannot have
- **It also lists,** without failing:
  - each press that only scrolled the page, or changed nothing
  - each button or such a link it did not press, such as one that appears only after another press
  - how many other links and how many fields the page has, since it tries none of them
  - each outside address the page asked for, saying that the page was seen without those files
- **Pictures an agent can read:** at each size, the whole page, and the window after each press, save one that only scrolled or changed nothing. They stay in the agent workspace.

### 3. Which browser, and how it is held

- **A browser of Chrome's engine that the machine already has.** The command installs none. It starts it with an empty throwaway profile, never the person's own, and ends no process but that one.
- **DEC-024's safeguards hold here too:**
  - The browser's own sandbox stays on. No option weakens it, and none is one its maker marks unsafe.
  - It is driven over a pipe, never a port that other programs could reach.
  - Nothing is let out of the session's sandbox: the command names no exclusion, and an agent never goes around it.
- **The page reaches no network,** by two holds together:
  - *Each request is refused and named,* in every tab, window and worker (a script that runs beside the page).
  - *The browser itself has no way out.* All its traffic is sent to an address where nothing can answer, and it makes no direct connection, as a video call does. This holds what the first does not see, such as a WebSocket, a connection that a page keeps open.
- **Tests hold both.**

### 4. What is left to eyes

- **The command misses** lists that run together, a mark that covers what it points at, and an empty place where something should be.
- **The agent opens every picture,** looks for these, reads which presses changed nothing, and checks that a phone's first screen shows what the person came for. It mends what it finds and runs the command again.
- **The person judges** whether it makes sense, looks right and is what they wanted, and how it works on their own phone.

### 5. The person is told either way

- **The description says it:** a change to what a person sees on a web page was looked at, or was not, and why. The `code-reviewer` blocks a description that says neither, as it blocks one that reports no run of its tests ([software-engineering:DEC-006-development-process] point 8). The case is clear where the diff touches a page's HTML, styles or script that draws, or what a program writes into a page. Otherwise the finding is advisory.
- **No merge waits for the look itself.** "Not looked at", with its reason, is enough.
- **Where the browser cannot run,** the command stops, says why, and never counts as passed. The builder's hand-off asks whoever started it to look, or to tell the person before they open the page.

### 6. One file, and no copies

- **The code that drives the browser** is one file of software-engineering's. visual-communication keeps its own, bound up with its renderer. Neither capability needs the other.
- **So two texts hold the safeguards,** and a fault in one must be looked for in the other.
- **A shared place** is decided once another shipped capability needs this code, or once the same mend has been made in both files.

### 7. A short design answers what the pages of good practice ask

A page of good practice may ask questions, such as "what shows while it loads?". The short design of a piece answers each question of every page that binds on its files. "Does not apply", with the reason, is an answer. A question with none is an advisory finding. What matters on a web page alone, such as what the person must see first, is asked on the web page of good practice.

## Rationale

**What a trial showed,** with Chrome 159 on one Mac, on 28 and 29 December 2026:
- **Refusing requests is not enough.** With only the first tab held, a new window, a WebSocket, a shared worker and a direct connection each reached a listener. With both holds, none did.
- **A page may steer by links alone.** The product-development page tried had 36 links, all staying on the page, and at most one button.

**Why every one.** A tool that picks the "main" buttons and links guesses in silence, and a builder's list can forget one.

**Why an unanswered question does not block.** A block would be met by filling in a form.

**Set aside:** a browser downloaded for this, which someone must keep up to date, and Safari or Firefox, which need drivers of their own.

**The cost.**
- A press takes one to four seconds. The page with 36 links, to 20 addresses, took 2 minutes 21 seconds with every link pressed, and gave 104 pictures beside those of the whole page. With one press for each address, both should fall by nearly half. A long page with 74 such links and 16 buttons took 12 minutes, mostly on links that only scroll.
- A link to another page is not tried.
- The network is held only against the ways out that were tried, and a later browser may open a new one. A direct connection is stopped, but not named.
- A page may work here and fail when a person opens its file by a double click, since a browser then refuses some scripts.
- An iPhone's own browser is not tried, and Chrome writes a little outside its throwaway profile (DEC-024, Context).

## Implications

- **Edits to accepted records,** made in this change once a person accepts this one. Each only adds words, and ends with *(refinement per [software-engineering:DEC-022-page-looked-at-in-browser])*:
  - **DEC-006 point 4,** at the end of its bullet "The short design": *It also answers each question that a page of good practice binding on the piece's files asks.*
  - **DEC-006 point 8,** a new last item among what blocks: *a change to what a person sees on a web page, with a description that says neither that the page was looked at in a real browser, nor that it was not, and why.*
  - **DEC-006 point 8,** in its bullet "A judgement resolves to advisory", the first sentence becomes: *Whether a criterion names a behaviour, and whether a diff changes one or changes what a person sees on a web page, are judgements.*
  - **[software-engineering:DEC-007-page-of-good-practice] point 1,** a new bullet after "Each line is marked": *__A page may also ask questions,__ in a section of their own, which the short design of a piece answers. A question is no rule, so it carries no mark and no name in brackets. It enters as an advisory line does.*
- **The builder is told in this change.** The software-engineer's definition reports whether the page was looked at, or why not. Until project-kit#4243 lands, "no command yet" is a reason. A changeset says the review gate gets stricter.
- **Work that builds on this:** the command, with a test for each planted fault (project-kit#4243), and the web page's questions (project-kit#4242).
- **The README** lists this record. **No migration:** no file a project owns changes.
