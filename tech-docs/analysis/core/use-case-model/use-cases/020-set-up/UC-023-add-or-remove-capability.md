---
id: UC-023
title: Add or remove a capability, and be told of a name collision
status: active
actor: ACT-adopter
other-actors:
  - ACT-operator
after:
  - [UC-014, UC-049]
  - [UC-015, UC-048, environment]
  - [UC-014, UC-019, UC-049]
requirements:
  - REQ-002
  - REQ-009
  - REQ-010
  - REQ-011
  - REQ-012
shortfalls:
  - at: 2
    issue: "#1765"
    record: ADR-034#1
  - at: "3d"
    issue: "#3229"
    record: ADR-040#1
  - at: "3d"
    issue: "#3349"
    record: ADR-040#1
  - at: 13
    issue: "#1765"
    record: ADR-034#1
pkit:
  friction:
    anchors:
      path:
        - src/project_kit/cli.py
        - src/project_kit/capabilities.py
        - src/project_kit/capability_plans.py
        - src/project_kit/capability_fetch.py
        - src/project_kit/agents_overlay.py
        - src/project_kit/write_categories.py
        - src/project_kit/agent_appointments.py
        - src/project_kit/agent_category_plan.py
        - src/project_kit/declared_rule_sets.py
        - src/project_kit/point_questions.py
        - src/project_kit/manifest.py
        - src/project_kit/loaded_rules.py
        - src/project_kit/visibility.py
      record:
        - COR-017
        - COR-030
        - COR-031
        - COR-041
        - COR-051#3
        - COR-053#1
        - COR-053#6
        - COR-053#8
        - COR-061
        - COR-070#2
        - COR-070#3
        - ADR-009#7
        - ADR-059
        - ADR-034#1
        - ADR-040#1
        - ADR-076#2
        - ADR-076#6
        - ADR-088#3
        - ADR-088#5
        - COR-079#8
        - ADR-131
      artefact:
        - ACT-adopter
        - ACT-operator
        - REQ-002
        - REQ-009
        - REQ-010
        - REQ-011
        - REQ-012
---

# UC-023 — Add or remove a capability, and be told of a name collision

**Goal:** Add or remove a capability, one shared from another of my repositories included, and be told of a name collision instead of being overwritten.

**Other actors:**

