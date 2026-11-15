# Task 009 — permanent disk deletion with two confirmations

> Cleanup note (task 010, 13 November 2026): temporary validation artifacts and duplicate top-level exports referenced below were deliberately removed. Commands, outcomes, and source identities in this report are historical; complete experiment bundles and their canonical job/batch plans remain. See [task 010](010-cleanup-and-cloud-sizing.md).

User explicitly replaced recoverable view deletion with true disk deletion and requested a second “OK, I'm sure” confirmation after Keep/Delete.

## Contract

- First Keep/Delete dialog does not remove data. Delete requests a server preview of the selected experiment's files.
- A separate second dialog names the experiment and file scope, states that deletion cannot be undone, and offers Keep or “Yes, I'm sure — delete permanently.” Only the latter submits the destructive request.
- The server requires an unexpired, one-use confirmation tied to the manifest and file inventory. It checks activity and disk scope again. The existing same-origin, loopback host/port and request-token checks remain.
- A selected experiment in a shared batch loses only its own run directories. The batch index removes its entries/configuration and recomputes aggregate counts; sibling evidence and shared authoring plans stay unchanged.
- Deleting the last experiment removes its run data, batch-local authoring plan and owner file; a minimal empty `status=deleted` receipt remains so job status does not falsely report interruption. Parent job/control records are outside the selected run-data scope.
- Comparison deletion removes the complete bundle: both branches, checkpoint, summaries and assessments. Independent comparison bundles are self-contained and remain intact.
- Root-directory removal, traversal, absolute paths, symlinks/junctions, overlapping run directories and nested experiment bundles are rejected. Resolved paths are checked before inventory and again before each removal.
- Prior soft-deletion markers remain accessible as Previously hidden experiments; they can be restored or permanently deleted. New deletions are not recoverable.
- File deletion is not an atomic filesystem transaction. If a filesystem error interrupts it, the response says files may already be removed; a fresh preview is required to retry. The owning manifest is kept until the final operation where practical.

## Verification

Implementation owner: root agent; independent read-only storage/SWE review. Only isolated scripted records may be deleted during testing; real user records must remain unchanged. Runtime terminal criteria stay at less than 10 yards over four complete plays, with generalized n-cycle warmup and no cap.

Commands, exact source identity, browser outcomes and final test counts are recorded in the completion report below and `runs/validation-009`.

## Completion report

Final command `.venv\Scripts\python.exe -m pytest -q --junitxml=runs/validation-009/pytest.xml`: **119 passed, 1 skipped in 42.38 seconds**, one existing PettingZoo naming advisory. The skipped test needs Windows permission to create a real symlink; a separate reparse-flag test passed. JavaScript syntax check passed. A pre-final focused deletion/tracker run passed 28 tests with the same platform skip.

The independent reviewer found no supported-layout blocker. Its auxiliary-metadata-directory edge case was rejected and tested. A managed-worker finalization check prevents last-run deletion while its atomic authoring-plan write is still pending. An already finalized plan does not become blocked by PID reuse.

Browser verification used only `.pytest_cache/ui009`: both Keep buttons preserved all run-file hashes; the final confirmation removed the selected run directory, left sibling files byte-identical, and updated the shared batch index. Evidence: `disk-proof.json` and the inspected `second-confirmation.png`. The temporary tracker was stopped. Real tracker31372 remains at http://127.0.0.1:8765; 3 visible and 2 legacy-hidden views were preserved. No real records were deleted by testing.

Tested base commit `4215703cb7b24764dd2a72718c557500ea082230` plus uncommitted source; package-file-map identity `ba25c06dcad745e4c4ca46aaaa291266af5b565623ceac4d948efa3b634bc9ab`. Exact hashes are in `source-final.json`. No live-model calls, paid resources, commits or pushes.
