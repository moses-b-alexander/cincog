"""One matched C4 trial. Requires the Cincog checkout, its qualified framework_lab wheel, and W&B for collection."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

from cincog.batch import write_json
from framework_lab.objects import Decision, Field, Form, View
from framework_lab.ollama_decision import OllamaDecision, local_request

ROOT = Path(__file__).resolve().parents[2]
MODEL = "kev:0.8b-q8_0"
ARMS = (("whole", "Whole word", 0, 8), ("first", "First four", 0, 4), ("last", "Last four", 4, 8))
OBJECTIVE = {"metric": "exact_recovery", "direction": "maximize", "horizon": 1}
INSTRUCTION = "The host selected one word from the offered bank. Use the clue and the stated rule to recover that word."


def read(path):
    return json.loads(path.read_bytes())


def api(path, body=None):
    receipt = local_request(path, body)
    if receipt.get("status") != 200 or "response" not in receipt:
        raise RuntimeError(f"Ollama request failed: {path}, HTTP {receipt.get('status')}")
    return json.loads(receipt["response"])


def check_residency(manifest, snapshot, *, loaded=False):
    models = snapshot["models"]
    if len(models) > 1 or (loaded and not models):
        raise RuntimeError("Cannot verify exclusive Kev residency")
    for model in models:
        if model["digest"] != manifest["model_digest"] or model["name"] != MODEL:
            raise RuntimeError("Another checkpoint is resident")
        if not 0 <= model["size_vram"] <= model["size"] or model["size"] - model["size_vram"] >= manifest["host_spill_limit_bytes"]:
            raise RuntimeError("Kev residency violates the host-spill limit")


def register(out, target):
    roster = read(ROOT / "reports/2026-11-28-local-decision-allowlist.json")
    digest = next(row["manifest_sha256"] for row in roster["checkpoints"] if row["tag"] == MODEL)
    if not any(row["name"] == MODEL and row["digest"] == digest for row in api("/api/tags")["models"]):
        raise RuntimeError("Approved Kev checkpoint is unavailable")
    banks = read(ROOT / "release/v0.1.1/web/banks.json")["banks"]
    words = next(bank["words"] for bank in banks if bank["id"] == "halves_default")
    if target not in words:
        raise ValueError("Target must belong to halves_default")
    manifest = {"name": out.name, "protocol": "p01", "experiment": "eight-halves", "target": target,
                "ordered_bank": words, "bank": "halves_default", "model": MODEL, "model_digest": digest,
                "selection": "argmax", "selection_seed": None, "schedule_seed": None,
                "settings": api("/api/show", {"model": MODEL})["parameters"],
                "ollama_version": api("/api/version")["version"], "arms": [arm[0] for arm in ARMS],
                "host_spill_limit_bytes": roster["combined_model_host_limit_bytes"],
                "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    manifest["before"] = api("/api/ps")
    check_residency(manifest, manifest["before"])
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "manifest.json", manifest)
    return manifest


def score_arm(out, manifest, arm, live):
    key, label, first, stop = arm
    target, words = manifest["target"], manifest["ordered_bank"]
    clue = target[first:stop]
    rule = f"{label} (letters retained: {first + 1} through {stop})"
    view = View("C", {"fragment": clue, "delivery_rule": rule}, OBJECTIVE, INSTRUCTION)
    decision = Decision(view, (Form("choose_word", (Field("word", tuple(words)),)),))
    issued, receipt_path = out / f"{key}.request.json", out / f"{key}.receipt.json"

    def transport(body):
        # local_request serializes the outbound body with these exact JSON defaults.
        payload = json.dumps(body).encode("utf8")
        if list(body["questions"]["decision"]["criteria"]) != words:
            raise ValueError("Issued menu differs from registered order")
        if live:
            with issued.open("xb") as stream:
                stream.write(payload)
            started = datetime.now(timezone.utc).isoformat()
            receipt = local_request("/v1/systemone", body)
            write_json(receipt_path, {"issued_utc": started, "received_utc": datetime.now(timezone.utc).isoformat(),
                                      "http": receipt})
        if issued.read_bytes() != payload:
            raise ValueError(f"Saved request differs from scheduled {key} observation")
        return read(receipt_path)["http"]

    receiver = OllamaDecision(MODEL, selection="argmax", transport=transport)
    command = decision.admit(receiver(decision.request()))
    if command is None:
        raise ValueError(f"Invalid {key} response; see {receipt_path}")
    guess = command.as_dict()["args"]["word"]
    probs = receiver.wire[0]["probabilities"]
    compatible = {w: probs[w] for w in words if w[first:stop] == clue}
    return {"condition": key, "letters_retained": rule, "clue": clue, "guess": guess, "correct": guess == target,
            "target_probability": probs[target], "compatible_mass": math.fsum(compatible.values()),
            "compatible_words": compatible}


def results(out, manifest, live):
    rows, after = [], None
    try:
        for arm in ARMS:
            if live:
                check_residency(manifest, api("/api/ps"))
            try:
                rows.append(score_arm(out, manifest, arm, live))
            finally:
                # Save the observed allocation even if admission or the spill check fails.
                if live and (out / f"{arm[0]}.receipt.json").exists():
                    after = api("/api/ps")
                    write_json(out / f"{arm[0]}.residency.json", after)
            if live:
                check_residency(manifest, after, loaded=True)
    finally:
        if live and not manifest["before"]["models"] and after:
            owned = [m for m in after["models"] if m["name"] == MODEL and m["digest"] == manifest["model_digest"]]
            if len(owned) == 1 and owned[0] in api("/api/ps")["models"]:
                api("/api/generate", {"model": MODEL, "keep_alive": 0, "stream": False})
    metrics = {"trials": 1, "scheduled": len(ARMS), "admitted": len(rows),
               "correct": sum(row["correct"] for row in rows),
               "mean_target_probability": math.fsum(row["target_probability"] for row in rows) / len(rows)}
    return {"decisions": rows, "metrics": metrics}


def run(out, target):
    import wandb

    manifest = register(out, target)
    with wandb.init(project="cincog", name=out.name, job_type="eight-halves",
                    config={"model": MODEL}, mode="offline", dir=str(out)) as run:
        result = results(out, manifest, live=True)
        write_json(out / "outcomes.json", result)
        columns = ["condition", "clue", "guess", "correct", "target_probability", "compatible_mass"]
        table = wandb.Table(columns=columns, data=[[row[c] for c in columns] for row in result["decisions"]])
        run.log({**result["metrics"], "decisions": table})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--target", default="baseball")
    parser.add_argument("--replay", action="store_true", help="Verify saved requests, replies and scores offline")
    args = parser.parse_args()
    if args.replay:
        result = results(args.output, read(args.output / "manifest.json"), live=False)
        if result != read(args.output / "outcomes.json"):
            raise ValueError("Replayed outcomes differ")
    else:
        result = run(args.output.resolve(), args.target)
    print(json.dumps(result, indent=2))
