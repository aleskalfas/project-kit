---
id: ADR-131
title: Capabilities register their apps through the backbone, and a small hub capability opens them all at one address
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
design-brief: true
nothing-to-carry-out:
  "11": "it says what the other points leave out."
deferred-builds:
  "7": "once a person has used an app's server started by hand, and asks for the hub to start it and for buttons."
  "10": "once a person has used the section about pkit, and asks for buttons in it."
---

`pkit hub open` opens the hub, one place in your browser for all of a project's apps. A *capability* is an optional part of pkit, such as product-development. An *app* is what a capability shows you as web pages, such as its sketches. The *backbone* is the part every project has.

![You open the hub, and it shows you the list of apps at one address. It reads from the project's settings what comes first, and asks the backbone for the apps, their pages and the state of pkit. Capabilities register through the backbone. Asked to, the hub packs everything into one file to send to your phone. Second, drawn dashed, comes an app's own server: its capability brings it, it listens on a port of its own, the hub reads from it, and you can also open it straight.](ADR-131-hub-of-apps-system.svg)

- **First: the hub,** with a section about pkit itself and visual-communication's catalogue. Sketches join once their branch lands.
- **Second: an app with a server,** project-management's board, only to look at. You start it by a command, and a port of its own lets you open it without the hub too.
- **Later, once you ask: buttons,** after core's rules change. What needs your word, such as Done or upgrading pkit, waits until the hub can tell your click from an agent's.
- **You see one address,** such as `http://localhost:24810/`, on your computer only. One app fills the screen, and a round button brings the list back.
- **Each app has a name of its own behind it,** so no other can read its data.
- **Apps register through the backbone,** and the hub, a small capability, is optional.
- **The project sets the list's order.**
- **On your phone,** you read one file the hub packs, still untried there. An app with a server is only a still picture in it, or "on the computer only".
- **Versions** are shown, not kept as you asked, which would copy every page.

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

You asked for one hub, where apps register through the backbone and versions are kept. You read mostly on your phone. You expect apps with servers soon, and want to see which listens where. You also want to see pkit's state there, and later manage it.

## Decision

**Capabilities register their apps through the backbone. A small capability, the hub, runs on your computer while you use it and shows the apps, and pkit itself, at one address, each kept apart. At first it only shows things.**

### How it works

A bicycle shop's project lists Sketches, product-development's app, first in the hub's settings.

1. **You run `pkit hub open`.**
2. **It asks each app for its pages.** Sketches has "Bike repair".
3. **The browser opens the list,** and soon a note beside "pkit" says that a newer version exists. You choose "Bike repair", and it fills the screen.
4. **For your phone, an agent runs `pkit hub pack`** and sends you the file.

### 1. Apps register through the backbone

- **The backbone** collects, checks and runs what capabilities offer each other ([COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md)).
- **The hub is a small capability,** an optional dependency of each capability with an app. Without it, the app's own command still works.
- **Chosen over** the hub in the backbone, your first thought, which every project would carry.

### 2. One app fills the screen

- **One page with a small script** keeps each app in a frame as you left it.
- **It names the project, folder and branch,** when each page was made, and if a newer one exists.
- **Chosen over** a page around each app, where an app starts afresh at each return.

### 3. The project says what comes first

- **First, a short list in the hub's settings.**
- **Then a capability whose agent is the project's default.** The rest follow by name, and "pkit" stands last.
- **Chosen over** a priority each app gives itself, since each would put itself first.

### 4. One address for you, and a name for each app

- **The address** is `http://localhost:<port>/<capability>/<app>/<place>`. Each copy of the project has 20 ports, computed from its folder, so bookmarks last and two copies can run. The hub takes the first.
- **The app loads from one name of its own,** such as `sketches--product-development--24810.localhost`, so none reads another's data or cookies.
- **Chosen over** one address for all, where apps share storage, and a port instead of a name, where apps share cookies.

### 5. Who may open it

- **You or, while it only shows things, an agent.**
- **Other web pages can neither read nor frame it,** though programs on your computer can.

