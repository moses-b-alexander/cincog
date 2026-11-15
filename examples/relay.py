"""Small extensibility example, not a proposed C3 experiment.

Run: python examples/relay.py --output runs/relay-demo
"""
from __future__ import annotations

import argparse
import copy
from pathlib import Path

from cincog import (Action, BeforePhase, Channel, Communication, CommunicationRule,
                    Comparison, Decision, Evaluator, ExperimentSpec, ObservationIntervention,
                    Phase, PhaseWorld, Run, TerminalCondition)
from cincog.tracking import rescore_export


class RelayWorld(PhaseWorld):
    def __init__(self, *, target=7, cycles=1, delivery=None):
        delivery = BeforePhase("select") if delivery is None else delivery
        super().__init__(ExperimentSpec("number-relay", ("sender", "receiver"),
            (Phase("announce", ("sender",)), Phase("select", ("receiver",)), Phase("score")),
            (Channel("hint", "sender", "receiver"),),
            (CommunicationRule(delivery, ("hint",)),), terminal=TerminalCondition.after_cycles(cycles)))
        self.target = target
        self.selection = None

    def configuration(self):
        return {**super().configuration(), "target": self.target}

    def observe(self, actor):
        view = super().observe(actor)
        if actor == "sender":
            view["target"] = self.target
        return view

    def validate_decision(self, actor, decision):
        if actor == "sender":
            valid = not decision.actions and len(decision.communications) == 1
        else:
            valid = (not decision.communications and len(decision.actions) == 1
                and decision.actions[0].kind == "select"
                and set(decision.actions[0].payload) == {"number"}
                and type(decision.actions[0].payload["number"]) is int)
        if not valid:
            raise ValueError("Relay sender sends one hint; receiver selects one integer")

    def apply_action(self, actor, action):
        self.selection = action.payload["number"]

    def resolve_phase(self):
        self.emit("WorldOutcome", target=self.target, selected=self.selection,
                  correct=self.selection == self.target)

    def on_cycle_end(self):
        measurement = next(e for e in reversed(self.events) if e["kind"] == "WorldOutcome")
        self.issue_reward({a: int(self.selection == self.target) for a in self.spec.actors},
            evaluator={"id": "correct", "version": "1"}, measurement_id=measurement["id"])

    def outcome(self):
        return {"target": self.target, "selected": self.selection}


class RelayPolicy:
    def __init__(self, actor, initial):
        self.actor = actor
        self.memory = []

    def decide(self, observation):
        self.memory.append(copy.deepcopy(observation))
        if self.actor == "sender":
            return Decision(communications=(Communication("hint", str(observation["target"])),))
        inbox = observation["inbox"]
        number = int(inbox[-1]["content"]) if inbox else 0
        return Decision(actions=(Action("select", {"number": number}),))

    def capture(self):
        return copy.deepcopy({"actor": self.actor, "memory": self.memory})

    @classmethod
    def restore(cls, state):
        policy = cls(state["actor"], {})
        policy.memory = copy.deepcopy(state["memory"])
        return policy


def hide_hint(actor, observation):
    if actor == "receiver":
        observation["inbox"] = []
    return observation


def accuracy(measurement, parameters):
    value = int(measurement["correct"]) * parameters["scale"]
    return {"sender": value, "receiver": value}


def compare_relay():
    point = Run(RelayWorld(), policy_factory=RelayPolicy).advance(until="select")
    traces = {}
    for name, intervention in (("visible", None), ("hidden", ObservationIntervention("hide_hint", "1", hide_hint))):
        traces[name] = Run.restore(point, world_factory=RelayWorld, policy_restore=RelayPolicy.restore,
                                   condition=name, intervention=intervention).finish()
    return Comparison(point, traces, reference="visible", treatment="hidden")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    comparison = compare_relay()
    bundle = comparison.export(args.output)
    assessment = rescore_export(bundle, evaluator=Evaluator("scaled_accuracy", "1", accuracy, {"scale": 2}))
    print(f"Bundle: {bundle}\nAssessment: {assessment}\nDifference: {comparison.summary()['difference']}")
