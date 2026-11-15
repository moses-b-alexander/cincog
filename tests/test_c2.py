import copy
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

import pytest
from pettingzoo.test import api_test

from cincog import (Action, AfterPhase, BeforePhase, C2Run, Communication,
                    CommunicationRule, Decision, Evaluator, compare_fixture, rescore_export)
from cincog.c2 import (ScriptedPolicy, assess, experiment_spec, C2World, load_fixture,
                       DEFAULT_COMMUNICATION_RULES, PARTICIPANTS, ROLES)
from cincog.core import canonical, digest
from cincog.pettingzoo import C2AECEnv


def events(trace, kind):
    return [event for event in trace["events"] if event["kind"] == kind]


def qb_input(trace):
    return next(e["data"]["input"] for e in events(trace, "PolicyInvoked") if e["data"]["actor"] == "QB")


def vector(values):
    return tuple(values[role] for role in ROLES)


def test_official_pettingzoo_api():
    api_test(C2AECEnv(), num_cycles=1000)


@pytest.mark.parametrize("strategy,mask,expected", [
    ("cue", True, ((-4, -4, -4, 4, 4), (6, 6, 6, -6, -6), (10, 10, 10, -10, -10))),
    ("cue", False, ((-4, -4, -4, 4, 4), (-4, -4, -4, 4, 4), (0, 0, 0, 0, 0))),
    ("always_short", True, ((6, 6, 6, -6, -6), (6, 6, 6, -6, -6), (0, 0, 0, 0, 0))),
])
def test_exact_vectors_and_controls(strategy, mask, expected):
    comparison = compare_fixture(qb_strategy=strategy, mask=mask)
    summary = comparison.summary()
    assert vector(summary["reference"]["returns"]["full"]) == expected[0]
    assert vector(summary["masked"]["returns"]["full"]) == expected[1]
    assert vector(summary["difference"]) == expected[2]
    assert summary["actual_policy_calls"] == 10
    for trace in comparison.traces.values():
        assert trace["status"] == "completed"
        assert Counter(e["phase"] for e in events(trace, "PolicyInvoked")) == {"advise": 2, "commit": 2, "choose": 1, "report": 2}
        assert vector(trace["returns"]["prefix"]) == (0, 0, 0, 0, 0)
        assert trace["returns"]["continuation"] == trace["returns"]["full"]


def test_actual_input_spy_and_initialization_scope(monkeypatch):
    submitted = []
    original = ScriptedPolicy.decide
    def spy(policy, observation):
        if policy.role == "QB":
            submitted.append(copy.deepcopy(observation))
        return original(policy, observation)
    monkeypatch.setattr(ScriptedPolicy, "decide", spy)
    comparison = compare_fixture()
    ref, masked = [comparison.traces[name] for name in ("reference", "masked")]
    assert submitted == [qb_input(ref), qb_input(masked)]
    assert submitted[0]["defensive_appearance"] == [1, 4, 1]
    assert submitted[1]["defensive_appearance"] is None
    expected = copy.deepcopy(submitted[0])
    expected["defensive_appearance"] = None
    assert submitted[1] == expected
    for trace in (ref, masked):
        for event in events(trace, "PolicyInitialized") + events(trace, "PolicyInvoked"):
            actor = event["data"]["actor"]
            observed = event["data"]["input"]
            if actor in ("QB", "O_HC", "D_HC"):
                text = canonical(observed)
                assert "fixture_show_short_cover_deep" not in text
                assert "defensive_actual" not in text
                assert "treatment" not in text and "condition" not in text
        assert events(trace, "WorldOutcome")[0]["data"]["defensive_actual"] == [3, 2, 1]


def test_checkpoint_is_detached_before_entry_delivery():
    run = C2Run()
    point = run.advance(until="choose")
    before = point.payload
    saved = point.inspect()
    assert saved["world"]["phase"] == "choose" and not saved["world"]["entered"]
    assert len([e for e in saved["world"]["events"] if e["kind"] == "PolicyInvoked"]) == 4
    instruction = next(m for m in saved["world"]["messages"] if m["channel"] == "oc_qb")
    assert instruction["delivery_id"] is None
    left, right = C2Run.restore(point), C2Run.restore(point)
    left.world.fixture["defensive_card"]["actual"][0] = 99
    left.world.messages[0]["content"] = "changed"
    left.policies["OC"].history[0]["own_card"]["appearance"][0] = 99
    left.world.events[0]["data"]["input"]["personnel"]["offense"][0] = 99
    saved["world"]["fixture"].clear()
    assert point.payload == before
    assert right.world.fixture["defensive_card"]["actual"] == [3, 2, 1]
    assert right.policies["OC"].history[0]["own_card"]["appearance"] == [2, 2, 1]
    assert right.world.messages[0]["content"] == ""
    observation = right.world.observe("QB")
    observation["offensive_card"]["appearance"][0] = 999
    assert right.world.observe("QB")["offensive_card"]["appearance"] == [2, 2, 1]
    assert right.finish()["outcome"]["yards"] == -4


