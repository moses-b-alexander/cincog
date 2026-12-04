"""Case-independent, JSON-compatible phase and decision contracts."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import copy
import hashlib
import json
from typing import Any
from .termination import TerminalCondition, UIOptions
from .actions import ActionSpec, check_json, validate_actions, _keys


class CancellationRequested(RuntimeError):
    """A policy request was stopped cooperatively before external execution."""


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("ascii")).hexdigest()


@dataclass(frozen=True)
class BeforePhase:
    phase: str

    def __post_init__(self):
        _name(self.phase, "phase")


@dataclass(frozen=True)
class AfterPhase(BeforePhase):
    pass


@dataclass(frozen=True)
class CommunicationRule:
    at: BeforePhase | AfterPhase
    channels: tuple[str, ...]
    mode: str = "deliver_pending"

    def __post_init__(self):
        object.__setattr__(self, "channels", tuple(self.channels))
        if not isinstance(self.at, BeforePhase):
            raise TypeError("CommunicationRule.at requires BeforePhase or AfterPhase")
        if self.mode != "deliver_pending":
            raise ValueError("Only mode='deliver_pending' is implemented; requesting a fresh message would add an actor call")
        if not self.channels or len(set(self.channels)) != len(self.channels):
            raise ValueError("Specify nonempty, unique channels")
        for channel in self.channels:
            _name(channel, "channel")

    def to_dict(self):
        return {"at": "after_phase" if isinstance(self.at, AfterPhase) else "before_phase",
                "phase": self.at.phase, "channels": list(self.channels), "mode": self.mode}


def _name(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a nonempty string")


@dataclass(frozen=True)
class Phase:
    name: str
    participants: tuple[str, ...] = ()

    def __post_init__(self):
        _name(self.name, "phase")
        object.__setattr__(self, "participants", tuple(self.participants))
        if len(set(self.participants)) != len(self.participants):
            raise ValueError("Phase participants must be unique")


@dataclass(frozen=True)
class Channel:
    name: str
    sender: str
    recipient: str
    kind: str = "message"
    max_length: int = 512

    def __post_init__(self):
        for label in ("name", "sender", "recipient", "kind"):
            _name(getattr(self, label), label)
        if type(self.max_length) is not int or self.max_length < 0:
            raise ValueError("Channel max_length must be a nonnegative integer")


@dataclass(frozen=True)
class ExperimentSpec:
    """Ordered cycle: one predecessor/successor per phase, one barrier per visit.

    This executable subset is separate from the broader proposed authoring schema.
    Case code supplies observations, action rules, measurements and policy bindings.
    """
    id: str
    actors: tuple[str, ...]
    phases: tuple[Phase, ...]
    channels: tuple[Channel, ...] = ()
    communication_rules: tuple[CommunicationRule, ...] = ()
    terminal: TerminalCondition = field(kw_only=True)
    ui: UIOptions = field(default_factory=UIOptions, kw_only=True)
    version: str = "1"
    action_specs: tuple[ActionSpec, ...] | None = field(default=None, kw_only=True)

    def __post_init__(self):
        _name(self.id, "experiment id")
        _name(self.version, "experiment version")
        for key in ("actors", "phases", "channels", "communication_rules"):
            object.__setattr__(self, key, tuple(getattr(self, key)))
        for actor in self.actors:
            _name(actor, "actor")
        if not self.actors or len(set(self.actors)) != len(self.actors):
            raise ValueError("Specify nonempty unique actors")
        if not self.phases or len(set(self.phase_names)) != len(self.phases):
            raise ValueError("Specify nonempty unique phases")
        if not isinstance(self.terminal, TerminalCondition):
            raise TypeError("Specify an explicit TerminalCondition")
        if not isinstance(self.ui, UIOptions):
            raise TypeError("ui must be UIOptions")
        channels = {c.name: c for c in self.channels}
        if len(channels) != len(self.channels):
            raise ValueError("Channel names must be unique")
        for phase in self.phases:
            if not set(phase.participants) <= set(self.actors):
                raise ValueError(f"Unknown participant in phase {phase.name!r}")
        for channel in self.channels:
            if channel.sender not in self.actors or channel.recipient not in self.actors:
                raise ValueError(f"Unknown actor in channel {channel.name!r}")
        for rule in self.communication_rules:
            if rule.at.phase not in self.phase_names:
                raise ValueError(f"Unknown phase {rule.at.phase!r}")
            if not set(rule.channels) <= set(channels):
                raise ValueError("Unknown channel in communication rule")
        if self.action_specs is not None:
            if type(self.action_specs) not in (tuple, list) or any(not isinstance(s, ActionSpec) for s in self.action_specs):
                raise TypeError("action_specs requires a sequence of ActionSpec values")
            object.__setattr__(self, "action_specs", tuple(self.action_specs))
            if len({s.kind for s in self.action_specs}) != len(self.action_specs):
                raise ValueError("Action kinds must be unique")
            for spec in self.action_specs:
                if not set(spec.actors) <= set(self.actors) or not set(spec.phases) <= set(self.phase_names):
                    raise ValueError("Action contract references an unknown actor or phase")
                if any(a not in self.participants[p] for a in spec.actors for p in spec.phases):
                    raise ValueError("Action authority must agree with phase participants")

    @property
    def cycles(self):
        return self.terminal.count if self.terminal.kind == "cycle_count" else None

    @property
    def phase_names(self):
        return tuple(phase.name for phase in self.phases)

    @property
    def participants(self):
        return {phase.name: phase.participants for phase in self.phases}

    def predecessor(self, phase):
        return self.phase_names[(self.phase_names.index(phase)-1) % len(self.phases)]

    def successor(self, phase):
        return self.phase_names[(self.phase_names.index(phase)+1) % len(self.phases)]

    def to_dict(self):
        return {"schema_version": "cincog.experiment.v3" if self.action_specs is not None else "cincog.experiment.v2", "id": self.id, "version": self.version,
                "actors": list(self.actors), "phases": [asdict(p) for p in self.phases],
                "channels": [asdict(c) for c in self.channels], "cycles": self.cycles,
                "communication_rules": [r.to_dict() for r in self.communication_rules],
                "terminal": self.terminal.to_dict(), "ui": asdict(self.ui),
                **({"action_specs": [s.to_dict() for s in self.action_specs]} if self.action_specs is not None else {})}

    @classmethod
    def from_dict(cls, value):
        data = dict(value)
        schema = data.pop("schema_version", None)
        if schema not in ("cincog.experiment.v1", "cincog.experiment.v2", "cincog.experiment.v3"):
            raise ValueError("Unsupported experiment schema")
        if schema == "cincog.experiment.v3":
            specs = data.pop("action_specs", None)
            if type(specs) is not list:
                raise ValueError("Experiment v3 requires an explicit action registry")
            data["action_specs"] = tuple(ActionSpec.from_dict(s) for s in specs)
        elif "action_specs" in data:
            raise ValueError("Action registries require experiment v3")
        cycles = data.pop("cycles", None)
        data["terminal"] = (TerminalCondition.after_cycles(cycles) if schema.endswith(".v1")
                            else TerminalCondition(**data["terminal"]))
        if cycles is not None and cycles != data["terminal"].count:
            raise ValueError("cycles disagrees with terminal condition")
        data["ui"] = UIOptions(**data.get("ui", {}))
        boundaries = {"before_phase": BeforePhase, "after_phase": AfterPhase}
        rules = []
        for rule in data.pop("communication_rules", []):
            if set(rule) != {"at", "phase", "channels", "mode"} or rule["at"] not in boundaries:
                raise ValueError("Invalid communication boundary")
            rules.append(CommunicationRule(boundaries[rule["at"]](rule["phase"]), rule["channels"], rule["mode"]))
        return cls(**{**data, "phases": tuple(Phase(**p) for p in data["phases"]),
                      "channels": tuple(Channel(**c) for c in data.get("channels", [])),
                      "communication_rules": tuple(rules)})


@dataclass(frozen=True)
class Action:
    kind: str
    payload: dict[str, Any]

    def __post_init__(self):
        _name(self.kind, "action kind")
        if type(self.payload) is not dict:
            raise ValueError("Action payload must be an object")
        check_json(self.payload, "payload")
        object.__setattr__(self, "payload", copy.deepcopy(self.payload))

    @classmethod
    def from_dict(cls, value, *, spec=None, actor=None, phase=None):
        _keys(value, ("kind", "payload"), "action")
        action = cls(value["kind"], value["payload"])
        if spec is not None:
            spec.validate(action, actor=actor, phase=phase)
        return action


@dataclass(frozen=True)
class Communication:
    channel: str
    content: str

    def __post_init__(self):
        _name(self.channel, "channel")
        if type(self.content) is not str:
            raise ValueError("Communication content must be text")


@dataclass(frozen=True)
class Decision:
    actions: tuple[Action, ...] = field(default_factory=tuple)
    communications: tuple[Communication, ...] = field(default_factory=tuple)

    def __post_init__(self):
        for name, expected in (("actions", Action), ("communications", Communication)):
            values = getattr(self, name)
            if type(values) not in (list, tuple) or any(type(v) is not expected for v in values):
                raise ValueError(f"{name} requires a sequence of {expected.__name__} values")
            object.__setattr__(self, name, tuple(copy.deepcopy(values)))

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, value, *, action_specs=None, actor=None, phase=None):
        _keys(value, ("actions", "communications"), "decision")
        if any(type(value[k]) not in (list, tuple) for k in value):
            raise ValueError("Decision actions and communications must be arrays")
        communications = []
        for message in value["communications"]:
            _keys(message, ("channel", "content"), "communication")
            communications.append(Communication(**message))
        decision = cls(tuple(Action.from_dict(a) for a in value["actions"]), tuple(communications))
        validate_actions(decision.actions, action_specs, actor=actor, phase=phase)
        return decision
