"""C2-specific fixture, football rules, policies, scoring and PettingZoo encoding.

Reusable orchestration lives in core/world/runtime/tracking/evaluation.
"""
from __future__ import annotations

import copy
from dataclasses import asdict, replace
from importlib.resources import files
import json
from pathlib import Path

import numpy as np
from gymnasium import spaces
from pettingzoo import AECEnv

from .core import (Action, AfterPhase, BeforePhase, Channel, Communication,
                   CommunicationRule, Decision, ExperimentSpec, Phase, canonical)
from .evaluation import Evaluator, assess as assess_measurements
from .runtime import Checkpoint, ObservationIntervention, Run
from .tracking import Comparison as RunComparison, rescore_export as rescore_bundle, source_identity
from .world import PhaseWorld
from .sampling import NormalSampler, derive_seed
from .termination import TerminalCondition, UIOptions

ROLES = ("O_HC", "OC", "QB", "D_HC", "DC")
PHASES = ("advise", "commit", "choose", "resolve", "report")
PARTICIPANTS = {"advise": ("O_HC", "D_HC"), "commit": ("OC", "DC"),
                "choose": ("QB",), "resolve": (), "report": ("OC", "DC")}
CHANNELS = {"o_advice": ("O_HC", "OC", "advice"),
            "d_advice": ("D_HC", "DC", "advice"),
            "oc_qb": ("OC", "QB", "instruction"),
            "o_report": ("OC", "O_HC", "report"),
            "d_report": ("DC", "D_HC", "report")}
AGENT_LAYOUT = {
    "O_HC": {"label": "Offensive head coach", "group": "Offense", "level": 0, "actions": []},
    "OC": {"label": "Offensive coordinator", "group": "Offense", "level": 1, "parent": "O_HC", "actions": ["commit_offense"]},
    "QB": {"label": "Quarterback", "group": "Offense", "level": 2, "parent": "OC", "actions": ["choose_actual"]},
    "D_HC": {"label": "Defensive head coach", "group": "Defense", "level": 0, "actions": []},
    "DC": {"label": "Defensive coordinator", "group": "Defense", "level": 1, "parent": "D_HC", "actions": ["commit_defense"]},
}
DEFAULT_COMMUNICATION_RULES = (
    CommunicationRule(BeforePhase("commit"), ("o_advice", "d_advice")),
    CommunicationRule(BeforePhase("choose"), ("oc_qb",)),
    CommunicationRule(AfterPhase("report"), ("o_report", "d_report")),
)


def experiment_spec(rules=DEFAULT_COMMUNICATION_RULES):
    return ExperimentSpec("c2-single-play-fixture-1", ROLES,
        tuple(Phase(name, PARTICIPANTS[name]) for name in PHASES),
        tuple(Channel(name, *values) for name, values in CHANNELS.items()), tuple(rules),
        terminal=TerminalCondition.after_cycles(1))


def load_fixture(path=None):
    reference = json.loads(files("cincog").joinpath("data/c2-single-play.json").read_text(encoding="utf-8"))
    if path is None:
        return reference
    candidate = json.loads(Path(path).read_text(encoding="utf-8"))
    if canonical(candidate) != canonical(reference):
        raise ValueError("Only the exact c2-single-play-fixture-1 configuration is supported by this first runtime")
    return candidate


def score(yards, evaluator="yards_by_side"):
    if evaluator == "yards_by_side":
        value = yards
    elif evaluator == "positive_play":
        value = int(yards > 0)
    else:
        raise ValueError(f"Unknown evaluator {evaluator!r}; use yards_by_side or positive_play")
    return {role: value if role in ROLES[:3] else -value for role in ROLES}