### 6. Second, an app's own server, only to show things

- **You start it** by its capability's command, in a terminal window that stays open while it runs.
- **It has an address of its own.** The board is at `http://localhost:24811/` and, in the hub, at `http://localhost:24810/project-management/board/`.
- **Each app keeps its port,** or uses another for one run where that is taken, as the hub does.
- **The backbone's `pkit ports`** lists which app listens where, with or without the hub.
- **The backbone ships the guard every server starts with.** It lets through only requests to read, made to the right name, and keeps the answers from other web pages.
- **Chosen over** private socket files, since you want to see each server and open it yourself.

### 7. Later, the hub starts servers, and buttons work

- **Built once** you have used an app's server started by hand, and ask for the hub to start it and for buttons. It waits because that server may change what core's records must allow, and they change first.
- **The hub starts a server** when you open its app, and stops it with itself.
- **A button runs a pkit command an agent may run unasked,** such as moving a card to In Progress.
- **What needs your word,** such as Done, shows the command to type, until those records can tell your click from an agent's.
- **Chosen over** a press that counts as your word, since a program could press too.

### 8. Each capability makes its own pages

- **An app registers** its name, how to make its pages, and a command that lists them.
- **A page is one file that needs nothing beside it.**
- **`pkit hub pack` writes one dated file to send.** An app with a server gives a still picture, or says "on the computer only".
- **The hub shows each app's version,** and earlier content it lists.
- **Chosen over** searching each capability's folders.

### 9. A section about pkit itself

- **It is always on the list,** even in a project with no app.
- **It shows** the version in use, and whether a newer one exists; each installed capability, its version, its purpose and whether it has an app; those you could still install; and what `pkit status` found, such as "2 agents are out of date".
- **It never says that all is well.** What could not be read says "could not tell", and `pkit validate` finds more.
- **The backbone answers** each time you open it, but looks for a newer version once an hour at most. The note comes after the list, since it can take a while.
- **To upgrade or install,** it shows the command to type.
- **Chosen over** a page made earlier.

### 10. Later, buttons in the section about pkit

- **Built once** you have used the section and ask for buttons in it.
- **"Upgrade" and "Install"** first show what would change, and run only on your word. So they wait for core's records to tell your click from an agent's.
- **Chosen over** one step for all buttons, which would tie pkit's to an app's server.

### 11. What is left out

- **Links between apps,** and a shared look.
- **The running hub on your phone,** which would open it to the network.
- **Windows,** where pkit does not run directly today.
- **A project's own apps.**
- **Ready-made tools and databases** behind an app.

## Rationale

- **A browser or a phone may refuse.** What is still untried comes first. Where a phone fails, an agent sends one page.

## Implications

