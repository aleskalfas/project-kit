---
id: UC-004
title: Know before I push that my change passes my project's checks
status: active
actor: ACT-developer
other-actors:
  - ACT-ci-pipeline
requirements:
  - REQ-004
  - REQ-005
  - REQ-006
  - REQ-007
  - REQ-015
  - REQ-018
  - REQ-019
after:
  - [UC-014, UC-049]
pkit:
  friction:
    anchors:
      path:
        - scripts/check.sh
        - .githooks/pre-push
        - .github/workflows/checks.yml
        - src/project_kit/validate.py
        - src/project_kit/validators.py
        - src/project_kit/command_runner.py
        - src/project_kit/default_branch.py
        - src/project_kit/friction_check.py
        - .pkit/rules/project.md
      record:
        - COR-050#6
        - COR-050#12
        - COR-054#2
        - COR-054#3
        - COR-054#4
        - COR-055#3
        - COR-055#5
        - COR-055#6
        - ADR-019#2
        - ADR-058#7
        - ADR-067#1
        - ADR-067#2
        - ADR-067#3
        - ADR-067#10
        - ADR-068#6
        - ADR-114#4
      artefact:
        - ACT-developer
        - ACT-ci-pipeline
        - REQ-004
        - REQ-005
        - REQ-006
        - REQ-007
        - REQ-015
        - REQ-018
        - REQ-019
---

# UC-004 — Know before I push that my change passes my project's checks

**Goal:** Know before I push that my change passes the checks my project gates its merges on.

**Other actors:**