@pytest.mark.parametrize("reverse", list(product((False, True), repeat=3)))
def test_barrier_order_and_branch_order_invariance(reverse):
    orders = {phase: list(reversed(PARTICIPANTS[phase])) if flip else list(PARTICIPANTS[phase])
              for phase, flip in zip(("advise", "commit", "report"), reverse)}
    actual = compare_fixture(orders=orders, branch_order=("masked", "reference"))
    assert vector(actual.summary()["difference"]) == (10, 10, 10, -10, -10)
    for trace in actual.traces.values():
        inputs = {e["data"]["actor"]: e["data"]["input"] for e in events(trace, "PolicyInvoked") if e["phase"] == "commit"}
        assert all("film" not in obs for obs in inputs.values())
        assert "defensive_appearance" not in inputs["OC"]
        assert "offensive_card" not in inputs["DC"]


def test_exactly_once_outcome_feedback_report_delivery_and_no_extra_play():
    run = C2Run()
    trace = run.finish()
    assert len(events(trace, "WorldOutcome")) == len(events(trace, "RewardIssued")) == len(events(trace, "CycleCompleted")) == 1
    assert len(events(trace, "FeedbackDelivered")) == 5
    expected_report = '{"defensive_actual":[3,2,1],"offensive_target":"deep","yards":-4}'
    reports = [e for e in events(trace, "CommunicationEmitted") if e["data"]["communication"] == "report"]
    assert len(reports) == 2 and all(e["data"]["content"] == expected_report for e in reports)
    deliveries = events(trace, "CommunicationDelivered")
    assert len(deliveries) == 5
    consumed = {key for e in events(trace, "PolicyInvoked") for key in e["data"]["delivery_ids"]}
    for report in reports:
        matches = [e for e in deliveries if e["data"]["source_id"] == report["id"]]
        assert len(matches) == 1 and matches[0]["id"] not in consumed
        assert matches[0]["sequence"] < events(trace, "CycleCompleted")[0]["sequence"]
    assert "defensive_actual" not in run.world.observe("O_HC")
    assert run.world.observe("O_HC")["inbox"][-1]["content"] == expected_report
    before = digest(run.world.snapshot())
    with pytest.raises(RuntimeError):
        run.finish()
    with pytest.raises(RuntimeError):
        run.advance(until="choose")
    assert digest(run.world.snapshot()) == before


def test_invalid_paired_decision_cannot_emit_or_commit():
    world = C2World()
    world.prepare_phase()
    snapshot = digest(world.snapshot())
    good = Decision(communications=(Communication("o_advice", "secret"),))
    bad = Decision(communications=(Communication("d_advice", "x"*513),))
    with pytest.raises(ValueError):
        world.apply_batch({"O_HC": good, "D_HC": bad})
    assert digest(world.snapshot()) == snapshot
    assert not world.messages and not world.history["O_HC"]


def test_pz_observation_does_not_expose_same_barrier_action():
    env = C2AECEnv()
    env.reset()
    before = env.observe("D_HC")
    env.step(env.encode_action(text="private current advice"))
    assert (env.observe("D_HC") == before).all()
    assert not env.world.messages


def test_pz_live_rewards_match_single_resolution():
    env = C2AECEnv()
    env.reset()
    emitted = dict.fromkeys(ROLES, 0)
    consumed = dict.fromkeys(ROLES, 0)
    calls = 0
    for role in env.agent_iter():
        obs, reward, terminated, truncated, _ = env.last()
        consumed[role] += reward
        if terminated or truncated:
            action = None
        else:
            view = env.decode_observation(obs)
            calls += 1
            text = ""
            if view["phase"] == "report":
                text = canonical({k: view["film"][k] for k in ("offensive_target", "defensive_actual", "yards")})
            choice = 1 if view["phase"] == "commit" and role == "OC" else 0
            action = env.encode_action(choice=choice, text=text)
        env.step(action)
        for actor, value in env.rewards.items():
            emitted[actor] += value
    assert calls == 7
    assert vector(consumed) == vector(emitted) == (-4, -4, -4, 4, 4)
    with pytest.raises(RuntimeError):
        env.step(env.encode_action())


def test_unicode_communication_encoding_and_invalid_action():
    env = C2AECEnv()
    env.reset()
    text = "\0\U0001F600"*256
    env.step(env.encode_action(text=text))
    env.step(env.encode_action(text=""))
    assert env.decode_observation(env.observe("OC"))["inbox"][0]["content"] == text
    state = digest(env.world.snapshot())
    with pytest.raises(ValueError):
        env.step(env.encode_action()[:-1])
    assert digest(env.world.snapshot()) == state


