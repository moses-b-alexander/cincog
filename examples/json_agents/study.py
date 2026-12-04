"""Run or replay the JSON-only C4 and fixed-personnel C2 study."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
from cincog.c2_spatial import SpatialWorld

from cincog import c2_spatial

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
    json_types_match,
    load_spec,
    strict_json,
)
from .engine import (
    Call,
    Engine,
    HTTPProvider,
    Provider,
    Receipt,
    ServiceFailure,
    canonical,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC = HERE / "spec.json"
PLAN = ROOT / "examples/c4/plan.json"
HOST = "http://127.0.0.1:11434"
ASSIGNED_WORDS = ("kingbird", "handhold", "rainband", "softwood", "tilefish")
ASSIGNED_MOVES = ((1, 5), None, (8, 3), (0, 4), None)


def fingerprints() -> dict[str, str]:
    files = [
        *(
            HERE / name
            for name in (
                "contracts.py",
                "engine.py",
                "cases.py",
                "kernel.py",
                "study.py",
            )
        ),
        SPEC,
        PLAN,
        ROOT / "examples/c4/words.txt",
        ROOT / "examples/c4/projection.py",
        *(
            ROOT / "src/cincog" / name
            for name in (
                "c2_spatial.py",
                "core.py",
                "world.py",
                "actions.py",
                "prompts.py",
                "events.py",
                "termination.py",
                "sampling.py",
            )
        ),
    ]
    if (
        Path(c2_spatial.__file__).resolve()
        != (ROOT / "src/cincog/c2_spatial.py").resolve()
    ):
        raise RuntimeError(
            "install this checkout or put its src directory first on PYTHONPATH"
        )
    return {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(
            p.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        for p in files
    }


def write(path: Path, value: Any) -> None:
    temp = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf8")
    temp.replace(path)


def trial(
    engine: Engine,
    identity: str,
    rep: int,
    world_seed: int,
    evidence: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    spec = engine.spec
    events = [] if evidence is None else evidence

    def ask(label, view, assigned=None):
        # Independent fresh requests; receivers share a seed across counterfactual deliveries.
        if label.startswith("C4/C/"):
            offset = 2
        elif label.startswith("C2/free/"):
            offset = 15 + int(label.rsplit("/", 1)[1])
        else:
            offset = {"C4/calibration": 0, "C4/A": 1, "C2/calibration": 3}[label]
        action, event = engine.decide(
            f"{identity}/{label}", 61001 + rep * 100 + offset, view, assigned
        )
        events.append(event)
        return action

    av = SenderView(role="A")
    assigned_word = ChooseWord(
        action="choose_word", args=WordArgs(word=ASSIGNED_WORDS[rep])
    )
    cal_word = ask("C4/calibration", av, assigned_word)
    sender = ask("C4/A", av)
    arms = {}
    for arm in spec.telephone.arms:
        if sender is None:
            arms[arm] = {"status": "blocked", "score": None}
            continue
        if not isinstance(sender, ChooseWord):
            raise TypeError("unexpected sender command")
        clue = fragment(arm, sender)
        guess = ask("C4/C/" + arm, ReceiverView(role="C", fragment=clue))
        if guess is not None and not isinstance(guess, ChooseWord):
            raise TypeError("unexpected receiver command")
        score = None
        if guess is not None:
            score = exact(sender, guess)
            if type(score) is not bool:
                raise RuntimeError("exact recovery must return a Boolean")
        arms[arm] = {
            "fragment": clue,
            "status": events[-1]["status"],
            "score": score,
        }

    def qb_turn(world, label, assigned=None):
        prepare(world, spec.spatial)
        key = f"{identity}/{label}"
        pending = issue(world, key)
        cmd = ask(label, pending.view, assigned)
        if cmd is None:
            return None
        if not isinstance(cmd, (MovePerson, DoNothing)):
            raise TypeError("unexpected QB command")
        return apply(world, pending, events[-1]["id"], cmd)

    def new_world():
        return SpatialWorld(
            seed=world_seed,
            profile=spec.spatial.profile,
            plays=spec.spatial.objective.horizon,
        )

    coords = ASSIGNED_MOVES[rep]
    if coords is not None and not spec.spatial.offense[coords[0]]:
        source = next(i for i, count in enumerate(spec.spatial.offense) if count)
        dest = coords[1] if coords[1] != source else (source + 1) % 9
        coords = source, dest
    assigned_qb = (
        DoNothing(action="do_nothing", args=EmptyArgs())
        if coords is None
        else MovePerson(
            action="move_person", args=MoveArgs(from_cell=coords[0], to_cell=coords[1])
        )
    )
    qcal = qb_turn(new_world(), "C2/calibration", assigned_qb)
    world = new_world()
    plays = []
    while not world.complete:
        effect = qb_turn(world, f"C2/free/{world.cycle}")
        if effect is None:
            break
        plays.append(effect)
    metric = None
    if world.complete:
        metric = window_fraction(
            [p["play"]["yards"] for p in plays], spec.spatial.objective.horizon
        )
        if metric != world.outcome()["measurements"]["success_fraction"]:
            raise RuntimeError("declared objective disagrees with world measurements")
    return {
        "id": identity,
        "world_seed": world_seed,
        "events": events,
        "c4": {
            "calibration": None if cal_word is None else cal_word == assigned_word,
            "arms": arms,
        },
        "c2": {
            "calibration": None
            if qcal is None
            else qcal["command"] == assigned_qb.model_dump(),
            "calibration_effect": qcal,
            "plays": plays,
            "complete": world.complete,
            "objective": metric,
        },
    }


def replay(record, spec, assignment, plan, rep, world_seed):
    stream = iter(e for d in record["trial"]["events"] for e in d["attempts"])

    def provider(call: Call) -> Receipt:
        item = next(stream)
        if item["ticket"] != call.ticket or item["request"] != call.body:
            raise ValueError("replay request differs from original")
        if "wire" not in item:
            if item["verdict"] != "service_failure":
                raise ValueError("missing response")
            raise ServiceFailure(item["reason"])
        return Receipt(
            item["received_ticket"],
            item["received_request"],
            item["http_status"],
            item["wire"],
        )

    result = trial(
        make_engine(spec, assignment["model"], plan, provider),
        assignment["id"],
        rep,
        world_seed,
    )
    if not json_types_match(result, record["trial"]) or next(stream, None) is not None:
        raise ValueError("replay mismatch")


def make_engine(spec: Experiment, model: str, plan: dict, provider: Provider) -> Engine:
    return Engine(
        spec,
        model,
        plan["settings"],
        "thinking" in plan["inventory"]["models"][model]["capabilities"],
        provider,
    )


def main(action: str, output: Path, spec_path: Path = SPEC):
    spec = load_spec(spec_path)
    plan = json.loads(PLAN.read_text(encoding="utf8"))
    source = fingerprints()
    output.mkdir(parents=True, exist_ok=True)
    tallies = {}
    with httpx.Client(base_url=HOST, timeout=180, trust_env=False) as client:
        if action == "run":
            if (
                client.get("/api/version").raise_for_status().json()
                != plan["inventory"]["server"]
            ):
                raise ValueError("Ollama server changed")
            tags = {
                x["name"]: x["digest"]
                for x in client.get("/api/tags").raise_for_status().json()["models"]
            }
            for model, meta in plan["inventory"]["models"].items():
                details = (
                    client.post("/api/show", json={"model": model})
                    .raise_for_status()
                    .json()
                )
                if tags[model] != meta["digest"] or any(
                    details.get(k) != meta[k]
                    for k in ("template", "parameters", "capabilities")
                ):
                    raise ValueError("model or template changed")
        for i, a in enumerate(plan["assignments"]):
            rep = i % 5
            world_seed = 91001 + rep
            f = output / (a["id"] + ".json")
            if action == "run" and not f.exists():
                evidence: list[dict[str, Any]] = []
                try:
                    result = trial(
                        make_engine(spec, a["model"], plan, HTTPProvider(client)),
                        a["id"],
                        rep,
                        world_seed,
                        evidence,
                    )
                except Exception as exc:
                    write(
                        output / f"{a['id']}.failed-{uuid4().hex}.json",
                        {
                            "model": a["model"],
                            "spec": spec.model_dump(mode="json"),
                            "source": source,
                            "id": a["id"],
                            "error": repr(exc),
                            "attempted_decisions": evidence,
                        },
                    )
                    raise
                record = {
                    "model": a["model"],
                    "spec": spec.model_dump(mode="json"),
                    "source": source,
                    "trial": result,
                }
                write(f, record)
            record = strict_json(f.read_text(encoding="utf8"))
            if not isinstance(record, dict):
                raise TypeError("invalid experiment record")
            if (
                record["model"] != a["model"]
                or not json_types_match(record["spec"], spec.model_dump(mode="json"))
                or record["source"] != source
            ):
                raise ValueError("different model, experiment or tested source")
            replay(record, spec, a, plan, rep, world_seed)
            t = record["trial"]
            c = tallies.setdefault(a["model"], Counter())
            for e in t["events"]:
                c[e["status"]] += 1
                c["decisions"] += 1
                c["first_valid"] += e["attempts"][0]["verdict"] == "accepted"
                c["calls"] += len(e["attempts"])
                if "/C2/free/" in e["id"] and e["command"]:
                    c["free_" + e["command"]["action"]] += 1
            c["C4_assigned"] += t["c4"]["calibration"] is True
            c["C2_assigned"] += t["c2"]["calibration"] is True
            c["complete_episodes"] += t["c2"]["complete"]
            print(a["id"], a["model"], len(t["events"]), flush=True)
    write(output / "summary.json", tallies)
    print(canonical(tallies))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "check"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--spec", type=Path, default=SPEC)
    args = parser.parse_args()
    main(args.action, args.output, args.spec)
