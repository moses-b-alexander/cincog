# Cincog continuation handoff — 13 November 2026

> Historical snapshot. On 15 November the user authorized review, commit and push of this implementation in the existing checkout. See [task 012](../tasks/012-review-commit-push.md) and current Git history for subsequent source and verification status; the uncommitted-state warnings below describe 13 November.

This document is a self-contained starting brief for a fresh development chat. Read it with `HANDOFF.md` and `AGENTS.md`; current source and the user's latest request take precedence. Completed work must not be restarted merely because the next chat lacks the earlier conversation.

## Start here

**Cincog means Communication IN Coordinated Games.** It is a Python framework for agent coordination experiments, with phase boundaries, explicit communication, recorded agent inputs, sampled outcomes, branching and browser inspection. C2 is the implemented reference case; the next generalization target is an invented C3 coding-task case. C1 is deferred until after an initial release.

Canonical repository: `C:\Users\rudig\Documents\py\cincog`. The `C:\Users\rudig\OneDrive\Documents\ChatGPT\coordination-framework` workspace is historical design material, even when it is the chat's initial working directory. Use the canonical repository explicitly.

Branch: `feat/001-c2-branching`. Base HEAD: `4215703cb7b24764dd2a72718c557500ea082230`. **The implementation is uncommitted, including untracked source, tests and docs.** Preserve it. A clone of HEAD would not contain the implemented framework. Do not reset, clean, recreate the checkout, commit or push as part of merely taking over. Use `.venv\Scripts\python.exe`, not an arbitrary global Python.

Tasks 001–010 are complete; task 011 prepares this handoff and copies the cloud breakdown into a regular ChatGPT conversation. No cloud deployment, larger-model download, hosted-provider adapter or C3 execution was performed. The user's latest request is handoff preparation, not launching the next experiment or purchasing resources.

