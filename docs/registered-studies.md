# Running and authoring studies in Cincog 0.1

Install the `cincog_framework_lab-0.1.0-py3-none-any.whl` asset from the repository release into a Python 3.10+ environment. The wheel has no runtime dependencies. From a source checkout, `python -m pip install ./prototypes/framework_lab` installs the same project. The separate root-level `cincog` package contains the earlier runtime.

```console
python -m studies.c2 preview
python -m studies.c2 run --output football.json
python -m studies.c2 replay football.json
python -m studies.c4 preview
python -m studies.c4
```

The last command runs the built-in fixture and prints its new record path. Both defaults run entirely offline. Each summary shows the numerator, observed and planned denominators, missing count and computed value. A zero observed denominator gives a JSON null value. Follow a trial ID into `trials` to inspect measurements, decision IDs, role-visible requests, raw responses, action admissions and the resulting state. The complete plan is in `config`. These files can contain hidden experimental state and model outputs.

The December Missing Letters publication has its own frozen collector, schedule and replay archive. Use the [Missing Letters guide](../examples/c4/README.md) to reproduce the published panel.

## Configure an experiment

Copy the packaged JSON registry into your working directory to edit it.

```console
python -c "from importlib.resources import files; from pathlib import Path; Path('registry.json').write_bytes(files('framework_lab').joinpath('study_registry.json').read_bytes())"
python -m studies.c4 preview --registry registry.json
python -m studies.c4 run --registry registry.json --output words.json
python -m studies.c4 replay words.json
```

The `studies` object maps each name to its trusted importable workflow, version, default parameters, list of assignment overrides, and participant configuration. You can set `CINCOG_REGISTRY` to select a local file. An assignment replaces named parameters at the top level. Each assignment resolves the actual study settings, private state description, objectives, role-visible example requests and legal actions, intervention arms, participant streams, selection rules and seeds. A preview runs the author's configuration functions and contacts no participant. Later turns may depend on earlier choices. Their actual requests appear in the run record.

C2 pairs two possessions with the same actual rosters, play shocks and base participant seed. Change `alternate_appearance` to vary only the QB's displayed defense. Set assignment-level `seed` or `shocks` explicitly to vary the environment. The metric counts overlapping four-play windows within a completed possession and uses the possession as the unit of comparison. A stopped possession has a missing score. The C4 registry fixture asks A once, then gives fresh receiver instances the same ordered bank and one of four delivery conditions. `elide_first` delivers the last four letters, `elide_second` the first four, and `alternating` delivers positions 1, 3, 5 and 7. `parameters.word_bank`, `arms` and `instruction` are editable. The registered default includes all four delivery conditions. The historical three-arm API and its archived prompts remain available.

`provider` sets the default participant. `agents` can replace its entire configuration for an individual role. Merge this object into the C4 registry entry to give C a local native decision model and keep A scripted.

```json
{
  "agents": {
    "C": {"kind": "systemone", "model": "kev:0.8b-q8_0", "selection": "sample", "seed": 61101}
  }
}
```

| Provider kind | Configuration and evidence |
|---|---|
| `first_legal` | Uses the first advertised form and its first allowed values. A host legality check can still veto it. |
| `callable` | A trusted `factory` in the workflow module takes an integer `seed` and returns a participant taking a public request. Cincog records its raw text, a marker for a non-text return, or a failure. External services wrapped by author code own their additional transport evidence. |
| `ollama_chat` | Takes local `model`, `temperature` and `seed`. Sends the closed action schema to the loopback chat endpoint, with an 8,192-token context and a 128-token output limit. Saves the sent body and transport reply. |
| `systemone` | Takes local `model`, `selection` of `argmax` or `sample`, and `seed`. Saves the native distribution, selection and service evidence. |
| `next_token` | Takes llama.cpp `model` alias, local `port`, selection, seed, `codebook` and `prompt_edits`. Saves the full readout and mass on the offered codes. The conditional action distribution and a System One model's native distribution have different interpretations. |

The resolved provider seed advances by assignment index. Each declared stream starts a separate participant instance with the same role seed for that assignment. Stateful author participants should keep state inside the returned instance. The study declares the assignment schedule. Repetition alone supplies no independent stimuli.

In a registered run, native and next-token distributions are in the role’s receipts alongside its selected action. The historical `cincog-lab show` command ranks finite-choice lab records. Use the registered study’s `replay` command for registry-format records.

## Register a workflow

The [two-forecaster example](../examples/registered-forecast/studies/peer_forecast.py) is an independent Python distribution. It asks whether showing a colleague's forecast changes both agreement and predictive accuracy. From the source root, with the framework already installed, run:

```console
python -m pip install --no-deps ./examples/registered-forecast
python -m studies.peer_forecast preview --registry examples/registered-forecast/registry.json
python -m studies.peer_forecast run --registry examples/registered-forecast/registry.json --output peer.json
python -m studies.peer_forecast replay peer.json
```

In the two supplied vignettes the first forecaster gives 75% and 25%, respectively. The second gives 25% and 75% when blind and copies the first forecast when shown advice. Against outcomes 0 and 1, mean Brier loss rises from 0.0625 to 0.5625 while mean distance between forecasts falls from 0.50 to zero. Both differences use two complete pairs. This demonstrates the measurement on a scripted copying rule.

For a new study, copy [the example project](../examples/registered-forecast). Give it a unique `[project].name` in `pyproject.toml` so both distributions can be installed together. Rename the Python module, the key and workflow path in the registry, and the name passed to `framework_lab.study.main("your_name")`. Keep `studies` a namespace directory with no `studies/__init__.py`. Implement the four functions below.

| Function | Author's responsibility |
|---|---|
| `resolve(parameters)` | Apply defaults and validate experiment parameters. Return detached JSON settings sufficient to repeat the assignment. |
| `describe(settings)` | Return JSON descriptions of `state`, `roles`, `interventions` and `outcome`. Build the preview's role requests with the same decision builders used in the run. Optional `streams` maps a private condition name to roles that need fresh participants. The default is one shared stream. |
| `run(session, settings)` | Own state, turn order, information delivery and effects. Ask using `Session.ask` or bind an effect with `Session.perform`. Use `with session.stream(name)` for independent condition participants. Return JSON results, including missing outcomes. |
| `measure(result, settings)` | Return named metrics with `numerator`, `observed` and `planned` for this assignment. For paired contrasts, count an observation only when both arms contribute. The runner sums these quantities before division. |

The framework validates declared provider settings, roles and streams, strict JSON commands against the **actual** offered forms, private legality predicates, retry limits and metric counts. The author owns whether a description matches a dynamic workflow, whether a private observation leaks, and whether a metric answers the research question. Use a hidden-state variation in tests and check the public requests directly. Runtime replay re-executes the installed trusted study on saved raw evidence and compares decisions, effects, measurements and summary. A researcher changing only a reported number should see replay fail.

For a blinding check, hold the public signal fixed and flip a private outcome. Compare the recorded `trials[].decisions[].attempts[].request` and corresponding participant receipts across runs. In review, a deliberately leaking experiment still replayed and had a clean preview. The leak appeared in its actual requests. Report a scheduled outcome that failed as planned but unobserved. If a metric does not apply to an assignment, omit it for that assignment. Only scheduled contributions enter that metric’s denominator.

Replay uses the embedded registry entry and the installed study module. It checks the normalized source digest of that module. Install the matching framework version and author dependencies to repeat the workflow. The digest covers the entry module; an author using helper packages must also pin those dependencies. Replay checks internal consistency. A party able to rewrite the entire record can construct different consistent evidence. Keep original run files when provenance matters.
