"""project-management: a seat's agent runs its role's loop (#2143).

The project-manager agent reads its seat at the start of a session, and runs the
procedure of the seat's role from the pm skill (DEC-059 point 8, DEC-029). The
planner slices work and files it into the pool every seat shares, and the worker
takes the next ready Task, builds it and opens its pull request. Batch planning
plans a foundation first where the Tasks would share a choice nothing settles
yet (DEC-060). Held here:

- **the pm skill composes the work loop,** `work-loop.md`, deployed beside the
  other sub-procedures, and clean under `pkit refs validate`
- **the agent takes its seat first,** before any other operation, and keeps the
  loop's steps in the skill, a thin dispatcher (DEC-029). Neither the agent's
  seat section nor the loop names a harness
- **every command the loop gives is one the capability ships,** with flags that
  command takes, so the procedure cannot drift from the commands unnoticed
- **no role merges:** the loop gives no merge, and leaves the merge to the person
- **a released seat's Tasks in Review:** the loop says that `seats` names each
- **batch planning names the shared choices before it slices,** and a first plan
  files the foundation only (DEC-060)
- **a walking skeleton's conventions** (#2199): where software-engineering is
  installed, batch planning plans the skeleton's Task with the step that writes
  its conventions into the corpus, for a person to accept with its change. The
  worker leaves their acceptance to the person, and the change waits in Review,
  where its claim does not lapse, and merges only once they are accepted. The
  README says so
- **batch planning plans Tasks that share a file as one Task** (#2640): those of
  one parent, Milestone and priority, within what one review can read and one
  build can finish (DEC-066). The critic's count comes before the fold, the gate
  shows each fold, the filing files what a filed Task now depends on and reads it
  again before it widens it, and filing one Task asks the user first, showing what
  the work would take. A reviewer's follow-up keeps its scoping. The storyboard
  shows such a plan
- **the storyboard walks one round of each role** the loop serves
- **the worker mends its own pull requests first** (#2184): one that conflicts
  with the default branch, by merging that branch in and running its command
  again (#3796), then a fix round, before
  the next Task. A released seat's pull request in Review is the person's to
  hand over, and the storyboard and the README show each situation
- **a Task whose claim was lost is not picked up again** (#4383): parked as the loop
  and the storyboard say, its branch is no longer read as the Task's
- **the README's exit table of `next-task`** names a declined prompt
- the checks flag a verb or a flag the capability does not ship, and pass one it does
"""

from __future__ import annotations

import re
import shlex
import subprocess
import sys
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from project_kit import refs
from tests.adopter_repo import sign_nothing
from tests.pm_agent_texts import AGENT_FOLDER, CAPABILITY, LOOP, REPO, SKILL, STORYBOARD
from tests.pm_agent_texts import flat as _flat
from tests.pm_agent_texts import read as _text
from tests.pm_agent_texts import section as _section

SCRIPTS = CAPABILITY / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import issue_branch  # noqa: E402

DISPATCHER = SKILL / "pm.md"
BATCH_PLAN = SKILL / "batch-plan.md"
CREATE_ISSUE = SKILL / "create-issue.md"
AGENT = AGENT_FOLDER / "project-manager.md"
README = CAPABILITY / "README.md"
DEPLOYED = REPO / ".claude" / "skills" / "pm"

#: The section of the agent's "How you work" that takes its seat, first of all.
SEAT_SECTION = "### 0. Take your seat, first"

#: The names of harnesses an agent definition could lean on. A seat's agent runs
#: wherever the project runs it, so the loop and the seat section name none.
_HARNESSES = re.compile(r"\b(?:claude|codex|cursor|copilot|gemini|aider|windsurf)\b", re.I)

#: A command of the capability, as a procedure gives it: `pkit pm <verb>` and the
#: rest of its code span or line.
_COMMAND = re.compile(r"pkit pm ([a-z][a-z-]*)([^`\n]*)")
_FLAG = re.compile(r"(?<![\w-])(--[a-z][a-z-]*)")


def _load(text: str) -> Any:
    return YAML(typ="safe").load(text)


def _front(path: Path) -> dict[str, Any]:
    _, front, _body = _text(path).split("---\n", 2)
    return _load(front) or {}


