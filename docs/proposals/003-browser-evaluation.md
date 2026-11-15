# Phase-cycle browser evaluation suite

12 November 2026. Replaces the layout recommendation in proposal 002. This is an implementation specification; no connected browser product is implemented or end-to-end tested here.

## Entry and authoring

Offer **Open C2 fixture**, **Configure C2 models**, and **Describe an experiment**. The fixture has a persistent Scripted fixture label. Python import and custom-MCP authoring reach the same editable specification. Show participants, phase order, outcomes and communication first; place binding versions, schemas and resource scopes in inspectable details.

Prompt authoring shows source instructions, proposed assumptions and unresolved choices separately. Corrections produce a versioned diff in the canonical Study. Validation issues link to their field/phase. Missing mechanics, reward definitions, completion rules, input permissions or trial semantics block compilation. Schema validity, resolved bindings, executable contract checks and scientific validity are different statuses.

Preview shows the fixed ring, participants, tick windows/caps, delivery points, sparse/cycle reward opportunities, selected breakpoint, stop behavior and resource limits. Dynamic phases show ranges/predicates rather than fabricated exact timelines. Display **Schedule preview — no participant models executed**. Author-model usage is a separate cost category.

The launch artifact is a frozen version: execution hash, bindings/capabilities, condition diff, histories/repetitions, scope and budget. The user-authorized launch applies to that version; edits create a new version. No per-tick approval flow is introduced. Duplicate launch requests return one durable job.

## Main layout

```text
Study / run      Scripted fixture | Model execution      status / budget
Cycle 1     Phase: choose     Tick: before input     stable checkpoint

Specification | Execution | Compare | Analysis | Export

Phase rail:  advise -> commit -> choose -> resolve -> report -> [next cycle]
                                  ^

Selected phase / ticks / actor lanes                  Inspector
Actions:       decision -> validated -> applied       Actor / researcher view
Communication: emitted -> delivered -> included       Actual input + provenance
Memory:        updater input -> revision              Directional private state
Rewards:       absent / zero / issued / unavailable    Trigger, stream, feedback

Cycle summary: issued returns + coverage              Task outcome: separate
Trial table: lineage, condition, eligibility, status, evidence links
```

The inspector filters server-side by authorized view. A researcher may have permission to switch views; an actor client must never receive concealed truth in an API response. Event selection links emission, delivery, actual model/updater inclusion, subsequent behavior and physical outcome without claiming cognition or causality merely from proximity.

Phase completion, cycle completion, task success and run completion have separate labels. A fixed work window can close normally with unresolved work. A failed cap interrupts the cycle. A cycle can complete while later feedback delivery fails. A final report may be delivered with no later actor input inclusion. These differences must survive summary views and exports.

## Execution and branching workflow

1. Launch the frozen Study through the shared executor. Show logical sequence and wall time separately. Count actor decisions, model/tool/update attempts, authoring and evaluations separately.
2. Pause at a phase or supported event boundary. Show requested/pausing until in-flight work settles; show paused only with a stable checkpoint. Resume is an atomic operation on that run's current paused cursor. Historical continuation uses Branch.
3. Inspect captured world, actor/memory, queue, workspace, reward/evaluator state, processing cursor and capabilities. Disable unsupported branching with a component-specific reason before asking for continuation resources.
4. Preview the intervention's exact target: for C2, QB exposure becomes null before its private update/input; the physical appearance, commitments and objectives remain as captured. For C3, one addressed delivery is withheld, preserving the sender's source emission/history.
5. Show inherited cycle/phase progress and prefix returns. Branching midcycle does not create a fresh cycle or duplicate prefix rewards. Repetition and environmental-coupling policy are visible.
6. Submit the branch job with a frozen plan hash, budget and idempotency key. Include failed, truncated, indeterminate and ineligible trials in the result table and denominators.

A sample with 30 histories, two conditions and 10 continuations per condition creates 600 suffixes plus prefix generation. Seven C2 actor decisions per reconstructed trajectory are not a complete model-call/cost estimate: memory updates, tool loops, authoring, retries and model-based assessments have separate limits. Unknown costs remain unknown; call/token/time ceilings remain enforceable where adapters support them.

## Rewards and comparisons

Use distinct marks for no configured rule, untriggered opportunity, computed zero, issued reward, unavailable evidence, pending evaluation and failure. Selecting a reward reveals source boundary, evaluator version, recipient, reward stream, stable occurrence ID and feedback delivery/inclusion. The cycle-end reward opportunity is visible even when unused. CycleSummary is a summary, never an extra payment.

Before atomic cycle close, computed terminal rewards are staged, not earned. Atomic close publishes cycle completion and issued terminal rewards together. Afterward, feedback delivery status remains separate. Canceled incomplete cycles show partial rewards and coverage, not a completed-cycle score.

