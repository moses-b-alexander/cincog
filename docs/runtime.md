# Extending the Python runtime

The generic runtime uses `core.py`, `world.py`, `runtime.py`, `tracking.py` and `evaluation.py`. C2's football rules, five roles, observations, scripted policies, masking intervention, named scorers and numeric PettingZoo adapter live in `c2.py`. The core requires only the Python standard library; C2's optional dependencies are installed with `pip install -e ".[c2]"`.

## Specification and execution

```python
from cincog import (TerminalCondition, UIOptions,
    ExperimentSpec, Phase, Channel, CommunicationRule, BeforePhase,
    Run, ObservationIntervention, Comparison,
)

spec = ExperimentSpec(
    id="number-relay",
    actors=("sender", "receiver"),
    phases=(
        Phase("announce", participants=("sender",)),
        Phase("select", participants=("receiver",)),
        Phase("score"),  # no participants: case mechanics resolve this phase
    ),
    channels=(Channel("hint", "sender", "receiver"),),
    communication_rules=(
        CommunicationRule(BeforePhase("select"), channels=("hint",)),
    ),
    terminal=TerminalCondition.after_cycles(1),
)
assert ExperimentSpec.from_dict(spec.to_dict()) == spec
```

The ordered list defines exactly one predecessor/successor per phase. This slice executes one decision barrier per phase visit. Multiple configured cycles retain world state, inboxes, policy memory and accumulated returns. Multiple ticks within a phase are not implemented yet. Hooks are checked against this experiment definition rather than a global list of C2 names.

Implement a `PhaseWorld` subclass for case mechanics and a policy with `decide(observation)` and `capture()`. The runnable [relay example](../examples/relay.py) contains both and an explicit policy restorer:

```python
from examples.relay import RelayWorld, RelayPolicy, hide_hint

run = Run(RelayWorld(), policy_factory=RelayPolicy)
point = run.advance(until="select")  # before entry delivery
traces = {}
for name, intervention in (
    ("visible", None),
    ("hidden", ObservationIntervention("hide_hint", "1", hide_hint)),
):
    traces[name] = Run.restore(
        point,
        world_factory=RelayWorld,
        policy_restore=RelayPolicy.restore,
        condition=name,
        intervention=intervention,
    ).finish()

result = Comparison(point, traces, reference="visible", treatment="hidden")
bundle = result.export("runs/relay-python")
```

Run the complete example with `python examples/relay.py --output runs/relay-demo`. It compares selection with a visible/hidden hint, exports both trajectories and rescores them. It is an API example, not a proposed C3 experiment or a population-effect estimate.

| Extension | Case supplies | Framework owns |
|---|---|---|
| `initial_input(actor)`, `observe(actor)` | Authorized views of case state | Detached inputs and actual-call recording |
| `validate_decision(actor, decision)`, `apply_action(actor, action)` | Legal actions and state effects | Participant barriers and atomic in-memory commits |
| `resolve_phase()`, `on_cycle_end()` | Measurements and optional rewards/feedback | Fixed phase clock, cycle bounds and event IDs |
| `issue_reward(values, evaluator=..., measurement_id=...)` | Explicit sparse reward values | Accumulation without manufactured reward events |
| `configuration()`, `outcome()` | Case parameters and reported outcome | Definition checks and portable records |
| Policy `decide()`, `capture()`, supplied restorer | Script/model calls and explicit private memory | Invocation, checkpoint and continuation lifecycle |
| `input_provenance(actor, final_observation)` | Correlation for custom input projections | Available-versus-exposed references |

`configuration()` must include every case parameter needed to recreate a world. Keep mutable episode state separate. Policies receive detached observations and return `Decision` objects with distinct `actions` and `communications`. Models or computation tools can be called inside a policy, with the optional local Ollama adapter and experiment MCP tools added in task 003. Arbitrary nested computation-tool calls are not yet traced as a separate protocol.

## Checkpoints and records

`advance(until=..., cycle=...)` stops before entry processing of any pending phase, including a system phase or a later cycle. Checkpoints contain world state, communication queues/inboxes, policy snapshots, phase/cycle cursor, reward totals, event prefix, source identity and bindings. Restore requires explicit trusted world/policy code and checks case configuration and binding types. It never imports executable code named in JSON.

Checkpoint schema is now `cincog.checkpoint.v2`. Old fixture v1 checkpoints must be regenerated; old C2 trace bundles can still be rescored. JSON-compatible snapshots capture explicit memory, not provider-side neural state or external tool effects. Domain reducers/hooks must avoid external side effects because rollback covers local state only. Failed runs cannot restart; restore an earlier checkpoint.

Each continuation records both its code bindings and its inherited prefix provenance. Binding records include best-effort source/file hashes for user-supplied worlds, policies and interventions, including definitions outside this repository. Closures, transitive dependencies, remote tools and model weights need separately declared provenance. User code should expose explicit versions/configuration; policy `identity()` optionally adds configuration to initialization records.

Invocation `available_delivery_ids` and `available_feedback_ids` describe addressed history. `delivery_ids`/`feedback_ids` correlate with final supplied input: `[]` means none; `null` means unresolved. The default correlates an unchanged or empty standard inbox; custom projections supply a provenance hook. Recording supplied information does not establish attention, comprehension or belief change.

`Comparison` takes explicit reference/treatment condition names and counts distinct actual invocation IDs across inherited traces. Root-history counts do not establish statistical independence. Export produces a hashed manifest, checkpoint, configuration, comparison, JSON traces and JSONL events. Condition names are safe filename identifiers, distinct ignoring case and excluding reserved Windows basenames such as `CON` or `NUL`, so bundles remain portable. Researcher bundles include private state and are not public actor views.

For generic rescoring:

```python
from cincog import Evaluator
from cincog.tracking import rescore_export
from examples.relay import accuracy

rescore_export(bundle,
    evaluator=Evaluator("scaled_accuracy", "1", accuracy, {"scale": 2}))
```

Generic `assess(trace, evaluator)` sums scores across recorded `WorldOutcome` measurements and separates prefix/continuation totals. Actor keys are checked against the trace. Use another analysis for a non-additive estimand. Rescoring never changes historical rewards, feedback, objectives or saved traces.

## Compatibility and scope

Prefer `from cincog.c2 import C2Run, compare_fixture, rescore_export, C2AECEnv` for C2. Existing top-level C2 convenience imports and `cincog.pettingzoo.C2AECEnv` remain supported. The top-level `rescore_export` retains its C2 default; generic callers use `cincog.tracking.rescore_export`. Domain constants, `C2World`, and `load_fixture` have moved from internal modules to `cincog.c2`.

`ExperimentSpec.to_dict()/from_dict()` is an executable structural contract. It does not compile prompts or execute arbitrary mechanisms from JSON. The broader authoring schema under `docs/proposals/phase-core/` remains a proposal, not this runtime's schema. Python supplies case mechanics and policy bindings. Task 003 adds bounded plaintext authoring, custom controller MCP, local Ollama policies, sampling and batch execution: see [the local experiment guide](local-experiments.md). Browser tracking/charts, post-experiment audits, rolling terminal rules and confirmed disk deletion are implemented; see [the tracker guide](tracker.md). Hosted-provider/participant-tool adapters, intra-phase ticks, a full football possession with downs/field position, and C3 mechanics remain future work.
