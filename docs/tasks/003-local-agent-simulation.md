# Task 003 — Plaintext experiments, sampling, batches and local agents

> Cleanup note (task 010, 13 November 2026): temporary validation artifacts and duplicate top-level exports referenced below were deliberately removed. Commands, outcomes, and source identities in this report are historical; complete experiment bundles and their canonical job/batch plans remain. See [task 010](010-cleanup-and-cloud-sizing.md).

Implemented 12 November 2026 on the existing dirty `feat/001-c2-branching` checkout. User authorized a runnable local experiment, task delegation/fresh reviews, Ollama access and an OpenClaw connection; hosted-provider authentication was deferred to the final guidance step. No commit, push or hosted model invocation was performed.

## User-resolved contract

Use actual deep/short/lateral **player counts**, subtract unavoidable offensive/defensive roster imbalance, and scale the remaining distance to a normal mean parameter in 0–10. The user explicitly chose counts over normalized deployment proportions, SD **2 yards**, and **clipping the sampled draw to 0–10**.

The formula is `10*(L1-abs(O-D))/(2*min(O,D))`. For the fixture's five-versus-six rosters this is `L1-1`: deep mean 0, short mean 2. Clipped expectations differ from these latent means. The exact deterministic fixture and its acceptance vectors remain unchanged under `C2World`/`C2Run`; `StochasticC2World` is opt-in.

Each cycle is a complete repeated play. Per-play commitments/yardage reset after reports; agent memory, messages and total rewards persist. All five roles use local Ollama for their seven phase-participant decisions per cycle. Physics/sampling/scoring are explicit recorded computations. This does not implement full possessions or broaden the fixed card choices.

## Delivered components

- `sampling.py`: versioned stateless keyed normal draws, raw/clipped values and seed provenance.
- `c2.py`: opt-in repeated stochastic case, public mechanism formula, bounded observations and scoped public prior-outcome feedback.
- `ollama.py`: local-only HTTP binding, explicit structured decision schemas, separate actor histories, bounded concurrency/timeouts/output/context, model digests, request/response/usage records, visible repair attempts and no scripted fallback.
- `batch.py`: multiple named Python configurations and independent replicas, stable seeds, bounded worker queue, separate worlds/files, atomic status writes, failure/partial counts, cancellation and progress.
- `events.py`: append-only encoded event records, detached reads and cheaper transaction copies; kind indices avoid repeatedly scanning model payloads.
- `authoring.py`: schema-validated plaintext-to-plan authoring using local Ollama, resolved preview, explicit freeze after data edits, recorded assumptions/unresolved requests and registered execution bindings. No arbitrary code evaluation.
- `jobs.py`/`mcp.py`: official MCP SDK stdio server with schema/propose/validate/freeze/start/status/cancel/yardage-preview tools. Jobs persist independently of the client; long authoring calls do not block the MCP event loop.
- CLI `propose`, `validate`, `freeze`, `execute`, examples and `docs/local-experiments.md`.

Dependencies are optional extras: jsonschema 4.26.0 and MCP SDK 1.30.0 were installed only into the project environment. Editable package metadata was refreshed. Existing core/C2/relay checks remain intact.

## Coordination and review

Ordering was sampling semantics → case/cycle behavior → isolated batch execution → live model binding → authoring/MCP → user workflow and hosted-auth guidance. Root remained the only implementation writer. Read-only subagents covered statistics, local integration, scalability, coding-user review and a fresh hobbyist/business-analyst workflow. Statistics and scalability reviewers exchanged seed/branch requirements directly; reviews were revisited after relevant implementations and live evidence arrived.

Review fixes included:

1. Count normalization and the clipped-normal expected-mean distinction.
2. Public prior yardage reaching HC/QB after cycle reset without hidden-allocation disclosure.
3. Failed-run partial-cycle/request counts, progress-callback failures and exclusive output ownership.
4. Mutable configuration aliases and missing public mechanism instructions.
5. Large event-ledger copies: mocked 100-cycle timing improved from 58.803s to 7.055s on the reviewer's local run. These are framework timings with mocked model responses, not live model throughput.
6. Strict integer authoring validation, matching injected model bindings and nonblocking MCP proposal calls.
7. Edited-plan freezing, author-model selection, proposal-retry evidence names, resolved previews and live per-run status.

