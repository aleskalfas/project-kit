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

`pkit hub open` opens one place in your browser for all of a project's apps. A *capability* is an optional part of pkit, such as product-development. An *app* is what a capability shows you as web pages, such as its sketches. The *backbone* is the part every project has.

![You open the hub, and it shows you the list of apps at one address. It reads from the project's settings what comes first, and asks the backbone for the apps, their pages and the state of pkit. Capabilities register through the backbone. Where an app needs a server, its capability brings one, which listens on a port of its own, and the hub reads from it. Asked to, the hub packs everything into one file to send to your phone.](ADR-131-hub-of-apps-system.svg)

- **One app fills the screen,** and a round button brings the list back.
- **The project says what comes first.**
- **A section called "pkit" is always there.** It shows the version, what is installed and what needs attention.
- **Apps register through the backbone,** and the hub, a small capability, is optional.
- **You see one address,** such as `http://localhost:24810/`, on your computer only.
- **Each app has a name of its own behind it,** so no other can read its data.
- **From the second batch, an app may have its own server,** on a port of its own, which you can open with or without the hub. It only shows things, and you start it by a command.
- **Later, if you ask once you have used one,** the hub starts servers and buttons work, after core's rules change. What needs your word, such as moving a card to Done or upgrading pkit, waits until the hub can tell your click from an agent's.
- **On your phone,** you read one file the hub packs, still untried there.
- **Versions** are shown, not kept as you asked, which would copy every page.

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

You asked that apps register in the backbone, versions are kept, and all come together in one integrated hub. You read mostly on your phone. You expect apps with servers of their own soon, project-management's first, and want to see which listens where. You also want to see pkit's state in the hub, and later manage it.

## Decision

**Capabilities register their apps through the backbone. A small capability, the hub, runs on your computer while you use it and shows the apps, and pkit itself, at one address, each kept apart. At first it only shows things.**

### How it works

A bicycle shop's project has product-development, with Sketches, listed first in the hub's settings, and visual-communication, with Components.

1. **You run `pkit hub open`.**
2. **It asks each app for its pages.** Sketches has "Bike repair".
3. **The browser opens the list,** with "pkit" last, saying that a newer version exists. You choose "Bike repair", and it fills the screen.
4. **For your phone, an agent runs `pkit hub pack`** and sends you the file.

### 1. Apps register through the backbone

- **The backbone** collects, checks and runs what capabilities offer each other ([COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md)).
- **The hub is a small capability,** an optional dependency of each capability with an app. Without it, the app's own command still works.
- **Chosen over** the hub in the backbone, your first thought, which every project would carry, used or not.

### 2. One app fills the screen

- **One page with a small script** keeps each app in a frame as you left it.
- **It names the project, folder and branch,** when each page was made, and if a newer one exists.
- **Chosen over** a page around each app, where an app starts afresh at each return.

### 3. The project says what comes first

- **First, a short list in the hub's settings.**
- **Then a capability whose agent is the project's default.** The rest follow by name, and "pkit" stands last.
- **Chosen over** a priority each app gives itself, since each would put itself first.

### 4. One address for you, and a name for each app

- **The address** is `http://localhost:<port>/<capability>/<app>/<place>`. The backbone gives each copy of the project 20 ports, computed from its folder, so bookmarks last and two copies can run. The hub takes the first.
- **The app loads from one name of its own,** such as `sketches--product-development--24810.localhost`, so none reads another's data or cookies.
- **It loads and sends only under that name,** since it may show what strangers wrote.
- **The price:** before macOS 26, Safari does not know such names.
- **Chosen over** one address for all, where apps share storage, and a port instead of a name, where apps share cookies.

### 5. Who may open it

- **You or, while it only shows things, an agent.**
- **Other web pages can neither read nor frame it,** though programs on your computer can.

### 6. An app's own server, at first only to show things

- **You start it** by its capability's command.
- **You can open it straight,** without the list, and without the hub.
- **The backbone gives out the ports.** Each server keeps its own, and the hub passes on requests to read.
- **`pkit hub status` lists each app** with its port, whether it runs, since when, and its address.
- **The backbone ships the guard every server starts with,** the hub's too. It refuses a foreign name and anything but reading, so another web page learns and changes nothing.
- **Chosen over** private socket files, since you want to see each server and open it yourself.
- **And over** the hub giving ports and guard, or running the server itself, since no server would then run without it.

### 7. Later, the hub starts servers, and buttons work

- **Built once** you have used an app's server started by hand, and ask for the hub to start it and for buttons. Core's records change first.
- **The hub starts a server** when you open its app, and stops it with itself.
- **A button runs pkit's own command,** and does what an agent may do without asking you, such as moving a card to In Progress.
- **What needs your word,** such as Done, "Upgrade" or "Install", shows the command to type, until those records find a way to tell your click from an agent's.
- **Chosen over** a press that counts as your word, since a program could press too.

### 8. Each capability makes its own pages

- **An app registers** its name, how to make its pages, and a command that lists them.
- **A page is one file that needs nothing beside it.**
- **`pkit hub pack` writes one dated file to send.** An app with a server gives a still picture, or is listed as "on the computer only".
- **The hub shows each app's version,** and earlier content it lists.
- **Chosen over** searching each capability's folders.

### 9. A section about pkit itself

- **It is always on the list,** so a project with no app still has something to see.
- **At first it only shows:** the version the project uses, and whether a newer one exists; each installed capability, with its version, what it is for and whether it has an app; those you could still install; and what pkit's own checks found, such as "2 agents are out of date".
- **The backbone answers,** afresh each time you open it, through `pkit status`.
- **After an upgrade the running hub says so,** and asks you to start it again.
- **Chosen over** registering it as an app, which only a capability can do, and a page made earlier, which goes out of date.

### 10. What is left out

- **Links between apps,** and a shared look.
- **The running hub on your phone,** which would open it to the network.
- **Windows,** where pkit does not run directly today.
- **A project's own apps.**

## Rationale

- **A browser or a phone may refuse.** What is still untried comes first. Where a phone fails, an agent sends one page.
- **One app proves little.** So two join now: visual-communication with a first catalogue, and product-development once its branch lands.

## Implications

- **What was tried:** the sketch page in the hub's frame, from files with no server, in Chrome and Firefox, and, in Chrome 159 on macOS 26.6, two apps framed under `<app>.<capability>.localhost`. Each of the two kept its own storage, could not read the hub's page and was refused its answers, and a cookie set inside the frame was not sent back. With point 4's one label and sandboxed frames, the same trial gave the same answers.
- **What private socket files had for them.** No web page and no other account on the computer could reach one, so a server needed no guard, no app could get one wrong, and there was nothing to give out or to be taken. The person still chose ports. They want to see which app listens where, open it straight in a browser and look at it with ordinary tools, and a socket file would be hard to observe. Socket files would not serve Windows either. The price is the guard below, which every server must start with, and that any program or account on the computer can read a running server, as it can a running hub.
- **The optional dependency.** Each capability with an app names the hub in its `requires_capabilities`, with a range of the hub's versions and `optional: true` ([COR-030](../../../.pkit/decisions/core/COR-030-capability-dependencies.md)). It still registers under the hub's role, as COR-053 has it. The dependency covers what an app shares with the hub: how it tells its place, what its listing answers, and how the hub passes requests on. The install, the upgrade and validation then report a hub of a version the capability does not work with. Without the hub, a command that makes pages makes them as before, and a command that starts a server starts it and gives its own address. The guard and the ports come from the backbone, so a capability with a server names the backbone release that ships them in its `requires_backbone`, and needs no hub for them.
- **Why the backbone gives out ports and ships the guard.** Three ways were weighed:
  - **The hub gives both.** A server then loads code from another capability's folder, which nothing does today, and shows only a still page where the hub is not installed. That is not what "optional" means to the person.
  - **The hub runs the server itself,** by one command of its own. No server runs without the hub then either, and the hub would run another capability's command that does not end, which core allows no capability before point 7's records.
  - **The backbone gives both,** chosen. A server runs the same with the hub or without it. Capabilities already load small shared modules of the backbone's from the project's `.pkit/` folder, such as the one that says who owns a file, so the route is known ([ADR-003](ADR-003-permission-core-code-home.md); [ADR-086](ADR-086-tool-access-reader.md) point 1). The hub and each server then run one guard of one version, so a fault in it is mended once.
  - **The price:** every project carries this one module, used or not. It holds no page and starts nothing by itself.
- **Saying that the hub is missing.** `pkit status` can do it today: it suggests a capability that ships with pkit and provides a role an installed one registers under (COR-053 point 8). `pkit capabilities install` says nothing of the kind. So the first batch has the install end with the same line for the capability it installed, where there is one. It is a suggestion alone, and installs nothing.
- **What point 6 rests on:** a command a person runs, which needs no change to core's rules, so servers need not wait for point 7. The backbone passes it to the terminal and sets it no time limit. The only command of another capability the hub runs is the app's listing, a query, through the backbone's means. Passing on a browser's request to read asks a server to answer, never to act, so it is not what [COR-077](../../../.pkit/decisions/core/COR-077-networked-slot-reads.md) point 5 leaves to a record of its own. That holds only while a request to read changes nothing, in the project or in a service, which an app declares and its review judges. The first request that changes something waits for point 7's records. COR-077 governs commands an entry names, not a server a person started, so the listing says which outside service a server reads, and the hub shows it beside the app.
- **What point 7 waits for:** a core record, and the architecture records that carry it out. They may be drafted earlier, and are accepted only once point 7's start holds, since the first server may change them. The record that decides how point 7 is built names it under `takes-up`. They change what an entry may name:
  - A command an entry names is a query: it ends within a bound and changes nothing ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md) points 6 and 8). A server the hub starts does neither. [COR-077](../../../.pkit/decisions/core/COR-077-networked-slot-reads.md) point 5 leaves a way for one component to have another act to a record of its own.
  - Only one module runs an entry's command, under a time bound ([ADR-057](ADR-057-backbone-engines-and-command-limits.md) point 2; [ADR-111](ADR-111-slot-entry-command-means.md) point 4). It would gain a run bounded by its caller's life instead.
  - "Upgrade" and "Install" in the section about pkit wait for the same records, which settle more for them ("How point 7 is to hold").
