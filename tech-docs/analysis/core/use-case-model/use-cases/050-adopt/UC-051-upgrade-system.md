---
id: UC-051
title: Upgrade the system like a dependency
status: active
actor: ACT-adopter
other-actors:
  - ACT-operator
requirements:
  - REQ-001
  - REQ-002
  - REQ-009
  - REQ-010
  - REQ-012
  - REQ-017
  - REQ-026
  - REQ-027
  - REQ-029
  - REQ-030
  - REQ-031
after:
  - [UC-014, UC-049]
  - [UC-008]
shortfalls:
  - at: 2
    issue: "#1765"
    record: ADR-034#1
pkit:
  friction:
    anchors:
      path:
        - src/project_kit/cli.py
        - src/project_kit/upgrade.py
        - src/project_kit/upgrade_agent_choices.py
        - src/project_kit/agent_appointments.py
        - src/project_kit/sync.py
        - src/project_kit/manifest.py
        - src/project_kit/migrations.py
        - src/project_kit/point_questions.py
        - src/project_kit/router.py
        - src/project_kit/candidates.py
      record:
        - COR-010
        - COR-059
        - PRJ-004
        - ADR-063
        - ADR-064
        - ADR-065#4
        - ADR-065#5
        - ADR-065#6
        - ADR-065#9
        - ADR-065#11
        - ADR-065#12
        - ADR-065#14
        - ADR-059
        - COR-061
        - COR-079#8
        - ADR-034#1
        - ADR-089#7
        - ADR-089#8
        - ADR-065#8
        - ADR-092#7
        - ADR-092#9
        - ADR-092#4
      artefact:
        - ACT-adopter
        - ACT-operator
        - REQ-001
        - REQ-002
        - REQ-009
        - REQ-010
        - REQ-012
        - REQ-017
        - REQ-026
        - REQ-027
        - REQ-029
        - REQ-030
        - REQ-031
---

# UC-051 — Upgrade the system like a dependency

**Goal:** Upgrade the system like a dependency, at a version the whole project pins, with its migrations run for me and my own files left alone.

**Other actors:**

- **Operator** (`ACT-operator`): is asked before `pkit upgrade` writes in a repository other than the session's own. So no such write happens silently ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:**

