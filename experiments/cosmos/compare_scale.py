"""Read macOS time -lp logs and verify all fixed-seed scaling projections."""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

root = Path(sys.argv[1])


def metrics(name):
    text = (root / f"{name}.log").read_text()
    def read(pattern):
        return float(re.search(pattern, text, re.M)[1])
    cpu = read(r"^user ([\d.]+)") + read(r"^sys ([\d.]+)")
    wall = read(r"^real ([\d.]+)")
    return dict(evolve_s=read(r"L1=true evolve_ns=(\d+)") / 1e9,
                process_s=wall, process_cpu_s=cpu, mean_cores=cpu / wall,
                peak_rss_mib=read(r"(\d+) +maximum resident set size") / 2**20)


def compare(left, right):
    different = []
    fractions = []
    hashes = [hashlib.sha256(), hashlib.sha256()]
    for i in range(9):
        name = f"M_{i:03}.bin"
        a, b = [(root / run / name).read_bytes() for run in (left, right)]
        hashes[0].update(a)
        hashes[1].update(b)
        if a != b:
            different.append(name)
        if a[:8] != b[:8] or struct.unpack_from("<I", a, 4)[0] != 400:
            raise ValueError(f"Different epochs or invalid resolution at {i}")
        u, v = [struct.unpack("<160000f", data[8:]) for data in (a, b)]
        for field in (u, v):
            if sum(field) != 64_000_000 or min(field) < 0:
                raise ValueError(f"Invalid mass in frame {i}")
        fractions.append(sum(abs(x-y) for x, y in zip(u, v)) / 128_000_000)
    return dict(different=different, total_variation=fractions,
                frames_sha256=[h.hexdigest() for h in hashes])


def binned_tv(side, sizes=('1m', '4m')):
    fields = []
    for size in sizes:
        raw = (root / ('blood-'+size) / 'M_008.bin').read_bytes()
        img = struct.unpack('<160000f', raw[8:])
        cells = [0.] * (side*side)
        for i, mass in enumerate(img):
            cells[(i//400*side//400)*side + (i%400*side//400)] += mass
        fields.append(cells)
    return sum(abs(x-y) for x, y in zip(*fields)) / 128_000_000


data = dict(seed=20261001, steps=64, mesh=256, sectors=64, workers=18)
has64 = (root / "blood-64m").exists()
has32 = (root / "blood-32m").exists()
if has64 or has32 or (root / "blood-8m").exists():
    sizes = ("32m", "64m") if has64 else ("16m", "32m") if has32 else ("8m", "16m")
    for size in sizes:
        if f"particles={int(size[:-1])*1_000_000} " not in (root / f"{size}.log").read_text():
            raise ValueError(f"Wrong count in {size}")
        data[size] = dict(blood=metrics(size))
    data["resolution_check"] = compare("blood-"+sizes[0], "blood-"+sizes[1])
    data["final_tv_by_side"] = {n:binned_tv(n, sizes) for n in (4, 20, 100, 400)}
    print(json.dumps(data, indent=2))
    sys.exit(0)

for size in ("1m", "4m"):
    data[size] = dict(blood=metrics(size), rust=metrics("rust-"+size),
                      check=compare("blood-"+size, "rust-"+size))
data["resolution_check"] = compare("blood-1m", "blood-4m")
data["final_tv_by_side"] = {n:binned_tv(n) for n in (4, 20, 100, 400)}
print(json.dumps(data, indent=2))
if any(data[s]["check"]["different"] for s in ("1m", "4m")):
    sys.exit(1)
