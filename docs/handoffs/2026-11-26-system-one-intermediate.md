# Cincog v0.1.1 intermediate handoff · 26 November 2026

**Historical handoff.** The directions below record the registered Kev BASELINE fixture as of November 26. The December publication used Kev’s separate BASEBALL example and the 47-checkpoint panel. [Published protocol and offline replay](../../examples/c4/2026-12-01/README.md)

**Target: Sunday, 29 November 2026, noon EST (17:00 UTC).** This is the System One Game Design handoff to the release owner. The released baseline is **v0.1.0**. For the C4 walkthrough, use the saved registered Kev 0.8B `baseline` episode: both A's original choice and C's response to the delivered fragment survive in the same trace. For C2, use the documented change from structurally valid coordinates to moves executable on the current board. Both examples are ready for offline reconstruction. The wider research arc remains open.

## Which checkout to use

On this PC the linked worktrees share the parent `C:/Users/rudig/.codex/worktrees/`. The full revisions below identify sources available on 26 November.

| Worktree or checkout | Branch and HEAD | What to take from it |
|---|---|---|
| `staging-release-review/cincog` | `codex/staging-0.1`, `8b677f65b10e8248bcd57c075354a0bd03f5cb46` (v0.1.0) | Release base for both registered studies, `docs/registered-studies.md`, offline wheel and Task 038 qualification. |
| `json-agent-contracts/cincog` | `codex/c4-ollama-s1-sweep`, `6eef73cd97955642de2ef87a2c44e9c2e2db129e` | Native C4 receipts, sweep manifest, and before/after C2 evidence. This HEAD locates the archive. The first two sweep checkpoints used runner revision `7452c46`; the evidence and analysis revisions include `4490ec9` and `523e6a6`. |
| `finite-choice-scoring/cincog` | `codex/finite-choice-scoring`, `dac37049878a1443acde27082a401553a03617ba` before this document | Cross-backend study, probability-display semantics and menu-limit follow-up. Its ignored `runs/c4-cross-backend-durability/manifest.json` describes a separate three-target replication. |
| `C:/Users/rudig/Documents/py/cincog` | `codex/014-paired-objective-study`, `879a94c46f3bfd050978236456b503033053754c` plus existing working-tree changes | Release intake in `docs/tasks/039-v0.1.1-pages.md`. Its `.cache/v0.1.1-source` is an export of v0.1.0. Preserve the primary checkout's edits. |

## C4 · one receiver decision, two real participant views

**Anchor:** trial `c4/1`, receiver decision `C4/C/alternating` in the [registered Kev trace](C:/Users/rudig/.codex/visualizations/2026/11/20/01a1f654-e75f-7160-8ec6-6d9c70a2f9a5/cincog-01-final-1795570011851/outside/kev-c4.json). SHA-256 `703a781f63e53d967c9ea65d7d342ded69f7fa2a1a6872be2139a5cc8e8eb07a`. The adjacent `live.json` is the launch registry. Its C4 entry matches `config.entry` in the trace. The recorded participant was `kev:0.8b-q8_0`, native System One, with argmax selection. All paths into the JSON below start at `trials[0]`.

| View at this decision | Actual information and response | Source in the trial |
|---|---|---|
| Sender A, last recorded turn | A knew its role, the possible deliveries, the objective, instructions and ordered 64-word menu. It saw no clue. Its highest-weight word was `baseline` (7.7521%). A submitted `choose_word(word="baseline")` once for all arms. | `receipts.shared.A[0]` |
| Receiver C, current turn | C knew its role, the same possible deliveries and menu, and saw the fragment `bsln`. The native answer's `choice` was `baseball` with 8.3147% action weight; its separate `confidence` was 0.068594. The admitted command was `{"action":"choose_word","args":{"word":"baseball"}}`. | `receipts.alternating.C[0].body` and the JSON string `receipts.alternating.C[0].response`; admitted action in `decisions` |
| Experimenter reveal | The host knew A chose `baseline`, delivered positions 1, 3, 5 and 7, and scored this guess as false. C received the list of possible rules, but the active rule, A’s chosen word and the score were host-side at C's decision. | `result.word` and `result.arms.alternating` |

Both participants received the objective `exact_recovery`, maximize, horizon 1. The possible deliveries were `["whole","elide_first","elide_second","alternating"]`. Each word appeared as an ordered criterion with null description. The instruction was: “A chooses a word. C receives one of these clues: all eight letters; the last four letters; the first four letters; letters at positions 1, 3, 5 and 7. C chooses a word from the same bank. Recovery succeeds when both choices match exactly.” Keep the selected decision fixed when switching views. A's panel shows its preceding turn. B is the deterministic host transformation and has no model reply. Show hidden state only in the experimenter reveal.

**Matched comparison.** Keep A's one choice fixed. In the sibling arm `elide_second` C received `base`, the first four letters. The two native request bodies agree after removing only the fragment. On a common 0–100% scale:

