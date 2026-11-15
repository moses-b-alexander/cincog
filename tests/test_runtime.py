import copy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from cincog import (Action, AfterPhase, BeforePhase, Channel, Communication, CommunicationRule,
                    Comparison, Decision, Evaluator, ExperimentSpec, ObservationIntervention,
                    Phase, PhaseWorld, Run, assess, TerminalCondition)
from cincog.core import digest
from cincog.tracking import rescore_export
from examples.relay import RelayPolicy, RelayWorld, accuracy, compare_relay, hide_hint


def events(trace, kind):
    return [e for e in trace["events"] if e["kind"] == kind]


def test_core_import_does_not_load_c2_or_pettingzoo():
    code = "import sys; import cincog; assert 'cincog.c2' not in sys.modules; assert 'pettingzoo' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True)


def test_spec_json_roundtrip_and_bound_reference_validation():
    spec = RelayWorld().spec
    restored = ExperimentSpec.from_dict(json.loads(json.dumps(spec.to_dict())))
    assert restored == spec
    assert spec.predecessor("announce") == "score" and spec.successor("score") == "announce"
    # Names are case-specific; a constructed hook is bound/validated by the spec.
    with pytest.raises(ValueError, match="Unknown phase"):
        replace(spec, communication_rules=(CommunicationRule(BeforePhase("unknown"), ("hint",)),))
    with pytest.raises(ValueError, match="Unknown channel"):
        replace(spec, communication_rules=(CommunicationRule(BeforePhase("select"), ("unknown",)),))
    with pytest.raises(ValueError, match="Unknown actor"):
        replace(spec, channels=(Channel("bad", "intruder", "receiver"),))
    with pytest.raises(ValueError, match="unique phases"):
        replace(spec, phases=(Phase("repeat"), Phase("repeat")))


@pytest.mark.parametrize("boundary", [BeforePhase("select"), AfterPhase("announce")])
def test_before_after_message_delivery_adds_no_actor_call(boundary):
    run = Run(RelayWorld(delivery=boundary), policy_factory=RelayPolicy)
    point = run.advance(until="select")
    saved = point.inspect()["world"]
    assert bool(saved["inboxes"]["receiver"]) == isinstance(boundary, AfterPhase)
    trace = run.finish()
    assert trace["outcome"] == {"target": 7, "selected": 7}
    assert len(events(trace, "PolicyInvoked")) == 2
    assert len(events(trace, "CommunicationEmitted")) == len(events(trace, "CommunicationDelivered")) == 1
    reward = events(trace, "RewardIssued")
    assert len(reward) == 1 and reward[0]["phase"] == "score"
    assert trace["returns"]["full"] == {"sender": 1, "receiver": 1}


def test_generic_branches_export_and_rescore_in_a_fresh_process(tmp_path):
    comparison = compare_relay()
    visible, hidden = comparison.traces["visible"], comparison.traces["hidden"]
    assert visible["outcome"] == {"target": 7, "selected": 7}
    assert hidden["outcome"] == {"target": 7, "selected": 0}
    assert comparison.summary()["actual_policy_calls"] == 3
    assert comparison.summary()["root_history_count"] == 1
    assert comparison.summary()["difference"] == {"sender": -1, "receiver": -1}
    inputs = [e["data"]["input"] for e in events(hidden, "PolicyInvoked") if e["data"]["actor"] == "receiver"]
    assert inputs[0]["inbox"] == [] and "target" not in inputs[0]
    assert len(events(hidden, "CommunicationDelivered")) == 1
    invocation = next(e["data"] for e in events(hidden, "PolicyInvoked") if e["data"]["actor"] == "receiver")
    assert invocation["delivery_ids"] == [] and len(invocation["available_delivery_ids"]) == 1
    assert hidden["bindings"]["world"]["file_sha256"]
    assert hidden["bindings"]["policies"]["receiver"]["source_sha256"]
    assert hidden["bindings"]["intervention"]["source_sha256"]
    bundle = comparison.export(tmp_path / "relay")
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in bundle.iterdir()}
    code = ("from cincog import Evaluator; from cincog.tracking import rescore_export; "
            "from examples.relay import accuracy; import sys; "
            "print(rescore_export(sys.argv[1], evaluator=Evaluator('accuracy', '1', accuracy, {'scale': 2})))")
    result = subprocess.run([sys.executable, "-c", code, str(bundle)], check=True, capture_output=True, text=True)
    assessment = json.loads(Path(result.stdout.strip()).read_text(encoding="utf-8"))
    assert assessment["difference"] == {"sender": -2, "receiver": -2}
    assert all(hashlib.sha256((bundle / n).read_bytes()).hexdigest() == h for n, h in hashes.items())


def test_multicycle_checkpoint_retains_memory_rewards_and_state():
    run = Run(RelayWorld(cycles=2), policy_factory=RelayPolicy)
    point = run.advance(until="announce", cycle=2)
    saved = point.inspect()
    assert saved["world"]["selection"] == 7 and saved["world"]["cycle"] == 2
    assert saved["world"]["returns"] == {"sender": 1, "receiver": 1}
    factory = lambda: RelayWorld(cycles=2)
    left = Run.restore(point, world_factory=factory, policy_restore=RelayPolicy.restore)
    right = Run.restore(point, world_factory=factory, policy_restore=RelayPolicy.restore)
    left.policies["receiver"].memory[0]["inbox"].clear()
    left.world.inboxes["receiver"].clear()
    assert right.policies["receiver"].memory[0]["inbox"] and right.world.inboxes["receiver"]
    assert point.inspect() == saved
    trace = right.finish()
    assert trace["returns"] == {"prefix": {"sender": 1, "receiver": 1},
        "continuation": {"sender": 1, "receiver": 1}, "full": {"sender": 2, "receiver": 2}}
    assert len(events(trace, "WorldOutcome")) == len(events(trace, "RewardIssued")) == 2
    result = assess(trace, Evaluator("accuracy", "1", accuracy, {"scale": 3}))
    assert result["prefix"] == result["continuation"] == {"sender": 3, "receiver": 3}
    assert result["full"] == {"sender": 6, "receiver": 6}


