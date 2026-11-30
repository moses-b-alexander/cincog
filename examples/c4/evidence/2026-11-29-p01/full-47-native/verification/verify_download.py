"""Unpack the published experiment, verify each member, then reproduce it without sockets."""

from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from zipfile import ZipFile


def main():
    export = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(prefix="c4-p01-reproduction-") as temporary:
        root = Path(temporary)
        source = root / "source"
        with ZipFile(export / "records.zip") as archive:
            names = archive.namelist()
            expected = dict(line.split("  ", 1)[::-1] for line in archive.read("SHA256SUMS.txt").decode().splitlines())
            if len(set(names)) != len(names) or set(names) != {*expected, "SHA256SUMS.txt"}:
                raise ValueError("Integrity index differs from archive members")
            for name, checksum in expected.items():
                if sha256(archive.read(name)).hexdigest() != checksum:
                    raise ValueError(f"Checksum failed for {name}")
                if not (source / name).resolve().is_relative_to(source.resolve()):
                    raise ValueError(f"Unsafe archive member {name}")
            archive.extractall(source)
        wrapper = (
            "import sys,runpy; "
            "sys.addaudithook(lambda event,args: "
            "(_ for _ in ()).throw(PermissionError(event)) if event.startswith('socket.') else None); "
            "sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')"
        )
        subprocess.run([sys.executable, "-I", "-B", "-c", wrapper, "panel_export.py", ".", "../result", "--final"],
                       cwd=source, env=dict(os.environ, PYTHONNOUSERSITE="1"), check=True)
        rebuilt = root / "result"
        if {p.name for p in rebuilt.iterdir()} != {p.name for p in export.iterdir()}:
            raise ValueError("Independent build produced a different file list")
        for p in export.iterdir():
            if (rebuilt / p.name).read_bytes() != p.read_bytes():
                raise ValueError(f"Independent build differs for {p.name}")
        print(f"Verified {len(names)} archive members and {len(list(export.iterdir()))} byte-identical outputs with sockets blocked.")


if __name__ == "__main__":
    main()