- **Edits to accepted records:** none. The guard is a shared module of the kind ADR-003 and ADR-086 already place, and no engine of ADR-057's, since a capability's script must load it. Registering uses connection points, the backbone's named places where one capability offers something and another uses it, as [COR-052](../../../.pkit/decisions/core/COR-052-slots.md), [COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md) and [ADR-111](ADR-111-slot-entry-command-means.md) decide them. A catalogue stays the kind of piece [visual-communication:DEC-092-catalogue-of-cases] decides, and project-management's switch stays as [project-management:DEC-030-capability-contributed-adapter-overlays] decides it, since its app's listing will only read it.
- **The connection point,** defined by the hub under a role of its own:
  - Entries from several capabilities are merged by id (`union`). An id starts with its capability's name, so two never share one.
  - A capability with an entry that is invalid, or written for another version of the point, is left out whole, with a warning that names it (`fallback`). The list shows that warning.
  - The hub runs each listing command through `pkit connections run`. An app whose run gives no answer, or one the hub cannot read, stays on the list with the reason.
  - It takes no command that reads over the network. An entry is written as data in the capability's package, not given by a command.
  - A project's file may suppress an entry, which hides that app. It cannot add or replace one: such an entry could name only a file of the project's own, never a capability's command, and the point's schema admits no such file (COR-052 point 8).
