import asyncio
import copy
import json
from pathlib import Path
import sys
import threading

import pytest

from cincog.authoring import default_plan, execute_plan, freeze_plan, plan_preview, validate_plan
from cincog.batch import BatchExperiment, run_batch
from cincog.c2 import ROLES, ScriptedPolicy, StochasticC2World, count_gap_mean
from cincog.core import digest
from cincog.evaluation import assess
from cincog.c2 import get_evaluator
from cincog.ollama import OllamaClient, OllamaConfig, OllamaPolicy
from cincog.runtime import ObservationIntervention, Run
from cincog.sampling import NormalSampler, derive_seed


class MockOllama:
    """Test double; never counted as live-model evidence."""
    def __init__(self, *, invalid=False, fail_cycle=None):
        self.invalid = invalid
        self.fail_cycle = fail_cycle
        self.calls = []

    def __call__(self, path, request):
        if path == "/api/tags":
            return {"models": [{"name": "qwen3:8b-8k", "digest": "mock-only"}]}
        self.calls.append(copy.deepcopy(request))
        if self.invalid:
            return {"done": True, "done_reason": "stop", "message": {"content": '{"bad":true}'}}
        observation = json.loads(request["messages"][-1]["content"])
        if observation["cycle"] == self.fail_cycle:
            raise OSError("simulated provider failure")
        decision = ScriptedPolicy(observation["role"], {}).decide(observation)
        return {"done": True, "done_reason": "stop", "model": "qwen3:8b-8k", "message": {"content": json.dumps(decision.to_dict())}, "eval_count": 1}


def mock_client(transport=None):
    client = OllamaClient(OllamaConfig(num_ctx=4096, num_predict=192), transport=transport or MockOllama())
    client.preflight()
    return client


def test_chosen_count_mean_and_sample_replay():
    assert count_gap_mean([3, 1, 1], [3, 2, 1]) == 0
    assert count_gap_mean([1, 3, 1], [3, 2, 1]) == 2
    assert count_gap_mean([5, 0, 0], [0, 6, 0]) == 10
    sampler = NormalSampler()
    left = sampler.sample(0, seed=42, cycle=1)
    right = sampler.sample(2, seed=42, cycle=1)
    assert left == sampler.sample(0, seed=42, cycle=1)
    assert left["standard_normal"] == right["standard_normal"]
    assert right["raw"] == pytest.approx(left["raw"]+2)
    assert all(0 <= sampler.sample(2, seed=42, cycle=c)["value"] <= 10 for c in range(1, 100))
    assert left["key_sha256"] != sampler.sample(0, seed=42, cycle=2)["key_sha256"]
    assert NormalSampler(sd=0).sample(2, seed=42, cycle=1)["value"] == 2
    with pytest.raises(ValueError):
        NormalSampler(sd=float("nan"))
    with pytest.raises(ValueError):
        count_gap_mean([0, 0, 0], [3, 2, 1])


def test_multicycle_state_sampling_checkpoint_and_feedback():
    factory = lambda: StochasticC2World(seed=10, cycles=3)
    run = Run(factory(), policy_factory=ScriptedPolicy)
    point = run.advance(until="choose")
    control = Run.restore(point, world_factory=factory, policy_restore=ScriptedPolicy.restore)
    def hide(actor, observation):
        if actor == "QB":
            observation["defensive_appearance"] = None
        return observation
    treated = Run.restore(point, world_factory=factory, policy_restore=ScriptedPolicy.restore,
                          intervention=ObservationIntervention("hide", "1", hide))
    traces = [control.finish(), treated.finish()]
    outcomes = [[e["data"] for e in t["events"] if e["kind"] == "WorldOutcome"] for t in traces]
    assert [e["sampling"]["standard_normal"] for e in outcomes[0]] == [e["sampling"]["standard_normal"] for e in outcomes[1]]
    for trace in traces:
        assert sum(e["kind"] == "PolicyInvoked" for e in trace["events"]) == 21
        assert len(trace["outcome"]["plays"]) == 3
        assert trace["returns"]["full"]["QB"] == sum(p["yards"] for p in trace["outcome"]["plays"])
        for event in trace["events"]:
            if event["kind"] == "PolicyInvoked" and event["cycle"] > 1:
                assert event["data"]["input"]["recent_outcomes"]
                assert event["data"]["feedback_ids"]
                if event["data"]["actor"] in ("QB", "O_HC", "D_HC"):
                    assert all(set(p) == {"cycle", "yards"} for p in event["data"]["input"]["recent_outcomes"])
    before = digest(traces[0])
    assess(traces[0], get_evaluator("positive_play"))
    assert digest(traces[0]) == before