- **What was tried:** the sketch page in the hub's frame, from files with no server, in Chrome and Firefox, and, in Chrome 159 on macOS 26.6, two apps framed under `<app>.<capability>.localhost`. Each of the two kept its own storage, could not read the hub's page and was refused its answers, and a plain cookie set inside the frame was not sent back, which Firefox does send back, to that app alone. With point 4's one label, sandboxed frames, the guard and the content policies, a throwaway hub was then tried in Chrome 159, Firefox 148 and WebKit, Safari's engine (project-kit#4273). A click, the back button, storage of its own and an app's place work in all three, in the way this record says.
- **What private socket files had for them.** No web page and no other account on the computer could reach one, so a server needed no guard, no app could get one wrong, and there was nothing to give out or to be taken. The person still chose ports. They want to see which app listens where, open it straight in a browser and look at it with ordinary tools, and a socket file would be hard to observe. Socket files would not serve Windows either. The price is the guard below, which every server must start with, and that any program or account on the computer can read a running server, as it can a running hub.
- **The optional dependency.** Each capability with an app names the hub in its `requires_capabilities`, with a range of the hub's versions and `optional: true` ([COR-030](../../../.pkit/decisions/core/COR-030-capability-dependencies.md)). It still registers under the hub's role, as COR-053 has it. The dependency covers what an app shares with the hub: how it tells its place, what its listing answers, and how the hub passes requests on. The install, the upgrade and validation then report a hub of a version the capability does not work with. Without the hub, a command that makes pages makes them as before, and a command that starts a server starts it and gives its own address. The guard and the ports come from the backbone, so a capability with a server names the backbone release that ships them in its `requires_backbone`, and needs no hub for them.
- **Why the backbone gives out ports and ships the guard.** Three ways were weighed:
  - **The hub gives both.** A server then loads code from another capability's folder, which nothing does today, and shows only a still page where the hub is not installed. That is not what "optional" means to the person.
  - **The hub runs the server itself,** by one command of its own. No server runs without the hub then either, and the hub would run another capability's command that does not end, which core allows no capability before point 7's records.
  - **The backbone gives both,** chosen. A server runs the same with the hub or without it. Capabilities already load small shared modules of the backbone's from the project's `.pkit/` folder, such as the one that says who owns a file, so the route is known ([ADR-003](ADR-003-permission-core-code-home.md); [ADR-086](ADR-086-tool-access-reader.md) point 1). The hub and each server then run one guard of one version, so a fault in it is mended once.
  - **The price:** every project carries this one module and the command `pkit ports`, used or not. They hold no page and start nothing by themselves.
- **That home is decided now, and shipped with the second step.** In the first step the hub alone listens, so it carries the code for its port and its guard in its own folder. The path and the names of a module that capabilities load become a lasting interface, and no app's server has tried one yet. The second step moves the code to the backbone, and the hub then names that release of the backbone in its `requires_backbone`. The ports are computed the same way, so the hub's address stays. Its lock file moves too, so the new hub tries the lock at the old place as well, and finds a hub still running from before.
- **Saying that the hub is missing.** `pkit status` can do it today: it suggests a capability that ships with pkit and provides a role an installed one registers under (COR-053 point 8). `pkit capabilities install` says nothing of the kind. So the first step has the install end with the same line for the capability it installed, where there is one. It is a suggestion alone, and installs nothing.
- **What point 6 rests on:** a command a person runs, which needs no change to core's rules, so servers need not wait for point 7. The backbone passes it to the terminal and sets it no time limit. The only command of another capability the hub runs is the app's listing, a query, through the backbone's means. Passing on a browser's request to read asks a server to answer, never to act, so it is not what [COR-077](../../../.pkit/decisions/core/COR-077-networked-slot-reads.md) point 5 leaves to a record of its own. That holds only while a request to read changes nothing, in the project or in a service, which an app declares and its review judges. The first request that changes something waits for point 7's records. COR-077 governs commands an entry names, not a server a person started, so the listing says which outside service a server reads, and the hub shows it beside the app.
- **What point 7 waits for:** a core record, and the architecture records that carry it out. They are drafted once point 7's start holds, since the first server may change them. The record that decides how point 7 is built names it under `takes-up`. They change what an entry may name:
  - A command an entry names is a query: it ends within a bound and changes nothing ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md) points 6 and 8). A server the hub starts does neither. [COR-077](../../../.pkit/decisions/core/COR-077-networked-slot-reads.md) point 5 leaves a way for one component to have another act to a record of its own.
  - Only one module runs an entry's command, under a time bound ([ADR-057](ADR-057-backbone-engines-and-command-limits.md) point 2; [ADR-111](ADR-111-slot-entry-command-means.md) point 4). It would gain a run bounded by its caller's life instead.
