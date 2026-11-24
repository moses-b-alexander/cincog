"""Paired C4 clue interventions on native Ollama decision models. No hosted calls."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import time

from framework_lab.ollama_decision import OllamaDecision, local_request
from framework_lab.domain import WORDS
from studies.distribution import decision, deliveries
from framework_lab.objects import Session


MODELS = ["kev:0.8b-q8_0", "d3:2b", "d3:4b-q8_0", "kev:4b-q8_0", "kev:9b-q4_K_M"]
ARMS = ["prefix", "suffix", "alternating"]
SEED = 20261123


def load_api(path, body=None):
    wire = local_request(path, body)
    if wire["status"] != 200:
        raise RuntimeError(str(wire)[:500])
    return json.loads(wire["response"])


def write(path, obj):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf8")
    tmp.replace(path)


def initialize(out):
    out.mkdir(parents=True, exist_ok=True)
    draws = random.Random(SEED).choices(WORDS, k=1000)
    plan = {"version": 1, "models": MODELS, "arms": ARMS, "seed": SEED, "draws": draws,
            "word_bank": list(WORDS), "sampling": "uniform with replacement, shared across all cells",
            "selection": "one seeded categorical draw from each issued receipt",
            "receiver": decision("CLUE").request(), "arm_visible": False,
            "transport": "native local Ollama POST /v1/systemone",
            "cache_model_responses": False}
    dest = out / "manifest.json"
    if dest.exists():
        if json.loads(dest.read_text(encoding="utf8")) != plan:
            raise ValueError("saved manifest disagrees with the fixed design")
    else:
        write(dest, plan)
    return plan


def identity(model):
    tags = load_api("/api/tags")["models"]
    info = next((t for t in tags if t["name"] == model), None)
    if not info:
        raise RuntimeError(f"{model} is not installed")
    show = load_api("/api/show", {"model": model})
    return {"tag": model, "digest": info["digest"], "size_bytes": info["size"],
            "details": info["details"], "capabilities": show.get("capabilities"),
            "ollama_version": load_api("/api/version")["version"]}


def gpu_residency(model):
    row = next((r for r in load_api("/api/ps")["models"] if r["name"] == model or r["model"] == model), None)
    if row is None or not row["size"] or row["size_vram"] < 0.99 * row["size"]:
        raise RuntimeError(f"GPU residency failed for {model}: {row}")
    return {k: row[k] for k in ("name", "digest", "size", "size_vram", "context_length") if k in row}


def issue(model, clue, seed, key):
    participant = OllamaDecision(model, selection="sample", seed=seed)
    session = Session(participant)
    chosen = session.ask(key, decision(clue))
    wires = participant.wire
    if chosen is None:
        raise RuntimeError(str([{"status": w.get("status"), "invalid": w.get("invalid_response"),
                                "response": w.get("response", "")[:650],
                                "transport_error": w.get("transport_error")} for w in wires]))
    return chosen.as_dict()["args"]["word"], wires


def trial_schedule(draws):
    jobs = [(i, arm, target) for i, target in enumerate(draws, 1) for arm in ARMS]
    random.Random(SEED + 1).shuffle(jobs)
    return jobs


def run(out, index):
    plan = initialize(out)
    model = plan["models"][index]
    binding = identity(model)
    db = sqlite3.connect(out / f"receipts-{index}.sqlite")
    db.execute("create table if not exists trials (trial integer, arm text, row text, wire text, primary key(trial,arm))")
    db.execute("create table if not exists settings (binding text)")
    saved = db.execute("select binding from settings").fetchone()
    if saved and json.loads(saved[0]) != binding:
        raise RuntimeError("model binding changed since previous run")
    if not saved:
        db.execute("insert into settings values (?)", (json.dumps(binding),))
        db.commit()
    present = set(db.execute("select trial,arm from trials"))
    start = time.monotonic()
    counts = len(present)
    resident = None
    for trial, arm, target in trial_schedule(plan["draws"]):
        if (trial, arm) in present:
            continue
        clue = deliveries(target)[arm]
        seed = SEED + index * 10000 + trial * 3 + ARMS.index(arm)
        word, wires = issue(model, clue, seed, f"{index}/{trial}/{arm}")
        if resident is None or counts % 100 == 0 or counts + 1 == len(plan["draws"]) * len(ARMS):
            resident = gpu_residency(model)
            if resident["digest"] != binding["digest"]:
                raise RuntimeError("loaded model digest mismatch")
        w = wires[-1]
        row = {"trial": trial, "arm": arm, "target": target, "clue": clue, "selected": word,
               "selection_seed": seed, "reported_choice": w["reported_choice"], "confidence": w["confidence"],
               "probabilities": w["probabilities"], "attempts": len(wires)}
        db.execute("insert into trials values (?,?,?,?)",
                   (trial, arm, json.dumps(row), json.dumps(wires, ensure_ascii=True)))
        db.commit()
        counts += 1
        if counts == len(present) + 1 or counts % 100 == 0:
            write(out / f"progress-{index}.json", {"model": model, "complete": counts, "gpu": resident,
                                                  "elapsed_seconds": time.monotonic()-start})
            print(model, counts, "of 3000", flush=True)
    path = out / "decisions"
    path.mkdir(exist_ok=True)
    tmp = path / f"{index}.tmp"
    with tmp.open("w", encoding="utf8") as stream:
        for (data,) in db.execute("select row from trials order by trial,arm"):
            stream.write(data + "\n")
    tmp.replace(path / f"{index}.jsonl")
    write(out / f"binding-{index}.json", binding)
    db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "probe", "run"])
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--index", type=int, choices=range(len(MODELS)), default=0)
    args = parser.parse_args()
    manifest = initialize(args.output)
    if args.mode == "plan":
        print(json.dumps({"models": MODELS, "target_counts": Counter(manifest["draws"]),
                          "manifest_sha256": hashlib.sha256((args.output/"manifest.json").read_bytes()).hexdigest()}))
    elif args.mode == "probe":
        model = MODELS[args.index]
        binding = identity(model)
        t = time.monotonic()
        word, wires = issue(model, "fire", SEED, "probe")
        elapsed = time.monotonic() - t
        gpu = gpu_residency(model)
        write(args.output / f"probe-{args.index}.json", {"binding": binding, "gpu": gpu, "wire": wires,
                                                         "selected": word, "elapsed": elapsed})
        print(model, word, len(wires[-1]["probabilities"]), gpu, elapsed)
    else:
        run(args.output, args.index)
