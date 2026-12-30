---
id: UC-027
title: Find my agent definition deployed, with the project's paths and my grants
status: active
actor: ACT-ai-agent
other-actors:
  - ACT-operator
  - ACT-adopter
after:
  - [UC-014, UC-049]
  - [UC-014, UC-019, UC-049]
  - [UC-022, UC-023, UC-049]
  - [UC-022]
requirements:
  - REQ-002
  - REQ-005
  - REQ-009
  - REQ-010
  - REQ-012
  - REQ-013
  - REQ-016
shortfalls:
  - at: 2
    issue: "#1765"
    record: ADR-034#1
pkit:
  friction:
    anchors:
      path:
        - src/project_kit/agents_overlay.py
        - src/project_kit/agent_policy.py
        - src/project_kit/install.py
        - src/project_kit/sync.py
        - src/project_kit/cli.py
        - .pkit/adapters/README.md
        - .pkit/adapters/claude-code/deploy-agents.sh
        - .pkit/adapters/claude-code/_resolve_agent.py
        - .pkit/adapters/claude-code/_agent_reach.py
        - .pkit/adapters/claude-code/tool-access.json
        - .pkit/agents/README.md
        - .pkit/agents/definition_source.py
        - .pkit/agents/tool_access.py
        - .pkit/agents/overlay_values.py
        - .pkit/agents/agent_categories.py
        - .pkit/lifecycle/capability_records.py
        - .pkit/lifecycle/ownership.py
        - .pkit/permissions/decide.py
      record:
        - COR-013#1
        - COR-013#5
        - COR-013#7
        - COR-013#8
        - COR-017
        - COR-026
        - COR-028#1
        - ADR-004#1
        - ADR-016
        - ADR-051#6
        - ADR-052
        - ADR-034#1
        - ADR-066
        - ADR-085
        - ADR-086
        - ADR-087
        - ADR-088#5
        - ADR-088#7
        - COR-075
        - COR-079#4
        - ADR-124#5
        - ADR-124#6
        - ADR-110
      artefact:
        - ACT-ai-agent
        - ACT-operator
        - ACT-adopter
        - REQ-002
        - REQ-005
        - REQ-009
        - REQ-010
        - REQ-012
        - REQ-013
        - REQ-016
---

# UC-027 — Find my agent definition deployed, with the project's paths and my grants

**Goal:** Find my agent definition deployed, with the project's own paths filled in and my own permission grants applied.

**Other actors:**

