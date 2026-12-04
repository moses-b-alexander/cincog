# Task 032 — Authoring an experiment from a research question

The researcher asked for a Phi–Qwen prisoner's game in which one participant can send 16 characters each turn. They chose alternating speakers and private moves. For C4 they chose alternating **characters within the word** for the fourth treatment. Both pilots ran on the local Ollama service. Code and raw records are in local commit `e689df2` on `codex/agent-authored-pilots`. The starting revision was `26b9381`. [Researcher's decision record](../research/design-decisions.md) · [Evidence archive](../../prototypes/framework_lab/evidence/agent-authored-pilots.zip)

## Authoring and review

A human can supply the question in chat. In this trial an agent translated it into rules, surfaced the ambiguity about who sees which move, wrote the experiment as a Python client of candidate B, and used independent agent review. The researcher answered a single rules question for the game. The following brief captures the instructions required to reproduce that translation.

> Test whether delivering a short, nonbinding message changes cooperation between Phi and Qwen. Alternate the speaker. Ask both players to commit privately before updating either player's history. Compare the same game with delivery and with the message withheld. Balance seats. Record the exact information seen, responses, admissions, realized payoffs and aborted decisions. Take responsibility for writing and executing the experiment. Surface decisions that would change the game or the interpretation.

The public B primitives are `View` (role, observation, objective and instruction), `Form` (action and arguments), `Decision` (request and admission), and `Session.ask` (invoke, retry and record). The only new contract B needed for this game was a bounded, freely composed printable string. Its previous enumerations could not express the channel faithfully. The provider also gained an optional decoding temperature for C4. All game logic lives in the external [study](../../prototypes/framework_lab/studies/prisoner_channel.py). Both study scripts were run in isolation against an installed wheel. The orchestration in this pilot came from the authoring agent in chat. Packaging that process as a repeatable researcher-facing product is open.

| Boundary | What was checked | Who supplies the meaning |
|---|---|---|
| Research intent and intervention | Human selected private moves, alternating speaker and alternating-character C4 delivery. Agent stated the remaining game choices and made treatments inspectable. | Researcher and authoring agent. The API cannot infer intent. |
| Model request | Role, instruction, objective, legal schema and observation appear on the wire. Only the other player's past moves are visible. Requests are stateless and role-specific. | Study constructs the view. An independent reviewer varied hidden current moves, failures, order and prior histories and compared serialized requests. A new experiment needs its own visibility checks. |
| Response and action | Parse one JSON command. Exact argument keys, allowed action and decoded ASCII length are checked locally. Invalid replies get one more attempt. Service errors or exhausted decisions stay visible as failures. | B handles admission. The study chooses the forms. Structural validity alone says nothing about whether the choice advances the player's objective. |
| Outcome and objective | The instruction declares maximizing own total payoff over three rounds. Only a completed joint move settles. Checks recomputed all four action profiles and the totals from recorded choices. | Study owns rewards, visibility, treatment and horizon. Strategic understanding and optimality are empirical questions. |

## Prisoner's game

Agent-selected pilot settings were a known three-round horizon, standard payoffs of 5 for a lone defector, 3 for mutual cooperation, 1 for mutual defection and 0 for a lone cooperator, full recall within the game, and a maximum of 16 printable ASCII characters including spaces. A speaker could send an empty string. An intentionally withheld message appeared as JSON null to the receiver. The sender saw its own sent text in both conditions. Both players learned both moves and payoffs after the round. Pilot decoding used temperature zero, seed 63211, an 8,192-token context setting and a 128-token response limit per call. Each seat arrangement ran once per condition.

| Left | Right | Final score with message withheld | Final score with message delivered |
|---|---|---|---|
| Phi-4 Mini 3.8B | Qwen2.5 3B | 9–9 | 9–9 |
| Qwen2.5 3B | Phi-4 Mini 3.8B | 6–11 | 6–11 |

All 36 calls across the four games were admitted on their first response. Ten rounds ended in mutual cooperation. In the other two, the left player cooperated and the right player defected. Each seat pairing had the same action history across delivery conditions. The four games test the mechanics. Effects of communication require variation and replication at the game level. Multiple rounds from a game share history. Failure to find a difference here gives little guidance about other cohorts, payoffs or horizons.

## C4 receiver distributions

