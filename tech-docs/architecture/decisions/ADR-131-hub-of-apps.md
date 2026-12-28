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

![You open the hub. It reads from the project's settings what comes first, asks the backbone for the apps and their pages, and writes its own pages: a list, and a page around each app. Capabilities register through the backbone and make the apps' pages.](ADR-131-hub-of-apps-system.svg)

The coloured box is the new part.

- **One app fills the screen.** The hub opens on a list, grouped by capability. A small round button brings the list back.
- **The project says what comes first,** in a short list. After it comes the capability of the project's default agent, then the rest.
- **Apps register through the backbone,** with the hub installed. The hub is a small capability, and without it nothing is collected.
- **Each capability makes its own pages,** and the hub shows them, uncopied. An old page stays old until you have it made again.
- **Files, and no server,** so nothing runs in the background. The price: pages cannot save, and do not reach your phone.
- **"Keep versions" is read as** showing each app's version, and opening earlier content where the app keeps it. An app as an older release had it is left out: say so now if you meant that.

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

Each capability that makes pages has its own way in. product-development's first version, still on a branch, opens its sketches by a command of its own. visual-communication draws a catalogue of a project's components, such as buttons, as files you must find yourself. A project-management app is coming.

You asked that apps register in the backbone, that versions are kept, and that all come together in one integrated web hub. You chose its form from mock-ups.

**A trial was made,** with files on the disk and no server. In Chrome, a hub page opened the real sketch page, scripts included, by a link and in a frame, and a link switched the frame to another page. Firefox showed the page in the frame, but no click was confirmed. Safari was not tried.

## Decision

**Capabilities register their apps through the backbone. A small capability, the hub, asks each app for its pages and shows them one at a time, with one grouped list to move between them.**

### How it works

A bicycle shop's project has product-development, listed first in the hub's settings, visual-communication, and project-management, which has no app yet.

1. **You run `pkit hub open`.**
2. **The hub asks the backbone for the apps.** It gets "Sketches" and "Components".
3. **The backbone asks each app for its pages.** Sketches has "Bike repair", made this morning. Components has none.
4. **The hub writes its pages, afresh each time.** Sketches stands first. Components says "no pages yet", and how to get one.
5. **The browser opens the list.** You choose "Bike repair". It fills the screen, and the round button brings the list over it.

**When project-management's app comes,** it registers like the others, and the hub needs no change. It stands second here, since its agent is the project's default, and first where the settings list nothing.

An app that cannot answer says why in its place. A capability whose entry is invalid loses all its apps, and the list shows only a warning.

### 1. Apps register through the backbone, with the hub installed

- **The backbone** collects, checks and runs what capabilities offer each other ([COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md)), so registering needs nothing new there.
- **The hub,** a capability, says what an app gives. So without it nothing is collected, and each app's own command still works.
- **Chosen over** a register in the backbone itself, which every project would carry though only the hub reads it, and over a hub in each capability, which leaves several places to look.

### 2. One app fills the screen

- **Around each page of an app, the hub writes one of its own:** a frame the app fills, the button and the list. So the browser's back button works.
- **No script of the hub's own:** a browser can open a list from a button by itself. Apps may have scripts.
- **The price:** an app starts afresh when you return, and the button covers a little of it.
- **Chosen over** a list that each app replaces and apps always in view, which you turned down, and over one page run by a script, more to look after.

### 3. The project says what comes first

- **First, a short list in the hub's settings,** the pin you described. It names capabilities, or one app, whose group moves with it.
- **Then the capability of the default agent,** which sessions start as, and the rest by name. Today only the settings of the *harness*, the program that runs your agents, name that agent. Each harness's adapter in pkit will say where, and a new backbone command will answer, so the hub knows no harness. With no answer, this step is skipped.
- **Chosen over** a priority each app gives itself, since each would call itself the most important.

### 4. Each capability makes its own pages

