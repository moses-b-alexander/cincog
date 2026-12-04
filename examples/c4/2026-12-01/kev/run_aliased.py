"""Repeat the November 28 Kev trial using the frozen scoring code and the verified p01 alias."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile


ROOT = Path(r"C:\Users\rudig\Documents\py\cincog")
OLD = ROOT / "runs/c4/2026-11-28-p01/kev-q8-eight-halves-baseball_old"
OUT = Path(r"D:\cincog\runs\c4\2026-12-01-p01\kev-q8-eight-halves-baseball")
WHEEL = ROOT / "release/v0.1.1/qualified/dist/reproduce/wheel/cincog_framework_lab-0.1.0-py3-none-any.whl"
STORE = Path(r"D:\Ollama\models")
SOURCE_HASH = "b05fc6eb1efa4d2a21d2d65213c7513517c23f5e4942db7720a37a76ef4b7f06"
ARMS = ("whole", "first", "last")
COLUMNS = ["condition", "clue", "guess", "correct", "target_probability", "compatible_mass"]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def setup():
    check(digest(WHEEL) == "09883a0a5e29a5e6ecf386ec0cf512e08783601368195c0009b0d208e02b344c", "Qualified wheel changed")
    sys.path[:0] = [str(WHEEL), str(ROOT / "src")]
    check(digest(OLD / "known_halves.py") == SOURCE_HASH, "Historical runner changed")
    archive = ROOT / "runs/c4/_archive/pre-publication-2026-11-30/pilot-nov28-with-tracker.zip"
    check(digest(archive) == "b5eaba65551bc75562e3ac9a024d070d697cb0535854c13d519fa9683e36eda7", "Pilot archive changed")
    with ZipFile(archive) as z:
        check(len(z.namelist()) == 19 and all((OLD / Path(n).relative_to("kev-q8-eight-halves-baseball")).read_bytes() == z.read(n)
              for n in z.namelist()), "Historical pilot differs from its archive")
    old = read(OLD / "manifest.json")
    pilot = module("frozen_known_halves", OLD / "known_halves.py")
    check(pilot.results(OLD, old, False) == read(OLD / "outcomes.json"), "Historical offline replay failed")
    binding = read(ROOT / "runs/c4/protocols/missing-letters-p01/bindings.json")[old["model"]]
    check(binding["served_digest"] == binding["checkpoint_digest"] == old["model_digest"], "Alias is not an exact copy")
    pilot.MODEL = binding["served"]
    expected = []
    for arm in ARMS:
        raw = (OLD / f"{arm}.request.json").read_bytes()
        old_field = json.dumps(old["model"]).encode()
        check(raw.count(old_field) == 1, "Ambiguous model substitution")
        expected.append(raw.replace(old_field, json.dumps(pilot.MODEL).encode(), 1))
    return pilot, old, binding, expected


def verify(pilot, old, expected):
    manifest = read(OUT / "manifest.json")
    result = read(OUT / "outcomes.json")
    check(3 == result["metrics"]["admitted"] and pilot.results(OUT, manifest, False) == result, "Fresh offline replay failed")
    changes = {}
    for arm, raw in zip(ARMS, expected):
        check((OUT / f"{arm}.request.json").read_bytes() == raw, f"{arm} request drift")
        before = read(OLD / f"{arm}.receipt.json")["http"]
        after = read(OUT / f"{arm}.receipt.json")["http"]
        check(before["status"] == after["status"] == 200, f"{arm} missing reply")
        originals, current = [json.loads(x["response"])["answers"]["decision"]["probabilities"] for x in (before, after)]
        check(set(originals) == set(current) == set(old["ordered_bank"]), "Reply menu differs")
        changes[arm] = max(abs(current[w] - originals[w]) for w in current)
        resident, = read(OUT / f"{arm}.residency.json")["models"]
        check(resident["name"] == pilot.MODEL and resident["digest"] == old["model_digest"]
              and resident["context_length"] == 73728 and 0 <= resident["size"] - resident["size_vram"] < old["host_spill_limit_bytes"], "Wrong allocation")
    spool, = OUT.glob("wandb/offline-run-*/*.wandb")
    reader = module("pilot_tracker_reader", ROOT / "research_notes/C4 experiment tracking/check_wandb_boundaries.py")
    record = reader.inspect_spool(spool)
    event, = record["history"]
    run_id, = record["run_ids"]
    check(run_id != "s2ojukhw" and record["exit_codes"] == [0], "Wrong tracker identity or exit")
    check(all(event[k] == v for k, v in result["metrics"].items()), "Tracker metrics differ")
    table = spool.parent / "files" / event["decisions.path"]
    check(digest(table) == event["decisions.sha256"] and read(table) == {
        "columns": COLUMNS, "data": [[row[k] for k in COLUMNS] for row in result["decisions"]]
    }, "Tracker table differs")
    return {"old_run_id": "s2ojukhw", "new_run_id": run_id, "served_alias": pilot.MODEL,
            "request_count": 3, "options_per_request": 64, "request_differences": ["model"],
            "maximum_absolute_probability_change_by_arm": changes, "metrics": result["metrics"],
            "wandb_spool_sha256": digest(spool), "offline_replay": "passed"}


def collect(pilot, old, binding, expected):
    import wandb
    check(wandb.__version__ == "0.28.2", "Wrong tracking SDK")
    tags = {m["name"]:m["digest"] for m in pilot.api("/api/tags")["models"]}
    check(tags.get(old["model"]) == tags.get(pilot.MODEL) == old["model_digest"], "Live model identity mismatch")
    show = pilot.api("/api/show", {"model": pilot.MODEL})
    layer, = [Path(s[5:].strip().strip('"')) for s in show["modelfile"].splitlines() if s.startswith("FROM ")]
    check(layer.is_file() and layer.resolve().parent == (STORE / "blobs").resolve(), "Service did not resolve the D: model blob")
    name, tag = pilot.MODEL.split(":")
    manifests = STORE / "manifests-v2/ollama.com"
    check(digest(manifests / name / tag) == digest(manifests / "library/kev/0.8b-q8_0") == old["model_digest"], "D: manifest mismatch")
    check(show["parameters"] == old["settings"] and pilot.api("/api/version")["version"] == old["ollama_version"], "Serving settings drift")
    before = pilot.api("/api/ps")
    check(before == old["before"] == {"models": []}, "GPU must start empty")
    OUT.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(OLD / "known_halves.py", OUT / "known_halves.py")
    shutil.copyfile(Path(__file__), OUT / "run_aliased.py")
    manifest = dict(old, name=OUT.name, model=pilot.MODEL, canonical_model=old["model"], before=before,
                    original_run_id="s2ojukhw", old_tag="_old", model_store=str(STORE), model_blob=str(layer),
                    binding=binding, alias_wrapper_sha256=digest(Path(__file__)), created_utc=datetime.now(timezone.utc).isoformat())
    pilot.write_json(OUT / "manifest.json", manifest)
    request = pilot.local_request
    sent = []

    def guarded(path, body=None):
        if path == "/v1/systemone":
            check(len(sent) < 3 and json.dumps(body).encode() == expected[len(sent)], "Live request differs from the original")
            sent.append(ARMS[len(sent)])
        return request(path, body)

    pilot.local_request = guarded
    settings = wandb.Settings(mode="offline", console="off", disable_git=True, disable_code=True, save_code=False,
                              x_disable_machine_info=True, x_disable_meta=True, x_disable_stats=True,
                              x_save_requirements=False, x_disable_viewer=True, disable_job_creation=True, silent=True)
    try:
        with wandb.init(project="cincog", name=OUT.name, job_type="eight-halves", config={"model": pilot.MODEL},
                        dir=str(OUT), settings=settings) as tracker:
            result = pilot.results(OUT, manifest, True)
            pilot.write_json(OUT / "outcomes.json", result)
            table = wandb.Table(columns=COLUMNS, data=[[row[k] for k in COLUMNS] for row in result["decisions"]])
            tracker.log({**result["metrics"], "decisions": table})
    finally:
        residents = pilot.api("/api/ps")["models"]
        if sent and len(residents) == 1 and residents[0]["name"] == pilot.MODEL and residents[0]["digest"] == old["model_digest"]:
            pilot.api("/api/generate", {"model": pilot.MODEL, "keep_alive": 0, "stream": False})
    check(sent == list(ARMS) and not pilot.api("/api/ps")["models"], "Incomplete collection or release")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    os.environ.update(WANDB_MODE="offline", WANDB_ERROR_REPORTING="false")
    pilot, old, binding, expected = setup()
    if not args.replay:
        collect(pilot, old, binding, expected)
    report = verify(pilot, old, expected)
    if not args.replay:
        pilot.write_json(OUT / "verification.json", report)
    print(json.dumps(report, indent=2))
