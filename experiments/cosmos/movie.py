"""Pack Blood snapshots as local scripts so the viewer works over file://."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

root = Path(sys.argv[1])
target = root / 'frames'
target.mkdir(exist_ok=True)
order = np.random.default_rng(20261001).permutation(1_000_000)
manifest = []
for k in range(81):
    src = root / f'F_{k:03}.bin'
    if not src.is_file() and '--preview' in sys.argv:
        break
    raw = src.read_bytes()
    frame = np.frombuffer(raw, '<u2').reshape(1_000_000, 4)
    if not frame[:,3].all():
        raise ValueError(f'Empty cell at step {k}')
    dest = target / f'{k}.js'
    if not dest.exists() or dest.stat().st_mtime < src.stat().st_mtime:
        data = base64.b64encode(frame[order].tobytes()).decode()
        dest.write_text(f'acceptFrame({k},"{data}")\n')
    manifest.append(dict(step=k, a=.02*50**(k/64), sha256=hashlib.sha256(raw).hexdigest()))
if len(manifest)<2:
    raise ValueError('Need two or more frames')
(root / 'movie.json').write_text(json.dumps(manifest, indent=2)+'\n')
html = Path(__file__).with_name('movie.html').read_text()
(root / 'Movie.html').write_text(html.replace('__LAST__',str(len(manifest)-1)))
