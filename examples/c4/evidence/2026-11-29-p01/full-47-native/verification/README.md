# November 29 model-store migration test

**Cross-run byte comparison — FAIL.** The complete C: and D: `results.json` files differ. **Independent D: replay — PASS.** With sockets blocked, a fresh extraction of the D: archive verified 11,905 members and reproduced all six D: export files byte-for-byte, including the archive itself. [C: results](https://github.com/moses-b-alexander/cincog-experiments/blob/fc778ee3cafd472f9cabb3a5fd1e5e4b7601c8eb/site/suite/results.json) · [D: results](../export/results.json) · [Replay transcript](replay.txt)

| Untouched file | Bytes | SHA-256 |
|---|---:|---|
| C: baseline at `b1a240c` | 5,251,906 | `6548c20776e1b6eb3178963fa5bb148f1ae13cbbe6af7b2c58b9baf53bc3e8b7` |
| D: fresh collection | 5,251,906 | `95430a40142f3139aeb20148a339d5e2078dec579da70a268e3b95fe55ecaf07` |

## What differed

The first difference is byte offset 6,244, counting from zero. It falls in logical row 1, checkpoint `aminroudaki/decisio-gemma-tuned:q4_k_m`, target REPEAL, clue REAL, middle pair deleted, rule hidden. The field is `/outcomes/0/view_key`, the hash the collector uses to identify a request together with its checkpoint settings.

| C: value | D: value |
|---|---|
| `ca32b06e15c8ff9394458ecfb35fb3dcc49e0985e15238e48b125d799e6ccb8d` | `97209f7800897759e82fa8f83a4fedd0c575e20bb5d889a0c0634c2a33ce9dd2` |

Ollama returned the first checkpoint's parameter lines in the order `num_ctx`, `stop`, `num_batch` on C: and `num_batch`, `num_ctx`, `stop` on D:. The three values were identical. The original collector included that display string verbatim in the hash. We reproduced both hashes directly from each run's saved settings and request. Across all 141 blocks the effective values matched, including the ordering of multiple values for the same parameter name. The display order changed in 24 blocks, spanning eight checkpoints.

The affected checkpoints were `aminroudaki/decisio-gemma-tuned:q4_k_m`, `aminroudaki/decisio-v3:q4_k_m`, `ASymptOmatik/d3-q4_K_M:27b`, `kev:4b-q8_0`, `kev:9b-bf16`, `kev:9b-q4_K_M`, `turintech/clef-artemis:iq4_xs` and `turintech/clef-flash-artemis:iq4_xs`. Each contributed 37 changed rows. By study the totals were 128 for six-letter deletion, 72 for halves and 96 for alternating.

In total 296/1,739 logical rows, representing 264/1,551 distinct native decisions, have a different view key. All 17,884 differing byte positions fall within those 296 digest strings. All 1,551 raw request bodies and original HTTP response payloads were identical, including every chosen word, ordered probability vector after alignment, native confidence and token count. [Byte-offset check](byte-offset-check.json) · [Full comparison](comparison.json) · [Every changed field and both values](results-differences.jsonl.gz) · [Parameter order by block](settings-diagnosis.json)

## Execution on D:

Before starting, we verified the C: export against the Git blobs at `b1a240c`, its checksum inventory and the pinned results digest. All frozen input bytes, qualification records, serving digests, runner and adapter matched. The original runner was SHA-256 `f7b5bf89c4d36c0064c9f596e30416c9cc10531a8272a1e0247eb9982ca734e4`. The two manifests identify different checkout revisions. The input digests recorded by the collector were identical. [Baseline checks](baseline-checksums.json) · [D: manifest](../manifest.json)

The live Ollama 0.40.19 process on port 11434 logged `D:\Ollama\models` at startup. All 72 canonical and serving tags resolved through the live API to blobs under that directory. Their native manifest digests matched the baseline. The preflight checked the sizes of the 132 referenced blobs and hashed 74 smaller blobs. The before-and-after listener checks identified the same PID and process start time. The service was empty at both boundaries. [Preflight](store-preflight.json) · [Postflight](store-postflight.json)

| Study | Fresh native decisions | Reused scores | Admitted / scheduled | Correct, both runs |
|---|---:|---:|---:|---:|
| Six-letter deletion | 705 | 47 | 752/752 | 179 |
| Eight-letter halves | 423 | 0 | 423/423 | 213 |
| Eight-letter alternating | 423 | 141 | 564/564 | 199 |

The clean D: run issued 1,551 new requests between 19:47:00 and 20:34:10 EST. All returned HTTP 200 on the first attempt. Every new issuance followed the last C: reply, and all 188 reuses reference receipts inside the D: run. There were zero retries, failures, blocks, unknowns or redo entries. Each of the three offline W&B runs emitted one terminal summary. Peak observed model host spill matched C: at 14,508,590,365 bytes. D: collection took 47 min 10 s, compared with 40 min 19 s on C:. [D: ledger](../export/coverage.json) · [Redo queue](../export/redo.json) · [W&B summaries](../wandb-readable.json) · [Timing tables](../timing/timings.md)

The operational comparison flags 24 strict settings differences, 296 logical key differences and their 264 underlying issuance-key differences. They describe the same display-order discrepancy at three points in the records. An independent auditor also compared the two untouched result files and all native replies. [Operational comparison](operational-comparison.json)

## Evidence locations and reproduction

After verification, the original C: raw and portable working directories were removed. Private commit `29efe39` preserves the 11 portable files. The [original public export](https://github.com/moses-b-alexander/cincog-experiments/tree/fc778ee3cafd472f9cabb3a5fd1e5e4b7601c8eb/site/suite) contains the same six C: artifacts. The preservation check below records the comparison before removal. The fresh raw evidence is under `runs/c4/2026-11-29-p01/full-47-native/`. The [default export directory](../export/) holds the D: results and their own receipts. [Original-evidence preservation check](preserved-c-evidence.json)

The local collector ran with `WANDB_MODE=offline`, `WANDB_CONSOLE=off` and `WANDB_DISABLE_CODE=true`. The collection and export used the original entry points.

```powershell
python -B -u examples/c4/run_panel.py runs/c4/2026-11-29-p01/full-47-native
python -I -B examples/c4/panel_export.py runs/c4/2026-11-29-p01/full-47-native runs/c4/2026-11-29-p01/full-47-native/export --final
```

To replay the active run or recompute the comparison, start in this verification directory. Extract the original C: export from local Git into a fresh directory.

```powershell
python -I -B verify_download.py ../export
git archive --format=zip --output=baseline-export.zip 29efe39:examples/c4/evidence/2026-11-29-p01/full-47-native_old_c_src/export
Expand-Archive -LiteralPath baseline-export.zip -DestinationPath baseline-export
python -I -B compare_runs.py ./baseline-export ../export ./new-comparison
```
