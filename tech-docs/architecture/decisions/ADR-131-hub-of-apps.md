---
id: ADR-131
title: Capabilities register their apps through the backbone, and a small hub capability opens them all at one address
status: proposed
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
design-brief: true
nothing-to-carry-out:
  "10": "it says what the other points leave out."
deferred-builds:
  "7": "once a person has used an app's server started by hand, and asks for the hub to start it and for buttons."
---

`pkit hub open` opens one place in your browser for all of a project's apps. A *capability* is an optional part of pkit that a project installs, such as product-development. An *app* is what a capability shows you as web pages, such as its sketches. The *backbone* is the part every project has.

![You open the hub, and it shows you the list of apps at one address. It reads from the project's settings what comes first, and asks the backbone for the apps and their pages. Capabilities register through the backbone. Where an app needs a server, its capability brings one, and the hub reads from it. Asked to, the hub packs everything into one file to send to your phone.](ADR-131-hub-of-apps-system.svg)

- **One app fills the screen,** and a small round button brings the list back.
- **The project says what comes first.**
- **Apps register through the backbone,** with the hub installed.
- **You see one address,** such as `http://localhost:24817/`, on your computer only, with the project, folder and branch it shows.
- **Each app has a name of its own behind it,** so no other app can read its data.
- **From the second batch, an app may have its own server.** It gets no port, so none are given out. It only shows things, and you start it by a command.
- **Later, if you ask once you have used one,** the hub starts servers and buttons work, after core's rules change. A button moves a card to In Progress, as an agent may unasked. For Done, which is yours to authorise, the app shows the command to type.
- **On your phone,** you read one file the hub packs, still to be tried on one, where an app with a server is a still picture or "on the computer only".
- **Versions** are shown, not kept as you asked, which would copy every page.

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

You asked that apps register in the backbone, versions are kept, and all come together in one integrated hub, whose form you chose from mock-ups. You read mostly on your phone. You expect apps with servers of their own soon, project-management's first, so ports and addresses are decided here.

## Decision

**Capabilities register their apps through the backbone. A small capability, the hub, runs on your computer while you use it and shows the apps at one address, each kept apart. At first it only shows things.**

### How it works

A bicycle shop's project has product-development, with Sketches, listed first in the hub's settings, and visual-communication, with Components.

1. **You run `pkit hub open`,** or an agent does.
2. **It asks each app for its pages.** Sketches has "Bike repair", and Components has none.
3. **The browser opens the list.** Sketches stands first. Components says how to get a page.
4. **You choose "Bike repair".** It fills the screen.
5. **For your phone, an agent runs `pkit hub pack`** and sends you the file.

### 1. Apps register through the backbone

- **The backbone** collects, checks and runs what capabilities offer each other ([COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md)), so nothing new is needed there.
- **The hub is a small capability.** Without it, each app's own command still works.
- **Chosen over** a register in the backbone, which every project would carry.

### 2. One app fills the screen

- **One page with a small script** keeps each app in a frame as you left it until you reload.
- **It says what you look at:** the project, folder and branch, also in the tab's title. The list says when each page was made, and an open one says "newer version, reload".
- **Chosen over** a page around each app, where an app starts afresh at each return.

### 3. The project says what comes first

- **First, a short list in the hub's settings,** of capabilities or apps.
- **Then a capability whose agent is the project's default,** which its listing states. project-management reads its own switch ([project-management:DEC-030-capability-contributed-adapter-overlays]). The rest follow by name.
- **Chosen over** a priority each app gives itself, since each would put itself first.

### 4. One address for you, and a name for each app

- **The address** is `http://localhost:<port>/<capability>/<app>/<place>`. The port comes from the project's folder, so bookmarks last and two copies can be open. The app tells the hub its place, such as `bike-repair`.
- **The app loads from one name of its own,** such as `sketches--product-development--24817.localhost`. To the browser each app, in each copy, is another site, so none reads another's data or cookies.
- **An app may show what strangers wrote,** so it loads and sends only under its own name, and its frame can go nowhere but to another app. Only a link you click leads out, in a new tab.
- **The price:** before macOS 26, Safari does not know such names.
- **Chosen over** one address for all, where apps share storage; a port for each, where copies clash and cookies are shared; and a closed frame with no name, since a server could not tell its own page from another.

### 5. Who may open it

- **You, or an agent where your browser can reach what it starts,** while it only shows things.
- **Other web pages can neither read nor frame it,** though programs on your computer can. The hub answers only this computer, and only requests to read.

### 6. An app's own server, at first only to show things

- **You start it** with its capability's command, which the hub shows until then.
- **It has no port.** It listens on a private socket file, which no web page can reach. The hub finds it there and passes on requests to read.
- **It tells its page what changed.** For project-management's board, it asks GitHub now and then, and the page says when it last did.
- **Only the server reaches outside services.** A database it needs, it starts and stops itself, also without a port.
- **Chosen over** a port and a secret for each, which every app must check, and over waiting for point 7, since a command you run needs no change to pkit's core rules.

### 7. Later, the hub starts servers, and buttons work

- **Built once** you have used an app's server started by hand, and ask for the hub to start it and for buttons. Core's records change first: today a capability may run another's command only if it ends soon and changes nothing.
- **The hub starts a server** when you open its app, and stops it with itself, after a change under way.
- **A button runs pkit's own command,** and does what an agent may do without asking you. A card moves to In Progress. For Done, yours to authorise, the app shows the command to type.
- **Chosen over** a press that counts as your word, since the hub cannot tell you from a program that presses.

### 8. Each capability makes its own pages

- **An app registers** its name, how to make its pages, and a command that lists them.
- **A page is one file that needs nothing beside it.**
- **`pkit hub pack` writes one dated file to send,** each page closed off from the others. An app with a server gives a still picture, or is listed as "on the computer only".
- **Chosen over** searching each capability's folders.

### 9. Versions are shown, not stored

**You see** its capability's version, and earlier content the app lists.

### 10. What is left out

- **Links between apps,** and a shared look.
- **The running hub on your phone,** which opens it to the network and needs other names, since `.localhost` there is the phone.
- **A ready-made tool that only listens on a port.**
- **Windows,** where the backbone cannot run an app's listing ([ADR-111](ADR-111-slot-entry-command-means.md)).
- **A project's own apps** ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md) point 3).

## Rationale

- **A browser or a phone may refuse.** What is still untried comes first. Where a phone fails, an agent sends one page.
- **One app proves little.** So two join now: visual-communication with a first catalogue, and product-development once its branch lands.

## Implications

- **What was tried:** the sketch page in the hub's frame, from files with no server, in Chrome and Firefox, and, in Chrome 159 on macOS 26.6, two apps framed under `<app>.<capability>.localhost`. Each of the two kept its own storage, could not read the hub's page and was refused its answers, and a cookie set inside the frame was not sent back. With point 4's one label and sandboxed frames, the same trial gave the same answers.
- **What point 6 rests on:** a command a person runs. The backbone passes it to the terminal and sets it no time limit. The only command of another capability the hub runs is the app's listing, a query, through the backbone's means. Passing on a browser's request to read asks a server to answer, never to act, so it is not what [COR-077](../../../.pkit/decisions/core/COR-077-networked-slot-reads.md) point 5 leaves to a record of its own. That holds only while a request to read changes nothing, in the project or in a service, which an app declares and its review judges. The first request that changes something waits for point 7's records. COR-077 governs commands an entry names, not a server a person started, so the listing says which outside service a server reads, and the hub shows it beside the app.
- **What point 7 waits for:** a core record, and the architecture records that carry it out. They may be drafted earlier, and are accepted only once point 7's start holds, since the first server may change them. The record that decides how point 7 is built names it under `takes-up`. They change what an entry may name:
  - A command an entry names is a query: it ends within a bound and changes nothing ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md) points 6 and 8). A server the hub starts does neither. [COR-077](../../../.pkit/decisions/core/COR-077-networked-slot-reads.md) point 5 leaves a way for one component to have another act to a record of its own.
  - Only one module runs an entry's command, under a time bound ([ADR-057](ADR-057-backbone-engines-and-command-limits.md) point 2; [ADR-111](ADR-111-slot-entry-command-means.md) point 4). It would gain a run bounded by its caller's life instead.