## Executed live evidence

Local Ollama 0.40.15 exposed `qwen3:8b-8k`, digest `54b8706e8f301806ed02a6b77414e3d81ed6cd0084d0615e1fba242065877aff`. Metadata reported GPU execution on the installed RTX 4060. A tiny structured-output smoke took 78.528s including 42.434s model load; a subsequent actual C2 role request with context 4096 took 5.016s including 3.021s reload. No new model was downloaded.

The plaintext file `examples/c2/stochastic-request.txt` was compiled by Ollama to `runs/user-trial-003.plan.json`, with no unresolved requests. Its plan hash is `8db8c426cc2bf430bafc60cdb0f0990761cfcf918116795761d3cfbdd46e24ce`.

A real MCP stdio client validated/started/polled job **`eb5e5a7aafd44500b5815e4b80abb86b`**. The batch is at `runs/mcp-jobs/eb5e5a7aafd44500b5815e4b80abb86b/batch/`. Two independent runs each completed two plays, using **28 participant model requests**, all first attempts, with no failed runs. The author call and two adapter probes are separate from participant counts.

| Replica | Play 1 yardage | Play 2 yardage | Total |
|---|---:|---:|---:|
| 0 | 1.2323316982882637 | 2.8539933993982203 | 4.086325097686484 |
| 1 | 2.4151531858842024 | 1.1978038305476666 | 3.612957016431869 |

Both QBs chose short in both plays, so every realized outcome used latent mean 2. No statistical treatment comparison or communication-effect claim follows from this single-condition smoke. The statistics reviewer independently reproduced seeds/draws/clipping/reward signs, verified file hashes, and confirmed exact delivered request content plus persistent second-cycle history/feedback.

OpenClaw 2026.6.1 registered the local `cincog` MCP server using the absolute project interpreter, module and output path. `openclaw mcp doctor cincog --probe` returned **ok**. Only the requested MCP entry was added; provider defaults/approval settings were not changed and no channel messages were sent. Interactive terminal selection remains the user's choice; its prior default was Claude, not Ollama.

## Verification and exact source

Full suite: **51 passed**, including the original 41 C2/core checks, sampling/branch replay, multi-cycle rewards and feedback, model-request audit records, invalid-response refusal, failure counts, worker/experiment-order seed invariance, edited-plan validation, checkpointed model memory, MCP stdio discovery/preview/computation and responsiveness during authoring. The sole warning remains PettingZoo's advisory about numbered agent names.

Commands included:

```powershell
.\.venv\Scripts\python.exe -m cincog propose --prompt-file examples/c2/stochastic-request.txt --output runs/user-trial-003.plan.json
.\.venv\Scripts\python.exe -m pytest -q --junitxml=runs/validation-003/pytest.xml
.\.venv\Scripts\python.exe scripts/check_c2_reference.py
openclaw mcp doctor cincog --probe
git diff --check
```

The initial restricted-process MCP test stalled before establishing the local subprocess channel. Its exact test processes were identified and stopped; the same tests passed with normal local process access. A first MCP test expected structuredContent, whereas this SDK returned valid JSON TextContent; the client/test was corrected to accept both valid response representations. No runtime acceptance requirement was skipped.

`runs/validation-003/source-before-tests.json`, `pytest.xml` and `report.json` record the final tested dirty-source identity and results. `live-audit.json` records independently checkable live artifact counts/hashes. The batch itself retains its execution-time source/configuration/model identities. Final documentation, root exports and optional dependency-version provenance were completed after the live run; no claim is made that its original source identity equals the final repository snapshot.

## Limits and handoff

The compiler handles the registered count-gap C2 case and its exposed parameters, not arbitrary natural-language mechanisms. Participant calls use Ollama's native HTTP API; MCP controls the experiment workflow. Arbitrary participant MCP tool use, hosted provider bindings, UI/charts, full possessions and distributed workers remain future work. Concurrency limits are per batch. Long histories still use memory; encoded events reduce copying but are not a streaming database.

No credentials were copied or exposed. Official OpenAI/Claude setup links and the distinction between account sign-in and direct API access are in the user guide. This local test required no hosted API key and made no paid model calls.