- **CI pipeline** (`ACT-ci-pipeline`): runs the same checks on the [pull request](../../../glossary.md#term-pull-request--pull-request) with no person to reply. It names the [base](../../../glossary.md#term-base--base) once, for every check ([COR-054 point 3](../../../../../../.pkit/decisions/core/COR-054-default-branch.md#3-the-override-is-a-base-not-a-declaration)).

**Preconditions:** **From [UC-014](../010-develop/UC-014-develop-methodology.md) or [UC-049](../050-adopt/UC-049-install-system.md):** The [project](../../../glossary.md#term-project--project) runs the [system](../../../glossary.md#term-system--system): it is the [methodology](../../../glossary.md#term-methodology--methodology)'s [source repository](../../../glossary.md#term-source-repository--source-repository), or the system is installed in it.

**Assumptions:**

- The clone has fetched the [default branch](../../../glossary.md#term-default-branch--default-branch) as the remote holds it. A check tells that its [base](../../../glossary.md#term-base--base) moved on only as far as this clone can tell ([COR-050 point 6](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#6-friction-in-two-checks)).
- The [pull request](../../../glossary.md#term-pull-request--pull-request) targets the branch the developer's checks read as their base, as project-kit's pull requests target the default branch (`.github/workflows/checks.yml`).

**Trigger:** The developer is about to push the [change](../../../glossary.md#term-change--change).

**Main path:**

1. The developer runs the checks the [project](../../../glossary.md#term-project--project)'s merges wait on. In project-kit, `scripts/check.sh` runs them, the full test suite among them, and the pre-push hook `.githooks/pre-push` runs `scripts/check.sh` before each push (project rule 2).
2. Each check that compares the [change](../../../glossary.md#term-change--change) reads one [base](../../../glossary.md#term-base--base): `PKIT_CHECK_BASE` where set, else the remote's copy of the [default branch](../../../glossary.md#term-default-branch--default-branch) (COR-054 points [2](../../../../../../.pkit/decisions/core/COR-054-default-branch.md#2-resolved-one-way) and [3](../../../../../../.pkit/decisions/core/COR-054-default-branch.md#3-the-override-is-a-base-not-a-declaration)).
3. `pkit validate` checks the working tree's state through every registered [validator](../../../glossary.md#term-validator--validator), the [backbone](../../../glossary.md#term-backbone--backbone)'s and each installed [component](../../../glossary.md#term-component--component)'s ([COR-055 point 3](../../../../../../.pkit/decisions/core/COR-055-validation.md#3-a-component-joins-by-naming-a-command)). It fails only on an `error` [finding](../../../glossary.md#term-finding--finding) ([COR-055 point 5](../../../../../../.pkit/decisions/core/COR-055-validation.md#5-exactly-one-severity-fails)).
4. The checks that compare a change, such as `pkit friction check`, `pkit migrations check-diff` and `pkit decisions check-diff`, compare it with where the branch left the base.
5. Every check passes. In project-kit, the aggregator runs them all without stopping at the first failure, and ends with `✓ all checks passed`.
6. The developer pushes, and the CI pipeline runs the same checks on the [pull request](../../../glossary.md#term-pull-request--pull-request), with `PKIT_CHECK_BASE` naming its target and `PKIT_CHECK_HEAD` naming its [head](../../../glossary.md#term-head--head).

**Variants:**

- **1a.** A check fails, and the developer fixes what it found before pushing. In project-kit, the aggregator marks the check `FAILED` and ends with `✗ checks FAILED`. It exits non-zero, so the push stops. The path rejoins at step 1.
- **1b.** In project-kit, the clone has not opted into the hook, which `git config core.hooksPath .githooks` does. Nothing runs at the push, so the developer runs `scripts/check.sh` by hand.
- **1c.** The [project](../../../glossary.md#term-project--project)'s merges also wait on the [changeset guard](../../../glossary.md#term-changeset-guard--changeset-guard), which needs the [pull request](../../../glossary.md#term-pull-request--pull-request)'s labels. project-kit's aggregator leaves it out, so the developer runs `pkit release check` by hand ([UC-003](UC-003-declare-changeset.md)).
- **2a.** The repository has no remote. The [default branch](../../../glossary.md#term-default-branch--default-branch) is read from the local branch, and a `warning:` line says so ([COR-054 point 2](../../../../../../.pkit/decisions/core/COR-054-default-branch.md#2-resolved-one-way)).
- **2b.** The [base](../../../glossary.md#term-base--base) resolves to no commit. Each check that has something to compare refuses ([COR-054 point 4](../../../../../../.pkit/decisions/core/COR-054-default-branch.md#4-unresolved-report-never-guess)). It names its fixes: fetching the base, declaring the right default branch, or naming another base.
- **3a.** A registered [validator](../../../glossary.md#term-validator--validator) cannot run, ends abnormally or overruns its time. It yields an `error` [finding](../../../glossary.md#term-finding--finding), never a clean pass. Where `pkit sync` has not provisioned its environment in this clone, it says "environment not provisioned — run `pkit sync`".
- **3b.** A [documentation root](../../../glossary.md#term-documentation-root--documentation-root) the [backbone configuration](../../../glossary.md#term-backbone-configuration--backbone-configuration) declares does not exist yet. [Validation](../../../glossary.md#term-validation--validation) warns of it, and does not fail on it ([REQ-015](../../../requirements/functional/REQ-015-missing-root-warns.md)).
- **4a.** The base moved on after the branch left it. The [change check](../../../glossary.md#term-change-check--change-check) reports an `outdated-base`, passes, and names no remedy ([COR-050 point 12](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md#12-warning-or-enforcing-and-who-owns-which-finding)). Where the project has the developer take in the base, the developer does so, and the path rejoins at step 1. Otherwise the path goes on at step 5.
- **6a.** The developer pushes with `git push --no-verify`, so the hook does not run. The CI pipeline still runs the checks on the pull request.
- **6b.** In project-kit, the push changes only answers since the pull request's most recent full run in CI, which passed. The CI pipeline runs every check but the test suite on it (project rule 2 and [ADR-067](../../../../../architecture/decisions/ADR-067-answers-only-short-check.md) points 1 to 3). While `main`'s newest run on a push has failed, it runs the full run instead ([ADR-114 point 4](../../../../../architecture/decisions/ADR-114-ci-test-selection.md#4-what-runs-the-whole-suite)). Where the hook ran, it ran the whole aggregator before the push ([ADR-067 point 10](../../../../../architecture/decisions/ADR-067-answers-only-short-check.md#10-what-the-pre-push-hook-runs)).

**Postconditions:** Before the push, the developer has the result the [project](../../../glossary.md#term-project--project)'s checks give on the [change](../../../glossary.md#term-change--change), against the [base](../../../glossary.md#term-base--base) CI will name.

**Minimal guarantees:**

- A [validator](../../../glossary.md#term-validator--validator) that gives no result fails [validation](../../../glossary.md#term-validation--validation), and never passes it ([COR-055 point 6](../../../../../../.pkit/decisions/core/COR-055-validation.md#6-a-validator-that-gives-no-answer-fails)).
- No [base](../../../glossary.md#term-base--base) named for one run reaches a validator ([ADR-058 point 7](../../../../../architecture/decisions/ADR-058-validator-registry.md#7-checks-of-a-change-are-not-validators)). So `pkit validate` answers the same for the same working tree, HEAD, fetched history and default-branch commit.
- A base that resolves to no commit is reported with its fixes, and never guessed ([COR-054 point 4](../../../../../../.pkit/decisions/core/COR-054-default-branch.md#4-unresolved-report-never-guess)).
