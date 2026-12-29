---
id: DEC-022
title: A web page is looked at in a real browser before a person sees it
status: proposed
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a bicycle repair shop wants a page that shows how far each repair is. Before the owner sees it, one command opens it in a real browser at three sizes, presses every button and saves pictures. It reports a number that runs off a phone's side. The building agent mends that, looks at the pictures and hands the page over. Where the page needs a server, a program that hands out pages, the agent runs it on made-up repairs, since "Cancel repair" cancels one. Where no browser runs, the agent says "not looked at".

## Context

In project-kit, every check and review passed, and a person then found lists that ran together and a page no phone could use (project-kit#4230).

visual-communication opens only its own renderer's files. Its record on outside programs found that on a Mac, Chrome could not run in a stand-in for the sandbox of a harness, the program that runs an agent ([visual-communication:DEC-024-outside-programs-sandbox]).

## Decision

**One command of software-engineering's opens a page file or, as a second step, a page the project's own server hands out, in the browser already on the machine, at three sizes. It presses every button and every link that stays on the page, reports plain faults and saves pictures. Where a server's data is not promised to be throwaway, it only takes pictures. The builder ([software-engineering:DEC-006-development-process] point 1) runs it and looks at the pictures before a person sees the page, and the change says which: looked at, pictures only, or not looked at. A piece's short design answers what the pages of good practice ask, the standards builder and reviewers read ([software-engineering:DEC-007-page-of-good-practice]).**

### 1. One command, built in two steps

- **First, page files:** an HTML file of the project, even one a program wrote. The command hands the browser, under an invented address, only what lies in the page's folder, or in a wider project folder the caller names, and follows no link out.
- **Then, a server's pages** (point 4).
- **It is run** on each change to what a person sees or does on a page, and after the last edit.

### 2. What it does and reports

- **Three sizes:** 360 by 740 pixels, a narrow phone; 780 by 340, a phone held sideways; and 1200 by 800, a computer. A finger presses on the first two, a mouse on the third.
- **Every visible button, and every link whose address differs from the page's own only after the `#`,** once at each size, on a freshly opened page. A button is what a screen reader calls one, or a part that folds open. Of several links to one address it presses the first, and checks that nothing covers the others. The builder may leave one out by name, for a reason the report shows.
- **It fails on:**
  - text that runs off the left or right side, save in a box that scrolls sideways
  - a page that a phone would shrink to fit
  - an error in a script, on loading or after a press
  - a button or such a link that something covers
  - a file of the project's that the page asks for and cannot have
- **It also lists,** without failing:
  - each press that only scrolled, or changed nothing
  - each button or such a link not pressed, as one only another press shows
  - how many other links and fields the page has, all untried
  - each outside address asked for, without which the page was seen
- **Pictures an agent can read:** at each size, the whole page, and the window after each press that changed more than the scroll. They stay in the agent workspace.

### 3. Which browser, and what holds it

- **A browser of Chrome's engine that the machine already has.** The command installs none, gives it an empty throwaway profile, never the person's own, and ends no other process.
- **The rules of [visual-communication:DEC-024-outside-programs-sandbox] bind here too:**
  - The browser's own sandbox stays on, with no option that weakens it or that its maker marks unsafe.
  - The browser is driven over a pipe, a private channel between two programs, never a port, a numbered door other programs can reach.
  - Nothing is let out of the session's sandbox: the command names no exclusion, and an agent never goes around it.
- **The page reaches no network,** by two safeguards, both held by tests:
  - *Each request is refused and named,* in every tab, window and background script, save those the command answers.
  - *The browser itself has no way out.* All its traffic goes where nothing can answer, and it makes no direct connection, as a video call does. This stops what the first misses, such as a WebSocket, a live connection that stays open.

### 4. A page the project's own server hands out

- **The builder starts and stops the server,** never the command, and serves the built page where the project can, since a development server keeps its own live connection.
- **The caller names the page's address,** plain `http` at `localhost`, `127.0.0.1` or `::1`, all this machine, and any other port it needs, such as its data's. All else is refused and named, even a redirect elsewhere.
- **The command asks each named port itself,** and hands each answer to the browser under its own address. Point 3's safeguards stay.
- **An empty app fails.** Where a page, even a page file, asks a port of this machine that nobody named or that does not answer, or opens a live connection there, which is not carried, the command fails and names it.
- **It presses only on the caller's promise** that the server's data is throwaway and that it sends nothing real, such as mail. An agent gives it only for a server it started itself, on data it made for this look, with no real key for an outside service. The report names where that data lies.
- **Without the promise, it only takes pictures,** and refuses and lists each request that does more than read. An agent never opens a page on real people's data, even for pictures.
- **With the promise, it presses as on a file.** All three whole-page pictures come first, since a press changes the data. The builder leaves out by name a button that ends the sign-in or empties the data, or the report says at which sizes buttons went unpressed.
- **It also fails** where the server breaks (an answer of 500 and above), or a script, style, font or picture from it is missing.
- **A sign-in, or data to show:** the builder makes up rows and a user in the throwaway data and signs in as that user, never as a person. It passes the cookie, the text that tells a server who signed in, in a file, and the report never shows it. Where that user cannot sign in without an outside service, the page is not looked at, and the builder adds no way round.
- **Where the page answers with an error, or ends at another address,** such as a sign-in page, the command stops, names it and fails. What the builder cannot mend, it reports as "not looked at", and why.

### 5. What is left to eyes

- **The agent opens every picture** and looks for what the command misses: lists that run together, a mark that covers what it points at, and a gap that should hold something. It reads which presses changed nothing, checks that a phone's first screen shows what the person came for, mends what it finds and runs the command again.
- **The person judges** whether it makes sense, looks right, is what they wanted and works on their own phone.

### 6. The person is told either way

- **The description says one of three things** of a change to what a person sees on a web page: looked at; "pictures only, nothing pressed", and why; or not looked at, and why. A look that pressed nothing is always the second. The `code-reviewer` blocks a description that says none. That is advisory where the diff touches no page's HTML, styles or drawing script, nor what a program writes into one.
- **No merge waits for the look:** the second or third is enough.
- **Where the browser cannot run,** the command says why and never counts as passed. The hand-off asks whoever started the builder to look, or to tell the person before they open it.

### 7. One file, and no copies

**The code that drives the browser** is one file of software-engineering's. visual-communication keeps its own. Neither needs the other, and a fault in one is looked for in the other. A later record may decide a shared place, if another shipped capability needs this code or both files have had the same mend.

### 8. A short design answers what the pages of good practice ask

A piece's short design answers each question that a page binding on its files asks, if only with "does not apply" and the reason. One with no answer is an advisory finding, since a block would be met by filling in a form. The web page of good practice asks what matters there alone, as "what must the person see first?".

## Rationale

**What trials showed,** with Chrome 159 on one Mac:
- **Refusing requests is not enough.** With that alone, a new window, a WebSocket and a direct connection got out. With both safeguards, none did.
- **The command can carry a server's page,** with its data on a second port. With that port not named, the page said "No repairs yet" and showed no error. Only a made-up server was tried.

**Set aside:** pressing only the "main" buttons, which a tool can only guess, or no links, since some pages steer by them alone; a downloaded browser, which someone must update; Safari and Firefox, which need their own drivers; and letting the browser reach the server itself, which leaves a live connection unheld.

**The cost.**
- A long page takes 12 minutes.
- The network is held only against the ways out tried. A direct connection is stopped, not named.
- What the server itself sends is not held. The command cannot check the caller's promise, nor spot a request to read that changes data.
- A page file may work here and fail on a double click.
- An iPhone's own browser is not tried.

## Implications

- **Edits to accepted records,** made here once a person accepts this record. Each only adds words, and ends with *(refinement per [software-engineering:DEC-022-page-looked-at-in-browser])*:
  - **DEC-006 point 4,** at the end of its bullet "The short design": *The short design also answers each question that a page of good practice binding on the piece's files asks.*
  - **DEC-006 point 8,** a new last item among what blocks (point 6 here holds when it is advisory): *a change to what a person sees on a web page, whose description says none of these, the last two with why: looked at in a real browser; pictures only, nothing pressed; not looked at.*
  - **DEC-006 point 8,** in its bullet "A judgement resolves to advisory", the sentence after its bold opening becomes: *Whether a criterion names a behaviour, and whether a diff changes one or changes what a person sees on a web page, are judgements.*
  - **[software-engineering:DEC-007-page-of-good-practice] point 1,** a new bullet after "Each line is marked": *__A page may also ask questions,__ in a section of their own, which the short design of a piece answers. A question is no rule, so it carries no mark and no name in brackets. It enters as an advisory line does.*
- **In this change,** the software-engineer's definition reports which of the three. Until project-kit#4243 lands, "no command yet" is a reason. A changeset names the stricter review gate.
- **Next:** the command for page files (project-kit#4243), its step for a server's pages (a Task to file; until it lands they are reported as not looked at), and the web page's questions (project-kit#4242).
- **The README** lists this record. No migration.
