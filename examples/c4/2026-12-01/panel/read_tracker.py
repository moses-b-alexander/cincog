"""Cross-check all three study summaries against the one offline publication run."""

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path

import wandb
from wandb.proto import wandb_internal_pb2
from wandb.sdk.internal.datastore import DataStore


def selected_values(entries):
    values = {}
    for entry in entries:
        key = entry.key or ".".join(entry.nested_key)
        if key and not key.startswith("_") and entry.value_json:
            values[key] = json.loads(entry.value_json)
    return values


def inspect(root, manifest):
    spool, = root.glob("wandb/offline-run-*/*.wandb")
    expected = [dict(study=p.parent.name, **json.loads(p.read_bytes()))
                for p in sorted((root/"studies").glob("*/summary.json"))]
    run_info, history, exits = [], [], []
    with closing(DataStore()) as store:
        store.open_for_scan(str(spool))
        while (data := store.scan_data()) is not None:
            record = wandb_internal_pb2.Record.FromString(data)
            kind = record.WhichOneof("record_type")
            if kind == "run":
                r = record.run
                run_info.append({"id": r.run_id, "name": r.display_name, "project": r.project,
                                 "experiment_type": r.job_type, "config": selected_values(r.config.update), "tags":list(r.tags)})
            elif kind == "history":
                history.append(selected_values(record.history.item))
            elif kind == "exit":
                exits.append(record.exit.exit_code)
    info, = run_info
    if (len(expected) != 3 or history != expected or exits != [0] or info["project"] != "cincog"
            or info["id"] != manifest["execution"] or info["experiment_type"] != "full-panel"
            or "publication" not in info["tags"] or info["config"] != {"roster_sha256": manifest["sha256"]["roster.json"]}):
        raise ValueError("Tracker identity or history differs from the full-run ledger")
    return dict(info, terminal_log=expected, history_records=len(history),
                exit_code=exits[0], spool_sha256=sha256(spool.read_bytes()).hexdigest())


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / "manifest.json").read_bytes())
    report = inspect(root, manifest)
    output = dict(mode="offline", sdk_version=wandb.__version__, run=report)
    (root / "wandb-readable.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print("Verified one W&B run and three study summaries", report["id"])
