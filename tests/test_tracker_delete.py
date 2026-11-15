import hashlib
import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from cincog.batch import BatchExperiment, run_batch, write_json
from cincog.c2 import ScriptedPolicy, StochasticC2World, compare_fixture
from cincog.tracker import Tracker, create_server


def saved_batch(root, names=("first", "second")):
    return run_batch([BatchExperiment(name, lambda seed: StochasticC2World(cycles=1),
        lambda seed, actor, initial: ScriptedPolicy(actor, initial)) for name in names], output=root)


def file_hashes(directory):
    return {str(p.relative_to(directory)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.rglob("*") if p.is_file()}


def confirmed_delete(tracker, identity):
    preview = tracker.prepare_delete(identity)
    return tracker.delete(identity, confirmation=preview["confirmation"])


def test_permanent_delete_is_selected_only_and_updates_shared_index(tmp_path):
    result = saved_batch(tmp_path)
    write_json(result.directory / "plan.json", {"shared": "authoring plan"})
    entries = {r["experiment"]: r for r in result.summary["runs"]}
    first = result.directory / entries["first"]["directory"]
    second = result.directory / entries["second"]["directory"]
    sibling_hashes = file_hashes(second)
    plan_bytes = (result.directory / "plan.json").read_bytes()
    tracker = Tracker(tmp_path)
    catalog = {e["name"]: e for e in tracker.catalog()["experiments"]}
    identity = catalog["first"]["id"]
    tracker.detail(identity)
    before = file_hashes(result.directory)
    preview = tracker.prepare_delete(identity)
    assert preview["shared_batch"] and preview["file_count"] > 0
    assert file_hashes(result.directory) == before  # First confirmation never deletes.
    with pytest.raises(ValueError, match="second confirmation"):
        tracker.delete(identity)
    deleted = tracker.delete(identity, confirmation=preview["confirmation"])
    assert deleted["files_removed"] and deleted["permanent"]
    assert not first.exists() and file_hashes(second) == sibling_hashes
    assert (result.directory / "plan.json").read_bytes() == plan_bytes
    assert [e["name"] for e in Tracker(tmp_path).catalog()["experiments"]] == ["second"]
    manifest = json.loads((result.directory / "batch.json").read_text())
    assert len(manifest["runs"]) == 1 and manifest["planned_runs"] == 1
    assert manifest["counts"]["completed"] == 1 and manifest["completed_cycles"] == 1
    assert "first" not in manifest["configurations"]
    assert tracker.detail(catalog["second"]["id"])["counts"]["PolicyInvoked"] == 7
    with pytest.raises(KeyError):
        tracker.detail(identity, full=True)
    with pytest.raises(KeyError):
        tracker.restore(identity)
    with pytest.raises(ValueError, match="second confirmation"):
        tracker.delete(identity, confirmation=preview["confirmation"])


def test_last_experiment_data_removed_and_job_reports_deleted(tmp_path, monkeypatch):
    from cincog.jobs import LocalJobs
    job_id = "a"*32
    job = tmp_path / job_id
    job.mkdir()
    write_json(job / "job.json", {"job_id": job_id, "pid": 1})
    result = saved_batch(job / "batch", ("only",))
    write_json(result.directory / "plan.json", {"private": "authoring"})
    tracker = Tracker(tmp_path, alive=lambda pid: False)
    identity = tracker.catalog()["experiments"][0]["id"]
    confirmed_delete(tracker, identity)
    assert list(result.directory.iterdir()) == [result.directory / "batch.json"]
    receipt = json.loads((result.directory / "batch.json").read_text())
    assert receipt["status"] == "deleted" and receipt["runs"] == []
    assert receipt["configurations"] == {} and "source" not in receipt
    monkeypatch.setattr("cincog.jobs._alive", lambda pid: False)
    assert LocalJobs(tmp_path).status(job_id)["status"] == "deleted"
    assert tracker.catalog()["experiments"] == []


@pytest.mark.parametrize("pid", [123, None])
def test_managed_job_must_finish_writing_after_batch_completion(tmp_path, pid):
    job = tmp_path / ("b"*32)
    job.mkdir()
    write_json(job / "job.json", {"job_id": "b"*32, "pid": pid})
    result = saved_batch(job / "batch", ("finishing",))
    result.summary["configurations"]["finishing"]["plan_sha256"] = "pending-authoring-plan"
    write_json(result.directory / "batch.json", result.summary)
    tracker = Tracker(tmp_path, alive=lambda pid: True)
    identity = tracker.catalog()["experiments"][0]["id"]
    before = file_hashes(result.directory)
    with pytest.raises(ValueError, match="still finishing"):
        tracker.prepare_delete(identity)
    assert file_hashes(result.directory) == before
    write_json(result.directory / "plan.json", {"plan": "finalized"})
    assert tracker.prepare_delete(identity)["permanent"]


def test_comparison_removes_whole_bundle_and_preserves_other_comparison(tmp_path):
    directory = compare_fixture().export(tmp_path)
    sibling = compare_fixture().export(tmp_path)
    original = file_hashes(sibling)
    tracker = Tracker(tmp_path)
    identity = next(e["id"] for e in tracker.catalog()["experiments"] if e["path"] == str(directory))
    preview = tracker.prepare_delete(identity)
    assert preview["runs"] == 2
    tracker.delete(identity, confirmation=preview["confirmation"])
    assert not directory.exists() and file_hashes(sibling) == original
    assert len(tracker.catalog()["experiments"]) == 1


def test_direct_plan_finalization_blocks_deletion_until_writer_finishes(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import cincog.batch as batch_module
    from cincog.authoring import default_plan, execute_plan
    from cincog.ollama import OllamaClient, OllamaConfig

    def transport(path, request):
        if path == "/api/tags":
            return {"models": [{"name": "qwen3:8b-8k", "digest": "mock-only"}]}
        observation = json.loads(request["messages"][-1]["content"])
        decision = ScriptedPolicy(observation["role"], {}).decide(observation)
        return {"done": True, "message": {"content": json.dumps(decision.to_dict())}}

    entered, release = threading.Event(), threading.Event()
    def paused_write(path, value):
        if path.name == "plan.json":
            entered.set()
            assert release.wait(10), "Test must release the paused plan writer"
        return write_json(path, value)

    monkeypatch.setattr(batch_module, "write_json", paused_write)
    plan = default_plan()
    plan["replicas"] = 1
    plan["experiments"][0]["terminal"] = {"kind": "cycle_count", "count": 1}
    client = OllamaClient(OllamaConfig(num_ctx=4096, num_predict=192), transport=transport)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(execute_plan, plan, output=tmp_path, client=client)
        try:
            assert entered.wait(10), "Execution must reach the final plan write"
            tracker = Tracker(tmp_path, alive=lambda _: True)
            entry = tracker.catalog()["experiments"][0]
            assert entry["status"] == "completed"
            before = file_hashes(tmp_path)
            with pytest.raises(ValueError, match="still finishing"):
                tracker.prepare_delete(entry["id"])
            assert file_hashes(tmp_path) == before
        finally:
            release.set()
        result = future.result(timeout=10)
    assert (result.directory / "plan.json").is_file()
    confirmed_delete(tracker, entry["id"])
    assert list(result.directory.iterdir()) == [result.directory / "batch.json"]


@pytest.mark.parametrize("unknown", [False, True])
def test_active_or_unknown_writer_cannot_be_deleted(tmp_path, unknown):
    result = saved_batch(tmp_path, ("active",))
    manifest = result.summary
    manifest["status"] = "running"
    if unknown:
        manifest.pop("coordinator_pid")
    write_json(result.directory / "batch.json", manifest)
    tracker = Tracker(tmp_path, alive=lambda _: True)
    identity = tracker.catalog()["experiments"][0]["id"]
    with pytest.raises(ValueError, match="Finish or cancel"):
        tracker.prepare_delete(identity)
    assert not (tmp_path / ".cincog-deleted").exists()


@pytest.mark.parametrize("identity", ["../batch.json", "", "a"*23, "a"*24+"/../x"])
def test_invalid_identity_cannot_address_files(tmp_path, identity):
    tracker = Tracker(tmp_path)
    with pytest.raises(KeyError):
        tracker.delete(identity)
    with pytest.raises(KeyError):
        tracker.restore(identity)
    assert list(tmp_path.iterdir()) == []


def test_stale_or_expired_confirmation_does_not_delete(tmp_path):
    result = saved_batch(tmp_path, ("stale",))
    tracker = Tracker(tmp_path)
    identity = tracker.catalog()["experiments"][0]["id"]
    preview = tracker.prepare_delete(identity)
    directory = result.directory / result.summary["runs"][0]["directory"]
    (directory / "new-note.txt").write_text("new evidence")
    before = file_hashes(result.directory)
    with pytest.raises(ValueError, match="changed"):
        tracker.delete(identity, confirmation=preview["confirmation"])
    assert file_hashes(result.directory) == before
    preview = tracker.prepare_delete(identity)
    tracker.pending_deletions[preview["confirmation"]]["expires"] = 0
    with pytest.raises(ValueError, match="expired"):
        tracker.delete(identity, confirmation=preview["confirmation"])
    assert file_hashes(result.directory) == before


def test_active_state_rechecked_at_second_confirmation(tmp_path):
    result = saved_batch(tmp_path, ("changed",))
    tracker = Tracker(tmp_path, alive=lambda _: True)
    identity = tracker.catalog()["experiments"][0]["id"]
    preview = tracker.prepare_delete(identity)
    manifest = result.summary
    manifest["status"] = "running"
    write_json(result.directory / "batch.json", manifest)
    before = file_hashes(result.directory)
    with pytest.raises(ValueError, match="Finish or cancel"):
        tracker.delete(identity, confirmation=preview["confirmation"])
    assert file_hashes(result.directory) == before


@pytest.mark.parametrize("unsafe", ["..", "../escape", ".", "batch.json", "overlap", "absolute"])
def test_unsafe_run_paths_never_delete_files(tmp_path, unsafe):
    result = saved_batch(tmp_path)
    manifest = result.summary
    manifest["runs"][0]["directory"] = (manifest["runs"][1]["directory"] if unsafe == "overlap" else
                                       str(tmp_path / "outside") if unsafe == "absolute" else unsafe)
    write_json(result.directory / "batch.json", manifest)
    before = file_hashes(result.directory)
    tracker = Tracker(tmp_path)
    identity = next(e["id"] for e in tracker.catalog()["experiments"] if e["name"] == "first")
    with pytest.raises(ValueError):
        tracker.prepare_delete(identity)
    assert file_hashes(result.directory) == before


def test_comparison_cannot_delete_tracker_root(tmp_path):
    directory = compare_fixture().export(tmp_path)
    tracker = Tracker(directory)
    identity = tracker.catalog()["experiments"][0]["id"]
    before = file_hashes(directory)
    with pytest.raises(ValueError, match="strictly inside"):
        tracker.prepare_delete(identity)
    assert file_hashes(directory) == before


def test_auxiliary_directory_and_windows_reparse_flag_are_rejected(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from cincog.deletion import checked_path
    result = saved_batch(tmp_path, ("malformed",))
    (result.directory / "plan.json").mkdir()
    tracker = Tracker(tmp_path)
    identity = tracker.catalog()["experiments"][0]["id"]
    with pytest.raises(ValueError, match="metadata paths"):
        tracker.prepare_delete(identity)
    target = tmp_path / "reparse"
    target.mkdir()
    original_lstat = type(target).lstat
    def marked(path):
        info = original_lstat(path)
        if path == target:
            return SimpleNamespace(st_mode=info.st_mode, st_file_attributes=0x400)
        return info
    monkeypatch.setattr(type(target), "lstat", marked)
    with pytest.raises(ValueError, match="symlinks or junctions"):
        checked_path(tmp_path, target)


def test_partial_io_failure_retains_manifest_and_requires_new_confirmation(tmp_path, monkeypatch):
    result = saved_batch(tmp_path, ("locked",))
    tracker = Tracker(tmp_path)
    identity = tracker.catalog()["experiments"][0]["id"]
    preview = tracker.prepare_delete(identity)
    target = result.directory / result.summary["runs"][0]["directory"] / "trace.json"
    original_unlink = type(target).unlink
    def locked(path, *args, **kwargs):
        if path == target:
            raise PermissionError("test-only file lock")
        return original_unlink(path, *args, **kwargs)
    monkeypatch.setattr(type(target), "unlink", locked)
    with pytest.raises(OSError, match="some files may already be removed"):
        tracker.delete(identity, confirmation=preview["confirmation"])
    assert (result.directory / "batch.json").exists() and target.exists()
    monkeypatch.setattr(type(target), "unlink", original_unlink)
    with pytest.raises(ValueError, match="second confirmation"):
        tracker.delete(identity, confirmation=preview["confirmation"])
    assert confirmed_delete(tracker, identity)["files_removed"]


def test_links_and_nested_experiments_are_rejected(tmp_path):
    result = saved_batch(tmp_path, ("links",))
    directory = result.directory / result.summary["runs"][0]["directory"]
    tracker = Tracker(tmp_path)
    identity = tracker.catalog()["experiments"][0]["id"]
    write_json(directory / "manifest.json", {"another": "bundle"})
    with pytest.raises(ValueError, match="another experiment"):
        tracker.prepare_delete(identity)
    (directory / "manifest.json").unlink()
    sentinel = tmp_path / "keep.txt"
    sentinel.write_text("keep")
    try:
        (directory / "link.txt").symlink_to(sentinel)
    except OSError:
        pytest.skip("Creating symlinks requires Windows developer mode or privilege")
    with pytest.raises(ValueError):
        tracker.prepare_delete(identity)
    assert sentinel.read_text() == "keep"


def test_legacy_hidden_records_can_restore_or_permanently_delete(tmp_path):
    result = saved_batch(tmp_path, ("legacy",))
    tracker = Tracker(tmp_path)
    entry = tracker.catalog()["experiments"][0]
    marker = tracker._deletion_path(entry["id"])
    marker.parent.mkdir()
    write_json(marker, entry)
    assert tracker.catalog()["experiments"] == []
    tracker.restore(entry["id"])
    assert len(tracker.catalog()["experiments"]) == 1
    write_json(marker, entry)
    confirmed_delete(tracker, entry["id"])
    assert not marker.exists()
    assert not (result.directory / result.summary["runs"][0]["directory"]).exists()


def test_deletion_requires_same_origin_and_token_and_get_never_mutates(tmp_path):
    saved_batch(tmp_path, ("http",))
    server = create_server(tmp_path, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"

    def request(path, method="GET", headers=None):
        with urlopen(Request(base+path, method=method, headers=headers or {}), timeout=5) as response:
            return json.load(response)

    try:
        catalog = request("/api/catalog")
        identity = catalog["experiments"][0]["id"]
        route = "/api/experiments/"+identity
        token = catalog["mutation_token"]
        for headers in ({}, {"Origin": base}, {"X-Cincog-Token": token},
                        {"X-Cincog-Token": token, "Origin": "https://unrelated.example"},
                        {"X-Cincog-Token": "wrong", "Origin": base},
                        {"X-Cincog-Token": token, "Origin": base, "Host": "evil.example"}):
            with pytest.raises(HTTPError) as error:
                request(route, "DELETE", headers)
            assert error.value.code == 403
        assert request(route)["name"] == "http"
        assert len(request("/api/catalog")["experiments"]) == 1
        headers = {"Origin": base, "X-Cincog-Token": token}
        preview = request(route+"/prepare-delete", "POST", headers)
        with pytest.raises(HTTPError) as error:
            request(route, "DELETE", headers)
        assert error.value.code == 409
        assert request(route)["name"] == "http"
        headers["X-Cincog-Delete-Confirmation"] = preview["confirmation"]
        assert request(route, "DELETE", headers)["files_removed"] is True
        assert request("/api/catalog")["experiments"] == []
        for suffix in ("", "/export"):
            with pytest.raises(HTTPError) as error:
                request(route+suffix)
            assert error.value.code == 404
        with pytest.raises(HTTPError) as error:
            request(route+"/restore", "POST", headers)
        assert error.value.code == 404
    finally:
        server.shutdown()
        thread.join(5)
        server.server_close()