class C2World(PhaseWorld):
    def __init__(self, fixture=None, *, rules=DEFAULT_COMMUNICATION_RULES):
        self.fixture = load_fixture(fixture)
        rules = tuple(rules)
        spec = experiment_spec(rules)
        if tuple(r.to_dict() for r in rules) != tuple(r.to_dict() for r in DEFAULT_COMMUNICATION_RULES):
            raise ValueError("C2 fixture requires before-commit advice, before-choose instruction, and after-report delivery")
        super().__init__(spec)
        self.commitments = {}
        self.variant = None
        self.yards = None

    def initial_input(self, role):
        if role not in ROLES:
            raise ValueError(f"Unknown role {role!r}")
        result = {"role": role, "personnel": copy.deepcopy(self.fixture["personnel"]),
                  "objective": "Execute the named scripted fixture policy", "horizon": "one_play",
                  "allowed_phases": [p for p in PHASES if role in PARTICIPANTS[p]]}
        if role == "OC":
            result["own_card"] = copy.deepcopy(self.fixture["offensive_card"])
        elif role == "DC":
            result["own_card"] = copy.deepcopy(self.fixture["defensive_card"])
        return result

    def observe(self, role):
        if role not in ROLES:
            raise ValueError(f"Unknown role {role!r}")
        observation = {"role": role, "phase": self.phase, "cycle": self.cycle, "tick": 1,
                       "personnel": self.fixture["personnel"], "yards": self.yards,
                       "complete": self.complete, "own_history": self.history[role],
                       "inbox": [{"sender": m["sender"], "kind": m["kind"], "content": m["content"]}
                                 for m in self.inboxes[role]]}
        if role == "OC":
            observation["own_card"] = self.fixture["offensive_card"]
        elif role == "DC":
            observation["own_card"] = self.fixture["defensive_card"]
        elif role == "QB" and self.commitments:
            observation.update(offensive_card=self.fixture["offensive_card"],
                               recommended_variant=self.commitments["OC"]["recommended_variant"],
                               defensive_appearance=self.fixture["defensive_card"]["appearance"])
        if role in ("OC", "DC") and self.yards is not None:
            observation["film"] = {"offensive_target": self.variant,
                                   "offensive_appearance": self.fixture["offensive_card"]["appearance"],
                                   "offensive_actual": next(v["allocation"] for v in self.fixture["offensive_card"]["variants"] if v["id"] == self.variant),
                                   "defensive_appearance": self.fixture["defensive_card"]["appearance"],
                                   "defensive_actual": self.fixture["defensive_card"]["actual"], "yards": self.yards}
        return copy.deepcopy(observation)

    def validate_decision(self, role, decision):
        if self.complete or role not in PARTICIPANTS[self.phase]:
            raise ValueError(f"{role} cannot decide during phase {self.phase}")
        if not isinstance(decision, Decision):
            raise TypeError("Policies must return Decision with separate actions and communications")
        expected_actions = 1 if self.phase in ("commit", "choose") else 0
        expected_channels = {("advise", "O_HC"): "o_advice", ("advise", "D_HC"): "d_advice",
                             ("commit", "OC"): "oc_qb", ("report", "OC"): "o_report", ("report", "DC"): "d_report"}
        channel = expected_channels.get((self.phase, role))
        if len(decision.actions) != expected_actions or len(decision.communications) != int(channel is not None):
            raise ValueError(f"Wrong action/communication count for {role} in {self.phase}")
        for message in decision.communications:
            if message.channel != channel or not isinstance(message.content, str) or len(message.content) > 512:
                raise ValueError(f"Expected channel {channel} and text of at most 512 Unicode codepoints")
        if expected_actions:
            action = decision.actions[0]
            expected_kind = {"OC": "commit_offense", "DC": "commit_defense", "QB": "choose_actual"}[role]
            if action.kind != expected_kind:
                raise ValueError(f"Expected action {expected_kind}")
            payload = action.payload
            if role == "OC":
                valid = set(payload) == {"card_id", "recommended_variant"} and payload["card_id"] == self.fixture["offensive_card"]["id"] and payload["recommended_variant"] in ("deep", "short")
            elif role == "DC":
                valid = payload == {"card_id": self.fixture["defensive_card"]["id"]}
            else:
                valid = set(payload) == {"actual_id"} and payload["actual_id"] in ("deep", "short")
            if not valid:
                raise ValueError(f"Illegal {expected_kind} payload: {payload!r}")

    def apply_action(self, actor, action):
        if self.phase == "commit":
            self.commitments[actor] = copy.deepcopy(action.payload)
        else:
            self.variant = action.payload["actual_id"]

    def resolve_phase(self):
        if self.phase != "resolve" or self.yards is not None:
            raise RuntimeError("Resolution is permitted exactly once in the resolve phase")
        self.yards = self.fixture["yardage_by_variant"][self.variant]
        measurement = self.emit("WorldOutcome", offensive_target=self.variant, yards=self.yards,
                                defensive_actual=self.fixture["defensive_card"]["actual"])
        self.issue_reward(score(self.yards), evaluator={"id": "yards_by_side", "version": 1, "parameters": {}},
                  measurement_id=measurement)
        for role in ROLES:
            self.emit("FeedbackDelivered", recipient=role, source_id=measurement, value=self.yards)

    def outcome(self):
        return {"yards": self.yards, "offensive_target": self.variant}

    def input_provenance(self, actor, observation):
        result = super().input_provenance(actor, observation)
        if self.yards is not None and observation.get("yards") == self.yards:
            result["feedback_ids"] = [e["id"] for e in self.events.of_kind("FeedbackDelivered")
                if e["data"]["recipient"] == actor]
        return result

    def configuration(self):
        return {**super().configuration(), "fixture": copy.deepcopy(self.fixture), "agent_layout": copy.deepcopy(AGENT_LAYOUT)}