- **Operator** (`ACT-operator`): is asked before the [install](../../../glossary.md#term-install--install) or the uninstall writes in another repository than the session's own. So no such write happens silently ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:**

- **From [UC-014](../010-develop/UC-014-develop-methodology.md) or [UC-049](../050-adopt/UC-049-install-system.md):** The [project](../../../glossary.md#term-project--project) runs the [system](../../../glossary.md#term-system--system): it is the [methodology](../../../glossary.md#term-methodology--methodology)'s [source repository](../../../glossary.md#term-source-repository--source-repository), or the system is installed in it.
- **From [UC-015](../010-develop/UC-015-package-capability.md) or [UC-048](../050-adopt/UC-048-install-cli.md), or Environment:** The [capability](../../../glossary.md#term-capability--capability) is on hand. The source repository authors it, the [distribution](../../../glossary.md#term-distribution--distribution) of the running CLI ships it, or another repository of the adopter's authors it ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-041](../../../../../../.pkit/decisions/core/COR-041-external-source-distribution.md)).
- **From UC-014, [UC-019](../010-develop/UC-019-adapt-harness.md) or UC-049:** An [adapter](../../../glossary.md#term-adapter--adapter) for the project's [harness](../../../glossary.md#term-harness--harness) deploys [skills](../../../glossary.md#term-skill--skill) and [agent definitions](../../../glossary.md#term-agent-definition--agent-definition) where that harness reads them.

**Assumptions:** None.

**Trigger:** The [project](../../../glossary.md#term-project--project) comes to need a discipline a [capability](../../../glossary.md#term-capability--capability) packages, or no longer needs one it installed ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md)).

**Main path:**

1. The adopter runs `pkit capabilities install <name>`.
2. At its entry, before it reads anything, the [system](../../../glossary.md#term-system--system) checks that the repository it would write in is the session's own. Where it is another, the system asks the operator, and with nobody to ask it refuses ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).

> [!WARNING]
> **Not built yet:** `pkit capabilities install` runs no such check, and writes in whatever repository holds its working directory. [ADR-034 point 1](../../../../../architecture/decisions/ADR-034-foreign-repo-mutation-guard.md#1-the-pkit-self-guard-is-the-honest-reliable-lever) decides that every `pkit` command that writes runs it, and #1765 tracks it.

3. The system refuses a name that is reserved, or that an [adapter](../../../glossary.md#term-adapter--adapter) holds. It finds the [capability](../../../glossary.md#term-capability--capability) in the [methodology](../../../glossary.md#term-methodology--methodology)'s tree, `.pkit/capabilities/<name>/`.
4. The system checks the capability against the [backbone](../../../glossary.md#term-backbone--backbone) the [project](../../../glossary.md#term-project--project) records, and against the capabilities installed ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-030](../../../../../../.pkit/decisions/core/COR-030-capability-dependencies.md)). Its [range](../../../glossary.md#term-range--range) on the backbone, each capability it requires and each range an installed capability declares on it must hold.
5. The system checks that no [rule set](../../../glossary.md#term-rule-set--rule-set) of the capability takes a name a project rule set declares ([COR-051 point 3](../../../../../../.pkit/decisions/core/COR-051-rule-sets.md#3-identifiers)).
6. The system finds that the project is the methodology's [source repository](../../../glossary.md#term-source-repository--source-repository), run by its own code, where the capability's subtree is its source ([ADR-059](../../../../../architecture/decisions/ADR-059-methodology-source-repository.md)). So it registers the capability in place, as [UC-014](../010-develop/UC-014-develop-methodology.md)'s variant 2d does.
7. The system checks that none of the capability's [skills](../../../glossary.md#term-skill--skill) or [agent definitions](../../../glossary.md#term-agent-definition--agent-definition) collides with other content the project holds.
8. The system records the capability in the [manifest](../../../glossary.md#term-manifest--manifest) with the [component origin](../../../glossary.md#term-component-origin--component-origin) `kit-shipped`, and copies nothing ([COR-031](../../../../../../.pkit/decisions/core/COR-031-capability-origin.md)). It prints `Registered capability '<name>' v<version> in place at .pkit/capabilities/<name>/: it is authored in this repository, the methodology's source, so nothing was copied (ADR-059).`
9. The capability may declare a project rule set. Where no rule set of the project's own inherits its [method rule set](../../../glossary.md#term-method-rule-set--method-rule-set), the system creates that set (COR-017). Running [install](../../../glossary.md#term-install--install) is the [consent](../../../glossary.md#term-consent--consent). It prints `created the project rule set <set> at <path>, inheriting <pin> (COR-017): it is the project's own, to edit or remove`.
20. The capability may declare [overlay categories](../../../glossary.md#term-overlay-category--overlay-category) for its agent definitions' writes. Where the [overlay](../../../glossary.md#term-overlay--overlay) gives such a category no value, the system writes the capability's default for it there, before the deploy ([ADR-088 point 5](../../../../../architecture/decisions/ADR-088-capability-default-write-paths.md#5-install-provisions-the-query-writes-the-defaults-then-deploys)). It prints `wrote <category> = <paths> in .pkit/agents/project/overlay.yaml; edit it and the value is the project's.`
17. The capability may ship [operational rules](../../../glossary.md#term-operational-rule--operational-rule) of its own, as one [loaded rule set](../../../glossary.md#term-loaded-rule-set--loaded-rule-set). Running install is the consent to them too ([COR-070 point 3](../../../../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md#3-installing-a-capability-accepts-its-loaded-set)). The system prints `Loaded rules — what this step newly binds (COR-070 point 3):`, then the set and each [rule](../../../glossary.md#term-rule--rule) the install newly binds ([ADR-076 point 6](../../../../../architecture/decisions/ADR-076-capability-rules-index.md#6-the-lifecycle-says-which-rules-it-newly-binds)).
18. The system renders the capabilities' [rules index](../../../glossary.md#term-rules-index--rules-index), `.pkit/rules/capabilities.md`, again. Where the capability ships operational rules, the index now lists the capability's [loaded file](../../../glossary.md#term-loaded-file--loaded-file), `.pkit/capabilities/<name>/rules.md`. The [harness](../../../glossary.md#term-harness--harness)'s [instruction file](../../../glossary.md#term-instruction-file--instruction-file) reaches that file through the index's include ([COR-070 point 2](../../../../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md#2-the-adapter-delivers-the-loaded-file-by-the-route-that-carries-cores-rules) and [ADR-076 point 2](../../../../../architecture/decisions/ADR-076-capability-rules-index.md#2-the-backbone-renders-an-index-and-claudemd-includes-it)).
10. The system runs each adapter's scripts, which deploy the capability's skills and agent definitions. It renders `.pkit/.gitignore` from the [components](../../../glossary.md#term-component--component)' declarations, which now include the capability's ([ADR-009 point 7](../../../../../architecture/decisions/ADR-009-git-footprint-visibility.md#7-runtime-local-ignore-lines-ship-through-a-pkit-owned-pkitgitignore-rendered-wholesale)). It sets up each command the capability registers.
11. Where a person can reply, the system runs in turn each question the capability's [data points](../../../glossary.md#term-data-point--data-point) declare ([COR-061](../../../../../../.pkit/decisions/core/COR-061-point-questions.md)). It prints `<n> question(s) the data points declare (COR-061):`, then a line for each.
21. The capability may have an unmet need that a capability of the local [capability catalogue](../../../glossary.md#term-capability-catalogue--capability-catalogue), not installed, would meet. For each such capability, the system prints one line, which says what it would give the installed one and names `pkit capabilities show <name>`. An example is `suggested    <name> (kit-shipped) would give <installed>: a provider of the <role> role`. It names no need of another installed capability ([ADR-131](../../../../../architecture/decisions/ADR-131-hub-of-apps.md)), and installs and fetches nothing ([COR-053 point 8](../../../../../../.pkit/decisions/core/COR-053-connection-points.md#8-discovery-a-plan-predicts-the-wiring-exactly) and [REQ-011](../../../requirements/constraints/020-set-up/REQ-011-suggestion-offline.md)).
12. Later, the adopter runs `pkit capabilities uninstall <name>`.
13. At its entry, the uninstall checks the repository as step 2 does (REQ-012).

> [!WARNING]
> **Not built yet:** `pkit capabilities uninstall` runs no such check. ADR-034 point 1 decides that every `pkit` command that writes runs it, and #1765 tracks it.

14. The system checks that no installed capability requires the capability, and that no installed [process](../../../glossary.md#term-process--process) or contribution waits on it as mandatory. It also checks that nothing in the project refers to it (COR-017). A citation `[<name>:DEC-001]` refers to it, and so does a rule set that inherits its method rule set.
15. The system says that the subtree is the capability's source, and asks `Unregister '<name>' and keep .pkit/capabilities/<name>/?` (ADR-059).
16. On a yes, the system has each adapter take back what it deployed for the capability, and takes the capability out of the manifest. It deletes nothing, and prints `Unregistered capability '<name>'; nothing was deleted: its source stays at .pkit/capabilities/<name>/.`
19. The system renders the capabilities' rules index again, without the capability's loaded file. So the instruction file reaches none of the capability's operational rules (COR-070 point 2). The system renders `.pkit/.gitignore` again too, without the lines the capability declares (ADR-009 point 7).

**Variants:**

- **1a.** The adopter passes `--plan`. The [system](../../../glossary.md#term-system--system) shows what the [install](../../../glossary.md#term-install--install) would connect to and the conflicts it would leave, and writes nothing ([UC-024](UC-024-see-capability-connections.md)).
- **1b.** The adopter passes `--dry-run`. The system runs every check, and says what it would register, create and ask. It names each [rule](../../../glossary.md#term-rule--rule) the install would newly bind, as step 17 does, so the adopter reads the rules before consenting to them. It writes nothing ([REQ-009](../../../requirements/quality/REQ-009-preview-before-change.md)).
- **1c.** The [project](../../../glossary.md#term-project--project) is not the [methodology](../../../glossary.md#term-methodology--methodology)'s [source repository](../../../glossary.md#term-source-repository--source-repository). The running CLI is at another [version](../../../glossary.md#term-version--version) than the project records, or a [version transition](../../../glossary.md#term-version-transition--version-transition) is incomplete. The system stops before it reads anything, under `--dry-run` and `--plan` too, names the remedy, and writes nothing ([REQ-010](../../../requirements/functional/REQ-010-stop-under-another-version.md)). The use case ends.
- **1d.** The project is the methodology's source repository, and the running code is not its own ([UC-014](../010-develop/UC-014-develop-methodology.md) variants 3a and 3b). The system refuses, since the install would copy the [capability](../../../glossary.md#term-capability--capability) from that code's tree into the one it is built from. It names the checkout's own code to run instead, and writes nothing ([ADR-059](../../../../../architecture/decisions/ADR-059-methodology-source-repository.md)). The uninstall refuses the same way.
- **3a.** The name is reserved, or an [adapter](../../../glossary.md#term-adapter--adapter) holds it. The system refuses, saying which, and writes nothing. The use case ends.
- **3b.** No capability of that name ships with the running CLI. The system refuses, naming `pkit capabilities list`, and writes nothing. A capability the project authors is registered instead ([UC-016](../010-develop/UC-016-keep-capability.md)).
- **3c.** The capability is installed already. The system refuses, naming `pkit capabilities upgrade <name>`, and writes nothing. The use case ends.
- **3d.** The project is not the methodology's source repository (6a). The capability is authored in another repository, from which the adopter shares it, such as an organisation's own ([COR-041](../../../../../../.pkit/decisions/core/COR-041-external-source-distribution.md)). The system pulls it whole, at a ref of that repository the project pins, and checks it as steps 4 and 5 do. It settles each collision as variant 7b does, and records the capability with the [component origin](../../../glossary.md#term-component-origin--component-origin) `externally-sourced` before the path goes on at step 9.

> [!WARNING]
> **Not built yet:** the system pins a tag or a commit's full id, and refuses a branch. [ADR-040](../../../../../architecture/decisions/ADR-040-external-source-write-path.md) decides that a branch may be the ref, and #3229 tracks it.

> [!WARNING]
> **Not built yet:** the system refuses `--from` and `--ref`, naming why, before it reads anything, and writes nothing. ADR-040 decides that the system pulls the capability at the ref the project pins, and #3349 lifts the refusal.

- **3e.** The capability is authored in another repository, as in 3d, and the project is the methodology's source repository, run by its own code. The system refuses, since a fetched copy would be bundled into the [distribution](../../../glossary.md#term-distribution--distribution) from there, and writes nothing ([ADR-059](../../../../../architecture/decisions/ADR-059-methodology-source-repository.md)). The use case ends.
- **4a.** The [backbone](../../../glossary.md#term-backbone--backbone) lies outside the capability's [range](../../../glossary.md#term-range--range), or a capability it requires is missing or outside its range. The system refuses, naming what to install or upgrade first, and writes nothing ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-030](../../../../../../.pkit/decisions/core/COR-030-capability-dependencies.md)).
- **4b.** The capability's version lies outside a range an installed capability declares for it. The system warns, naming each such dependent and its range, and refuses unless the adopter passes `--force` ([COR-030](../../../../../../.pkit/decisions/core/COR-030-capability-dependencies.md)).
- **4c.** A [process](../../../glossary.md#term-process--process) [connection](../../../glossary.md#term-connection--connection) or a contribution to a [data point](../../../glossary.md#term-data-point--data-point) that the capability marks mandatory lacks its target, or has none at a compatible version. The system refuses with `capability '<name>' v<version> has <n> unmet mandatory connection(s):`, and lists them. It ends with `Install or upgrade the upstream first, then retry (COR-053 point 6).`, and writes nothing.
- **5a.** A [rule set](../../../glossary.md#term-rule-set--rule-set) of the capability takes a name a project rule set declares. The system refuses, naming the set and both files, and writes nothing ([COR-051 point 3](../../../../../../.pkit/decisions/core/COR-051-rule-sets.md#3-identifiers)).
- **6a.** The project is not the methodology's source repository. The system takes the capability from the distribution of the running CLI, and copies it, as variants 7b and 8a say ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md)).
- **7a.** In the source repository, a [skill](../../../glossary.md#term-skill--skill) or an [agent definition](../../../glossary.md#term-agent-definition--agent-definition) of the capability collides with other content of the project. The system lists each, refuses with `rename the colliding artifact(s) in your capability tree, then retry.`, and writes nothing.
- **7b.** The project is not the source repository (6a), and a skill or an agent definition of the capability collides with one the project holds. For each, the system prints `<kind> '<name>' collides with existing <path>`, and asks `[override / skip / inspect]` ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md)):
  - **override:** the capability's file replaces the project's once the copy is in place. Git holds the project's file, so the adopter can get it back.
  - **override of another capability's agent definition, or of the core's:** nothing is removed. Against another capability's, the system records the project's choice of this capability for the agent's name (COR-017).
  - **skip:** the project's file stays, and the rest of the capability installs without that file.
  - **inspect:** the system shows how the two files differ, and asks again.
- **7c.** The adopter chooses override for a file git does not hold as it stands. The system refuses the override, since git could not give the file back, and asks again.
- **7d.** Nobody can reply to the question of variant 7b, since standard input is no terminal. The install stops before anything is copied, and writes nothing.
- **8a.** The project is not the source repository (6a). The system copies the subtree into `.pkit/capabilities/<name>/`, and records the capability in the [manifest](../../../glossary.md#term-manifest--manifest) as `kit-shipped`, naming each skipped skill or agent definition. It prints `Installed capability '<name>' v<version> at .pkit/capabilities/<name>/`, and removes each file the adopter overrode. The path goes on at step 9.
- **9a.** A rule set of the project's own inherits the capability's [method rule set](../../../glossary.md#term-method-rule-set--method-rule-set) already. The system creates none, and names the set that inherits it.
- **9b.** The set's file exists, or another rule set declares its name. The system creates none, since install never writes over the project's content, and warns, saying why ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md)). It names `pkit capabilities project-rule-set <name>`, which shows the set install declares.
- **11a.** Nobody can reply, since standard input and standard output are not both terminals. The system runs no question, and records nothing. It prints each question's command, for a person to run later ([COR-061](../../../../../../.pkit/decisions/core/COR-061-point-questions.md)).
- **12a.** The capability is one the adopter authored in the project, registered as `incubated-in-repo`. Its uninstall keeps the subtree, as UC-016 says.
- **12b.** The adopter passes `--plan`. The system lists what the uninstall would leave without a [provider](../../../glossary.md#term-provider--provider), and each entry of the [backbone configuration](../../../glossary.md#term-backbone-configuration--backbone-configuration) that still names the capability. It writes nothing ([COR-053 point 8](../../../../../../.pkit/decisions/core/COR-053-connection-points.md#8-discovery-a-plan-predicts-the-wiring-exactly)).
- **12c.** The adopter passes `--dry-run`. The system says what the uninstall would unregister or remove, and writes nothing (REQ-009).
- **14a.** An installed capability requires the capability. The system refuses with `Refusing to uninstall '<name>': <n> installed capability(ies) declare a required dependency on it:`, names each, and writes nothing. `--force` overrides the refusal.
- **14b.** An installed capability's mandatory connection, to a process or a data point, waits on the capability. The system warns, naming each connection the uninstall would leave unmet, and refuses unless the adopter passes `--force` ([COR-053 point 6](../../../../../../.pkit/decisions/core/COR-053-connection-points.md#6-optional-by-default-mandatory-only-with-a-reason-on-the-individual-connection)).
- **14c.** Something in the project refers to the capability. The system refuses with `Refusing to uninstall '<name>': <n> reference(s) found:`, and lists them. It ends with `Clean references first, or pass --force to override.`, and writes nothing ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md)).
- **15a.** The project is not the methodology's source repository. The system asks nothing, deletes the subtree, and takes the capability out of the manifest. It then does four things:
  - prints `Removed capability '<name>' from <path>`
  - renders the capabilities' [rules index](../../../glossary.md#term-rules-index--rules-index), as step 19 says
  - runs each adapter's scripts, which drop what they deployed for the capability
  - renders `.pkit/.gitignore`, as step 19 says
- **15b.** In the source repository, the adopter passes `--purge`. The system refuses, since uninstall never deletes a capability's source, and names `git rm -r .pkit/capabilities/<name>` ([ADR-059](../../../../../architecture/decisions/ADR-059-methodology-source-repository.md)).
- **15c.** The adopter declines. The system writes nothing, and the use case ends.
- **20a.** A path of a default holds content already. Where a person can reply, the system asks once for the run, listing each category with its paths and its owner. With nobody to reply, or on a no, it leaves that category unset, and names `pkit agents reconcile --write` and `pkit agents adopt <agent>`.
- **20b.** The capability's [query command](../../../glossary.md#term-query-command--query-command) gives no result, or names a path the system refuses, such as one in what [sync](../../../glossary.md#term-sync--sync) manages ([ADR-088 point 3](../../../../../architecture/decisions/ADR-088-capability-default-write-paths.md#3-a-writer-checks-the-whole-answer-before-it-writes)). The system leaves the category unset, and says why. The install goes on, and the adapter skips the category's owner ([UC-027](UC-027-find-agent-definition-deployed.md) variant 6a).
- **20c.** The capability lets the project choose the agent for a job, and the [overlay](../../../glossary.md#term-overlay--overlay) names none for it. Where a person can reply, the system asks whether to name the default agent there, or the only one offered. On a yes, or with `--agent-categories`, it writes that agent's name before the deploy. Otherwise it writes nothing, and names `pkit agents appoint` ([COR-079 point 8](../../../../../../.pkit/decisions/core/COR-079-agent-grant-from-point.md#8-who-writes-the-category)).
- **21a.** The capability has no unmet need, or no capability of the local catalogue meets one. The system suggests nothing.

**Postconditions:**

- Once installed, the [manifest](../../../glossary.md#term-manifest--manifest) records the [capability](../../../glossary.md#term-capability--capability), and its [skills](../../../glossary.md#term-skill--skill) and [agent definitions](../../../glossary.md#term-agent-definition--agent-definition) are deployed where the [harness](../../../glossary.md#term-harness--harness) reads them. Where it ships [operational rules](../../../glossary.md#term-operational-rule--operational-rule), the capabilities' [rules index](../../../glossary.md#term-rules-index--rules-index) lists the capability's [loaded file](../../../glossary.md#term-loaded-file--loaded-file). Where it declares a [project](../../../glossary.md#term-project--project) [rule set](../../../glossary.md#term-rule-set--rule-set), and none of the project's own inherits its [method rule set](../../../glossary.md#term-method-rule-set--method-rule-set), the project owns that set. `.pkit/.gitignore` holds the lines the capability declares, so the next [sync](../../../glossary.md#term-sync--sync) leaves that file as it is.
- Once installed, another installed capability may also provide a [role](../../../glossary.md#term-role--role) the capability provides. Then two installed capabilities provide that role, and it has no [provider](../../../glossary.md#term-provider--provider) until the project selects one ([COR-053 point 1](../../../../../../.pkit/decisions/core/COR-053-connection-points.md#1-roles)).
- In the [source repository](../../../glossary.md#term-source-repository--source-repository), the capability's subtree is its source, and nothing was copied. Elsewhere, the project holds a copy at the [version](../../../glossary.md#term-version--version) it records. The manifest records each skill or agent definition skipped, by its kind and name.
- Once installed, the [overlay](../../../glossary.md#term-overlay--overlay) gives each [overlay category](../../../glossary.md#term-overlay-category--overlay-category) the capability declares a value, save one variant 20a or 20b left unset. Where it gave the category none before, the value is the default the [system](../../../glossary.md#term-system--system) wrote.
- Once uninstalled, the manifest no longer records the capability, and none of its skills or agent definitions is deployed. The index no longer lists its operational rules, and `.pkit/.gitignore` no longer holds any of its lines. In the source repository its subtree stays.

**Minimal guarantees:**

- Every check runs before the first write, so an [install](../../../glossary.md#term-install--install) that refuses leaves the [manifest](../../../glossary.md#term-manifest--manifest) and the [project](../../../glossary.md#term-project--project)'s files as they were (`cli.py`).
- No collision is settled silently: the [source repository](../../../glossary.md#term-source-repository--source-repository) refuses it, and elsewhere the adopter chooses for each ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and `capabilities.py`).
- An override removes only a file that git holds as it stands, so git can give it back (`capabilities.py`).
- The install never writes over a file of the project's to create its [rule set](../../../glossary.md#term-rule-set--rule-set) (COR-017 and `declared_rule_sets.py`).
- No install names the agent for a job without a person's yes to that write ([COR-079 point 8](../../../../../../.pkit/decisions/core/COR-079-agent-grant-from-point.md#8-who-writes-the-category) and `agent_appointments.py`).
- The install never writes over a value the [overlay](../../../glossary.md#term-overlay--overlay) gives a category, and never fails on a default ([ADR-088 point 5](../../../../../architecture/decisions/ADR-088-capability-default-write-paths.md#5-install-provisions-the-query-writes-the-defaults-then-deploys)).
- Uninstall never deletes a [capability](../../../glossary.md#term-capability--capability)'s subtree in the source repository ([ADR-059](../../../../../architecture/decisions/ADR-059-methodology-source-repository.md) and `cli.py`).
