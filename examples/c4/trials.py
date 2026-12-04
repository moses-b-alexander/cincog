"""Run, check or cross-replay matched C4 assignments with this branch's core."""

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import backend
from catalog import ARMS, HERE, WORDS
from protocol import View, block, replay
from transport import (
    SETTINGS,
    candidate_from_wire,
    inventory,
    messages,
    provider_for,
    schedule,
    seed_for,
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)


def sources():
    files = [
        p
        for p in HERE.rglob("*")
        if p.suffix in {".py", ".rs", ".hs"} and "__pycache__" not in p.parts
    ] + [HERE / "words.txt", HERE / "plan.json", HERE / "requirements.txt"]
    return {
        p.relative_to(HERE).as_posix(): hashlib.sha256(
            p.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        for p in sorted(files)
    }


def expected_request(assignment, plan, view, retry):
    system, user = messages(view, retry)
    req = {
        "model": assignment["model"],
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "options": {**SETTINGS, "seed": seed_for(assignment, view.role, retry)},
    }
    if "thinking" in plan["inventory"]["models"][assignment["model"]]["capabilities"]:
        req["think"] = False
    if view.interface == "tools":
        req["tools"] = [
            {
                "type": "function",
                "function": {
                    "name": word,
                    "description": f"Choose {word}.",
                    "parameters": {"type": "object", "properties": {}},
                },
            }
            for word in WORDS
        ]
    else:
        req["format"] = "json"
        req["tools"] = []
    return req


def counted_command():
    calls = Counter()

    def command(args):
        calls[args[0]] += 1
        return backend.command(args)

    return command, calls


def audit(assignment, plan, record):
    trial = record["block"]
    assert (
        trial["assignment"] == assignment["id"]
        and trial["sender_interface"] == assignment["sender"]
    )
    assert [(r["arm"], r["interface"]) for r in trial["rows"]] == [
        (arm, mode) for arm in ARMS for mode in ("tools", "json")
    ]
    decisions = [trial["A"], *(r["C"] for r in trial["rows"] if r["C"])]
    events = [(d, e) for d in decisions for e in d["attempts"]]
    for index, ((decision, event), exchange) in enumerate(
        zip(events, record["exchanges"], strict=True)
    ):
        view = View(**decision["view"])
        retry = event["attempt"] == 2
        assert exchange["view"] == asdict(view) and exchange["retry"] == retry
        # A complete experiment requires successful transport, including on rejected model replies.
        assert event["verdict"] != "provider_failure", (
            assignment["id"],
            exchange.get("error"),
        )
        assert len(exchange["requests"]) == len(exchange["responses"]) == 1
        assert json.loads(exchange["requests"][0]) == expected_request(
            assignment, plan, view, retry
        )
        resp = exchange["responses"][0]
        assert (
            resp["status"] == 200
            and json.loads(resp["wire"])["model"] == assignment["model"]
        )
        assert event["provider"]["exchange"] == index
        candidate = candidate_from_wire(resp["wire"])
        assert json.loads(json.dumps(asdict(candidate))) == event["candidate"]
    command, counts = counted_command()
    replay({"blocks": [trial]}, command)
    assert counts == record["core_calls"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "check", "replay"))
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Directory of 25 individual trial records",
    )
    parser.add_argument(
        "--model", choices=tuple(dict.fromkeys(a["model"] for a in schedule()))
    )
    args = parser.parse_args()
    plan = read(HERE / "plan.json")
    assert plan["assignments"] == schedule() and plan["settings"] == SETTINGS
    if args.action == "run":
        assert inventory() == plan["inventory"], "Model, template or package mismatch"
        args.output.mkdir(parents=True, exist_ok=True)
    source = sources()
    for assignment in plan["assignments"]:
        if args.model and args.model != assignment["model"]:
            continue
        path = args.output / (assignment["id"] + ".json")
        if args.action == "run" and not path.exists():
            exchanges = []
            command, counts = counted_command()
            invoke = provider_for(
                assignment, plan["inventory"]["models"][assignment["model"]], exchanges
            )
            trial = block(command, invoke, assignment["id"], assignment["sender"])
            record = {
                "backend": backend.LABEL,
                "source": source,
                "core_calls": dict(counts),
                "block": trial,
                "exchanges": exchanges,
            }
            # Audit the portable JSON representation on both live collection and offline replay.
            record = json.loads(json.dumps(record))
            # Retain infrastructure-failure evidence separately so the assignment can be retried.
            try:
                audit(assignment, plan, record)
            except Exception:
                from uuid import uuid4

                save(
                    args.output / f"{assignment['id']}.failed-{uuid4().hex}.json",
                    record,
                )
                raise
            save(path, record)
        else:
            record = read(path)
            if args.action != "replay":
                assert record["backend"] == backend.LABEL and record["source"] == source
            audit(assignment, plan, record)
        print(backend.LABEL, assignment["id"], len(record["exchanges"]), flush=True)


if __name__ == "__main__":
    main()
