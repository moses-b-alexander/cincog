# Proposed agent-first Python API

Superseded on 12 November 2026 by [the phase-cycle proposal](003-phase-core.md), following the user's fixed predecessor/successor, separate Communication events and sparse-reward requirements. Retained as design history; use proposal 003 for the current API target.

Status: reviewed proposal, 11 November 2026. The interfaces below do not exist yet. They are a concrete implementation target, not documentation of a shipped SDK.

This proposal reflects the latest discussion: Python-callable experiments, model participants, prompt-based authoring, explicit messaging, durable records, a browser evaluation suite, and optional computation/ML integrations. C2's specification and acceptance fixture are complete; its runtime is not implemented. C3 remains open. C1 follows v0.1. C4/C5 should require new case definitions, not a new framework core.

The existing task 001 remains the exact, bounded scripted C2 acceptance story. This proposal adds subsequent agent/runtime and browser work; it does not silently broaden that task or weaken its checks. The proposed framework-wide change from `docs/design.md` is that PettingZoo becomes an optional task adapter rather than the organizing public API. C2 retains its required PettingZoo compatibility check.

## Recommendation and alternatives

Offer three authoring styles over one execution contract and one record format.

| Style | Public shape | Best use | Cost |
|---|---|---|---|
| Instrumented Python | `with cg.init(...) as run:`; tracked actor/tool calls and ordinary Python | Existing scripts; W&B/ClearML-like adoption | Arbitrary Python side effects are not automatically checkpointable |
| Typed composition | `Study(Experiment(...), TrialPlan(...))` | Repeatable studies, branch validation, browser editing | Executable task/tool bindings must exist |
| Prompt authoring | `cg.propose(prompt, author=..., bindings=...)` -> inspectable draft -> resolved Study | Quickly scripting new C3 variants or later cases | Language cannot supply unspecified mechanics or validate scientific assumptions |

Use typed composition as the common contract, instrumented Python as its everyday interface, and prompt authoring as a front end. Do not implement three schedulers. A prompt is a convenient authoring format; the resolved study is the auditable execution artifact.

Four nouns carry the public mental model:

- **Experiment:** who participates, what they can observe and do, the task mechanics, measurements, feedback, and stop conditions.
- **TrialPlan:** where to intervene, conditions and allocation, independent history generation, continuation repetitions, stopping rule, and unit of analysis.
- **Study:** the frozen experiment and trial plan, plus their provenance.
- **Run:** one execution of that study, its trials, recorded events, artifacts, failures, and assessments. A tracking-only run may have no Study.

World outcomes, measured success, delivered feedback, and actor objectives/horizons remain different objects. Rescoring a trace does not change what actors previously received or optimized.

## A. Instrumented Python

```python
import cincog as cg

# Definitions are user supplied. init opens tracking; it does not call models.
with cg.init(project="coordination", config=config) as run:
    agent = run.actor("analyst", model=model_endpoint,
                      objective=objective, horizon=horizon, tools=allowed_tools,
                      memory=memory_spec)
    answer = run.call(agent, evidence=permitted_evidence)
    run.log({"completed_items": count_completed(answer)})
    run.log_artifact(answer.artifacts)
```

`run.call` owns recording, budgets, actual model input capture, the scoped tool loop, and the optional private-memory update. A model endpoint can be an async Python callable supplied by the user. Tracking arbitrary application code is always possible; branching requires registered capture/restore support for all relevant state and side effects. `run.log` is an annotation API, not a way to fabricate authoritative model or delivery records.

For async applications expose `await run.acall(...)` and `await run.aexecute(...)`. Synchronous methods are convenience wrappers; they do not start nested event loops. The same execution engine serves both.

## B. Typed composition: C2 from specification to analysis

