"""Python C4 actions and a verification entry point for the running channel projection."""

import argparse
import ast
import hashlib
import json
import os
import subprocess
from pathlib import Path

from core import command

__all__ = ["LABEL", "command"]
LABEL = "nagini"
HERE = Path(__file__).resolve().parent


def contracted_source(source: str) -> str:
    """Use the runtime function bodies, translating only their contract docstrings."""
    lines = source.splitlines()
    for node in reversed(ast.parse(source).body):
        if isinstance(node, ast.FunctionDef):
            doc = node.body[0]
            clauses = []
            for line in ast.get_docstring(node).splitlines():
                kind, expression = line.split(": ", 1)
                operator = {"pre": "Requires", "post": "Ensures"}[kind]
                clauses.append("    " + operator + "(" + expression.replace("__return__", "Result()") + ")")
            lines[doc.lineno - 1:doc.end_lineno] = clauses
    return "from nagini_contracts.contracts import Requires, Ensures, Result\n" + "\n".join(lines) + "\n"


def verify(cache: Path, output: Path) -> bool:
    runtime = HERE / "projection.py"
    checked = contracted_source(runtime.read_text(encoding="utf-8"))
    original = "        return first\n"
    if checked.count(original) != 1:
        raise ValueError("Expected one first-half return in projection.py")
    probes = {
        "original": (checked, None),
        "swapped_half": (checked.replace(original, "        return second\n"), "Postcondition of project might not hold"),
    }
    toolchain = cache.resolve() / "c4"
    nagini = toolchain / "nagini/Scripts/nagini.exe"
    java = toolchain / "java/jdk-21.0.9+10-jre"
    env = {**os.environ, "JAVA_HOME": str(java), "PYTHONDONTWRITEBYTECODE": "1"}
    checks = {}
    for name, (source, diagnostic) in probes.items():
        directory = output.resolve() / name
        directory.mkdir(parents=True, exist_ok=True)
        specimen = directory / "checked.py"
        specimen.write_text(source, encoding="utf-8")
        args = [str(nagini), str(specimen)]
        result = subprocess.run(args, cwd=directory, env=env, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=240)
        log = result.stdout + result.stderr
        passed = (result.returncode == 0 and "Verification successful" in log if diagnostic is None
                  else result.returncode == 1 and diagnostic in log)
        checks[name] = {"command": args, "source_sha256": hashlib.sha256(specimen.read_bytes()).hexdigest(),
                        "exit": result.returncode, "passed": passed, "output": log}
    success = all(check["passed"] for check in checks.values())
    receipt = {"backend": LABEL, "success": success, "checks": checks,
               "runtime_sha256": hashlib.sha256(runtime.read_bytes()).hexdigest()}
    (output / "verify.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return success


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["verify"])
    parser.add_argument("--cache", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    options = parser.parse_args()
    raise SystemExit(0 if verify(options.cache, options.output) else 1)
