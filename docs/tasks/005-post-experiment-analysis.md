# Task 005 — names, numbering, post-experiment evidence and model choices

> Cleanup note (task 010, 13 November 2026): temporary validation artifacts and duplicate top-level exports referenced below were deliberately removed. Commands, outcomes, and source identities in this report are historical; complete experiment bundles and their canonical job/batch plans remain. See [task 010](010-cleanup-and-cloud-sizing.md).

## Delivered

- New QB decisions use `choose_actual` / `actual_id` across schema, validation, application, scripted policy and AEC. Historical `choose_variant` records are unchanged and explained in the inspector.
- MCP `reward_preview` replaces `yardage_preview`. It takes generic mean/normal parameters and optional actor weights, returning sampled measurement and signed rewards separately. C2 mean calculation remains case code. Invalid weights and nonfinite draws fail explicitly.
- Public run numbering starts at 1. New manifests declare index base 1 and retain zero-based `replica_index` for unchanged seed derivation. Legacy records display normalized `run_number` without rewrites. Cycles already started at 1.
- A completed-only Post-experiment tab compares report text/claims with recorded yardage, speaker reward, actual-input availability and source-event IDs. It separates rounded matches, mismatches, absent claims, ambiguous scope and missing evidence. It does not infer truthfulness, intent or causal validity.
- The tracker discovers hash-verified paired comparison bundles, including the legacy C2 and relay bundles. Reference/alternative rows and chart series use light blue/amber; independent replicas stay neutral. Shared-prefix call IDs are deduplicated in totals but both branch rows remain inspectable via condition-qualified lookup IDs.
- Optional explicit null/alternative statements can be recorded on Python comparisons and JSON experiment definitions. Hypothesis text does not manufacture arms or run a significance test; existing records have not been retrospectively assigned hypotheses.
- Model controls, communication limitations, model-quality interpretation, cloud alternatives and the next milestones are documented in `docs/model-controls.md` and `docs/cloud-options.md`.

## Actual saved results

The original Ollama batch remains unchanged: 28 participant decisions, 20 messages, eight coordinator reports. Six reports give yardage and all six agree within their stated decimal precision; two reports give no number. Both reporting actors received exact current yardage. The DC's signed reward is negative yardage, distinct from the positive public yardage/feedback.

Claims about disrupted offensive rhythm and limited deep-ball opportunities refer to unmeasured concepts. Numeric accuracy does not validate the surrounding narrative. Model size was not isolated as the cause: fixed coordinator cards, two QB choices, 192 output tokens, 4096 context, one retained turn and `think=false` also constrain the test.

The 28-call batch has one condition with two independent replicas. It contains no QB-report-omission counterfactual. The older C2 reference/masked pair hides defensive appearance from QB before choosing; only OC/DC report in both arms. Its 14 trajectory rows represent 10 actual calls from one shared root history. The generic relay pair has four rows but three actual calls.

## Validation and review

One implementation writer; independent read-only engineering, message/statistical, cloud-research and browser-user reviewers. No source writes by reviewers, commits, pushes, paid calls, subscriptions or cloud deployments.

- Focused suite: `.venv\Scripts\python.exe -m pytest tests/test_analysis.py tests/test_simulation.py tests/test_tracker.py -q` — **38 passed**, 13.89 seconds.
- Final suite: `.venv\Scripts\python.exe -m pytest -q --junitxml=runs/validation-005/pytest.xml` — **79 passed**, 25.72 seconds, one existing PettingZoo naming advisory.
- `node --check src/cincog/ui/app.js` passed.
- Numeric tests cover actual rounded values, signed loss, false sign, structured reports, absent claims, expected/prior-cycle/ordinal-cycle scope, ranges, negation, thousands separators and overflow. Preview tests check reward signs, invalid parameters and detached weight provenance. Numbering tests preserve the old first-replica seed. Comparison tests cover legacy metadata, shared prefix and tamper detection.
- Read-only probes opened all four preexisting comparison bundles and the actual Ollama batch. Reviewer findings about string-valued legacy interventions, missing old contrast/root-count fields, ambiguous numeric forms and nonfinite values were fixed before final testing.
- gstack browser review verified 8 report rows, 6 rounding matches, 2 no-number reports, correct DC signs, Run 1/2 labels, evidence expansion, model settings, paired condition shading and shared-prefix inspectors. Masked QB context is null at the intended appearance field; old action names are explicitly labeled as historical evidence.
- Browser review caught an invented Cycle 2 tick on single-cycle comparisons; fixed to use the actual extent and center a singleton Cycle 1. Both reference/alternative points remain separate. Mobile width was 375 with document width 375; console clean after excluding previous research navigation. Evidence is under `runs/validation-005`.

Nonblocking UI follow-ups: stacked mobile report cards would reduce horizontal scrolling; condition-name duplication and singular/plural grammar can be polished later.

## Research and next work

Official cloud/pricing sources were checked through the user's gstack browser on 13 November 2026. The user clarified the budget as roughly $8 to $40 **per month**. Paperspace free notebook availability/session limits, paid GPU billing, HF ecosystem costs, RunPod hourly/storage costs, Modal credits and Cloud Run requirements are separated in the cloud guide. Official OpenAI subscriber API-credit conditions were directly checked; no claim of this user's eligibility or balance is made.

Claude Code was not invoked. The work used Codex/review subagents; existing simulated participants used local Ollama. Controller model selection belongs to the host; plan-author selection and shared participant model settings are separate and explicitly documented.

Next user priorities remain: actual live-tracking check, distribution/sample/reward contract, cloud/model binding, then invented flexible C3 coding tasks. Hosted adapters, public authenticated tracker deployment, arbitrary metric-language extraction and C3 execution remain future work.

Final source identity and evidence are in `runs/validation-005/source-final.json` and `report.json`, with base commit plus uncommitted tree identity and package hashes. The base commit alone is not the tested source. All legacy experiment records were retained.