The earlier experiments allowed senders to choose a word. In task 029, only two Phi receiver calls and zero Granite calls saw the literal `fire`. Pooling different clues would make a model contrast hard to interpret. This [study](https://github.com/moses-b-alexander/cincog/blob/3b668d826b28b70ab67d4bcc6d3c9378ed91209d/prototypes/framework_lab/studies/distribution.py) fixes the source word to `firewood` and bypasses the sender. The receiver sees a fragment, the original 64-word menu and the four possible delivery rules. It does not receive the target or the active rule. Exact recovery is the participant's stated objective. The research outcome is the full categorical distribution of its answers, including valid but incompatible choices. Missing and retried trials are accounted for separately.

| Delivered clue | Phi-4 Mini 3.8B (eight draws) | Granite 3.3 2B (eight draws) |
|---|---|---|
| Whole, `firewood` | firewood 8 | firewood 8 |
| Prefix, `fire` | firework 4, fireball 3, firewood 1 | firework 8 |
| Suffix, `wood` | woodland 8 | woodwork 8 |
| Positions 1, 3, 5, 7, `frwo` | woodland 4, woodwork 4 | baseball 3, firework 2, sandbank 1, footwork 1, handwork 1 |

All 64 assignments produced a distinct complete response on the first attempt. All saw the same menu and instructions with the clue varied. Temperature was 0.7, with a distinct predetermined seed per decision. The manifest and raw receipts retain the model digests, options, order and actual messages. Three bank words can yield `fire`, seven can yield `wood`, and only `firewood` can yield `frwo` under the stated rules. Because the rule is hidden, `woodland` and `woodwork` are plausible origins for `wood`. None of the 16 answers to `frwo` fit any advertised transformation. These observations cannot identify whether the difficulty was applying the transformation, searching the menu, or some other aspect of decoding.

Eight draws offer little precision. For example, 8/8 has a pointwise 95% Wilson interval of approximately 0.68–1.00 under independent draws from a stable distribution. Repetition estimates the distribution induced by this sampler, prompt and catalogue. More seeds improve precision about this one clue. New target neighborhoods are needed to generalize. To include `fireplace` and `firecracker`, explicitly expand the menu and define a fixed four-letter prefix for that study. With unequal word lengths “half” produces different clues. Treat any menu change as a new version. A useful independent intervention would disclose the specific transformation while holding the fragment, bank and decoding settings fixed.

## Independent review

A fresh reviewer discovered that reversing the physical order of private calls changed key insertion order in public history. Equivalent dictionaries produced different serialized prompts in six of nine later calls in the original challenge. The author normalized published moves to stable seat order. Independent retest covered 256 scripted games (all 64 three-round joint histories, two treatments and two dispatch orders), all 128 matched order comparisons, 144 injected failure scenarios and 148 schema/host message-boundary checks. A separate replay of 36 saved wire responses reproduced exactly the recorded games. A separate C4 audit read all 64 original model responses and reconstructed the displayed counts. Neither review tests arbitrary author-supplied code or claims the models followed a particular reasoning process.

## Reproduction

Run these pilot commands from `prototypes/framework_lab` in the [original November checkout](https://github.com/moses-b-alexander/cincog/tree/e689df24e6f2a79e25107e2d99bd3d8d9d571460/prototypes/framework_lab). Extract the receipts into a fresh directory for offline replay. The [December guide](../../examples/c4/2026-12-01/README.md) covers the publication panel.

```console
python -B -m zipfile -e evidence/agent-authored-pilots.zip ../../.cache/lab032-replay
python -B -m studies.prisoner_channel --check --output ../../.cache/lab032-replay/prisoner.json
python -B -m studies.distribution check --output ../../.cache/lab032-replay/c4
python -B -m unittest discover -q
python -B replay_live.py evidence/local-smoke.zip
python -B qualify.py ../../examples/json_agents/evidence/records.zip
```

Verified both offline checks on the extracted archive. All 35 tests passed. The prior 12 live records replayed (60 decisions) and all three candidates passed the 250-decision historical replay. A fresh wheel was built offline, installed without dependencies in a new environment, and the two author scripts replayed the extracted receipts with isolated Python. The ZIP contains 68 JSON files, SHA-256 `703cdef02268e39888c87c114e9900d7d5d1af5c1fe4698ea2864e1a37f078b5`.

The live commands used fresh destinations and the models already on this machine:

```console
python -B -m studies.prisoner_channel --output ../../.cache/lab032/prisoner.json
python -B -m studies.distribution run --output ../../.cache/lab032/c4
```
