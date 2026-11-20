"""Case-owned observation projection, action application, and separate measurements."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from cincog.c2_spatial import SpatialWorld
from examples.c4.projection import project

from cincog.core import Action, Communication, Decision

from .contracts import (
    Arm,
    ChooseWord,
    DoNothing,
    MovePerson,
    QBAction,
    QuarterbackView,
    SpatialSpec,
)
from .kernel import cell_after


def public_qb_rules(spec: SpatialSpec) -> dict[str, Any]:
    initial = SpatialWorld(
        profile=spec.profile, plays=spec.objective.horizon
    ).initial_input("QB")
    return {"board": initial["board"], "yardage": initial["yardage_rule"]}


def fragment(arm: Arm, cmd: ChooseWord) -> str:
    modes = {"whole": 0, "elide_first": 2, "elide_second": 1}

    def encode(s: str) -> int:
        result = 0
        for c in s:
            result = result * 26 + ord(c) - ord("a")
        return result

    word = cmd.args.word
    value = project(modes[arm], encode(word[:4]), encode(word[4:]))
    width = 8 if arm == "whole" else 4
    if type(value) is not int or not 0 <= value < 26**width:
        raise RuntimeError("projection returned an invalid encoded fragment")
    chars = []
    for _ in range(8 if arm == "whole" else 4):
        value, digit = divmod(value, 26)
        chars.append(chr(97 + digit))
    return "".join(reversed(chars))


def exact(sent: ChooseWord, received: ChooseWord) -> bool:
    return sent.args.word == received.args.word


def prepare(world: SpatialWorld, spec: SpatialSpec) -> None:
    world.apply_batch(
        {
            role: Decision(communications=(Communication(channel, "Ready."),))
            for role, channel in (("O_HC", "o_advice"), ("D_HC", "d_advice"))
        }
    )
    world.apply_batch(
        {
            role: Decision(
                actions=(
                    Action(
                        kind, {"appearance": list(appearance), "actual": list(actual)}
                    ),
                )
            )
            for role, kind, appearance, actual in (
                ("OC", "commit_offense", spec.offense, spec.offense),
                ("DC", "commit_defense", spec.defensive_appearance, spec.defense),
            )
        }
    )


@dataclass(frozen=True)
class PendingQB:
    decision: str
    namespace: str
    cycle: int
    view: QuarterbackView


def issue(world: SpatialWorld, decision: str) -> PendingQB:
    if world.complete or world.phase != "choose":
        raise ValueError("QB has no pending decision")
    public = world.observe("QB")
    view = QuarterbackView(
        role="QB",
        offense=tuple(public["offensive_actual"]),
        defensive_appearance=tuple(public["defensive_appearance"]),
        play=world.cycle,
        last_three_yards=tuple(public["progress"]["last_three_yards"]),
    )
    return PendingQB(decision, world.namespace, world.cycle, view)


def apply(
    world: SpatialWorld, pending: PendingQB, decision: str, cmd: QBAction
) -> dict[str, Any]:
    if pending != issue(world, decision):
        raise ValueError("stale QB decision or world")
    before = pending.view.offense
    if isinstance(cmd, MovePerson):
        source, dest = cmd.args.from_cell, cmd.args.to_cell
        if not before[source]:
            raise ValueError("source cell is unoccupied")
    elif isinstance(cmd, DoNothing):
        source = dest = -1
    else:
        raise TypeError("wrong action for quarterback")
    after = [cell_after(n, i, source, dest) for i, n in enumerate(before)]
    world.apply_batch(
        {"QB": Decision(actions=(Action("choose_actual", {"actual": after}),))},
        {"QB": decision},
    )
    event = world.events.of_kind("ActionApplied")[-1]["data"]
    if (
        world.actual != after
        or event["decision_id"] != decision
        or event["payload"] != {"actual": after}
    ):
        raise RuntimeError("world effect disagrees with dispatched action")
    world.resolve()
    return {
        "command": cmd.model_dump(),
        "before": list(before),
        "after": after,
        "applied": event["action"],
        "decision_id": decision,
        "play": world.completed_plays[-1],
    }


def window_fraction(yards: list[float], horizon: int) -> float:
    import math

    if len(yards) != horizon or not 4 <= horizon <= 10:
        raise ValueError("incomplete objective horizon")
    return sum(math.fsum(yards[i : i + 4]) >= 10 for i in range(horizon - 3)) / (
        horizon - 3
    )
