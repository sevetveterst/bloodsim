"""Run the original full scale with either walk and verify archived frames."""
import os
import sys
import time
import filecmp
import json
from pathlib import Path
import shutil

core, exe, out = (Path(s).resolve() for s in sys.argv[1:4])
out.mkdir()
os.chdir(out)
Path("tests").mkdir()
shutil.copyfile(core/'tests/t66_reference.txt','tests/t66_reference.txt')
env = os.environ.copy()
for key in ('T66_SMOKE','PREFIX'):
    env.pop(key,None)
engine = sys.argv[4]
env.pop('USE_BLOOD', None)
if engine == 'blood':
    env['USE_BLOOD']='1'
elif engine != 'cpp':
    raise ValueError('Choose cpp or blood')
start=time.monotonic()
pid=os.posix_spawn(str(exe),[str(exe),'18','frames'],env)
_,status,r=os.wait4(pid,0)
wall=time.monotonic()-start
print(json.dumps(dict(wall_s=wall,cpu_s=r.ru_utime+r.ru_stime,rss_mib=r.ru_maxrss/1048576,status=status)),flush=True)
files=sorted(p.name for p in Path("frames").iterdir())
assert status==0 and len(files)==67
for f in files:
    assert filecmp.cmp(core/'build/t66'/f,Path('frames')/f,shallow=False), f
print('All 66 projections and S.txt match the original archive byte for byte.')
