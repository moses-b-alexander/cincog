# Task 027 — The same five models on three C4 implementations

## Implementation report

On 20 November 2026, each local branch ran 25 fresh C4 assignments. The three branches ran concurrently, grouped by model so that all three could use the same loaded model before advancing. The measured run took 147 seconds and made 487 local model calls. Each branch includes its C4 core, the common runner, frozen schedule, build and proof entry point, and its own compact results.

| Local branch | Tested code commit | A admitted | C tools admitted | C JSON admitted | Calls |
| --- | --- | ---: | ---: | ---: | ---: |
| `codex/c4-verus` | `dfe38b8acd762b3f3925a1c7e196996bbe852f1d` | 19/25 | 44/57 | 55/57 | 162 |
| `codex/c4-liquid` | `84aa7e4b247e1392ed17f8adec87ffc70b29caa4` | 19/25 | 44/57 | 55/57 | 162 |
| `codex/c4-nagini` | `c7dbccd5e0d2e7abe5b1ffdcb4a4adff5935b5bb` | 19/25 | 44/57 | 56/57 | 163 |

The original live entry point in task 023 always called Python. Here every live trial dispatched domain admission, delivery, and scoring to its own branch's core. Rust compiled its catalog into the executable. Haskell loaded the same catalog and resolved words into phase-indexed tools. Python used its native catalog and projection. Both participants saw bare-word tool names on the wire and the core resolved those names directly. All three used the same LangChain transport, original-wire validation and LangGraph retry loop. A nullary native call to an advertised word, or a single-field JSON object containing a bank member, admitted a decision.

### What happened at the tool boundary

| Receiver model | Issued per interface per branch | Tools admitted on each branch | JSON admitted, Verus / Liquid / Nagini |
| --- | ---: | ---: | ---: |
| Qwen3 8B | 15 | 15 | 15 / 15 / 15 |
| Llama 3.2 3B | 15 | 15 | 14 / 14 / 15 |
| Phi-4 Mini 3.8B | 6 | 0 | 6 / 6 / 6 |
| Qwen2.5 3B | 15 | 14 | 15 / 15 / 15 |
| Granite 3.3 2B | 6 | 0 | 5 / 5 / 5 |

All three branches admitted 15/19 C tool decisions with the whole word, 15/19 with the first half retained and 14/19 with the last half retained. All admitted 19/19 JSON decisions with the first half retained and 18/19 with the last half retained. Whole-word JSON admissions were 18/19, 18/19 and 19/19 respectively. Each branch had six exhausted tool senders (three Phi and three Granite), leaving 36 planned C slots blocked. These are excluded from the issued denominators.

The one final admission difference is visible in Llama's verbatim response. All branches gave it the whole word `fireball` and received `{"word":"fireworks"}` on the first JSON attempt. The retry request bodies were byte-identical. The Verus and Liquid runs received `fireworks` again. The Nagini run received `firework`, a registered word, and admitted it. The lookup rule yields the same verdict for each supplied word on all branches.

Of 161 attempt slots common to all three live runs, 136 had identical requests and 123 of those produced the same normalized candidate on all three. A candidate includes assistant text, the proposed function name and its arguments. It omits provider-generated call IDs. The first Qwen3 sender was another example: identical 9,410-byte requests with seed 11001 yielded `football` on Verus and Nagini and `snowball` on Liquid. These choices changed later receiver inputs. The traces locate the differences in the model service's returned message. They cannot distinguish effects of scheduling, sampling or other details of the inference implementation.

### Protocol and validation

The original local five-model inventory and templates matched task 025. All 161 historical request bodies passed the new expected-request check before the measured batch. Sender seeds were 11001–11005 and receiver seeds 22001–22005, with 100000 added on the single allowed retry. The 13 tool and 12 JSON sender assignments per branch used the existing alternating schedule. Each accepted sender fed the whole-word control and both elisions, each crossed with tools and unrestricted JSON syntax. The runner validated membership on receipt. Temperature was 0.7, context 8,192 and maximum generated tokens 128.

The three verifiers each accepted the executable projection (or its statement-preserving contract translation for Nagini) and rejected a wrong-half mutant. An independent parity check ran 858 assertions per implementation. These covered every word at A and C, prefix rejection, the complete projection table, matching and mismatching scores, and malformed actions. The common catalog, protocol, transport, schedule, trial runner, word bank and dependency declaration matched byte for byte. The proof covers the projection arithmetic. The network, admission and retry boundary is checked by executable tests and trace replay.

The first preflight made seven calls per branch and exposed a tuple/list discrepancy in the auditor's comparison of a live object with its saved JSON representation. We corrected the auditor to check the serialized representation, kept the three preliminary receipts separately, and started the measured batch fresh. The 21 preflight calls are excluded from the 487. All 487 measured responses reported HTTP 200 and had distinct timestamps and raw response hashes. One generation reached its token budget. The nine combinations of source records and replay implementation reproduced all 25 blocks each, including the exact fragments, admission decisions, retries and terminal outcomes.

### Reproduction and records

All three branches start at `879a94c46f3bfd050978236456b503033053754c`. Worktrees live in `C:/Users/rudig/.codex/worktrees/c4-{verus,liquid,nagini}/cincog`. Each branch's `examples/c4/README.md` contains its build, verification, live run and offline replay commands. `examples/c4/results.json` lists the tested commit, per-assignment raw hashes, admissions and audit coverage. The original checkout retains the local toolchains and the experiment output under `.cache/c4-027/`. The original task 025 plan SHA-256 is `e0a0b2c2532eb3d4f83757e4318cb9072c4b54c0beabdc7e8940a50898fa74ea`.

| Artifact within `.cache/c4-027/` | Content |
| --- | --- |
| `runs/{verus,liquid,nagini}/m?-t?.json` | Each assignment's full HTTP requests, original responses and corresponding game decisions |
| `{verus,liquid,nagini}-records.zip` | Individual branch archives, each with 25 records, the plan and a proof receipt |
| `comparison.json` | Counts by model and elision, matched pairs, domain dispatch counts and archive hashes |
| `replay.json` | All nine cross-replay results |
| `build/{verus,liquid,nagini}/verify.json` | Executed verifier commands and diagnostics, including the negative controls |

Commands used from the primary checkout, in addition to the branch-specific `backend.py verify` commands:

```powershell
& '.cache/c4/venv/Scripts/python.exe' -B .cache/c4-027/parallel.py
& '.venv/Scripts/python.exe' -B .cache/c4-027/compare.py
& '.cache/c4/venv/Scripts/python.exe' -B .cache/c4-027/replay_all.py
```

## Review

Independent Astra reviews confirmed the historical schedule, actual dispatch paths and byte-identical shared files. Reviewers recounted all 75 records from wire responses, checked the 2,574 parity assertions and identified the exact payloads behind the differing admissions. The measured batch supports equivalent deterministic handling of the observed inputs in all three cores. The small, paired live sample and shared local inference service do not support ranking languages by model behavior or speed.