```python
import cincog as cg
from cincog.cases import c2
from cincog.interventions import Identity, MaskExposure

# Each role has a selected model endpoint, scoped tools and private memory.
# c2.scripted_fixture_actors() is a separate acceptance-test configuration.
actors = {
    role: cg.Actor(model=models[role], objective=objectives[role], horizon=horizons[role],
                   memory=memories[role], tools=tools_by_role[role])
    for role in c2.ROLES
}
experiment = c2.single_play(
    fixture=fixture,
    actors=actors,
    measurements=[c2.YardsBySide()],
    feedback=c2.YardageFeedback(),
)
study = cg.Study(
    experiment=experiment,
    trials=cg.TrialPlan(
        at=c2.BEFORE_QB_INPUT,  # after both commitments; before cue/private update
        conditions={
            "control": Identity(),
            "masked": MaskExposure(actor="QB", field="defensive_appearance"),
        },
        allocation="all_conditions_per_history",
        histories=30,
        repetitions=10,       # per condition, per history
        stopping=cg.FixedRepetitions(),
        analysis_unit="lineage_root_id",
        randomness=cg.Randomness(seed=7, repeats="independent",
                                 conditions="shared_environment_streams"),
    ),
)
with cg.init(project="coordination", study=study, budget=budget) as run:
    result = run.execute()
    comparison = result.compare("yards_by_side", group_by="lineage_root_id")
    assessment = run.rescore(c2.PositivePlayBySide())
    table = result.to_dataframe(level="trial")
    run.log_artifact(comparison)
    run.export("./results/c2", format="cincog")
    print(run.url)            # local browser address when the service is running
```

Counts are illustrative, not a power calculation. Every history is generated by a fresh actor/task initialization under the declared history-generating process. Thirty histories times two conditions times ten continuations produces 600 suffix trials plus prefix executions. An external shared project or reused participant state can invalidate independence; the manifest records those dependencies. Trial repetitions at a single checkpoint estimate conditional variability, not a population of independent histories.

Randomness is explicit: derive new named streams per history and repetition rather than replaying the same checkpoint RNG state for every repeat. Where supported, corresponding conditions can share environmental streams indexed by logical event identity; a single sequential seed is insufficient when branches consume draws differently. Record which streams are coupled, independent or unavailable. Provider seed support and actual fresh-model sampling are separate capabilities; a requested seed does not guarantee deterministic output. Task 001's deterministic/common-state controls remain unchanged. The interactive branch shorthand records its chosen repetition-seed policy too.

An interactive Python workflow uses the same engine:

```python
with cg.init(project="coordination", experiment=experiment, budget=budget) as run:
    point = run.advance(until=c2.BEFORE_QB_INPUT)
    result = run.branch(point, conditions=conditions, repetitions=20)
```

This shorthand records a one-history TrialPlan automatically. Both control and treatment are freshly continued. Viewing a saved trace is a separate operation from executing a continuation.

## C. Prompt authoring: C3

```python
draft = cg.propose(
    """Two backend contributors work on overlapping stories in one project.
    Each has private memory, direct messages, and project tools.
    At the first qualifying warning from A to B, compare normal delivery
    with withholding that delivery. Keep the warning in A's sent history.
    Use the supplied objectives, criteria, and feedback routes.
    Generate 20 independent project starts and 8 continuations per arm.
    Stop each continuation at the supplied project deadline.""",
    author=designer_model,
    bindings=c3_bindings,
)
print(draft.assumptions)
print(draft.unresolved)       # task, actor, criterion AND trial-plan blockers
print(draft.preview())        # mechanism, tools, exposure, conditions, sampling

draft = draft.bind(
    workspace=project_case,
    participants=participants,
    criteria=user_criteria,
    feedback=user_feedback,
    warning_rule=warning_selector,
)
draft.validate().require_executable()
study = draft.freeze()
with cg.init(project="coordination", study=study, budget=budget) as run:
    results = run.execute()
```