- **An app registers** its name, what it is for, how to make its pages, and a command that lists them, each with its place and date.
- **Listing makes nothing,** as a large catalogue is slow to draw. So a page may be old. To renew it, go back to your agent or the terminal: the hub has no refresh.
- **Pages may be on one computer only.** visual-communication's need not be committed, so a fresh copy of the project shows "no pages yet".
- **Chosen over** copying pages, and over searching each capability's folders, which ties the hub to them.

### 5. Page files, and no server

- **Any app that shows something can be files,** project-management's included: the state of the work when the page was made.
- **An app that saves or stays live needs a server,** such as a board where you move cards. It could run its own and list an address, which the hub shows in the same frame. What apps register survives that, which takes a new decision.
- **Chosen over** a server from the start, which must be started, stopped and protected before any app needs it.

### 6. Versions are shown, not stored

- **Of an app,** you see its capability's version.
- **Of its content,** you can open the earlier versions the app lists. product-development's branch keeps every version of a sketch.
- **Not an app as an older release had it,** since the hub would have to store a copy of every page.

### 7. What is left out

- **From "integrated":** links between apps, and a shared look. You get one command, one list, one order, and every app inside the hub.
- **A shared base for looks.** product-development's branch has one, still changing, and the hub's list needs little of it. Moving it now would fix a look for every capability too early.
- **Phones,** since the files are on your computer.
- **Windows,** where the backbone cannot run an app's listing ([ADR-111](ADR-111-slot-entry-command-means.md)). The hub says so and opens nothing.
- **A project's own apps.** Only capabilities register.

## Rationale

The risks:

- **A browser may refuse.** What the trial left open is built first: Firefox's click, Safari, and the list without a script. Where the list fails, the hub gets a few lines of script. Where the frame fails, an app opens by a plain link.
- **One app proves little.** So two join now: visual-communication with a first catalogue, and product-development once its branch lands.

## Implications

- **Edits to accepted records:** none. Registering uses connection points, the backbone's named places where one capability offers something and another uses it, as [COR-052](../../../.pkit/decisions/core/COR-052-slots.md), [COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md) and [ADR-111](ADR-111-slot-entry-command-means.md) decide them. A catalogue stays the kind of piece [visual-communication:DEC-092-catalogue-of-cases] decides.
- **The connection point,** defined by the hub under a role of its own:
  - Entries from several capabilities are merged by id (`union`). An id starts with its capability's name, so two never share one.
  - A capability with an entry that is invalid, or written for another version of the point, is left out whole, with a warning that names it (`fallback`). The list shows that warning.
  - The hub runs each listing command through `pkit connections run`. An app whose run gives no answer, or one the hub cannot read, stays on the list with the reason.
  - It takes no command that reads over the network, and no project's own file.
- **The order:**
  - The list lives in the hub capability's own project configuration, which the project owns and commits, so it holds for everyone in the project. A name in it that fits nothing installed is skipped, and the hub says so below the list.
  - Each adapter declares, as data, where its harness's project settings name the default agent, as it declares a session ([ADR-100](ADR-100-runs-in-seat-clone.md) point 9). A backbone command reads that, and answers with the agent and the capability that ships it.
  - There is no answer where no agent is set, where core or the project itself ships it, where no adapter declares the place, or where more than one does. An agent a person names for one session does not count.
  - The permission model's hook keeps its own reading of the default agent, since it runs without the backbone.
- **The hub's own pages** lie in the project's folder for working files, which is never committed.
- **A record in the hub capability** states what an app registers and what its command answers, since this record stays in project-kit and capabilities written elsewhere need that contract. The answer says of each page what kind it is, with a file as the only kind at first, so an address can join as a second.
- **The work,** sliced once this record is accepted:
  - the hub capability, its connection point, its command and its pages, with what the trial left open tried first;
  - in the backbone and the Claude Code adapter, the default agent's declaration and the command that reads it;
  - in visual-communication, a listing command and its entry, with a first catalogue in project-kit to show;
  - in product-development, the same for its sketches, once its first version is on `main`.
- **project-management's app** is work of its own, which adds a listing command and an entry there.
- **No migration:** the hub is new, and nothing a project has changes.
