---
id: UC-002
title: Answer what my change made stale
status: active
actor: ACT-developer
other-actors:
  - ACT-ai-agent
  - ACT-ci-pipeline
  - ACT-merge-authoriser
  - ACT-operator
requirements:
  - REQ-002
  - REQ-004
  - REQ-005
  - REQ-006
  - REQ-007
  - REQ-009
  - REQ-012
  - REQ-018
  - REQ-019
  - REQ-020
  - REQ-021
after:
  - [UC-014, UC-049]
shortfalls:
  - at: 11
    issue: "#1765"
    record: ADR-034#1
pkit:
  friction:
    anchors:
      path:
        - src/project_kit/friction_check.py
        - src/project_kit/friction_write.py
        - src/project_kit/default_branch.py
        - .github/workflows/checks.yml
        - .pkit/rules/core.md
        - .pkit/migrations/backbone/2.0.0/002-move-answers-to-files.sh
      record:
        - COR-050#2
        - COR-050#3
        - COR-050#4
        - COR-050#6
        - COR-050#12
        - COR-050#13
        - COR-054#3
        - COR-054#4
        - COR-062#1
        - COR-062#3
        - COR-062#4
        - COR-062#5
        - COR-062#7
        - COR-064#1
        - COR-062#10
        - COR-062#11
        - COR-085#1
        - COR-085#2
        - COR-085#3
        - ADR-034#1
        - ADR-068#6
      artefact:
        - ACT-developer
        - ACT-ai-agent
        - ACT-ci-pipeline
        - ACT-merge-authoriser
        - ACT-operator
        - REQ-002
        - REQ-004
        - REQ-005
        - REQ-006
        - REQ-007
        - REQ-009
        - REQ-012
        - REQ-018
        - REQ-019
        - REQ-020
        - REQ-021
---

# UC-002 — Answer what my change made stale

**Goal:** Answer what my change made stale, letting an agent write the answers my change owes and a reviewer other than that agent check them.

**Other actors:**

