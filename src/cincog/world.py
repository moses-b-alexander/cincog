"""Reusable phase clock, atomic barriers, communication delivery and event ledger."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
from uuid import uuid4

from .core import AfterPhase, BeforePhase, Decision, ExperimentSpec, canonical
from .evaluation import validate_scores
from .events import EventLog
from .actions import check_json, validate_actions


class PhaseWorld:
    """Subclass domain hooks; keep checkpoint state JSON-compatible.

    Reducers/hooks must be local: atomicity covers in-memory state, not external
    tool calls. The actor interface is where external computations can be invoked.
    """
    def __init__(self, spec: ExperimentSpec):
        self.spec = spec
        self.rules = spec.communication_rules
        self.namespace = uuid4().hex
        self.phase = spec.phase_names[0]
        self.cycle = 1
        self.entered = False
        self.complete = False
        self.terminal_history = []
        self.terminal_result = None
        self.events = EventLog()
        self.messages = []
        self.inboxes = {a: [] for a in spec.actors}
        self.history = {a: [] for a in spec.actors}
        self.returns = dict.fromkeys(spec.actors, 0)

    def initial_input(self, actor):
        self._check_actor(actor)
        return {"role": actor, "allowed_phases": [p.name for p in self.spec.phases if actor in p.participants],
                **({"action_contracts": [s.to_dict() for s in self.spec.action_specs if actor in s.actors],
                    "action_generation": {s.kind: s.generation_guarantees() for s in self.spec.action_specs if actor in s.actors}}
                   if self.spec.action_specs is not None else {})}

    def observe(self, actor):
        self._check_actor(actor)
        return copy.deepcopy({"role": actor, "phase": self.phase, "cycle": self.cycle, "tick": 1,
            "complete": self.complete, "own_history": self.history[actor],
            "inbox": [{"sender": m["sender"], "kind": m["kind"], "content": m["content"]}
                      for m in self.inboxes[actor]]})

    def _check_actor(self, actor):
        if actor not in self.spec.actors:
            raise ValueError(f"Unknown actor {actor!r}")

    def input_provenance(self, actor, observation):
        """References for the final input, separate from inbox availability.

        The default inbox is correlated only when exactly preserved or empty.
        Custom projections/partial transforms should override this hook; None
        means unresolved, never a claim that all available messages were exposed.
        """
        expected = [{"sender": m["sender"], "kind": m["kind"], "content": m["content"]}
                    for m in self.inboxes[actor]]
        inbox = observation.get("inbox")
        delivery_ids = None
        if inbox == expected:
            delivery_ids = [m["delivery_id"] for m in self.inboxes[actor]]
        elif inbox == []:
            delivery_ids = []
        feedback = [e for e in self.events.of_kind("FeedbackDelivered") if e["data"]["recipient"] == actor]
        return {"delivery_ids": delivery_ids, "feedback_ids": None if feedback else []}

    def validate_decision(self, actor, decision):
        """Case hook: validate actions and phase-specific message counts."""
        if decision.actions:
            raise NotImplementedError("Case must validate its actions")

    def apply_action(self, actor, action):
        """Case hook: apply a validated action without advancing the clock."""
        raise NotImplementedError("Case must implement action effects")

    def validate_action_rule(self, rule, actor, action):
        """Case-owned rules: return None on success, raise on rejection."""
        raise ValueError(f"Case does not implement action legality rule {rule.id!r} version {rule.version!r}")

    def resolve_phase(self):
        """Case hook for a phase with no policy participants."""
        raise NotImplementedError("Case must implement its system phases")

    def on_cycle_end(self):
        """Optional hook for a sparse end-of-cycle reward or measurement."""

    def on_cycle_start(self):
        """Reset case state only when another cycle will actually begin."""

    def outcome(self):
        return {}

    def configuration(self):
        """Override to add immutable parameters required to reconstruct the case."""
        return {"experiment": self.spec.to_dict(), "communication_rules": [r.to_dict() for r in self.rules]}

    def emit(self, kind, **data):
        canonical(data)
        event = {"id": f"{self.namespace}:e{len(self.events)+1}", "sequence": len(self.events)+1,
                 "kind": kind, "cycle": self.cycle, "phase": self.phase, "tick": 1,
                 "time_utc": datetime.now(timezone.utc).isoformat(), "data": copy.deepcopy(data)}
        self.events.append(event)
        return event["id"]

    def issue_reward(self, values, *, evaluator, measurement_id=None):
        """Only explicit rewards emit events; a subset of actors is allowed."""
        values = validate_scores(values, self.spec.actors, partial=True)
        event = self.emit("RewardIssued", evaluator=evaluator, measurement_id=measurement_id, values=values)
        for actor, value in values.items():
            self.returns[actor] += value
        return event

    def _deliver(self, boundary):
        for rule in self.rules:
            if type(rule.at) is not type(boundary) or rule.at.phase != boundary.phase:
                continue
            for message in self.messages:
                if message["channel"] in rule.channels and message["delivery_id"] is None:
                    delivery = self.emit("CommunicationDelivered", source_id=message["source_id"],
                        sender=message["sender"], recipient=message["recipient"],
                        channel=message["channel"], boundary=rule.to_dict())
                    message["delivery_id"] = delivery
                    self.inboxes[message["recipient"]].append(copy.deepcopy(message))

    def prepare_phase(self):
        if self.complete:
            raise RuntimeError("All configured cycles are complete")
        if not self.entered:
            self._deliver(BeforePhase(self.phase))
            self.emit("PhaseEntered")
            self.entered = True

    def validate(self, actor, decision):
        if self.complete or actor not in self.spec.participants[self.phase]:
            raise ValueError(f"{actor} cannot decide during phase {self.phase}")
        if not isinstance(decision, Decision):
            raise TypeError("Policies must return Decision with separate actions and communications")
        # Each hook sees its own copy of the original submitted values.
        decision = copy.deepcopy(decision)
        check_json(decision.to_dict(), "decision")
        validate_actions(decision.actions, self.spec.action_specs, actor=actor, phase=self.phase)
        if self.spec.action_specs is not None:
            registry = {s.kind: s for s in self.spec.action_specs}
            for action in decision.actions:
                for rule in registry[action.kind].legality_rules:
                    if self.validate_action_rule(rule, actor, copy.deepcopy(action)) is not None:
                        raise ValueError("Legality validators must return None on success or raise on rejection")
        canonical(decision.to_dict())
        channels = {c.name: c for c in self.spec.channels}
        for message in decision.communications:
            channel = channels.get(message.channel)
            if channel is None or channel.sender != actor:
                raise ValueError(f"Actor {actor!r} cannot send on channel {message.channel!r}")
            if not isinstance(message.content, str) or len(message.content) > channel.max_length:
                raise ValueError(f"Channel {channel.name!r} requires text of at most {channel.max_length} Unicode codepoints")
        if self.validate_decision(actor, copy.deepcopy(decision)) is not None:
            raise ValueError("Decision validators must return None on success or raise on rejection")

    def apply_batch(self, decisions, decision_ids=None):
        expected = self.spec.participants[self.phase]
        if self.complete or set(decisions) != set(expected) or not expected:
            raise ValueError(f"Phase {self.phase} requires exactly {expected}")
        # Snapshot all submitted values before any validator or reducer runs.
        decisions = copy.deepcopy(decisions)
        candidate = copy.deepcopy(self)
        candidate.prepare_phase()
        for actor, decision in decisions.items():
            candidate.validate(actor, decision)
        channels = {c.name: c for c in self.spec.channels}
        for actor in expected:
            decision = copy.deepcopy(decisions[actor])
            parent = (decision_ids or {}).get(actor)
            candidate.history[actor].append(decision.to_dict())
            for action in decision.actions:
                candidate.apply_action(actor, action)
                contract = next((s for s in candidate.spec.action_specs or () if s.kind == action.kind), None)
                candidate.emit("ActionApplied", actor=actor, decision_id=parent, action=action.kind, payload=action.payload,
                               **({"contract": {"kind": contract.kind, "version": contract.version}} if contract else {}))
            for message in decision.communications:
                channel = channels[message.channel]
                source = candidate.emit("CommunicationEmitted", actor=actor, decision_id=parent,
                    recipient=channel.recipient, channel=channel.name, communication=channel.kind, content=message.content)
                candidate.messages.append({"source_id": source, "sender": actor, "recipient": channel.recipient,
                    "kind": channel.kind, "channel": channel.name, "content": message.content, "delivery_id": None})
        candidate._finish_phase()
        self.__dict__.update(candidate.__dict__)

    def resolve(self):
        if self.complete or self.spec.participants[self.phase]:
            raise RuntimeError("Only a pending system phase can resolve")
        candidate = copy.deepcopy(self)
        candidate.prepare_phase()
        candidate.resolve_phase()
        candidate._finish_phase()
        self.__dict__.update(candidate.__dict__)

    def _finish_phase(self):
        self._deliver(AfterPhase(self.phase))
        self.emit("PhaseExited")
        if self.phase == self.spec.phase_names[-1]:
            start = len(self.events)
            self.on_cycle_end()
            self.emit("CycleCompleted", returns=self.returns,
                      additional_cycle_reward=any(e["kind"] == "RewardIssued" for e in self.events[start:]))
            result, self.terminal_history = self.spec.terminal.evaluate(
                self.cycle, self.events.of_kind("WorldOutcome"), self.terminal_history)
            self.emit("TerminalConditionEvaluated", **result)
            if result["met"]:
                self.terminal_result = result
                self.emit("TerminalReached", **result)
                self.complete = True
                return
            self.cycle += 1
            self.on_cycle_start()
        self.phase = self.spec.successor(self.phase)
        self.entered = False

    def snapshot(self):
        data = copy.deepcopy({k: v for k, v in self.__dict__.items() if k not in ("spec", "rules", "events")})
        data["events"] = list(self.events)
        canonical(data)
        return data

    def load_snapshot(self, data):
        """Restore data into a caller-supplied case; never deserialize executable code."""
        if "spec" in data or "rules" in data:
            raise ValueError("Snapshot cannot replace the experiment definition")
        # Data may update case state, but cannot shadow class methods or create
        # new validator/registry attributes. The trusted spec owns contracts.
        if set(data) != set(self.snapshot()):
            raise ValueError("Snapshot fields do not match this case's state")
        if (data["phase"] not in self.spec.phase_names or type(data["cycle"]) is not int
                or data["cycle"] < 1 or (self.spec.cycles is not None and data["cycle"] > self.spec.cycles)):
            raise ValueError("Invalid checkpoint phase/cycle cursor")
        canonical(data)
        self.__dict__.update(copy.deepcopy(data))
        self.events = EventLog(data["events"])
        self.namespace = uuid4().hex