- **The order:**
  - The list lives in the hub capability's own project configuration, which the project owns and commits, so it holds for everyone in the project. It names capabilities, or one app, whose group moves with it. A name in it that fits nothing installed is skipped, and the hub says so below the list.
  - "pkit" stands last, since it is looked at now and then and the apps daily. The list may name it, as `pkit`, to move it up. Beside it on the list stands a short note where something needs attention, so standing last hides nothing.
  - An app's listing answer says whether an agent of its capability is the project's default. Where two capabilities say so, they stand by name.
  - project-management says so while its switch is on, which it knows by the file the switch writes in its own project folder. It reads no settings of the program that runs the agents. So it sees neither its own agent set there by hand, nor another one set there over a switch left on. The short list covers both.
- **The section about pkit:**
  - **Whose it is.** The hub draws it as part of its own page, at `http://localhost:<port>/pkit`. No app can take that address, since an app's holds two names. It is no entry of the connection point, so no project's file can hide it.
  - **What the backbone answers.** `pkit status` prints only text for a terminal today. It gains `--json`, one document kept to the contract for such documents ([ADR-097](ADR-097-machine-output-contract.md)), from the same reading as its text, so the two never disagree. It holds the version the project records, its pin, an upgrade left unfinished, and the latest release; each installed capability with its version, where it came from and the description its package gives; each capability that ships with the running pkit and is not installed; and each finding, as a sentence with the command that mends it.
  - **Whether a capability has an app** the hub knows itself, from the connection point.
  - **What pkit's own checks found** is what `pkit status` finds. `pkit validate` checks more and takes longer, and prints only text too. So the section names that command, and its findings may join later.
  - **The newer version is a read over the network,** which only the backbone makes, from where pkit's releases are kept. COR-077 governs the commands an entry names, and this is none, so the point still takes no command that reads over the network. `pkit status` looks today only in a project that pins its version, and gains it for the others. The hub asks first without the network, so the section never waits, and then for the latest release, whose answer it keeps for an hour. Where the look fails, the section says "not checked", never "up to date".
  - **In project-kit's own repository** no release is newer than its own files, so the section says that this is pkit's source.
  - **What a package says of itself** is shown as plain text, since a capability may come from another repository.