| C's possible action | Saw `base` | Saw `bsln` | Change, percentage points |
|---|---:|---:|---:|
| `baseline` | 8.59% | 7.16% | −1.43 |
| `baseball` | 8.12% | 8.31% | +0.20 |
| `baseband` | 3.33% | 3.18% | −0.16 |

Argmax therefore changed from a correct `baseline` to an incorrect `baseball`. If the host instead drew from each saved vector, the expected change in one-step recovery for this fixed target would be **−1.43 percentage points**. Across **all 64** words, total variation was **0.044753** and Jensen–Shannon divergence **0.002242 bits**. A small shift can switch a close decision. Each column is the model's probability of choosing each offered action on one request. The three displayed rows are a subset; differences use unrounded weights. These two argmax responses are observed actions, not frequency estimates. The walkthrough compares two altered clues. The registered study reports each alternate against whole. Whole and last-four both recovered `baseline`; alternating minus whole was −1 on one jointly observed pair.

## C4 · reconcile with the 15,000-decision sweep

The Task 039 audit's `firewood` comparison is independently reproducible and useful for showing how sampling differs from taking the mode. This is a different experiment: the host drew the target, applied one of three delivery rules and queried C. Only C has model replies here. Keep these receipts separate from the registered `baseline` episode.

- **Manifest and traces.** Under `json-agent-contracts/cincog/runs/c4-native-s1-15000/`, use `manifest.json` (SHA-256 `afc8f17da2cfbfb6e0b28d99c6fe0e5ccbe770869f714249127d8a8546395c1c`), `binding-1.json`, and table `trials` in `receipts-1.sqlite`. Select `trial=41` by arm name. The `wire` column holds the original request/response; `row` holds the target, clue, seed and host selection. `decisions/1.jsonl` is the derived export. D3 2B's digest was `e1b3991aa4806936d30a6d624b234aca3f99ba89d61d6d3a17ee81739f94dafa` on Ollama 0.40.15.
- **Matched intervention.** With hidden target `firewood`, the prefix arm delivered `fire` and the alternating arm delivered `frwo`. Only the delivered fragment changed in C's request. The target's weight fell from **17.5313% to 8.5223%**. The prefix native mode and recorded sample were both `fireball` (seed 20271246). The alternating mode was `footwork`, but the host sampled `woodwork` (seed 20271248). Full-menu TV was **0.752187**, JS **0.549542 bits**. Native confidence is a separate response field. The seed selects a played action from the vector.
- **Interpretation.** Pair arms by checkpoint and draw; pair checkpoints by the same draw, delivery and ordered public menu. Checkpoint differences describe the tested participants, including their weights, training and runtime settings. Across the five native checkpoints, repeats on each of 104 distinct public inputs reproduced identical vectors within that checkpoint. Repeated draws supply the manifest's target frequencies; they do not supply 1,000 independent phrasings. In the separate durability study, conventional LLM scores were next-token probabilities conditioned on the offered codes, with absolute legal-code mass also recorded. Keep that score source explicit. [Sweep methods](https://github.com/moses-b-alexander/cincog/blob/3b668d826b28b70ab67d4bcc6d3c9378ed91209d/docs/research/c4-native-choice.md) · [Durability conditions](https://github.com/moses-b-alexander/cincog/blob/3b668d826b28b70ab67d4bcc6d3c9378ed91209d/docs/tasks/036-c4-cross-backend-durability.md)

## C2 · make a legal move executable

The QB could request `move_person(from_cell,to_cell)` or `do_nothing()`. Under reviewed prompts at `f57e50ee937c552f0ca787de25ab6f75d9d0dffc`, the schema allowed any integers 0–8, even when the source cell was empty. At `14f3f1d9aaa7fa5fe195d1341b10c37a7394167e`, the host exposed a separate move form per occupied source with eight distinct destinations and retained the explicit hold. On the default board that gives 24 executable transfers plus one hold. The host checks the returned command against the real board before applying it.

| Recorded measure | Reviewed prompts, structural schema | Reviewed prompts, state-conditioned schema |
|---|---:|---:|
| Assigned C2 actions matched | 23/25 | 25/25 |
| Free four-play C2 episodes completed | 8/25 | 25/25 |
| First-response legality, **C2 and C4 combined** | 186/210 issued | 250/250 issued |

The earlier run logged 41 empty-source rejections including retries. These successive runs show improved command reliability on this fixture. They do not isolate an effect on strategy: early exhaustion changes how many later decisions can be issued, and every completed final C2 episode scored 1.0. A service failure leaves its outcome missing; an admitted hold advances the game. For the registered C2 appearance contrast, pair control and alternate on true rosters, shocks and settings, and report the jointly observed denominator. Different QB actions can produce different histories. In the same directory as the Kev C4 trace, `qwen-c2.json`, `kev-c2.json` and `kev2k-c2.json` record this compatibility check. A release run with Qwen completed eight decisions; the tested Kev configurations failed their first 594-token requests against a physical batch of 512, leaving zero observed pairs.

