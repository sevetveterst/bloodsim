"""Paired T-66 runs. Require an isolated output directory for smoke references."""
import filecmp
import json
import os
from pathlib import Path
import re
import sys
import time

os.chdir(sys.argv[1])
Path('tests').mkdir(exist_ok=True)
prefix = int(sys.argv[2])
if not 0 <= prefix <= 256:
    raise ValueError('Specify 0 for smoke or 1..256 for a full-size prefix')
if not prefix and Path('tests/t66_reference.txt').exists():
    raise ValueError('Use a fresh scratch directory for the smoke reference')
for trial in range(3 if prefix else 1):
    for engine in (['blood','cpp'] if trial%2 else ['cpp','blood']):
        env = os.environ.copy()
        for key in ('USE_BLOOD','PREFIX','T66_SMOKE'):
            env.pop(key,None)
        if prefix:
            env['PREFIX'] = str(prefix)
        else:
            env['T66_SMOKE'] = '1'
        if engine == 'blood':
            env['USE_BLOOD'] = '1'
        folder = Path(f'{prefix}-{trial}-{engine}')
        folder.mkdir()
        log = folder/'run.log'
        with log.open('wb') as f:
            start = time.monotonic()
            pid = os.posix_spawn('./run', ['./run','18',str(folder)],env,
                                 file_actions=[(os.POSIX_SPAWN_DUP2,f.fileno(),1)])
            _,status,usage = os.wait4(pid,0)
            wall = time.monotonic()-start
        output = log.read_text()
        match = re.search(r'walk ([\d.]+) calls (\d+)',output)
        if not match or (status and (prefix or '[FAIL] L3' not in output)):
            raise RuntimeError(output)
        print(json.dumps(dict(prefix=prefix, trial=trial, engine=engine,
                              wall_s=wall, walk_s=float(match[1]),calls=int(match[2]),
                              cpu_pct=100*(usage.ru_utime+usage.ru_stime)/wall,
                              rss_mib=usage.ru_maxrss/1048576,
                              failed=[line for line in output.splitlines() if '[FAIL]' in line])),flush=True)
    ref = Path(f'{prefix}-{trial}-cpp')
    other = Path(f'{prefix}-{trial}-blood')
    files = sorted(p.name for p in ref.iterdir() if p.name!='run.log')
    assert files and all(filecmp.cmp(ref/p,other/p,shallow=False) for p in files)
    print(json.dumps(dict(identical=files)),flush=True)
