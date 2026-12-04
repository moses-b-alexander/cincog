# Reproduce the December 1 Missing Letters studies

The panel used 47 checkpoints. Each checkpoint received the same six-letter deletion, eight-letter halves and eight-letter alternating schedule, in that order. There were 752, 423 and 564 scored conditions respectively. The collector issued 1,551 distinct native requests and reused 188 replies. Kev’s worked example used a separate 64-word menu, one BASEBALL target and three decisions.

## Verify a fresh checkout

Clone the private repository, then run these commands from its root with Python 3.12. The first checks the frozen files and engine. The second also scores the saved replies. Both use the Python standard library and block sockets. Replay uses a temporary directory and checks all six rebuilt panel exports against the published bytes or their SHA-256 digests.

```powershell
git clone https://github.com/moses-b-alexander/cincog.git
cd cincog
python -I -B examples/c4/2026-12-01/verify.py
python -I -B examples/c4/2026-12-01/verify.py --replay
```

The expected panel result is 1,739 admissions, 591 exact recoveries and an empty redo queue. Kev chose BASEBALL, BASELINE and BASEBALL for the clues BASEBALL, BASE and BALL. The published panel’s `results.json` SHA-256 is `d0ac8a27ac93a3f3c62c084e8605829443a90599c05b7625144b93ea73279d82`.

## Collect a new panel on Windows

Live collection requires the native System One endpoint at `127.0.0.1:11434` on Ollama **0.40.19**, with empty model residency at startup. The machine must already have the canonical tags and serving aliases at the digests in [bindings.json](panel/bindings.json). The alias can have different serving parameters and a different digest from the canonical tag. The frozen collector verifies solo residency and context length and requires model host spill strictly below 16,000,000,000 bytes. The model store path can vary. The study machine used `D:\Ollama\models`.

Use a Python 3.12 environment with W&B 0.28.2. The tracker writes one offline run and three study summaries. The following commands start **fresh inference**. Use a new parent directory for each collection. The final directory name is the execution ID in the scientific export and tracker.

```powershell
python -m venv .venv-c4
$python = '.\.venv-c4\Scripts\python.exe'
& $python -m pip install wandb==0.28.2
$out = 'runs/c4/reproduction-01/missing-letters-p01-2026-12-01'
& $python -I -B examples/c4/2026-12-01/panel/start.py --engine . --output $out
& $python -I -B "$out/read_tracker.py"
& $python -I -B "$out/provenance/panel_export.py" $out "$out/export" --final
```

The starter verifies the frozen collector, tags and digests before creating the run directory. It copies the inputs and provenance into it. The collector records requests, replies, residency, reuse and failures, allows two retries per failed decision, and holds five-minute idle breaks between studies and after a GPU fault before retry. Inspect `export/coverage.json` and `export/redo.json` for actual denominators and unresolved decisions. Byte-exact reproduction of the publication is checked by replaying its saved replies. Fresh model output is an independent measurement.

## Contents and provenance

The [publication index](../publication.json) records the completed run IDs and evidence paths, relative to the index. The frozen `panel.json` retains its pre-collection status, `proposed; no dispatch`. Its design-source hashes include the [November six-letter frequency table](https://github.com/moses-b-alexander/cincog/blob/3b668d826b28b70ab67d4bcc6d3c9378ed91209d/docs/research/2026-11-28-missing-letters/six-frequencies.json). The schedule and menus used by the collector are included here.

- [SHA256SUMS](SHA256SUMS) covers all 12 original panel files, both Kev scripts and the three published downloads. Git preserves their original bytes, including line endings.
- [protocol.json](panel/protocol.json) pins the engine source, collector, support files and runtime policy. [schedule.csv](panel/schedule.csv) lists every scored condition and earlier request eligible for reuse. [panel.json](panel/panel.json) gives the menus in display order.
- [records.zip](evidence/records.zip) contains the panel exchanges, provenance and embedded replay code. [scored-panel.zip](evidence/scored-panel.zip) contains the publication results, schedule and export checksum index.
- [kev.zip](evidence/kev.zip) contains Kev’s original requests, replies, scoring source and independent replay. The [Kev collection wrapper](kev/run_aliased.py) is the exact file identified by the December run manifest. Its historical collection procedure depended on the study machine and the November comparison archive. The fresh-checkout replay above reconstructs this worked example directly from the December evidence.