@cache
def _help(verb: str) -> str:
    """What the capability's command *verb* prints for `--help`."""
    completed = subprocess.run(
        [sys.executable, str(SCRIPTS / f"{verb}.py"), "--help"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, (verb, completed.stderr)
    return completed.stdout


def unshipped_verbs(text: str) -> list[str]:
    """Each verb *text* gives as `pkit pm <verb>` that no script of the capability carries."""
    return sorted(
        {verb for verb, _rest in _COMMAND.findall(text) if not (SCRIPTS / f"{verb}.py").is_file()}
    )


def unknown_flags(text: str) -> list[str]:
    """Each flag *text* gives a shipped command that the command's `--help` does not
    list, as `<verb> <flag>`."""
    found: list[str] = []
    for verb, rest in _COMMAND.findall(text):
        if not (SCRIPTS / f"{verb}.py").is_file():
            continue
        for flag in _FLAG.findall(rest):
            if not re.search(rf"(?<![\w-]){re.escape(flag)}\b", _help(verb)):
                found.append(f"{verb} {flag}")
    return sorted(set(found))


# --- the pm skill composes the work loop --------------------------------------------


def test_the_pm_skill_composes_the_work_loop() -> None:
    front = _front(DISPATCHER)
    assert "work-loop.md" in front["composes"]
    assert ".pkit/capabilities/project-management/skills/pm/work-loop.md" in front["reads"]["paths"]
    assert LOOP.is_file()
    # The dispatcher routes to it from its table of operations.
    assert "| work-loop |" in _text(DISPATCHER)


def test_the_work_loop_is_deployed_beside_the_other_sub_procedures() -> None:
    assert (DEPLOYED / "SKILL.md").resolve() == DISPATCHER.resolve()
    assert (DEPLOYED / "work-loop.md").resolve() == LOOP.resolve()


def test_refs_find_nothing_in_the_skill_or_the_agent() -> None:
    folders = tuple(str(p.relative_to(REPO)) for p in (SKILL, AGENT_FOLDER))
    assert [i for i in refs.validate_corpus(REPO) if i.location.startswith(folders)] == []


# --- the agent takes its seat first --------------------------------------------------


def test_the_agent_takes_its_seat_before_any_other_operation() -> None:
    text = _text(AGENT)
    how = text.split("## How you work\n", 1)[1]
    assert re.findall(r"(?m)^### .+$", how)[0] == SEAT_SECTION
    seat = _flat(_section(how, SEAT_SECTION))
    assert "`work-loop` sub-procedure" in seat
    assert "`pkit pm seats`" in seat and "`pkit pm take-seat`" in seat
    assert "[project-management:DEC-059-topology-of-seats] point 8" in seat
    # It dispatches to the loop, beside the other sub-procedures.
    assert "`work-loop.md`" in _section(how, "### 4. Dispatch to the sub-procedure")


def test_the_agent_keeps_the_loop_s_steps_in_the_skill() -> None:
    """A thin dispatcher (DEC-029): the agent names the loop, and the loop's commands
    live in the sub-procedure."""
    text = _text(AGENT)
    for step in ("next-task", "review-work", "release-seat"):
        assert step not in text, step
        assert step in _text(LOOP), step


def test_neither_the_seat_section_nor_the_loop_names_a_harness() -> None:
    how = _text(AGENT).split("## How you work\n", 1)[1]
    assert _HARNESSES.findall(_section(how, SEAT_SECTION)) == []
    assert _HARNESSES.findall(_text(LOOP)) == []


# --- every command the loop gives is one the capability ships ------------------------


@pytest.mark.parametrize("path", [LOOP, BATCH_PLAN, AGENT, STORYBOARD], ids=lambda p: p.name)
def test_every_command_given_is_one_the_capability_ships(path: Path) -> None:
    text = _text(path)
    assert unshipped_verbs(text) == []
    assert unknown_flags(text) == []


def test_the_loop_gives_the_commands_of_each_role() -> None:
    verbs = {verb for verb, _rest in _COMMAND.findall(_text(LOOP))}
    seat = {"seats", "take-seat", "release-seat"}
    planner = {"promote-issue"}
    worker = {"next-task", "show-issue", "check-criterion", "open-pr", "review-work"}
    assert seat | planner | worker <= verbs


# --- no role merges --------------------------------------------------------------------


def test_the_loop_gives_no_merge_and_leaves_it_to_the_person() -> None:
    text = _text(LOOP)
    verbs = {verb for verb, _rest in _COMMAND.findall(text)}
    assert not verbs & {"land-work", "done-work", "merge-pr"}
    assert "**The merge is the person's.**" in text
    assert "[project-management:DEC-059-topology-of-seats] point 8" in _flat(text)


def test_the_worker_passes_no_override_that_is_the_person_s() -> None:
    """A refusal of `review-work` is mended, never overridden: `--force` and
    `--bypass-owner` are the person's (DEC-014), and the clash guard is one of the
    loop's checks."""
    text = _text(LOOP)
    for verb, rest in _COMMAND.findall(text):
        assert "--force" not in rest and "--bypass" not in rest, (verb, rest)
    assert "Never pass `--force` or `--bypass-owner`" in text


def test_the_worker_goes_on_with_what_its_clone_has_in_flight_first() -> None:
    """A new session resumes its Task In Progress, or a fix round, before it takes
    another (DEC-059 point 7), and goes on from a taken-over Task's branch."""
    worker = _section(_text(LOOP), "## 3. The worker's loop")
    resume = worker.index("**Go on with what this clone has in flight,**")
    assert resume < worker.index("`pkit pm next-task --yes`")
    flat = _flat(worker)
    assert (
        "take a new Task once no pull request of yours waits on you, you build no other Task "
        "here, and the working tree is clean." in flat
    )
    # What waits on others holds back no new Task (DEC-082 point 2).
    assert "A Task that waits on its checks, its verdicts, the person or a question" in flat
    assert "**A Task taken over.**" in flat and "Never force-push" in flat


def test_the_worker_mends_its_own_pull_requests_before_the_next_task() -> None:
    """Each time the loop starts, and each time it comes back after `review-work`,
    the worker reads its pull requests in Review by their branches: a conflict with
    the default branch first, then a fix round, and only then the next Task (#2184)."""
    worker = _section(_text(LOOP), "## 3. The worker's loop")
    flat = _flat(worker)
    assert "each time the loop starts and each time it comes back here after `review-work`" in flat
    assert "`pkit pm show-pr <branch>`" in flat
    conflict = worker.index("**It conflicts with the default branch,**")
    fix = worker.index("**A verdict at its head asks for changes:**")
    assert conflict < fix < worker.index("`pkit pm next-task --yes`")
    # A conflict is mended by merging the default branch in, never by rewriting.
    assert "merge the default branch in" in flat
    assert "Never rebase and never force-push" in flat
    # Once pushed, the worker runs again the command the conflict stopped, so its
    # review goes on without the person, and the merge stays theirs (#3796).
    mended = _flat(worker[conflict:fix])
    assert (
        "push, and run again the command you last ran for the pull request: `review-work`, "
        "or the landing command the person had you run, without its `--yes`" in mended
    )
    assert "[project-management:DEC-090-clashes-caught-before-review] points 5 and 6" in mended
    # The fix round is transition-state's, and carries only the blocking findings.
    assert "[transition-state](transition-state.md)'s review step" in flat
    assert "fix only the blocking ones" in flat
    # The next round comes back to step 1.
    assert "go back to 1" in _flat(worker.split("6. **Take the next Task.**", 1)[1])


@pytest.mark.parametrize("path", [LOOP, STORYBOARD], ids=lambda p: p.name)
def test_the_branch_of_a_task_whose_claim_was_lost_is_parked_out_of_the_loop_s_reading(
    path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Once the rename the text gives has run, the clone holds no branch of the Task's,
    so the next round leaves the Task out, and `start-work` cuts a fresh branch where
    `next-task` gives the Task again (#4383)."""
    [command] = re.findall(r"`(git branch -m [^`]+)`", _text(path))
    for placeholder, value in {"<type>": "feat", "<N>": "344", "<slug>": "a-task"}.items():
        command = command.replace(placeholder, value)
    *_rename, branch, parked = shlex.split(command)
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "-q", "-b", branch], check=True)
    sign_nothing(tmp_path)
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", *identity, "commit", "-q", "--allow-empty", "-m", "built"], check=True)
    assert issue_branch.read(344, {}).branch == branch

    subprocess.run(shlex.split(command), check=True)

    reading = issue_branch.read(344, {})
    assert (reading.matching, reading.misshapen) == ((), ())
    # Every reader of a Task's branch asks for `<type>/<N>-`, so a name with no slash is none's.
    assert "/" not in parked


def test_a_released_seat_s_pull_request_in_review_is_the_person_s_to_hand_over() -> None:
    """`next-task` never offers a Task in Review (DEC-059 point 7). It waits on its
    reviewers and the person, who lands it or hands it over (point 9, DEC-035
    point 4). A worker takes one up only where the person hands it over (#2184)."""
    worker = _flat(_section(_text(LOOP), "## 3. The worker's loop"))
    lead = "**A pull request that a released seat left in Review.**"
    assert lead in worker
    paragraph = worker.split(lead, 1)[1]
    assert "`next-task` never offers a Task in Review" in paragraph
    assert "[project-management:DEC-059-topology-of-seats] points 5 and 7" in paragraph
    assert "[project-management:DEC-035-instance-ownership] point 4" in paragraph
    assert "Take one up only where the person hands it to you." in paragraph
    # A hand-over moves no claim yet, and the loop says so.
    assert "`handoff-issue` does not move a claim between clones yet" in _flat(
        _section(_text(LOOP), "## Not in the loop yet")
    )


def test_the_worker_starts_its_task_with_yes_and_no_person_s_move_is_its_own() -> None:
    """Starting a Task is the agent's own move (`workflow.yaml`: Backlog to In
    Progress is agent-autonomous), so the loop passes `--yes` to `next-task`. The
    moves a person authorises stay the person's."""
    workflow = _load(_text(CAPABILITY / "schemas" / "workflow.yaml"))
    transitions = workflow["process"]["transitions"]
    [start] = [t for t in transitions if (t["from"], t["to"]) == ("backlog", "in-progress")]
    assert start["authorisation"] == "agent-autonomous"
    assert "`pkit pm next-task --yes`" in _text(LOOP)
    # Scheduling a Task into the pool is the person's: the planner promotes it only
    # with the person's approval of the plan as its reason.
    [schedule] = [t for t in transitions if (t["from"], t["to"]) == ("todo", "backlog")]
    assert schedule["authorisation"] == "user"
    planner = _flat(_section(_text(LOOP), "## 2. The planner's loop"))
    assert "`pkit pm promote-issue <N> --reason" in planner
    assert "approval" in planner


def test_the_loop_says_seats_names_the_tasks_in_review_a_release_left() -> None:
    """A release leaves the clone's Tasks in Review with no owner, and no worker's
    loop takes them up: the loop says that `seats` names each, with its pull
    request, for the person (#2196)."""
    end = _flat(_section(_text(LOOP), "## 4. When the seat's work ends"))
    assert "`pkit pm seats` then names each such Task in Review, with its pull request" in end
    assert "for the person to land or to hand over" in end


# --- batch planning plans a foundation first --------------------------------------------


def test_batch_planning_names_the_shared_choices_before_it_slices() -> None:
    text = _text(BATCH_PLAN)
    slicing = _section(text, "### 3. Propose the slicing")
    first = slicing.index("**First, name the shared choices.**")
    assert first < slicing.index("**Hierarchy choice**")
    for judgement in ("**Settled:**", "**In hand:**", "**Open:**"):
        assert judgement in slicing, judgement
    flat = _flat(slicing)
    assert "[project-management:DEC-060-foundation-before-slices]" in flat
    assert "**Slice vertically** where the project declares a topology" in slicing
    # The first plan files the EPIC and the foundation's Feature, and no slice.
    assert "No slice is filed." in flat
    assert "The second plan starts once" in flat


def test_batch_planning_reads_the_seats_and_shows_each_judgement_at_its_gate() -> None:
    text = _text(BATCH_PLAN)
    assert "`pkit pm seats`" in _section(text, "### 1. Read intent and reference material")
    gate = _flat(_section(text, "### 5. Single approval gate"))
    assert "each shared choice with its judgement" in gate
    # The person sees, and so authorises, each move into Backlog (DEC-006).
    assert "Which issues the plan schedules into Backlog on approval" in gate


def test_batch_planning_schedules_through_the_capability_s_audited_command() -> None:
    """A Milestone schedules the issue it is attached to, so batch planning attaches
    one only through `promote-issue`, which audits the move, and never through a raw
    `gh issue edit`, which the agent is denied anyway."""
    filing = _section(_text(BATCH_PLAN), "### 6. File via primitives")
    assert "gh issue edit" not in filing
    assert '`pkit pm promote-issue <N> --reason "<the user\'s approval of the plan>"`' in filing


# --- a walking skeleton's conventions ----------------------------------------------------

#: The record that has the software-engineer write a walking skeleton's conventions
#: into the conventions corpus, and that DEC-060 points to for what an entry is.
SKELETON_CONVENTIONS = "[software-engineering:DEC-004-skeleton-conventions-in-corpus]"

#: The records whose points a skeleton's change waiting in Review rests on.
FOUNDATION = "[project-management:DEC-060-foundation-before-slices]"
SEATS = "[project-management:DEC-059-topology-of-seats]"


def test_batch_planning_plans_the_skeleton_s_task_with_its_conventions_step() -> None:
    """Where software-engineering is installed, the skeleton's Task says that its
    change writes the conventions it settles into the corpus, for a person to accept
    with that change before it merges. A change to such a convention changes its
    entry too (DEC-060 points 2 and 5)."""
    slicing = _section(_text(BATCH_PLAN), "### 3. Propose the slicing")
    step = "**Its conventions in the corpus, where software-engineering is installed,**"
    assert slicing.index("**Then the walking skeleton:**") < slicing.index(step)
    flat = _flat(slicing)
    paragraph = flat.split(step, 1)[1].split("- **", 1)[0]
    assert "`pkit status`" in paragraph
    assert "beside authorising its merge, which accepts none" in paragraph
    assert "The change merges only once they are accepted" in paragraph
    assert "The skeleton's Task says so in its body." in paragraph
    # The builder, not the planner, finds whether the corpus offers a location.
    assert f"{SKELETON_CONVENTIONS} point 4" in paragraph
    assert "the first slice that the skeleton is folded into" in paragraph
    change = flat.split("So does a change to a convention a foundation set", 1)[1]
    assert "that Task changes the entry too" in change.split("**", 1)[0]


def test_the_worker_leaves_a_skeleton_s_entries_to_the_person_to_accept() -> None:
    """The worker builds the entries with the skeleton, and leaves their acceptance
    and status to the person, as it leaves a foundation's records (DEC-060 points 2
    and 5)."""
    worker = _section(_text(LOOP), "## 3. The worker's loop")
    build = worker.split("4. **Build it**", 1)[1].split("5. **Open its pull request:**", 1)[0]
    build = _flat(build)
    skeleton = build.split("**A walking skeleton's Task,**", 1)[1]
    assert "where software-engineering is installed" in skeleton
    assert f"{SKELETON_CONVENTIONS} says what an entry is and where it goes" in skeleton
    assert "Leave each entry's status, and their acceptance, to them." in skeleton
    assert "**A Task that changes a convention a foundation set**" in build


def test_a_change_that_waits_on_its_entries_waits_in_review_and_stays_the_worker_s() -> None:
    """Its pull request names the entries for the person to accept, and waits in
    Review, where its claim does not lapse (DEC-059 point 9). It merges only once
    they are accepted, and an authorised merge accepts none (DEC-060 point 2)."""
    text = _text(LOOP)
    worker = _flat(_section(text, "## 3. The worker's loop"))
    opening = worker.split("5. **Open its pull request:**", 1)[1]
    opening = opening.split("6. **Take the next Task.**", 1)[0]
    entries = opening.split("**A change that writes entries into the conventions corpus:**", 1)[1]
    assert "its body names each entry, and asks the person to accept them" in entries
    assert "The Task then waits in Review until they accept the entries" in entries
    merge = worker.split("**The merge is the person's.**", 1)[1]
    assert "their authorisation of the merge accepts none (DEC-060 point 2)" in merge
    assert "ask them to accept the entries first" in merge
    waiting = worker.split("**A change that waits on its entries.**", 1)[1].split("**", 1)[0]
    assert "step 1 finds nothing in it to mend, and you take the next Task" in waiting
    assert f"the Task stays yours while it waits ({SEATS} point 9)" in waiting
    assert "name to them each entry that changes after they accepted it" in waiting
    # No command holds the merge yet, and the loop says so.
    later = _flat(_section(text, "## Not in the loop yet"))
    assert "No command holds back the merge of a change whose entries" in later


# --- batch planning plans Tasks that share a file as one Task ---------------------------

#: The record that plans Tasks that share a file as one Task.
FOLD = "[project-management:DEC-066-fold-tasks-that-share-a-file]"


def test_batch_planning_plans_tasks_that_share_a_file_as_one() -> None:
    """The slicing step orders Tasks that share a file, then folds those of one
    parent, Milestone and priority, within both bounds (DEC-066 points 1 to 4)."""
    slicing = _section(_text(BATCH_PLAN), "### 3. Propose the slicing")
    rule = slicing.index("**Tasks that share a file are built one at a time**")
    assert rule < slicing.index("**Fold Tasks that share a file into one Task**")
    flat = _flat(slicing)
    assert f"{FOLD} point 1" in flat
    assert "The one planned or widened later names the earlier" in flat
    assert "of one parent, in the same Milestone or both in none, at the same priority" in flat
    bounds = "one review can read the folded Task whole, and one build can finish it in one run"
    assert bounds in flat
    takes = "The work takes its classification, Milestone and state, and the Task takes the work's"
    assert takes in flat
    for case in (
        "**Keep apart**",
        "**A foundation's Tasks** stay one at a time",
        "**An open Task not started**",
        "**A Task started** keeps its body",
    ):
        assert case in slicing, case


def test_the_critic_counts_the_issues_before_the_fold() -> None:
    """A fold lowers the number of issues to file, so it never skips the critic."""
    step = "### 4. Adversarial review (when threshold applies)"
    review = _flat(_section(_text(BATCH_PLAN), step))
    assert "Count the issues as they were before step 3's fold" in review


def test_the_gate_shows_each_fold_and_the_filing_reads_its_task_again() -> None:
    """The person sees each fold at the gate, with its estimate, and may split it.
    The planned Tasks a filed Task now depends on are filed first. It is read again
    just before it is widened, and one that started since the gate gets nothing
    written to it."""
    text = _text(BATCH_PLAN)
    gate = _flat(_section(text, "### 5. Single approval gate"))
    assert "your estimate that one review can read it and one build finish it" in gate
    assert "The person may split it" in gate
    assert "what it now depends on, and where its classification, Milestone or state" in gate
    assert "**Tasks kept apart**" in gate
    filing = _flat(_section(text, "### 6. File via primitives"))
    widening = filing.split("**An open Task that takes in work**", 1)[1]
    first = widening.index("first file each planned Task it now depends on")
    assert first < widening.index("Just before you write to it, read its lifecycle state")
    assert "Its `## Dependencies` section names all it now depends on" in widening
    assert "`pkit pm detect-state <N>`" in filing
    assert '`git ls-remote --heads origin "*/<N>-*"`' in filing
    moved = "**Started since the gate,** or refused by the clash guard: write nothing to it"
    assert moved in filing


def test_filing_one_task_asks_the_user_before_it_folds() -> None:
    """Filing one Task folds it into a filed one only on the user's approval, given
    knowing what the work would take, and a reviewer's follow-up keeps the scoping
    that leaves it out of the wave (#1180)."""
    recognition = _flat(_section(_text(CREATE_ISSUE), "## Intent recognition before invocation"))
    assert f"{FOLD} points 1 and 4" in recognition
    assert "only on the user's approval" in recognition
    assert "so show where those differ from what filing would give it" in recognition
    assert "A worker may take a Task in Backlog at once" in recognition
    judgment_5 = "5. **Scope a follow-up a reviewer produced.**"
    scoping = recognition.split(judgment_5, 1)[1].split("6. **", 1)[0]
    assert "it is not built in the wave whose review found it" in scoping
    assert "DEC-066" not in scoping


def test_the_storyboard_shows_tasks_that_share_a_file_planned_as_one() -> None:
    heading = "## Scenario 15: Tasks that share a file planned as one"
    scenario = _flat(_section(_text(STORYBOARD), heading))
    walk = scenario.split("### Walkthrough", 1)[1].split("### Behind the scenes", 1)[0]
    assert "*Invoking critic on the proposed slicing…*" in walk
    assert "Four changes to the writer became two." in walk
    assert f"{FOLD} point 1" in scenario
    assert "Its classification, Milestone and state are what the plan would give" in scenario
    # The agent names the scenario among those it follows.
    assert "Tasks that share a file planned as one Task" in _flat(_text(AGENT))


# --- the storyboard walks one round of each role ------------------------------------------


def test_the_storyboard_walks_one_round_of_each_role() -> None:
    text = _text(STORYBOARD)
    planner = _flat(_section(text, "## Scenario 12: A planner's round"))
    worker = _flat(_section(text, "## Scenario 13: A worker's round"))
    assert "pkit pm take-seat" in planner and "first plan" in planner
    assert "pkit pm next-task --yes" in worker and "pkit pm review-work" in worker
    # The agent says that its storyboard walks the loops too.
    assert "the same storyboard walks one round of each role's loop" in _flat(_text(AGENT))


def test_the_storyboard_shows_each_situation_of_a_later_round_once() -> None:
    """A conflict, a fix round, and a released seat's pull request in Review, each
    once, in the round that follows Scenario 13 (#2184)."""
    text = _text(STORYBOARD)
    later = _flat(_section(text, "## Scenario 14: A worker's later round"))
    walk = later.split("### Walkthrough", 1)[1].split("### Behind the scenes", 1)[0]
    for situation in ("conflicts with `main`", "asks for changes", "you released"):
        assert walk.count(situation) == 1, situation
    assert "pkit pm show-pr feat/320-export-csv" in later
    assert "git merge origin/main" in later and "Never a rebase or a force-push" in later
    assert "then `pkit pm review-work 320` again" in later
    assert "`pkit pm next-task --yes`" in later and "never offers #325" in later


# --- the README ------------------------------------------------------------------------------


def test_the_readme_says_what_the_worker_does_in_each_situation() -> None:
    section = _flat(
        _text(README).split("#### A seat's agent and its loop", 1)[1].split("\n#### ", 1)[0]
    )
    assert "a pull request of its own that conflicts with the default branch" in section
    assert "a fix round on one whose verdict asks for changes" in section
    assert "**A pull request that a released seat left in Review**" in section


def test_the_readme_says_a_skeleton_s_change_waits_in_review_on_its_entries() -> None:
    section = _flat(
        _text(README).split("#### A seat's agent and its loop", 1)[1].split("\n#### ", 1)[0]
    )
    writes = "the skeleton's change also writes the conventions it settles into that corpus"
    assert writes in section
    assert f"its pull request waits in Review until then ({FOUNDATION} point 2)" in section
    assert f"so its claim does not lapse while it waits ({SEATS} point 9)" in section


def test_the_readme_lists_show_pr_s_mergeable_field_and_its_branch_form() -> None:
    section = _text(README).split("#### Read-only diagnostics", 1)[1].split("\n#### ", 1)[0]
    [fields] = [line for line in section.splitlines() if line.startswith("- **`show-pr`**")]
    assert "`mergeable`" in fields
    assert "pkit pm show-pr feat/42-add-dispatcher" in section


def test_the_readme_s_next_task_exit_table_names_a_declined_prompt() -> None:
    section = _text(README).split("#### Taking the next ready Task", 1)[1].split("\n#### ", 1)[0]
    [row] = [line for line in section.splitlines() if line.startswith("| 0 |")]
    assert "`Start #N?`" in row and "`aborted.`" in row


# --- the checks -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text,flagged",
    [
        ("Run `pkit pm take-a-seat --role worker`.", ["take-a-seat"]),
        ("```\npkit pm next-work --yes\n```", ["next-work"]),
    ],
)
def test_the_check_flags_a_verb_the_capability_does_not_ship(text: str, flagged: list[str]) -> None:
    assert unshipped_verbs(text) == flagged


@pytest.mark.parametrize(
    "text,flagged",
    [
        ("Run `pkit pm next-task --all`.", ["next-task --all"]),
        ("`pkit pm take-seat --seat planner`", ["take-seat --seat"]),
    ],
)
def test_the_check_flags_a_flag_the_command_does_not_take(text: str, flagged: list[str]) -> None:
    assert unknown_flags(text) == flagged


@pytest.mark.parametrize(
    "text",
    [
        "Run `pkit pm next-task --yes`.",
        "`pkit pm take-seat [<name>] [--role <role>] --agent <definition>`",
        "`pkit pm open-pr <N> --draft --body-file <file>`",
    ],
)
def test_the_checks_pass_a_command_the_capability_ships(text: str) -> None:
    assert unshipped_verbs(text) == []
    assert unknown_flags(text) == []
