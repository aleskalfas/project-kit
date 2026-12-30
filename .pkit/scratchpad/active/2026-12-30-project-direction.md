---
authors:
  - Aleš Kalfas <kalfas.ales@gmail.com>
started: 2026-12-30
---

# Project direction: how a project knows where it is going when its sessions end

Exploratory note (COR-012, #4342). It works at the level of concepts, so it names no command, file or tool as the answer until the concepts are agreed. It retires by producing records and the issues that build them.

## The question

Agents carry a project's work in sessions, and a session forgets: it ends, or it runs so long that its history is shortened again and again. **How does a project keep its direction, across several lines of work and several levels of managers, so that no session's memory is ever needed to know what is pursued, why, what was set aside, and what comes next?**

## What goes wrong today

Measured or seen in project-kit in December 2026, in one project-manager session that ran for a month:

- **The plan lives in the conversation.** In two weeks the session's history was shortened 20 times. Whole lines of work, and questions waiting for the maintainer, stood only in the shortened text.
- **A change of focus loses the old one.** The maintainer turns to something new in the middle, and the manager neither returns to what it left nor keeps it running beside the new.
- **More opens than closes.** In 30 days, 399 issues opened and 319 closed. 658 are open, 445 of them in no milestone.
- **The tracker hides what was set aside.** EPIC #943, "never lose work direction across parallel clones", was postponed on 26 September until two capabilities existed. One is finished and the other is still open. Meanwhile the EPIC reads "in progress", at high priority, and only its body says that it waits.
- **One session holds every role.** It talks, plans, designs, sends out builders and merges, so the maintainer's questions wait behind its work. Seats that would split these roles exist, and project-kit has never used them. The note does not yet know why.

**The memory test (30 December).** Six fresh managers took over from that session, without its conversation, and answered ten questions on 59 facts. With the tracker and the repository alone they got 24. With the lines of work also written down, as one text for each, they got 47. With them kept in an append-only trail, read through a tool, they got 50. One set of notes was written for each form, so the last two are not told apart. Nearly half of what the written lines gained lay in three questions: what waits for the maintainer's answer, what he refused, and what may be merged without him. On how one line of work grew from another the tracker did almost as well. The notes were written afterwards from the whole conversation, so the test shows what a record is worth, not that a busy manager keeps one.

## What exists already

- **The hierarchy of work:** EPIC, Feature, Umbrella, Task (project-management DEC-004), with waits between them (DEC-085) and milestones (DEC-016).
- **Seats:** planners, leads and workers, each in a clone of its own, taking Tasks from pools (DEC-059, DEC-061). A planner directs workers by message (DEC-081). A run of one planner and two workers was recorded on 4 December.
- **State issues** for shared data that changes with no review (DEC-058).
- **`show-ladder`,** which says what is done, running, ready and waiting.
- **EPIC #943's design:** a note of what was done and what is next on each Task, and one command that says where a clone was. Not built.

All of this is about **work**: which Task, whose, in what state. An EPIC also says why it was opened, and an issue has a priority. But nothing records what was set aside and what brings it back, the order between lines of work, a pursuit that has no Task yet, or what the person has allowed, refused and not yet answered.

## Concepts, as a first proposal

**1. Work and direction are two things.** Work is what is to be built, and lives in Tasks. Direction is what we pursue and why: the goals, their order, what was set aside and what brings it back. Every Task can be in order and the direction still lost.

**2. A focus is the unit of direction.** One pursuit, with its goal, why it was opened, its next step, and what would end it. For example: "Find where our web apps are weak. Opened since we don't know our gaps. Set the start page aside. Next: one trial. Ends when its gaps are mended or written down." Its work is Tasks, which it names.

**3. The plan is the tree of focuses, with an order.** The goal is the root, and a focus stands under the one it **serves**. Nothing else makes the tree. Three other links cross it: what a focus **grew out of**, what it **waits on**, and what it was **set aside for**. At any moment each focus is running, set aside, waiting, planned or ended.

**4. What the person has said is recorded beside the plan.** The questions that wait for an answer, the permissions given and how long each holds, and what was refused. Some bind on one focus, and some on all of them. A next shift that lacks them asks again, proposes what was refused, or takes a permission it does not have.

**5. Changing the plan is an act of its own.** Nothing new starts until its place in the tree is recorded, with what it displaces. The person sees that before the work moves: "this sets the start page aside; the merges go on". So a change of focus never silently drops the old one.

**6. A manager is a role, not a session.** A session is a shift: whoever works the next one reads the plan and goes on. What the next shift needs is recorded when it happens, never at the end, since a session does not know when it ends.

**7. Each level holds its own part, and only its holder writes it.** The person holds the goal. A main manager holds the order between areas. An area's manager holds the focuses of its area. A builder holds one Task. Each reads the level above as its goal and the level below as a summary, never its detail. This meets an accepted decision: directing a session by message has one level, with no chain (DEC-081 point 3). A main manager that only holds the order in the plan, which area managers read, may leave that decision standing. One that sends area managers directives reopens it.

**8. The record decays unless closing is somebody's duty.** The guide of the maintainer's cognition trail warns of it: each entry can be right while the picture is stale, since nobody closed what had finished. So something must show what looks finished, forgotten or too much at once, and someone must answer it.

## The units, from the highest to the lowest

A first proposal, for discussion. It asks two questions apart: **what** is pursued, and **who** holds it.

![A goal at the top, two focuses under it, one running and one set aside, then results and tasks, with who holds each beside it, and the eight levels to test below](2026-12-30-project-direction-units.svg)

| Unit | The question it answers | Example | Ends when | Held by |
|---|---|---|---|---|
| **Goal** | Why do we do any of this? | Agents rewrite two projects almost alone, in good quality | The person says it is reached | The person |
| **Focus** | What do we pursue now to get there, and what waits? | pkit keeps its direction without a session's memory | Its stated end is met, or the person drops it | A manager |
| **Result** | What can somebody use that they could not before? | A fresh manager takes over and goes on | Its criteria are met | A manager |
| **Task** | Which one change does one builder make? | The plan page lists what waits for the person | It is merged | A builder |
| **Step** | What next, within the Task? | Write the test | It is done, and nobody needs it later | A builder |

- **A step is not recorded.** It lives in the builder's session, and may be lost with it: the next builder reads the Task and what is on its branch.
- **A focus may hold focuses,** so nothing needs a level between goal and focus. It may end in an answer instead of a Result, as a trial does. A pursuit may change its size, from Task to focus or back, and keeps its history when it does.
- **A Result and a Task exist today,** as Feature and Task. An EPIC lies between a Focus and a Result, and which of the two it is stays open (question 3).

**Two things stand beside the tree,** recorded as well:

- **A question for the person:** what it asks, what it holds up, and since when. It ends with his answer, or when he drops it.
- **What stands until he changes it:** permissions, refusals, and upkeep that never ends.

**Three things are not levels,** and cross the units:

- **An area,** today a workstream: which part of the project, such as web or project management. It says who looks after a focus.
- **A milestone:** by when, or before which release.
- **A session:** who is on shift now. It holds nothing that another needs.

**The roles, each holding one part:**

| Role | Decides alone | Asks the one above about | Never holds |
|---|---|---|---|
| **The person** | Goals, what is dropped, rules, money | | The state of a Task |
| **Main manager** | The order between areas, within the goal | A change that sets aside what the person asked for | How a Task is built |
| **Area manager** | How its focuses are cut into results and Tasks, and who builds | A focus that needs another area, or more time than agreed | Other areas' focuses |
| **Builder** | How its Task is built | A Task that cannot be done as written | Anything beyond its Task |

A small project folds the roles: one manager is both the main and the only area's.

## The words, and what the cognition trail already decided

The maintainer's cognition trail is a tool he built for this in another project, with nineteen accepted decisions. Its words were compared with the note's, first from its guide and then from the decisions, which corrected much of the first comparison. **Until he agrees, the rest of the note keeps the words it has.**

**The words to take:**

| Word | What it means there | What the note does with it |
|---|---|---|
| **Trail** | A line of work toward a destination, which holds focuses. Several are open at once, and one may hold others | Take it: the bigger thing every reader of the month missed |
| **Focus** | One directed piece of a trail. It may hold others | The same |
| **Intention** | The "why now" of a step, written before the step | Take it |
| **Pursuit** | A trail or a focus, never a single Task. Used, and never defined | Define it so. The month's "165 pursuits" counted 25 Tasks too, so 140 are pursuits in this sense |
| **Planned, active, closed** | Closed says how: done, abandoned or carried forward | Take them, with the reasons |
| **Paused** | It waits on another trail or focus, and goes on by itself once that ends | Take it, for that alone |
| **Parked** | Set aside on purpose, with a reason. It never comes back by itself | Take it: the note's "set aside" |
| **Standing** | Meant never to finish. A mark beside the state, not a state | Take it, for the upkeep that found no goal |

**The words that differ, though they look alike:**

- **Goal.** There it is an item of the tracker that a trail or a focus aims at. Here it is why any of it is done, above every trail. The note keeps its own meaning.
- **Adopt and delegate.** There a transfer takes effect at once, and nothing records that the other side has taken it. That is the very hole the unattended build fell through, so the note needs an act of its own: *taken*.
- **Waiting.** What waits on a person or on the world has no word there, since paused waits only on other work. The note needs one, with what would end the wait.

**The units, then:** a **goal** the person holds, **trails** and **focuses**, each of which may hold others of its kind, and **Tasks**. "Result" goes, as a focus ends in something usable or in an answer. The twelve focuses of the tree below become twelve trails.

**A trail is no EPIC, and a focus no Feature.** The first comparison said so, and the decisions do not bear it out. An EPIC cannot hold an EPIC here, where a trail may hold a trail. A focus may cut across several Features, or have no Task yet. And the two say different things: the trail says what is meant, and the tracker what is. A trail or a focus names the EPIC, the Feature or the Tasks it works through. "The smallest version", below, starts from the issues all the same, and says when a trail beside them would be needed.

**What was learned there, the hard way:**

- **A rule alone does not hold.** Five failures came in one day, under rules that existed and were followed elsewhere in the same session. "Close your steps when your tickets merge" was then refused as one more rule. What was built instead hangs on commands that run anyway.
- **Under way is not the same as active.** What the plan says and whether work is attached are two facts, and one word for both misled its readers.
- **Closing and opening again loses the why.** So a piece of work moves, with its name, its intention and its history.
- **A view says what it leaves out.** A short list once hid two lines of open work, and nobody could tell.
- **An order between trails was refused there.** Order exists only among the steps of one trail. The note gives that order to a main manager, so it must say why it needs one.

**What it does not answer either:** a question that waits for the person, a hand-over nobody took, something parked for too long, and a ticket that reads "in progress" while its trail is parked. The month's serious losses lie mostly there.

## Levels of complexity, each one testable

Each level adds one difficulty to the one before. A design is tried from the lowest up, and a level counts only once its trial passes.

| Level | What is new | It passes when | Today, as far as we know |
|---|---|---|---|
| **1. One manager, one Task** | Work outlives a session | The session is killed in the middle, and a fresh one finishes the Task | Worked in the run of 4 December |
| **2. One Result of several Tasks** | An order | Every Task is done in an order that holds, and none is forgotten | Works |
| **3. Several builders at once** | Work side by side | Two builders finish without undoing each other | Worked with two workers on 4 December |
| **4. Several focuses, one manager** | A change of focus | A new focus arrives, and the old one runs on, or comes back at the right moment | **Fails.** Half of the new priorities in a month went wrong |
| **5. The order turns over** | Reweighing | What was set aside now blocks what runs, and the whole plan is right again at once | Fails with level 4 |
| **6. Several areas, a manager each** | Areas that affect each other | A change in one area reaches the manager of another before it breaks its work, and each hand-over is taken | Done by hand, by the person, who carries messages between sessions |
| **7. A main manager above them** | One order across areas | The person talks to one manager, and every area follows | Not tried |
| **8. Several projects under one goal** | Repositories, some private | A goal's focuses in two projects stand in one plan | Not tried |

**The month's cases are the first tests.** Each of the 47 serious losses names the moment to replay, a question and the right answer. Some describe one event twice, so they are fewer than 47 separate events.

- **First, unasked.** The history is played up to the event that should have brought the thing back, and the test is whether the manager's next message raises it. A question would give the trigger away.
- **Then, asked.** The easier score: does it know when asked?
- **Half are kept back** and not looked at while the design is made, since the design was drawn from them.
- **By hand on one live session beside it,** as "Questions to decide" says, since replays cannot show whether a busy manager keeps the habits.

They hold private plans, so they stay outside this repository.

**Three questions are asked at every level,** so that a trial at one can be compared with the next:

1. Kill any session. Does a fresh one go on, with nothing lost?
2. Ask "where are we?". Is the answer right, and does it take a minute?
3. Look at what has ended. Is it closed, and what was waiting for it moving?

## A month of real work, held against this

To try the units before anyone accepts them, the whole month of project-kit's four sessions was mapped onto them (28 November to 30 December): some 2,000 messages from the maintainer, 285 changes merged, and 160 times that a session's history was shortened. Six readers mapped the pursuits, five judged the changes of course and the losses, and two followed each loss through the shortened histories. Each case was judged once, by an agent, so the numbers show a direction and are no measurement.

**The units hold for most of it.** Of some 155 pursuits, about nine in ten were a Task, a Result or a focus. What did not fit was the same for every reader:

- **Something bigger than a focus and smaller than a goal** (16 times), which held up to ten focuses. Milestones were bent to serve as it.
- **Size changes on the way.** One Task grew into twelve, and a remark into a Feature.
- **A question that waits for the person** is a thing of its own. Some 270 were asked. One was asked ten times and then vanished.
- **Work that ends in an answer,** such as a trial or a comparison.
- **What never ends:** upkeep, and agreements on what agents may decide alone.

**The tracker showed the wrong state.** Of 31 pursuits set aside or waiting at the month's end, 16 still read "in progress" or "in review", and 8 had no open issue.

**218 changes of course, about two in three handled right:**

| The person | Right |
|---|---|
| replaces the old work | 91% |
| corrects it | 78% |
| adds something beside it | 56% |
| sets a new priority | 50% |

Ending the old work goes well: 86% where it should have ended. Keeping it running beside the new often does not (57%), nor does bringing it back (64%). Where the manager said what the new topic moves, 70% went right, and where it did not, 28%. Yet three in four of the failures had been announced, so saying it is not enough. Where the person's words left the kind of change open, 42% went right.

**179 losses of focus.** The person noticed 98, the manager 35, and nobody noticed 45. What was dropped stayed silent for four days in the middle case. In 49 the manager may have known, and the person lost the picture because of how it was told.

**What the shortened history did,** in the 109 losses it could have touched:

- 38 dropped out of it, most of them step by step: first the reason goes, a bare number stays, and then a whole list is cut at once
- 32 stayed, but too blurred to act on
- 34 stood there clearly, and the manager did not act on them
- 5 were never in it

**Half of the 109 had a ticket,** and were lost all the same. So a record alone is not enough.

**One of them stands for many.** The first unattended build, the heart of one milestone, was moved to another session's milestone, and a day later the maintainer agreed with one session that it was the other's. That other session was never told. Each believed that the other had it, and each told him so. Nobody built it for nine days.

## The month's work, placed in the tree

Every pursuit the readers found was given one place: 165 in all, some ten of them seen by two readers. **The three goals are the manager's guess,** put together from what the maintainer said, and wait for his word.

![Three goals with their focuses, how many pursuits belong to each and whether it runs, waits or is set aside; 27 pursuits with no goal; and one branch followed from its goal down to seven tasks](2026-12-30-project-direction-month.svg)

### Goal 1. Agents rewrite two projects almost alone, in good quality

| Focus | Now | Its results | Where the tracker has it today |
|---|---|---|---|
| **Agents write good code** (23) | set aside, until this note is agreed | **Done:** Python's checks, pages of good practice, a design brief first, a code reviewer that finds more. **Open:** JavaScript's checks, libraries agents may choose, boundaries between parts, a regular cleanup | EPIC #129, Milestones 13 and 14, Housekeeping |
| **Agents build good web apps** (5) | set aside, for the same | **Done:** the engineer builds a page by its rules. **Open:** a look at each page in a browser, one start page for all apps, a trial against others | EPIC #129, Milestone 14, two nowhere |
| **Agents build with nobody watching** (13) | running in another session | **Done:** a safe run, with sign-in and rules. **Open:** a count of an agent's runs, and the first task built end to end (#2290), which nobody has | EPIC #2287, Milestones 9, 12 and 14 |
| **Changes merge without the person** (4) | set aside, for the same | **Done:** the setting, and signs that hold a merge back. **Open:** the merge itself (#3385), and small questions that no longer reach him (#4308) | EPIC #2630, Milestone 14, Housekeeping |
| **Several sessions work on one project** (23) | waiting, for a shared way to keep data on GitHub (#3889) | **Done:** waits between tasks, clashes caught early, a planner with two workers. **Open:** a stuck task that reaches the person | Eight EPICs, Milestones 9, 10 and 12, Housekeeping |
| **Direction survives the end of a session** (2) | running: this note | **Open:** all of it | EPIC #943, Housekeeping |
| **The architecture of the rewrite** (3) | set aside, until pkit is ready | **Done:** its first section agreed. **Open:** the rest, and waits between repositories | Milestone 14, two nowhere |

### Goal 2. A person turns an idea into a product with pkit

| Focus | Now | Its results | Where the tracker has it today |
|---|---|---|---|
| **Validate a business idea** (10) | waiting, for a trial with people | **Done:** the first loop, a researcher, a hand-over to what builds it. **Open:** its outputs drawn | Milestone 10 |
| **Shape the product, up to its hand-over** (29) | running in another session | **Done:** sketches, a page to explore them, research with pictures. **Open:** the whole process on one page and the link to project management, both silent since 26 December, and the release that rests on them | One Feature (#3908) with its tasks flat under it, seven nowhere |

### Goal 3. What pkit draws looks professional

| Focus | Now | Its results | Where the tracker has it today |
|---|---|---|---|
| **Version 1 of the drawing tool** (11) | running in another session | **Done:** checks that tell a fault from a choice, a design loop the person steers. **Open:** the rest of its milestone | Milestone 7 |
| **Show pkit to others** (8) | waiting, behind the tool | **Done:** the deck on pkit, its brand. **Open:** the deck on capabilities, and where they are published | Milestones 7 and 11, two nowhere |
| **Ready for the first big product** (7) | running in another session | **Done:** a design reaches code. **Open:** a professional finish by default (#4338), the design process | Milestone 7, two nowhere |

### No goal

Twenty-seven pursuits, one in six: tests that are too slow (seven of them), a full disk, old drafts that block new work, upgrades of old projects, and command references. Each was needed. None was ever weighed against a goal.

### One branch, down to its tasks

**Goal:** agents rewrite two projects almost alone. **Focus:** agents write good code. **Result:** JavaScript, TypeScript and styles are checked (#3841). **Tasks:** #4314 and #4315 are done, #4316 is next, #4317, #4319 and #4320 are planned, and #4321 waits on two of them. The levels below the focus are what the tracker holds today. The two above it are what it lacks.

### What the tree shows

- **Twelve focuses hold the month.** That is few enough to see on one page, where the tracker shows some 650 open issues.
- **No focus matches one EPIC or one Milestone.** "Agents write good code" lies in two Milestones and in Housekeeping. Milestone 14 holds parts of five focuses.
- **Five focuses run at once, three wait and four are set aside,** with four sessions and one person to steer them. Goal 1 alone has seven.
- **Goals 2 and 3 hold nearly as many pursuits as goal 1** (65 against 73), though the maintainer calls goal 1 the ultimate one. Nobody chose that split, since nothing showed it.

## Four habits that carry most of it

Each of the 47 serious losses was given the one change that would most likely have saved it, by one reader's judgement. Four cover 39 of them:

| Habit | Losses it answers |
|---|---|
| **1. Look back at each end.** When something ends, whoever holds the plan goes through what waited, and asks whether what still runs serves its goal | 15 |
| **2. Tell the plan in the person's own words.** He can see it whenever he likes, and understand it without the files | 10 |
| **3. Keep his questions as things of their own,** until he answers or drops them | 9 |
| **4. A hand-over counts once the other side has taken it** | 5 |

- **The first is the weightiest.** A third of the losses that ran through a shortened history stood there clearly, and were passed over. No richer record mends that, only a moment at which somebody must look.
- **It must not be left to memory.** The replay below shows what looking back is worth, with the rule fresh before the manager. The cognition trail's own history says such a rule fades, so it belongs in a command that runs at each end anyway: the one that merges a change also shows what waited on it, and what has waited too long.
- **In five of its fifteen nothing was forgotten.** The work had left its aim, and nobody asked.
- **Naming the kind of a change of course** (beside, instead for now, instead for good, a correction) would have saved two on its own. It costs little, and a manager asks where the words leave it open.
- **What waits keeps its reason,** since a bare number is how things begin to be lost.

## The first habit, tried on the month

**The trial, 30 December.** Forty moments of the month were replayed at which something had just ended and a lost thing could still be seen. A manager with today's instructions wrote the next message, and one with the habit "look back whenever something ends" beside them. Neither was told that anything was missing. The plan and the scores were fixed first, two graders judged without knowing which was which, and half of the month's serious cases stayed unread.

| | Today | With the habit |
|---|---|---|
| Brought back the lost thing | 16% | 43% |
| Words in a message, in the middle | 232 | 258 |
| Other matters raised in a message | 1.6 | 2.5 |
| How easy to follow, from 1 to 5 | 3.5 | 3.3 |

- **It helps.** It was better in 13 moments, worse in none, and the same in 27. The gain, 27 points, passed the 25 set beforehand, though so few moments leave room for 15 to 41.
- **It costs little:** messages a tenth longer, and slightly harder to follow.
- **It is not enough.** In half of the moments neither manager raised the thing. The habit raises two things at most, and it mostly chose others that waited too. So much waited that the right one did not come up, which points to question 6, how much may be open at once.
- **What it leaves open:** each moment was tried once for each way. And a replayed manager has the habit fresh before it, where one in a long session may stop keeping it.

## What three months of a real trail show

The cognition trail ran beside a kanban board from July to October, wired into the commands that start and finish a ticket. The board there is what GitHub's issues are here. Its 2,537 events show which part of the wiring held.

**What a command wrote held.** Each ticket's start and end reached the trail, once five faults in the wiring were mended. **What was left to a person or an agent faded:**

- **14 trails and focuses were parked, and none ever came back,** though the tool has a command for it. At least one was rightly given up.
- **331 steps were planned, and 142 ever started,** half of those within hours. What was not started at once was seldom picked up.
- **In October 212 of 251 starts hung on one focus,** since it was the nearest. The log stayed true, and the map no longer said anything.
- **The one moment that made the manager look was the start of a ticket,** where a warning had to be cleared. 98 times it was waved through with a reason, the last ones all in the same words. How often it was acted on instead, the trail does not say. Nothing made the manager look when something ended.
- **A look at each session's start was decided, and never worked.** The command it runs fails, and nothing said so.

So the trail failed there at what the month's losses here ask for: bringing back what was set aside.

## The smallest version worth having

**The issues carry it.** The first draft of this had five pieces and a trail beside the issues, which each Task would have to name. That repeats what faded there: a link asked of an agent for each Task, which soon points at whatever is nearest. The issues here already have parents, waits and claims. So a trail or a focus **is an issue,** the parent of its Tasks, and says a little more than it does today. A trail beside the issues would earn its place only for an order between lines of work, or for one that cuts across several EPICs.

| Piece | What it does | What exists to build on | Evidence |
|---|---|---|---|
| **1. A page shown when a session starts,** and each time its history is shortened | What is active, what is parked and why, the open questions, work that is scheduled and that no session has claimed, and what the person has allowed and refused | A hook that already runs at both moments | **Strongest.** Such a page took fresh managers from 24 to 47 of 59 facts |
| **2. A trail says that it is parked,** with the reason and what brings it back | The parent issue carries it, and each view shows it over the "in progress" of its Tasks, which stay as they are | The parent issue, and the waits | 16 of 31 pursuits showed a wrong state |
| **3. A question for the person is kept,** with its age, until he answers or drops it | It appears on the page | The escalations project-management has decided and not built, for stuck Tasks alone (DEC-099) | Nine of the 47 serious losses |
| **4. A look back when something ends** | The command that merges or closes prints what waited on it | The waits, and a line that already says when a parent can be closed | **On trial.** See below |

- **Each pursuit has an issue.** Eight of those 31 had none, and nothing can show what is nowhere.
- **What brings a parked trail back** is an issue that closes, a date, or the person's word with a date to ask him again.
- **How the plan is told to the person** is no piece of this, and answers ten of the 47. It stands beside it, as a habit of each message.
- **They depend on work that is itself among the losses:** the escalations wait on a shared way to keep notes on GitHub (#3889).

**Why the look back is only on trial.** In the replay the habit was given to a manager as words. A command can print only what the tracker knows. In 26 of the 40 moments something was merged or closed, and in some 18 the lost thing had an issue to name. A command would print its lines at each merge, some ten a day, and lines that are always there stop being read. In one test on paper, what it would have printed is written down for each of the forty moments, from the tracker as it stood then. If the lost thing is among the lines in fewer than 17 of 40, which is what the habit reached alone, the piece is dropped.

## Cases to walk each answer through

- **C1. A new idea in the middle.** Three focuses run, and the person says "and this too".
- **C2. The order turns over.** A focus set aside now blocks the one that runs.
- **C3. The session dies** in the middle of a change of plan.
- **C4. Two areas touch each other.** One area's change breaks what another builds on.
- **C5. The person comes back after a week** and asks where we are.
- **C6. A focus is done** and nobody says so.
- **C7. Two managers change the plan at once.**

## Questions to decide, in this order

Each rests on the ones before it. The units and the levels above come first of all.

1. **What must the next shift find?** The least a fresh manager needs to go on, and no more.
2. **What does setting a focus aside do to its work?** Its running builders, and its ready Tasks, which a worker would still take.
3. **Is a focus something of its own, or an EPIC with more fields?** "The smallest version" proposes the second: the issue itself. A second tree beside the hierarchy of work can drift from it. The other way is an EPIC that also says what it was set aside for and what brings it back, with one record for the whole plan that holds the order and what the person has said. Yet a focus may cut across EPICs, or have no Task at all, such as a talk about a design.
4. **Who writes the record, and what makes them?** A rule alone does not. The task-inflation note (2026-11-16) shows filing rules that existed and did not fire, since the coordinator worked from memory after its history was shortened. The cognition trail came to the same, and hung its checks on commands that run anyway.
5. **Which levels of managers are there, and what may each decide alone?**
6. **How many focuses may run at once, and what happens to the next one?** Showing the excess does not stop it.
7. **What does the person see and approve when the plan changes,** without being asked about every small step?
8. **When does a shift end, and what starts the next one?**
9. **How do areas that affect each other learn of it?**
10. **Where does the record live?** In the tracker, in a trail of its own such as the maintainer's cognition trail, or both with one leading. Its decisions let the tracker sharpen what the trail says and never set it. A public repository cannot hold what is private, and one plan may span several projects.
11. **What of this belongs to the methodology, and what to project-kit's own use?** And what becomes of EPIC #943?

**The trial starts early, by hand, on one live session.** Whether a busy manager keeps the record true is the assumption that carries the most, and nothing has tested it. It needs answers to questions 1 to 4 only.

## Answers

None yet. Each is recorded here as the maintainer gives it, with the reason.