def test_phase_attachments_and_unsupported_configuration(tmp_path):
    assert CommunicationRule(BeforePhase("choose"), ("oc_qb",)).to_dict()["at"] == "before_phase"
    assert CommunicationRule(AfterPhase("report"), ("o_report",)).to_dict()["at"] == "after_phase"
    with pytest.raises(ValueError, match="fresh message"):
        CommunicationRule(BeforePhase("choose"), ("oc_qb",), mode="request")
    with pytest.raises(ValueError, match="Unknown channel"):
        experiment_spec((CommunicationRule(BeforePhase("choose"), ("not_a_channel",)),))
    with pytest.raises(ValueError, match="Unknown phase"):
        experiment_spec((CommunicationRule(BeforePhase("invented"), ("oc_qb",)),))
    with pytest.raises(ValueError, match="requires"):
        C2Run(communication_rules=(CommunicationRule(AfterPhase("choose"), ("oc_qb",)),))
    fixture = load_fixture()
    fixture["yardage_by_variant"]["deep"] = 999
    path = tmp_path / "unsupported.json"
    path.write_text(json.dumps(fixture), encoding="utf-8")
    with pytest.raises(ValueError, match="exact"):
        C2Run(path)


def test_saved_export_fresh_process_rescore_and_integrity(tmp_path):
    comparison = compare_fixture()
    bundle = comparison.export(tmp_path / "bundle")
    original = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in bundle.iterdir()}
    completed = subprocess.run([sys.executable, "-m", "cincog", "rescore", str(bundle)], check=True, capture_output=True, text=True)
    output = json.loads(completed.stdout)
    assert output["actors_rerun"] is False
    assert vector(output["difference"]) == (1, 1, 1, -1, -1)
    assert all(hashlib.sha256((bundle / name).read_bytes()).hexdigest() == value for name, value in original.items())
    assessment = json.loads(Path(output["assessment"]).read_text(encoding="utf-8"))
    for name, trace in comparison.traces.items():
        assert assessment["assessments"][name]["trace_content_sha256"] == digest(trace)
        assert [e["data"]["yards"] for e in events(trace, "WorldOutcome")] == ([-4] if name == "reference" else [6])
    repeated = comparison.export(tmp_path / "bundle")
    assert repeated != bundle
    assert (repeated / "manifest.json").is_file()
    assert all(hashlib.sha256((bundle / name).read_bytes()).hexdigest() == value for name, value in original.items())
    (bundle / "reference.trace.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="hash mismatch"):
        rescore_export(bundle)


def test_trace_is_detached_and_evaluator_rejects_unknown():
    run = C2Run()
    trace = run.finish()
    assessment = assess(trace, "positive_play")
    assert vector(assessment["full"]) == (0, 0, 0, 0, 0)
    trace["events"][0]["data"]["input"]["personnel"]["offense"][0] = 99
    assert run.trace()["events"][0]["data"]["input"]["personnel"]["offense"] == [2, 2, 1]
    with pytest.raises(ValueError, match="Unknown evaluator"):
        assess(run.trace(), "invented")


def test_packaged_fixture_is_the_supplied_reference():
    path = Path(__file__).resolve().parents[1] / "examples/c2/single-play-fixture.json"
    assert load_fixture(path) == load_fixture()


def test_failed_run_cannot_restart_or_advance(monkeypatch):
    run = C2Run()
    monkeypatch.setattr(run.policies["D_HC"], "decide", lambda obs: Decision())
    with pytest.raises(ValueError):
        run.finish()
    assert run.status == "failed" and not run.world.messages
    call_count = len(events(run.trace(), "PolicyInvoked"))
    with pytest.raises(RuntimeError, match="Failed"):
        run.finish()
    with pytest.raises(RuntimeError, match="Failed"):
        run.advance(until="choose")
    assert len(events(run.trace(), "PolicyInvoked")) == call_count


def test_communication_rule_iterators_and_mutable_input():
    channels = ["oc_qb"]
    rule = CommunicationRule(BeforePhase("choose"), channels)
    channels.clear()
    assert rule.channels == ("oc_qb",)
    run = C2Run(communication_rules=iter(DEFAULT_COMMUNICATION_RULES))
    trace = run.finish()
    assert len(events(trace, "CommunicationDelivered")) == 5
    assert run.world.observe("O_HC")["inbox"]


def test_non_boolean_intervention_is_rejected():
    with pytest.raises(TypeError, match="boolean"):
        compare_fixture(mask="false")


def test_branch_order_iterator_executes_both_continuations():
    comparison = compare_fixture(branch_order=iter(("masked", "reference")))
    assert set(comparison.traces) == {"reference", "masked"}
    assert vector(comparison.summary()["difference"]) == (10, 10, 10, -10, -10)


def test_custom_evaluator_does_not_modify_world_or_input(tmp_path):
    comparison = compare_fixture()
    trace = comparison.traces["masked"]
    original_hash = digest(trace)
    def custom(measurement, parameters):
        value = measurement["yards"] * parameters["scale"]
        measurement["yards"] = 999
        return {role: value if role in ROLES[:3] else -value for role in ROLES}
    evaluator = Evaluator("scaled_yards", "1", custom, {"scale": 2})
    assert vector(assess(trace, evaluator)["full"]) == (12, 12, 12, -12, -12)
    assert digest(trace) == original_hash
    bundle = comparison.export(tmp_path / "custom")
    saved = json.loads(rescore_export(bundle, evaluator=evaluator).read_text(encoding="utf-8"))
    assert vector(saved["difference"]) == (20, 20, 20, -20, -20)
    assert saved["evaluator"]["parameters"] == {"scale": 2}
    assert saved["evaluator"]["callable_source_sha256"]
