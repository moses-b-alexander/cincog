import copy
import threading
from dataclasses import replace

import pytest

from cincog import ExperimentSpec, Phase, Run, TerminalCondition, UIOptions
from cincog.authoring import default_plan, plan_preview, validate_plan
from cincog.batch import BatchExperiment, run_batch
from cincog.c2 import ScriptedPolicy, StochasticC2World
from cincog.sampling import NormalSampler
from cincog.tracker import Tracker


def sequence(monkeypatch, values):
    monkeypatch.setattr(NormalSampler, "sample", lambda self, mean, **kw:
                        {"value": values[kw["cycle"]-1], "mean": mean})


def test_rolling_strict_boundary_final_reports_and_sparse_reward(monkeypatch):
    sequence(monkeypatch, [3, 3, 4, 0])

    class SparseWorld(StochasticC2World):
        def on_cycle_end(self):
            self.issue_reward(dict.fromkeys(self.spec.actors, 0.5),
                              evaluator={"id": "cycle_bonus", "version": "1", "parameters": {}})

    run = Run(SparseWorld(terminal=TerminalCondition.rolling_sum_below("yards", window=3, threshold=10)), policy_factory=ScriptedPolicy)
    trace = run.finish()
    checks = [e for e in trace["events"] if e["kind"] == "TerminalConditionEvaluated"]
    assert [e["data"]["eligible"] for e in checks] == [False, False, True, True]
    assert [e["data"]["met"] for e in checks] == [False, False, False, True]
    assert checks[2]["data"]["total"] == 10
    assert checks[3]["data"]["total"] == 7
    assert run.world.yards == 0 and run.world.cycle == 4
    events = trace["events"]
    assert sum(e["kind"] == "PolicyInvoked" for e in events) == 28
    assert sum(e["kind"] == "RewardIssued" for e in events) == 8
    last = [e for e in events if e["cycle"] == 4]
    assert sum(e["kind"] == "CommunicationDelivered" and e["phase"] == "report" for e in last) == 2
    assert last[-1]["kind"] == "TerminalReached"
    assert next(e for e in last if e["kind"] == "CycleCompleted")["data"]["additional_cycle_reward"]
    with pytest.raises(RuntimeError, match="completed"):
        run.finish()


def test_rolling_checkpoint_restores_window_and_unreached_breakpoint(monkeypatch):
    sequence(monkeypatch, [2, 2, 2, 2])
    run = Run(StochasticC2World(), policy_factory=ScriptedPolicy)
    point = run.advance(until="choose", cycle=4)
    left = Run.restore(point, world_factory=StochasticC2World, policy_restore=ScriptedPolicy.restore)
    right = Run.restore(point, world_factory=StochasticC2World, policy_restore=ScriptedPolicy.restore)
    assert len(left.world.terminal_history) == 3
    left.world.terminal_history[0]["value"] = 100
    assert right.world.terminal_history[0]["value"] == 2
    with pytest.raises(RuntimeError, match="before requested breakpoint"):
        right.advance(until="choose", cycle=50)
    assert right.status == "completed" and right.world.cycle == 4
    assert right.world.terminal_result["total"] == 8


@pytest.mark.parametrize("window", [1, 2, 4, 7])
def test_warmup_uses_exactly_n_complete_cycles(monkeypatch, window):
    sequence(monkeypatch, [0]*window)
    world = StochasticC2World(terminal=TerminalCondition.rolling_sum_below("yards", window=window, threshold=10))
    trace = Run(world, policy_factory=ScriptedPolicy).finish()
    checks = [e["data"] for e in trace["events"] if e["kind"] == "TerminalConditionEvaluated"]
    assert len(checks) == window and len(trace["outcome"]["plays"]) == window
    for i, check in enumerate(checks[:-1], 1):
        assert not check["eligible"] and not check["met"] and "total" not in check
        assert check["samples_collected"] == i and check["warmup_remaining"] == window-i
    assert checks[-1]["eligible"] and checks[-1]["met"] and checks[-1]["total"] == 0
    assert checks[-1]["warmup_remaining"] == 0
    assert [p["cycle"] for p in checks[-1]["values"]] == list(range(1, window+1))


