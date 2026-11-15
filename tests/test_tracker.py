import json
from pathlib import Path
import threading
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

import pytest

from cincog.batch import BatchExperiment, run_batch, write_json
from cincog.c2 import ScriptedPolicy, StochasticC2World
from cincog.jobs import LocalJobs, find_batch
from cincog.tracker import JournalReader, Tracker, create_server, index_events


def event(kind, identity, data=None, phase="advise", cycle=1):
    return {"kind": kind, "id": identity, "data": data or {}, "phase": phase, "cycle": cycle}


def test_partial_journal_tail_and_corrupt_record_are_visible(tmp_path):
    path = tmp_path / "events.jsonl"
    first = json.dumps(event("PhaseEntered", "one")) + "\n"
    second = json.dumps(event("PhaseExited", "two")) + "\n"
    path.write_text(first + second[:20])
    reader = JournalReader(path)
    assert len(reader.refresh()) == 1 and reader.partial
    with path.open("a") as stream:
        stream.write(second[20:])
    assert len(reader.refresh()) == 2 and not reader.partial
    assert len(reader.refresh()) == 2
    with path.open("a") as stream:
        stream.write("invalid\n")
    assert len(reader.refresh()) == 2 and reader.errors


def test_decision_attempts_delivery_exposure_and_interrupted_requests():
    events = [event("PolicyInvoked", "world:e1", {"actor": "a", "delivery_ids": []}),
        event("ModelRequest", "r1", {"decision_id": "world:e1", "request_id": "req1", "attempt": 1}),
        event("ModelResponse", "r2", {"decision_id": "world:e1", "request_id": "req1", "content": "invalid"}),
        event("ModelAttemptFailed", "r3", {"decision_id": "world:e1", "request_id": "req1", "error": "bad JSON"}),
        event("ModelRequest", "r4", {"decision_id": "world:e1", "request_id": "req2", "attempt": 2})]
    running = index_events(events, "running")["calls"][0]
    assert running["attempts"][0]["status"] == "failed"
    assert running["attempts"][1]["status"] == "pending"
    stopped = index_events(events, "interrupted")["calls"][0]
    assert stopped["status"] == "response not recorded"
    assert len(stopped["attempts"]) == 2
    events += [event("PolicyReturned", "r5", {"decision_id": "world:e1", "decision": {"actions": [], "communications": [{"channel": "x", "content": "hi"}]}}),
        event("CommunicationEmitted", "msg", {"decision_id": "world:e1", "actor": "a", "recipient": "b", "channel": "x", "content": "hi"}),
        event("PhaseExited", "exit"),
        event("CommunicationDelivered", "delivery", {"source_id": "msg"}),
        event("PolicyInvoked", "next", {"actor": "b", "delivery_ids": [], "available_delivery_ids": ["delivery"]}, phase="commit"),
        event("PolicyInvoked", "later", {"actor": "b", "delivery_ids": ["delivery"]}, phase="commit"),
        event("PolicyInvoked", "again", {"actor": "b", "delivery_ids": ["delivery"]}, phase="commit"),
        event("PolicyInvoked", "unknown", {"actor": "b", "delivery_ids": None}, phase="commit")]
    result = index_events(events, "completed")
    assert result["calls"][0]["status"] == "committed"
    assert result["included_deliveries"] == 1 and result["input_inclusions"] == 2
    assert result["unknown_exposure_calls"] == 1
    assert result["messages"][0]["deliveries"][0]["input_inclusions"] == 2


def batch(root, names=("same_name",), replicas=1):
    return run_batch([BatchExperiment(name, lambda seed: StochasticC2World(seed=seed, cycles=2),
        lambda seed, actor, initial: ScriptedPolicy(actor, initial),
        {"experiment": {"case": "c2_count_gap_normal", "cycles": 2}}) for name in names],
        replicas=replicas, max_workers=2, output=root)


def test_duplicate_names_tabs_exact_counts_author_revisions_and_safe_paths(tmp_path):
    first = batch(tmp_path, ("same_name", "second"), replicas=2)
    batch(tmp_path)
    request = {"kind": "ModelRequest", "request_id": "author-id"}
    write_json(first.directory / "plan.json", {"source_document": {"author_events": [request], "source_document": {"author_events": [request]}}})
    tracker = Tracker(tmp_path)
    catalog = tracker.catalog()["experiments"]
    assert len(catalog) == 3 and len({e["id"] for e in catalog}) == 3
    entry = next(e for e in catalog if e["name"] == "same_name" and e["batch_id"] == first.summary["batch_id"])
    detail = tracker.detail(entry["id"], full=True)
    assert detail["counts"]["PolicyInvoked"] == 28
    assert detail["counts"]["CommunicationDelivered"] == 20
    assert detail["counts"]["included_deliveries"] == 16
    assert detail["author_requests"] == 1
    assert all(c["status"] == "committed" for c in detail["calls"])
    assert tracker.detail(entry["id"])["calls"][0].get("input") is None
    corrupt = dict(first.summary)
    corrupt["runs"][0]["directory"] = "../escape"
    write_json(first.directory / "batch.json", corrupt)
    with pytest.raises(ValueError, match="escapes"):
        tracker.detail(entry["id"])