- **AI agent** (`ACT-ai-agent`): an agent making the [change](../../../glossary.md#term-change--change) writes, without asking, the answers the change owes. A [reviewer](../../../glossary.md#term-reviewer--reviewer) agent, where the [project](../../../glossary.md#term-project--project) chose one, checks them, writes none and changes nothing it judges ([COR-050 point 3](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#3-the-revalidation) and [REQ-021](../../../requirements/functional/030-change/REQ-021-reviewer-changes-nothing.md)).
- **CI pipeline** (`ACT-ci-pipeline`): runs the [change check](../../../glossary.md#term-change-check--change-check) against the [pull request](../../../glossary.md#term-pull-request--pull-request)'s target, named once for every check ([COR-054 point 3](../../../../../../.pkit/decisions/core/COR-054-default-branch.md#3-the-override-is-a-base-not-a-declaration)). It reads the pull request's [head](../../../glossary.md#term-head--head) as the change's own ([COR-062 point 4](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#4-each-answer-names-what-it-read)). It is told when a shallow clone cut the history the check reads.
- **Merge authoriser** (`ACT-merge-authoriser`): is told, for each updated [artefact](../../../glossary.md#term-artefact--artefact), the sentence the change's author wrote on what changed, which a reviewer checked against the diff. From the check's own list, it is also told which artefacts wait for which follow-up ([COR-050 point 3](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#3-the-revalidation)). It is told too of each [revalidation answer](../../../glossary.md#term-revalidation-answer--revalidation-answer) on the [base](../../../glossary.md#term-base--base)'s tip that an [answer](../../../glossary.md#term-answer--answer) of the change did not read ([COR-062 point 7](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#7-answers-made-apart-are-debt-not-a-conflict)).
- **Operator** (`ACT-operator`): is asked before a command that writes an answer changes a repository other than the session's own. So no such write happens silently ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:** **From [UC-014](../010-develop/UC-014-develop-methodology.md) or [UC-049](../050-adopt/UC-049-install-system.md):** The [project](../../../glossary.md#term-project--project) runs the [system](../../../glossary.md#term-system--system): it is the [methodology](../../../glossary.md#term-methodology--methodology)'s [source repository](../../../glossary.md#term-source-repository--source-repository), or the system is installed in it.

**Assumptions:**

- A [reviewer](../../../glossary.md#term-reviewer--reviewer) the [project](../../../glossary.md#term-project--project) chooses, other than the agent that wrote the answers, checks them. Nothing in the check tells whether the reviewer read them ([COR-050 point 3](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#3-the-revalidation)).
- An agent writes no [answer](../../../glossary.md#term-answer--answer) the [change](../../../glossary.md#term-change--change) does not owe until a person accepts its words. A [delegate](../../../glossary.md#term-delegate--delegate) a person named may decide such an answer instead ([COR-064 point 1](../../../../../../.pkit/decisions/core/COR-064-answer-delegate.md#1-the-answers-a-delegate-decides)). Nothing at run time stops an agent writing one (COR-050 point 3 and [RS-OPS-020](../../../../../../.pkit/rule-sets/ops.md#rs-ops-020--a-reviewer-checks-the-answers-a-change-owes)).
- The branch is up to date with its [base](../../../glossary.md#term-base--base), or a merge queue runs the check again on the merge ([COR-050 point 6](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#6-friction-in-two-checks)).

**Trigger:** The developer, or the agent making the [change](../../../glossary.md#term-change--change), is about to push the change's branch.

**Main path:**

1. The developer runs `pkit friction check` on the [change](../../../glossary.md#term-change--change)'s branch.
2. The [system](../../../glossary.md#term-system--system) compares the working tree with where the branch left its [base](../../../glossary.md#term-base--base), the [default branch](../../../glossary.md#term-default-branch--default-branch) unless `--base` or `PKIT_CHECK_BASE` names another. It prints the commit where the branch left the base.
3. The system reports, as `friction`, each [artefact](../../../glossary.md#term-artefact--artefact) with an [anchor](../../../glossary.md#term-anchor--anchor) the change modified and no [answer](../../../glossary.md#term-answer--answer), upstream first along the anchors between artefacts.
4. For each one, the developer or the agent making the change reads what changed under its anchors, and judges whether the artefact still holds.
5. They update the artefact and run `pkit friction revalidate <artefact> --outcome updated`, or run it with `--outcome unchanged --because "<why it still holds>"`.
11. At its entry, before it writes, the command checks that the repository it would change is the session's own. Where it is another, the system asks the operator, and with nobody to ask it refuses ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).

> [!WARNING]
> **Not built yet:** `pkit friction revalidate` and `pkit friction defer` run no such check, and write in whatever repository holds their working directory. [ADR-034 point 1](../../../../../architecture/decisions/ADR-034-foreign-repo-mutation-guard.md#1-the-pkit-self-guard-is-the-honest-reliable-lever) decides that every `pkit` command that writes runs it, and #1765 tracks it.

6. Once `--yes` or a prompt at a terminal gives [consent](../../../glossary.md#term-consent--consent), the system writes the answer to an [answer file](../../../glossary.md#term-answer-file--answer-file) of the change's own. The answer names, in `read`, every other answer file on that artefact. The artefact's own file stays as it was (COR-062 points [1](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#1-answers-live-in-answer-files) and [4](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#4-each-answer-names-what-it-read)).

7. The developer runs `pkit friction check` again. It reports no [friction](../../../glossary.md#term-friction--friction), and lists every answer the change wrote, word for word, under "Answers written in this change".
8. For each artefact revalidated as `updated`, whoever made the change says in one sentence what changed in it, in the [pull request](../../../glossary.md#term-pull-request--pull-request).
9. The CI pipeline runs `pkit friction check` on the pull request, with `PKIT_CHECK_BASE` naming the pull request's target and `PKIT_CHECK_HEAD` naming its [head](../../../glossary.md#term-head--head), and the check passes.
10. A [reviewer](../../../glossary.md#term-reviewer--reviewer) other than the agent that wrote the answers checks each `unchanged` and `deferred` reason against the change, and each sentence against the diff. It works from the check's own list, and does not judge again a [deferral](../../../glossary.md#term-deferral--deferral) the change kept as it was.

**Variants:**

- **2a.** No [place](../../../glossary.md#term-place--place) is declared, or nothing in the places carries the `pkit` container. The check is dormant and needs no [base](../../../glossary.md#term-base--base). It prints its counts and exits `0`. The use case ends.
- **2b.** The base resolves to no commit. The check refuses, and names its fixes: fetching the base, declaring the right [default branch](../../../glossary.md#term-default-branch--default-branch), or naming another base. The use case ends.
- **2c.** The clone is shallow, and cuts the history of an [artefact](../../../glossary.md#term-artefact--artefact) whose `at` the [change](../../../glossary.md#term-change--change) alters. Where the value was first carried inside the clone, the check reads it as new, and its header names the artefact. Where the file already carries it at the cut, the value answers nothing, and the path goes on at step 3.
- **3a.** The change modified no [anchor](../../../glossary.md#term-anchor--anchor) of any artefact. The check reports no [friction](../../../glossary.md#term-friction--friction), and the use case ends.
- **3b.** The base moved on after the branch left it. The check reports an `outdated-base`, never fails on it, and names no remedy ([COR-050 point 12](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#12-warning-or-enforcing-and-who-owns-which-finding)). Where the [project](../../../glossary.md#term-project--project) has the developer take in the base, the developer does so, and the path rejoins at step 1. Otherwise the path goes on at step 4, and a merge queue's run of the check on the merge gives results that hold.
- **3c.** The change added an anchor that resolves to nothing, or removed what an anchor named. The check reports a `dead-anchor`, an error ([REQ-020](../../../requirements/functional/030-change/REQ-020-dead-anchor-error.md)). The developer mends the anchor, and the path rejoins at step 1.
- **5a.** The artefact can wait for a later change. They run `pkit friction defer <artefact> --anchor <anchor> --reason "<reason>"`, the reason naming an open follow-up issue. The path goes on at step 11.
- **5b.** The artefact still describes what is wanted, and the change broke what it describes. A defect is reported, and the artefact is revalidated `unchanged`, its reason naming the defect.
- **5c.** An artefact the change was not asked about needs an [answer](../../../glossary.md#term-answer--answer) too. That answer is a person's decision, or the decision of the [delegate](../../../glossary.md#term-delegate--delegate) a person named ([COR-064 point 1](../../../../../../.pkit/decisions/core/COR-064-answer-delegate.md#1-the-answers-a-delegate-decides)). The agent making the change writes it only once the person has seen every word and accepted it, or the delegate decided it. Where it can ask neither, it names the answer and its command in its hand-off, and runs none ([COR-050 point 3](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#3-the-revalidation) and [RS-OPS-020](../../../../../../.pkit/rule-sets/ops.md#rs-ops-020--a-reviewer-checks-the-answers-a-change-owes)).
- **5d.** `--because` repeats the justification already written, or still holds text left to be filled, such as `<why it still holds>`. The [system](../../../glossary.md#term-system--system) refuses it and writes nothing. The path rejoins at step 5.
- **5e.** The artefact carries [deferrals](../../../glossary.md#term-deferral--deferral). The [revalidation answer](../../../glossary.md#term-revalidation-answer--revalidation-answer) keeps each one in the same words, with nothing for the developer to do ([COR-085 point 1](../../../../../../.pkit/decisions/core/COR-085-deferrals-kept-by-default.md#1-the-command-keeps-what-it-is-not-told-is-settled)). What one says may be out of date no longer. Then the developer names its anchor with `--settled`, and the answer leaves that deferral out.

- **6a.** The run has no terminal, and neither `--yes` nor `--dry-run` is given. The system refuses and writes nothing. It names the command to run with `--dry-run`, and the path rejoins at step 5.
- **6b.** The artefact's own block still holds answers, which [validation](../../../glossary.md#term-validation--validation) fails ([COR-062 point 10](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#10-whose-file-moved-artefacts-and-what-each-finding-is)). The system refuses and writes nothing. It names the move, which takes those answers out into an [answer file](../../../glossary.md#term-answer-file--answer-file) ([COR-062 point 11](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#11-the-move-once-and-what-it-costs)). The developer runs the move, and the path rejoins at step 5.
- **7a.** The check reports a `bump`: `at` changed with nothing behind it, such as `updated` while the content stayed as it was. The developer corrects the answer, and the path rejoins at step 5.
- **7b.** The change wrote an answer file as [COR-062](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md) forbids. Where the [friction mode](../../../glossary.md#term-friction-mode--friction-mode) is `enforcing`, the check fails on each such answer file (COR-062 points [3](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#3-a-change-adds-answer-files-and-rewrites-none-its-base-holds), [4](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#4-each-answer-names-what-it-read) and [10](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#10-whose-file-moved-artefacts-and-what-each-finding-is)):
  - an answer file its base holds, rewritten
  - an answer file with no live answer, removed beside answers added
  - an answer whose `read` leaves out an answer file on its artefact at the change's own [head](../../../glossary.md#term-head--head)
  - an answer on what its artefact does not hold

  The developer mends the answer files, and the path rejoins at step 7.
- **7c.** The change moved answers word for word out of the artefacts' blocks into answer files. The check lists them apart, under "Answers moved in this change", and nobody is asked to accept them ([COR-062 point 3](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#3-a-change-adds-answer-files-and-rewrites-none-its-base-holds)).
- **7d.** An artefact the change revalidates in an answer file has a live revalidation answer on the base's tip that the change's answer did not read. The check reports that revalidation answer as `answered-apart`, and never fails on it. Once merged, the two are [debt](../../../glossary.md#term-debt--debt) until a revalidation answer reads both ([COR-062 point 7](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#7-answers-made-apart-are-debt-not-a-conflict)).
- **7e.** The change drops a deferral: one live at the base, whose words no live deferral of that anchor holds at the head. The check lists it under "Deferrals dropped in this change", with its words and how it went, and fails nothing on it ([COR-085 point 2](../../../../../../.pkit/decisions/core/COR-085-deferrals-kept-by-default.md#2-the-change-check-lists-each-deferral-the-change-drops)). The [reviewer](../../../glossary.md#term-reviewer--reviewer) checks at step 10 that it is settled.
- **9a.** The project's friction mode is `warning`. The [change check](../../../glossary.md#term-change-check--change-check) reports what it finds and passes, so nothing holds the merge on it.
- **9b.** The [pull request](../../../glossary.md#term-pull-request--pull-request)'s target moved on, and merging the target into the branch conflicts inside a `revalidated` block. Only a line of work open at the move still brings such a conflict ([COR-062 point 11](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#11-the-move-once-and-what-it-costs)). The developer resolves the block's text by hand, and runs the move again, which takes the answer out into an answer file. The path rejoins at step 5.

- **10a.** The reviewer finds a passage that does not hold:
  - a reason that does not hold against the change
  - a deferral that names no open follow-up
  - a dropped deferral, where the artefact is still out of date as the deferral said and no other deferral there says so ([COR-085 point 3](../../../../../../.pkit/decisions/core/COR-085-deferrals-kept-by-default.md#3-the-reviewer-checks-that-each-is-settled))
  - an `updated` artefact with no sentence, or one that does not match the diff

  The reviewer blocks the merge, and the path rejoins at step 4.
- **10b.** The project chose no such reviewer, or a person skipped the review on record. The answers stand, checked by their writer alone, a limit the record accepts ([COR-050 point 3](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#3-the-revalidation)).
- **10c.** No gate brings the chosen reviewer to the change, such as an unclassified pull request that changes only documents. The answers stand, checked by their writer alone, a case [COR-050 point 3](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#3-the-revalidation) does not name.

**Postconditions:** Every [artefact](../../../glossary.md#term-artefact--artefact) whose [anchor](../../../glossary.md#term-anchor--anchor) the [change](../../../glossary.md#term-change--change) modified carries an [answer](../../../glossary.md#term-answer--answer) in the change: `updated`, `unchanged` with why, or deferred to an open follow-up. The check's list names each one, word for word.

**Minimal guarantees:**

- The [change check](../../../glossary.md#term-change-check--change-check) writes nothing, whatever it finds ([COR-050 point 13](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#13-commands) and `friction_check.py`).
- A [base](../../../glossary.md#term-base--base) that resolves to no commit stops a check that has something to compare, and is never guessed ([COR-054 point 4](../../../../../../.pkit/decisions/core/COR-054-default-branch.md#4-unresolved-report-never-guess)).
- Where the [friction mode](../../../glossary.md#term-friction-mode--friction-mode) is `enforcing`, the check fails on unanswered [friction](../../../glossary.md#term-friction--friction) and on a `bump` ([COR-050 point 12](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#12-warning-or-enforcing-and-who-owns-which-finding)). It fails too on a [dead anchor](../../../glossary.md#term-dead-anchor--dead-anchor) the [change](../../../glossary.md#term-change--change) made, on an `unresolved-kind`, and on an [answer file](../../../glossary.md#term-answer-file--answer-file) written as [COR-062 point 10](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md#10-whose-file-moved-artefacts-and-what-each-finding-is) forbids.
- A [query command](../../../glossary.md#term-query-command--query-command) that gives no result for an [anchor](../../../glossary.md#term-anchor--anchor) leaves that anchor as `no-answer`, never read as unchanged ([COR-050 point 2](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#2-anchors)).
- A writer that lacks [consent](../../../glossary.md#term-consent--consent) writes nothing. `record-status`, the one writer that still writes the block, writes nothing where the block would then be invalid (`friction_write.py`).
- An `at` written back to a value the [artefact](../../../glossary.md#term-artefact--artefact) carried before answers nothing. So reverting a [revalidation answer](../../../glossary.md#term-revalidation-answer--revalidation-answer) brings back what it answered ([COR-050 point 3](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#3-the-revalidation)).
- The list of answers is read from the artefacts and the answer files, never composed. A file whose front matter does not parse is named as unread, never left out silently (COR-050 point 3 and `friction_check.py`).
