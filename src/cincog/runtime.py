"""Policy-driven runs and detached continuations over a PhaseWorld."""
from __future__ import annotations

import copy
from dataclasses import dataclass
import hashlib
import json
from typing import Callable, Protocol
from uuid import uuid4

from .core import Decision, canonical, digest
from .tracking import code_identity, source_identity
from .world import PhaseWorld


class Policy(Protocol):
    def decide(self, observation: dict) -> Decision: ...
    def capture(self) -> dict: ...


def _type_id(value):
    return f"{type(value).__module__}.{type(value).__qualname__}"


@dataclass(frozen=True)
class ObservationIntervention:
    id: str
    version: str
    transform: Callable[[str, dict], dict]

    def __post_init__(self):
        if not self.id or not self.version or not callable(self.transform):
            raise ValueError("Intervention requires id, version and a callable transform(actor, observation)")

    def identity(self):
        return {"id": self.id, "version": self.version}


@dataclass(frozen=True)
class Checkpoint:
    payload: str
    sha256: str

    def inspect(self):
        if hashlib.sha256(self.payload.encode("ascii")).hexdigest() != self.sha256:
            raise ValueError("Checkpoint hash mismatch")
        return json.loads(self.payload)


class Run:
    """One policy decision per participant per phase visit.

    Policies may be scripted or model-backed. capture/restore describe explicit
    serializable policy memory, not provider-side neural state or external effects.
    """
    execution_kind = "python_policies"

    def __init__(self, world: PhaseWorld, *, policy_factory, orders=None, event_sink=None):
        if world.events or world.entered or world.complete:
            raise ValueError("Run requires a fresh world")
        if world.spec.terminal.kind == "never":
            import warnings
            warnings.warn("UNBOUNDED RUN: terminal=never requires manual cancellation; model usage and evidence grow without a limit.", RuntimeWarning, stacklevel=2)
        self.world = world
        self._event_sink = event_sink
        self._flushed_events = 0
        self.orders = {p: list(actors) for p, actors in world.spec.participants.items()}
        for phase, order in (orders or {}).items():
            order = tuple(order)
            expected = world.spec.participants.get(phase)
            if expected is None or len(order) != len(expected) or set(order) != set(expected):
                raise ValueError(f"Invalid participant order for phase {phase!r}")
            self.orders[phase] = list(order)
        self.source = source_identity()
        self.lineage_root_id = uuid4().hex
        self.condition = "prefix"
        self.intervention = None
        self.ancestry = None
        self.prefix_returns = dict.fromkeys(world.spec.actors, 0)
        self.status = "ready"
        self.policies = {}
        for actor in world.spec.actors:
            initial = copy.deepcopy(world.initial_input(actor))
            policy = policy_factory(actor, copy.deepcopy(initial))
            if not callable(getattr(policy, "decide", None)) or not callable(getattr(policy, "capture", None)):
                raise TypeError("Policies require decide(observation) and capture()")
            self.policies[actor] = policy
            world.emit("PolicyInitialized", actor=actor, policy=_type_id(policy), input=initial,
                       policy_configuration=policy.identity() if callable(getattr(policy, "identity", None)) else None)
        self.bindings = self._binding_identity()
        self._flush_events()

    def _flush_events(self):
        if self._event_sink is not None:
            while self._flushed_events < len(self.world.events):
                self._event_sink(copy.deepcopy(self.world.events[self._flushed_events]))
                self._flushed_events += 1

    def _binding_identity(self):
        return {"world": code_identity(type(self.world)),
                "policies": {a: code_identity(type(p)) for a, p in self.policies.items()},
                "intervention": None if self.intervention is None else code_identity(self.intervention.transform)}

    def _run_phase(self):
        if self.status == "failed":
            raise RuntimeError("Failed runs cannot advance; restore a prior checkpoint")
        try:
            self.world.prepare_phase()
            if not self.world.spec.participants[self.world.phase]:
                self.world.resolve()
                self._flush_events()
                return
            decisions, ids = {}, {}
            for actor in self.orders[self.world.phase]:
                observation = copy.deepcopy(self.world.observe(actor))
                if self.intervention is not None:
                    observation = self.intervention.transform(actor, observation)
                if not isinstance(observation, dict):
                    raise TypeError("Actor observations must be JSON-compatible mappings")
                ids[actor] = self.world.emit("PolicyInvoked", actor=actor, input=observation,
                    available_delivery_ids=[m["delivery_id"] for m in self.world.inboxes[actor]],
                    available_feedback_ids=[e["id"] for e in self.world.events.of_kind("FeedbackDelivered")
                                  if e["data"]["recipient"] == actor],
                    **self.world.input_provenance(actor, copy.deepcopy(observation)))
                self._flush_events()  # durable invocation before any external call
                policy = self.policies[actor]
                if callable(getattr(policy, "set_event_recorder", None)):
                    def record(kind, _actor=actor, _parent=ids[actor], **data):
                        self.world.emit(kind, actor=_actor, decision_id=_parent, **data)
                        self._flush_events()
                    policy.set_event_recorder(record)
                try:
                    decisions[actor] = policy.decide(copy.deepcopy(observation))
                finally:
                    if callable(getattr(policy, "set_event_recorder", None)):
                        policy.set_event_recorder(None)
                if not isinstance(decisions[actor], Decision):
                    raise TypeError("Policies must return Decision")
                self.world.emit("PolicyReturned", actor=actor, decision_id=ids[actor], decision=decisions[actor].to_dict())
            self.world.apply_batch(decisions, ids)
            self._flush_events()
        except Exception as exc:
            self.status = "failed"
            self.world.emit("ExecutionFailed", error_type=type(exc).__name__, message=str(exc))
            self._flush_events()
            raise

    def advance(self, *, until, cycle=None):
        """Stop before the named phase's entry delivery, in the specified cycle."""
        if self.status == "failed":
            raise RuntimeError("Failed runs cannot advance; restore a prior checkpoint")
        spec = self.world.spec
        if until not in spec.phase_names:
            raise ValueError(f"Unknown phase {until!r}; available: {spec.phase_names}")
        cycle = self.world.cycle if cycle is None else cycle
        if type(cycle) is not int or cycle < 1 or (spec.cycles is not None and cycle > spec.cycles):
            raise ValueError("Target cycle is outside the experiment")
        target = (cycle, spec.phase_names.index(until))
        current = (self.world.cycle, spec.phase_names.index(self.world.phase))
        if self.world.complete or target < current or (target == current and self.world.entered):
            raise RuntimeError("Target phase has already passed; use a detached continuation")
        while (self.world.cycle, self.world.phase) != (cycle, until):
            self._run_phase()
            if self.world.complete:
                self.status = "completed"
                raise RuntimeError("Terminal condition reached before requested breakpoint")
        self.status = "paused"
        return self.checkpoint()

    def checkpoint(self):
        if self.status == "failed" or self.world.entered or self.world.complete:
            raise RuntimeError("Checkpoint requires a pending phase before entry processing")
        data = {"schema_version": "cincog.checkpoint.v2", "world": self.world.snapshot(),
                "configuration": self.world.configuration(), "world_type": _type_id(self.world),
                "policies": {a: p.capture() for a, p in self.policies.items()},
                "policy_types": {a: _type_id(p) for a, p in self.policies.items()}, "orders": self.orders,
                "source": self.source, "bindings": self.bindings, "lineage_root_id": self.lineage_root_id,
                "condition": self.condition, "ancestry": self.ancestry,
                "intervention": None if self.intervention is None else self.intervention.identity()}
        payload = canonical(data)
        return Checkpoint(payload, hashlib.sha256(payload.encode("ascii")).hexdigest())

    @classmethod
    def restore(cls, checkpoint, *, world_factory, policy_restore, condition="reference", intervention=None, event_sink=None):
        """Trusted caller supplies code bindings; the checkpoint supplies data only.

        intervention specifies this continuation's transform (None means identity),
        including when branching again from an already intervened trajectory.
        """
        data = checkpoint.inspect()
        if data.get("schema_version") != "cincog.checkpoint.v2":
            raise ValueError("Unsupported checkpoint schema; regenerate older fixture checkpoints")
        if not isinstance(condition, str) or not condition:
            raise ValueError("Continuation condition must be a nonempty string")
        if intervention is not None and not isinstance(intervention, ObservationIntervention):
            raise TypeError("Use ObservationIntervention for an explicit, versioned transform")
        world = world_factory()
        if _type_id(world) != data["world_type"] or digest(world.configuration()) != digest(data["configuration"]):
            raise ValueError("Checkpoint case/configuration does not match supplied world factory")
        world.load_snapshot(data["world"])
        if world.entered or world.complete:
            raise ValueError("Checkpoint is not at a pending phase boundary")
        policies = {a: policy_restore(copy.deepcopy(state)) for a, state in data["policies"].items()}
        if set(policies) != set(world.spec.actors) or {a: _type_id(p) for a, p in policies.items()} != data["policy_types"]:
            raise ValueError("Checkpoint policy binding does not match supplied restorer")
        run = cls.__new__(cls)
        run.world, run.policies = world, policies
        run._event_sink, run._flushed_events = event_sink, 0
        run.orders = copy.deepcopy(data["orders"])
        run.source = source_identity()
        run.lineage_root_id = data["lineage_root_id"]
        run.condition, run.intervention = condition, intervention
        run.ancestry = {"checkpoint_sha256": checkpoint.sha256, "prefix_event_count": len(world.events),
                        "boundary": f"before_phase:{world.phase}", "cycle": world.cycle,
                        "intervention": "identity" if intervention is None else intervention.identity(),
                        "prefix_source": data["source"], "prefix_bindings": data["bindings"],
                        "parent_ancestry": data["ancestry"]}
        run.prefix_returns = copy.deepcopy(world.returns)
        run.status = "paused"
        run.bindings = run._binding_identity()
        world.emit("ContinuationStarted", condition=condition, ancestry=run.ancestry)
        run._flush_events()
        return run

    def finish(self):
        if self.status == "failed":
            raise RuntimeError("Failed runs cannot advance; restore a prior checkpoint")
        if self.world.complete:
            raise RuntimeError("Run already completed; inspect trace() instead")
        self.status = "running"
        while not self.world.complete:
            self._run_phase()
        self.status = "completed"
        return self.trace()

    def trace(self):
        return copy.deepcopy({"schema_version": "cincog.trace.v1", "execution_kind": self.execution_kind,
            "status": self.status, "condition": self.condition, "lineage_root_id": self.lineage_root_id,
            "ancestry": self.ancestry, "source": self.source, "bindings": self.bindings,
            "configuration": {**self.world.configuration(), "orders": self.orders},
            "role_order": list(self.world.spec.actors), "events": list(self.world.events), "outcome": self.world.outcome(),
            "returns": {"prefix": self.prefix_returns,
                        "continuation": {a: self.world.returns[a]-self.prefix_returns[a] for a in self.world.spec.actors},
                        "full": self.world.returns}})
