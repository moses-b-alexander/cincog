"""Bounded independent-run concurrency; one worker owns each world and journal."""
from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import threading
from datetime import datetime, timezone
from typing import Callable
from uuid import uuid4

from .core import canonical, digest
from .runtime import Run
from .sampling import derive_seed
from .tracking import source_identity


def write_json(path, value):
    path = Path(path)
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)


@dataclass(frozen=True)
class BatchExperiment:
    id: str
    world_factory: Callable[[int], object]
    policy_factory: Callable[[int, str, dict], object]
    configuration: dict = field(default_factory=dict)

    def __post_init__(self):
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", self.id):
            raise ValueError("Experiment id must be a safe filename identifier")
        if not callable(self.world_factory) or not callable(self.policy_factory):
            raise TypeError("Supply callable world and policy factories")
        canonical(self.configuration)


class Journal:
    def __init__(self, path):
        self.stream = Path(path).open("x", encoding="ascii")
        self.seen = set()

    def __call__(self, event):
        if event["id"] in self.seen:
            return
        self.stream.write(canonical(event) + "\n")
        self.stream.flush()
        if event["kind"] in ("PolicyInvoked", "ModelRequest", "ExecutionFailed", "CycleCompleted"):
            os.fsync(self.stream.fileno())
        self.seen.add(event["id"])

    def close(self):
        self.stream.close()


@dataclass
class BatchResult:
    directory: Path
    summary: dict

    def traces(self):
        for item in self.summary["runs"]:
            path = self.directory / item["directory"] / "trace.json"
            if path.exists():
                yield item, json.loads(path.read_text(encoding="utf-8"))


