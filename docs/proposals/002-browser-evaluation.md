# Proposed browser evaluation suite

Superseded on 12 November 2026 by [the phase-cycle browser specification](003-browser-evaluation.md). This earlier mockup/check record is retained as design history.

Status: proposed layout and end-to-end acceptance plan, 11 November 2026. No connected browser product is implemented. Companion to `002-agent-first-api.md`.

## Layout

Use one persistent study shell. Navigation: **Specification / Timeline / Branches / Compare / Analysis / Export**. Header: study/run identity, resolved spec version, execution mode (scripted or model), status and budget. Small-screen layouts stack the inspector below the selected event rather than hiding it.

```text
Study: C2 appearance       scripted fixture / model run       status + budget
Specification | Timeline | Branches | Compare | Analysis | Export

Actor/event timeline                         Selected event inspector
O_HC  advice -------------------- report <-   View: evaluator / selected actor
OC       commit -------- report ->           Actual submitted input + sources
QB                decide                     Tools, memory version, artifacts
D_HC  advice -------------------- report <-   Measurement / feedback distinction
DC       commit -------- report ->           Checkpoint restoration capabilities
                   ^ before QB input

Condition comparison / trial statuses / uncertainty / assessment selection
```

One selected event connects timeline, input, memory and outcome views. Keep protocol sequence separate from wall-clock duration; asynchronous completion order is not an experimental ordering rule. Display emission, delivery and model-input inclusion as distinct events, with connecting source IDs. Indirect artifact reads are also visible. For the C2 fixture, final HC reports are delivered but have no later HC invocation.

The evaluator view may inspect privileged world facts. Actor views contain only the corresponding authorized evidence, including initialization and tool returns. Server responses implement this distinction; the client must not receive another actor's secrets and merely hide them. A researcher may have permission to switch views; exported actor views remain scoped.

## End-to-end researcher workflow

| Screen | Researcher action | Visible evidence / saved artifact |
|---|---|---|
| Specification | Compose in Python, import a frozen manifest, or author a prompt | Source prompt, assumptions, unresolved bindings, actors/tools/objectives, task, measurements, feedback and TrialPlan |
| Validation | Inspect executable components and branch requirements | Exact resolved spec diff/hash, tool effects, permissions, resource limits and restoration support; schema success separated from scientific validity |
| Launch | Submit the resolved study | Durable job ID and immutable manifest; planned history/condition/repetition counts; credential references remain server-side |
| Timeline | Select a history, actor and event | Actual call payloads, model revision/settings, message lineage, tool I/O, private-memory revisions, retry/error/cost records |
| Checkpoint | Select a valid consistent boundary | Captured components, pending deliveries, no in-flight operations, permitted intervention points, unsupported restoration reasons |
| Branches | Preview condition diff and submit continuations | Changed recipient input/state, unchanged component hashes where relevant, branch ancestry, repetitions, cost estimate, explicit treatment type |
| Compare | Choose outcome and assessment | Both-arm distributions, independent-history count, conditional repetitions, unit of analysis, failures/ineligibility and uncertainty scope |
| Rescore | Apply another evaluator to saved traces | New assessment identity, original trace hashes, evaluator inputs/settings/results and its separate execution/cost |
| Analysis | Run XGBoost/KMeans recipes | Feature availability/provenance, grouped splits, preprocessing, predictions or clusters, model artifacts and links back to events |
| Export/reopen | Save or reload a complete bundle | Manifest, events, artifacts, assessments, trial table, dependency/source identity and integrity results; optional adapter format/loss report |

Branch preview must describe direct private-state changes differently from delivery changes. Editing a treatment after execution creates a new manifest/version. Results distinguish newly executed suffixes, cached playback and corpus-model predictions. A saved result screen never starts participants.

The deterministic C2 comparison shows its exact vectors, without a misleading statistical interval. Model results show observed uncertainty with the declared grouping. Repeated suffixes from one checkpoint are clearly conditional on that history. Intervals across histories require an appropriate independent history-generating design; the UI cannot infer independence from UUIDs.

## SDK/service boundary

Python and the browser submit the same typed job specifications. The service can be a small local HTTP process initially; no hosted account or cloud platform is required.

Proposed read routes:

