"""NumPy implementation of the sector.blood experiment."""
import json
import sys
import time
import numpy as np

DT = 1 / 60
G = 65.
SIDE = 24


def cloud(n, seed, spin):
    state = seed % 2147483646 + 1
    rows = []
    while len(rows) < n:
        state = state * 48271 % 2147483647
        x = (state % 40001) / 100 - 200
        state = state * 48271 % 2147483647
        y = (state % 40001) / 100 - 200
        if x*x+y*y <= 40000:
            rows.append((x, y, -spin*y, spin*x, 1., 1.4))
    return np.array(rows)


def kernel():
    idx = np.arange(SIDE**2)
    x, y = (idx % SIDE)*24., (idx // SIDE)*24.
    dx, dy = x[None, :] - x[:, None], y[None, :] - y[:, None]
    r2 = dx*dx + dy*dy + 25.
    k = DT*G / (r2*np.sqrt(r2))
    return k*dx, k*dy


def kick(p, table):
    xy = np.clip(p[:, :2]/24. + 11.5, 0., 23.)
    base = np.minimum(xy.astype(np.int64), 22)
    x, y = (xy-base).T
    cells = (base[:, 1]*SIDE + base[:, 0])[:, None] + [0, 1, SIDE, SIDE+1]
    w = np.column_stack(((1-x)*(1-y), x*(1-y), (1-x)*y, x*y))
    mass = np.bincount(cells.ravel(), (w*p[:, 4:5]).ravel(), minlength=SIDE**2)
    for axis, matrix in enumerate(table):
        field = np.dot(matrix, mass)
        for j in range(4):
            p[:, axis+2] += w[:, j]*field[cells[:, j]]


def drift(p, tick):
    p[:, :2] += DT*p[:, 2:4]
    xy = p[:, :2]+512. + [tick%2*2, tick//2%2*2]
    valid = np.flatnonzero(((xy >= 0) & (xy < 1024)).all(axis=1))
    x, y = (xy[valid]/4.).astype(np.int64).T
    key = y*256+x
    order = np.argsort(key, kind='stable')
    ids, keys = valid[order], key[order]
    rank = np.arange(len(keys))
    starts = np.maximum.accumulate(np.where(np.diff(keys, prepend=-1) != 0, rank, 0))
    second = np.flatnonzero((rank-starts)%2)
    i, j = ids[second-1], ids[second]
    a, b = p[i], p[j]
    dx, dy, u, v = (a[:, :4]-b[:, :4]).T
    r2 = dx*dx + dy*dy
    r, m = a[:, 5]+b[:, 5], a[:, 4]+b[:, 4]
    ok = (r2 <= r*r) & (u*u+v*v < 2*G*m/np.sqrt(r2+25.))
    i, j, m = i[ok], j[ok], m[ok]
    p[i, :4] = (p[i, :4]*p[i, 4:5] + p[j, :4]*p[j, 4:5])/m[:, None]
    p[i, 4] = m
    p[i, 5] = 1.4*np.sqrt(m/(1.+.1*np.sqrt(m-1.)))
    p[j, 4] = 0.
    return p[p[:, 4] > 0]


if __name__ == '__main__':
    n, ticks, seed = map(int, sys.argv[1:4])
    p = cloud(n, seed, float(sys.argv[4]))
    table = kernel()
    merging = sys.argv[5] != "sector-free"
    updates = 0
    start = time.perf_counter_ns()
    for tick in range(ticks):
        updates += len(p)
        kick(p, table)
        if merging:
            p = drift(p, tick)
        else:
            p[:, :2] += DT*p[:, 2:4]
    elapsed = time.perf_counter_ns()-start
    assert np.isfinite(p).all()
    state = (p[:, :5]*[1e6, 1e6, 1e6, 1e6, 1]).astype(np.int64)
    print(json.dumps(dict(ns=elapsed, updates=updates, state=state.tolist())))
