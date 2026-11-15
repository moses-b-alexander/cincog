# Live experiment tracker

From the repository, run:

```powershell
.\.venv\Scripts\python.exe -m cincog track --root runs --port 8765
```

Open [the local tracker](http://127.0.0.1:8765). Leave that command running while inspecting experiments. In Python, `from cincog.tracker import serve; serve("runs", port=8765)` starts the same server. The server uses only the standard library and binds to loopback. Mutations require a same-origin request and a per-server token; GET endpoints never delete records.

The tracker discovers batch and comparison manifests recursively and refreshes every two seconds. A batch tab represents one experiment configuration; a comparison tab contains its reference/alternative continuations. A name can repeat: the UUID distinguishes it. Replicas appear within the selected batch tab. Runs and cycles display from 1; old zero-based records are normalized for display without being rewritten. Seeds retain their original zero-based derivation index. Completed records remain visibly completed while the tracker watches for new work.

## What you can inspect

- **Overview:** independent runs, completed cycles, participant decisions, delivered messages, phase/actor/output breakdowns, progress, and observed C2 yardage by cycle.
- **Post-experiment:** available once the batch finishes and all replicas of the selected experiment complete, even if another configuration failed. Reporting messages appear beside claimed yardage, recorded yardage, the speaker's signed reward and source-event identities. Checks distinguish rounding matches, mismatches, absent claims, ambiguity and missing evidence. Explicit references to a different numbered play or cycle are left ungraded. Six explicit yardage reports in the saved Ollama batch match after rounding; two contain no number. Qualitative explanations remain unaudited. Reference/alternative comparison rows use light blue/amber shading; ordinary replicas stay neutral.
- **Participant calls:** filter by phase or actor; inspect the actual observation, delivery references, exact provider request, visible response, usage, retries, and committed actions. Request elapsed includes waiting for the shared Ollama slot.
- **Messages:** sender, recipient, channel, exact content, delivery boundary and subsequent current-observation inclusion count. A delivery is not proof of attention or a changed belief. Prior messages retained in model conversation history are inspectable in each exact request and are not included in the current-observation counter.
- **Agents & channels:** the selected experiment’s participants, explicit hierarchy when declared, addressed channels and delivery boundaries. Generic cases show their own graph. The capability legend is secondary.
- **Top-left Cincog logo:** workflow and global framework documentation, controller tools, model configuration and JSON/history explanations.
- **Export data:** the selected experiment's full indexed call ledger, messages, outcomes, counts, configuration and run statuses. Exact raw event journals and signed rewards remain in the run directory. This is an inspection export, not a replacement for the hashed run evidence.

Browser lists show the final 500 calls/messages/outcomes in replica/event order, not wall-clock order across concurrent runs; totals cover all loaded events and export includes the full indexed history. Journals are read incrementally in chunks up to 32 MB per refresh and cached in memory. This is a local tracker, not a database-backed service for unlimited histories. A partial trailing journal line waits for completion; corrupt records are shown as warnings. A dead coordinator marks unfinished runs interrupted. Legacy records with no process identity show unknown liveness. Process checks are best effort; reused operating-system process IDs can make stale workers ambiguous.

On connection loss the page preserves the last view and shows a stale warning. Pause refresh pauses browser reads, not experiments. Closing the browser does not stop experiments. The browser offers permanent deletion of saved experiment files after two confirmations; Python/CLI/MCP remain the execution and cancellation interface. It tracks `run_batch`/`execute_plan` histories and hash-verified `Comparison.export` bundles, including known legacy layouts. Paired comparisons count shared-prefix calls once in totals; both trajectory rows remain inspectable. For example, the C2 fixture has 10 actual decisions across 14 trajectory rows, from one shared root history.

The view is for the researcher and includes private policy context. It is not an agent observation API or a public hosted dashboard. No external web assets or analytics are loaded.

## Reusable output locations

```text
runs/my-results/
  batch-<batch UUID>/
    batch.json
    plan.json
    count_normal-00001-<run UUID>/
      configuration.json
      events.jsonl
      progress.json
      status.json
      trace.json
  batch-<another UUID>/
    ...
```

`execute_plan(..., output="runs/my-results")` and `run_batch(..., output="runs/my-results")` return `BatchResult.directory`, the actual UUID batch path. Seeds still derive from the experiment name, replica index and master seed. Directory identity changes without changing random draws. An MCP job has its own UUID plus the batch/run identities; `experiment_status` returns the actual manifest path. Old direct batch layouts remain supported.

`Comparison.export("runs/c2-demo")` similarly returns a new `comparison-<UUID>` directory. Pass that returned directory to `rescore_export`; the collection itself is not a specific bundle. Existing files are neither moved nor overwritten.

## Current integration

New QB decisions use `choose_actual` with `actual_id` (`deep`/`short`). Raw historical `choose_variant` records remain unchanged and receive an explanatory note in the inspector. The controller's generic `reward_preview` accepts a mean/normal parameters and optional actor weights, returning a sampled measurement separately from rewards; it no longer takes C2 allocation arguments. See [model controls](model-controls.md) for exact controller, author and participant settings.

The saved 28-call batch is one condition with two replicas; it is not a control/treatment contrast. The older `c2-generalized` reference/masked pair hides defensive appearance from QB before choose. QB has no reporting channel in either branch. No QB-report-omission experiment was run.

Hypotheses are explicit optional metadata. Generic `Comparison(..., hypotheses={"null": "...", "alternative": "..."})` and C2 `compare_fixture(hypotheses=...)` record the two statements. JSON experiment definitions may also include this `hypotheses` object, including through plaintext authoring. Statements alone do not create arms or execute statistical tests. Existing records are not retroactively assigned H0/H1. Colors identify declared reference/alternative conditions, not accepted hypotheses.

See the [README flowchart](../README.md#current-mcp-and-agent-boundaries) and [editable PlantUML diagram](architecture.puml). The eight controller MCP tools are currently distinct from the participant decision protocol. Participants use local Ollama's native JSON interface and return phase-scoped actions/communications. They do not receive the controller's start/cancel/preview tools. Tool-calling participant adapters are still future work.

## Connecting an OpenClaw controller

The local `cincog` MCP server has already been registered and probed in OpenClaw. Check it with `openclaw mcp doctor cincog --probe`. That connection shares experiment controls and records, not this desktop conversation.

To use a Codex-powered controller in the installed OpenClaw 2026.6.1:

```powershell
openclaw models auth login --provider openai
```

Complete the interactive sign-in. `--device-code` is available if preferred. Omit `--set-default` to retain your existing default. Then, in an OpenClaw conversation:

```text
/codex status
/codex models
```

Choose an available `openai/*` entry from that catalog with `/model <entry>`, then bind the project:

```text
/codex bind --cwd C:\Users\rudig\Documents\py\cincog
/status
```

The expected active runtime is `OpenAI Codex`. OpenClaw normally isolates Codex account and thread storage per agent. The existing desktop ChatGPT sign-in therefore does not prove this OpenClaw runtime is signed in, and this exact chat is not automatically transferred. `/codex threads` and `/codex resume <thread-id>` work for threads visible to that runtime; otherwise start with the project handoff below.

Suggested first request:

> Read HANDOFF.md and docs/tracker.md in this project. Use the existing cincog MCP tools. Inspect completed job eb5e5a7aafd44500b5815e4b80abb86b and explain its phase calls. For a new experiment, validate the plan and use a fresh UUID batch under the existing output root. Keep participant agents on local Ollama unless I change the plan.

These commands were checked against the installed OpenClaw documentation and CLI help. We have not signed into OpenClaw's isolated Codex account, changed your default, or verified this desktop conversation is visible there. Relevant installed references: `docs/plugins/codex-harness.md`, `docs/plugins/codex-harness-reference.md`, `docs/providers/openai.md` under the OpenClaw installation.

## Display and stopping

Default precision is three decimal places. Python `serve("runs", float_precision=3)` / `create_server` or CLI `--float-precision 3` sets the fallback; per-experiment `UIOptions(float_precision=...)` takes precedence. Exact exports, source messages and numeric-audit precision are unchanged. Participant text stays neutral, conditions use two colors, quantities receive subtle emphasis and a recorded recommendation/action difference produces a labeled badge.

Overview shows the terminal rule and per-run evidence. Rolling conditions have no total-call estimate or hidden cap. Before the full measurement window is available, the check is labeled warmup. Stopping is evaluated after a complete cycle using full precision; a displayed rounded total can equal the threshold even when the exact value is below it. `never` displays a prominent warning. Historical finite runs keep their original cycle counts.

## Permanently delete an experiment

Delete beside Export first asks Keep/Delete. Choosing Delete previews the saved file scope without removing anything, then opens a separate “Are you sure?” dialog. Only **Yes, I’m sure — delete permanently** removes files. Either Keep button cancels. There is no undo for new deletions.

Only the selected experiment's run folders are removed from a shared batch; other experiments and the shared authoring plan remain. The batch index updates to match the remaining runs. Deleting its last experiment removes run data and batch-local authoring files, retaining only a small deleted-status receipt. Parent job/control records remain outside that run-data scope. A comparison is deleted as a complete bundle, including both branches and checkpoint.

A running batch or one whose liveness is unknown cannot be deleted. The last experiment also waits for any live direct Python/CLI coordinator or managed job to finish writing its authoring plan. The second confirmation expires after five minutes and is rejected if the manifest or file inventory changes. Unsafe paths, links/junctions, overlapping directories and nested bundles are rejected. A filesystem failure can leave a partially deleted experiment; the error reports that possibility and requires a fresh preview to retry.

Old view-only deletions appear under **Previously hidden experiments**, where Restore or permanent Delete is available. Existing source records are never silently converted into permanent deletion.

The new C2 rule uses `window=4`, threshold 10, with no cycle cap. For any rolling `window=n`, plays 1 through n−1 are recorded as warmup. The first comparison uses plays 1 through n immediately after play n completes; there is no second buffer period. Exact equality continues. Historical saved records and explicitly specified windows are unchanged.
