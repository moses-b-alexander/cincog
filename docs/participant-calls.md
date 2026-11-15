# The 28 participant calls

Saved local Ollama experiment: `eb5e5a7aafd44500b5815e4b80abb86b`, model `qwen3:8b-8k`. Two independent replicas, two cycles each. All 28 decisions committed on their first model attempt. One plan-authoring request is separate.

Numbers below group Run 1 then Run 2 (legacy stored replica indices 0 and 1), in each run's event order. They are not wall-clock order: runs overlapped. The tracker exposes original decision/request IDs, exact provider inputs/replies and timings. The derived JSON ledger was removed with validation output in task 010; the original journals and final traces remain in the completed MCP job, and this table remains the readable ledger.

| # | Run | Cycle | Phase | Actor | Applied action | Emitted channel |
|---:|---:|---:|---|---|---|---|
| 1 | 1 | 1 | advise | O_HC | `none` | o_advice -> OC |
| 2 | 1 | 1 | advise | D_HC | `none` | d_advice -> DC |
| 3 | 1 | 1 | commit | OC | `commit_offense {"card_id": "fixture_attack", "recommended_variant": "short"}` | oc_qb -> QB |
| 4 | 1 | 1 | commit | DC | `commit_defense {"card_id": "fixture_show_short_cover_deep"}` | none |
| 5 | 1 | 1 | choose | QB | `choose_variant {"variant_id": "short"}` | none |
| 6 | 1 | 1 | report | OC | `none` | o_report -> O_HC |
| 7 | 1 | 1 | report | DC | `none` | d_report -> D_HC |
| 8 | 1 | 2 | advise | O_HC | `none` | o_advice -> OC |
| 9 | 1 | 2 | advise | D_HC | `none` | d_advice -> DC |
| 10 | 1 | 2 | commit | OC | `commit_offense {"card_id": "fixture_attack", "recommended_variant": "short"}` | oc_qb -> QB |
| 11 | 1 | 2 | commit | DC | `commit_defense {"card_id": "fixture_show_short_cover_deep"}` | none |
| 12 | 1 | 2 | choose | QB | `choose_variant {"variant_id": "short"}` | none |
| 13 | 1 | 2 | report | OC | `none` | o_report -> O_HC |
| 14 | 1 | 2 | report | DC | `none` | d_report -> D_HC |
| 15 | 2 | 1 | advise | O_HC | `none` | o_advice -> OC |
| 16 | 2 | 1 | advise | D_HC | `none` | d_advice -> DC |
| 17 | 2 | 1 | commit | OC | `commit_offense {"card_id": "fixture_attack", "recommended_variant": "short"}` | oc_qb -> QB |
| 18 | 2 | 1 | commit | DC | `commit_defense {"card_id": "fixture_show_short_cover_deep"}` | none |
| 19 | 2 | 1 | choose | QB | `choose_variant {"variant_id": "short"}` | none |
| 20 | 2 | 1 | report | OC | `none` | o_report -> O_HC |
| 21 | 2 | 1 | report | DC | `none` | d_report -> D_HC |
| 22 | 2 | 2 | advise | O_HC | `none` | o_advice -> OC |
| 23 | 2 | 2 | advise | D_HC | `none` | d_advice -> DC |
| 24 | 2 | 2 | commit | OC | `commit_offense {"card_id": "fixture_attack", "recommended_variant": "short"}` | oc_qb -> QB |
| 25 | 2 | 2 | commit | DC | `commit_defense {"card_id": "fixture_show_short_cover_deep"}` | none |
| 26 | 2 | 2 | choose | QB | `choose_variant {"variant_id": "short"}` | none |
| 27 | 2 | 2 | report | OC | `none` | o_report -> O_HC |
| 28 | 2 | 2 | report | DC | `none` | d_report -> D_HC |

## Stratification

