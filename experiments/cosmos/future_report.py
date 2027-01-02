"""Audit the 16m extension, then measure comoving mass redistribution."""
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np

run, reference = map(Path, sys.argv[1:3])
count = 16_000_000


def frame(step):
    data = (run / f'M_{step:03}.bin').read_bytes()
    if step <= 64 and data != (reference / f'M_{step//8:03}.bin').read_bytes():
        raise ValueError(f'Baseline differs at {step}')
    a, n = struct.unpack_from('<fI', data)
    image = np.frombuffer(data, dtype='<f4', offset=8).astype(float).reshape(n, n)
    if n != 400 or np.min(image) < 0 or image.sum() != 4*count or abs(a - .02*50**(step/64)) > 1e-6:
        raise ValueError(f'Invalid frame at {step}')
    return a, image, hashlib.sha256(data).hexdigest()


def stats(grid):
    mean = grid.mean()
    k = grid.size//100
    return dict(top_1pct_mass=float(np.partition(grid.ravel(), -k)[-k:].sum()/grid.sum()),
                volume_below_20pct_mean=float((grid < .2*mean).mean()),
                rms_contrast=float(np.std(grid)/mean))


def volume(step):
    path = run / f'state_{step}'
    if path.stat().st_size != count*48:
        raise ValueError('Unexpected state size')
    state = np.memmap(path, dtype='<f8', mode='r', shape=(2, count, 3))
    grid = np.zeros(100**3, dtype=np.int64)
    xy = np.zeros(400**2, dtype=np.int64)
    for start in range(0, count, 500000):
        chunk = state[:, start:start+500000]
        if not np.isfinite(chunk).all() or chunk[0].min() < 0 or chunk[0].max() >= 50:
            raise ValueError('Invalid phase space')
        x, y, z = (chunk[0]*8).astype(np.int64).T
        grid += np.bincount(x//4+100*(y//4+100*(z//4)), minlength=grid.size)
        xy += np.bincount(x+400*y, minlength=xy.size)
    if not np.array_equal(xy*4, frame(step)[1].ravel()):
        raise ValueError('Projection does not match checkpoint')
    return grid.reshape(100,100,100)


def tv(u, v):
    return float(np.abs(u-v).sum()/(2*u.sum()))


def coarse(g, n):
    b = 100//n
    return g.reshape(n,b,n,b,n,b).sum(axis=(1,3,5))


baseline = frame(64)[1]
series = []
for k in [*range(0,65,8), *range(65,81)]:
    a, image, digest = frame(k)
    series.append(dict(step=k, a=a, sha256=digest, xy_tv_from_64=tv(baseline,image),
                       xy_top_1pct_mass=stats(image)['top_1pct_mass']))
u, v = volume(64), volume(80)
print(json.dumps(dict(seed=20261001, particles=count, matched_reference_frames=9,
                      comoving_cube_mpc=50, grid_side=100,
                      start=stats(u), end=stats(v),
                      tv_3d={n:tv(coarse(u,n),coarse(v,n)) for n in (4,10,20,50,100)},
                      frames=series), indent=2))
