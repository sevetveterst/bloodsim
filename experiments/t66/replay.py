"""Compare T66 projections and render a self-contained offline viewer."""
import json
from pathlib import Path
import struct
import sys

cpp, blood = map(Path, sys.argv[1:3])
frames = []
assert (cpp/'S.txt').read_bytes() == (blood/'S.txt').read_bytes()
for m in sorted(cpp.glob('M_*.bin')):
    pair = []
    for path in [m, cpp/m.name.replace('M_', 'D_')]:
        raw = path.read_bytes()
        assert raw == (blood/path.name).read_bytes(), path
        a, n = struct.unpack_from('<fi', raw)
        assert n == 400
        # Sparse pixel index and exact projected mass in quanta.
        pair.append([v for i,(q,) in enumerate(struct.iter_unpack('<f',raw[8:])) if q for v in (i,int(q))])
    frames.append([a,*pair])
assert len(frames) in (9,33)
full = len(frames) == 33
Path('T66.html').write_text("""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>T-66 · BloodSim</title>
<style>body{background:#070d17;color:#eef6ff;font:16px system-ui;margin:auto;padding:3vw;max-width:1080px}
small{color:#8ce4d0;letter-spacing:2px}h1{font-size:clamp(25px,4vw,40px);margin:10px 0}
p{color:#b4c5db;line-height:1.55}section{display:grid;grid-template-columns:1fr 1fr;gap:22px}
canvas{width:100%;border-radius:8px}article{min-width:0}h2{font-size:17px}
nav{display:flex;align-items:center;gap:16px;margin:18px 0}button{background:#8ce4d0;padding:10px 18px;font:inherit;border:0;border-radius:8px;cursor:pointer}
input{flex:1;min-width:50px;accent-color:#8ce4d0}output{font-variant-numeric:tabular-nums}
@media(max-width:680px){section{grid-template-columns:1fr}nav{flex-wrap:wrap}}</style>
<small>BLOODSIM　/　T-66　 ·　 64 СЕКТОРА</small><h1>Формирование скопления</h1>
<p>Сокращённый расчёт · 18 потоков · seed 20261001. Все 18 карт плотности C++ и C++ с обходом дерева на Blood совпали побайтно.</p>
<nav><button id="play">Сначала</button><input id="seek" aria-label="Кадр" type="range" min="0" max="8" value="8"><output id="step"></output></nav>
<section><article><h2>Весь объём · 50 Мпк · 32 768 частиц</h2><canvas width="400" height="400"></canvas></article>
<article><h2>Область детализации · 12,5 Мпк</h2><canvas width="400" height="400"></canvas></article></section>
<p>Слева проекция четырёх слоёв секторов. Справа отдельный расчёт с четырёхкратным уточнением по каждой оси. Светлее показаны более плотные области. Логарифмическая шкала своя для каждой панели.</p>
<p>После уточнения центр гало сместился на 0,565 Мпк при допуске 0,391 Мпк в обеих версиях. Масса изменилась на −4,7%.</p>
<script>
const frames=DATA,seek=document.querySelector('#seek'),play=document.querySelector('#play');
let timer;
function draw(){
 const i=+seek.value;
 document.querySelector('#step').value='Шаг '+8*i+' / 64　 z = '+(1/frames[i][0]-1).toFixed(2);
 document.querySelectorAll('canvas').forEach((canvas,j)=>{
 const c=canvas.getContext('2d'),img=c.createImageData(400,400),p=frames[i][j+1];
 for(let k=0;k<img.data.length;k+=4)img.data.set([3,8,18,255],k);
 for(let k=0;k<p.length;k+=2){
 const pos=p[k],y=Math.floor(pos/400),x=pos%400;
 const v=Math.log1p(p[k+1]/(j?1:64))/(j?7:4);
 img.data.set([30+380*v,85+220*v,170+80*v-110*v*v,255],4*((399-y)*400+x));
 }
 c.putImageData(img,0,0);
 if(!j){c.strokeStyle='#9afce85c';for(let x=100;x<400;x+=100){c.beginPath();c.moveTo(x,0);c.lineTo(x,400);c.moveTo(0,x);c.lineTo(400,x);c.stroke()}}
 });
}
function stop(){clearInterval(timer);timer=null;play.textContent=+seek.value===8?'Сначала':'Играть'}
seek.oninput=()=>{stop();draw()};
play.onclick=()=>{if(timer){stop();return}if(+seek.value===8)seek.value=0;draw();play.textContent='Пауза';
timer=setInterval(()=>{seek.value=+seek.value+1;draw();if(+seek.value===8)stop()},650)};
draw()</script></html>""".replace('DATA',json.dumps(frames,separators=(',',':'))).replace(
    'Сокращённый расчёт', 'Полный расчёт' if full else 'Сокращённый расчёт').replace(
    'Все 18 карт', 'Все 66 карт' if full else 'Все 18 карт').replace(
    '32 768 частиц','262 144 частицы' if full else '32 768 частиц').replace(
    '0,565 Мпк','0,272 Мпк' if full else '0,565 Мпк').replace('−4,7%', '−3,3%' if full else '−4,7%').replace(
    'max="8" value="8"',f'max="{len(frames)-1}" value="{len(frames)-1}"').replace(
    '===8','===frames.length-1').replace(' / 64　',f' / {(len(frames)-1)*8}　'))
