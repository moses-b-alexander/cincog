# C4 Missing Letters · One Kev halves trial

On November 28, 2026, Kev 0.8B Q8 received three clues for one matched target, BASEBALL. The host displayed the active rule and the same ordered 64-word menu for each clue. Kev chose the highest-probability word. The table gives the native probability assigned to BASEBALL under each condition.

| Letters retained | Clue | Choice | P(BASEBALL) |
|---|---|---|---:|
| 1–8 | BASEBALL | BASEBALL | 0.430793 |
| 1–4 | BASE | BASELINE | 0.059201 |
| 5–8 | BALL | BASEBALL | 0.227796 |

## Implementation report

The original command was `python -B examples/c4/known_halves.py runs/c4/2026-11-28-p01/kev-q8-eight-halves-baseball --target baseball`. It ran on working-tree base `879a94c46f3bfd050978236456b503033053754c` with Ollama 0.40.19, W&B 0.28.2 and the qualified framework_lab 0.1.0 wheel (SHA-256 `09883a0a5e29a5e6ecf386ec0cf512e08783601368195c0009b0d208e02b344c`). The [manifest](../../examples/c4/evidence/2026-11-28-p01/kev-q8-eight-halves-baseball/manifest.json) records the exact [collection script](../../examples/c4/evidence/2026-11-28-p01/kev-q8-eight-halves-baseball/known_halves.py) digest, checkpoint, menu, schedule and model settings. Each condition has its own request, HTTP receipt and residency snapshot. All three requests returned HTTP 200.

W&B recorded one offline run and one terminal history event. Its readable export identifies the SDK spool by SHA-256 and links the decision table by relative path. The binary spool and machine diagnostics reside in the original local run directory. [Readable export](../../examples/c4/evidence/2026-11-28-p01/kev-q8-eight-halves-baseball/wandb-readable.json) · [SDK table](../../examples/c4/evidence/2026-11-28-p01/kev-q8-eight-halves-baseball/wandb/offline-run-20261128_192420-s2ojukhw/files/media/table/decisions_0_c3eada60b8b28ede5950.table.json)

The [current runner](../../examples/c4/known_halves.py) adds residency capture after a rejected reply and cleanup after a failed spill check. Collection reads the [approved model digests](../../reports/2026-11-28-local-decision-allowlist.json) and [ordered word banks](../../release/v0.1.1/web/banks.json). Replay reads only the saved trial and the framework code. From the checkout root in PowerShell, run

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path + [IO.Path]::PathSeparator + (Resolve-Path prototypes/framework_lab).Path
python -B examples/c4/known_halves.py examples/c4/evidence/2026-11-28-p01/kev-q8-eight-halves-baseball --replay
```

## Review

An independent reviewer replayed both the frozen and revised scripts against the research source at `cc1564db6f01bf753a019f65711caa99d323eece` and the release source at `8b677f65b10e8248bcd57c075354a0bd03f5cb46`, with socket connections blocked. All four replays reproduced the three admitted decisions, two correct choices and mean target probability 0.23926306052194013. The three residency snapshots report zero host spill. [Recorded outcomes](../../examples/c4/evidence/2026-11-28-p01/kev-q8-eight-halves-baseball/outcomes.json)