- **When pkit is upgraded under a running hub:**
  - The hub runs on with the code it started with, while its files and the backbone's have changed. So it loads all its own files at its start. Every few seconds it reads the versions the project records, its own among them.
  - Where one differs from its start, or an upgrade is under way, it runs no further command and passes nothing on. It keeps showing what is open, and says that pkit was upgraded and that it must be stopped where it was started, and opened again.
  - The lock files name the version their holder started with. So a second `pkit hub open` says the same of the running hub, rather than only open the browser. `pkit hub status` names a server from before the upgrade.
  - A hub that was uninstalled while it ran says so, and ends.
- **The hub while it runs:**
  - One process, in front in the terminal that started it. It ends with an interrupt or with that terminal. An agent starts it as a background call of its harness. No probe has shown that such a call ends with its session ([ADR-125](ADR-125-runs-told-by-lock.md), "Alternatives considered"), so the first batch tries it, and until then only a person opens the hub. Inside a Linux sandbox `pkit hub open` refuses and names the person's terminal, as `pkit workspace add` does ([ADR-127](ADR-127-cleanup-and-trees.md) point 4). `pkit hub pack` runs there. It asks the apps for their pages again, and reads the branch, each time the list loads or the tab comes back into view.
  - The project, folder and branch also stand in the tab's title.
  - For an open page it looks every few seconds at when the page's file last changed, which runs no command. Where the file is newer, or the listing names a newer page in its place, the hub's own page says so. It never reloads an app by itself, since that could lose what the person was doing.
  - It holds a lock while it runs, on a file in the folder the backbone keeps for ports and locks in this checkout, which git ignores and the cleanup lets go with its worktree. The file is a regular one, made once and never replaced, and names the port in use and when the run started. The hub passes the lock to nothing it starts, the browser included. So a second `pkit hub open` in the checkout finds it taken and only opens the browser. Two systems that share the folder, such as a Mac and a container on it, may not see each other's lock (ADR-125 point 5).
  - It listens on the computer's two own addresses, `127.0.0.1` and `::1`, and no other.
  - It hands out only the files the apps list, by the names they list, never a folder.
  - In the address the person sees, all that follows the app's name is the app's own place. An app tells the hub its place by a message, which the hub takes only from that app's frame and name, as plain text, and hands back when the address is opened again. Where an app tells none, the place is the page chosen from the list. The browser's back button goes back through the apps and places opened.
