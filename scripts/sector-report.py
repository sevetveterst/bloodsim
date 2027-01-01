"""Generate an offline comparison from recorded timings and fresh snapshots."""
import json
from pathlib import Path
import subprocess
import sys
import os

for var in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var] = '1'
data = []
for line in Path('benchmarks/sector-m5.jsonl').read_text().splitlines():
    d = json.loads(line)
    n, ticks, seed, spin, mode = d['args']
    if mode != 'sector' or seed != 77:
        continue
    states = []
    for cmd, solver in [(['./particles'],'sector'), ([sys.executable,'scripts/sector.py'],'sector'),
                        (['./particles'],'direct')]:
        result = json.loads(subprocess.check_output(cmd+list(map(str,[n,ticks,seed,spin,solver]))))
        states.append([[x/1e6,y/1e6,m] for x,y,u,v,m in result['state']])
    assert states[0] == states[1]
    for state, key in zip(states, ['mesh','mesh','direct']):
        assert len(state) == d[key]['bodies'] and max(p[2] for p in state) == d[key]['largest']
    data.append([d,states])
Path('Sector.html').write_text("""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BloodSim · Секторы</title><style>
body{background:#07101b;color:#eaf1ff;font:16px system-ui;max-width:1260px;margin:auto;padding:3vw}
h1{font-size:clamp(25px,4vw,46px);margin:10px 0}h2{font-size:19px}
small{letter-spacing:2px;color:#84e1cf}p{color:#afc2d7;line-height:1.55}
section{display:grid;grid-template-columns:repeat(3,1fr);gap:15px}
canvas{width:100%;background:#030911;border-radius:12px}article{min-width:0}
button{color:inherit;background:#18273a;border:0;border-radius:9px;padding:10px 16px;font:inherit;cursor:pointer;margin:0 6px 6px 0}
button.active{background:#94e6d5;color:#07101b}
@media(max-width:750px){section{grid-template-columns:1fr}}
</style><small>BLOODSIM　/　03　 ·　 M5 PRO</small><h1>Коллапс облака по секторам</h1>
<p>Шаг 240　·　ω = 0,05　·　seed 77　·　Выберите начальное число частиц</p>
<nav></nav><section></section><h2 id="tv"></h2>
<p>Один масштаб для всех трёх расчётов. Размер точки растёт с массой. Оранжевым выделены тела массой от 20. Кольца проведены с шагом 50 от начала координат. Масштаб подбирается по всем телам выбранного сценария.</p>
<p>Время расчёта сетки — медиана пяти запусков, прямой гравитации — один контрольный запуск. Во всех трёх вариантах слипание ограничено парами внутри мелких ячеек. Расхождение радиальных профилей — половина суммы абсолютных разностей долей массы в кольцах шириной 20 и за радиусом 240.</p>
<script>const data=DATASET;
function draw(k){
 const [d,states]=data[k], section=document.querySelector('section');
 section.replaceChildren();
 document.querySelectorAll('button').forEach((b,i)=>b.classList.toggle('active',i===k));
 const extent=Math.max(210,...states.flat().map(([x,y])=>Math.max(Math.abs(x),Math.abs(y))))+15;
 states.forEach((s,i)=>{
 const box=document.createElement('article'),label=['Blood · сетка','Python / NumPy · сетка','Blood · все пары'][i];
 const ms=i===2?d.direct_run.kernel_ms:d.samples[i?'numpy':'blood'].map(a=>a.kernel_ms).sort((a,b)=>a-b)[2];
 box.innerHTML='<h2>'+label+'</h2><canvas width="800" height="800"></canvas><p>'+s.length+' тел · максимальная масса '+Math.max(...s.map(p=>p[2]))+'<br>Расчёт за '+ms.toFixed(2)+' мс</p>';
 section.append(box);
 const c=box.querySelector('canvas').getContext('2d'),scale=400/extent;
 c.translate(400,400);c.strokeStyle='#263647';c.lineWidth=1.5;
 for(let r=50;r<=extent;r+=50){c.beginPath();c.arc(0,0,r*scale,0,Math.PI*2);c.stroke()}
 for(const [x,y,m] of s){c.fillStyle=m>=20?'#ffb766cc':'#85e4e6cc';c.beginPath();c.arc(x*scale,-y*scale,2.4*Math.cbrt(m),0,Math.PI*2);c.fill()}
 });
 document.querySelector('#tv').textContent='Расхождение сетки и прямого расчёта по радиальному профилю — '+(100*d.radial_tv).toFixed(1)+'%';
}
data.forEach(([d],i)=>{const b=document.createElement('button');b.textContent=d.args[0].toLocaleString('ru');b.onclick=()=>draw(i);document.querySelector('nav').append(b)});
draw(2)</script></html>""".replace('DATASET',json.dumps(data)))