def test_sampling_configuration_and_event_reads_are_detached():
    world = StochasticC2World()
    world.configuration()["sampling"]["sd"] = 99
    world.initial_input("QB")["yardage_rule"]["normal"]["sd"] = 99
    assert world.sampling["sd"] == 2
    world.emit("Test", payload={"value": 1})
    world.events[0]["data"]["payload"]["value"] = 99
    assert world.events[0]["data"]["payload"]["value"] == 1


def test_all_model_invocations_and_real_request_logging_with_mock_transport(tmp_path):
    transport = MockOllama()
    plan = default_plan()
    plan["experiments"][0]["terminal"] = {"kind": "cycle_count", "count": 2}
    plan["replicas"] = 1
    result = execute_plan(plan, output=tmp_path / "mock", client=mock_client(transport))
    assert result.summary["counts"] == {"completed": 1, "failed": 0, "cancelled": 0}
    item, trace = next(result.traces())
    assert item["model_requests"] == item["policy_calls"] == len(transport.calls) == 14
    model_events = [e for e in trace["events"] if e["kind"] == "ModelRequest"]
    assert set(e["data"]["actor"] for e in model_events) == set(ROLES)
    assert all(e["data"]["request"]["think"] is False for e in model_events)
    journal = [json.loads(line) for line in (result.directory/item["directory"]/"events.jsonl").read_text().splitlines()]
    assert journal == trace["events"]
    for event in model_events:
        parent = next(e for e in trace["events"] if e["id"] == event["data"]["decision_id"])
        assert parent["sequence"] < event["sequence"]


def test_invalid_model_never_falls_back_and_partial_failure_counts_survive(tmp_path):
    plan = default_plan()
    plan["replicas"] = 1
    transport = MockOllama(invalid=True)
    bad = execute_plan(plan, output=tmp_path/"invalid", client=mock_client(transport))
    assert bad.summary["counts"]["failed"] == 1
    item, trace = next(bad.traces())
    assert item["model_requests"] == 2 and item["policy_calls"] == 1
    assert not any(e["kind"] == "ActionApplied" for e in trace["events"])
    failed = execute_plan(plan, output=tmp_path/"failed-later", client=mock_client(MockOllama(fail_cycle=2)))
    assert failed.summary["completed_cycles"] == 1
    assert failed.summary["runs"][0]["policy_calls"] == 8


def test_replica_order_workers_failures_and_progress_callback(tmp_path):
    def experiment(name):
        return BatchExperiment(name, lambda seed: StochasticC2World(seed=seed, cycles=2),
                               lambda seed, actor, initial: ScriptedPolicy(actor, initial))
    one = run_batch([experiment("a"), experiment("b")], replicas=2, seed=4, max_workers=1, output=tmp_path/"one")
    def broken_progress(item):
        raise RuntimeError("progress UI failed")
    many = run_batch([experiment("b"), experiment("a")], replicas=2, seed=4, max_workers=3,
                     output=tmp_path/"many", progress=broken_progress)
    def outcomes(result):
        return {(x["experiment"], x["replica"]): (x["seed"], t["outcome"]) for x, t in result.traces()}
    assert outcomes(one) == outcomes(many)
    assert many.summary["status"] == "completed" and len(many.summary["progress_errors"]) == 4
    old_manifest = (one.directory / "batch.json").read_bytes()
    repeated = run_batch([experiment("a")], replicas=2, seed=4, output=tmp_path/"one")
    assert repeated.directory != one.directory
    assert repeated.summary["batch_id"] != one.summary["batch_id"]
    assert repeated.summary["runs"][0]["seed"] == one.summary["runs"][0]["seed"]
    assert repeated.summary["runs"][0]["run_id"] != one.summary["runs"][0]["run_id"]
    assert (one.directory / "batch.json").read_bytes() == old_manifest
    cancelled = threading.Event()
    cancelled.set()
    result = run_batch([experiment("a")], replicas=2, output=tmp_path/"cancelled", cancel=cancelled)
    assert result.summary["counts"]["cancelled"] == 2


def test_validation_freeze_preview_and_binding_mismatch(tmp_path):
    plan = default_plan()
    preview = plan_preview(plan)
    assert preview["actor_decisions"] is None and preview["resolved_plan"] == plan
    for field in ("window",):
        bad = copy.deepcopy(plan)
        bad["experiments"][0]["terminal"][field] = 2.0
        with pytest.raises(ValueError, match="integer"):
            validate_plan(bad)
    bad = copy.deepcopy(plan)
    bad["experiments"][0]["code"] = "arbitrary code"
    with pytest.raises(ValueError):
        validate_plan(bad)
    frozen = freeze_plan(plan)
    frozen["plan"]["replicas"] = 3
    with pytest.raises(ValueError, match="hash mismatch"):
        validate_plan(frozen)
    edited = freeze_plan(frozen)
    assert validate_plan(edited)["replicas"] == 3
    with pytest.raises(ValueError, match="binding"):
        execute_plan(plan, output=tmp_path/"mismatch", client=OllamaClient(OllamaConfig(model="other"), transport=MockOllama()))