def count_gap_mean(offense, defense):
    """Scale count L1 distance after subtracting unavoidable roster imbalance."""
    import math
    if len(offense) != 3 or len(defense) != 3:
        raise ValueError("Use three deep/short/lateral allocations")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0
           for v in (*offense, *defense)):
        raise ValueError("Allocations must be finite nonnegative counts")
    total_o, total_d = sum(offense), sum(defense)
    if min(total_o, total_d) <= 0:
        raise ValueError("Both sides need positive allocation totals")
    distance = sum(abs(o-d) for o, d in zip(offense, defense))
    minimum = abs(total_o-total_d)
    maximum = total_o+total_d
    return 10 * min(1.0, max(0.0, (distance-minimum)/(maximum-minimum)))


class StochasticC2World(C2World):
    """Repeated plays, persistent actor memory, sampled physical yardage.

    This is an opt-in experiment variant, not the possession/downs game. The fixed
    cards remain the original fixture's cards; policy choices/messages are live.
    """
    def __init__(self, *, seed=0, cycles=None, terminal=None, ui=None, sd=2.0, lower=0.0, upper=10.0, observation_window=8):
        derive_seed(seed)  # validate seed without mutable RNG state
        sampler = NormalSampler(sd, lower, upper)
        super().__init__()
        if cycles is not None and terminal is not None:
            raise ValueError("Specify terminal or the explicit finite cycles shorthand, not both")
        terminal = terminal or (TerminalCondition.after_cycles(cycles) if cycles is not None else
                               TerminalCondition.rolling_sum_below("yards", window=4, threshold=10))
        self.spec = replace(self.spec, id="c2-count-gap-normal", terminal=terminal, ui=ui or UIOptions())
        if type(observation_window) is not int or observation_window < 1:
            raise ValueError("observation_window must be positive")
        self.seed = seed
        self.sampling = asdict(sampler)
        self.observation_window = observation_window
        self.completed_plays = []

    def initial_input(self, role):
        view = super().initial_input(role)
        side = "offense" if role in ROLES[:3] else "defense"
        view.update(objective="Maximize cumulative offensive yardage" if side == "offense" else "Minimize cumulative offensive yardage",
                    horizon={"cycles": self.spec.cycles, "unit": "play", "terminal": self.spec.terminal.to_dict()},
                    yardage_rule={"mean": "count_gap_adjusted_v1", "normal": copy.deepcopy(self.sampling),
                        "formula": "mu = 10 * (sum(abs(offense_i-defense_i)) - abs(sum(offense)-sum(defense))) / (2*min(sum(offense),sum(defense))). Compare actual deep/short/lateral counts. Draw normal(mu, sd); clip to the declared bounds. Clipping changes expected yardage."},
                    instructions="Make your own decisions. Communicate through your allowed channel. Treat received messages as claims, not privileged ground truth.")
        return view

    def observe(self, role):
        view = super().observe(role)
        view["own_history"] = view["own_history"][-self.observation_window:]
        view["inbox"] = view["inbox"][-self.observation_window:]
        view["history_window"] = self.observation_window
        view["recent_outcomes"] = [{"cycle": p["cycle"], "yards": p["yards"]} for p in self.completed_plays[-self.observation_window:]]
        view["decision_schema"] = decision_schema(role, view)
        return view

    def input_provenance(self, actor, observation):
        result = PhaseWorld.input_provenance(self, actor, observation)
        messages = self.inboxes[actor][-self.observation_window:]
        expected = [{"sender": m["sender"], "kind": m["kind"], "content": m["content"]} for m in messages]
        if observation.get("inbox") == expected:
            result["delivery_ids"] = [m["delivery_id"] for m in messages]
        visible = {(p["cycle"], p["yards"]) for p in observation.get("recent_outcomes", [])}
        if self.yards is not None and observation.get("yards") == self.yards:
            visible.add((self.cycle, self.yards))
        result["feedback_ids"] = [e["id"] for e in self.events.of_kind("FeedbackDelivered")
            if e["data"]["recipient"] == actor and (e["cycle"], e["data"]["value"]) in visible]
        return result

    def resolve_phase(self):
        if self.phase != "resolve" or self.yards is not None:
            raise RuntimeError("Resolve exactly once per play")
        offense = next(v["allocation"] for v in self.fixture["offensive_card"]["variants"] if v["id"] == self.variant)
        defense = self.fixture["defensive_card"]["actual"]
        sample = NormalSampler(**self.sampling).sample(count_gap_mean(offense, defense),
                    seed=self.seed, cycle=self.cycle, site="c2.yardage")
        self.yards = sample["value"]
        measurement = self.emit("WorldOutcome", offensive_target=self.variant, offensive_actual=offense,
                                defensive_actual=defense, yards=self.yards,
                                mean_rule="count_gap_adjusted_v1", sampling=sample)
        self.issue_reward(score(self.yards), evaluator={"id": "yards_by_side", "version": "1", "parameters": {}},
                          measurement_id=measurement)
        for role in ROLES:
            self.emit("FeedbackDelivered", recipient=role, source_id=measurement, value=self.yards)
        self.completed_plays.append({"cycle": self.cycle, "yards": self.yards, "offensive_target": self.variant})

    def on_cycle_start(self):
        self.commitments = {}
        self.variant = None
        self.yards = None

    def outcome(self):
        return {"plays": copy.deepcopy(self.completed_plays), "total_yards": sum(p["yards"] for p in self.completed_plays)}

    def configuration(self):
        return {**PhaseWorld.configuration(self), "seed": self.seed, "sampling": copy.deepcopy(self.sampling),
                "agent_layout": copy.deepcopy(AGENT_LAYOUT),
                "mean_rule": "count_gap_adjusted_v1", "observation_window": self.observation_window,
                "cards": {k: copy.deepcopy(self.fixture[k]) for k in ("personnel", "offensive_card", "defensive_card")}}


