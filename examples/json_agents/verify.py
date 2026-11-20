"""Run Nagini on the C4 projection and nine-cell transfer arithmetic."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
C4 = HERE.parent / "c4"
sys.path.insert(0, str(C4))
from backend import contracted_source


# This proof-only client of the runtime function checks both ends of a transfer.
# Its other seven cells, and all nine cells on a pass, are unchanged by cell_after.
CONSERVATION = """
def check_endpoint_sum(source: int, dest: int, at_source: int, at_dest: int) -> None:
    Requires(0 <= source < 9 and 0 <= dest < 9 and source != dest)
    Requires(at_source > 0 and at_dest >= 0)
    outgoing = cell_after(at_source, source, source, dest)
    incoming = cell_after(at_dest, dest, source, dest)
    assert outgoing + incoming == at_source + at_dest
"""


def mutate_once(source: str, original: str, replacement: str) -> str:
    if source.count(original) != 1:
        raise ValueError(f"Expected exactly one control mutation site: {original!r}")
    return source.replace(original, replacement)


def verify(cache: Path, output: Path) -> bool:
    output = output.resolve()
    sources = {"projection": C4 / "projection.py", "cells": HERE / "kernel.py"}
    projection, cells = (contracted_source(path.read_text(encoding="utf-8"))
                         for path in sources.values())
    cells += CONSERVATION
    probes = {
        "projection": (projection, None),
        "wrong_half": (mutate_once(projection, "        return first\n", "        return second\n"),
                       "Postcondition of project might not hold"),
        "cells": (cells, None),
        "wrong_cell": (mutate_once(cells, "    if index == dest:\n", "    if index != dest:\n"),
                       "Postcondition of cell_after might not hold"),
    }
    toolchain = cache.resolve() / "c4"
    nagini = toolchain / "nagini/Scripts/nagini.exe"
    java = toolchain / "java/jdk-21.0.9+10-jre"
    env = {**os.environ, "JAVA_HOME": str(java), "PYTHONDONTWRITEBYTECODE": "1"}
    checks = {}
    for name, (source, diagnostic) in probes.items():
        directory = output / name
        directory.mkdir(parents=True, exist_ok=True)
        specimen = directory / "checked.py"
        specimen.write_text(source, encoding="utf-8", newline="\n")
        command = [str(nagini), str(specimen)]
        result = subprocess.run(command, cwd=directory, env=env, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=240)
        log = result.stdout + result.stderr
        if diagnostic is None:
            passed = result.returncode == 0 and "Verification successful" in log
        else:
            passed = result.returncode == 1 and diagnostic in log
        checks[name] = {"command": command, "exit": result.returncode, "passed": passed,
                        "source_sha256": hashlib.sha256(specimen.read_bytes()).hexdigest(),
                        "output": log}
        print(f"{name}: {'PASS' if passed else 'FAIL'} (verifier exit {result.returncode})", flush=True)

    success = all(check["passed"] for check in checks.values())
    receipt = {"success": success, "checks": checks, "runtime_sha256": {
        name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in sources.items()
    }}
    (output / "verify.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return success


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", required=True, type=Path, help="Study cache with the c4 toolchain")
    parser.add_argument("--output", required=True, type=Path, help="Directory for specimens and receipt")
    args = parser.parse_args()
    raise SystemExit(0 if verify(args.cache, args.output) else 1)
