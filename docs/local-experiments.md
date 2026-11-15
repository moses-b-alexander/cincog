# Run a local experiment

The implemented path is plaintext → local Ollama author → validated JSON plan → independent runs → phased agent decisions → sampled world outcome → rewards/feedback → durable records. The same functions are callable from Python, the CLI and the Cincog MCP server.

All seven participant decisions in each C2 play call Ollama: two head-coach messages, two coordinator commitments, the quarterback's choice and two coordinator reports. Resolution is a versioned computation, not an LLM guessing a random value. Invalid model output gets at most one recorded repair attempt; there is no scripted fallback.

## Try it yourself

From `C:\Users\rudig\Documents\py\cincog`, use the existing environment:

```powershell
.\.venv\Scripts\python.exe -m cincog propose --prompt-file examples/c2/stochastic-request.txt --output runs/my-plan.json
.\.venv\Scripts\python.exe -m cincog validate runs/my-plan.json
.\.venv\Scripts\python.exe -m cincog execute runs/my-plan.json --output runs/my-results
```

Or use `propose --text "..."`. The example request contains your selected mean rule, SD 2, clipping to 0–10, two plays per run and two replicas. The preview shows the resolved settings and **28 participant decisions**, with up to 56 execution requests including repairs. Drafting is separate and uses up to two additional local requests. Reuse the same execution output folder: each batch and replica receives a new UUID directory. Plan filenames must still be new; proposal attempts retain uniquely named authoring journals even when they fail.

This is the retained finite smoke-sized experiment example. The current rolling/no-cap configuration is [rolling-plan.json](../examples/c2/rolling-plan.json), with plaintext [rolling-request.txt](../examples/c2/rolling-request.txt): stop when the last four complete plays total less than 10 yards, first checked after play four. Use it when continuing the user's current experiment; keep the finite example for bounded checks.

Your actual test plan is `runs/mcp-jobs/eb5e5a7aafd44500b5815e4b80abb86b/plan.json`. Its completed MCP job is `eb5e5a7aafd44500b5815e4b80abb86b`, under `runs/mcp-jobs/`. Both runs completed two plays with 14 model requests each, no repairs, and total yardage 4.086325097686484 and 3.612957016431869. Both quarterbacks selected short in both plays. Those are two histories, not four independent observations or evidence of a communication effect. Task 010 removed the byte-identical top-level plan export; the canonical job and batch plans retain the authoring events.

For a new installation, install `.[c2,agents,mcp,test]`. Core execution remains standard-library-only; model validation and MCP are optional extras. No model is automatically downloaded. `qwen3:8b-8k` was verified on this machine with Ollama 0.40.15; its recorded digest identifies the actual local model.

## The selected yardage rule

Let `L1 = sum(abs(offense[i] - defense[i]))` over actual deep/short/lateral allocations, and let `O` and `D` be their roster totals:

```python
mu = 10 * (L1 - abs(O - D)) / (2 * min(O, D))
raw_yards = Normal(mu, standard_deviation=2)
yards = min(10, max(0, raw_yards))
```

This subtracts unavoidable roster imbalance before scaling. With five offensive and six defensive players, `mu = L1 - 1`: the fixture's deep allocation has mean parameter 0 and short has 2. This is a **clipped normal**, not a truncated normal. Its expected realized yardage differs from the normal's mean: approximately 0.798 at mu=0 and 2.167 at mu=2. Clipping creates probability mass at the endpoints.

`NormalSampler.sample()` is also usable from other case code. It records parameters, version, seed key, standardized draw, raw value and clipped value. Outcome draws are keyed by replica seed, cycle and named sampling site, independent of worker order. Paired branches sharing a checkpoint retain the same draw key; separate replicas derive separate seeds. Provider seeds are recorded requests, not a guarantee of bit-identical LLM output.

Yardage is sampled once as a physical outcome. Offensive rewards are that value; defensive rewards are its negative. Saved-trace assessment reuses those outcomes and never samples again. The generic MCP `reward_preview(mean, sd, lower, upper, seed, cycle, site, actor_weights)` previews a normal measurement and optional linear actor rewards. C2's `count_gap_mean` remains case code. For this rule use mean 2, SD 2, bounds 0–10, site `c2.yardage`, and weights +1 for offensive roles and −1 for defensive roles. Preview does not modify a running experiment.

## Cycles, configurations and scale

Each cycle is one complete play. Play commitments/yardage reset after reporting; cumulative rewards, actor memory, addressed messages and bounded public outcome history persist. This is repeated-play experimentation, not the possession/downs game.

The JSON plan exposes:

- `experiments`: named configurations with an explicit terminal condition, SD and clipping bounds. New plan v2 defaults to last-four-yardage sum <10 with no cap. Old v1 plans keep their finite cycles.
- `replicas`: fresh independent histories per configuration.
- `seed`: master seed; identity-based derivation keeps replicas stable across scheduling changes.
- `max_workers`: concurrent independent runs.
- `agents.max_concurrent_requests`: concurrent requests to local Ollama within the batch.
- `observation_window`, `agents.history_turns`, context/output budgets: explicit limits on supplied history and generation.

