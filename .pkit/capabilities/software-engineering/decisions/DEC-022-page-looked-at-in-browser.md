---
id: DEC-022
title: A web page is looked at in a real browser before a person sees it
status: proposed
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a bicycle repair shop wants a page that shows customers how far their repair is. Before the shop's owner sees it, one command opens it in a real browser at three sizes, presses every button and saves pictures. It says that a number runs off a phone's side. The building agent mends that, looks at the pictures, and hands the page over. Where a server hands out the page, the agent starts it on made-up repairs, since pressing "Cancel repair" cancels one. Where no browser can run, the agent says "not looked at".

## Context

In project-kit, a person first found lists that ran together and a page that no phone could use, after every check and review had passed (project-kit#4230). Many web pages need a server.

visual-communication opens only its own renderer's files. Its record on outside programs sets safeguards, and found that Chrome cannot run in a harness's sandbox on a Mac ([visual-communication:DEC-024-outside-programs-sandbox]).

## Decision

**One command of software-engineering's opens a page in the browser already on the machine, at three sizes, presses every button and every link that stays on the page, reports plain faults and saves pictures. The page is a file or, as a second step, one the project's own server hands out on this machine. The builder ([software-engineering:DEC-006-development-process] point 1) runs it and looks at the pictures before a person sees the page, and the change says whether it did. A piece's short design answers the questions that the pages of good practice ask.**

### 1. One command, built in two steps

- **First, page files:** an HTML file of the project, even one a program wrote. The command reads them itself and hands them to the browser under an invented address: what lies in the page's folder, or in a wider one of the project's that the caller names, and nothing outside it, even through a link.
- **Then, a server's pages** (point 4), reported as not looked at until that step is built.
- **It is run** on each change to what a person sees or does on a page, and again after the last edit.

### 2. What it does and reports

- **Three sizes,** in pixels: 360 by 740, a narrow phone; 780 by 340, a phone held sideways; and 1200 by 800, a computer. A finger presses on the first two, a mouse on the third.
- **Every visible button, and every link whose address differs from the page's own only after the `#`,** once at each size, each on a freshly opened page. A button is what a screen reader calls one, or a part that folds open. Of several links to one address it presses the first, and checks that nothing covers the others. The builder may leave one out by name, with a reason the report shows.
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

### 3. Which browser, and how it is held

- **A browser of Chrome's engine that the machine already has.** The command installs none, starts it with an empty throwaway profile, never the person's own, and ends no process but that one.
- **DEC-024's safeguards hold here too:**
  - The browser's own sandbox stays on, with no option that weakens it or that its maker marks unsafe.
  - It is driven over a pipe, never a port.
  - Nothing is let out of the session's sandbox, and an agent never goes around it.
- **The page reaches no network,** by two holds together, and tests hold both:
  - *Each request is refused and named,* in every tab, window and background script, save those the command answers.
  - *The browser itself has no way out.* All its traffic goes where nothing can answer, and it makes no direct connection. This holds what the first does not see, such as a WebSocket, a connection kept open.

### 4. A page that the project's own server hands out

- **Whoever runs the command starts and stops the server,** never the command, and gives its address: plain `http` at `localhost`, `127.0.0.1` or `::1`, on one port. All else is refused and named, even another port or a redirect elsewhere.
- **The command asks the server itself,** and hands each answer to the browser under the server's own address. Both holds of point 3 stay.
- **A live connection is not carried,** such as a WebSocket or an endless stream of events. Each is listed, as an outside address is.
- **Nothing is pressed unless the caller says that the server holds only throwaway data and sends nothing real,** such as mail or payments. Without that word the command only takes pictures, and refuses and lists each request but those to read (GET and HEAD). The report says which it was.
- **With that word, it presses as on a file.** What a press changes stays on the server, so all three whole-page pictures come before the first press. A button gone by its turn is listed as not pressed.
- **It also fails** where an answer says that the server broke (500 and above).
- **A sign-in, or data to show:** the builder adds made-up rows and a made-up user to the throwaway data, signs in as that user, never as a person, and gives the command the cookie.
- **Where the page answers with an error, or ends at another address,** such as a sign-in page, the command stops, names it and does not pass. The builder reports "not looked at", and why.

### 5. What is left to eyes

- **The agent opens every picture** and looks for what the command misses: lists that run together, a mark that covers what it points at, and an empty place that should hold something. It reads which presses changed nothing, checks that a phone's first screen shows what the person came for, and mends what it finds.
- **The person judges** whether it makes sense, looks right and is what they wanted, and how it works on their own phone.

### 6. The person is told either way

- **The description says it:** a change to what a person sees on a web page was looked at, or was not, and why. The `code-reviewer` blocks a description that says neither. The case is clear where the diff touches a page's HTML, styles or drawing script, or what a program writes into a page. An unclear one is advisory.
- **No merge waits for the look:** "not looked at" and why is enough.
- **Where the browser cannot run,** the command stops, says why and does not pass. The hand-off asks whoever started the builder to look, or to tell the person first.

### 7. One file, and no copies

**The code that drives the browser** is one file of software-engineering's. visual-communication keeps its own, bound up with its renderer. Neither needs the other, and a fault in one is looked for in the other. A shared place is decided once another shipped capability needs this code, or both files have had the same mend.

### 8. A short design answers what the pages of good practice ask

Such a page may ask questions, as "what must the person see first?". A piece's short design answers each question of every page that binds on its files, if only with "does not apply" and the reason. A question with no answer is an advisory finding, since a block would be met by filling in a form.

## Rationale

**What trials showed,** with Chrome 159 on one Mac:
- **Refusing requests is not enough.** With that alone, a new window, a WebSocket and a direct connection each reached a listener. With both holds, none did.
- **The command can carry a server's page:** scripts, `fetch`, a posted form, an upload, a redirect and cookies.

**Set aside:** pressing only the "main" buttons, since a tool guesses them and a builder's list forgets some; a downloaded browser, which someone must keep up to date; Safari and Firefox, which need their own drivers; and letting the browser reach the server's port, where live connections worked, but the command cannot hold back what they send.

**The cost.**
- A press takes one to four seconds, a long page 12 minutes.
- The network is held only against the ways out tried. A direct connection is stopped, not named.
- The command cannot check the caller's word, nor spot a request to read that changes data. Data from a second port is missing.
- A page file may work here and fail on a double click, as browsers refuse some scripts there.
- An iPhone's own browser is not tried, and Chrome writes a little outside its profile (DEC-024, Context).

## Implications

- **Edits to accepted records,** made here once a person accepts this one. Each only adds words, and ends with *(refinement per [software-engineering:DEC-022-page-looked-at-in-browser])*:
  - **DEC-006 point 4,** at the end of its bullet "The short design": *It also answers each question that a page of good practice binding on the piece's files asks.*
  - **DEC-006 point 8,** a new last item among what blocks: *a change to what a person sees on a web page, with a description that says neither that the page was looked at in a real browser, nor that it was not, and why.*
  - **DEC-006 point 8,** in its bullet "A judgement resolves to advisory", the first sentence becomes: *Whether a criterion names a behaviour, and whether a diff changes one or changes what a person sees on a web page, are judgements.*
  - **[software-engineering:DEC-007-page-of-good-practice] point 1,** a new bullet after "Each line is marked": *__A page may also ask questions,__ in a section of their own, which the short design of a piece answers. A question is no rule, so it carries no mark and no name in brackets. It enters as an advisory line does.*
- **In this change,** the software-engineer's definition reports the look, or why there was none. Until project-kit#4243 lands, "no command yet" is a reason. A changeset says the review gate gets stricter.
- **Work that builds on this:** the command for page files, with a test for each planted fault (project-kit#4243), then for a server's pages, a Task of its own, and the web page's questions (project-kit#4242).
- **The README** lists this record. No migration.
