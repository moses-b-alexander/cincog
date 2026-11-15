"""Validated, experiment-scoped permanent deletion of local records."""
from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

from .core import digest


def checked_path(root, path):
    """Reject root deletion, escapes and reparse points, including Windows junctions."""
    root, path = Path(root).resolve(), Path(path).absolute()
    if path == root or not path.is_relative_to(root) or path.resolve() != path:
        raise ValueError("Deletion target must stay strictly inside the tracker root")
    cursor = root
    for part in path.relative_to(root).parts:
        cursor /= part
        try:
            info = cursor.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Deletion cannot follow symlinks or junctions")
    return path


def run_path(root, batch, relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError("Invalid run directory")
    value = Path(relative)
    if value.drive or value.root or any(p in (".", "..") for p in value.parts) or not value.parts:
        raise ValueError("Run directory must be a relative child path")
    result = checked_path(root, batch / value)
    if result == batch or not result.is_relative_to(batch):
        raise ValueError("Run directory escapes its batch")
    return result


def inventory(root, target):
    target = checked_path(root, target)
    if not target.exists():
        return []
    info = target.lstat()
    if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
        raise ValueError("Unsupported file type in deletion scope")
    result = [{"path": str(target.relative_to(root)), "directory": stat.S_ISDIR(info.st_mode),
               "size": info.st_size, "mtime": info.st_mtime_ns, "ctime": info.st_ctime_ns,
               "inode": info.st_ino}]
    if target.is_dir():
        for child in sorted(target.iterdir()):
            result.extend(inventory(root, child))
    return result


@dataclass
class DeletionPlan:
    root: Path
    manifest_path: Path
    manifest: dict
    name: str
    kind: str
    state: str
    targets: list[Path]
    inventory: list[dict]
    revision: str
    remaining_runs: list[dict]

    def preview(self):
        files = [item for item in self.inventory if not item["directory"]]
        return {"name": self.name, "kind": self.kind, "file_count": len(files),
                "bytes": sum(item["size"] for item in files),
                "runs": len(self.manifest.get("traces", {})) if self.kind == "comparison" else
                        sum(r["experiment"] == self.name for r in self.manifest["runs"]),
                "shared_batch": bool(self.remaining_runs), "permanent": True}


def prepare(root, manifest_path, name, kind, state):
    root = Path(root).resolve()
    manifest_path = checked_path(root, manifest_path)
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    batch = manifest_path.parent
    remaining = []
    if state not in ("completed", "finished_with_incomplete_runs", "failed", "cancelled", "interrupted"):
        raise ValueError("Finish or cancel the batch before deleting; active or unknown writers cannot be deleted")
    if kind == "comparison":
        if manifest.get("schema_version") != "cincog.bundle.v1":
            raise ValueError("Unsupported comparison manifest")
        # A comparison owns its whole bundle; never recursively remove the tracker root.
        targets = [checked_path(root, batch)]
    else:
        if manifest.get("schema_version") != "cincog.batch.v1":
            raise ValueError("Unsupported batch manifest")
        entries = manifest["runs"]
        paths = [run_path(root, batch, entry["directory"]) for entry in entries]
        if any(path.exists() and not path.is_dir() for path in paths):
            raise ValueError("Run directory points to a file")
        for i, path in enumerate(paths):
            for other in paths[i+1:]:
                if path.is_relative_to(other) or other.is_relative_to(path):
                    raise ValueError("Run directories overlap; cannot isolate this experiment")
        targets = [path for entry, path in zip(entries, paths) if entry["experiment"] == name]
        remaining = [entry for entry in entries if entry["experiment"] != name]
        if not targets:
            raise KeyError(name)
        if not remaining:
            auxiliary = [checked_path(root, batch / filename) for filename in ("plan.json", ".batch-owner")]
            if any(path.exists() and not path.is_file() for path in auxiliary):
                raise ValueError("Batch metadata paths must be files, not directories")
            targets += auxiliary
    items = []
    for target in targets:
        items.extend(inventory(root, target))
    for item in items:
        path = root / item["path"]
        if not item["directory"] and path.name in ("batch.json", "manifest.json") and path != manifest_path:
            raise ValueError("Deletion scope contains another experiment bundle")
    revision = digest({"manifest": hashlib.sha256(raw).hexdigest(), "inventory": items,
                       "targets": [str(p.relative_to(root)) for p in targets], "state": state})
    return DeletionPlan(root, manifest_path, manifest, name, kind, state, targets, items, revision, remaining)


def atomic_json(root, path, value):
    path = checked_path(root, path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=".delete-index-", suffix=".tmp", delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(value, stream, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        checked_path(root, path)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def execute(plan):
    """Called only after the tracker revalidates a confirmed preview under its lock.

    Filesystem deletion is not transactional. Keep the owning manifest until the
    last operation so partial failures remain discoverable and can be retried.
    """
    root = plan.root
    # Validate the entire tree before removing anything, then re-check each path.
    current = []
    for target in plan.targets:
        current.extend(inventory(root, target))
    if current != plan.inventory:
        raise ValueError("Files changed; review and confirm deletion again")
    for item in plan.inventory:
        path = root / item["path"]
        if not item["directory"] and path != plan.manifest_path:
            checked_path(root, path).unlink()
    directories = [root / item["path"] for item in plan.inventory if item["directory"]]
    for directory in sorted(directories, key=lambda p: len(p.parts), reverse=True):
        if plan.kind == "comparison" and directory == plan.manifest_path.parent:
            continue
        checked_path(root, directory).rmdir()
    if plan.kind == "comparison":
        if set(plan.manifest_path.parent.iterdir()) != {plan.manifest_path}:
            raise ValueError("Bundle changed during deletion; some files were removed, review the remaining files before retrying")
        checked_path(root, plan.manifest_path).unlink()
        checked_path(root, plan.manifest_path.parent).rmdir()
    elif not plan.remaining_runs:
        # A small receipt keeps LocalJobs.status accurate without keeping run data.
        atomic_json(root, plan.manifest_path, {"schema_version": "cincog.batch.v1",
            "batch_id": plan.manifest.get("batch_id"), "status": "deleted",
            "deleted_at": datetime.now(timezone.utc).isoformat(), "runs": [], "configurations": {},
            "counts": {"completed": 0, "failed": 0, "cancelled": 0}, "planned_runs": 0,
            "independent_completed_runs": 0, "completed_cycles": 0})
    else:
        updated = copy.deepcopy(plan.manifest)
        updated["runs"] = plan.remaining_runs
        updated.get("configurations", {}).pop(plan.name, None)
        counts = {s: sum(r["status"] == s for r in plan.remaining_runs) for s in ("completed", "failed", "cancelled")}
        updated.update(counts=counts, planned_runs=len(plan.remaining_runs),
                       independent_completed_runs=counts["completed"],
                       completed_cycles=sum(r.get("completed_cycles", 0) for r in plan.remaining_runs),
                       status="interrupted" if plan.state == "interrupted" else
                              "completed" if counts["completed"] == len(plan.remaining_runs) else "finished_with_incomplete_runs")
        atomic_json(root, plan.manifest_path, updated)
    return {"files_removed": True, "file_count": plan.preview()["file_count"], "bytes": plan.preview()["bytes"]}
