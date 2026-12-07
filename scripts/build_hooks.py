"""Build the shipped hook programs with the pinned Go toolchain."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


TARGETS = [(system, arch) for system in ("windows", "darwin", "linux") for arch in ("amd64", "arm64")]
PROGRAMS = [f"output-style-nudge-{system}-{arch}" + (".exe" if system == "windows" else "")
            for system, arch in TARGETS]


def source_hash(source):
    digest = hashlib.sha256()
    for path in sorted(source.rglob("*"), key=lambda path: path.relative_to(source).as_posix()):
        if path.is_file() and not path.name.endswith("_test.go"):
            digest.update(path.relative_to(source).as_posix().encode("utf-8") + b"\0")
            digest.update(path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()


def build(root, check):
    source = root / "hooks" / "src"
    toolchain = re.search(r"^toolchain (\S+)$", (source / "go.mod").read_text(encoding="utf-8"), re.MULTILINE)[1]
    go = os.environ.get("GO", "go")
    env = {**os.environ, "CGO_ENABLED": "0", "GOTOOLCHAIN": "local", "GOFLAGS": "", "GOEXPERIMENT": "",
           "GOAMD64": "v1", "GOARM64": "v8.0"}
    version = subprocess.run([go, "version"], env=env, capture_output=True, text=True, check=True).stdout.split()[2]
    if version != toolchain:
        print(f"error: Go version is {version}; required {toolchain}")
        return 1
    shipped = root / "hooks" / "bin"
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) if check else shipped
        output.mkdir(parents=True, exist_ok=True)
        for (system, arch), name in zip(TARGETS, PROGRAMS):
            subprocess.run(
                [go, "build", "-trimpath", "-buildvcs=false", "-ldflags=-s -w -buildid=", "-o", str(output / name), "."],
                cwd=source, env={**env, "GOOS": system, "GOARCH": arch}, check=True,
            )
        if check:
            differences = []
            for name in PROGRAMS:
                path = shipped / name
                if not path.is_file():
                    differences.append(f"missing {name}")
                elif path.read_bytes() != (output / name).read_bytes():
                    differences.append(f"differing {name}")
            if shipped.exists():
                differences.extend(f"extra {path.name}" for path in sorted(shipped.iterdir())
                                   if path.name not in {*PROGRAMS, "build.json"})
            for difference in differences:
                print(difference)
            if differences:
                return 1
            print("Hook programs match the source")
        else:
            manifest = {"go_version": version, "source_sha256": source_hash(source),
                        "programs": {name: hashlib.sha256((output / name).read_bytes()).hexdigest() for name in PROGRAMS}}
            (output / "build.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            print("Built six hook programs and hooks/bin/build.json")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        raise SystemExit(build(Path(__file__).resolve().parents[1], args.check))
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"error: {error}")
        raise SystemExit(1)