`cg.propose` is an explicit author-model call. It produces structured drafts for both Experiment and TrialPlan, with named binding references. It records source prompt, model/settings, assumptions, revisions, code/artifact identities and the resolved study hash. `freeze` rejects unresolved mechanics or unsupported requested capabilities. Code completion and browser editing can resolve the same draft. A schema-valid draft is not evidence of realistic agents or a valid causal identification strategy.

Initially, prompt authoring selects and configures registered Python components. If a requested case needs a new tool or mechanism, it identifies the missing binding. It may produce a separate reviewable code proposal, but it never silently executes generated Python. Researcher edits become another recorded draft revision.

C3's warning selector needs a specified qualification rule, exact recipient and occurrence, and behavior when no warning occurs. The plan records all starts, reports checkpoint eligibility, and states whether its comparison is conditional on reaching that boundary. It must not silently discard ineligible histories. A withheld message may still be disclosed through later code, artifacts or other messages; prevent such paths only if the experimental question specifies that intervention.

## Public module map

This is a target organization, not an instruction to create empty modules now.

```text
cincog/
  __init__.py          init, Actor, Experiment, Study, TrialPlan, Budget
  specs.py             typed definitions, validation, frozen manifests
  runtime.py           Run, actor/tool calls, barriers, trial execution
  actors.py            ActorSession, CallableModel, scoped ActorContext
  memory.py            private memory revisions and optional updater adapters
  messages.py          channels, emissions, deliveries, inclusion references
  checkpoints.py       component snapshots, restore capability, branch preflight
  interventions.py     exposure/delivery/state/objective interventions
  tracking/            append-only events, artifacts, query/index, export
  tools/               Python functions, isolated process contract, MCP bridge
  recipes/             optional xgboost_regression, kmeans
  authoring.py          prompt -> draft -> bindings -> frozen study
  cases/               c2; C3 supplied through the same extension contracts
  integrations/        optional PettingZoo, LangGraph, Rerun, Inspect/Transect
  web/                 record API and durable job service; browser client
```

## Essential method contracts

The names are proposed. Reference types are typed handles, not copies of arbitrary live Python objects.

```python
class StudyDraft:
    def bind(self, **bindings) -> "StudyDraft": ...
    def validate(self) -> ValidationReport: ...
    def preview(self) -> StudyPreview: ...
    def freeze(self) -> Study: ...

class Run:
    def actor(self, name, *, model, objective, horizon, tools, memory) -> ActorHandle: ...
    def call(self, actor, *, evidence) -> Decision: ...
    async def acall(self, actor, *, evidence) -> Decision: ...
    def execute(self) -> StudyResults: ...
    async def aexecute(self) -> StudyResults: ...
    def advance(self, *, until: Boundary) -> CheckpointRef: ...
    def branch(self, point: CheckpointRef, *, conditions,
               repetitions: int) -> BranchResults: ...
    def log(self, values, *, step=None) -> None: ...
    def log_artifact(self, value) -> ArtifactRef: ...
    def rescore(self, evaluator) -> AssessmentRef: ...
    def recipe(self, recipe, *, data: ArtifactRef) -> RecipeResult: ...
    def export(self, path, *, format="cincog") -> ExportRef: ...
    def cancel(self, *, reason: str) -> None: ...

class ActorSession(Protocol):
    async def act(self, request: ActorRequest,
                  context: ActorContext) -> Decision: ...
    def capture(self) -> StateEnvelope: ...
    @classmethod
    def restore(cls, state: StateEnvelope, *, bindings) -> "ActorSession": ...

class TaskProtocol(Protocol):
    def next_requests(self, state) -> DecisionBatch | Finished: ...
    def apply(self, state, actions: CommittedBatch) -> Transition: ...
    def capture(self, state) -> StateEnvelope: ...
    def restore(self, snapshot: StateEnvelope) -> TaskState: ...

class MessageBus:
    def emit(self, *, sender, recipients, content, channel) -> MessageRef: ...
    def deliver(self, message, *, recipient, boundary) -> DeliveryRef: ...
    def pending(self, *, recipient) -> tuple[MessageRef, ...]: ...

class Evaluator(Protocol):
    def evaluate(self, evidence: EvidenceView, state) -> EvaluationUpdate: ...

class ComputeTool(Protocol):
    async def invoke(self, request: ToolRequest,
                     context: ToolContext) -> ToolResult: ...
```

