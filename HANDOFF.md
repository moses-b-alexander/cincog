# Current handoff

## Study status · December 4, 2026

**C4 Missing Letters is published.** Use `missing-letters-p01-2026-12-01` for the three-study panel. It covers 47 checkpoint digests, 1,739 scored conditions, 1,551 distinct native replies and 188 reused responses. The standalone Kev BASEBALL example (`icvxnwvl`) has three decisions on one target and its own replay. The Explorer links the exact menus, vectors, schedule and replay downloads. [Explorer](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/) · [Methods and downloads](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/methods.html)

The publication used the `pre-0.1.1` engine at `07adaea` and a separately frozen December 1 collector. The engine and the earlier November panel were merged into `main` on December 4. For publication replay, use the December archive. For the earlier frozen design and local collector, start in the C4 directory. [December replay archive](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/evidence/records.zip) · [Repository C4 guide](examples/c4/README.md) · [Merge record](https://github.com/moses-b-alexander/cincog/pull/2)

**C2 and C3 are in development.** C2 has an executable football fixture and a registered paired-possession study. The next communication experiment is in design. C3 has a three-sprint software-maintenance pilot. Its comparative workload and credit rules remain open. [C2 case](docs/cases/c2.md) · [Registered studies](docs/registered-studies.md) · [C3 case](docs/cases/c3.md) · [Pilot evidence](docs/research/c3-pilot-summary.md)

## November Missing Letters runs

The November 29 rerun using the D: model store reproduced all 1,551 baseline replies. Ollama listed equivalent settings in a different order, changing the recorded `view_key` in 296 scored rows covering 264 distinct requests. Offline replay reproduced all six exports from that rerun. The November 28 Kev pilot also has its own records. [Migration comparison](examples/c4/evidence/2026-11-29-p01/full-47-native/verification/README.md) · [November 29 results](docs/research/2026-11-28-missing-letters/2026-11-29-results.md) · [November 28 Kev pilot](docs/tasks/c4-kev-known-halves.md)

## Release and earlier handoffs

The November 24 release review and targeted authoring review are complete. The manually started review replaced the scheduled run. Cincog 0.1.0 uses the Python object API, a local study registry and separate installed study modules. Start with the [registered study guide](docs/registered-studies.md), [release evidence](docs/tasks/038-registered-studies-release.md) and [0.1.0 release assets](https://github.com/moses-b-alexander/cincog/releases/tag/v0.1.0). The local **System One Game Design** chat has the [research continuation brief](docs/handoffs/2026-11-23-astra-ultra.md).

**November 24 prompt editor.** Integration source `9fbde2a` applies the qualified Baidu newline rule before ASCII64 tokenization and records the intervention. The ordinary scorer defaults to automatic edits on ASCII64. The durability study defaults to its original control and checks the saved policies of all requested checkpoints before model lookup or inference. The one-clue live comparison matched the earlier token prefix and action codes. [Acceptance evidence and limits](docs/tasks/037-model-prompt-edits.md)

**November 24 durability study.** The opt-in `ascii64` codebook and compressed-record support passed local integration review at `cb35c5e`. Decimal remains the default. The installed package replayed 864 primary decisions, 27 additional Baidu decisions under a newline template, and eight earlier native or decimal decisions with network connections blocked. The study tests repeatability over nine clues. Keep the two template conditions separate in any analysis. [Study methods and integration checks](docs/tasks/036-c4-cross-backend-durability.md)

**November 24 staging review.** Local `codex/staging-0.1` includes the finite-choice scorer at `64572a2` and its verification report at `5b518f2`. Read `docs/tasks/035-finite-choice-scoring.md` on that branch. The release owner reran all 58 lab tests and the 60-decision historical archive. The installed wheel replayed eight decisions across five private records with socket connections blocked. Phi reports next-token probabilities conditional on the offered codes and retains their raw vocabulary mass. Kev reports its native distribution over the offered actions. A fresh live Phi call can produce a different vector. Use the saved record for exact replay.

The 0.1 package now includes the author guide's three-strategy JSON example. Keep the private phone packet and raw model receipts out of release attachments.

The [November 26 intermediate handoff](docs/handoffs/2026-11-26-system-one-intermediate.md) supplies verified C4 and C2 evidence for the subsequent 0.1.1 presentation.

**November 23 study handoff.** The completed five-checkpoint C4 sweep is on the local 0.1 staging line at `523e6a6`. Its 15,000 verified decisions cover 104 distinct model-visible inputs per checkpoint. Every repeated input within each checkpoint gave the same full vector. Use these receipts to rescore fixed choices and to compare selection policies. New interventions on prompt wording, delivered formatting, menu order or bank membership need new paired model calls. [Design boundary](docs/design.md) · [Evidence and commands](docs/research/c4-native-choice.md) · [Next experiments](docs/future.md#system-one-experiments-after-the-baseline)

The report watcher exited after verification. To resume exploring the saved data, open `runs/c4-native-s1-15000/analysis/target_explorer.html` locally. The viewer runs from the file and requires no inference or server. The phone edition uses private, cloud-stored static snapshots.

This branch contains the JSON-only Python, Nagini and LangGraph prototype for C4 and fixed-personnel C2. The [current example](examples/json_agents/README.md) includes setup and offline replay. The [qualification report](docs/tasks/029-json-agent-contracts.md) records 250 accepted first attempts, the proof boundaries and the two mixed reviewer/user groups. The earlier three-branch C4 comparison is historical.

Merge review, 15 November 2026: the user subsequently authorized reviewing and merging [PR #1](https://github.com/moses-b-alexander/cincog/pull/1) into `main`, with fresh hierarchical review teams before and after. See [task 013](docs/tasks/013-merge-review.md) for the four pre-merge findings, fixes, tests and review evidence. This authorization supersedes earlier no-merge statements. GitHub and Git history identify the final merged revision; retained local experiment files remain ignored.

Delivery update, 15 November 2026: the user authorized review, commit and push of the existing implementation on `feat/001-c2-branching` to `origin`, using this checkout. See [task 012](docs/tasks/012-review-commit-push.md) for current verification, independent review and the narrow concurrency-binding fix. Use Git history for the delivered commit identity. Earlier statements about uncommitted work and no pushes describe the historical tasks, not the current authorization. Local experiment records remain ignored and must be preserved.

Status: tasks 001–011 complete on local `feat/001-c2-branching`; task 011 delivered the continuation handoff and a regular-chat copy of the cloud breakdown. C2 rules live in `src/cincog/c2.py`; shared phase/runtime code remains generic. Local Ollama, plaintext authoring, sampled repeated plays, bounded batches, custom controller MCP and browser tracking are implemented. Hosted-provider/participant MCP adapters and cloud hosting remain future work.

The [November 13 continuation brief](docs/handoffs/2026-11-13-continuation.md) preceded task 012. It covers the canonical workspace, implemented versus proposed features, exact C2 rules, model/history/concurrency limits, retained evidence, UI semantics, scientific caveats, cloud findings and next work. Canonical repository: `C:\Users\rudig\Documents\py\cincog`; the `coordination-framework` directory is historical material. Preserve the existing implementation and local experiment records; use the repository's `.venv\Scripts\python.exe`.

Project: **Cincog — Communication IN Coordinated Games**.

Architecture update, 12 November 2026: read `docs/proposals/003-phase-core.md` for the user's current phase-cycle API direction and `003-browser-evaluation.md` for the browser workflow. `003-role-walkthroughs.md` records five simulated user reviews. A proposed JSON Schema/example/checker lives under `docs/proposals/phase-core/`; it validates documents only and is not runtime implementation evidence. Task 001 remains the bounded exact C2 acceptance story. Do not implement the superseded free-scheduling API from proposal 002.

## November implementation assignments

Task 013 covered the review and merge with independent post-merge confirmation. The task 012 delivery paragraph below records the preceding assignment.

The preceding delivery is recorded in `docs/tasks/012-review-commit-push.md`. Task 011 copied the GPU breakdown into a regular ChatGPT conversation outside projects: Cincog GPU and cloud breakdown. A new development chat should use the continuation brief and current review report; no successor feature or paid resources were started.

Task 010: `docs/tasks/010-cleanup-and-cloud-sizing.md`. Unnecessary validation artifacts, backups, the single-actor smoke output, duplicate top-level exports and the unused Claude launcher were removed at the user's request. All 25 files in the complete Ollama job and relay comparison were verified byte-identical. `runs/` now contains only those records and empty framework deletion state; service logs moved to `.cache/cincog/`. Future QA output belongs in `.pytest_cache/`. Cloud research is in `docs/cloud-options.md`; no provider was provisioned and no model inference was launched.

Task 009 is in `docs/tasks/009-permanent-delete.md`. Delete removes selected experiment files from disk after two separate confirmations. Shared-batch siblings remain; the last deletion keeps a minimal deleted-status receipt. Task 008 sets the new C2 default to less than 10 yards over the last four complete plays, with no cap; any window n first compares after complete play n. The logo opens the framework workflow guide. Required terminal rules, plan/experiment v2 with legacy finite support, selected-experiment agent graph and UI decimal precision are implemented. Run `python -m cincog track --root runs --port 8765`; see `docs/tracker.md`, `docs/model-controls.md`, `docs/cloud-options.md`, the README flowchart and `docs/architecture.puml`. Batch/run/comparison outputs use UUIDs; returned paths identify concrete results. The retained 28-call batch has 6 numerically accurate rounded reports and 2 without numbers, but its strategic explanations are not validated. It has no treatment arm. Earlier C2 reference/masked pairs changed QB observation, not QB reporting; those bundles were already absent before task 010 cleanup.

Next user priorities: live-tracking check, finalize distribution/sample/reward contract, convenient cloud models near $40/month, then an invented flexible C3 coding-task case. No cloud deployment or C3 implementation was authorized for this iteration. Codex and its subagents performed this work; Claude Code was not invoked. No commits/pushes.

Task 003 choices remain: count-based allocation distance subtracting unavoidable roster imbalance, normal SD 2, draw clipped to 0–10. `docs/local-experiments.md` is the agent execution workflow. The real test completed 28 participant decisions via native Ollama, launched through the controller MCP interface; participants do not yet receive MCP tools. Do not repeat paid/large runs or restart completed work without a new assignment.

The user authorized generalizing the completed fixture and moving C2-specific code into `c2.py`. Read `docs/tasks/002-general-runtime.md` and `docs/runtime.md` for the resulting API and evidence. Preserve all task 001 behavior while extending generic code; do not reimplement the completed stories.

Task 001 is complete: one controlled C2 play using five scripted agents, exact factual/masked returns, actual-policy-input recording, detached branching, and configurable scoring over saved traces. Read its Implementation report and Review before changing this baseline. The README contains working Python/CLI commands; proposal 004 records phase-attached communication delivery and the latest user walkthroughs.

Read `AGENTS.md`, `docs/design.md`, the task brief, and `examples/c2/single-play-fixture.json`. Use `docs/cases/c2.md` for phase and observation details. `docs/cases/c3.md` describes an intentionally open extension example, not another implementation task.

Current implementation owner: Codex, with independent read-only subagent review. A later implementer can continue through the same file-based protocol. Do not restart task 001 from scratch or expand into paid model calls without a follow-up assignment.

## Definition of completion

The task's required checks pass, the headless fixture can be reproduced from the documented command, and the Implementation report identifies the source tested, actual check results, and any deviations. Task 002 is the bounded generalization after the single-play fixture. Repeated stochastic plays and rolling terminal rules are implemented; a complete football possession with downs/field position is not. Arbitrary natural-language mechanism compilation, hosted participant adapters and the complete research framework remain future work.

Use the existing local `.venv` or install the pinned project dependencies. `pyproject.toml`, `src/cincog` and `tests` now provide the runnable package and checks. No paid model calls are required by the fixture.

## Local coordination

Shared files are the optional cross-tool handoff interface. No automatic Claude Code dispatch is installed. If the user launches Claude Code, it can read this assignment and record its work here; Codex can review the resulting diff. The browser watches experiment records, not external coding-agent sessions. See `docs/workflow.md`.

The setup itself does not start implementation, create a commit, or publish anything. Launch an existing Claude Code session in this repository and point it to this handoff; task 010 removed the unused launcher script.
