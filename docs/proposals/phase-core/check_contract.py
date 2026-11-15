"""Check the PROPOSED phase document, not a Cincog runtime or binding registry.

Run: python docs/proposals/phase-core/check_contract.py [study.json] [--self-check]
Requires jsonschema. No model calls, writes, runtime execution, or network lookup.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON property: {key}")
        result[key] = value
    return result


def read_json(path):
    def reject_constant(value):
        raise ValueError(f"Nonstandard JSON numeric constant: {value}")
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant)


def pointer(parts):
    return "/" + "/".join(str(p).replace("~", "~0").replace("/", "~1") for p in parts)


def check(document):
    schema = read_json(HERE / "study.schema.json")
    Draft202012Validator.check_schema(schema)
    issues = []

    def issue(code, path, message):
        issues.append({"code": code, "pointer": path, "severity": "error", "message": message,
                       "remediation": "Correct this field or supply the referenced definition."})

    def finite_values(value, path=()):
        if isinstance(value, float) and not math.isfinite(value):
            issue("NONFINITE_NUMBER", pointer(path), "All numeric values must be finite")
        elif isinstance(value, dict):
            for key, child in value.items():
                finite_values(child, (*path, key))
        elif isinstance(value, list):
            for index, child in enumerate(value):
                finite_values(child, (*path, index))

    finite_values(document)
    if issues:
        return issues

    for error in Draft202012Validator(schema).iter_errors(document):
        issue("SCHEMA", pointer(error.absolute_path), error.message)
    if issues:
        return issues

    exp = document["experiment"]
    phases = exp["cycle"]["phases"]
    actors = set(exp["actors"])

    def ids(items, path):
        seen = set()
        for index, item in enumerate(items):
            if item["id"] in seen:
                issue("DUPLICATE_ID", f"{path}/{index}/id", item["id"])
            seen.add(item["id"])
        return seen

    phase_ids = ids(phases, "/experiment/cycle/phases")
    action_ids = ids(exp["actions"], "/experiment/actions")
    comm_ids = ids(exp["communications"], "/experiment/communications")
    ids(exp["channels"], "/experiment/channels")
    reward_ids = ids(exp["rewards"], "/experiment/rewards")
    measurement_ids = ids(exp["measurements"], "/experiment/measurements")
    ids(exp["feedback"], "/experiment/feedback")
    ids(document["trials"]["conditions"], "/trials/conditions")
    if action_ids & comm_ids:
        issue("EVENT_KIND_COLLISION", "/experiment/communications", "Action and Communication IDs must be disjoint")

    def reference(value, allowed, path):
        if value not in allowed:
            issue("UNKNOWN_REFERENCE", path, value)

    def references(values, allowed, path):
        for index, value in enumerate(values):
            reference(value, allowed, f"{path}/{index}")

    def phase_reference(boundary, path):
        if "phase" in boundary and boundary["phase"] not in phase_ids:
            issue("UNKNOWN_PHASE", path + "/phase", boundary["phase"])

    for field in ("actions", "communications"):
        for index, event_type in enumerate(exp[field]):
            references(event_type["actors"], actors, f"/experiment/{field}/{index}/actors")

    for index, phase in enumerate(phases):
        path = f"/experiment/cycle/phases/{index}"
        references(phase["participants"], actors, path + "/participants")
        references(phase["actions"], action_ids, path + "/actions")
        references(phase["communications"], comm_ids, path + "/communications")
        for field in ("actions", "communications"):
            for kind in phase[field]:
                event_type = next((e for e in exp[field] if e["id"] == kind), None)
                if event_type and not set(event_type["actors"]) & set(phase["participants"]):
                    issue("UNREACHABLE_EVENT", path + "/" + field, "No participating actor can emit " + kind)
        limits = phase["limits"]
        if limits["min_ticks"] > limits["max_ticks"]:
            issue("INVALID_TICK_BOUNDS", path + "/limits", "min_ticks exceeds max_ticks")
        complete = phase["completion"]
        if complete["kind"] == "after_ticks" and not limits["min_ticks"] <= complete["ticks"] <= limits["max_ticks"]:
            issue("UNREACHABLE_COMPLETION", path + "/completion", "Fixed ticks must lie inside bounds")
        if not phase["participants"] and (phase["actions"] or phase["communications"]):
            issue("SYSTEM_PHASE_PARTICIPANT_EVENTS", path, "System-only phases cannot emit participant actions/communications")
        for kind in phase["communications"]:
            routes = [c for c in exp["channels"] if kind in c["communications"] and set(c["senders"]) & set(phase["participants"])]
            if not routes:
                issue("NO_COMMUNICATION_ROUTE", path + "/communications", kind)

    for index, channel in enumerate(exp["channels"]):
        path = f"/experiment/channels/{index}"
        references(channel["senders"], actors, path + "/senders")
        references(channel["recipients"], actors, path + "/recipients")
        references(channel["communications"], comm_ids, path + "/communications")
        for kind in channel["communications"]:
            event_type = next((e for e in exp["communications"] if e["id"] == kind), None)
            if event_type and not set(channel["senders"]) <= set(event_type["actors"]):
                issue("COMMUNICATION_AUTHORITY", path + "/senders", "Channel cannot grant authority absent from event type")
        phase_reference(channel["delivery"], path + "/delivery")
    for field in ("rewards", "measurements"):
        for index, rule in enumerate(exp[field]):
            path = f"/experiment/{field}/{index}"
            phase_reference(rule["trigger"], path + "/trigger")
            if field == "rewards":
                references(rule["recipients"], actors, path + "/recipients")
    for index, feedback in enumerate(exp["feedback"]):
        path = f"/experiment/feedback/{index}"
        allowed = reward_ids if feedback["source_kind"] == "reward" else measurement_ids
        if feedback["source"] not in allowed:
            issue("UNKNOWN_FEEDBACK_SOURCE", path + "/source", feedback["source"])
        references(feedback["recipients"], actors, path + "/recipients")
        phase_reference(feedback["delivery"], path + "/delivery")
        source = next((r for r in exp["rewards"] if r["id"] == feedback["source"]), None) if feedback["source_kind"] == "reward" else None
        if source and not set(feedback["recipients"]) <= set(source["recipients"]):
            issue("REWARD_FEEDBACK_SCOPE", path + "/recipients", "Cross-recipient reward publication requires an explicit measurement binding")

    trials = document["trials"]
    boundary = trials["boundary"]
    phase_reference(boundary, "/trials/boundary")
    if boundary["at"] == "before_phase" and boundary["cycle"] > exp["stop"]["max_cycles"]:
        issue("UNREACHABLE_BOUNDARY", "/trials/boundary/cycle", "Beyond cycle limit")
    if boundary["at"] == "before_delivery":
        reference(boundary["recipient"], actors, "/trials/boundary/recipient")
    if sum(c["kind"] == "identity" for c in trials["conditions"]) != 1:
        issue("CONTROL_REQUIRED", "/trials/conditions", "This draft contract requires one identity control")
    for index, condition in enumerate(trials["conditions"]):
        path = f"/trials/conditions/{index}"
        if condition["kind"] == "mask_exposure":
            reference(condition["actor"], actors, path + "/actor")
            if boundary["at"] != "before_phase":
                issue("INTERVENTION_BOUNDARY", path, "This draft supports exposure masking at before_phase only")
            else:
                phase = next((p for p in phases if p["id"] == boundary["phase"]), None)
                if phase and condition["actor"] not in phase["participants"]:
                    issue("INTERVENTION_PARTICIPANT", path + "/actor", "Actor has no input at selected phase")
        if condition["kind"] == "withhold_delivery":
            reference(condition["recipient"], actors, path + "/recipient")
            if boundary["at"] != "before_delivery" or any(condition[k] != boundary.get(k) for k in ("recipient", "selector")):
                issue("INTERVENTION_BOUNDARY", path, "Withholding must target the selected pre-delivery recipient/selector")
    return issues


def self_check(base):
    cases = []

    def reject(name, mutation):
        candidate = copy.deepcopy(base)
        mutation(candidate)
        errors = check(candidate)
        if not errors:
            raise AssertionError(f"Accepted invalid document: {name}")
        cases.append({"case": name, "result": "rejected", "codes": sorted({e["code"] for e in errors})})

    reject("branching phase edge", lambda d: d["experiment"]["cycle"]["phases"][0].update(next=["commit", "report"]))
    reject("duplicate phase", lambda d: d["experiment"]["cycle"]["phases"][1].update(id="advise"))
    reject("inverted tick bounds", lambda d: d["experiment"]["cycle"]["phases"][0]["limits"].update(min_ticks=2))
    reject("missing operation timeout", lambda d: d["experiment"]["cycle"]["phases"][0]["limits"].pop("operation_timeout_s"))
    reject("infinite operation timeout", lambda d: d["experiment"]["cycle"]["phases"][0]["limits"].update(operation_timeout_s=float("inf")))
    reject("numeric overflow timeout", lambda d: d["experiment"]["cycle"]["phases"][0]["limits"].update(operation_timeout_s=json.loads("1e999")))
    reject("unreachable fixed completion", lambda d: d["experiment"]["cycle"]["phases"][0]["completion"].update(ticks=2))
    reject("unknown participant", lambda d: d["experiment"]["cycle"]["phases"][0]["participants"].append("outsider"))
    reject("action communication collision", lambda d: d["experiment"]["communications"][0].update(id="choose_variant"))
    reject("unknown delivery phase", lambda d: d["experiment"]["channels"][2]["delivery"].update(phase="missing"))
    reject("unknown reward recipient", lambda d: d["experiment"]["rewards"][0]["recipients"].append("outsider"))
    reject("unknown feedback source", lambda d: d["experiment"]["feedback"][0].update(source="missing"))
    reject("missing control", lambda d: d["trials"]["conditions"].pop(0))
    reject("boundary past stop", lambda d: d["trials"]["boundary"].update(cycle=2))
    reject("wrong exposure actor", lambda d: d["trials"]["conditions"][1].update(actor="OC"))
    reject("no permitted phase emitter", lambda d: d["experiment"]["actions"][0].update(actors=["QB"]))
    reject("delivery intervention at phase boundary", lambda d: d["trials"]["conditions"].__setitem__(1, {"id": "withheld", "kind": "withhold_delivery", "recipient": "QB", "selector": "c2.instruction@1"}))
    terminal = copy.deepcopy(base)
    terminal["experiment"]["rewards"][0]["trigger"] = {"at": "cycle_end"}
    if check(terminal):
        raise AssertionError("Structurally valid alternative terminal-reward configuration rejected")
    cases.append({"case": "separate terminal-reward variant", "result": "valid document; not C2 reference semantics"})
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", nargs="?", type=Path, default=HERE / "c2-study.json")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args()
    doc = read_json(args.document)
    errors = check(doc)
    result = {"scope": "document structure and selected semantics only; bindings/runtime NOT validated", "valid_document": not errors, "issues": errors}
    if not errors:
        phases = doc["experiment"]["cycle"]["phases"]
        result["derived_cycle"] = [{"phase": p["id"], "previous": phases[(i-1) % len(phases)]["id"], "next": phases[(i+1) % len(phases)]["id"]} for i, p in enumerate(phases)]
        result["actor_decisions_per_cycle_bounds"] = {"min": sum(len(p["participants"]) * p["limits"]["min_ticks"] for p in phases), "max": sum(len(p["participants"]) * p["limits"]["max_ticks"] for p in phases)}
        if args.self_check:
            result["self_checks"] = self_check(read_json(HERE / "c2-study.json"))
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
