# Task 035 — Score finite tool decisions and filter the displayed choices

The design chat owns this feature on `codex/finite-choice-scoring`. The original release chat owns integration and the November 24 release review. The implementation starts from `6eef73cd97955642de2ef87a2c44e9c2e2db129e`. The working agreement keeps the study packet and raw model receipts private.

## Acceptance

1. A researcher supplies a role-visible spec and finite function tools. The same installed command runs a native System One model or a locally served LLM without writing a participant prompt or generating source code for the game.
2. The researcher can request a ranked count, a cumulative ceiling or a coverage target. The display retains original probabilities, shows omitted mass, and leaves action selection and admission to the study.
3. Both participants score the same 64-way C4 decision. A second spec changes the role and tools. A saved result supports verification and new views with the models disconnected.
4. Previous baseline entry points and archived replay continue to work. Evidence identifies the exact implementation tested.

## Implementation report

Tested feature commit `64572a29f498500f838a5efd25b6bb413d36a7ec`. The [author guide](../../prototypes/framework_lab/framework_lab/objects/AUTHOR.md#score-a-tool-list) includes a complete spec, local model setup and display semantics. The [B example](../../prototypes/framework_lab/examples/elision-choice.json) offers three elision strategies. It exercises one actor decision. Studying communication outcomes requires a workflow that acts on B's choice and obtains C's response.

The shared catalog expands each finite form into legal typed commands in declared order. The local System One adapter uses the model's native menu response. The llama.cpp adapter renders the public decision with a single instruction to choose a code. It verifies the tokenizer mapping at the actual answer position, reads one full pre-sampling vocabulary distribution, saves the absolute code mass, and normalizes the legal codes into the same report format. The default selection is argmax. Seeded sampling uses the full menu. Ranking ties preserve menu order. Changing the display on a saved run preserves its action and effects.

The implementation records an incompatible tokenizer or context separately from a failed response or vetoed command. A failed preflight has zero scoring attempts. Compressed raw next-token responses and the original public spec stay in the local record. Offline replay reconstructs requests, action mappings, probabilities, actions and effects before showing a saved view.

### Installed-wheel demonstration

The local build used the existing Python with setuptools 75.1.0. An initial offline build with the test interpreter failed because that environment lacked setuptools. Building with the already-installed build tools succeeded. From the lab directory, the commands were `python -m pip wheel --no-index --no-deps --no-build-isolation -w <wheel-dir> .`, `python -m venv <clean-env>` and the clean interpreter's `-m pip install --no-index --no-deps <wheel>`. Wheel SHA-256 was `c69ab9fd0f652f426f35e5b3d65531cc9978b1ac394502064df973e0ae890866`. The installed import resolved inside that environment. All 25 packaged Python and author-guide files matched the tested source with line endings normalized.

The CLI ran in a directory outside the source package. The C4 spec came directly from the existing `studies.distribution.decision("fire")` public view and action form. Both participants received the same ordered spec for each comparison. The B run substituted the supplied example file. The per-model checks used the following commands, with unique output filenames for each spec.

```console
cincog-lab score c4-fire.json --llama-model phi4-mini:3.8b --llama-port 59940 --show "show me the top 10 choices" --output c4-fire-phi.json
cincog-lab score c4-fire.json --ollama-s1 kev:0.8b-q8_0 --show "show me the top 10 choices" --output c4-fire-kev.json
cincog-lab score elision-choice.json --llama-model phi4-mini:3.8b --llama-port 59940 --output elision-choice-phi.json
cincog-lab score elision-choice.json --ollama-s1 kev:0.8b-q8_0 --output elision-choice-kev.json
cincog-lab objects C2 --llama-model phi4-mini:3.8b --llama-port 59940 --show "top 2" --output c2-phi.json
```

Each standalone decision was accepted on its first attempt, retained its complete vector and replayed. On C4, Phi's 64 code tokens accounted for 87.73% of the 200,064-token vocabulary's probability mass. Kev returned its native 64-choice distribution. Each participant's displayed conditional probabilities are relative to its offered menu.

| C4 participant | Argmax | Top 10 mass | Up to 60% | Cover 60% |
|---|---|---:|---:|---:|
| Phi-4-mini | fireball (26.88%) | 74.14% | 4 choices, 57.68% | 5 choices, 61.49% |
| Kev | firewood (11.59%) | 46.84% | 18 choices, 58.98% | 19 choices, 60.37% |

B's configured top-two display worked with both providers. Phi selected `first_half` (70.46%) and Kev selected `alternating` (40.91%). A 60% ceiling on the saved Phi result returned zero choices and unit omitted mass. A 60% coverage request returned its leading choice. The optional C2 check accepted and replayed four successive 25-command menus, including integer arguments for `move_person`, through the existing study entry point.

A preliminary live B call gave `first_half` 73.45% with the same visible requests, code IDs and recorded runtime binding. The server reported 158 freshly evaluated prompt tokens in that call and one in the final run. The records establish variation and preserve each readout. Its cause remains undetermined. A threshold changes the display workload. Claims about speed or reasoning depth require separate measurements.

Ran `cincog-lab replay RECORD`, `cincog-lab show RECORD --top-k K`, `--show "show me choices with cumulative up to 60%"` and `--show "cover 60%"` on the four standalone receipts. Selected commands were invariant, the retained probabilities plus omitted mass summed to one within tolerance, and each coverage request included the crossing choice. After stopping the temporary Phi server, replay-backed `show` with socket connections blocked verified all eight decisions in five records with zero connection attempts. The numeric flags also passed an installed-CLI check on Kev's C4 result. Combining a ten-row cap with a 60% coverage target yielded ten rows and `coverage_met: false`. The ignored local evidence directory is `.cache/035-finite-choice/verified-64572a2/outside`. It contains the raw records, inputs and a four-row verification summary with receipt hashes.

### Regression checks

- `python -B -m unittest discover -q` in `prototypes/framework_lab` passed 58 tests, including ten feature regressions.
- `python -B replay_live.py evidence/local-smoke.zip` replayed 60 accepted historical Ollama decisions.
- `python -B qualify.py ../../examples/json_agents/evidence/records.zip` replayed 25 historical trials and 125 decisions per case for each of the three candidates.
- `python -B scripts/check_c2_reference.py` from the repository root (invoked via the relative path from the lab) passed the 54-matchup fixture and arithmetic checks.

## Independent review

The experiment reviewer found that an invalid full-vocabulary total could pass, that the server's effective settings and runtime binding needed verification, and that a count cap could hide a missed coverage target. The release reviewer reproduced trusting an edited probability summary on offline display, an unsupported display phrase, and an uncaught malformed spec. The implementation now verifies the full vocabulary and effective controls, records the runtime identity, exposes `coverage_met`, validates CLI input and replays the stored evidence for a display.

In a second pass, the release reviewer reversed the property order of a compound action in the stored attempt. The display could then attach a verified probability to the wrong action. The fix uses the reconstructed decision to associate labels with commands. On the tested commit, the reviewer independently ran the regression and a separate System One fixture. Both replay and display identified `move(x=1, y=4)` with probability 1 for `option_2`. The reviewer reported no remaining blocking findings.
