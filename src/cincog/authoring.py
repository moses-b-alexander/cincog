"""Plaintext -> reviewed data contract -> registered experiment bindings."""
from __future__ import annotations

import copy
from dataclasses import asdict

from jsonschema import Draft202012Validator

from .batch import BatchExperiment, run_batch
from .c2 import StochasticC2World
from .core import digest
from .ollama import OllamaClient, OllamaConfig, OllamaPolicy
from .termination import TerminalCondition, UIOptions


def _object(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


PLAN_SCHEMA = _object({
    "schema_version": {"const": "cincog.plan.v1", "type": "string"},
    "experiments": {"type": "array", "minItems": 1, "maxItems": 16, "items": _object({
        "id": {"type": "string", "pattern": "^[A-Za-z0-9_][A-Za-z0-9_-]*$"},
        "case": {"const": "c2_count_gap_normal", "type": "string"},
        "cycles": {"type": "integer", "minimum": 1, "maximum": 1000},
        "sd": {"type": "number", "minimum": 0, "maximum": 100},
        "lower": {"type": "number"}, "upper": {"type": "number"},
        "mean_rule": {"const": "count_gap_adjusted_v1", "type": "string"}})},
    "replicas": {"type": "integer", "minimum": 1, "maximum": 1000},
    "seed": {"type": "integer", "minimum": 0, "maximum": 2**53-1},
    "max_workers": {"type": "integer", "minimum": 1, "maximum": 8},
    "observation_window": {"type": "integer", "minimum": 1, "maximum": 32},
    "agents": _object({"provider": {"const": "ollama", "type": "string"},
        "model": {"type": "string", "minLength": 1},
        "num_ctx": {"type": "integer", "minimum": 1024, "maximum": 32768},
        "num_predict": {"type": "integer", "minimum": 32, "maximum": 4096},
        "temperature": {"type": "number", "minimum": 0, "maximum": 2},
        "history_turns": {"type": "integer", "minimum": 0, "maximum": 8},
        "max_concurrent_requests": {"type": "integer", "minimum": 1, "maximum": 4}})
})

# Optional research statements are metadata, not executable interventions or tests.
PLAN_SCHEMA["properties"]["experiments"]["items"]["properties"]["hypotheses"] = _object({
    "null": {"type": "string", "minLength": 1},
    "alternative": {"type": "string", "minLength": 1}})

LEGACY_PLAN_SCHEMA = copy.deepcopy(PLAN_SCHEMA)
PLAN_SCHEMA["properties"]["schema_version"]["const"] = "cincog.plan.v2"
experiment_schema = PLAN_SCHEMA["properties"]["experiments"]["items"]
experiment_schema["required"].remove("cycles")
del experiment_schema["properties"]["cycles"]
experiment_schema["properties"]["terminal"] = {"oneOf": [
    _object({"kind": {"const": "cycle_count"}, "count": {"type": "integer", "minimum": 1}}),
    _object({"kind": {"const": "rolling_sum_below"}, "metric": {"const": "yards"},
             "window": {"type": "integer", "minimum": 1}, "threshold": {"type": "number"}}),
    _object({"kind": {"const": "never"}})]}
experiment_schema["required"].append("terminal")
experiment_schema["properties"]["ui"] = _object({"float_precision": {"type": "integer", "minimum": 0, "maximum": 12}})


def terminal_for(definition):
    """Legacy finite plans retain their exact horizon; new plans require terminal."""
    return (TerminalCondition(**definition["terminal"]) if "terminal" in definition
            else TerminalCondition.after_cycles(definition["cycles"]))


def default_plan():
    return {"schema_version": "cincog.plan.v2", "experiments": [{"id": "count_normal", "case": "c2_count_gap_normal",
        "terminal": {"kind": "rolling_sum_below", "metric": "yards", "window": 4, "threshold": 10},
        "ui": {"float_precision": 3}, "sd": 2.0, "lower": 0.0, "upper": 10.0, "mean_rule": "count_gap_adjusted_v1"}],
        "replicas": 2, "seed": 20261112, "max_workers": 2, "observation_window": 4,
        "agents": {"provider": "ollama", "model": "qwen3:8b-8k", "num_ctx": 4096, "num_predict": 192,
                   "temperature": 0.3, "history_turns": 1, "max_concurrent_requests": 1}}


def validate_plan(document):
    if "plan" in document:
        if document.get("unresolved"):
            raise ValueError("Resolve these authoring requests first: " + "; ".join(document["unresolved"]))
        plan = copy.deepcopy(document["plan"])
        if document.get("plan_sha256") != digest(plan):
            raise ValueError("Plan hash mismatch; validate/freeze edited configuration again")
    else:
        plan = copy.deepcopy(document)
    schema = LEGACY_PLAN_SCHEMA if plan.get("schema_version") == "cincog.plan.v1" else PLAN_SCHEMA
    errors = sorted(Draft202012Validator(schema).iter_errors(plan), key=lambda e: str(list(e.path)))
    if errors:
        raise ValueError("; ".join(f"{list(e.path)}: {e.message}" for e in errors[:5]))
    integer_values = [plan[k] for k in ("replicas", "seed", "max_workers", "observation_window")]
    for definition in plan["experiments"]:
        terminal_for(definition)
        UIOptions(**definition.get("ui", {}))
    integer_values += [plan["agents"][k] for k in ("num_ctx", "num_predict", "history_turns", "max_concurrent_requests")]
    if any(type(value) is not int for value in integer_values):
        raise ValueError("Counts, seed and context budgets must use integer JSON values, not decimals")
    # Canonical hashing also rejects JSON NaN/Infinity, not just schema types.
    digest(plan)
    experiments = plan["experiments"]
    if len({e["id"] for e in experiments}) != len(experiments):
        raise ValueError("Experiment identifiers must be unique")
    if plan["replicas"] * len(experiments) > 1000:
        raise ValueError("At most 1000 independent runs per batch")
    for experiment in experiments:
        if experiment["lower"] >= experiment["upper"]:
            raise ValueError("lower must be less than upper")
    return plan


def freeze_plan(document):
    """Explicitly accept a hand-edited configuration and calculate a new identity."""
    if document.get("unresolved"):
        raise ValueError("Resolve the unresolved authoring requests before freezing")
    plan = validate_plan(document.get("plan", document))
    return {"document_type": "cincog.authored_plan.v1", "plan": plan, "plan_sha256": digest(plan),
            "unresolved": [], "revision_of": digest(document), "source_document": copy.deepcopy(document),
            "revision_kind": "explicit_data_edit"}


def plan_preview(document):
    plan = validate_plan(document)
    terminals = [terminal_for(e) for e in plan["experiments"]]
    plays = sum(t.count for t in terminals) * plan["replicas"] if all(t.kind == "cycle_count" for t in terminals) else None
    warnings = []
    if any(t.kind == "never" for t in terminals):
        warnings.append("UNBOUNDED RUN: terminal=never cannot finish automatically. Manual cancellation is required; model usage and stored evidence keep growing.")
    if plays is None:
        warnings.append("No cycle cap. Total model calls, duration and storage are unknown. Runs stop only on their condition or manual cancellation.")
    return {"plan_sha256": digest(plan), "independent_runs": len(plan["experiments"]) * plan["replicas"],
            "planned_plays": plays, "actor_decisions": 7*plays if plays is not None else None,
            "max_model_requests_including_repairs": 14*plays if plays is not None else None,
            "decisions_per_cycle": 7, "max_model_requests_per_cycle": 14, "warnings": warnings,
            "model": plan["agents"]["model"], "max_concurrent_runs": plan["max_workers"],
            "max_concurrent_model_requests": plan["agents"]["max_concurrent_requests"],
            "resolved_plan": plan, "authoring_requests": "Separate from actor decisions; up to 2 calls per proposal",
            "sampling": "mu=10*(L1-abs(total_o-total_d))/(2*min(total_o,total_d)); normal draw then clip",
            "note": "Mean parameter is before clipping. Cycles share agent memory; only runs are replication units."}


def propose_plan(prompt, *, client=None, base=None, recorder=None):
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 20000:
        raise ValueError("Supply 1..20000 characters of plaintext")
    base = validate_plan(base or default_plan())
    client = client or OllamaClient(OllamaConfig(model=base["agents"]["model"], num_ctx=8192, num_predict=1536, temperature=0))
    client.preflight()
    schema = _object({"plan": PLAN_SCHEMA, "assumptions": {"type": "array", "items": {"type": "string"}},
                      "unresolved": {"type": "array", "items": {"type": "string"}}})
    messages = [{"role": "system", "content":
        "Translate the user's experiment modification into ONLY the supplied JSON schema. Do not execute anything. "
        "The only registered case is repeated C2 plays with fixed original cards, ALL actor decisions by local Ollama, "
        "and count-gap-adjusted normal physical yardage followed by offensive+y/defensive-y scoring. "
        "Mean=10*(sum(abs(offense_i-defense_i))-abs(sum(offense)-sum(defense)))/(2*min(sum(offense),sum(defense))). "
        "SD is in yards; lower/upper clip the draw, not its mean. Preserve base values unless requested. "
        "List unsupported mechanisms, ambiguity or missing binding in unresolved. Never emit executable code or claim a run happened. "
        "If requested, record null/alternative hypotheses as statements; they do not create treatment arms or run statistical tests. "
        "Every experiment needs terminal: cycle_count with count; rolling_sum_below with metric yards, window and threshold; or never. "
        "Translate a legacy v1 base's cycles exactly to cycle_count unless the user requests a different stopping rule. "
        "Rolling conditions have no cap, check after complete cycles, and compare strictly below at full precision. Never requires manual cancellation. "
        "ui.float_precision specifies decimal places for display only, default 3. "
        "Base configuration: " + __import__("json").dumps(base)}, {"role": "user", "content": prompt}]
    events = []
    def record(kind, **data):
        event = {"kind": kind, **data}
        events.append(event)
        if recorder:
            recorder(event)
    value = client.json(messages, schema, seed=base["seed"], recorder=record)
    plan = validate_plan(value["plan"])
    return {"document_type": "cincog.authored_plan.v1", "prompt": prompt, "plan": plan,
            "plan_sha256": digest(plan), "assumptions": value["assumptions"], "unresolved": value["unresolved"],
            "author": {"provider": "ollama", "config": asdict(client.config), "digest": client.model_digest},
            "author_events": events}


def execute_plan(document, *, output, progress=None, cancel=None, client=None):
    plan = validate_plan(document)
    actors = plan["agents"]
    client = client or OllamaClient(OllamaConfig(model=actors["model"], num_ctx=actors["num_ctx"],
        num_predict=actors["num_predict"], temperature=actors["temperature"]),
        max_concurrent_requests=actors["max_concurrent_requests"])
    if any(getattr(client.config, key) != actors[key] for key in ("model", "num_ctx", "num_predict", "temperature")) or client.config.attempts != 2:
        raise ValueError("Injected model client does not match the resolved plan binding")
    if client.max_concurrent_requests != actors["max_concurrent_requests"]:
        raise ValueError("Injected model client concurrency does not match the resolved plan binding")
    binding = client.preflight()
    experiments = []
    for definition in plan["experiments"]:
        def world_factory(seed, settings=copy.deepcopy(definition)):
            return StochasticC2World(seed=seed, terminal=terminal_for(settings), ui=UIOptions(**settings.get("ui", {})), sd=settings["sd"],
                lower=settings["lower"], upper=settings["upper"], observation_window=plan["observation_window"])
        def policy_factory(seed, actor, initial):
            return OllamaPolicy(actor, initial, client=client, seed=seed, history_turns=actors["history_turns"])
        experiments.append(BatchExperiment(definition["id"], world_factory, policy_factory,
            {"experiment": definition, "agent_binding": binding, "agents": actors, "plan_sha256": digest(plan)}))
    result = run_batch(experiments, replicas=plan["replicas"], seed=plan["seed"], max_workers=plan["max_workers"],
                       output=output, cancel=cancel, progress=progress)
    from .batch import write_json
    write_json(result.directory / "plan.json", document)
    return result
