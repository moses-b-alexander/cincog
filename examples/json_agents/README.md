# Python JSON action protocol

This November C2/C4 fixture is retained on `main` for replay and proof checks. Python hosts the model interface and game, LangGraph permits one retry, and Nagini checks two deterministic arithmetic kernels offline. Its entry point is `python -m examples.json_agents.study`. For the published Missing Letters panel and Kev worked example, use the [December reproduction guide](../c4/2026-12-01/README.md).

Every participant reply is one JSON object containing both `action` and `args`. C4 senders and receivers use the same single allowed operation:

```json
{"action":"choose_word","args":{"word":"firewood"}}
```

The C2 quarterback selects one operation on each play:

```json
{"action":"move_person","args":{"from_cell":0,"to_cell":4}}
```

```json
{"action":"do_nothing","args":{}}
```

The no-op consumes one decision, preserves the committed formation and resolves a play. A missing or invalid response never selects it. In free play any admitted legal action stands. In calibration, the recorded assigned target is measured separately.

## Run and inspect

Use Python 3.12 from the repository root. The checkout contains the spatial world source. The optional dependencies supply the game libraries. Live inference requires the five local Ollama model digests and templates pinned in `examples/c4/plan.json`.

```powershell
python -m pip install -e '.[c2,agents]' -r examples/json_agents/requirements.txt
python -m examples.json_agents.acceptance
python -m examples.json_agents.study run --output .cache/my-json-run
python -m examples.json_agents.study check --output .cache/my-json-run
```

The shipped [experiment spec](spec.json) fixes the formations and objectives. To change a supported formation or C2 horizon, supply `--spec PATH` to both commands and choose a fresh output directory. The five repetitions per model use fixed seed schedules. Each repetition includes an assigned word, a free C4 sender and three receiver views, an assigned QB action on a separate fixture, and a complete four-play QB episode when every decision succeeds. The defense and offense recommit their fixed personnel each play. The other four roles are scripted. The QB observes its offense, the defensive appearance, play number, and last three public yardages.

To replay the published run without an Ollama service, use the bundled [25 original records](evidence/records.zip). The check writes a fresh summary in the extraction directory.

```powershell
Expand-Archive -LiteralPath examples/json_agents/evidence/records.zip -DestinationPath .cache/published-json-run
python -m examples.json_agents.study check --output .cache/published-json-run
```

Each trial file contains the validated spec, source fingerprints, exact model request and raw HTTP response for each attempt, typed command or rejection, issued decision identity, physical outcomes and objective measurements. Synchronous request correlation is local to the issued call. A consumed QB phase cannot apply the same pending decision again. The runner resumes complete files and cross-checks them by rebuilding their requests and rerunning the domain logic without inference. Use a single writer per output directory. A service failure or retry exhaustion can leave the episode incomplete; its objective is then null.

The state-specific QB JSON schema includes the occupied sources and legal destinations for each. The host repeats the strict checks, rejects duplicate keys and numeric coercions, and checks the current world before applying a move. The render and admission entry points live in [engine.py](engine.py) and [contracts.py](contracts.py). [cases.py](cases.py) owns what the QB sees, physical effects and scoring. The [test and proof report](../../docs/tasks/029-json-agent-contracts.md) lists what each layer guarantees.

## Verification

```powershell
python -m examples.json_agents.verify --cache C:/Users/rudig/Documents/py/cincog/.cache --output .cache/task029/proofs
```

The verifier command uses the existing study-local Nagini and Java toolchains. The ordinary game runner needs neither installed. For reproducibility on this study machine, the local Python environments and exact commands are listed in the report.