- **From [UC-014](../010-develop/UC-014-develop-methodology.md) or [UC-049](UC-049-install-system.md):** The [project](../../../glossary.md#term-project--project) runs the [system](../../../glossary.md#term-system--system): it is the [methodology](../../../glossary.md#term-methodology--methodology)'s [source repository](../../../glossary.md#term-source-repository--source-repository), or the system is installed in it.
- **From [UC-008](../040-release/UC-008-release-backbone.md):** The [release](../../../glossary.md#term-release--release) the upgrade moves to carries its [release tag](../../../glossary.md#term-release-tag--release-tag) on the [distribution](../../../glossary.md#term-distribution--distribution)'s repository. So the CLI can update to it, and a [version pin](../../../glossary.md#term-version-pin--version-pin) can name it ([PRJ-004](../../../../../../.pkit/decisions/project/PRJ-004-distribution-channel.md)).

**Assumptions:**

- The CLI was installed from a tag on a [release](../../../glossary.md#term-release--release)'s commit, `latest` or its [release tag](../../../glossary.md#term-release-tag--release-tag). So its [version](../../../glossary.md#term-version--version) names one content, and the target names what the upgrade copies ([ADR-065 point 12](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#12-a-version-identifies-content-only-for-a-tagged-install)).

**Trigger:** A newer [release](../../../glossary.md#term-release--release) of the [system](../../../glossary.md#term-system--system) ships, or the [project](../../../glossary.md#term-project--project)'s [recorded version](../../../glossary.md#term-recorded-version--recorded-version) is behind the CLI the operator runs.

**Main path:**

1. The adopter runs `pkit upgrade` in a [project](../../../glossary.md#term-project--project) that pins no [version](../../../glossary.md#term-version--version), at a terminal.
2. At its entry, before it reads anything, the [system](../../../glossary.md#term-system--system) checks that the repository it would write in is the session's own. Where it is another, the system asks the operator, and with nobody to ask it refuses ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).

> [!WARNING]
> **Not built yet:** `pkit upgrade` runs no such check, and writes in whatever repository holds its working directory. [ADR-034 point 1](../../../../../architecture/decisions/ADR-034-foreign-repo-mutation-guard.md#1-the-pkit-self-guard-is-the-honest-reliable-lever) decides that every `pkit` command that writes runs it, and #1765 tracks it.

3. The system asks the [distribution](../../../glossary.md#term-distribution--distribution)'s repository for its latest [release](../../../glossary.md#term-release--release), and finds the CLI current. It prints `pkit tool is current (v<version>).` ([ADR-063 point 1](../../../../../architecture/decisions/ADR-063-upgrade-updates-the-tool.md#1-detect-best-effort)).
4. The system checks that the CLI is not older than the project's [recorded versions](../../../glossary.md#term-recorded-version--recorded-version) or its [version pin](../../../glossary.md#term-version-pin--version-pin) ([REQ-010](../../../requirements/functional/REQ-010-stop-under-another-version.md)). It prints `Upgrading backbone: <recorded> -> <target>`, and each [component](../../../glossary.md#term-component--component) the [version transition](../../../glossary.md#term-version-transition--version-transition) moves. The target is the [backbone](../../../glossary.md#term-backbone--backbone) version the CLI ships.
5. Before it writes anything, the system checks each component's [range](../../../glossary.md#term-range--range) against the target, and the [dependency gates](../../../glossary.md#term-dependency-gate--dependency-gate) over what the transition leaves. It also checks for a new name collision of a [capability](../../../glossary.md#term-capability--capability)'s [skill](../../../glossary.md#term-skill--skill) or [agent definition](../../../glossary.md#term-agent-definition--agent-definition) ([REQ-029](../../../requirements/functional/050-adopt/REQ-029-compatibility-before-write.md) and [REQ-030](../../../requirements/functional/050-adopt/REQ-030-person-choice-never-silent.md)).
6. The system records the target as `backbone_version` in `.pkit/manifest.yaml`, before it writes anything else ([REQ-026](../../../requirements/quality/050-adopt/REQ-026-interrupted-transition-completes.md)).
7. The system copies the target's content into `.pkit/`, with every [adapter](../../../glossary.md#term-adapter--adapter) and each shipped capability the project installed, and renders `.pkit/.gitignore` ([ADR-065 point 4](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#4-a-transition-runs-in-cor-010s-order-with-seed-paths-after-the-migrations)).
8. The system runs the backbone's [migrations](../../../glossary.md#term-migration--migration) from the recorded [completion](../../../glossary.md#term-completion--completion). It then runs each adapter's migrations, and each capability's, dependencies first, and records each component's version as its migrations finish ([COR-010](../../../../../../.pkit/decisions/core/COR-010-resource-lifecycle.md), [REQ-001](../../../requirements/quality/040-release/REQ-001-migration-runs-again.md) and [REQ-017](../../../requirements/quality/040-release/REQ-017-backbone-migration-safe.md)).
9. The system creates each [seed path](../../../glossary.md#term-seed-path--seed-path) that is missing, never over one that exists. It regenerates the derived state, [merge delivery](../../../glossary.md#term-merge-delivery--merge-delivery) and deploy among it ([COR-059 point 8](../../../../../../.pkit/decisions/core/COR-059-version-transition.md#8-a-transition-of-the-backbone-creates-a-missing-seed-path-and-reconciliation-creates-none)). It reports each widening the merge brings to the project's settings (ADR-065 point 4).
10. The system records the completion as `completed_version`, and prints `(the transition is complete)` (REQ-026).
11. The system writes `.pkit/version-pin` at the target, last and whole, and prints `Upgrade complete.` ([ADR-064 point 1](../../../../../architecture/decisions/ADR-064-upgrade-pins-by-default.md#1-the-default-pin) and [REQ-027](../../../requirements/quality/050-adopt/REQ-027-pin-whole-written-last.md)).
12. Where a person can reply, the system runs in turn each question the [data points](../../../glossary.md#term-data-point--data-point) declare ([COR-061](../../../../../../.pkit/decisions/core/COR-061-point-questions.md)).

**Variants:**

- **1a.** The adopter passes `--dry-run`. The [system](../../../glossary.md#term-system--system) names the target, each [component](../../../glossary.md#term-component--component)'s move, each [migration](../../../glossary.md#term-migration--migration), any collision it would ask about and the [version pin](../../../glossary.md#term-version-pin--version-pin) it would write. It writes nothing, and runs no question ([REQ-009](../../../requirements/quality/REQ-009-preview-before-change.md)).
- **1b.** The [project](../../../glossary.md#term-project--project) is the [methodology](../../../glossary.md#term-methodology--methodology)'s [source repository](../../../glossary.md#term-source-repository--source-repository), run by its own code. The system runs [sync](../../../glossary.md#term-sync--sync)'s branch for that repository, which copies nothing and moves no [version](../../../glossary.md#term-version--version) ([ADR-059](../../../../../architecture/decisions/ADR-059-methodology-source-repository.md)). The use case ends.
- **1c.** A migration runs `pkit upgrade`. The system refuses before it reads anything, since a [version transition](../../../glossary.md#term-version-transition--version-transition) runs no transition inside it ([ADR-065 point 14](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#14-a-migration-that-runs-pkit-reaches-the-running-pkit)).
- **1d.** The adopter passes `--pre`, and the system asks the [distribution](../../../glossary.md#term-distribution--distribution)'s repository for its newest [release](../../../glossary.md#term-release--release) or [release candidate](../../../glossary.md#term-release-candidate--release-candidate) ([ADR-089 point 8](../../../../../architecture/decisions/ADR-089-release-candidates.md#8-the-way-into-a-candidate-and-the-way-on-refinement-per-adr-092)). Where that is a candidate above the CLI, the system hands over to the candidate's own upgrade, run with routing switched off. The project ends pinned at the candidate. Where it is a final release, `--pre` hands over to none.
- **1e.** The project is at a final release, and its CLI has no `--pre`. The adopter moves it onto the candidate by the candidate's own upgrade, run with routing switched off: `PKIT_NO_ROUTE=1 uvx --from <distribution URL>@v<candidate> pkit upgrade`. The system runs the main path from step 4 under the candidate's code, and pins the project at the candidate ([ADR-089 point 8](../../../../../architecture/decisions/ADR-089-release-candidates.md#8-the-way-into-a-candidate-and-the-way-on-refinement-per-adr-092)).
- **1f.** The project's [manifest](../../../glossary.md#term-manifest--manifest) records a release candidate, and a newer CLI or a version pin's hand-over would move the project to another release. First of its checks, before the refusal of 3c, the system refuses and writes nothing ([ADR-092 point 7](../../../../../architecture/decisions/ADR-092-final-release-from-head.md#7-a-project-on-a-candidate-moves-to-no-other-release)). Its message names the ways off:
  - leaving the branch that moved onto the candidate, for one at the final release the project stood at
  - from that final release, `pkit upgrade`, or a move onto a later candidate
  - for a project the candidate's `pkit init` installed, a new [install](../../../glossary.md#term-install--install) by a final release's `pkit init`
  - for a move onto the candidate cut short, `pkit upgrade --pre`, which finishes it

  The use case ends.
- **1g.** The project's manifest records a release candidate, and the adopter passes `--pre`. The system takes the recorded candidate for the newest release, whatever the distribution's repository lists ([ADR-092 point 7](../../../../../architecture/decisions/ADR-092-final-release-from-head.md#7-a-project-on-a-candidate-moves-to-no-other-release)). Where the CLI is at another release, the system hands over to the candidate's own upgrade, run with routing switched off. That upgrade finishes a move onto the candidate cut short, or finds the project at it already.
- **1h.** On the path of 1d, the newest release candidate is a [withdrawn release candidate](../../../glossary.md#term-withdrawn-release-candidate--withdrawn-release-candidate), since the repository holds the tag `withdrawn/v<candidate>` for it. The system passes that candidate by, and takes the newest release left, as 1d does ([ADR-092 point 4](../../../../../architecture/decisions/ADR-092-final-release-from-head.md#4-a-withdrawal-is-a-tag-which-pkit-upgrade---pre-passes-by-and-pkit-pin-warns-of)).
- **1i.** On the path of 1g, the distribution's repository lists a release candidate later than the recorded one, other than a withdrawn release candidate. The system names the newest such candidate, with the ways off of 1f that lead to it, and writes nothing for it ([ADR-092 point 7](../../../../../architecture/decisions/ADR-092-final-release-from-head.md#7-a-project-on-a-candidate-moves-to-no-other-release)). Where the system cannot ask the repository, it names none.
- **3a.** The CLI is behind the latest release. The system updates the CLI and runs the upgrade again under it, as [UC-048](UC-048-install-cli.md)'s steps 6 and 7 do, unless `--no-self-update` declines ([ADR-063](../../../../../architecture/decisions/ADR-063-upgrade-updates-the-tool.md) and [REQ-031](../../../requirements/constraints/050-adopt/REQ-031-cli-from-distribution-url.md)).
- **3b.** The project pins a version. The system runs the upgrade under the version pin's code, and never updates the CLI. Where a newer release resolves, it hands over to that release's upgrade, then raises the version pin last ([ADR-065 point 9](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#9-a-pinned-projects-upgrade-runs-under-the-code-of-its-pin-or-of-a-newer-release)).
- **3c.** The [router](../../../glossary.md#term-router--router) could not fetch the project's version pin, and runs the installed CLI instead. The system refuses, writes nothing, and names reconnecting, the version pin run through `uvx`, or `pkit unpin` then `pkit upgrade` ([ADR-065 point 9](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#9-a-pinned-projects-upgrade-runs-under-the-code-of-its-pin-or-of-a-newer-release)).
- **4a.** The CLI is older than the project's content or its version pin. The system refuses, writes nothing, and names the remedies ([REQ-010](../../../requirements/functional/REQ-010-stop-under-another-version.md)). The use case ends.
- **4b.** The project is at the target already. The system prints `Already at backbone v<version>; nothing to upgrade.`. It writes the version pin at that version unless `--no-pin` declines it, and the use case ends ([ADR-064 point 1](../../../../../architecture/decisions/ADR-064-upgrade-pins-by-default.md#1-the-default-pin)).
- **4c.** The last transition is incomplete. The system says `The last transition is incomplete`, and runs the [backbone](../../../glossary.md#term-backbone--backbone)'s migrations from the recorded [completion](../../../glossary.md#term-completion--completion), so this upgrade finishes that transition ([REQ-026](../../../requirements/quality/050-adopt/REQ-026-interrupted-transition-completes.md)).
- **4d.** No completion is recorded, or no manifest. The system says the project's migration history is unknown, and runs every backbone migration up to the target once ([ADR-065 point 5](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#5-a-missing-completion-runs-every-backbone-migration-once) and REQ-026).
- **4e.** The CLI is at a release candidate nobody asked for in any of these ways:
  - `--pre`
  - a run with routing switched off
  - a version pin that names it

  The system refuses and writes nothing ([ADR-089 point 7](../../../../../architecture/decisions/ADR-089-release-candidates.md#7-an-upgrade-or-an-init-refuses-a-candidate-nobody-asked-for-and-a-move-to-a-candidate-always-pins)). Its message names the ways on:
  - `pkit upgrade --pre`
  - the command of 1e
  - where the CLI is the installed one, installing the latest release instead

  The use case ends.
- **4f.** The target is a release candidate, and the adopter passed `--no-pin`. The system refuses before it writes anything, since a move to a candidate always pins ([ADR-064 point 2](../../../../../architecture/decisions/ADR-064-upgrade-pins-by-default.md#2---no-pin)). The use case ends.
- **4g.** On the path of 4a, the manifest's target is a release candidate above the CLI, left by a move cut short. Online or offline, the message names `pkit upgrade --pre`, which hands over to that candidate, whose own upgrade finishes the move. No other release finishes it ([ADR-065 point 8](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#8-each-stop-names-the-remedy-for-the-state-it-finds)).
- **4h.** The CLI is a release candidate whose migrations would start above the versions recorded at the commit it was cut from:
  - the backbone's start at the recorded completion, above the backbone's version at that commit
  - a component's start at the version it records, above the component's version at that commit

  Last of its checks, after 4e and 4a, the system refuses and writes nothing, under `--dry-run` too ([ADR-092 point 9](../../../../../architecture/decisions/ADR-092-final-release-from-head.md#9-a-candidate-admits-no-project-above-its-base)). Its message names:
  - each such start
  - a move onto the candidate from a final release at or below its versions at that commit
  - waiting for the next candidate

  The use case ends.
- **4i.** The CLI is a release candidate that carries no readable record of the versions at the commit it was cut from. Last of its checks, as in 4h, the system refuses and writes nothing. The use case ends.
- **5a.** The system finds one of these conflicts, and refuses before it writes anything, naming each ([REQ-029](../../../requirements/functional/050-adopt/REQ-029-compatibility-before-write.md)). The use case ends.
  - a component whose [range](../../../glossary.md#term-range--range) excludes the target
  - a component its distribution ships older than the project records
  - a folder of the project's own that takes a core [area](../../../glossary.md#term-area--area)'s name
- **5b.** A [dependency gate](../../../glossary.md#term-dependency-gate--dependency-gate) fails for a [capability](../../../glossary.md#term-capability--capability) that does not move. The system warns, naming each dependent, and refuses unless the adopter passes `--force` ([ADR-065 point 6](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#6-a-transition-settles-its-collisions-and-its-dependency-gates-before-it-writes)).
- **5c.** A capability's new version brings a new name collision. For each, the system asks override, skip or inspect, and records each skip before the copy, so it never asks again ([ADR-065 point 6](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#6-a-transition-settles-its-collisions-and-its-dependency-gates-before-it-writes)).
- **5d.** On the path of 5c, nobody can reply. The system refuses before it writes anything, naming a run at a terminal or a rename of the project's [artefact](../../../glossary.md#term-artefact--artefact) ([REQ-030](../../../requirements/functional/050-adopt/REQ-030-person-choice-never-silent.md)). The use case ends.
- **5e.** A moving capability needs a dependency that is missing, or one that does not move and falls outside its range. The system refuses, names what to install or upgrade first, and writes nothing, whatever flag is passed ([ADR-065 point 6](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#6-a-transition-settles-its-collisions-and-its-dependency-gates-before-it-writes)).
- **8a.** A migration exits non-zero. The system stops, records no completion and writes no version pin. The next upgrade runs that migration again (REQ-026).
- **8b.** On the path of 1d or 1e, the move onto the candidate is cut short. The adopter runs the same command again. Run again, `pkit upgrade --pre` hands over to the candidate once more, and the candidate's own upgrade of 1e runs once more. Either finishes the move from the recorded states ([ADR-089 point 8](../../../../../architecture/decisions/ADR-089-release-candidates.md#8-the-way-into-a-candidate-and-the-way-on-refinement-per-adr-092)).
- **11a.** The adopter passed `--no-pin`. The system writes no version pin, and the project keeps following the installed CLI until its next upgrade ([ADR-064 point 2](../../../../../architecture/decisions/ADR-064-upgrade-pins-by-default.md#2---no-pin)).
- **11b.** An installed capability lets the project choose the agent for a job, and the [overlay](../../../glossary.md#term-overlay--overlay) names none for it. Where a person can reply, the system asks whether to name the default agent there, or the only one offered. On a yes, or with `--agent-categories`, it writes that agent's name and deploys the [agent definitions](../../../glossary.md#term-agent-definition--agent-definition) again. Otherwise it writes nothing, and names `pkit agents appoint` ([COR-079 point 8](../../../../../../.pkit/decisions/core/COR-079-agent-grant-from-point.md#8-who-writes-the-category)).
- **11c.** On the paths of 1b and 4b, the system asks as in 11b before the use case ends. With `--dry-run`, it names the agent it would ask about, and asks nothing.
- **12a.** Nobody can reply. The system runs no question, and prints each question's command for a person to run later ([COR-061](../../../../../../.pkit/decisions/core/COR-061-point-questions.md)).

**Postconditions:** The [project](../../../glossary.md#term-project--project) holds the target [release](../../../glossary.md#term-release--release)'s content, with every [migration](../../../glossary.md#term-migration--migration) up to it run. Its [manifest](../../../glossary.md#term-manifest--manifest)'s target and [completion](../../../glossary.md#term-completion--completion) name that release, and its [version pin](../../../glossary.md#term-version-pin--version-pin) names it too, unless `--no-pin` declined it. The project's own files hold what the project wrote, beside the entries [merge delivery](../../../glossary.md#term-merge-delivery--merge-delivery) adds.

**Minimal guarantees:**

- Every refusal of step 5 comes before the first write ([REQ-029](../../../requirements/functional/050-adopt/REQ-029-compatibility-before-write.md)).
- An upgrade cut short reads as incomplete, and the next one finishes it ([REQ-026](../../../requirements/quality/050-adopt/REQ-026-interrupted-transition-completes.md)).
- A failed upgrade writes no [version pin](../../../glossary.md#term-version-pin--version-pin), and a version pin is never torn ([REQ-027](../../../requirements/quality/050-adopt/REQ-027-pin-whole-written-last.md)).
- No new name collision is settled silently ([REQ-030](../../../requirements/functional/050-adopt/REQ-030-person-choice-never-silent.md)).
- No upgrade names the agent for a job without a person's yes to that write ([COR-079 point 8](../../../../../../.pkit/decisions/core/COR-079-agent-grant-from-point.md#8-who-writes-the-category) and `agent_appointments.py`).
- The upgrade writes [project-owned content](../../../glossary.md#term-project-owned-content--project-owned-content) only through the writers that [ADR-065 point 11](../../../../../architecture/decisions/ADR-065-upgrade-runs-the-transition.md#11-each-writer-of-a-project-owned-path-is-named-and-each-owner-of-derivable-state) names ([REQ-002](../../../requirements/functional/REQ-002-project-owned-writers.md)). COR-079 point 8 names one more, the upgrade's write of the agent for a job.
