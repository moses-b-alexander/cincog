# Coordination framework — implementation direction

C4 Missing Letters closed with the December 1 three-study panel and a separate Kev worked example. C2 football coordination and C3 software maintenance are in development. The handoff links each study’s current evidence and implementation status. [Study status](../HANDOFF.md)

## Design for the 0.1 release · November 23

The study author owns the workflow, observations, objectives, legal actions and information interventions. Candidate B's Python objects expose a decision to a participant and admit the resulting action before effects can occur. C2's football actions and C4's word selection use that same boundary. The local Ollama native System One backend adds a second observable quantity to a finite decision: the model's probability for every offered action. A chat participant can still supply an action through the ordinary response path. [Author guide](../prototypes/framework_lab/framework_lab/objects/AUTHOR.md#use-a-native-ollama-decision-participant)

For native inference the adapter builds an ordered catalog from the legal action forms. It sends the authorized role, observation, objective, instructions and options to `/v1/systemone`. In Missing Letters the receiver sees the clue, ordered word menu and the rule information assigned to that condition. The host keeps the answer key and trial identifier. The adapter checks the returned model, exact option set, numerical bounds, unit total within tolerance and reported maximum. The configured policy takes the maximum or samples with a recorded seed. The selected option maps back to an action and typed arguments, which the session checks for legality. Open-ended actions require a participant that supports them.

Keep the public request, original native reply, validated vector, selection rule and resulting action separately inspectable. The probability vector supports analyses such as expected one-step payoff or probability mass on a set of legal words. A sampled action can drive the next game state. A new observation, objective visible to the participant, menu or participant binding can require a new vector. Model or menu changes need a qualification probe against the actual largest request. The C4-tuned D3 4B configuration accepted 64 word labels and rejected a longer C2 request with 25 structured options. [November checkpoint qualification](https://github.com/moses-b-alexander/cincog/blob/3b668d826b28b70ab67d4bcc6d3c9378ed91209d/docs/research/c4-native-choice.md) · [Research plan](future.md#system-one-experiments-after-the-baseline)

For conventional models, the local llama.cpp scorer measures next-token probabilities conditional on the offered codes and also records their total probability under the full vocabulary. The study can select decimal or ASCII64 codes. On the ASCII64 route, prompt formatting can determine whether all actions have a single-token code at a shared answer position. The versioned Baidu editor runs between template rendering and tokenization. The receipt identifies the policy, retains the original rendering, and records the edit outcome and hashes of both prompts when a rule matches the model. Report the edit policy alongside the checkpoint, template and codebook when comparing results. [Model-specific prompt edits](../prototypes/framework_lab/framework_lab/objects/AUTHOR.md#model-specific-prompt-edits)

## Earlier implementation briefs

The November 12 design proposed a fixed phase ring, first-class communication events, code/prompt schema authoring through MCP and sparse tick/cycle rewards. The sections below retain the context for that proposal and the original C2 fixture. [Phase-cycle core](proposals/003-phase-core.md) · [Browser evaluation](proposals/003-browser-evaluation.md) · [Role walkthroughs](proposals/003-role-walkthroughs.md)

Implementation update, 12 November 2026: tasks 001 and 002 are complete. `docs/runtime.md` documents the executable generic subset; C2 is now a domain binding in `c2.py`. The implementation sequence below records the original fixture assignment.

Updated 7 November 2026 following the user's scope decision.

Build a headless Python framework for specifying, executing, recording, and comparing coordination experiments. Defining different success criteria is a first-class use case. Do not require a universal team objective or finalize every reference scenario before implementing the core.

## Case roles in the November 7 design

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

## Original fixture assignment

Implement `docs/tasks/001-c2-branching.md`. This is the deterministic single-play C2 fixture, not the complete possession environment. Follow with the possession rules in `docs/cases/c2.md` using the proposed complete playbook/kernel or an explicitly revised version. C3 then checks the extension boundaries without requiring its scientific details to be frozen now.

The three-sprint C3 pilot is summarized in `docs/research/c3-pilot-summary.md`. Its full archive remains in the originating workspace. It demonstrated one cooperative trajectory, not competitive incentives or a complete framework.
