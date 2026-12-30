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

**4. What the person has said is part of the plan.** The questions that wait for an answer, the permissions given and how long each holds, and what was refused. Some bind on one focus, and some on all of them. A next shift that lacks them asks again, proposes what was refused, or takes a permission it does not have.

**5. Changing the plan is an act of its own.** Nothing new starts until its place in the tree is recorded, with what it displaces. The person sees that before the work moves: "this sets the start page aside; the merges go on". So a change of focus never silently drops the old one.

**6. A manager is a role, not a session.** A session is a shift: whoever works the next one reads the plan and goes on. What the next shift needs is recorded when it happens, never at the end, since a session does not know when it ends.

**7. Each level holds its own part, and only its holder writes it.** The person holds the goal. A main manager holds the order between areas. An area's manager holds the focuses of its area. A builder holds one Task. Each reads the level above as its goal and the level below as a summary, never its detail. This meets an accepted decision: directing a session by message has one level, with no chain (DEC-081 point 3). A main manager that only holds the order in the plan, which area managers read, may leave that decision standing. One that sends area managers directives reopens it.

**8. The record decays unless closing is somebody's duty.** The guide of the maintainer's cognition trail warns of it: each entry can be right while the picture is stale, since nobody closed what had finished. So something must show what looks finished, forgotten or too much at once, and someone must answer it.

## Cases to walk each answer through

- **C1. A new idea in the middle.** Three focuses run, and the person says "and this too".
- **C2. The order turns over.** A focus set aside now blocks the one that runs.
- **C3. The session dies** in the middle of a change of plan.
- **C4. Two areas touch each other.** One area's change breaks what another builds on.
- **C5. The person comes back after a week** and asks where we are.
- **C6. A focus is done** and nobody says so.
- **C7. Two managers change the plan at once.**

## Questions to decide, in this order

Each rests on the ones before it.

1. **What must the next shift find?** The least a fresh manager needs to go on, and no more.
2. **What does setting a focus aside do to its work?** Its running builders, and its ready Tasks, which a worker would still take.
3. **Is a focus something of its own, or an EPIC with more fields?** A second tree beside the hierarchy of work can drift from it. The other way is an EPIC that also says what it was set aside for and what brings it back, with one record for the whole plan that holds the order and what the person has said. Yet a focus may cut across EPICs, or have no Task at all, such as a talk about a design.
4. **Who writes the record, and what makes them?** A rule alone does not. The task-inflation note (2026-11-16) shows filing rules that existed and did not fire, since the coordinator worked from memory after its history was shortened.
5. **Which levels of managers are there, and what may each decide alone?**
6. **How many focuses may run at once, and what happens to the next one?** Showing the excess does not stop it.
7. **What does the person see and approve when the plan changes,** without being asked about every small step?
8. **When does a shift end, and what starts the next one?**
9. **How do areas that affect each other learn of it?**
10. **Where does the record live?** In the tracker, in a trail of its own such as the maintainer's cognition trail, or both with one leading. A public repository cannot hold what is private, and one plan may span several projects.
11. **What of this belongs to the methodology, and what to project-kit's own use?** And what becomes of EPIC #943?

**The trial starts early, by hand, on one live session.** Whether a busy manager keeps the record true is the assumption that carries the most, and nothing has tested it. It needs answers to questions 1 to 4 only.

## Answers

None yet. Each is recorded here as the maintainer gives it, with the reason.
