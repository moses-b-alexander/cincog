"""Verify the frozen p01 inputs; supply --output to start a fresh local run."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
ENGINE = Path(r"C:\Users\rudig\.codex\worktrees\c4-halves-011\cincog")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--engine",type=Path,default=ENGINE)
    args = parser.parse_args()
    protocol = json.loads((HERE/"protocol.json").read_bytes())
    support = protocol["support_sha256"]
    for name, expected in (protocol["sha256"] | support).items():
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest() == expected, name
    bindings = json.loads((HERE/"bindings.json").read_bytes())
    assert len(bindings) == len({v["served"] for v in bindings.values()}) == 47
    runner = HERE/"run_panel.py"
    adapter = args.engine/"prototypes/framework_lab/framework_lab"
    assert hashlib.sha256((args.engine/"examples/c4/run_panel.py").read_bytes()).hexdigest() == protocol["baseline_runner_sha256"]
    for path in (adapter/"ollama_decision.py",adapter/"choices.py"):
        assert path.read_bytes() == (HERE/path.name).read_bytes(), path
    if args.output is None:
        print("Verified frozen protocol, 47 aliases, and collector source. No model calls.")
        return
    import wandb
    if wandb.__version__ != "0.28.2":
        raise RuntimeError("Use the prior offline tracker SDK, wandb 0.28.2.")
    os.environ["CINCOG_PANEL_ENGINE"] = str(args.engine.resolve())
    mod = importlib.util.spec_from_file_location("panel_runner",runner)
    panel = importlib.util.module_from_spec(mod)
    mod.loader.exec_module(panel)
    assert not panel.ps()["models"] and panel.value(panel.request("/api/version"))["version"] == protocol["ollama_version"]
    installed = {m["name"]:m["digest"] for m in panel.value(panel.request("/api/tags"))["models"]}
    for k,b in bindings.items():
        assert installed.get(k) == b["checkpoint_digest"] and installed.get(b["served"]) == b["served_digest"], k
    out = args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    (out/"inputs").mkdir()
    for name in protocol["sha256"]:
        shutil.copyfile(HERE/name,out/"inputs"/name)
    (out/"provenance").mkdir()
    for name in support:
        target = out/name if name == "read_tracker.py" else out/"provenance"/name
        shutil.copyfile(HERE/name,target)
    manifest = {k:v for k,v in protocol.items() if k != "support_sha256"}
    panel.save(out/"manifest.json",dict(manifest,execution=out.name,started_utc=panel.now()))
    os.environ["WANDB_MODE"] = "offline"
    os.environ["WANDB_TAGS"] = "publication,missing-letters-p01,verified-aliases,scheduled-cooldowns"
    panel.collect(out,out/"inputs")


if __name__ == "__main__":
    main()