For example, request two named configurations with SD 1 versus SD 2, three cycles each and five replicas each. This yields ten independent runs, thirty plays and 210 participant decisions. Configurations currently share one model/provider configuration. Original cards remain fixed; this authoring contract does not support arbitrary new playbooks, incentives, tools, role prompts or executable Python from text. Unsupported requests are returned in `unresolved` and block execution.

If you hand-edit a saved plan, explicitly freeze its new content before running it:

```powershell
.\.venv\Scripts\python.exe -m cincog freeze runs/my-plan.json --output runs/revised-plan.json
```

Resolve outstanding requests first. `freeze` creates a new hash and preserves the previous document as revision provenance. `--author-model` on `propose` changes only the drafting model; participant model settings remain in the plan.

Python users can call `propose_plan`, `validate_plan`, `plan_preview`, `freeze_plan` and `execute_plan` from `cincog.authoring`. For arbitrary Python cases, use `BatchExperiment(id, world_factory(seed), policy_factory(seed, actor, initial_input))` and `run_batch(experiments, replicas=..., seed=..., max_workers=..., output=...)` from `cincog`. Factories must return fresh world/policy instances. `BatchResult.traces()` iterates saved results.

Workers own separate worlds, memories, journals and output directories. The coordinator alone updates the batch index; output ownership is exclusive. Each run retains its serial phase barriers. One shared Ollama client bounds requests within the batch; separate batches/processes have separate limits and share the same hardware. Execution is local threads, not a distributed cluster. Full run state and policy memory remain in memory until that run completes; append-only encoded event records make transaction copies cheaper but do not promise constant-memory long histories.

## Records and progress

Every batch has `batch.json`, the resolved `plan.json`, and a directory per run containing configuration, status, progress, an event journal and final trace. Status includes failed/cancelled runs and their partial completed-cycle/invocation counts. File hashes accompany each result.

Journals persist invocation/model-request records before external calls, and commit domain events only after a barrier succeeds. Provider requests include the exact system/history/current input, model digest, seed and limits; responses include visible output, usage and timings. Hidden model reasoning is not requested or recorded. A failed attempt is visible and never treated as a completed action.

Event-log reads are detached; records are append-only. Authoritative case state is separate from logs. Cancellation is cooperative between phases; an in-flight request remains subject to its HTTP timeout. A killed worker is reported as interrupted rather than completed. Interrupted runs are inspectable but are not automatically resumed or allowed to reissue uncertain external calls.

CLI progress lines appear when runs finish. Per-run `progress.json` and MCP status expose current phase/cycle/actor and request counts while a run is active. Rewards, observations and feedback remain distinct; public recent yardage is exposed without revealing hidden allocations or recommendations.

## OpenClaw terminal

The local server named `cincog` was registered in OpenClaw and `openclaw mcp doctor cincog --probe` returned **ok**. It uses the absolute project Python executable and output root. Exposed tools are schema, propose, validate, freeze, start, status, cancel and the generic `reward_preview`. These are controller tools, not tools currently offered to the participant models. Recheck the connection before relying on historical availability.

OpenClaw hosts its own assistant session. Its existing default was Claude; selecting a local participant model in a Cincog plan does not change that terminal assistant. To use Ollama for the terminal assistant too:

```powershell
$env:OLLAMA_API_KEY = 'ollama-local'
openclaw terminal
```

The process-local marker enables Ollama discovery; it is not a secret key. In the terminal:

```text
/model ollama/qwen3:8b-8k
/think off
/deliver off
```

Then ask: “Use the Cincog tools to propose the count-gap normal yardage experiment with SD 2 and clipping 0–10, two cycles and two replicas. Show the resolved plan and request counts. Start it when I ask, retain the job ID, and report progress until completion.” You can also ask it to inspect the completed job ID above. Registration and discovery were tested; interactive terminal model selection remains your choice.

The MCP server exposes local experiment tools, not OpenClaw's channel messaging APIs. Long authoring requests run off the server's event loop so status/cancellation remain responsive.

## Hosted models later

No hosted API key was needed for this test. This chat can continue operating the local framework. Codex supports ChatGPT sign-in or Platform API-key sign-in; general OpenAI API clients use Platform keys and API billing. See [official authentication guidance](https://learn.chatgpt.com/docs/auth?surface=app) and the [OpenAI key dashboard](https://platform.openai.com/api-keys).

For direct Claude API calls, obtain a key through the Claude Console's API-key page, as described in the [official API overview](https://platform.claude.com/docs/en/api/overview). A Claude Code login and a direct API key are separate routes; do not assume interactive subscription usage covers programmatic calls. No credentials were copied or exposed, no hosted authentication was changed, and no paid model calls were made here. Hosted participant adapters remain a subsequent binding task after you choose the provider/authentication route.

New plans use `terminal={"kind":"cycle_count","count":3}` for three cycles, `{"kind":"rolling_sum_below","metric":"yards","window":4,"threshold":10}` for the chosen no-cap rule, or explicit `{"kind":"never"}` for manual cancellation only. Previews report null total calls for unbounded horizons. `ui={"float_precision":3}` controls display decimal places only. See [history and storage](storage-and-history.md).