- **What point 10 waits for:** a core record that says how a person's click is told from an agent's. Upgrading and installing are the backbone's own commands, and no entry names them, so point 10 needs none of what point 7 changes for entries. Where both points come to need that record, it is one record, and the point whose start holds first has it drafted and accepted. The record that decides how point 10 is built names it under `takes-up`.
- **What binds the records that points 7 and 10 wait for,** which settle the rest:
  - **A proof on each change.** Refusing foreign names is not enough once a request changes something, since another program or web page can send one straight to a port. So no server takes a change without a proof that these records decide. The guard checks it, so no app does. An app opened straight has none, so it stays to read.
  - **No option that states the person's word,** such as `--yes` or `--bypass`, is ever given by a press. So a command that asks for that word refuses, as `pkit pm move-issue` does today for a card moved to Done, and the app shows the command to type.
  - **No press accepts a record.**
  - **"Install" brings in** code that runs on the computer and rules that bind the project's agents, and running it is the consent to those rules ([COR-070](../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md) point 3). So what it shows first holds both.
  - **"Upgrade" brings in** new code for the hub itself and for the guard. So the records say what runs it while the hub and the servers stop, and where the person reads that it stopped half way.
- **Edits to accepted records:** none. The guard is a shared module of the kind ADR-003 and ADR-086 already place, and no engine of ADR-057's, since a capability's script must load it. Registering uses connection points, the backbone's named places where one capability offers something and another uses it, as [COR-052](../../../.pkit/decisions/core/COR-052-slots.md), [COR-053](../../../.pkit/decisions/core/COR-053-connection-points.md) and [ADR-111](ADR-111-slot-entry-command-means.md) decide them. A catalogue stays the kind of piece [visual-communication:DEC-092-catalogue-of-cases] decides, and project-management's switch stays as [project-management:DEC-030-capability-contributed-adapter-overlays] decides it, since its app's listing will only read it.
- **The connection point,** defined by the hub under a role of its own:
  - Entries from several capabilities are merged by id (`union`). An id starts with its capability's name, so two never share one.
  - A capability with an entry that is invalid, or written for another version of the point, is left out whole, with a warning that names it (`fallback`). The list shows that warning.
  - The hub runs each listing command through `pkit connections run`. An app whose run gives no answer, or one the hub cannot read, stays on the list with the reason.
  - It takes no command that reads over the network. An entry is written as data in the capability's package, not given by a command.
  - A project's file may suppress an entry, which hides that app. It cannot add or replace one: such an entry could name only a file of the project's own, never a capability's command, and the point's schema admits no such file (COR-052 point 8).
- **The order:**
  - The list lives in the hub capability's own project configuration, which the project owns and commits, so it holds for everyone in the project. It names capabilities, or one app, whose group moves with it. A name in it that fits nothing installed is skipped, and the hub says so below the list.
  - "pkit" stands last, since it is looked at now and then and the apps daily. The list may name it, as `pkit`, to move it up. Beside it on the list stands a short note of what was found or could not be told, so standing last hides nothing.
  - An app's listing answer says whether an agent of its capability is the project's default. Where two capabilities say so, they stand by name.
  - project-management says so while its switch is on, which it knows by the file the switch writes in its own project folder. It reads no settings of the program that runs the agents. So it sees neither its own agent set there by hand, nor another one set there over a switch left on. The short list covers both.