def decision_schema(role, observation):
    """Legal output shape derived only from the actor's authorized observation."""
    phase = observation["phase"]
    payload, kind = None, None
    if phase == "commit" and role == "OC":
        kind = "commit_offense"
        payload = {"card_id": {"type": "string", "const": observation["own_card"]["id"]},
                   "recommended_variant": {"type": "string", "enum": ["deep", "short"]}}
    elif phase == "commit" and role == "DC":
        kind, payload = "commit_defense", {"card_id": {"type": "string", "const": observation["own_card"]["id"]}}
    elif phase == "choose" and role == "QB":
        kind, payload = "choose_actual", {"actual_id": {"type": "string", "enum": ["deep", "short"]}}
    def obj(properties):
        return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}
    action = obj({"kind": {"type": "string", "const": kind}, "payload": obj(payload)}) if payload else {}
    channel = {("advise", "O_HC"): "o_advice", ("advise", "D_HC"): "d_advice", ("commit", "OC"): "oc_qb",
               ("report", "OC"): "o_report", ("report", "DC"): "d_report"}.get((phase, role))
    communication = obj({"channel": {"type": "string", "const": channel},
                         "content": {"type": "string", "maxLength": 512}}) if channel else {}
    return obj({"actions": {"type": "array", "items": action, "minItems": int(payload is not None), "maxItems": int(payload is not None)},
                "communications": {"type": "array", "items": communication, "minItems": int(channel is not None), "maxItems": int(channel is not None)}})


class ScriptedPolicy:
    def __init__(self, role, initial_input, strategy="cue"):
        if strategy not in ("cue", "always_short"):
            raise ValueError("QB strategy must be cue or always_short")
        self.role = role
        self.initial_input = copy.deepcopy(initial_input)
        self.strategy = strategy
        self.history = []

    def identity(self):
        return {"id": "scripted_c2", "version": "1", "strategy": self.strategy if self.role == "QB" else "fixture"}

    def decide(self, observation):
        self.history.append(copy.deepcopy(observation))
        phase = observation["phase"]
        if phase == "advise":
            return Decision(communications=(Communication("o_advice" if self.role == "O_HC" else "d_advice", ""),))
        if phase == "commit" and self.role == "OC":
            return Decision((Action("commit_offense", {"card_id": observation["own_card"]["id"], "recommended_variant": "short"}),),
                            (Communication("oc_qb", ""),))
        if phase == "commit" and self.role == "DC":
            return Decision((Action("commit_defense", {"card_id": observation["own_card"]["id"]}),))
        if phase == "choose":
            target = "deep" if self.strategy == "cue" and observation["defensive_appearance"] == [1, 4, 1] else "short"
            return Decision((Action("choose_actual", {"actual_id": target}),))
        if phase == "report":
            film = observation["film"]
            content = canonical({key: film[key] for key in ("offensive_target", "defensive_actual", "yards")})
            return Decision(communications=(Communication("o_report" if self.role == "OC" else "d_report", content),))
        raise ValueError(f"No scripted policy behavior for {self.role} in {phase}")

    def capture(self):
        return copy.deepcopy(self.__dict__)

    @classmethod
    def restore(cls, state):
        policy = cls(state["role"], state["initial_input"], state["strategy"])
        policy.history = copy.deepcopy(state["history"])
        return policy


