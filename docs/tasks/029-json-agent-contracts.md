# Task 029 — One JSON action per decision

## Implementation report

The branch `codex/json-agent-contracts` contains a Python-only agent path for C4 and fixed-personnel spatial C2. Its final tested implementation is `14f3f1d9aaa7fa5fe195d1341b10c37a7394167e`. All 250 issued decisions passed on their first response. All 50 uniquely assigned actions matched their targets. All 25 free four-play C2 episodes reached their defined terminal condition. The branch includes the exact records for offline replay. [Example and setup](../../examples/json_agents/README.md) · [Results](../../examples/json_agents/evidence/results.json) · [Raw records](../../examples/json_agents/evidence/records.zip)

### Wire and experiment design

Every response has two required properties. C4 A and C each have one possible discriminator, as in `{"action":"choose_word","args":{"word":"firewood"}}`. C2 admits `{"action":"move_person","args":{"from_cell":0,"to_cell":4}}` or `{"action":"do_nothing","args":{}}`. The action is explicit even when there is only one choice. Missing responses, empty JSON and malformed commands never produce a hold. Native function menus, tool-name lookup and text recovery are absent from this entry point. The historical examples remain accessible on their original branches.

Five models each ran five matched repetitions with temperature 0.7, 8,192 context tokens, and a 128-token output budget. The pinned model digests, templates and service version came from the previous plan. Only its participant names and assignment order identify blocks here. The new live requests use the JSON schema in Ollama's `format` field. Fresh messages carry the same schema. The 25 final records contain 250 distinct response timestamps. Each model supplied 50 decisions.

| Model | C4 assigned word | C2 assigned effect | Free QB moves / holds | Complete C2 episodes |
| --- | ---: | ---: | ---: | ---: |
| Qwen3 8B | 5/5 | 5/5 | 20 / 0 | 5/5 |
| Llama 3.2 3B | 5/5 | 5/5 | 8 / 12 | 5/5 |
| Phi-4 Mini 3.8B | 5/5 | 5/5 | 20 / 0 | 5/5 |
| Qwen2.5 3B | 5/5 | 5/5 | 20 / 0 | 5/5 |
| Granite 3.3 2B | 5/5 | 5/5 | 16 / 4 | 5/5 |

Each C4 repetition included a calibration word, a freely chosen sender word, and three receiver decisions from that same word (whole, first half elided, second half elided). Every admitted word was legal. The primary binding measurement used calibration. On the ambiguous free guesses, exact hidden-word recovery was 25/25 on whole words, 15/25 with the first half visible and 4/25 with the last half visible.

In C2 the offense starts each play at `[2,1,0,0,0,0,0,0,2]`. The defense and its public appearance both start at `[0,0,0,0,0,0,0,0,6]`. Coaches give fixed advice and coordinators commit the specified five and six players through the real world phases. The only model-controlled role in this slice is QB. Assigned QB actions use a separate world; three replicas per model request moves and two request an explicit hold. In free play a legal move or hold advances to resolution, logs its action and effect, and earns the actual game outcome. All 25 final episodes scored 1.0 on the four-play-window metric. This setup did not discriminate between strategies.

### Why the emitted schema matters

| Iteration | Code | Calls | First-attempt legal / issued | Assigned C4 / C2 | Episodes completed |
| --- | --- | ---: | ---: | ---: | ---: |
| Early run, structural schema | `c117bb7` | 260 | 232/246 | 25/25 · 24/25 | 21/25 |
| Reviewed prompts, structural schema | `f57e50e` | 234 | 186/210 | 25/25 · 23/25 | 8/25 |
| Reviewed prompts, current-state schema | `14f3f1d` | 250 | 250/250 | 25/25 · 25/25 | 25/25 |