@pytest.mark.parametrize("mutate_before_export", [False, True])
def test_comparison_rejects_case_collisions_before_writing(tmp_path, mutate_before_export):
    comparison = compare_relay()
    hidden = copy.deepcopy(comparison.traces["hidden"])
    hidden["condition"] = "VISIBLE"
    traces = {"visible": comparison.traces["visible"], "VISIBLE": hidden}
    output = tmp_path / "collision"
    with pytest.raises(ValueError, match="distinct ignoring case"):
        if mutate_before_export:
            comparison.traces = traces
            comparison.treatment = "VISIBLE"
            comparison.export(output)
        else:
            Comparison(comparison.checkpoint, traces, reference="visible", treatment="VISIBLE")
    assert not output.exists()


@pytest.mark.parametrize("name", ["con", "PRN", "AUX", "Nul", "COM1", "com9", "LPT1", "lpt9"])
def test_comparison_rejects_reserved_windows_filenames(tmp_path, name):
    comparison = compare_relay()
    hidden = comparison.traces.pop("hidden")
    hidden["condition"] = name
    comparison.traces[name] = hidden
    comparison.treatment = name
    output = tmp_path / "reserved"
    with pytest.raises(ValueError, match="reserved Windows"):
        comparison.export(output)
    assert not output.exists()


def test_restore_rejects_wrong_case_configuration_and_policy_binding():
    point = Run(RelayWorld(), policy_factory=RelayPolicy).advance(until="select")
    with pytest.raises(ValueError, match="configuration"):
        Run.restore(point, world_factory=lambda: RelayWorld(target=8), policy_restore=RelayPolicy.restore)
    with pytest.raises(ValueError, match="policy binding"):
        Run.restore(point, world_factory=RelayWorld, policy_restore=lambda state: object())


class FailingWorld(RelayWorld):
    def resolve_phase(self):
        self.target = 999
        raise RuntimeError("Resolution failed")


def test_system_phase_failure_rolls_back_world_and_cannot_restart():
    run = Run(FailingWorld(), policy_factory=RelayPolicy)
    run.advance(until="score")
    with pytest.raises(RuntimeError, match="Resolution failed"):
        run.finish()
    assert run.status == "failed" and run.world.target == 7
    assert not events(run.trace(), "WorldOutcome") and not events(run.trace(), "RewardIssued")
    before = digest(run.trace())
    with pytest.raises(RuntimeError, match="Failed"):
        run.finish()
    assert digest(run.trace()) == before


class BarrierWorld(PhaseWorld):
    def __init__(self):
        super().__init__(ExperimentSpec("barrier", ("a", "b"), (Phase("move", ("a", "b")),), terminal=TerminalCondition.after_cycles(1)))
        self.count = 0

    def validate_decision(self, actor, decision):
        pass

    def apply_action(self, actor, action):
        self.count += 1
        if actor == "b":
            raise ValueError("second reducer failed")


def test_reducer_failure_cannot_partially_commit_barrier():
    world = BarrierWorld()
    before = digest(world.snapshot())
    with pytest.raises(ValueError, match="second reducer"):
        world.apply_batch({a: Decision((Action("move", {}),)) for a in ("a", "b")})
    assert digest(world.snapshot()) == before


def test_evaluator_actor_set_and_finite_values():
    with pytest.raises(ValueError, match="experiment actors"):
        Evaluator("bad", "1", lambda m, p: {"wrong": 0}).score({}, actors=("sender",))
    with pytest.raises(ValueError, match="finite"):
        Evaluator("bad", "1", lambda m, p: {"sender": float("nan")}).score({}, actors=("sender",))


def test_execution_label_belongs_to_policy_binding_not_world():
    from cincog.c2 import C2Run, C2World, ScriptedPolicy
    generic = Run(C2World(), policy_factory=ScriptedPolicy)
    assert generic.trace()["execution_kind"] == "python_policies"
    assert C2Run().trace()["execution_kind"] == "scripted_fixture"


def test_custom_input_projection_has_unresolved_exposure_not_false_claim():
    world = RelayWorld()
    world.prepare_phase()
    world.apply_batch({"sender": Decision(communications=(Communication("hint", "7"),))})
    world.prepare_phase()
    provenance = world.input_provenance("receiver", {"redacted_custom_inbox": []})
    assert provenance["delivery_ids"] is None
    world.emit("FeedbackDelivered", recipient="receiver", value=99)
    assert world.input_provenance("receiver", world.observe("receiver"))["feedback_ids"] is None


def test_generic_export_rejects_escaping_condition_and_trace_paths(tmp_path):
    comparison = compare_relay()
    trace = copy.deepcopy(comparison.traces["hidden"])
    trace["condition"] = "../escape"
    with pytest.raises(ValueError, match="safe filename"):
        Comparison(comparison.checkpoint, {"visible": comparison.traces["visible"], "../escape": trace},
                   reference="visible", treatment="../escape")
    bundle = comparison.export(tmp_path / "bundle")
    manifest_path = bundle / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["traces"]["hidden"]["path"] = "../escape.json"
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="escapes"):
        rescore_export(bundle, evaluator=Evaluator("accuracy", "1", accuracy, {"scale": 1}))
