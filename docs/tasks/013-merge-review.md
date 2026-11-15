# Task 013 — Fresh hierarchical review and merge

On 15 November 2026 the user authorized reviewing and merging PR #1 from `feat/001-c2-branching` into `main`, using fresh subagents before and after, with coding and statistical perspectives. The existing checkout and all retained experiment records must be preserved. No deployment, paid model execution or new checkout is involved.

## Implementation report

The initial PR head was `352dd4f3159aedd5992be7f6113ee1074baa0193`, based on `4215703cb7b24764dd2a72718c557500ea082230`. A fresh software-engineering lead delegated to an experimental-methods specialist and an adversarial software/security specialist. All three reviewed independently of the previous team's conclusions. Only the root agent changed implementation files.

The team reproduced four P2 defects; all were corrected before merge:

1. Comparison labels differing only by case could overwrite trace/event files on Windows; reserved device basenames were also accepted. Labels now reject both cases before any export writes, including when mutated after construction. Ordinary labels and export/rescoring remain supported.
2. Direct Python/CLI `execute_plan` could still be writing its plan after the batch marked itself completed, while deletion protection only recognized managed jobs. Last-experiment deletion now checks the batch coordinator as well as the managed worker while the plan is missing. A deterministic mock test pauses the final write and verifies rejection without changed files, then successful deletion after finalization.
3. A numeric reference to a prior `play 1` could be graded against the current play, unlike `cycle 1`. Both spellings now receive the same conservative scope check; prior-play reports are left ambiguous, while current-play matches and mismatches remain graded.
4. A failed sibling configuration hid the selected completed experiment's audit forever. After a batch finishes, analysis now depends on all replicas of the selected experiment being completed. Active batches and incomplete selected experiments remain withheld; the parent batch's incomplete status stays visible.

Game mechanics, sampling, reward/feedback semantics, seeds and stopping criteria did not change. Runtime/tracker documentation explains the corrected boundaries.

### Validation

Commands use the existing `.venv\Scripts\python.exe`. All deletion tests and scripted probes used isolated temporary directories; no real model requests were made.

| Command/check | Result |
|---|---|
| `gh pr view 1 --repo moses-b-alexander/cincog --json ...` | Open PR, expected head/base, mergeable with no conflicts; no configured CI checks or remote review comments |
| `python -m pytest -q -ra --junitxml=.pytest_cache/merge-013/premerge-pytest.xml` | Original PR head: 121 passed, 1 skipped, 1 advisory in 57.67 seconds |
| `python -m pytest tests/test_runtime.py tests/test_analysis.py tests/test_tracker.py tests/test_tracker_delete.py -q -ra` | Fixed source: 80 passed, 1 skipped in 45.30 seconds |
| `python -m pytest -q -ra --junitxml=.pytest_cache/merge-013/final-premerge-pytest.xml` | Fixed source: **136 passed, 1 skipped, 1 advisory in 80.26 seconds** |
| `python scripts/check_c2_reference.py` | Passed 54 structural/arithmetic checks; not a runtime or strategic-balance proof |
| `node --check src/cincog/ui/app.js`, `git diff --check` | Passed |
| Independent probes | Portable exports/rescoring, 24 statistical/audit checks, seven boundary checks, live/unknown/dead coordinator behavior and finalized-plan behavior verified |
| Retained records | All 25 files, 890,294 bytes match prior SHA-256 inventories; both completed collections load without discovery errors; saved Ollama audit remains six rounded matches/two no-number reports |

The skip requires Windows symlink permission; a separate reparse rejection test passes. The advisory is PettingZoo's existing naming recommendation. Some specialist-only restricted subprocess/loopback checks could not complete in that environment; unrestricted root validation is recorded separately and those restricted attempts are not claimed as passes.

Tested source is `352dd4f` plus the fixes. The 33 source/test files are captured in ignored `.pytest_cache/merge-013/final-tested-source.json` as POSIX relative paths to byte-level SHA-256 hashes. SHA-256 of `json.dumps(mapping, sort_keys=True).encode()` is `483157fc6c50c84038e203d84e41855d16e809fa49bf33a4e426ff9efe766074`. Only documentation/reporting changes follow that source snapshot; the delivered commit identifies the complete tree.

The merge uses the reviewed PR revision with a head-commit guard. Fresh post-merge reviewers will inspect the merged revision, rerun independent probes and confirm preservation; the final response and ignored `.pytest_cache/merge-013/postmerge-report.md` record that subsequent outcome. This pre-merge report does not claim those later checks have already occurred.

## Review

As the fresh pre-merge software-engineering lead, I independently reviewed the generic runtime, phase barriers, actual-input records, checkpoints and portable exports, and delegated nonoverlapping reviews to an experimental-methods specialist and an adversarial software/security specialist. We reproduced the four P2 defects above on `352dd4f3159aedd5992be7f6113ee1074baa0193`; the initial recommendation was not to merge until corrected. After the root implementer made the narrow fixes, I verified rejection before export writes and successful ordinary export/rescoring; the statistical specialist independently passed 24 focused checks and additional scope/replica probes, and the boundary specialist independently passed seven focused checks plus finalization/liveness probes. Both specialists confirmed their findings resolved, with no residual P1/P2 findings in the supported scope; the pre-merge recommendation is **GO**. Our independently reviewed fix diff had SHA-256 `2f4e4552d97acf9696610ade8b282011d50725c5ea2dc9eea8ae14cb8eb2c544`; subsequent changes were documentation only. Before recording this conclusion, I verified that all 33 current source/test files match the final tested-source map and its `483157fc6c50c84038e203d84e41855d16e809fa49bf33a4e426ff9efe766074` identity, and inspected the final root test XML confirming 136 passed, one skipped, zero failures and zero errors. The report matches our evidence; no discrepancy was found. This conclusion does not extend to real provider determinism, population-level causal claims, unimplemented adapters, or the still-pending fresh post-merge review.