- **How ports are given out,** by the same module of the backbone's that holds the guard:
  - **The block.** A checkout, a worktree included, has 20 ports in a row, computed from its path. They lie between 20010 and 29989, below the ports macOS and Linux give out by themselves. That makes 499 blocks, and two of them are either the same or share no port.
  - **The first port is the hub's,** kept free for it where it is not installed, so installing it later moves no app.
  - **The file.** The backbone keeps the block and each app's port in a file in a folder of its own in this checkout, beside the locks. The module writes the file, under a lock, the first time the hub starts or an app's server asks. The file also names the checkout's path, so one that came with a copied folder is made anew.
  - **An app gets a port the first time its server starts,** the next one not given, and keeps it. An app without a server gets none. Nineteen servers fit in a block, and the twentieth is refused with a message that says so.
  - **An app's port taken by another program.** The server gets the next free port not given to another app, and the file keeps it from then on. Its command and `pkit hub status` say so. The hub's address stays the same, since the hub reads the port from the server's lock file. Only a bookmark of the port itself breaks.
  - **The hub's port taken by another program.** The hub takes the next free port of the block not given to an app, for that run alone, and says that bookmarks will not work. The apps' names hold the hub's port in use, so they change with it.
  - **Two checkouts that compute one block.** A checkout whose first port is held when its file is first written takes the next block instead, and keeps that. Where both had written the same block already, the second to run finds the ports taken, and the two rules above hold. Where the two never run at once, they share the hub's address and the apps' names, so also bookmarks and what the browser stores. The page says which copy it shows. For two checkouts that is a chance of 1 in 499; among twenty, about one in three that some two share.
  - **The hub or a server was killed.** The operating system lets go of its lock and its port, so the next start takes the same port. Where something it started still holds the port, that is a port taken by another program.
  - **`pkit hub status`** tries each lock, and reads the port and the start time from the file of each one that is held. It gives the hub's address, then each app's in the hub and its own. It names an app that has no server, one whose server does not run, and one whose port something else holds. It starts nothing and asks no server. Without the hub, each app's own command gives its address, and gives it again where the server already runs.
- **How points 4 and 5 hold,** from the first step:
  - A request whose `Host` is neither the hub's nor a registered app's name is refused, which stops a rebound name. Any request but one to read is refused, and so is a two-way connection. Another web page can still send a request to read, though it cannot see the answer, so reading never changes anything, in the hub or in an app. Each answer also says that only pages of its own origin may load it (`Cross-Origin-Resource-Policy: same-origin`), so another page cannot use it as a script or a picture.
  - An app's name is one label, at most 63 characters, that holds the app, the capability and the hub's port. Two labels, as in `<app>.<capability>.localhost`, would make a capability's apps one site, where one can set a cookie the other gets. With the port left out, two copies would share cookies, which ignore ports. The hub itself sets no cookie, since `localhost` is shared by every copy.
  - Each app's page carries a content policy: it loads from and talks to its own name alone, and only the hub may frame it. Nothing may frame the hub's page.
  - A content policy on the app's page does not stop the page from going elsewhere. So the hub's own page lets its frames show the apps' names alone (`frame-src`), and each frame is sandboxed: it keeps its own name, runs scripts and may open a new tab, where a link that leads out opens, but cannot move the hub's page. One app's frame could still go to another app's name, so an app takes nothing from an address but its own place. A faulty app could still put something in a link the person clicks.
  - Another account on the computer could read the pages of a running hub.
  - A closed frame with no name was weighed too, in place of a name for each app. A server shown in one could not know its own page.
