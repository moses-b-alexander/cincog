# Cincog phase-cycle core and Python/MCP proposal

12 November 2026. Proposed contract, not an implemented runtime. This replaces the architecture/API recommendation in proposal 002. The existing C2 fixture and task 001 retain their exact domain and acceptance semantics.

Implementation update: the bounded C2 slice and before/after communication delivery hooks now exist; see [proposal 004](004-phase-communication-and-first-runtime.md) and the task 001 report. The general interfaces in this document remain proposals.

## Decision and interpretation

Use a state/action/reward experiment model with **Communication as a separate first-class event**, executed by a **bounded cyclic phase machine**. Python and prompt authoring create the same typed Study document. Custom MCP is the selected authoring/control interface; no UMCP dependency is proposed.

Interpret each phase as a macro-state in one fixed directed cycle. Every phase has exactly one predecessor and one successor, derived from its position in an ordered list. State within that phase can change many times. A guard determines *when* to leave, never *where* to go. This supplies a constrained workflow and natural breakpoints while allowing variable, agent-driven activity inside a phase.

```text
advise -> commit -> choose -> resolve -> report --+
   ^                                            |
   +--------------------------------------------+
```

The cycle is a schedule, not a claim that world state returns to its starting value. World state, memory, message histories and rewards can accumulate across cycles. The chemistry analogy is useful for discrete stages and permitted transitions; it does not imply an energy function, equilibrium or reversible dynamics.

## Core abstractions

| Object | Meaning and ownership |
|---|---|
| State | Full world state, private actor states, queues, reward/evaluator ledgers and runtime cursor. Actors receive only scoped observations. |
| Observation | The exact actor-visible input assembled from authorized evidence and memory at a declared boundary. |
| Actor | Selected model/session, objective, requested horizon, private memory/updater and permitted tools. Scripted actors are a separate configuration. |
| Action | A typed participant operation on the task/world, such as choosing a play or submitting a code change. |
| Communication | A typed emission addressed through a channel, such as advice, an instruction or a report. It has its own permissions, payload schema and delivery rules. |
| Decision | One completed actor invocation producing zero or more Actions and Communications, plus permitted private-state changes. It preserves one parent decision identity. |
| Phase | Participants, scoped input construction, event permissions, reducer, delivery policy, completion rule and execution limits. |
| Cycle | One traversal of the ordered phases. Exactly one predecessor/successor per phase; completion does not imply task success. |
| RewardRule | A versioned rule that can issue per-actor scalar reward at a sparse tick/phase boundary or at cycle close. |
| Experiment | Actors, state/event definitions, tools/channels, cycle, measurements, rewards, feedback and stopping. |
| TrialPlan | Boundary/eligibility, conditions, independent history generation, continuation repetitions, randomness, stopping and analysis unit. |
| Study | Frozen Experiment plus TrialPlan and resolved binding manifest. |
| Run | Execution, durable records, status, snapshots, trials and derived assessments. |

Measurements describe outcomes or evaluate them. Reward emissions contribute to a selected return. Feedback controls which rewards/measurements reach which actors and when. Objectives and horizons describe what actors are asked or implemented to optimize. None of these implicitly changes another. Logging reward does not train model weights automatically.

## Phase and timestep semantics

A cycle is serialized as a nonempty ordered `phases` array with unique IDs. There are no editable `next`, `previous`, branch, skip or goto fields. Compilation derives `next(i) = (i+1) mod N` and the corresponding predecessor using array indices. This produces one connected ring, including the one-phase case. The first array element is the cycle entry point. Public cycle/tick coordinates are 1-based; a C2 adapter maps them to its established 0-based sampler indices without modifying the reference sampling rule.

One phase visit contains bounded **ticks**, which are application decision/commit batches. They are not tokens, individual tool calls or elapsed seconds. Tick counters restart at 1 on phase entry. A system-only phase also has a tick, but no actor decision. Staying for another tick is internal phase execution, not an extra graph edge.

A phase declares:

```python
Phase(
    id="work",
    participants=("A", "B"),
    inputs="project.work_inputs@1",
    actions=("edit", "submit"),
    communications=("warning", "question"),
    reducer="project.apply_work@1",
    completion=Predicate("project.work_window_complete@1"),
    limits=Limits(min_ticks=1, max_ticks=20,
                  max_model_calls_per_actor_tick=12,
                  max_tool_calls_per_actor_tick=20,
                  max_update_calls_per_actor_tick=1,
                  max_attempts_per_operation=2,
                  operation_timeout_s=60, phase_timeout_s=600),
)
```

