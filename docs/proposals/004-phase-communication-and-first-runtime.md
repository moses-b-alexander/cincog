# Phase-attached communication and first implementation

12 November 2026. The user chose implementation before further chart/UI/export design and requested another fresh expertise-based user review.

## Before/after attachment

Yes: attach CommunicationRule to BeforePhase or AfterPhase just as reward rules attach to boundaries. Preserve two explicit operations:

- `deliver_pending`: deposit an existing source emission in its recipient inbox. No new actor invocation, authorship or policy-input inclusion is implied.
- `request`: ask an actor to author a new message at that boundary. This would require a scoped observation, a bounded decision, separate invocation/cost accounting, and capture/restore. It is proposed, not implemented by task 001, and is rejected explicitly.

The implemented C2 bindings are:

```python
CommunicationRule(BeforePhase("commit"), ("o_advice", "d_advice"))
CommunicationRule(BeforePhase("choose"), ("oc_qb",))
CommunicationRule(AfterPhase("report"), ("o_report", "d_report"))
```

Advice is authored by the existing HC decisions, the instruction by the existing OC commitment decision, and reports by the existing coordinator report decisions. These hooks therefore preserve seven policy decisions. BeforePhase delivery precedes that phase's inputs; AfterPhase delivery follows its completed batch and precedes its exit/completion publication. A choose checkpoint is before its entry delivery. Final reports are delivered before termination without another HC decision.

The first C2 runtime only accepts its exact declared schedule; changing these bindings changes the experiment and is rejected rather than silently broadening task 001. The broader prompt schema in proposal 003 still describes channel delivery rules; a future compiler can normalize boundary attachment syntax into a single delivery schedule. It must reject conflicting duplicate delivery declarations. Generating messages through new boundary requests cannot masquerade as a zero-call delivery rule.

## Implemented scope

`C2Run`, `Checkpoint`, typed Action/Communication/Decision, phase delivery rules, `compare_fixture`, JSON/JSONL export, built-in and user-supplied offline evaluators, and the shared-mechanics PettingZoo AEC adapter are implemented. The broader Study compiler, custom MCP server, model participants, generic phase execution and browser suite are not.

This first runtime uses five scripted policies, one exact play, one exposure intervention and the task's two implementation controls. It demonstrates deterministic mechanics and provenance, not a population estimate or a communication-effect result. Basic JSON records are implemented so future visualizations can consume actual evidence; chart/UI refinements remain deferred.

## Four fresh expertise-user walkthroughs

Four separate fresh-context subagents walked the proposed first-user workflow. These were simulated expert users, not human usability research.

| Expertise | Main request or finding | Disposition |
|---|---|---|
| Coding | One runnable Python/CLI route, precise checkpoint, independent policy/world state, real input spy, saved-trace rescoring | Implemented and exercised in behavior checks |
| Statistics / hypothesis testing | Explicit contrast, actual versus inherited call count, raw outcomes versus reward/assessment, no fabricated confidence interval | Comparison JSON names role order and masked-minus-reference; reports ten executed calls and conditional fixture interpretation |
| Business analyst / PM / executive | Small readable result and evidence bundle; distinguish delivery from new authorship; defer dashboard and MCP | README leads with run/results, current hooks deliver only; JSON/JSONL bundle implemented |
| General engineering hobbyist | Remove implementation-launcher-first onboarding; explain role abbreviations, seven versus ten calls, pending versus delivered versus included | Quickstart, phase table, checkpoint example and saved-run rescore command added |

The business-profile reviewer then independently reviewed actual source and ran the original 23-check suite. Four additional defects were reproduced: failed-run restart, exhausted communication-rule iterator, exhausted branch-order iterator, and string-to-boolean masking coercion. All four were fixed with regression checks. The implementation also exposes a small versioned Evaluator callable for separate measurement scoring.

## Verification boundary

See `docs/tasks/001-c2-branching.md` for commands, acceptance mapping and source evidence. Mockups and document-schema checks from proposal 003 do not substitute for those runtime checks. Existing uncommitted work was preserved; implementation lives on `feat/001-c2-branching` without a commit, push or paid model call.