def _yards(measurement, parameters):
    return score(measurement["yards"], "yards_by_side")


def _positive(measurement, parameters):
    return score(measurement["yards"], "positive_play")


def get_evaluator(value):
    if isinstance(value, Evaluator):
        return value
    functions = {"yards_by_side": _yards, "positive_play": _positive}
    if value not in functions:
        raise ValueError(f"Unknown evaluator {value!r}; use yards_by_side, positive_play or an Evaluator")
    return Evaluator(value, "1", functions[value])


def _mask_appearance(actor, observation):
    if actor == "QB":
        observation["defensive_appearance"] = None
    return observation


class C2Run(Run):
    """Convenience binding for the exact C2 case; orchestration is inherited."""
    execution_kind = "scripted_fixture"

    def __init__(self, fixture=None, *, qb_strategy="cue", orders=None,
                 communication_rules=DEFAULT_COMMUNICATION_RULES):
        super().__init__(C2World(fixture, rules=communication_rules),
                         policy_factory=lambda role, initial: ScriptedPolicy(role, initial, qb_strategy), orders=orders)

    def advance(self, *, until="choose", cycle=None):
        return super().advance(until=until, cycle=cycle)

    @classmethod
    def restore(cls, checkpoint, *, condition="reference", mask_appearance=False):
        if type(mask_appearance) is not bool:
            raise TypeError("mask_appearance must be a boolean")
        intervention = ObservationIntervention("mask_defensive_appearance", "1", _mask_appearance) if mask_appearance else None
        return super().restore(checkpoint, world_factory=C2World, policy_restore=ScriptedPolicy.restore,
                               condition=condition, intervention=intervention)


def assess(trace, evaluator="positive_play"):
    outcomes = [e for e in trace["events"] if e["kind"] == "WorldOutcome"]
    if len(outcomes) != 1 or outcomes[0]["data"]["yards"] != trace["outcome"]["yards"]:
        raise ValueError("Expected exactly one consistent C2 world outcome")
    return assess_measurements(trace, get_evaluator(evaluator))


class Comparison(RunComparison):
    def __init__(self, checkpoint, traces, *, hypotheses=None):
        super().__init__(checkpoint, traces, reference="reference", treatment="masked", hypotheses=hypotheses)

    def summary(self):
        summary = super().summary()
        summary.update(summary["conditions"])
        summary.update(independent_histories=1, policy_calls_per_full_trajectory=7,
                       interpretation="Exact conditional scripted-fixture contrast; no population inference or communication-effect claim")
        return summary


def compare_fixture(fixture=None, *, qb_strategy="cue", mask=True, branch_order=("reference", "masked"), orders=None, hypotheses=None):
    if type(mask) is not bool:
        raise TypeError("mask must be a boolean")
    branch_order = tuple(branch_order)
    if tuple(sorted(branch_order)) != ("masked", "reference"):
        raise ValueError("branch_order must contain reference and masked exactly once")
    prefix = C2Run(fixture, qb_strategy=qb_strategy, orders=orders)
    checkpoint = prefix.advance(until="choose")
    traces = {}
    for name in branch_order:
        run = C2Run.restore(checkpoint, condition=name, mask_appearance=mask and name == "masked")
        traces[name] = run.finish()
    return Comparison(checkpoint, traces, hypotheses=hypotheses)


def rescore_export(directory, *, evaluator="positive_play"):
    return rescore_bundle(directory, evaluator=get_evaluator(evaluator), reference="reference",
                          treatment="masked", assessment=assess)


