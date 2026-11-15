"""Loopback experiment tracker with confirmed permanent deletion of experiment records.

The researcher view is privileged: it includes private policy initialization and
actual requests. It is not an observation endpoint for participant agents.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import threading
import time
from urllib.parse import unquote, urlparse

from .jobs import _alive, find_batch
from .analysis import audit_messages
from .presentation import display_options, experiment_graph, terminal_spec, terminal_evidence
from .termination import UIOptions
from .deletion import prepare as prepare_deletion, execute as execute_deletion


CAPABILITIES = {
    "transport": "stdio MCP (controller); native Ollama JSON (participants)",
    "controller_tools": ["experiment_schema", "experiment_propose", "experiment_validate",
                         "experiment_freeze", "experiment_start", "experiment_status",
                         "experiment_cancel", "reward_preview"],
    "participants": [
        {"actor": "O_HC", "name": "Offensive head coach", "phase": "advise", "actions": [], "channels": ["o_advice → OC"]},
        {"actor": "D_HC", "name": "Defensive head coach", "phase": "advise", "actions": [], "channels": ["d_advice → DC"]},
        {"actor": "OC", "name": "Offensive coordinator", "phase": "commit / report", "actions": ["commit_offense"], "channels": ["oc_qb → QB", "o_report → O_HC"]},
        {"actor": "DC", "name": "Defensive coordinator", "phase": "commit / report", "actions": ["commit_defense"], "channels": ["d_report → D_HC"]},
        {"actor": "QB", "name": "Quarterback", "phase": "choose", "actions": ["choose_actual"], "channels": []},
    ],
    "note": "Participants currently return schema-constrained actions and communications. They do not receive MCP tools. Resolve samples once and issues rewards without a model call.",
}


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def contained(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Record path escapes its experiment directory")
    return path


class JournalReader:
    """Tail only complete lines. A torn write is retried on the next poll."""
    def __init__(self, path):
        self.path, self.offset = Path(path), 0
        self.events, self.errors, self.seen = [], [], set()
        self.partial = False

    def refresh(self):
        if not self.path.exists():
            return self.events
        if self.path.stat().st_size < self.offset:
            self.offset, self.events, self.errors, self.seen = 0, [], [], set()
        with self.path.open("rb") as stream:
            stream.seek(self.offset)
            block = stream.read(32 * 1024 * 1024)
        end = block.rfind(b"\n") + 1
        self.partial = end < len(block)
        for line in block[:end].splitlines():
            try:
                event = json.loads(line)
                if not isinstance(event, dict) or not all(k in event for k in ("id", "kind", "data", "phase", "cycle")):
                    raise ValueError("Missing event fields")
                if event["id"] not in self.seen:
                    self.events.append(event)
                    self.seen.add(event["id"])
            except (ValueError, UnicodeError, TypeError) as exc:
                self.errors.append(f"Unreadable journal record near byte {self.offset}: {exc}")
        self.offset += end
        return self.events


def index_events(events, status):
    calls, messages, deliveries, exposures, outcomes = {}, {}, {}, Counter(), []
    counts = Counter(e["kind"] for e in events)
    for e in events:
        data, kind = e["data"], e["kind"]
        if kind == "PolicyInvoked":
            calls[e["id"]] = {"id": e["id"], "ordinal": len(calls)+1, "actor": data["actor"],
                "phase": e["phase"], "cycle": e["cycle"], "time": e.get("time_utc"),
                "input": data, "attempts": [], "actions": [], "message_ids": [], "status": "pending"}
            exposures.update(data.get("delivery_ids") or [])
        call = calls.get(data.get("decision_id"))
        if call is not None:
            if kind == "ModelRequest":
                call["attempts"].append({"request_id": data["request_id"], "attempt": data["attempt"],
                    "request": data, "time": e.get("time_utc"), "status": "pending"})
            elif kind in ("ModelResponse", "ModelAttemptFailed"):
                attempt = next((a for a in call["attempts"] if a["request_id"] == data["request_id"]), None)
                if attempt is not None:
                    attempt["response" if kind == "ModelResponse" else "error"] = data
                    attempt["status"] = "response received" if kind == "ModelResponse" else "failed"
            elif kind == "PolicyReturned":
                call.update(decision=data["decision"], status="returned; awaiting phase commit")
            elif kind == "ActionApplied":
                call["actions"].append(data)
            elif kind == "CommunicationEmitted":
                call["message_ids"].append(e["id"])
        if kind == "PhaseExited":
            for c in calls.values():
                if (c["cycle"], c["phase"]) == (e["cycle"], e["phase"]) and "decision" in c:
                    c["status"] = "committed"
        elif kind == "CommunicationEmitted":
            messages[e["id"]] = {"id": e["id"], "cycle": e["cycle"], "phase": e["phase"], **data, "deliveries": []}
        elif kind == "CommunicationDelivered":
            deliveries[e["id"]] = {"id": e["id"], **data}
        elif kind == "WorldOutcome":
            outcomes.append({"id": e["id"], "cycle": e["cycle"], **data})
    terminal = status not in ("running", "planned", "starting")
    for call in calls.values():
        decision = call.get("decision", {})
        observation = call["input"].get("input", {})
        for action in decision.get("actions", []):
            if action.get("kind") in ("choose_actual", "choose_variant"):
                actual = action.get("payload", {}).get("actual_id", action.get("payload", {}).get("variant_id"))
                recommended = observation.get("recommended_variant")
                if actual is not None and recommended is not None and actual != recommended:
                    call["changed_instruction"] = {"recommended": recommended, "actual": actual}
        a, m = bool(decision.get("actions")), bool(decision.get("communications"))
        call["output_kind"] = "action + message" if a and m else "action" if a else "message" if m else "no output recorded"
        call["request_elapsed"] = sum(a.get("response", {}).get("elapsed_seconds", 0) for a in call["attempts"])
        if terminal:
            if call["status"] == "pending":
                call["status"] = "response not recorded" if any(a["status"] == "pending" for a in call["attempts"]) else "decision not returned"
            elif call["status"] != "committed":
                call["status"] = "not committed"
            for a in call["attempts"]:
                if a["status"] == "pending":
                    a["status"] = "response not recorded"
    for identity, delivery in deliveries.items():
        delivery["input_inclusions"] = exposures[identity]
        if delivery["source_id"] in messages:
            messages[delivery["source_id"]]["deliveries"].append(delivery)
    return {"calls": list(calls.values()), "messages": list(messages.values()), "outcomes": outcomes,
            "event_counts": dict(counts), "included_deliveries": len(set(exposures) & set(deliveries)),
            "input_inclusions": sum(exposures.values()),
            "unknown_exposure_calls": sum(c["input"].get("delivery_ids") is None for c in calls.values())}


class Tracker:
    def __init__(self, root, *, alive=_alive, float_precision=3):
        self.root, self.alive = Path(root).resolve(), alive
        self.float_precision = UIOptions(float_precision).float_precision
        self.readers, self.paths = {}, {}
        self.lock = threading.RLock()
        self.pending_deletions = {}

    def _deletion_path(self, identity):
        if not isinstance(identity, str) or not re.fullmatch(r"[0-9a-f]{24}", identity):
            raise KeyError("Unknown experiment identity")
        path = self.root / ".cincog-deleted" / f"{identity}.json"
        if contained(self.root, str(path.relative_to(self.root))) != path or path.is_symlink():
            raise ValueError("Deletion metadata cannot be redirected through links")
        return path

    def _deleted(self):
        directory = contained(self.root, ".cincog-deleted")
        if directory != self.root / ".cincog-deleted":
            raise ValueError("Deletion metadata cannot be redirected through links")
        records = []
        if directory.exists():
            for path in directory.glob("*.json"):
                if re.fullmatch(r"[0-9a-f]{24}", path.stem):
                    record = read_json(self._deletion_path(path.stem))
                    records.append({**record, "id": path.stem})
        return records

    def _deletion_plan(self, identity):
        self._deletion_path(identity)  # Validate the ID, including legacy hidden views.
        catalog = self.catalog(include_hidden=True)
        entry = next((e for e in catalog["experiments"] if e["id"] == identity), None)
        if entry is None:
            raise KeyError(identity)
        path, name, kind = self.paths[identity]
        plan = prepare_deletion(self.root, path, name, kind, entry["status"])
        # A direct caller or managed worker can still be writing its plan after
        # run_batch finalizes. Once the atomic plan write exists, that work is done;
        # an old reused PID must not block deletion of an already finalized batch.
        pending_plan = (kind == "batch" and not plan.remaining_runs and
                        any("plan_sha256" in c for c in plan.manifest.get("configurations", {}).values()) and
                        not (path.parent / "plan.json").is_file())
        if pending_plan:
            pid = plan.manifest.get("coordinator_pid")
            if type(pid) is not int or pid <= 0 or self.alive(pid):
                raise ValueError("The batch coordinator is still finishing its plan; wait before deleting")
            for parent in path.parents:
                if not parent.is_relative_to(self.root):
                    break
                job = read_json(parent / "job.json")
                if job and find_batch(parent / "batch") == path:
                    pid = job.get("pid")
                    if type(pid) is not int or pid <= 0 or self.alive(pid):
                        raise ValueError("The job worker is still finishing its plan; wait before deleting")
        return plan

    def prepare_delete(self, identity):
        """First confirmation: inspect exact disk scope, without deleting files."""
        with self.lock:
            now = time.monotonic()
            self.pending_deletions = {k: v for k, v in self.pending_deletions.items() if v["expires"] > now}
            plan = self._deletion_plan(identity)
            token = secrets.token_urlsafe(32)
            self.pending_deletions[token] = {"identity": identity, "revision": plan.revision, "expires": now+300}
            return {**plan.preview(), "id": identity, "confirmation": token, "expires_in_seconds": 300}

    def delete(self, identity, *, confirmation=None):
        """Second confirmation: revalidate and permanently remove selected files."""
        with self.lock:
            self._deletion_path(identity)
            pending = self.pending_deletions.get(confirmation)
            if not pending or pending["identity"] != identity or pending["expires"] <= time.monotonic():
                raise ValueError("Review deletion again before confirming; the second confirmation is missing or expired")
            plan = self._deletion_plan(identity)
            self.pending_deletions.pop(confirmation, None)
            if plan.revision != pending["revision"]:
                raise ValueError("Experiment files changed; review and confirm deletion again")
            try:
                result = execute_deletion(plan)
            except OSError as exc:
                raise OSError("Deletion was incomplete; some files may already be removed. Review the remaining files and retry. " + str(exc)) from exc
            finally:
                self.paths.clear()
                self.readers.clear()
            self._deletion_path(identity).unlink(missing_ok=True)
            return {"deleted": identity, "permanent": True, **result}

    def restore(self, identity):
        with self.lock:
            marker = self._deletion_path(identity)
            if not marker.exists():
                raise KeyError(identity)
            marker.unlink()  # Only the validated local metadata marker, never experiment evidence.
            self.catalog()
            return {"restored": identity}

    def catalog(self, *, include_hidden=False):
        with self.lock:
            deleted = self._deleted()
            deleted_ids = {record["id"] for record in deleted}
            items, errors, paths = [], [], {}
            for path in self.root.rglob("batch.json"):
                if not path.resolve().is_relative_to(self.root):
                    continue
                try:
                    manifest = read_json(path)
                    if not isinstance(manifest, dict) or manifest.get("schema_version") != "cincog.batch.v1":
                        continue
                    state = self._state(path, manifest)
                    for name in dict.fromkeys(r["experiment"] for r in manifest["runs"]):
                        identity = hashlib.sha256((str(path.relative_to(self.root))+"/"+name).encode()).hexdigest()[:24]
                        if identity in deleted_ids and not include_hidden:
                            continue
                        paths[identity] = (path, name, "batch")
                        items.append({"id": identity, "kind": "batch", "name": name, "batch_id": manifest.get("batch_id", self._legacy_id(path)),
                            "status": state, "path": str(path.parent), "created_at": manifest.get("created_at"),
                            "runs": sum(r["experiment"] == name for r in manifest["runs"])})
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    errors.append(f"{path.relative_to(self.root)}: {exc}")
            for path in self.root.rglob("manifest.json"):
                if not path.resolve().is_relative_to(self.root):
                    continue
                try:
                    manifest = read_json(path)
                    if not isinstance(manifest, dict) or manifest.get("schema_version") != "cincog.bundle.v1":
                        continue
                    identity = hashlib.sha256(str(path.relative_to(self.root)).encode()).hexdigest()[:24]
                    if identity in deleted_ids and not include_hidden:
                        continue
                    paths[identity] = (path, path.parent.name, "comparison")
                    items.append({"id": identity, "kind": "comparison", "name": path.parent.name,
                        "batch_id": manifest.get("comparison_id", "paired-"+identity[:8]), "status": "completed",
                        "path": str(path.parent), "created_at": None, "runs": len(manifest["traces"])})
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    errors.append(f"{path.relative_to(self.root)}: {exc}")
            self.paths = paths
            return {"experiments": sorted(items, key=lambda x: (x["status"] != "running", x["kind"] != "batch", x["created_at"] or "", x["id"])),
                    "deleted_experiments": deleted,
                    "errors": errors, "root": str(self.root), "time": datetime.now(timezone.utc).isoformat()}

    def _legacy_id(self, path):
        for parent in path.parents:
            if not parent.is_relative_to(self.root):
                break
            if (parent / "job.json").is_file():
                return read_json(parent / "job.json")["job_id"]
        return "legacy-" + hashlib.sha256(str(path).encode()).hexdigest()[:8]

    def _state(self, path, manifest):
        status = manifest["status"]
        if status not in ("running", "starting"):
            return status
        pid = manifest.get("coordinator_pid")
        if pid is None:
            for parent in path.parents:
                if not parent.is_relative_to(self.root):
                    break
                job = read_json(parent / "job.json")
                if job:
                    pid = job.get("pid")
                    break
        return (status if self.alive(pid) else "interrupted") if pid else "liveness unknown"

    def detail(self, identity, *, full=False):
        with self.lock:
            if self._deletion_path(identity).exists():
                raise KeyError(identity)
            if identity not in self.paths:
                self.catalog()
            path, name, kind = self.paths[identity]
            if kind == "comparison":
                return self._comparison_detail(identity, path, full=full)
            manifest = read_json(path)
            state = self._state(path, manifest)
            runs, calls, messages, outcomes, warnings, analyses = [], [], [], [], [], []
            totals, phases, actors, kinds, channels = Counter(), Counter(), Counter(), Counter(), Counter()
            world_config = {}
            for entry in manifest["runs"]:
                if entry["experiment"] != name:
                    continue
                directory = contained(path.parent, entry["directory"])
                if not world_config:
                    world_config = read_json(directory / "configuration.json", {})
                record = {**entry, **read_json(directory / "status.json", {}), **read_json(directory / "progress.json", {})}
                if state in ("interrupted", "liveness unknown") and record["status"] in ("planned", "running"):
                    record["status"] = state
                journal = contained(directory, "events.jsonl")
                reader = self.readers.setdefault(journal, JournalReader(journal))
                events = reader.refresh()
                index = index_events(events, record["status"])
                warnings.extend(reader.errors)
                if reader.partial:
                    number = entry["replica"] + (1 if manifest.get("replica_index_base", 0) == 0 else 0)
                    warnings.append(f"Run {number}: waiting for a complete journal line")
                counts = index["event_counts"]
                for key in ("included_deliveries", "input_inclusions", "unknown_exposure_calls"):
                    totals[key] += index[key]
                totals.update(counts)
                run_id = entry.get("run_id", entry["directory"])
                run_number = entry["replica"] + (1 if manifest.get("replica_index_base", 0) == 0 else 0)
                for collection, target in (("calls", calls), ("messages", messages), ("outcomes", outcomes)):
                    for value in index[collection]:
                        target.append({"run_id": run_id, "replica": entry["replica"], "run_number": run_number, **value})
                if record["status"] == "completed" and any("yards" in o for o in index["outcomes"]):
                    analyses.extend({"run_id": run_id, "run_number": run_number, **a} for a in audit_messages(events,
                        unmeasured_terms=("offensive rhythm", "deep ball opportunities", "quarterback's timing")))
                record.update(run_id=run_id, run_number=run_number, policy_calls=counts.get("PolicyInvoked", 0), completed_cycles=counts.get("CycleCompleted", 0),
                              terminal_evidence=terminal_evidence(events),
                              last_event_time=events[-1].get("time_utc") if events else None)
                runs.append(record)
            analysis_available = (state in ("completed", "finished_with_incomplete_runs") and
                                  bool(runs) and all(r["status"] == "completed" for r in runs))
            if not analysis_available:
                analyses = []
            for call in calls:
                phases[call["phase"]] += 1
                actors[call["actor"]] += 1
                kinds[call["output_kind"]] += 1
            for message in messages:
                channels[message["channel"]] += 1
            config = manifest.get("configurations", {}).get(name, {})
            terminal = terminal_spec(world_config) or terminal_spec(config)
            if terminal and terminal["kind"] == "never":
                warnings.append("UNBOUNDED RUN: no automatic stopping condition. Manual cancellation is required; model usage and evidence keep growing.")
            document = read_json(path.parent / "plan.json")
            if document is None:
                for parent in path.parents:
                    if not parent.is_relative_to(self.root):
                        break
                    if (parent / "job.json").exists():
                        document = read_json(parent / "plan.json")
                        break
            author_ids = set()
            revision = document or {}
            while isinstance(revision, dict):
                for event in revision.get("author_events", []):
                    if event.get("kind") == "ModelRequest":
                        author_ids.add(event.get("data", event).get("request_id", json.dumps(event, sort_keys=True)))
                revision = revision.get("source_document")
            author_requests = len(author_ids)
            result = {"id": identity, "kind": "batch", "name": name, "status": state, "batch_id": manifest.get("batch_id", self._legacy_id(path)),
                "directory": str(path.parent), "configuration": config, "runs": runs, "counts": dict(totals),
                "by_phase": dict(phases), "by_actor": dict(actors), "by_output": dict(kinds), "by_channel": dict(channels),
                "author_requests": author_requests, "author_scope": "whole batch; shared across experiment tabs",
                "calls": calls if full else [{k: v for k, v in c.items() if k not in ("input", "attempts", "decision")} for c in calls[-500:]],
                "messages": messages if full else messages[-500:], "outcomes": outcomes if full else outcomes[-500:],
                "warnings": warnings, "capabilities": CAPABILITIES,
                "agent_graph": experiment_graph(world_config, fallback_actors=actors),
                "ui": display_options(world_config or config, self.float_precision), "terminal": terminal,
                "comparison": {"kind": "unpaired", "hypotheses": config.get("experiment", {}).get("hypotheses"),
                    "note": "This tab contains independent replicas of one condition. No counterfactual treatment assignment is recorded; hypothesis text alone does not create one."},
                "post_experiment": {"available": analysis_available, "message_audit": analyses,
                    "counts": dict(Counter(a["status"] for a in analyses)),
                    "method": "Explicit current-yardage quantities or JSON yards fields; compare within half the last reported decimal unit. Ambiguous time/expectation claims are left ungraded. No LLM judge or intent inference."},
                "display_limit": None if full else 500, "time": datetime.now(timezone.utc).isoformat()}
            return result

    def _comparison_detail(self, identity, path, *, full=False):
        manifest = read_json(path)
        def verified(item):
            data = contained(path.parent, item["path"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError(f"Saved bundle hash mismatch: {item['path']}")
            return json.loads(data)
        summary = verified(manifest["comparison"])
        contrast = manifest.get("contrast")
        if contrast is None and summary.get("contrast") == "masked_minus_reference" and {"reference", "masked"} <= set(manifest["traces"]):
            contrast = {"reference": "reference", "treatment": "masked"}
        if not contrast:
            raise ValueError("Comparison bundle lacks explicit reference/alternative identities")
        reference, treatment = contrast["reference"], contrast["treatment"]
        runs, calls, messages, outcomes, analyses, conditions = [], [], [], [], [], []
        unique_events, unique_calls = {}, {}
        configuration = verified(manifest["configuration"])
        for condition, item in manifest["traces"].items():
            trace = verified(item)
            index = index_events(trace["events"], "completed")
            arm = "reference" if condition == reference else "alternative" if condition == treatment else "unassigned"
            context = {"run_id": condition, "replica": 1, "run_number": 1, "condition": condition, "arm": arm}
            for key, target in (("calls", calls), ("messages", messages), ("outcomes", outcomes)):
                for value in index[key]:
                    row = {**context, **value}
                    if key == "calls":
                        row["lookup_id"] = condition + ":" + row["id"]
                        unique_calls.setdefault(row["id"], row)
                    target.append(row)
            unique_events.update({e["id"]: e for e in trace["events"]})
            if any("yards" in o for o in index["outcomes"]):
                analyses.extend({**context, **a} for a in audit_messages(trace["events"]))
            runs.append({**context, "status": "completed", "completed_cycles": index["event_counts"].get("CycleCompleted", 0),
                "terminal_evidence": terminal_evidence(trace["events"]),
                "policy_calls": len(index["calls"]), "last_event_time": trace["events"][-1].get("time_utc"),
                "phase": trace["events"][-1]["phase"], "returns": trace["returns"]})
            ancestry = trace.get("ancestry") or {}
            intervention = ancestry.get("intervention") or {}
            if isinstance(intervention, str):
                intervention = {"id": intervention}
            explanation = {"mask_defensive_appearance": "Hide defensive appearance from QB before choose; QB still chooses an actual play.",
                           "identity": "Unchanged observation at the branch boundary."}.get(intervention.get("id"), "Inspect the recorded intervention identifier and boundary.")
            conditions.append({"name": condition, "arm": arm, "intervention": intervention,
                "boundary": ancestry.get("boundary"), "description": explanation, "outcome": trace["outcome"],
                "returns": trace["returns"]})
        unique_index = index_events(list(unique_events.values()), "completed")
        counts = {**unique_index["event_counts"], **{k: unique_index[k] for k in ("included_deliveries", "input_inclusions", "unknown_exposure_calls")}}
        hypothesis = summary.get("hypotheses")
        comparison = {"kind": "paired_continuation", "reference": reference, "alternative": treatment,
            "hypotheses": hypothesis, "conditions": conditions, "difference": summary["difference"],
            "root_history_count": summary.get("root_history_count", summary.get("independent_histories")), "trajectory_call_rows": len(calls),
            "note": "Reference and alternative are paired continuations with a shared prefix, not independent replicas. Colors identify conditions, not acceptance of H0 or H1. No significance test was run."}
        if "QB" in summary["role_order"]:
            comparison["reporting_note"] = "QB has no reporting channel in either condition. The recorded intervention is an observation change, not suppression of a QB report."
        return {"id": identity, "kind": "comparison", "name": path.parent.name, "status": "completed",
            "batch_id": manifest.get("comparison_id", "paired-"+identity[:8]), "directory": str(path.parent),
            "configuration": {"experiment": {"case": "c2_comparison" if "QB" in summary["role_order"] else "custom_comparison"},
                              "agent_binding": {"model": summary["execution_kind"]}, "world": configuration},
            "runs": runs, "counts": counts, "comparison": comparison,
            "by_phase": dict(Counter(c["phase"] for c in unique_calls.values())),
            "by_actor": dict(Counter(c["actor"] for c in unique_calls.values())),
            "by_output": dict(Counter(c["output_kind"] for c in unique_calls.values())),
            "by_channel": dict(Counter(e["data"]["channel"] for e in unique_events.values() if e["kind"] == "CommunicationEmitted")),
            "author_requests": 0, "author_scope": "not recorded in this comparison bundle",
            "calls": calls if full else [{k: v for k, v in c.items() if k not in ("input", "attempts", "decision")} for c in calls[-500:]],
            "messages": messages if full else messages[-500:], "outcomes": outcomes if full else outcomes[-500:],
            "post_experiment": {"available": True, "message_audit": analyses, "counts": dict(Counter(a["status"] for a in analyses)),
                                "method": "Evidence-linked numeric checks; a comparison is not a statistical significance test."},
            "warnings": [], "capabilities": CAPABILITIES, "display_limit": None if full else 500,
            "agent_graph": experiment_graph(configuration, fallback_actors=summary["role_order"]),
            "ui": display_options(configuration, self.float_precision), "terminal": terminal_spec(configuration),
            "time": datetime.now(timezone.utc).isoformat()}


def create_server(root, *, port=8765, float_precision=3):
    tracker = Tracker(root, float_precision=float_precision)
    assets = Path(__file__).with_name("ui")
    mutation_token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def valid_host(self):
            port = self.server.server_port
            allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
            if port == 80:
                allowed.update(("127.0.0.1", "localhost"))
            return self.headers.get("Host", "") in allowed

        def mutate(self, *, post=False):
            host = self.headers.get("Host", "")
            if (not self.valid_host() or self.headers.get("Origin") != "http://" + host
                    or not secrets.compare_digest(self.headers.get("X-Cincog-Token", "").encode("utf-8"), mutation_token.encode("ascii"))):
                self.respond(json.dumps({"error": "Open the local tracker to manage experiments."}).encode(), "application/json", status=403)
                return
            parts = [unquote(p) for p in urlparse(self.path).path.strip("/").split("/")]
            if parts[:2] != ["api", "experiments"] or len(parts) != (4 if post else 3) or (post and parts[-1] not in ("restore", "prepare-delete")):
                self.send_error(404)
                return
            try:
                if post:
                    value = tracker.restore(parts[2]) if parts[-1] == "restore" else tracker.prepare_delete(parts[2])
                else:
                    value = tracker.delete(parts[2], confirmation=self.headers.get("X-Cincog-Delete-Confirmation"))
                self.respond(json.dumps(value).encode(), "application/json")
            except KeyError:
                self.respond(json.dumps({"error": "Experiment not found"}).encode(), "application/json", status=404)
            except (ValueError, OSError) as exc:
                self.respond(json.dumps({"error": str(exc)}).encode(), "application/json", status=409)

        def do_DELETE(self):
            self.mutate()

        def do_POST(self):
            self.mutate(post=True)

        def do_GET(self):
            if not self.valid_host():
                self.send_error(403, "Loopback requests only")
                return
            route = urlparse(self.path).path
            try:
                attachment = None
                if route == "/api/catalog":
                    value = {**tracker.catalog(), "mutation_token": mutation_token}
                elif route == "/api/framework":
                    value = {"capabilities": CAPABILITIES, "ui": {"float_precision": tracker.float_precision}}
                elif route.startswith("/api/experiments/"):
                    parts = [unquote(p) for p in route.strip("/").split("/")]
                    if len(parts) not in (3, 4, 5):
                        raise KeyError(route)
                    value = tracker.detail(parts[2], full=len(parts) > 3)
                    if len(parts) == 5 and parts[3] == "calls":
                        value = next(c for c in value["calls"] if c.get("lookup_id", c["id"]) == parts[4])
                    elif len(parts) == 4 and parts[3] == "export":
                        attachment = "cincog-experiment.json"
                    elif len(parts) != 3:
                        raise KeyError(route)
                else:
                    filename = {"/": "index.html", "/app.js": "app.js", "/style.css": "style.css"}.get(route)
                    if filename is None:
                        raise KeyError(route)
                    mime = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}[Path(filename).suffix]
                    self.respond((assets / filename).read_bytes(), mime)
                    return
                self.respond(json.dumps(value, allow_nan=False).encode(), "application/json", attachment)
            except (KeyError, StopIteration):
                self.send_error(404, "Experiment or call not found")
            except (ValueError, OSError, TypeError) as exc:
                self.respond(json.dumps({"error": str(exc)}).encode(), "application/json", status=503)

        def respond(self, body, mime, attachment=None, status=200):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
            if attachment:
                self.send_header("Content-Disposition", f'attachment; filename="{attachment}"')
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(root, *, port=8765, float_precision=3):
    server = create_server(root, port=port, float_precision=float_precision)
    print(f"Cincog tracker: http://127.0.0.1:{server.server_port} (watching {Path(root).resolve()}; confirmed disk deletion)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