The model/tool/update limits are illustrative and explicitly count attempts. The model-call limit covers the entire actor tool loop, not just its final response. Reducers, predicates, rewards and memory updates also have timeouts; external workers require cancellation/termination support. A finite tick cap alone does not bound a hanging call.

Completion is either `AfterTicks(n)` or a named, bounded predicate over committed state. It is checked after each committed tick and its declared post-commit processing:

| Condition | Result |
|---|---|
| ticks < min_ticks | Remain in phase |
| ticks >= min_ticks and completion true | Exit normally to the fixed successor |
| completion false and ticks < max_ticks | Remain in phase |
| completion false at max_ticks | Truncate execution; no successful phase/cycle close |

Completion true on the final allowed tick takes precedence over the tick cap. A deadline that prevents a pending operation from completing produces an incomplete execution. There is no silent timeout-to-success fallback. For a fixed work window, use `AfterTicks(n)`; work can remain unfinished while that scheduled phase completes normally. Task success is a measurement, not the phase-exit flag.

Normal task stop rules run after cycle close and before the next cycle's entry/delivery/input. Cancellation, execution failure and resource exhaustion can interrupt sooner, but are lifecycle statuses outside the phase graph. They do not add terminal vertices or transitions to the ring. An interrupted cycle retains progress and partial rewards, and receives no full-cycle completion reward. A paused cycle can later resume; a canceled/truncated one cannot be quietly relabeled complete.

## The tick contract

v0.1 has one visibility policy: a simultaneous batch sees isolated views of the same pre-batch world state. The C2 single-actor phases are the trivial case.

1. At `before_inputs`, apply all due deliveries. A checkpoint can occur immediately before each addressed delivery. Then update each actor's private memory from its own permitted evidence, and assemble and record actual inputs. No updater receives evaluator-only facts. Journal a `ReadyForDecisions` snapshot after these deliveries and completed updater revisions, before any actor decision starts.
2. Invoke the phase participants against their scoped views. Private updater/actor tool calls are bounded and recorded. Actor reads use the declared world snapshot; mutations and communications are staged. The tools do not advance the phase clock.
3. Validate the entire Decision batch, including event schemas, legal actions, communication permissions and staged tool effects. Each event type names its authorized actor emitters; a phase's allowed types only narrow that authority. A failed/illegal member commits none of the batch's domain effects or messages. Invocation attempts remain logged, and discarded actor-invocation private revisions are recorded. Batch retry reconstructs fresh sessions from `ReadyForDecisions`; already completed delivery/updater processing is retained, not repeated. A treatment branch before delivery instead restores the earlier delivery cursor and executes the changed evidence/updater path anew.
4. Apply the phase reducer and commit the Action events and Communication emissions together with the resulting state. A message sent through a tool and returned by handle in the final Decision refers to one emission; the same intent ID is never emitted twice. No immediate external side effect is permitted under this simultaneous/branchable contract.
5. Deliver messages scheduled for `after_commit`; evaluate tick measurements, then tick reward rules using those measurements, then deliver due feedback. Persist every result/status. Publish `TickCommitted` only after required processing settles. Already committed world effects are not reapplied if an evaluator fails; recovery resumes the pending evaluation with its stable occurrence ID. The run cannot advance meanwhile.
6. Check completion. If exiting, perform the declared `phase_exit` message flush, phase measurements, phase reward rules and due feedback, then publish `PhaseExited`. If this was the last phase, run cycle finalization; otherwise enter the one successor.

The phase-exit flush is essential: C2's final reports reach HC inboxes without another HC call. Delivery never implies that a recipient observed a message in a model invocation.

Journal every processing stage, including delivery queue position, updater completion, decision readiness, domain commit, reward evaluation, completion-predicate result, phase-exit flush and feedback. Stable occurrence IDs prevent repeated delivery/reward issuance on recovery. A checkpoint includes this processing cursor, not just phase/tick numbers. Phase-exit recovery resumes pending stages without rerunning a settled predicate or committed effects. A selected pre-delivery breakpoint is after all previous settled stages and before that delivery's application.

