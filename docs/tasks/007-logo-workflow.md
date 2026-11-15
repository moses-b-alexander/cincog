# Task 007 — workflow navigation and activity timestamps

> Cleanup note (task 010, 13 November 2026): temporary validation artifacts and duplicate top-level exports referenced below were deliberately removed. Commands, outcomes, and source identities in this report are historical; complete experiment bundles and their canonical job/batch plans remain. See [task 010](010-cleanup-and-cloud-sizing.md).

User requested removal of the Cincog tab and opening its workflow page through the top-left logo. They also asked whether a live run should be visible because the latest records appeared around 9 p.m.

## Implementation

- Removed the Cincog entry from experiment tabs. The logo opens the existing workflow guide at `#workflow`; a direct link/reload preserves that view. Selecting an experiment returns to its records.
- Idle status explicitly reads “No experiments running · viewing saved records.” Poll time is labeled “Last checked” with the browser timezone. Run activity includes date, time and timezone offset.
- Read-only timestamp audit confirmed the only real Ollama batch completed November 12, 2026, at 9:37:50 p.m. EST (`2026-11-13T02:37:50.374980+00:00`). No new live-model run was launched during tasks 006 or 007.

## Validation and review

`node --check src/cincog/ui/app.js` passed. Browser checks cover logo navigation, removal of the Cincog tab, explicit inactive status, dated/zone-labeled run events, direct workflow loading and return to experiments. A separate read-only subagent verified event timestamps and statuses against the saved journals. No Python/runtime changes; the previous 90-test suite remains the runtime validation. No model calls, record deletion, commits or pushes.

Exact UI file hashes, base commit and browser results are recorded under `runs/validation-007/report.json`.