- **The section about pkit:**
  - **Whose it is.** The hub draws it as part of its own page, at `http://localhost:<port>/pkit`. No app can take that address, since an app's holds two names. It is no entry of the connection point, so no project's file can hide it.
  - **One reading, not one more flag.** `pkit status` prints its text part by part as it reads today. Where a part cannot be read, it mostly prints an empty section, and for the installed capabilities even "(none)". So the work restructures it: it first makes one reading of the project, and prints that either as text or, with `--json`, as one document kept to the contract for such documents ([ADR-097](ADR-097-machine-output-contract.md)). The two then never disagree.
  - **"Could not tell".** Each part of that reading holds either its answer or that it could not tell, with the reason. The text, the document and the section all say so, and none shows such a part as empty.
  - **What the document holds:** the version the project records, its pin, an upgrade left unfinished and, where asked for, the latest release; each installed capability with its version, where it came from and the description its package gives; each capability that ships with the running pkit and is not installed; and each finding, as a sentence with the command that mends it.
  - **Whether a capability has an app** the hub knows itself, from the connection point.
  - **No all-clear.** The section never says that nothing needs attention. Where nothing was found it says "`pkit status` found nothing", and names `pkit validate`, which checks more, takes longer and prints only text. Its findings may join later.
  - **After the list.** `pkit status` runs commands of capabilities, each stopped after thirty seconds at the latest. So the list never waits for it: the section and the note beside "pkit" say "reading" until the answer comes. The hub asks again each time the section is opened, and shows when it last read.
  - **The newer version is a read over the network,** which only the backbone makes, from where pkit's releases are kept. COR-077 governs the commands an entry names, and this is none, so the point still takes no command that reads over the network. The document holds it only where the caller asks by an option, which the hub does at most once an hour, keeping the answer between. No other run of `pkit status` gains the look, and the one its text makes today in a project that pins its version stays as it is. The section says when it looked. Where the look fails it says "not checked", never "up to date".
  - **Before there are buttons,** the section shows `pkit upgrade` and `pkit capabilities install <name>` to type. It may also show what `pkit upgrade --dry-run` says, which changes nothing in the project. It runs that only when the person opens it, since it may first fetch the newer release and take long.
  - **In project-kit's own repository** no release is newer than its own files, so the section says that this is pkit's source.
  - **What a package says of itself** is shown as plain text, since a capability may come from another repository.
- **When pkit is upgraded under a running hub:**
  - The hub runs on with the code it started with, while its files and the backbone's have changed. So it loads all its own files at its start. Every few seconds it reads the versions the project records, its own among them.
  - Where one differs from its start, or an upgrade is under way, it runs no further command and passes nothing on. It keeps showing what is open, and says that pkit was upgraded and that it must be stopped where it was started, and opened again.
  - The lock files name the version their holder started with. So a second `pkit hub open` says the same of the running hub, rather than only open the browser.
  - **A server started before the upgrade** runs on with its old code and its old guard, and can still be opened straight. The hub, started again, stops no server, since the person started it. It passes nothing on to that one, and shows in its place "started before the upgrade: stop it where it runs, and start it again", with the command. It tells one by the versions in the server's lock file, the backbone's and its capability's, where either differs from the project's. `pkit ports` names it too.
  - A hub that was uninstalled while it ran says so, and ends.
- **The hub while it runs:**
  - One process, in front in the terminal that started it. It ends with an interrupt or with that terminal. An agent starts it as a background call of its harness. No probe has shown that such a call ends with its session ([ADR-125](ADR-125-runs-told-by-lock.md), "Alternatives considered"), so the first step tries it, and until then only a person opens the hub. Inside a Linux sandbox `pkit hub open` refuses and names the person's terminal, as `pkit workspace add` does ([ADR-127](ADR-127-cleanup-and-trees.md) point 4). `pkit hub pack` runs there. It asks the apps for their pages again, and reads the branch, each time the list loads or the tab comes back into view.
  - The project, folder and branch also stand in the tab's title.
  - For an open page it looks every few seconds at when the page's file last changed, which runs no command. Where the file is newer, or the listing names a newer page in its place, the hub's own page says so. It never reloads an app by itself, since that could lose what the person was doing.
  - It holds a lock while it runs, on a file in this checkout, which git ignores and the cleanup lets go with its worktree. It lies in the hub's own folder at first, and from the second step in the one the backbone keeps for ports and locks. The file is a regular one, made once and never replaced, and names the port in use and when the run started. The hub passes the lock to nothing it starts, the browser included. So a second `pkit hub open` in the checkout finds it taken and only opens the browser. Two systems that share the folder, such as a Mac and a container on it, may not see each other's lock (ADR-125 point 5).
  - It listens on the computer's two own addresses, `127.0.0.1` and `::1`, and no other.
  - It hands out only the files the apps list, by the names they list, never a folder.
  - In the address the person sees, all that follows the app's name is the app's own place. An app tells the hub its place by a message, which the hub takes only from that app's frame and name, as plain text, and hands back when the address is opened again. Where an app tells none, the place is the page chosen from the list. The hub refuses a place with a part that is `.` or `..`, which would change the address it stands in. An app in the hub adds nothing to the browser's history. Its message says whether it went to a new place, the hub adds the step, and on the way back the hub hands the place to the app. So the browser's back button goes back through the apps and places opened, also after the page was loaded again.