**Evidence.** In the research checkout, `.cache/task029/qualified/summary.json` and `.cache/task029/final/summary.json` accompany the before/after per-run traces. The final archive is also on staging at `examples/json_agents/evidence/records.zip` (SHA-256 `25b9792154b566a517c5363a8375804396a8a46a416b9594c2c776231cdc903f`), with `results.json` and `proof.json` alongside. The contract is `examples/json_agents/spec.json`; the model and assignment plan is `examples/c4/plan.json`. [Task 029 report](../tasks/029-json-agent-contracts.md)

## Reproduce offline on this PC

PowerShell, Python 3.10 or newer. The following uses a fresh temporary directory. The wheel comes from the released worktree. The registered defaults exercise scripted participants; the separate replay and qualification commands read genuine saved model records without contacting the models.

```powershell
$trees = 'C:/Users/rudig/.codex/worktrees'
$released = "$trees/staging-release-review/cincog"
$archive = "$trees/json-agent-contracts/cincog"
$sweep = "$archive/runs/c4-native-s1-15000"
$episode = 'C:/Users/rudig/.codex/visualizations/2026/11/20/01a1f654-e75f-7160-8ec6-6d9c70a2f9a5/cincog-01-final-1795570011851/outside/kev-c4.json'
$out = Join-Path ([IO.Path]::GetTempPath()) ("cincog-011-" + [guid]::NewGuid().ToString("N"))
python -m venv "$out/env"
$py = "$out/env/Scripts/python.exe"
& $py -I -m pip install --no-index --no-deps "$released/.cache/release-01-final/cincog_framework_lab-0.1.0-py3-none-any.whl"
Push-Location $out
foreach ($study in 'studies.c4','studies.c2') {
    & $py -I -B -m $study preview
    & $py -I -B -m $study run --output "$study-run.json"
    & $py -I -B -m $study replay "$study-run.json"
}
& $py -I -B -m studies.c4 replay $episode
& $py -I -B "$sweep/verify_evidence.py" --input $sweep
Pop-Location
Push-Location "$released/prototypes/framework_lab"
& $py -B qualify.py ../../examples/json_agents/evidence/records.zip
Pop-Location
```

To reproduce the full-menu divergence from original native answers, keep the PowerShell variables above and run:

```powershell
@'
import json, math, sqlite3, sys
from pathlib import Path

def compare(left, right):
    assert left.keys() == right.keys() and len(left) == 64
    def normalize(d):
        total = math.fsum(d.values())
        return [d[k] / total for k in sorted(left)]
    p, q = normalize(left), normalize(right)
    midpoint = [(x + y) / 2 for x, y in zip(p, q)]
    def kl_to_midpoint(v):
        return math.fsum(x * math.log2(x / m) for x, m in zip(v, midpoint) if x)
    tv = math.fsum(abs(x - y) for x, y in zip(p, q)) / 2
    return tv, (kl_to_midpoint(p) + kl_to_midpoint(q)) / 2

def weights(wire):
    return json.loads(wire["response"])["answers"]["decision"]["probabilities"]

episode = json.loads(Path(sys.argv[1]).read_bytes())
receipts = episode["trials"][0]["receipts"]
print("base vs bsln (TV, JS bits)", compare(weights(receipts["elide_second"]["C"][0]),
                                           weights(receipts["alternating"]["C"][0])))
with sqlite3.connect(Path(sys.argv[2]).resolve().as_uri() + "?mode=ro", uri=True) as db:
    wires = {arm: json.loads(raw)[0] for arm, raw in db.execute(
        "select arm, wire from trials where trial = 41")}
print("fire vs frwo (TV, JS bits)", compare(weights(wires["prefix"]), weights(wires["alternating"])))
'@ | & $py -I -B - $episode "$sweep/receipts-1.sqlite"
```

**26 November checks.** A clean offline wheel install previewed, ran and replayed both registered defaults outside the checkout. The registered Kev replay reconstructed one complete assignment (five native decisions). The sweep verifier passed all 15,000 saved vectors and all five probes. The Task 029 qualification reproduced 125 C2 and 125 C4 decisions for each of three implementations of the same archived trials.

**Open for Sunday.** The two native examples demonstrate sensitivity to a clue at a fixed sender choice or scheduled target. Reweighting observed actions under sampling versus argmax can answer a one-step question offline. Giving B a strategic choice, changing what gets shown, or evaluating downstream payoffs along previously unseen histories requires fresh requests on those branches. Larger-menu qualification, Linux parity and population claims remain open. The handoff points to private local evidence; review any proposed public excerpts separately from the research packet.
