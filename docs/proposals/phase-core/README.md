# Proposed phase document contract

These are design artifacts for [proposal 003](../003-phase-core.md). They do not install Cincog, resolve executable bindings, run participants, or demonstrate task acceptance.

- `study.schema.json`: JSON Schema 2020-12 for the proposed `0.1-draft` core document. Ordered phases derive the ring; explicit next/previous edges are forbidden. Action and Communication types are separate and name authorized emitters.
- `c2-study.json`: exact C2 phase/call/reward arrangement using symbolic, unimplemented fixture bindings.
- `c3-study.proposed.json`: illustrative fixed work-window case with next-tick warnings, sparse milestone rewards, a distinct cycle reward stream and pre-delivery withholding. Its 3 cycles, 10 work ticks, 20 histories and 8 continuations are examples, not selected scientific parameters. All workspace, model, warning, outcome and reward definitions still require user-supplied executable bindings. Passing this document check does not resolve those definitions.
- `check_contract.py`: structure plus selected cross-field checks. Requires `jsonschema`; checked here with Python 3.12.7/jsonschema 4.23.0. It never calls models, evaluates bindings, writes project state or accesses the network.
- `validation-report.json`: actual check results and SHA-256 identities of the four checked source/example files, recorded over the existing uncommitted checkout.

From the repository root:

```text
python docs/proposals/phase-core/check_contract.py --self-check
python docs/proposals/phase-core/check_contract.py docs/proposals/phase-core/c3-study.proposed.json
```

The checker reports `valid_document`, not `executable`. Missing implementations, exact field masking legality, payload contracts, native worker isolation, resource enforcement and restoration capabilities belong to the future binding compiler/runtime. Drafts with unresolved choices can be edited before passing this complete-document schema; an incomplete draft is not launchable.

`--self-check` applies adversarial mutations to the bundled C2 document. It checks document rejection, not runtime behavior. The alternative terminal-reward mutation deliberately changes C2 timing and is labeled as a separate valid schema variant, not a reference-compatible C2 experiment.

The schema currently restricts trials to one identity control, all conditions per history and fixed repetitions; supported interventions are identity, phase-entry exposure masking and addressed pre-delivery withholding. These are deliberate initial contract limits, not universal experiment-design claims. Later modes require a versioned schema extension. Public cycles/ticks are 1-based; adapters map explicitly to any case's existing 0-based sampling indices without changing its sampler.
