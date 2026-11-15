"""Local fixture execution and immutable saved-trace rescoring."""
import argparse
import json
from pathlib import Path
import signal
import threading
from uuid import uuid4



def main():
    parser = argparse.ArgumentParser(description="Cincog phase experiments: local plans, agents and evidence")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run-c2")
    run.add_argument("--fixture", type=Path)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--qb-strategy", choices=("cue", "always_short"), default="cue")
    run.add_argument("--identity", action="store_true", help="Use identity in both conditions")
    rescore = commands.add_parser("rescore")
    rescore.add_argument("directory", type=Path)
    rescore.add_argument("--evaluator", choices=("yards_by_side", "positive_play"), default="positive_play")
    propose = commands.add_parser("propose", help="Translate plaintext to a validated plan using local Ollama")
    source = propose.add_mutually_exclusive_group(required=True)
    source.add_argument("--text")
    source.add_argument("--prompt-file", type=Path)
    propose.add_argument("--base", type=Path)
    propose.add_argument("--output", type=Path, required=True)
    propose.add_argument("--author-model", help="Override only the local model that authors the plan")
    validate = commands.add_parser("validate", help="Preview a saved plan without model calls")
    validate.add_argument("plan", type=Path)
    execute = commands.add_parser("execute", help="Execute a saved plan with all participants using Ollama")
    execute.add_argument("plan", type=Path)
    execute.add_argument("--output", type=Path, required=True)
    execute.add_argument("--cancel-file", type=Path)
    freeze = commands.add_parser("freeze", help="Validate a hand-edited plan and give it a new content identity")
    freeze.add_argument("plan", type=Path)
    freeze.add_argument("--output", type=Path, required=True)
    track = commands.add_parser("track", help="Open a local browser tracker over saved and running batches")
    track.add_argument("--root", type=Path, default=Path("runs"))
    track.add_argument("--port", type=int, default=8765)
    track.add_argument("--float-precision", type=int, default=3, help="UI decimal places (0..12); exact exports are unchanged")
    args = parser.parse_args()
    try:
        if args.command == "track":
            from .tracker import serve
            serve(args.root, port=args.port, float_precision=args.float_precision)
        elif args.command == "run-c2":
            from .c2 import compare_fixture
            result = compare_fixture(args.fixture, qb_strategy=args.qb_strategy, mask=not args.identity)
            path = result.export(args.output)
            print(json.dumps({"output": str(path), **result.summary()}, indent=2))
        elif args.command == "rescore":
            from .c2 import rescore_export
            path = rescore_export(args.directory, evaluator=args.evaluator)
            result = json.loads(path.read_text(encoding="utf-8"))
            print(json.dumps({"assessment": str(path), "difference": result["difference"], "actors_rerun": False}, indent=2))
        elif args.command == "propose":
            from .authoring import propose_plan, plan_preview
            from .batch import write_json
            if args.output.exists():
                raise FileExistsError("Choose a new plan output path")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            prompt = args.text if args.text is not None else args.prompt_file.read_text(encoding="utf-8")
            base = json.loads(args.base.read_text(encoding="utf-8")) if args.base else None
            from .ollama import OllamaClient, OllamaConfig
            author = OllamaClient(OllamaConfig(model=args.author_model, num_ctx=8192, num_predict=1536, temperature=0)) if args.author_model else None
            evidence = args.output.with_name(args.output.stem + ".author-" + uuid4().hex[:8] + ".jsonl")
            print(json.dumps({"authoring_events": str(evidence.resolve())}), flush=True)
            with evidence.open("x", encoding="utf-8") as stream:
                def record(event):
                    stream.write(json.dumps(event) + "\n")
                    stream.flush()
                document = propose_plan(prompt, base=base, client=author, recorder=record)
            write_json(args.output, document)
            print(json.dumps({"plan": str(args.output.resolve()), "unresolved": document["unresolved"],
                              "preview": plan_preview(document) if not document["unresolved"] else None}, indent=2))
        elif args.command == "validate":
            from .authoring import plan_preview
            print(json.dumps(plan_preview(json.loads(args.plan.read_text(encoding="utf-8"))), indent=2))
        elif args.command == "freeze":
            from .authoring import freeze_plan, plan_preview
            from .batch import write_json
            if args.output.exists():
                raise FileExistsError("Choose a new frozen-plan output path")
            document = freeze_plan(json.loads(args.plan.read_text(encoding="utf-8")))
            args.output.parent.mkdir(parents=True, exist_ok=True)
            write_json(args.output, document)
            print(json.dumps(plan_preview(document), indent=2))
        elif args.command == "execute":
            from .authoring import execute_plan
            stop = threading.Event()
            class Cancellation:
                def is_set(self):
                    return stop.is_set() or (args.cancel_file is not None and args.cancel_file.exists())
            signal.signal(signal.SIGINT, lambda *_: stop.set())
            def progress(item):
                print(json.dumps({k: item.get(k) for k in ("experiment", "replica", "status", "completed_cycles", "policy_calls", "model_requests", "error")}), flush=True)
            result = execute_plan(json.loads(args.plan.read_text(encoding="utf-8")), output=args.output,
                                  cancel=Cancellation(), progress=progress)
            print(json.dumps({"output": str(result.directory), "status": result.summary["status"], "counts": result.summary["counts"]}), flush=True)
            if result.summary["counts"]["failed"]:
                return 1
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"cincog: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
