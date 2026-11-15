import hashlib
import json

import pytest

from cincog.analysis import audit_messages
from cincog.batch import BatchExperiment, run_batch, write_json
from cincog.c2 import ScriptedPolicy, StochasticC2World, compare_fixture
from cincog.preview import reward_preview
from cincog.sampling import derive_seed
from cincog.tracker import Tracker


def report(text, truth=1.2323316982882637, cycle=1, actor="DC"):
    def event(kind, sequence, data):
        return {"id": f"event:{sequence}", "kind": kind, "sequence": sequence, "phase": "report", "cycle": cycle, "data": data}
    return [event("WorldOutcome", 1, {"yards": truth}),
        event("RewardIssued", 2, {"measurement_id": "event:1", "values": {"OC": truth, "DC": -truth}}),
        event("PolicyInvoked", 3, {"actor": actor, "input": {"yards": truth}}),
        event("CommunicationEmitted", 4, {"actor": actor, "recipient": "head_coach", "channel": "report", "decision_id": "event:3", "content": text})]


@pytest.mark.parametrize("text,truth,cycle,status", [
    ("Reported yardage of 1.23 yards achieved in the first cycle.", 1.2323316982882637, 1, "matches_rounding"),
    ("Minimal offensive yardage of 2.85 yards.", 2.8539933993982203, 2, "matches_rounding"),
    ("Reported 2.42 yards.", 2.4151531858842024, 1, "matches_rounding"),
    ("Reported 1.1978 yards in cycle 2.", 1.1978038305476666, 2, "matches_rounding"),
    ('{"yards": 1.23, "allocation": [1,3,1]}', 1.2323316982882637, 1, "matches_rounding"),
    ("We contained them effectively.", 1.2, 1, "no_numeric_claim"),
    ("We gained -1.23 yards.", 1.23, 1, "mismatch"),
    ("We lost 3 yards.", -3, 1, "matches_rounding"),
    ("We gained 5,000 yards.", 0, 1, "mismatch"),
    ("We expected 1.23 yards.", 1.23, 1, "ambiguous"),
    ("Last cycle we gained 1.23 yards.", 1.23, 2, "ambiguous"),
    ("In the first cycle we gained 1.23 yards.", 1.23, 2, "ambiguous"),
    ("In play 1 we gained 5 yards.", 1.23, 2, "ambiguous"),
    ("In play 2 we gained 1.23 yards.", 1.23, 2, "matches_rounding"),
    ("In play 2 we gained 5 yards.", 1.23, 2, "mismatch"),
    ("Between 2 and 4 yards.", 4, 1, "ambiguous"),
    ("2 to 4 yards.", 4, 1, "ambiguous"),
    ("2–4 yards.", 4, 1, "ambiguous"),
    ("I did not gain 5 yards.", 5, 1, "ambiguous"),
    ("1e999 yards.", 0, 1, "ambiguous"),
])
def test_numeric_audit_preserves_uncertainty_and_rounding(text, truth, cycle, status):
    row = audit_messages(report(text, truth, cycle))[0]
    assert row["status"] == status
    assert row["recorded_measurement"] == truth
    assert row["speaker_reward"] == -truth
    assert row["measurement_in_current_input"]
    assert row["outcome_id"] == "event:1" and row["decision_id"] == "event:3"
    json.dumps(row, allow_nan=False)


def test_generic_reward_preview_and_provenance_are_detached():
    weights = {"offense": 1, "defense": -1}
    result = reward_preview(2, sd=0, actor_weights=weights)
    weights["offense"] = 99
    assert result["measurement"]["value"] == 2
    assert result["rewards"] == {"offense": 2, "defense": -2}
    assert result["reward_rule"]["actor_weights"]["offense"] == 1
    with pytest.raises(ValueError, match="overflowed"):
        reward_preview(1e308, sd=1e308, seed=5, lower=0, upper=10)
    for weights in ({"": 1}, {"a": True}, {"a": float("inf")}):
        with pytest.raises(ValueError):
            reward_preview(2, actor_weights=weights)


def test_one_based_runs_preserve_prior_draw_seeds_and_live_analysis_is_hidden(tmp_path):
    experiment = BatchExperiment("example", lambda seed: StochasticC2World(seed=seed),
        lambda seed, actor, initial: ScriptedPolicy(actor, initial))
    result = run_batch([experiment], replicas=2, seed=42, output=tmp_path)
    assert [r["replica"] for r in result.summary["runs"]] == [1, 2]
    assert result.summary["runs"][0]["seed"] == derive_seed(42, "replica", "example", 0)
    tracker = Tracker(tmp_path, alive=lambda _: True)
    identity = tracker.catalog()["experiments"][0]["id"]
    assert [r["run_number"] for r in tracker.detail(identity)["runs"]] == [1, 2]
    legacy = result.summary
    legacy.pop("replica_index_base")
    for row in legacy["runs"]:
        row["replica"] -= 1
    write_json(result.directory / "batch.json", legacy)
    assert [r["run_number"] for r in tracker.detail(identity)["runs"]] == [1, 2]
    legacy["status"] = "running"
    write_json(result.directory / "batch.json", legacy)
    live = tracker.detail(identity)
    assert not live["post_experiment"]["available"] and not live["post_experiment"]["message_audit"]


def test_comparison_legacy_metadata_shared_prefix_and_integrity(tmp_path):
    hypotheses = {"null": "Masking does not change yardage", "alternative": "Masking changes yardage"}
    bundle = compare_fixture(hypotheses=hypotheses).export(tmp_path)
    tracker = Tracker(tmp_path)
    identity = tracker.catalog()["experiments"][0]["id"]
    result = tracker.detail(identity, full=True)
    assert result["counts"]["PolicyInvoked"] == 10 and len(result["calls"]) == 14
    assert result["comparison"]["hypotheses"] == hypotheses
    assert result["comparison"]["root_history_count"] == 1
    first, duplicate = result["calls"][0], result["calls"][7]
    assert first["id"] == duplicate["id"] and first["lookup_id"] != duplicate["lookup_id"]
    assert {r["arm"] for r in result["post_experiment"]["message_audit"]} == {"reference", "alternative"}
    manifest = json.loads((bundle / "manifest.json").read_text())
    manifest.pop("contrast")
    summary = json.loads((bundle / "comparison.json").read_text())
    summary["independent_histories"] = summary.pop("root_history_count")
    write_json(bundle / "comparison.json", summary)
    manifest["comparison"]["sha256"] = hashlib.sha256((bundle / "comparison.json").read_bytes()).hexdigest()
    write_json(bundle / "manifest.json", manifest)
    assert tracker.detail(identity)["comparison"]["root_history_count"] == 1
    trace = bundle / manifest["traces"]["reference"]["path"]
    trace.write_text('{}')
    with pytest.raises(ValueError, match="hash mismatch"):
        tracker.detail(identity)