- **Operator** (`ACT-operator`): runs `pkit sync`, which deploys the [agent definitions](../../../glossary.md#term-agent-definition--agent-definition) into the clone. The operator is asked before [sync](../../../glossary.md#term-sync--sync) writes in another repository than the session's own ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).
- **Adopter** (`ACT-adopter`): names the [project](../../../glossary.md#term-project--project)'s paths for each [overlay category](../../../glossary.md#term-overlay-category--overlay-category) in the [overlay](../../../glossary.md#term-overlay--overlay), and grants each agent its privileges ([UC-022](UC-022-add-own-additions.md)). The deploy never writes over an agent definition the adopter wrote under the same name.

**Preconditions:**

- **From [UC-014](../010-develop/UC-014-develop-methodology.md) or [UC-049](../050-adopt/UC-049-install-system.md):** The [project](../../../glossary.md#term-project--project) runs the [system](../../../glossary.md#term-system--system): it is the [methodology](../../../glossary.md#term-methodology--methodology)'s [source repository](../../../glossary.md#term-source-repository--source-repository), or the system is installed in it.
- **From UC-014, [UC-019](../010-develop/UC-019-adapt-harness.md) or UC-049:** An [adapter](../../../glossary.md#term-adapter--adapter) for the project's [harness](../../../glossary.md#term-harness--harness) deploys [skills](../../../glossary.md#term-skill--skill) and [agent definitions](../../../glossary.md#term-agent-definition--agent-definition) where that harness reads them.
- **From [UC-022](UC-022-add-own-additions.md), [UC-023](UC-023-add-or-remove-capability.md) or UC-049:** The [overlay](../../../glossary.md#term-overlay--overlay), `.pkit/agents/project/overlay.yaml`, holds a path for each [overlay category](../../../glossary.md#term-overlay-category--overlay-category) it sets. First [install](../../../glossary.md#term-install--install) seeds the overlay with a value for each category the methodology's own agent definitions name (`install.py`). A [capability](../../../glossary.md#term-capability--capability)'s install writes the default it declares for each category its agent definitions write ([ADR-088 point 5](../../../../../architecture/decisions/ADR-088-capability-default-write-paths.md#5-install-provisions-the-query-writes-the-defaults-then-deploys)). So those agent definitions deploy before the adopter names a path.
- **From UC-022:** The project's own grants lie beside the methodology's.

**Assumptions:**

- The [harness](../../../glossary.md#term-harness--harness) loads a deployed [agent definition](../../../glossary.md#term-agent-definition--agent-definition) when a session dispatches the agent. With a `tools:` list, the harness gives the agent only the tools the list names. With no `tools:` or `withheld:` list, the harness gives the agent the tools a session gives a helper ([ADR-004 point 1](../../../../../architecture/decisions/ADR-004-autonomy-intent-confinement.md#1-intent-what-may-be-invoked) and [COR-013 point 7](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#7-an-agents-tool-access)). Claude Code, for one, reads `.claude/agents/<name>.md`.
- With a `withheld:` list, the harness gives the agent every tool but those the list names. For an agent a session dispatches, that rests on the [harness requirement](../../../glossary.md#term-harness-requirement--harness-requirement) `helper-withheld-tools`, which nobody has measured yet ([ADR-085 point 3](../../../../../architecture/decisions/ADR-085-agent-tool-access.md#3-the-claude-code-behaviour-this-rests-on-is-declared)).
- The harness names the dispatched agent in each tool call it hands the [permission hook](../../../glossary.md#term-permission-hook--permission-hook), as Claude Code's `agent_type` does ([ADR-066](../../../../../architecture/decisions/ADR-066-unattended-agent-runner.md) and `decide.py`).
- The running agent holds the whole of its deployed instructions from its start. So it is told the [project](../../../glossary.md#term-project--project)'s paths in the statement they open with, even where the harness gives it none of the front matter. That rests on the harness requirement `agent-holds-instructions` ([COR-075 point 3](../../../../../../.pkit/decisions/core/COR-075-agent-told-overlay.md#3-every-adapter-delivers-it)). The deploy fills no [placeholder](../../../glossary.md#term-placeholder--placeholder) in the body, which keeps each `<category>` as written.
- The agent changes only the paths its agent definition owns. Its `owns:` is metadata, not a permission, so nothing at run time holds the agent to it ([ADR-051 point 6](../../../../../architecture/decisions/ADR-051-process-author-edit-authority.md#6-the-mechanical-layer-is-a-validation-time-guarantee-an-honest-interlock-at-runtime)).

**Trigger:** The operator runs `pkit sync` in a clone, such as after pulling a [change](../../../glossary.md#term-change--change).

**Main path:**

1. The operator runs `pkit sync`.
2. At its entry, before it reads anything, [sync](../../../glossary.md#term-sync--sync) checks that the repository it would write in is the session's own. Where it is another, the [system](../../../glossary.md#term-system--system) asks the operator, and with nobody to ask it refuses ([REQ-012](../../../requirements/functional/REQ-012-ask-before-another-repository.md)).

> [!WARNING]
> **Not built yet:** `pkit sync` runs no such check, and writes in whatever repository holds its working directory. [ADR-034 point 1](../../../../../architecture/decisions/ADR-034-foreign-repo-mutation-guard.md#1-the-pkit-self-guard-is-the-honest-reliable-lever) decides that every `pkit` command that writes runs it, and #1765 tracks it.

3. The system checks that the running CLI is at the [version](../../../glossary.md#term-version--version) the [project](../../../glossary.md#term-project--project) records, and that no [version transition](../../../glossary.md#term-version-transition--version-transition) is incomplete ([REQ-010](../../../requirements/functional/REQ-010-stop-under-another-version.md)).
4. The system runs each [adapter](../../../glossary.md#term-adapter--adapter)'s deploy scripts (`.pkit/adapters/README.md`). The fourth, `deploy-agents.sh`, deploys each [agent definition](../../../glossary.md#term-agent-definition--agent-definition) where its [harness](../../../glossary.md#term-harness--harness) reads it ([COR-013 point 1](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#1-the-agents-area)).
5. Where several sources ship an agent definition of one name, the adapter deploys the project's ([COR-013 point 8](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#8-which-definition-of-a-name-is-the-agent)). Otherwise it deploys an installed [capability](../../../glossary.md#term-capability--capability)'s, and else the core's ([COR-026](../../../../../../.pkit/decisions/core/COR-026-agent-placement-by-discipline.md)). Between two capabilities, it deploys the one the project chose for the name, else the first by code points ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and `.pkit/agents/definition_source.py`).
6. The adapter replaces each [placeholder](../../../glossary.md#term-placeholder--placeholder) `<category>` in the agent definition's front matter with the paths the [overlay](../../../glossary.md#term-overlay--overlay) gives that [overlay category](../../../glossary.md#term-overlay-category--overlay-category). A value under `overrides.<name>` replaces the top-level one for that agent definition, and is never merged with it ([COR-013 point 5](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#5-adopter-overlay-for-paths-outside-pkit-and-through-an-agent-category-which-agents-an-agent-may-start)). The adapter opens the body with what the overlay gives each category the agent definition names, as one reader reads every value ([COR-075](../../../../../../.pkit/decisions/core/COR-075-agent-told-overlay.md) and `.pkit/agents/overlay_values.py`).
7. The adapter carries the agent definition's model and its effort into what it deploys, each from the overlay's override, or else from the front matter. It writes none whose value is `inherit` or absent (`agent_policy.py`).
   - **The tools:** it writes the agent definition's `tools:` or `withheld:` list in the harness's own key, as the agents [area](../../../glossary.md#term-area--area)'s reader reads the list ([ADR-086](../../../../../architecture/decisions/ADR-086-tool-access-reader.md) and `.pkit/agents/tool_access.py`).
   - **An agent the project chose:** a `tools:` list may name an [agent category](../../../glossary.md#term-agent-category--agent-category), which holds the agent chosen for a job. The adapter writes that agent there, and names it in the statement the agent definition's instructions open with ([COR-079 point 4](../../../../../../.pkit/decisions/core/COR-079-agent-grant-from-point.md#4-the-deploy-resolves-it-from-the-overlay-and-checks-it-before-it-writes) and `_agent_reach.py`).
8. The adapter writes the deployed agent definition with its own [deploy mark](../../../glossary.md#term-deploy-mark--deploy-mark), so a later run tells its own files from the adopter's (`.pkit/adapters/README.md`).
9. A session dispatches the agent for its remit.
10. The harness loads the deployed agent definition. The agent is told the project's own paths in the statement its instructions open with, not in its front matter. With a `tools:` list, the agent holds only the tools the list names ([ADR-004 point 1](../../../../../architecture/decisions/ADR-004-autonomy-intent-confinement.md#1-intent-what-may-be-invoked) and [COR-013 point 7](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#7-an-agents-tool-access)). With a `withheld:` list, what the agent holds rests on `helper-withheld-tools`, a [harness requirement](../../../glossary.md#term-harness-requirement--harness-requirement) nobody has measured yet ([ADR-085 point 3](../../../../../architecture/decisions/ADR-085-agent-tool-access.md#3-the-claude-code-behaviour-this-rests-on-is-declared)).
11. Where the adapter's [permission hook](../../../glossary.md#term-permission-hook--permission-hook) is registered, it hands each of the agent's tool calls to the [backbone](../../../glossary.md#term-backbone--backbone)'s [permission code](../../../glossary.md#term-permission-code--permission-code), for the [grant subject](../../../glossary.md#term-grant-subject--grant-subject) `agent:<name>`. That code needs only the operating system's `python3` ([REQ-016](../../../requirements/constraints/020-set-up/REQ-016-permissions-standard-library.md)). It applies the grants to `all` and the agent's own, and a deny wins over an allow ([REQ-013](../../../requirements/functional/020-set-up/REQ-013-deny-wins.md)).

**Variants:**

- **1a.** The adopter first runs `pkit agents`, which writes nothing ([REQ-005](../../../requirements/quality/REQ-005-reading-writes-nothing.md)). It lists each [agent definition](../../../glossary.md#term-agent-definition--agent-definition) as `deployable` or `SKIPPED`, with the [overlay categories](../../../glossary.md#term-overlay-category--overlay-category) the [overlay](../../../glossary.md#term-overlay--overlay) leaves unset and the effective model and effort.
- **1b.** The operator passes `--dry-run`. The [system](../../../glossary.md#term-system--system) names each script it would run with `would run`, runs none of them, and deploys nothing ([REQ-009](../../../requirements/quality/REQ-009-preview-before-change.md)). The use case ends.
- **1c.** The adopter installs the system with `pkit init`. Step 8 of [UC-049](../050-adopt/UC-049-install-system.md) runs the same deploy scripts, and the path goes on at step 4.
- **3a.** The [project](../../../glossary.md#term-project--project) is not the [methodology](../../../glossary.md#term-methodology--methodology)'s [source repository](../../../glossary.md#term-source-repository--source-repository). The running CLI is at another [version](../../../glossary.md#term-version--version) than the project records, or a [version transition](../../../glossary.md#term-version-transition--version-transition) is incomplete. [Sync](../../../glossary.md#term-sync--sync) stops before it writes, names the remedy, and the use case ends ([REQ-010](../../../requirements/functional/REQ-010-stop-under-another-version.md)).
- **5a.** The system cannot read what decides the name, such as the [manifest](../../../glossary.md#term-manifest--manifest)'s list of installed [capabilities](../../../glossary.md#term-capability--capability). The [adapter](../../../glossary.md#term-adapter--adapter) writes and removes nothing for that name, names the cause in an `error` line, and deploys the rest. `pkit validate` reports the name until the record reads ([ADR-087 point 4](../../../../../architecture/decisions/ADR-087-agent-definition-picker.md#4-what-the-deploy-writes-and-removes)).
- **6a.** The overlay leaves unset a category that the agent definition names under `owns`, `needs`, `answers`, `reads.paths` or `reads.records`. The adapter skips that agent definition and deploys the rest ([ADR-052](../../../../../architecture/decisions/ADR-052-optional-read-category-empty-tolerance.md)). It names `pkit agents adopt <name>` where each unset overlay category has a conventional folder, and otherwise it names setting the paths in the overlay or `pkit agents reconcile --write` (`.pkit/lifecycle/ownership.py`). No other agent definition of the name is deployed instead of it, and the use case ends for that agent definition ([COR-013 point 8](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#8-which-definition-of-a-name-is-the-agent)).
  - **The copy deployed earlier** from that agent definition stays only where it gives no tool the current text does not give. The values its statement gives must also be those the overlay gives now. Each must also pass the check of 6c, that it names no path in what sync manages ([COR-075 point 6](../../../../../../.pkit/decisions/core/COR-075-agent-told-overlay.md#6-a-copy-kept-on-a-refusal-states-what-the-overlay-gives-now)). The adapter then says the copy is not of the current text, and otherwise removes it.
  - **Its chosen agents:** that copy goes too where, for some job, the chosen agent written into it is not the one step 7 would write now. Either may be none, as in 7c ([ADR-124 point 6](../../../../../architecture/decisions/ADR-124-agent-point-candidates.md#6-the-kept-copy-and-a-copy-out-of-date)).
- **6b.** The overlay leaves unset a category that the agent definition reads only through `reads.patterns`. The adapter drops that item, and deploys the agent definition without it ([ADR-052](../../../../../architecture/decisions/ADR-052-optional-read-category-empty-tolerance.md)).
- **6c.** A category that carries writes, or one a capability's agent definition owns, names a path in what sync manages. A path that holds such content counts too, and so does one in a capability's folder pulled from another repository. The adapter skips the agent definition, and names the path and its category (`.pkit/lifecycle/ownership.py`). So no agent owns a path that sync writes over ([ADR-088 point 7](../../../../../architecture/decisions/ADR-088-capability-default-write-paths.md#7-the-deploy-checks-every-category-a-capabilitys-agent-names-with-one-test)).
- **6d.** The overlay does not read, such as where its text does not parse or holds a key twice. The adapter says it cannot tell what the overlay gives, and writes, keeps and removes no copy it needed the overlay to resolve. The use case ends ([COR-013 point 5](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#5-adopter-overlay-for-paths-outside-pkit-and-through-an-agent-category-which-agents-an-agent-may-start) and [COR-075 point 9](../../../../../../.pkit/decisions/core/COR-075-agent-told-overlay.md#9-every-part-reads-one-text-for-each-value)).
- **7a.** The model or the effort is a value the [harness](../../../glossary.md#term-harness--harness) does not accept. The adapter carries no value for it, so the agent takes the harness's default, and the system reports a `warning` line naming the value (`agent_policy.py`).
- **7b.** The agent definition names both a `tools:` and a `withheld:` list, or withholds a tool the harness cannot withhold. The adapter skips that agent definition and names the cause. The adapter removes the copy it deployed earlier, since that copy may give tools the agent definition no longer gives ([COR-013 point 7](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#7-an-agents-tool-access) and [ADR-086](../../../../../architecture/decisions/ADR-086-tool-access-reader.md)). The use case ends for that agent definition.
- **7c.** The `tools:` list names the agent chosen for a job, and that choice does not stand, such as where nobody offers the agent any longer. The adapter leaves that agent out, deploys the agent definition with the rest of its list, and reports a `warning` line saying why. The statement the running agent's instructions open with gives the reason, and `pkit agents appoint` chooses another ([COR-079 point 4](../../../../../../.pkit/decisions/core/COR-079-agent-grant-from-point.md#4-the-deploy-resolves-it-from-the-overlay-and-checks-it-before-it-writes) and `.pkit/agents/agent_categories.py`).
- **8a.** A file without the [deploy mark](../../../glossary.md#term-deploy-mark--deploy-mark) stands where the adapter would deploy, such as an agent definition the adopter wrote there. The adapter leaves the file untouched, and reports it `skipped`.
- **8b.** A deployed agent definition carries the deploy mark, and is not the agent's. It was deployed from another source than the one step 5 names, or no source ships its name any more. The adapter removes it, and reports it `removed`. So once a capability is uninstalled, its copies go, and the source that now wins is deployed.
- **11a.** The [permission hook](../../../glossary.md#term-permission-hook--permission-hook) is not registered. Only the `tools:` or `withheld:` list and the harness's own settings apply. Those settings are one set for the whole session, never one for each agent ([ADR-004 point 1](../../../../../architecture/decisions/ADR-004-autonomy-intent-confinement.md#1-intent-what-may-be-invoked)).
- **11b.** The harness names no agent in the call, as for the main session. The [permission code](../../../glossary.md#term-permission-code--permission-code) takes the default agent from the `agent` key of Claude Code's `.claude/settings.json`, the one harness's settings it reads. With none, the [grant subject](../../../glossary.md#term-grant-subject--grant-subject) is `operator` (`decide.py`).
- **11c.** An installed capability contributes a deny [grant](../../../glossary.md#term-grant--grant) for the agent in a grants file of its own. The deny holds for that agent, whatever its other grants allow ([ADR-016](../../../../../architecture/decisions/ADR-016-capability-contributed-intent-grants.md) and [REQ-013](../../../requirements/functional/020-set-up/REQ-013-deny-wins.md)).

**Postconditions:** The [agent definition](../../../glossary.md#term-agent-definition--agent-definition) is deployed where the [harness](../../../glossary.md#term-harness--harness) reads it, with the [project](../../../glossary.md#term-project--project)'s paths in place of the [placeholders](../../../glossary.md#term-placeholder--placeholder) of its front matter. The tools read them there, and the running agent is told them in the statement its instructions open with. Where the [permission hook](../../../glossary.md#term-permission-hook--permission-hook) is registered, each of the agent's tool calls is decided under its own grants and those to `all`.

**Minimal guarantees:**

- An [adapter](../../../glossary.md#term-adapter--adapter) never writes over a file without its [deploy mark](../../../glossary.md#term-deploy-mark--deploy-mark), as an [agent definition](../../../glossary.md#term-agent-definition--agent-definition) the adopter wrote (`.pkit/adapters/README.md` and Claude Code's `deploy-agents.sh`).
- A [placeholder](../../../glossary.md#term-placeholder--placeholder) resolves only from a value the [overlay](../../../glossary.md#term-overlay--overlay) holds. So an agent definition whose required [overlay category](../../../glossary.md#term-overlay-category--overlay-category) is unset is skipped, never deployed with the placeholder in it ([COR-013 point 5](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#5-adopter-overlay-for-paths-outside-pkit-and-through-an-agent-category-which-agents-an-agent-may-start) and [ADR-052](../../../../../architecture/decisions/ADR-052-optional-read-category-empty-tolerance.md)).
- One skipped agent definition never stops the others deploying (ADR-052).
- An agent definition the adapter refuses for its `tools:` or `withheld:` list is never deployed. No copy deployed earlier stays to give tools the agent definition no longer gives ([COR-013 point 7](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#7-an-agents-tool-access)).
- A deny granted to an agent wins over any allow it holds ([COR-028 point 1](../../../../../../.pkit/decisions/core/COR-028-permission-model-realization.md#1-the-model-is-the-source-of-truth) and `decide.py`).