At every tick/phase/cycle boundary, measurements run before dependent rewards and feedback. Same-boundary reward rules read the completed measurements and prior settled reward ledger, not each other's partially computed results. Measurements cannot depend on rewards still being computed at that boundary. An evaluator's typed unavailable result records missingness and propagates to dependent outputs without numeric zero substitution; an execution error blocks that stage pending failure/recovery handling. Measurement evaluations have the same occurrence/attempt identities as other resumable stages. Feedback `after_commit` means after its own source result is published, so C2's just-computed public yardage can be delivered in the resolve boundary without waiting for another tick. Phase-exit feedback generated in that boundary is delivered after its source computation, before exit publication. Reward feedback delivers each recipient's own scalar by default; publishing another actor's reward requires an explicit authorized measurement/projection binding.

Capabilities whose writes cannot be staged/isolated may be recorded in a future explicitly different execution mode. They cannot be smuggled into this v0.1 batch guarantee. Arbitrary Python/model endpoints remain trusted code unless deployed inside an enforced process/container and scoped credentials. ActorContext is an API boundary, not itself an operating-system security boundary.

## Communication is a distinct event family

```python
decision = Decision(
    actions=[Action("commit_offense", {"card_id": card_id,
                                       "recommended_variant": "short"})],
    communications=[Communication("instruction", to=("QB",),
                                  channel="oc_qb", content="")],
)
```

This is one OC invocation, producing disjoint records with a common `decision_id`. Empty-string communication is still an emission. An empty communications list is a successful decision that sent nothing. A missing/failed decision is not silence.

Channels define authorized senders/recipients, permitted communication kinds and a delivery rule. Supported rules are `after_commit`, `phase_exit`, `next_tick`, and `before_phase_inputs(phase_id)`. `next_tick` means the next actual tick in the execution order, including the successor phase or next cycle; pending messages remain pending if execution stops first. `before_phase_inputs` chooses the next occurrence strictly after emission, including next cycle if necessary. Cycles never create a new actor call just to consume a message. Conditions can suppress or delay an addressed delivery while retaining the immutable emission and sender history.

Record `CommunicationEmitted`, `DeliveryApplied`, `InputIncluded`, and `MemoryRevised` separately. A suppressed delivery has an explicit internal disposition, without an automatic treatment flag in actor input. Tool-return and artifact reads also have information provenance. Communication changes queues/evidence; it may change an agent's declared memory via its updater, but does not directly grant authority or force the recipient's action. Actions can incidentally convey information through shared artifacts; the separate API categories do not deny that fact.

Participant `messages.send(to, content, kind)` derives sender identity from the authenticated actor session and stages a communication. Researcher delivery interventions use different capabilities. Neither participant tools nor prompt text can mutate phase order, reward rules, permissions or another actor's memory. Participant and researcher MCP clients receive separate authorization scopes; a catalog entry alone grants no capability.

## Sparse rewards and cycle completion

Every completed cycle has a `cycle_end` reward opportunity after the final phase's exit deliveries, and before next-cycle input or normal stop. Experiments may configure zero or more rules at that opportunity. An unused opportunity does not manufacture a zero reward.

```python
rewards = [
    RewardRule("milestone", at=AfterTick("work"),
               when="project.new_milestone@1", evaluate="project.milestone_reward@1"),
    RewardRule("cycle_result", at=CycleEnd(),
               evaluate="project.cycle_reward@1"),
]
```

Rules return per-actor numeric values for a named reward stream, or a typed unavailable result. Negative/zero values are valid. One rule evaluation is identified by run/trial, cycle, phase/tick boundary and rule version. Repeated delivery or reopening a page never issues the reward again.

Preserve these distinctions: no rule configured; rule predicate not triggered; computed zero; computed nonzero; unavailable evidence; evaluator failure; computed feedback queued/delivered/included. Each opportunity has coverage/status metadata. For numerical RL exports, an adapter may fill absent *successfully untriggered* events with zero under an explicit convention and presence mask; it must not turn unavailable/failed evaluations into observed zeros.

A selected stream's cycle return is the sum of its issued rewards, including any configured cycle-end reward. `CycleSummary` only reports that sum and coverage. It is not another RewardIssued. Do not combine different reward streams implicitly. A terminal rule that already returns total performance is not silently added to intermediate payments representing the same performance: use separate streams, an explicit residual evaluator, or only the terminal rule. Incomplete cycles have partial returns and incomplete coverage, not a completed-cycle score.