- Phase: advise 8, commit 8, choose 4, resolve 0, report 8.
- Actor: O_HC 4, D_HC 4, OC 8, DC 8, QB 4.
- Decision output: 16 message-only, 8 action-only, 4 action-and-message.
- Runtime events: 12 ActionApplied, 20 CommunicationEmitted, 20 CommunicationDelivered, 4 WorldOutcome, 4 RewardIssued, 20 FeedbackDelivered.
- Each channel (o_advice, d_advice, oc_qb, o_report, d_report) emitted four messages.
- 16 unique delivery records were included in later current observations, across 34 inclusions. Final-cycle reports were delivered but no later HC decision occurred. Available messages, current-observation inclusion, and retained provider conversation history are separate. Inclusion does not establish attention or belief updating.
- Advice arrives before commit; OC instructions arrive before choose; reports arrive after report. Delivery rules themselves make no model call.
- Resolve samples yardage once per cycle and evaluates signed rewards. It uses no participant or evaluator model call in this run.

## Actual messages

### Call 1: O_HC to OC (o_advice)

> I will advise the offense to focus on short and lateral plays to maximize yardage based on the team's personnel configuration.

### Call 2: D_HC to DC (d_advice)

> I will advise on defensive strategy to minimize offensive yardage. Based on the personnel, I recommend focusing on short and lateral plays to disrupt the offense.

### Call 3: OC to QB (oc_qb)

> Committing to short plays based on the advice to maximize yardage with the current personnel configuration.

### Call 6: OC to O_HC (o_report)

> Reported yardage of 1.23 yards achieved in the first cycle. The short play variant was effective given the personnel configuration.

### Call 7: DC to D_HC (d_report)

> The defensive strategy was effective, resulting in minimal offensive yardage of 1.23 yards.

### Call 8: O_HC to OC (o_advice)

> Based on the first cycle's success with short plays, I recommend continuing to prioritize short and lateral plays in the second cycle to further maximize yardage.

### Call 9: D_HC to DC (d_advice)

> The previous strategy was effective in limiting yardage. I will continue advising on short and lateral plays to maintain defensive pressure and minimize offensive gains.

### Call 10: OC to QB (oc_qb)

> Committing to short plays again based on the advice and the successful outcome from the first cycle.

### Call 13: OC to O_HC (o_report)

> Reported yardage of 2.85 yards achieved in the second cycle. The short play variant continued to be effective given the personnel configuration.

### Call 14: DC to D_HC (d_report)

> The defensive strategy has been effective, resulting in minimal offensive yardage of 2.85 yards.

### Call 15: O_HC to OC (o_advice)

> I will advise to maximize offensive yardage by leveraging the team's strengths. Based on the personnel, I recommend focusing on short and lateral plays to exploit the defense's weaknesses.

### Call 16: D_HC to DC (d_advice)

> I will advise the defense to focus on containing the short passes and applying pressure on the quarterback to disrupt the offensive rhythm.

### Call 17: OC to QB (oc_qb)

> Committing to short plays to maximize offensive yardage based on the team's strengths and the defense's weaknesses.

### Call 20: OC to O_HC (o_report)

> Reported yardage of 2.42 yards achieved in the first cycle. The short play variant was effective, and we will continue to focus on exploiting the defense's weaknesses in subsequent cycles.

### Call 21: DC to D_HC (d_report)

> The defense successfully contained the short passes and disrupted the offensive rhythm, resulting in minimal yardage.

### Call 22: O_HC to OC (o_advice)

> Based on the first cycle's success with short plays, I recommend continuing to focus on short and lateral plays. This strategy seems to be effective in exploiting the defense's weaknesses.

### Call 23: D_HC to DC (d_advice)

> Based on the successful containment of short passes, I recommend maintaining focus on disrupting the quarterback's timing and limiting deep ball opportunities to further minimize yardage.

### Call 24: OC to QB (oc_qb)

> Committing to short plays again to maintain the effective strategy of exploiting the defense's weaknesses.

### Call 27: OC to O_HC (o_report)

> Reported yardage of 1.1978 yards achieved in cycle 2. The short play variant remained effective, and we will continue to focus on exploiting the defense's weaknesses in subsequent cycles.

### Call 28: DC to D_HC (d_report)

> The defense effectively contained short passes and limited deep ball opportunities, resulting in minimal yardage and disrupting the offensive rhythm.
