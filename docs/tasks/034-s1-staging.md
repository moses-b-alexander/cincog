# Task 034 — Integrate S1 and review the model boundary

The integration branch is `codex/staging-0.1`. The B baseline at `ba23d7d` fast-forwarded to the S1 feature tip `d3017aa`. The independently retested fixes are in `490e202`. No hosted Jev call was made. The [research and release handoff](../future.md) describes the larger study-registry task and the November 24 release review.

## Independent observations

Four fresh agents conducted a light read-only pass on the feature tip. Their roles simulate research users and software engineers. Each used synthetic data or an injected transport to exercise the real implementation.

| Reviewer | Observation | Consequence |
|---|---|---|
| Survey and behavioral research (`boundary_poll`) | Across eight calls, alternating distributions of .51/.49 and .49/.51 gave the same mean weights and 4–4 argmax counts as alternating distributions of 1/0 and 0/1. | The aggregate cannot distinguish consistently divided responses from sharply different repeats. The individual vectors can. |
| Experimental economics and group coordination (`boundary_econ`) | A fixed .6/.4 provider vector over Heads/Tails yielded 100/100 Heads with argmax, versus 55/100 Heads with 100 local draws using seed 17. The provider's reported winner was Heads on all calls in both conditions. | Predeclare the rule that generates play. Reported weights, actions played and realized payoffs measure different things. The synthetic frequencies establish no behavior of a hosted model or human participants. |
| Action contract and privacy (`boundary_contract`) | Five legal typed commands from correlated forms retained integer and Boolean types. A malformed reply followed by a valid one caused exactly one effect. The private turn ID stayed off both requests. An unsupported free-text form, however, was counted as a service failure despite zero wire calls. | Keep state-dependent offers and host legality checks distinct. Classify local incompatibility before counting an issued attempt. |
| Transport and replay (`boundary_replay`) | A non-UTF-8 429 body discarded the known HTTP status and bypassed the sweep's rate-limit stop. Reordering outer receipt fields could invalidate replay even with an identical model-facing menu. | Retain known HTTP status, preserve undecodable bytes, and check the order of the actual request separately from receipt metadata. |

## Random mixed committees

The roster and pairing were fixed before collecting the groups' findings. Seed `4047797913` was drawn once. Using Python's `random.Random(seed)`, the integrator shuffled the researcher list `[boundary_poll, boundary_econ]` and engineer list `[boundary_contract, boundary_replay]` independently, then paired corresponding positions. Each mixed pair exchanged messages directly and reported back to the integrator.

**Economics × action contract.** The pair agreed that public menus should reflect public rules. Pruning options with a private host veto would disclose information and could change the research question. At `490e202`, an unsupported free-text form records `unsupported_form`, zero attempts and zero effects. Two finite choices rejected by a private veto retain two valid vectors and produce `exhausted` with zero effects. A 503 yields one issued attempt, `service_failure`, and zero effects. The contract reviewer independently reproduced and replayed all three.

**Survey research × transport/replay.** The pair agreed that option order affects what a participant sees and how a seeded draw maps to an action. The order of properties added by the recorder has no such interpretation. They also examined selective missingness. In a synthetic schedule with four intended choices of each of two words per clue, suppressing the last four replies for one clue produced an observed mean weight of 1.00 on 4/8 accepted calls, versus .50 on 8/8 for an unchanged schedule. The true weight on the missing calls is unavailable to an analyst. The sweep should retain its planned, contributing and failure counts. The group proposed observed repeat ranges as a future reporting improvement. Both groups supported staging after the targeted fixes.

## Implementation and retest

- Introduced a provider-neutral capability exception for B sessions. An incompatible request retains the public decision and reason without incrementing the issued-attempt count. Unsupported assignments count as failed separately from missing assignments.
- Retained status when body reads or UTF-8 decoding fail. Non-UTF-8 responses retain their bytes in base64. A malformed 200 can be retried; a preserved 429 or 403 stops subsequent assignments. Receipt metadata comparison is insensitive to property order. Replay still checks order in the model-facing body.
- Ran `python -B -m unittest discover -q` from `prototypes/framework_lab`: 45 tests passed. Ran `python -B replay_live.py evidence/local-smoke.zip`: 60 historical Ollama decisions replayed. Ran `python -B -m studies.distribution check --output ../../.cache/s1-fixture-033`: 32 synthetic Jev choices replayed.
- The replay reviewer independently exercised whole sweeps with non-UTF-8 429 and truncated 403 replies. Each produced one request, one service failure, 31 missing assignments and successful offline replay. A malformed 200 retried per decision. Reordering receipt metadata preserved replay; reordering the offered menu failed it.

These checks qualify the adapter and evidence path with fixtures. Hosted acceptance of the 64-word menu, live variability and population validity remain open. Tomorrow's review should publish a result a new researcher can reproduce from a clean install, including the contributing and planned denominators.