The phone-readable copy is **[Cincog GPU and cloud breakdown](https://chatgpt.com/c/6af6e7ce-5c18-83e9-b08a-76d8dcda2740)**. It is a regular ChatGPT chat with no project. It contains the full previous answer and public source links; local filesystem and localhost links in that historical copy still refer to the Windows computer. A regular chat does not automatically inherit access to this repository.

## User priorities and design intent

- Python callability similar to W&B/ClearML, a useful browser suite, thorough tracking, and first-class tools for messaging/computation matter more than demonstrating a simulator for its own sake.
- Agents should make decisions. Framework transitions enforce mechanics, legality and delivery; they should not silently replace agent policies with deterministic scripts in purported agent experiments.
- The chosen workflow is a fixed phase ring: each phase has exactly one predecessor and successor. Boundaries provide natural checkpoints. Communication is separate from actions for now and can attach before/after phases. Sparse reward rules and a cycle-end reward are supported concepts.
- Experiments should be authorable in Python or plaintext, with a well-defined schema and explicit unresolved requirements. Use custom MCP for now, not an assumed UMCP implementation.
- Fidelity remains an open research question. Tool use, memory and real-time activity may improve ecological relevance, but none alone validates a counterfactual. Distinguish internally controlled simulator comparisons from claims about people or real-world causal effects.
- The user prefers action and frequent meaningful check-ins, with independent specialists/reviewers when useful. Keep one implementation writer in the shared checkout; parallel reviewers are read-only. All web browsing uses gstack `/browse`.
- UI should favor experiment understanding over framework plumbing. The logo opens global docs; numeric highlighting and subtle condition colors are more useful than coloring every agent's text.

## What is implemented

| Area | Current behavior / main entry points |
|---|---|
| Generic execution | Typed phase, actor, action, communication, reward and experiment definitions; world bindings; phase barriers; terminal conditions; `src/cincog/core.py`, `world.py`, `runtime.py`, `termination.py` |
| C2 domain | C2 mechanics and policies in `src/cincog/c2.py`; PettingZoo AEC is a compatibility adapter, not the application orchestration model |
| Authoring | Bounded plaintext C2 authoring, JSON schema validation, freezing/content identities; `src/cincog/authoring.py` and CLI `propose`, `validate`, `freeze` |
| Agents | Native local Ollama structured decisions, bounded history, recorded model requests/responses and one repair attempt for invalid output; `src/cincog/ollama.py` |
| Batches | Independent seeded replicas, bounded worker pool, progress/status/cancellation, UUID output paths; `batch.py`, `jobs.py` |
| Controller MCP | `experiment_schema`, `experiment_propose`, `experiment_validate`, `experiment_freeze`, `experiment_start`, `experiment_status`, `experiment_cancel`, `reward_preview`; `mcp.py` |
| Records and branches | JSONL events, traces, explicit local-state checkpoints, detached branching, intervention provenance and rescoring; `events.py`, `tracking.py`, `evaluation.py` |
| Browser | Experiment tabs, live progress, charts, exact call inspection, messages, selected-experiment actor/channel graphs, post-experiment reporting audit, JSON export; `tracker.py`, `analysis.py`, `ui/` |
| Deletion | Permanent removal after two separate confirmations, file-scope/liveness checks, sibling preservation and final deleted-status receipt; `deletion.py`, `tracker.py`, `tests/test_tracker_delete.py` |

`ExperimentSpec` requires a terminal condition. `never()` is an explicit warning-bearing choice, not a missing condition. Prompt authoring supports the registered C2 plan vocabulary; arbitrary prose does not become an executable world, evaluator or tool implementation. Python still supplies custom mechanics and bindings.

**Participant MCP tools are not implemented.** The controller/orchestrator can use the eight MCP tools above; participant policies currently return schema-constrained decisions through native Ollama. The OpenClaw server named `cincog` was registered and its probe passed in the earlier work. Recheck current availability rather than treating historical connectivity as permanent.

The external chat/controller model, plaintext author model and simulated participant models are separate. Cincog's phase scheduler and current outcome evaluator are ordinary Python. Claude Code was not used for these implementation/review iterations. `CLAUDE.md` remains a handoff entry point, but the unused launcher script was removed.

## Exact C2 contract

Five policy agents: `O_HC`, `OC`, `QB`, `D_HC`, `DC`. The five offensive/six defensive players are allocation counts, not eleven model agents.

| Phase | Participants | Model decisions per play |
|---|---|---:|
| `advise` | O_HC, D_HC | 2 |
| `commit` | OC, DC | 2 |
| `choose` | QB | 1 |
| `resolve` | Runtime computation | 0 |
| `report` | OC, DC | 2 |

Total: **seven participant decisions per complete play**. The two commitment decisions are actions; only OC also communicates during `commit`. Calls within a run remain synchronous, with decisions applied at the phase boundary. Do not infer model parallelism from the number of roles.

QB uses `choose_actual` with `actual_id`. Historical `choose_variant` events remain intact and are explained in the inspector. The controller preview is now generic `reward_preview`, not `yardage_preview` or a C2-specific participant tool.

Let `L1` be the sum of absolute offense/defense deep-short-lateral **player-count** differences; let `O` and `D` be roster totals:

```text
mu = 10 × (L1 − abs(O − D)) / (2 × min(O, D))
yards = clip(Normal(mu, standard_deviation=2), 0, 10)
```

For the current 5-versus-6 allocation, `mu = L1 − 1`. This subtracts the unavoidable extra defender before scaling. It compares actual allocations, not reported claims or normalized proportions.

**Clipping is not truncation.** Samples outside the range become exactly 0 or 10; the realized distribution has endpoint masses, so expected clipped yardage generally differs from `mu`. Keep the declared distribution, raw draw, clipping and resulting measurement conceptually separate. Offense receives positive yardage reward; defense its negative. Rescoring saved evidence does not redraw physical outcomes or rewrite earlier feedback.

The current default terminal condition is **sum of the last four complete plays strictly less than 10 yards**. First check immediately after play 4, then after every completed play. There is no additional four-play delay and no hidden cap. Exactly 10 continues. The warmup generalizes to the configured window `n`. Manual cancellation remains available.

Use `examples/c2/rolling-plan.json` / `rolling-request.txt` for this default. The older `stochastic-plan.json` / request intentionally demonstrate a finite two-play test; preserve that example and historical evidence. Repeated stochastic plays are implemented, but this is not a complete football possession with downs and field position.

## Models, concurrency and history

Current default plan: two replicas/workers, `qwen3:8b-8k`, participant context 4096, output limit 192, temperature 0.3, `history_turns=1`, `observation_window=4`, and **one shared model-request slot**. Invalid structured output has at most one recorded repair attempt; there is no silent scripted fallback.

Model settings are in `agents` in a saved plan; see `src/cincog/authoring.py`, `ollama.py` and `docs/model-controls.md`. The JSON plan binds one client/model across roles/configurations. Python `BatchExperiment.policy_factory` can construct per-role clients, but a JSON per-role mapping is future work. The author can be overridden independently with CLI `--author-model` or MCP `experiment_propose(author_model=...)`.

For three concurrent requests across independent runs, a new plan would need `replicas=3`, `max_workers=3`, `agents.num_ctx=16384`, `agents.max_concurrent_requests=3`, plus Ollama `OLLAMA_NUM_PARALLEL=3`. These settings were schema-validated during research but **not applied or benchmarked**. The plan currently caps shared request concurrency at four. Three distinct loaded models with one request each require one parallel slot per model and suitable loaded-model capacity; three slots on every model could reserve nine contexts.

The adapter accepts loopback HTTP Ollama endpoints. Run framework and Ollama on the same cloud machine, or deliberately tunnel the local endpoint. An OpenAI-compatible or hosted HTTPS endpoint is not a drop-in replacement for the native `/api/chat` format. `keep_alive="10m"` retains model weights, not GPU-cloud billing control.

`observation_window=4` separately includes up to four own decisions, four inbox messages and four outcomes. `history_turns=1` separately resends one previous observation/decision pair. These are structured values serialized into JSON/text in provider messages, not token budgets. Initial private context is in the system input. The current byte-based context guard is heuristic, not an exact tokenizer.

Policy conversation history is bounded; **world histories, inboxes, events, phase copies and tracker caches still grow**. No-cap runs are not constant-memory. Do not raise scale without considering this. The storage review recommends an append-only authoritative record plus a rebuildable SQLite query index and compressed/content-addressed payloads; PostgreSQL becomes relevant for coordinated writers on several machines. No database migration or scientific-log compaction was implemented.

## Evidence and UI interpretation

The retained real Ollama job is `runs/mcp-jobs/eb5e5a7aafd44500b5815e4b80abb86b/`. Its canonical `plan.json` and batch plan retain authoring provenance. The batch has two independent runs × two plays × seven decisions = **28 participant requests**, no repairs, plus separate authoring activity. Both QBs selected short throughout. Total yards: `4.086325097686484` and `3.612957016431869`.

Activity was on **12 November 2026 around 9:37 p.m. America/New_York**, with final event `2026-11-13T02:37:50.374980+00:00`. UTC dates can make this appear a day later. No new real agent run was launched by UI/delete/cleanup/cloud-research work.

Six of eight reports state numbers consistent with their own rounding; two state no number. Claims about tactics, pressure and disrupted rhythm are not validated by the numerical audit. Weak models, small output/context budgets, constrained action choices and prompt style are confounded; a larger model cannot invent meaningful options absent from the case.

This real batch has **no treatment arm**. No QB-report-omission experiment exists; QB has no reporting channel. Earlier scripted C2 paired fixtures changed defensive appearance supplied to QB. Those C2 bundles were already absent before cleanup. The retained `runs/relay-generalized/` is a scripted generic comparison, not new real-model evidence.

The live UI is served by `python -m cincog track --root runs --port 8765` at `http://127.0.0.1:8765`. That URL is local to the host computer. The last verified server was PID 30924, launched through virtual-environment parent 12340; **PIDs are historical, so verify the current listener/command before stopping anything**. Logs are `.cache/cincog/tracker.log` and `tracker.error.log`.

Run/cycle labels are one-based; old seed derivation indices remain unchanged. UI precision defaults to three decimal places; exports keep original numbers. Paired conditions use subtle blue/amber shading, while independent replicas of one condition remain neutral. Framework docs open through the top-left logo; no separate Cincog tab remains.

Pause refresh pauses browser polling, not execution. Closing the page does not cancel a run. The tracker reads incrementally but caches full histories; visible tables generally cap displayed rows at 500 while counts/exports cover loaded events. Its JSON inspection export is not a substitute for the hashed evidence bundle. The researcher view contains private agent context and is not a public/agent-facing API.

Permanent deletion uses Keep/Delete followed by a separate final confirmation. The server rechecks liveness/scope and binds a one-use preview to the inventory. Shared-batch siblings survive; last deletion can retain a minimal deleted receipt. Filesystem deletion is not an atomic transaction; partial failure requires a fresh preview. Legacy hidden-record markers remain compatible.

The old visualization file `cincog-evaluation-layout.html` in the Codex visualization workspace is a design artifact, not the production tracker. Use `src/cincog/ui/` and the running tracker when evaluating implemented behavior.

## Counterfactual and agent-internal caveats

- Checkpoints capture explicit local world/policy state, queues, cursor and recorded prefix; they do not capture hidden neural state or reverse external tool side effects.
- Provider seeds do not promise identical LLM outputs. Shared initial histories and coupled world draws can reduce comparison noise without proving real-world causal validity.
- Delivered/current-input/retained-history exposure is evidence of availability, not attention, understanding or belief change. Self-reports are measurements, not privileged access to internals.
- Physical outcomes, measured success, delivered feedback and policy objectives are distinct. Changing an evaluator on a saved trace is different from rerunning agents told to pursue a new goal.
- Branches sharing a prefix and plays within a persistent run are not independent observations. State the experimental unit, intervention, estimand and null/alternative before interpreting charts.
- Communication content is currently a string, with C2's 512-codepoint limit. Coded text/symbols are possible; English/human intelligibility is not enforced. Latent/vector/audio channels and concealment incentives are absent.
- Probabilistic belief containers, prompt-based private-state interventions, model-weight editing, LangGraph time travel, Rerun, AISI Transect, PyMC, XGBoost/KMeans recipes and C/Julia interfaces were discussed but are not implemented integrations.

## Cleanup, validation and provenance

Task 010 removed 90 unnecessary files totaling 4,667,913 bytes: validation directories, obsolete source backups, one diagnostic model smoke record, duplicate top-level plan/author/status exports, superseded service logs and the unused Claude launcher. It did not prune accepted model journals or traces inside complete experiments.

All **25 retained experimental files, 890,294 bytes**, were checked byte-identical. `runs/` now contains the MCP job, relay comparison and empty `.cincog-deleted/` framework state. `scripts/` contains only `check_c2_reference.py`. Future temporary QA artifacts go in `.pytest_cache/`; service logs in `.cache/cincog/`. Historical task reports explicitly note that temporary validation files were removed intentionally. Do not treat missing screenshots/XML as a new failure or restore deliberately removed runs.

Last full runtime suite: task 009, **119 passed, 1 skipped in 42.38 seconds**, plus the existing PettingZoo naming advisory. The skip required Windows permission for a real symlink; a separate reparse-point rejection test passed. Two-confirmation deletion was tested against isolated fixtures and sibling hashes. Task 010 ran the reference arithmetic checker, retained-file hashes, parsing/catalog checks and browser availability; it did not rerun the full suite for cleanup/docs.

Current runtime package fingerprint: `59a516cc4c10249d514f9ba4f523e2dd013f93b50a71074304c8690a2a41795d`, using the 26-file map/serialization procedure documented in task 010. The base HEAD alone is not the tested implementation. Task 011 changes documentation/chat presentation only.

## Cloud direction and next work

The user's earlier budget is approximately **$40/month**; convenience is weighted strongly, recognizable vendors somewhat. Paperspace's membership-plus-hourly approach is disliked. The November 13 research recommends one **RunPod Secure A40 48GB** first, then Modal for automated batches/isolated code workers. See `docs/cloud-options.md` for verified primary links, all nine sizing scenarios, persistent-storage costs and billing nuances. Prices are dated research, not tested availability or performance.

Three agents sharing a Q4 8B/14B model at 16k: plan around 24GB. Three distinct Q4 8B/14B models, or three contexts on shared Q4 32B: 48GB. Three distinct Q4 32B: prefer 96GB; 80GB is marginal. Multi-GPU is for capacity/throughput; ordinary agent messages do not require NVLink. Twenty-four GB cards do not automatically pool into a 48GB allocation.

Useful budget examples from that research: RunPod A40 50 billed hours + 100GB network storage = $36.50 before container disk; Modal L40S 30 hours with two CPU cores/16GiB RAM = $35.20 after its monthly $30 credit; HF L40S Space 15 hours + PRO = $36 before durable storage; DO L40S 25 provisioned hours = $39.25. DigitalOcean's product is GPU Droplets, and powering off does not end compute billing. Conventional new HF compute Spaces have a paid-plan requirement; whether HF Endpoints entails a separate PRO fee was not established. Keep those distinctions.

Recommended next sequence, subject to the user's next actual instruction:

1. Finalize the numeric contract: declared distribution, raw sample, transformed/clipped measurement, reward mapping, units, sample identity and branch coupling. Preserve scientific provenance and distinguish clipping from truncation.
2. Conduct the next authorized bounded live agent run while evaluating the live tracker. Confirm that its messages, reporting audit, terminal warmup and timestamps are understandable. Do not report an idle historical page as a live experiment.
3. Select provider/models and prepare a concrete deployment/configuration. Benchmark three full 16k contexts, memory headroom, throughput, repairs and grounded decision quality before scaling. Keep records durable and the tracker authenticated/tunneled.
4. Add hosted/per-role model bindings and explicit participant tool capabilities as needed. Address long-run storage before treating unlimited cycles as operationally unbounded.
5. Implement an invented C3 coding case: isolated working trees/workspaces, bounded computation/tools, artifacts/tests/diffs as evidence, phase checkpoints, communication channels and user-owned evaluators/feedback. Generic runtime must not become C2-specific again. Earlier C3 pilot material is cooperative feasibility evidence, not the mandated scenario or incentive model.

## Useful entry points and read-only checks

Read `docs/runtime.md`, `docs/local-experiments.md`, `docs/model-controls.md`, `docs/tracker.md`, `docs/storage-and-history.md`, `docs/cloud-options.md`, and tasks 009–011. For C3, read `docs/cases/c3.md`; phase-core proposals under `docs/proposals/` are broader design history, not all implemented behavior.

```powershell
Set-Location 'C:\Users\rudig\Documents\py\cincog'
git status --short
.\.venv\Scripts\python.exe -m cincog validate examples/c2/rolling-plan.json
.\.venv\Scripts\python.exe scripts/check_c2_reference.py
```

Validation previews do not invoke a model. `execute` and `propose` do. When runtime code changes, run appropriate focused tests, then required checks; do not repeatedly run expensive inference or full suites for unchanged documentation. If starting a background Windows helper, keep its window hidden. Verify exact paths before deletion/moving, keep credentials out of records, and never treat an automatic approval setting as permission to change experimental semantics or buy resources.
