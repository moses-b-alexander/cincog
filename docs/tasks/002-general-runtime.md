# Task 002 — Generalize the runtime and isolate C2

> Cleanup note (task 010, 13 November 2026): temporary validation artifacts and duplicate top-level exports referenced below were deliberately removed. Commands, outcomes, and source identities in this report are historical; complete experiment bundles and their canonical job/batch plans remain. See [task 010](010-cleanup-and-cloud-sizing.md).

User request, 12 November 2026: generalize the first implementation and move C2-specific code into `c2.py`. This authorizes extracting the shared runtime beyond task 001's original fixture-only boundary. Preserve task 001's exact game and information semantics.

## Implemented boundary

- `core.py`: immutable phase/channel/experiment definitions, separate actions and communications, phase-bound delivery rules and structural JSON round trips.
- `world.py`: fixed phase cycles, participant barriers, staged in-memory action commits, communication queues/inboxes, event ledger, explicit sparse rewards, cycle-end hook and data snapshots.
- `runtime.py`: Python policy calls, actual-input recording, observation interventions, arbitrary phase-entry breakpoints, detached continuations and explicit policy restoration.
- `tracking.py`: shared source/binding provenance, named comparisons, hashed JSON/JSONL export and separate saved-trace rescoring.
- `evaluation.py`: user-supplied measurement evaluators, actor-set validation and additive prefix/continuation assessment.
- `c2.py`: all five-role/football constants, exact fixture loader, world observations/rules/reducers, scripted policies, masking, named scorers, C2 conveniences and numeric PettingZoo adapter.
- `examples/relay.py`: independent two-actor/three-phase case using the same generic engine and tracking code. This does not define C3.

There is one decision barrier per phase visit. Configured cycles preserve world state and policy memory. No general graph scheduler, intra-phase ticks, prompt compiler, custom MCP server, provider integration, browser UI or full possession game is introduced.

## Compatibility

Existing top-level C2 convenience imports, CLI commands and `cincog.pettingzoo.C2AECEnv` remain available. Internal domain definitions now belong to `cincog.c2`. Unknown phase/channel references are checked when bound to an experiment; standalone boundary names are no longer restricted to C2.

Checkpoint layout advances to `cincog.checkpoint.v2`, including case configuration and explicit bindings. Old v1 fixture checkpoints require regeneration; old C2 trace bundles remain rescorable. Generic execution uses the standard library; pinned C2 numerical/PettingZoo packages move to the optional `c2` extra. Install the complete test setup with `pip install -e ".[c2,test]"`.

## Acceptance and implementation report

Implemented on the existing dirty `feat/001-c2-branching` checkout without discarding earlier setup/design files, making commits, pushing or calling paid models. One implementation writer; independent read-only review.

The 41-test suite passes, including all 28 C2 acceptance/regression checks and the official PettingZoo API test. New checks exercise a different actor/phase/channel vocabulary, JSON spec round trips, before/after delivery without extra calls, sparse cycle-end rewards, later-cycle checkpoints, memory isolation, prefix return accounting, exact transformed inputs, failed system/reducer rollback, invalid bindings, arbitrary named comparisons, fresh-process generic rescoring and export path/hash checks.

The existing phase-reference tests were moved to experiment binding validation; no C2 game or information acceptance criterion was removed. The Unicode test uses an escaped emoji literal to preserve the same NUL/emoji payload across Windows encodings. One initial run exposed an accidental encoding conversion during the file move; it was corrected before passing verification.

Executed commands:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=runs/validation-002/pytest.xml
.\.venv\Scripts\python.exe examples/relay.py --output runs/relay-generalized
.\.venv\Scripts\python.exe -m cincog run-c2 --output runs/c2-generalized
.\.venv\Scripts\python.exe -m cincog rescore runs/c2-generalized --evaluator positive_play
.\.venv\Scripts\python.exe -m cincog rescore runs/c2-demo --evaluator positive_play
.\.venv\Scripts\python.exe scripts/check_c2_reference.py
git diff --check
```

The relay's hidden-minus-visible returns are `{"sender": -1, "receiver": -1}` and its separate scaled assessment is -2 for both actors. Three actual calls create two inherited two-call trajectories. C2 retains the exact (+10,+10,+10,-10,-10) contrast and (+1,+1,+1,-1,-1) positive-play rescore, including rescoring the pre-refactor bundle. The reference-data validator passes; it remains data validation, separate from runtime evidence. The only test warning is PettingZoo's existing recommendation for numbered role names.

Exact tested source is recorded in `runs/validation-002/source-before-tests.json`: base commit, tracked diff identity, untracked file hashes and package hashes. `pytest.xml` and `report.json` record the final result and artifact hashes. These local artifacts are ignored by Git. The base commit alone is not the tested implementation. Example bundles retain the source identity at their individual execution times.

An offline editable metadata refresh without build isolation initially failed because the existing environment lacks setuptools. The ordinary isolated editable build initially hit restricted-network DNS failure, then succeeded with network-enabled execution: `python -m pip install --no-deps -e .`. The local editable package metadata now declares C2 dependencies only under the `c2` extra. No global dependencies are changed.

## Independent review

The reviewer independently ran the initial 39-test suite. It confirmed the extraction was meaningful and found three tracking issues: available messages were labeled exposed after input redaction; execution labels came from world type instead of policy runner; external user code was absent from source provenance.

All three were fixed. Available and final-input exposure references are separate, unresolved projections use null, generic C2-world runs retain the generic policy label, and world/policy/intervention binding source/file hashes accompany each continuation and its prefix. The reviewer rechecked the fixes and ran three targeted tests successfully, with no remaining blocking findings. The final suite contains 41 tests.

Best-effort provenance does not capture closure state, transitive external dependencies, remote tool implementations or neural state. Reducer rollback covers local memory only. These limits and the extension contract are documented in `docs/runtime.md`.