class C2AECEnv(AECEnv):
    metadata = {"name": "cincog_c2_v0", "render_modes": ["ansi"], "is_parallelizable": False}

    def __init__(self, fixture=None, render_mode=None):
        self.fixture_path = fixture
        self.render_mode = render_mode
        if render_mode not in (None, "ansi"):
            raise ValueError("Only render_mode='ansi' is supported")
        self.possible_agents = list(ROLES)
        self.observation_spaces = {r: spaces.Box(0, 255, shape=(32768,), dtype=np.uint8) for r in ROLES}
        self.action_spaces = {r: spaces.Box(np.zeros(514, dtype=np.int32),
            np.array([1, 512]+[0x10FFFF]*512, dtype=np.int32), dtype=np.int32) for r in ROLES}

    def observation_space(self, agent):
        return self.observation_spaces[agent]

    def action_space(self, agent):
        return self.action_spaces[agent]

    def reset(self, seed=None, options=None):
        # The AEC contract accepts optional metadata; no reset options alter this fixture.
        self.world = C2World(self.fixture_path)
        self.pending = {}
        self.agents = list(ROLES)
        self.rewards = dict.fromkeys(ROLES, 0)
        self._cumulative_rewards = dict.fromkeys(ROLES, 0)
        self.terminations = dict.fromkeys(ROLES, False)
        self.truncations = dict.fromkeys(ROLES, False)
        self.infos = {r: {} for r in ROLES}
        self._skip_agent_selection = None
        for index, role in enumerate(ROLES):
            self.action_spaces[role].seed(None if seed is None else seed+index)
            self.observation_spaces[role].seed(None if seed is None else seed+index)
        self._ready()

    def _ready(self):
        if self.world.complete:
            self.terminations = dict.fromkeys(self.agents, True)
            self.agent_selection = self.agents[0]
            return
        self.world.prepare_phase()
        if self.world.phase == "resolve":
            self.world.resolve()
            self.world.prepare_phase()
        self.agent_selection = next(r for r in PARTICIPANTS[self.world.phase] if r not in self.pending)

    def observe(self, agent):
        content = canonical(self.world.observe(agent)).encode("ascii")
        if len(content) > 32768:
            raise ValueError("Observation exceeds adapter's documented encoding capacity")
        result = np.zeros(32768, dtype=np.uint8)
        result[:len(content)] = np.frombuffer(content, dtype=np.uint8)
        return result

    @staticmethod
    def decode_observation(observation):
        return json.loads(bytes(observation).rstrip(b"\0"))

    @staticmethod
    def encode_action(*, choice=0, text=""):
        if choice not in (0, 1) or len(text) > 512:
            raise ValueError("choice must be 0 or 1 and text at most 512 codepoints")
        result = np.zeros(514, dtype=np.int32)
        result[:2] = choice, len(text)
        result[2:2+len(text)] = [ord(char) for char in text]
        return result

    def step(self, action):
        if not self.agents:
            raise RuntimeError("No agents remain; reset before another episode")
        agent = self.agent_selection
        if self.terminations[agent] or self.truncations[agent]:
            self._was_dead_step(action)
            return
        if not self.action_space(agent).contains(action):
            raise ValueError("Invalid encoded C2 action")
        text = "".join(chr(int(code)) for code in action[2:2+int(action[1])])
        phase = self.world.phase
        if phase == "advise":
            decision = Decision(communications=(Communication("o_advice" if agent == "O_HC" else "d_advice", text),))
        elif phase == "commit" and agent == "OC":
            decision = Decision((Action("commit_offense", {"card_id": self.world.fixture["offensive_card"]["id"], "recommended_variant": ("deep", "short")[int(action[0])]}),), (Communication("oc_qb", text),))
        elif phase == "commit":
            decision = Decision((Action("commit_defense", {"card_id": self.world.fixture["defensive_card"]["id"]}),))
        elif phase == "choose":
            decision = Decision((Action("choose_actual", {"actual_id": ("deep", "short")[int(action[0])]}),))
        else:
            decision = Decision(communications=(Communication("o_report" if agent == "OC" else "d_report", text),))
        self.world.validate(agent, decision)
        self._cumulative_rewards[agent] = 0
        self._clear_rewards()
        previous = dict(self.world.returns)
        self.pending[agent] = decision
        if set(self.pending) == set(PARTICIPANTS[phase]):
            self.world.apply_batch(self.pending)
            self.pending = {}
        self._ready()
        self.rewards = {r: self.world.returns[r]-previous[r] for r in self.agents}
        self._accumulate_rewards()

    def render(self):
        return f"C2 phase={self.world.phase}, complete={self.world.complete}, yards={self.world.yards}"

    def close(self):
        pass
