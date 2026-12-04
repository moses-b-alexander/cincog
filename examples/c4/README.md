# C4 · Missing Letters

The host selects a target from an ordered word bank, applies the scheduled rule and gives the receiver the clue and menu. The receiver returns a probability for each word. Exact recovery counts a hit when the highest-probability choice equals the target. Compatible mass adds up the probabilities of every word that fits the clue under the rule being scored.

## December 1 publication

The repository includes the frozen collector, inputs, checksums and both replay packets. [Verify the publication offline or collect a new panel](2026-12-01/README.md)

The 47 checkpoints saw the same scheduled clues. The eight-letter studies share the whole-word controls for DISTRESS, PROMPTED and BRUSHING. The alternating study also includes EARNINGS.

| Study | What the receiver saw | Exact recoveries |
|---|---|---|
| Six-letter pair deletion, 32-word menu | Same clue with the deletion position (first, middle or last pair) hidden or shown | Hidden 76/376 · shown 103/376 |
| Eight-letter halves, 64-word menu | Letters retained 1–8, 1–4 or 5–8, with the rule shown | Whole 132/141 · first four 50/141 · last four 31/141 |
| Eight-letter alternating, 64-word menu | Whole word, odd positions (1, 3, 5, 7) or even positions (2, 4, 6, 8), with the rule shown | Whole 177/188 · odd 9/188 · even 13/188 |

The publication run `missing-letters-p01-2026-12-01` contains 752 deletion, 423 halves and 564 alternating conditions. Of the 1,739 scores, 188 reuse a reply to an identical request. The scored archive pairs outcomes with the schedule. The replay archive supplies the original requests, replies and verification code. [Checkpoint atlas](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/cases.html#atlas) · [Scored data and schedule](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/evidence/scored-panel.zip) · [Offline replay archive](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/evidence/records.zip)

The separate December 1 Kev worked example (`icvxnwvl`) used one BASEBALL trial and its own ordered 64-word menu. Kev picked BASELINE from BASE and BASEBALL from both BASEBALL and BALL. Its three decisions are outside the publication denominators. [Play the clue](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/) · [Kev records and offline replay](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/evidence/kev.zip)

## Earlier runs in this repository

The [November panel design](../../docs/research/2026-11-28-missing-letters/README.md), [November 29 migration replay](evidence/2026-11-29-p01/full-47-native/verification/README.md) and [November 28 Kev pilot](../../docs/tasks/c4-kev-known-halves.md) document earlier runs. The December publication used a separately frozen collector, with scheduled breaks and a single offline tracking run. [Publication methods](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/methods.html)

### Python and Nagini prototype

The historical `codex/c4-nagini` branch ran the Python + Nagini game core. It resolves the sender and receiver actions, projects the whole word or a half, and scores accepted words. Shared Python code uses LangChain for Ollama and LangGraph for retries. The 64 bare-word tools and the unrestricted JSON response mode are the same at both endpoints. Each admitted sender feeds six independent receiver decisions.

### Recorded Nagini run

The five models each ran five assignments from the previous bare-word schedule. On this branch, 19/25 senders completed. Receivers returned an admitted tool call on 44/57 issued tool decisions and an admitted JSON object on 56/57 issued JSON decisions. There were 163 local model calls. All three implementations reproduced these 25 recorded blocks offline. The projection proof passed and the intentionally swapped half failed verification. The tested implementation commit is `c7dbccd5e0d2e7abe5b1ffdcb4a4adff5935b5bb`.

The [per-assignment receipt](results.json) records the raw file hashes, totals and replay coverage. The [study report](../../docs/tasks/027-c4-three-branches.md) compares all three branches. The complete raw records, proof receipt and plan are archived locally in `C:/Users/rudig/Documents/py/cincog/.cache/c4-027/nagini-records.zip`.

### Reproduce the Nagini run on the study machine

From this branch's checkout, use the existing study environment and local toolchains. A fresh output directory starts a new run. An existing directory resumes completed assignments after validating their records.

```powershell
$studyCache = 'C:/Users/rudig/Documents/py/cincog/.cache'
$studyPython = Join-Path $studyCache 'c4/venv/Scripts/python.exe'
$env:C4_BUILD_DIR = Join-Path (Get-Location) '.cache/c4-build'
& $studyPython -B examples/c4/backend.py verify --cache $studyCache --output $env:C4_BUILD_DIR
& $studyPython -B examples/c4/trials.py run --output .cache/c4-trials
& $studyPython -B examples/c4/trials.py check --output .cache/c4-trials
```

To check another branch's saved records, extract its ZIP into an empty directory and pass that directory to `trials.py replay --output`. Use `check` to additionally verify this branch's recorded source identity. `plan.json` pins the assignments, sampling settings, server, model digests, model templates and integration package versions.
