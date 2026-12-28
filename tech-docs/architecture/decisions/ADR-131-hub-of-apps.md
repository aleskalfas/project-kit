---
id: ADR-131
title: Capabilities register their apps through the backbone, and a small hub capability opens them all in one place
status: proposed
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
design-brief: true
nothing-to-carry-out:
  "7": "it says what the other points leave out."
---

`pkit hub open` opens one place in your browser for all of a project's apps. A *capability* is an optional part of pkit that a project installs, such as product-development. An *app* is what a capability shows you as web pages, such as its sketches. The *backbone* is the part every project has.

![You open the hub. It reads from the project's settings what comes first, asks the backbone for the apps and their pages, and writes its own page, which holds the list and shows each app. Asked to, it also packs everything into one file to send to your phone. Capabilities register through the backbone and make the apps' pages.](ADR-131-hub-of-apps-system.svg)

- **One app fills the screen.** The hub opens on a list, grouped by capability. A small round button brings the list back.
- **The project says what comes first,** in a short list. After it comes the capability of the project's default agent, then the rest.
- **Apps register through the backbone,** with the hub installed. The hub is a small capability, and without it nothing is collected.
- **Each capability makes its own pages,** and the hub shows them, uncopied. An old page stays old until you have it made again.
- **Files, and no server,** so nothing runs in the background. The price: pages cannot save. To read on your phone, have the hub sent as one file.
- **Versions:** you see each app's version, and earlier content where the app keeps it, but not an app as an older release had it.

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

Each capability that makes pages has its own way in. product-development's first version, still on a branch, opens its sketches by a command of its own. visual-communication draws a catalogue of a project's components, such as buttons, as files you must find yourself. A project-management app is coming.

You asked that apps register in the backbone, that versions are kept, and that all come together in one integrated web hub. You chose its form from mock-ups. You read mostly on your phone, where an agent sends you single files.

**Two trials were made,** with files and no server. In Chrome, a hub page opened the real sketch page, scripts included, by a link and in a frame, and a mock-up of one page with a small script kept its list over a frame. You were sent the mock-up as one file. Firefox showed the page in the frame. Still open: a click in Firefox, Safari, the back button, and whether a phone's preview runs the file.

## Decision

**Capabilities register their apps through the backbone. A small capability, the hub, asks each app for its pages and shows them one at a time, with one grouped list to move between them.**

### How it works

A bicycle shop's project has product-development, listed first in the hub's settings, visual-communication, and project-management, which has no app yet.

1. **You run `pkit hub open`.**
2. **The hub asks the backbone for the apps.** It gets "Sketches" and "Components".
3. **The backbone asks each app for its pages.** Sketches has "Bike repair", made this morning. Components has none.
4. **The hub writes its page, afresh each time.** Sketches stands first. Components says "no pages yet", and how to get one.
5. **The browser opens the list.** You choose "Bike repair". It fills the screen, and the round button brings the list over it.
6. **For your phone, an agent runs `pkit hub pack`** and sends you the file it writes.

**When project-management's app comes,** it registers like the others. It stands second here, where its agent is the project's default, and first where the settings list nothing.

An app that cannot answer says why in its place. A capability whose entry is invalid loses its apps, and the list shows a warning.

### 1. Apps register through the backbone, with the hub installed

- **The backbone** collects, checks and runs what capabilities offer each other ([COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md)), so registering needs nothing new there.
- **The hub,** a capability, says what an app gives. So without it nothing is collected, and each app's own command still works.
- **Chosen over** a register in the backbone itself, which every project would carry though only the hub reads it.

### 2. One app fills the screen

- **The hub is one page with a small script.** It opens each app in a frame and keeps it, so an app stands as you left it until you reload the hub. The browser's back button works.
- **Chosen over** a page around each app without a script, where an app starts afresh at each return.

### 3. The project says what comes first

- **First, a short list in the hub's settings,** the pin you described. It names capabilities, or one app, whose group moves with it.
- **Then a capability whose agent is the project's default,** which its listing command says as a fact, not a priority. project-management knows it from its own switch ([project-management:DEC-030-capability-contributed-adapter-overlays]). The rest follow by name.
- **The price:** an agent set by hand, not by such a switch, is not seen. The short list covers that.
- **Chosen over** a priority each app gives itself, since each would call itself the most important.

### 4. Each capability makes its own pages

- **An app registers** its name, what it is for, how to make its pages, and a command that lists them, each with its place and date.
- **Listing makes nothing,** as a large catalogue is slow to draw. The hub has no refresh: a page stays old until you have it made again.
- **A page is one file that needs nothing beside it,** so it can be packed. On your computer the hub shows it uncopied.
- **Pages may be on one computer only.** visual-communication's need not be committed, so a fresh copy of the project has none.
- **Chosen over** searching each capability's folders, which ties the hub to them.