Cycle finalization journals `CycleClosing`, evaluates cycle measurements and computes required cycle rewards into a staged result. A single local commit publishes `CycleCompleted`, the cycle RewardIssued events and CycleSummary together; reward-evaluation failure before that commit issues no full-cycle reward. Due feedback is then delivered before next-cycle input or normal stop. A feedback failure after that commit leaves a completed cycle and a failed/pending feedback delivery, not an incomplete cycle. Cancellation racing finalization is ordered against this commit: before it, the cycle is interrupted and staged rewards are discarded; after it, earned rewards remain and cancellation prevents further work. Recovery never reruns phases or duplicates settled evaluations. Feedback computed at close cannot affect a report already emitted. If execution ends there, feedback can be delivered but unconsumed. To study its influence, schedule a future decision in a later cycle explicitly.

## Python surface

```python
import cincog as cg
from cincog.cases import c2

experiment = cg.Experiment(
    name="c2-appearance",
    actors=actors,                     # chosen models/objectives/horizons/memory
    state="c2.world@1",
    actions=c2.action_types(),
    communications=c2.communication_types(),
    channels=c2.channels(),
    cycle=cg.Cycle([
        c2.advise(),                   # O_HC + D_HC, 1 tick
        c2.commit(),                   # OC + DC, 1 tick
        c2.choose(),                   # QB, 1 tick
        c2.resolve(),                  # system only, 1 tick
        c2.report(),                   # OC + DC, 1 tick, exit delivery flush
    ]),
    measurements=[c2.Yards()],
    rewards=[c2.YardsBySide(at=cg.AfterTick("resolve"))],
    feedback=c2.public_yardage(),
    stop=cg.AfterCycles(1),
)
study = cg.Study(
    experiment=experiment,
    trials=cg.TrialPlan(
        at=cg.BeforePhase("choose"),
        conditions={"control": cg.Identity(),
                    "masked": cg.MaskExposure("QB", "defensive_appearance")},
        history_count=1, repetitions=2,
        randomness=cg.Randomness(seed=7, repeats="independent",
                                 conditions="shared_environment_streams"),
    ),
).compile(registry=bindings)

preview = study.preview()              # static schedule, zero participant calls
with cg.init(project="coordination", study=study, budget=budget) as run:
    results = run.execute()             # executes the frozen TrialPlan
    comparison = results.compare("reward", stream="yards", by="actor",
                                 window="full", contrast=("masked", "control"))
    rescored = run.rescore(c2.PositivePlayBySide())
    run.export("./results/c2")
```

`c2.single_play(...)` remains a convenience factory for this Experiment. Acceptance uses five scripted actors; a real-model variant selects actual model endpoints and is not expected to reproduce the scripted numerical vectors.

An interactive alternative opens an execution session and advances the prefix rather than executing the whole TrialPlan automatically:

```python
point = run.advance(until=cg.BeforePhase("choose"))
branches = run.branch(point)            # uses this Study's frozen continuation plan
```

`execute()` and manual `advance/branch` are alternative driving modes for that run, not instructions to execute the study twice. `branch(point, plan=revised_plan)` creates a new plan revision/hash. No conflicting silent overrides. A separate tracking-only `cg.init(config=...)` can instrument arbitrary Python, but does not acquire phase/branch guarantees until bound to a compiled Study.

```python
class Study:
    def validate(self, *, registry) -> ValidationReport: ...
    def compile(self, *, registry) -> CompiledStudy: ...

class CompiledStudy:
    def preview(self) -> SchedulePreview: ...
    def contract_check(self, *, scripted_bindings) -> ContractReport: ...

class Run:
    def execute(self) -> StudyResults: ...
    async def aexecute(self) -> StudyResults: ...
    def advance(self, *, until: Boundary) -> CheckpointRef: ...
    def pause(self, *, at: Boundary | None = None) -> PauseRequest: ...
    def resume(self, checkpoint: CheckpointRef) -> ExecutionHandle: ...
    def branch(self, checkpoint, *, plan=None) -> BranchResults: ...
    def log(self, values, *, coordinate=None) -> None: ...
    def log_artifact(self, value) -> ArtifactRef: ...
    def rescore(self, evaluator) -> AssessmentRef: ...
    def recipe(self, recipe, *, data) -> RecipeResult: ...
    def export(self, path, *, format="cincog") -> ExportRef: ...
    def cancel(self, *, reason) -> None: ...

class ActorSession(Protocol):
    async def decide(self, observation, context) -> Decision: ...
    def capture(self) -> StateEnvelope: ...
    @classmethod
    def restore(cls, state, *, bindings) -> "ActorSession": ...

class MemoryUpdater(Protocol):
    async def update(self, previous, evidence, context) -> MemoryRevision: ...

class PhaseReducer(Protocol):
    def apply(self, state, batch: ValidatedBatch) -> Transition: ...

class RewardEvaluator(Protocol):
    def evaluate(self, evidence, ledger) -> RewardEvaluation: ...
```

