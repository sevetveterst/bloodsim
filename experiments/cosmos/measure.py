"""Measure a standalone Blood T-66 run. No solver code or reference input is used by Blood."""
import argparse
import filecmp
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument("mode", choices=["prefix", "smoke", "full"])
parser.add_argument("output", type=Path)
parser.add_argument("--serial", action="store_true", help="use deterministic inline tasks")
parser.add_argument("--reference", type=Path, help="directory with independent C++ results")
args = parser.parse_args()
exe = Path(__file__).resolve().with_name("cosmos")
cmd = [str(exe), args.mode, str(args.output)] + (["serial"] if args.serial else [])
if args.output.exists():
    parser.error("Choose a new output directory")
with tempfile.TemporaryFile() as stream:
    start = time.monotonic()
    pid = os.posix_spawn(str(exe), cmd, os.environ,
                         file_actions=[(os.POSIX_SPAWN_DUP2, stream.fileno(), 1)])
    _, status, usage = os.wait4(pid, 0)
    wall = time.monotonic() - start
    stream.seek(0)
    log = stream.read().decode()
print(log, end="")
if args.output.is_dir():
    (args.output / "run.log").write_text(log)
code = os.waitstatus_to_exitcode(status)
if code != (3 if args.mode == "smoke" else 0):
    raise SystemExit(f"Unexpected exit status {code}")
files = sorted(p.name for p in args.output.iterdir() if p.name != "run.log")
checks = {"prefix": "", "smoke": "L1=true L2=true L3=false L4=true",
          "full": "L1=true L2=true L3=true L4=true"}
if checks[args.mode] not in log or len(files) != {"prefix":2,"smoke":19,"full":67}[args.mode]:
    raise SystemExit("Unexpected output or acceptance status. Inspect run.log.")
manifest = json.loads(exe.with_name("reference.json").read_text())[args.mode]
hashes = {f: hashlib.sha256((args.output/f).read_bytes()).hexdigest() for f in files}
different = None
if args.reference:
    different = [f for f in files if not filecmp.cmp(args.output/f, args.reference/f, shallow=False)]
data = dict(mode=args.mode, serial=args.serial, exit_code=code, wall_s=wall, cpu_s=usage.ru_utime+usage.ru_stime,
            rss_mib=usage.ru_maxrss/(1048576 if sys.platform=="darwin" else 1024),
            files=len(files), matches_manifest=hashes == manifest, differing_files=different, acceptance=checks[args.mode])
print(json.dumps(data))
(args.output / "metrics.json").write_text(json.dumps(data, indent=2)+"\n")
if different or hashes != manifest:
    raise SystemExit("Reference mismatch")
