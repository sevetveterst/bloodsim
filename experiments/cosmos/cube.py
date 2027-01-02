"""Build the offline rotating viewer from both future16 checkpoints."""
import base64
from pathlib import Path
import sys
import numpy as np

root = Path(sys.argv[1])
n = 16_000_000
ids = np.random.default_rng(20261001).choice(n, 1_000_000, replace=False)
page = Path(__file__).with_name('cube.html').read_text()
for step in (64, 80):
    path = root / f'state_{step}'
    if path.stat().st_size != n*48:
        raise ValueError(f'Bad size for {path}')
    points = np.memmap(path, dtype='<f8', mode='r', shape=(n, 3))
    grid = np.zeros(100**3, dtype=np.int64)
    def cell(p):
        x, y, z = (p*2).astype(np.int32).T
        return x + 100*y + 10000*z
    for start in range(0, n, 500000):
        p = points[start:start+500000]
        if not (p.min() >= 0 and p.max() < 50):
            raise ValueError('Coordinates outside cube')
        grid += np.bincount(cell(p), minlength=grid.size)
    sample = points[ids]
    packed = np.empty((len(ids), 4), dtype='<u2')
    packed[:, :3] = np.rint(sample * (65535/50))
    packed[:, 3] = np.minimum(grid[cell(sample)], 65535)
    page = page.replace(f'__STATE{step}__', base64.b64encode(packed.tobytes()).decode())
(root / 'Cube.html').write_text(page)
