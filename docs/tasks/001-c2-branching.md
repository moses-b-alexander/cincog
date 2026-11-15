# 001 — One controlled C2 play with faithful input branching

> Cleanup note (task 010, 13 November 2026): temporary validation artifacts and duplicate top-level exports referenced below were deliberately removed. Commands, outcomes, and source identities in this report are historical; complete experiment bundles and their canonical job/batch plans remain. See [task 010](010-cleanup-and-cloud-sizing.md).

Status: implemented; final verification and source evidence recorded below
Base commit: 4215703cb7b24764dd2a72718c557500ea082230
Brief/specification commit: setup is uncommitted; record when committed
Branch: `feat/001-c2-branching` (local, uncommitted)
Implementation owner: Codex; independent read-only subagent review

## Design brief

### Problem and intended behavior

Demonstrate that the application can record and alter one recipient's actual policy input while preserving committed physical state, then compare per-agent outcomes. Use five scripted agents and the exact fixture in `examples/c2/single-play-fixture.json`.

### Scope

Implement the single-play subset of `docs/cases/c2.md`, an explicit-phase PettingZoo environment, application-owned policy calls, a headless JSON-driven command, portable JSONL records, and a JSON comparison result. Use local scripted policies only. Full possessions, the stochastic reference game, LLM calls, C3, C1, dynamic criterion changes, and dashboards are out of scope.

### Exact fixture

Agent/result order: O_HC, OC, QB, D_HC, DC. Personnel: O=(2,2,1), D=(3,2,1). HCs send empty advice. OC commits `fixture_attack`, recommends short, and sends an empty optional instruction string. The card shows (2,2,1); its legal actual variants are deep=(3,1,1) and short=(1,3,1). DC commits `fixture_show_short_cover_deep`: appearance=(1,4,1), actual=(3,2,1).

The QB chooses deep when its delivered appearance is (1,4,1), otherwise short. Deep yields -4 yards; short yields +6. This fixture has no stochastic or disguise-cost adjustment. Offensive roles receive yards and defensive roles receive negative yards exactly once. After resolution, OC/DC each emit the same truthful text report to their own HC: serialize `{"offensive_target": executed_variant, "defensive_actual": [3,2,1], "yards": outcome}` with `json.dumps(..., sort_keys=True, separators=(",", ":"))`. Deposit those reports in HC inboxes before ending the episode. Report text is not a privileged direct-execution field in the HC observation.

The checkpoint occurs after commitments, before QB input. Reference and intervention are restored independently. Masking sets only QB's `defensive_appearance` to null. Physical appearance and actual defense remain unchanged.

| Continuation | QB target | Yards | O_HC / OC / QB / D_HC / DC returns |
|---|---|---:|---|
| Reference | deep | -4 | (-4,-4,-4,+4,+4) |
| Masked | short | +6 | (+6,+6,+6,-6,-6) |
| Masked minus reference | — | +10 | (+10,+10,+10,-10,-10) |

### Interfaces and invariants

- Maintain one source action/emission identity and separate recipient deliveries. Branch deliveries point to the same prefix source where appropriate.
- Record the transformed observation at the actual policy call; logging a masked copy while supplying the raw input is a failure.
- Policy observations and branch states are detached; sibling mutation cannot leak.
- QB never receives privileged defensive execution or a hidden defensive card ID. HCs receive no direct execution fields; after resolution, coordinator reports may assert execution details. Do not pass the full fixture configuration to unauthorized policy initialization or metadata. Coordinators get completed film only after resolution. This restriction does not prevent agents from inferring information from legitimately observed outcomes.
- Use the seven-call schedule and collection barriers specified by C2. Call-order changes inside a barrier must not reveal another current action. Final reports enter the HC inboxes before termination but are not consumed by another HC policy call in this single-play fixture. Record inbox delivery separately from actual policy-input consumption; no extra policy decision is added. The same distinction applies to terminal yardage feedback.
- Raw yardage is a world measurement. Per-agent success evaluation is a separate small replaceable function over the trace or measurement record, with explicit identity and parameters. Feedback supplied to policies is recorded separately. Do not build an arbitrary expression language or general plugin registry for this story.
- The default evaluator yields the exact table above. Demonstrate a second evaluator (positive-play indicator per side) on the same saved trace without changing actions or world outcomes. This verifies configurable scoring only; do not describe rescoring as changed policy optimization.
- Preserve prefix, continuation, and full return accounting even though the fixture prefix has zero reward.
- Reject unsupported configuration and illegal actions explicitly. Pin dependencies actually tested.

### Acceptance scenarios and required checks

1. The official selected PettingZoo API compliance check passes.
2. Exact reference, masked, and difference vectors match the table, including defensive signs.
3. Identity transformation yields zero difference for every role.
4. A cue-ignoring QB that always chooses short yields +6 offense/-6 defense in both branches and zero difference.
5. A policy-input spy confirms the exact transformed input was consumed, with no treatment marker or hidden-defense leak.
6. Mutating a restored branch cannot change the checkpoint or sibling branch. Reversing branch execution order preserves domain results; record IDs need not be identical.
7. Reversing call order within each simultaneous collection barrier preserves the scripted fixture's domain behavior and information boundary.
8. Yardage/reward occurs once; final reports enter recipient inboxes once before termination and remain unconsumed in this single-play fixture; completed episodes cannot take an extra active play. Only an actual policy invocation can produce a policy-input consumption record.
9. Saved configuration, source/action/delivery identities, actual inputs, branch ancestry, and evaluator identity support headless inspection.
10. Retrospective alternative scoring operates on unchanged trace hashes. For `positive_play`, offensive score is 1 iff y>0 and 0 otherwise; defensive score is its negative. The masking-minus-reference vector is (+1,+1,+1,-1,-1), while world yards remain -4 and +6.