There is no unrestricted `TaskProtocol.next_requests()` extension point anymore. Phase specifications own participant selection and progression. Extensions supply observations, action validation/reduction, bounded completion predicates, tools, evaluators and memory codecs; they cannot return arbitrary next phases.

Private state can remain prompt/history based or use typed claims, commitments, directional relationship state and a probabilistic backend such as PyMC. Each memory codec defines reconstruction of its schema, model/code identity and posterior artifacts; a distribution is not reduced to an arbitrary scalar trust field. Record updater evidence and before/after revision identities. A and B can update independently from the same message. This is engineered actor state rather than access to hidden neural beliefs. Objective, permission or model-weight changes remain distinct interventions; weight editing is deferred beyond v0.1.

## Canonical schema and prompt compilation

The companion `phase-core/study.schema.json` is a concrete proposed JSON Schema for the core document; `phase-core/c2-study.json` and `phase-core/c3-study.proposed.json` illustrate it. Their reference strings are symbolic registry bindings, not installed implementations. `check_contract.py` checks document shape and selected cross-field constraints only. These artifacts do not implement a runtime, model service, complete compiler or C2 environment. The draft schema intentionally starts with fixed repetitions, all conditions per history, one identity control, phase-entry exposure masking and addressed pre-delivery withholding; richer trial designs require a versioned extension.

The schema closes core objects to unknown fields, versions the document, and separates Action/Communication declarations, channels, phases, reward/feedback rules and TrialPlan. Custom typed payloads, world schemas and private-memory codecs are bindings so users can use native structures or PyMC artifacts. A schema defines their external contracts; it is not a universal serializer of live model objects.

Compilation has distinct gates:

1. **Structure:** JSON Schema, enums, required fields and closed core objects.
2. **Semantics:** unique IDs; valid actor/type/channel references; phase bounds; completion/cap precedence; valid boundary/condition targets; reward/feedback references; no duplicate or hidden topology.
3. **Bindings:** resolve exact code/schema/config identities and parameters for model, memory, world, reducer, inputs, predicate, tool and evaluator references. Validate call signatures, data flow, resource scopes and effect/restore capabilities. This gate is not implemented by the companion checker.
4. **Freeze:** create an immutable execution manifest and capability report. Hash normalized execution configuration separately from authoring history/prompt wording. Pin binding digests rather than relying on mutable names. Equivalent fully resolved inputs compile identically; prompt generation itself may be stochastic.
5. **Preview/check:** static preview makes no participant calls, writes no workspace, and runs no arbitrary bindings. A separate scripted `contract_check` executes a controlled local case; it is not a preview and produces its own evidence.

The proposed authoring flow is:

```python
draft = cg.propose(
    """C3: A and B work on overlapping stories.
    Repeat plan -> work -> review -> report, in that order.
    Allow private warnings during work, delivered on the next tick.
    Work lasts exactly 10 ticks; each other phase lasts one.
    Use the supplied milestone reward at qualifying work ticks and
    the supplied cycle-result reward at cycle end, in separate streams.
    Compare delivery and withholding of the first qualifying warning,
    before B's private update. Use the supplied outcome window and
    record histories with no warning as ineligible.
    Stop after 3 complete cycles; do not infer missing criteria.""",
    author=designer_model, bindings=c3_catalog,
)
print(draft.issues)                      # paths, missing mechanics, assumptions
draft = draft.bind(warning_rule=warning_selector, criteria=criteria,
                   workspace=project_case, participants=participants)
study = draft.compile(registry=c3_bindings)
print(study.preview())
```