- **How point 6 holds:**
  - **The guard** is a module the backbone ships in the project's `.pkit/` folder, in Python and with its standard library alone, as its other shared modules are. No area there fits it, so it takes a folder named for its purpose (ADR-003). A project may already keep an area of its own under that name, so the upgrade that brings the folder stops there first, as it does today for `lifecycle`. An app's server loads it from there, and writes only its answers. The hub loads it too, with the names of its apps among those it admits. The guard asks for the app's port, holds the app's lock while it runs, listens on `127.0.0.1` and `::1` alone, and hands the app only the requests it lets through. A second start finds the lock taken, and gives the running server's address. Inside a Linux sandbox it refuses, as the hub does.
  - **What it refuses.** A request whose `Host` is not `localhost`, `127.0.0.1` or `[::1]` with the server's own port, which stops a rebound name; any request but one to read; and a two-way connection. The hub checks the name the browser asked for, then passes the request on under the server's own.
  - **What it does not stop.** Another web page can still send a request to read, and gets no answer it can use. So the guard holds only while reading changes nothing, which an app declares and its review judges.
  - **The hub passes requests on only while the server's lock is held,** to the port its file names. So after a server was killed, another program on that port is never shown as the app. Where the lock is free, the hub says "not running", with the command that starts the server.
  - **Opened straight,** an app is shown at `http://localhost:<its port>/`, without the list or the name of its own. The guard sends the content policy of points 4 and 5 for that address, and lets no page frame it. The hub puts its own policy in its place on what it passes on. To the browser all apps opened so are one `localhost`, which shares cookies between ports, so the guard passes no cookie either way there. An app's own links are relative, since it is shown at two addresses.
  - **A ready-made tool** does no `Host` check that anyone may count on. The hub's own check does not help, since the tool's port stays open beside it. So a tool joins only where it can be told its port and to listen on this computer alone, refuses foreign names itself, and changes nothing at the request of another page. The review of its capability judges that by trying it. Any other tool stays out. A server in a language that cannot load the guard is held to the same.
  - **Only the server reaches outside services,** never the app's page. It runs any database it needs.
  - **A database** a server runs takes no port of the block. It listens on no port, or asks for a password, since the guard does not stand before it.
  - **A server tells its page of a change** through an answer it keeps open, which is still a request to read. So project-management's board asks GitHub now and then, and says when it last did.
  - An app keeps nothing it needs in the browser, which may forget what a framed site stores.
- **How point 7 is to hold,** which the records it waits for settle:
  - What a server asks for: refusing foreign names is not enough once a request changes something, since another web page can send one straight to the server's port. So no server takes a change before those records decide its proof. They start from a secret the hub makes anew at each start, gives to the servers it starts, never on a command line, and adds to what it passes on, never showing it to a page. The other way is a key the person gives. The guard checks the proof, so no app does. An app opened straight has none, so it stays to read.
  - Who may press: at the hub, a change must carry the app's own `Origin`, and so must a two-way connection. Any other request must be the browser opening a page, or say by `Sec-Fetch-Site` that it comes from the app's own page. The records also decide whether the hub asks for a key only the person's terminal shows, and whether an agent may still open a hub that has buttons.
  - What a press may do: a server runs pkit's commands with no terminal, and never with an option that states the person's authorisation, such as `--yes` or `--bypass`. So a command that asks for the person's word refuses, as `pkit pm move-issue` does today for a card moved to Done, and the app shows the command to type. The records decide how such a run is marked, so that no log takes it for the person's own. No press accepts a record.
  - **"Upgrade" and "Install"** always need the person's own word, whatever an agent may run by itself. Each first shows what it would change, from the previews pkit has today: `pkit upgrade --dry-run`, and `pkit capabilities install <name>` with `--plan` and with `--dry-run`. Before either is built, the records settle:
    - how a press is known to be the person's, such as by the key only their terminal shows;
    - that "Install" brings in code that runs on the computer and rules that bind the project's agents, and that running it is the consent to those rules ([COR-070](../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md) point 3). So the preview shows both;
    - that "Upgrade" replaces the hub's own code and the guard's. So they say what runs the upgrade while the hub and the servers stop, what opens the new hub, and where the person reads that an upgrade stopped half way;
    - what becomes of the questions either command asks only at a terminal;
    - on which branch the changed files land, so that they reach the default branch as any change does.
  - The hub starts a server through a process of the backbone's that holds one end of a pipe to the hub. When the hub ends in any way, the pipe closes, and that process ends the server's process group. That may miss some of what the server started: the backbone's runner starts an outermost run in a session of its own, so a check that a server's command runs lies outside the group. The records decide how such a run ends.
  - Stopped in the ordinary way, the hub takes no new change and lets one under way finish. A second interrupt does not wait. Where the hub is killed, a change may be cut short.
  - Where the helping process was killed too, the next start ends a server only where the backbone reads it as the recorded process, and otherwise names it for the person ([ADR-103](ADR-103-process-liveness-reading.md)).
  - Nothing restarts a server by itself. The others go on. How long the hub waits for one to be ready is set once a real server has been measured.
