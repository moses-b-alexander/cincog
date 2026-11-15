# Coordination framework — implementation direction

Current architecture proposal, 12 November 2026: [phase-cycle core](proposals/003-phase-core.md), [browser evaluation](proposals/003-browser-evaluation.md), and [five role walkthroughs](proposals/003-role-walkthroughs.md). The user now requests a fixed phase ring, separate first-class Communication events, code/prompt schema authoring through custom MCP, and sparse tick/cycle rewards. That proposal supersedes the framework-wide PettingZoo boundary below; task 001's exact C2 behavior and acceptance checks remain unchanged. The remainder of this file records the earlier implementation brief.

Implementation update, 12 November 2026: tasks 001 and 002 are complete. `docs/runtime.md` documents the executable generic subset; C2 is now a domain binding in `c2.py`. The historical "Next story" below is superseded by the current HANDOFF.

Updated 7 November 2026 following the user's scope decision.

Build a headless Python framework for specifying, executing, recording, and comparing coordination experiments. Defining different success criteria is a first-class use case. Do not require a universal team objective or finalize every reference scenario before implementing the core.

## Current case roles

- **C2 is the precise reference environment.** Its phase order, legal actions, observations, physical outcomes, checkpoints, and acceptance results provide the implementation contract. A synthetic complete possession profile is proposed separately from the already established deterministic one-play fixture.
- **C3 is the clear but deliberately open extension example.** One persistent project, overlapping accountable stories, private/public communication, and configurable evaluators illustrate what user-owned task mechanics and success criteria must supply. Its incentives, backend, and exact workload are not blockers for C2.
- **C1 is deferred until after implementation.** The shared-channel/deception idea remains exploratory. Historical airlock, warehouse, and rotating-veto specifications are not current implementation commitments.

## Separate four things

1. **Physical outcomes:** environment facts such as yards, accepted changes, regressions, elapsed effort, or task completion.
2. **Measured success:** versioned functions of those facts, histories, or declared evaluator judgments. Several definitions can coexist.
3. **Delivered feedback:** which rewards, scores, or evaluations enter each agent's observation and when. A private measurement does not automatically become agent-visible information.
4. **Policy objective and horizon:** what a policy is instructed or implemented to optimize. A per-step reward does not itself create myopic optimization.

A user can compose supported measurements and criteria when constructing a run, or supply an explicit custom evaluator implementation. Changing a metric does not silently change task legality or outcomes. Arbitrary text is not an executable metric merely because it names a goal. The eventual API should make unsupported definitions and missing mechanics explicit.

Preserve the resolved configuration, evaluator version/code identity, parameters, inputs, outputs, and policy settings. Rescoring a saved trajectory under a new criterion is distinct from rerunning agents who optimize that criterion. A requested mid-run criterion change is an explicit versioned event with a declared effective boundary; it must not silently rewrite prior scores or observations. Initial implementation only needs criteria resolved before execution plus separately recorded rescoring; live changes are an extension.

## Implementation boundary

PettingZoo remains the environment boundary. The application owns policy calls, actual delivered inputs, and environment-specific checkpoints. Keep the core provider-neutral and portable. Begin with scripted policies and local records; add an LLM adapter after the controlled comparison works.

Do not design a general scheduler, universal environment serializer, or natural-language mechanism compiler before the first fixture. Callback names and JSON layout in reference documents are descriptive proposals, not an already established public API.

## Next story

Implement `docs/tasks/001-c2-branching.md`. This is the deterministic single-play C2 fixture, not the complete possession environment. Follow with the possession rules in `docs/cases/c2.md` using the proposed complete playbook/kernel or an explicitly revised version. C3 then checks the extension boundaries without requiring its scientific details to be frozen now.

The three-sprint C3 pilot is summarized in `docs/research/c3-pilot-summary.md`. Its full archive remains in the originating workspace. It demonstrated one cooperative trajectory, not competitive incentives or a complete framework.