```text
GET /runs
GET /runs/{id}/manifest
GET /runs/{id}/events?after={cursor}&view={scope}
GET /runs/{id}/checkpoints/{checkpoint}
GET /runs/{id}/assessments
GET /jobs/{id}
```

Proposed mutation routes:

```text
POST /drafts/validate
POST /jobs                 # execute, branch, rescore, recipe, export
POST /jobs/{id}/cancel
```

Job submission includes an idempotency key, resolved manifest hash, expected checkpoint identity and resource budget. Durable job states include queued, running, completed, partial, failed, canceled and indeterminate. Duplicate submissions cannot duplicate local commitments. Remote ambiguous calls remain explicit. Cursor-based updates reconcile after reconnect; the SQLite index can rebuild from canonical events/artifacts.

The browser performs no domain simulation and holds no provider credentials. Its validation uses the same binding/capability checks as Python. No new scheduler or alternate message bus is introduced. Rerun/Transect are optional specialized views downstream of canonical records; this suite owns experiment configuration, branch control and provenance inspection.

## Separate end-to-end browser acceptance plan

Run browser automation against an actual local service and saved fixture bundle, using the project's browser workflow. UI mocks are insufficient evidence for these checks.

| Test | Required observable result |
|---|---|
| Load a Python-created C2 run | Correct manifest, role order, execution mode, trials and all seven actor calls visible; no extra HC call |
| Inspect QB boundary | After both commits and before cue/private update; factual appearance (1,4,1); masked input null; no hidden defense/card ID or treatment flag in QB view |
| Execute scripted control/masked branches | Return vectors (-4,-4,-4,4,4) and (6,6,6,-6,-6), difference (10,10,10,-10,-10), linked to actual recorded actor input |
| Inspect report delivery | Each coordinator report delivered once before termination; no later HC input-inclusion event |
| Identity and cue-ignore controls | Both comparisons have zero per-role differences |
| Rescore | Positive-play difference (1,1,1,-1,-1); original trace/artifact hashes and yards unchanged; new assessment shown |
| Branch isolation and order | Reversed branch order preserves domain results; sibling snapshot/private memory/workspace mutations do not leak |
| Restore pending messages | Branch inboxes, source IDs and delivery status match their checkpoint; conditions change only their declared delivery or exposure targets |
| Failed paired call | No undocumented partial domain commitment; failed/incomplete trials included in counts and comparisons |
| Cancel/reconnect | No new dispatch after cancellation; in-flight work reconciled; reopening shows durable status without resubmitting work |
| Unsupported restoration | Branch rejected before any actor call or spending; capability failure points to the unavailable component |
| Stale/double submission | Stale spec/checkpoint rejected; double submission returns one job; no duplicated local outcomes |
| Authorization | Cross-actor data absent from scoped network responses, downloads and artifact reads; unauthorized access denied server-side |
| Invalid prompt draft | Unresolved criteria, tools, warning selector or TrialPlan cannot be launched; corrections persist as versioned revisions |
| Recipe lineage | Branch siblings remain grouped, unavailable feature rejected, exact training/validation/test rows inspectable; one lineage cannot produce claimed grouped validation |
| Export and reload | Integrity verified; assessments/ancestry/input payloads match; no participant or judge call occurs simply by reopening |
| Browser usability | Main flow works at desktop and narrow widths, keyboard access and labeled controls; no runtime errors, clipped essential content or lost selection |

Existing task 001's runtime/PettingZoo tests remain mandatory beneath these browser checks. Passing the browser path alone does not prove the environment contract.

## Delivery order

First build reads over the real Python-created bundle: specification, timeline, inspector, comparison and export. Add branch/rescore jobs next. Bring C3 artifact/workspace views and recipe panels onto the same records. Add prompt authoring once the binding registry and draft validation contract exist.

The accompanying in-conversation layout is a local illustrative mockup. It demonstrates navigation and input/assessment inspection; it neither runs agents nor constitutes any of the acceptance evidence above.

Preview check, 11 November 2026: all six navigation views opened; selecting the masked condition displayed a null QB appearance; changing the assessment displayed the expected positive-play fixture vectors. Inspected desktop and narrow screenshots, and checked each view at 320px content width with no document overflow. A cleared browser console showed no new errors during those checks. These observations apply only to the local mockup, not to the unimplemented SDK/service or the acceptance matrix.