def test_default_four_play_rule_keeps_equality_then_slides(monkeypatch):
    sequence(monkeypatch, [2, 2, 3, 3, 0])
    plan = default_plan()
    assert plan["experiments"][0]["terminal"] == {"kind": "rolling_sum_below", "metric": "yards", "window": 4, "threshold": 10}
    trace = Run(StochasticC2World(), policy_factory=ScriptedPolicy).finish()
    checks = [e["data"] for e in trace["events"] if e["kind"] == "TerminalConditionEvaluated"]
    assert checks[3]["total"] == 10 and not checks[3]["met"]
    assert checks[4]["total"] == 8 and checks[4]["met"]
    assert [p["cycle"] for p in checks[4]["values"]] == [2, 3, 4, 5]


def test_never_can_cancel_without_hidden_cycle_cap(monkeypatch, tmp_path):
    sequence(monkeypatch, [10]*4)
    stop = threading.Event()

    class CancelWorld(StochasticC2World):
        def on_cycle_end(self):
            if self.cycle == 4:
                stop.set()

    experiment = BatchExperiment("manual", lambda seed: CancelWorld(terminal=TerminalCondition.never()),
                                 lambda seed, actor, initial: ScriptedPolicy(actor, initial))
    with pytest.warns(RuntimeWarning, match="UNBOUNDED"):
        result = run_batch([experiment], output=tmp_path, cancel=stop)
    item, trace = next(result.traces())
    assert item["status"] == "cancelled" and item["stop_reason"] == "manual_cancellation"
    assert item["completed_cycles"] == 4 and item["policy_calls"] == 28
    assert not any(e["kind"] == "TerminalReached" for e in trace["events"])


@pytest.mark.parametrize("values", [[], [1, 2], [None], [float("nan")], [True]])
def test_invalid_terminal_measurements_are_not_silent_zero(values):
    terminal = TerminalCondition.rolling_sum_below("yards", window=3, threshold=10)
    events = [{"kind": "WorldOutcome", "cycle": 1, "id": str(i), "data": {"yards": value}}
              for i, value in enumerate(values)]
    with pytest.raises(ValueError, match="Terminal"):
        terminal.evaluate(1, events, [])


def test_required_terminal_legacy_finite_migration_and_unknown_preview():
    with pytest.raises(TypeError, match="terminal"):
        ExperimentSpec("missing", ("a",), (Phase("act", ("a",)),))
    spec = ExperimentSpec("explicit", ("a",), (Phase("act", ("a",)),), terminal=TerminalCondition.after_cycles(2))
    old = spec.to_dict()
    old.update(schema_version="cincog.experiment.v1")
    del old["terminal"], old["ui"]
    assert ExperimentSpec.from_dict(old).terminal == TerminalCondition.after_cycles(2)
    plan = default_plan()
    preview = plan_preview(plan)
    assert preview["planned_plays"] is None and preview["max_model_requests_including_repairs"] is None
    assert preview["decisions_per_cycle"] == 7
    bad = copy.deepcopy(plan)
    del bad["experiments"][0]["terminal"]
    with pytest.raises(ValueError, match="required"):
        validate_plan(bad)
    plan["experiments"][0]["terminal"] = {"kind": "never"}
    assert "UNBOUNDED" in plan_preview(plan)["warnings"][0]
    plan["schema_version"] = "cincog.plan.v1"
    del plan["experiments"][0]["terminal"], plan["experiments"][0]["ui"]
    plan["experiments"][0]["cycles"] = 2
    assert plan_preview(plan)["actor_decisions"] == 28


def test_precision_changes_presentation_only_and_graph_is_case_scoped(monkeypatch, tmp_path):
    sequence(monkeypatch, [1.23456])
    experiment = BatchExperiment("display", lambda seed: StochasticC2World(cycles=1, ui=UIOptions(float_precision=1)),
                                 lambda seed, actor, initial: ScriptedPolicy(actor, initial))
    result = run_batch([experiment], output=tmp_path)
    tracker = Tracker(tmp_path)
    detail = tracker.detail(tracker.catalog()["experiments"][0]["id"])
    assert detail["ui"]["float_precision"] == 1
    assert detail["outcomes"][0]["yards"] == 1.23456
    assert len(detail["agent_graph"]["edges"]) == 5
    assert not any(e["sender"] == "OC" and e["recipient"] == "DC" for e in detail["agent_graph"]["edges"])
    assert detail["runs"][0]["terminal_evidence"]["met"]
    from examples.relay import RelayWorld
    from cincog.presentation import experiment_graph
    relay = experiment_graph(RelayWorld().configuration())
    assert {n["id"] for n in relay["nodes"]} == {"sender", "receiver"}
    assert len(relay["edges"]) == 1 and not relay["hierarchy_declared"]
    with pytest.raises(ValueError, match="float_precision"):
        UIOptions(float_precision=3.5)