- **Edits to accepted records:** none. Registering uses connection points, the backbone's named places where one capability offers something and another uses it, as [COR-052](../../../.pkit/decisions/core/COR-052-slots.md), [COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md) and [ADR-111](ADR-111-slot-entry-command-means.md) decide them. A catalogue stays the kind of piece [visual-communication:DEC-092-catalogue-of-cases] decides, and project-management's switch stays as its DEC-030 decides it, since its app's listing will only read it.
- **The connection point,** defined by the hub under a role of its own:
  - Entries from several capabilities are merged by id (`union`). An id starts with its capability's name, so two never share one.
  - A capability with an entry that is invalid, or written for another version of the point, is left out whole, with a warning that names it (`fallback`). The list shows that warning.
  - The hub runs each listing command through `pkit connections run`. An app whose run gives no answer, or one the hub cannot read, stays on the list with the reason.
  - It takes no command that reads over the network. An entry is written as data in the capability's package, not given by a command.
  - A project's file may suppress an entry, which hides that app. It cannot add or replace one: such an entry could name only a file of the project's own, never a capability's command, and the point's schema admits no such file (COR-052 point 8).
- **The order:**
  - The list lives in the hub capability's own project configuration, which the project owns and commits, so it holds for everyone in the project. It names capabilities, or one app, whose group moves with it. A name in it that fits nothing installed is skipped, and the hub says so below the list.
  - An app's listing answer says whether an agent of its capability is the project's default. Where two capabilities say so, they stand by name.
  - project-management says so while its switch is on, which it knows by the file the switch writes in its own project folder. It reads no settings of the program that runs the agents. So it sees neither its own agent set there by hand, nor another one set there over a switch left on. The short list covers both.