- **How ports are given out,** by the same module that holds the guard:
  - **The block.** A checkout, a worktree included, has 20 ports in a row, computed from its path. They lie between 20010 and 29989, below the ports macOS and Linux give out by themselves. That makes 499 blocks, and two of them are either the same or share no port.
  - **The first port is the hub's,** kept free for it where it is not installed, so installing it later moves no app.
  - **The file,** from the second step. The backbone keeps each app's port in a file in a folder of its own in this checkout, beside the locks. The module writes it, under a lock, the first time an app's server asks. The file also names the checkout's path, so one that came with a copied folder is made anew.
  - **An app gets a port the first time its server starts,** the next one not given, and keeps it. An app without a server gets none. Nineteen servers fit in a block, and the twentieth is refused with a message that says so.
  - **"Taken"** means that something answers at the port on `127.0.0.1` or on `::1`, or holds it there without answering. The module tries to reach both addresses before it takes either. macOS may let a program take one address of a port that another program already serves on all of them, and a browser given `localhost` may choose either address.
  - **Where `::1` does not exist,** as in some containers, the server listens on `127.0.0.1` alone. The system's error tells that case from a port that is held, so it never reads as taken.
  - **A port that is taken.** The hub or the server uses the next free port of the block that is given to no app, for that run alone, says so, and tries its own again the next time. The file does not change. Bookmarks of its own address fail for that run. An app keeps its address in the hub, since the hub reads the port from the server's lock file. The apps' names hold the port the hub uses, so they change with the hub's. Where no port of the block is free, nothing starts, and the message says so.
  - **Two checkouts that compute one block.** The second to run finds the ports taken, and the rule above holds. Where the two never run at once, they share the hub's address and the apps' names, so also bookmarks and what the browser stores. The page says which copy it shows. For two checkouts that is a chance of 1 in 499; among twenty, about one in three that some two share.
  - **The hub or a server was killed.** The operating system lets go of its lock and its port. Connections that were open may hold the port for a minute more, though nothing listens. So each start asks the system to reuse such a port, or a restart at once would find its own port taken. Asking so is safe only because both addresses were tried first. Where something the killed process started still listens, the port is taken.
  - **`pkit ports`** is the one command that says which app listens where. It belongs to the backbone, which owns the ports and the locks, so it answers without the hub too, and the hub has no such command of its own. It tries each lock, and reads the port and the start time from the file of each one that is held. It gives the hub's address, and for each app with a port its own address, whether its server runs and since when, and whether something else holds its port. It starts nothing and asks no server. The hub's page shows the same, from the same module, and adds each app's address in the hub and the apps whose server never ran. A server's own command, started again, gives its address too.