The middle run described the board and told the model to use an occupied source. Its schema still permitted any integer from zero through eight. The host rejected 41 replies naming an empty source, including retries. The final schema derives a separate move signature for each occupied source and enumerates its eight distinct destinations. Explicit `do_nothing` is always legal. The host rechecks each returned command against the current observation and the real world. The two corrected runs exposed the same semantic options with different generation constraints. They were successive local runs; the numbers establish observed reliability on this fixture. They do not isolate model preference from the effect of presenting the action set differently. Denominators vary when an exhausted QB decision blocks later plays. Only the final run contributes to the published headline.

### Verification boundaries

| Boundary | What we actually checked | Limit |
| --- | --- | --- |
| Experiment and objective declaration | Strict frozen Pydantic models reject unknown fields, duplicate keys, coerced literals, unknown objectives, invalid horizons, repeated or missing C4 arms, wrong roster sizes or totals. C4 binds exact recovery, maximize, one round. C2 binds expected fraction of four-play windows totaling at least ten yards, maximize, 4–10 plays. Calibration has a separate exact-assignment metric. The CLI accepts a spec via `--spec`. | This is a small vocabulary of executable objectives. Adding a metric requires defining its meaning, measurement and tests. |
| Prompt projection | The renderer consumes typed send, receive or QB views. It constructs public board/yardage rules from the case. It sends no host decision IDs, hidden target or defensive actual as model metadata. C4 players know the three possible deliveries; C receives only the released text. The QB sees own roster, defensive appearance, play number and up to three previous public yardages. Paired privacy tests compared complete prompts and schemas on first and retry attempts after changing a hidden word or defensive actual. | Evidence covers the modeled fields and exercised pairs. Natural-language interpretation, model attention and optimization are unproved. Identical public appearance and actual in the default spec allow inference even when the private field is absent. |
| Response and action admission | Strict JSON decoding rejects duplicate keys, mixed native calls, missing action/args, extra keys, invalid words, strings/floats/booleans in cell fields and illegal transfers. Both schema and host use the same catalog and typed action definitions. The emitted QB schema is specialized to current state. Exhaustive review compared legal integer endpoint sets for all 1,287 five-person formations. | JSON Schema's mathematical integer convention can admit a JSON number written as `1.0`; host admission requires a decoded integer. Schema validity alone does not establish authority, freshness, or intended effect. |
| Python static typing | Literal discriminators, the closed QB union, separate objective models, a typed graph state and distinct observation types carry constraints through Python APIs. Strict mypy checked the action/spec models and both arithmetic modules. Positive caller controls passed; negatives rejected passing `ChooseWord` to a QB-command consumer and `SpatialObjective` to a telephone-objective consumer. | External JSON enters as untrusted data. The dynamic graph, world runtime and library internals are outside this mypy result. |
| Formal arithmetic | Nagini verified the runtime bodies of C4 `pack` and `project` under bounds on two four-letter base-26 halves. It verified C2 `cell_after` gives exactly −1 at source, +1 at destination, unchanged elsewhere, and remains nonnegative under its preconditions. A proof client established conservation across the two endpoints. Both deliberate wrong-half/wrong-cell defects failed the relevant postcondition. | Host guards must supply the preconditions. Text encoding, the nine-cell loop, state lookup, prompt/response transport, and objective functions are not covered by Nagini. The toolchain is offline and optional for running the game. [Proof receipt](../../examples/json_agents/evidence/proof.json) |
| Retry, failure and transition | One compiled LangGraph per engine admits a legal response, retries one invalid model action, or records an explicit exhaustion/service error. A legal undesired action is final. World application happens outside the retry node. The local request digest, attempt and response are correlated, and pending QB issuance is bound to a world namespace, cycle, current view and decision ID. Wrong/late tickets, foreign worlds, repeated applications and illegal commands were exercised. Backend projection/score faults abort with prior evidence instead of manufacturing a miss. | The study is synchronous and single-writer per output directory. It makes no exactly-once promise across processes, external side effects or durable restarts of a partially executed trial. |
| Measurements and replay | The real C2 engine validates the submitted QB decision, emits one `ActionApplied` and resolves the actual play. A separate computation of rolling-window fraction agrees with world measurement; an exactly-ten boundary and overlapping windows were tested. C4 tests hold a legal guess fixed while the hidden target changes. Saved receipts reconstruct the requests, admission, canonical scalar types, physical effects and final scores. A changed Boolean score of `1` fails replay. | Model goals, agent competence, strategic optimality, confidence intervals across new models and generalization to C3 remain empirical questions. |