- **The hub while it runs:**
  - One process, in front in the terminal that started it. It ends with an interrupt or with that terminal. An agent starts it as a background call of its harness. No probe has shown that such a call ends with its session ([ADR-125](ADR-125-runs-told-by-lock.md), "Alternatives considered"), so the first batch tries it, and until then only a person opens the hub. Inside a Linux sandbox `pkit hub open` refuses and names the person's terminal, as `pkit workspace add` does ([ADR-127](ADR-127-cleanup-and-trees.md) point 4). `pkit hub pack` runs there. It asks the apps for their pages again, and reads the branch, each time the list loads or the tab comes back into view.
  - For an open page it looks every few seconds at when the page's file last changed, which runs no command. Where the file is newer, or the listing names a newer page in its place, the hub's own page says so. It never reloads an app by itself, since that could lose what the person was doing.
  - Its port is computed from the path of the checkout, so nothing is stored and each worktree has its own. It lies between 20000 and 29999, below the ports macOS and Linux give out by themselves. Where another program holds it, the hub takes the next free one for that run, and says that bookmarks will not work. The apps' names hold the port in use, so they change with it.
  - It holds a lock while it runs, on a file in the hub capability's own folder in this checkout, which git ignores and the cleanup lets go with its worktree. The file is a regular one, made once and never replaced, and names the port. The hub passes the lock to nothing it starts, the browser included. So a second `pkit hub open` in the checkout finds it taken and only opens the browser. Two systems that share the folder, such as a Mac and a container on it, may not see each other's lock (ADR-125 point 5).
  - It listens on the computer's two own addresses, `127.0.0.1` and `::1`, and no other.
  - It hands out only the files the apps list, by the names they list, never a folder.
  - In the address the person sees, all that follows the app's name is the app's own place. An app tells the hub its place by a message, which the hub takes only from that app's frame and name, as plain text, and hands back when the address is opened again. Where an app tells none, the place is the page chosen from the list. The browser's back button goes back through the apps and places opened.
- **How points 4 and 5 hold,** from the first step:
  - A request whose `Host` is neither the hub's nor a registered app's name is refused, which stops a rebound name. Any request but one to read is refused, and so is a two-way connection. Another web page can still send a request to read, though it cannot see the answer, so reading never changes anything, in the hub or in an app.
  - An app's name is one label, at most 63 characters, that holds the app, the capability and the port. Two labels, as in `<app>.<capability>.localhost`, would make a capability's apps one site, where one can set a cookie the other gets. With the port left out, two copies would share cookies, which ignore ports. The hub itself sets no cookie, since `localhost` is shared by every copy.
  - Each app's page carries a content policy: it loads from and talks to its own name alone, and only the hub may frame it. Nothing may frame the hub's page.
  - A content policy on the app's page does not stop the page from going elsewhere. So the hub's own page lets its frames show the apps' names alone (`frame-src`), and each frame is sandboxed: it keeps its own name, runs scripts and may open a new tab, but cannot move the hub's page. One app's frame could still go to another app's name, so an app takes nothing from an address but its own place. A faulty app could still put something in a link the person clicks.
  - Another account on the computer could read the pages of a running hub.