def run_batch(experiments, *, replicas=1, seed=0, max_workers=1, output, cancel=None, progress=None):
    experiments = tuple(experiments)
    if not experiments or len({e.id for e in experiments}) != len(experiments):
        raise ValueError("Supply experiments with unique identifiers")
    if type(replicas) is not int or replicas < 1 or replicas*len(experiments) > 1000:
        raise ValueError("Batch supports 1..1000 total independent runs")
    if type(max_workers) is not int or not 1 <= max_workers <= 32:
        raise ValueError("max_workers must be 1..32")
    derive_seed(seed)
    cancel = cancel or threading.Event()
    collection = Path(output).resolve()
    collection.mkdir(parents=True, exist_ok=True)
    batch_id = str(uuid4())
    root = collection / f"batch-{batch_id}"
    root.mkdir()
    # UUID allocation isolates coordinators; identities never affect random seeds.
    with (root / ".batch-owner").open("x", encoding="ascii") as owner:
        owner.write(str(os.getpid()))
    jobs = []
    lookup = {e.id: e for e in experiments}
    for experiment in experiments:
        for replica_index in range(replicas):
            replica = replica_index + 1
            run_id = str(uuid4())
            jobs.append({"experiment": experiment.id, "replica": replica,
                "seed": derive_seed(seed, "replica", experiment.id, replica_index),
                "replica_index": replica_index,
                "run_id": run_id,
                "directory": f"{experiment.id}-{replica:05d}-{run_id}", "status": "planned"})
    manifest = {"schema_version": "cincog.batch.v1", "status": "running", "root_seed": seed,
                "replica_index_base": 1,
                "batch_id": batch_id, "coordinator_pid": os.getpid(),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "replicas_per_experiment": replicas, "max_workers": max_workers,
                "configurations": {e.id: e.configuration for e in experiments},
                "source": source_identity(), "runs": jobs}
    write_json(root / "batch.json", manifest)

    def worker(job):
        experiment = lookup[job["experiment"]]
        directory = root / job["directory"]
        directory.mkdir()
        journal = Journal(directory / "events.jsonl")
        result = {**job, "status": "running"}
        write_json(directory / "status.json", result)
        live = {"policy_calls": 0, "model_requests": 0, "completed_cycles": 0}
        def sink(event):
            journal(event)
            counter = {"PolicyInvoked": "policy_calls", "ModelRequest": "model_requests", "CycleCompleted": "completed_cycles"}.get(event["kind"])
            if counter:
                live[counter] += 1
            if counter or event["kind"] in ("ModelResponse", "ExecutionFailed", "ExecutionCancelled"):
                live.update(phase=event["phase"], cycle=event["cycle"], last_event=event["kind"], actor=event["data"].get("actor"))
                write_json(directory / "progress.json", live)
        run, world = None, None
        try:
            world = experiment.world_factory(job["seed"])
            write_json(directory / "configuration.json", world.configuration())
            run = Run(world, policy_factory=lambda actor, initial: experiment.policy_factory(job["seed"], actor, initial), event_sink=sink)
            run.condition = experiment.id
            run.status = "running"
            while not world.complete:
                if cancel.is_set():
                    run.status = "cancelled"
                    world.emit("ExecutionCancelled", boundary="before_phase", reason="batch cancellation")
                    run._flush_events()
                    break
                run._run_phase()
            if world.complete:
                run.status = "completed"
            result.update(status=run.status, completed_cycles=sum(e["kind"] == "CycleCompleted" for e in world.events),
                stop_reason="terminal_condition" if world.complete else "manual_cancellation" if run.status == "cancelled" else None,
                policy_calls=sum(e["kind"] == "PolicyInvoked" for e in world.events),
                model_requests=sum(e["kind"] == "ModelRequest" for e in world.events),
                outcome=world.outcome(), returns=world.returns, lineage_root_id=run.lineage_root_id)
        except Exception as exc:
            result.update(status="failed", error={"type": type(exc).__name__, "message": str(exc)},
                          phase=None if world is None else world.phase, cycle=None if world is None else world.cycle)
            if run is not None:
                run.status = "failed"
            if world is not None:
                for event in world.events:
                    journal(event)
        finally:
            if world is not None:
                result.update(completed_cycles=world.events.count_kind("CycleCompleted"),
                    policy_calls=world.events.count_kind("PolicyInvoked"), model_requests=world.events.count_kind("ModelRequest"))
            if run is not None:
                write_json(directory / "trace.json", run.trace())
            journal.close()
            result["files"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()
                               if p.is_file() and p.name != "status.json"}
            write_json(directory / "status.json", result)
        return result

    queue = iter(range(len(jobs)))
    active = {}
    with ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="cincog-run") as pool:
        def refill():
            while len(active) < max_workers and not cancel.is_set():
                index = next(queue, None)
                if index is None:
                    break
                jobs[index]["status"] = "running"
                active[pool.submit(worker, dict(jobs[index]))] = index
        refill()
        while active:
            done, _ = wait(active, return_when=FIRST_COMPLETED)
            for future in done:
                index = active.pop(future)
                try:
                    jobs[index] = future.result()
                except Exception as exc:
                    jobs[index] = {**jobs[index], "status": "failed", "error": {"type": type(exc).__name__, "message": str(exc)}}
                if progress:
                    try:
                        progress(dict(jobs[index]))
                    except Exception as exc:
                        manifest.setdefault("progress_errors", []).append({"type": type(exc).__name__, "message": str(exc)})
            manifest["runs"] = jobs
            write_json(root / "batch.json", manifest)
            refill()
    for job in jobs:
        if job["status"] == "planned":
            job["status"] = "cancelled"
    counts = {state: sum(j["status"] == state for j in jobs) for state in ("completed", "failed", "cancelled")}
    manifest.update(status="completed" if counts["completed"] == len(jobs) else "finished_with_incomplete_runs",
                    finished_at=datetime.now(timezone.utc).isoformat(),
                    counts=counts, planned_runs=len(jobs), independent_completed_runs=counts["completed"],
                    completed_cycles=sum(j.get("completed_cycles", 0) for j in jobs),
                    interpretation="Runs are replication units; cycles within a run share agent memory. No population claim from this smoke test.")
    write_json(root / "batch.json", manifest)
    return BatchResult(root, manifest)
