---
rule-set: SWE
loaded: true
budget: 334
version: 3.1.0
rules:
  RS-SWE-001:
    status: accepted
    origin: {date: 2026-12-06, by: "Aleš Kalfas", why: "A builder that runs the whole suite on its change waits on what the project's own runs report anyway, as does each builder beside it. So a builder runs the tests of what it changes and the project's fast checks. It leaves the full suite to a gate before each landing. Or it leaves it to a run on the default branch after each landing, where each change runs the tests it reaches before it lands. While that run has failed, or on doubt, each change runs the full suite first. Decided on project-kit#2269 and project-kit#3845, with project-kit#1182 as the evidence."}
    pkit:
      friction:
        anchors: {record: ["software-engineering:DEC-005#9"]}
  RS-SWE-002:
    status: accepted
    origin: {decision: "software-engineering:DEC-006"}
    pkit:
      friction:
        anchors: {record: ["software-engineering:DEC-006#5", "software-engineering:DEC-006#6"]}
---

## Operational rules of the software-engineering capability

*These are the software-engineering capability's operational rules, kept as its loaded rule set `SWE` (COR-070). They bind on the work of every session in a project where software-engineering is installed. They add to core's rules and never loosen them, and where one cannot be kept with a rule of core's, core's binds. A project's rules add to these and never loosen them. Where one of these rules cannot be kept with a rule of another capability's, stop the step and report the clash, rather than choose between them. Where a project's rule cannot be kept with one of these, this one binds. The loaded file is generated from `.pkit/capabilities/software-engineering/rule-sets/swe.md`, where the set is authored, by `pkit rule-sets generate`. A project that receives them by sync or install edits neither.*

### RS-SWE-001 — While building, run the tests of what you changed

**While you build a change, run the tests of what it changes and the checks the project names as its fast checks.** Where the project runs its full suite in a gate on each change before it lands, you need not run it yourself. The same holds where it runs the full suite on the default branch after each landing, and a narrower run before each landing. That narrower run holds the tests the change reaches, or the full suite on doubt or while the latest run after a landing has failed. Where it runs it nowhere, run it once before you hand the change over, or say that you could not ([project-kit#2269](https://github.com/aleskalfas/project-kit/issues/2269)). Where a language's capability fills the floor of checks, also run its check, and add in your change any tool or setting it finds missing ([software-engineering:DEC-005-floor-of-checks] point 9).

### RS-SWE-002 — Test a change of behaviour, or say why not

**When you change the behaviour of the project's code, ship a test of its real path that fails without your change, or say in the change why it has none, as [software-engineering:DEC-006-development-process] decides.**
