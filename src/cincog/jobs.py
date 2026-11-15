"""Durable local jobs for MCP clients; no shell execution or remote delivery."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

from .batch import write_json


def find_batch(directory):
    """Find a job's sole batch, including pre-UUID layouts. Never guess 'latest'."""
    directory = Path(directory)
    candidates = ([directory / "batch.json"] if (directory / "batch.json").is_file() else [])
    candidates.extend(directory.glob("batch-*/batch.json"))
    if len(candidates) > 1:
        raise ValueError("Job has multiple batch manifests; expected one")
    return candidates[0] if candidates else None


def _alive(pid):
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


class LocalJobs:
    def __init__(self, output_root):
        self.root = Path(output_root).resolve()

    def _directory(self, job_id):
        if not re.fullmatch(r"[a-f0-9]{32}", job_id):
            raise ValueError("Invalid job id")
        return self.root / job_id

    def start(self, document):
        from .authoring import plan_preview, validate_plan
        validate_plan(document)
        preview = plan_preview(document)
        self.root.mkdir(parents=True, exist_ok=True)
        job_id = uuid4().hex
        directory = self._directory(job_id)
        directory.mkdir()
        write_json(directory / "plan.json", document)
        command = [sys.executable, "-m", "cincog", "execute", str(directory / "plan.json"),
                   "--output", str(directory / "batch"), "--cancel-file", str(directory / "cancel.requested")]
        with (directory / "worker.log").open("wb") as log:
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        write_json(directory / "job.json", {"job_id": job_id, "pid": process.pid, "preview": preview})
        return {"job_id": job_id, "status": "started", "directory": str(directory), "preview": preview}

    def status(self, job_id):
        directory = self._directory(job_id)
        job = json.loads((directory / "job.json").read_text(encoding="utf-8"))
        batch_path = find_batch(directory / "batch")
        batch = json.loads(batch_path.read_text(encoding="utf-8")) if batch_path else None
        status = batch["status"] if batch else "starting"
        alive = _alive(job["pid"])
        if status in ("running", "starting") and not alive:
            status = "interrupted"
        runs = []
        for entry in [] if batch is None else batch["runs"]:
            run_path = batch_path.parent / entry["directory"]
            item = dict(entry)
            for filename in ("status.json", "progress.json"):
                path = run_path / filename
                if path.exists():
                    item.update(json.loads(path.read_text(encoding="utf-8")))
            if status == "interrupted" and item.get("status") in ("planned", "running"):
                item["status"] = "interrupted"
            item["run_number"] = entry["replica"] + (1 if batch.get("replica_index_base", 0) == 0 else 0)
            runs.append({k: item.get(k) for k in ("run_id", "run_number", "directory", "experiment", "replica", "status", "stop_reason", "phase", "cycle", "actor", "last_event", "completed_cycles", "policy_calls", "model_requests", "error")})
        result = {"job_id": job_id, "status": status, "worker_alive": alive,
                  "batch_id": None if batch is None else batch.get("batch_id"),
                  "cancel_requested": (directory / "cancel.requested").exists(), "directory": str(directory),
                  "batch_manifest": str(batch_path) if batch_path else None,
                  "counts": None if batch is None else batch.get("counts"),
                  "runs": runs}
        if status == "interrupted":
            result["log_tail"] = (directory / "worker.log").read_text(encoding="utf-8", errors="replace")[-4000:]
        return result

    def cancel(self, job_id):
        state = self.status(job_id)
        if state["status"] in ("starting", "running"):
            (self._directory(job_id) / "cancel.requested").touch(exist_ok=True)
            state.update(cancel_requested=True, cancellation="Cooperative: after the current phase; in-flight model calls keep their HTTP timeout")
        return state
