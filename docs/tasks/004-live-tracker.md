# Task 004 — live tracker, call ledger and UUID outputs

> Cleanup note (task 010, 13 November 2026): temporary validation artifacts and duplicate top-level exports referenced below were deliberately removed. Commands, outcomes, and source identities in this report are historical; complete experiment bundles and their canonical job/batch plans remain. See [task 010](010-cleanup-and-cloud-sizing.md).

## Result

Implemented a read-only local browser tracker with separate tabs per experiment configuration and batch, phase/actor/output breakdowns, per-run progress, C2 yardage chart, call inspection, message histories and full indexed JSON export. It reads actual journals; refreshing does not invoke models. The README includes a current Mermaid flowchart and `docs/architecture.puml` provides editable UML. `docs/participant-calls.md` enumerates all 28 saved decisions and quotes all 20 messages. `docs/tracker.md` documents the browser, UUID paths and OpenClaw connection.

Batch, replica and comparison directories now receive UUIDs. Reusing an output collection preserves earlier results. Returned paths identify the actual batch/bundle; seeds remain unchanged by directory identity. MCP status supports legacy/new layouts and returns batch/run identities. The browser tracks batch histories; paired comparison bundles remain file-based exports.

## Saved-run audit

The existing Ollama job `eb5e5a7aafd44500b5815e4b80abb86b` was read without mutation. Independent audit and tracker agree:

| Dimension | Actual count |
|---|---|
| Phase decisions | advise 8; commit 8; choose 4; resolve 0; report 8 |
| Participant | O_HC 4; D_HC 4; OC 8; DC 8; QB 4 |
| Decision output | 16 message-only; 8 action-only; 4 action-and-message |
| Requests | 28 participant requests, all first attempt; 1 separate authoring request |
| Domain events | 12 actions; 20 emitted messages; 20 delivered messages |
| Current-observation inclusion | 16 unique deliveries; 34 inclusions; 0 unknown-provenance calls |
| Outcome/feedback | 4 outcomes; 4 reward events; 20 feedback deliveries |

Four final head-coach reports have no later decision to enter. Current-observation inclusion is separate from inbox availability and retained provider history; none proves attention or belief change. Resolve samples/computes rewards without a model call. `runs/validation-004/participant-calls.json` contains the derived ledger; original journals remain in the legacy job directory.

## Implementation evidence

Single implementation writer in the existing dirty checkout, with independent read-only reviewers. No commits, pushes, paid model calls or account changes.

1. `.venv\Scripts\python.exe -m pytest tests/test_tracker.py tests/test_simulation.py -q`: **18 passed** before the comparison export update.
2. First full regression run: **58 passed, 1 failed**. It caught a CLI import regression: generic rescoring received a named C2 evaluator string. Restoring the lazy C2 convenience import in the `rescore` branch fixed it; tracking generic cases remains free of optional C2/agents imports.
3. `.venv\Scripts\python.exe -m pytest -q --junitxml=runs/validation-004/pytest.xml`: **59 passed**, one existing PettingZoo role-naming advisory, 38.90 seconds. The subsequent source change only aligned a UI status badge; final browser verification covered that style.
4. `.venv\Scripts\python.exe -m cincog track --root runs --port 8765`: real saved experiment served on loopback. A background tracker remains running for the user; `runs/tracker-004.log` records the URL.
5. Browser checks used gstack `/browse`. Independent review verified counts, filters, exact QB observation/OC inbox, provider request/response inspection, message boundaries, zero final-report inclusions, controller/participant capabilities, keyboard navigation, dialog focus/Escape and 375px layout. No blocking UI defect. Requested polish was applied: compact header, wrapped mobile phases/navigation, table scroll hints and a plain-language call summary.
6. A separate controlled scripted check ran two simultaneous batch coordinators against one collection with three experiment tabs, including duplicate names with different UUIDs. These updated from running/pending to completed with 14 decisions per history. Adding a fourth tab preserved the selected batch `6e51d639`. Stopping the test server preserved the last results with a disconnected/stale warning. These are UI tests, with no model calls or research-evidence claim.
7. An empty-root server showed zero tabs and the empty state. Temporary servers were stopped. Final mobile check returned viewport/document width **375/375**, with all five phases present. The browser returned to the real completed experiment on port 8765.

Controlled test data is isolated at `C:\Users\rudig\OneDrive\Documents\ChatGPT\coordination-framework\runs\tracker-qa-004-e5b5`, outside the user's tracker root. Driver and screenshots are in `runs/validation-004`.

## Review

- Call-ledger reviewer verified joins and all exact quotations; found/fixed URL-encoded call IDs, nested authoring provenance after freeze, optional-dependency imports and missing batch identity. Confirmed comparison export compatibility and documentation corrections.
- Fresh researcher/browser reviewer passed the primary flows and suggested the applied readability improvements.
- OpenClaw reviewer checked installed 2026.6.1 documentation and login help. Desktop Codex is signed in, but OpenClaw's per-agent `CODEX_HOME` prevents assuming shared authentication or chat visibility. The guide gives explicit login/model/binding commands. A plugin-status read could not initialize external state under current permissions; no connection claim relies on that check. No accounts/defaults were changed.

## Limits and source identity

The browser is read-only; Python/CLI/MCP launch and cancel. Participants use native Ollama JSON decisions, not participant MCP tools. The static capability panel is explicitly C2-specific. Lists cap at 500 records in replica/event order; full indexed JSON export remains available. Journal caches use memory and are not an unlimited-scale database. Process liveness is best effort and can be ambiguous after PID reuse. This UI adds no statistical identification or human-fidelity claim.

`runs/validation-004/source-final.json` and `report.json` record the base commit, uncommitted tree identity and individual package hashes. The base commit alone is not the tested implementation. Historical task reports retain original commands/paths as evidence; the README and tracker guide contain current commands.