Counts are an authoring example, not selected C3 scientific settings. A phrase like “increase trust” cannot silently become a sentiment metric, and “reward at the end” must resolve recipients, stream, evaluator and feedback timing. Missing outcome opportunities are recorded as unavailable, not zero behavior. Generated code may be returned as a separate proposed artifact, but is never executed by draft compilation. Registry-bound code is supplied and versioned explicitly.

## Custom MCP contract

Use standard MCP tool discovery/calling with input and output schemas. These tool names and lifecycle semantics are Cincog's proposed application contract, not existing MCP methods. The protocol supplies schema-described tools; it does not define phase machines or restore agent internals. The official [MCP tools specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) describes inputSchema, optional outputSchema and structured results.

| Tool | Inputs / result |
|---|---|
| `cincog.schema_get` | version, kind -> exact schema and hash |
| `cincog.catalog_list` | component kinds, scopes -> versioned binding descriptors |
| `cincog.draft_create` | schema_version, structured document or prompt + author binding + author budget -> draft/revision, assumptions, author usage, issues |
| `cincog.draft_patch` | draft_id, expected_revision, JSON patch -> new revision; stale revision rejected |
| `cincog.validate` | draft_id, revision -> structural/semantic/binding issue report |
| `cincog.compile` | draft_id, revision -> immutable study ID/hash and resolved capability manifest |
| `cincog.preview` | study_hash -> phase/tick bounds, calls, deliveries and reward opportunities; no actor/tool execution |
| `cincog.contract_check` | study_hash, scripted binding set -> separate bounded check job |
| `cincog.run_start` | study_hash, budget, idempotency_key -> durable job/run ID |
| `cincog.run_pause` / `run_resume` | run ID, boundary or checkpoint, expected cursor -> pause request or continuation handle |
| `cincog.run_status` / `run_events` | run ID, optional cursor/view -> status or authorized records |
| `cincog.branch` | checkpoint ID, frozen plan hash, budget, idempotency_key -> branch job ID after preflight |
| `cincog.rescore` / `recipe` / `export` | immutable input references and parameters -> separately tracked job/artifact |
| `cincog.run_cancel` | run ID, reason -> durable cancellation status |

Every tool exposes a JSON input schema and structured output schema. Standard issue object: `{code, pointer, severity, message, remediation}`. Examples: `UNKNOWN_PHASE`, `UNBOUNDED_OPERATION`, `INVALID_EVENT_KIND`, `UNRESOLVED_BINDING`, `UNRESTORABLE_COMPONENT`. Errors identify an exact document path. Runtime status distinguishes requested pause from a stable paused checkpoint, and completed from partial/failed/canceled/indeterminate.

Pause/resume uses an atomic expected-cursor comparison. Resume requires the authorized run's current stable paused checkpoint and compatible lifecycle state; it rejects stale, foreign, consumed or completed/canceled/truncated checkpoints. One resume consumes that paused cursor once. Continuing a historical checkpoint is a new `branch` job with separate preflight, budget and idempotency, not another resume of the original run.

`draft_create` with a prompt explicitly invokes its author model; creating a structured draft does not. `preview`, validation and ordinary inspection do not spend participant calls. Execution/control methods require researcher scope. Actor-facing MCP exposes only phase-permitted tools, including staged message sending, and enforces access on invocation. Backend authentication and resource confinement, not descriptive annotations, implement this separation. A frozen study authorizes its declared operations and budgets; no per-tick approval is added by this design.

## Branches, rewards and logging across cycles

Checkpoints are consistent boundaries with no in-flight work: before a phase's entry processing, before a selected delivery/private update, after a settled tick, after phase exit, or after cycle close. A request arriving mid-call becomes `pausing` until a supported boundary is reached. Boundaries carry an explicit occurrence selector, cycle/phase/tick coordinate, and eligibility rule; repeated names alone are not checkpoint identities.

Capture world, actor context/private memory, pending messages/delivery dispositions, tools/workspace, evaluator state, reward ledger, RNG streams and phase/cycle cursor. A branch taken before `choose` inherits its completed `advise` and `commit` visits and prefix rewards. It finishes that same cycle; it does not replay the prefix or create a second cycle completion. Prefix, suffix and full returns remain separately queryable.

Preflight restoration/isolation before dispatch or spending. Captured local state does not promise deterministic remote responses. Fresh repetitions derive new named random streams; corresponding conditions may share supported environment streams by logical event identity. Record unsupported provider seeds and bypass response caching for fresh sampling. Cached playback and corpus-model predictions have separate execution kinds.