### 5. Page files, and no server

- **Any app that only shows something can be files,** project-management's included.
- **`pkit hub pack` writes the hub as one file to send,** with the newest version of each page inside and the date it was made. It is a copy, and does not follow later changes. Where a phone's preview runs no scripts, it says to open it in a browser.
- **The command prints its size,** about 450 KB for the mock-up's two apps. A full catalogue can be a project's largest piece ([visual-communication:DEC-092-catalogue-of-cases]).
- **An app that saves or stays live needs a server,** such as a board where you move cards, which takes a new decision. The packed hub lists it as "on the computer only".
- **Chosen over** a server from the start, which must be started, stopped and protected.

### 6. Versions are shown, not stored

- **Of an app,** you see its capability's version.
- **Of its content,** you can open the earlier versions the app lists. product-development's branch keeps every version of a sketch.
- **Not an app as an older release had it,** since the hub would have to store a copy of every page.

### 7. What is left out

- **From "integrated":** links between apps, and a shared look. You get one list, one order, and every app inside the hub.
- **A shared base for looks,** since the one on product-development's branch still changes.
- **Windows,** where the backbone cannot run an app's listing ([ADR-111](ADR-111-slot-entry-command-means.md)). The hub says so and opens nothing.
- **A project's own apps.** A project cannot add an app, but can hide one ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md) point 3).

## Rationale

The risks:

- **A browser or a phone may refuse.** What the trials left open is tried first. Where a frame fails, an app opens by a plain link. Where a phone fails, an agent sends a page alone, as today.
- **One app proves little.** So two join now: visual-communication with a first catalogue, and product-development once its branch lands.

## Implications

- **Edits to accepted records:** none. Registering uses connection points, the backbone's named places where one capability offers something and another uses it, as [COR-052](../../../.pkit/decisions/core/COR-052-slots.md), [COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md) and [ADR-111](ADR-111-slot-entry-command-means.md) decide them. A catalogue stays the kind of piece [visual-communication:DEC-092-catalogue-of-cases] decides, and project-management's switch stays as its DEC-030 decides it, since its app's listing will only read it.
- **The connection point,** defined by the hub under a role of its own:
  - Entries from several capabilities are merged by id (`union`). An id starts with its capability's name, so two never share one.
  - A capability with an entry that is invalid, or written for another version of the point, is left out whole, with a warning that names it (`fallback`). The list shows that warning.
  - The hub runs each listing command through `pkit connections run`. An app whose run gives no answer, or one the hub cannot read, stays on the list with the reason.
  - It takes no command that reads over the network.
  - A project's file may suppress an entry, which hides that app. It cannot add or replace one: such an entry could name only a file of the project's own, never a capability's command, and the point's schema admits no such file (COR-052 point 8).
- **The order:**
  - The list lives in the hub capability's own project configuration, which the project owns and commits, so it holds for everyone in the project. A name in it that fits nothing installed is skipped, and the hub says so below the list.
  - An app's listing answer says whether an agent of its capability is the project's default. Where two capabilities say so, they stand by name.
  - project-management says so while its switch is on, which it knows by the file the switch writes in its own project folder. It reads no settings of the program that runs the agents. So it sees neither its own agent set there by hand, nor another one set there over a switch left on.
- **The hub's page and the packed file** stay in the project's folder ([COR-084](../../../.pkit/decisions/core/COR-084-one-place-and-cleanup.md) point 1), in its folder for working files, which is never committed. The working folder may be cleaned, so `pkit hub open` writes the page again each time. A person may name another place for the packed file.
- **Packing sends nothing.** The command prints where the file is and its size. Whoever gets the file can read every page in it.
- **A record in the hub capability** states what an app registers and what its command answers, since this record stays in project-kit and capabilities written elsewhere need that contract. It holds that a page is one file that needs nothing beside it. The answer says of each page what kind it is, with a file as the only kind at first, so an address can join as a second.
- **The work,** sliced once this record is accepted:
  - the hub capability, its connection point, its two commands and its page. First it tries what the trials left open: a click in Firefox, Safari, the back button, and the packed file on a phone;
  - in visual-communication, a listing command and its entry, with a first catalogue in project-kit to show;
  - in product-development, the same for its sketches, once its first version is on `main`.
- **project-management's app** is work of its own, which adds a listing command and an entry there, and has the listing read its switch.
- **No migration:** the hub is new, and nothing a project has changes.
