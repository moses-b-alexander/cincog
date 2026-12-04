"""Executable boundary checks, independent of Ollama. Run from the branch root."""

import copy
import json
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cincog.c2_spatial import SpatialWorld
from jsonschema import Draft202012Validator

from .cases import apply, exact, fragment, issue, prepare, window_fraction
from .contracts import (
    ChooseWord,
    DoNothing,
    EmptyArgs,
    Experiment,
    MoveArgs,
    MovePerson,
    ReceiverView,
    SenderView,
    WordArgs,
    admit,
    load_spec,
    qb_schema,
)
from .engine import Engine, Receipt, ServiceFailure, canonical, render
from .study import PLAN, SPEC, make_engine, replay, trial


def rejects(fn, errors=(ValueError, TypeError, RuntimeError)):
    try:
        fn()
    except errors:
        return
    raise AssertionError("negative control was accepted")


def main():
    spec = load_spec(SPEC)
    base = SpatialWorld(seed=1, plays=4)
    prepare(base, spec.spatial)
    pending = issue(base, "QB/1")
    q = pending.view
    choose = lambda w: ChooseWord(action="choose_word", args=WordArgs(word=w))
    hold = DoNothing(action="do_nothing", args=EmptyArgs())
    move = MovePerson(action="move_person", args=MoveArgs(from_cell=0, to_cell=4))

    def encoded(action, args):
        return canonical({"action": action, "args": args})

    def accept(view, value):
        return admit(view, value)

    bad = [
        "{}",
        "null",
        "[]",
        '{"args":{}}',
        '{"action":"do_nothing"}',
        '{"action":"do_nothing","args":{},"x":1}',
        '{"action":"do_nothing","action":"do_nothing","args":{}}',
        '{"action":"move_person","args":{"from_cell":0,"from_cell":1,"to_cell":3}}',
        '{"action":"do_nothing","args":{}}{}',
        encoded("do_nothing", {"x": 1}),
        encoded("bogus", {}),
        encoded("choose_word", {"word": "baseball"}),
    ]
    for a, b in [(True, 4), (0.0, 4), ("0", 4), (0, -1), (7, 4), (0, 0), (0, 9)]:
        bad.append(encoded("move_person", {"from_cell": a, "to_cell": b}))
    for x in bad:
        rejects(partial(accept, q, x))
    for text in [
        encoded("choose_word", {"word": "work"}),
        encoded("do_nothing", {}),
        encoded("choose_word", {"word": "firewood", "extra": 1}),
    ]:
        rejects(partial(accept, SenderView(role="A"), text))
    assert accept(q, hold.model_dump_json()) == hold

    # The generation-time endpoint vocabulary must match the independent game rule.
    pairs = 0
    for board in (
        q.offense,
        (5, 0, 0, 0, 0, 0, 0, 0, 0),
        (1, 1, 1, 1, 1, 0, 0, 0, 0),
        (0, 0, 0, 0, 5, 0, 0, 0, 0),
    ):
        view = q.model_copy(update={"offense": board})
        v = Draft202012Validator(qb_schema(view))
        assert v.is_valid(hold.model_dump())
        for a in range(9):
            for b in range(9):
                raw = {"action": "move_person", "args": {"from_cell": a, "to_cell": b}}
                legal = board[a] > 0 and a != b
                assert v.is_valid(raw) == legal
                if legal:
                    assert admit(view, canonical(raw)).model_dump() == raw
                else:
                    rejects(partial(admit, view, canonical(raw)))
                pairs += 1

    # Hold and a real transfer both advance and leave an auditable action.
    for cmd in (hold, move):
        w = copy.deepcopy(base)
        cap = issue(w, "QB/1")
        r = apply(w, cap, "QB/1", cmd)
        assert (
            r["applied"] == "choose_actual"
            and r["play"]["offensive_actual"] == r["after"]
        )
        assert (r["before"] == r["after"]) == isinstance(cmd, DoNothing)
        before = w.snapshot()
        rejects(partial(apply, w, cap, "QB/1", cmd))
        assert w.snapshot() == before
        prepare(w, spec.spatial)
        later = w.snapshot()
        rejects(partial(apply, w, cap, "QB/1", cmd))
        assert w.snapshot() == later
    foreign = SpatialWorld(seed=1, plays=4)
    prepare(foreign, spec.spatial)
    rejects(lambda: apply(foreign, pending, "QB/1", hold))
    rejects(lambda: apply(base, pending, "different", hold))

    # Paired privacy controls compare entire initial and retry request material.
    alt = spec.spatial.model_copy(update={"defense": (6, 0, 0, 0, 0, 0, 0, 0, 0)})
    other = SpatialWorld(seed=1, plays=4)
    prepare(other, alt)
    spec2 = Experiment.model_validate(
        {**spec.model_dump(), "spatial": alt.model_dump()}, strict=True
    )
    for retry in (False, True):
        assert render(spec, q, None, retry) == render(
            spec2, issue(other, "x").view, None, retry
        )
        views = [
            ReceiverView(role="C", fragment=fragment("elide_second", choose(w)))
            for w in ("firework", "firewood")
        ]
        assert render(spec, views[0], None, retry) == render(
            spec, views[1], None, retry
        )
    assert exact(choose("firework"), choose("firework")) and not exact(
        choose("firewood"), choose("firework")
    )
    assert window_fraction([0, 3, 3, 3, 1], 5) == 0.5

    def run_sequence(steps):
        it = iter(steps)

        def provider(call):
            kind = next(it)
            if kind == "offline":
                raise ServiceFailure("injected service fault")
            msg = {
                "role": "assistant",
                "content": hold.model_dump_json() if kind != "bad" else "{}",
            }
            if kind == "mixed":
                msg["tool_calls"] = [
                    {"function": {"name": "do_nothing", "arguments": {}}}
                ]
            body = canonical({"model": "script", "done": True, "message": msg})
            return Receipt(
                "wrong" if kind == "stale" else call.ticket, call.body, 200, body
            )

        result = Engine(spec, "script", {}, False, provider).decide("turn", 1, q, move)
        assert next(it, None) is None
        return result

    for steps, status in [
        (["bad", "good"], "accepted"),
        (["mixed", "bad"], "exhausted"),
        (["offline"], "service_failure"),
        (["stale"], "service_failure"),
        (["good"], "accepted"),
    ]:
        cmd, e = run_sequence(steps)
        assert e["status"] == status and len(e["attempts"]) == len(steps)
        if status == "accepted":
            assert cmd == hold and cmd != move
        else:
            assert cmd is None
    with patch("examples.json_agents.cases.project", return_value=-1):
        rejects(lambda: fragment("whole", choose("football")))

    plan = json.loads(PLAN.read_text())
    assignment = plan["assignments"][0]

    def scripted(call):
        req = json.loads(call.body)
        is_qb = '"role":"QB"' in req["messages"][1]["content"]
        cmd = hold if is_qb else choose("firewood")
        return Receipt(
            call.ticket,
            call.body,
            200,
            canonical(
                {
                    "model": assignment["model"],
                    "done": True,
                    "message": {"role": "assistant", "content": cmd.model_dump_json()},
                }
            ),
        )

    engine = make_engine(spec, assignment["model"], plan, scripted)
    data = trial(engine, assignment["id"], 0, 91001)
    assert data["c2"]["calibration"] is False and data["c2"]["complete"]
    assert len(data["c2"]["plays"]) == 4
    record = {"trial": copy.deepcopy(data)}
    replay(record, spec, assignment, plan, 0, 91001)
    record["trial"]["c4"]["arms"]["whole"]["score"] = 1
    rejects(lambda: replay(record, spec, assignment, plan, 0, 91001))
    with patch("examples.json_agents.study.exact", return_value=-1):
        rejects(lambda: trial(engine, assignment["id"], 0, 91001))

    def failed_sender(call):
        if call.decision.endswith("/C4/A"):
            return Receipt(
                call.ticket,
                call.body,
                200,
                canonical(
                    {
                        "model": assignment["model"],
                        "done": True,
                        "message": {"role": "assistant", "content": "{}"},
                    }
                ),
            )
        return scripted(call)

    alternate = trial(
        make_engine(spec, assignment["model"], plan, failed_sender),
        assignment["id"],
        0,
        91001,
    )
    assert all(a["status"] == "blocked" for a in alternate["c4"]["arms"].values())

    def qb_requests(t):
        return [
            e["attempts"][0]["request"] for e in t["events"] if "/C2/free/" in e["id"]
        ]

    assert qb_requests(data) == qb_requests(alternate)
    with TemporaryDirectory() as work:
        f = Path(work) / "spec.json"
        orig = spec.model_dump(mode="json")
        for path, value in [
            (("version",), True),
            (("spatial", "objective", "horizon"), 3),
            (("spatial", "objective", "metric"), "total_yards"),
            (("telephone", "arms"), ["whole"] * 3),
            (("spatial", "offense"), [0] * 9),
        ]:
            raw = copy.deepcopy(orig)
            node = raw
            for k in path[:-1]:
                node = node[k]
            node[path[-1]] = value
            f.write_text(canonical(raw))
            rejects(lambda: load_spec(f))
        raw = copy.deepcopy(orig)
        raw["spatial"]["offense"] = [0, 0, 0, 0, 5, 0, 0, 0, 0]
        f.write_text(canonical(raw))
        changed = load_spec(f)
        alt_trial = trial(
            make_engine(changed, assignment["model"], plan, scripted),
            assignment["id"],
            0,
            91001,
        )
        assigned = next(
            e["assigned"] for e in alt_trial["events"] if "/C2/calibration" in e["id"]
        )
        assert assigned["args"]["from_cell"] == 4
    print(
        f"{pairs} endpoint pairs matched schema and admission; parser, privacy, objective, graph, world and replay controls passed."
    )


if __name__ == "__main__":
    main()