ActorSession restores into a new isolated session. The runtime, not the actor, holds the full task and evaluator state. ActorContext exposes only authorized tool handles, artifact reads and delivered evidence. Decision contains observable outputs and declared memory changes; it does not require inaccessible model reasoning. TaskProtocol owns logical ordering and simultaneous barriers; the executor only fulfills its requests. Custom protocols can schedule ongoing tool-using work; a global Gym step is not required.

Models are chosen explicitly. `CallableModel(invoke=...)` is the first adapter. A later `MCPModel(client, tool, request_codec, response_codec)` wraps a specific model-serving tool with its declared contract. MCP itself does not promise a universal model session, checkpoint, or restore API. Model endpoints and actor-accessible MCP tools are separate bindings.

`horizon` records the requested scope of optimization, such as this play or the possession. A natural-language horizon is an instruction; it does not prove the model optimizes that horizon. Any enforced planning depth or objective implementation is a separately recorded mechanism. Neither horizon changes nor per-step feedback silently redefine the task's stopping condition.

## Messaging and agent internals

Actors receive a bound `context.messages.send(to=..., content=...)` capability. Its sender identity is derived from the session, not from a user-editable tool argument. Actor code cannot arbitrarily deliver messages, change another actor's memory, or read the evaluator view. Researcher interventions that do these things have separate typed operations and audit events.

Preserve this chain:

```text
source emission -> recipient delivery -> actual model-input inclusion
                -> optional private-memory update -> subsequent action
```

Delivery is inbox availability. Inclusion records bytes actually submitted to a model or updater; it does not establish attention, comprehension or causal influence. Tool-return and artifact reads also contribute information. Capture their contents or immutable references and versions at the actual call, including legitimate initialization context.

Private memory is a typed, versioned component. A plain prompt/history is the simplest supported backend. Optional backends can combine claims, commitments, directional relationships and PyMC model/posterior artifacts. Do not reimplement probability distributions as a custom dictionary library. A codec captures the model/code identity, posterior arrays, coordinates and any relevant sampling state; the adapter defines reconstruction. HTML/UML can render or specify structure, but do not themselves define inference.

Log updater inputs, prior revision, resulting revision and method identity separately. Recipients can update independently from the same message. Updating engineered memory is distinct from changing an objective, authority, tool permission, or model weights. Weight editing belongs in a separately versioned model intervention after v0.1. Private memory is an experimental component, not an assertion about a neural model's inaccessible beliefs.

## Execution, branches and durable tracking

Capture at a consistent boundary with no in-flight actor/tool call: task state, every actor's reconstructible state, queues, workspace artifacts, tool state, evaluator state and RNG state. A snapshot envelope includes schema/version, component/config hashes and declared restoration capability. Local restore fidelity and remote-model replay determinism are separate properties. Reconstructed model context may permit fresh continuations without reproducing prior outputs.

Branch preflight checks all components before dispatch. Unsupported external side effects reject branching unless the experiment supplies isolation or a declared reconstruction strategy. A live non-restorable project can still be recorded. C3 branching normally needs a separate workspace and process state for every branch. Fresh continuation trials bypass response caches; replaying cached output is labeled playback.

Allow one in-flight decision per actor session by default. Completion order cannot change a declared simultaneous barrier's observations. If a paired call fails, do not partially apply the paired domain transition. For C2, no tool-mediated side effect may escape a collection barrier. Other tasks must declare whether tool effects are immediate, isolated, or staged. The chosen semantics are part of the experiment.

