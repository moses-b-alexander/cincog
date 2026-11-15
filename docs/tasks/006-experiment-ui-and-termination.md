# Task 006 — experiment relationships, explicit stopping, and storage review

> Cleanup note (task 010, 13 November 2026): temporary validation artifacts and duplicate top-level exports referenced below were deliberately removed. Commands, outcomes, and source identities in this report are historical; complete experiment bundles and their canonical job/batch plans remain. See [task 010](010-cleanup-and-cloud-sizing.md).

User-authorized scope: selected-experiment agent/channel diagrams; semantic emphasis instead of participant colors; UI float precision (default three decimal places); a separate Cincog guide tab; designer plus R/Excel statistical review; required terminal conditions; bounded database/SWE review of storage and retention; explain the history window.

The user explicitly chose **no cycle cap**. The new C2 default stops after a full cycle when the last three actual yardage outcomes sum to strictly less than 10. Check first after play 3, then after every completed play. Normal SD 2 and clipping 0–10 remain unchanged. Existing finite records and v1 plans retain their original stopping behavior. No new live-model experiment is part of validation.

## Implementation

- Required typed `ExperimentSpec.terminal`, serialized as experiment schema v2. `TerminalCondition.after_cycles`, `.rolling_sum_below`, and `.never`; no expression evaluator or arbitrary code from prompts.
- Plan v2 requires terminal configuration; v1 finite plans remain readable/executable. Unknown totals are null, with per-cycle costs and explicit warnings. `never` also emits a Python runtime warning.
- Evaluate after final phase delivery and sparse cycle rewards; record exact window values, source IDs, eligibility and terminal reason. Next-cycle reset occurs only if another cycle begins. Cancellation stays cancelled.
- `UIOptions(float_precision=3)` per experiment and tracker `float_precision`/CLI default. Message text, exported numbers and audit comparisons retain original precision.
- Selected-experiment graph, channel boundaries/relationships and secondary capability legend. Hierarchy requires case metadata; C2 supplies it. Generic cases do not inherit C2's actor map.
- Global Cincog tab holds controller MCP, model configuration, JSON and history explanation. Neutral participant names, two condition colors, subtle quantity cells and evidence-derived “Changed instruction” badges.
- Bounded Ollama policy memory plus a separate invocation counter preserves seed derivation and legacy policy-state restoration. World journals and histories remain unbounded; this is not a constant-memory runtime.

## Review method

One implementation owner, independent designer/researcher, database specialist, SWE reviewer, and a reviewer covering R and Excel statistical perspectives. Bounded critique → revision → browser verification. This applies documented [orchestrator–workers and evaluator–optimizer patterns](https://www.anthropic.com/research/building-effective-agents), with scoped ownership informed by [Anthropic's production account](https://www.anthropic.com/engineering/multi-agent-research-system). Neither source establishes a universal UI-design SOTA.

Designer findings applied: lead with participant channels; move infrastructure to Cincog; preserve two condition colors; secondary export; collapse evidence and capabilities. Statistical findings applied: warmup labels, full-precision stopping disclosure, decimal-place/audit distinction, case-scoped explanations, and caution against pooling outcome-stopped trajectories. SWE review found no blocking terminal/checkpoint/seed issue; extra zero-history/legacy seed tests requested. Storage review is in `docs/storage-and-history.md`; no logs deleted.

## Validation

Final validation: **90 passed in 31.48 seconds**, with one pre-existing PettingZoo agent-name advisory. Command: `.venv\Scripts\python.exe -m pytest -q --junitxml=runs/validation-006/pytest.xml`. `node --check src/cincog/ui/app.js` passed. Initial targeted groups also passed (50 runtime/C2/simulation; 38 terminal/tracker/analysis).

Independent final browser review passed at desktop and 375-pixel width: C2 five-channel graph, separate relay graph, framework tab, decimal precision/original message text, paused navigation, rolling terminal evidence, and prominent never warning. A horizontal label overlap was fixed and visually rechecked; a final mobile scroll cue was added and checked. The final real tracker reload produced no console messages. Nine reviewer screenshots and the implementation screenshot are under `runs/validation-006`.

Synthetic browser fixtures were isolated in `.pytest_cache/ui006`, with zero model calls. The rolling case completed after 3 cycles; the manual case remained cancelled. Temporary tracker8766 was stopped. The real tracker remains at http://127.0.0.1:8765 (process15152 at validation time).

Tested Python files and final browser assets are recorded in `runs/validation-006/source-final.json`, alongside test hashes. Base commit `4215703cb7b24764dd2a72718c557500ea082230` plus uncommitted implementation; package-file-map identity `d3677f5cb5acb1aba671ceed6e29ab5b6fab8eda05d6ecdc360f82b46fa81ce4`. The last UI-only change was a scroll cue, checked by JavaScript syntax and final browser reload after the Python suite. JSON evidence is `runs/validation-006/report.json`. No live model calls, paid resources, commits or pushes.

Review complete: designer and R/Excel findings resolved; SWE found no blocking issue. Added and passed seed tests for zero retained history and legacy captures. Database migration and destructive retention remain proposals; no logs were deleted.

Additional end-to-end check: executed the unchanged default v2 plan with the existing mock Ollama transport in a temporary local directory. Both replicas completed naturally after 3 cycles (21 participant decisions each), with no failures or live-model calls. This verifies the default history/context settings through the selected stopping rule.