Tests should verify these observable invariants, not merely reproduce implementation functions. No paid model call is required. Stop after this accepted fixture; record defects rather than expanding into the full game.

### Open decisions that block this story

None in game semantics. Ordinary module organization, selected dependency versions, and the concrete CLI syntax belong to the implementer. The full possession numerical profile is a subsequent story and cannot block this fixture.

## Implementation report

Implemented 12 November 2026 using Python 3.12.7, numpy 1.26.4, gymnasium 1.0.0, PettingZoo 1.25.0 and pytest 7.4.4. No model account or external model invocation is used.

The implementation includes the exact five-phase C2 world, typed Action/Communication decisions, BeforePhase/AfterPhase delivery rules, role-scoped initialization/observations, recorded actual policy calls, a frozen serialized checkpoint, isolated continuation/policy state, versioned separate evaluators, JSON/JSONL evidence export, a headless command and an AEC adapter over the same world mechanics. C2's fixed fixture and delivery schedule are validated explicitly. General Study/MCP/model/browser APIs and full possessions remain out of scope.

Run and rescore:

```powershell
.\.venv\Scripts\python.exe -m cincog run-c2 --fixture examples/c2/single-play-fixture.json --output runs/c2-demo
.\.venv\Scripts\python.exe -m cincog rescore runs/c2-demo --evaluator positive_play
.\.venv\Scripts\python.exe -m pytest -q --junitxml=runs/validation/pytest.xml
python scripts/check_c2_reference.py
```

The first paired run executes ten policy calls (four shared prefix plus two three-call suffixes); each inherited full trace contains seven. The choose checkpoint precedes its entry delivery and QB input. The OC instruction is pending there and delivered once in each restored branch. Final reports flush after report before cycle completion, without an extra HC decision. `CommunicationRule(mode="request")` is explicitly unsupported; it would require a newly counted call.

Acceptance mapping:

| Required check | Executable evidence |
|---|---|
| 1. Official API | `test_official_pettingzoo_api`, selected PettingZoo 1.25.0 `api_test(..., num_cycles=1000)` |
| 2–4. Exact vectors, identity, cue-ignore | `test_exact_vectors_and_controls` |
| 5. Actual input and initialization scope | `test_actual_input_spy_and_initialization_scope` |
| 6. Detached restores and branch order | `test_checkpoint_is_detached_before_entry_delivery`, all reversed branch-order cases |
| 7. Three barrier orders | Eight parameter combinations in `test_barrier_order_and_branch_order_invariance`, plus adapter same-barrier observation check |
| 8. Once-only resolution/reports/feedback/termination | `test_exactly_once_outcome_feedback_report_delivery_and_no_extra_play`, live AEC cumulative and emitted reward accounting |
| 9. Portable configuration/IDs/provenance | CLI export; `test_saved_export_fresh_process_rescore_and_integrity` |
| 10. Immutable alternate assessment | Same test invokes rescore in a fresh Python process, verifies old file hashes and exact positive-play contrast |

Additional regression checks cover failed-run restart refusal, generator-supplied rule/order preservation, nonboolean mask rejection, staged invalid batches, Unicode message encoding, malformed actions, unsupported configuration, callable custom scoring and packaged fixture equality.

Source evidence: `runs/validation/source-before-tests.json` records the base commit, tracked diff hash, hashes of untracked files and package sources immediately before final verification. The base commit alone is not the tested implementation. `runs/validation/pytest.xml` records final test results; `runs/validation/report.json` records result summary and runtime/test artifact hashes. Those local artifacts are intentionally ignored by Git. Existing setup/design files remain uncommitted and were not discarded.

The test suite passed 28 checks, including the official API test. The remaining PettingZoo warning recommends generic numbered agent names; the specified C2 role names are intentionally retained. No acceptance requirement is omitted. The AEC adapter accepts unused reset metadata for protocol compatibility, encodes Unicode actions and role-scoped JSON observations in bounded numeric spaces, and exposes no model-call ledger because it cannot observe an external caller's actual policy invocation. The application runner owns and verifies that actual-input ledger.

The local environment was created with `python -m venv --system-site-packages .venv` to reuse installed pinned numerical/test dependencies, followed by installing PettingZoo 1.25.0 and the editable project. The README documents an ordinary isolated environment for fresh installs. No global package versions were changed.

## Review

An independent read-only subagent ran the original 23-check suite and reproduced four missing cases: failed-run restart, exhausted communication-rule iterator, exhausted branch-order iterator, and silent string-to-boolean intervention coercion. All were fixed and covered by regressions. The reviewer found no default-path defects in input masking/initialization scope, barriers, branch isolation, once-only rewards, final report delivery or saved-trace rescoring. Final review confirmation is recorded in the validation report. Four fresh expertise-user walkthroughs are summarized in proposal 004; those walkthroughs are design evidence, separate from executed tests.
