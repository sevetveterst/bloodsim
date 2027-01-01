"""Run from the repo root after sh scripts/build.sh. JSONL on stdout."""
import ctypes as c
import json
import math
import os
import statistics
import sys
import tempfile
import time

for var in ('VECLIB_MAXIMUM_THREADS', 'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[var] = '1'


def cpu():
    if sys.platform != 'darwin':
        return None
    lib = c.CDLL(None)
    ticks = (c.c_uint*4)()
    count = c.c_uint(4)
    if lib.host_statistics(lib.mach_host_self(), 3, ticks, c.byref(count)):
        return None
    return list(ticks)


def measure(engine, args):
    cmd = ['./particles'] if engine == 'blood' else [sys.executable, '-W', 'error', 'scripts/sector.py']
    cmd += list(map(str, args))
    with tempfile.TemporaryFile() as output:
        before = cpu()
        start = time.perf_counter_ns()
        pid = os.posix_spawn(cmd[0], cmd, os.environ,
                             file_actions=[(os.POSIX_SPAWN_DUP2, output.fileno(), 1)])
        _, status, usage = os.wait4(pid, 0)
        wall = (time.perf_counter_ns()-start)/1e6
        after = cpu()
        if status:
            raise RuntimeError(cmd)
        output.seek(0)
        result = json.load(output)
    busy = None
    if before and after:
        delta = [(b-a) % 2**32 for a, b in zip(before, after)]
        if sum(delta):
            busy = 100*(1-delta[2]/sum(delta))
    metrics = dict(kernel_ms=result['ns']/1e6, wall_ms=wall,
                   cpu_pct=100000*(usage.ru_utime+usage.ru_stime)/wall,
                   system_pct=busy, rss_mib=usage.ru_maxrss/(1048576 if sys.platform=='darwin' else 1024))
    return result, metrics


def quality(state, n):
    assert sum(row[4] for row in state) == n
    bins = [0]*13
    r2 = 0
    for x, y, vx, vy, m in state:
        assert m > 0
        r = math.hypot(x, y)/1e6
        bins[min(12, int(r/20))] += m
        r2 += m*r*r
    return dict(bodies=len(state), largest=max(row[4] for row in state),
                rms_radius=math.sqrt(r2/n), radial_mass=bins)


def run(n, mode, seed=77, repeats=5):
    args = [n, 240, seed, 0.05, mode]
    samples = {'blood': [], 'numpy': []}
    states = {}
    for trial in range(repeats+1):
        for engine in (['blood','numpy'] if trial%2 else ['numpy','blood']):
            result, stats = measure(engine, args)
            value = (result['updates'], result['state'])
            assert states.setdefault(engine, value) == value
            if trial:
                samples[engine].append(stats)
    updates, a = states['blood']
    count, b = states['numpy']
    assert updates == count and [r[4] for r in a] == [r[4] for r in b]
    diff = max(abs(x-y) for i,j in zip(a,b) for x,y in zip(i,j))/1e6
    row = dict(args=args, updates=updates, max_abs_diff=diff, mesh=quality(a,n), samples=samples)
    if mode == 'sector':
        direct, stats = measure('blood', args[:-1]+['direct'])
        ref = quality(direct['state'],n)
        row.update(direct=ref, direct_run=stats,
                   radial_tv=sum(abs(x-y) for x,y in zip(row['mesh']['radial_mass'], ref['radial_mass']))/(2*n))
    print(json.dumps(row),flush=True)


if __name__ == '__main__':
    for size in (1024, 4096, 16384):
        run(size, 'sector')
    run(16384, 'sector-free')
    for seed in (42, 2007):
        run(4096, 'sector', seed, 1)
