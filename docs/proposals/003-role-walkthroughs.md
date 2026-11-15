# Five simulated user walkthroughs

12 November 2026. Five distinct subagents adopted the requested SWE, psychologist, AI engineer, product manager and executive roles. Each received the proposed workflow and relevant repository context, walked authoring through export, and returned concrete attempted calls, expected evidence and failures. This is a design exercise, not interviews with human users, evidence of realism or executed runtime/browser testing.

## SWE

Journey: construct `c2.single_play`, bind components, compile, preview, advance to before QB input, branch from the frozen TrialPlan, compare per-role full returns, export.

Main findings and adopted changes:

- Final report delivery cannot wait for another tick: add the explicit phase-exit flush, with no extra actor call.
- Messages sent through tools must stage with the entire decision barrier. An invalid paired action cannot leak an instruction. Handle references identify one emission, preventing duplicate sends.
- Branch inherits the frozen plan by default; overrides create a new plan revision. Midcycle restore preserves completed phase visits and prefix ledger.
- Binding names are insufficient for reproducibility: freeze code/config/schema identities and capabilities; separate execution hash from prompt provenance.
- Define min/max/completion precedence and allow system-only resolve ticks.
- Comparisons select reward stream, actor, aggregation window and contrast. Cycle summaries do not issue rewards.

A follow-up read and checker run confirmed the C2 declaration and found missing measurement-evaluation ordering, nonfinite numeric bounds and incorrect scalar error pointers. These were corrected; the checker also now catches event types with no authorized emitter in their phase.

Expected diagnostic: four prefix decisions plus four three-decision suffixes equals 16 actual decisions for one history, two conditions and two repetitions; each full reconstructed trajectory has seven. This is schedule arithmetic, not executed actor evidence.

## Psychologist

Journey: prompt a C3 study of whether an accurate warning changes B's later reliance on A; bind warning qualification, later-task opportunity and measures; inspect delivery/private update timing; execute delivery versus withholding; compare; rescore; export.

Main findings and adopted changes:

- “Trust” needs an operational outcome and time window. Immediate useful-information response, later reliance, self-report and engineered memory are different measures.
- A next-tick warning emitted at tick 3 is unavailable to the other actor's tick-3 decision. Explicit delivery rules carry across phase boundaries when needed.
- Silence, failed calls, pending messages and withheld deliveries remain different records. No treatment flag is automatically exposed.
- Missing reward/measurement opportunities, computed zero, unavailable evidence and evaluator failure remain distinguishable.
- Feedback computed after a report cannot influence that report. Final feedback may be delivered but unconsumed.
- A fixed cadence may shape the behavior being studied. Compare alternative fixed schedules as separate study versions when relevant; do not claim the scheduler establishes fidelity.

No human-agent equivalence was assumed. The research subject remains the selected model agents. The later reliance task and C3 criteria remain unresolved user-supplied mechanics.

## AI engineer

Journey: discover schema/catalog through custom MCP, create/patch a draft with revision checks, validate, compile, preview, start with budget/idempotency, pause, branch before warning delivery, inspect reward/events, rescore/export.

Main findings and adopted changes:

- Add explicit pause/resume tools and stable lifecycle/cursor rules.
- Catalog visibility is not permission. Participant/control credentials and invocation enforcement must be separate; Python ActorContext alone is not process isolation.
- Shared pre-batch observations are insufficient if tool reads can see immediate sibling writes. Require snapshot reads and staged/isolated writes for the v0.1 batch model.
- Bound tool loops, private updates, retries, evaluators and hanging operations, not only ticks.
- Replace unrestricted next-request scheduling with the fixed phase schema.
- Recover every delivery/predicate/reward/phase stage through a durable cursor and stable occurrence identities.

A follow-up review of the written proposal found four residual issues, all addressed: atomic cycle completion and terminal reward issuance; an explicit ReadyForDecisions snapshot after settled private updating; recovery across phase-exit stages; atomic authorized resume that cannot replay a consumed checkpoint.

## Product manager

Journey: open C2 fixture or configure models, prompt a change, inspect canonical spec/diff and validation, preview work/budget, choose breakpoint, inspect reward lanes, export stakeholder comparison, then clone toward C3.

Main findings and adopted changes:

- Start with prefilled case entry points and progressive disclosure, not an empty registry/schema editor.
- Never launch with unresolved mechanics; distinguish supplied instructions, assumptions and blockers.
- Dynamic phases preview bounded ranges, not fictitious exact future traces. Seven actor decisions may involve more model calls through tools, updates or retries.
- A breakpoint needs its exact processing position, not merely a phase name; show the inherited prefix and restoration blockers.
- Separate phase finished, cycle complete and task succeeded. Use distinct reward visual states.
- Supply a saved comparison report with denominators and evidence links, not only a raw timeline.
- A warning selects an intervention boundary inside the existing ring; it must not silently create or skip a phase.

Release gate: equivalent Python/MCP execution manifests; real SDK-to-browser records; input/reward/status provenance; server-enforced actor views; durable jobs; export/reopen without model execution. This report does not claim those gates have passed.

## Executive / research sponsor

Journey: ask whether communication changes coordination, inspect a concrete resolved design and resource ceiling, run a small fixture/model rehearsal, inspect/interrupt execution, assess a defensible comparison and export evidence.

Main findings and adopted changes:

- C2 appearance masking validates exposure/branch mechanics; it is not by itself a communication-effect finding. A specified C3 message-delivery intervention supplies that separate experiment.
- Preview must include prefix work, suffix repetitions, restore support and enforceable budgets. Unknown cost must not be presented as precise.
- Show scripted acceptance and actual-model observations separately; a diagnostic rehearsal is not a population-effect estimate.
- Keep failed, truncated, indeterminate and ineligible trials in denominators; identify conditional comparisons.
- Prioritize one real actor path and one isolated C3 case. Optional ML/native integrations must not become prerequisites for the first research question.

Go/no-go remains based on executable exported evidence: exact C2 acceptance, auditable actual exposure differences, restoration/isolation, budget/failure accounting and an executed C3 delivery intervention. Mockups, schema validation and these role simulations are insufficient substitutes.

## Validation actually performed in this update

The companion schema and C2 document were checked using Python 3.12.7 and jsonschema 4.23.0 with:

```text
python docs/proposals/phase-core/check_contract.py --self-check
```

The C2 document passed structural and selected semantic checks; its derived ring has one predecessor/successor per phase and seven scheduled actor decisions per cycle. Seventeen invalid document mutations were rejected, including a branching edge, duplicate phase, invalid/nonfinite bounds, missing timeout, unknown references, event-kind collision, impossible emitter permission, missing control and mismatched intervention boundary. A separate terminal-reward document variant was structurally valid, explicitly labeled as different from C2 reference reward semantics. The illustrative C3 document was checked separately; it has four phases, next-tick warning delivery, sparse work rewards and cycle-end reward in a distinct stream. These checks do not establish any binding's behavior.

No participant calls, C2 runtime, complete registry resolution, custom MCP server or connected browser were executed by those checks. Proposal artifacts remain uncommitted over the repository's existing working changes; no existing task acceptance result was changed.

`phase-core/validation-report.json` records exact checked artifact hashes and results, including rejection of nonstandard JSON constants/duplicate properties and a correct scalar-field error pointer. The base commit is recorded as context, not misidentified as the tested uncommitted implementation.
