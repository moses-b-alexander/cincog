# Task 008 — recoverable deletion and four-play stopping

> Cleanup note (task 010, 13 November 2026): temporary validation artifacts and duplicate top-level exports referenced below were deliberately removed. Commands, outcomes, and source identities in this report are historical; complete experiment bundles and their canonical job/batch plans remain. See [task 010](010-cleanup-and-cloud-sizing.md).

User requested Delete alongside Export to clear experiments, plus a 10-yard stopping threshold over four plays with a generalized n-play warmup.

## Implementation

- Delete beside Export names the selected experiment and its runs/branches in a confirmation. It removes that view from the tracker; saved files remain on disk. A collapsed Deleted experiments list provides Restore. No real user experiments were deleted during implementation.
- A small atomic marker per experiment ID under `.cincog-deleted` records visibility. Shared batch manifests, other experiment runs, paired branches, checkpoints and evidence hashes are untouched. Detail/export requests for deleted IDs return 404 until restored. Markers survive tracker restart.
- Active/unknown batches cannot be deleted. Same-origin, exact loopback host/port and per-server-token checks protect mutation routes; GET never mutates. Metadata paths are checked against the tracker root and cannot redirect through links.
- Both C2 Python defaults and the promptable plan/example now use `rolling_sum_below(metric="yards", window=4, threshold=10)`. There is no cycle cap. Explicit older configurations and historical records keep their own values.
- For any `window=n`, outcomes accumulate during completed cycles 1 through n−1 with `eligible=false`, `samples_collected` and `warmup_remaining`. No stopping sum/comparison is produced before the complete window. The first comparison uses cycles 1 through n immediately after cycle n; thereafter the window advances by one. Equality continues. All phases, final report deliveries and cycle rewards complete before evaluation.

## Review and validation

An independent read-only SWE reviewer recommended selected-view deletion to avoid breaking shared batches. Backend/terminal review found no blocker. Its frontend race finding was fixed: a requested refresh is queued when another poll is in flight, including when automatic refresh is paused. Deletion errors now appear inside the confirmation dialog; generic warmup language uses cycles.

- Targeted stopping/tracker/deletion checks: **32 passed in 12.60 seconds**.
- Full suite: **104 passed in 38.97 seconds**, one existing PettingZoo agent-name advisory. Command: `.venv\Scripts\python.exe -m pytest -q --junitxml=runs/validation-008/pytest.xml`.
- `node --check src/cincog/ui/app.js` passed.
- General warmup tests cover n=1,2,4,7; default-four strict equality and sliding window; checkpoint continuation; no-cap/manual cancellation.
- Deletion tests cover sibling isolation, unchanged file hashes, restart persistence, restore, whole comparison view, active/unknown rejection, malformed IDs, token/origin/Host rejection and deleted export blocking.
- Default plan with mock Ollama transport: both replicas completed after four cycles, without live-model calls or failures.
- Isolated browser fixtures under `.pytest_cache/ui008`: two scripted experiments each completed four cycles. Delete/restore passed while refresh was paused. An intentionally held catalog request reproduced the concurrency case: a forced refresh queued, drained after release and displayed only the surviving sibling; restoration returned both. Real records were not deleted.

Final source fingerprints and browser evidence are in `runs/validation-008/report.json`. The implementation remains uncommitted on the existing branch. No paid resources, live-model calls, commits or pushes.