@pytest.mark.parametrize("plan_limit,client_limit", [(1, 4), (4, 1)])
def test_injected_client_concurrency_mismatch_fails_before_requests(tmp_path, plan_limit, client_limit):
    plan = default_plan()
    plan["agents"]["max_concurrent_requests"] = plan_limit
    calls = []
    client = OllamaClient(OllamaConfig(num_ctx=4096, num_predict=192),
        max_concurrent_requests=client_limit, transport=lambda *args: calls.append(args))
    output = tmp_path / "mismatched-concurrency"
    with pytest.raises(ValueError, match="concurrency"):
        execute_plan(plan, output=output, client=client)
    assert calls == []
    assert not output.exists()


def test_policy_restore_preserves_private_memory_and_rejects_changed_model():
    client = mock_client()
    world = StochasticC2World(cycles=2)
    run = Run(world, policy_factory=lambda a, i: OllamaPolicy(a, i, client=client, history_turns=1))
    point = run.advance(until="advise", cycle=2)
    restored = Run.restore(point, world_factory=lambda: StochasticC2World(cycles=2),
        policy_restore=lambda state: OllamaPolicy.restore(state, client=client))
    assert len(restored.policies["OC"].history) == 1
    assert restored.policies["OC"].decision_count == 2
    assert len(restored.finish()["outcome"]["plays"]) == 2


def test_zero_history_and_legacy_restore_preserve_invocation_seed_schedule():
    transport = MockOllama()
    client = mock_client(transport)
    world = StochasticC2World(cycles=1)
    observation = world.observe("O_HC")
    policy = OllamaPolicy("O_HC", world.initial_input("O_HC"), client=client, seed=12, history_turns=0)
    for ordinal in range(3):
        policy.decide(observation)
        expected = derive_seed(12, "actor", "O_HC", 1, "advise", ordinal)
        assert transport.calls[-1]["options"]["seed"] == derive_seed(expected, "attempt", 1) % (2**31)
        assert policy.history == [] and len(transport.calls[-1]["messages"]) == 2
    assert policy.capture()["decision_count"] == 3

    legacy = policy.capture()
    del legacy["decision_count"]
    legacy["history_turns"] = 1
    decision = ScriptedPolicy("O_HC", {}).decide(observation).to_dict()
    legacy["history"] = [{"observation": observation, "decision": decision} for _ in range(5)]
    restored = OllamaPolicy.restore(legacy, client=client)
    restored.decide(observation)
    expected = derive_seed(12, "actor", "O_HC", 1, "advise", 5)
    assert transport.calls[-1]["options"]["seed"] == derive_seed(expected, "attempt", 1) % (2**31)
    assert len(restored.history) == 1 and restored.decision_count == 6


def test_mcp_stdio_schema_preview_and_safe_computation(tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    async def exercise():
        params = StdioServerParameters(command=sys.executable,
            args=["-m", "cincog.mcp", "--output-root", str(tmp_path/"jobs")])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                listed = await session.list_tools()
                assert {"experiment_start", "experiment_status", "experiment_cancel", "experiment_propose"} <= {t.name for t in listed.tools}
                preview = await session.call_tool("experiment_validate", {"plan": default_plan()})
                assert not preview.isError
                data = preview.structuredContent or json.loads(preview.content[0].text)
                assert data["actor_decisions"] is None
                assert data["decisions_per_cycle"] == 7
                assert "reward_preview" in {t.name for t in listed.tools}
                assert "yardage_preview" not in {t.name for t in listed.tools}
                sample = await session.call_tool("reward_preview", {"mean": 2, "sd": 0, "actor_weights": {"offense": 1, "defense": -1}})
                assert not sample.isError
                data = sample.structuredContent or json.loads(sample.content[0].text)
                assert data["measurement"]["value"] == 2
                assert data["rewards"] == {"offense": 2, "defense": -2}
                invalid = await session.call_tool("experiment_status", {"job_id": "../escape"})
                assert invalid.isError
    asyncio.run(asyncio.wait_for(exercise(), timeout=30))


def test_mcp_authoring_does_not_block_other_tools(monkeypatch, tmp_path):
    import cincog.mcp as module
    entered, release = threading.Event(), threading.Event()
    def slow_proposal(*args, **kwargs):
        entered.set()
        release.wait(5)
        return {"plan": default_plan()}
    monkeypatch.setattr(module, "propose_plan", slow_proposal)
    async def exercise():
        server = module.create_server(tmp_path)
        pending = asyncio.create_task(server.call_tool("experiment_propose", {"prompt": "test"}))
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            assert not pending.done()
            await asyncio.wait_for(server.call_tool("experiment_schema", {}), timeout=1)
        finally:
            release.set()
            await pending
    asyncio.run(exercise())