- **How points 4 and 5 hold,** from the first step:
  - **By name and kind.** A request whose `Host` is neither the hub's nor a registered app's name is refused, which stops a rebound name. Any request but one to read is refused, and so is a two-way connection. Reading never changes anything, in the hub or in an app.
  - **By the headers of the answer.** Another site's page can still send a plain request to read: the name is right, and it is a read. What keeps the answer from that page is the browser, which shows a page another origin's answer only where the answer allows it. So the guard writes the headers that protect an answer itself, and drops each one of these kinds that an app gives, `Access-Control-Allow-Origin` above all. It never allows another origin, and says that only pages of the answer's own origin may load it (`Cross-Origin-Resource-Policy: same-origin`), so no other page can use it as a script or a picture.
  - **By where a request comes from.** From the start, the guard also reads `Sec-Fetch-Site`, by which a browser says whose page asks. It answers `same-origin`, and `none`, which is the person's own typing or bookmark. Any other it answers only where the browser opens a page: `Sec-Fetch-Mode` is `navigate`, and `Sec-Fetch-Dest` is `document` for the hub's name, or `iframe` for an app's. An app's name opened in a tab is sent on to the app's address in the hub, since Safari's engine hands a cookie that one name sets for all of `localhost` to every other name. `same-site` is among those refused, since browsers count every port of `localhost` as one site. A request without the header passes, since not every browser or tool sends it, and there the two rules above hold alone.
  - **The hub's own frames pass.** To a browser, `sketches--product-development--24810.localhost` is another site than `localhost`, so a frame's first request says `cross-site`, and passes because it opens a page in a frame. What the app's page then asks of its own name says `same-origin`. `Cross-Origin-Resource-Policy` stops no frame, unless the framing page asks for that, which the hub's does not. Another site may ask for an app in a frame in the same way, and the browser then shows nothing, since only the hub may frame it.
  - An app's name is one label, at most 63 characters, that holds the app, the capability and the hub's port. Two labels, as in `<app>.<capability>.localhost`, would make a capability's apps one site, where one can set a cookie the other gets. With the port left out, two copies would share cookies, which ignore ports. The hub itself sets no cookie, since `localhost` is shared by every copy. Before macOS 26, Safari does not know such names.
  - Each app's page carries a content policy, since it may show what strangers wrote: it loads from and talks to its own name alone, may use the scripts, styles, fonts and pictures that stand in the page itself, and only the hub may frame it. Nothing may frame the hub's page.
  - A content policy on the app's page does not stop the page from going elsewhere. So the hub's own page lets its frames show the apps' names alone (`frame-src`), and each frame is sandboxed: it keeps its own name, runs scripts and may open a new tab, where a link that leads out opens and which is free of the frame's limits (`allow-popups-to-escape-sandbox`), but cannot move the hub's page. One app's frame could still go to another app's name, so an app takes nothing from an address but its own place. A faulty app could still put something in a link the person clicks.
  - Another account on the computer could read the pages of a running hub.
  - A closed frame with no name was weighed too, in place of a name for each app. A server shown in one could not know its own page.
- **How point 6 holds:**
  - **What an agent could change.** The hub, the servers and the guard run from the checkout, and the files that name ports and hold locks lie there too. A sandboxed command can write all of these. So it could change what a server does once the person starts it, or have the hub show another program in an app's place. That is the gap [ADR-095](ADR-095-hook-out-of-reach.md) point 1 names for such code. project-kit#3213 is to close it for all of it, and this record does not.
  - **The guard** is a module the backbone ships in the project's `.pkit/` folder, in Python and with its standard library alone, as its other shared modules are. It lies in `lifecycle`, beside the modules capabilities already load from there. A folder of its own would say its purpose better (ADR-003), but no release adds an area until the full check of area names is built ([ADR-065](ADR-065-upgrade-runs-the-transition.md) point 13; project-kit#1600), and the second step need not wait for that. An app's server loads it from there, and writes only its answers. The hub loads it too, with the names of its apps among those it admits. The guard asks for the app's port, holds the app's lock while it runs, listens on `127.0.0.1` and `::1` alone, and hands the app only the requests it lets through. A second start finds the lock taken, and gives the running server's address. Inside a Linux sandbox it refuses, as the hub does.
  - **What it refuses.** A request whose `Host` is not `localhost`, `127.0.0.1` or `[::1]` with the server's own port, which stops a rebound name; any request but one to read; a two-way connection; and what another page asks for, by the rule on `Sec-Fetch-Site` above, here with no frame let through. The hub checks the name and the page a request came from, then passes the request on under the server's own name and without those headers.
  - **What it writes.** The same protective headers as at the hub, `Cross-Origin-Resource-Policy` among them, in place of the app's own.
  - **What it does not stop.** Another web page can still open an app's page, or send a request to read from a browser that does not say whose page asks, and neither gives it an answer it can use. So the guard holds only while reading changes nothing, which an app declares and its review judges.
  - **How a server runs and stops.** Until point 7 is built, each server holds the terminal window it was started in, one window for each server. Ctrl+C there stops it, and so does closing the window. Its lock and its port come free, and the hub says "not running".
  - **The hub passes requests on only while the server's lock is held,** to the port its file names. So after a server was killed, another program on that port is never shown as the app. Where the lock is free, the hub says "not running", with the command that starts the server.
  - **Opened straight,** an app is shown at `http://localhost:<its port>/`, without the list or the name of its own. The guard sends the content policy of points 4 and 5 for that address, and lets no page frame it. The hub puts its own policy in its place on what it passes on. To the browser all apps opened so are one `localhost`, which shares cookies between ports, so the guard passes no cookie either way there. An app's own links are relative, since it is shown at two addresses.
  - **Only the server reaches outside services,** never the app's page.
  - **A server tells its page of a change** through an answer it keeps open, which is still a request to read. So project-management's board asks GitHub now and then, and says when it last did.
  - An app keeps nothing it needs in the browser, which may forget what a framed site stores.