- **How point 6 holds:**
  - An app never decides where its server listens. It asks the hub capability for the place, and gets a socket file. So another kind of place can join, such as a port with a secret on Windows, with no change to the apps.
  - The listing answers with the path of the server's socket file, the same whether or not the server runs, so it stays a query. The hub tries the path, and reads nothing there as "not running".
  - The socket file lies in a folder only the person's account can open, in the temporary folder the operating system keeps for that account. Its path is computed from the checkout and the app alone and never from `TMPDIR`, which an agent's session may set, so the server and the listing always name one path. The listing creates neither the folder nor the file. A socket's path may hold only about 100 characters. The hub connects only inside such a folder that the person's account owns. The server removes its file, and the folder once empty, as it ends. A later start removes a file left behind only where nothing answers on it ([COR-084](../../../.pkit/decisions/core/COR-084-one-place-and-cleanup.md) point 1).
  - A server tells its page of a change through an answer it keeps open, which is still a request to read.
  - An app keeps nothing it needs in the browser, which may forget what a framed site stores.
- **How point 7 is to hold,** which the records it waits for settle:
  - Who may press: a change must carry the app's own `Origin`, and so must a two-way connection. Any other request must be the browser opening a page, or say by `Sec-Fetch-Site` that it comes from the app's own page. The records also decide whether the hub asks for a key only the person's terminal shows, and whether an agent may still open a hub that has buttons.
  - What a press may do: a server runs pkit's commands with no terminal, and never with an option that states the person's authorisation, such as `--yes` or `--bypass`. So a command that asks for the person's word refuses, as `pkit pm move-issue` does today for a card moved to Done, and the app shows the command to type. The records decide how such a run is marked, so that no log takes it for the person's own. No press accepts a record.
  - The hub starts a server through a process of the backbone's that holds one end of a pipe to the hub. When the hub ends in any way, the pipe closes, and that process ends the server's process group. That may miss some of what the server started: the backbone's runner starts an outermost run in a session of its own, so a check that a server's command runs lies outside the group. The records decide how such a run ends.
  - Stopped in the ordinary way, the hub takes no new change and lets one under way finish. A second interrupt does not wait. Where the hub is killed, a change may be cut short.
  - Where the helping process was killed too, the next start ends a server only where the backbone reads it as the recorded process, and otherwise names it for the person ([ADR-103](ADR-103-process-liveness-reading.md)).
  - Nothing restarts a server by itself. The others go on. How long the hub waits for one to be ready is set once a real server has been measured.
- **The packed file** stays in the project's folder (COR-084 point 1), in its folder for working files, which is never committed. A person may name another place for it.
- **Closed off in the packed file.** The file has no names to keep pages apart, so each stands in a sandboxed frame with no site of its own. A page there has no storage, and must work without it.
- **Packing sends nothing,** and starts no server. The command prints where the file is and its size, about 450 KB for the mock-up's two apps, while a full catalogue can be a project's largest piece. Where a phone's preview runs no scripts, the file says to open it in a browser. Whoever gets the file can read every page in it.
- **Pages may be on one computer only.** visual-communication's need not be committed, so a fresh copy of the project has none.
- **Libraries.** The first step names none beyond what its language ships. Whether passing requests on to a server needs one is a choice of its own, made then by the project's way of choosing libraries.
- **A record in the hub capability** states what an app registers and what its command answers, since this record stays in project-kit and capabilities written elsewhere need that contract. It holds:
  - that a page is one file that needs nothing beside it, and works without storage;
  - that listing makes no page, so a page stays as it was until its capability is asked to make it again;
  - that an app's name fits in one label with its capability's and the port, that neither name holds two hyphens in a row, and that no app is named `xn`, which browsers read as a mark of their own;
  - the message by which an app tells its place;
  - the limits of points 5 and 6.
- **What a listing answers.** It says of each thing it lists what kind it is and, for a file, when it was made. A file is the only kind at first, so a server can join as a second. For a server it also gives the socket's path, the command that starts it, the outside service it reads and, where its capability made one, the file of a still picture with its date. The hub lists a kind it does not know as needing a newer hub.
- **The work,** sliced once this record is accepted. The first batch:
  - drafts of the records point 7 waits for, as a Task of their own that claims nothing;
  - the hub capability, its connection point, its two commands and its page. First it tries what no trial has shown: a click in Firefox, Safari, the back button, point 4's names and closed frames in each, a hub an agent starts as a background call, and the packed file on a phone. It tries them with its own page and a sketch, since visual-communication's pieces are tried in Chrome alone ([visual-communication:DEC-074-supports-chrome-alone] point 2);
  - in visual-communication, a listing command and its entry, with a first catalogue in project-kit to show;
  - in product-development, the same for its sketches, once its first version is on `main`.
- **The next batch** is point 6 in the hub, together with project-management's app: a server that shows the board, the command that starts it, a listing command that also reads its switch, and an entry. What the app shows is planned there.
- **No migration:** the hub is new, and nothing a project has changes.