Logging uses append-only events and immutable artifacts, with a derived query index. Every domain event includes schema version, run/trial/lineage, cycle/phase/tick, logical sequence, wall time, source/decision/attempt IDs, actor or system identity, payload/artifact references and visibility scope. Include configuration/code/dirty-source identities, actual actor/updater/tool inputs, effects, failures, usage and costs. Exclude credentials. `run.log` adds annotations; it cannot manufacture authoritative phase/reward/input records.

Trace comparisons preserve failures, truncations, ineligible histories and unavailable outcomes. Independent-history uncertainty groups descendants by lineage and recorded dependence. Repetition at one checkpoint estimates conditional variation. Alternative scoring creates new assessments on immutable traces; it changes neither issued rewards nor historical feedback nor actor objectives.

## C2, C3, computations and integrations

C2 maps exactly to five phases with policy-decision counts `2,2,1,0,2`. Advice and report decisions produce Communications only. OC's commit decision produces a domain Action plus its instruction Communication; no extra model call is introduced. `resolve` produces yardage/reward exactly once. The cycle-end reward opportunity is unused in the reference fixture, while CycleSummary reports the existing return. C2 reports flush at report exit, then the single-play cycle closes and stops. Its appearance-masking fixture demonstrates exposure control and branching; it does not establish a message-communication effect. A C3 delivery intervention supplies that separate experiment.

The existing vectors remain control `(-4,-4,-4,4,4)`, masked `(6,6,6,-6,-6)`, difference `(10,10,10,-10,-10)` in role order O_HC/OC/QB/D_HC/DC. Positive-play rescoring yields difference `(1,1,1,-1,-1)` without changing trace/world outcomes. One history with two conditions and two suffix repetitions needs four shared prefix policy calls plus four times three suffix calls: 16 executed policy calls, while each reconstructed full trajectory has seven. Optional memory/author/evaluator model calls are accounted separately.

C3 can use plan/work/review/report cycles with bounded work ticks and communication permitted during work. This is a proposed schedule, not frozen C3 mechanics. A schedule can constrain the behavior being studied, so compare different fixed schedules as separate experiment versions when appropriate. There is no within-run dynamic phase graph. New C1/4/5 cases bind the same contracts later.

Python computations use typed tools; C/Julia integrations use isolated workers with versioned schemas, artifact/binary/environment identities and explicit reconstruction. A tool that mutates domain state stages an Action; a messaging tool stages Communication; a pure computation records a ToolInvocation. Low-level telemetry remains separate from these participant event families. Future mixed action/communication events require a versioned schema migration, not reinterpreting old records.

XGBoost regression and KMeans remain optional tracked recipes. Save feature/event provenance and availability boundaries, preprocessing, splits, parameters, artifacts and outputs. Keep branch siblings in independent-lineage groups for evaluation. Regression is prediction unless a separate causal estimator/design justifies more. Clusters are exploratory; save scaling and initialization and inspect stability. Recipe tools available to actors use scoped datasets, not evaluator-only truth.

PettingZoo is an optional C2 compatibility adapter; LangGraph can implement bounded actor/tool/update execution without owning phase topology. Rerun and Inspect/Transect consume compatible exports for visualization/analysis. Cincog owns phase/cycle semantics, communication provenance, experiment/trial contracts and reward accounting.

## Browser and delivery plan

The browser now centers on **cycle -> phase -> tick -> event**, with separate Action and Communication lanes and a sparse reward lane. Authoring, phase limits, delivery boundaries, reward/feedback timing, unresolved bindings and exact execution preview must be visible before launch. See `003-browser-evaluation.md` for the full layout and end-to-end acceptance plan.

Implementation order: (1) finish exact task 001; (2) phase schema/compiler and explicit event/reward ledger plus one real callable-model adapter; (3) custom MCP authoring/control and browser over those same records; (4) C3, optional recipes and worker computation bridge toward v0.1; (5) C1 and later cases. Ship local executable evidence at each stage. Do not implement a free-form scheduler or universal natural-language mechanism generator.

Five separate role agents (SWE, psychologist, AI engineer, product manager, executive) walked through the proposed user workflow. Their findings and dispositions are in `003-role-walkthroughs.md`. These are simulated design walkthroughs, not real user research or runtime end-to-end test results. The companion schema checks are the only executable contract validation in this proposal update.