- **The packed file** stays in the project's folder ([COR-084](../../../.pkit/decisions/core/COR-084-one-place-and-cleanup.md) point 1), in its folder for working files, which is never committed. A person may name another place for it.
- **Closed off in the packed file.** The file has no names to keep pages apart, so each stands in a sandboxed frame with no site of its own. A page there has no storage, and must work without it.
- **What the packed file shows of pkit:** the same section, last on the list, as it stood when packed, with that date. It has no buttons later either. Where the look for a newer version failed, as it may where an agent packs inside a sandbox, it says "not checked".
- **Packing sends nothing of the project,** and starts no server. The command prints where the file is and its size, about 450 KB for the mock-up's two apps, while a full catalogue can be a project's largest piece. Where a phone's preview runs no scripts, the file says to open it in a browser. Whoever gets the file can read every page in it.
- **The running hub on a phone** would also need other names than `.localhost`, which on the phone means the phone.
- **Windows.** The backbone runs an app's listing on POSIX systems only ([ADR-111](ADR-111-slot-entry-command-means.md), Implications), so the hub waits for pkit itself there. Nothing in how servers listen would have to change.
- **Pages may be on one computer only.** visual-communication's need not be committed, so a fresh copy of the project has none.
- **Libraries.** The first step names none beyond what its language ships. Whether passing requests on to a server needs one is a choice of its own, made then by the project's way of choosing libraries.
- **A record in the hub capability** states what an app registers and what its command answers, since this record stays in project-kit and capabilities written elsewhere need that contract. It holds:
  - that a page is one file that needs nothing beside it, and works without storage;
  - that listing makes no page, so a page stays as it was until its capability is asked to make it again;
  - that an app's name fits in one label with its capability's and the port, that neither name holds two hyphens in a row, and that no app is named `xn`, which browsers read as a mark of their own;
  - the message by which an app tells its place;
  - that a server starts with the backbone's guard, never picks a port and links to itself by relative links, and what a ready-made tool must do in its stead;
  - the limits of points 5 and 6.
- **The backbone's reference** states how a server loads the guard and asks for its port, since a capability needs that without the hub, and the document `pkit status --json` prints.
- **What a listing answers.** It says of each thing it lists what kind it is and, for a file, when it was made. A file is the only kind at first, so a server can join as a second. For a server it gives no port, which the hub knows itself. It gives the command that starts it, the outside service it reads and, where its capability made one, the file of a still picture with its date. The hub lists a kind it does not know as needing a newer hub.
- **The work,** sliced once this record is accepted. The first batch:
  - drafts of the records point 7 waits for, as a Task of their own that claims nothing;
  - in the backbone, the line an install ends with where a capability that is not installed would answer the one it installed; the module with the guard and the ports, whose first user is the hub itself; and `pkit status --json`;
  - the hub capability, its connection point, its commands `open` and `pack`, its page and the section about pkit. First it tries what no trial has shown: a click in Firefox, Safari, the back button, point 4's names and closed frames in each, a hub an agent starts as a background call, and the packed file on a phone. It tries them with its own page and a sketch, since visual-communication's pieces are tried in Chrome alone ([visual-communication:DEC-074-supports-chrome-alone] point 2);
  - in visual-communication, a listing command, its entry and the optional dependency, with a first catalogue in project-kit to show;
  - in product-development, the same for its sketches, once its first version is on `main`.
- **The next batch** is the rest of point 6: a server's use of the guard and the ports, the hub passing requests on, and `pkit hub status`, together with project-management's app: a server that shows the board, the command that starts it, a listing command that also reads its switch, an entry and the optional dependency. What the app shows is planned there. First it tries, in each browser, what no trial has shown: a request passed on to a port, an answer kept open through the hub, an app opened straight, with the hub and without it, and a request from a foreign page and under a rebound name, sent to the hub and to the port.
- **No migration:** the hub, the backbone's module and the new form of `pkit status` are new, an optional dependency adds to what a package declares, and nothing a project has changes.
