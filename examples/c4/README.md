# C4 with Python + Nagini

Branch `codex/c4-nagini` runs the Python + Nagini game core. It resolves the sender and receiver actions, projects the whole word or a half, and scores accepted words. Shared Python code uses LangChain for Ollama and LangGraph for retries. The 64 bare-word tools and the unrestricted JSON response mode are the same at both endpoints. Each admitted sender feeds six independent receiver decisions.

## Recorded run

The five models each ran five assignments from the previous bare-word schedule. On this branch, 19/25 senders completed. Receivers returned an admitted tool call on 44/57 issued tool decisions and an admitted JSON object on 56/57 issued JSON decisions. There were 163 local model calls. All three implementations reproduced these 25 recorded blocks offline. The projection proof passed and the intentionally swapped half failed verification. The tested implementation commit is `c7dbccd5e0d2e7abe5b1ffdcb4a4adff5935b5bb`.

The [per-assignment receipt](results.json) records the raw file hashes, totals and replay coverage. The [study report](../../docs/tasks/027-c4-three-branches.md) compares all three branches. The complete raw records, proof receipt and plan are archived locally in `C:/Users/rudig/Documents/py/cincog/.cache/c4-027/nagini-records.zip`.

## Reproduce on the study machine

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
