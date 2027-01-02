"""Pack 81 frames into a single file with no WebGL or external data requests."""
import base64
import json
from pathlib import Path
import sys
import numpy as np

root = Path(sys.argv[1])
ids = np.random.default_rng(20261001).permutation(1_000_000)[:40000]
frames = []
for k in range(81):
    data = np.fromfile(root / f'F_{k:03}.bin', dtype='<u2').reshape(1_000_000, 4)
    frames.append(base64.b64encode(data[ids].tobytes()).decode('ascii'))
page = Path(__file__).with_name('movie.html').read_text()
assert page.count('/*INLINE*/null') == 1
page = page.replace('__LAST__','80').replace('/*INLINE*/null',json.dumps(frames))
page = page.replace('Для движения отобран 1 млн','Для движения выбраны 40 тыс.')
page = page.replace('BloodSim · Космическая сеть', 'BloodSim · Автономная 3D-анимация')
(root / 'Portable.html').write_text(page)
