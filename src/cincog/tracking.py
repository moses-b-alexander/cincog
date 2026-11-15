"""Portable event bundles, comparisons and source provenance for any case."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import importlib.metadata
import inspect
import json
from pathlib import Path
import platform
import re
import subprocess
from uuid import uuid4

from .core import canonical, digest
from .evaluation import Evaluator, assess


def code_identity(value):
    """Best-effort provenance for extension code, including external projects.

    This records the definition and its file, not a closure's captured variables,
    imported dependencies, remote tool implementations or provider model weights.
    """
    result = {"callable": f"{value.__module__}.{getattr(value, '__qualname__', type(value).__qualname__)}",
              "source_sha256": None, "file": None, "file_sha256": None}
    try:
        result["source_sha256"] = hashlib.sha256(inspect.getsource(value).encode("utf-8")).hexdigest()
        path = Path(inspect.getfile(value)).resolve()
        if path.is_file():
            result.update(file=str(path), file_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    except (OSError, TypeError):
        pass
    return result


def _installed_version(name):
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def source_identity():
    root = Path(__file__).resolve().parents[2]
    package = Path(__file__).resolve().parent
    identity = {"python": platform.python_version(), "versions": {
        name: _installed_version(name) for name in ("cincog", "numpy", "gymnasium", "pettingzoo", "jsonschema", "mcp")},
        "package_sha256": {str(p.relative_to(package)): hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in sorted(package.rglob("*")) if p.suffix in (".py", ".json", ".html", ".css", ".js")}}
    try:
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL)
        base = git("rev-parse", "HEAD").decode().strip()
        diff = git("diff", "--binary", "HEAD")
        untracked = git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")
        hashes = {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                  for name in sorted(filter(None, untracked)) if (root / name).is_file()}
        identity.update(base_commit=base, tracked_diff_sha256=hashlib.sha256(diff).hexdigest(),
                        untracked_sha256=hashes,
                        working_source_sha256=digest({"base": base, "diff": hashlib.sha256(diff).hexdigest(), "untracked": hashes}))
    except (subprocess.SubprocessError, OSError):
        identity["base_commit"] = None
    return identity


@dataclass
class Comparison:
    checkpoint: object
    traces: dict
    reference: str
    treatment: str
    hypotheses: dict | None = None

    def __post_init__(self):
        if self.hypotheses is not None and (set(self.hypotheses) != {"null", "alternative"} or
                any(not isinstance(v, str) or not v.strip() for v in self.hypotheses.values())):
            raise ValueError("Hypotheses must contain nonempty null and alternative statements")
        if self.reference == self.treatment or not {self.reference, self.treatment} <= set(self.traces):
            raise ValueError("Comparison requires distinct named reference and treatment traces")
        reference = self.traces[self.reference]
        for name, trace in self.traces.items():
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", name):
                raise ValueError("Condition names must be safe filename identifiers")
            if re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", name, re.I):
                raise ValueError("Condition names must not be reserved Windows filenames")
            if trace["status"] != "completed" or trace["condition"] != name:
                raise ValueError("Trace must be completed and match its condition name")
            if trace["role_order"] != reference["role_order"] or digest(trace["configuration"]) != digest(reference["configuration"]):
                raise ValueError("Comparison traces must share actors and case configuration")
            if (trace["ancestry"] or {}).get("checkpoint_sha256") != self.checkpoint.sha256:
                raise ValueError("Comparison traces must continue the supplied checkpoint")
        if len({name.casefold() for name in self.traces}) != len(self.traces):
            raise ValueError("Condition names must be distinct ignoring case for portable filenames")

    def summary(self):
        ref, treatment = self.traces[self.reference], self.traces[self.treatment]
        calls = {event["id"] for trace in self.traces.values() for event in trace["events"] if event["kind"] == "PolicyInvoked"}
        return {"schema_version": "cincog.comparison.v1", "execution_kind": ref["execution_kind"],
                "hypotheses": self.hypotheses,
                "status": "completed", "contrast": f"{self.treatment}_minus_{self.reference}",
                "role_order": ref["role_order"], "lineage_root_id": ref["lineage_root_id"],
                "root_history_count": len({t["lineage_root_id"] for t in self.traces.values()}),
                "actual_policy_calls": len(calls),
                "policy_calls_by_condition": {n: sum(e["kind"] == "PolicyInvoked" for e in t["events"]) for n, t in self.traces.items()},
                "conditions": {n: {"outcome": t["outcome"], "returns": t["returns"]} for n, t in self.traces.items()},
                "difference": {a: treatment["returns"]["full"][a]-ref["returns"]["full"][a] for a in ref["role_order"]},
                "interpretation": "Conditional continuation contrast; root counts do not establish statistical independence"}

    def export(self, directory):
        # Revalidate mutable input before touching the filesystem.
        self.__post_init__()
        collection = Path(directory).resolve()
        collection.mkdir(parents=True, exist_ok=True)
        comparison_id = str(uuid4())
        root = collection / f"comparison-{comparison_id}"
        root.mkdir()
        def write(name, value):
            path = root / name
            path.write_text(json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False)+"\n", encoding="utf-8")
            return {"path": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        trace_files = {name: write(f"{name}.trace.json", trace) for name, trace in self.traces.items()}
        event_files = {}
        for name, trace in self.traces.items():
            path = root / f"{name}.events.jsonl"
            path.write_text("".join(canonical(e)+"\n" for e in trace["events"]), encoding="ascii")
            event_files[name] = {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        checkpoint_file = write("checkpoint.json", {"sha256": self.checkpoint.sha256, "payload": self.checkpoint.payload})
        config_file = write("configuration.json", self.traces[self.reference]["configuration"])
        summary_file = write("comparison.json", self.summary())
        write("manifest.json", {"schema_version": "cincog.bundle.v1", "comparison_id": comparison_id, "traces": trace_files,
            "events": event_files, "checkpoint": checkpoint_file, "configuration": config_file,
            "comparison": summary_file, "contrast": {"reference": self.reference, "treatment": self.treatment}})
        return root.resolve()


def rescore_export(directory, *, evaluator: Evaluator, reference=None, treatment=None, assessment=assess):
    """Read hash-verified traces and write a new assessment without editing inputs."""
    root = Path(directory).resolve()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "cincog.bundle.v1":
        raise ValueError("Unsupported bundle schema")
    contrast = manifest.get("contrast", {})
    reference = reference if reference is not None else contrast.get("reference")
    treatment = treatment if treatment is not None else contrast.get("treatment")
    if reference == treatment or not {reference, treatment} <= set(manifest.get("traces", {})):
        raise ValueError("Bundle needs explicit reference and treatment conditions")
    assessments, actors = {}, None
    for name, item in manifest["traces"].items():
        path = (root / item["path"]).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Trace path escapes export directory")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise ValueError(f"Trace hash mismatch: {name}")
        trace = json.loads(data)
        if actors is not None and actors != trace["role_order"]:
            raise ValueError("Bundle trace actor sets differ")
        actors = trace["role_order"]
        assessments[name] = assessment(trace, evaluator)
    result = {"schema_version": "cincog.assessment.v1", "evaluator": evaluator.identity(),
              "source_trace_files": manifest["traces"], "assessments": assessments,
              "contrast": f"{treatment}_minus_{reference}",
              "difference": {a: assessments[treatment]["full"][a]-assessments[reference]["full"][a] for a in actors}}
    path = root / f"assessment-{evaluator.id}-{uuid4().hex[:8]}.json"
    with path.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2, ensure_ascii=True, allow_nan=False)
        file.write("\n")
    return path