- **The packed file** stays in the project's folder ([COR-084](../../../.pkit/decisions/core/COR-084-one-place-and-cleanup.md) point 1), in its folder for working files, which is never committed. A person may name another place for it.
- **Closed off in the packed file.** The file has no names to keep pages apart, so each stands in a sandboxed frame with no site of its own. The page is put into the frame as a `data:` address, not as `srcdoc`, in which no link inside a page works. A page there has no storage, and must work without it.
- **What the packed file shows of pkit:** the same section, last on the list, as it stood when packed, with that date, "could not tell" included. It has no buttons later either. Where the look for a newer version failed, as it may where an agent packs inside a sandbox, it says "not checked".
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
  - from the second step, that a server starts with the backbone's guard, never picks a port and links to itself by relative links;
  - the limits of points 5 and 6.
- **The backbone's reference** states the document `pkit status --json` prints and, from the second step, `pkit ports` and how a server loads the guard and asks for its port, since a capability needs that without the hub.
- **What a listing answers.** It says of each thing it lists what kind it is and, for a file, when it was made. A file is the only kind at first, so a server can join as a second. For a server it gives no port, which the hub knows itself. It gives the command that starts it, the outside service it reads and, where its capability made one, the file of a still picture with its date. The hub lists a kind it does not know as needing a newer hub.
- **The work,** sliced once this record is accepted. The first step:
  - in the backbone, the line an install ends with where a capability that is not installed would answer the one it installed; and `pkit status` restructured into one reading, with `--json`;
  - the hub capability, with the code for its port and its guard, its connection point, its commands `open` and `pack`, its page and the section about pkit. First it tries what no trial has shown yet: Safari itself, a hub an agent starts as a background call, and the packed file on a phone. It tries them with its own page and a sketch, since visual-communication's pieces are tried in Chrome alone ([visual-communication:DEC-074-supports-chrome-alone] point 2);
  - in visual-communication, a listing command, its entry and the optional dependency, with a first catalogue in project-kit to show;
  - in product-development, the same for its sketches, once its first version is on `main`.
- **The second step** is point 6: the backbone's module with the guard and the ports, moved there from the hub, `pkit ports`, and the hub passing requests on, together with project-management's app: a server that shows the board, the command that starts it, a listing command that also reads its switch, an entry and the optional dependency. What the app shows is planned there. First it tries what no trial has shown:
  - in each browser, a request passed on to a port, an answer kept open through the hub, an app opened straight, with the hub and without it, and a request from a foreign page, from a page on another port of `localhost` and under a rebound name, sent to the hub and to the port;
  - on macOS and on Linux, a port another program serves on one address, on the other and on all of them, a computer without `::1`, and a restart at once after a kill with a page still open;
  - a server started before an upgrade, met by a hub started after it.
- **No migration:** the hub, the backbone's module, `pkit ports` and the document of `pkit status` are new, an optional dependency adds to what a package declares, and nothing a project has changes. The text of `pkit status` comes to say "could not tell" where it left a part empty, which its changeset names.
