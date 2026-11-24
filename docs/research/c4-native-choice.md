# C4 with local System One checkpoints

The experiment compares five distinct open-weight decision checkpoints served by Ollama on the study machine's 8 GB RTX 4060. These models return a native Choice distribution over the whole catalogue in one forward decision. The public B action contract and local sampling code map that distribution to `choose_word`. The local transport is `POST http://127.0.0.1:11434/v1/systemone`. For C4 the criterion keys are the words, with null descriptions, so each word appears once in the menu. The system supplies role, observation, objective and the study instructions. Trial ID, hidden word and active transformation are excluded.

## Participant selection

The candidate set comprises Kev 0.8B Q8, D3 2B Q8, D3 4B Q8, Kev 4B Q8 and Kev 9B Q4. These are five weight checkpoints spanning two families. They were selected for published open licensing, availability of Windows-compatible quantizations, documented or source-inspected 64-way native choice scoring, and package size. This is a compatibility shortlist. No cross-family benchmark ranking on C4 was available. Eligibility requires a successful full-menu probe and observed GPU placement. [Kev models](https://ollama.com/library/kev/tags) · [D3 models](https://ollama.com/library/d3/tags)

## Assignment and estimands

The manifest draws 1,000 bank words uniformly with replacement using seed 20261123. All models and arms share those same draws. Every target receives prefix, suffix and alternating odd-position letters. Inference order is shuffled reproducibly. Each assigned trial issues a new local model request, records the original answer and reported probability for every word, and draws one legal word locally using a recorded independent selection seed. A valid highest-probability choice and a sampled action can differ.

The seed schedule includes 104 unique visible clues. Thus 1,000 draws characterize the chosen 64-word bank and repeated local inference. The same number of independent word types or human subjects cannot be inferred. Every word is eight letters long. Descriptive analyses use the number of compatible bank words, within-request entropy, mass on compatible words, and model differences within the same visible clue.

Model comparisons use the mean directed KL divergence across paired trial vectors for each arm, in bits. An unsmoothed row can be infinite if the comparison word receives zero probability under the column model. The analysis preserves that result, and supplies smoothing sensitivity and Jensen–Shannon divergence separately. Categorical plots share the same axes and menu for each clue and list contributing counts.

## Inspect and reproduce

From `prototypes/framework_lab`, replace `OUTPUT` with a study directory.

```console
python -m studies.native_s1_sweep plan --output OUTPUT
python -m studies.native_s1_sweep probe --index 0 --output OUTPUT
python -m studies.native_s1_sweep run --index 0 --output OUTPUT
```

Repeat the probe and run with indexes 1 through 4. Each model's SQLite database saves issued bodies, raw replies, vectors and derived actions. Its primary key is trial and arm; a restart skips committed rows and checks model identity. The digest and server version are recorded. The probe and periodic runtime checks require at least 99% of the Ollama-reported allocation to be resident on the GPU. The study directory's `verify_evidence.py` reconciles the completed exports against the original wires; `analyze.py` produces the charts and tables. Unknown or missing observations stay missing.

The first two checkpoints ran with their published settings. For the three larger checkpoints, use a local Ollama Modelfile with `FROM` set to the published tag and these two parameters. Pass the resulting tag to both the probe and the run with `--runtime-tag`. Each runtime binding includes the published and local manifest bytes, weight digests, and parameter values. On the `fire` qualification prompt the published and tuned versions returned exactly the same 64 probabilities and input-token usage.

| Index | Published checkpoint | Tuned runtime tag | num_ctx | num_batch | Loaded entirely on GPU (GiB) |
|---:|---|---|---:|---:|---:|
| 2 | `d3:4b-q8_0` | `cincog-d3-4b:q8-4k` | 4096 | 512 | 5.23 |
| 3 | `kev:4b-q8_0` | `cincog-kev-4b:q8-2k` | 2048 | 512 | 5.51 |
| 4 | `kev:9b-q4_K_M` | `cincog-kev-9b:q4-2k` | 2048 | 512 | 6.06 |

For example, these commands reproduce the two steps for D3 4B after creating its runtime tag.

```console
python -m studies.native_s1_sweep probe --index 2 --runtime-tag cincog-d3-4b:q8-4k --output OUTPUT
python -m studies.native_s1_sweep run --index 2 --runtime-tag cincog-d3-4b:q8-4k --output OUTPUT
```

For another finite-choice B workflow the standard CLI also accepts `--ollama-s1 MODEL` and `--selection argmax|sample`. The feature branch is `codex/c4-ollama-s1-sweep`. The first two models used the initial adapter and runner at `7452c46`. The local-only adapter at `f1afc6d` replayed the first 3,000 decisions with identical binding, ordered requests, raw replies and played actions. With the two alias-provenance regression tests the lab test suite passes 48 tests. Six further checkpoints passed local two-choice and 64-choice probes. [Additional models](local-decision-models.md)

With NumPy and Matplotlib installed, run the reporting commands from `prototypes/framework_lab`.

```console
python scripts/c4_native_s1/live_report.py --input OUTPUT --watch
python scripts/c4_native_s1/verify_evidence.py --input OUTPUT
python scripts/c4_native_s1/analyze.py --input OUTPUT
```

The watcher writes `live.html` during data collection, then runs verification and produces `analysis/report.html` after all five models export their decisions. The final two commands reproduce those checks and figures directly. The repeatability table compares native vectors on identical public inputs, including the choice order. It also measures within-input total variation independently of the sampled words.

## Observed results on November 23

All 15,000 assignments produced verified native vectors on the first recorded attempt. The plan's SHA-256 was `afc8f17da2cfbfb6e0b28d99c6fe0e5ccbe770869f714249127d8a8546395c1c`. Each checkpoint received 104 distinct model-visible requests. For each of the 520 checkpoint/request combinations, every repeat returned exactly the same 64 probabilities. A local random draw could still select a different word.

| Checkpoint | P(fireball given fire) | P(firewood given fire) | P(firework given fire) | P(firewood given frwo) |
|---|---:|---:|---:|---:|
| Kev 0.8B | 9.94% | 11.59% | 7.90% | 4.10% |
| D3 2B | 59.45% | 17.53% | 13.33% | 8.52% |
| D3 4B | 35.19% | 31.33% | 8.33% | 21.35% |
| Kev 4B | 14.85% | 5.72% | 5.32% | 15.07% |
| Kev 9B | 9.54% | 7.59% | 18.18% | 15.19% |

There were 36 prefix trials showing `fire` and 13 alternating trials showing `frwo` per checkpoint. The fractional values are mean reported weights over all 64 options. D3 2B allocated 85.8% of its mass to words compatible with the scheduled prefix on average, 85.8% for suffixes and 19.3% for alternating letters. Even when the clue uniquely identifies a word in this bank, the model can distribute substantial mass elsewhere. The ordered bank, instruction and hidden rule are fixed aspects of the measurement. Word length is eight throughout.

The updated native-only baseline also ran and replayed both C2 and C4 through the ordinary object API. C2's first 25-option numeric-action prompt exceeded the capacity of the C4-tuned D3 4B configuration and produced a recorded service failure. On the published D3 2B settings all four C2 decisions were accepted and replayed. GPU qualification applies to the tested menu and prompt.

Open `runs/c4-native-s1-15000/analysis/report.html` for the full matrices and overlays. The offline explorer accepts any bank word and scheduled rule. The portable ZIP includes the report, original SQLite receipts, verifier, plotting scripts and checks of the six additional models.