Use operation IDs and explicit attempts. Local committed effects are applied once; remote retries cannot be promised universally exactly-once. Unknown provider completion is recorded as indeterminate. Include retries in budgets and usage. Budget fields cover calls, tool calls, tokens, known currency costs, time and concurrency. Reserve configured estimates before dispatch, distinguish unknown cost from zero, and record actual overruns. Cancellation stops new dispatch, reconciles in-flight work and leaves a partial result with failed/incomplete counts.

Start with local append-only JSONL and content-addressed artifacts. Add SQLite as a rebuildable query index, not a second truth store. Use a single writer per run; workers report events through that writer. Record logical event sequence, wall time, source/action/delivery IDs, actor and tool invocation IDs, attempts, source code identity including dirty files, resolved study hashes, model/requested revision/settings, trace hashes and ancestry. Provider aliases that cannot pin a model revision are recorded as such.

Store actual model/updater/tool inputs and outputs with access scopes. Keep credential headers and secret tokens out of traces. Portable exports preserve the allowed evidence or explicit redaction manifests. Failure records and missing trials remain in every comparison. A derived assessment records original trace hashes, evaluator/code/model/settings, inputs, outputs and separate cost; rerunning an LLM judge is a new assessment, not overwrite.

The browser, pandas exports, recipes and integrations consume the same canonical records. Browser job submission writes a manifest and uses the same executor as Python. Browser observation never invokes participants. No browser-specific second scheduler.

## Optional computation and ML recipes

Python functions are the first computation tools. Give every tool a typed input/output schema, timeout, artifact contract, side-effect declaration and version. Researcher analysis and actor tool invocation share implementation but have separate authorization and provenance. An actor-visible recipe can use only its authorized data and outputs.

C computations can use a narrow C ABI inside a worker adapter. Julia can use a long-lived isolated worker with a versioned request/response protocol; begin with explicit process reconstruction rather than assuming in-process objects are portable. Use JSON for small control messages and arrays/files or Arrow artifacts for bulk numerical data. Specify shape, dtype, layout and ownership at native boundaries. Record binary/source and environment versions, input hashes and seeds. A crashed worker is a failed tool call, not a silently substituted value. No native runtime is required to import the core package.

```python
from cincog.recipes import XGBRegression, KMeansClustering, GroupSplit

prediction = run.recipe(
    XGBRegression(
        target="outcome",
        features=prefix_features,
        split=GroupSplit("lineage_root_id", train=.6, validation=.2, test=.2),
        params={"tree_method": "hist", "n_jobs": 2},
    ),
    data=trial_table,
)
clusters = run.recipe(
    KMeansClustering(features=behavior_features, k=4,
                     standardize=True, n_init=20, seed=7),
    data=trajectory_table,
)
```

**XGBoost regression:** a thin tracked `XGBRegressor` recipe, useful for predicting outcomes or examining heterogeneity. Save row IDs, feature provenance, split memberships, preprocessing, hyperparameters, fitted model, predictions and residual/error summaries. Split independent lineage groups before fitting preprocessing. Keep siblings together, define the prediction boundary, exclude unavailable future features, use validation for early stopping and leave the test set untouched. If data have only one independent lineage, report that grouped generalization evaluation is unavailable. Predictions do not become causal counterfactuals merely because training data came from branches.

**KMeans:** a thin tracked scikit-learn recipe for exploration of explicit numeric features or versioned embeddings. Save scaling/imputation, initialization, n_init, seed, centroids and assignments. Inspect cluster representatives, occupancy, seed stability and sensitivity to feature choices. Set n_init explicitly rather than inherit changing defaults. Labels are arbitrary descriptive groupings, not validated agent motives. Whole-corpus exploratory fitting is labeled as such; any predictive validation fits transforms/centers only on training data.

The wrappers' value is lineage and reproducible analysis, not another ML framework. Both dependencies should be optional extras. A feature table includes trial IDs, checkpoint/lineage IDs, availability boundary, source event/artifact IDs and feature-definition version.

