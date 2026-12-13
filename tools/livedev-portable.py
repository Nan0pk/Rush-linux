#!/usr/bin/env python3
"""Plan from a fresh checkout or collect a testOS USB without host state."""

import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from rush_path_safety import is_regular_file  # noqa: E402

CONTRACT = ("run-intent.json", "plan.json", "bench-list.toml")
MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024


def run(*args):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Unsafe results directory or partition. Refusing links.")
    return path


def read(path):
    if not is_regular_file(path):
        raise ValueError("Expected a regular file on the testOS partition.")
    with path.open("rb") as src:
        data = src.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError("Oversized USB file.")
    return data


def segment(name):
    if (not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.+-]{0,159}", name)
            or name.endswith(".") or PureWindowsPath(name).is_reserved()):
        raise ValueError("Unsafe USB name.")
    return name


def match(usb, intent, folder):
    results = directory(usb / "testos-results")
    candidates = [results / segment(folder)] if folder else results.iterdir()
    matches = []
    for i, path in enumerate(candidates):
        if i >= 256:
            raise ValueError("Too many runs. Select one with --run-folder.")
        if not (directory(path) / "run-intent.json").exists():
            continue
        if read(path / "run-intent.json") == intent:
            matches.append(path)
    if not matches:
        raise ValueError("No result matches the prepared intent. Preserve the USB.")
    if len(matches) != 1:
        raise ValueError("Multiple matching runs. Select one with --run-folder.")
    return matches[0]


def snapshot(source, dest, contract):
    total = 0
    names = set()
    for path in source.iterdir():
        name = segment(path.name)
        if (len(names) >= 512 or name.lower() in names
                or name.lower() in {"hardware-inventory.json", "expected.json"}
                or not (name.endswith(".json") or name in {"source-sha.txt", "bench-list.toml"})):
            raise ValueError("Unexpected or duplicate USB evidence file.")
        names.add(name.lower())
        data = read(path)
        total += len(data)
        if total > MAX_TOTAL:
            raise ValueError("Oversized result set.")
        with (dest / name).open("xb") as out:
            out.write(data)
    for name, data in contract.items():
        if (dest / name).read_bytes() != data:
            raise ValueError(f"Returned {name} differs from USB preparation.")


def recover(usb, output, folder=None, expect=None):
    # The mount itself can be a Windows partition access path. Never follow
    # reparse points or symlinks below that operator-selected root.
    contract = {name: read(usb / name) for name in CONTRACT}
    raw = contract["run-intent.json"]
    digest = hashlib.sha256(raw).hexdigest()
    if expect and digest != expect:
        raise ValueError("USB intent differs from the saved preparation digest.")
    intent = json.loads(raw)
    if not isinstance(intent, dict) or intent.get("dry_run") is not False:
        raise ValueError("Missing physical run intent.")
    if not intent.get("run_id") or not intent.get("checkpoint_nonce"):
        raise ValueError("Missing run identity.")
    for name, field in (("plan.json", "plan_sha256"), ("bench-list.toml", "benchmark_catalog_sha256")):
        if hashlib.sha256(contract[name]).hexdigest() != intent.get(field):
            raise ValueError(f"Prepared {name} does not match the intent.")
    source = match(usb, raw, folder)
    if output.resolve().is_relative_to(usb.resolve()):
        raise ValueError("Choose a local output directory outside the USB.")
    with tempfile.TemporaryDirectory(prefix="rush-read-") as temp:
        stage = Path(temp)
        snapshot(source, stage, contract)
        run("tools/validate-testos-evidence.py", "--run-dir", stage, "--strict")
        manifest = json.loads((stage / "manifest.json").read_bytes())
        counts = {key: len(manifest[key]) for key in ("passed", "failed", "skipped")}
        output.mkdir(parents=True, exist_ok=True)
        target = Path(tempfile.mkdtemp(prefix="Rush-results-", dir=output))
        partial = target / "results.partial"
        with zipfile.ZipFile(partial, "x", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(stage.iterdir()):
                archive.write(path, path.name)
        result = target / "results.zip"
        partial.rename(result)
    print("Validation passed. Benchmark counts", counts)
    print("Intent SHA-256", digest)
    if not expect:
        print("USB consistency only. No independent preparation digest supplied.")
    print("Review locally before sharing. No upload.", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recover", type=Path, help="mounted testOS partition root")
    parser.add_argument("--expect", help="independently saved preparation SHA-256")
    parser.add_argument("--run-folder", help="one folder name under testos-results")
    parser.add_argument("--output", type=Path, default=Path.home() / "Rush-Reports")
    args = parser.parse_args()
    if args.recover:
        if args.expect is not None and not re.fullmatch("[a-f0-9]{64}", args.expect):
            parser.error("--expect needs the full lowercase SHA-256")
        recover(args.recover.absolute(), args.output.absolute(), args.run_folder, args.expect)
    elif args.expect is not None or args.run_folder is not None:
        parser.error("Use --recover with --expect or --run-folder")
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        target = Path(tempfile.mkdtemp(prefix="Rush-preview-", dir=args.output.absolute()))
        run("tools/collect-hardware-inventory.py", "--output", target / "hardware-inventory.json")
        pending = target / "pending-hardware.json"
        run("tools/rush-autopilot", "plan", "--dry-run", "--baseline-only",
            "--output", target / "plan.json", "--pending-hardware", pending)
        plan = json.loads((target / "plan.json").read_bytes())
        print("Detected hardware class", plan["hardware_slot"])
        gates = json.loads(pending.read_bytes())
        print("Unverified hardware gates in repository milestones", len(gates))
        for gate in gates:
            print(f"  [{gate['requires_slot']}] {gate['criterion']}")
        print("Local inventory and preview only. No benchmarks or uploads.", target)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError, KeyError, TypeError, RecursionError) as exc:
        sys.exit(f"Portable LiveDev stopped. {exc}")