Comparisons select the quantity (physical measurement, issued return or separate assessment), recipient/stream, aggregation window and contrast. Show independent histories separately from suffix repetitions and clearly label analyses conditional on an eligible breakpoint. Missing later opportunities are unavailable observations, not automatically zero behavior. A one-history fixture has exact differences without population uncertainty claims.

Saved stakeholder reports include the question, resolved design/conditions, execution kind, result, sample/eligibility/failure counts, analysis unit, uncertainty scope and evidence links. C2 appearance masking demonstrates exposure/branch machinery; communication-effect claims require a message intervention such as the specified C3 case. Fixed phase cadence is itself an experimental constraint.

Rescoring appends a new assessment tied to original trace hashes, evaluator identity and separate usage. It never changes historical rewards or feedback. Recipe panels preserve feature availability, lineage groups, train/validation/test rows, preprocessing and fitted artifacts. XGBoost predictions and KMeans clusters are labeled as predictive/exploratory unless a separate analysis justifies a causal interpretation.

## Service contract and export

Python, MCP and the browser submit the same validated jobs and query the same records. The server owns phase execution, queues, participant capabilities and credentials. There is no browser-specific scheduler.

Read routes cover manifests, schemas/catalogs, authorized events with cursors, checkpoints, trial tables, assessments and job status. Mutations cover draft revisions/validation/compilation, execution/branch/analysis jobs, pause/resume and cancellation. Every mutation includes version or expected-cursor preconditions and, for dispatch, an idempotency key and budget. Resume verifies run ownership/lifecycle and consumes a paused cursor once. A reconnect resumes observation, not job submission.

Canonical export includes the execution/authoring manifests, phase schema, event journal, artifacts, processing checkpoints, lineage, actual inputs, reward/feedback ledger, assessments, failures and redaction manifest where relevant. Reopen verifies integrity and displays saved evidence without participant calls. Optional Rerun/Inspect/Transect exports report format limitations.

## Required end-to-end acceptance evidence

These checks must run against the implemented SDK/service/browser; the proposal's document checker and previous mockup do not satisfy them.

| Journey or failure case | Required observation |
|---|---|
| Equivalent Python and MCP drafts | Same normalized execution manifest for the same resolved inputs; distinct authoring provenance retained |
| Invalid topology or missing binding | Exact field/phase error; no silent correction, launch or participant invocation |
| Static preview | Declared phase/tick/call bounds and opportunities; no participant calls, arbitrary bindings or project writes |
| C2 run | Advise/commit/choose/resolve/report actor decisions 2/2/1/0/2; official task 001 checks remain passing |
| Mixed OC decision | One invocation emits distinct Action and Communication; invalid opposing commitment prevents both from escaping the barrier |
| Reversed response order | Same legal world exposure and logical ordering under replayable scripted participants |
| Same-tick warning | Newly emitted next-tick warning absent from the recipient's current decision, present at the declared later boundary |
| Final reports | Delivered at report exit, once, without extra HC calls; final feedback similarly distinguished from inclusion |
| Tick cap edge | Completion true at cap closes normally; false at cap truncates; fixed window close does not imply task success |
| Sparse rewards | Absent, zero, unavailable and failed evaluations remain distinct; selected stream totals count issued events once |
| Atomic cycle close | Failure/cancellation before close issues no terminal reward; close commits completion/reward together; later feedback failure does not undo cycle completion |
| Recovery | Crash after world commit, predicate, delivery or reward stage resumes processing cursor without duplicate effects/issuance |
| Private updater retry | Batch retry retains settled updater revision; a pre-delivery treatment branch reruns the appropriate evidence/update path |
| Pause/resume | Pausing differs from paused; stale/foreign/consumed checkpoints rejected; a resume cannot create two continuations |
| Midcycle branch | Inherits completed phases, queue and prefix ledger; completes that cycle exactly once |
| C2 comparisons | Exact control (-4,-4,-4,4,4), masked (6,6,6,-6,-6), difference (10,10,10,-10,-10); identity and cue-ignore controls zero |
| Alternative assessment | Positive-play difference (1,1,1,-1,-1); immutable trace hashes and world yards |
| C3 delivery intervention | One explicitly selected warning/recipient/occurrence; sender history preserved; no-warning histories visible; branch workspaces demonstrably isolated |
| Authorization | Participant cannot call author/control tools, impersonate sender, access other private state or mutate phase/reward policy |
| Cancellation/budget | No new dispatch after interruption; retries/unknown remote outcomes and actual usage included; incomplete comparisons remain partial |
| Recipe/export/reopen | Lineage and feature provenance survive; archived viewing never executes models; actor-view exports stay scoped |
| Usability | Desktop/narrow widths and keyboard flow; no clipped essential phase/reward details or runtime errors |

## v0.1 scope

Prioritize the exact C2 runtime, one actual model adapter, fixed phase execution, shared Python/custom-MCP schema, durable records, browser inspection/branch comparison, and one bounded C3 delivery case with declared mechanics. C3 incentives and workloads remain user-owned and may evolve. Optional ML/native adapters should not block the first communication experiment. C1 remains after v0.1.