## Integration ownership

| Component | Owns | Does not supply |
|---|---|---|
| Cincog | Study/trial design, actor/tool capabilities, exposure semantics, tracking, branch validation, assessment provenance | Automatic scientific realism |
| PettingZoo adapter | C2 task compatibility and standard environment interface | Framework-wide participant or experiment orchestration |
| LangGraph adapter | Optional actor/workflow execution, private updates, supported graph checkpoints | External workspace rollback, trial design, causal identification |
| MCP bindings | Specific callable tools/model services and their schemas | Universal actor lifecycle or hidden-model-state restore |
| Rerun adapter | Optional timeline/spatial/numerical visualization and export | Generating counterfactual trials |
| Inspect/Transect adapter | Compatible transcript export and downstream analysis/reporting | Execution of Cincog branches or lossless representation of every custom tool |

Adapters must state unsupported fields and loss of information. Transect is the UK AISI tool at `AI-Safety-Institute/transect`; compatibility should be implemented against its actual accepted transcript formats, not a guessed direct Python API.

## First implementation sequence

1. **Task 001, unchanged:** exact scripted C2 fixture, one phase clock, PettingZoo API check, actual-input ledger, detached branch states, all ten required checks and immutable alternative scoring. Keep this small and local.
2. **Agent-first slice, immediately after 001:** `init`, Experiment/TrialPlan/Study, one real callable-model adapter, scoped messages/tools, persistent private memory, complete records and failure/budget handling. Provide both the deterministic fixture and a configured-model C2 example. Exercise adapter plumbing with a deterministic fake in automated tests; label an actual configured-model run separately when it is executed. No broad provider SDK is needed.
3. **Browser evaluation:** read-only timeline, actor/evaluator inspector, branch input diff, saved comparisons and assessments. Then durable execution/branch/analysis jobs using the same core. See the separate browser layout and acceptance specification.
4. **C3 through v0.1:** isolated project workspaces, supplied tool/criterion bindings, delivery interventions, prompt-to-registered-components authoring, the two optional recipes, and one isolated computation-worker bridge. Refine concrete C3 rules with the user during development.
5. **After v0.1:** C1, additional C4/C5 cases, richer curricula/distributed execution, and model-parameter interventions as needed.

Stage 2 precedes the browser so the SDK proves it can execute the intended agents early. Only Stage 1 has the existing exact acceptance fixture; later stages require their own recorded acceptance evidence. C2's scripted vectors are never presented as results from model agents.

## Elephant/goldfish review record

A context-rich elephant agent devised the alternatives. A separate goldfish agent, given only the self-contained requirements and proposed design, reviewed them. The final proposal incorporates its four main findings: explicit TrialPlan, consistent/capability-checked restoration, early actual-actor integration, and defined failure/budget/barrier behavior. It also replaces cognitive claims of message consumption with actual input inclusion, groups descendants by lineage, and keeps failed/ineligible trials visible. A second read found no blocking contradiction and prompted explicit repetition randomness, actor horizons, and a delivery/exposure distinction in browser acceptance wording.

This is a design review. No runtime, model execution, external integration or browser product has been verified by writing this proposal.

## Primary references checked

- [LangGraph time travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel): checkpoint-based replay/forking; later model/tool calls can execute again.
- [AISI Transect](https://github.com/AI-Safety-Institute/transect): long-horizon transcript analysis, including supported Inspect/OpenClaw inputs and reporting.
- [Rerun overview](https://rerun.io/docs/overview/what-is-rerun): logging, data and visualization role.
- [XGBoost sklearn estimator](https://xgboost.readthedocs.io/en/stable/python/sklearn_estimator.html): sklearn-compatible estimators, explicit eval_set for early stopping, model export and thread controls.
- [scikit-learn KMeans](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html): n_init, initialization, random_state, fitted centroids and local minima.

The framework-specific contracts and study-design choices above are proposals, not APIs claimed to exist in those packages.
