"""Small common comparison client. Import a candidate directly to author a new workflow."""

from __future__ import annotations

import argparse
import importlib
import json
from pathlib import Path

from .domain import settings
from .jev import JevChoice
from .providers import LocalOllama, scripted

CANDIDATES = ("scripted", "objects", "recipes")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", choices=CANDIDATES)
    parser.add_argument("case", choices=("C2", "C4"))
    parser.add_argument("--config", type=Path, help="baseline settings as JSON")
    providers = parser.add_mutually_exclusive_group()
    providers.add_argument("--ollama", metavar="LOCAL_MODEL", help="use an already-installed local model")
    providers.add_argument("--jev", metavar="MODEL", help="use TypeSafe Jev Choice with candidate B")
    parser.add_argument("--selection", choices=("argmax", "sample"), help="Jev action policy (default: argmax)")
    parser.add_argument("--model-seed", type=int, default=61101)
    parser.add_argument("--output", type=Path, help="write full trace to a new file")
    args = parser.parse_args(argv)
    if args.output and args.output.exists():
        parser.error("choose a new output file")
    cfg = json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
    resolved = settings(args.case, cfg)
    if args.selection and not args.jev:
        parser.error("--selection requires --jev")
    if args.jev and args.candidate != "objects":
        parser.error("the Jev adapter supports candidate B (objects)")
    if args.jev:
        try:
            provider = JevChoice(args.jev, selection=args.selection or "argmax", seed=args.model_seed)
        except ValueError as exc:
            parser.error(str(exc))
    elif args.ollama:
        provider = LocalOllama(args.ollama, args.model_seed)
    else:
        provider = scripted
    binding = provider.identity() if args.ollama or args.jev else {"provider": "scripted"}
    package = importlib.import_module(f"framework_lab.{args.candidate}")
    trace = package.run(args.case, provider, cfg)
    record = {"version": 1, "candidate": args.candidate, "case": args.case,
              "settings": resolved, "binding": binding, **trace}
    if args.ollama or args.jev:
        record["wire"] = provider.wire
    if args.output:
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(record, stream, indent=2, allow_nan=False)
            stream.write("\n")
    rows = record["decisions"]
    print(json.dumps({"candidate": args.candidate, "case": args.case, "decisions": len(rows),
                      "attempts": sum(len(r["attempts"]) for r in rows),
                      "statuses": [r["status"] for r in rows],
                      "result": record["result"]}, allow_nan=False))
    return 0 if all(r["status"] == "accepted" for r in rows) else 2


if __name__ == "__main__":
    raise SystemExit(main())