### Review and mixed-user discussion

Two fresh architecture reviewers (Jade and Quinn) and two fresh **simulated** framework users (Marin, an experiment author, and Sol, a reproducing analyst) completed independent code or hands-on checks. Reviewers and users were shuffled separately with seed `474807125`, then paired. Each group exchanged a challenge and a response directly. There were no recruited human participants.

- **Quinn and Marin** reproduced the gap between the stock prompt's privacy and a renderer that had accepted arbitrary caller metadata. They confirmed paired private-state tests and challenged score/projection error handling, incomplete board rules, and whether C4 participants knew the possible deliveries. The final renderer builds its own public rule projection and the caller rejects invalid internal results.
- **Jade and Sol** demonstrated that normal Python container equality silently accepted a Boolean score changed to an integer. They found a C2 seed coupled to preceding C4 failures and an impossible assigned move on an otherwise valid custom formation. The final runner compares JSON scalar types, seeds QB decisions by play, and derives an occupied calibration source on custom formations. Both groups separately identified the missing cell map.

Sol reran acceptance from outside the checkout and replayed 25 scripted blocks on a custom all-at-center offense with different hidden defensive personnel. All imported project modules came from the reviewed branch. Quinn reconstructed all 250 final live exchanges independently, including role, seed, advertised endpoints, visible fragments, prior-yard histories, state transitions and objective summaries. No unresolved finding remained for this synchronous fixed-personnel experiment.

### Reproduction and disposition

The branch includes the spatial source from the canonical checkout (`c2_spatial.py`, `actions.py`, `prompts.py`, `core.py`, `world.py`). No external game-source checkout is needed. On the study machine existing installed dependencies were reused. The C4 Python environment supplied Pydantic 2.14.4, LangGraph 1.2.23 and httpx 0.28.1. The project environment supplied PettingZoo 1.25.0 and the numeric dependencies. For a fresh single environment use the installation command in the [README](../../examples/json_agents/README.md).

```powershell
$primary = 'C:/Users/rudig/Documents/py/cincog'
$py = "$primary/.cache/c4/venv/Scripts/python.exe"
$env:PYTHONPATH = "$(Get-Location)/src;$primary/.cache/c4/venv/Lib/site-packages;$primary/.venv/Lib/site-packages"
& $py -B -m examples.json_agents.acceptance
& $py -B -m examples.json_agents.verify --cache "$primary/.cache" --output .cache/task029/proofs
& $py -B -m examples.json_agents.study run --output .cache/task029/final
& $py -B -m examples.json_agents.study check --output .cache/task029/final
& "$primary/.venv/Scripts/python.exe" -B -m pytest -q
```

The acceptance module compared 324 integer endpoint pairs across four representative boards through JSON Schema and host admission, and passed the parser, objective, privacy, graph, fault-injection, world and replay controls. The full inherited suite passed **136 tests with one skip** and its PettingZoo naming warning. The two pinned proof originals passed and the two mutants failed verification as expected. mypy 2.4.1 passed strict checks on three source modules and the positive caller, and reported the two intended argument-type errors on the negative caller. The raw archive SHA-256 is `25b9792154b566a517c5363a8375804396a8a46a416b9594c2c776231cdc903f`. The source fingerprints appear inside each record.

Use this branch as the baseline for specifying C3. Give each future operation an explicit effect, visibility rule, legal action set and executable objective. LangGraph already handles the needed one-retry routing. Case authority, legality, missing-decision behavior and objective scoring remain host responsibilities.
