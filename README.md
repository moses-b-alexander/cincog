# Cincog — Communication IN Coordinated Games

Cincog is a headless Python framework for studying how the information available to each participant changes decisions and outcomes in a shared task. It records what each participant saw and chose, so researchers can inspect a decision or replay it offline.

## Missing Letters (C4)

A host picks a word from a fixed menu and shows a receiver some of its letters. The receiver assigns a probability to every word on the menu. Try the clue BASE from Kev’s separate one-target worked example, then explore the three published studies. [Play Missing Letters](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/) · [Compare checkpoint responses](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/cases.html#bench) · [Methods and evidence](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/methods.html)

The December 1, 2026 panel covers 47 checkpoints and 12 selected targets. For six-letter words, the host showed or hid which pair it had deleted. Showing the rule raised exact recoveries from 76 to 103 across the same 376 checkpoint–target pairs. The two eight-letter studies compared the whole word with its first or last four letters, or with its odd or even letters. The host always identified the retained positions in those studies. Across the panel, 1,551 distinct replies supplied 1,739 scores. [Study design and replay files](examples/c4/README.md)

From a checkout, run `python -I -B examples/c4/2026-12-01/verify.py --replay` to reproduce both published results offline. The [publication index](examples/c4/publication.json) lists their run IDs and evidence files.

## Studies in development

- **C2 · Football coordination.** How does a quarterback act on a coach’s instruction and a defensive cue? The runnable paired-possession study varies the defensive appearance shown to the quarterback while keeping the same rosters and random draws for each play. Design work continues on how to test communication between roles. [Football case](docs/cases/c2.md) · [Run the paired study](docs/registered-studies.md)
- **C3 · Software maintenance and accountability.** Two contributors work on overlapping changes to one codebase. How should an evaluator credit shared work and assess the release they deliver together? A three-sprint cooperative pilot exercised handoffs and shared credit. The workload, incentives and evaluation criteria for a comparative study are still in design. [Software case](docs/cases/c3.md) · [Pilot record](docs/research/c3-pilot-summary.md)

## Run the framework locally

**Cincog 0.1** runs researcher-authored coordination experiments from a local JSON registry. Install the `cincog_framework_lab` wheel from the [repository release](https://github.com/moses-b-alexander/cincog/releases/tag/v0.1.0), or run `python -m pip install ./prototypes/framework_lab` from a checkout. The following commands run and replay the release’s built-in C4 fixture and run the built-in C2 fixture.

```console
python -m studies.c4 preview
python -m studies.c4 run --output words.json
python -m studies.c4 replay words.json
python -m studies.c2
```

See the [registry and author guide](docs/registered-studies.md) and the [independently installable peer-forecast experiment](examples/registered-forecast). Both built-in studies default to deterministic fixtures. The root `cincog` project and the [earlier JSON prototype](examples/json_agents/README.md) retain their historical entry points.

The root Python runtime supports configurable actors, phase cycles, communication channels, scoped observations, rewards, branching and JSON/JSONL tracking. Its C2 binding lives in `src/cincog/c2.py`. A separate number-relay example uses the same API and runs without a model account. [Runtime guide](docs/runtime.md) · [Number-relay example](examples/relay.py)

To run the relay, use `python examples/relay.py --output runs/relay-demo`.

## Run your own local-agent experiment

Plaintext authoring, sampled C2 yardage, multi-cycle runs, bounded batches and a custom MCP server are implemented. The [local experiment guide](docs/local-experiments.md) includes the exact commands, Python API, sampling formula, OpenClaw setup and saved test results.

```powershell
.\.venv\Scripts\python.exe -m cincog propose --prompt-file examples/c2/rolling-request.txt --output runs/my-plan.json
.\.venv\Scripts\python.exe -m cincog validate runs/my-plan.json
.\.venv\Scripts\python.exe -m cincog execute runs/my-plan.json --output runs/my-results
```

A ready-to-edit no-cap plan is in `examples/c2/rolling-plan.json`. The older `stochastic-plan.json` preserves the finite two-cycle test.

Every participant decision uses local Ollama. The tested plan completed two runs of two plays: 28 participant calls, no repairs or failures. OpenClaw's `cincog` MCP connection was registered and probed successfully. The deterministic fixture below remains a separate regression/reference case.

## Watch experiments in your browser

```powershell
.\.venv\Scripts\python.exe -m cincog track --root runs --port 8765
```

Open [the local tracker](http://127.0.0.1:8765). Separate tabs follow simultaneous experiment configurations and repeated batches, identified by UUID. Inspect phase counts, individual calls and exact model context/replies, message delivery, run progress and sampled outcomes; export the selected history as JSON. Refreshing the page makes no model calls. **Delete** beside Export permanently removes the selected experiment’s saved run files after two confirmations: Keep/Delete, then “Yes, I’m sure.” Other experiments stay intact. Active or unknown batches must finish or be cancelled first. Saved histories remain marked completed. See [the tracker guide and OpenClaw connection steps](docs/tracker.md).

Runs and cycles display from **1**. The **Post-experiment** tab compares reporting claims with recorded outcomes and signed rewards in the same row. Saved paired comparison bundles have reference/alternative shading and explicit intervention labels. The 28-call Ollama batch itself contains two replicas of one condition; the earlier C2 counterfactual masked QB's defensive appearance and did not remove a QB report. See [model selection and interpretation](docs/model-controls.md) and [cloud options near $40/month](docs/cloud-options.md).

The saved two-replica, two-cycle test produced **28 decisions: 8 advise, 8 commit, 4 choose, 0 resolve, 8 report**. There were 12 applied actions and 20 messages. All 20 messages were delivered; 16 entered later current observations. The four final reports arrived after the last head-coach decision. The [28-call enumeration](docs/participant-calls.md) lists each decision, actual action and message.

## Experiment relationships and stopping

The **Agents & channels** view shows the selected experiment. Click the **top-left Cincog logo** for framework workflow, MCP, model and JSON guidance. Participant labels stay neutral; colors identify conditions, quantity cells receive subtle emphasis, and recorded QB deviations receive a “Changed instruction” badge. The [C2 UML diagram](docs/c2-channels.puml) describes these channels:

```mermaid
flowchart TB
    OHC[Offensive head coach] -->|"Advice · before commit"| OC[Offensive coordinator]
    OC -->|"Report · after report"| OHC
    OC -->|"Instruction · before choose"| QB[Quarterback]
    DHC[Defensive head coach] -->|"Advice · before commit"| DC[Defensive coordinator]
    DC -->|"Report · after report"| DHC
```

```python
from cincog import TerminalCondition, UIOptions
from cincog.c2 import StochasticC2World

world = StochasticC2World(
    terminal=TerminalCondition.rolling_sum_below("yards", window=4, threshold=10),
    ui=UIOptions(float_precision=3),  # decimal places; exact records unchanged
)
```

The new C2 default checks after the fourth complete play, then after each full play including reports and cycle rewards. It stops at a strict sum below 10, with **no cycle cap**. Manual cancellation remains available. `TerminalCondition.after_cycles(n)` gives a fixed horizon; explicit `.never()` warns and requires manual cancellation. Every new `ExperimentSpec` requires a terminal condition. Historical finite records/plans keep their original meaning.

Tracker-wide display default: `create_server(root, float_precision=3)` or `--float-precision 3`; an experiment's `UIOptions` takes precedence. Messages and exports retain exact values. [History, storage alternatives and retention review](docs/storage-and-history.md) explains why SQLite plus compressed evidence is the preferred next step; evidence files are retained.

## Current MCP and agent boundaries

```mermaid
flowchart TD
    User["Researcher: plaintext or Python"] --> Controller["Controller agent / OpenClaw"]
    User --> API["Python authoring and batch API"]
    Controller --> MCP["Custom MCP server · local stdio"]
    MCP --> Tools["experiment_schema · experiment_propose<br/>experiment_validate · experiment_freeze<br/>experiment_start · experiment_status<br/>experiment_cancel · reward_preview"]
    Tools --> API
    API --> Author["Ollama plan author · separate calls"]
    API --> Runs["UUID batch → isolated run workers"]
    Runs --> Runtime["Phase cycle: advise → commit → choose → resolve → report"]
    Runtime <-->|"Scoped observation / JSON decision"| Ollama["Local Ollama participant adapter"]
    Ollama --- OHC["O_HC: o_advice → OC"]
    Ollama --- DHC["D_HC: d_advice → DC"]
    Ollama --- OC["OC: commit_offense<br/>oc_qb → QB · o_report → O_HC"]
    Ollama --- DC["DC: commit_defense<br/>d_report → D_HC"]
    Ollama --- QB["QB: choose_actual"]
    Runtime --> Delivery["Communication delivery<br/>before commit / before choose / after report"]
    Runtime --> Compute["Resolve: sample yardage once<br/>evaluate rewards / deliver feedback"]
    Runtime --> Records["JSONL events · status · traces · UUIDs"]
    Runs --> Records
    Records --> Browser["Local browser tracker<br/>experiment tabs / call inspector / JSON export"]
```

**The eight MCP tools belong to the controller.** Participant actions and communications are currently validated JSON capabilities, not MCP calls. Resolve is computation with zero participant model calls. Participant MCP tool access remains a future adapter. The capability map above is C2-specific; the batch/runtime/tracker also accept other Python cases. [Editable PlantUML](docs/architecture.puml) and [the tracker guide](docs/tracker.md) document the same boundary.

## Run the fixture

Tested with Python 3.12.7. From PowerShell in this repository:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[c2,agents,mcp,test]"
$fixture = .\.venv\Scripts\python.exe -m cincog run-c2 --output runs/c2-demo | ConvertFrom-Json
.\.venv\Scripts\python.exe -m cincog rescore $fixture.output --evaluator positive_play
.\.venv\Scripts\python.exe -m pytest -q
```

The project environment already created during implementation can be reused; do not recreate it just to run the example. Core execution uses the standard library; C2 dependencies are pinned in the optional `c2` extra in `pyproject.toml`. Output paths are reusable collections: each batch gets `batch-<UUID>`, each replica gets its own UUID, and each comparison export gets `comparison-<UUID>`. Use the returned path for inspection or rescoring. Existing exports are preserved; directory UUIDs do not change seeds.

Expected reference: QB chooses deep, **−4 yards**. Masked: QB chooses short, **+6 yards**. Masked minus reference returns are **(10, 10, 10, −10, −10)** in role order O_HC, OC, QB, D_HC, DC. Positive-play rescoring produces **(1, 1, 1, −1, −1)** without rerunning policies or changing the recorded yards/rewards.

The headless command also accepts the supplied JSON fixture explicitly:

```powershell
.\.venv\Scripts\python.exe -m cincog run-c2 --fixture examples/c2/single-play-fixture.json --output runs/c2-explicit
```

The C2 convenience API still supports only that exact fixture; other cases use the generic API. Changes to its game settings are rejected; the proposed full-possession game is not implemented.

## Python and phase breakpoints

```python
from cincog.c2 import C2Run, compare_fixture, rescore_export

comparison = compare_fixture()
print(comparison.summary())
bundle = comparison.export("runs/c2-python")
assessment_path = rescore_export(bundle, evaluator="positive_play")

prefix = C2Run()
point = prefix.advance(until="choose")
# Researcher inspection: both commitments exist; OC instruction is still pending.
# The checkpoint precedes choose-entry delivery and the QB invocation.
print(point.inspect()["world"]["phase"])

reference = C2Run.restore(point, condition="reference").finish()
masked = C2Run.restore(point, condition="masked", mask_appearance=True).finish()
```

| Phase | Participants | Policy decisions |
|---|---|---:|
| advise | Offensive/defensive head coach (O_HC, D_HC) | 2 |
| commit | Offensive/defensive coordinator (OC, DC) | 2 |
| choose | Quarterback (QB) | 1 |
| resolve | Game mechanics | 0 |
| report | OC and DC | 2 |

Each reconstructed full trajectory has seven decisions. A paired comparison actually invokes ten: four shared prefix decisions plus three in each continuation. These are one deterministic fixture and its continuations, not independent population samples.

## Communications before and after phases

```python
from cincog import CommunicationRule, BeforePhase, AfterPhase

instruction = CommunicationRule(
    at=BeforePhase("choose"), channels=("oc_qb",), mode="deliver_pending"
)
reports = CommunicationRule(
    at=AfterPhase("report"), channels=("o_report", "d_report")
)
```

These rules deliver messages already authored by policy decisions and add no calls. The C2 runtime binds advice before commit, the OC instruction before choose, and coordinator reports after report. Emission, addressed delivery, and inclusion in actual policy input are recorded separately; other cases choose their own phase bindings. Final HC reports are delivered but never included in a subsequent HC decision in this fixture.

`mode="request"` would ask an actor to author a new message, adding a bounded decision; it is explicitly rejected in this first implementation. Changing the fixture's delivery schedule is also rejected. See `docs/proposals/004-phase-communication-and-first-runtime.md` for the extension boundary.

## Records and custom assessment

An export contains `manifest.json`, `configuration.json`, `checkpoint.json`, `comparison.json`, and a JSON trace plus JSONL event ledger per condition. The manifest hashes each file. Traces contain scoped policy initialization and actual inputs, source Action/Communication identities, delivery references, outcomes/rewards/feedback, branch ancestry, evaluator identity and source/dependency provenance. Researcher exports include privileged world facts; these bundles are not actor-scoped public views.

`rescore` verifies the saved trace hashes and creates a separate assessment file. It never changes the trace files. Python callers can provide a small measurement evaluator:

```python
from cincog import Evaluator, rescore_export

def scaled_yards(measurement, parameters):
    y = measurement["yards"] * parameters["scale"]
    return {"O_HC": y, "OC": y, "QB": y, "D_HC": -y, "DC": -y}

criterion = Evaluator("scaled_yards", "1", scaled_yards, {"scale": 2})
rescore_export(bundle, evaluator=criterion)
```

Evaluator identity includes version, parameters and callable source hash when inspectable; a custom closure's hidden state is not automatically serialized. This changes the assessment, not historical reward feedback or policy objectives.

## PettingZoo compatibility

`cincog.c2.C2AECEnv` (also available as `cincog.pettingzoo.C2AECEnv`) exposes the same mechanics through AEC. Its required `step()` is confined to that adapter; the application API advances by phase. Observations are role-scoped JSON encoded as a padded byte array; `decode_observation()` restores the dictionary. Actions use `[choice, text_length, 512 Unicode codepoints]`; `encode_action()` creates them. Optional AEC reset metadata does not change the fixed fixture. No rendering resources are opened.

The tests run the official pinned PettingZoo API check plus the C2 behavioral checks. PettingZoo emits an advisory naming warning because the specified role names are preserved.

The broader `Study` interface, hosted-provider adapters and intra-phase ticks remain proposals. Local Ollama, bounded prompt authoring, custom MCP, batches, fixed phase cycles and the local batch tracker are implemented; see [the runtime contract](docs/runtime.md) for checkpoint compatibility, provenance limits and case extension methods.

## Developer handoff

Open this repository in VS Code and use **Claude Code: Open**, then ask it to read `HANDOFF.md` before continuing development.

An existing Claude Code CLI can also be opened from this repository. `CLAUDE.md`, `AGENTS.md`, and `HANDOFF.md` provide the shared context; no project-specific launcher is needed. Use your existing sign-in and keep credentials outside this repository.

## Project map

- `AGENTS.md`: shared working rules.
- `CLAUDE.md`: Claude Code entry point.
- `HANDOFF.md`: current assignment.
- `docs/design.md`: framework boundaries.
- `docs/cases/c2.md`: precise reference environment and proposed possession defaults.
- [C3 design](docs/cases/c3.md) and [pilot summary](docs/research/c3-pilot-summary.md) cover the continuing software project.
- [Missing Letters](examples/c4/README.md) includes the December 1 protocol, checksums and offline replay.
- `docs/tasks/001-c2-branching.md`: first implementation contract and reporting sections.
- `docs/workflow.md`: designer/implementer/reviewer handoff.
- `examples/c2/`: exact fixture and proposed full-game data.

## Existing validation

```text
python scripts/check_c2_reference.py
```

This separate command validates example-data coverage and arithmetic only. Runtime/API verification is performed by the pytest command above; the task report records its evidence.

Keep `runs/` for experiment bundles and their provenance. Temporary test output and browser screenshots belong in `.pytest_cache/`; tracker service logs belong in `.cache/cincog/`. Task 010 removed superseded validation files and duplicate exports while preserving the complete local experiments. See [the cleanup report](docs/tasks/010-cleanup-and-cloud-sizing.md).

Local work does not require GitHub access. The configured remote can be used later for authorized pushes and pull requests; local setup does not verify remote authentication or repository permissions.