def test_interrupted_coordinator_preserves_finished_runs(tmp_path):
    result = batch(tmp_path, replicas=2)
    manifest = result.summary
    manifest["status"] = "running"
    manifest["runs"][1]["status"] = "running"
    write_json(result.directory / "batch.json", manifest)
    write_json(result.directory / manifest["runs"][1]["directory"] / "status.json", manifest["runs"][1])
    tracker = Tracker(tmp_path, alive=lambda _: False)
    entry = tracker.catalog()["experiments"][0]
    assert entry["status"] == "interrupted"
    assert [r["status"] for r in tracker.detail(entry["id"])["runs"]] == ["completed", "interrupted"]
    manifest["status"] = "completed"
    write_json(result.directory / "batch.json", manifest)
    assert tracker.catalog()["experiments"][0]["status"] == "completed"


def test_completed_experiment_audit_survives_failed_sibling(tmp_path):
    def fail_world(seed):
        raise ValueError("Mock sibling failure")
    policy = lambda seed, actor, initial: ScriptedPolicy(actor, initial)
    result = run_batch([
        BatchExperiment("complete", lambda seed: StochasticC2World(seed=seed, cycles=1), policy),
        BatchExperiment("failed", fail_world, policy),
    ], output=tmp_path)
    assert result.summary["counts"] == {"completed": 1, "failed": 1, "cancelled": 0}
    tracker = Tracker(tmp_path)
    entries = {entry["name"]: entry["id"] for entry in tracker.catalog()["experiments"]}
    complete = tracker.detail(entries["complete"])
    failed = tracker.detail(entries["failed"])
    assert complete["status"] == "finished_with_incomplete_runs"
    assert complete["post_experiment"]["available"]
    assert len(complete["post_experiment"]["message_audit"]) == 2
    assert not failed["post_experiment"]["available"]
    assert failed["post_experiment"]["message_audit"] == []
    assert failed["post_experiment"]["counts"] == {}


@pytest.mark.parametrize("legacy", [True, False])
def test_jobs_find_legacy_and_uuid_batches(tmp_path, monkeypatch, legacy):
    job_id = "a" * 32
    job = tmp_path / job_id
    job.mkdir()
    write_json(job / "job.json", {"job_id": job_id, "pid": 123})
    monkeypatch.setattr("cincog.jobs._alive", lambda _: True)
    jobs = LocalJobs(tmp_path)
    assert jobs.status(job_id)["status"] == "starting"
    result = batch(job / "batch")
    if legacy:
        for path in list(result.directory.iterdir()):
            path.rename(result.directory.parent / path.name)
        result.directory.rmdir()
    manifest = find_batch(job / "batch")
    assert manifest.is_file()
    state = jobs.status(job_id)
    assert state["status"] == "completed" and len(state["runs"]) == 1
    assert state["batch_id"] == result.summary["batch_id"]
    assert state["runs"][0]["run_id"] == result.summary["runs"][0]["run_id"]


def test_http_exact_call_export_and_host_check(tmp_path):
    batch(tmp_path)
    server = create_server(tmp_path, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    def get(path):
        with urlopen(base + path, timeout=5) as response:
            return json.load(response)
    try:
        identity = get('/api/catalog')["experiments"][0]["id"]
        detail = get('/api/experiments/' + identity)
        call_id = detail["calls"][0]["id"]
        call = get(f'/api/experiments/{identity}/calls/{quote(call_id, safe="")}')
        assert call["input"]["actor"] == "O_HC"
        assert len(get(f'/api/experiments/{identity}/export')["calls"]) == 14
        with pytest.raises(HTTPError) as error:
            urlopen(Request(base, headers={"Host": "evil.example"}), timeout=5)
        assert error.value.code == 403
        with pytest.raises(HTTPError) as error:
            urlopen(Request(base + '/api/catalog', method='POST'), timeout=5)
        assert error.value.code == 403
    finally:
        server.shutdown()
        thread.join(5)
        server.server_close()


def test_empty_root_has_no_demo_data(tmp_path):
    assert Tracker(tmp_path).catalog()["experiments"] == []
