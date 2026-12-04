"""Verify the December 1 freeze, optionally replaying both publications offline."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[2]


def block_sockets(event, args):
    if event.startswith("socket."):
        raise PermissionError(f"Offline verification blocked {event}")


def run_script(script, *args):
    previous = sys.argv
    try:
        sys.argv = [str(script), *map(str, args)]
        runpy.run_path(str(script), run_name="__main__")
    finally:
        sys.argv = previous


def verify_freeze():
    for line in (HERE / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        expected, name = line.split("  ", 1)
        if sha256((HERE / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Frozen file differs: {name}")
    run_script(HERE / "panel/start.py", "--engine", ENGINE)


def replay(root):
    # Each archive has already been checked against the committed outer digest.
    with ZipFile(HERE / "evidence/kev.zip") as pilot:
        pilot.extractall(root / "kev")
    run_script(HERE / "kev/replay.py", root / "kev")

    with ZipFile(HERE / "evidence/records.zip") as records:
        records.extractall(root / "panel")
    output = root / "export"
    run_script(HERE / "panel/panel_export.py", root / "panel", output, "--final")
    with ZipFile(HERE / "evidence/scored-panel.zip") as scored:
        index = scored.read("export/checksums.json")
    expected = json.loads(index)["files"]
    if (output / "checksums.json").read_bytes() != index:
        raise ValueError("Rebuilt export index differs from the publication")
    if {path.name for path in output.iterdir()} != {*expected, "checksums.json"}:
        raise ValueError("Rebuilt export file list differs from the publication")
    for name, digest in expected.items():
        if sha256((output / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Rebuilt export differs: {name}")
    print("All six panel exports match the publication. Kev replayed all three choices.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="rebuild both results in a temporary directory")
    args = parser.parse_args()
    if not __debug__:
        parser.error("The frozen starter requires Python assertions. Omit -O and -OO.")
    sys.addaudithook(block_sockets)
    verify_freeze()
    if args.replay:
        with TemporaryDirectory(prefix="c4-dec1-") as temporary:
            replay(Path(temporary))


if __name__ == "__main__":
    main()
